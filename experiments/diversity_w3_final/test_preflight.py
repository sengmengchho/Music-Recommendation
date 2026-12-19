"""Preflight tests only. Run with the Windows wrapper after verifying the external digest."""
import os
from pathlib import Path
import signal
import tempfile
import unittest
from unittest.mock import patch

from . import supervisor as s
from .policy import assess, stability

ANCHOR = os.environ["W3_SYNTHETIC_SHA"]
HOST = (os.environ["W3_HOST_DRIVE"], int(os.environ["W3_HOST_FREE"]))


def setUpModule():
    s.verify_lock(ANCHOR)


class Policy(unittest.TestCase):
    def test_half_disagreement_including_equality(self):
        for floor in (-.002,-.001,0.):
            for left,right in ((floor,floor-.001),(floor-.001,floor)):
                decision=stability([left]*5000+[right]*5000, floor)
                self.assertEqual(decision["flags"],["split_disagreement"])
                self.assertEqual(decision["halves"],[left,right])

    def test_collapsed(self):
        x=assess([("long",.2,.5)]*100,"V-R",100,"adequate")
        self.assertEqual(x["flags"],["collapsed"])
        self.assertEqual(x["status"],"inconclusive")
        self.assertFalse(x["advance"])

    def test_power_and_support(self):
        pairs=[("short",.2,.3+i/1000) for i in range(100)]
        for power in ("unverified","underpowered","adequate"):
            x=assess(pairs,"V-N",100,power)
            self.assertEqual(x["status"],"pass")
            self.assertEqual(x["advance"],power=="adequate")
        self.assertEqual(assess(pairs[:-1],"V-N",99)["status"],"insufficient_support")
        with self.assertRaises(ValueError):
            stability([float("nan")]*10000,0)

    def test_floors_and_failure(self):
        for route,cap in (("V-R",.002),("V-N",.001)):
            for ref in (0,.01,.4):
                x=assess([("short",ref,i/10000) for i in range(100)],route,100,"adequate")
                self.assertAlmostEqual(x["floor"],-min(.05*ref,cap))
                if ref:
                    self.assertEqual(x["status"],"fail")
                    self.assertFalse(x["advance"])


class Integration(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(dir=Path.home(),prefix="w3fixture-")
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.auth=s.prepare(self.root,ANCHOR)
        self.runpath=self.root/"consumed"

    def execute(self, **kw):
        return s.supervise(self.root,ANCHOR,self.auth,*HOST,**kw)

    def failed(self):
        self.assertEqual([p.name for p in self.runpath.iterdir()],["failure.json"])
        self.assertFalse(s.read_record(self.runpath/"failure.json")["complete"])
        with self.assertRaises(FileExistsError):
            self.execute()

    def test_success_receipt_replay_and_tamper(self):
        pin=self.execute()
        receipt=s.verify_receipt(self.root,pin,ANCHOR,self.auth)
        print("Synthetic receipt",pin,s.canonical(receipt).decode())
        self.assertGreaterEqual(receipt["samples"],3)
        with self.assertRaises(FileExistsError):
            self.execute()
        for file in ("aggregate.json","receipt.json"):
            path=self.runpath/file
            old=path.read_bytes()
            path.write_bytes(old+b" ")
            with self.assertRaises(ValueError):
                s.verify_receipt(self.root,pin,ANCHOR,self.auth)
            path.write_bytes(old)

    def test_grant_and_digest(self):
        for a,g in (("0"*64,self.auth),(ANCHOR,"1"*64)):
            with self.assertRaises(ValueError):
                s.supervise(self.root,a,g,*HOST)
        (self.root/"grant.json").chmod(0o644)
        with self.assertRaises(ValueError):
            self.execute()
        self.assertFalse(self.runpath.exists())

    def test_tamper_input(self):
        (self.root/"evidence.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError,"worker failed"):
            self.execute()
        self.failed()

    def test_unsafe_input(self):
        (self.root/"evidence.json").chmod(0o640)
        with self.assertRaisesRegex(ValueError,"worker failed"):
            self.execute()
        self.failed()

    def test_startup_cancel(self):
        original=s.Monitor.sample
        def stop(m):
            original(m)
            os.kill(os.getpid(),signal.SIGINT)
        with patch.object(s.Monitor,"sample",stop), patch.object(os,"fork") as fork:
            with self.assertRaises(InterruptedError):
                self.execute()
            fork.assert_not_called()
        self.failed()

    def test_poll_gap(self):
        m=s.Monitor(self.root,*HOST)
        m.sample()
        m.last-=50_000_001
        with self.assertRaisesRegex(ValueError,"telemetry gap"):
            m.sample()

    def test_crash(self):
        with self.assertRaisesRegex(ValueError,"worker failed"):
            self.execute(mode="crash")
        self.failed()

    def test_invalid_projection(self):
        with self.assertRaisesRegex(ValueError,"projection"):
            self.execute(mode="invalid")
        self.failed()

    def test_cancel_and_reap(self):
        ids=[]
        def stop(child):
            ids.append(child)
            if len(ids)==4:
                os.kill(os.getpid(),signal.SIGTERM)
            return False
        with self.assertRaises(InterruptedError):
            self.execute(mode="stall",cancel=stop)
        with self.assertRaises(ChildProcessError):
            os.waitpid(ids[0],os.WNOHANG)
        self.failed()

    def test_midrun_resource_stop(self):
        ids=[]
        with patch.object(s,"free",side_effect=[12<<30,12<<30,12<<30,7<<30,12<<30]):
            with self.assertRaisesRegex(ValueError,"Hard stop"):
                self.execute(mode="stall",cancel=lambda pid: ids.append(pid))
        with self.assertRaises(ChildProcessError):
            os.waitpid(ids[0],os.WNOHANG)
        self.failed()

    def test_telemetry_failure(self):
        with patch.object(s,"free",side_effect=OSError("missing")):
            with self.assertRaises(OSError):
                self.execute()
        self.failed()

    def test_receipt_failure_cleanup(self):
        with patch.object(s,"verify_receipt",side_effect=ValueError("rejected receipt")):
            with self.assertRaisesRegex(ValueError,"rejected receipt"):
                self.execute()
        self.failed()

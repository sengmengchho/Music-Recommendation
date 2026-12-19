"""Only fabricated metrics, mask bits, slots and temporary evidence."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

from experiments.discovery_e01.verify import ARMS, MODES, PRIMARY, SETTINGS, binding
from experiments.diversity_w3.checks import (
    GIB, Slot, authenticate, bootstrap_fixture, enforce, opportunity, paired_inputs,
    potential, protected_bytes,
)


def fixture():
    tag = "a"*64
    heads = {m: dict(heads=tag, union=tag) for m in MODES}
    proof = dict(heads_256=heads, h02_512=heads, combined_512=heads,
                 ordered={a: tag for a in ARMS},
                 protocols={a: {m: dict(order=tag, boundary=tag, pairing=tag)
                                for m in MODES} for a in ARMS})
    listeners = {m: [] for m in MODES}
    for m in MODES:
        for i in range(102):
            n = int(i != 100)
            values = {a: float(a == ("h03" if m == "repeat_allowed" else "item_knn")) for a in ARMS}
            scores = {a: dict(ndcg=v, recall=v, hit_rate=v) if n else None for a,v in values.items()}
            delta = {a: {k: -v for k,v in scores[a].items()} if n else None for a in PRIMARY}
            listeners[m].append(dict(token=f"{i:032x}", position=i, denominator=n, eligible=bool(n),
                                     band="cold" if i == 101 else ("short" if i%2 else "long"),
                                     scores=scores, delta=delta))
    anchors = dict(heads_256=heads, combined_ranking_sha256={a:tag for a in ARMS if a!="combined"},
                   denominators={"frozen": {m: {"warm":[101,100,100,0],"cold":[1,1,1,0],
                                                 "all":[102,101,101,0]} for m in MODES}})
    return dict(complete=True, anchor=tag, settings=SETTINGS, listeners=listeners, proof=proof,
                count=102, row_hashes={m: binding(r) for m,r in listeners.items()}), anchors


def check(e, anchors):
    data = json.dumps(e).encode()
    return authenticate(data, hashlib.sha256(data).hexdigest(), "a"*64, anchors)


def slots(same=False):
    return tuple(Slot(i, " X " if i==10 or (same and i==11) else str(i), i in (11,12))
                 for i in range(1,21))


class Checks(unittest.TestCase):
    def test_pairing_and_route(self):
        rows = check(*fixture())
        for route in ("V-R","V-N"):
            pairs = paired_inputs(rows,route)
            self.assertEqual(len(pairs),100)
            self.assertTrue(all(x==0 and y==1 for _,x,y in pairs))
            with self.assertRaises(ValueError):
                paired_inputs({m:r[1:] for m,r in rows.items()},route)

    def test_listener_identity_order_and_band(self):
        for key, value in (("token","0"*32),("position",9),("band","long")):
            e,a = fixture()
            rows=e["listeners"]["novel"]
            rows[1][key]=value
            e["row_hashes"]["novel"]=binding(rows)
            with self.assertRaises(ValueError):
                check(e,a)

    def test_corrupt_proof(self):
        for k in ("pairing","order","boundary"):
            e,a=fixture()
            del e["proof"]["protocols"]["h03"]["novel"][k]
            with self.assertRaises(ValueError):
                check(e,a)
        e,a=fixture()
        e["proof"]["protocols"]["item_knn"]["novel"]["pairing"]="b"*64
        with self.assertRaises(ValueError):
            check(e,a)

    def test_archive_and_support(self):
        e,a=fixture()
        a["denominators"]["frozen"]["novel"]["warm"][2]+=1
        with self.assertRaises(ValueError):
            check(e,a)
        e,a=fixture()
        e["proof"]["ordered"]["frozen"]="c"*64
        with self.assertRaises(ValueError):
            check(e,a)

    def test_mask_including_fill(self):
        for i in (1,11,20):
            self.assertEqual(opportunity(slots(),11,"V-R",frozenset([i])),("11",False))
            with self.assertRaises(ValueError):
                opportunity(slots(),11,"V-N",frozenset([i]))

    def test_boundary_and_same_artist(self):
        a=slots(True)
        for native in range(21):
            self.assertEqual(opportunity(a,native,"V-N",frozenset()),
                             ("boundary",False) if native<11 else ("11",True))
        self.assertEqual(a,slots(True))

    def test_second_and_absent(self):
        a=slots()
        a=a[:10]+(Slot(11," 9 ",True),)+a[11:]
        self.assertEqual(opportunity(a,11,"V-R",frozenset()),("no_candidate",False))
        self.assertEqual(opportunity(a,12,"V-R",frozenset()),("12",False))
        with self.assertRaises(ValueError):
            opportunity(a[:-1],12,"V-R",frozenset())

    def test_opportunity_counts(self):
        for count in (27,28):
            events=[opportunity(slots(),11 if i<count else 0,"V-R",frozenset())[0]
                    for i in range(138)]
            self.assertEqual(potential(138,sum(v in ("11","12") for v in events)),
                             (Fraction(count,1380),28-count))
        self.assertEqual(potential(141,28)[1],1)

    def test_statistics_reproducible(self):
        pairs=[("long" if i<50 else "short",.25,.23 if i<50 else .29) for i in range(100)]
        x=bootstrap_fixture(pairs,"V-R")
        self.assertAlmostEqual(x["lower"],.01)
        self.assertEqual(x["status"],"inconclusive")
        varying=[(b,a,y+(.001 if i%2 else 0)) for i,(b,a,y) in enumerate(pairs)]
        first=bootstrap_fixture(varying,"V-R")
        self.assertEqual(first,bootstrap_fixture(varying,"V-R"))
        self.assertEqual(first["status"],"pass")
        self.assertEqual(first["floor"],-.002)
        self.assertEqual(bootstrap_fixture([(b,y,a) for b,a,y in varying],"V-N")["status"],"fail")

    def test_caps_zero_and_relative(self):
        for ref,mode,expected in [(0,"V-N",0),(.01,"V-N",-.0005),(.6,"V-N",-.001)]:
            x=bootstrap_fixture([("short",ref,ref)]*100,mode)
            self.assertAlmostEqual(x["floor"],expected,delta=1e-16)
            self.assertEqual(x["status"],"inconclusive")

    def test_protected_buffer_round_trip(self):
        e,a=fixture()
        data=json.dumps(e).encode()
        expected=hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            path=Path(temp)/"evidence.json"
            path.write_bytes(data)
            path.chmod(0o600)
            buf=protected_bytes(path.parent,expected)
            self.assertEqual(authenticate(buf,expected,"a"*64,a),e["listeners"])
            for wrong,tag in [(buf+b" ", "a"*64),(buf,"b"*64)]:
                with self.assertRaises(ValueError):
                    authenticate(wrong,expected,tag,a)

    def test_resource_stop(self):
        good=dict(available=3*GIB,elapsed_ms=899999,tree=3*GIB//2,scratch=GIB,
                  wsl=8*GIB,host=8*GIB,swap_delta=0)
        enforce(**good)
        for k,v in dict(elapsed_ms=900000,tree=2*GIB,scratch=GIB+1,wsl=8*GIB-1,
                        host=8*GIB-1,swap_delta=1,available=None).items():
            with self.assertRaises(ValueError):
                enforce(**(good|{k:v}))
        with self.assertRaises(ValueError):
            enforce(**(good|dict(available=12*GIB,tree=2*GIB+1)))

    def test_reader(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            root=Path(temp)
            path=root/"evidence.json"
            path.write_bytes(b"synthetic")
            path.chmod(0o600)
            expected=hashlib.sha256(b"synthetic").hexdigest()
            self.assertEqual(protected_bytes(root,expected),b"synthetic")
            with self.assertRaises(ValueError):
                protected_bytes(root,"0"*64)
            for obj,mode in [(root,0o700),(path,0o600)]:
                obj.chmod(mode|0o040)
                with self.assertRaises(ValueError):
                    protected_bytes(root,expected)
                obj.chmod(mode)
            os.link(path,root/"copy")
            with self.assertRaises(ValueError):
                protected_bytes(root,expected)
            path.unlink()
            path.symlink_to(root/"copy")
            with self.assertRaises(ValueError):
                protected_bytes(root,expected)

    def test_native_lockdown(self):
        code="""import socket,os
from experiments.discovery_d02.isolation import restrict
restrict()
restrict(decoding=True)
for operation in (lambda: os.open('/dev/null', os.O_RDONLY), socket.socket):
    try: operation()
    except PermissionError: continue
    raise RuntimeError('unexpected access')
"""
        subprocess.run([sys.executable,"-B","-c",code],check=True,close_fds=True,timeout=10)

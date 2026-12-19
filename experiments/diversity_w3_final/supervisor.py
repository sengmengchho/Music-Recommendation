"""WSL synthetic-only preflight. No live CLI, path selector or model imports."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import resource
import secrets
import signal
import stat
import time
import numpy as np
import numpy.random

from experiments.discovery_d02.isolation import restrict
from experiments.discovery_e01.verify import binding
from experiments.diversity_w3.checks import authenticate, paired_inputs, protected_bytes, enforce, require
from experiments.diversity_w3.test_checks import fixture
from .policy import assess

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / "configs/diversity_w3_supplement.json"
PARENT = "c43beacab001fd663bcb3d5d7bb311fb6c2a29b72c8dba49455d65587dc3580d"


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def utc():
    return dt.datetime.now(dt.UTC).isoformat()


def synthetic():
    payload, anchors = fixture()
    # Vary the artificial paired scores within strata. Numeric fixtures only.
    for mode, rows in payload["listeners"].items():
        for r in rows:
            if not r["eligible"]:
                continue
            i = r["position"]
            for a, score in r["scores"].items():
                score.update(ndcg=.25 + (i % 7)/100 if a == "frozen" else .30,
                             hit_rate=1., recall=1.)
            for a in r["delta"]:
                r["delta"][a] = {k: r["scores"]["combined"][k]-v for k,v in r["scores"][a].items()}
        payload["row_hashes"][mode] = binding(rows)
    return canonical(payload), anchors


def verify_lock(expected):
    data = LOCK.read_bytes()
    require(sha(data) == expected and LOCK.resolve() == LOCK, "wrong anchor")
    meta = json.loads(data)
    require(meta["scope"] == "synthetic-only" and meta["live_inputs"] == []
            and meta["parent"] == PARENT and meta["fixture"] == sha(synthetic()[0]), "wrong lock")
    for name, pin in meta["files"].items():
        path = ROOT / name
        require(path.resolve() == path and path.is_relative_to(ROOT) and sha(path.read_bytes()) == pin,
                "source drift")
    from experiments.diversity_w3.verify_public import verify
    verify(PARENT)
    return expected


def private(path, mode):
    info = path.lstat()
    require(path.resolve() == path and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == mode
            and (stat.S_ISDIR(info.st_mode) if mode == 0o700 else
                 stat.S_ISREG(info.st_mode) and info.st_nlink == 1), "unsafe object")


def create(path, data):
    private(path.parent, 0o700)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "wb") as f:
        private(path, 0o600)
        f.write(data)
        f.flush()
        os.fsync(fd)


def grant(root, anchor):
    private(root, 0o700)
    info = root.stat()
    return dict(scope="synthetic-only", supplement=anchor, fixture=sha(synthetic()[0]),
                directory=[info.st_dev,info.st_ino], nonce=secrets.token_hex(16))


def prepare(root, anchor):
    require(root.parent == Path.home() and root.name.startswith("w3fixture-"), "fixture root")
    g = grant(root, anchor)
    create(root/"evidence.json", synthetic()[0])
    create(root/"grant.json", canonical(g))
    return sha(canonical(g))


def counter(path, key):
    with open(path) as f:
        return int(next(line.split()[1] for line in f if line.split()[0] == key))


def free(path):
    info = os.statvfs(path)
    return info.f_bavail * info.f_frsize


class Monitor:
    def __init__(self, root, drive, host_free):
        require(len(drive)==1 and drive in "abcdefghijklmnopqrstuvwxyz", "invalid drive")
        self.root = root
        self.host = Path("/mnt")/drive
        self.start = time.monotonic_ns()
        self.last = None
        self.swap = counter("/proc/vmstat", "pswpout")
        self.stats = dict(available=counter("/proc/meminfo","MemAvailable:")*1024, tree=0,
                          wsl=free(root), host=host_free, scratch=0, swap_delta=0, elapsed_ms=0)
        self.max_gap = 0
        self.samples = 0

    def sample(self, worker=0):
        scratch = 0
        for item in self.root.rglob("*"):
            require(not item.is_symlink(), "scratch symlink")
            info = item.stat()
            scratch += max(info.st_size, info.st_blocks*512)
        s = self.stats
        s.update(tree=max(s["tree"], resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024+worker),
                 scratch=max(s["scratch"], scratch), wsl=min(s["wsl"],free(self.root)),
                 host=min(s["host"],free(self.host)),
                 swap_delta=counter("/proc/vmstat","pswpout")-self.swap)
        now = time.monotonic_ns()
        s["elapsed_ms"] = (now-self.start)//1000000
        if self.last is not None:
            self.max_gap = max(self.max_gap,now-self.last)
        self.last = now
        self.samples += 1
        require(self.max_gap <= 50_000_000, "telemetry gap")
        enforce(**s)


def worker(root, send, mode, anchors, expected, parent):
    os.setsid()
    # Do not leave a worker behind if the parent is lost outside ordinary cancellation.
    import ctypes
    require(ctypes.CDLL(None).prctl(1, signal.SIGKILL, 0, 0, 0) == 0 and os.getppid() == parent,
            "supervisor lost")
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    os.dup2(send, 1)
    os.closerange(2, resource.getrlimit(resource.RLIMIT_NOFILE)[0])
    os.close(0)
    resource.setrlimit(resource.RLIMIT_CORE, (0,0))
    restrict()
    np.quantile(np.array([0.,1.]), .05, method="linear")  # Resolve lazy imports before input.
    data = protected_bytes(root, expected)
    restrict(decoding=True)
    if mode == "stall":
        while True:
            signal.pause()
    if mode == "crash":
        os._exit(17)
    if mode == "invalid":
        os.write(1,b"{}")
        return
    rows = authenticate(data, expected, "a"*64, anchors)
    report = {}
    for route, mode_name in (("V-R","repeat_allowed"), ("V-N","novel")):
        pairs = paired_inputs(rows,route)
        n = sum(r["denominator"] for r in rows[mode_name] if r["band"] != "cold")
        report[route] = assess(pairs, route, n)
    buf = canonical(report)
    require(len(buf) <= 4096 and os.write(1,buf) == len(buf), "output bound")


def read_record(path):
    private(path,0o600)
    data = path.read_bytes()
    record = json.loads(data)
    require(canonical(record) == data, "noncanonical record")
    return record


def verify_receipt(root, expected, anchor, authorization):
    run = root/"consumed"
    private(run,0o700)
    receipt = read_record(run/"receipt.json")
    require(sha(canonical(receipt)) == expected and receipt["grant"] == authorization
            and receipt["supplement"] == anchor and receipt["fixture"] == sha(synthetic()[0])
            and receipt["complete"] is True, "receipt mismatch")
    require(sha(canonical(read_record(run/"aggregate.json"))) == receipt["aggregate"], "output drift")
    return receipt


def supervise(root, anchor, authorization, drive, host_free, *, mode="normal", cancel=None):
    """Single-use per generated fixture. A synthetic token cannot grant data access."""
    require(mode in ("normal","stall","invalid","crash"), "invalid mode")
    require(root.parent == Path.home() and root.name.startswith("w3fixture-"), "fixture root")
    private(root,0o700)
    require(sha(LOCK.read_bytes()) == anchor, "anchor changed")
    expected_result = json.loads(LOCK.read_bytes())["expected_synthetic_output"]
    g = read_record(root/"grant.json")
    require(sha(canonical(g)) == authorization and g == (grant(root,anchor)|{"nonce":g["nonce"]})
            and len(g["nonce"]) == 32, "grant mismatch")
    require(len(list(Path("/proc/self/task").iterdir())) == 1, "single-thread parent required")
    run = root/"consumed"
    run.mkdir(mode=0o700)
    private(run,0o700)
    started = utc()
    child = None
    recv = send = None
    handlers = {}
    cancelled = False

    def interrupt(*_):
        nonlocal cancelled
        cancelled = True

    def checkpoint():
        if cancelled:
            raise InterruptedError("cancelled")

    try:
        for sig in (signal.SIGTERM,signal.SIGINT):
            handlers[sig] = signal.signal(sig,interrupt)
        _, anchors = synthetic()
        monitor = Monitor(root,drive,host_free)
        monitor.sample()
        recv,send = os.pipe()
        checkpoint()
        parent = os.getpid()
        child = os.fork()
        if child == 0:
            try:
                worker(root,send,mode,anchors,g["fixture"],parent)
            except BaseException:
                os._exit(21)
            os._exit(0)
        os.close(send)
        send = None
        missing_since = None
        while True:
            if cancel and cancel(child):
                interrupt()
            checkpoint()
            pid,status,usage = os.wait4(child,os.WNOHANG)
            if pid:
                child = None
                monitor.sample(usage.ru_maxrss*1024)
                require(status==0, "worker failed")
                break
            try:
                rss = counter(f"/proc/{child}/status","VmHWM:")*1024
            except (FileNotFoundError,StopIteration):
                # Linux can drop VmHWM just before the child becomes waitable.
                # Allow up to 10 ms only for wait4 to supply final high-water RSS.
                if missing_since is None:
                    missing_since = time.monotonic_ns()
                require(time.monotonic_ns()-missing_since < 10_000_000, "missing worker RSS")
                time.sleep(.0005)
                continue
            require(missing_since is None, "missing worker RSS")
            monitor.sample(rss)
            time.sleep(.005)
        checkpoint()
        buf = os.read(recv,4097)
        require(0 < len(buf) <= 4096, "invalid size")
        report = json.loads(buf)
        require(set(report) == {"V-R","V-N"} and canonical(report)==buf, "invalid projection")
        for row in report.values():
            require(set(row) == {"reference","original","difference","ci","lower","floor","status",
                                 "nonzero","halves","flags","power","advance"}
                    and row["advance"] is False and row["power"] == "unverified", "invalid report")
        require(sha(buf) == expected_result,
                "unexpected fixture result")
        create(run/"aggregate.json",buf)
        monitor.sample()
        receipt = dict(grant=authorization, supplement=anchor, fixture=g["fixture"], aggregate=sha(buf),
                       start=started, end=utc(), complete=True, stats=monitor.stats.copy(),
                       samples=monitor.samples, max_gap_ns=monitor.max_gap)
        raw = canonical(receipt)
        create(run/"receipt.json",raw)
        verify_receipt(root,sha(raw),anchor,authorization)
        monitor.sample()
        checkpoint()
        return sha(raw)
    except BaseException:
        for sig in handlers:
            signal.signal(sig,signal.SIG_IGN)
        if child:
            try:
                os.kill(child,signal.SIGKILL)
            except ProcessLookupError:
                pass
            os.waitpid(child,0)
        for name in ("receipt.json","aggregate.json"):
            (run/name).unlink(missing_ok=True)
        create(run/"failure.json",canonical(dict(complete=False, reason="synthetic_stop")))
        raise
    finally:
        for fd in (send,recv):
            if fd is not None:
                os.close(fd)
        for sig,handler in handlers.items():
            signal.signal(sig,handler)

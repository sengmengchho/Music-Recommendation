"""Only called by isolate.sh after kernel isolation. No private input options."""
import os
import sys
import time
import subprocess
import tempfile
from pathlib import Path

LOCK = "6ecc91c10744857714cbdacc2fc590cfde532d8985389edaa9e846a8902662e3"
HERE = Path("/project/experiments/rolling_r02a")

def require(ok):
    if not ok:
        raise RuntimeError("probe")

def startup():
    sentinel = sys.modules["sitecustomize"]
    require(sentinel.ready and sentinel.verify())
    require(Path("/project").is_mount() and Path("/var/tmp").is_mount())
    require(not any(Path("/project", name).exists() for name in ("data", "notebooks", "Tracking.md")))
    require(Path("/project/requirements.lock").stat().st_size > 0)
    try:
        with (HERE/"runner.py").open("ab"):
            raise RuntimeError("writable dependencies")
    except OSError as exc:
        require(exc.errno in (13, 30))
    return sentinel

def main():
    mode = sys.argv[1]
    sentinel = startup()
    require(sentinel.inventory == (0, 1, 2))
    if mode == "interrupt":
        # Both processes remain in the private PID namespace until parent death.
        sleeper = subprocess.Popen([sys.executable, "-I", "-B", "-c",
            "import pathlib,time; pathlib.Path('/var/tmp/ready').write_text('fixture'); time.sleep(45)"])
        sleeper.wait(timeout=50)
        raise RuntimeError("interruption absent")
    if mode == "child":
        print("isolated")
        return
    require(mode in ("check", "suite"))
    def timed(name, fn):
        start = time.monotonic()
        fn()
        print("CASE", name, "PASS", time.monotonic()-start, flush=True)

    def reject(extra, worker=False):
        args = [sys.executable, "-I", "-B"]
        if worker:
            args += [str(HERE/"worker.py"), "stress", "A-synthetic", str(extra), "0"*64]
        else:
            args += ["/probe.py", "child"]
        child = subprocess.run(args, pass_fds=(extra,), capture_output=True, timeout=15)
        require(child.returncode == 78 and b"startup isolation failed" in child.stderr)

    def unexpected():
        with tempfile.TemporaryFile(dir="/var/tmp") as f:
            reject(f.fileno())

    def unsealed():
        import ctypes
        fd = ctypes.CDLL(None).memfd_create(b"synthetic", 3)
        require(fd >= 0)
        try:
            os.fchmod(fd, 0o600)
            os.write(fd, b"artificial")
            reject(fd, True)
        finally:
            os.close(fd)

    def incomplete():
        child = subprocess.run([sys.executable, "-I", "-B", "/probe.py", "child"],
                               preexec_fn=lambda: os.close(0), capture_output=True, timeout=15)
        require(child.returncode == 78 and b"startup isolation failed" in child.stderr)

    timed("incomplete_stdio", incomplete)
    timed("unexpected_fd", unexpected)
    timed("unsealed_fd", unsealed)
    print("PASS startup sentinel, hidden canary, socket denial, public read-only mount", flush=True)
    os.umask(0o077)
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    started = time.monotonic()
    with tempfile.TemporaryDirectory(dir="/var/tmp") as folder:
        scratch = Path(folder)
        (scratch/"marker").write_bytes(b"scratch")
        require((scratch/"marker").read_bytes() == b"scratch")
        link = scratch/"alias"
        link.symlink_to(Path(Path("/denied").read_text().strip())/"artificial.parquet")
        require(not link.exists())
        child = subprocess.run([sys.executable, "-I", "-B", "/probe.py", "child"],
                               check=True, capture_output=True, timeout=15)
        require(child.stdout == b"isolated\n")
    require(not scratch.exists())
    print("CASE child_stdio_only PASS", time.monotonic()-started, flush=True)
    print("PASS scratch, alias denial and fresh child startup", flush=True)
    sys.path.insert(0, str(HERE))
    sys.path.insert(1, "/project")
    import runner
    import guard
    import a2
    require(len(runner.verify_lock(LOCK)["pins"]) == 86)
    a2.load_libs()
    require(sentinel.verify())
    print("PASS pinned supervisor, dependency imports and post-import denials", flush=True)
    with runner.isolated() as folder:
        def sealed():
            rows = a2.fixture()
            require(guard.run(guard.Monitor(Path(folder)), "route", {"fixture": rows}) == a2.route(rows))
        timed("sealed_worker", sealed)
        started = time.monotonic()
        mon = guard.Monitor(Path(folder))
        try:
            guard.run(mon, "stress", "cancel", cancel=lambda: guard.time.monotonic()-mon.t0 > .25)
        except ValueError as exc:
            require(str(exc) == "cancel")
        else:
            raise RuntimeError("worker survived")
    require(not Path(folder).exists())
    print("CASE worker_cancel_cleanup PASS", time.monotonic()-started, flush=True)
    print("PASS worker cancellation, group reap and cleanup", flush=True)
    if mode == "suite":
        # Run in a fresh supervisor so the probe's numerical imports do not affect it.
        subprocess.run([sys.executable, "-I", "-B", str(HERE/"runner.py"), "--synthetic", LOCK], check=True)

if __name__ == "__main__":
    main()

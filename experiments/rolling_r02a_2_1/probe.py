"""Only called by isolate.sh after kernel isolation. No private input options."""
import os
import sys
import json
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
    if mode == "child":
        print("isolated")
        return
    require(mode in ("check", "suite"))
    print("PASS startup sentinel, hidden canary, socket denial, public read-only mount", flush=True)
    os.umask(0o077)
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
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
        mon = guard.Monitor(Path(folder))
        try:
            guard.run(mon, "stress", "cancel", cancel=lambda: guard.time.monotonic()-mon.t0 > .25)
        except ValueError as exc:
            require(str(exc) == "cancel")
        else:
            raise RuntimeError("worker survived")
    require(not Path(folder).exists())
    print("PASS worker cancellation, group reap and cleanup", flush=True)
    if mode == "suite":
        # Run in a fresh supervisor so the probe's numerical imports do not affect it.
        subprocess.run([sys.executable, "-I", "-B", str(HERE/"runner.py"), "--synthetic", LOCK], check=True)

if __name__ == "__main__":
    main()

"""D02 supervisor. Default entry verifies public pins only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import signal
import subprocess
import sys
from time import monotonic, sleep

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
MANIFEST = ROOT / "configs/novel_discovery_d02_e01_execution.json"
D01 = ROOT / "configs/novel_discovery_d01_execution.json"
CONFIG = ROOT / "configs/novel_discovery_d01.json"
MODULE = "experiments.discovery_e01.runner"
GIB = 1 << 30


def digest(path):
    if path.resolve() != path or not path.is_file():
        raise PermissionError("Invalid pinned file")
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def inventory():
    from experiments.discovery_d02.runner import inventory as original
    files = set(original()) | {"configs/novel_discovery_d02_execution.json"}
    files.update(str(p.relative_to(ROOT)) for p in BASE.iterdir() if p.suffix in {".py", ".ps1"})
    files.update({"configs/novel_discovery_d01_execution.json",
                  "reports/phase06a/novel_discovery_experiment_registry.md",
                  "reports/phase06a/novel_discovery_reference_pairing_audit.md"})
    return sorted(files)


def verify(anchor):
    data = MANIFEST.read_bytes()
    if MANIFEST.resolve() != MANIFEST or hashlib.sha256(data).hexdigest() != anchor:
        raise ValueError("Invalid D02 manifest anchor")
    manifest = json.loads(data)
    for name, expected in manifest["files"].items():
        if Path(name).is_absolute() or ".." in Path(name).parts or digest(ROOT / name) != expected:
            raise ValueError("D02 dependency mismatch")
    if sorted(manifest["files"]) != inventory():
        raise ValueError("D02 coverage mismatch")
    if digest(D01) != "c53e547197ab8ee03ba32121191d40103ebf86726f4477346e56f59793d67ab3":
        raise ValueError("D01 anchor mismatch")
    previous = json.loads(D01.read_bytes())
    if not previous["files"].items() <= manifest["files"].items():
        raise ValueError("D01 dependencies changed")
    if (sys.version_info[:3] != (3, 12, 9) or digest(Path(sys.executable).resolve()) != previous["python_sha256"]
            or manifest["python_sha256"] != previous["python_sha256"]
            or digest(Path("/usr/lib/x86_64-linux-gnu/libseccomp.so.2").resolve()) != manifest["seccomp_sha256"]):
        raise ValueError("Runtime mismatch")
    from importlib.metadata import version
    for line in (ROOT / "requirements.lock").read_text().splitlines():
        if line.strip():
            name, required = line.split("==")
            if version(name) != required:
                raise ValueError("Dependency lock mismatch")
    config = json.loads(CONFIG.read_bytes())
    if manifest["private_sha256"] != config["private_sha256"]:
        raise ValueError("Private allowlist changed")
    original = ROOT / "configs/novel_discovery_d02_execution.json"
    if digest(original) != "4bc01baa42ecf9cab20f9ae42a5b38e2ddb004b838f66759d7e0e20ab60eeee7":
        raise ValueError("Original D02 anchor differs")
    baseline = json.loads(original.read_bytes())
    if (not baseline["files"].items() <= manifest["files"].items()
            or baseline["anchors"] != manifest["anchors"]):
        raise ValueError("Historical execution dependencies or reference anchors changed")
    return config, manifest


def counter(path, prefix):
    with open(path) as stream:
        return int(next(line.split()[1] for line in stream if line.startswith(prefix)))


def tree_rss(pid):
    try:
        base = Path(f"/proc/{pid}")
        children = set()
        for task in (base / "task").iterdir():
            children.update(map(int, (task / "children").read_text().split()))
        peak = counter(base / "status", "VmHWM:") * 1024
        return peak + sum(tree_rss(child) for child in children)
    except (FileNotFoundError, ProcessLookupError, StopIteration):
        if Path(f"/proc/{pid}").exists() and "State:\tZ" not in Path(f"/proc/{pid}/status").read_text():
            raise RuntimeError("Cannot verify worker resources")
        return 0


def scratch_bytes(directory):
    total = 0
    for entry in directory.rglob("*"):
        if entry.is_symlink():
            raise PermissionError("Redirected scratch")
        info = entry.stat()
        total += max(info.st_size, info.st_blocks * 512)
    return total


def enforce(elapsed, peak, available, scratch, linux_free, host_free, swap):
    if (elapsed >= 900 or peak > min(2 * GIB, available // 2) or scratch > GIB
            or min(linux_free, host_free) < 8 * GIB or swap != 0):
        raise RuntimeError("Comparison resource ceiling breached")


def supervise(command, directory, host, host_free):
    start = monotonic()
    available = counter("/proc/meminfo", "MemAvailable:") * 1024
    initial = counter("/proc/vmstat", "pswpout ")
    peak = scratch = 0
    if (directory.resolve() != directory or directory.stat().st_uid != os.getuid()
            or directory.stat().st_mode & 0o777 != 0o700 or any(directory.iterdir())):
        raise PermissionError("Fresh private directory required")
    output = directory / "pending.json"
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1",
               NUMEXPR_NUM_THREADS="1", ARROW_NUM_THREADS="1")
    enforce(0, 0, available, scratch_bytes(directory), shutil.disk_usage(directory).free,
            min(host_free, shutil.disk_usage(host).free), 0)
    fd = os.open(output, os.O_WRONLY | os.O_EXCL | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stream,
                                       stderr=subprocess.DEVNULL, start_new_session=True, env=env,
                                       cwd=ROOT, close_fds=True)
            try:
                while True:
                    code = process.poll()
                    worker_peak = (tree_rss(process.pid) if code is None else
                                   resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss * 1024)
                    peak = max(peak, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 + worker_peak)
                    scratch = max(scratch, scratch_bytes(directory))
                    enforce(monotonic() - start, peak, available, scratch, shutil.disk_usage(directory).free,
                            shutil.disk_usage(host).free, counter("/proc/vmstat", "pswpout ") - initial)
                    if code is not None:
                        if code:
                            raise RuntimeError(f"Worker stopped with status {code}")
                        break
                    sleep(.05)
            finally:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
        payload = json.loads(output.read_bytes())
        if not payload.get("complete"):
            raise ValueError("Incomplete worker evidence")
        if output.stat().st_mode & 0o777 != 0o600:
            raise PermissionError("Invalid evidence permissions")
        fingerprint = digest(output)
        output.rename(directory / "evidence.json")
        return dict(evidence_sha256=fingerprint, peak_tree_bytes=peak, peak_scratch_bytes=scratch, elapsed=monotonic() - start)
    except BaseException:
        output.unlink(missing_ok=True)
        raise


def worker(anchor):
    from experiments.discovery_d02.isolation import Inputs, restrict
    restrict()
    config, manifest = verify(anchor)
    from experiments.discovery_d02.inputs import NEEDED, decode, artist_credits
    from experiments.discovery_d02.comparison import summarize
    from .comparison import evaluate
    from .evidence import movement, private_payload
    from threadpoolctl import threadpool_info, threadpool_limits
    import pyarrow as pa
    import encodings.cp437, encodings.latin_1  # NPZ codecs must load before filesystem lockdown.
    resource.setrlimit(resource.RLIMIT_FSIZE, (GIB, GIB))
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    with threadpool_limits(limits=1):
        if (any(pool["num_threads"] != 1 for pool in threadpool_info())
                or pa.cpu_count() != 1 or pa.io_thread_count() != 1):
            raise RuntimeError("Numerical thread limit")
        inputs = Inputs(Path.home() / ".local/share/music_recommendation/phase03", config["private_sha256"], NEEDED)
        restrict(decoding=True)
        records, sources, policy, plays, catalog = decode(inputs, config["private_sha256"])
        rows, reach, proof = evaluate(records, sources, policy, config, manifest["anchors"])
        wanted = {item for modes in rows.values() for entries in modes.values()
                  for ranking, _ in entries for item in ranking.items}
        result = summarize(records, rows, plays, artist_credits(catalog, wanted))
        result.update(source_attribution=reach, rank_changes=movement(records, rows))
        evidence = private_payload(records, rows, proof, result, anchor)
        print(json.dumps(evidence,
                         allow_nan=False, default=lambda value: value.item()))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest-sha", required=True)
    parser.add_argument("--host-drive")
    parser.add_argument("--host-free", type=int)
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if not args.live and not args.worker:
        config, manifest = verify(args.manifest_sha)
        print("D02 public pins verified", len(manifest["files"]), len(config["private_sha256"]))
        return
    # The external owner decision is a separate launch record, absent during preparation.
    gate = ROOT / "reports/phase06a/novel_discovery_d02_e01_live_approval.json"
    if gate.resolve() != gate or not gate.is_file() or json.loads(gate.read_bytes()) != {
        "decision": "owner_authorized_single_d02", "execution_sha256": args.manifest_sha
    }:
        raise PermissionError("D02 live approval missing")
    directory = Path.home() / ".local/share/music_recommendation/phase06a/p06a5-d02-e01-v1"
    if args.worker:
        parent_args = Path(f"/proc/{os.getppid()}/cmdline").read_bytes().split(b"\0")
        if (os.getpgrp() != os.getpid() or MODULE.encode() not in parent_args or b"--live" not in parent_args
                or Path("/proc/self/fd/1").resolve() != directory / "pending.json"):
            raise PermissionError("Isolated worker required")
        worker(args.manifest_sha)
        return
    verify(args.manifest_sha)
    if args.host_drive not in tuple("abcdefghijklmnopqrstuvwxyz") or args.host_free is None:
        raise ValueError("Use the registered Windows launcher")
    directory.mkdir(mode=0o700)
    command = [sys.executable, "-B", "-m", MODULE, "--worker", "--manifest-sha", args.manifest_sha]
    print(supervise(command, directory, Path("/mnt") / args.host_drive, args.host_free))


if __name__ == "__main__":
    main()

"""Hash-only D01 preflight. No validation reader, model execution or live mode."""

import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import resource
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
CONFIG = "configs/novel_discovery_d01.json"
MANIFEST = "configs/novel_discovery_d01_execution.json"
REFERENCES = (
    "reports/phase05_model_comparison.json", "reports/phase06_evaluation_lock.json",
    "reports/phase06_hybrid_validation.json", "reports/phase06a/evaluation_plan.md",
    "reports/phase06a/novel_discovery_improvement_plan.md",
    "reports/phase06a/hybrid_retrieval_diagnostics.json",
    "reports/phase06a/hybrid_h02_results.json", "reports/phase06a/hybrid_h03_results.json",
    "reports/phase06a/hybrid_h04_results.json",
)


def fingerprint(path):
    if path.resolve() != path or not path.is_file():
        raise ValueError("Missing or redirected dependency")
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def inventory(root):
    paths = {CONFIG, "requirements.lock", *REFERENCES}
    for directory in ("src", "scripts", "tests"):
        paths.update(path.relative_to(root).as_posix() for path in (root / directory).rglob("*.py"))
    paths.update(path.relative_to(root).as_posix() for path in (root / "configs").glob("*.yaml"))
    paths.update(path.relative_to(root).as_posix() for path in (root / "configs").glob("hybrid*.json"))
    for name in ("pyproject.toml", "pytest.ini", "setup.cfg", "conftest.py"):
        if (root / name).exists():
            paths.add(name)
    return sorted(paths)


def verify_pins(root, expected):
    if set(expected) != set(inventory(root)):
        raise ValueError("Incomplete execution coverage")
    for name, digest in expected.items():
        if fingerprint(root / name) != digest:
            raise ValueError(f"Changed dependency {name}")


def reject_test(event, args):
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        name = Path(os.fsdecode(args[0])).name
        if name in ("test.parquet", "test_queries.parquet", "test_relevance.parquet") or name.startswith("phase06_test"):
            raise PermissionError("Historical evaluation disabled")


def check_budget(limits, available, rss, windows_free, linux_free, scratch, swap_delta):
    if (rss > min(available // 2, limits["rss_bytes"])
            or min(windows_free, linux_free) < limits["free_bytes"]
            or scratch > limits["private_bytes"] or swap_delta != 0):
        raise RuntimeError("D01 resource limit exceeded")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest-sha", required=True)
    parser.add_argument("--host-free-bytes", type=int, required=True)
    args = parser.parse_args()
    sys.addaudithook(reject_test)
    available = int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))) * 1024
    initial_swap = int(next(line.split()[1] for line in Path("/proc/vmstat").read_text().splitlines()
                            if line.startswith("pswpout ")))
    if fingerprint(ROOT / MANIFEST) != args.manifest_sha:
        raise ValueError("Manifest anchor changed")
    pins = json.loads((ROOT / MANIFEST).read_bytes())
    if fingerprint(Path(sys.executable).resolve()) != pins["python_sha256"]:
        raise ValueError("Python fingerprint mismatch")
    verify_pins(ROOT, pins["files"])
    from scripts.hybrid_h01 import swap_out
    from scripts.verify_phase06 import verify_environment, verify_deployment
    import pyarrow as pa
    from threadpoolctl import threadpool_info, threadpool_limits

    config = json.loads((ROOT / CONFIG).read_bytes())
    storage = Path.home() / ".local/share/music_recommendation"
    free = shutil.disk_usage(storage).free

    def checkpoint():
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        check_budget(config["limits"], available, rss, args.host_free_bytes, free, 0, swap_out() - initial_swap)
        return rss

    checkpoint()
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    with threadpool_limits(limits=1):
        if any(pool["num_threads"] != 1 for pool in threadpool_info()) or (pa.cpu_count(), pa.io_thread_count()) != (1, 1):
            raise RuntimeError("Thread limit exceeded")
        verify_environment()
        parent, deployment = verify_deployment()
        inputs = config["private_sha256"]
        if not deployment["dependency_sha256"].items() <= inputs.items():
            raise ValueError("Deployment dependencies missing")
        for name, digest in inputs.items():
            path = parent / name
            if not path.is_relative_to(parent) or fingerprint(path) != digest:
                raise ValueError("Private dependency mismatch")
            checkpoint()
    print(json.dumps(dict(public=len(pins["files"]), private=len(inputs), available=available,
                          rss=checkpoint(), host_free=args.host_free_bytes, wsl_free=free,
                          swap_delta=swap_out() - initial_swap)))


if __name__ == "__main__":
    main()

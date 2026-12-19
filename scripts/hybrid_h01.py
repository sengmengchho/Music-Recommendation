"""P06A4-H01 validation-only parity and retrieval diagnostics."""

import argparse
import json
import os
from pathlib import Path
import resource
import shutil
import signal
import stat
import sys
from time import monotonic
from unittest.mock import patch

import numpy as np
import pyarrow.parquet as pq
from threadpoolctl import threadpool_info, threadpool_limits

from scripts.verify_phase06 import verify_deployment, verify_environment
from src.config import PROJECT_ROOT
from src.evaluation.benchmark import PROTOCOLS, benchmark, validation_queries
from src.evaluation.hybrid_h01 import collect, collect_strata, diagnose, empty_totals, summaries
from src.evaluation.hybrid_validation import assert_common_denominators, build_fusion, load_sources
from src.models.bundle import feature
from src.models.hybrid import SOURCES, retrieve_head
from src.models.verification import assert_same_ranking
from src.preprocessing.clean import sha256
from src.preprocessing.finalize import read_json


CONFIG = PROJECT_ROOT / "configs/hybrid_h01.json"
REGISTERED_SHA = "a5fa3a58e2f68c7371c8274162bcc14570fe033e8761a9f5200dac3fd307aabb"
VALIDATION_FILES = {"validation_queries.parquet", "validation_relevance.parquet"}
FORBIDDEN = {"test.parquet", "test_queries.parquet", "test_relevance.parquet",
             "phase06_test_evaluation.json"}


def guard_historical_test(event, arguments):
    if event == "open" and isinstance(arguments[0], (str, bytes, os.PathLike)):
        if Path(os.fsdecode(os.fspath(arguments[0]))).name in FORBIDDEN:
            raise PermissionError("Historical test access is disabled for H01")


def read_validation_only(path, manifest):
    expected_paths = {path / "evaluation" / name for name in VALIDATION_FILES}
    read_table = pq.read_table

    def guarded_read(source, *args, **kwargs):
        path = Path(source)
        if path not in expected_paths or path.resolve() != path:
            raise PermissionError("Only the two registered validation Parquets are permitted")
        return read_table(source, *args, **kwargs)

    with patch.object(pq, "read_table", guarded_read):
        return validation_queries(path, manifest)


def meminfo(label):
    return int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                    if line.startswith(label + ":"))) * 1024


def swap_out():
    return int(next(line.split()[1] for line in Path("/proc/vmstat").read_text().splitlines()
                    if line.startswith("pswpout ")))


class Budget:
    def __init__(self, limits, root, host_free_bytes):
        self.start = monotonic()
        self.swap = swap_out()
        self.mem_available = meminfo("MemAvailable")
        self.rss_cap = min(limits["rss_bytes"], self.mem_available // 2)
        self.limits = limits
        self.root = root
        self.host_free_bytes = host_free_bytes
        self.wsl_free_bytes = shutil.disk_usage(root.parent).free
        if min(self.wsl_free_bytes, host_free_bytes) < limits["free_bytes_per_volume"]:
            raise RuntimeError("Required WSL or Windows backing-volume free space unavailable")
        signal.signal(signal.SIGALRM, self.timeout)
        signal.alarm(limits["seconds"])
        resource.setrlimit(resource.RLIMIT_FSIZE, (limits["scratch_bytes"], limits["scratch_bytes"]))
        self.check()

    def timeout(self, signum, frame):
        raise TimeoutError("H01 registered time ceiling reached")

    def check(self):
        if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 > self.rss_cap:
            raise RuntimeError("H01 peak process RSS ceiling exceeded")
        if swap_out() != self.swap:
            raise RuntimeError("WSL swap-out counter increased during H01")
        if monotonic() - self.start >= self.limits["seconds"]:
            raise TimeoutError("H01 registered time ceiling reached")

    def evidence(self):
        self.check()
        return {
            "duration_seconds": round(monotonic() - self.start, 3),
            "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "rss_limit_bytes": self.rss_cap, "launch_wsl_memory_available_bytes": self.mem_available,
            "launch_wsl_free_bytes": self.wsl_free_bytes, "launch_windows_host_free_bytes": self.host_free_bytes,
            "swap_out_pages_delta": swap_out() - self.swap, "blas_openmp_threads": 1,
        }


def check_private(directory):
    info = directory.stat()
    if directory.resolve() != directory or not directory.is_dir() or info.st_uid != os.getuid() or (
        stat.S_IMODE(info.st_mode) != 0o700
    ):
        raise PermissionError("H01 output requires an owner-only, nonredirected WSL directory")


def verified_replays(frozen, stand, replay):
    reference, diagnostics = replay()
    assert_same_ranking(frozen, reference)
    assert_common_denominators(reference, stand)
    print(f"Frozen reference parity matched {reference['ranking_sha256']}", flush=True)
    arms = {}
    for i, source in enumerate(SOURCES):
        scores, retrieval = replay(i)
        assert_common_denominators(scores, stand)
        arms[source] = {"ranking_aggregates": scores["protocols"], "retrieval": retrieval}
    return reference, diagnostics, arms


def run(spec, parent, deployment, budget):
    features = parent / "features-v1"
    manifest = read_json(features / "manifest.json")
    lock = read_json(PROJECT_ROOT / "reports/phase06_evaluation_lock.json")
    frozen = read_json(PROJECT_ROOT / "reports/phase06_hybrid_validation.json")["selected_validation"]
    stand = read_json(PROJECT_ROOT / "reports/phase05_model_comparison.json")
    config = deployment["configuration"]
    if (lock["upstream_sha256"] != spec["upstream_sha256"]
            or lock["standalone_manifests_sha256"] != spec["standalone_manifests_sha256"]
            or config["parameters"]["short_history_max"] != spec["short_history_max"]
            or tuple(spec["sources"]) != SOURCES or tuple(spec["protocols"]) != PROTOCOLS
            or set(spec["validation_input_sha256"]) != VALIDATION_FILES
            or any(manifest["files"]["evaluation"][f] != d for f, d in spec["validation_input_sha256"].items())
            or frozen["ranking_sha256"] != spec["ranking_sha256"]
            or lock["evaluation"]["k"] != spec["cutoffs"]):
        raise ValueError("Frozen policies differ from registered H01 configuration")
    recording_index = feature(features, manifest, "mappings", "items.parquet")
    queries = read_validation_only(features, manifest)
    warm_indices = [q.listener for q in queries if q.listener >= 0]
    if len(set(warm_indices)) != len(warm_indices):
        raise ValueError("Warm support requires one query per distinct listener")
    for mode in PROTOCOLS:
        counts = [len(getattr(q, mode)) for q in queries if q.listener >= 0]
        if sum(n > 0 for n in counts) < spec["support_floor"][0] or sum(counts) < spec["support_floor"][1]:
            raise ValueError("Paired warm listener or unique positive-pair support fell below its floor")
    sources, policy = load_sources(parent / "models-v1", features, manifest)
    als_trained_items = np.empty(sources[-1].items.shape[0], dtype=bool)
    for start in range(0, len(als_trained_items), 50_000):
        block = sources[-1].items[start:start + 50_000]
        als_trained_items[start:start + len(block)] = np.any(block != 0, axis=1)
    fusion, cap = build_fusion(config["parameters"], config["candidate_limit_per_source"])
    if cap != spec["head_limit"]:
        raise ValueError("Frozen candidate size changed")
    ks, cache = spec["cutoffs"], {}
    empty = retrieve_head(None, cap)

    def replay(drop=None):
        totals = empty_totals()

        def rank(query, mode, k):
            budget.check()
            key = id(query)
            if key not in cache:
                if drop is not None:
                    raise ValueError("Ablations require completed reference parity first")
                cache[key] = collect(query, sources, cap, als_trained_items)
            heads_by_mode, evidence_by_mode = cache[key]
            heads, evidence = list(heads_by_mode[mode]), list(evidence_by_mode[mode])
            if drop is not None:
                heads[drop] = empty
                evidence[drop] = (set(), set(), 0, 0, 0)
            scores = fusion.score(heads, len(query.history), len(policy.popularity_order))
            result = policy.rank(scores, k, exclude=query.history if mode == "novel" else ())
            if len(set(result.items)) != len(result.items) or (
                    mode == "novel" and np.isin(result.items, query.history).any()):
                raise ValueError("Ranking violates the registered candidate policy")
            values = diagnose(query, mode, heads, evidence, scores, result, ks)
            collect_strata(totals, query, mode, values, evidence, spec["short_history_max"])
            return result

        result = benchmark(None, queries, policy, ks, rank_query=rank)
        # Timings from the instrumented replay include diagnostics and are not inference latency.
        del result["latency_ms_both_protocols"]
        return result, summaries(totals, ks)

    reference, diagnostics, arms = verified_replays(frozen, stand, replay)
    return {
        "status": "completed", "registered_config_sha256": REGISTERED_SHA,
        "validation_input_sha256": spec["validation_input_sha256"],
        "recording_index_sha256": manifest["files"]["mappings"][recording_index.name],
        "approved_artifacts": spec["upstream_sha256"], "standalone_manifest_sha256": spec["standalone_manifests_sha256"],
        "verified_deployment_sha256": spec["deployment_sha256"],
        "parity": {"ranked_ids_order_and_native_boundary": True, "protocol_aggregates": True,
                   "paired_denominators_against_all_frozen_standalones": True},
        "reference": reference, "retrieval": diagnostics, "ablations": arms,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-free-bytes", type=int, required=True)
    args = parser.parse_args()
    sys.addaudithook(guard_historical_test)
    if sha256(CONFIG) != REGISTERED_SHA:
        raise ValueError("H01 registration fingerprint changed")
    spec = read_json(CONFIG)
    root = Path(spec["artifact_directory"]).expanduser()
    if root.exists() or root.is_symlink() or root.is_relative_to(PROJECT_ROOT):
        raise ValueError("Preserve existing runs and use approved private WSL storage")
    check_private(root.parent)
    budget = Budget(spec["ceilings"], root, args.host_free_bytes)
    if any(sha256(PROJECT_ROOT / name) != digest for name, digest in spec["public_sha256"].items()):
        raise ValueError("A registered public input fingerprint changed")
    verify_environment()
    parent, deployment = verify_deployment()
    if sha256(parent / "deployment-v1/manifest.json") != spec["deployment_sha256"]:
        raise ValueError("Deployment fingerprint differs from H01 registry")
    with threadpool_limits(limits=1):
        if any(info["num_threads"] != 1 for info in threadpool_info()):
            raise ValueError("A numerical thread pool exceeds the registered limit")
        result = run(spec, parent, deployment, budget)
    result["resources"] = budget.evidence()
    # Output only after all run gates pass; permissions are applied at creation.
    result["resources"]["private_output_bytes"] = 0
    while True:
        payload = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
        if len(payload) == result["resources"]["private_output_bytes"]:
            break
        result["resources"]["private_output_bytes"] = len(payload)
    if len(payload) > spec["ceilings"]["scratch_bytes"]:
        raise RuntimeError("H01 output exceeds storage ceiling")
    budget.check()
    root.mkdir(mode=0o700)
    check_private(root)
    path = root / "aggregate.json"
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), "wb") as handle:
        handle.write(payload)
    signal.alarm(0)
    print(f"H01 aggregate SHA-256 {sha256(path)}", flush=True)


if __name__ == "__main__":
    main()

"""One isolated frozen-policy service process, with no validation or test inputs."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import sys
from time import perf_counter_ns

import pyarrow as pa
from scipy import sparse
from threadpoolctl import threadpool_info, threadpool_limits

from scripts.hybrid_h01 import check_private, guard_historical_test
from src.evaluation.benchmark import Query
from src.evaluation.hybrid_h02_serving import (
    Service, check_counts, digest, execute, request_sequence, serialized,
)
from src.evaluation.hybrid_validation import _rank, build_fusion, get_heads, load_sources
from src.models.bundle import feature
from src.preprocessing.finalize import read_json


def write_private(path, value):
    payload = json.dumps(value, separators=(",", ":"), allow_nan=False).encode()
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), "wb") as stream:
        stream.write(payload)


def command():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path)
    parser.add_argument("--arm", type=int, required=True)
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--block", type=int, required=True)
    parser.add_argument("--spawn-ns", type=int, required=True)
    return parser.parse_args()


def load(args, spec):
    features = args.model_root / "features-v1"
    manifest = read_json(features / "manifest.json")
    t = perf_counter_ns()
    fusion, frozen_cap = build_fusion(spec["frozen_policy"]["parameters"],
                                      spec["frozen_policy"]["candidate_limit_per_source"])
    if [frozen_cap, 512] != spec["arms"] or args.arm not in spec["arms"]:
        raise ValueError("Unregistered serving policy")
    scorers, ranker = load_sources(args.model_root / "models-v1", features, manifest)
    counts = sparse.load_npz(feature(features, manifest, "interactions", "play_counts.npz"))
    service = Service(scorers, ranker, fusion, counts, args.arm, spec["k"], spec["cache_max_entries"])
    load_ns = perf_counter_ns() - t
    return service, load_ns


def make_fixtures(service, spec):
    indices = sorted((i for i in range(service.histories.shape[0]) if len(service.history(i))),
                     key=lambda i: (sha256(f"{spec['warm_seed']}:{i}".encode()).digest(), i))
    warm = indices[:spec["warm_keys"]]
    if len(warm) != spec["warm_keys"]:
        raise ValueError("Insufficient training warm fixtures")
    reference = []
    for listener in [-1, *warm]:
        q = Query(listener, service.history(listener), frozenset(), frozenset(), 0)
        heads = get_heads(q, service.scorers, service.limit, len(service.policy.popularity_order))
        for mode in spec["protocols"]:
            rank = _rank(service.fusion, service.limit, service.policy, q, mode, service.k, heads)
            reference.append([listener, mode, digest(serialized(rank))])
    return {"warm": warm, "reference": reference}


def current_rss_kib():
    return next(int(line.split()[1]) for line in Path("/proc/self/status").read_text().splitlines()
                if line.startswith("VmRSS:"))


def measured(service, spec, args, fixtures, preflight=False):
    name = args.scenario
    modes = spec["protocols"]
    expected = {(i, m): token for i, m, token in fixtures["reference"]}
    warm = fixtures["warm"]
    if name == "cold_start":
        keys = [(-1, modes[args.block % len(modes)])]
        warmup = []
        cached, concurrency = False, 1
    else:
        cached = "cache_hit" in name
        concurrency = spec["scenarios"][name]
        listeners = [-1] if name == "cold_cache_hit_seq" else warm
        keys = request_sequence(listeners, modes, 8 if preflight else spec["measured_per_restart"])
        warmup = request_sequence(listeners, modes, spec["warmup_count"])
    if warmup:
        execute(service, warmup, cached, concurrency, expected)
    rss_before = current_rss_kib()
    print(json.dumps({"phase": "measurement_begin"}), flush=True)
    samples, wall_ns = execute(service, keys, cached, concurrency, expected)
    print(json.dumps({"phase": "measurement_end"}), flush=True)
    rss_after = current_rss_kib()
    per_mode = check_counts(samples, len(keys), modes, cached, name != "cold_start")
    cache_payload_bytes = sum(len(x) for x in service.cache.values())
    cache_shallow_bytes = sys.getsizeof(service.cache) + sum(
        sys.getsizeof(k) + sys.getsizeof(v) for k, v in service.cache.items())
    return {
        "scenario": name, "sequence_sha256": digest(json.dumps(keys, separators=(",", ":")).encode()),
        "warmup_sha256": digest(json.dumps(warmup, separators=(",", ":")).encode()), "count": len(samples),
        "planned": len(keys), "incomplete": 0, "errors": 0,
        "protocol_counts": per_mode, "samples": samples, "wall_ns": wall_ns,
        "measurement_boundary_service_rss_kib": [rss_before, rss_after],
        "cache_entries": len(service.cache), "cache_payload_bytes": cache_payload_bytes,
        "cache_shallow_container_bytes": cache_shallow_bytes,
        "cache_hits": sum(row[2] for row in samples), "cache_misses": sum(not row[2] for row in samples),
    }


def main():
    args = command()
    spec = read_json(args.config)
    check_private(args.output.parent)
    sys.addaudithook(guard_historical_test)
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    with threadpool_limits(limits=1):
        pools = [dict(prefix=x["prefix"], version=x["version"], threads=x["num_threads"])
                 for x in threadpool_info()]
        if any(x["threads"] != 1 for x in pools):
            raise ValueError("Unregistered numerical thread count")
        service, load_ns = load(args, spec)
        if args.scenario == "preflight":
            fixtures = make_fixtures(service, spec)
        else:
            check_private(args.fixtures.parent)
            fixtures = read_json(args.fixtures)[str(args.arm)]
        ready_ns = perf_counter_ns() - args.spawn_ns
        if args.scenario == "preflight":
            results = []
            for name in ("cold_start", *spec["scenarios"]):
                args.scenario = name
                service.cache.clear()
                results.append(measured(service, spec, args, fixtures, preflight=True))
            data = {"fixtures": fixtures, "scenarios": results}
        else:
            data = measured(service, spec, args, fixtures)
        data.update(arm=args.arm, block=args.block, load_ns=load_ns, startup_ns=ready_ns, pools=pools,
                    service_high_water_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    affinity=sorted(os.sched_getaffinity(0)), arrow_version=pa.__version__)
        write_private(args.output, data)


if __name__ == "__main__":
    main()

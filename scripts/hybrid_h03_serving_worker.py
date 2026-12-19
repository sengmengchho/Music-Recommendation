"""One H03 serving worker. Request mechanics and timings are inherited from H02."""

import argparse
import os
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import resource
import sys
from time import perf_counter_ns

import numpy as np
import pyarrow as pa
from scipy import sparse
from threadpoolctl import threadpool_info, threadpool_limits

from scripts.hybrid_h01 import check_private, guard_historical_test
from scripts.hybrid_h02_serving_worker import measured, write_private
from src.evaluation.benchmark import Query
from src.evaluation.hybrid_h02_serving import Service, digest, serialized
from src.evaluation.hybrid_h03 import weighted_rrf
from src.evaluation.hybrid_validation import _rank, build_fusion, get_heads, load_sources
from src.models.bundle import feature
from src.preprocessing.finalize import read_json


class RRF:
    def __init__(self, frozen, constant):
        self.frozen, self.constant = frozen, constant

    def score(self, heads, history_size, size):
        return weighted_rrf(heads, self.frozen, history_size, size, self.constant)


def reference_rrf(frozen, heads, history_size, size, constant):
    weights = frozen.active_weights(heads, history_size)
    if weights is None:
        return None
    sparse_scores = defaultdict(float)
    for head, weight in zip(heads, weights, strict=True):
        if weight:
            for rank, item in enumerate(head.indices, 1):
                sparse_scores[item] += float(weight) * ((constant + 1) / (constant + rank))
    values = np.full(size, -np.inf, dtype=np.float64)
    for item, score in sparse_scores.items():
        values[item] = score
    return values


def make_fixtures(service, frozen, spec, arm):
    warm = sorted((i for i in range(service.histories.shape[0]) if len(service.history(i))),
                  key=lambda i: (sha256(f"{spec['warm_seed']}:{i}".encode()).digest(), i))[:spec["warm_keys"]]
    if len(warm) != spec["warm_keys"]:
        raise ValueError("Insufficient training-only warm fixtures")
    reference = []
    size = len(service.policy.popularity_order)
    for listener in [-1, *warm]:
        q = Query(listener, service.history(listener), frozenset(), frozenset(), 0)
        by_mode = get_heads(q, service.scorers, service.limit, size)
        for mode in spec["protocols"]:
            if arm == "minmax256":
                rank = _rank(frozen, service.limit, service.policy, q, mode, service.k, by_mode)
            else:
                scores = reference_rrf(frozen, by_mode[mode], len(q.history), size, spec["rrf_constant"])
                rank = service.policy.rank(scores, service.k, exclude=q.history if mode == "novel" else ())
            reference.append([listener, mode, digest(serialized(rank))])
    return {"warm": warm, "reference": reference}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("config", "model-root", "output", "fixtures"):
        parser.add_argument("--" + name, type=Path, required=name != "fixtures")
    parser.add_argument("--arm", required=True)
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--block", type=int, required=True)
    parser.add_argument("--spawn-ns", type=int, required=True)
    args = parser.parse_args()
    sys.addaudithook(guard_historical_test)
    spec = read_json(args.config)
    check_private(args.output.parent)
    if args.arm not in spec["arms"] or spec["arms"] != ["minmax256", "rrf60_256"]:
        raise ValueError("Unregistered H03 serving arm")
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    with threadpool_limits(limits=1):
        pools = [dict(prefix=x["prefix"], version=x["version"], threads=x["num_threads"])
                 for x in threadpool_info()]
        if any(x["threads"] != 1 for x in pools):
            raise ValueError("Unregistered numerical thread count")
        features = args.model_root / "features-v1"
        manifest = read_json(features / "manifest.json")
        start = perf_counter_ns()
        policy = spec["frozen_policy"]
        frozen, cap = build_fusion(policy["parameters"], policy["candidate_limit_per_source"])
        if cap != spec["head_limit"] or cap != 256 or frozen.normalizer != "minmax" or spec["rrf_constant"] != 60:
            raise ValueError("Registered policy contrast changed")
        scorers, ranker = load_sources(args.model_root / "models-v1", features, manifest)
        histories = sparse.load_npz(feature(features, manifest, "interactions", "play_counts.npz"))
        fusion = frozen if args.arm == "minmax256" else RRF(frozen, spec["rrf_constant"])
        service = Service(scorers, ranker, fusion, histories, cap, spec["k"], spec["cache_max_entries"])
        load_ns = perf_counter_ns() - start
        preflight = args.scenario == "preflight"
        if preflight:
            fixtures = make_fixtures(service, frozen, spec, args.arm)
        else:
            check_private(args.fixtures.parent)
            fixtures = read_json(args.fixtures)[args.arm]
        ready_ns = perf_counter_ns() - args.spawn_ns
        if preflight:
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

"""Fit no component models; select the Phase 06 fusion policy on validation."""

import json
from pathlib import Path
import resource
import sys
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from threadpoolctl import threadpool_limits

from scripts.compare_preprocessing import _publish
from src.evaluation.benchmark import benchmark, selection_score, validation_queries
from src.evaluation.hybrid_validation import (
    BASELINE, HYBRID_CONFIG, PAYLOAD, approved_inputs, assert_common_denominators, build_fusion,
    cache_heads, cached_ranker, live_ranker, load_sources,
)
from src.models.hybrid import SOURCES
from src.models.verification import assert_same_ranking
from src.preprocessing.clean import sha256
from src.preprocessing.contract import atomic_run, write_json


def main():
    start = monotonic()
    configs, settings, features, root, frozen, _, _, baseline = approved_inputs()
    if settings["version"] != 1 or settings["selection"] != {
        "protocol": "repeat_allowed", "metric": "ndcg", "k": 10, "population": "eligible_queries",
        "tie_break": "configuration_order",
    }:
        raise ValueError("Invalid locked validation selection rule")
    trials = settings["trials"]
    if len({trial["name"] for trial in trials}) != len(trials) or not any(
        trial.get("short_weights") is not None for trial in trials
    ) or not any(trial.get("short_weights") is None for trial in trials):
        raise ValueError("Expected distinct fixed and adaptive trials")
    cap = settings["candidate_limit"]
    queries = validation_queries(features, frozen)
    ks = configs["evaluation"]["ranking"]["k_values"]
    sources, ranking = load_sources(root, features, frozen)
    evidence = []
    with threadpool_limits(1, "blas"):
        cache, retrieval_seconds, cache_bytes = cache_heads(queries, sources, cap, len(ranking.popularity_order))
        for params in trials:
            fusion, limit = build_fusion(params, cap)
            started = monotonic()
            metrics = benchmark(None, queries, ranking, ks, rank_query=cached_ranker(fusion, limit, ranking, cache))
            assert_common_denominators(metrics, baseline)
            trial = {"parameters": params, "effective_candidate_limit": limit,
                     "selection_ndcg_at_10": selection_score(metrics), "validation": metrics,
                     "cached_evaluation_seconds": round(monotonic() - started, 2),
                     "warm_short_history_queries": sum(
                         0 < len(query.history) <= fusion.short_history_max for query in queries if query.listener >= 0
                     ) if fusion.short_weights is not None else None}
            evidence.append(trial)
            print(f"{params['name']}: validation NDCG@10 {trial['selection_ndcg_at_10']:.6f}", flush=True)
        best = max(evidence, key=lambda trial: trial["selection_ndcg_at_10"])
        fusion, limit = build_fusion(best["parameters"], cap)
        selected = benchmark(None, queries, ranking, ks, rank_query=live_ranker(fusion, limit, ranking, sources))
        assert_same_ranking(best["validation"], selected)
    cold_baselines = {
        trial["configuration"]["score"]: {
            mode: trial["validation"]["protocols"][mode]["cold"] for mode in ("repeat_allowed", "novel")
        } for trial in baseline["models"]["popularity"]["trials"]
    }
    payload = {
        "version": 1, "fit_split": "frozen_train_components", "selection_split": "validation",
        "test_scoring": "frozen", "candidate_universe": "full_eligible_training_catalog",
        "seed": settings["seed"], "component_order": list(SOURCES),
        "hybrid_config_sha256": sha256(HYBRID_CONFIG),
        "standalone_baseline_sha256": sha256(BASELINE),
        "standalone_manifest_sha256": settings["approved_standalone_manifest_sha256"],
        "selection": settings["selection"], "selected_parameters": best["parameters"],
        "effective_candidate_limit": limit, "selected_validation": selected,
        "trials": evidence, "archived_cold_popularity_comparison": cold_baselines,
        "retrieval_cache_seconds": retrieval_seconds, "retrieval_head_array_bytes": cache_bytes,
        "elapsed_seconds": round(monotonic() - start, 2),
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }
    with atomic_run(root.parent / "hybrid-v1") as output:
        write_json(output / "manifest.json", payload)
    _publish(PAYLOAD, json.dumps(payload, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()

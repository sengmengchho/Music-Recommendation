"""P06.4 only. Verify the owner-approved lock, then score the frozen test set."""

import argparse
import importlib
import json
from pathlib import Path
import platform
import resource
import sys
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from threadpoolctl import threadpool_limits

from scripts.compare_preprocessing import _publish
from scripts.train_models import MODELS, load_policy
from src.evaluation.hybrid_validation import approved_inputs, build_fusion, live_ranker, load_sources
from src.evaluation.locked_test import evaluate, frozen_counts, load_test_queries, long_tail, verify_test_files
from src.evaluation.phase06_lock import LOCK_PATH, build_evaluation_lock
from src.models.bundle import verify_model
from src.preprocessing.clean import sha256


APPROVED_LOCK = "f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472"
DEST = ROOT / "reports" / "phase06_test_evaluation.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-lock-sha256", required=True)
    args = parser.parse_args()
    if args.approved_lock_sha256 != APPROVED_LOCK:
        raise ValueError("STOP: P06.4 is authorized only for the recorded owner-approved lock")
    if DEST.exists():
        raise ValueError("An aggregate P06.4 evaluation already exists")
    start = monotonic()
    if sha256(LOCK_PATH) != APPROVED_LOCK:
        raise ValueError("STOP: current evaluation lock differs from the approved digest")
    _, _, features, root, manifest, phase03, _, _ = approved_inputs()
    lock, evidence = verify_test_files(LOCK_PATH, APPROVED_LOCK, features / "evaluation")
    for name, info in evidence.items():
        print(f"{name}: {info['actual']} MATCH", flush=True)
    if build_evaluation_lock() != lock:
        raise ValueError("STOP: verified model, config or protocol differs from the approved lock")
    counts = frozen_counts(features, manifest)
    queries = load_test_queries(features, evidence, phase03, counts)
    ranker = load_policy(root, manifest)
    tail = long_tail(counts)
    ks = lock["evaluation"]["k"]
    metrics = {}
    for name, classname in MODELS.items():
        started = monotonic()
        factory = getattr(importlib.import_module(f"src.models.{name}"), classname)
        path = root / name
        verify_model(path, manifest, name)
        model = factory.load(path, features, manifest) if name in ("content_based", "item_knn") else factory.load(path)
        with threadpool_limits(1, "blas"):
            metrics[name] = evaluate(model, queries, ranker, ks, tail)
        del model
        metrics[name]["model_elapsed_seconds"] = round(monotonic() - started, 2)
        print(f"{name}: completed both protocols", flush=True)

    started = monotonic()
    hybrid = lock["hybrid_configuration"]
    fusion, limit = build_fusion(hybrid["parameters"], hybrid["candidate_limit_per_source"])
    if limit != hybrid["candidate_limit_per_source"]:
        raise ValueError("Hybrid retrieval limit differs from the approved lock")
    models, policy = load_sources(root, features, manifest)
    with threadpool_limits(1, "blas"):
        metrics["hybrid"] = evaluate(None, queries, policy, ks, tail,
                                     rank_query=live_ranker(fusion, limit, policy, models))
    metrics["hybrid"]["model_elapsed_seconds"] = round(monotonic() - started, 2)
    print("hybrid: completed both protocols", flush=True)

    denominators = ("queries", "eligible_queries", "unsupported_queries", "cold_item_positives",
                    "eligible_catalog_positives", "held_out_events")
    baseline = metrics["popularity"]["protocols"]
    for name, result in metrics.items():
        for mode, scopes in baseline.items():
            for scope, cohorts in scopes.items():
                for cohort, base in cohorts.items():
                    row = result["protocols"][mode][scope][cohort]
                    if any(row[key] != base[key] for key in denominators):
                        raise ValueError(f"{name} used different test denominators")
    report = {
        "status": "p06_4_completed", "approved_lock_sha256": APPROVED_LOCK,
        "test_inputs": evidence, "command": f".venv/bin/python -B scripts/evaluate_models.py --approved-lock-sha256 {APPROVED_LOCK}",
        "environment": {"platform": "WSL Ubuntu", "python": platform.python_version(), "blas_threads": 1},
        "k": ks, "burst_utc_day": lock["evaluation"]["report"]["burst_utc_day"],
        "catalog_items": counts.shape[1], "long_tail_items": int(tail.sum()),
        "latency_note": ("First cold query computes the shared cold rankings. Later cold queries reuse identical "
                         "results. Timings include source scoring and retrieval when a ranking is computed."),
        "models": metrics, "failures": [], "protocol_deviations": [],
        "elapsed_seconds": round(monotonic() - start, 2),
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }
    _publish(DEST, json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"P06.4 aggregate evidence saved in {report['elapsed_seconds']:.2f}s.", flush=True)


if __name__ == "__main__":
    main()

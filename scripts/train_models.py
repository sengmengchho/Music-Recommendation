"""Fit private standalone models on training and select with validation only."""

import argparse
import importlib
import json
from pathlib import Path
import sys
from time import monotonic
import resource

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from threadpoolctl import threadpool_limits

from scripts.compare_preprocessing import _publish
from src.evaluation.benchmark import benchmark, selection_score, validation_queries
from src.models.bundle import model_inputs, verify_model, write_model_manifest
from src.models.contracts import RankingPolicy
from src.models.verification import assert_same_ranking
from src.preprocessing.clean import sha256
from src.preprocessing.contract import atomic_run


MODELS = {
    "popularity": "Popularity", "content_based": "ContentBased",
    "item_knn": "ItemKNN", "als": "ALS",
}


def load_policy(root, manifest):
    path = root / "popularity"
    verify_model(path, manifest, "popularity")
    return RankingPolicy(np.load(path / "fallback_order.npy", allow_pickle=False))


def train(name):
    configs, standalone, features, root, manifest, _ = model_inputs()
    if standalone["selection"] != {
        "metric": "ndcg", "k": 10, "protocol": "repeat_allowed",
        "population": "eligible_queries", "tie_break": "configuration_order",
    }:
        raise ValueError("Selection policy differs from the common validation contract")
    start = monotonic()
    queries = validation_queries(features, manifest)
    ks = configs["evaluation"]["ranking"]["k_values"]
    module = importlib.import_module(f"src.models.{name}")
    policy = load_policy(root, manifest) if name != "popularity" else None
    begin = monotonic()
    build, trials = module.prepare(features, manifest, configs, standalone)
    prepare_seconds = round(monotonic() - begin, 2)
    best = None
    evidence = []
    for params in trials:
        begin = monotonic()
        model = build(params)
        fit = round(monotonic() - begin, 2)
        if policy is None:
            from src.models.contracts import popularity_order

            ranker = RankingPolicy(popularity_order(model.scores))
        else:
            ranker = policy
        begin = monotonic()
        scores = benchmark(model, queries, ranker, ks)
        trial = {
            "configuration": params, "fit_seconds": fit,
            "validation_seconds": round(monotonic() - begin, 2),
            "process_peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "validation": scores, "selection_ndcg_at_10": selection_score(scores),
        }
        evidence.append(trial)
        print(f"{name} trial {len(evidence)}/{len(trials)} validation NDCG@10 "
              f"{trial['selection_ndcg_at_10']:.6f}, fit {fit:.2f}s", flush=True)
        if best is None or trial["selection_ndcg_at_10"] > best[0]["selection_ndcg_at_10"]:
            best = trial, model
    selected, model = best
    with atomic_run(root / name) as output:
        model.save(output)
        result = write_model_manifest(output, {
            "model": name, "seed": configs["models"]["seed"],
            "selection": standalone["selection"], "ranking_k": ks, "prepare_seconds": prepare_seconds,
            "selected_configuration": selected["configuration"], "selected_validation": selected["validation"],
            "trials": evidence,
        }, manifest, start)
    _publish(ROOT / "reports" / f"phase05_{name}_validation.json",
             json.dumps(result, indent=2, sort_keys=True) + "\n")


def verify_selected(root, features, frozen, validation, queries, ks):
    started = monotonic()
    order = load_policy(root, frozen)
    rows = {}
    model_hashes = {}
    train = validation["splits"]["train"]
    if len(order.popularity_order) != train["items"]:
        raise ValueError("Shared catalog does not match frozen training dimensions")
    for name, classname in MODELS.items():
        path = root / name
        metadata = verify_model(path, frozen, name)
        factory = getattr(importlib.import_module(f"src.models.{name}"), classname)
        model = factory.load(path, features, frozen) if name in ("content_based", "item_knn") else factory.load(path)
        if name == "als":
            if (model.users.shape[0], model.items.shape[0]) != (train["listeners"], train["items"]):
                raise ValueError("Persisted ALS factor dimensions are invalid")
            layout = {"user_factors": list(model.users.shape), "item_factors": list(model.items.shape)}
        elif name == "item_knn":
            if model.histories.shape[0] != train["listeners"]:
                raise ValueError("Persisted Item-KNN histories are invalid")
            layout = {"supported_graph": list(model.graph.shape), "edges": model.graph.nnz}
        elif name == "content_based":
            if model.profiles.shape[0] != train["listeners"]:
                raise ValueError("Persisted content profiles are invalid")
            layout = {"item_vectors": list(model.vectors.shape), "user_profiles": list(model.profiles.shape)}
        else:
            layout = {"ranks": len(model.scores)}
        reloaded = benchmark(model, queries, order, ks)
        observed = metadata["selected_validation"]
        assert_same_ranking(observed, reloaded)
        model_hashes[name] = sha256(path / "manifest.json")
        rows[name] = {
            "configuration": metadata["selected_configuration"], "seed": metadata["seed"],
            "layout": layout, "artifact_bytes": sum((path / item).stat().st_size for item in metadata["files"]),
            "file_sha256": metadata["files"], "trials": metadata["trials"],
            "fit_and_selection_seconds": metadata["elapsed_seconds"],
            "fit_peak_rss_kib": metadata["peak_rss_kib"], "validation": reloaded,
        }
        print(f"{name}: reloaded validation NDCG@10 {selection_score(reloaded):.6f}", flush=True)
        del model
    for mode in ("repeat_allowed", "novel"):
        for cohort in ("all", "warm", "cold"):
            counts = [
                entry["validation"]["protocols"][mode][cohort] for entry in rows.values()
            ]
            fields = ("queries", "eligible_queries", "unsupported_queries", "eligible_catalog_positives", "cold_item_positives")
            if any(len({count[field] for count in counts}) != 1 for field in fields):
                raise ValueError("Comparisons used different query denominators")
    return {
        "status": "verified", "test_scoring": "frozen", "candidate_policy": "full_eligible_training_catalog",
        "models": rows, "model_manifest_sha256": model_hashes,
        "feature_manifest_sha256": sha256(features / "manifest.json"),
        "catalog_items": train["items"], "training_listeners": train["listeners"],
        "validation_queries": len(queries),
        "validation_query_sha256": frozen["files"]["evaluation"]["validation_queries.parquet"],
        "validation_relevance_sha256": frozen["files"]["evaluation"]["validation_relevance.parquet"],
        "elapsed_seconds": round(monotonic() - started, 2),
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }


def compare():
    configs, _, features, root, frozen, validation = model_inputs()
    result = verify_selected(
        root, features, frozen, validation, validation_queries(features, frozen),
        configs["evaluation"]["ranking"]["k_values"],
    )
    _publish(ROOT / "reports" / "phase05_model_comparison.json", json.dumps(result, indent=2, sort_keys=True) + "\n")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=(*MODELS, "compare"))
    name = parser.parse_args().model
    # Import before entering the threadpool limit so newly loaded BLAS runtimes are included.
    if name != "compare":
        importlib.import_module(f"src.models.{name}")
    with threadpool_limits(1, "blas"):
        if name == "compare":
            compare()
        else:
            train(name)


if __name__ == "__main__":
    main()

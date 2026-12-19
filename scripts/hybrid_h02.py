"""Single validation-only replay of the registered 256 vs 512 head contrast."""

import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import signal
import stat
import sys

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from scipy import sparse
from threadpoolctl import threadpool_info, threadpool_limits

from scripts.hybrid_h01 import Budget, check_private, guard_historical_test, read_validation_only
from scripts.verify_phase06 import verify_deployment, verify_environment
from src.config import PROJECT_ROOT
from src.evaluation.benchmark import PROTOCOLS, benchmark
from src.evaluation.hybrid_h02 import (
    anchor_positive, nested_heads, paired_statistics, score_readout, summarize_group, support, tail_mask,
)
from src.evaluation.hybrid_validation import assert_common_denominators, build_fusion, load_sources
from src.evaluation.metrics import ranking_metrics
from src.models.bundle import feature
from src.models.verification import assert_same_ranking
from src.preprocessing.clean import sha256
from src.preprocessing.finalize import read_json


SPEC = PROJECT_ROOT / "configs/hybrid_h02.json"
REGISTERED_SHA = "31a737d305d7fb96bb8e61638b87d9e06c23a8b09403e84c96ab0c2dfff1187f"
REVIEW = PROJECT_ROOT / "reports/phase06a/hybrid_h02_review.md"
STRATA = ("all", "warm", "cold", "short", "long")


def preflight(spec, directory):
    if directory.exists() or directory.is_symlink() or directory.is_relative_to(PROJECT_ROOT):
        raise ValueError("H02 requires a new, private WSL output directory")
    check_private(directory.parent)
    if any(sha256(PROJECT_ROOT / name) != pin for name, pin in spec["public_sha256"].items()):
        raise ValueError("An immutable registered input differs")
    prior = directory.parent / "p06a4-h01-v1/aggregate.json"
    check_private(prior.parent)
    if (prior.resolve() != prior or prior.stat().st_uid != os.getuid()
            or stat.S_IMODE(prior.stat().st_mode) != 0o600
            or sha256(prior) != spec["public_sha256"]["reports/phase06a/hybrid_retrieval_diagnostics.json"]):
        raise ValueError("The original private H01 aggregate differs")
    verify_environment()
    parent, deployment = verify_deployment()
    if sha256(parent / "deployment-v1/manifest.json") != spec["deployment_sha256"]:
        raise ValueError("Deployment manifest differs from the H02 registry")
    features = parent / "features-v1"
    manifest = read_json(features / "manifest.json")
    frozen = read_json(PROJECT_ROOT / "reports/phase06_hybrid_validation.json")["selected_validation"]
    config = deployment["configuration"]
    fusion, cap = build_fusion(config["parameters"], config["candidate_limit_per_source"])
    if (config["parameters"]["name"] != "adaptive_10000_minmax"
            or fusion.normalizer != "minmax" or spec["head_limits"] != [cap, 512]
            or frozen["ranking_sha256"] != spec["frozen_ranking_sha256"]
            or tuple(spec["protocols"]) != PROTOCOLS):
        raise ValueError("Frozen policy differs from the registered head-size-only contrast")
    for name, pin in spec["validation_input_sha256"].items():
        if manifest["files"]["evaluation"][name] != pin:
            raise ValueError("Validation input differs from the H02 registry")
        feature(features, manifest, "evaluation", name)
    feature(features, manifest, "mappings", "items.parquet")
    return parent, manifest, frozen, fusion


def artist_credits(catalog, wanted, size):
    if catalog.resolve() != catalog:
        raise PermissionError("Redirected training catalog is ineligible")
    include = np.zeros(size, dtype=bool)
    include[list(wanted)] = True
    result = {}
    with pq.ParquetFile(catalog) as reader:
        for batch in reader.iter_batches(columns=["item_index", "artist"], use_threads=False):
            indices = batch.column(0).to_numpy()
            matches = np.flatnonzero(include[indices])
            for offset in matches:
                raw = batch.column(1)[int(offset)].as_py()
                normalized = " ".join(raw.casefold().split()) if raw else ""
                if normalized:
                    result[int(indices[offset])] = normalized
    return result


def parity_then_expand(frozen, baseline, replay):
    control = replay(0)
    assert_same_ranking(frozen, control)
    assert_common_denominators(control, baseline)
    print(f"Frozen 256-head parity matched {control['ranking_sha256']}", flush=True)
    candidate = replay(1)
    assert_common_denominators(candidate, baseline)
    return control, candidate


def compare(spec, parent, manifest, frozen, fusion, budget):
    features = parent / "features-v1"
    queries = read_validation_only(features, manifest)
    paired_support = {mode: support(queries, mode, spec["support_floor"]) for mode in PROTOCOLS}
    baseline = read_json(PROJECT_ROOT / "reports/phase05_model_comparison.json")
    sources, policy = load_sources(parent / "models-v1", features, manifest)
    population = defaultdict(list)
    size = len(policy.popularity_order)
    ks = spec["cutoffs"]
    rows = [{protocol: [] for protocol in PROTOCOLS} for _ in (0, 1)]
    diagnostics = {protocol: [] for protocol in PROTOCOLS}
    cache = {}
    query_index = {id(q): idx for idx, q in enumerate(queries)}
    for idx, q in enumerate(queries):
        population["all"].append(idx)
        if q.listener < 0:
            population["cold"].append(idx)
        else:
            population["warm"].append(idx)
            population["short" if len(q.history) <= fusion.short_history_max else "long"].append(idx)

    def replay(arm):
        def rank(query, mode, k):
            budget.check()
            key = id(query)
            if query_index.get(key) != len(rows[arm][mode]):
                raise ValueError("Benchmark query order differs from the registered pairing")
            if key not in cache:
                if arm:
                    raise ValueError("Candidate requires cached control heads and verified frozen parity")
                cache[key] = nested_heads(query, sources, size, *spec["head_limits"])
            control, expanded = cache[key][mode]
            heads = expanded if arm else control
            scores = fusion.score(heads, len(query.history), size)
            excluded = query.history if mode == "novel" else ()
            choice = policy.rank(scores, k, exclude=excluded)
            if len(set(choice.items)) != len(choice.items) or np.isin(choice.items, excluded).any():
                raise ValueError("H02 ranking violated the common mask or deduplication")
            relevant = getattr(query, mode)
            rows[arm][mode].append((choice, score_readout(relevant, heads, scores, choice, ks)))
            if arm:
                fixed = anchor_positive(control, expanded, fusion, len(query.history))
                diagnostics[mode].append(len(relevant & fixed))
            return choice

        result = benchmark(None, queries, policy, ks, rank_query=rank)
        del result["latency_ms_both_protocols"]
        return result

    control, expanded = parity_then_expand(frozen, baseline, replay)
    # Control prefixes are views. Count only the expanded buffers that own the data.
    cache_bytes = sum(head.indices.nbytes + head.scores.nbytes for by_mode in cache.values()
                      for _, heads in by_mode.values() for head in heads)
    cache.clear()
    credits = artist_credits(feature(features, manifest, "catalog", "items.parquet"),
                             {i for arm in rows for results in arm.values() for rank, _ in results
                              for i in rank.items}, size)
    counts = sparse.load_npz(feature(features, manifest, "interactions", "play_counts.npz"))
    tail = tail_mask(np.asarray(counts.sum(axis=0)).ravel())
    del counts
    aggregate = {}
    stats = {}
    reach = {}
    for mode in PROTOCOLS:
        aggregate[mode], reach[mode] = {}, {}
        for label in STRATA:
            indices = population[label]
            current = [queries[i] for i in indices]
            a, b = ([arm[mode][i] for i in indices] for arm in rows)
            aggregate[mode][label] = {
                "control_256": summarize_group(current, a, mode, ks, size, credits, tail),
                "candidate_512": summarize_group(current, b, mode, ks, size, credits, tail),
            }
            if any(y[1]["union_positives"] < x[1]["union_positives"] for x, y in zip(a, b, strict=True)):
                raise ValueError("Nested candidate expansion lost a raw-union positive")
            newly = [y[1]["union_positives"] - x[1]["union_positives"] for x, y in zip(a, b, strict=True)]
            reach[mode][label] = {"newly_recovered_positive_pairs": sum(newly),
                                  "listeners_with_newly_recovered_positives": sum(x > 0 for x in newly),
                                  "fixed_anchor_positive_pairs_descriptive": sum(diagnostics[mode][i] for i in indices)}
        warm = [i for i in population["warm"] if getattr(queries[i], mode)]
        before, after = ([ranking_metrics(arm[mode][i][0].items, getattr(queries[i], mode), 10)["ndcg"]
                          for i in warm] for arm in rows)
        stats[mode] = paired_statistics(before, after, [len(queries[i].history) <= fusion.short_history_max
                                                        for i in warm], spec, mode)
        budget.check()

    primary = stats["repeat_allowed"]
    prelim = (primary["minimum_gain_pass"] and primary["ci95"][0] > 0
              and primary["holm_provisional_p"] <= .05
              and all(s["noninferiority_pass"] for s in stats.values()))
    return {
        "experiment": spec["id"], "status": "completed", "configuration_sha256": REGISTERED_SHA,
        "control_ranking_sha256": control["ranking_sha256"], "candidate_ranking_sha256": expanded["ranking_sha256"],
        "head_nesting_verified": True, "reference_protocol_parity_verified": True,
        "paired_support": paired_support, "strata": aggregate, "retrieval_change": reach,
        "paired_ndcg_at_10": stats, "holm_family_status": "provisional_H03_and_H04_set_to_one",
        "preliminary_quality_gate_pass": prelim, "serving_guardrails_verified": False,
        "shared_head_numeric_bytes": cache_bytes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-free-bytes", type=int, required=True)
    gate = parser.add_mutually_exclusive_group(required=True)
    gate.add_argument("--preflight", action="store_true")
    gate.add_argument("--review-sha")
    args = parser.parse_args()
    sys.addaudithook(guard_historical_test)
    if sha256(SPEC) != REGISTERED_SHA:
        raise ValueError("Immutable H02 configuration changed")
    spec = read_json(SPEC)
    directory = Path(spec["artifact_directory"]).expanduser()
    check_private(directory.parent)
    budget = Budget(spec["ceilings"], directory, args.host_free_bytes)
    if not args.preflight and (sha256(REVIEW) != args.review_sha
                               or "**Independent preflight gate** — cleared." not in REVIEW.read_text(encoding="utf-8")):
        raise ValueError("Independent preflight evidence has not been recorded or differs")
    parent, manifest, frozen, fusion = preflight(spec, directory)
    budget.check()
    if args.preflight:
        signal.alarm(0)
        print("Registered hashes, reference evidence, validation input bytes and private-path preflight passed. No validation rows read.")
        return
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    with threadpool_limits(limits=1):
        if any(info["num_threads"] != 1 for info in threadpool_info()):
            raise ValueError("A numerical thread pool exceeds the registered limit")
        result = compare(spec, parent, manifest, frozen, fusion, budget)
    result["resources"] = budget.evidence()
    result["resources"]["private_output_bytes"] = 0
    while True:
        payload = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
        if len(payload) == result["resources"]["private_output_bytes"]:
            break
        result["resources"]["private_output_bytes"] = len(payload)
    if len(payload) > spec["ceilings"]["scratch_bytes"]:
        raise RuntimeError("H02 aggregate exceeds the private storage limit")
    budget.check()
    directory.mkdir(mode=0o700)
    check_private(directory)
    output = directory / "aggregate.json"
    with os.fdopen(os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), "wb") as stream:
        stream.write(payload)
    signal.alarm(0)
    print(f"H02 aggregate SHA-256 {sha256(output)}", flush=True)


if __name__ == "__main__":
    main()

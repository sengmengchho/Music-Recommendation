"""Single H04 novel weight transfer on frozen validation heads; no serving or test inputs."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256 as digest_state
import json
import os
from pathlib import Path
import signal
import stat
import sys

import numpy as np
import pyarrow as pa
from scipy import sparse
from threadpoolctl import threadpool_info, threadpool_limits

from scripts.hybrid_h01 import Budget, check_private, guard_historical_test, read_validation_only
from scripts.hybrid_h02 import artist_credits, parity_then_expand
from scripts.verify_phase06 import verify_deployment, verify_environment
from src.config import PROJECT_ROOT
from src.evaluation.benchmark import PROTOCOLS, benchmark
from src.evaluation.hybrid_h01 import collect
from src.evaluation.hybrid_h02 import score_readout, summarize_group, support, tail_mask
from src.evaluation.hybrid_h03 import relevant_rank_changes, seal_heads, update_head_digests
from src.evaluation.hybrid_h04 import assert_repeat_parity, endpoint_statistics, final_holm, novel_fusion, score_policy
from src.evaluation.hybrid_validation import build_fusion, load_sources
from src.evaluation.metrics import ranking_metrics
from src.models.bundle import feature
from src.preprocessing.clean import sha256
from src.preprocessing.finalize import read_json


CONFIG = PROJECT_ROOT / "configs/hybrid_h04.json"
REGISTERED_SHA = "67a76bc27757eec2be3d222c48d389dd133582b4863d1fcae6be2913897a3a5b"
REVIEW = PROJECT_ROOT / "reports/phase06a/hybrid_h04_review.md"
EXECUTION_PINS = PROJECT_ROOT / "configs/hybrid_h04_execution_pins.json"
GROUPS = ("all", "warm", "cold", "short", "long", "constant_head")


def preflight(spec, root):
    if root.exists() or root.is_symlink() or root.is_relative_to(PROJECT_ROOT):
        raise ValueError("H04 requires a new private WSL output path")
    check_private(root.parent)
    if any(sha256(PROJECT_ROOT / f) != pin for f, pin in spec["public_pins"].items()):
        raise ValueError("Registered input fingerprint changed")
    pins = read_json(EXECUTION_PINS)
    if pins["configuration_sha256"] != REGISTERED_SHA or any(
        sha256(PROJECT_ROOT / f) != pin for f, pin in pins["execution_sha256"].items()
    ):
        raise ValueError("H04 implementation or reviewed helper fingerprint changed")
    verify_environment()
    parent, deployment = verify_deployment()
    if sha256(parent / "deployment-v1/manifest.json") != spec["deployment_sha256"]:
        raise ValueError("Frozen deployment fingerprint changed")
    features = parent / "features-v1"
    manifest = read_json(features / "manifest.json")
    frozen = read_json(PROJECT_ROOT / "reports/phase06_hybrid_validation.json")["selected_validation"]
    policy = deployment["configuration"]
    fusion, cap = build_fusion(policy["parameters"], policy["candidate_limit_per_source"])
    prior = read_json(PROJECT_ROOT / "reports/phase06a/hybrid_h02_results.json")
    if (cap != spec["head_limit"] or cap != 256 or fusion.normalizer != "minmax"
            or policy["parameters"]["name"] != "adaptive_10000_minmax"
            or tuple(spec["protocols"]) != PROTOCOLS
            or frozen["ranking_sha256"] != spec["frozen_ranking_sha256"]
            or prior["paired_ndcg_at_10"]["repeat_allowed"]["permutation_one_sided_p"] != spec["h02_raw_p"]):
        raise ValueError("H04 setup differs from the registered contrast")
    h03 = read_json(PROJECT_ROOT / "reports/phase06a/hybrid_h03_results.json")
    if h03["paired_ndcg_at_10"]["repeat_allowed"]["permutation_one_sided_p"] != spec["h03_raw_p"]:
        raise ValueError("Preserved H03 primary p-value changed")
    novel_fusion(fusion, spec)
    for f, pin in spec["validation_input_sha256"].items():
        if manifest["files"]["evaluation"][f] != pin:
            raise ValueError("Validation input fails registered fingerprint")
        feature(features, manifest, "evaluation", f)
    feature(features, manifest, "mappings", "items.parquet")
    return parent, manifest, frozen, fusion


def compare(spec, parent, manifest, frozen, fusion, budget):
    features = parent / "features-v1"
    queries = read_validation_only(features, manifest)
    paired_support = {m: support(queries, m, spec["support_floor"]) for m in PROTOCOLS}
    baseline = read_json(PROJECT_ROOT / "reports/phase05_model_comparison.json")
    sources, policy = load_sources(parent / "models-v1", features, manifest)
    size, ks, limit = len(policy.popularity_order), spec["cutoffs"], spec["head_limit"]
    als_items = sources[-1].items
    als_supported = np.empty(size, dtype=bool)
    for off in range(0, size, 50000):
        block = als_items[off:off + 50000]
        als_supported[off:off + len(block)] = np.any(block != 0, axis=1)
    candidate_fusion = novel_fusion(fusion, spec)
    cohorts = defaultdict(list)
    for i, query in enumerate(queries):
        cohorts["all"].append(i)
        if query.listener < 0:
            cohorts["cold"].append(i)
        else:
            cohorts["warm"].append(i)
            cohorts["short" if len(query.history) <= fusion.short_history_max else "long"].append(i)
    by_id = {id(q): i for i, q in enumerate(queries)}
    cache = {}
    rows = [{m: [] for m in PROTOCOLS} for _ in (0, 1)]
    constant = defaultdict(list)
    meaningful = {m: [] for m in PROTOCOLS}
    signatures = []

    def replay(arm):
        digests = {m: (digest_state(), digest_state()) for m in PROTOCOLS}

        def rank(query, mode, k):
            budget.check()
            key = id(query)
            i = by_id[key]
            if i != len(rows[arm][mode]):
                raise ValueError("Paired validation query order changed")
            if key not in cache:
                if arm:
                    raise ValueError("Candidate cannot access an unverified source head")
                cache[key] = collect(query, sources, limit, als_supported)
                seal_heads(cache[key][0])
            by_mode, provenance = cache[key]
            heads = by_mode[mode]
            union = update_head_digests(*digests[mode], heads)
            relevant = getattr(query, mode)
            if not arm:
                if any(len(h.scores) and h.scores[0] == h.scores[-1] for h in heads):
                    constant[mode].append(i)
                supported = set().union(*(e[1].intersection(h.indices)
                                          for e, h in zip(provenance[mode], heads, strict=True)))
                meaningful[mode].append((len(relevant & supported), len((relevant & union) - supported)))
            scores = score_policy(fusion, candidate_fusion, arm, mode).score(heads, len(query.history), size)
            exclude = query.history if mode == "novel" else ()
            ranking = policy.rank(scores, k, exclude=exclude)
            if len(set(ranking.items)) != len(ranking.items) or np.isin(ranking.items, exclude).any():
                raise ValueError("H04 violated the common ranking mask or deduplication")
            if arm and mode == "repeat_allowed":
                assert_repeat_parity(rows[0][mode][i][0], ranking)
            rows[arm][mode].append((ranking, score_readout(relevant, heads, scores, ranking, ks)))
            return ranking

        agg = benchmark(None, queries, policy, ks, rank_query=rank)
        del agg["latency_ms_both_protocols"]
        signatures.append({mode: dict(heads=h.hexdigest(), union=u.hexdigest())
                           for mode, (h, u) in digests.items()})
        return agg

    control, candidate = parity_then_expand(frozen, baseline, replay)
    if signatures[0] != signatures[1]:
        raise ValueError("Candidate heads or unions differ from the frozen reference")
    cache.clear()
    used = {k for arm in rows for entries in arm.values() for rank, _ in entries for k in rank.items}
    credits = artist_credits(feature(features, manifest, "catalog", "items.parquet"), used, size)
    counts = sparse.load_npz(feature(features, manifest, "interactions", "play_counts.npz"))
    tail = tail_mask(np.asarray(counts.sum(axis=0)).ravel())
    del counts
    aggregates, comparisons, paired = {}, {}, {}
    for m in PROTOCOLS:
        aggregates[m], comparisons[m] = {}, {}
        for name in GROUPS:
            indices = constant[m] if name == "constant_head" else cohorts[name]
            current = [queries[i] for i in indices]
            ref, trial = ([arm[m][i] for i in indices] for arm in rows)
            a, b = [summarize_group(current, arm, m, ks, size, credits, tail) for arm in (ref, trial)]
            for key in ("eligible_queries", "eligible_positives", "union_size", "union_positives"):
                if a[key] != b[key]:
                    raise ValueError("Shared head/relevance denominator changed")
            aggregates[m][name] = {"control_minmax": a, "candidate_novel_transfer": b}
            comparisons[m][name] = {
                "meaningful_head_positive_pairs": sum(meaningful[m][i][0] for i in indices),
                "finite_nonmeaningful_only_head_positive_pairs": sum(meaningful[m][i][1] for i in indices),
                "rank_changes": {},
            }
            for k in ks:
                changes = Counter(dict(entered=0, exited=0, moved_up=0, moved_down=0, same_position=0))
                for q, x, y in zip(current, ref, trial, strict=True):
                    changes.update(relevant_rank_changes(x[0], y[0], getattr(q, m), k))
                comparisons[m][name]["rank_changes"][str(k)] = dict(changes)
        eligible = [i for i in cohorts["warm"] if getattr(queries[i], m)]
        before, after = ([ranking_metrics(arm[m][i][0].items, getattr(queries[i], m), 10)["ndcg"]
                          for i in eligible] for arm in rows)
        paired[m] = endpoint_statistics(before, after, [len(queries[i].history) <= fusion.short_history_max
                                                       for i in eligible], spec, m)
        budget.check()
    primary = paired["novel"]
    family = final_holm(spec["h02_raw_p"], spec["h03_raw_p"], primary["permutation_one_sided_p"])
    primary["holm_final_p"] = family["adjusted"]["H04"]
    passes = (primary["minimum_gain_pass"] and primary["ci95"][0] > 0
              and primary["holm_final_p"] <= .05
              and all(v["noninferiority_pass"] for v in paired.values()))
    return {
        "status": "completed", "experiment": "P06A4-H04", "configuration_sha256": REGISTERED_SHA,
        "candidate_limit": limit, "repeat_policy_parity_verified": True,
        "control_ranking_sha256": control["ranking_sha256"], "candidate_ranking_sha256": candidate["ranking_sha256"],
        "reference_protocol_parity_verified": True, "candidate_head_and_union_parity_verified": True,
        "identical_head_and_union_sha256": signatures[0], "paired_support": paired_support,
        "strata": aggregates, "diagnostics": comparisons, "paired_ndcg_at_10": paired,
        "holm_family": family, "preliminary_quality_gate_pass": passes, "serving_guardrails_verified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-free-bytes", type=int, required=True)
    gate = parser.add_mutually_exclusive_group(required=True)
    gate.add_argument("--preflight", action="store_true")
    gate.add_argument("--review-sha")
    args = parser.parse_args()
    sys.addaudithook(guard_historical_test)
    if sha256(CONFIG) != REGISTERED_SHA:
        raise ValueError("H04 configuration fingerprint changed")
    spec = read_json(CONFIG)
    root = Path(spec["artifact_directory"]).expanduser()
    check_private(root.parent)
    budget = Budget(spec["ceilings"], root, args.host_free_bytes)
    execution_sha = sha256(EXECUTION_PINS)
    if not args.preflight:
        review = REVIEW.read_text()
        if (sha256(REVIEW) != args.review_sha or "**Independent preflight gate** — cleared." not in review
                or f"Execution manifest SHA-256 `{execution_sha}`." not in review):
            raise ValueError("Independent H04 preflight evidence or the execution fingerprint differs")
    parent, manifest, frozen, fusion = preflight(spec, root)
    budget.check()
    if args.preflight:
        signal.alarm(0)
        print("Registered H04 inputs and frozen evidence verified. No validation rows read.")
        print(json.dumps({"execution_manifest_sha256": execution_sha, **budget.evidence()}, sort_keys=True))
        return
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    with threadpool_limits(limits=1):
        if any(pool["num_threads"] != 1 for pool in threadpool_info()):
            raise ValueError("Unregistered numerical worker count")
        result = compare(spec, parent, manifest, frozen, fusion, budget)
    result["execution_manifest_sha256"] = execution_sha
    result["resources"] = budget.evidence()
    result["resources"]["private_output_bytes"] = 0
    while True:
        payload = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
        if len(payload) == result["resources"]["private_output_bytes"]:
            break
        result["resources"]["private_output_bytes"] = len(payload)
    if len(payload) > spec["ceilings"]["scratch_bytes"]:
        raise RuntimeError("H04 private output exceeds registered storage")
    budget.check()
    root.mkdir(mode=0o700)
    check_private(root)
    out = root / "aggregate.json"
    with os.fdopen(os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), "wb") as f:
        f.write(payload)
    signal.alarm(0)
    print(f"H04 aggregate SHA-256 {sha256(out)}", flush=True)


if __name__ == "__main__":
    main()

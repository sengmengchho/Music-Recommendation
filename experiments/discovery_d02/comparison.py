"""Five-arm paired discovery comparison. Only synthetic inputs are authorized in preparation."""
from hashlib import sha256

import numpy as np

from src.evaluation.benchmark import PROTOCOLS
from src.evaluation.hybrid_h02 import score_readout, summarize_group, support, tail_mask
from src.evaluation.hybrid_h03 import seal_heads, update_head_digests, weighted_rrf
from src.evaluation.hybrid_h04 import endpoint_statistics
from src.evaluation.metrics import ranking_metrics
from src.evaluation.novel_discovery import (
    candidate_policy, nested_heads, pairing_key, protocol_evidence, require_paired,
)
from src.models.hybrid import retrieve_head

REFERENCES = ("frozen", "item_knn", "h02", "h03")
PRIMARY = ("frozen", "item_knn")
KS = (5, 10, 20)


def denominators(records):
    result = {}
    for mode in PROTOCOLS:
        result[mode] = {}
        for cohort in ("all", "warm", "cold"):
            group = [q for _, q in records if cohort == "all" or (q.listener >= 0) == (cohort == "warm")]
            counts = [len(getattr(q, mode)) for q in group]
            result[mode][cohort] = [len(group), sum(bool(n) for n in counts), sum(counts),
                                    sum(q.cold_item_positives for q in group)]
    return result


def head_hashes(groups):
    result = {}
    for mode in PROTOCOLS:
        heads, union = sha256(), sha256()
        for group in groups:
            update_head_digests(heads, union, group[mode])
        result[mode] = {"heads": heads.hexdigest(), "union": union.hexdigest()}
    return result


def ordered_hash(rows):
    digest = sha256()
    for ranks in zip(*(rows[m] for m in PROTOCOLS), strict=True):
        for ranking, _ in ranks:
            digest.update(np.asarray([len(ranking.items), ranking.native_count], dtype="<i4").tobytes())
            digest.update(np.asarray(ranking.items, dtype="<i4").tobytes())
    return digest.hexdigest()


def verify_references(anchors, rows, small_hashes, counts):
    if small_hashes != anchors["heads_256"]:
        raise ValueError("Archived 256 head or union mismatch")
    for arm in REFERENCES:
        if counts != anchors["denominators"][arm]:
            raise ValueError("Reference support mismatch")
        if ordered_hash(rows[arm]) != anchors["combined_ranking_sha256"][arm]:
            raise ValueError("Reference ordered ranking or fallback mismatch")


def retrieve(records, sources, size, *, candidate=False):
    small, large = [], []
    for _, q in records:
        narrow, wide = ({m: [] for m in PROTOCOLS} for _ in range(2))
        for model in sources:
            scores = model.score(q.listener) if q.listener >= 0 and len(q.history) else None
            if scores is not None and scores.shape != (size,):
                raise ValueError("Catalog mismatch")
            for mode in PROTOCOLS:
                mask = q.history if mode == "novel" else ()
                if candidate:
                    wide[mode].append(retrieve_head(scores, 512, mask))
                else:
                    prefix, expanded = nested_heads(scores, mask)
                    narrow[mode].append(prefix)
                    wide[mode].append(expanded)
        seal_heads(narrow)
        seal_heads(wide)
        small.append(narrow)
        large.append(wide)
    return small, large


def rank_arm(arm, records, groups, policy, fusion, knn, expected):
    keys, rows = [], {m: [] for m in PROTOCOLS}
    size = len(policy.popularity_order)
    for (uid, q), group in zip(records, groups, strict=True):
        keys.append(pairing_key(uid, q))
        for mode in PROTOCOLS:
            heads = group[mode]
            mask = q.history if mode == "novel" else ()
            if arm == "item_knn":
                scores = knn.score(q.listener)
                heads = [heads[2]]
            elif arm in ("frozen", "h02"):
                scores = fusion.score(heads, len(q.history), size)
            elif arm in ("h03", "combined"):
                scores = weighted_rrf(heads, fusion, len(q.history), size, 60)
            else:
                raise ValueError("Unexpected arm")
            ranking = policy.rank(scores, 20, exclude=mask)
            if len(ranking.items) != min(20, size - len(mask)):
                raise ValueError("Incomplete ranking")
            diagnostic = score_readout(getattr(q, mode), heads, scores, ranking, KS)
            rows[mode].append((ranking, diagnostic))
    require_paired(expected, keys)
    proof = {m: protocol_evidence(m, keys, [r for r, _ in rows[m]]) for m in PROTOCOLS}
    return rows, proof


def evaluate(records, sources, policy, spec, anchors):
    expected = [pairing_key(*record) for record in records]
    require_paired(expected, expected)
    queries = [q for _, q in records]
    for mode in PROTOCOLS:
        support(queries, mode, (100, 100))
    counts = denominators(records)
    if any(counts != anchors["denominators"][arm] for arm in REFERENCES):
        raise ValueError("Reference support mismatch")
    size = len(policy.popularity_order)
    fusion = candidate_policy(spec["candidate"])
    small, large = retrieve(records, sources, size)
    rows, evidence = {}, {}
    for arm in REFERENCES:
        groups = large if arm == "h02" else small
        rows[arm], evidence[arm] = rank_arm(arm, records, groups, policy, fusion, sources[2], expected)
    narrow_hash = head_hashes(small)
    verify_references(anchors, rows, narrow_hash, counts)
    wide_hash = head_hashes(large)
    del small, large, groups
    _, candidate = retrieve(records, sources, size, candidate=True)
    candidate_hash = head_hashes(candidate)
    if candidate_hash != wide_hash:
        raise ValueError("Prospective 512 head or union mismatch")
    rows["combined"], evidence["combined"] = rank_arm(
        "combined", records, candidate, policy, fusion, sources[2], expected)
    return rows, dict(protocols=evidence, ordered={arm: ordered_hash(v) for arm, v in rows.items()},
                      heads_256=narrow_hash, h02_512=wide_hash, combined_512=candidate_hash)


def decisions(paired, practical):
    raw = {arm: paired[arm]["novel"]["permutation_one_sided_p"] for arm in PRIMARY}
    if not all(0 <= p <= 1 for p in raw.values()):
        raise ValueError("Invalid discovery p-value")
    first, second = sorted(raw, key=raw.get)
    adjusted = {first: min(1., 2 * raw[first])}
    adjusted[second] = max(adjusted[first], raw[second])
    passed = {}
    for arm in PRIMARY:
        primary = paired[arm]["novel"]
        passed[arm] = bool(primary["minimum_gain_pass"] and primary["ci95"][0] > 0
                           and adjusted[arm] <= .05 and practical[arm]
                           and all(paired[arm][mode]["noninferiority_pass"] for mode in PROTOCOLS))
    return dict(holm=adjusted, practical=practical, passes=passed, quality=all(passed.values()))


def summarize(records, rows, plays, credits):
    queries = [q for _, q in records]
    cohorts = {"all": [], "warm": [], "cold": [], "short": [], "long": []}
    for i, q in enumerate(queries):
        cohorts["all"].append(i)
        cohorts["warm" if q.listener >= 0 else "cold"].append(i)
        if q.listener >= 0:
            cohorts["short" if len(q.history) <= 10000 else "long"].append(i)
    tail = tail_mask(plays)
    metrics = {}
    for arm, modes in rows.items():
        metrics[arm] = {}
        for mode, entries in modes.items():
            metrics[arm][mode] = {
                name: summarize_group([queries[i] for i in ids], [entries[i] for i in ids],
                                      mode, KS, len(plays), credits, tail)
                for name, ids in cohorts.items()
            }
    estimator = dict(seed=42, bootstrap_replicates=10000, permutation_replicates=100000)
    paired = {arm: {} for arm in PRIMARY}
    for mode in PROTOCOLS:
        eligible = [i for i in cohorts["warm"] if getattr(queries[i], mode)]
        bands = [len(queries[i].history) <= 10000 for i in eligible]
        scores = {arm: [ranking_metrics(rows[arm][mode][i][0].items, getattr(queries[i], mode), 10)["ndcg"]
                        for i in eligible] for arm in (*PRIMARY, "combined")}
        for arm in PRIMARY:
            paired[arm][mode] = endpoint_statistics(scores[arm], scores["combined"], bands, estimator, mode)
    practical = {}
    flags = []
    for arm in PRIMARY:
        ref = metrics[arm]["novel"]["warm"]["metrics"]["10"]
        trial = metrics["combined"]["novel"]["warm"]["metrics"]["10"]
        practical[arm] = all(trial[field] > ref[field] for field in ("hit_rate", "recall"))
        for mode in PROTOCOLS:
            for group in cohorts:
                for k in KS:
                    a = metrics[arm][mode][group]["metrics"][str(k)]
                    b = metrics["combined"][mode][group]["metrics"][str(k)]
                    for field in ("catalog_coverage", "long_tail_share", "distinct_artist_credits_per_list",
                                  "same_credit_pair_share", "queries_with_fill", "entirely_fill_queries", "fill_positions"):
                        if a.get(field) is None or b.get(field) is None:
                            continue
                        higher_bad = field in ("same_credit_pair_share", "queries_with_fill",
                                               "entirely_fill_queries", "fill_positions")
                        if (higher_bad and b[field] > a[field]) or (not higher_bad and b[field] < a[field]):
                            flags.append([arm, mode, group, k, field])
    return dict(metrics=metrics, paired=paired, decision=decisions(paired, practical),
                owner_tradeoff_review=flags, deployment_authorized=False)

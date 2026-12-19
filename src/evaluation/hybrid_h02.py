"""Head nesting, paired inference and bounded H02 readouts."""

from collections import Counter
from itertools import combinations

import numpy as np

from src.evaluation.benchmark import PROTOCOLS
from src.evaluation.metrics import ranking_metrics
from src.models.hybrid import Head, retrieve_head


def nested_heads(query, scorers, catalog_size, control_limit, candidate_limit):
    result = {mode: ([], []) for mode in PROTOCOLS}
    warm = query.listener >= 0 and len(query.history) > 0
    for scorer in scorers:
        scores = scorer.score(query.listener) if warm else None
        if scores is not None and scores.shape != (catalog_size,):
            raise ValueError("Frozen scorer returned a different catalog axis")
        for mode in PROTOCOLS:
            excluded = query.history if mode == "novel" else ()
            expanded = retrieve_head(scores, candidate_limit, excluded)
            prefix = Head(expanded.indices[:control_limit], expanded.scores[:control_limit])
            frozen = retrieve_head(scores, control_limit, excluded)
            if (not np.array_equal(prefix.indices, frozen.indices)
                    or not np.array_equal(prefix.scores, frozen.scores)):
                raise ValueError("Expanded head prefix differs from the independently retrieved frozen head")
            control, candidate = result[mode]
            control.append(prefix)
            candidate.append(expanded)
    return result


def anchor_positive(control, candidate, fusion, history_size):
    weights = fusion.active_weights(control, history_size)
    if weights is None:
        return set()
    positive = set()
    for ref, new, weight in zip(control, candidate, weights, strict=True):
        if not weight:
            continue
        low, high = ref.scores[-1], ref.scores[0]
        if high == low:
            scores = new.scores >= low
        else:
            scores = np.clip((new.scores - low) / (high - low), 0, 1)
        positive.update(new.indices[scores > 0])
    return positive


def score_readout(relevant, heads, fused, ranking, ks):
    union = set().union(*(head.indices for head in heads))
    positive = {i for i in union if fused is not None and np.isfinite(fused[i]) and fused[i] > 0}
    pairs = len(relevant)
    hits = len(relevant & union)
    after = len(relevant & positive)
    values = {
        "union_size": len(union), "union_positives": hits, "positive_fusion_positives": after,
        "eligible_positives": pairs, "union_recall": hits / pairs if pairs else None,
        "positive_fusion_recall": after / pairs if pairs else None,
    }
    for k in ks:
        native = min(k, ranking.native_count)
        values[str(k)] = {
            "oracle_hit_rate": float(bool(hits)) if pairs else None,
            "oracle_recall": min(k, hits) / pairs if pairs else None,
            "native_hits": len(relevant.intersection(ranking.items[:native])),
            "fill_hits": len(relevant.intersection(ranking.items[native:k])),
        }
    return values


def support(queries, mode, floor):
    warm = [q for q in queries if q.listener >= 0]
    if len({q.listener for q in warm}) != len(warm):
        raise ValueError("Expected a single query for each paired warm listener")
    counts = [len(getattr(q, mode)) for q in warm]
    result = {"eligible_listeners": sum(bool(x) for x in counts), "unique_positive_pairs": sum(counts)}
    if result["eligible_listeners"] < floor[0] or result["unique_positive_pairs"] < floor[1]:
        raise ValueError("Paired validation support fell below the registered floor")
    return result


def paired_statistics(control, candidate, bands, spec, protocol):
    control, candidate, bands = map(np.asarray, (control, candidate, bands))
    if (control.ndim != 1 or control.shape != candidate.shape or control.shape != bands.shape
            or not len(control) or not np.isfinite(control).all() or not np.isfinite(candidate).all()):
        raise ValueError("Pass matched finite listener scores and history bands")
    delta = candidate - control
    base, effect = float(control.mean()), float(delta.mean())
    rng = np.random.default_rng(spec["seed"])
    draws = np.zeros(spec["bootstrap_replicates"])
    for band in np.unique(bands):
        values = delta[bands == band]
        for start in range(0, len(draws), 1000):
            stop = min(start + 1000, len(draws))
            indices = rng.integers(len(values), size=(stop - start, len(values)))
            draws[start:stop] += values[indices].sum(axis=1)
    draws /= len(delta)
    lower2, lower1, upper2 = np.quantile(draws, [.025, .05, .975])
    margin = min(.05 * base, .002 if protocol == "repeat_allowed" else .001)
    result = {
        "listeners": len(delta), "control_mean": base, "candidate_mean": float(candidate.mean()),
        "difference": effect, "relative_difference": effect / base if base else None,
        "ci95": [float(lower2), float(upper2)], "one_sided_95_lower": float(lower1),
        "noninferiority_margin": margin, "noninferiority_pass": bool(lower1 >= -margin),
        "minimum_gain_pass": effect >= max(.0005, .05 * base),
    }
    if protocol == "repeat_allowed":
        nperm = spec["permutation_replicates"]
        extreme = 0
        for start in range(0, nperm, 2000):
            # Independent pair swaps keep every listener and their history band fixed.
            signs = 2 * rng.integers(0, 2, (min(2000, nperm - start), len(delta)), dtype=np.int8) - 1
            extreme += int(np.count_nonzero((signs @ delta) / len(delta) >= effect - 1e-15))
        p = (extreme + 1) / (nperm + 1)
        result.update(permutation_one_sided_p=p, holm_provisional_p=min(1., 3 * p))
    return result


def tail_mask(raw_plays):
    ordered = np.lexsort((np.arange(len(raw_plays)), raw_plays))
    mask = np.zeros(len(raw_plays), dtype=bool)
    mask[ordered[:int(.8 * len(raw_plays))]] = True
    return mask


def exposure(indices, credits, tail):
    known = [credits[i] for i in indices if i in credits]
    pairs = list(combinations(known, 2))
    return Counter(positions=len(indices), tail=int(tail[indices].sum()), known_positions=len(known),
                   known_pairs=len(pairs), same_artist_pairs=sum(a == b for a, b in pairs),
                   distinct_credit_count=len(set(known)))


def summarize_group(queries, rows, mode, ks, size, credits, tail):
    n = len(queries)
    result = {"queries": n, "eligible_queries": sum(bool(getattr(q, mode)) for q in queries),
              "cold_item_positives": sum(q.cold_item_positives for q in queries)}
    result["unsupported_queries"] = n - result["eligible_queries"]
    result["user_coverage"] = sum(bool(len(rank.items)) for rank, _ in rows) / n if n else None
    always_masked = set(queries[0].history) if n and mode == "novel" else set()
    for q in queries[1:]:
        if always_masked:
            always_masked.intersection_update(q.history)
    eligible_catalog = size - len(always_masked) if n else 0
    result["eligible_catalog_union_size"] = eligible_catalog
    for label in ("eligible_positives", "union_size", "union_positives", "positive_fusion_positives"):
        result[label] = sum(d[label] for _, d in rows)
    for label in ("union_recall", "positive_fusion_recall"):
        values = [d[label] for _, d in rows if d[label] is not None]
        result[label] = float(np.mean(values)) if values else None
    result["metrics"] = {}
    for k in ks:
        m = result["metrics"][str(k)] = {}
        seen, counts = set(), Counter()
        eligible = []
        for q, (rank, diagnostics) in zip(queries, rows, strict=True):
            indices = rank.items[:k]
            counts.update(exposure(indices, credits, tail))
            seen.update(indices)
            fill = max(0, len(indices) - rank.native_count)
            counts.update(fill_positions=fill, queries_with_fill=int(fill > 0),
                          entirely_fill_queries=int(fill == len(indices) and fill > 0))
            metrics = ranking_metrics(indices, getattr(q, mode), k)
            if metrics is not None:
                eligible.append(metrics | {name: diagnostics[str(k)][name]
                                           for name in ("oracle_hit_rate", "oracle_recall")})
            counts.update({name: diagnostics[str(k)][name] for name in ("native_hits", "fill_hits")})
        m.update(counts)
        for metric in ("precision", "recall", "ndcg", "map", "hit_rate", "oracle_hit_rate", "oracle_recall"):
            m[metric] = float(np.mean([row[metric] for row in eligible])) if eligible else None
        m["catalog_coverage"] = len(seen) / eligible_catalog if eligible_catalog else None
        m["full_catalog_coverage"] = len(seen) / size
        m["long_tail_share"] = counts["tail"] / counts["positions"] if counts["positions"] else None
        m["known_credit_share"] = counts["known_positions"] / counts["positions"] if counts["positions"] else None
        m["distinct_artist_credits_per_list"] = counts["distinct_credit_count"] / n if n else None
        m["same_credit_pair_share"] = counts["same_artist_pairs"] / counts["known_pairs"] if counts["known_pairs"] else None
    return result

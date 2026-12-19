"""Query-local diagnostics for the frozen Hybrid; does not change its scorer."""

from collections import Counter
from itertools import combinations

import numpy as np

from src.evaluation.benchmark import PROTOCOLS
from src.models.hybrid import SOURCES, retrieve_head


def meaningful_mask(source, scores, als_trained_items):
    if source == "als":
        return np.isfinite(scores) & als_trained_items
    return np.isfinite(scores) & (scores > 0)


def collect(query, sources, limit, als_trained_items):
    heads = {mode: [] for mode in PROTOCOLS}
    evidence = {mode: [] for mode in PROTOCOLS}
    for source, scorer in zip(SOURCES, sources, strict=True):
        scores = scorer.score(query.listener) if query.listener >= 0 and len(query.history) else None
        if scores is not None:
            if scores.shape != als_trained_items.shape:
                raise ValueError("Source score axis differs from the frozen catalog")
            finite = np.isfinite(scores)
            meaningful = meaningful_mask(source, scores, als_trained_items)
        for mode in PROTOCOLS:
            novel = mode == "novel"
            head = retrieve_head(scores, limit, query.history if novel else ())
            heads[mode].append(head)
            if scores is None:
                evidence[mode].append((set(), set(), 0, 0, 0))
                continue
            relevant = np.fromiter(getattr(query, mode), dtype=np.int32)
            excluded = query.history if novel else ()
            evidence[mode].append((
                set(relevant[finite[relevant]]), set(relevant[meaningful[relevant]]),
                int(finite.sum() - np.count_nonzero(finite[list(excluded)])),
                int(meaningful.sum() - np.count_nonzero(meaningful[list(excluded)])),
                int(np.count_nonzero(meaningful[head.indices])),
            ))
    return heads, evidence


def attribution(relevant, finite, meaningful, union, positive, ranking, k):
    native_end = min(k, ranking.native_count)
    native = relevant.intersection(ranking.items[:native_end])
    fill = relevant.intersection(ranking.items[native_end:k])
    remaining = relevant - native - fill
    outside = remaining - union
    parts = {
        "native_hit": len(native), "fill_hit": len(fill),
        "outside_heads_no_finite_score": len(outside - finite),
        "outside_heads_finite_defaults_only": len((outside & finite) - meaningful),
        "outside_heads_meaningful_score": len(outside & meaningful),
        "in_heads_without_positive_fusion": len((remaining & union) - positive),
        "positive_fusion_below_k": len(remaining & positive),
    }
    if sum(parts.values()) != len(relevant):
        raise ValueError("Positive attribution failed to reconcile")
    return parts


def diagnose(query, mode, heads, evidence, fused, ranking, ks):
    relevant = getattr(query, mode)
    members = [set(head.indices) for head in heads]
    union = set().union(*members)
    positive = {i for i in union if fused is not None and np.isfinite(fused[i]) and fused[i] > 0}
    finite = set().union(*(row[0] for row in evidence))
    meaningful = set().union(*(row[1] for row in evidence))
    reached = len(relevant & union)
    counters = {
        "queries": 1, "eligible_queries": int(bool(relevant)), "eligible_positives": len(relevant),
        "cold_item_excluded": query.cold_item_positives,
        "prior_history_positives_excluded": len(query.repeat_allowed) - len(relevant),
        "with_fallback": int(ranking.native_count < len(ranking.items)),
        "all_fallback": int(len(ranking.items) > 0 and ranking.native_count == 0),
        "union_items": len(union), "union_positives": reached,
        "positive_fusion_positives": len(relevant & positive),
        "any_finite_positive": len(finite), "any_meaningful_positive": len(meaningful),
    }
    if relevant:
        counters["union_recall_sum"] = reached / len(relevant)
        counters["positive_fusion_recall_sum"] = len(relevant & positive) / len(relevant)
    for idx, name in enumerate(SOURCES):
        fin, supported, total_fin, total_supported, head_supported = evidence[idx]
        head = members[idx]
        exclusive = head - set().union(*(other for j, other in enumerate(members) if idx != j))
        for key, value in {
            "finite_items": total_fin, "meaningful_items": total_supported,
            "finite_positives": len(fin), "meaningful_positives": len(supported),
            "head_items": len(head), "head_default_items": len(head) - head_supported,
            "head_positives": len(head & relevant), "head_meaningful_positives": len(head & supported),
            "finite_positives_outside_head": len(fin - head),
            "meaningful_positives_outside_head": len(supported - head),
            "exclusive_items": len(exclusive), "exclusive_positives": len(exclusive & relevant),
            "empty_heads": int(not head), "meaningful_empty_heads": int(not head_supported),
        }.items():
            counters[f"source.{name}.{key}"] = value
    for (a, left), (b, right) in combinations(zip(SOURCES, members, strict=True), 2):
        key = f"overlap.{a}.{b}."
        size = len(left | right)
        common = len(left & right)
        counters.update({key + "intersection": common, key + "both_empty": int(not size),
                         key + "one_empty": int(bool(left) != bool(right)),
                         key + "jaccard_sum": common / size if size else 0})
    for k in ks:
        counters[f"k{k}.oracle_hits"] = int(reached > 0)
        counters[f"k{k}.oracle_recall_sum"] = min(k, reached) / len(relevant) if relevant else 0
        counters[f"k{k}.returned_positions"] = min(k, len(ranking.items))
        counters[f"k{k}.fill_positions"] = max(0, min(k, len(ranking.items)) - ranking.native_count)
        for key, value in attribution(relevant, finite, meaningful, union, positive, ranking, k).items():
            counters[f"k{k}.loss.{key}"] = value
    return counters


STRATA = ("all", "warm", "cold", "short", "long", *(f"meaningful_heads_{n}" for n in range(5)))


def collect_strata(totals, query, mode, values, evidence, short_history_max):
    keys = ["all", f"meaningful_heads_{sum(row[-1] > 0 for row in evidence)}"]
    if query.listener < 0:
        keys.append("cold")
    else:
        keys.extend(("warm", "short" if len(query.history) <= short_history_max else "long"))
    for key in keys:
        totals[mode][key].update(values)


def summaries(totals, ks):
    output = {}
    for mode, strata in totals.items():
        output[mode] = {}
        for key, counts in strata.items():
            data = dict(counts)
            n = counts["eligible_queries"]
            data.update(queries=counts["queries"], eligible_queries=n,
                        unsupported_queries=counts["queries"] - n)
            for metric in ("union_recall", "positive_fusion_recall"):
                data[metric] = counts[metric + "_sum"] / n if n else None
            for k in ks:
                data[f"k{k}.oracle_hit_rate"] = counts[f"k{k}.oracle_hits"] / n if n else None
                data[f"k{k}.oracle_recall"] = counts[f"k{k}.oracle_recall_sum"] / n if n else None
            for a, b in combinations(SOURCES, 2):
                pair = f"overlap.{a}.{b}."
                denominator = counts["queries"] - counts[pair + "both_empty"]
                data[pair + "mean_jaccard"] = counts[pair + "jaccard_sum"] / denominator if denominator else None
            output[mode][key] = data
    return output


def empty_totals():
    return {mode: {stratum: Counter() for stratum in STRATA} for mode in PROTOCOLS}

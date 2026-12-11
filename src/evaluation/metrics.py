"""Binary relevance ranking metrics with explicit zero-support semantics."""

import math


def ranking_metrics(recommended, relevant, k):
    if k < 1:
        raise ValueError("K must be positive")
    relevant = set(relevant)
    if not relevant:
        return None
    hits = 0
    dcg = ap = 0.0
    seen = set()
    for position, index in enumerate(recommended[:k], start=1):
        if index in relevant and index not in seen:
            hits += 1
            dcg += 1 / math.log2(position + 1)
            ap += hits / position
        seen.add(index)
    ideal = sum(1 / math.log2(position + 1) for position in range(1, min(k, len(relevant)) + 1))
    return {
        "precision": hits / k, "recall": hits / len(relevant), "ndcg": dcg / ideal,
        "map": ap / min(k, len(relevant)), "hit_rate": float(hits > 0),
    }

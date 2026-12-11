"""Full eligible catalog and validation-only model comparison."""

from dataclasses import dataclass
import hashlib
from time import perf_counter

import numpy as np
import pyarrow.parquet as pq
from scipy import sparse

from src.evaluation.metrics import ranking_metrics
from src.models.bundle import feature


PROTOCOLS = ("repeat_allowed", "novel")


@dataclass(frozen=True)
class Query:
    listener: int
    history: np.ndarray
    repeat_allowed: frozenset
    novel: frozenset
    cold_item_positives: int


def validation_queries(features, manifest):
    query = pq.read_table(feature(features, manifest, "evaluation", "validation_queries.parquet"))
    relevance = pq.read_table(feature(features, manifest, "evaluation", "validation_relevance.parquet"))
    counts = sparse.load_npz(feature(features, manifest, "interactions", "play_counts.npz"))
    listener_ids = relevance["user_id"].to_numpy()
    catalog = relevance["catalog_index"].to_numpy()
    prior = relevance["prior_training_pair"].to_numpy()
    repeat = relevance["repeat_allowed_catalog_positive"].to_numpy()
    novel = relevance["novel_catalog_positive"].to_numpy()
    if np.any(catalog < -1) or np.any(catalog >= counts.shape[1]):
        raise ValueError("Invalid catalog index in frozen evaluation relevance")
    result = []
    end = 0
    for q in query.to_pylist():
        user, begin, length = (q[key] for key in ("listener_index", "relevance_offset", "relevance_pairs"))
        if (begin != end or length < 1 or begin+length > len(catalog)
                or user < -1 or user >= counts.shape[0]):
            raise ValueError("Invalid validation query span")
        end = begin + length
        span = slice(begin, end)
        item = catalog[span]
        hist = counts.indices[counts.indptr[user]:counts.indptr[user+1]] if user >= 0 else np.empty(0, dtype=np.int32)
        seen = np.isin(item, hist)
        if (not np.all(listener_ids[span] == q["user_id"]) or q["history_items"] != len(hist)
                or not np.array_equal(prior[span], seen)
                or not np.array_equal(repeat[span], item >= 0)
                or not np.array_equal(novel[span], (item >= 0) & ~seen)
                or q["repeat_allowed_catalog_pairs"] != int(repeat[span].sum())
                or q["novel_catalog_pairs"] != int(novel[span].sum())):
            raise ValueError("Frozen validation relevance differs from the training-history rule")
        result.append(Query(user, hist, frozenset(map(int, item[repeat[span]])),
                            frozenset(map(int, item[novel[span]])), int(np.count_nonzero(item < 0))))
    if end != len(catalog):
        raise ValueError("Validation query list omits relevance rows")
    return result


def _results(rows, ks, catalog_size):
    data = {"queries": len(rows)}
    data["eligible_queries"] = sum(eligible for eligible, *_ in rows)
    data["unsupported_queries"] = len(rows) - data["eligible_queries"]
    data["queries_with_fallback"] = sum(fallback > 0 for _, fallback, _, _, _ in rows)
    data["all_fallback_queries"] = sum(fallback == len(items) and fallback > 0 for _, fallback, items, _, _ in rows)
    data["returned_items"] = sum(len(items) for _, _, items, _, _ in rows)
    data["fallback_items"] = sum(fallback for _, fallback, _, _, _ in rows)
    data["eligible_catalog_positives"] = sum(len(relevance) for _, _, _, relevance, _ in rows)
    data["cold_item_positives"] = sum(cold for *_, cold in rows)
    data["metrics"] = {}
    for k in ks:
        values = [ranking_metrics(items, relevance, k) for eligible, _, items, relevance, _ in rows if eligible]
        covered = {int(index) for _, _, items, _, _ in rows for index in items[:k]}
        metrics = {metric: float(np.mean([item[metric] for item in values])) if values else None
                   for metric in ("precision", "recall", "ndcg", "map", "hit_rate")}
        metrics["catalog_coverage"] = len(covered) / catalog_size if catalog_size else 0.0
        data["metrics"][str(k)] = metrics
    return data


def benchmark(model, queries, policy, ks, *, rank_query=None):
    result = {mode: [] for mode in PROTOCOLS}
    timing = []
    signatures = hashlib.sha256()
    for query in queries:
        begin = perf_counter()
        scores = model.score(query.listener) if rank_query is None else None
        for mode in PROTOCOLS:
            relevant = getattr(query, mode)
            exclusion = query.history if mode == "novel" else ()
            rank = (policy.rank(scores, max(ks), exclude=exclusion) if rank_query is None
                    else rank_query(query, mode, max(ks)))
            signatures.update(np.asarray([len(rank.items), rank.native_count], dtype="<i4").tobytes())
            signatures.update(np.asarray(rank.items, dtype="<i4").tobytes())
            result[mode].append((
                query.listener >= 0,
                (bool(relevant), len(rank.items) - rank.native_count, rank.items, relevant, query.cold_item_positives),
            ))
        timing.append((perf_counter() - begin) * 1000)
    return {
        "scope": "validation_full_eligible_training_catalog",
        "ranking_sha256": signatures.hexdigest(),
        "latency_ms_both_protocols": {
            "mean": float(np.mean(timing)), "p50": float(np.quantile(timing, 0.5)),
            "p95": float(np.quantile(timing, 0.95)),
        },
        "protocols": {
            mode: {population: _results(
                [row for warm, row in rows if population == "all" or warm == (population == "warm")],
                ks, len(policy.popularity_order),
            ) for population in ("all", "warm", "cold")} for mode, rows in result.items()
        },
    }


def selection_score(metrics):
    result = metrics["protocols"]["repeat_allowed"]["all"]["metrics"]["10"]["ndcg"]
    if result is None:
        raise ValueError("Validation has no eligible queries for model selection")
    return result

"""Execute and aggregate the separately authorized Phase 06 test protocol."""

from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
import hashlib

import numpy as np
import pyarrow.parquet as pq
from scipy import sparse

from src.evaluation.benchmark import PROTOCOLS, Query, _results
from src.evaluation.phase06_lock import TEST_INPUTS
from src.features.evaluation import assert_support, query_index
from src.models.bundle import feature
from src.preprocessing.clean import sha256
from src.preprocessing.finalize import read_json


SCOPES = ("all", "burst_utc_day", "outside_burst_utc_day")


def verify_test_files(lock_path: Path, approved_digest: str, evaluation: Path):
    digest = sha256(lock_path)
    if digest != approved_digest:
        raise ValueError(f"STOP: evaluation lock SHA-256 mismatch. Expected {approved_digest}, actual {digest}")
    lock = read_json(lock_path)
    if lock["status"] != "locked_pending_owner_test_authorization" or lock["test_scoring"] != "frozen":
        raise ValueError("STOP: lock does not contain the reviewed frozen protocol")
    if set(lock["expected_test_input_sha256"]) != set(TEST_INPUTS):
        raise ValueError("STOP: lock does not declare the two authorized test inputs")
    evidence = {}
    for name in TEST_INPUTS:
        expected = lock["expected_test_input_sha256"][name]
        actual = sha256(evaluation / name)
        if actual != expected:
            raise ValueError(f"STOP: {name} SHA-256 mismatch. Expected {expected}, actual {actual}")
        evidence[name] = {"expected": expected, "actual": actual, "match": True}
    return lock, evidence


@dataclass(frozen=True)
class Slice:
    repeat_allowed: frozenset[int]
    novel: frozenset[int]
    cold_item_positives: int
    events: int


@dataclass(frozen=True)
class TestQuery:
    query: Query
    scopes: dict[str, Slice]


def load_test_queries(features, declared, phase03, counts):
    evaluation = features / "evaluation"
    # The caller checks the approved lock. Keep the exact digests at this data access boundary too.
    for name in TEST_INPUTS:
        if sha256(evaluation / name) != declared[name]["actual"]:
            raise ValueError(f"STOP: {name} changed after authorization preflight")
    queries = pq.read_table(evaluation / "test_queries.parquet")
    relevance = pq.read_table(evaluation / "test_relevance.parquet")
    if not queries.equals(query_index(relevance, counts)):
        raise ValueError("Saved test query spans or history sizes differ from frozen relevance")
    assert_support(relevance, phase03["splits"]["test"])
    ids = relevance["catalog_index"].to_numpy()
    if np.any((ids < -1) | (ids >= counts.shape[1])):
        raise ValueError("Test relevance has invalid item indices")
    listener = relevance["listener_index"].to_numpy()
    prior = relevance["prior_training_pair"].to_numpy()
    repeat = relevance["repeat_allowed_catalog_positive"].to_numpy()
    novel = relevance["novel_catalog_positive"].to_numpy()
    burst = relevance["burst_events"].to_numpy()
    outside = relevance["outside_burst_events"].to_numpy()
    if np.any(burst < 0) or np.any(outside < 0) or np.any(burst + outside == 0):
        raise ValueError("Test slice event counts are invalid")
    result = []
    for row in queries.to_pylist():
        user, begin, size = (row[name] for name in ("listener_index", "relevance_offset", "relevance_pairs"))
        if not -1 <= user < counts.shape[0]:
            raise ValueError("Test query has an invalid training listener index")
        view = slice(begin, begin + size)
        items = ids[view]
        history = counts.indices[counts.indptr[user]:counts.indptr[user + 1]] if user >= 0 else np.empty(0, dtype=np.int32)
        seen = np.isin(items, history)
        if (not np.all(listener[view] == user) or not np.array_equal(seen, prior[view])
                or not np.array_equal(items >= 0, repeat[view])
                or not np.array_equal((items >= 0) & ~seen, novel[view])):
            raise ValueError("Test relevance disagrees with frozen catalog or training history")
        slices = {}
        for scope, events in zip(SCOPES, (burst[view] + outside[view], burst[view], outside[view]), strict=True):
            populated = events > 0
            if np.any(populated):
                slices[scope] = Slice(
                    frozenset(map(int, items[populated & repeat[view]])),
                    frozenset(map(int, items[populated & novel[view]])),
                    int(np.count_nonzero(populated & (items < 0))),
                    int(events.sum()),
                )
        all_ = slices["all"]
        result.append(TestQuery(Query(user, history, all_.repeat_allowed, all_.novel, all_.cold_item_positives), slices))
    return result


def long_tail(counts):
    plays = np.asarray(counts.sum(axis=0)).ravel()
    catalog = np.arange(len(plays))
    ordered = np.lexsort((catalog, plays))
    mask = np.zeros(len(plays), dtype=bool)
    mask[ordered[:4 * len(plays) // 5]] = True
    return mask


def _latency(values):
    if not values:
        return {"count": 0, "mean": None, "p50": None, "p95": None}
    return {"count": len(values), "mean": float(np.mean(values)),
            "p50": float(np.quantile(values, .5)), "p95": float(np.quantile(values, .95))}


def _summarize(rows, ks, tail):
    compact = [(bool(rel), len(rank.items) - rank.native_count, rank.items, rel, cold)
               for rank, rel, cold, _ in rows]
    result = _results(compact, ks, len(tail))
    result["held_out_events"] = sum(events for _, _, _, events in rows)
    result["user_coverage"] = sum(bool(len(rank.items)) for rank, *_ in rows) / len(rows) if rows else 0.0
    for k in ks:
        ranks, n_tail, fill = 0, 0, 0
        for rank, *_ in rows:
            selection = rank.items[:k]
            ranks += len(selection)
            n_tail += int(tail[selection].sum())
            fill += max(0, len(selection) - rank.native_count)
        m = result["metrics"][str(k)]
        m["long_tail_recommendation_share"] = n_tail / ranks if ranks else 0.0
        m["returned_positions"] = ranks
        m["fallback_positions"] = fill
        m["queries_with_fallback"] = sum(len(rank.items[:k]) > rank.native_count for rank, *_ in rows)
        m["all_fallback_queries"] = sum(bool(len(rank.items[:k])) and rank.native_count == 0 for rank, *_ in rows)
    return result


def evaluate(model, queries, policy, ks, tail, *, rank_query=None):
    rows = {mode: {scope: [] for scope in SCOPES} for mode in PROTOCOLS}
    timings = {cohort: [] for cohort in ("all", "warm", "cold")}
    cold_rankings = None
    cold_initial_ms = None
    signature = hashlib.sha256()
    for item in queries:
        start = perf_counter()
        q = item.query
        warm = q.listener >= 0
        # Every cold query has listener index -1, empty history and the same eligible catalog.
        # Score that exact request once, then reuse the two rankings while counting all queries.
        if not warm and cold_rankings is not None:
            rankings = cold_rankings
        else:
            scores = model.score(q.listener) if rank_query is None else None
            rankings = {
                mode: (
                    policy.rank(scores, max(ks), exclude=q.history if mode == "novel" else ())
                    if rank_query is None else rank_query(q, mode, max(ks))
                ) for mode in PROTOCOLS
            }
            if not warm:
                cold_rankings = rankings
                cold_initial_ms = (perf_counter() - start) * 1000
        elapsed = (perf_counter() - start) * 1000
        timings["all"].append(elapsed)
        timings["warm" if warm else "cold"].append(elapsed)
        for mode, rank in rankings.items():
            signature.update(np.asarray([len(rank.items), rank.native_count], dtype="<i4").tobytes())
            signature.update(np.asarray(rank.items, dtype="<i4").tobytes())
            for scope, part in item.scopes.items():
                rows[mode][scope].append((warm, (rank, getattr(part, mode), part.cold_item_positives, part.events)))
    return {
        "ranking_sha256": signature.hexdigest(),
        "latency_ms_both_protocols": {cohort: _latency(values) for cohort, values in timings.items()},
        "cold_initial_ranking_ms": cold_initial_ms,
        "cold_cached_queries": max(0, len(timings["cold"]) - 1),
        "protocols": {
            mode: {scope: {
                cohort: _summarize([row for warm, row in tagged if cohort == "all" or warm == (cohort == "warm")], ks, tail)
                for cohort in ("all", "warm", "cold")
            } for scope, tagged in scopes.items()}
            for mode, scopes in rows.items()
        },
    }


def frozen_counts(features, manifest):
    return sparse.load_npz(feature(features, manifest, "interactions", "play_counts.npz"))

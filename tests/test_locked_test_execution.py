"""Verify fail-closed input checks and slice-preserving test aggregation."""

import json

import numpy as np
import pytest

from src.evaluation.benchmark import Query
from src.evaluation.locked_test import Slice, TestQuery as EvaluationQuery, evaluate, verify_test_files
from src.models.contracts import RankingPolicy
from src.preprocessing.clean import sha256


def test_hash_mismatch_stops_before_scoring(tmp_path):
    names = ("test_queries.parquet", "test_relevance.parquet")
    for name in names:
        (tmp_path / name).write_bytes(name.encode())
    expected = {name: sha256(tmp_path / name) for name in names}
    lock = tmp_path / "lock.json"
    lock.write_text(json.dumps({
        "status": "locked_pending_owner_test_authorization", "test_scoring": "frozen",
        "expected_test_input_sha256": expected,
    }))
    with pytest.raises(ValueError, match="lock SHA-256 mismatch"):
        verify_test_files(lock, "b" * 64, tmp_path)
    assert all(row["match"] for row in verify_test_files(lock, sha256(lock), tmp_path)[1].values())
    (tmp_path / names[1]).write_bytes(b"different")
    with pytest.raises(ValueError, match=r"STOP: test_relevance.parquet SHA-256 mismatch"):
        verify_test_files(lock, sha256(lock), tmp_path)


def test_query_slice_keeps_same_ranking_and_cold_fallback():
    class Scorer:
        calls = []

        def score(self, user):
            self.calls.append(user)
            return np.array([4., 2., 1.]) if user >= 0 else None

    no_history = np.empty(0, dtype=np.int32)
    cold = EvaluationQuery(
        Query(-1, no_history, frozenset({0}), frozenset({0}), 1),
        {"all": Slice(frozenset({0}), frozenset({0}), 1, 2),
         "burst_utc_day": Slice(frozenset(), frozenset(), 1, 1),
         "outside_burst_utc_day": Slice(frozenset({0}), frozenset({0}), 0, 1)},
    )
    warm = EvaluationQuery(
        Query(0, np.array([0]), frozenset({1}), frozenset({1}), 0),
        {"all": Slice(frozenset({1}), frozenset({1}), 0, 1),
         "burst_utc_day": Slice(frozenset({1}), frozenset({1}), 0, 1)},
    )
    scorer = Scorer()
    result = evaluate(scorer, [cold, cold, warm], RankingPolicy(np.array([0, 1, 2])),
                      [1, 2], np.array([False, True, True]))
    assert scorer.calls == [-1, 0]
    novel = result["protocols"]["novel"]
    assert novel["burst_utc_day"]["cold"]["unsupported_queries"] == 2
    assert novel["outside_burst_utc_day"]["cold"]["metrics"]["1"]["fallback_positions"] == 2
    assert novel["burst_utc_day"]["warm"]["metrics"]["1"]["ndcg"] == 1
    assert novel["burst_utc_day"]["warm"]["metrics"]["1"]["long_tail_recommendation_share"] == 1

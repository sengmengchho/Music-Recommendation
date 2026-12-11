"""Hand-calculated ranking and fair-cohort denominator tests."""

import math

import numpy as np
import pytest

from src.evaluation.benchmark import Query, benchmark
from src.evaluation.metrics import ranking_metrics
from src.models.contracts import RankingPolicy


def test_hand_calculated_metrics_and_duplicate_prediction():
    result = ranking_metrics([8, 8, 3, 4], {8, 3, 5}, 3)
    assert result["precision"] == pytest.approx(2/3)
    assert result["recall"] == pytest.approx(2/3)
    assert result["ndcg"] == pytest.approx((1 + .5) / (1 + 1/math.log2(3) + .5))
    assert result["map"] == pytest.approx((1+2/3)/3)
    assert result["hit_rate"] == 1
    assert ranking_metrics([], {8}, 5) == dict.fromkeys(result, 0)
    assert ranking_metrics([8], set(), 5) is None


def test_same_candidates_and_explicit_unsupported_cohorts():
    class Fixture:
        def score(self, user):
            return np.array([3., 2., 1.]) if user == 0 else None

    policy = RankingPolicy(np.array([0, 1, 2]))
    queries = [
        Query(0, np.array([0]), frozenset({0, 1}), frozenset({1}), 0),
        Query(-1, np.array([], dtype=int), frozenset(), frozenset(), 1),
    ]
    result = benchmark(Fixture(), queries, policy, [1, 2])
    for kind in ("repeat_allowed", "novel"):
        all_ = result["protocols"][kind]["all"]
        assert (all_["queries"], all_["eligible_queries"], all_["unsupported_queries"]) == (2, 1, 1)
        assert result["protocols"][kind]["cold"]["all_fallback_queries"] == 1
        assert all_["metrics"]["1"]["ndcg"] == 1
        assert all_["cold_item_positives"] == 1

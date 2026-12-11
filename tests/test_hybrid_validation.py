"""Check cache/live equivalence and keep holdout filtering before retrieval."""

import numpy as np

from src.evaluation.benchmark import Query, benchmark
from src.evaluation.hybrid_validation import cache_heads, cached_ranker, live_ranker
from src.models.contracts import RankingPolicy
from src.models.hybrid import Fusion
from src.models.verification import assert_same_ranking


class Scorer:
    def __init__(self, scores):
        self.scores = np.asarray(scores)

    def score(self, user):
        assert user >= 0
        return self.scores


def test_cache_live_equivalence_with_cold_and_unsupported_queries():
    queries = [
        Query(0, np.array([0]), frozenset({0, 2}), frozenset({2}), 0),
        Query(-1, np.array([], dtype=np.int32), frozenset(), frozenset(), 1),
    ]
    sources = tuple(Scorer([4., 1., 3.]) for _ in range(4))
    ranker = RankingPolicy(np.array([0, 1, 2]))
    policy = Fusion("minmax", (.25, .25, .25, .25))
    cache, _, _ = cache_heads(queries, sources, 2, 3)
    assert cache[id(queries[0])]["novel"][0].indices.tolist() == [2, 1]
    cached = benchmark(None, queries, ranker, [1], rank_query=cached_ranker(policy, 2, ranker, cache))
    live = benchmark(None, queries, ranker, [1], rank_query=live_ranker(policy, 2, ranker, sources))
    assert_same_ranking(cached, live)
    assert live["protocols"]["novel"]["all"]["metrics"]["1"]["ndcg"] == 1
    assert live["protocols"]["novel"]["cold"]["all_fallback_queries"] == 1
    assert live["protocols"]["novel"]["cold"]["unsupported_queries"] == 1

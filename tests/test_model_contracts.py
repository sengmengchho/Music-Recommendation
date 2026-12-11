"""Tie, filtering, fill and unseen-index contract fixtures."""

import numpy as np

from src.models.contracts import RankingPolicy, known_user


def test_ties_filters_and_fallback_share_order():
    policy = RankingPolicy(np.array([3, 1, 0, 2]))
    scores = np.array([0.9, 0.9, 0.9, -np.inf])
    tied = policy.rank(scores, 2)
    assert tied.items.tolist() == [0, 1] and tied.native_count == 2
    filtered = policy.rank(scores, 4, exclude=[0, -1, 99], candidates=[0, 1, 1, 3, -1])
    assert filtered.items.tolist() == [1, 3] and filtered.native_count == 1
    assert policy.rank(None, 3, exclude=[3]).items.tolist() == [1, 0, 2]
    assert not known_user(-1, 4) and not known_user(4, 4) and known_user(0, 4)

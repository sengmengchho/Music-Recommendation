"""Sparse content profiles support seed ranking, missing data and reload."""

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from src.features.content import user_profiles
from src.models.content_based import ContentBased
from src.models.contracts import RankingPolicy


def test_seed_and_profile_recognize_unknown_and_missing_inputs():
    vectors = csr_matrix([[1., 0.], [1., 0.], [0., 1.], [0., 0.]])
    profiles = user_profiles(csr_matrix([[1, 0, 0, 0], [0, 0, 0, 0]]), vectors)
    model = ContentBased(vectors, profiles)
    policy = RankingPolicy(np.array([2, 0, 3, 1]))
    assert model.score(-1) is None and model.score(1) is None
    assert model.similar(0, policy, 3).items.tolist() == [1, 2, 3]
    assert model.similar(-1, policy, 2).items.tolist() == [2, 0]
    assert policy.rank(model.score(0), 3).items.tolist() == [0, 1, 2]
    with pytest.raises(ValueError, match="aligned"):
        ContentBased(vectors, csr_matrix((1, 3)))

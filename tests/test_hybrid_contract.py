"""Verify bounded candidate retrieval, fusion, and cold fallback."""

import numpy as np
import pytest

from src.models.contracts import RankingPolicy
from src.models.hybrid import Fusion, retrieve_head


def test_bounded_union_normalizes_and_respects_novel_history():
    blank = retrieve_head(None, 2)
    content = retrieve_head(np.array([np.nan, .8, -np.inf, .6]), 2)
    als = retrieve_head(np.array([-np.inf, .4, .9, -np.inf]), 2)
    model = Fusion("minmax", (0, .4, 0, .6))
    score = model.score((blank, content, blank, als), 8, 4)
    np.testing.assert_array_equal(score, [-np.inf, .4, .6, -np.inf])
    order = RankingPolicy(np.array([0, 3, 1, 2]))
    assert order.rank(score, 4).items.tolist() == [2, 1, 0, 3]
    novel = retrieve_head(np.array([.9, .8, .8, -np.inf]), 1, exclude=[0, -1, 9])
    assert novel.indices.tolist() == [1]
    assert model.score((blank, blank, blank, blank), 8, 4) is None


def test_adaptive_weights_renormalize_without_personalizing_cold_queries():
    blank = retrieve_head(None, 1)
    pop = retrieve_head(np.array([2., 1.]), 1)
    content = retrieve_head(np.array([1., 2.]), 1)
    config = Fusion("reciprocal_rank", (.1, .2, .2, .5), (.1, .7, 0., .2), 5)
    heads = pop, content, blank, blank
    np.testing.assert_allclose(config.active_weights(heads, 2), [.125, .875, 0, 0])
    np.testing.assert_allclose(config.active_weights(heads, 8), [1/3, 2/3, 0, 0])
    assert config.score(heads, 0, 2) is None
    assert config.score((pop, blank, blank, blank), 3, 2) is None
    with pytest.raises(ValueError, match="sum"):
        Fusion("minmax", (1., 1., 0., 0.))

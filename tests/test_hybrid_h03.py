from hashlib import sha256
from types import SimpleNamespace

import numpy as np
import pytest

from src.evaluation.benchmark import Query
from src.evaluation.hybrid_h01 import collect
from src.evaluation.hybrid_h03 import holm_family, relevant_rank_changes, seal_heads, update_head_digests, weighted_rrf
from src.models.contracts import Ranking, RankingPolicy
from src.models.hybrid import Fusion, retrieve_head


def test_rrf_one_based_weighting_and_absent_items():
    blank = retrieve_head(None, 2)
    heads = [retrieve_head(np.array([3., 2., -np.inf, -np.inf]), 2),
             retrieve_head(np.array([-np.inf, 3., 2., -np.inf]), 2), blank, blank]
    rule = Fusion("minmax", (.1, .4, .1, .4))
    out = weighted_rrf(heads, rule, 2, 4, 60)
    assert out[:3] == pytest.approx([.2, .2 * 61 / 62 + .8, .8 * 61 / 62])
    assert not np.isfinite(out[3])
    assert RankingPolicy(np.array([3, 2, 1, 0])).rank(out, 4).items.tolist() == [1, 2, 0, 3]
    with pytest.raises(ValueError, match="constant 60"):
        weighted_rrf(heads, rule, 2, 4, 50)


def test_constant_scores_order_by_index_and_final_rank_is_deterministic():
    empty = retrieve_head(None, 3)
    constant = retrieve_head(np.array([7., 7., 7., -np.inf]), 3)
    assert constant.indices.tolist() == [0, 1, 2]
    rule = Fusion("minmax", (.1, .4, .1, .4))
    scores = weighted_rrf([empty, constant, empty, empty], rule, 1, 4, 60)
    assert scores[:3] == pytest.approx([1., 61 / 62, 61 / 63])
    rank = RankingPolicy(np.array([3, 1, 2, 0]))
    assert rank.rank(scores, 3).items.tolist() == [0, 1, 2]
    assert rank.rank(scores, 3, exclude=[0]).items.tolist() == [1, 2, 3]


def test_meaningful_vs_defaults_and_identical_digests_with_masks():
    q = Query(0, np.array([1]), frozenset({0, 1, 2}), frozenset({0, 2}), 0)
    scores = [None, [2., 2., -np.inf], None, [0., 0., 0.]]
    scorers = [SimpleNamespace(score=lambda _, scores=v: None if scores is None else np.array(scores))
               for v in scores]
    heads, evidence = collect(q, scorers, 3, np.array([False, True, False]))
    seal_heads(heads)
    assert 1 in heads["repeat_allowed"][-1].indices and 1 not in heads["novel"][-1].indices
    assert evidence["novel"][-1][:2] == ({0, 2}, set())
    with pytest.raises(ValueError, match="read-only"):
        heads["novel"][-1].indices[0] = 1
    a, b = sha256(), sha256()
    union = update_head_digests(a, b, heads["novel"])
    x, y = sha256(), sha256()
    assert update_head_digests(x, y, heads["novel"]) == union == {0, 2}
    assert (a.hexdigest(), b.hexdigest()) == (x.hexdigest(), y.hexdigest())
    rule = Fusion("minmax", (.1, .4, .1, .4))
    rrf = weighted_rrf(heads["novel"], rule, 1, 3, 60)
    out = RankingPolicy(np.array([1, 2, 0])).rank(rrf, 3, exclude=q.history)
    assert out.native_count == 2 and sorted(out.items) == [0, 2]


def test_popularity_only_uses_independent_fill_and_no_history_also_falls_back():
    top = retrieve_head(np.array([8., 7., 6.]), 2)
    empty = retrieve_head(None, 2)
    fusion = Fusion("minmax", (.1, .4, .1, .4))
    assert weighted_rrf([top, empty, empty, empty], fusion, 1, 3, 60) is None
    assert weighted_rrf([top, top, empty, empty], fusion, 0, 3, 60) is None
    policy = RankingPolicy(np.array([2, 1, 0]))
    assert policy.rank(None, 2, exclude=[2]).items.tolist() == [1, 0]


def test_rank_change_bins_and_exact_holm_family():
    a, b = Ranking(np.array([0, 1, 3]), 3), Ranking(np.array([1, 2, 0]), 3)
    assert relevant_rank_changes(a, b, {0, 1, 2, 3}, 3) == dict(
        entered=1, exited=1, moved_up=1, moved_down=1, same_position=0)
    assert holm_family(.008, .02)["adjusted"] == pytest.approx({"H02": .024, "H03": .04, "H04": 1})
    assert holm_family(.008, .001)["adjusted"] == pytest.approx({"H02": .016, "H03": .003, "H04": 1})

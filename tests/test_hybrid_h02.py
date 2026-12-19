from types import SimpleNamespace

import numpy as np
import pytest

from scripts.hybrid_h02 import parity_then_expand
from src.evaluation.benchmark import Query
from src.evaluation.hybrid_h02 import anchor_positive, nested_heads, paired_statistics, score_readout, summarize_group
from src.models.contracts import RankingPolicy
from src.models.hybrid import Fusion, retrieve_head


def test_nested_256_512_ties_masks_empty_and_undersized():
    scores = np.ones(620)
    short = np.full(620, -np.inf)
    short[1] = 1
    short[600] = 2
    scorers = [SimpleNamespace(score=lambda _, v=v: v) for v in (scores, short, None, None)]
    q = Query(0, np.array([1, 2]), frozenset(), frozenset(), 0)
    result = nested_heads(q, scorers, 620, 256, 512)
    ref, exp = result["repeat_allowed"]
    assert ref[0].indices.tolist() == list(range(256))
    assert exp[0].indices.tolist() == list(range(512))
    assert len(ref[1].indices) == len(exp[1].indices) == 2
    assert len(exp[2].indices) == 0
    ref, exp = result["novel"]
    assert ref[0].indices[-1] == 257 and exp[0].indices[-1] == 513
    assert exp[1].indices.tolist() == [600]
    assert len(set(exp[0].indices)) == 512


def test_actual_head_rescales_and_anchor_only_measures_positive_union():
    raw = [None, np.array([5., 3., 2., -np.inf]), np.array([3., -np.inf, 1., -np.inf]), None]
    control = [retrieve_head(v, 2) for v in raw]
    expanded = [retrieve_head(v, 3) for v in raw]
    rule = Fusion("minmax", (.1, .4, .1, .4))
    active = rule.active_weights(control, 1)
    assert active == pytest.approx([0, .8, .2, 0])
    ref, alt = (rule.score(h, 1, 4) for h in (control, expanded))
    assert not np.isfinite(ref[1]) and alt[1] > 0
    assert anchor_positive(control, expanded, rule, 1) == {0}
    policy = RankingPolicy(np.array([3, 2, 1, 0]))
    choice = policy.rank(alt, 3)
    assert choice.items.tolist() == [0, 1, 3] and choice.native_count == 2
    out = score_readout({0, 2, 3}, expanded, alt, choice, [3])
    assert out["union_size"] == 3 and out["union_positives"] == 2
    assert out["3"]["native_hits"] == 1 and out["3"]["fill_hits"] == 1


def test_novel_catalog_coverage_and_artist_denominators():
    q = Query(0, np.array([3]), frozenset({0}), frozenset({0}), 1)
    rank = RankingPolicy(np.array([0, 1, 2, 3])).rank(None, 3, exclude=q.history)
    readout = score_readout(q.novel, [retrieve_head(None, 2)], None, rank, [3])
    summary = summarize_group([q], [(rank, readout)], "novel", [3], 4,
                              {0: "artist", 1: "artist"}, np.array([True, False, True, False]))
    m = summary["metrics"]["3"]
    assert m["catalog_coverage"] == 1 and m["full_catalog_coverage"] == .75
    assert m["known_pairs"] == 1 and m["same_credit_pair_share"] == 1
    assert m["long_tail_share"] == pytest.approx(2 / 3) and m["fill_hits"] == 1


def test_reference_mismatch_blocks_candidate():
    calls = []

    def replay(arm):
        calls.append(arm)
        return {"scope": "validation", "ranking_sha256": "actual"}

    with pytest.raises(ValueError, match="ranking_sha256"):
        parity_then_expand({"scope": "validation", "ranking_sha256": "expected"}, {}, replay)
    assert calls == [0]


def test_paired_inference_respects_zero_effect_and_holm():
    spec = {"seed": 42, "bootstrap_replicates": 1000, "permutation_replicates": 1000}
    same = paired_statistics([.1] * 10, [.1] * 10, [0, 1] * 5, spec, "repeat_allowed")
    assert same["ci95"] == [0, 0] and same["holm_provisional_p"] == 1
    assert same["noninferiority_pass"] and not same["minimum_gain_pass"]
    positive = paired_statistics([.1] * 10, [.2] * 10, [0, 1] * 5, spec, "novel")
    assert positive["ci95"] == pytest.approx([.1, .1])
    assert "holm_provisional_p" not in positive
    primary = paired_statistics([.1] * 10, [.2] * 10, [0, 1] * 5, spec, "repeat_allowed")
    assert primary["holm_provisional_p"] == pytest.approx(3 * primary["permutation_one_sided_p"])

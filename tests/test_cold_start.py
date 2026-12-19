from dataclasses import replace

import numpy as np
import pytest
from scipy import sparse

from src.models.cold_start import ColdStart, Observation, credit_items
from src.models.contracts import RankingPolicy
from src.models.hybrid import Fusion


@pytest.fixture
def recommender():
    vectors = sparse.csr_matrix(np.array([
        [1, 0], [1, 0], [1, 0], [0, 1], [0, 1], [0, 0], [0, 1],
    ], dtype=np.float32))
    graph = sparse.csr_matrix(np.array([
        [0, 0.7, 0.7, 0], [0.7, 0, 0, 0], [0.7, 0, 0, 0], [0, 0, 0, 0],
    ], dtype=np.float32))
    return ColdStart(
        np.array(list("ABCDEFG"), dtype="S"), vectors, np.array([0, 1, 2, 4]), graph,
        np.array([3, 2, 1, 7, 6, 5, 4], dtype=float),
        RankingPolicy(np.array([3, 4, 5, 6, 0, 1, 2])),
        Fusion("minmax", (.1, .2, .4, .3), (.1, .4, .1, .4), 10000),
        100, 5, 2, lambda: iter([(0, "Artist One"), (1, "Artist One"), (2, "Artist One"),
                                (3, "Ambiguous"), (4, "AMBIGUOUS"), (6, "Artist & Other")]),
    )


def request(model, route, **kwargs):
    options = {"protocol": "novel", "k": 5, "query_at": 110}
    return model.recommend(route=route, **(options | kwargs))


@pytest.mark.parametrize("route", ["popularity", "item_knn", "content_track", "hybrid"])
def test_unknown_does_not_index_last_item(recommender, route):
    result = request(recommender, route, seeds=[Observation("unknown", 106), Observation("音楽", 106)])
    assert result.ranking.items.tolist() == [3, 4, 5, 6, 0]
    assert result.ranking.native_count == 0 and result.fallback_count == 5
    assert result.unknown_recordings == 2


@pytest.mark.parametrize("route", ["item_knn", "content_track"])
def test_track_seed_deduplication_novelty_ties_and_fill(recommender, route):
    seed = Observation("A", 105)
    result = request(recommender, route, seeds=[seed, seed])
    assert result.ranking.items.tolist() == [1, 2, 3, 4, 5]
    assert result.ranking.native_count == 2 and result.fallback_count == 3
    assert result.unknown_recordings == 0
    assert request(recommender, route, seeds=[seed], k=1).ranking.items.tolist() == [1]


def test_content_repeat_policy_keeps_known_context_eligible(recommender):
    seed = Observation("A", 101)
    repeat = request(recommender, "content_track", seeds=[seed], protocol="repeat_allowed")
    novel = request(recommender, "content_track", seeds=[seed])
    assert repeat.ranking.items[0] == 0 and 0 not in novel.ranking.items


def test_artist_whole_credit_cap_and_ambiguity(recommender):
    status, indices = credit_items(" ARTIST one ", recommender.artist_catalog(), 2)
    assert status == "resolved" and indices == (0, 1)
    artist = request(recommender, "content_artist", artist_seed=Observation("Artist one", 105))
    assert artist.artist_status == "resolved" and artist.ranking.native_count == 3
    assert artist.ranking.items[0] == 0
    for name, expected in [("ambiguous", "ambiguous"), ("Other", "unknown")]:
        result = request(recommender, "content_artist", artist_seed=Observation(name, 105))
        assert result.artist_status == expected and result.fallback_count == 5


@pytest.mark.parametrize("size", [1, 3, 5])
@pytest.mark.parametrize("route", ["few_knn", "few_content", "hybrid"])
def test_few_listen_context_uses_earliest_distinct_known_items(recommender, size, route):
    history = [Observation(key, time) for time, key in enumerate("AEDACB?", 101)][::-1]
    result = request(recommender, route, history=history, prefix_size=size)
    excluded = [0, 4, 3, 2, 1][:size]
    assert result.prefix_size == size and not set(excluded) & set(result.ranking.items)
    assert len(result.ranking.items) == min(5, 7 - size)
    assert result.unknown_recordings == 1
    assert result.fallback_count + result.ranking.native_count == len(result.ranking.items)


def test_adaptive_weights_drop_missing_sources(recommender):
    result = request(recommender, "hybrid", seeds=[Observation("D", 101)])
    assert result.source_sizes[1] > 0 and result.source_sizes[2:] == (0, 0)
    assert result.active_weights == pytest.approx((.2, .8, 0, 0))
    result = request(recommender, "hybrid", seeds=[Observation("F", 101)])
    assert result.active_weights is None and result.fallback_count == 5
    assert 5 not in result.ranking.items


@pytest.mark.parametrize("field", ["history", "seeds", "artist_seed"])
@pytest.mark.parametrize("timestamp", [110, 111])
def test_future_and_equal_time_are_rejected(recommender, field, timestamp):
    obs = Observation("A", timestamp)
    with pytest.raises(ValueError, match="strictly"):
        request(recommender, "hybrid", **{field: obs if field == "artist_seed" else [obs]})


def test_future_fit_cutoff_and_tied_prefix_order(recommender):
    with pytest.raises(ValueError, match="cutoff"):
        request(recommender, "hybrid", query_at=99)
    result = request(recommender, "few_knn", history=[Observation("B", 104), Observation("A", 104)])
    assert result.prefix_size == 1 and 0 not in result.ranking.items and result.ranking.items[0] == 1


def test_bounded_heads_and_no_matrix_densification(recommender, monkeypatch):
    convert = sparse.csr_matrix.toarray

    def single_row(matrix, *args, **kwargs):
        assert matrix.shape == (1, recommender.vectors.shape[1])
        return convert(matrix, *args, **kwargs)

    monkeypatch.setattr(sparse.csr_matrix, "toarray", single_row)
    limited = replace(recommender, head_limit=2)
    result = request(limited, "hybrid", seeds=[Observation("A", 101)], k=2)
    assert result.source_sizes == (2, 2, 2, 0)
    assert len(result.ranking.items) == 2
    with pytest.raises(ValueError, match="misaligned"):
        replace(recommender, vectors=np.zeros((7, 2)))


def test_feasibility_helpers_keep_folds_balanced_and_prefix_chronological():
    from collections import defaultdict

    from scripts.cold_start_feasibility import add_prefix, donor_folds, support

    users = list(range(21))
    folds = donor_folds(users, 5, 42)
    assert folds == donor_folds(users[::-1], 5, 42)
    assert sorted(list(folds.values()).count(fold) for fold in range(5)) == [4, 4, 4, 4, 5]
    prefixes = defaultdict(dict)
    add_prefix(prefixes, 1, np.array([3, 1, 1, 2]), np.array([9, 7, 8, 9]), 3)
    add_prefix(prefixes, 1, np.array([3, 4, 5]), np.array([5, 7, 10]), 3)
    assert tuple(prefixes[1]) == (3, 1, 4)
    assert support({1: {1, 3, 7}, 2: {1}, 3: set()}, {1: set(prefixes[1]), 2: {1}}) == {
        "repeat_allowed": {"listeners": 2, "pairs": 4},
        "novel": {"listeners": 1, "pairs": 1},
    }

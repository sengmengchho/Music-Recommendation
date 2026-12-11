"""Popularity reach and frequency semantics from training CSR."""

import numpy as np
from scipy.sparse import csr_matrix

from src.models.popularity import Popularity, popularity_scores


def test_play_and_distinct_listener_scores_round_trip(tmp_path):
    csr = csr_matrix([[5, 2, 0], [0, 1, 0]])
    assert popularity_scores(csr, "play_count", 1).tolist() == [5.0, 3.0, -np.inf]
    reach = popularity_scores(csr, "unique_users", 1)
    assert reach.tolist() == [1.0, 2.0, -np.inf]
    model = Popularity(reach)
    model.save(tmp_path)
    np.testing.assert_array_equal(Popularity.load(tmp_path).score(-1), reach)
    assert np.load(tmp_path / "fallback_order.npy").tolist() == [1, 0, 2]

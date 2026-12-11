"""Exact supported cosine with ties, bounded neighbors and unseen handling."""

import numpy as np
from scipy.sparse import csr_matrix

from src.models.item_knn import ItemKNN, neighbor_graph, truncate_graph


def test_binary_cosine_matches_hand_calculation_and_filters():
    counts = csr_matrix([[2, 1, 1, 0], [1, 2, 0, 0], [1, 0, 1, 1]])
    ids, graph, max_block = neighbor_graph(counts, minimum=2, shared=2, k=2, working_rows=1, shrink=0)
    assert ids.tolist() == [0, 1, 2]
    assert max_block <= len(ids)
    np.testing.assert_allclose(graph[0].data, [2/np.sqrt(6)] * 2, rtol=1e-6)
    assert not graph[1, 2] and not graph[0, 0]
    single = truncate_graph(graph, 1)
    assert single[0].indices.tolist() == [1]
    model = ItemKNN(ids, single, counts[:, ids], counts.shape[1])
    assert model.score(-1) is None and np.isneginf(model.score(0)[3])

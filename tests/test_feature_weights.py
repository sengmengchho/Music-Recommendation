"""Confirm the installed implicit confidence contract with fixed factors."""

import numpy as np
from implicit.cpu.als import AlternatingLeastSquares
from scipy.sparse import csr_matrix
from threadpoolctl import threadpool_limits

from src.features.weights import sparse_weights


def test_confidence_uses_unit_base_and_implicit_alpha_one():
    counts = csr_matrix([[2, 0]])
    log, confidence = sparse_weights(counts, alpha=40.0)
    expected = 1 + 40 * np.log(3)
    assert log.nnz == confidence.nnz == 1
    np.testing.assert_allclose(log.data, [np.log(3)], rtol=1e-6)
    np.testing.assert_allclose(confidence.data, [expected], rtol=1e-6)
    # Recalculate from fixed toy factors. No model fit and no real data.
    with threadpool_limits(1, "blas"):
        solver = AlternatingLeastSquares(factors=1, regularization=0.5, alpha=1, num_threads=1)
        solver.item_factors = np.array([[1], [2]], dtype=np.float32)
        np.testing.assert_allclose(
            solver.recalculate_user(0, confidence), [expected / (expected + 4 + .5)], rtol=1e-6,
        )

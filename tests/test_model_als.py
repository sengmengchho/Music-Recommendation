"""Test approved confidence semantics and factor reload with no real data."""

from pathlib import Path

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from src.models.als import ALS, confidence_from_log
from src.models.bundle import feature


def test_confidence_changes_only_observed_entries():
    weighted = confidence_from_log(csr_matrix([[np.log(3), 0]], dtype=np.float32), 40)
    assert weighted.nnz == 1 and weighted[0, 1] == 0
    assert weighted[0, 0] == pytest.approx(1 + 40 * np.log(3))
    assert confidence_from_log(csr_matrix([[np.log(3), 0]]), 20)[0, 0] == pytest.approx(1 + 20*np.log(3))


def test_private_factor_reload_and_unknown_index(tmp_path):
    model = ALS(np.array([[1, 2], [0, 0]], dtype=np.float32), np.array([[4, 5], [1, 0]], dtype=np.float32))
    model.save(tmp_path)
    restored = ALS.load(tmp_path)
    assert restored.score(-1) is None and restored.score(1) is None
    np.testing.assert_array_equal(restored.score(0), [14, 1])


def test_phase05_rejects_test_feature_access():
    with pytest.raises(ValueError, match="validation"):
        feature(Path("."), {}, "evaluation", "test_relevance.parquet")

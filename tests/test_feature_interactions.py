"""Sparse interaction fixtures reconcile repeat plays and reject unseen IDs."""

import numpy as np
import pytest

from src.features.interactions import play_counts


def test_repeats_accumulate_without_losing_empty_dimensions():
    matrix = play_counts(np.array([0, 0, 1]), np.array([2, 2, 0]), (3, 4))
    assert matrix.shape == (3, 4)
    assert matrix.nnz == 2 and matrix.sum() == 3
    assert matrix[0, 2] == 2 and matrix[1, 0] == 1
    assert matrix.has_canonical_format


def test_missing_training_key_is_rejected():
    with pytest.raises(ValueError, match="missing"):
        play_counts(np.array([0]), np.array([-1]), (1, 1))

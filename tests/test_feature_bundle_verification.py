"""Guard persisted matrix compatibility across feature stages."""

import pytest
from scipy.sparse import csr_matrix

from src.features.verify import check_same_pattern


def test_rejects_misaligned_sparse_weights_even_with_same_dimensions():
    counts = csr_matrix([[1, 0, 0], [0, 2, 0]])
    check_same_pattern(counts, counts.astype("float32"))
    with pytest.raises(ValueError, match="pattern"):
        check_same_pattern(counts, csr_matrix([[0, 1, 0], [0, 2, 0]]))

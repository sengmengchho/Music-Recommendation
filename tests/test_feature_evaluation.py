"""Hand-check repetition, discovery, and cold query semantics (P04.6)."""

import numpy as np
import pyarrow as pa
from scipy.sparse import csr_matrix

from src.features.evaluation import aggregate_pairs, classify_pairs, query_index


def test_history_exclusion_and_preservation_of_cold_relevance():
    from src.features.mappings import Mappings

    mappings = Mappings(np.array([1, 2]), np.array(["mbid:a", "mbid:b"], dtype="S"))
    history = csr_matrix([[2, 0], [0, 1]])
    events = pa.record_batch({
        "user_id": [1, 1, 1, 1, 3],
        "recording_key": ["mbid:a", "mbid:a", "mbid:b", "msid:c", "mbid:b"],
        "timestamp": [100, 100000, 100000, 100000, 100000],
    })
    pairs = classify_pairs(aggregate_pairs([events], 100000), mappings, history)
    assert pairs["burst_events"].to_pylist() == [1, 1, 1, 1]
    assert pairs["outside_burst_events"].to_pylist() == [1, 0, 0, 0]
    assert pairs["prior_training_pair"].to_pylist() == [True, False, False, False]
    assert pairs["repeat_allowed_catalog_positive"].to_pylist() == [True, True, False, True]
    assert pairs["novel_catalog_positive"].to_pylist() == [False, True, False, True]
    queries = query_index(pairs, history)
    assert queries["listener_index"].to_pylist() == [0, -1]
    assert queries["history_items"].to_pylist() == [1, 0]
    assert queries["relevance_offset"].to_pylist() == [0, 3]

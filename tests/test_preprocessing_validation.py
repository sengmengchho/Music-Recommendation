"""Test independent lineage and recorded evaluation support."""

import numpy as np
import pytest

from src.preprocessing.validate import Coverage, mark_lineage


def test_repeat_support_counts_events_and_unique_relevance_across_slices():
    catalog = {"repeat", "novel"}
    history = {1: {"repeat"}, 2: {"novel"}}
    on, off = Coverage(), Coverage()
    for user, key in [(1, "repeat"), (1, "repeat"), (1, "novel"), (3, "novel")]:
        on.add(user, key, history, catalog)
    for user, key in [(1, "novel"), (1, "cold"), (3, "cold")]:
        off.add(user, key, history, catalog)
    result = on.combine(off).summary(history, catalog)
    assert result["train_catalog_positive_rows"] == 5
    assert result["repeat_allowed"] == {"events": 4, "unique_listener_item_pairs": 2, "listeners": 1}
    assert result["repeat"] == {"events": 2, "unique_listener_item_pairs": 1, "listeners": 1}
    assert result["novel"] == {"events": 2, "unique_listener_item_pairs": 1, "listeners": 1}
    assert sum(result["interaction_cohorts"].values()) == 7
    assert (result["warm_listeners"], result["cold_listeners"]) == (1, 1)


def test_lineage_refuses_overlapping_and_invalid_ordinals():
    seen = np.zeros(5, dtype=np.uint8)
    mark_lineage(seen, np.array([0, 3]), 2)
    with pytest.raises(ValueError):
        mark_lineage(seen, np.array([3]), 1)
    with pytest.raises(ValueError):
        mark_lineage(seen, np.array([2, 2]), 1)
    with pytest.raises(ValueError):
        mark_lineage(seen, np.array([5]), 1)
    mark_lineage(seen, np.array([1, 2, 4]), 1)
    assert seen.tolist() == [2, 1, 1, 2, 1]

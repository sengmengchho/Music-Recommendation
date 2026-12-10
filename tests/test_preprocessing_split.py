"""Provisional split fixtures for timestamp groups and scoring denominators."""

import numpy as np
import pyarrow as pa

from src.preprocessing.split import DAY, SplitCandidate, candidate_windows, compare_candidate


def test_candidate_boundary_keeps_timestamp_groups_whole():
    ordered = np.array([0, DAY, DAY, DAY, 2 * DAY, 2 * DAY, 3 * DAY, 4 * DAY])
    row, calendar = candidate_windows(ordered, 0.5, 0.25, 1)
    assert row.counts(ordered) == [4, 2, 2]
    assert calendar.counts(ordered) == [6, 1, 1]
    assert row.test_start == 3 * DAY


def test_coverage_distinguishes_history_catalog_and_novelty_outside_burst():
    users = [1, 1, 2, 1, 1, 3, 1, 1]
    timestamps = [DAY, DAY, DAY, 2 * DAY, 2 * DAY, 2 * DAY, 3 * DAY, 4 * DAY]
    msids = ["x", "a1", "b", "a1", "b", "b", "future", "a1"]
    mbids = [None, "a", None, None, None, None, "z", None]
    direct = ["msid:x", "mbid:a", "msid:b", "msid:a1", "msid:b", "msid:b", "mbid:z", "msid:a1"]
    batch = pa.record_batch({
        "timestamp": timestamps, "user_id": users, "recording_msid": msids,
        "recording_mbid": mbids, "direct_recording_key": direct,
    })

    def read(columns):
        return [batch.select(columns)]

    result = compare_candidate(
        SplitCandidate("fixture", 2 * DAY, 3 * DAY), read, np.array(timestamps), burst_start=3 * DAY,
    )
    val, test = result["validation"], result["test"]
    assert result["train"] == {"rows": 3, "listeners": 2, "items": 3, "pairs": 3}
    assert val["cold_listeners"] == 1
    assert val["cold_items"] == 0
    assert val["aliased_rows"] == val["alias_added_catalog_rows"] == 1
    assert val["evaluation_support"] == {
        "train_catalog_positive_rows": 3,
        "warm_listener_catalog_positive_rows": 2,
        "warm_listeners_with_catalog_positive": 1,
        "warm_listener_novel_catalog_positive_rows": 1,
        "warm_listeners_with_novel_catalog_positive": 1,
    }
    assert test["cold_items"] == 1 and test["burst_rows"] == 1
    assert test["evaluation_support_outside_burst"]["warm_listener_catalog_positive_rows"] == 1

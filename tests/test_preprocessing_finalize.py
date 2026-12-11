"""Frozen boundary configuration and whole-second partition regression."""

from copy import deepcopy

import numpy as np
import pytest

from src.config import ConfigError, load_data_config, split_cutoff_seconds, validate_data_config
from src.preprocessing.finalize import split_masks


def test_frozen_cutoffs_keep_equal_timestamps_in_one_partition():
    validation, test = split_cutoff_seconds(load_data_config())
    times = np.array([validation - 1, validation, validation, test - 1, test, test])
    masks = split_masks(times, validation, test)
    assert [times[mask].tolist() for mask in masks] == [
        [validation - 1], [validation, validation, test - 1], [test, test],
    ]


@pytest.mark.parametrize("invalid", [
    "2026-11-03T00:00:00", "2026-11-03T00:00:00+07:00",
    "2026-11-03T00:00:00.1Z", "2026-11-17T00:00:00Z",
])
def test_invalid_frozen_cutoffs_fail_config_validation(invalid):
    config = deepcopy(load_data_config())
    config["split"]["cutoffs"]["validation_start_utc"] = invalid
    with pytest.raises(ConfigError, match="cutoffs"):
        validate_data_config(config)

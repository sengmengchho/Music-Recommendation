"""Lock metadata must never require reading test outcomes before authorization."""

import pytest

from src.evaluation.phase06_lock import declared_test_inputs, locked_policy
from src.models.bundle import feature


def test_uses_manifest_digests_and_keeps_test_payload_guard(tmp_path):
    digests = {"test_queries.parquet": "a"*64, "test_relevance.parquet": "b"*64}
    frozen = {"files": {"evaluation": digests}}
    assert declared_test_inputs(frozen) == digests
    with pytest.raises(ValueError, match="validation"):
        feature(tmp_path, frozen, "evaluation", "test_relevance.parquet")
    policy = locked_policy("2026-11-29", [5, 10, 20])
    assert policy["report"]["burst_utc_day"] == "2026-11-29"
    assert policy["report"]["slices"] == ["all", "burst_utc_day", "outside_burst_utc_day"]
    with pytest.raises(ValueError, match="K values"):
        locked_policy("2026-11-29", [10])

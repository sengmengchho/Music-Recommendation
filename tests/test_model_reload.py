"""Require stable scores and reject corrupted artifacts before loading."""

import pytest

from src.models.bundle import verify_model, write_model_manifest
from src.models.verification import assert_same_ranking


def test_reload_checks_fingerprint_and_ignores_latency(tmp_path):
    sample = tmp_path / "model.bin"
    sample.write_bytes(b"toy")
    phase04 = {"phase03_manifest_sha256": "fixture"}
    write_model_manifest(tmp_path, {"model": "fixture"}, phase04, 0)
    verify_model(tmp_path, phase04, "fixture")
    sample.write_bytes(b"changed")
    with pytest.raises(ValueError, match="verification"):
        verify_model(tmp_path, phase04, "fixture")

    baseline = {"scope": "validation", "ranking_sha256": "rank", "protocols": {}}
    assert_same_ranking(baseline, {**baseline, "latency_ms_both_protocols": {}})
    with pytest.raises(ValueError, match="ranking_sha256"):
        assert_same_ranking(baseline, {**baseline, "ranking_sha256": "different"})

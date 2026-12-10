"""Regression fixtures for lineage, reconciliation and private publication."""

import json

import pytest

from src.preprocessing.contract import (
    EVENT_SCHEMA, EXCLUSION_SCHEMA, ExclusionReason, SOURCE_COLUMNS,
    atomic_run, private_directory, reconciled_counts, total_counts, write_json,
)


def test_schema_keeps_lineage_in_both_outputs():
    assert EVENT_SCHEMA.names[:2] == ["source_file", "source_row"]
    assert EXCLUSION_SCHEMA.names == ["source_file", "source_row", "reason"]
    assert "user_name" not in SOURCE_COLUMNS
    assert EVENT_SCHEMA.field("tags").nullable


def test_reconciliation_fails_closed():
    counts = reconciled_counts(4, 3, {ExclusionReason.INVALID_USER: 1})
    assert total_counts({"example.parquet": counts}) == counts
    with pytest.raises(ValueError, match="must equal"):
        reconciled_counts(5, 3, {ExclusionReason.INVALID_USER: 1})
    with pytest.raises(ValueError, match="Unknown"):
        reconciled_counts(4, 3, {"unknown": 1})


def test_atomic_private_run(tmp_path):
    root = private_directory({"private_directory": str(tmp_path / "private")})
    output = root / "run"
    with pytest.raises(RuntimeError, match="interrupted"):
        with atomic_run(output) as staging:
            write_json(staging / "manifest.json", {"incomplete": True})
            assert not output.exists()
            raise RuntimeError("interrupted")
    assert list(root.iterdir()) == []
    with atomic_run(output) as staging:
        write_json(staging / "manifest.json", {"complete": True})
    assert json.loads((output / "manifest.json").read_text()) == {"complete": True}
    with pytest.raises(FileExistsError):
        with atomic_run(output):
            pytest.fail("A published run must be immutable")

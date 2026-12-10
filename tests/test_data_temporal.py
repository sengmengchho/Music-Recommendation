"""Fixture tests for the Phase 02 temporal audit (P02.3)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.data.load import AuditSettings, CountPolicy, DataLoadError, SourceFile
from src.data.temporal import (
    build_global_profile,
    profile_temporal_dataset,
    scan_temporal_file,
    write_temporal_json_report,
    write_temporal_markdown_report,
)

UTC = timezone.utc


@pytest.fixture()
def settings() -> AuditSettings:
    return AuditSettings(
        batch_size=2,
        projected_columns=("timestamp", "timestamp_utc", "timestamp_issue"),
        count_policy=CountPolicy(
            mode="auto",
            exact_max_rows=10,
            approximate_sample_rows=5,
            sample_seed=42,
        ),
        max_batch_bytes=10 * 1024 * 1024,
        io_threads=1,
        assumed_string_bytes=64,
        assumed_list_items=8,
    )


def _utc(*values: datetime | None) -> pa.Array:
    return pa.array(values, type=pa.timestamp("ms", tz="UTC"))


def _write_source(tmp_path: Path, name: str, table: pa.Table) -> SourceFile:
    path = tmp_path / name
    pq.write_table(table, path, row_group_size=2)
    return SourceFile(name=name, path=path)


def _table(
    timestamps: list[int | None],
    utc: list[datetime | None],
    issues: list[bool | None],
) -> pa.Table:
    return pa.table(
        {
            "timestamp": pa.array(timestamps, type=pa.int64()),
            "timestamp_utc": _utc(*utc),
            "timestamp_issue": pa.array(issues, type=pa.bool_()),
        }
    )


@pytest.fixture()
def valid_source(tmp_path: Path) -> SourceFile:
    table = _table(
        [1704067200, 1704067200, 1704153600],
        [
            datetime(2024, 1, 1, tzinfo=UTC),
            datetime(2024, 1, 1, tzinfo=UTC),
            datetime(2024, 1, 2, tzinfo=UTC),
        ],
        [False, True, False],
    )
    return _write_source(tmp_path, "listenbrainz_2024_prepared.parquet", table)


@pytest.fixture()
def invalid_source(tmp_path: Path) -> SourceFile:
    table = _table(
        [0, 1735689600, None],
        [
            datetime(1970, 1, 1, tzinfo=UTC),
            datetime(2024, 6, 1, tzinfo=UTC),
            None,
        ],
        [False, True, False],
    )
    return _write_source(tmp_path, "listenbrainz_2025_prepared.parquet", table)


def test_scan_temporal_file_profiles_valid_rows(
    valid_source: SourceFile, settings: AuditSettings
) -> None:
    profile, timestamps = scan_temporal_file(valid_source, settings)
    assert profile.nominal_year == 2024
    assert profile.rows == 3
    assert profile.timestamp_min == 1704067200
    assert profile.timestamp_max == 1704153600
    assert profile.timestamp_min_utc == "2024-01-01T00:00:00+00:00"
    assert profile.timestamp_max_utc == "2024-01-02T00:00:00+00:00"
    assert profile.timestamp_utc_type == "timestamp[ms, tz=UTC]"
    assert profile.null_timestamp == 0
    assert profile.null_timestamp_utc == 0
    assert profile.invalid_timestamp == 0
    assert profile.invalid_timestamp_utc == 0
    assert profile.timestamp_issue_true == 1
    assert profile.timestamp_utc_mismatch == 0
    assert profile.mismatch_with_issue_true == 0
    assert profile.mismatch_with_issue_false == 0
    assert profile.issue_true_without_mismatch == 1
    assert profile.year_mismatch_rows == 0
    assert profile.rows_by_utc_year == {2024: 3}
    assert profile.rows_by_utc_month == {1: 3}
    assert profile.top_days == (("2024-01-01", 2), ("2024-01-02", 1))
    assert profile.unique_timestamps == 2
    assert timestamps.tolist() == [1704067200, 1704067200, 1704153600]


def test_scan_temporal_file_detects_invalid_and_mismatched_values(
    invalid_source: SourceFile, settings: AuditSettings
) -> None:
    profile, timestamps = scan_temporal_file(invalid_source, settings)
    assert profile.rows == 3
    assert profile.null_timestamp == 1
    assert profile.null_timestamp_utc == 1
    assert profile.invalid_timestamp == 1
    assert profile.invalid_timestamp_utc == 1
    assert profile.timestamp_issue_true == 1
    assert profile.timestamp_utc_mismatch == 1
    assert profile.mismatch_with_issue_true == 1
    assert profile.mismatch_with_issue_false == 0
    assert profile.issue_true_without_mismatch == 0
    assert profile.year_mismatch_rows == 2
    assert profile.rows_by_utc_year == {1970: 1, 2024: 1}
    assert profile.unique_timestamps == 1
    assert timestamps.tolist() == [1735689600]


def test_scan_temporal_file_rejects_non_utc_timestamp_utc(
    tmp_path: Path, settings: AuditSettings
) -> None:
    table = pa.table(
        {
            "timestamp": pa.array([1704067200], type=pa.int64()),
            "timestamp_utc": pa.array(
                [datetime(2024, 1, 1)], type=pa.timestamp("ms")
            ),
            "timestamp_issue": pa.array([False], type=pa.bool_()),
        }
    )
    source = _write_source(tmp_path, "listenbrainz_2024_prepared.parquet", table)
    with pytest.raises(DataLoadError, match="UTC timestamp"):
        scan_temporal_file(source, settings)


def test_global_profile_same_time_groups_and_group_safe_cutoffs(
    tmp_path: Path, settings: AuditSettings
) -> None:
    base = 1704067200
    timestamps = [base + index for index in range(8)]
    timestamps.extend([base + 100, base + 100, base + 100, base + 200])
    utc = [
        datetime.fromtimestamp(value, tz=UTC) for value in timestamps
    ]
    table = _table(timestamps, utc, [False] * len(timestamps))
    source = _write_source(tmp_path, "listenbrainz_2024_prepared.parquet", table)

    report = profile_temporal_dataset([source], settings)
    profile = report.global_profile
    assert profile.rows == 12
    assert profile.valid_timestamp_rows == 12
    assert profile.unique_timestamps == 10
    assert profile.same_time_groups == 1
    assert profile.events_in_same_time_groups == 3
    assert profile.max_group_size == 3
    assert profile.top_groups[0].count == 3
    assert report.files[0].top_days == (("2024-01-01", 12),)

    cutoffs = {item.split: item for item in profile.cutoffs}
    assert cutoffs["train"].rows == 8
    assert cutoffs["validation"].rows == 3
    assert cutoffs["test"].rows == 1
    assert sum(item.rows for item in profile.cutoffs) == 12
    assert sum(item.fraction for item in profile.cutoffs) == pytest.approx(1.0)

    def seconds(value: str) -> int:
        return int(datetime.fromisoformat(value).timestamp())

    assert seconds(cutoffs["train"].end_utc) == base + 7
    assert seconds(cutoffs["validation"].start_utc) == base + 100
    assert seconds(cutoffs["validation"].end_utc) == base + 100
    assert seconds(cutoffs["test"].start_utc) == base + 200


def test_global_profile_merges_same_timestamp_across_files(
    tmp_path: Path, settings: AuditSettings
) -> None:
    shared = 1704067200
    first = _write_source(
        tmp_path,
        "listenbrainz_2023_prepared.parquet",
        _table(
            [shared, shared + 1],
            [datetime(2024, 1, 1, tzinfo=UTC), datetime(2024, 1, 2, tzinfo=UTC)],
            [False, False],
        ),
    )
    second = _write_source(
        tmp_path,
        "listenbrainz_2024_prepared.parquet",
        _table(
            [shared, shared + 2],
            [datetime(2024, 1, 1, tzinfo=UTC), datetime(2024, 1, 3, tzinfo=UTC)],
            [False, False],
        ),
    )
    report = profile_temporal_dataset([first, second], settings)
    profile = report.global_profile
    assert profile.rows == 4
    assert profile.unique_timestamps == 3
    assert profile.same_time_groups == 1
    assert profile.events_in_same_time_groups == 2
    assert profile.max_group_size == 2
    assert len(report.files) == 2


def test_write_temporal_reports(
    valid_source: SourceFile, settings: AuditSettings, tmp_path: Path
) -> None:
    report = profile_temporal_dataset([valid_source], settings)
    json_path = tmp_path / "temporal.json"
    markdown_path = tmp_path / "temporal.md"
    generated_at = "2026-12-09T00:00:00+00:00"

    write_temporal_json_report(report, json_path, generated_at=generated_at)
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["report_version"] == "1.0"
    assert payload["generated_at_utc"] == generated_at
    assert payload["files"][0]["rows"] == 3
    assert payload["files"][0]["timestamp_utc_mismatch"] == 0
    assert payload["global"]["rows"] == 3
    assert payload["global"]["same_time_groups"] == 1
    assert payload["key_findings"]
    assert payload["checks"]["timestamp_utc_mismatch_zero"] is True
    assert payload["checks"]["cutoffs_cover_valid_rows"] is True
    assert "No usernames" in " ".join(payload["limitations"])

    write_temporal_markdown_report(report, markdown_path, generated_at=generated_at)
    text = markdown_path.read_text(encoding="utf-8")
    assert "# Phase 02 temporal profile (P02.3)" in text
    assert "**Key findings:**" in text
    assert "## 2. Global summary" in text
    assert "## 5. Same-time groups and top UTC days" in text
    assert "### Top UTC days by file" in text
    assert "## 6. Provisional group-safe cutoffs" in text
    assert "## 8. Checks" in text
    assert "PASS" in text
    assert "2024-01-01T00:00:00+00:00" in text

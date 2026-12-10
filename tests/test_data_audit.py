"""Fixture tests for the Phase 02 file/tags profiler (P02.2)."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.data.audit import (
    common_representation,
    profile_file,
    schema_differences,
    write_json_report,
    write_markdown_report,
)
from src.data.load import AuditSettings, CountPolicy, SourceFile


@pytest.fixture()
def settings() -> AuditSettings:
    return AuditSettings(
        batch_size=2,
        projected_columns=("tags",),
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


def _write_source(tmp_path: Path, name: str, table: pa.Table) -> SourceFile:
    path = tmp_path / name
    pq.write_table(table, path, row_group_size=2)
    return SourceFile(name=name, path=path)


@pytest.fixture()
def list_tags_source(tmp_path: Path) -> SourceFile:
    table = pa.table(
        {
            "user_id": pa.array([1, 2, 3, 4, 5], type=pa.int64()),
            "recording_mbid": pa.array(["m1", "m2", "m3", "m4", "m5"]),
            "tags": pa.array(
                [["rock"], [], None, ["pop", "jazz"], ["rock", "pop"]],
                type=pa.list_(pa.string()),
            ),
        }
    )
    return _write_source(tmp_path, "list_tags.parquet", table)


@pytest.fixture()
def null_tags_source(tmp_path: Path) -> SourceFile:
    table = pa.table(
        {
            "user_id": pa.array([1, 2, 3], type=pa.int64()),
            "recording_mbid": pa.array(["m1", "m2", "m3"]),
            "tags": pa.array([None, None, None], type=pa.null()),
        }
    )
    return _write_source(tmp_path, "null_tags.parquet", table)


@pytest.fixture()
def large_string_source(tmp_path: Path) -> SourceFile:
    table = pa.table(
        {
            "user_id": pa.array([1, 2, 3], type=pa.int64()),
            "recording_mbid": pa.array(["m1", "m2", "m3"], type=pa.large_string()),
            "tags": pa.array([["rock"], ["pop"], ["jazz"]], type=pa.list_(pa.string())),
        }
    )
    return _write_source(tmp_path, "large_string.parquet", table)


def test_profile_tags_profiles_list_values(
    list_tags_source: SourceFile, settings: AuditSettings
) -> None:
    profile = profile_file(list_tags_source, settings)
    tags = profile.tags
    assert tags.rows == 5
    assert tags.null_rows == 1
    assert tags.empty_list_rows == 1
    assert tags.non_empty_rows == 3
    assert tags.element_count == 5
    assert tags.null_element_count == 0
    assert tags.distinct_tags == 3
    assert tags.top_tags == (("pop", 2), ("rock", 2), ("jazz", 1))
    assert tags.length_histogram == {0: 1, 1: 1, 2: 2}
    assert tags.arrow_type == "list<element: string>"
    assert tags.physical_type == "BYTE_ARRAY"
    assert tags.logical_type == "String"
    assert tags.method == "exact scan"


def test_profile_tags_profiles_null_only_column(
    null_tags_source: SourceFile, settings: AuditSettings
) -> None:
    profile = profile_file(null_tags_source, settings)
    tags = profile.tags
    assert tags.rows == 3
    assert tags.null_rows == 3
    assert tags.empty_list_rows == 0
    assert tags.non_empty_rows == 0
    assert tags.element_count == 0
    assert tags.distinct_tags == 0
    assert tags.top_tags == ()
    assert tags.length_histogram == {}
    assert tags.arrow_type == "null"
    assert tags.physical_type == "INT32"
    assert tags.logical_type == "Null"
    assert tags.method == "exact scan (null type)"


def test_profile_file_profiles_columns_and_reconciliation(
    list_tags_source: SourceFile, settings: AuditSettings
) -> None:
    profile = profile_file(list_tags_source, settings)
    assert profile.rows == 5
    assert profile.row_groups == 3
    assert profile.row_group_rows == (2, 2, 1)
    assert profile.format_version
    assert profile.created_by
    assert [column.name for column in profile.columns] == [
        "user_id",
        "recording_mbid",
        "tags",
    ]

    user_id = profile.columns[0]
    assert user_id.null_count == 0
    assert user_id.null_fraction == 0.0
    assert user_id.method == "statistics"

    tags = profile.columns[2]
    assert tags.null_count == 1
    assert tags.null_fraction == 0.2
    assert tags.method == "scan"

    assert profile.reconciliation.footer_rows == 5
    assert profile.reconciliation.row_group_sum == 5
    assert profile.reconciliation.scanned_rows == 5
    assert profile.reconciliation.matches is True


def test_schema_differences_and_common_representation(
    null_tags_source: SourceFile,
    large_string_source: SourceFile,
    settings: AuditSettings,
) -> None:
    old = profile_file(null_tags_source, settings)
    new = profile_file(large_string_source, settings)
    differences = schema_differences([old, new])
    by_field = {item.field: item for item in differences}
    assert set(by_field) == {"recording_mbid", "tags"}
    assert by_field["recording_mbid"].proposed_common_type == "large_string"
    assert by_field["tags"].proposed_common_type == "list<element: string>"
    assert "do not cast null" in by_field["tags"].rationale

    representation = common_representation([old, new])
    assert representation["user_id"] == "int64"
    assert representation["recording_mbid"] == "large_string"
    assert representation["tags"] == "list<element: string>"


def test_write_reports_contains_aggregate_evidence(
    list_tags_source: SourceFile, settings: AuditSettings, tmp_path: Path
) -> None:
    profile = profile_file(list_tags_source, settings)
    json_path = tmp_path / "profile.json"
    markdown_path = tmp_path / "profile.md"
    generated_at = "2026-12-09T00:00:00+00:00"

    write_json_report([profile], json_path, generated_at=generated_at)
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["report_version"] == "1.0"
    assert payload["generated_at_utc"] == generated_at
    assert payload["files"][0]["rows"] == 5
    assert payload["files"][0]["tags"]["distinct_tags"] == 3
    assert payload["files"][0]["tags"]["top_tags"][0] == ["pop", 2]
    assert payload["schema_differences"] == []
    assert payload["common_representation"]["tags"] == "list<element: string>"
    assert "No usernames" in " ".join(payload["limitations"])

    write_markdown_report([profile], markdown_path, generated_at=generated_at)
    text = markdown_path.read_text(encoding="utf-8")
    assert "# Phase 02 source-file and tags profile (P02.2)" in text
    assert "## 2. Row reconciliation" in text
    assert "## 3. Tags by year" in text
    assert "## 6. Common representation decision" in text
    assert "list<string>" in text
    assert "pop (2)" in text


def test_markdown_report_sanitizes_sensitive_tag_display(
    settings: AuditSettings, tmp_path: Path
) -> None:
    table = pa.table(
        {
            "user_id": pa.array([1, 2], type=pa.int64()),
            "recording_mbid": pa.array(["m1", "m2"]),
            "tags": pa.array(
                [
                    ["https://github.com/example/repo"],
                    ["/home/alice/music"],
                ],
                type=pa.list_(pa.string()),
            ),
        }
    )
    source = _write_source(tmp_path, "sensitive_tags.parquet", table)
    profile = profile_file(source, settings)
    markdown_path = tmp_path / "profile.md"
    write_markdown_report([profile], markdown_path)
    text = markdown_path.read_text(encoding="utf-8")
    assert "https://github.com" not in text
    assert "/home/alice" not in text
    assert "<url>" in text
    assert "<path>" in text

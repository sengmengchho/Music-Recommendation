"""Fixture tests for the Phase 02 privacy checks (P02.7)."""

from __future__ import annotations

from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import json

import pytest

from src.data.load import AuditSettings, CountPolicy, SourceFile
from src.data.privacy import (
    profile_user_names,
    scan_host_paths,
    scan_text_files,
)


@pytest.fixture()
def settings() -> AuditSettings:
    return AuditSettings(
        batch_size=2,
        projected_columns=("user_name",),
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


def _write_users(tmp_path: Path, values: list[str | None]) -> SourceFile:
    path = tmp_path / "listenbrainz_2024_prepared.parquet"
    pq.write_table(
        pa.table({"user_name": pa.array(values, type=pa.string())}),
        path,
        row_group_size=2,
    )
    return SourceFile(name=path.name, path=path)


def test_profile_user_names_is_aggregate_only(
    tmp_path: Path, settings: AuditSettings
) -> None:
    source = _write_users(
        tmp_path, ["alice", "long_username_123", "bob", None, ""]
    )
    profile, names = profile_user_names((source,), settings, min_checked_length=10)

    assert profile.total_names == 3
    assert profile.short_names == 2
    assert profile.long_names == 1
    assert profile.min_length == 3
    assert profile.max_length == 17
    assert names == frozenset({"long_username_123"})


def test_profile_user_names_empty_set(
    tmp_path: Path, settings: AuditSettings
) -> None:
    source = _write_users(tmp_path, [None, ""])
    profile, names = profile_user_names((source,), settings)

    assert profile.total_names == 0
    assert profile.long_names == 0
    assert names == frozenset()


def test_scan_text_files_detects_long_names_and_host_paths(tmp_path: Path) -> None:
    report = tmp_path / "report.md"
    clean = tmp_path / "clean.md"
    report.write_text(
        "A long_username_123 appears here and a path C:\\Users\\somebody\\data.\n",
        encoding="utf-8",
    )
    clean.write_text("Only aggregate counts are reported.\n", encoding="utf-8")

    scan = scan_text_files(
        (report, clean),
        frozenset({"long_username_123"}),
        root=tmp_path,
    )

    assert scan.files_scanned == 2
    assert scan.files_with_name_matches == 1
    assert scan.name_matches == 1
    assert scan.files_with_host_paths == 1
    assert scan.host_path_matches == 1
    assert scan.matched_files == ("report.md",)


def test_scan_host_paths_without_names(tmp_path: Path) -> None:
    clean = tmp_path / "clean.md"
    clean.write_text("No machine paths here.\n", encoding="utf-8")
    scan = scan_host_paths((clean,), root=tmp_path)

    assert scan.files_scanned == 1
    assert scan.name_matches == 0
    assert scan.host_path_matches == 0
    assert scan.matched_files == ()


def test_notebook_scan_checks_decoded_content(tmp_path: Path) -> None:
    notebook = tmp_path / "example.ipynb"
    notebook.write_text(
        json.dumps({
            "cells": [{
                "source": ["if ready:\n", "    report()\n"],
                "outputs": [{"text": "C:\\Users\\example\\work long_username_123"}],
            }],
        }),
        encoding="utf-8",
    )

    scan = scan_text_files([notebook], frozenset({"long_username_123"}), root=tmp_path)
    assert scan.host_path_matches == 1
    assert scan.name_matches == 1
    assert scan.matched_files == ("example.ipynb",)

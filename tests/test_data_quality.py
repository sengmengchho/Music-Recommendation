"""Fixture tests for the Phase 02 quality and coverage audit (P02.5)."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.data.load import AuditSettings, CountPolicy, SourceFile
from src.data.quality import (
    profile_quality_dataset,
    scan_quality_file,
    write_quality_json_report,
    write_quality_markdown_report,
)


@pytest.fixture()
def settings() -> AuditSettings:
    return AuditSettings(
        batch_size=2,
        projected_columns=("user_id",),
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


def _table(rows: list[dict[str, object]], *, null_tags: bool = False) -> pa.Table:
    def scalar(name: str, dtype: pa.DataType) -> pa.Array:
        return pa.array([row.get(name) for row in rows], type=dtype)

    tags_type = pa.null() if null_tags else pa.list_(pa.string())
    return pa.table(
        {
            "user_id": scalar("user_id", pa.int64()),
            "recording_msid": scalar("recording_msid", pa.string()),
            "timestamp": scalar("timestamp", pa.int64()),
            "title": scalar("title", pa.string()),
            "artist": scalar("artist", pa.string()),
            "duration_ms": scalar("duration_ms", pa.float64()),
            "played_ms": scalar("played_ms", pa.float64()),
            "genre": scalar("genre", pa.string()),
            "tags": scalar("tags", tags_type),
            "possible_duplicate_event": scalar("possible_duplicate_event", pa.bool_()),
            "album_conflict": scalar("album_conflict", pa.bool_()),
            "album_conflict_title_mismatch": scalar(
                "album_conflict_title_mismatch", pa.bool_()
            ),
            "music_service_conflict": scalar("music_service_conflict", pa.bool_()),
            "timestamp_issue": scalar("timestamp_issue", pa.bool_()),
            "user_id_issue": scalar("user_id_issue", pa.bool_()),
            "recording_id_issue": scalar("recording_id_issue", pa.bool_()),
            "duration_source": scalar("duration_source", pa.string()),
            "played_source": scalar("played_source", pa.string()),
            "album_source": scalar("album_source", pa.string()),
            "submission_client": scalar("submission_client", pa.string()),
            "submission_client_source": scalar(
                "submission_client_source", pa.string()
            ),
            "music_service": scalar("music_service", pa.string()),
            "music_service_source": scalar("music_service_source", pa.string()),
            "spotify_reference": scalar("spotify_reference", pa.string()),
        }
    )


def _write_source(
    tmp_path: Path,
    name: str,
    rows: list[dict[str, object]],
    *,
    null_tags: bool = False,
) -> SourceFile:
    path = tmp_path / name
    pq.write_table(_table(rows, null_tags=null_tags), path, row_group_size=2)
    return SourceFile(name=name, path=path)


def _row(
    *,
    user_id: int = 1,
    recording_msid: str = "m1",
    timestamp: int = 100,
    title: str = "Song",
    artist: str = "Artist",
    duration_ms: float | None = None,
    played_ms: float | None = None,
    genre: str | None = None,
    tags: list[str] | None = None,
    possible_duplicate_event: bool | None = False,
    album_conflict: bool | None = False,
    album_conflict_title_mismatch: bool | None = False,
    music_service_conflict: bool | None = False,
    timestamp_issue: bool | None = False,
    user_id_issue: bool | None = False,
    recording_id_issue: bool | None = False,
    duration_source: str | None = None,
    played_source: str | None = None,
    album_source: str | None = None,
    submission_client: str | None = None,
    submission_client_source: str | None = None,
    music_service: str | None = None,
    music_service_source: str | None = None,
    spotify_reference: str | None = None,
) -> dict[str, object]:
    return {
        "user_id": user_id,
        "recording_msid": recording_msid,
        "timestamp": timestamp,
        "title": title,
        "artist": artist,
        "duration_ms": duration_ms,
        "played_ms": played_ms,
        "genre": genre,
        "tags": tags,
        "possible_duplicate_event": possible_duplicate_event,
        "album_conflict": album_conflict,
        "album_conflict_title_mismatch": album_conflict_title_mismatch,
        "music_service_conflict": music_service_conflict,
        "timestamp_issue": timestamp_issue,
        "user_id_issue": user_id_issue,
        "recording_id_issue": recording_id_issue,
        "duration_source": duration_source,
        "played_source": played_source,
        "album_source": album_source,
        "submission_client": submission_client,
        "submission_client_source": submission_client_source,
        "music_service": music_service,
        "music_service_source": music_service_source,
        "spotify_reference": spotify_reference,
    }


def test_flags_duration_played_and_coverage(
    tmp_path: Path, settings: AuditSettings
) -> None:
    rows = [
        _row(
            duration_ms=500.0,
            played_ms=1200.0,
            genre="rock",
            tags=["rock", "pop"],
            possible_duplicate_event=True,
            duration_source="duration_ms",
            submission_client="client-a",
            music_service="spotify",
        ),
        _row(
            duration_ms=None,
            played_ms=None,
            possible_duplicate_event=None,
            tags=None,
        ),
        _row(
            duration_ms=4_000_000.0,
            played_ms=9_000_000.0,
            genre="",
            tags=[],
            album_conflict=True,
            album_conflict_title_mismatch=True,
            music_service_conflict=True,
            submission_client="client-b",
        ),
        _row(
            duration_ms=90_000_000.0,
            played_ms=0.0,
            tags=None,
            music_service="spotify",
        ),
        _row(
            duration_ms=-5.0,
            played_ms=None,
            tags=["rock"],
            submission_client="client-a",
        ),
    ]
    source = _write_source(
        tmp_path, "listenbrainz_2024_prepared.parquet", rows
    )
    profile, _state = scan_quality_file(source, settings)

    assert profile.rows == 5
    flags = {item.name: item for item in profile.flags}
    assert flags["possible_duplicate_event"].true_rows == 1
    assert flags["possible_duplicate_event"].false_rows == 3
    assert flags["possible_duplicate_event"].null_rows == 1
    assert flags["album_conflict"].true_rows == 1
    assert flags["album_conflict_title_mismatch"].true_rows == 1
    assert flags["music_service_conflict"].true_rows == 1

    duration = profile.duration
    assert duration.null_rows == 1
    assert duration.non_null_rows == 4
    assert duration.zero_or_negative_rows == 1
    assert duration.thresholds == {
        "under_1s": 1,
        "over_1h": 2,
        "over_6h": 1,
        "over_24h": 1,
    }
    assert duration.min_value == -5.0
    assert duration.max_value == 90_000_000.0
    assert duration.mean_value == pytest.approx(
        (500.0 + 4_000_000.0 + 90_000_000.0 - 5.0) / 4
    )
    assert duration.quantiles["p50"] is not None

    played = profile.played
    assert played.null_rows == 2
    assert played.positive_rows == 2
    assert played.zero_or_negative_rows == 1
    assert played.rows_with_duration == 3
    assert played.over_duration_rows == 2
    assert played.over_1_5x_duration_rows == 2
    assert played.over_2x_duration_rows == 2
    assert played.over_10x_duration_rows == 0

    assert profile.genre.null_rows == 3
    assert profile.genre.empty_rows == 1
    assert profile.genre.non_empty_rows == 1
    assert profile.genre.distinct_values == 1
    assert profile.genre.top_values == (("rock", 1),)

    assert profile.tags.null_rows == 2
    assert profile.tags.empty_rows == 1
    assert profile.tags.non_empty_rows == 2
    assert profile.tags.element_count == 3
    assert profile.tags.distinct_values == 2
    assert profile.tags.top_values == (("rock", 2), ("pop", 1))

    provenance = {item.field: item for item in profile.provenance}
    assert provenance["submission_client"].null_rows == 2
    assert provenance["submission_client"].non_empty_rows == 3
    assert provenance["submission_client"].distinct_values == 2
    assert provenance["spotify_reference"].method == "coverage_only"
    assert provenance["spotify_reference"].distinct_values is None
    assert provenance["spotify_reference"].non_empty_rows == 0


def test_duplicate_candidates_across_files_and_normalized_metadata(
    tmp_path: Path, settings: AuditSettings
) -> None:
    early = _write_source(
        tmp_path,
        "listenbrainz_2024_prepared.parquet",
        [
            _row(user_id=1, recording_msid="m1", timestamp=100),
            _row(user_id=1, recording_msid="m1", timestamp=100),
            _row(
                user_id=1,
                recording_msid="m2",
                timestamp=100,
                title=" song ",
                artist="ARTIST",
            ),
        ],
    )
    late = _write_source(
        tmp_path,
        "listenbrainz_2025_prepared.parquet",
        [
            _row(user_id=1, recording_msid="m1", timestamp=100),
            _row(user_id=1, recording_msid="m9", timestamp=101),
        ],
    )

    report = profile_quality_dataset((early, late), settings)
    global_duplicates = {
        item.key: item for item in report.global_profile.duplicates
    }
    exact = global_duplicates["user_id+recording_msid+timestamp"]
    metadata = global_duplicates["user_id+timestamp+title+artist"]

    assert exact.rows_with_key == 5
    assert exact.distinct_keys == 3
    assert exact.groups_with_multiple == 1
    assert exact.excess_events == 2
    assert exact.max_group == 3

    assert metadata.rows_with_key == 5
    assert metadata.distinct_keys == 2
    assert metadata.groups_with_multiple == 1
    assert metadata.excess_events == 3
    assert metadata.max_group == 4

    first = report.files[0]
    file_exact = next(
        item for item in first.duplicates if item.key == "user_id+recording_msid+timestamp"
    )
    file_metadata = next(
        item for item in first.duplicates if item.key == "user_id+timestamp+title+artist"
    )
    assert (file_exact.groups_with_multiple, file_exact.excess_events) == (1, 1)
    assert (file_metadata.groups_with_multiple, file_metadata.excess_events) == (1, 2)
    assert all(report.global_profile.checks.values())


def test_null_typed_tags_are_all_null(tmp_path: Path, settings: AuditSettings) -> None:
    source = _write_source(
        tmp_path,
        "listenbrainz_2022_prepared.parquet",
        [_row(), _row()],
        null_tags=True,
    )
    profile, _state = scan_quality_file(source, settings)

    assert profile.tags.null_rows == 2
    assert profile.tags.empty_rows == 0
    assert profile.tags.non_empty_rows == 0
    assert profile.tags.element_count == 0
    assert profile.tags.null_elements == 0
    assert profile.tags.distinct_values == 0


def test_quality_report_writers(tmp_path: Path, settings: AuditSettings) -> None:
    source = _write_source(
        tmp_path,
        "listenbrainz_2024_prepared.parquet",
        [
            _row(
                duration_ms=1_000.0,
                played_ms=500.0,
                genre="pop",
                tags=["pop"],
                submission_client="client",
            ),
            _row(recording_msid="m2", timestamp=101),
        ],
    )
    report = profile_quality_dataset((source,), settings)
    json_path = tmp_path / "quality.json"
    markdown_path = tmp_path / "quality.md"

    write_quality_json_report(report, json_path, generated_at="2026-01-01T00:00:00+00:00")
    write_quality_markdown_report(
        report, markdown_path, generated_at="2026-01-01T00:00:00+00:00"
    )

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["generated_at_utc"] == "2026-01-01T00:00:00+00:00"
    assert payload["global"]["rows"] == 2
    assert len(payload["files"]) == 1
    assert payload["global"]["checks"]["rows_reconcile"] is True

    text = markdown_path.read_text(encoding="utf-8")
    assert "# Phase 02 quality profile (P02.5)" in text
    assert "possible_duplicate_event" in text
    assert "Duplicate candidates" in text
    assert "2026-01-01T00:00:00+00:00" in text
    for forbidden in ("alice", "bob", "C:\\", "/home/"):
        assert forbidden not in text

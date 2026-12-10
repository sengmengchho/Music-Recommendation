"""Fixture tests for the Phase 02 activity and sparsity audit (P02.6)."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.data.load import AuditSettings, CountPolicy, SourceFile
from src.data.activity import (
    profile_activity_dataset,
    scan_activity_file,
    write_activity_figure,
    write_activity_json_report,
    write_activity_markdown_report,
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


def _row(
    *,
    user_id: int = 1,
    recording_msid: str | None = "m1",
    title: str | None = "Song",
    artist: str | None = "Artist",
) -> dict[str, object]:
    return {
        "user_id": user_id,
        "recording_msid": recording_msid,
        "title": title,
        "artist": artist,
    }


def _write_source(
    tmp_path: Path, name: str, rows: list[dict[str, object]]
) -> SourceFile:
    path = tmp_path / name
    table = pa.table(
        {
            "user_id": pa.array([row["user_id"] for row in rows], type=pa.int64()),
            "recording_msid": pa.array(
                [row["recording_msid"] for row in rows], type=pa.string()
            ),
            "title": pa.array([row["title"] for row in rows], type=pa.string()),
            "artist": pa.array([row["artist"] for row in rows], type=pa.string()),
        }
    )
    pq.write_table(table, path, row_group_size=2)
    return SourceFile(name=name, path=path)


def test_activity_counts_sparsity_and_distributions(
    tmp_path: Path, settings: AuditSettings
) -> None:
    source = _write_source(
        tmp_path,
        "listenbrainz_2024_prepared.parquet",
        [
            _row(user_id=1, recording_msid="m1", title="A", artist="X"),
            _row(user_id=1, recording_msid="m1", title="A", artist="X"),
            _row(user_id=1, recording_msid="m2", title="B", artist="Y"),
            _row(user_id=2, recording_msid="m1", title="A", artist="X"),
        ],
    )
    profile, _state = scan_activity_file(source, settings)

    assert profile.rows == 4
    assert profile.rows_without_key == 0
    assert profile.users == 2
    assert profile.items == 2
    assert profile.user_item_pairs == 3
    assert profile.sparsity == pytest.approx(1.0 - 3 / 4)
    assert profile.average_events_per_user == pytest.approx(2.0)
    assert profile.average_items_per_user == pytest.approx(1.5)

    events = profile.events_per_user
    assert (events.population, events.total) == (2, 4)
    assert events.min_value == 1
    assert events.max_value == 3
    assert events.p50 == pytest.approx(2.0)
    assert events.singletons == 1

    items = profile.items_per_user
    assert (items.population, items.total) == (2, 3)
    assert items.min_value == 1
    assert items.max_value == 2
    assert items.p50 == pytest.approx(1.5)

    popularity = profile.item_popularity
    assert (popularity.population, popularity.total) == (2, 4)
    assert popularity.max_value == 3
    assert popularity.singletons == 1
    assert popularity.top_1pct_event_share == pytest.approx(3 / 4)


def test_global_union_and_missing_item_key(
    tmp_path: Path, settings: AuditSettings
) -> None:
    early = _write_source(
        tmp_path,
        "listenbrainz_2024_prepared.parquet",
        [
            _row(user_id=1, recording_msid="m1", title="A", artist="X"),
            _row(user_id=1, recording_msid="m1", title="A", artist="X"),
            _row(user_id=1, recording_msid="m2", title="B", artist="Y"),
            _row(user_id=2, recording_msid="m1", title="A", artist="X"),
        ],
    )
    late = _write_source(
        tmp_path,
        "listenbrainz_2025_prepared.parquet",
        [
            _row(user_id=2, recording_msid="m2", title="B", artist="Y"),
            _row(user_id=3, recording_msid="m3", title="C", artist="Z"),
            _row(user_id=3, recording_msid=None),
        ],
    )

    report = profile_activity_dataset((early, late), settings, top_item_limit=3)
    profile = report.global_profile

    assert profile.rows == 7
    assert profile.rows_without_key == 1
    assert profile.users == 3
    assert profile.items == 3
    assert profile.user_item_pairs == 5
    assert profile.repeated_events == 1
    assert profile.sparsity == pytest.approx(1.0 - 5 / 9)
    assert profile.average_events_per_user == pytest.approx(6 / 3)
    assert profile.average_items_per_user == pytest.approx(5 / 3)

    events = profile.events_per_user
    assert (events.population, events.total) == (3, 6)
    assert events.max_value == 3
    assert events.p50 == pytest.approx(2.0)

    popularity = profile.item_popularity
    assert (popularity.population, popularity.total) == (3, 6)
    assert popularity.max_value == 3
    assert [item.events for item in profile.top_items] == [3, 2, 1]
    assert profile.top_items[0].title == "A"
    assert profile.top_items[0].artist == "X"
    assert profile.top_items[0].recording_msid == "m1"
    assert profile.top_user_event_share == pytest.approx(3 / 6)
    assert profile.item_rank_points[0] == (1, 3)
    assert profile.item_rank_points == ((1, 3), (2, 2), (3, 1))

    overlap = {
        (item.file_a, item.file_b): item for item in profile.user_overlap
    }
    pair = overlap[(early.name, late.name)]
    assert (pair.users_a, pair.users_b, pair.shared_users) == (2, 2, 1)
    assert all(report.global_profile.checks.values())

    first = report.files[0]
    assert first.top_user_event_share == pytest.approx(3 / 4)
    assert first.rows_without_key == 0
    assert first.items_per_user.total == first.user_item_pairs


def test_zero_valid_rows_and_null_typed_fields(
    tmp_path: Path, settings: AuditSettings
) -> None:
    source = _write_source(
        tmp_path,
        "listenbrainz_2026_prepared.parquet",
        [
            _row(user_id=1, recording_msid=None),
            _row(user_id=2, recording_msid=""),
        ],
    )
    profile, _state = scan_activity_file(source, settings)

    assert profile.rows == 2
    assert profile.rows_without_key == 2
    assert profile.users == 0
    assert profile.items == 0
    assert profile.user_item_pairs == 0
    assert profile.sparsity == 1.0
    assert profile.events_per_user.population == 0
    assert profile.items_per_user.population == 0
    assert profile.item_popularity.population == 0


def test_activity_report_writers(tmp_path: Path, settings: AuditSettings) -> None:
    source = _write_source(
        tmp_path,
        "listenbrainz_2024_prepared.parquet",
        [
            _row(user_id=1, recording_msid="m1", title="A", artist="X"),
            _row(user_id=2, recording_msid="m2", title="B", artist="Y"),
            _row(user_id=2, recording_msid="m3", title="C", artist="Z"),
        ],
    )
    report = profile_activity_dataset((source,), settings)
    json_path = tmp_path / "activity.json"
    markdown_path = tmp_path / "activity.md"
    figure_path = tmp_path / "activity.png"

    write_activity_json_report(
        report, json_path, generated_at="2026-01-01T00:00:00+00:00"
    )
    write_activity_markdown_report(
        report, markdown_path, generated_at="2026-01-01T00:00:00+00:00"
    )
    write_activity_figure(report, figure_path)

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["generated_at_utc"] == "2026-01-01T00:00:00+00:00"
    assert payload["global"]["rows"] == 3
    assert payload["global"]["users"] == 2
    assert payload["global"]["items"] == 3
    assert payload["global"]["user_item_pairs"] == 3
    assert payload["global"]["checks"]["rows_reconcile"] is True
    assert len(payload["files"]) == 1

    text = markdown_path.read_text(encoding="utf-8")
    assert "# Phase 02 activity, popularity and sparsity profile (P02.6)" in text
    assert "Sparsity" in text
    assert "Lorenz" in text
    assert "2026-01-01T00:00:00+00:00" in text
    for forbidden in ("alice", "bob", "C:\\", "/home/"):
        assert forbidden not in text

    assert figure_path.exists()
    assert figure_path.stat().st_size > 0

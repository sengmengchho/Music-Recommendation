"""Fixture tests for the Phase 02 identity and interaction audit (P02.4)."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.data.identity import (
    APPROX_METHOD,
    HASH_UNION_METHOD,
    profile_identity_dataset,
    scan_identity_file,
    write_identity_json_report,
    write_identity_markdown_report,
)
from src.data.load import AuditSettings, CountPolicy, SourceFile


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


def _table(rows: list[dict[str, object]]) -> pa.Table:
    def scalar(name: str, dtype: pa.DataType) -> pa.Array:
        return pa.array([row.get(name) for row in rows], type=dtype)

    return pa.table(
        {
            "user_id": scalar("user_id", pa.int64()),
            "user_name": scalar("user_name", pa.string()),
            "recording_mbid": scalar("recording_mbid", pa.string()),
            "recording_msid": scalar("recording_msid", pa.string()),
            "title": scalar("title", pa.string()),
            "artist": scalar("artist", pa.string()),
            "artist_names": scalar("artist_names", pa.list_(pa.string())),
            "artist_mbids": scalar("artist_mbids", pa.list_(pa.string())),
            "timestamp": scalar("timestamp", pa.int64()),
            "user_id_issue": scalar("user_id_issue", pa.bool_()),
            "recording_id_issue": scalar("recording_id_issue", pa.bool_()),
        }
    )


def _write_source(tmp_path: Path, name: str, rows: list[dict[str, object]]) -> SourceFile:
    path = tmp_path / name
    pq.write_table(_table(rows), path, row_group_size=2)
    return SourceFile(name=name, path=path)


def _row(
    *,
    user_id: int,
    user_name: str,
    recording_mbid: str | None,
    recording_msid: str | None,
    title: str,
    artist: str,
    artist_names: list[str] | None,
    artist_mbids: list[str] | None,
    timestamp: int,
    user_id_issue: bool = False,
    recording_id_issue: bool = False,
) -> dict[str, object]:
    return {
        "user_id": user_id,
        "user_name": user_name,
        "recording_mbid": recording_mbid,
        "recording_msid": recording_msid,
        "title": title,
        "artist": artist,
        "artist_names": artist_names,
        "artist_mbids": artist_mbids,
        "timestamp": timestamp,
        "user_id_issue": user_id_issue,
        "recording_id_issue": recording_id_issue,
    }


@pytest.fixture()
def exact_source(tmp_path: Path) -> SourceFile:
    rows = [
        _row(
            user_id=1,
            user_name="alice",
            recording_mbid="m1",
            recording_msid="s1",
            title="t1",
            artist="a1",
            artist_names=["a1"],
            artist_mbids=["am1"],
            timestamp=100,
        ),
        _row(
            user_id=1,
            user_name="alice",
            recording_mbid=None,
            recording_msid="s2",
            title="t2",
            artist="a2",
            artist_names=["a2"],
            artist_mbids=["am2"],
            timestamp=101,
        ),
        _row(
            user_id=2,
            user_name="bob",
            recording_mbid="m1",
            recording_msid="s1",
            title="t1",
            artist="a1",
            artist_names=[],
            artist_mbids=[],
            timestamp=102,
        ),
        _row(
            user_id=2,
            user_name="",
            recording_mbid="",
            recording_msid="",
            title="",
            artist="",
            artist_names=None,
            artist_mbids=None,
            timestamp=103,
            user_id_issue=True,
            recording_id_issue=True,
        ),
    ]
    return _write_source(tmp_path, "listenbrainz_2024_prepared.parquet", rows)


def _counts(profile: object) -> dict[str, object]:
    return {item.field: item for item in profile.distincts}  # type: ignore[attr-defined]


def test_scan_identity_file_exact_counts_and_missing_ids(
    exact_source: SourceFile, settings: AuditSettings
) -> None:
    profile, sets, mappings = scan_identity_file(exact_source, settings)
    counts = _counts(profile)

    assert profile.rows == 4
    assert profile.count_method == "exact"
    assert {field: item.observed for field, item in counts.items()} == {
        "user_id": 2,
        "user_name": 2,
        "recording_mbid": 1,
        "recording_msid": 2,
        "title": 2,
        "artist": 2,
        "artist_names": 2,
        "artist_mbids": 2,
    }
    assert all(item.method == "exact" for item in counts.values())

    nulls = {item.field: item for item in profile.nulls}
    assert nulls["recording_mbid"].null_rows == 1
    assert nulls["recording_mbid"].valid_rows == 3
    assert nulls["artist_names"].null_rows == 1
    assert nulls["artist_names"].empty_list_rows == 1
    assert nulls["artist_names"].non_empty_rows == 2
    assert nulls["artist_names"].element_count == 2
    assert nulls["artist_mbids"].null_rows == 1
    assert nulls["artist_mbids"].empty_list_rows == 1

    assert profile.missing.no_user_id == 0
    assert profile.missing.no_user_name == 1
    assert profile.missing.no_recording_mbid == 2
    assert profile.missing.no_recording_msid == 1
    assert profile.missing.no_recording_id == 1
    assert profile.missing.no_artist_scalar == 1
    assert profile.missing.no_artist_names == 2
    assert profile.missing.no_artist_mbids == 2
    assert profile.missing.no_artist_id == 1
    assert profile.missing.no_title == 1
    assert profile.missing.user_id_issue_true == 1
    assert profile.missing.recording_id_issue_true == 1

    assert sets.user_ids == {1, 2}
    assert sets.user_names == {"alice", "bob"}
    assert sets.recording_mbids == {"m1"}
    assert sets.artist_names == {"a1", "a2"}
    assert sets.artist_mbids == {"am1", "am2"}
    assert len(
        {int(value) for chunk in sets.recording_msid_hashes for value in chunk}
    ) == 2
    assert len(
        {int(value) for chunk in sets.title_hashes for value in chunk}
    ) == 2
    assert len(
        {int(value) for chunk in sets.artist_hashes for value in chunk}
    ) == 2

    assert profile.user_identity.rows_with_both == 3
    assert profile.user_identity.distinct_left == 2
    assert profile.user_identity.distinct_right == 2
    assert profile.user_identity.left_with_multiple_right == 0
    assert profile.recording_identity.rows_with_both == 2
    assert profile.recording_identity.distinct_pairs == 1
    assert profile.artist_identity.rows_with_both == 2
    assert profile.artist_identity.distinct_pairs == 2

    repeats = profile.repeats
    assert repeats.rows == 4
    assert repeats.sample_rows == 4
    assert repeats.rows_in_scope == 3
    assert repeats.rows_without_item_id == 1
    assert repeats.unique_user_item_pairs == 3
    assert repeats.repeated_events == 0
    assert repeats.same_timestamp_duplicate_groups == 0
    assert repeats.same_timestamp_excess_events == 0
    assert repeats.repeated_events_at_different_times == 0
    assert repeats.max_same_timestamp_group == 1
    assert repeats.method == "exact_64bit_hash"

    assert mappings.rows_with_user_both == 3
    assert mappings.rows_with_recording_both == 2
    assert mappings.rows_with_artist_both == 2


def test_scan_identity_file_detects_one_to_many_conflicts(
    tmp_path: Path, settings: AuditSettings
) -> None:
    rows = [
        _row(
            user_id=1,
            user_name="alice",
            recording_mbid="m1",
            recording_msid="s1",
            title="t1",
            artist="a1",
            artist_names=["a1"],
            artist_mbids=["am1"],
            timestamp=1,
        ),
        _row(
            user_id=1,
            user_name="alicia",
            recording_mbid="m2",
            recording_msid="s1",
            title="t2",
            artist="a1",
            artist_names=["a1"],
            artist_mbids=["am2"],
            timestamp=2,
        ),
        _row(
            user_id=2,
            user_name="alice",
            recording_mbid="m1",
            recording_msid="s2",
            title="t3",
            artist="a2",
            artist_names=["a2"],
            artist_mbids=["am1"],
            timestamp=3,
        ),
        _row(
            user_id=3,
            user_name="carol",
            recording_mbid="m3",
            recording_msid="s3",
            title="t4",
            artist="a3",
            artist_names=["a3", "a4"],
            artist_mbids=["am3"],
            timestamp=4,
        ),
    ]
    source = _write_source(tmp_path, "listenbrainz_2025_prepared.parquet", rows)
    profile, _, _ = scan_identity_file(source, settings)

    user = profile.user_identity
    assert user.rows_with_both == 4
    assert user.distinct_left == 3
    assert user.distinct_right == 3
    assert user.distinct_pairs == 4
    assert user.left_with_multiple_right == 1
    assert user.right_with_multiple_left == 1
    assert user.max_right_per_left == 2
    assert user.max_left_per_right == 2

    recording = profile.recording_identity
    assert recording.rows_with_both == 4
    assert recording.distinct_left == 3
    assert recording.distinct_right == 3
    assert recording.distinct_pairs == 4
    assert recording.left_with_multiple_right == 1
    assert recording.right_with_multiple_left == 1
    assert recording.max_right_per_left == 2
    assert recording.max_left_per_right == 2

    artist = profile.artist_identity
    assert artist.rows_with_both == 4
    assert artist.distinct_left == 3
    assert artist.distinct_right == 3
    assert artist.distinct_pairs == 4
    assert artist.left_with_multiple_right == 1
    assert artist.right_with_multiple_left == 1
    assert artist.max_right_per_left == 2
    assert artist.max_left_per_right == 2
    assert artist.rows_with_length_mismatch == 1


def test_scan_identity_file_uses_approximate_policy_above_threshold(
    tmp_path: Path, settings: AuditSettings
) -> None:
    approximate_settings = replace(
        settings,
        count_policy=CountPolicy(
            mode="auto",
            exact_max_rows=2,
            approximate_sample_rows=3,
            sample_seed=42,
        ),
    )
    rows = [
        _row(
            user_id=1,
            user_name="u",
            recording_mbid="m1",
            recording_msid=f"s{index}",
            title=f"t{index}",
            artist=f"a{index}",
            artist_names=[f"an{index}"],
            artist_mbids=[f"am{index}"],
            timestamp=index,
        )
        for index in range(1, 7)
    ]
    source = _write_source(tmp_path, "listenbrainz_2026_prepared.parquet", rows)
    profile, _, _ = scan_identity_file(source, approximate_settings)
    counts = _counts(profile)

    assert profile.rows == 6
    assert profile.count_method == "chao1_systematic_sample"
    assert counts["user_id"].method == "exact"
    assert counts["user_id"].observed == 1
    assert counts["recording_mbid"].method == "exact"
    assert counts["recording_mbid"].observed == 1
    assert counts["artist_names"].method == "exact"
    assert counts["artist_names"].observed == 6
    assert counts["artist_mbids"].method == "exact"
    assert counts["artist_mbids"].observed == 6

    for field in ("recording_msid", "title", "artist"):
        item = counts[field]
        assert item.method == APPROX_METHOD
        assert item.observed == 3
        assert item.estimate == pytest.approx(6.0)
        assert item.lower_bound == 3
        assert item.upper_bound == 6
        assert item.sample_rows == 3
        assert item.sample_fraction == pytest.approx(0.5)
        assert item.f1 == 3
        assert item.f2 == 0

    repeats = profile.repeats
    assert repeats.sample_rows == 3
    assert repeats.rows_in_scope == 3
    assert repeats.rows_without_item_id == 0
    assert repeats.unique_user_item_pairs == 3
    assert repeats.repeated_events == 0
    assert repeats.method == "systematic_sample_64bit_hash"


def test_scan_identity_file_counts_repeats_and_same_timestamp_excess(
    tmp_path: Path, settings: AuditSettings
) -> None:
    rows = [
        _row(
            user_id=1,
            user_name="u1",
            recording_mbid=None,
            recording_msid="s1",
            title="t1",
            artist="a1",
            artist_names=["a1"],
            artist_mbids=["am1"],
            timestamp=100,
        ),
        _row(
            user_id=1,
            user_name="u1",
            recording_mbid=None,
            recording_msid="s1",
            title="t1",
            artist="a1",
            artist_names=["a1"],
            artist_mbids=["am1"],
            timestamp=100,
        ),
        _row(
            user_id=1,
            user_name="u1",
            recording_mbid=None,
            recording_msid="s1",
            title="t1",
            artist="a1",
            artist_names=["a1"],
            artist_mbids=["am1"],
            timestamp=200,
        ),
        _row(
            user_id=1,
            user_name="u1",
            recording_mbid=None,
            recording_msid="s2",
            title="t2",
            artist="a2",
            artist_names=["a2"],
            artist_mbids=["am2"],
            timestamp=300,
        ),
        _row(
            user_id=2,
            user_name="u2",
            recording_mbid=None,
            recording_msid="s1",
            title="t1",
            artist="a1",
            artist_names=["a1"],
            artist_mbids=["am1"],
            timestamp=100,
        ),
        _row(
            user_id=3,
            user_name="u3",
            recording_mbid="m3",
            recording_msid=None,
            title="t3",
            artist="a3",
            artist_names=["a3"],
            artist_mbids=["am3"],
            timestamp=400,
        ),
    ]
    source = _write_source(tmp_path, "listenbrainz_2024_prepared.parquet", rows)
    profile, _, _ = scan_identity_file(source, settings)
    repeats = profile.repeats

    assert repeats.rows == 6
    assert repeats.sample_rows == 6
    assert repeats.rows_in_scope == 5
    assert repeats.rows_without_item_id == 1
    assert repeats.unique_user_item_pairs == 3
    assert repeats.repeated_events == 2
    assert repeats.same_timestamp_duplicate_groups == 1
    assert repeats.same_timestamp_excess_events == 1
    assert repeats.repeated_events_at_different_times == 1
    assert repeats.max_same_timestamp_group == 2


def test_global_profile_merges_exact_counts_and_keeps_2026_estimates_separate(
    tmp_path: Path,
) -> None:
    settings = AuditSettings(
        batch_size=4,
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
    first = _write_source(
        tmp_path,
        "listenbrainz_2022_prepared.parquet",
        [
            _row(
                user_id=1,
                user_name="u1",
                recording_mbid="m1",
                recording_msid="s1",
                title="t1",
                artist="a1",
                artist_names=["an1"],
                artist_mbids=["am1"],
                timestamp=1,
            ),
            _row(
                user_id=2,
                user_name="u2",
                recording_mbid=None,
                recording_msid="s2",
                title="t2",
                artist="a2",
                artist_names=["an2"],
                artist_mbids=["am2"],
                timestamp=2,
            ),
            _row(
                user_id=1,
                user_name="u1",
                recording_mbid=None,
                recording_msid="s3",
                title="t3",
                artist="a3",
                artist_names=["an3"],
                artist_mbids=["am3"],
                timestamp=3,
            ),
        ],
    )
    second = _write_source(
        tmp_path,
        "listenbrainz_2023_prepared.parquet",
        [
            _row(
                user_id=2,
                user_name="u2",
                recording_mbid=None,
                recording_msid="s2",
                title="t2",
                artist="a2",
                artist_names=["an2"],
                artist_mbids=["am2"],
                timestamp=4,
            ),
            _row(
                user_id=3,
                user_name="u3",
                recording_mbid="m2",
                recording_msid="s3",
                title="t3",
                artist="a3",
                artist_names=["an3"],
                artist_mbids=["am3"],
                timestamp=5,
            ),
            _row(
                user_id=2,
                user_name="u2",
                recording_mbid=None,
                recording_msid="s4",
                title="t4",
                artist="a4",
                artist_names=["an4"],
                artist_mbids=["am4"],
                timestamp=6,
            ),
        ],
    )
    third = _write_source(
        tmp_path,
        "listenbrainz_2026_prepared.parquet",
        [
            _row(
                user_id=4 + index % 2,
                user_name=f"u{4 + index % 2}",
                recording_mbid="m4" if index < 6 else "m5",
                recording_msid=f"z{index}",
                title=f"zt{index}",
                artist=f"za{index}",
                artist_names=[f"zan{index}"],
                artist_mbids=[f"zam{index}"],
                timestamp=100 + index,
            )
            for index in range(12)
        ],
    )

    report = profile_identity_dataset([first, second, third], settings)
    global_profile = report.global_profile
    counts = {item.field: item for item in global_profile.distincts}

    assert global_profile.rows == 18
    assert counts["user_id"].observed == 5
    assert counts["user_name"].observed == 5
    assert counts["recording_mbid"].observed == 4
    assert counts["artist_mbid"].observed == 16
    assert counts["artist_name"].observed == 16

    assert counts["recording_msid_2022_2025"].observed == 4
    assert counts["recording_msid_2022_2025"].method == HASH_UNION_METHOD
    assert counts["title_2022_2025"].observed == 4
    assert counts["artist_2022_2025"].observed == 4
    assert "recording_msid_2026" in counts
    assert counts["recording_msid_2026"].method == APPROX_METHOD
    assert counts["title_2026"].method == APPROX_METHOD
    assert counts["artist_2026"].method == APPROX_METHOD
    assert len(global_profile.repeats) == 3
    assert all(global_profile.checks.values())


def test_write_identity_reports(
    exact_source: SourceFile, settings: AuditSettings, tmp_path: Path
) -> None:
    report = profile_identity_dataset([exact_source], settings)
    json_path = tmp_path / "identity.json"
    markdown_path = tmp_path / "identity.md"
    generated_at = "2026-12-09T00:00:00+00:00"

    write_identity_json_report(report, json_path, generated_at=generated_at)
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["report_version"] == "1.0"
    assert payload["generated_at_utc"] == generated_at
    assert payload["files"][0]["rows"] == 4
    assert payload["files"][0]["repeats"]["rows_without_item_id"] == 1
    assert payload["global"]["rows"] == 4
    assert payload["global"]["checks"]["rows_reconcile"] is True
    assert payload["global"]["checks"]["repeat_rows_reconcile"] is True
    assert payload["limitations"]
    assert "No usernames" in " ".join(payload["limitations"])
    json_text = json_path.read_text(encoding="utf-8")
    assert "alice" not in json_text
    assert "bob" not in json_text

    write_identity_markdown_report(report, markdown_path, generated_at=generated_at)
    text = markdown_path.read_text(encoding="utf-8")
    assert "# Phase 02 identity and interaction profile (P02.4)" in text
    assert "## 1. Per-file user and recording counts" in text
    assert "## 2. Per-file artist counts" in text
    assert "## 3. Global distinct counts" in text
    assert "## 4. Null and missing identity fields" in text
    assert "## 5. Identifier conflicts and one-to-many mappings" in text
    assert "## 6. Repeated listens and same-timestamp candidates" in text
    assert "## 7. Checks" in text
    assert "PASS" in text
    assert "listenbrainz_2024_prepared.parquet" in text
    assert "alice" not in text
    assert "bob" not in text

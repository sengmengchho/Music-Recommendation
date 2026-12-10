"""Fixture tests for the consolidated Phase 02 dataset audit (P02.8)."""

from __future__ import annotations

import copy
from dataclasses import replace
from pathlib import Path

import pytest

from src.data.consolidation import (
    ReportBundle,
    audit_summary,
    policy_proposal,
    reconcile,
    render_markdown,
    write_figures,
)

FILE = "listenbrainz_2024_prepared.parquet"


def _bundle(rows: int = 10) -> ReportBundle:
    file_report = {
        "files": [
            {
                "name": FILE,
                "rows": rows,
                "columns": [{"name": f"c{i}"} for i in range(30)],
                "reconciliation": {"matches": True},
            }
        ]
    }
    temporal = {
        "files": [{"name": FILE, "rows": rows}],
        "global": {
            "rows": rows,
            "first_event_utc": "2024-01-01T00:00:00+00:00",
            "last_event_utc": "2024-01-10T00:00:00+00:00",
            "unique_timestamps": 8,
            "same_time_groups": 2,
            "max_group_size": 2,
            "rows_by_utc_year": {"2024": rows},
            "rows_by_utc_month": {"1": rows},
            "cutoffs": [
                {
                    "split": "train",
                    "start_utc": "2024-01-01T00:00:00+00:00",
                    "end_utc": "2024-01-08T00:00:00+00:00",
                    "rows": 8,
                    "fraction": 0.8,
                }
            ],
        },
        "checks": {"temporal_ok": True},
    }
    identity = {
        "files": [{"name": FILE, "rows": rows}],
        "global": {
            "distincts": [
                {"field": "user_id", "observed": 3},
                {"field": "recording_mbid", "observed": 4},
                {"field": "recording_msid_2022_2025", "observed": 5},
            ],
            "missing": {
                "no_user_id": 0,
                "no_recording_msid": 0,
                "no_recording_mbid": 5,
                "no_title": 0,
                "no_artist_id": 0,
                "user_id_issue_true": 0,
                "recording_id_issue_true": 0,
            },
            "checks": {"identity_ok": True},
        },
    }
    quality = {
        "files": [{"name": FILE, "rows": rows}],
        "global": {
            "duplicates": [
                {
                    "key": "user_id+recording_msid+timestamp",
                    "groups_with_multiple": 0,
                    "excess_events": 0,
                    "max_group": 1,
                },
                {
                    "key": "user_id+timestamp+title+artist",
                    "groups_with_multiple": 1,
                    "excess_events": 1,
                    "max_group": 2,
                },
            ],
            "flags": [{"name": "possible_duplicate_event", "true_rows": 0}],
            "duration": {
                "rows": rows,
                "null_rows": 5,
                "thresholds": {"over_24h": 0},
            },
            "played": {"positive_rows": 2, "rows_with_duration": 2},
            "genre": {"non_empty_rows": 1, "distinct_values": 1},
            "tags": {
                "non_empty_rows": 1,
                "element_count": 2,
                "distinct_values": 1,
            },
            "checks": {"quality_ok": True},
        },
    }
    activity = {
        "files": [
            {
                "name": FILE,
                "nominal_year": 2024,
                "rows": rows,
                "users": 3,
                "items": 5,
                "user_item_pairs": 6,
                "sparsity": 0.6,
                "top_user_event_share": 0.5,
                "items_per_user": {"p50": 2.0},
            }
        ],
        "global": {
            "rows": rows,
            "users": 3,
            "items": 5,
            "user_item_pairs": 6,
            "repeated_events": 4,
            "sparsity": 0.6,
            "top_user_event_share": 0.5,
            "events_per_user": {
                "total": rows,
                "population": 3,
                "p50": 3,
                "p90": 4,
                "p99": 4,
                "max_value": 4,
                "gini": 0.1,
                "top_1pct_event_share": 0.5,
            },
            "item_popularity": {
                "total": rows,
                "population": 5,
                "p50": 1,
                "p90": 2,
                "p99": 3,
                "max_value": 4,
                "gini": 0.2,
                "top_1pct_event_share": 0.4,
                "singletons": 2,
            },
            "lorenz_points": [[0.0, 0.0], [0.5, 0.2], [1.0, 1.0]],
            "item_rank_points": [[1, 4], [2, 3], [5, 1]],
            "dense_float32_bytes": 100,
            "csr_float32_bytes": 10,
            "csr_float64_bytes": 20,
            "checks": {"activity_ok": True},
        },
    }
    return ReportBundle(
        file=file_report,
        temporal=temporal,
        identity=identity,
        quality=quality,
        activity=activity,
    )


def test_reconcile_passes_on_consistent_reports() -> None:
    bundle = _bundle()
    result = reconcile(bundle)

    assert result.ok
    assert result.total_rows == 10
    assert all(result.report_checks.values())
    assert result.discrepancies == ()


def test_reconcile_detects_row_mismatch() -> None:
    bundle = _bundle()
    broken = copy.deepcopy(dict(bundle.temporal))
    broken["files"][0]["rows"] = 9
    bundle = ReportBundle(
        file=bundle.file,
        temporal=broken,
        identity=bundle.identity,
        quality=bundle.quality,
        activity=bundle.activity,
    )

    result = reconcile(bundle)

    assert not result.ok
    assert any("row counts disagree" in item for item in result.discrepancies)


def test_reconcile_detects_failing_published_check() -> None:
    bundle = _bundle()
    broken = copy.deepcopy(dict(bundle.quality))
    broken["global"]["checks"]["quality_ok"] = False
    bundle = ReportBundle(
        file=bundle.file,
        temporal=bundle.temporal,
        identity=bundle.identity,
        quality=broken,
        activity=bundle.activity,
    )

    result = reconcile(bundle)

    assert not result.ok
    assert not result.report_checks["quality:quality_ok"]


@pytest.mark.parametrize(
    "report",
    [
        {},
        {"files": [{"name": FILE, "rows": 10}], "checks": {}},
        {"files": [{"name": FILE, "rows": 10}], "checks": {"ok": "false"}},
        {"files": [{"name": FILE, "rows": True}], "checks": {"ok": True}},
        {"files": [{"name": FILE, "rows": 10}] * 2, "checks": {"ok": True}},
        {"files": [{"name": FILE, "rows": 10}], "checks": {"ok": True}, "global": {"rows": 9}},
        {"global": {"rows": 10}, "checks": {"ok": True}},
    ],
)
def test_reconcile_rejects_incomplete_or_invalid_evidence(report) -> None:
    assert not reconcile(replace(_bundle(), temporal=report), expected_rows={FILE: 10}).ok


def test_reconcile_requires_the_configured_file_baseline() -> None:
    assert not reconcile(_bundle(), expected_rows={FILE: 10, "missing.parquet": 10}).ok


def test_reconcile_rejects_empty_bundle() -> None:
    assert not reconcile(ReportBundle({}, {}, {}, {}, {})).ok


def test_audit_summary_and_policy_are_populated() -> None:
    bundle = _bundle()
    summary = audit_summary(bundle)
    policy = policy_proposal(bundle)

    assert summary["rows"] == 10
    assert summary["users"] == 3
    assert summary["exact_duplicate_groups"] == 0
    assert summary["metadata_duplicate_groups"] == 1
    assert len(policy["cleaning"]) >= 5
    assert policy["identity"][0]["id"] == "I-01"
    assert policy["temporal"]["cutoffs"]


def test_render_markdown_contains_required_sections() -> None:
    bundle = _bundle()
    text = render_markdown(bundle, reconcile(bundle))

    for heading in (
        "# Phase 02 dataset audit and proposed policy",
        "## 1. Integrity and row reconciliation",
        "## 7. Proposed cleaning and exclusion policy",
        "## 8. Proposed identity policy",
        "## 9. Proposed temporal split",
        "## 11. Evidence and reproduction",
    ):
        assert heading in text
    assert "PASS" in text
    assert "recording_mbid" in text


def test_write_figures_creates_pngs(tmp_path: Path) -> None:
    bundle = _bundle()
    paths = write_figures(bundle, tmp_path)

    assert len(paths) == 4
    for path in paths:
        assert path.exists()
        assert path.stat().st_size > 0
        assert path.suffix == ".png"

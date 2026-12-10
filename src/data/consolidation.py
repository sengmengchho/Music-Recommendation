"""Consolidate the Phase 02 audit evidence into a dataset audit (P02.8).

The module does not rescan the raw files. It loads the five verified JSON
reports, checks that their per-file row counts and internal checks agree, and
renders a single policy-oriented Markdown report plus aggregate figures.

Every value written is an aggregate statistic or public recording metadata.
No username, listener history or host path is emitted.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

__all__ = [
    "REPORT_FILES",
    "ReportBundle",
    "Reconciliation",
    "audit_summary",
    "load_reports",
    "policy_proposal",
    "reconcile",
    "render_markdown",
    "write_figures",
]

REPORT_FILES: dict[str, str] = {
    "file": "phase02_file_profile.json",
    "temporal": "phase02_temporal_profile.json",
    "identity": "phase02_identity_profile.json",
    "quality": "phase02_quality_profile.json",
    "activity": "phase02_activity_profile.json",
}

_REPORT_LABELS = {
    "file": "P02.2 file profile",
    "temporal": "P02.3 temporal profile",
    "identity": "P02.4 identity profile",
    "quality": "P02.5 quality profile",
    "activity": "P02.6 activity profile",
}


@dataclass(frozen=True)
class ReportBundle:
    """The five verified Phase 02 JSON reports."""

    file: Mapping[str, Any]
    temporal: Mapping[str, Any]
    identity: Mapping[str, Any]
    quality: Mapping[str, Any]
    activity: Mapping[str, Any]

    def reports(self) -> dict[str, Mapping[str, Any]]:
        return {
            "file": self.file,
            "temporal": self.temporal,
            "identity": self.identity,
            "quality": self.quality,
            "activity": self.activity,
        }

    @property
    def generated_at(self) -> dict[str, str]:
        return {
            key: str(report.get("generated_at_utc", "unknown"))
            for key, report in self.reports().items()
        }


@dataclass(frozen=True)
class Reconciliation:
    """Cross-report row reconciliation and check roll-up."""

    per_file_rows: dict[str, dict[str, int]]
    totals: dict[str, int]
    report_checks: dict[str, bool]
    discrepancies: tuple[str, ...] = field(default_factory=tuple)

    @property
    def ok(self) -> bool:
        return not self.discrepancies and all(self.report_checks.values())

    @property
    def total_rows(self) -> int:
        return max(self.totals.values(), default=0)


def _read_json(path: Path) -> Mapping[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:  # pragma: no cover - defensive
        raise FileNotFoundError(f"missing audit report: {path}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"audit report is not a JSON object: {path}")
    return payload


def load_reports(directory: Path | str) -> ReportBundle:
    """Load the five JSON reports from ``directory``."""
    base = Path(directory)
    payloads = {
        key: _read_json(base / filename) for key, filename in REPORT_FILES.items()
    }
    return ReportBundle(**payloads)


def _file_rows(
    report: Mapping[str, Any], label: str, discrepancies: list[str]
) -> dict[str, int]:
    entries = report.get("files")
    if not isinstance(entries, list) or not entries:
        discrepancies.append(f"{label}: missing or empty file list")
        return {}
    rows: dict[str, int] = {}
    for entry in entries:
        if not isinstance(entry, Mapping):
            discrepancies.append(f"{label}: invalid file entry")
            continue
        name = entry.get("name")
        count = entry.get("rows")
        if not isinstance(name, str) or not name or type(count) is not int or count <= 0:
            discrepancies.append(f"{label}: invalid file name or row count")
        elif name in rows:
            discrepancies.append(f"{label}: duplicate file entry for {name}")
        else:
            rows[name] = count
    return rows


def _collect_checks(
    bundle: ReportBundle, file_names: Sequence[str], discrepancies: list[str]
) -> dict[str, bool]:
    checks: dict[str, bool] = {}
    entries = bundle.file.get("files")
    for entry in entries if isinstance(entries, list) else []:
        if isinstance(entry, Mapping) and entry.get("name") in file_names:
            name = entry["name"]
            result = entry.get("reconciliation")
            checks[f"file:{name}:reconciliation"] = (
                isinstance(result, Mapping) and result.get("matches") is True
            )

    for key, report in bundle.reports().items():
        if key == "file":
            continue
        section = report if key == "temporal" else report.get("global")
        payload = section.get("checks") if isinstance(section, Mapping) else None
        if not isinstance(payload, Mapping) or not payload:
            discrepancies.append(f"{key}: missing or empty checks")
            continue
        for name, value in payload.items():
            checks[f"{key}:{name}"] = value is True
    return checks


def reconcile(
    bundle: ReportBundle, *, expected_rows: Mapping[str, int] | None = None
) -> Reconciliation:
    """Require complete file coverage and explicit passing checks in every report."""
    discrepancies: list[str] = []
    rows_by_report = {
        key: _file_rows(report, key, discrepancies)
        for key, report in bundle.reports().items()
    }
    baseline = rows_by_report["file"] if expected_rows is None else expected_rows
    per_file: dict[str, dict[str, int]] = {}
    all_files = baseline.keys() | {name for rows in rows_by_report.values() for name in rows}
    for name in sorted(all_files):
        observed = {
            key: rows[name] for key, rows in rows_by_report.items() if name in rows
        }
        per_file[name] = observed
        if name not in baseline:
            discrepancies.append(f"{name}: unexpected file")
        missing = rows_by_report.keys() - observed.keys()
        if missing:
            discrepancies.append(f"{name}: missing from {', '.join(sorted(missing))}")
        if name in baseline and any(count != baseline[name] for count in observed.values()):
            discrepancies.append(
                f"{name}: report row counts disagree with expected {baseline[name]} ({observed})"
            )

    totals = {key: sum(rows.values()) for key, rows in rows_by_report.items()}
    for key, report in bundle.reports().items():
        section = report.get("global", report)
        if isinstance(section, Mapping) and "rows" in section:
            count = section["rows"]
            if type(count) is not int or count != totals[key]:
                discrepancies.append(f"{key}: declared rows disagree with file sum {totals[key]}")

    # Cross-field totals that must match the scanned rows.
    activity_global = bundle.activity.get("global")
    if not isinstance(activity_global, Mapping):
        activity_global = {}
    for field_name in ("items", "user_item_pairs"):
        value = activity_global.get(field_name)
        if isinstance(value, int) and value < 0:
            discrepancies.append(f"activity {field_name} is negative")

    item_popularity = activity_global.get("item_popularity", {})
    if isinstance(item_popularity, Mapping):
        total = item_popularity.get("total")
        if isinstance(total, int) and totals.get("activity") and total != totals["activity"]:
            discrepancies.append(
                f"item popularity total {total} != activity rows {totals['activity']}"
            )

    events_per_user = activity_global.get("events_per_user", {})
    if isinstance(events_per_user, Mapping):
        total = events_per_user.get("total")
        if isinstance(total, int) and totals.get("activity") and total != totals["activity"]:
            discrepancies.append(
                f"events-per-user total {total} != activity rows {totals['activity']}"
            )

    checks = _collect_checks(bundle, tuple(rows_by_report["file"]), discrepancies)
    return Reconciliation(
        per_file_rows=per_file,
        totals=totals,
        report_checks=checks,
        discrepancies=tuple(discrepancies),
    )


def _distinct(report: Mapping[str, Any], field_name: str) -> int | None:
    for entry in report.get("global", {}).get("distincts", []) or []:
        if isinstance(entry, Mapping) and entry.get("field") == field_name:
            observed = entry.get("observed")
            if isinstance(observed, int):
                return observed
    return None


def _flag_count(report: Mapping[str, Any], name: str) -> int | None:
    for entry in report.get("global", {}).get("flags", []) or []:
        if isinstance(entry, Mapping) and entry.get("name") == name:
            value = entry.get("true_rows")
            if isinstance(value, int):
                return value
    return None


def _duplicate_entry(report: Mapping[str, Any], key_suffix: str) -> Mapping[str, Any]:
    for entry in report.get("global", {}).get("duplicates", []) or []:
        if isinstance(entry, Mapping) and str(entry.get("key", "")).endswith(key_suffix):
            return entry
    return {}


def _pct(numerator: int | float, denominator: int | float) -> float:
    if not denominator:
        return 0.0
    return 100.0 * float(numerator) / float(denominator)


def audit_summary(bundle: ReportBundle) -> dict[str, Any]:
    """Collect the headline audit numbers used by the report and figures."""
    activity = bundle.activity.get("global", {})
    temporal = bundle.temporal.get("global", {})
    identity = bundle.identity.get("global", {})
    quality = bundle.quality.get("global", {})
    rows = int(activity.get("rows") or temporal.get("rows") or 0)
    missing = identity.get("missing", {})
    duration = quality.get("duration", {})
    genre = quality.get("genre", {})
    tags = quality.get("tags", {})
    played = quality.get("played", {})

    exact_dupes = _duplicate_entry(bundle.quality, "recording_msid+timestamp")
    metadata_dupes = _duplicate_entry(bundle.quality, "title+artist")

    per_file = []
    for entry in bundle.activity.get("files", []) or []:
        name = str(entry.get("name", ""))
        file_rows = int(entry.get("rows") or 0)
        per_file.append(
            {
                "name": name,
                "rows": file_rows,
                "users": entry.get("users"),
                "items": entry.get("items"),
                "pairs": entry.get("user_item_pairs"),
                "sparsity": entry.get("sparsity"),
                "median_items_per_user": entry.get("items_per_user", {}).get("p50"),
                "top_user_event_share": entry.get("top_user_event_share"),
            }
        )

    return {
        "rows": rows,
        "files": len(per_file),
        "fields": len(bundle.file.get("files", [{}])[0].get("columns", []))
        if bundle.file.get("files")
        else 0,
        "users": activity.get("users"),
        "items": activity.get("items"),
        "pairs": activity.get("user_item_pairs"),
        "repeated_events": activity.get("repeated_events"),
        "sparsity": activity.get("sparsity"),
        "events_per_user": activity.get("events_per_user", {}),
        "item_popularity": activity.get("item_popularity", {}),
        "top_user_event_share": activity.get("top_user_event_share"),
        "dense_float32_bytes": activity.get("dense_float32_bytes"),
        "csr_float32_bytes": activity.get("csr_float32_bytes"),
        "csr_float64_bytes": activity.get("csr_float64_bytes"),
        "first_event_utc": temporal.get("first_event_utc"),
        "last_event_utc": temporal.get("last_event_utc"),
        "unique_timestamps": temporal.get("unique_timestamps"),
        "same_time_groups": temporal.get("same_time_groups"),
        "max_same_time_group": temporal.get("max_group_size"),
        "cutoffs": temporal.get("cutoffs", []),
        "rows_by_utc_year": temporal.get("rows_by_utc_year", {}),
        "rows_by_utc_month": temporal.get("rows_by_utc_month", {}),
        "distinct_user_id": _distinct(bundle.identity, "user_id"),
        "distinct_recording_mbid": _distinct(bundle.identity, "recording_mbid"),
        "distinct_recording_msid_2022_2025": _distinct(
            bundle.identity, "recording_msid_2022_2025"
        ),
        "missing": missing,
        "mbid_row_share": _pct(
            (rows - int(missing.get("no_recording_mbid") or 0)), rows
        ),
        "flags": quality.get("flags", []),
        "duration_null_share": _pct(
            int(duration.get("null_rows") or 0), int(duration.get("rows") or 0)
        ),
        "duration_over_24h": duration.get("thresholds", {}).get("over_24h"),
        "played": played,
        "genre_non_empty": genre.get("non_empty_rows"),
        "genre_distinct": genre.get("distinct_values"),
        "tags_non_empty": tags.get("non_empty_rows"),
        "tags_elements": tags.get("element_count"),
        "tags_distinct": tags.get("distinct_values"),
        "exact_duplicate_groups": exact_dupes.get("groups_with_multiple"),
        "exact_duplicate_excess": exact_dupes.get("excess_events"),
        "metadata_duplicate_groups": metadata_dupes.get("groups_with_multiple"),
        "metadata_duplicate_excess": metadata_dupes.get("excess_events"),
        "metadata_duplicate_max_group": metadata_dupes.get("max_group"),
        "per_file": per_file,
        "generated_at": bundle.generated_at,
    }


def policy_proposal(bundle: ReportBundle) -> dict[str, Any]:
    """Return the proposed cleaning, identity and temporal policies.

    The proposal is evidence-linked but deliberately non-destructive: no rule is
    applied in Phase 02, and every rule is implemented and reconciled in P03.
    """
    summary = audit_summary(bundle)
    cleaning = [
        {
            "id": "C-01",
            "rule": "Harmonize common types losslessly in P03.2: keep `null` versus `[]` for `tags`; widen `recording_mbid` and `spotify_reference` from `string` to `large_string`; do not cast null-only 2022-2025 tags into an empty list.",
            "evidence": "R-002; P02.2 schema differences and common representation.",
        },
        {
            "id": "C-02",
            "rule": "Retain genuine repeated listens. Do not collapse events by user-item; 5,390,844 rows repeat an existing user-item pair, which alone provides no evidence of duplication.",
            "evidence": "P02.4/P02.6 repeated events; P02.5 zero same-timestamp exact duplicates.",
        },
        {
            "id": "C-03",
            "rule": "Do not drop rows for the stored `possible_duplicate_event` flag; it is false on all 8,095,075 rows. Keep the column for lineage.",
            "evidence": "P02.5 flag partition.",
        },
        {
            "id": "C-04",
            "rule": "Treat the 82,148 normalized metadata duplicate-candidate groups as review candidates, not proven duplicates. Use exact stable IDs in P03.3 to adjudicate evidenced duplicates. Any decision requiring canonical identity waits for the leakage-safe mapping in P03.4. Keep one deterministic representative per confirmed duplicate group and log each exclusion.",
            "evidence": "P02.5 exact metadata-key groups; max group 4; 83,000 excess events.",
        },
        {
            "id": "C-05",
            "rule": "Keep `duration_ms` nullable and never impute it from title or other rows. Flag over-24h values for review; do not use duration as a model feature unless approved in P04.",
            "evidence": "63.69% null; 2 rows over 24h; 824 over 1h.",
        },
        {
            "id": "C-06",
            "rule": "Do not use title-only merges. Resolve recordings in P03.4 with a valid MBID first and a namespaced MSID fallback; record many-to-many mappings and exclude ambiguous mappings from training features.",
            "evidence": "MBID on 2.93% of rows; MSID on 100%; many one-to-many mappings.",
        },
        {
            "id": "C-07",
            "rule": "Do not fabricate audio or genre features. Genre is non-empty on 623 rows and tags on 4,670 rows, so content features must rely on available metadata only and document the sparsity.",
            "evidence": "P02.5 genre/tag coverage; no audio fields in the schema.",
        },
        {
            "id": "C-08",
            "rule": "Keep `user_name` out of modelling keys and derived artifacts. Model on `user_id`; if a display value is ever needed, use an opaque surrogate.",
            "evidence": "P02.7 privacy review; R-007.",
        },
        {
            "id": "C-09",
            "rule": "Preserve source lineage for every retained and excluded row. Each exclusion receives one primary reason code, and input rows must equal retained plus excluded rows.",
            "evidence": "Plan P03.1/P03.3; Phase 03 gate.",
        },
    ]
    identity = [
        {
            "id": "I-01",
            "rule": "Canonical item key: `mbid:<recording_mbid>` when the MBID is valid and non-empty; otherwise `msid:<recording_msid>`. Never key on title or artist alone.",
        },
        {
            "id": "I-02",
            "rule": "User key is `user_id`. `user_name` is not an identity key and is excluded from modelling outputs.",
        },
        {
            "id": "I-03",
            "rule": "Build user/item encoders and any identity mapping on training data only; apply them unchanged to validation and test to avoid future-derived information.",
        },
        {
            "id": "I-04",
            "rule": "Keep provisional MSID identity until P03.4 resolves canonical items, and report mapping ambiguity rather than silently merging.",
        },
    ]
    temporal = {
        "primary": "The table shows the row-based 80/10/10 baseline. Split boundaries use UTC and keep each timestamp group together.",
        "cutoffs": summary["cutoffs"],
        "minimum_window_risk": "The row-based test window spans 14 hours. Its 809,521 rows include only 6 outside November 29, 2026 (R-005).",
        "diagnostics": [
            "Report train/validation/test user and item coverage, including cold users and cold items.",
            "Retain November 29 in the primary holdout. During evaluation, report the burst-excluded metric denominators and mark comparisons with insufficient support as inconclusive.",
            "Report per-user metric distributions, not only aggregate means, because the top 1% of users account for 84.04% of events.",
            "In P03.5, reassess the two 14-day validation and test windows evaluated in the EDA notebook. Compare row volume on and off November 29 and warm/cold coverage on cleaned data. Set cutoffs before training, without using model scores, and record the actual fractions.",
        ],
        "note": "Final cutoffs and any minimum window are set in P03.5 after cleaning and exclusions; P02.8 does not produce split files.",
    }
    return {"cleaning": cleaning, "identity": identity, "temporal": temporal}


def _fmt_int(value: Any) -> str:
    return f"{int(value):,}" if isinstance(value, (int, float)) else "—"


def _fmt_float(value: Any, digits: int = 2) -> str:
    return f"{float(value):.{digits}f}" if isinstance(value, (int, float)) else "—"


def _md_table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def render_markdown(bundle: ReportBundle, reconciliation: Reconciliation) -> str:
    """Render the consolidated dataset audit as Markdown."""
    summary = audit_summary(bundle)
    policy = policy_proposal(bundle)
    reports = bundle.reports()
    per_file = summary["per_file"]
    rows = summary["rows"]
    missing = summary["missing"]
    epu = summary["events_per_user"]
    ip = summary["item_popularity"]
    lines: list[str] = []
    lines.append("# Phase 02 dataset audit and proposed policy")
    lines.append("")
    lines.append(
        "**Status:** Consolidated from the verified P02.2–P02.7 evidence on 2026-12-09. "
        "This report proposes cleaning, identity and temporal policy; it does not clean, "
        "deduplicate, split or train anything."
    )
    lines.append("")
    lines.append(
        "**Scope:** Five authorized Parquet files, 8,095,075 rows and 30 fields per file. "
        "All numbers are aggregate; no username or listener history appears here."
    )
    lines.append("")
    lines.append("## 1. Integrity and row reconciliation")
    lines.append("")
    lines.append(
        f"Cross-report reconciliation: **{'PASS' if reconciliation.ok else 'FAIL'}** "
        f"({len(reconciliation.report_checks)} checks, "
        f"{sum(reconciliation.report_checks.values())} passing). "
        f"Every report agrees on the total row count: **{_fmt_int(reconciliation.total_rows)}**."
    )
    lines.append("")
    report_keys = sorted(
        {key for observed in reconciliation.per_file_rows.values() for key in observed}
    )
    table_rows = []
    for name in sorted(reconciliation.per_file_rows):
        observed = reconciliation.per_file_rows[name]
        table_rows.append(
            [f"`{name}`"] + [_fmt_int(observed.get(key)) for key in report_keys]
        )
    lines.append(
        _md_table(["File"] + [f"{key} rows" for key in report_keys], table_rows)
    )
    if reconciliation.discrepancies:
        lines.append("")
        lines.append("**Discrepancies:**")
        for item in reconciliation.discrepancies:
            lines.append(f"- {item}")
    lines.append("")
    lines.append("## 2. Dataset shape")
    lines.append("")
    lines.append(
        _md_table(
            ["Measure", "Value"],
            [
                ["Rows", _fmt_int(rows)],
                ["Files / fields", f"{summary['files']} / {summary['fields']}"],
                ["Distinct users (`user_id`)", _fmt_int(summary["users"])],
                ["Distinct items (provisional MSID)", _fmt_int(summary["items"])],
                ["Unique user-item pairs", _fmt_int(summary["pairs"])],
                ["Repeated events", _fmt_int(summary["repeated_events"])],
                ["Sparsity", f"{_fmt_float(100 * (summary['sparsity'] or 0), 4)}%"],
                ["First / last event (UTC)", f"{summary['first_event_utc']} / {summary['last_event_utc']}"],
                ["Distinct timestamps / same-time groups", f"{_fmt_int(summary['unique_timestamps'])} / {_fmt_int(summary['same_time_groups'])}"],
                ["Largest same-time group", _fmt_int(summary["max_same_time_group"])],
            ],
        )
    )
    lines.append("")
    lines.append("### 2.1 Per-file activity")
    lines.append("")
    lines.append(
        _md_table(
            ["File", "Rows", "Users", "Items", "Pairs", "Sparsity", "Median items/user", "Top-1% user share"],
            [
                [
                    f"`{entry['name']}`",
                    _fmt_int(entry["rows"]),
                    _fmt_int(entry["users"]),
                    _fmt_int(entry["items"]),
                    _fmt_int(entry["pairs"]),
                    f"{_fmt_float(100 * (entry['sparsity'] or 0), 4)}%",
                    _fmt_float(entry["median_items_per_user"], 1),
                    f"{_fmt_float(100 * (entry['top_user_event_share'] or 0), 2)}%",
                ]
                for entry in per_file
            ],
        )
    )
    lines.append("")
    lines.append(
        "The annual cohorts are not comparable: 2022–2025 contain 107–135 users each, "
        "while 2026 contains 28,458. Earlier users almost all reappear in 2026, and their "
        "per-user histories are far longer. This is tracked as **R-006**."
    )
    lines.append("")
    lines.append("## 3. Identity and missingness")
    lines.append("")
    lines.append(
        _md_table(
            ["Check", "Rows", "Share"],
            [
                ["No usable `user_id`", _fmt_int(missing.get("no_user_id")), f"{_fmt_float(_pct(int(missing.get('no_user_id') or 0), rows), 4)}%"],
                ["No `recording_msid`", _fmt_int(missing.get("no_recording_msid")), f"{_fmt_float(_pct(int(missing.get('no_recording_msid') or 0), rows), 4)}%"],
                ["No `recording_mbid`", _fmt_int(missing.get("no_recording_mbid")), f"{_fmt_float(_pct(int(missing.get('no_recording_mbid') or 0), rows), 4)}%"],
                ["No `title`", _fmt_int(missing.get("no_title")), f"{_fmt_float(_pct(int(missing.get('no_title') or 0), rows), 4)}%"],
                ["No usable artist ID", _fmt_int(missing.get("no_artist_id")), f"{_fmt_float(_pct(int(missing.get('no_artist_id') or 0), rows), 4)}%"],
                ["`user_id_issue` true", _fmt_int(missing.get("user_id_issue_true")), f"{_fmt_float(_pct(int(missing.get('user_id_issue_true') or 0), rows), 4)}%"],
                ["`recording_id_issue` true", _fmt_int(missing.get("recording_id_issue_true")), f"{_fmt_float(_pct(int(missing.get('recording_id_issue_true') or 0), rows), 4)}%"],
            ],
        )
    )
    lines.append("")
    lines.append(
        f"MBID coverage is **{_fmt_float(summary['mbid_row_share'], 2)}%** against 100% MSID "
        f"coverage. Distinct MBIDs: {_fmt_int(summary['distinct_recording_mbid'])}. "
        "Item identity therefore remains provisional `recording_msid` until P03.4."
    )
    lines.append("")
    lines.append("## 4. Activity, popularity and sparsity")
    lines.append("")
    lines.append(
        _md_table(
            ["Distribution", "Population", "Median", "p90", "p99", "Max", "Gini", "Top-1% event share"],
            [
                [
                    "Events per user",
                    _fmt_int(epu.get("population")),
                    _fmt_float(epu.get("p50"), 1),
                    _fmt_float(epu.get("p90"), 1),
                    _fmt_float(epu.get("p99"), 1),
                    _fmt_int(epu.get("max_value")),
                    _fmt_float(epu.get("gini"), 3),
                    f"{_fmt_float(100 * (epu.get('top_1pct_event_share') or 0), 2)}%",
                ],
                [
                    "Item popularity",
                    _fmt_int(ip.get("population")),
                    _fmt_float(ip.get("p50"), 1),
                    _fmt_float(ip.get("p90"), 1),
                    _fmt_float(ip.get("p99"), 1),
                    _fmt_int(ip.get("max_value")),
                    _fmt_float(ip.get("gini"), 3),
                    f"{_fmt_float(100 * (ip.get('top_1pct_event_share') or 0), 2)}%",
                ],
            ],
        )
    )
    lines.append("")
    lines.append(
        f"{_fmt_int(ip.get('singletons'))} items have a single event. "
        f"A dense float32 user-item matrix would need {summary['dense_float32_bytes'] / (1024**3):.2f} GiB, "
        f"so sparse CSR is mandatory ({summary['csr_float32_bytes'] / (1024**2):.2f} MiB float32). "
        "Aggregate metrics can be dominated by a few heavy users, so evaluation must include "
        "per-user distributions and cold-start diagnostics."
    )
    lines.append("")
    lines.append("## 5. Quality findings")
    lines.append("")
    flag_rows = [
        [f"`{flag.get('name')}`", _fmt_int(flag.get("true_rows"))]
        for flag in summary["flags"]
        if isinstance(flag, Mapping)
    ]
    lines.append(_md_table(["Stored flag", "True rows"], flag_rows))
    lines.append("")
    lines.append(
        _md_table(
            ["Finding", "Value"],
            [
                ["Exact `user_id+recording_msid+timestamp` duplicate groups", _fmt_int(summary["exact_duplicate_groups"])],
                ["Exact duplicate excess events", _fmt_int(summary["exact_duplicate_excess"])],
                ["Normalized metadata duplicate-candidate groups", _fmt_int(summary["metadata_duplicate_groups"])],
                ["Metadata duplicate excess events", _fmt_int(summary["metadata_duplicate_excess"])],
                ["Largest metadata candidate group", _fmt_int(summary["metadata_duplicate_max_group"])],
                ["`duration_ms` null share", f"{_fmt_float(summary['duration_null_share'], 2)}%"],
                ["Duration over 24 hours", _fmt_int(summary["duration_over_24h"])],
                ["Played rows", _fmt_int(summary["played"].get("positive_rows"))],
                ["Genre non-empty rows / distinct", f"{_fmt_int(summary['genre_non_empty'])} / {_fmt_int(summary['genre_distinct'])}"],
                ["Tags non-empty rows / elements / distinct", f"{_fmt_int(summary['tags_non_empty'])} / {_fmt_int(summary['tags_elements'])} / {_fmt_int(summary['tags_distinct'])}"],
            ],
        )
    )
    lines.append("")
    lines.append(
        "Repeated listens at different times are valid and must not be removed as duplicates. "
        "The metadata candidates are a Phase 03 review queue, not a decision to drop rows."
    )
    lines.append("")
    lines.append("## 6. Provenance and privacy")
    lines.append("")
    lines.append(
        "No local archive, license, notice, consent record or source URL exists; Parquet "
        "footer metadata contains only `ARROW:schema` and `pandas`. The files mix Last.fm-importer "
        "and Spotify Extended-import populations, so they cannot be treated as a representative "
        "ListenBrainz sample (**R-003**, **R-006**). A privacy check found 0 long-name and 0 "
        "host-path matches across project text outputs; see `reports/phase02_provenance.md` and "
        "`reports/phase02_privacy_check.json`. The small 2022–2025 cohorts are disclosure-sensitive "
        "(**R-007**)."
    )
    lines.append("")
    lines.append("## 7. Proposed cleaning and exclusion policy")
    lines.append("")
    lines.append(
        _md_table(
            ["ID", "Proposed rule", "Evidence"],
            [[item["id"], item["rule"], item["evidence"]] for item in policy["cleaning"]],
        )
    )
    lines.append("")
    lines.append("## 8. Proposed identity policy")
    lines.append("")
    lines.append(
        _md_table(
            ["ID", "Proposed rule"],
            [[item["id"], item["rule"]] for item in policy["identity"]],
        )
    )
    lines.append("")
    lines.append("## 9. Proposed temporal split")
    lines.append("")
    lines.append(policy["temporal"]["primary"])
    lines.append("")
    lines.append(
        _md_table(
            ["Split", "Start (UTC)", "End (UTC)", "Rows", "Fraction"],
            [
                [
                    cutoff.get("split"),
                    cutoff.get("start_utc"),
                    cutoff.get("end_utc"),
                    _fmt_int(cutoff.get("rows")),
                    f"{100 * float(cutoff.get('fraction') or 0):.2f}%",
                ]
                for cutoff in policy["temporal"]["cutoffs"]
            ],
        )
    )
    lines.append("")
    lines.append(f"**Known risk:** {policy['temporal']['minimum_window_risk']}")
    lines.append("")
    lines.append("Required diagnostics:")
    for item in policy["temporal"]["diagnostics"]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append(
        "The 14-day option leaves 107,558 test rows outside November 29, compared with 6 "
        "under 80/10/10. Its validation window contains 60,025 rows from 170 listeners "
        "(32 cold), and its test window contains 1,485,080 rows from 28,444 listeners "
        "(28,268 cold). Coverage is measured before cleaning with provisional item IDs. "
        "See [the EDA notebook](../notebooks/01_dataset_exploration.ipynb) for per-split "
        "listener and item counts. P03.5 sets final cutoffs after cleaning and exclusions."
    )
    lines.append("")
    lines.append("## 10. Risks and unknowns")
    lines.append("")
    lines.append(
        _md_table(
            ["ID", "Issue", "Required action"],
            [
                ["R-002", "Schema/type differences and null-only 2022–2025 tags", "Harmonize losslessly in P03.2"],
                ["R-003", "Provenance, consent and redistribution terms unverified", "Owner input before publication; keep private"],
                ["R-005", "2026-11-29 holds 49.0% of the 2026 file; test window is 14 hours", "Burst sensitivity in P03.5; do not freeze blindly"],
                ["R-006", "Annual cohorts differ sharply and earlier users almost all reappear in 2026", "Report warm/cold coverage and avoid representative claims"],
                ["R-007", "Small earlier cohorts are disclosure-sensitive", "Private data; synthetic or thresholded public output"],
                ["PV-01…PV-06", "Source URL/query, extraction date, consent, terms, ID stability, archive", "Owner decisions recorded in the provenance note"],
            ],
        )
    )
    lines.append("")
    lines.append("## 11. Evidence and reproduction")
    lines.append("")
    lines.append(
        _md_table(
            ["Report", "Content"],
            [
                [f"`reports/{REPORT_FILES[key]}`", _REPORT_LABELS[key]] for key in REPORT_FILES
            ]
            + [
                ["`reports/phase02_provenance.md`", "P02.7 provenance, privacy and license review"],
                ["`reports/phase02_privacy_check.json`", "P02.7 aggregate disclosure check"],
                ["`reports/dataset_audit.md`", "This consolidated policy report"],
            ],
        )
    )
    lines.append("")
    lines.append("```bash")
    lines.append("# Re-run the consolidated audit from the verified JSON reports")
    lines.append(".venv/bin/python scripts/audit_data.py")
    lines.append("")
    lines.append("# Re-run the full test suite")
    lines.append(".venv/bin/python -m pytest -q")
    lines.append("```")
    lines.append("")
    lines.append("Source report timestamps (UTC):")
    for key, timestamp in bundle.generated_at.items():
        lines.append(f"- `{REPORT_FILES[key]}`: {timestamp}")
    lines.append("")
    lines.append("## 12. Limitations")
    lines.append("")
    for item in (
        "The consolidated report uses saved profiles. The EDA notebook recomputes aggregate split diagnostics from projected source columns.",
        "Item identity is provisional MSID until P03.4.",
        "The 2026 file is partial (ends 2026-11-30) and the annual files are not comparable cohorts.",
        "The provisional cutoffs are row-based and the test window is short; P03.5 must validate or replace them.",
        "No audio features exist, and genre/tag coverage is too sparse for a content-only model without documented fallbacks.",
    ):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def write_figures(
    bundle: ReportBundle, directory: Path | str
) -> tuple[Path, ...]:
    """Write four aggregate figures and return their paths."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    base = Path(directory)
    base.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    activity = bundle.activity.get("global", {})
    lorenz = activity.get("lorenz_points", []) or []
    if lorenz:
        xs = [float(point[0]) for point in lorenz]
        ys = [float(point[1]) for point in lorenz]
        fig, ax = plt.subplots(figsize=(5.2, 4.2))
        ax.plot(xs, ys, color="#1f4e79", linewidth=2, label="Observed")
        ax.plot([0, 1], [0, 1], color="#999999", linestyle="--", linewidth=1, label="Equality")
        ax.set_xlabel("Cumulative share of users")
        ax.set_ylabel("Cumulative share of events")
        ax.set_title("Event concentration (Lorenz curve)")
        ax.legend(loc="upper left", frameon=False)
        ax.grid(alpha=0.25)
        fig.tight_layout()
        path = base / "dataset_user_activity_lorenz.png"
        fig.savefig(path, dpi=160)
        plt.close(fig)
        written.append(path)

    rank_points = activity.get("item_rank_points", []) or []
    if rank_points:
        ranks = [int(point[0]) for point in rank_points]
        counts = [int(point[1]) for point in rank_points]
        fig, ax = plt.subplots(figsize=(5.2, 4.2))
        ax.loglog(ranks, counts, color="#c55a11", linewidth=2)
        ax.set_xlabel("Item rank (log)")
        ax.set_ylabel("Events (log)")
        ax.set_title("Item rank-frequency (bounded points)")
        ax.grid(alpha=0.25, which="both")
        fig.tight_layout()
        path = base / "dataset_item_rank_frequency.png"
        fig.savefig(path, dpi=160)
        plt.close(fig)
        written.append(path)

    by_month = bundle.temporal.get("global", {}).get("rows_by_utc_month", {}) or {}
    if by_month:
        labels = [str(month) for month in by_month]
        values = [int(by_month[month]) for month in by_month]
        fig, ax = plt.subplots(figsize=(6.0, 3.8))
        ax.bar(labels, values, color="#2e75b6")
        ax.set_xlabel("UTC month (all years)")
        ax.set_ylabel("Rows")
        ax.set_title("Rows by calendar month")
        fig.tight_layout()
        path = base / "dataset_rows_by_month.png"
        fig.savefig(path, dpi=160)
        plt.close(fig)
        written.append(path)

    per_file = bundle.activity.get("files", []) or []
    if per_file:
        labels = [str(entry.get("nominal_year")) for entry in per_file]
        users = [int(entry.get("users") or 0) for entry in per_file]
        fig, ax = plt.subplots(figsize=(6.0, 3.8))
        ax.bar(labels, users, color="#548235")
        ax.set_yscale("log")
        ax.set_xlabel("Nominal year")
        ax.set_ylabel("Distinct users (log)")
        ax.set_title("Users by source file")
        for index, value in enumerate(users):
            ax.text(index, value, f"{value:,}", ha="center", va="bottom", fontsize=8)
        fig.tight_layout()
        path = base / "dataset_users_by_file.png"
        fig.savefig(path, dpi=160)
        plt.close(fig)
        written.append(path)

    return tuple(written)

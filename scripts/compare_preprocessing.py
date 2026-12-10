"""Produce the aggregate P03.5 decision report from the private staged work."""

from datetime import date, datetime, time, timezone
from pathlib import Path
import json
import os
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import load_data_config
from src.preprocessing.clean import sha256, verify_sources
from src.preprocessing.contract import CONFIG_PATH, load_preprocessing_config, private_directory
from src.preprocessing.identity import iter_identity
from src.preprocessing.split import candidate_windows, compare_candidate, scan_times_and_burst


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _percent(numerator: int, denominator: int) -> str:
    return f"{numerator / denominator:.2%}" if denominator else "—"


def _markdown_table(headers, rows):
    return [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
        *["| " + " | ".join(f"{item:,}" if isinstance(item, int) else item for item in row) + " |"
          for row in rows],
    ]


def _render(payload: dict) -> str:
    counts = payload["row_reconciliation"]
    burst = payload["burst_profile"]
    on_day, rest = burst["burst"], burst["rest_of_utc_year"]
    peak = max(burst["rows_by_utc_hour"])
    peak_hour = burst["rows_by_utc_hour"].index(peak)
    candidates = payload["candidates"]
    names = {"row_based": "Row-based", "calendar_window": f"{payload['calendar_holdout_days']}-day holdouts"}
    part_rows, support_rows = [], []
    for candidate in candidates:
        label = names[candidate["candidate"]]
        for split in ("train", "validation", "test"):
            stats = candidate[split]
            part_rows.append((
                label, split, stats["rows"], _percent(stats["rows"], counts["retained"]),
                stats.get("warm_listeners", stats["listeners"]), stats.get("cold_listeners", "—"),
                stats.get("warm_items", stats["items"]), stats.get("cold_items", "—"),
                stats.get("rows_outside_burst", "—"),
            ))
        for split in ("validation", "test"):
            stats = candidate[split]
            for scope, row_count, evidence in (
                ("All dates", stats["rows"], stats["evaluation_support"]),
                ("Outside burst", stats["rows_outside_burst"], stats["evaluation_support_outside_burst"]),
            ):
                support_rows.append((
                    label, split, scope, row_count, evidence["train_catalog_positive_rows"],
                    evidence["warm_listener_catalog_positive_rows"],
                    evidence["warm_listeners_with_catalog_positive"],
                    evidence["warm_listener_novel_catalog_positive_rows"],
                    evidence["warm_listeners_with_novel_catalog_positive"],
                ))
    lines = [
        "# Phase 03 provisional split comparison",
        "",
        "**Status** — P03.5 owner decision checkpoint. Candidate boundaries are provisional.",
        "",
        f"The five source files match the authorized manifest. The pipeline retained {counts['retained']:,} "
        f"of {counts['input']:,} events and excluded {counts['excluded']:,}. "
        "Each file reconciled independently. The exact duplicate check preserved metadata-only candidates.",
        "",
        f"## {payload['burst_utc_day']} UTC",
        "",
        f"The [Phase 02 temporal profile](phase02_temporal_profile.md) reported "
        f"{payload['phase02_burst_rows']:,} raw rows that day. "
        f"The cleaned view retains {on_day['rows']:,}, "
        f"{_percent(on_day['rows'], on_day['rows'] + rest['rows'])} of its UTC year. "
        f"The busiest UTC hour starts at {peak_hour:02d}:00 with {peak:,} rows. "
        f"The largest same-second group contains {burst['largest_equal_second_group']:,} events.",
        "",
        *_markdown_table(
            ["Cohort", "Events", "Listeners", "Direct items", "Observed MBID", "Events from top 1% of listeners"],
            [(label, stat["rows"], stat["listeners"], stat["direct_items"],
              _percent(stat["observed_mbid_rows"], stat["rows"]),
              _percent(stat["events_from_top_1pct_listeners"], stat["rows"]))
             for label, stat in (("Burst day", on_day), ("Rest of UTC year", rest))],
        ),
        "",
        *_markdown_table(
            ["Signal", "Category", "Burst events", "Rest-of-year events"],
            [(title, group, on_day[field].get(group, 0), rest[field].get(group, 0))
             for title, field in (("Submission client", "client_group_rows"), ("Service", "service_group_rows"))
             for group in sorted(on_day[field].keys() | rest[field].keys())],
        ),
        "",
        "These are aggregate source signals. The extract does not establish the reason for the concentration.",
        "",
        "## Candidate partitions",
        "",
        "UTC boundaries group equal timestamps. Training uses directly observed recording keys. "
        "For a holdout event without an observed MBID, an unambiguous alias may come from that "
        "candidate’s training window. A held-out listener or item is cold when absent from training.",
        "",
        *_markdown_table(
            ["Candidate", "Validation starts (UTC)", "Test starts (UTC)", "Train aliases", "Ambiguous training MSIDs"],
            [(names[c["candidate"]], c["cutoffs_provisional"]["validation_start_utc"],
              c["cutoffs_provisional"]["test_start_utc"], c["fit_aliases"], c["ambiguous_training_msids"])
             for c in candidates],
        ),
        "",
        *_markdown_table(
            ["Candidate", "Split", "Rows", "Share", "Warm listeners", "Cold listeners", "Warm items", "Cold items",
             "Rows outside burst"],
            part_rows,
        ),
        "",
        "## Evaluation support",
        "",
        "Catalog positives are held-out events for items present in training. Warm-listener positives "
        "also require prior listener history. Novel positives additionally require the listener-item pair "
        "to be absent from training. Counts are eligibility diagnostics before any scoring.",
        "",
        *_markdown_table(
            ["Candidate", "Split", "Scope", "Rows", "Catalog positive rows", "Warm positive rows",
             "Warm listeners supported", "Novel positive rows", "Warm listeners with novelty support"],
            support_rows,
        ),
        "",
        "The JSON companion records exact four-way listener/item cohorts and counts of held-out events "
        "whose aliases add support from the training catalog.",
        "",
        "## Owner decision",
        "",
        "The row-based candidate has substantially more validation support. The calendar candidate "
        "has substantially more test support outside the burst. Both candidates retain eligible burst "
        "events and exhibit severe cold start. Review the event and listener denominators together "
        "before choosing a cutoff policy. The configured cutoffs remain unset.",
        "",
    ]
    return "\n".join(lines)


def _publish(path: Path, content: str) -> None:
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        stream.write(content)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main() -> None:
    config = load_data_config()
    phase = load_preprocessing_config()
    root = private_directory(phase)
    stage_path = root / "staged-v1" / "manifest.json"
    duplicates_path = root / "duplicates-v1" / "manifest.json"
    index = root / "identity-v1"
    staged, duplicates, identity = map(_read, (stage_path, duplicates_path, index / "manifest.json"))
    if (
        staged["preprocessing_config_sha256"] != sha256(CONFIG_PATH)
        or duplicates["staged_manifest_sha256"] != sha256(stage_path)
        or identity["duplicates_manifest_sha256"] != sha256(duplicates_path)
        or staged["sources"] != verify_sources(config)
    ):
        raise ValueError("The source, config or private manifests do not match")
    counts = duplicates["totals"]
    names = tuple(sorted(identity["files"]))
    batch_size = config["processing"]["batch_size"]
    comparison = phase["comparison"]
    burst_day = date.fromisoformat(comparison["burst_utc_day"])
    burst_start = int(datetime.combine(burst_day, time.min, timezone.utc).timestamp())
    days = comparison["calendar_holdout_days"]

    def read(columns):
        return iter_identity(index, names, columns, batch_size)

    ordered, burst = scan_times_and_burst(read, counts["retained"], burst_start)
    split = config["split"]
    candidates = candidate_windows(ordered, split["train_fraction"], split["validation_fraction"], days)
    results = []
    for candidate in candidates:
        results.append(compare_candidate(candidate, read, ordered, burst_start))
        print(f"{candidate.name}: reconciled {counts['retained']:,} rows", flush=True)
    phase02 = _read(ROOT / "reports" / "phase02_temporal_profile.json")
    raw_burst = sum(dict(file["top_days"]).get(burst_day.isoformat(), 0) for file in phase02["files"])
    if not raw_burst:
        raise ValueError("Burst day missing from the verified Phase 02 temporal evidence")
    report = {
        "status": "provisional_owner_review", "burst_utc_day": burst_day.isoformat(),
        "calendar_holdout_days": days, "source_checksums_match": True,
        "row_reconciliation": counts, "phase02_burst_rows": raw_burst, "burst_profile": burst,
        "identity_manifest_sha256": sha256(index / "manifest.json"),
        "candidates": results,
    }
    _publish(ROOT / "reports" / "phase03_split_comparison.json", json.dumps(report, indent=2, sort_keys=True) + "\n")
    _publish(ROOT / "reports" / "phase03_split_comparison.md", _render(report))
    print("Wrote aggregate Phase 03 comparison; split cutoffs remain provisional.", flush=True)


if __name__ == "__main__":
    main()

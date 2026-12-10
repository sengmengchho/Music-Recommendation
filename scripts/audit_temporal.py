"""Generate the Phase 02 temporal profile (P02.3).

Reads the five authorized Parquet files with bounded batches, audits
``timestamp``/``timestamp_utc``/``timestamp_issue`` and writes aggregate
JSON/Markdown evidence under ``reports/``. It never modifies ``data/raw`` and
never prints raw event values.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.config import PROJECT_ROOT, load_data_config
from src.data.load import audit_settings, resolve_source_files
from src.data.temporal import (
    profile_temporal_dataset,
    write_temporal_json_report,
    write_temporal_markdown_report,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory for the JSON/Markdown profile (default: reports/).",
    )
    args = parser.parse_args()

    def display(path: Path) -> str:
        try:
            return str(path.relative_to(PROJECT_ROOT))
        except ValueError:
            return str(path)

    config = load_data_config()
    settings = audit_settings(config)
    sources = resolve_source_files(config)
    output_dir = (args.output_dir or PROJECT_ROOT / "reports").resolve()

    report = profile_temporal_dataset(sources, settings)
    for profile in report.files:
        print(
            f"{profile.name}: rows={profile.rows:,}, "
            f"first={profile.timestamp_min_utc}, last={profile.timestamp_max_utc}, "
            f"unique={profile.unique_timestamps:,}, "
            f"null={profile.null_timestamp:,}, invalid={profile.invalid_timestamp:,}, "
            f"utc_mismatch={profile.timestamp_utc_mismatch:,}, "
            f"year_mismatch={profile.year_mismatch_rows:,}"
        )
    global_profile = report.global_profile
    print(
        f"Total rows={global_profile.rows:,}, "
        f"valid={global_profile.valid_timestamp_rows:,}, "
        f"unique_timestamps={global_profile.unique_timestamps:,}, "
        f"same_time_groups={global_profile.same_time_groups:,}, "
        f"max_group={global_profile.max_group_size:,}"
    )

    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json_path = output_dir / "phase02_temporal_profile.json"
    markdown_path = output_dir / "phase02_temporal_profile.md"
    write_temporal_json_report(report, json_path, generated_at=generated_at)
    write_temporal_markdown_report(report, markdown_path, generated_at=generated_at)
    print(f"Wrote {display(json_path)}")
    print(f"Wrote {display(markdown_path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

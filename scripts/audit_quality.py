"""Generate the Phase 02 quality and coverage profile (P02.5).

Reads the five authorized Parquet files with bounded batches, audits duplicate
and metadata-conflict flags, duration/played validity, provenance labels and
genre/tag coverage, and writes aggregate JSON/Markdown evidence under
``reports/``. It never modifies ``data/raw`` and never prints raw event values or
usernames.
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
from src.data.quality import (
    profile_quality_dataset,
    write_quality_json_report,
    write_quality_markdown_report,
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

    report = profile_quality_dataset(sources, settings)
    for profile in report.files:
        flags = {item.name: item for item in profile.flags}
        print(
            f"{profile.name}: rows={profile.rows:,}, "
            f"duplicate_flag={flags['possible_duplicate_event'].true_rows:,}, "
            f"album_conflicts={flags['album_conflict'].true_rows:,}, "
            f"duration_null={profile.duration.null_rows:,}, "
            f"duration_over_24h={profile.duration.thresholds['over_24h']:,}, "
            f"played_over_duration={profile.played.over_duration_rows:,}, "
            f"genre_rows={profile.genre.non_empty_rows:,}, "
            f"tag_rows={profile.tags.non_empty_rows:,}, "
            f"metadata_duplicate_groups="
            f"{next(item for item in profile.duplicates if item.key.endswith('title+artist')).groups_with_multiple:,}"
        )
    global_profile = report.global_profile
    print(
        f"Total rows={global_profile.rows:,}, "
        f"checks_passed={sum(global_profile.checks.values())}/"
        f"{len(global_profile.checks)}"
    )

    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json_path = output_dir / "phase02_quality_profile.json"
    markdown_path = output_dir / "phase02_quality_profile.md"
    write_quality_json_report(report, json_path, generated_at=generated_at)
    write_quality_markdown_report(report, markdown_path, generated_at=generated_at)
    print(f"Wrote {display(json_path)}")
    print(f"Wrote {display(markdown_path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

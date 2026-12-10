"""Generate the Phase 02 identity and interaction profile (P02.4).

Reads the five authorized Parquet files with bounded batches, audits user,
recording and artist identity fields, and writes aggregate JSON/Markdown
evidence under ``reports/``. It never modifies ``data/raw`` and never prints
raw event values or usernames.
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
from src.data.identity import (
    profile_identity_dataset,
    write_identity_json_report,
    write_identity_markdown_report,
)
from src.data.load import audit_settings, resolve_source_files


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

    report = profile_identity_dataset(sources, settings)
    for profile in report.files:
        counts = {item.field: item for item in profile.distincts}
        repeats = profile.repeats
        print(
            f"{profile.name}: rows={profile.rows:,}, "
            f"users={counts['user_id'].observed:,}, "
            f"msids={counts['recording_msid'].observed:,}, "
            f"mbids={counts['recording_mbid'].observed:,}, "
            f"titles={counts['title'].observed:,}, "
            f"artists={counts['artist'].observed:,}, "
            f"repeated_events={repeats.repeated_events:,}, "
            f"same_time_groups={repeats.same_timestamp_duplicate_groups:,}"
        )
    global_profile = report.global_profile
    print(
        f"Total rows={global_profile.rows:,}, "
        f"no_recording_id={global_profile.missing.no_recording_id:,}, "
        f"no_artist_id={global_profile.missing.no_artist_id:,}, "
        f"checks_passed={sum(global_profile.checks.values())}/"
        f"{len(global_profile.checks)}"
    )

    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json_path = output_dir / "phase02_identity_profile.json"
    markdown_path = output_dir / "phase02_identity_profile.md"
    write_identity_json_report(report, json_path, generated_at=generated_at)
    write_identity_markdown_report(report, markdown_path, generated_at=generated_at)
    print(f"Wrote {display(json_path)}")
    print(f"Wrote {display(markdown_path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

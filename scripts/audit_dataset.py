"""Generate the Phase 02 source-file and tags profile (P02.2).

Reads the five authorized Parquet files with bounded batches, reconciles rows
and writes aggregate JSON/Markdown evidence under ``reports/``. It never
modifies ``data/raw`` and never prints raw event values.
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
from src.data.audit import profile_file, write_json_report, write_markdown_report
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

    profiles = []
    for source in sources:
        profile = profile_file(source, settings)
        profiles.append(profile)
        print(
            f"{source.name}: rows={profile.rows:,}, "
            f"tags_null={profile.tags.null_rows:,}, "
            f"tags_empty={profile.tags.empty_list_rows:,}, "
            f"tags_non_empty={profile.tags.non_empty_rows:,}, "
            f"distinct_tags={profile.tags.distinct_tags:,}, "
            f"reconciled={profile.reconciliation.matches}"
        )

    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json_path = output_dir / "phase02_file_profile.json"
    markdown_path = output_dir / "phase02_file_profile.md"
    write_json_report(profiles, json_path, generated_at=generated_at)
    write_markdown_report(profiles, markdown_path, generated_at=generated_at)

    total_rows = sum(profile.rows for profile in profiles)
    print(f"Total footer rows: {total_rows:,}")
    print(f"Wrote {display(json_path)}")
    print(f"Wrote {display(markdown_path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

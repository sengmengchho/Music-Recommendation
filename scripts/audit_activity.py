"""Generate the Phase 02 activity, popularity and sparsity profile (P02.6).

Reads the five authorized Parquet files with bounded batches, counts users,
provisional MSID items, unique user-item pairs and count distributions, and
writes aggregate JSON/Markdown/PNG evidence under ``reports/``. It never
modifies ``data/raw`` and never prints raw event values or usernames.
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
from src.data.activity import (
    profile_activity_dataset,
    write_activity_figure,
    write_activity_json_report,
    write_activity_markdown_report,
)
from src.data.load import audit_settings, resolve_source_files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory for the JSON/Markdown/figure profile (default: reports/).",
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

    report = profile_activity_dataset(sources, settings)
    for profile in report.files:
        print(
            f"{profile.name}: rows={profile.rows:,}, users={profile.users:,}, "
            f"items={profile.items:,}, pairs={profile.user_item_pairs:,}, "
            f"sparsity={profile.sparsity:.6f}, "
            f"median_items_per_user={profile.items_per_user.p50:,.0f}"
        )
    global_profile = report.global_profile
    print(
        f"Total rows={global_profile.rows:,}, users={global_profile.users:,}, "
        f"items={global_profile.items:,}, pairs={global_profile.user_item_pairs:,}, "
        f"sparsity={global_profile.sparsity:.6f}, "
        f"repeated_events={global_profile.repeated_events:,}, "
        f"checks_passed={sum(global_profile.checks.values())}/"
        f"{len(global_profile.checks)}"
    )

    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json_path = output_dir / "phase02_activity_profile.json"
    markdown_path = output_dir / "phase02_activity_profile.md"
    figure_path = output_dir / "phase02_activity_profile.png"
    write_activity_json_report(report, json_path, generated_at=generated_at)
    write_activity_markdown_report(report, markdown_path, generated_at=generated_at)
    write_activity_figure(report, figure_path)
    print(f"Wrote {display(json_path)}")
    print(f"Wrote {display(markdown_path)}")
    if figure_path.exists():
        print(f"Wrote {display(figure_path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

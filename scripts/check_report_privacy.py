"""Run the Phase 02 privacy check (P02.7).

Builds the exact raw ``user_name`` set, scans project text outputs for long-name
and host-path disclosures, and writes aggregate evidence. Names are never
printed or written; only counts and relative paths are recorded.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.config import PROJECT_ROOT, load_data_config
from src.data.load import audit_settings, resolve_source_files
from src.data.privacy import profile_user_names, scan_text_files

TEXT_GLOBS = (
    "reports/*.md",
    "reports/*.json",
    "docs/*.md",
    "notebooks/*.ipynb",
    "README.md",
    "Tracking.md",
    "UPDATE.md",
    "Plan.md",
    "AGENTS.md",
)


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory for the JSON evidence (default: reports/).",
    )
    parser.add_argument(
        "--min-name-length",
        type=int,
        default=12,
        help="Only test names of at least this length (default: 12).",
    )
    args = parser.parse_args()

    config = load_data_config()
    settings = audit_settings(config)
    sources = resolve_source_files(config)
    output_dir = (args.output_dir or PROJECT_ROOT / "reports").resolve()

    profile, names = profile_user_names(
        sources, settings, min_checked_length=args.min_name_length
    )
    paths = []
    for pattern in TEXT_GLOBS:
        paths.extend(sorted(PROJECT_ROOT.glob(pattern)))
    scan = scan_text_files(paths, names, root=PROJECT_ROOT)

    passed = scan.name_matches == 0 and scan.host_path_matches == 0
    payload = {
        "report_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_dir": "data/raw",
        "user_names": asdict(profile),
        "text_scan": asdict(scan),
        "checks": {
            "long_name_matches_zero": scan.name_matches == 0,
            "host_path_matches_zero": scan.host_path_matches == 0,
        },
        "limitations": [
            "Only names at or above the configured minimum length are tested by exact substring; short names are excluded because exact matching would produce false positives.",
            "The scan checks project text outputs, not every possible external copy or Git object.",
            "Matched file paths are relative; no user name or matched text is recorded.",
        ],
    }
    print(
        f"names={profile.total_names:,}, long_names_checked={profile.long_names:,}, "
        f"text_files={scan.files_scanned}, name_matches={scan.name_matches}, "
        f"host_path_matches={scan.host_path_matches}, "
        f"checks_passed={sum(payload['checks'].values())}/{len(payload['checks'])}"
    )
    json_path = output_dir / "phase02_privacy_check.json"
    _write_atomic(
        json_path,
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=False) + "\n",
    )
    print(f"Wrote {json_path.relative_to(PROJECT_ROOT) if json_path.is_relative_to(PROJECT_ROOT) else json_path}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

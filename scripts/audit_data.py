"""Generate the consolidated Phase 02 dataset audit (P02.8).

Loads the five verified JSON reports, checks cross-report row reconciliation,
and writes ``reports/dataset_audit.md`` plus aggregate figures under
``reports/figures/``. It never rescans raw files and never writes usernames.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.config import PROJECT_ROOT, load_data_config
from src.data.consolidation import (
    load_reports,
    reconcile,
    render_markdown,
    write_figures,
)


def _display(path: Path) -> str:
    try:
        return str(path.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reports-dir",
        type=Path,
        default=PROJECT_ROOT / "reports",
        help="Directory containing the five phase02_* JSON reports.",
    )
    parser.add_argument(
        "--figures-dir",
        type=Path,
        default=PROJECT_ROOT / "reports" / "figures",
        help="Directory for the aggregate figures.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "reports" / "dataset_audit.md",
        help="Path for the consolidated Markdown report.",
    )
    args = parser.parse_args()

    bundle = load_reports(args.reports_dir)
    reconciliation = reconcile(bundle, expected_rows=load_data_config()["sources"]["expected_rows"])

    print(
        f"files={len(reconciliation.per_file_rows)}, "
        f"total_rows={reconciliation.total_rows:,}, "
        f"checks={sum(reconciliation.report_checks.values())}/"
        f"{len(reconciliation.report_checks)}, "
        f"discrepancies={len(reconciliation.discrepancies)}"
    )
    for item in reconciliation.discrepancies:
        print(f"  DISCREPANCY: {item}")

    if not reconciliation.ok:
        failed_checks = [name for name, passed in reconciliation.report_checks.items() if not passed]
        for name in failed_checks:
            print(f"  FAILED CHECK: {name}")
        return 1

    markdown = render_markdown(bundle, reconciliation)
    _write_atomic(args.output, markdown)
    print(f"Wrote {_display(args.output)}")

    figures = write_figures(bundle, args.figures_dir)
    for path in figures:
        print(f"Wrote {_display(path)}")

    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Publish or verify the Phase 03 bundle, with aggregate validation evidence only."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.compare_preprocessing import _publish
from src.config import load_all_configs
from src.preprocessing.contract import load_preprocessing_config, private_directory
from src.preprocessing.finalize import OUTPUT, publish_splits, read_json
from src.preprocessing.validate import validate_frozen


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate-only", action="store_true", help="Require an existing frozen bundle.")
    options = parser.parse_args()
    configs = load_all_configs()
    phase = load_preprocessing_config()
    root = private_directory(phase)
    if not (root / OUTPUT).exists() and not options.validate_only:
        publish_splits(root, configs)
    comparison = read_json(ROOT / "reports" / "phase03_split_comparison.json")
    stats = validate_frozen(root, configs, phase, comparison)
    _publish(ROOT / "reports" / "phase03_validation.json",
             json.dumps(stats, indent=2, sort_keys=True) + "\n")
    print("Verified source checksums, split hashes, row lineage, train-only aliases and coverage.")
    print("Wrote aggregate Phase 03 validation evidence.")


if __name__ == "__main__":
    main()

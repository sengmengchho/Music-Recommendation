"""Run one authorized Phase 04 stage against the private feature bundle."""

import argparse
from functools import partial
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.features.bundle import inputs
from src.features.catalog import build_catalog
from src.features.content import build_content
from src.features.interactions import build_interactions
from src.features.evaluation import build_evaluation
from src.features.mappings import build_mappings
from src.features.weights import build_weights
from src.features.verify import build_verification


def main():
    stages = {
        "P04.1": build_mappings, "P04.2": build_interactions, "P04.3": build_weights,
        "P04.4": build_catalog, "P04.5": build_content, "P04.6": build_evaluation,
        "P04.7": build_verification,
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=stages)
    task = parser.parse_args().task
    configs, frozen, root, manifest, validation = inputs()
    builder = stages[task]
    if task in ("P04.3", "P04.5"):
        builder = partial(builder, models=configs["models"])
    if task == "P04.6":
        builder = partial(builder, evaluation=configs["evaluation"])
    print(json.dumps(builder(
        frozen, root, manifest, validation, configs["data"]["processing"]["batch_size"],
    ), sort_keys=True))


if __name__ == "__main__":
    main()

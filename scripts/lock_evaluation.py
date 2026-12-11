"""Freeze the Phase 06 evaluation contract without opening test outcome files."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.compare_preprocessing import _publish
from src.evaluation.phase06_lock import LOCK_PATH, build_evaluation_lock
from src.preprocessing.clean import sha256

if __name__ == "__main__":
    lock = build_evaluation_lock()
    payload = json.dumps(lock, indent=2, sort_keys=True) + "\n"
    if LOCK_PATH.exists():
        if LOCK_PATH.read_text(encoding="utf-8") != payload:
            raise ValueError("Existing evaluation lock differs. Retain it and record any approved replacement.")
    else:
        _publish(LOCK_PATH, payload)
    print("Phase 06 lock SHA-256:", sha256(LOCK_PATH))
    print("Test scoring frozen pending separate owner authorization.")

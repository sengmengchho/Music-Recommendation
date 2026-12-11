"""Publish the owner-approved chronological split as a private, versioned bundle."""

from collections import Counter
from contextlib import ExitStack
from pathlib import Path
import json

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from src.config import CONFIG_DIR, load_all_configs, split_cutoff_seconds
from src.preprocessing.clean import sha256
from src.preprocessing.contract import (
    CONFIG_PATH, EVENT_SCHEMA, VERSION, atomic_run, load_preprocessing_config,
    private_directory, write_json,
)
from src.preprocessing.deduplicate import iter_retained
from src.preprocessing.identity import direct_keys, fit_aliases, iter_identity, resolved_keys
from src.preprocessing.split import ALIAS


SPLITS = ("train", "validation", "test")
SPLIT_SCHEMA = EVENT_SCHEMA.append(
    pa.field("direct_recording_key", pa.large_string(), nullable=False)
).append(pa.field("recording_key", pa.large_string(), nullable=False))
ALIAS_SCHEMA = pa.schema([
    pa.field("recording_msid", pa.large_string(), nullable=False),
    pa.field("recording_key", pa.large_string(), nullable=False),
])
OUTPUT = "splits-v1"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def split_masks(times, validation_start: int, test_start: int):
    return (
        times < validation_start,
        (times >= validation_start) & (times < test_start),
        times >= test_start,
    )


def config_hashes() -> dict:
    return {path.name: sha256(path) for path in (
        CONFIG_DIR / "data.yaml", CONFIG_DIR / "evaluation.yaml", CONFIG_PATH,
    )}


def private_manifests(root: Path) -> tuple[dict, dict, dict, dict]:
    stage = root / "staged-v1" / "manifest.json"
    dup = root / "duplicates-v1" / "manifest.json"
    index = root / "identity-v1" / "manifest.json"
    staged, duplicates, identity = map(read_json, (stage, dup, index))
    hashes = {path.parent.name: sha256(path) for path in (stage, dup, index)}
    if (staged["preprocessing_config_sha256"] != sha256(CONFIG_PATH)
            or duplicates["staged_manifest_sha256"] != hashes["staged-v1"]
            or identity["duplicates_manifest_sha256"] != hashes["duplicates-v1"]
            or staged["files"].keys() != duplicates["files"].keys()
            or duplicates["files"].keys() != identity["files"].keys()):
        raise ValueError("Private preprocessing manifest chain is inconsistent")
    return staged, duplicates, identity, hashes


def publish_splits(root: Path, configs: dict) -> dict:
    data, evaluation = configs["data"], configs["evaluation"]
    validation_start, test_start = split_cutoff_seconds(data)
    batch_size = data["processing"]["batch_size"]
    staged, duplicates, identity, inputs = private_manifests(root)
    names = sorted(identity["files"])
    aliases = fit_aliases(
        iter_identity(root / "identity-v1", names, ALIAS, batch_size), validation_start,
    )

    counts = {name: Counter() for name in names}
    files = {}
    with atomic_run(root / OUTPUT) as output:
        with ExitStack() as stack:
            writers = {
                split: stack.enter_context(pq.ParquetWriter(
                    output / f"{split}.parquet", SPLIT_SCHEMA, compression="zstd",
                ))
                for split in SPLITS
            }
            for name in names:
                for batch in iter_retained(
                    root / "staged-v1", root / "duplicates-v1", name, EVENT_SCHEMA.names, batch_size,
                ):
                    direct = direct_keys(batch.column("recording_msid"), batch.column("recording_mbid"))
                    if direct.null_count:
                        raise ValueError("Retained event has no direct recording identity")
                    masks = split_masks(batch.column("timestamp").to_numpy(), validation_start, test_start)
                    with_direct = batch.append_column("direct_recording_key", direct)
                    for split, mask in zip(SPLITS, masks, strict=True):
                        if not np.any(mask):
                            continue
                        partition = with_direct.filter(pa.array(mask))
                        keys = (partition.column("direct_recording_key") if split == "train"
                                else pa.array(resolved_keys(partition, aliases), type=pa.large_string()))
                        writers[split].write_batch(pa.RecordBatch.from_arrays(
                            [*partition.columns, keys], schema=SPLIT_SCHEMA,
                        ))
                        counts[name][split] += partition.num_rows
                if counts[name].total() != duplicates["files"][name]["retained"]:
                    raise ValueError(f"Final split rows do not match retained rows for {name}")
        alias_path = output / "training_recording_aliases.parquet"
        ordered_aliases = sorted(aliases.unambiguous.items())
        pq.write_table(pa.Table.from_pylist(
            [{"recording_msid": msid, "recording_key": key} for msid, key in ordered_aliases],
            schema=ALIAS_SCHEMA,
        ), alias_path, compression="zstd")
        for split in SPLITS:
            name = f"{split}.parquet"
            num_rows = pq.read_metadata(output / name).num_rows
            if num_rows == 0 or num_rows != sum(rows[split] for rows in counts.values()):
                raise ValueError(f"Invalid finalized split size: {split}")
            files[name] = {"rows": num_rows, "sha256": sha256(output / name)}
        files[alias_path.name] = {"rows": len(ordered_aliases), "sha256": sha256(alias_path)}
        manifest = {
            "version": VERSION, "bundle": OUTPUT, "cutoffs_utc": data["split"]["cutoffs"],
            "policy": "two_14_calendar_day_holdouts", "group_equal_timestamps": True,
            "test_scoring": evaluation["split"]["test_scoring"],
            "identity": {"training_keys": "direct", "alias_fit": "training_only",
                         "ambiguous_training_msids": aliases.ambiguous_count},
            "sources": staged["sources"], "config_sha256": config_hashes(),
            "input_manifests_sha256": inputs, "files": files,
            "reconciliation": duplicates["totals"],
            "rows_by_source": {name: {split: rows[split] for split in SPLITS} for name, rows in counts.items()},
        }
        write_json(output / "manifest.json", manifest)
    return manifest


if __name__ == "__main__":
    root = private_directory(load_preprocessing_config())
    result = publish_splits(root, load_all_configs())
    print(json.dumps({"files": result["files"], "cutoffs_utc": result["cutoffs_utc"]}, sort_keys=True))

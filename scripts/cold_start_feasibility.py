"""Aggregate Stage B support on the two approved non-test partitions, without fitting."""

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import resource
import shutil
from time import monotonic

import numpy as np
import pyarrow.parquet as pq

from src.config import CONFIG_DIR, load_yaml, split_cutoff_seconds
from src.features.bundle import event_batches, inputs
from src.features.mappings import load_mappings


TRAIN_COLUMNS = ("user_id", "direct_recording_key", "timestamp")
VALIDATION_COLUMNS = (*TRAIN_COLUMNS, "recording_key")


def donor_folds(users, count, seed):
    ordered = sorted(users, key=lambda user: (sha256(f"{seed}:{user}".encode()).digest(), user))
    return {int(user): position % count for position, user in enumerate(ordered)}


def support(positives, histories):
    novel = {user: items - histories.get(user, set()) for user, items in positives.items()}
    return {
        "repeat_allowed": {"listeners": sum(bool(items) for items in positives.values()),
                           "pairs": sum(map(len, positives.values()))},
        "novel": {"listeners": sum(bool(items) for items in novel.values()),
                  "pairs": sum(map(len, novel.values()))},
    }


def add_prefix(prefixes, listener, items, times, cap):
    # Only the earliest observation of an item can affect a prefix.
    if not len(items):
        return
    order = np.lexsort((times, items))
    items, times = items[order], times[order]
    first = np.r_[True, items[1:] != items[:-1]]
    items, times = items[first], times[first]
    order = np.lexsort((items, times))[:cap]
    merged = prefixes[listener].copy()
    for pos in order:
        item, time = int(items[pos]), int(times[pos])
        merged[item] = min(time, merged.get(item, time))
    prefixes[listener] = dict(sorted(merged.items(), key=lambda row: (row[1], row[0]))[:cap])


def run():
    start = monotonic()
    configs, split, features, manifest, _ = inputs()
    settings = load_yaml(CONFIG_DIR / "cold_start_experiment.yaml")
    count, seed = settings["donor_folds"], settings["fold_seed"]
    if not 2 <= count <= 7:
        raise ValueError("Fold count exceeds the one-byte item coverage representation")
    cutoff, validation_end = split_cutoff_seconds(configs["data"])
    train_hash = manifest["files"]["train.parquet"]["sha256"]
    mapping = load_mappings(features, train_hash)
    frozen_targets = defaultdict(set)
    validation_rows = []
    for batch in event_batches(split, manifest, "validation", VALIDATION_COLUMNS, 50000):
        users = batch.column("user_id").to_numpy()
        frozen = mapping.item_indices(batch.column("recording_key").to_pylist())
        direct = mapping.item_indices(batch.column("direct_recording_key").to_pylist())
        times = batch.column("timestamp").to_numpy()
        if np.any(times < cutoff) or np.any(times >= validation_end):
            raise ValueError("Validation row falls outside approved cutoffs")
        for user, item, observed in zip(users.tolist(), frozen.tolist(), direct.tolist(), strict=True):
            validation_rows.append((user, item, observed))
            targets = frozen_targets[user]
            if item >= 0:
                targets.add(item)
    warm = sorted(set(mapping.users.tolist()) & frozen_targets.keys())
    cold = sorted(frozen_targets.keys() - set(warm))
    folds = donor_folds(warm, count, seed)
    listener_fold = np.array([folds.get(int(user), count) for user in mapping.users], dtype=np.uint8)
    availability = np.zeros(len(mapping.items), dtype=np.uint8)
    prefixes, full_histories = defaultdict(dict), defaultdict(set)
    train_rows = 0
    for batch in event_batches(split, manifest, "train", TRAIN_COLUMNS, 50000):
        users = mapping.user_indices(batch.column("user_id").to_numpy())
        items = mapping.item_indices(batch.column("direct_recording_key").to_pylist())
        times = batch.column("timestamp").to_numpy()
        if np.any(users < 0) or np.any(items < 0) or np.any(times >= cutoff):
            raise ValueError("Training provenance or membership drift")
        train_rows += len(users)
        np.bitwise_or.at(availability, items, np.left_shift(np.uint8(1), listener_fold[users]))
        order = np.argsort(users, kind="stable")
        groups = np.split(order, np.flatnonzero(np.diff(users[order])) + 1)
        for group in groups:
            listener = int(mapping.users[users[group[0]]])
            if listener in folds:
                selected = items[group]
                full_histories[listener].update(frozen_targets[listener].intersection(selected))
                add_prefix(prefixes, listener, selected, times[group], max(settings["prefix_sizes"]))
    if not availability.all():
        raise ValueError("Training catalog lacks expected direct observations")
    donor_catalogs = [availability != (1 << fold) for fold in range(count)]
    donor_positive = {user: set() for user in warm}
    frozen_positive = {user: set() for user in warm}
    for user, frozen, direct in validation_rows:
        if user not in folds:
            continue
        mask = donor_catalogs[folds[user]]
        if direct >= 0 and mask[direct]:
            donor_positive[user].add(direct)
        if frozen >= 0 and mask[frozen]:
            frozen_positive[user].add(frozen)

    proxy = {}
    for length in settings["prefix_sizes"]:
        contexts = {}
        for user in warm:
            mask = donor_catalogs[folds[user]]
            # The prefix is pinned from the first distinct chronological keys.
            # Missing donor keys are not backfilled with later listening events.
            prefix = list(prefixes[user])[:length]
            if len(prefix) == length and all(mask[item] for item in prefix):
                contexts[user] = set(prefix)
        proxy[length] = {
            "usable_prefix_listeners": len(contexts),
            "direct_key_support": support({u: donor_positive[u] for u in contexts}, contexts),
            "full_training_alias_sensitivity": support({u: frozen_positive[u] for u in contexts}, contexts),
            "per_fold": [
                {"fold": fold, "usable_prefix_listeners": sum(folds[u] == fold for u in contexts),
                 "direct_key_support": support({u: donor_positive[u] for u in contexts if folds[u] == fold},
                                               contexts)}
                for fold in range(count)
            ],
        }
    with pq.ParquetFile(split / "validation.parquet") as source:
        fields = source.schema_arrow.names
    if not {"source_file", "source_row", "recording_msid", "recording_mbid"}.issubset(fields):
        raise ValueError("Row lineage or raw identity observations unavailable")
    if any("onboard" in field.casefold() or "seed" in field.casefold() for field in fields):
        raise ValueError("An onboarding-like field needs manual provenance review")
    return {
        "status": "feasibility_counts_only",
        "input_sha256": {name: manifest["files"][name]["sha256"]
                         for name in ("train.parquet", "validation.parquet")},
        "train_rows": train_rows,
        "validation_rows": len(validation_rows),
        "validation_listeners": len(frozen_targets),
        "onboarding_seed_fields": 0,
        "warm_listeners": len(warm),
        "cold_listeners": len(cold),
        "cold_support": support({u: frozen_targets[u] for u in cold}, {}),
        "warm_frozen_support": support({u: frozen_targets[u] for u in warm}, full_histories),
        "frozen_catalog": len(mapping.items),
        "direct_validation_rows_differing_from_frozen_index": sum(f != d for _, f, d in validation_rows),
        "folds": [
            {"fold": fold, "excluded_listeners": sum(folds[u] == fold for u in warm),
             "donor_listeners": len(mapping.users) - sum(folds[u] == fold for u in warm),
             "donor_catalog": int(mask.sum())}
            for fold, mask in enumerate(donor_catalogs)
        ],
        "proxy": proxy,
        "input_bytes": {name: (split / name).stat().st_size
                        for name in ("train.parquet", "validation.parquet")},
        "private_filesystem_free_bytes": shutil.disk_usage(split).free,
        "wsl_memory_available_kib": int(next(line.split()[1] for line in
                                               Path("/proc/meminfo").read_text().splitlines()
                                               if line.startswith("MemAvailable:"))),
        "elapsed_seconds": round(monotonic() - start, 2),
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

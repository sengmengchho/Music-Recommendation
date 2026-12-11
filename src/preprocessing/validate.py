"""Validate frozen artifacts from disk and calculate evaluation support (P03.6)."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from src.config import split_cutoff_seconds
from src.preprocessing.clean import MAX_EPOCH_SECONDS, UUID_PATTERN, sha256, verify_sources
from src.preprocessing.contract import EXCLUSION_SCHEMA, ExclusionReason
from src.preprocessing.finalize import (
    ALIAS_SCHEMA, OUTPUT, SPLITS, SPLIT_SCHEMA, config_hashes, private_manifests, read_json,
)
from src.preprocessing.identity import direct_keys, fit_aliases, resolved_keys
from src.preprocessing.split import ALIAS, DAY, utc_iso


CORE = (
    "source_file", "source_row", "user_id", "timestamp", "timestamp_utc",
    "recording_msid", "recording_mbid", "direct_recording_key", "recording_key",
)


@dataclass
class Coverage:
    listeners: set = field(default_factory=set)
    items: set = field(default_factory=set)
    cohorts: Counter = field(default_factory=Counter)
    pairs: dict = field(default_factory=lambda: {"repeat": set(), "novel": set()})
    events: Counter = field(default_factory=Counter)

    def add(self, user, key, history, catalog):
        prior = history.get(user)
        warm_user, warm_item = prior is not None, key in catalog
        self.listeners.add(user)
        self.items.add(key)
        user_label = "warm" if warm_user else "cold"
        item_label = "warm" if warm_item else "cold"
        self.cohorts[f"{user_label}_listener_{item_label}_item"] += 1
        if warm_user and warm_item:
            pair_type = "repeat" if key in prior else "novel"
            self.events[pair_type] += 1
            self.pairs[pair_type].add((user, key))

    def combine(self, other):
        return Coverage(
            self.listeners | other.listeners, self.items | other.items, self.cohorts + other.cohorts,
            {name: pairs | other.pairs[name] for name, pairs in self.pairs.items()},
            self.events + other.events,
        )

    def summary(self, history, catalog):
        warm_listeners = sum(user in history for user in self.listeners)
        warm_items = sum(key in catalog for key in self.items)
        result = {
            "rows": self.cohorts.total(),
            "warm_listeners": warm_listeners, "cold_listeners": len(self.listeners) - warm_listeners,
            "warm_items": warm_items, "cold_items": len(self.items) - warm_items,
            "interaction_cohorts": {
                f"{user}_listener_{item}_item": self.cohorts[f"{user}_listener_{item}_item"]
                for user in ("warm", "cold") for item in ("warm", "cold")
            },
            "train_catalog_positive_rows": (
                self.cohorts["warm_listener_warm_item"] + self.cohorts["cold_listener_warm_item"]
            ),
        }
        relevant = {"repeat_allowed": self.pairs["repeat"] | self.pairs["novel"], **self.pairs}
        event_totals = {"repeat_allowed": self.events.total(), **self.events}
        for label, pairs in relevant.items():
            result[label] = {
                "events": event_totals.get(label, 0), "unique_listener_item_pairs": len(pairs),
                "listeners": len({user for user, _ in pairs}),
            }
        return result


def mark_lineage(seen, rows, mark):
    if len(rows) and (
        rows.min() < 0 or rows.max() >= len(seen) or len(np.unique(rows)) != len(rows)
        or np.any(seen[rows])
    ):
        raise ValueError("Duplicate, excluded, or out-of-range source row")
    seen[rows] = mark


def _exclusion_lineage(root, files, seen):
    for name, counts in files.items():
        actual = Counter()
        for directory in ("staged-v1", "duplicates-v1"):
            table = pq.read_table(root / directory / "excluded" / name)
            if not table.schema.equals(EXCLUSION_SCHEMA) or table["source_file"].null_count:
                raise ValueError("Exclusion ledger schema is invalid")
            if any(source != name for source in pc.unique(table["source_file"]).to_pylist()):
                raise ValueError("Exclusion ledger names the wrong source")
            mark_lineage(seen[name], table["source_row"].to_numpy(), 2)
            actual.update(table["reason"].to_pylist())
        if any(reason not in ExclusionReason for reason in actual):
            raise ValueError("Exclusion reason is invalid")
        if dict(actual) != counts["exclusions_by_reason"]:
            raise ValueError("Exclusion counts disagree with the reconciled ledger")


def _valid_id(values):
    return pc.all(pc.fill_null(pc.match_substring_regex(values, UUID_PATTERN), True)).as_py()


def validate_keys(batch, aliases):
    if not _valid_id(batch.column("recording_msid")) or not _valid_id(batch.column("recording_mbid")):
        raise ValueError("Invalid retained recording identifier")
    direct = direct_keys(batch.column("recording_msid"), batch.column("recording_mbid"))
    if direct.null_count or not direct.equals(batch.column("direct_recording_key")):
        raise ValueError("Direct identities disagree with row-local evidence")
    expected = pa.array(resolved_keys(batch, aliases), type=pa.large_string())
    if not expected.equals(batch.column("recording_key")):
        raise ValueError("Effective identities disagree with the frozen training-only policy")


def _check_comparison(actual, provisional):
    """Check independent artifact-derived counts against the approved comparison."""
    for scope, original in (
        ("all", provisional["evaluation_support"]),
        ("outside_burst", provisional["evaluation_support_outside_burst"]),
    ):
        current = actual[scope]
        if (
            current["train_catalog_positive_rows"] != original["train_catalog_positive_rows"]
            or current["repeat_allowed"]["events"] != original["warm_listener_catalog_positive_rows"]
            or current["repeat_allowed"]["listeners"] != original["warm_listeners_with_catalog_positive"]
            or current["novel"]["events"] != original["warm_listener_novel_catalog_positive_rows"]
            or current["novel"]["listeners"] != original["warm_listeners_with_novel_catalog_positive"]
        ):
            raise ValueError("Published identity or novelty counts disagree with the approved comparison")
    for key in ("rows", "warm_listeners", "cold_listeners", "warm_items", "cold_items", "interaction_cohorts"):
        if actual["all"][key] != provisional[key]:
            raise ValueError(f"Published cohort differs from the approved comparison: {key}")


def validate_frozen(root: Path, configs: dict, phase: dict, comparison: dict) -> dict:
    data, evaluation = configs["data"], configs["evaluation"]
    validation_start, test_start = split_cutoff_seconds(data)
    ranking = evaluation["ranking"]
    if (evaluation["split"]["test_scoring"] != "frozen"
            or not all(ranking[name] for name in (
                "repeat_allowed", "novel_item_discovery", "exclude_history_for_discovery",
            ))):
        raise ValueError("Frozen scoring and both evaluation protocols are required")
    reference = next(item for item in comparison["candidates"] if item["candidate"] == "calendar_window")
    if [int(datetime.fromisoformat(value).timestamp()) for value in (
        reference["cutoffs_provisional"]["validation_start_utc"], reference["cutoffs_provisional"]["test_start_utc"],
    )] != [validation_start, test_start]:
        raise ValueError("Configured cutoffs differ from the approved comparison")
    staged, duplicates, _, inputs = private_manifests(root)
    final = root / OUTPUT
    manifest = read_json(final / "manifest.json")
    if (manifest["cutoffs_utc"] != data["split"]["cutoffs"] or manifest["config_sha256"] != config_hashes()
            or manifest["input_manifests_sha256"] != inputs or manifest["sources"] != staged["sources"]
            or manifest["reconciliation"] != duplicates["totals"] or manifest["test_scoring"] != "frozen"
            or verify_sources(data) != staged["sources"]):
        raise ValueError("Source, config or manifest integrity check failed")

    batch_size = data["processing"]["batch_size"]
    for name, metadata in manifest["files"].items():
        if (sha256(final / name) != metadata["sha256"]
                or pq.read_metadata(final / name).num_rows != metadata["rows"]):
            raise ValueError(f"Finalized file does not match its manifest: {name}")
    for split in SPLITS:
        actual = pq.read_schema(final / f"{split}.parquet")
        if not actual.equals(SPLIT_SCHEMA) or actual.metadata != SPLIT_SCHEMA.metadata:
            raise ValueError("Final split schema mismatch")

    with pq.ParquetFile(final / "train.parquet") as train_source:
        aliases = fit_aliases(train_source.iter_batches(batch_size=batch_size, columns=ALIAS), validation_start)
    alias_file = pq.read_table(final / "training_recording_aliases.parquet")
    keys = alias_file["recording_msid"].to_pylist()
    actual_aliases = dict(zip(keys, alias_file["recording_key"].to_pylist(), strict=True))
    if (not alias_file.schema.equals(ALIAS_SCHEMA) or len(actual_aliases) != len(keys)
            or actual_aliases != aliases.unambiguous
            or aliases.ambiguous_count != manifest["identity"]["ambiguous_training_msids"]
            or len(actual_aliases) != reference["fit_aliases"]):
        raise ValueError("The alias artifact must equal a fit on the saved training split")

    seen = {name: np.zeros(meta["rows"], dtype=np.uint8) for name, meta in staged["sources"].items()}
    _exclusion_lineage(root, duplicates["files"], seen)
    history = defaultdict(set)
    catalog = set()
    stats = {}
    row_counts = {name: {} for name in seen}
    burst_day = date.fromisoformat(phase["comparison"]["burst_utc_day"])
    burst_start = (burst_day - date(1970, 1, 1)).days * DAY
    ranges = ((1, validation_start), (validation_start, test_start), (test_start, MAX_EPOCH_SECONDS + 1))
    for split, (start, end) in zip(SPLITS, ranges, strict=True):
        rows = Counter()
        on_burst, off_burst = Coverage(), Coverage()
        min_time, max_time = end, start
        with pq.ParquetFile(final / f"{split}.parquet") as parquet:
            for batch in parquet.iter_batches(batch_size=batch_size, columns=CORE):
                if any(batch.column(field).null_count for field in (
                    "source_file", "source_row", "user_id", "timestamp", "timestamp_utc",
                )):
                    raise ValueError("Required event field is null")
                times = batch.column("timestamp").to_numpy()
                users = batch.column("user_id").to_numpy()
                utc_ms = pc.cast(batch.column("timestamp_utc"), pa.int64()).to_numpy()
                if (times.min() < start or times.max() >= end or users.min() <= 0
                        or not np.array_equal(utc_ms, times * 1000)):
                    raise ValueError("Invalid retained key, time or UTC partition membership")
                validate_keys(batch, aliases)
                min_time = min(min_time, int(times.min()))
                max_time = max(max_time, int(times.max()))
                source = batch.column("source_file")
                for name in pc.unique(source).to_pylist():
                    indexes = pc.filter(batch.column("source_row"), pc.equal(source, name)).to_numpy()
                    mark_lineage(seen[name], indexes, 1)
                    rows[name] += len(indexes)
                resolved = batch.column("recording_key").to_pylist()
                if split == "train":
                    for user, key in zip(users, resolved, strict=True):
                        history[user].add(key)
                    catalog.update(resolved)
                else:
                    for user, key, ts in zip(users, resolved, times, strict=True):
                        (on_burst if burst_start <= ts < burst_start + DAY else off_burst).add(
                            user, key, history, catalog,
                        )
        n = rows.total()
        if n != manifest["files"][f"{split}.parquet"]["rows"] or n != reference[split]["rows"]:
            raise ValueError("Final split size disagrees with manifest or approved comparison")
        for name in seen:
            row_counts[name][split] = rows[name]
        summary = {"rows": n, "first_utc": utc_iso(min_time), "last_utc": utc_iso(max_time)}
        if split == "train":
            summary.update(listeners=len(history), items=len(catalog), pairs=sum(map(len, history.values())))
            if any(summary[name] != reference[split][name] for name in ("listeners", "items", "pairs")):
                raise ValueError("Training coverage disagrees with the approved comparison")
        else:
            summary.update(
                all=on_burst.combine(off_burst).summary(history, catalog),
                burst=on_burst.summary(history, catalog),
                outside_burst=off_burst.summary(history, catalog),
            )
            _check_comparison(summary, reference[split])
        stats[split] = summary
    if (row_counts != manifest["rows_by_source"] or any(np.any(state == 0) for state in seen.values())
            or stats["test"]["burst"]["rows"] != comparison["burst_profile"]["burst"]["rows"]):
        raise ValueError("Source lineage or eligible burst event reconciliation failed")
    return {
        "status": "verified", "cutoff_manifest_sha256": sha256(final / "manifest.json"),
        "cutoffs_utc": manifest["cutoffs_utc"], "files": manifest["files"],
        "sources": manifest["sources"], "config_sha256": manifest["config_sha256"],
        "test_scoring": "frozen", "history_reference": "training_only",
        "reconciliation": duplicates["totals"], "rows_by_source": row_counts,
        "identity": {"training_aliases": len(actual_aliases),
                     "ambiguous_training_msids": aliases.ambiguous_count},
        "burst_utc_day": burst_day.isoformat(), "splits": stats,
    }

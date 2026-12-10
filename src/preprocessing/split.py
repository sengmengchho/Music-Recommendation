"""Build and measure provisional chronological splits without writing split datasets."""

from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from math import ceil

import numpy as np
import pyarrow as pa

from src.preprocessing.identity import fit_aliases, resolved_keys


DAY = 86_400
BATCHES = Callable[[tuple[str, ...]], Iterable[pa.RecordBatch]]
DIRECT = ("timestamp", "user_id", "direct_recording_key")
ALIAS = ("timestamp", "recording_msid", "recording_mbid")
HOLDOUT = (*DIRECT, "recording_msid", "recording_mbid")


@dataclass(frozen=True)
class SplitCandidate:
    name: str
    validation_start: int
    test_start: int

    def counts(self, ordered: np.ndarray) -> list[int]:
        train = int(np.searchsorted(ordered, self.validation_start))
        through_validation = int(np.searchsorted(ordered, self.test_start))
        return [train, through_validation - train, len(ordered) - through_validation]


def _near_group_boundary(ordered: np.ndarray, target: int) -> int:
    at_target = ordered[target]
    edges = (
        int(np.searchsorted(ordered, at_target, side="left")),
        int(np.searchsorted(ordered, at_target, side="right")),
    )
    eligible = [index for index in edges if 0 < index < len(ordered)]
    if not eligible:
        raise ValueError("Chronological splitting requires multiple timestamp groups")
    index = min(eligible, key=lambda item: (abs(item - target), item))
    return int(ordered[index])


def candidate_windows(ordered: np.ndarray, train_fraction: float, validation_fraction: float,
                      holdout_days: int) -> tuple[SplitCandidate, ...]:
    if len(ordered) < 3 or holdout_days < 1:
        raise ValueError("Insufficient observations or invalid holdout duration")
    train_target = min(len(ordered) - 1, int(len(ordered) * train_fraction))
    validation_target = min(len(ordered) - 1, int(len(ordered) * (train_fraction + validation_fraction)))
    row = SplitCandidate(
        "row_based", _near_group_boundary(ordered, train_target), _near_group_boundary(ordered, validation_target),
    )
    last_day_end = (int(ordered[-1]) // DAY + 1) * DAY
    calendar = SplitCandidate(
        "calendar_window", last_day_end - 2 * holdout_days * DAY, last_day_end - holdout_days * DAY,
    )
    for candidate in (row, calendar):
        if min(candidate.counts(ordered)) < 1:
            raise ValueError(f"Provisional candidate {candidate.name} has an empty split")
    return row, calendar


def utc_iso(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat()


@dataclass
class BurstCohort:
    users: Counter = field(default_factory=Counter)
    keys: set[str] = field(default_factory=set)
    clients: Counter = field(default_factory=Counter)
    services: Counter = field(default_factory=Counter)
    mbids: int = 0

    def add(self, batch: pa.RecordBatch) -> None:
        self.users.update(batch.column("user_id").to_pylist())
        self.keys.update(batch.column("direct_recording_key").to_pylist())
        self.clients.update(batch.column("client_group").to_pylist())
        self.services.update(batch.column("service_group").to_pylist())
        self.mbids += batch.num_rows - batch.column("recording_mbid").null_count

    def summary(self) -> dict:
        return {
            "rows": self.users.total(),
            "listeners": len(self.users),
            "direct_items": len(self.keys),
            "observed_mbid_rows": self.mbids,
            "events_from_top_1pct_listeners": sum(
                count for _, count in self.users.most_common(ceil(len(self.users) / 100))
            ),
            "client_group_rows": dict(self.clients),
            "service_group_rows": dict(self.services),
        }


def scan_times_and_burst(read: BATCHES, expected_rows: int, burst_start: int) -> tuple[np.ndarray, dict]:
    ordered = np.empty(expected_rows, dtype=np.int64)
    offset = 0
    cohort_year = datetime.fromtimestamp(burst_start, timezone.utc).year
    year_start = int(datetime(cohort_year, 1, 1, tzinfo=timezone.utc).timestamp())
    year_end = int(datetime(cohort_year + 1, 1, 1, tzinfo=timezone.utc).timestamp())
    burst = BurstCohort()
    other = BurstCohort()
    for batch in read((*DIRECT, "recording_mbid", "client_group", "service_group")):
        times = batch.column("timestamp").to_numpy()
        stop = offset + len(times)
        ordered[offset:stop] = times
        offset = stop
        in_year = (times >= year_start) & (times < year_end)
        on_day = (times >= burst_start) & (times < burst_start + DAY)
        for cohort, mask in ((burst, on_day), (other, in_year & ~on_day)):
            if mask.any():
                cohort.add(batch.filter(pa.array(mask)))
    if offset != expected_rows:
        raise ValueError("Identity index did not reconcile to retained rows")
    ordered.sort()
    left, right = np.searchsorted(ordered, [burst_start, burst_start + DAY])
    burst_times = ordered[left:right]
    hours = np.bincount((burst_times - burst_start) // 3600, minlength=24)
    _, group_sizes = np.unique(burst_times, return_counts=True)
    evidence = {
        "burst": burst.summary(),
        "rest_of_utc_year": other.summary(),
        "rows_by_utc_hour": hours.tolist(),
        "largest_equal_second_group": int(group_sizes.max(initial=0)),
    }
    return ordered, evidence


@dataclass
class EvaluationSupport:
    catalog_rows: int = 0
    warm_positive_rows: int = 0
    novel_positive_rows: int = 0
    warm_listeners: set[int] = field(default_factory=set)
    novel_listeners: set[int] = field(default_factory=set)

    def add(self, user: int, has_history: bool, catalog_item: bool, novel: bool) -> None:
        self.catalog_rows += catalog_item
        if catalog_item and has_history:
            self.warm_positive_rows += 1
            self.warm_listeners.add(user)
            if novel:
                self.novel_positive_rows += 1
                self.novel_listeners.add(user)

    def summary(self) -> dict:
        return {
            "train_catalog_positive_rows": self.catalog_rows,
            "warm_listener_catalog_positive_rows": self.warm_positive_rows,
            "warm_listeners_with_catalog_positive": len(self.warm_listeners),
            "warm_listener_novel_catalog_positive_rows": self.novel_positive_rows,
            "warm_listeners_with_novel_catalog_positive": len(self.novel_listeners),
        }


@dataclass
class HoldoutCoverage:
    listeners: set[int] = field(default_factory=set)
    items: set[str] = field(default_factory=set)
    interaction_cohorts: Counter = field(default_factory=Counter)
    support: EvaluationSupport = field(default_factory=EvaluationSupport)
    outside_burst: EvaluationSupport = field(default_factory=EvaluationSupport)
    burst_rows: int = 0
    aliased_rows: int = 0
    alias_added_catalog_rows: int = 0

    def add(self, users, keys, direct, times, train, catalog, burst_start: int) -> None:
        for user, key, observed, time in zip(users, keys, direct, times, strict=True):
            prior = train.get(user)
            warm_user, warm_item = prior is not None, key in catalog
            novel = warm_user and key not in prior
            self.listeners.add(user)
            self.items.add(key)
            self.interaction_cohorts[(warm_user, warm_item)] += 1
            self.support.add(user, warm_user, warm_item, novel)
            if burst_start <= time < burst_start + DAY:
                self.burst_rows += 1
            else:
                self.outside_burst.add(user, warm_user, warm_item, novel)
            if key != observed:
                self.aliased_rows += 1
                self.alias_added_catalog_rows += warm_item and observed not in catalog

    def summary(self, train: dict, catalog: set) -> dict:
        warm_users = sum(user in train for user in self.listeners)
        warm_items = sum(item in catalog for item in self.items)
        rows = self.interaction_cohorts.total()
        return {
            "rows": rows, "burst_rows": self.burst_rows, "rows_outside_burst": rows - self.burst_rows,
            "listeners": len(self.listeners), "warm_listeners": warm_users,
            "cold_listeners": len(self.listeners) - warm_users,
            "items": len(self.items), "warm_items": warm_items, "cold_items": len(self.items) - warm_items,
            "interaction_cohorts": {
                f"{'warm' if user else 'cold'}_listener_{'warm' if item else 'cold'}_item":
                    self.interaction_cohorts[(user, item)]
                for user in (True, False) for item in (True, False)
            },
            "aliased_rows": self.aliased_rows, "alias_added_catalog_rows": self.alias_added_catalog_rows,
            "evaluation_support": self.support.summary(),
            "evaluation_support_outside_burst": self.outside_burst.summary(),
        }


def compare_candidate(candidate: SplitCandidate, read: BATCHES, ordered: np.ndarray, burst_start: int) -> dict:
    train = defaultdict(set)
    catalog = set()
    train_rows = 0
    for batch in read(DIRECT):
        mask = batch.column("timestamp").to_numpy() < candidate.validation_start
        if not mask.any():
            continue
        training = batch.filter(pa.array(mask))
        users = training.column("user_id").to_pylist()
        keys = training.column("direct_recording_key").to_pylist()
        for user, key in zip(users, keys, strict=True):
            train[user].add(key)
        catalog.update(keys)
        train_rows += len(users)
    aliases = fit_aliases(read(ALIAS), candidate.validation_start)
    validation = HoldoutCoverage()
    test = HoldoutCoverage()
    for batch in read(HOLDOUT):
        times = batch.column("timestamp").to_numpy()
        heldout = times >= candidate.validation_start
        for mask, coverage in ((heldout & (times < candidate.test_start), validation),
                               (times >= candidate.test_start, test)):
            if not mask.any():
                continue
            selected = batch.filter(pa.array(mask))
            coverage.add(
                selected.column("user_id").to_pylist(), resolved_keys(selected, aliases),
                selected.column("direct_recording_key").to_pylist(), times[mask],
                train, catalog, burst_start,
            )
    validation_stats = validation.summary(train, catalog)
    test_stats = test.summary(train, catalog)
    expected = candidate.counts(ordered)
    if (train_rows, validation_stats["rows"], test_stats["rows"]) != tuple(expected):
        raise ValueError(f"Coverage rows disagree with the chronological partition: {candidate.name}")
    return {
        "candidate": candidate.name,
        "cutoffs_provisional": {
            "validation_start_utc": utc_iso(candidate.validation_start),
            "test_start_utc": utc_iso(candidate.test_start),
        },
        "train": {"rows": train_rows, "listeners": len(train), "items": len(catalog),
                  "pairs": sum(len(items) for items in train.values())},
        "validation": validation_stats,
        "test": test_stats,
        "fit_aliases": len(aliases.unambiguous),
        "ambiguous_training_msids": aliases.ambiguous_count,
    }

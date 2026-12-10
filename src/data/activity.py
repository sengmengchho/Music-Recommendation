"""Phase 02 activity, popularity, long-tail and sparsity audit (P02.6).

The audit is read-only. It counts users, provisional recording items and unique
user-item pairs with exact 64-bit hash unions, describes user/item popularity and
catalog-breadth distributions, estimates dense versus sparse feasibility and
writes aggregate JSON/Markdown/figure evidence under ``reports/``.

No usernames, raw listener histories or host paths are written. Item labels in
the top-popularity table are public metadata used for interpretation only.
"""

from __future__ import annotations

import json
import math
import os
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc

from src.data.load import AuditSettings, SourceFile, iter_audit_batches, read_metadata

__all__ = [
    "ActivityReport",
    "DistributionProfile",
    "FileActivityProfile",
    "GlobalActivityProfile",
    "TopItem",
    "profile_activity_dataset",
    "scan_activity_file",
    "write_activity_figure",
    "write_activity_json_report",
    "write_activity_markdown_report",
]

ACTIVITY_FIELDS = ("user_id", "recording_msid", "title", "artist")
TOP_ITEM_LIMIT = 20
LORENZ_POINTS = 11
SUBSAMPLE_POINTS = 5_000


@dataclass(frozen=True)
class DistributionProfile:
    """Summary of a non-negative count distribution."""

    field: str
    unit: str
    population: int
    total: int
    min_value: int
    p50: float
    p90: float
    p99: float
    max_value: int
    mean: float
    gini: float
    top_1pct_event_share: float
    top_5pct_event_share: float
    top_10pct_event_share: float
    singletons: int
    doubletons: int
    le_10_entities: int
    le_10_events: int


@dataclass(frozen=True)
class TopItem:
    """One high-popularity item with public metadata labels."""

    rank: int
    title: str | None
    artist: str | None
    recording_msid: str | None
    events: int


@dataclass(frozen=True)
class UserOverlap:
    """Exact shared-user count between two nominal-year files."""

    file_a: str
    file_b: str
    users_a: int
    users_b: int
    shared_users: int


@dataclass(frozen=True)
class FileActivityProfile:
    """Activity profile for one source file."""

    name: str
    nominal_year: int
    rows: int
    rows_without_key: int
    users: int
    items: int
    user_item_pairs: int
    sparsity: float
    average_events_per_user: float
    average_items_per_user: float
    top_user_event_share: float
    events_per_user: DistributionProfile
    items_per_user: DistributionProfile
    item_popularity: DistributionProfile
    item_rank_points: tuple[tuple[int, int], ...]


@dataclass(frozen=True)
class GlobalActivityProfile:
    """Aggregate activity, popularity and feasibility profile."""

    rows: int
    rows_without_key: int
    users: int
    items: int
    user_item_pairs: int
    repeated_events: int
    sparsity: float
    average_events_per_user: float
    average_items_per_user: float
    top_user_event_share: float
    dense_float32_bytes: int
    csr_float32_bytes: int
    csr_float64_bytes: int
    events_per_user: DistributionProfile
    item_popularity: DistributionProfile
    item_rank_points: tuple[tuple[int, int], ...]
    lorenz_points: tuple[tuple[float, float], ...]
    top_items: tuple[TopItem, ...]
    user_overlap: tuple[UserOverlap, ...]
    checks: dict[str, bool]


@dataclass(frozen=True)
class ActivityReport:
    """Per-file and aggregate P02.6 evidence."""

    files: tuple[FileActivityProfile, ...]
    global_profile: GlobalActivityProfile


@dataclass
class ActivityState:
    """Working state retained for global aggregation."""

    users: Counter[int] = field(default_factory=Counter)
    item_hashes: np.ndarray = field(default_factory=lambda: np.array([], dtype=np.uint64))
    pair_hashes: np.ndarray = field(default_factory=lambda: np.array([], dtype=np.uint64))
    pair_users: np.ndarray = field(default_factory=lambda: np.array([], dtype=np.int64))
    rows_without_key: int = 0


def _nominal_year(name: str) -> int:
    for token in name.replace(".", "_").split("_"):
        if token.isdigit() and len(token) == 4:
            return int(token)
    raise ValueError(f"cannot determine nominal year from {name!r}")


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _hash_series(values: pd.Series) -> np.ndarray:
    if len(values) == 0:
        return np.array([], dtype=np.uint64)
    return pd.util.hash_pandas_object(
        pd.Series(values).reset_index(drop=True), index=False
    ).to_numpy(dtype=np.uint64)


def _valid_item_mask(msid: pd.Series) -> np.ndarray:
    return (msid.notna() & (msid != "")).to_numpy()


def _distribution(field: str, unit: str, counts: np.ndarray) -> DistributionProfile:
    counts = np.asarray(counts, dtype=np.int64)
    population = int(counts.size)
    if population == 0:
        return DistributionProfile(
            field=field,
            unit=unit,
            population=0,
            total=0,
            min_value=0,
            p50=0.0,
            p90=0.0,
            p99=0.0,
            max_value=0,
            mean=0.0,
            gini=0.0,
            top_1pct_event_share=0.0,
            top_5pct_event_share=0.0,
            top_10pct_event_share=0.0,
            singletons=0,
            doubletons=0,
            le_10_entities=0,
            le_10_events=0,
        )
    total = int(counts.sum())
    ordered = np.sort(counts)
    p50, p90, p99 = np.quantile(counts, [0.5, 0.9, 0.99])
    ranks = np.arange(1, population + 1, dtype=np.float64)
    gini = (
        2.0 * float(np.sum(ranks * ordered)) / (population * total)
        - (population + 1.0) / population
        if total
        else 0.0
    )
    descending = ordered[::-1]
    shares: dict[float, float] = {}
    for fraction in (0.01, 0.05, 0.10):
        k = max(1, math.ceil(population * fraction))
        shares[fraction] = float(descending[:k].sum() / total) if total else 0.0
    return DistributionProfile(
        field=field,
        unit=unit,
        population=population,
        total=total,
        min_value=int(ordered[0]),
        p50=float(p50),
        p90=float(p90),
        p99=float(p99),
        max_value=int(ordered[-1]),
        mean=total / population,
        gini=max(0.0, min(1.0, gini)),
        top_1pct_event_share=shares[0.01],
        top_5pct_event_share=shares[0.05],
        top_10pct_event_share=shares[0.10],
        singletons=int((counts == 1).sum()),
        doubletons=int((counts == 2).sum()),
        le_10_entities=int((counts <= 10).sum()),
        le_10_events=int(counts[counts <= 10].sum()),
    )


def _items_per_user_counts(
    pair_users: np.ndarray, pair_hashes: np.ndarray
) -> np.ndarray:
    if pair_users.size == 0:
        return np.array([], dtype=np.int64)
    order = np.argsort(pair_users, kind="stable")
    users = pair_users[order]
    hashes = pair_hashes[order]
    boundaries = np.flatnonzero(np.diff(users)) + 1
    starts = np.concatenate(([0], boundaries))
    ends = np.concatenate((boundaries, [users.size]))
    return np.array(
        [np.unique(hashes[start:end]).size for start, end in zip(starts, ends)],
        dtype=np.int64,
    )


def scan_activity_file(
    source: SourceFile, settings: AuditSettings
) -> tuple[FileActivityProfile, ActivityState]:
    """Scan one file for users, items, unique pairs and count distributions."""
    metadata = read_metadata(source)
    users: Counter[int] = Counter()
    item_chunks: list[np.ndarray] = []
    pair_chunks: list[np.ndarray] = []
    pair_user_chunks: list[np.ndarray] = []
    rows_without_key = 0

    for batch in iter_audit_batches(source, settings, columns=ACTIVITY_FIELDS):
        user_values = batch.column("user_id").to_numpy(zero_copy_only=False)
        msid = batch.column("recording_msid").to_pandas()
        valid = _valid_item_mask(msid)
        valid_count = int(valid.sum())
        rows_without_key += batch.num_rows - valid_count
        if valid_count == 0:
            continue
        user_ids = np.asarray(user_values)[valid].astype(np.int64, copy=False)
        item_hashes = _hash_series(msid)[valid]
        users.update(int(value) for value in user_ids)
        item_chunks.append(item_hashes)
        pair_frame = pd.DataFrame(
            {"user_id": user_ids, "item": item_hashes}
        )
        pair_hashes = pd.util.hash_pandas_object(
            pair_frame, index=False
        ).to_numpy(dtype=np.uint64)
        pair_chunks.append(pair_hashes)
        pair_user_chunks.append(user_ids)

    item_hashes = (
        np.concatenate(item_chunks) if item_chunks else np.array([], dtype=np.uint64)
    )
    pair_hashes = (
        np.concatenate(pair_chunks) if pair_chunks else np.array([], dtype=np.uint64)
    )
    pair_users = (
        np.concatenate(pair_user_chunks)
        if pair_user_chunks
        else np.array([], dtype=np.int64)
    )

    item_counts = (
        np.unique(item_hashes, return_counts=True)[1]
        if item_hashes.size
        else np.array([], dtype=np.int64)
    )
    pair_count = int(np.unique(pair_hashes).size) if pair_hashes.size else 0
    user_count = len(users)
    item_count = int(item_counts.size)
    event_count = int(item_counts.sum())
    sparsity = (
        1.0 - pair_count / (user_count * item_count)
        if user_count and item_count
        else 1.0
    )
    events_per_user = _distribution(
        "events_per_user", "events", np.fromiter(users.values(), dtype=np.int64)
    )
    items_per_user = _distribution(
        "items_per_user", "items", _items_per_user_counts(pair_users, pair_hashes)
    )
    popularity = _distribution("item_popularity", "events", item_counts)

    profile = FileActivityProfile(
        name=source.name,
        nominal_year=_nominal_year(source.name),
        rows=metadata.rows,
        rows_without_key=rows_without_key,
        users=user_count,
        items=item_count,
        user_item_pairs=pair_count,
        sparsity=sparsity,
        average_events_per_user=event_count / user_count if user_count else 0.0,
        average_items_per_user=pair_count / user_count if user_count else 0.0,
        top_user_event_share=(
            events_per_user.max_value / events_per_user.total
            if events_per_user.total
            else 0.0
        ),
        events_per_user=events_per_user,
        items_per_user=items_per_user,
        item_popularity=popularity,
        item_rank_points=_rank_points(item_counts),
    )
    state = ActivityState(
        users=users,
        item_hashes=item_hashes,
        pair_hashes=pair_hashes,
        pair_users=pair_users,
        rows_without_key=rows_without_key,
    )
    return profile, state


def _label_top_items(
    sources: Sequence[SourceFile],
    settings: AuditSettings,
    top_hashes: np.ndarray,
    counts_by_hash: Mapping[int, int],
) -> tuple[TopItem, ...]:
    """Look up public metadata labels for the top item hashes."""
    wanted = {int(value) for value in top_hashes}
    if not wanted:
        return ()
    labels: dict[int, tuple[str | None, str | None, str | None]] = {}
    for source in sources:
        for batch in iter_audit_batches(
            source, settings, columns=("recording_msid", "title", "artist")
        ):
            msid = batch.column("recording_msid").to_pandas()
            valid = _valid_item_mask(msid)
            if not valid.any():
                continue
            hashes = _hash_series(msid)
            mask = np.isin(hashes, top_hashes)
            positions = np.nonzero(mask & valid)[0]
            if positions.size == 0:
                continue
            titles = batch.column("title").to_pylist()
            artists = batch.column("artist").to_pylist()
            msids = batch.column("recording_msid").to_pylist()
            for position in positions:
                key = int(hashes[position])
                if key in wanted and key not in labels:
                    labels[key] = (
                        titles[position],
                        artists[position],
                        msids[position],
                    )
    result = []
    for rank, value in enumerate(top_hashes, start=1):
        key = int(value)
        title, artist, msid = labels.get(key, (None, None, None))
        result.append(
            TopItem(
                rank=rank,
                title=title,
                artist=artist,
                recording_msid=msid,
                events=counts_by_hash.get(key, 0),
            )
        )
    return tuple(result)


def _rank_points(
    counts: np.ndarray, points: int = 30
) -> tuple[tuple[int, int], ...]:
    """Return bounded log-spaced (rank, event count) points, descending."""
    counts = np.asarray(counts, dtype=np.int64)
    if counts.size == 0:
        return ()
    ordered = np.sort(counts)[::-1]
    if ordered.size <= points:
        positions = np.arange(ordered.size)
    else:
        raw = np.geomspace(1, ordered.size, points)
        positions = np.unique(np.round(raw).astype(np.int64) - 1)
    return tuple(
        (int(position) + 1, int(ordered[position])) for position in positions
    )


def _lorenz_points(counts: np.ndarray, points: int = LORENZ_POINTS) -> tuple[tuple[float, float], ...]:
    counts = np.asarray(counts, dtype=np.int64)
    if counts.size == 0 or counts.sum() == 0:
        return tuple((index / (points - 1), index / (points - 1)) for index in range(points))
    ordered = np.sort(counts)
    cumulative = np.cumsum(ordered)
    total = cumulative[-1]
    result = []
    for index in range(points):
        fraction = index / (points - 1)
        position = min(counts.size - 1, int(round(fraction * (counts.size - 1))))
        result.append(
            (
                float((position + 1) / counts.size),
                float(cumulative[position] / total),
            )
        )
    return tuple(result)


def _user_overlap(
    files: Sequence[FileActivityProfile], states: Sequence[ActivityState]
) -> tuple[UserOverlap, ...]:
    result = []
    for index, left in enumerate(files):
        left_users = set(states[index].users)
        for offset, right in enumerate(files[index + 1 :], start=index + 1):
            right_users = set(states[offset].users)
            result.append(
                UserOverlap(
                    file_a=left.name,
                    file_b=right.name,
                    users_a=len(left_users),
                    users_b=len(right_users),
                    shared_users=len(left_users & right_users),
                )
            )
    return tuple(result)


def _checks(
    files: Sequence[FileActivityProfile],
    global_profile: GlobalActivityProfile,
) -> dict[str, bool]:
    total_rows = sum(item.rows for item in files)
    total_without_key = sum(item.rows_without_key for item in files)
    return {
        "rows_reconcile": global_profile.rows == total_rows,
        "key_rows_reconcile": global_profile.rows_without_key == total_without_key,
        "user_events_reconcile": sum(
            item.events_per_user.total for item in files
        )
        == total_rows - total_without_key,
        "item_events_reconcile": sum(
            item.item_popularity.total for item in files
        )
        == total_rows - total_without_key,
        "pair_bounds_valid": all(
            item.user_item_pairs <= item.rows and item.user_item_pairs >= item.items
            for item in files
        )
        and global_profile.user_item_pairs <= global_profile.rows,
        "items_per_user_reconcile": all(
            item.items_per_user.total == item.user_item_pairs for item in files
        ),
        "sparsity_range_valid": all(
            0.0 <= item.sparsity <= 1.0 for item in files
        )
        and 0.0 <= global_profile.sparsity <= 1.0,
        "distribution_monotonic": all(
            item.min_value <= item.p50 <= item.p90 <= item.p99 <= item.max_value
            and 0.0 <= item.top_1pct_event_share <= 1.0
            and item.top_1pct_event_share <= item.top_5pct_event_share
            and item.top_5pct_event_share <= item.top_10pct_event_share
            for item in (
                [profile.events_per_user for profile in files]
                + [profile.items_per_user for profile in files]
                + [profile.item_popularity for profile in files]
                + [
                    global_profile.events_per_user,
                    global_profile.item_popularity,
                ]
            )
        ),
        "lorenz_monotonic": all(
            left[0] <= right[0] and left[1] <= right[1]
            for left, right in zip(
                global_profile.lorenz_points, global_profile.lorenz_points[1:]
            )
        ),
        "top_items_ordered": all(
            left.events >= right.events
            for left, right in zip(
                global_profile.top_items, global_profile.top_items[1:]
            )
        ),
        "item_rank_points_valid": (
            all(
                left[0] < right[0] and left[1] >= right[1]
                for left, right in zip(
                    global_profile.item_rank_points,
                    global_profile.item_rank_points[1:],
                )
            )
            and all(
                all(
                    rank <= profile.item_popularity.population
                    for rank, _count in profile.item_rank_points
                )
                for profile in files
            )
            and all(
                rank <= global_profile.item_popularity.population
                for rank, _count in global_profile.item_rank_points
            )
        ),
        "top_user_share_valid": all(
            0.0 <= item.top_user_event_share <= item.events_per_user.top_1pct_event_share
            for item in files
        )
        and 0.0
        <= global_profile.top_user_event_share
        <= global_profile.events_per_user.top_1pct_event_share,
        "user_overlap_valid": all(
            item.shared_users <= min(item.users_a, item.users_b)
            and item.shared_users >= 0
            for item in global_profile.user_overlap
        ),
    }


def profile_activity_dataset(
    sources: Sequence[SourceFile],
    settings: AuditSettings,
    *,
    top_item_limit: int = TOP_ITEM_LIMIT,
) -> ActivityReport:
    """Profile all files and return per-file and aggregate activity evidence."""
    if not sources:
        raise ValueError("sources must not be empty")
    files: list[FileActivityProfile] = []
    states: list[ActivityState] = []
    for source in sources:
        profile, state = scan_activity_file(source, settings)
        files.append(profile)
        states.append(state)

    users: Counter[int] = Counter()
    item_chunks: list[np.ndarray] = []
    pair_chunks: list[np.ndarray] = []
    for state in states:
        users.update(state.users)
        if state.item_hashes.size:
            item_chunks.append(state.item_hashes)
        if state.pair_hashes.size:
            pair_chunks.append(state.pair_hashes)

    item_hashes = (
        np.concatenate(item_chunks) if item_chunks else np.array([], dtype=np.uint64)
    )
    pair_hashes = (
        np.concatenate(pair_chunks) if pair_chunks else np.array([], dtype=np.uint64)
    )
    if item_hashes.size:
        item_keys, item_counts = np.unique(item_hashes, return_counts=True)
    else:
        item_keys = np.array([], dtype=np.uint64)
        item_counts = np.array([], dtype=np.int64)
    pair_count = int(np.unique(pair_hashes).size) if pair_hashes.size else 0
    user_count = len(users)
    item_count = int(item_keys.size)
    rows = sum(item.rows for item in files)
    rows_without_key = sum(item.rows_without_key for item in files)
    event_count = int(item_counts.sum())
    sparsity = (
        1.0 - pair_count / (user_count * item_count)
        if user_count and item_count
        else 1.0
    )
    dense_cells = user_count * item_count
    dense_float32 = dense_cells * 4
    csr_float32 = pair_count * 8 + (user_count + 1) * 4
    csr_float64 = pair_count * 12 + (user_count + 1) * 4

    order = np.argsort(item_counts)[-top_item_limit:][::-1]
    top_keys = item_keys[order]
    top_counts = item_counts[order]
    counts_by_hash = {int(key): int(count) for key, count in zip(top_keys, top_counts)}
    top_items = _label_top_items(sources, settings, top_keys, counts_by_hash)

    events_per_user = _distribution(
        "events_per_user", "events", np.fromiter(users.values(), dtype=np.int64)
    )
    global_profile = GlobalActivityProfile(
        rows=rows,
        rows_without_key=rows_without_key,
        users=user_count,
        items=item_count,
        user_item_pairs=pair_count,
        repeated_events=rows - rows_without_key - pair_count,
        sparsity=sparsity,
        average_events_per_user=event_count / user_count if user_count else 0.0,
        average_items_per_user=pair_count / user_count if user_count else 0.0,
        top_user_event_share=(
            events_per_user.max_value / events_per_user.total
            if events_per_user.total
            else 0.0
        ),
        dense_float32_bytes=dense_float32,
        csr_float32_bytes=csr_float32,
        csr_float64_bytes=csr_float64,
        events_per_user=events_per_user,
        item_popularity=_distribution("item_popularity", "events", item_counts),
        item_rank_points=_rank_points(item_counts),
        lorenz_points=_lorenz_points(item_counts),
        top_items=top_items,
        user_overlap=_user_overlap(files, states),
        checks={},
    )
    checks = _checks(files, global_profile)
    global_profile = replace(global_profile, checks=checks)
    return ActivityReport(files=tuple(files), global_profile=global_profile)


def _write_atomic(path: Path, payload: bytes | str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.tmp")
    if isinstance(payload, bytes):
        temporary.write_bytes(payload)
    else:
        temporary.write_text(payload, encoding="utf-8")
    os.replace(temporary, path)


def write_activity_json_report(
    report: ActivityReport,
    path: Path,
    *,
    generated_at: str | None = None,
) -> None:
    """Write the aggregate activity JSON profile atomically."""
    payload = {
        "report_version": "1.0",
        "generated_at_utc": generated_at or _utc_now(),
        "source_dir": "data/raw",
        "files": [asdict(item) for item in report.files],
        "global": asdict(report.global_profile),
        "limitations": [
            "This is a raw Phase 02 audit; no cleaning, duplicate removal or split was applied.",
            "Item identity uses recording_msid provisionally; MBID/MSID resolution is deferred to Phase 03.",
            "Users, items and unique user-item pairs use exact 64-bit hash unions; collision risk is negligible but not zero.",
            "The item universe is the number of distinct MSIDs observed in the files, not a complete catalog.",
            "Sparsity uses observed users and items only; cold users or items absent from the source are not counted.",
            "Global items-per-user is reported as an average; the distribution is computed per file.",
            "Exact user overlap between files compares user IDs observed in each nominal-year file; a shared ID is not proof of the same person.",
            "Top item labels are public metadata aligned to a hash; a collision could mislabel an item.",
            "No usernames, raw listener histories or host paths are included.",
        ],
    }
    _write_atomic(
        path,
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=False) + "\n",
    )


def _percent(value: float) -> str:
    return f"{value * 100:.2f}%"


def _sparsity_text(value: float) -> str:
    return f"{value * 100:.4f}%"


def _bytes_text(value: int) -> str:
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            return f"{value:,.2f} {unit}" if unit != "B" else f"{value:,} B"
        value /= 1024
    return f"{value:,.2f} TiB"


def _findings(report: ActivityReport) -> tuple[str, ...]:
    profile = report.global_profile
    per_year_top_user = ", ".join(
        f"{item.nominal_year} {_percent(item.top_user_event_share)}"
        for item in report.files
    )
    overlap_with_latest = [
        item
        for item in profile.user_overlap
        if item.file_b == report.files[-1].name
    ]
    overlap_text = ", ".join(
        f"{item.shared_users:,} of {item.users_a:,} {item.file_a[:4]} users"
        for item in overlap_with_latest
    )
    findings = [
        f"Observed population: {profile.users:,} users, {profile.items:,} distinct MSID items and {profile.user_item_pairs:,} unique user-item pairs across {profile.rows:,} rows ({profile.rows_without_key:,} rows without a usable user/item key).",
        f"Global sparsity is {_sparsity_text(profile.sparsity)}; repeated events (rows beyond the first for a user-item pair) are {profile.repeated_events:,}.",
        f"Users have a median of {profile.events_per_user.p50:,.0f} events and a maximum of {profile.events_per_user.max_value:,}; the top 1% of users account for {_percent(profile.events_per_user.top_1pct_event_share)} of events (Gini {profile.events_per_user.gini:.3f}).",
        f"The single most active user contributes {_percent(profile.top_user_event_share)} of all events; by year the top-user share is {per_year_top_user}.",
        f"Items have a median of {profile.item_popularity.p50:,.0f} events; {profile.item_popularity.singletons:,} items are heard once and the top 1% of items account for {_percent(profile.item_popularity.top_1pct_event_share)} of events (Gini {profile.item_popularity.gini:.3f}).",
        f"A dense user-item float32 matrix would need {_bytes_text(profile.dense_float32_bytes)}; a CSR float32 representation is about {_bytes_text(profile.csr_float32_bytes)} and a CSR float64 representation about {_bytes_text(profile.csr_float64_bytes)}.",
        f"The average user has {profile.average_items_per_user:,.2f} distinct items and {profile.average_events_per_user:,.2f} events.",
    ]
    if len(report.files) > 1:
        earlier = report.files[:-1]
        latest = report.files[-1]
        earliest_users = min(item.users for item in earlier)
        latest_users = max(item.users for item in earlier)
        findings.append(
            f"Earlier files have {earliest_users:,}–{latest_users:,} users versus "
            f"{latest.users:,} in {latest.nominal_year}; exact overlap with "
            f"{latest.nominal_year} is {overlap_text or 'none'}."
        )
    for item in report.files:
        findings.append(
            f"{item.nominal_year}: {item.rows:,} rows; {item.users:,} users; "
            f"{item.items:,} items; {item.user_item_pairs:,} pairs; sparsity "
            f"{_sparsity_text(item.sparsity)}; median items/user {item.items_per_user.p50:,.0f}; "
            f"top-user share {_percent(item.top_user_event_share)}; "
            f"top-1% item share {_percent(item.item_popularity.top_1pct_event_share)}."
        )
    return tuple(findings)


def write_activity_markdown_report(
    report: ActivityReport,
    path: Path,
    *,
    generated_at: str | None = None,
) -> None:
    """Write a human-readable aggregate activity profile atomically."""
    generated = generated_at or _utc_now()
    profile = report.global_profile
    lines = [
        "# Phase 02 activity, popularity and sparsity profile (P02.6)",
        "",
        f"Generated: {generated}",
        "",
        f"Source: five extracted Parquet files in `data/raw`; **{profile.rows:,} rows**. Read-only aggregate audit.",
        "",
        "## Key findings",
        "",
    ]
    lines.extend(f"- {item}" for item in _findings(report))
    lines.extend(
        [
            "",
            "## 1. Per-file activity and sparsity",
            "",
            "| File | Rows | Users | Items | Unique pairs | Sparsity | Avg events/user | Median events/user | Avg items/user | Median items/user | Top-user share | Top-1% user share |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for item in report.files:
        lines.append(
            f"| `{item.name}` | {item.rows:,} | {item.users:,} | {item.items:,} | "
            f"{item.user_item_pairs:,} | {_sparsity_text(item.sparsity)} | "
            f"{item.average_events_per_user:,.2f} | {item.events_per_user.p50:,.0f} | "
            f"{item.average_items_per_user:,.2f} | {item.items_per_user.p50:,.0f} | "
            f"{_percent(item.top_user_event_share)} | "
            f"{_percent(item.events_per_user.top_1pct_event_share)} |"
        )
    lines.extend(
        [
            f"| **Global** | {profile.rows:,} | {profile.users:,} | {profile.items:,} | "
            f"{profile.user_item_pairs:,} | {_sparsity_text(profile.sparsity)} | "
            f"{profile.average_events_per_user:,.2f} | {profile.events_per_user.p50:,.0f} | "
            f"{profile.average_items_per_user:,.2f} | — | "
            f"{_percent(profile.top_user_event_share)} | "
            f"{_percent(profile.events_per_user.top_1pct_event_share)} |",
            "",
            "## 2. Exact user overlap between years",
            "",
            "| File A | File B | Users A | Users B | Shared users | Share of A | Share of B |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for item in profile.user_overlap:
        lines.append(
            f"| `{item.file_a}` | `{item.file_b}` | {item.users_a:,} | "
            f"{item.users_b:,} | {item.shared_users:,} | "
            f"{_percent(item.shared_users / item.users_a) if item.users_a else '—'} | "
            f"{_percent(item.shared_users / item.users_b) if item.users_b else '—'} |"
        )
    lines.extend(
        [
            "",
            "Overlap is the intersection of exact user IDs observed in each nominal-year file. ",
            "It does not prove the same person across files because user IDs may be reused or "
            "the files may be different samples.",
            "",
            "## 3. Distribution and long-tail summary",
            "",
            "| Distribution | Population | Total | Min | p50 | p90 | p99 | Max | Gini | Top 1% share | Top 10% share | Singletons |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for item in (
        profile.events_per_user,
        profile.item_popularity,
    ):
        lines.append(
            f"| `{item.field}` | {item.population:,} | {item.total:,} | "
            f"{item.min_value:,} | {item.p50:,.0f} | {item.p90:,.0f} | "
            f"{item.p99:,.0f} | {item.max_value:,} | {item.gini:.3f} | "
            f"{_percent(item.top_1pct_event_share)} | "
            f"{_percent(item.top_10pct_event_share)} | {item.singletons:,} |"
        )
    lines.extend(
        [
            "",
            "`events_per_user` counts events per user; `item_popularity` counts events per item. "
            "The top-share columns are the share of all events contributed by the largest 1% and 10% of entities.",
            "",
            "## 4. Top items by events",
            "",
            "| Rank | Title | Artist | Recording MSID | Events |",
            "|---:|---|---|---|---:|",
        ]
    )
    for item in profile.top_items:
        lines.append(
            f"| {item.rank} | {item.title or '—'} | {item.artist or '—'} | "
            f"`{item.recording_msid or '—'}` | {item.events:,} |"
        )
    lines.extend(
        [
            "",
            "Top labels are public metadata and are for interpretation only; the ranking itself uses hash counts.",
            "",
            "## 5. Lorenz points (items, ascending)",
            "",
            "| Item share | Event share |",
            "|---:|---:|",
        ]
    )
    for item_share, event_share in profile.lorenz_points:
        lines.append(f"| {_percent(item_share)} | {_percent(event_share)} |")
    lines.extend(
        [
            "",
            "## 6. Resource feasibility",
            "",
            "| Representation | Estimated bytes |",
            "|---|---:|",
            f"| Dense user-item float32 | {_bytes_text(profile.dense_float32_bytes)} |",
            f"| CSR float32 (int32 indices) | {_bytes_text(profile.csr_float32_bytes)} |",
            f"| CSR float64 (int32 indices) | {_bytes_text(profile.csr_float64_bytes)} |",
            "",
            "Estimates cover the users/items observed in the source and exclude Python object overhead. "
            "A dense matrix is not feasible at this scale.",
            "",
            "## 7. Checks",
            "",
            "| Check | Result |",
            "|---|---|",
        ]
    )
    for name, passed in profile.checks.items():
        lines.append(f"| `{name}` | {'PASS' if passed else 'FAIL'} |")
    lines.extend(
        [
            "",
            "## 8. Reproduce",
            "",
            "```bash",
            ".venv/bin/python scripts/audit_activity.py",
            "```",
            "",
            "## 9. Limitations",
            "",
            "- This is a raw audit; no cleaning, duplicate removal or split was applied.",
            "- Item identity uses `recording_msid` provisionally; Phase 03 owns canonical identities.",
            "- Users, items and pairs use exact 64-bit hash unions; collision risk is negligible but not zero.",
            "- The item universe is observed only; a complete catalog is not available.",
            "- Sparsity excludes users/items absent from the source.",
            "- Global items-per-user is an average; the distribution is per file.",
            "- Exact user overlap compares user IDs observed in each nominal-year file; a shared ID is not proof of the same person.",
            "- No usernames, raw listener histories or host paths are included.",
        ]
    )
    _write_atomic(path, "\n".join(lines) + "\n")


def write_activity_figure(
    report: ActivityReport,
    path: Path,
) -> None:
    """Write a two-panel rank-frequency and Lorenz figure atomically."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:  # pragma: no cover - environment guard
        return

    profile = report.global_profile
    figure, (left, right) = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True)
    for item in report.files:
        if not item.item_rank_points:
            continue
        ranks = [point[0] for point in item.item_rank_points]
        counts = [point[1] for point in item.item_rank_points]
        left.plot(
            ranks,
            counts,
            marker=".",
            markersize=3,
            linewidth=1.0,
            label=f"{item.nominal_year}",
        )
    left.set_xscale("log")
    left.set_yscale("log")
    left.set_xlabel("Item rank (log scale)")
    left.set_ylabel("Events per item (log scale)")
    left.set_title("Item rank-frequency by year")
    left.legend(fontsize=8)
    left.grid(True, which="both", alpha=0.25)

    x = [point[0] for point in profile.lorenz_points]
    y = [point[1] for point in profile.lorenz_points]
    right.plot([0, 1], [0, 1], linestyle="--", color="grey", label="Uniform")
    right.plot(x, y, marker="o", label="Observed")
    right.set_xlabel("Cumulative item share")
    right.set_ylabel("Cumulative event share")
    right.set_title("Item popularity Lorenz curve")
    right.legend(fontsize=8)
    right.grid(True, alpha=0.25)

    figure.suptitle(
        f"Phase 02 activity profile: {profile.users:,} users, {profile.items:,} items",
        fontsize=10,
    )
    temporary = path.with_name(f"{path.name}.tmp")
    figure.savefig(temporary, format="png", dpi=150)
    plt.close(figure)
    os.replace(temporary, path)

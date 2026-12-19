"""W3 preflight primitives. No live entry point, model imports or ranking operations."""
import hashlib
import json
import os
import stat
from pathlib import Path
from fractions import Fraction

import numpy as np

from experiments.discovery_e01.verify import check_records, check_archive, require
from experiments.diversity_v1.rule import Slot, required_swaps

ROUTES = {"V-R": ("repeat_allowed", "h03", .002), "V-N": ("novel", "item_knn", .001)}
GIB = 1 << 30


def protected_bytes(directory: Path, expected: str) -> bytes:
    """Read only evidence.json from a trusted absolute directory via pinned descriptors."""
    require(directory.is_absolute() and ".." not in directory.parts, "Unsafe directory")
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open("/", flags | os.O_DIRECTORY)
    try:
        for component in directory.parts[1:]:
            child = os.open(component, flags | os.O_DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = child
        parent = os.fstat(fd)
        require(parent.st_uid == os.getuid() and stat.S_IMODE(parent.st_mode) == 0o700,
                "Unprotected directory")
        name = "evidence.json"
        initial = os.stat(name, dir_fd=fd, follow_symlinks=False)
        require(stat.S_ISREG(initial.st_mode) and initial.st_uid == os.getuid()
                and stat.S_IMODE(initial.st_mode) == 0o600 and initial.st_nlink == 1
                and 0 < initial.st_size <= 8 * 1024**2, "Unprotected or oversized input")
        with os.fdopen(os.open(name, flags, dir_fd=fd), "rb") as stream:
            require(os.path.samestat(initial, os.fstat(stream.fileno())), "Changed input")
            data = stream.read(initial.st_size + 1)
            for info in (os.fstat(stream.fileno()), os.stat(name, dir_fd=fd, follow_symlinks=False)):
                require(os.path.samestat(initial, info) and info.st_ctime_ns == initial.st_ctime_ns
                        and info.st_size == initial.st_size == len(data), "Changed input")
        require(os.path.samestat(parent, directory.lstat()) and directory.resolve() == directory
                and hashlib.sha256(data).hexdigest() == expected, "Fingerprint or location mismatch")
        return data
    finally:
        os.close(fd)


def authenticate(data, expected, execution, anchors):
    """Use the same verified buffer after native lockdown. No D02 inference replay."""
    require(hashlib.sha256(data).hexdigest() == expected, "Unexpected bytes")
    payload = json.loads(data)
    require(payload["complete"] is True and payload["anchor"] == execution, "Wrong evidence")
    check_records(payload)
    check_archive(payload, anchors)
    return payload["listeners"]


def paired_inputs(rows, route):
    mode, arm, _ = ROUTES[route]
    eligible = [r for r in rows[mode] if r["band"] != "cold" and r["eligible"]]
    require(len(eligible) >= 100 and sum(r["denominator"] for r in eligible) >= 100,
            "Insufficient support")
    return [(r["band"], r["scores"]["frozen"]["ndcg"], r["scores"][arm]["ndcg"])
            for r in eligible]


def bootstrap_fixture(pairs, route):
    """Deterministic estimator specification for synthetic paired scalar fixtures."""
    _, _, cap = ROUTES[route]
    require(len(pairs) >= 100 and all(b in ("short", "long") and 0 <= x <= 1 and 0 <= y <= 1
                                     for b, x, y in pairs), "Invalid fixture")
    rng = np.random.Generator(np.random.PCG64(42))
    base = np.asarray([x for _, x, _ in pairs], dtype=np.float64)
    alt = np.asarray([y for _, _, y in pairs], dtype=np.float64)
    delta = alt - base
    draws = np.zeros(10000)
    for band in ("long", "short"):
        group = delta[[b == band for b, _, _ in pairs]]
        if group.size:
            for block in np.split(draws, 10):
                block += group[rng.integers(len(group), size=(1000, len(group)))].sum(axis=1)
    draws /= len(pairs)
    low, bound, high = np.quantile(draws, [.025, .05, .975], method="linear")
    floor = -min(.05 * float(base.mean()), cap)
    sides = [np.quantile(x, .05, method="linear") >= floor for x in np.split(draws, 2)]
    unstable = bool(low == high or sides[0] != sides[1])
    verdict = "inconclusive" if unstable else ("pass" if bound >= floor else "fail")
    return dict(reference=float(base.mean()), original=float(alt.mean()), difference=float(delta.mean()),
                ci=[float(low), float(high)], lower=float(bound), floor=floor, status=verdict,
                nonzero=int(np.count_nonzero(delta)))


def opportunity(slots: tuple[Slot, ...], native: int, route: str, novel_excluded: frozenset[int]):
    """Classify one pre-masked artificial list without constructing any changed order."""
    require(route in ROUTES and len(slots) == 20 and type(native) is int and 0 <= native <= 20,
            "Invalid list")
    require(len({s.index for s in slots}) == 20 and all(
        type(s.index) is int and s.index >= 0 and s.eligible is True and type(s.tail) is bool
        and (s.credit is None or type(s.credit) is str)
        and (route != "V-N" or s.index not in novel_excluded) for s in slots), "Mask or item error")
    out = slots[9]
    if native < 11:
        return "boundary", False
    if out.tail or not out.normalized:
        return "outgoing", False
    prefix = {s.normalized for s in slots[:9]}
    for i in range(10, min(native, 12)):
        s = slots[i]
        if s.tail and s.normalized and s.normalized not in prefix:
            return str(i+1), s.normalized == out.normalized
    return "no_candidate", False


def potential(n, count):
    needed = required_swaps(n)
    require(type(count) is int and 0 <= count <= n, "Invalid count")
    return Fraction(count, 10*n), max(0, needed-count)


def enforce(*, available, elapsed_ms, tree, scratch, wsl, host, swap_delta):
    values = (available, elapsed_ms, tree, scratch, wsl, host, swap_delta)
    require(all(type(x) is int and x >= 0 for x in values) and tree > 0, "Telemetry missing")
    require(elapsed_ms < 900000 and tree <= min(2*GIB, available//2) and scratch <= GIB
            and min(wsl, host) >= 8*GIB and swap_delta == 0, "Hard stop")

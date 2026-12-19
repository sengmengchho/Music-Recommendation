"""P06A.6 synthetic specification. No model, listener, dataset or serving interface."""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Slot:
    index: int
    credit: str | None
    tail: bool
    eligible: bool = True

    @property
    def normalized(self):
        return " ".join((self.credit or "").casefold().split())


def bottom_four_fifths(plays: tuple[int, ...]) -> frozenset[int]:
    """Tiny artificial catalogs indexed from zero. Raw counts, ascending index ties."""
    if not plays or any(type(n) is not int or n < 0 for n in plays):
        raise ValueError("Invalid artificial play counts")
    order = sorted(range(len(plays)), key=lambda i: (plays[i], i))
    return frozenset(order[:4 * len(plays) // 5])


def swap(slots: tuple[Slot, ...], native: int) -> tuple[Slot, ...]:
    """Apply once to an already masked, ordered, complete synthetic list."""
    if type(native) is not int or not 0 <= native <= 20 or len(slots) != 20:
        raise ValueError("Need a complete list and a valid native prefix")
    for s in slots:
        if (type(s.index) is not int or s.index < 0 or s.eligible is not True
                or type(s.tail) is not bool or (s.credit is not None and type(s.credit) is not str)):
            raise ValueError("Invalid or ineligible recording")
    if len({s.index for s in slots}) != 20:
        raise ValueError("Duplicate recording")
    outgoing = slots[9]
    if native < 11 or outgoing.tail or not outgoing.normalized:
        return slots
    seen = {s.normalized for s in slots[:9]}
    for i in range(10, min(native, 12)):
        item = slots[i]
        if item.tail and item.normalized and item.normalized not in seen:
            return slots[:9] + (item,) + slots[10:i] + (outgoing,) + slots[i+1:]
    return slots


def exposure(slots: tuple[Slot, ...], k: int) -> Fraction:
    if k not in (5, 10, 20) or len(slots) != 20:
        raise ValueError("Unsupported cutoff or incomplete list")
    return Fraction(sum(s.tail for s in slots[:k]), k)


def required_swaps(n: int) -> int:
    """One complete list per warm listener, including unsupported relevance."""
    if type(n) is not int or n <= 0:
        raise ValueError("Missing exposure support")
    return (n + 4) // 5


def opportunity_floor(counts: dict[str, tuple[int, int]]) -> dict[str, bool]:
    """Synthetic arithmetic only. No inference, authorization or quality decision."""
    if set(counts) != {"V-R", "V-N"}:
        raise ValueError("Both protocols required")
    result = {}
    for route, (n, opportunities) in counts.items():
        floor = required_swaps(n)
        if type(opportunities) is not int or not 0 <= opportunities <= n:
            raise ValueError("Invalid count")
        result[route] = opportunities >= floor
    return result

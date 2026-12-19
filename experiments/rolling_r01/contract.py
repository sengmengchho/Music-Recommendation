"""R01 toy contracts only. No input adapter, feature builder, models or live mode."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from math import fsum, log1p, log2
from statistics import mean

DAY = 86400
ARMS = ("popularity", "content", "item_knn", "als", "hybrid")


def require(ok):
    if not ok:
        raise ValueError("contract violation")


def epoch(date):
    return int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp())


@dataclass(frozen=True)
class Window:
    start: int
    suffix: int
    end: int

    def __post_init__(self):
        require(self.suffix-self.start == self.end-self.suffix == 14*DAY)
        require(self.start % DAY == 0 and self.end <= epoch("2026-11-17"))

    def phase(self, t):
        return ("prefix" if t < self.start else "validation" if t < self.suffix
                else "suffix" if t < self.end else "outside")


WINDOWS = tuple(Window(e-28*DAY, e-14*DAY, e) for e in
                map(epoch, ("2026-10-20", "2026-11-03", "2026-11-17")))


@dataclass(frozen=True)
class Toy:
    user: str
    t: int
    ms: str
    mb: str = ""
    observed: int | None = None
    label: str = ""
    row: int = 0

    @property
    def key(self):
        require(bool(self.mb or self.ms))
        return "mbid:"+self.mb if self.mb else "msid:"+self.ms


def prefix(rows, w, strict=False):
    events = [e for e in rows if e.t < w.start]
    if strict:
        require(all(e.observed is not None for e in events))
    return [e for e in events if e.observed is None or e.observed < w.start]


def prior_links(events):
    links = defaultdict(set)
    for e in events:
        if e.ms and e.mb:
            links[e.ms].add(e.key)
    return {m: next(iter(keys)) for m, keys in links.items() if len(keys) == 1}


def latest(events, key):
    usable = [e for e in events if e.key == key and e.label.strip()]
    return max(usable, key=lambda e: (e.t, e.row)).label if usable else None


def query(rows, w, user, phase, novel=False):
    require(phase in ("validation", "suffix"))
    train = prefix(rows, w)
    links = prior_links(train)
    catalog = {e.key for e in train}
    history = {e.key for e in train if e.user == user}
    actual = {e.key if e.mb else links.get(e.ms, e.key) for e in rows
              if e.user == user and w.phase(e.t) == phase}
    pool = catalog-history if novel else catalog
    return history, pool, pool & actual, actual-catalog


def verify_snapshot(w, cutoff, src_end, expected_hash, supplied_hash):
    require(cutoff == w.start and src_end < cutoff and expected_hash == supplied_hash)


def confidence(count):
    require(count > 0)
    return 1 + 40*log1p(count)


def supported(listeners, pairs):
    return listeners >= 100 and pairs >= 100


def paired(by_arm):
    require(set(by_arm) == set(ARMS))
    reference = by_arm[ARMS[0]]
    require(all(x == reference for x in by_arm.values()))


def validation_choice(w, rows):
    # Inputs are synthetic validation summaries. Never rank or train a model.
    require(len(rows) == len(ARMS) and {r[0] for r in rows} == set(ARMS))
    for arm, origin, phase, t, value in rows:
        require(origin == w.start and phase == "validation" and w.phase(t) == phase)
        require(0 <= value <= 1)
    return min(rows, key=lambda r: (-r[-1], ARMS.index(r[0])))[0]


def validate_list(ids, fallback, pool, k):
    require(len(ids) == len(fallback) == min(k, len(pool)))
    require(len(set(ids)) == len(ids) and set(ids) <= pool and -1 not in ids)
    require(list(fallback) == sorted(fallback))


def toy_metrics(order, positives, k):
    require(k > 0 and len(order) == len(set(order)))
    if not positives:
        return None
    hits = [i for i, x in enumerate(order[:k], 1) if x in positives]
    m = min(k, len(positives))
    dcg = lambda ranks: fsum(1/log2(r+1) for r in ranks)
    return (len(hits)/k, len(hits)/len(positives), dcg(hits)/dcg(range(1, m+1)),
            fsum(j/i for j, i in enumerate(hits, 1))/m, int(bool(hits)))


def cluster_deltas(rows):
    by_user = defaultdict(dict)
    for user, window, delta in rows:
        require(window not in by_user[user])
        by_user[user][window] = delta
    return {u: mean(v.values()) for u, v in by_user.items()}


def idf_value(documents, df):
    require(0 <= df <= documents and documents > 0)
    return 0.0 if df < 2 or df > 0.95*documents else 1 + log1p(documents)-log1p(df)


def resource_gate(available, peak, disk, wsl_free, host_free, wall, cpu, swap, workers):
    # Synthetic counters in bytes and seconds. This is not a process monitor.
    g = 1 << 30
    require(min(available, peak, disk, wsl_free, host_free, wall, cpu, swap) >= 0)
    require(available >= 4*g and peak <= min(2*g, available//2))
    require(disk <= 2*g and min(wsl_free, host_free) >= 8*g)
    require(wall <= 3600 and cpu <= 3300 and swap == 0 and workers == 1)


def ni_guard(reference, lower, novel):
    require(0 <= reference <= 1 and -1 <= lower <= 1)
    if reference == 0:
        return lower >= 0
    return lower > -min(.05*reference, .001 if novel else .002)


def gain_guard(reference, candidate, lower, adjusted):
    require(0 <= reference <= 1 and 0 <= candidate <= 1 and 0 <= adjusted <= 1)
    return (candidate >= reference + max(.0005, .05*reference)
            and lower > 0 and adjusted <= .05)


def holm(pvalues):
    require(all(0 <= v <= 1 for v in pvalues))
    out = [0.0]*len(pvalues)
    last = 0.0
    for rank,i in enumerate(sorted(range(len(out)),key=pvalues.__getitem__)):
        last = min(1.0,max(last,(len(out)-rank)*pvalues[i]))
        out[i] = last
    return out

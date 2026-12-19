"""Serving-only H02 request construction, ranking and metric helpers."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import struct
from time import perf_counter_ns

import numpy as np

from src.models.hybrid import retrieve_head


def request_sequence(keys, protocols, count):
    return [(keys[(i // len(protocols)) % len(keys)], protocols[i % len(protocols)])
            for i in range(count)]


def serialized(rank):
    items = np.asarray(rank.items, dtype="<i4")
    return struct.pack("<ii", len(items), rank.native_count) + items.tobytes()


def digest(payload):
    return sha256(payload).hexdigest()


class Service:
    def __init__(self, scorers, policy, fusion, histories, limit, k, max_cache):
        self.scorers, self.policy, self.fusion = scorers, policy, fusion
        self.histories, self.limit, self.k = histories, limit, k
        self.cache, self.max_cache = {}, max_cache

    def history(self, listener):
        if listener == -1:
            return np.empty(0, dtype=np.int32)
        if not 0 <= listener < self.histories.shape[0]:
            raise ValueError("Unknown request listener index")
        start, end = self.histories.indptr[listener:listener + 2]
        return self.histories.indices[start:end]

    def request(self, key, use_cache):
        if use_cache and key in self.cache:
            return self.cache[key], True
        listener, protocol = key
        history = self.history(listener)
        size = len(self.policy.popularity_order)
        if protocol not in ("repeat_allowed", "novel"):
            raise ValueError("Unregistered protocol")
        excluded = history if protocol == "novel" else ()
        heads = []
        for scorer in self.scorers:
            raw = scorer.score(listener) if len(history) else None
            if raw is not None and raw.shape != (size,):
                raise ValueError("Frozen score axis changed")
            heads.append(retrieve_head(raw, self.limit, excluded))
        score = self.fusion.score(heads, len(history), size)
        payload = serialized(self.policy.rank(score, self.k, exclude=excluded))
        if use_cache:
            if len(self.cache) >= self.max_cache:
                raise ValueError("Serving cache exceeded registered cardinality")
            self.cache[key] = payload
        return payload, False


def latency_ms(ns, include_p99=True):
    if not len(ns):
        return None
    metrics = ("p50", "p95", "p99") if include_p99 else ("p50", "p95")
    quantiles = (.5, .95, .99) if include_p99 else (.5, .95)
    array = np.asarray(ns, dtype=float) / 1e6
    result = {key: float(value) for key, value in zip(
        metrics, np.quantile(array, quantiles, method="linear"), strict=True)}
    return result | {"mean": float(array.mean()), "samples": len(array)}


def execute(service, keys, use_cache, concurrency, expected):
    def timed(key, dispatched):
        payload, hit = service.request(key, use_cache)
        elapsed = perf_counter_ns() - dispatched
        return elapsed, hit, digest(payload)

    def check(key, outcome):
        duration, hit, signature = outcome
        if signature != expected[key]:
            raise ValueError("Measured output differs from its registered policy reference")
        return [key[1], duration, int(hit)]

    begin = perf_counter_ns()
    samples = []
    if concurrency == 1:
        for key in keys:
            samples.append(check(key, timed(key, perf_counter_ns())))
    else:
        if use_cache:
            raise ValueError("Concurrent scenarios must bypass the response cache")
        with ThreadPoolExecutor(max_workers=concurrency) as pool:
            for start in range(0, len(keys), concurrency):
                wave = keys[start:start + concurrency]
                futures = [pool.submit(timed, key, perf_counter_ns()) for key in wave]
                samples.extend(check(key, future.result()) for key, future in zip(wave, futures, strict=True))
    elapsed = perf_counter_ns() - begin
    return samples, elapsed


def check_counts(samples, expected, protocols, cache_hit, require_all_protocols):
    per_mode = {mode: sum(row[0] == mode for row in samples) for mode in protocols}
    if (len(samples) != expected or sum(per_mode.values()) != expected
            or (require_all_protocols and set(per_mode.values()) != {expected // len(protocols)})
            or any(bool(row[2]) != cache_hit for row in samples)):
        raise ValueError("Incomplete, mismatched or wrongly cached workload")
    return per_mode


def scenario_schedule(spec):
    for block in range(spec["restarts"]):
        arms = spec["arms"][::1 if block % 2 == 0 else -1]
        for scenario in spec["scenarios"]:
            for arm in arms:
                yield arm, scenario, block
    for i in range(spec["cold_observations"]):
        for arm in spec["arms"][::1 if i % 2 == 0 else -1]:
            yield arm, "cold_start", i

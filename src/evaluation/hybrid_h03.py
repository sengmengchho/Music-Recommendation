"""Fixed-constant weighted rank fusion and matched H03 diagnostics."""

import struct

import numpy as np


def weighted_rrf(heads, frozen_fusion, history_size, catalog_size, constant):
    if constant != 60:
        raise ValueError("Only the registered RRF constant 60 is permitted")
    weights = frozen_fusion.active_weights(heads, history_size)
    if weights is None:
        return None
    result = np.zeros(catalog_size, dtype=np.float64)
    for weight, head in zip(weights, heads, strict=True):
        if weight and len(head.indices):
            ranks = np.arange(1, len(head.indices) + 1, dtype=np.float64)
            result[head.indices] += weight * ((constant + 1) / (constant + ranks))
    result[result <= 0] = -np.inf
    return result


def seal_heads(heads):
    for group in heads.values():
        for head in group:
            head.indices.flags.writeable = False
            head.scores.flags.writeable = False


def update_head_digests(head_hash, union_hash, heads):
    all_ids = set()
    for head in heads:
        head_hash.update(struct.pack("<I", len(head.indices)))
        head_hash.update(np.asarray(head.indices, dtype="<i4").tobytes())
        head_hash.update(np.asarray(head.scores, dtype="<f8").tobytes())
        all_ids.update(head.indices)
    union_hash.update(struct.pack("<I", len(all_ids)))
    union_hash.update(np.asarray(sorted(all_ids), dtype="<i4").tobytes())
    return all_ids


def relevant_rank_changes(control, candidate, relevant, k):
    ref = {i: rank for rank, i in enumerate(control.items[:k], 1) if i in relevant}
    trial = {i: rank for rank, i in enumerate(candidate.items[:k], 1) if i in relevant}
    shared = ref.keys() & trial.keys()
    return {
        "entered": len(trial.keys() - ref.keys()),
        "exited": len(ref.keys() - trial.keys()),
        "moved_up": sum(trial[i] < ref[i] for i in shared),
        "moved_down": sum(trial[i] > ref[i] for i in shared),
        "same_position": sum(trial[i] == ref[i] for i in shared),
    }


def holm_family(h02, h03):
    raw = {"H02": h02, "H03": h03, "H04": 1.0}
    if any(not 0 <= value <= 1 for value in raw.values()):
        raise ValueError("Invalid Holm family p-values")
    ordered = sorted(raw, key=raw.get)
    adjusted = {}
    floor = 0.
    for idx, key in enumerate(ordered):
        floor = max(floor, min(1., (len(ordered) - idx) * raw[key]))
        adjusted[key] = floor
    return {"status": "provisional_H04_unexecuted", "raw": raw, "adjusted": adjusted}

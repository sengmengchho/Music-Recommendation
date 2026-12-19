"""D01 pure operations for synthetic checks. No dataset or model loaders."""

from hashlib import sha256
import json
import os
from pathlib import Path
import stat

import numpy as np

from src.evaluation.hybrid_h03 import weighted_rrf
from src.models.hybrid import Fusion, SOURCES, retrieve_head


def candidate_policy(config):
    if (tuple(config["sources"]), config["head"], config["rrf"], config["history_max"],
            config["short"], config["long"]) != (
            SOURCES, 512, 60, 10000, [.1, .4, .1, .4], [.1, .2, .4, .3]):
        raise ValueError("Unregistered discovery policy")
    # Only active_weights is used by weighted_rrf.
    return Fusion("minmax", weights=config["long"], short_weights=config["short"],
                  short_history_max=config["history_max"])


def nested_heads(scores, excluded):
    small = retrieve_head(scores, 256, excluded)
    large = retrieve_head(scores, 512, excluded)
    if not (np.array_equal(small.indices, large.indices[:256])
            and np.array_equal(small.scores, large.scores[:256])):
        raise ValueError("Source prefix mismatch")
    return small, large


def synthetic_rank(vectors, history, protocol, policy, config):
    if protocol not in ("novel", "repeat_allowed"):
        raise ValueError("Unknown protocol")
    fusion = candidate_policy(config)
    size = len(policy.popularity_order)
    excluded = history if protocol == "novel" else ()
    heads = []
    for scores in vectors:
        if scores is not None and scores.shape != (size,):
            raise ValueError("Catalog mismatch")
        heads.append(nested_heads(scores, excluded)[1])
    scores = weighted_rrf(heads, fusion, len(history), size, config["rrf"])
    return policy.rank(scores, 20, exclude=excluded)


def pairing_key(identity, query):
    # A stable private identity is required even when the model index is -1.
    if not isinstance(identity, str) or not identity.strip():
        raise ValueError("Missing listener identity")
    history = tuple(sorted(map(int, query.history)))
    if len(set(history)) != len(history) or query.novel != query.repeat_allowed.difference(history):
        raise ValueError("Invalid history or novel relevance")
    return (identity, int(query.listener), history, tuple(sorted(map(int, query.repeat_allowed))),
            tuple(sorted(map(int, query.novel))), int(query.cold_item_positives))


def require_paired(reference, candidate):
    if not reference or len({row[0] for row in reference}) != len(reference) or reference != candidate:
        raise ValueError("Listener, order, history or relevance mismatch")


def protocol_evidence(protocol, keys, rankings):
    if protocol not in ("novel", "repeat_allowed"):
        raise ValueError("Unknown protocol")
    require_paired(keys, keys)
    streams = {name: sha256(f"d01/{protocol}/{name}\n".encode())
               for name in ("pairing", "order", "boundary")}
    for key, ranking in zip(keys, rankings, strict=True):
        items = tuple(map(int, ranking.items))
        native = int(ranking.native_count)
        if not 0 <= native <= len(items) <= 20 or len(set(items)) != len(items):
            raise ValueError("Invalid ranking or native boundary")
        if any(i < 0 for i in items) or (protocol == "novel" and set(items).intersection(key[2])):
            raise ValueError("Invalid ranked item")
        for label, record in (("pairing", key), ("order", (key[0], items)),
                              ("boundary", (key[0], len(items), native))):
            streams[label].update((json.dumps(record, separators=(",", ":")) + "\n").encode())
    return {name: stream.hexdigest() for name, stream in streams.items()}


def retain_evidence(directory: Path, evidence):
    if (directory.resolve() != directory or directory.stat().st_uid != os.getuid()
            or stat.S_IMODE(directory.stat().st_mode) != 0o700):
        raise PermissionError("Expected owner-only evidence directory")
    if set(evidence) != {"novel", "repeat_allowed"}:
        raise ValueError("Both protocols required")
    for values in evidence.values():
        if set(values) != {"pairing", "order", "boundary"}:
            raise ValueError("Unexpected evidence fields")
        for value in values.values():
            if len(value) != 64 or len(bytes.fromhex(value)) != 32:
                raise ValueError("Expected SHA-256 digests only")
    payload = json.dumps(evidence, sort_keys=True, indent=2).encode()
    path = directory / "digests.json"
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(payload)
    except BaseException:
        path.unlink()
        raise

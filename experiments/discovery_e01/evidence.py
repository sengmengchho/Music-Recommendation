"""D02-E01 private listener sufficient statistics and aggregate diagnostic accounting."""
from collections import Counter
import secrets

from src.evaluation.hybrid_h03 import relevant_rank_changes
from src.evaluation.metrics import ranking_metrics
from src.models.hybrid import SOURCES
from experiments.discovery_d02.comparison import KS, REFERENCES
from .verify import ARMS, FIELDS, MODES, PRIMARY, SETTINGS, binding, check_records


def attribution(records, groups):
    output = {}
    for mode in MODES:
        totals = Counter(dict(eligible=0, absent=0, exclusive=0, shared=0, union=0))
        by_source = {source: dict(exclusive=0, shared=0) for source in SOURCES}
        for (_, query), heads in zip(records, groups, strict=True):
            relevant = getattr(query, mode)
            present = {source: relevant.intersection(head.indices)
                       for source, head in zip(SOURCES, heads[mode], strict=True)}
            counts = Counter(item for members in present.values() for item in members)
            totals["eligible"] += len(relevant)
            totals["absent"] += len(relevant) - len(counts)
            totals["union"] += len(counts)
            totals["exclusive"] += sum(n == 1 for n in counts.values())
            totals["shared"] += sum(n > 1 for n in counts.values())
            for source, members in present.items():
                for item in members:
                    by_source[source]["exclusive" if counts[item] == 1 else "shared"] += 1
        if totals["eligible"] != totals["absent"] + totals["exclusive"] + totals["shared"]:
            raise ValueError("Candidate attribution mismatch")
        output[mode] = dict(pairs=dict(totals), sources=by_source)
    return output


def movement(records, rows):
    result = {}
    for arm in REFERENCES:
        result[arm] = {}
        for mode in MODES:
            result[arm][mode] = {}
            for k in KS:
                counts = Counter(dict(entered=0, exited=0, moved_up=0, moved_down=0, same_position=0))
                for (_, query), (before, _), (after, _) in zip(
                        records, rows[arm][mode], rows["combined"][mode], strict=True):
                    counts.update(relevant_rank_changes(before, after, getattr(query, mode), k))
                result[arm][mode][str(k)] = dict(counts)
    return result


def private_payload(records, rows, proof, result, anchor):
    tokens = [secrets.token_hex(16) for _ in records]
    listeners = {}
    for mode in MODES:
        listeners[mode] = []
        for i, (_, query) in enumerate(records):
            relevant = getattr(query, mode)
            band = "short" if len(query.history) <= SETTINGS["history_max"] else "long"
            scores = {}
            for arm in ARMS:
                rank, _ = rows[arm][mode][i]
                metrics = ranking_metrics(rank.items, relevant, 10)
                scores[arm] = None if metrics is None else {key: metrics[key] for key in FIELDS}
            delta = {arm: None if not relevant else {
                key: scores["combined"][key] - scores[arm][key] for key in FIELDS
            } for arm in PRIMARY}
            listeners[mode].append(dict(token=tokens[i], position=i, denominator=len(relevant),
                                         eligible=bool(relevant), band="cold" if query.listener < 0 else band,
                                         scores=scores, delta=delta))
    payload = dict(complete=True, anchor=anchor, proof=proof, settings=SETTINGS, count=len(records),
                   listeners=listeners, row_hashes={m: binding(v) for m, v in listeners.items()}, result=result)
    check_records(payload)
    return payload

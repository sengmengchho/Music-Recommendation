"""Build item metadata from the latest usable training observations (P04.4)."""

from datetime import datetime
from time import monotonic

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from src.features.bundle import event_batches, write_stage
from src.features.mappings import load_mappings
from src.preprocessing.contract import atomic_run


FIELDS = ("title", "artist", "album", "genre", "tags")
PROVENANCE = pa.struct([
    pa.field("source_file", pa.string(), nullable=False),
    pa.field("source_row", pa.int64(), nullable=False),
    pa.field("timestamp", pa.int64(), nullable=False),
])
SCHEMA = pa.schema([
    pa.field("item_index", pa.int32(), nullable=False),
    pa.field("recording_key", pa.large_string(), nullable=False),
    *[pa.field(name, pa.list_(pa.string()) if name == "tags" else pa.large_string()) for name in FIELDS],
    *[pa.field(f"{name}_provenance", PROVENANCE) for name in FIELDS],
])


class LatestColumn:
    def __init__(self, count):
        self.values = np.full(count, None, dtype=object)
        self.times = np.full(count, -1, dtype=np.int64)
        self.sources = np.full(count, -1, dtype=np.int32)
        self.source_rows = np.full(count, -1, dtype=np.int64)

    def add(self, items, times, sources, source_rows, ordered, array):
        if pa.types.is_list(array.type):
            lengths = pc.list_value_length(array)
        else:
            lengths = pc.utf8_length(pc.utf8_trim_whitespace(array))
        valid = pc.fill_null(pc.greater(lengths, 0), False).to_numpy(zero_copy_only=False)
        eligible = ordered[valid[ordered]]
        if not eligible.size:
            return
        groups = items[eligible]
        last = eligible[np.r_[groups[1:] != groups[:-1], True]]
        last = last[times[last] >= self.times[items[last]]]
        indices = items[last]
        self.values[indices] = np.fromiter(pc.take(array, pa.array(last)).to_pylist(), dtype=object)
        self.times[indices] = times[last]
        self.sources[indices] = sources[last]
        self.source_rows[indices] = source_rows[last]

    def provenance(self, start, end, source_names):
        return [
            {"source_file": source_names[code], "source_row": int(row), "timestamp": int(ts)}
            if code >= 0 else None
            for code, row, ts in zip(
                self.sources[start:end], self.source_rows[start:end], self.times[start:end], strict=True,
            )
        ]


def build_catalog(frozen, root, manifest, validation, batch_size):
    start = monotonic()
    digest = manifest["files"]["train.parquet"]["sha256"]
    mapping = load_mappings(root, digest)
    n = len(mapping.items)
    source_names = sorted(manifest["sources"])
    codes = {name: code for code, name in enumerate(source_names)}
    columns = {name: LatestColumn(n) for name in FIELDS}
    limit = int(datetime.fromisoformat(manifest["cutoffs_utc"]["validation_start_utc"]).timestamp())
    rows = 0
    for batch in event_batches(
        frozen, manifest, "train", ("recording_key", "timestamp", "source_file", "source_row", *FIELDS), batch_size,
    ):
        times = batch.column("timestamp").to_numpy()
        items = mapping.item_indices(batch.column("recording_key").to_pylist())
        if np.any(items < 0) or times.max() >= limit:
            raise ValueError("Catalog input violates the training key or time boundary")
        source_rows = batch.column("source_row").to_numpy()
        sources = np.fromiter((codes[name] for name in batch.column("source_file").to_pylist()), dtype=np.int32)
        # The stable sort leaves equal-timestamp ties in physical training file order.
        ordered = np.lexsort((times, items))
        for name, values in columns.items():
            values.add(items, times, sources, source_rows, ordered, batch.column(name))
        rows += batch.num_rows

    if rows != validation["splits"]["train"]["rows"]:
        raise ValueError("Catalog input count disagrees with frozen train")
    coverage = {name: int(np.count_nonzero(column.sources >= 0)) for name, column in columns.items()}
    with atomic_run(root / "catalog") as output:
        with pq.ParquetWriter(output / "items.parquet", SCHEMA, compression="zstd") as writer:
            for begin in range(0, n, batch_size):
                end = min(begin + batch_size, n)
                payload = {
                    "item_index": np.arange(begin, end, dtype=np.int32),
                    "recording_key": mapping.items[begin:end].tolist(),
                }
                for name, column in columns.items():
                    payload[name] = column.values[begin:end].tolist()
                    payload[f"{name}_provenance"] = column.provenance(begin, end, source_names)
                writer.write_table(pa.Table.from_pydict(payload, schema=SCHEMA))
        return write_stage(output, {
            "frozen_train_sha256": digest, "items": n, "source_rows": rows, "fit_split": "train",
            "as_of_utc": manifest["cutoffs_utc"]["validation_start_utc"],
            "nonempty_items_by_field": coverage,
            "missing_items_by_field": {name: n - count for name, count in coverage.items()},
        }, start)

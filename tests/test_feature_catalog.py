"""Check independent field provenance, null treatment, and timestamp ties."""

import numpy as np
import pyarrow as pa

from src.features.catalog import LatestColumn


def test_latest_usable_metadata_keeps_field_provenance():
    column = LatestColumn(2)
    items = np.array([0, 0, 1, 0, 0], dtype=np.int32)
    times = np.array([10, 12, 4, 12, 13])
    rows = np.arange(5)
    args = (items, times, np.zeros(5, dtype=np.int32), rows, np.lexsort((times, items)))
    column.add(*args, pa.array(["earlier", "tie one", None, "tie two", "   "]))
    assert column.values.tolist() == ["tie two", None]
    assert column.provenance(0, 2, ["fixture.parquet"]) == [
        {"source_file": "fixture.parquet", "source_row": 3, "timestamp": 12}, None,
    ]


def test_empty_lists_do_not_erase_earlier_observed_tags():
    column = LatestColumn(1)
    items = np.array([0, 0])
    times = np.array([10, 11])
    column.add(items, times, items, np.arange(2), np.arange(2), pa.array([["tag"], []]))
    assert column.values.tolist() == [["tag"]]

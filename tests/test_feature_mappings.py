"""Check deterministic mapping round-trip and explicit cold-index semantics."""

import numpy as np
import pyarrow as pa

from src.features.mappings import Mappings, _load_mapping, _write_mapping


def test_mapping_roundtrip_and_unknown_ids(tmp_path):
    path = tmp_path / "users.parquet"
    _write_mapping(path, "user_id", [4, 9, 11], pa.int64())
    items = tmp_path / "items.parquet"
    _write_mapping(items, "recording_key", ["mbid:a", "msid:b"], pa.large_string())
    mapping = Mappings(_load_mapping(path, "user_id", np.int64), _load_mapping(items, "recording_key", "S"))
    assert mapping.user_indices([11, 4, 0, 12]).tolist() == [2, 0, -1, -1]
    assert mapping.item_indices(["msid:b", "mbid:a", "mbid:a-long", ""]).tolist() == [1, 0, -1, -1]
    assert mapping.users[mapping.user_indices([9, 4])].tolist() == [9, 4]

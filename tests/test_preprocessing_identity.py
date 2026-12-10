"""As-of-time identity fixtures with deliberate conflicting future evidence."""

import pyarrow as pa

from src.preprocessing.identity import direct_keys, fit_aliases, resolved_keys


def keyed(timestamps, msids, mbids):
    msid = pa.array(msids, type=pa.large_string())
    mbid = pa.array(mbids, type=pa.large_string())
    return pa.record_batch({
        "timestamp": timestamps, "recording_msid": msid, "recording_mbid": mbid,
        "direct_recording_key": direct_keys(msid, mbid),
    })


def test_future_links_cannot_change_training_keys_or_aliases():
    batch = keyed(
        [10, 11, 12, 20, 21, 22, 23, 24],
        ["x", "x", "y", "x", "x", "y", "z", "z"],
        ["a", None, None, "b", None, "q", "c", None],
    )
    aliases = fit_aliases([batch], train_end=20)
    assert aliases.unambiguous == {"x": "mbid:a"}
    assert aliases.ambiguous_count == 0
    assert resolved_keys(batch, aliases) == [
        "mbid:a", "msid:x", "msid:y", "mbid:b", "mbid:a", "mbid:q", "mbid:c", "msid:z",
    ]


def test_conflicting_training_links_are_not_used():
    batch = keyed([10, 11, 12, 20], ["x"] * 4, ["a", "b", "a", None])
    aliases = fit_aliases([batch], train_end=20)
    assert aliases.unambiguous == {}
    assert aliases.ambiguous_count == 1
    assert resolved_keys(batch, aliases) == ["mbid:a", "mbid:b", "mbid:a", "msid:x"]

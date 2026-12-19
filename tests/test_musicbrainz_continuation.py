"""Synthetic continuation controls with no network dependency."""

from copy import deepcopy
import hashlib
import json

import pytest

from scripts import acquire_musicbrainz_continuation as cont
from scripts import acquire_musicbrainz_pilot as pilot


def fixtures():
    rows = [{"sample_id": f"C{i:02}", "recording_mbid": f"12345678-0000-4000-8000-{i:012d}",
             "original_selection_position": i + 1, "stratum": 1,
             "prior_status": "http_503" if i == 1 else "unattempted"} for i in range(1, 11)]
    baseline = {r["recording_mbid"]: {"title": "Test", "artist": "Artist"} for r in rows}
    original = [[1, "msid:historical", 0]] + [[1, "mbid:" + row["recording_mbid"], i]
                                               for i, row in enumerate(rows, 1)]
    plan = {"run_id": cont.RUN_ID, "prior_run_id": cont.ORIGINAL_ID,
            "status": "prepared_pending_owner_authorization", "hardened_client_sha256": cont.PILOT_SHA,
            "proposed_limits": cont.LIMITS, "sample": rows}
    return rows, baseline, original, plan


def test_manifest_digest_checked_before_parse(tmp_path, monkeypatch):
    p = tmp_path / "plan.json"
    _, _, _, plan = fixtures()
    p.write_bytes(pilot.canonical(plan))
    p.chmod(0o600)
    monkeypatch.setattr(cont, "PLAN_SHA", hashlib.sha256(p.read_bytes()).hexdigest())
    assert cont.pinned_plan(p) == plan
    p.write_bytes(b"not the authorized plan")
    with pytest.raises(pilot.StopPilot, match="SHA-256"):
        cont.pinned_plan(p)


def test_sample_rejects_changed_order_and_recording_outside_pinned_positions():
    rows, baseline, original, plan = fixtures()
    assert cont.validate_sample(plan, original, baseline) == rows
    wrong = deepcopy(plan)
    wrong["sample"][0]["original_selection_position"] = 3
    with pytest.raises(pilot.StopPilot, match="eligibility"):
        cont.validate_sample(wrong, original, baseline)
    wrong = deepcopy(plan)
    wrong["sample"][1]["recording_mbid"], wrong["sample"][2]["recording_mbid"] = (
        wrong["sample"][2]["recording_mbid"], wrong["sample"][1]["recording_mbid"])
    with pytest.raises(pilot.StopPilot, match="training selection"):
        cont.validate_sample(wrong, original, baseline)


@pytest.mark.parametrize("status,headers", [(503, {}), (429, {}), (403, {}), (200, {"Retry-After": "12"})])
def test_first_rejection_leaves_nine_unattempted(tmp_path, status, headers):
    rows, baseline, _, _ = fixtures()
    calls = []
    def send(*args):
        calls.append(args)
        return status, headers, b""
    result = cont.execute(tmp_path / cont.RUN_ID, rows, baseline, "Synthetic", send=send)
    assert result["outcomes"] == {"rejected": 1, "unattempted": 9}
    assert result["http_attempts"] == len(calls) == 1 and result["successful_metadata"] == 0
    assert result["retry_attempts"] == 0
    assert calls[0][0] == pilot.endpoint(rows[0]["recording_mbid"])
    assert calls[0][2:] == (12, 131072)
    assert result["http_statuses"] == {str(status): 1}
    with pytest.raises(pilot.StopPilot, match="already exists"):
        cont.execute(tmp_path / cont.RUN_ID, rows, baseline, "Synthetic", send=send)
    assert len(calls) == 1


def test_twenty_attempt_ceiling_and_two_second_spacing(tmp_path):
    rows, baseline, _, _ = fixtures()
    now = [0.0]
    calls = []
    def send(path, *_):
        calls.append((now[0], path))
        if len(calls) % 2:
            raise TimeoutError
        return 404, {}, b""
    def pause(wait):
        now[0] += wait
    result = cont.execute(tmp_path / cont.RUN_ID, rows, baseline, "Synthetic",
                          send=send, clock=lambda: now[0], pause=pause)
    assert result["outcomes"] == {"unmatched": 10}
    assert result["http_attempts"] == 20 and result["retry_attempts"] == 10
    assert [t for t, _ in calls] == list(range(0, 40, 2))
    assert [path for _, path in calls[1::2]] == [pilot.endpoint(r["recording_mbid"]) for r in rows]
    directory = tmp_path / cont.RUN_ID
    assert json.loads((directory / "manifest.json").read_text()) == result
    for name, digest in result["file_sha256"].items():
        assert pilot.sha256(directory / name) == digest

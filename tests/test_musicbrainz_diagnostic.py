"""Socket-denied fixtures for the one-attempt C02 diagnostic."""

from datetime import timedelta
import json
import os
import stat

import pytest

from scripts import acquire_musicbrainz_diagnostic as diag
from scripts import acquire_musicbrainz_pilot as pilot

ROW = {"sample_id": "C02", "recording_mbid": "11111111-0000-4000-8000-111111111111", "stratum": 2}


def test_cooldown_stops_before_workspace_and_transport(tmp_path):
    path = tmp_path / diag.RUN_ID
    with pytest.raises(pilot.StopPilot, match="cooldown active"):
        diag.execute(path, ROW, {}, "Synthetic", diag.NOT_BEFORE,
                     send=lambda *_: pytest.fail("transport must not be reached"),
                     now=lambda: diag.NOT_BEFORE - timedelta(microseconds=1))
    assert not path.exists()


@pytest.mark.parametrize("response", ["service_error", "transport_failure", "redirect", "direct"])
def test_exactly_one_attempt_and_no_restart(tmp_path, response):
    calls = []
    path = tmp_path / diag.RUN_ID

    def send(uri, _, timeout, max_bytes):
        calls.append(uri)
        assert (timeout, max_bytes) == (12, 131072)
        if response == "transport_failure":
            raise TimeoutError("synthetic")
        if response == "service_error":
            return 503, {"Retry-After": "1", "Set-Cookie": "discard"}, b"raw error body"
        if response == "redirect":
            return 302, {"Location": "/ws/2/recording/22222222-0000-4000-8000-222222222222"}, b""
        return 200, {}, json.dumps({"id": ROW["recording_mbid"], "title": "Synthetic", "tags": ["discard"]}).encode()

    result = diag.execute(path, ROW, {"title": "Synthetic", "artist": "Fixture"}, "Synthetic",
                          diag.NOT_BEFORE, send=send, now=lambda: diag.NOT_BEFORE)
    expected = {"service_error": "rejected", "transport_failure": "rejected",
                "redirect": "redirect_observed", "direct": "direct"}
    assert result["http_attempts"] == 1
    assert result["outcome"] == expected[response]
    assert result["successful_metadata"] == int(response == "direct")
    assert calls == [pilot.endpoint(ROW["recording_mbid"])]
    if response == "service_error":
        end = json.loads((path / "requests.jsonl").read_text().splitlines()[-1])
        assert end["status"] == 503 and end["response_headers"] == {"Retry-After": "1"}
    for file in path.iterdir():
        assert "raw error body" not in file.read_bytes().decode("utf-8", errors="ignore")
        assert stat.S_IMODE(file.stat().st_mode) == 0o600 and file.stat().st_uid == os.getuid()
    assert stat.S_IMODE(path.stat().st_mode) == 0o700
    with pytest.raises(pilot.StopPilot, match="already started"):
        diag.execute(path, ROW, {}, "Synthetic", diag.NOT_BEFORE, send=send, now=lambda: diag.NOT_BEFORE)
    assert len(calls) == 1

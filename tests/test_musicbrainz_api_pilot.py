"""Synthetic-only controls for the MusicBrainz acquisition pilot."""

from io import BytesIO
import json
import os
import shutil
import ssl
import stat

import numpy as np
import pyarrow.parquet as pq
import pytest

from scripts import acquire_musicbrainz_pilot as pilot
from scripts.acquire_musicbrainz_pilot import Client, StopPilot, approved_agent, config, project, select_keys

ID = "00000000-0000-4000-8000-000000000001"
OTHER = "00000000-0000-4000-8000-000000000002"


def synthetic_response(recording=ID):
    return {"id": recording, "title": "Example", "length": 180000, "tags": [{"name": "discard"}],
            "artist-credit": [{"name": "Credit", "joinphrase": " & ",
                               "artist": {"id": OTHER, "name": "Canonical", "annotation": "discard"}}]}


def fake_client(send, **overrides):
    events, times = [], []
    now = [0.0]
    def transport(*args):
        times.append(now[0])
        return send(*args)
    def pause(amount):
        now[0] += amount
    settings = {**config(), **overrides}
    return Client(settings, "Synthetic/1 (review@example.org)", events.append,
                  transport, lambda: now[0], pause), events, times


def test_sample_is_repeatable_and_training_stratified():
    keys = [f"mbid:00000000-0000-4000-8000-{i:012d}" for i in range(1, 129)]
    keys += ["msid:excluded"]
    order = np.arange(len(keys))[::-1]
    first = select_keys(keys, order, 25)
    assert first == select_keys(keys, order, 25)
    assert len({row[1] for row in first}) == 100
    assert [sum(row[0] == i for row in first) for i in range(1, 5)] == [25] * 4
    assert all("msid:" not in row[1] for row in first)
    with pytest.raises(StopPilot, match="permutation"):
        select_keys(keys, np.zeros(len(keys), dtype=int), 25)


def test_projection_keeps_only_allowed_fields_in_credit_order():
    projected = project(synthetic_response())
    assert set(projected) == {"recording_mbid", "title", "duration_ms", "ordered_artist_credits"}
    assert projected["ordered_artist_credits"] == [
        {"artist_mbid": OTHER, "credited_name": "Credit", "canonical_name": "Canonical"}]


def test_request_budget_interval_and_returned_id():
    client, events, times = fake_client(
        lambda *args: (200, {}, json.dumps(synthetic_response(OTHER)).encode()), request_cap=2)
    assert client.lookup(ID)["outcome"] == "returned_id_change"
    assert client.lookup(OTHER)["outcome"] == "direct"
    with pytest.raises(StopPilot, match="cap"):
        client.lookup(ID)
    assert times == [0, 1.1]
    assert len([e for e in events if e["event"] == "request_start"]) == 2


def test_redirect_is_never_followed_or_claimed_verified():
    client, _, times = fake_client(lambda *args: (301, {"Location": f"/ws/2/recording/{OTHER}"}, b""))
    row = client.lookup(ID)
    assert row["outcome"] == "redirect_observed" and row["redirect_target"] == OTHER
    assert len(times) == 1
    client, _, _ = fake_client(lambda *args: (302, {"Location": f"https://other.example/ws/2/recording/{OTHER}"}, b""))
    assert client.lookup(ID)["outcome"] == "ambiguous"


@pytest.mark.parametrize("status", [401, 403, 429, 503])
def test_service_rejection_stops_without_retry(status):
    client, _, times = fake_client(lambda *args: (status, {}, b""))
    with pytest.raises(StopPilot, match=str(status)):
        client.lookup(ID)
    assert len(times) == 1


def test_transport_retry_is_bounded_and_charged():
    def failure(*args):
        raise TimeoutError
    client, _, times = fake_client(failure)
    with pytest.raises(StopPilot, match="retry exhausted"):
        client.lookup(ID)
    assert times == [0, 1.1] and client.requests == 2


def test_missing_contact_rejected(monkeypatch):
    monkeypatch.delenv(config()["contact_environment_variable"], raising=False)
    with pytest.raises(StopPilot, match="owner-approved contact"):
        approved_agent(config())


@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Synthetic tests must not create network connections.")
    monkeypatch.setattr("socket.create_connection", forbidden)


def local_http(monkeypatch, status, headers, data=b"", *, body_error=None):
    calls, reads, contexts = [], [], []
    header_bytes = "".join(f"{name}: {value}\r\n" for name, value in headers.items()).encode("ascii")
    received_headers = pilot.http.client.parse_headers(BytesIO(header_bytes + b"\r\n"))

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def getheader(self, name):
            return received_headers.get(name)

        def read(self, size):
            reads.append(size)
            if body_error:
                raise body_error
            return data[:size]

    class Connection:
        def __init__(self, host, *, timeout, context):
            assert host == "musicbrainz.org" and timeout == 12
            contexts.append(context)

        def request(self, method, path, headers):
            calls.append((method, path, headers))

        def getresponse(self):
            response = Response()
            response.status = status
            return response

        def close(self):
            pass

    monkeypatch.setattr(pilot.http.client, "HTTPSConnection", Connection)
    return calls, reads, contexts


def test_transport_503_logs_safe_metadata_and_never_reads_error_body(monkeypatch):
    calls, reads, contexts = local_http(
        monkeypatch, 503, {"Retry-After": "90", "Content-Type": "Application/JSON; secret=discard",
                           "Set-Cookie": "discard", "Location": "https://elsewhere.invalid/private"},
        b"raw denied response")
    client, events, _ = fake_client(pilot.transport)
    with pytest.raises(StopPilot, match="HTTP 503"):
        client.lookup(ID)
    assert len(calls) == 1 and reads == []
    assert calls[0][0] == "GET"
    assert contexts[0].check_hostname and contexts[0].verify_mode == ssl.CERT_REQUIRED
    assert client.http_statuses == {"503": 1}
    assert events[-1]["status"] == 503 and events[-1]["event"] == "stop_http"
    assert events[-1]["response_headers"] == {"Retry-After": "90", "Content-Type": "application/json"}
    assert "discard" not in json.dumps(events) and "raw denied response" not in json.dumps(events)


@pytest.mark.parametrize(("header", "value"), [
    ("Sat, 12 Dec 2026 00:40:00 GMT", "Sat, 12 Dec 2026 00:40:00 GMT"),
    ("", "invalid"),
    ("private-token", "invalid"),
])
def test_retry_after_stops_even_with_200_and_logs_only_safe_value(monkeypatch, header, value):
    calls, reads, _ = local_http(monkeypatch, 200, {"Retry-After": header}, b"unused")
    client, events, _ = fake_client(pilot.transport)
    with pytest.raises(StopPilot, match="HTTP 200"):
        client.lookup(ID)
    assert len(calls) == 1 and reads == []
    assert events[-1]["response_headers"] == {"Retry-After": value}


def test_transport_redirect_never_follows_or_reads_body(monkeypatch):
    calls, reads, _ = local_http(
        monkeypatch, 301, {"Location": f"/ws/2/recording/{OTHER}?private=value"}, b"discard")
    client, events, _ = fake_client(pilot.transport)
    assert client.lookup(ID)["redirect_target"] == OTHER
    assert len(calls) == 1 and reads == []
    assert events[-1]["status"] == 301 and events[-1]["response_headers"] == {}
    assert "private=value" not in json.dumps(events)


@pytest.mark.parametrize(("type_header", "encoding_header"), [
    ("Content-Type", "Content-Encoding"),
    ("content-type", "cOnTeNt-EnCoDiNg"),
])
def test_transport_accepts_case_variants_and_respects_cap_at_boundary(monkeypatch, type_header, encoding_header):
    body = json.dumps(synthetic_response()).encode()
    _, reads, _ = local_http(monkeypatch, 200, {type_header: "APPLICATION/JSON; charset=UTF-8",
                                              encoding_header: " Identity "}, body)
    client, events, _ = fake_client(pilot.transport, max_response_bytes=len(body))
    assert client.lookup(ID)["outcome"] == "direct"
    assert reads == [len(body)+1]
    assert events[-1]["response_headers"] == {"Content-Type": "application/json",
                                             "Content-Encoding": "identity"}
    assert "Example" not in json.dumps(events)


@pytest.mark.parametrize(("headers", "read_sizes", "reason"), [
    ({}, [], "media type"),
    ({"Content-Type": "text/html; private=value"}, [], "media type"),
    ({"Content-Type": "application/json", "Content-Encoding": "GZip"}, [], "encoding"),
    ({"Content-Type": "application/json"}, [33], "byte limit"),
])
def test_transport_rejections_log_http_status_without_body(monkeypatch, headers, read_sizes, reason):
    calls, reads, _ = local_http(monkeypatch, 200, headers, b"sensitive body" * 10)
    client, events, _ = fake_client(pilot.transport, max_response_bytes=32)
    with pytest.raises(StopPilot, match=reason):
        client.lookup(ID)
    assert len(calls) == 1 and reads == read_sizes
    assert events[-1]["event"] == "response_rejected" and events[-1]["status"] == 200
    assert client.http_statuses == {"200": 1}
    assert "private=value" not in json.dumps(events) and "sensitive body" not in json.dumps(events)


@pytest.mark.parametrize(("cap", "expected", "message"), [(1, 1, "cap"), (120, 2, "exhausted")])
def test_response_body_timeout_logs_status_and_retry_hits_attempt_cap(monkeypatch, cap, expected, message):
    calls, _, _ = local_http(monkeypatch, 200, {"Content-Type": "application/json"},
                             body_error=TimeoutError("synthetic"))
    client, events, times = fake_client(pilot.transport, request_cap=cap)
    with pytest.raises(StopPilot, match=message):
        client.lookup(ID)
    assert len(calls) == client.requests == expected
    assert times == [i*1.1 for i in range(expected)]
    assert [event["status"] for event in events if event["event"] == "transport_failure"] == [200]*expected


def test_run_enforces_permission_modes_and_never_reopens_existing_run(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot.Path, "home", lambda: tmp_path)
    space = shutil.disk_usage(tmp_path)
    monkeypatch.setattr(shutil, "disk_usage", lambda path: space._replace(free=4 * 2**30))
    monkeypatch.setattr(
        pilot, "frozen_inputs",
        lambda cfg: ([(1, "mbid:" + ID, 0)], {ID: {"title": "Example", "artist": "Credit"}}, {}),
    )
    calls, _, _ = local_http(monkeypatch, 200, {"Content-Type": "application/json"},
                             json.dumps(synthetic_response()).encode())
    settings = {**config(), "private_directory": str(tmp_path/"pilot")}
    previous = os.umask(0)
    try:
        assert pilot.run(settings, "Synthetic/1 (review@example.org)") == 0
        current = os.umask(0)
        assert current == 0
        with pytest.raises(StopPilot, match="already started"):
            pilot.run(settings, "Synthetic/1 (review@example.org)")
    finally:
        os.umask(previous)
    assert len(calls) == 1
    directory = tmp_path/"pilot"/settings["run_id"]
    for path in [directory.parent, directory, *directory.rglob("*")]:
        assert path.stat().st_uid == os.getuid()
        assert stat.S_IMODE(path.stat().st_mode) == (0o700 if path.is_dir() else 0o600)
    assert pq.read_metadata(directory/"metadata.parquet").num_rows == 1
    assert (directory/"manifest.json").is_file()
    assert len(list((directory/"cache").glob("*.json"))) == 1


def test_output_rejects_insecure_directory_symlinks_and_existing_files(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot.Path, "home", lambda: tmp_path)
    private = tmp_path/"private"
    private.mkdir(mode=0o700)
    unsafe = tmp_path/"unsafe"
    unsafe.mkdir()
    unsafe.chmod(0o755)
    alias = tmp_path/"alias"
    alias.symlink_to(private, target_is_directory=True)
    with pytest.raises(StopPilot, match="owner-only"):
        pilot.private_root(unsafe)
    with pytest.raises(StopPilot, match="non-redirected"):
        pilot.private_root(alias)
    with pytest.raises(StopPilot, match="owner-only"):
        with pilot.private_output(unsafe/"result"):
            pytest.fail("permission check must precede writing")
    assert not (unsafe/"result").exists()
    with pytest.raises(OSError):
        with pilot.private_output(alias/"result"):
            pytest.fail("symlink check must precede writing")
    original = private/"original"
    original.write_bytes(b"sentinel")
    link = private/"result"
    link.symlink_to(original)
    for path in (original, link):
        with pytest.raises(FileExistsError):
            with pilot.private_output(path):
                pytest.fail("existing artifacts cannot be replaced")
    assert original.read_bytes() == b"sentinel"

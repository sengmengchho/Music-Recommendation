"""Run the single C02 diagnostic only after its pinned cooldown."""

import argparse
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import stat
import sys
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import acquire_musicbrainz_continuation as previous
from scripts import acquire_musicbrainz_pilot as pilot

RUN_ID = "musicbrainz-api-diagnostic-v1"
PLAN_SHA = "cdb9534ae6db5a1aef90d6cf1e2888f85d50d711fc96919e5939e145019625a5"
CONTINUATION_SHA = "682a6f151876958041938da32a414b124760481ef48abe14bc9206cc7a912080"
NOT_BEFORE = datetime.fromisoformat("2026-12-13T01:43:41.858760+00:00")
MAX_LOCAL_SECONDS = 60
LIMITS = {"request_cap": 1, "minimum_interval_seconds": 2.0, "request_deadline_seconds": 12,
          "max_response_bytes": 131072, "transport_retries": 0}


def pinned_plan(path):
    pilot.verify_private(path.lstat(), 0o600, stat.S_ISREG)
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PLAN_SHA:
        raise pilot.StopPilot("authorized diagnostic manifest digest mismatch")
    return json.loads(raw)


def require_eligible(now, not_before):
    if now < not_before:
        raise pilot.StopPilot("cooldown active; earliest UTC " + not_before.isoformat())


def verify_inputs(root):
    plans = root / "plans"
    pilot.verify_private(plans.lstat(), 0o700, stat.S_ISDIR)
    plan = pinned_plan(plans / (RUN_ID + ".json"))
    continuation_plan = previous.pinned_plan(plans / (previous.RUN_ID + ".json"))
    sample = continuation_plan["sample"][1]
    if (plan["status"] != "owner_authorized_after_cooldown" or plan["run_id"] != RUN_ID
            or sample != plan["sample"] or sample["sample_id"] != "C02"
            or sample["original_selection_position"] != 71 or not pilot.mbid(sample["recording_mbid"])):
        raise pilot.StopPilot("authorized C02 identity or run ID mismatch")
    if pilot.sha256(Path(pilot.__file__)) != previous.PILOT_SHA:
        raise pilot.StopPilot("hardened client digest mismatch")
    if pilot.sha256(ROOT / "reports/phase06_evaluation_lock.json") != pilot.LOCK:
        raise pilot.StopPilot("frozen Phase 06 lock mismatch")
    previous.verify_original(root)
    path = root / previous.RUN_ID
    manifest = path / "manifest.json"
    if pilot.sha256(manifest) != CONTINUATION_SHA or plan["prior_run_manifest_sha256"] != CONTINUATION_SHA:
        raise pilot.StopPilot("previous run manifest mismatch")
    recorded = pilot.read_json(manifest)
    for name, digest in recorded["file_sha256"].items():
        file = path / name
        pilot.verify_private(file.lstat(), 0o600, stat.S_ISREG)
        if pilot.sha256(file) != digest:
            raise pilot.StopPilot("previous run artifact mismatch")
    disposition = pilot.read_json(path / "dispositions.json")[1]
    if disposition != {"sample_id": "C02", "outcome": "unattempted", "attempts": 0}:
        raise pilot.StopPilot("C02 is no longer verified unattempted in source run")
    events = [json.loads(line) for line in (path / "requests.jsonl").read_text().splitlines()]
    stop = events[-1]
    if (len(events) != 2 or stop["event"] != "stop_http" or stop["status"] != 503
            or stop["response_headers"].get("Retry-After") != "1"
            or stop["retrieved_at_utc"] != plan["prior_stop_received_at_utc"]):
        raise pilot.StopPilot("pinned cooldown evidence mismatch")
    prior = datetime.fromisoformat(stop["retrieved_at_utc"])
    gate = max(prior + timedelta(hours=24), prior + timedelta(seconds=1))
    if gate != NOT_BEFORE or gate.isoformat() != plan["not_before_utc"]:
        raise pilot.StopPilot("pinned cooldown deadline mismatch")
    if (root / RUN_ID).exists() or (root / RUN_ID).is_symlink():
        raise pilot.StopPilot("diagnostic run already exists; no further acquisition authorized")
    free = shutil.disk_usage(root).free
    if free < 4 * 2**30:
        raise pilot.StopPilot("insufficient private WSL filesystem space")
    baseline = pilot.read_json(path / "baseline.json")[sample["recording_mbid"]]
    return sample, baseline, gate, free


def execute(path, sample, baseline, agent, not_before, *, send=pilot.transport, now=lambda: datetime.now(UTC),
            started=None):
    started = monotonic() if started is None else started
    require_eligible(now(), not_before)
    remaining = MAX_LOCAL_SECONDS - (monotonic() - started)
    if remaining < LIMITS["request_deadline_seconds"]:
        raise pilot.StopPilot("insufficient remaining local time budget")
    if sample["sample_id"] != "C02" or not pilot.mbid(sample["recording_mbid"]):
        raise pilot.StopPilot("diagnostic requires a single C02 MBID")
    try:
        path.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise pilot.StopPilot("diagnostic already started; no further request authorized") from exc
    pilot.verify_private(path.lstat(), 0o700, stat.S_ISDIR)
    recording = sample["recording_mbid"]
    pilot.write_private_json(path / "selection.json", sample)
    pilot.write_private_json(path / "baseline.json", {recording: baseline})
    row, stop = None, None
    with pilot.private_output(path / "requests.jsonl", text=True) as journal:
        def append(event):
            journal.write(pilot.canonical(event).decode() + "\n")
            journal.flush()
            os.fsync(journal.fileno())
        client = pilot.Client(LIMITS, agent, append, send=send)
        try:
            require_eligible(now(), not_before)
            if monotonic() - started > MAX_LOCAL_SECONDS - LIMITS["request_deadline_seconds"]:
                raise pilot.StopPilot("local time budget reached before request")
            if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 >= previous.MAX_BYTES:
                raise pilot.StopPilot("peak RSS limit reached before request")
            row = {"requested_mbid": recording, "stratum": sample["stratum"], **client.lookup(recording)}
        except (Exception, KeyboardInterrupt) as exc:
            stop = str(exc) if isinstance(exc, pilot.StopPilot) else f"interrupted ({type(exc).__name__})"
    if row is not None:
        pilot.write_private_json(path / "projection.json", row)
    table = pilot.pa.Table.from_pylist([] if row is None else [{**row, **(row["metadata"] or {})}], schema=pilot.OUTPUT)
    with pilot.private_output(path / "metadata.parquet") as stream:
        pilot.pq.write_table(table, stream)
    files = sorted(path.iterdir())
    manifest = {
        "run_id": RUN_ID, "plan_sha256": PLAN_SHA, "runner_sha256": pilot.sha256(Path(__file__)),
        "hardened_client_sha256": previous.PILOT_SHA, "status": "stopped_after_one_attempt" if client.requests else "blocked_before_request",
        "not_before_utc": not_before.isoformat(), "finished_at_utc": pilot.utc_now(), "selected": 1,
        "http_attempts": client.requests, "http_statuses": dict(client.http_statuses),
        "stop_reason": stop, "successful_metadata": int(row is not None and row["metadata"] is not None),
        "outcome": row["outcome"] if row else "rejected" if client.requests else "unattempted",
        "elapsed_seconds": round(monotonic()-started, 2),
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "workspace_bytes_before_manifest": sum(f.stat().st_size for f in files),
        "file_sha256": {f.name: pilot.sha256(f) for f in files},
    }
    pilot.write_private_json(path / "manifest.json", manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight", action="store_true")
    mode.add_argument("--live", action="store_true")
    args = parser.parse_args()
    started = monotonic()
    os.umask(0o077)
    try:
        previous.lower_resource_limit(resource.RLIMIT_AS, previous.MAX_BYTES)
        # At most six owner-only files, each well below the 2 GiB workspace bound.
        previous.lower_resource_limit(resource.RLIMIT_FSIZE, 64 * 2**20)
        settings = pilot.config()
        root = pilot.private_root(Path(settings["private_directory"]).expanduser())
        sample, baseline, gate, free = verify_inputs(root)
        now = datetime.now(UTC)
        if args.preflight:
            print(json.dumps({"checked_at_utc": now.isoformat(), "not_before_utc": gate.isoformat(),
                              "cooldown_passed": now >= gate, "free_bytes": free,
                              "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                              "address_space_cap_bytes": resource.getrlimit(resource.RLIMIT_AS)[0],
                              "file_size_cap_bytes": resource.getrlimit(resource.RLIMIT_FSIZE)[0],
                              "plan_sha256": PLAN_SHA, "run_directory_exists": False}))
            return 0
        require_eligible(now, gate)
        outcome = execute(root / RUN_ID, sample, baseline, pilot.approved_agent(settings), gate, started=started)
        print(json.dumps(outcome, sort_keys=True))
        return int(outcome["stop_reason"] is not None)
    except (pilot.StopPilot, OSError) as exc:
        print(str(exc) if isinstance(exc, pilot.StopPilot) else type(exc).__name__, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

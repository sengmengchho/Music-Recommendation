"""Execute only the separately authorized, pinned ten-record continuation."""

import argparse
from collections import Counter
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

from scripts import acquire_musicbrainz_pilot as pilot

RUN_ID = "musicbrainz-api-continuation-v1"
ORIGINAL_ID = "musicbrainz-api-v1"
PLAN_SHA = "a1b45c3e1e2a986343deaf0f3ef9f6608948562f6b6b32909640822e2d3a7a34"
PILOT_SHA = "89d3a71f74a5d4d596e38a2cbe3a9952773d6698ab6445d574bf6b1caeb68011"
MAX_BYTES = 2 * 2**30
ORIGINAL_EVIDENCE = {
    "baseline.json": "0dd4697c252825c493692191299645a2d6dc6256779c72eef8023d44ee14acfe",
    "manifest.json": "815c12032393b73955a6a3a16eae6b82cd0a975add7766c2da4fe0f8c9d840bf",
    "metadata.parquet": "0744fcc842ce325aff6363bc869b34e0857c87768232852554cd4929a69baa3d",
    "requests.jsonl": "9781ab9c6afc5da7677da1b16821a53cefa71ae6a3b71f8bd373755618a30f0b",
    "selection.json": "f11014335ba7cf5fa3404c09f0fd069aa0170685b24122b446f89525d0f1e9f1",
}
LIMITS = {"keys": 10, "total_http_attempts": 20, "minimum_start_spacing_seconds": 2.0,
          "deadline_seconds": 12, "max_response_bytes": 131072, "transport_retries_per_key": 1,
          "redirects_followed": 0, "stop_on_exhausted_transport_retry": True,
          "stop_on_first_service_rejection_or_retry_after": True}
SETTINGS = {"request_cap": 20, "minimum_interval_seconds": 2.0, "request_deadline_seconds": 12,
            "max_response_bytes": 131072, "transport_retries": 1}


def pinned_plan(path):
    pilot.verify_private(path.lstat(), 0o600, stat.S_ISREG)
    payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != PLAN_SHA:
        raise pilot.StopPilot("approved continuation manifest SHA-256 mismatch")
    return json.loads(payload)


def verify_original(root):
    original = root / ORIGINAL_ID
    pilot.verify_private(original.lstat(), 0o700, stat.S_ISDIR)
    cache = original / "cache"
    pilot.verify_private(cache.lstat(), 0o700, stat.S_ISDIR)
    entries = list(cache.iterdir())
    if len(entries) != 1:
        raise pilot.StopPilot("original cache file count mismatch")
    evidence = {original / name: digest for name, digest in ORIGINAL_EVIDENCE.items()}
    evidence[entries[0]] = "783c3b66434341b19d836a1eaa48ff8f7b260d72cd06bb92d9166e8d7420cf87"
    if set(original.iterdir()) != {cache, *(original / name for name in ORIGINAL_EVIDENCE)}:
        raise pilot.StopPilot("original run inventory mismatch")
    for path, digest in evidence.items():
        pilot.verify_private(path.lstat(), 0o600, stat.S_ISREG)
        if pilot.sha256(path) != digest:
            raise pilot.StopPilot("original pilot evidence digest mismatch")


def validate_sample(plan, prior_selection, baseline):
    if (plan["run_id"] != RUN_ID or plan["prior_run_id"] != ORIGINAL_ID or plan["proposed_limits"] != LIMITS
            or plan["hardened_client_sha256"] != PILOT_SHA
            or plan["status"] != "prepared_pending_owner_authorization"):
        raise pilot.StopPilot("continuation plan differs from authorization")
    rows = plan["sample"]
    if len(rows) != 10 or len({row["recording_mbid"] for row in rows}) != 10:
        raise pilot.StopPilot("continuation sample must contain ten unique recordings")
    for number, row in enumerate(rows, 1):
        position = row["original_selection_position"]
        recording = row["recording_mbid"]
        prior_status = "http_503" if number == 1 else "unattempted"
        if (row["sample_id"] != f"C{number:02}" or row["prior_status"] != prior_status
                or not (position == 2 if number == 1 else 3 <= position <= len(prior_selection))
                or not pilot.mbid(recording) or recording not in baseline):
            raise pilot.StopPilot("continuation sample violates recorded eligibility or order")
        stratum, key, _ = prior_selection[position - 1]
        if key != "mbid:" + recording or stratum != row["stratum"]:
            raise pilot.StopPilot("continuation sample differs from the original training selection")
    return rows


def execute(path, rows, baseline, agent, *, send=pilot.transport, clock=monotonic, pause=pilot.sleep):
    start, started = pilot.utc_now(), clock()
    try:
        path.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise pilot.StopPilot("continuation directory already exists; no re-execution authorized") from exc
    pilot.verify_private(path.lstat(), 0o700, stat.S_ISDIR)
    cache = path / "cache"
    cache.mkdir(mode=0o700)
    pilot.verify_private(cache.lstat(), 0o700, stat.S_ISDIR)
    pilot.write_private_json(path / "selection.json", rows)
    pilot.write_private_json(path / "baseline.json", baseline)
    results, dispositions, stop = [], [], None
    with pilot.private_output(path / "requests.jsonl", text=True) as log:
        def journal(event):
            log.write(pilot.canonical(event).decode() + "\n")
            log.flush()
            os.fsync(log.fileno())

        client = pilot.Client(SETTINGS, agent, journal, send=send, clock=clock, pause=pause)
        for row in rows:
            disposition = {"sample_id": row["sample_id"], "attempts": 0, "outcome": "unattempted"}
            dispositions.append(disposition)
            if stop:
                continue
            before = client.requests
            try:
                recording = row["recording_mbid"]
                if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 >= MAX_BYTES:
                    raise pilot.StopPilot("peak RSS limit reached")
                observed = {"requested_mbid": recording, "stratum": row["stratum"], **client.lookup(recording)}
                pilot.write_private_json(cache / (row["sample_id"] + ".json"), observed)
                results.append(observed)
                disposition["outcome"] = observed["outcome"]
            except (KeyboardInterrupt, Exception) as exc:
                stop = str(exc) if isinstance(exc, pilot.StopPilot) else f"interrupted ({type(exc).__name__})"
                if client.requests > before:
                    disposition["outcome"] = "rejected"
            disposition["attempts"] = client.requests - before

    table = pilot.pa.Table.from_pylist([{**row, **(row["metadata"] or {})} for row in results], schema=pilot.OUTPUT)
    with pilot.private_output(path / "metadata.parquet") as stream:
        pilot.pq.write_table(table, stream)
    pilot.write_private_json(path / "dispositions.json", dispositions)
    files = [file for file in path.rglob("*") if file.is_file()]
    size = sum(file.stat().st_size for file in files)
    payload = {
        "run_id": RUN_ID, "plan_sha256": PLAN_SHA, "hardened_client_sha256": PILOT_SHA,
        "runner_sha256": pilot.sha256(Path(__file__)), "phase06_lock_sha256": pilot.LOCK,
        "status": "stopped" if stop else "completed_pending_adjudication", "stop_reason": stop,
        "started_at_utc": start, "finished_at_utc": pilot.utc_now(), "elapsed_seconds": round(clock()-started, 2),
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, "http_attempts": client.requests,
        "http_statuses": dict(client.http_statuses), "api_failures": dict(client.failures),
        "retry_attempts": sum(max(0, row["attempts"]-1) for row in dispositions),
        "outcomes": dict(Counter(row["outcome"] for row in dispositions)),
        "selected": len(rows), "projected_rows": len(results),
        "successful_metadata": sum(row["metadata"] is not None for row in results),
        "workspace_bytes_before_manifest": size,
        "file_sha256": {str(file.relative_to(path)): pilot.sha256(file) for file in sorted(files)},
        "coverage": pilot.summarize(rows, baseline, results),
    }
    pilot.write_private_json(path / "manifest.json", payload)
    return payload


def lower_resource_limit(kind, ceiling):
    soft, hard = resource.getrlimit(kind)
    bounded = min(value for value in (soft, hard, ceiling) if value != resource.RLIM_INFINITY)
    resource.setrlimit(kind, (bounded, hard))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    if not parser.parse_args().live:
        parser.error("the explicitly authorized live run requires --live")
    os.umask(0o077)
    try:
        lower_resource_limit(resource.RLIMIT_AS, MAX_BYTES)
        # At most ten cache records plus six fixed outputs. The per-file bound
        # keeps the aggregate below the workspace ceiling even if a write fails.
        lower_resource_limit(resource.RLIMIT_FSIZE, 64 * 2**20)
        settings = pilot.config()
        agent = pilot.approved_agent(settings)
        root = pilot.private_root(Path(settings["private_directory"]).expanduser())
        plans = root / "plans"
        pilot.verify_private(plans.lstat(), 0o700, stat.S_ISDIR)
        plan = pinned_plan(plans / (RUN_ID + ".json"))
        if pilot.sha256(Path(pilot.__file__)) != PILOT_SHA:
            raise pilot.StopPilot("hardened client digest mismatch")
        if pilot.sha256(ROOT / "reports/phase06_evaluation_lock.json") != pilot.LOCK:
            raise pilot.StopPilot("Phase 06 lock mismatch")
        verify_original(root)
        if any(ORIGINAL_EVIDENCE.get(name) != digest for name, digest in plan["source_sha256"].items()):
            raise pilot.StopPilot("pinned source fingerprints disagree")
        original = root / ORIGINAL_ID
        baseline = pilot.read_json(original / "baseline.json")
        rows = validate_sample(plan, pilot.read_json(original / "selection.json"), baseline)
        if shutil.disk_usage(root).free < 4 * 2**30:
            raise pilot.StopPilot("insufficient free space on the private WSL volume")
        result = execute(root / RUN_ID, rows, {r["recording_mbid"]: baseline[r["recording_mbid"]] for r in rows}, agent)
        verify_original(root)
        print(json.dumps(result, sort_keys=True))
        return int(result["status"] == "stopped")
    except (pilot.StopPilot, OSError) as exc:
        print(str(exc) if isinstance(exc, pilot.StopPilot) else type(exc).__name__, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Fail-closed preflight for the single Windows-scheduled C02 diagnostic."""

import argparse
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TASK = "MusicBrainz-C02-Diagnostic-V1"
PLAN_SHA = "cdb9534ae6db5a1aef90d6cf1e2888f85d50d711fc96919e5939e145019625a5"
RUNNER_SHA = "c090ac98284e2c09f97a12f8380eacf0b6fa2916bb12982c078d6ecedee6aa90"
FROZEN_CONTACT_SHA = "97bc199228b1512a7df3f891a060dc605687832dfd537c0ccc6ec99990f0ab4f"
NOT_BEFORE = datetime.fromisoformat("2026-12-13T01:43:41.858760+00:00")
START = datetime.fromisoformat("2026-12-13T01:43:42+00:00")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def private_path(path, mode, kind):
    info = path.lstat()
    if (path.resolve() != path or not kind(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != mode):
        raise ValueError("owner-only storage check failed")
    return path


def verify():
    if sys.version_info[:3] != (3, 12, 9) or Path.cwd() != ROOT:
        raise ValueError("wrong WSL interpreter or project directory")
    base = Path.home() / ".local/share/music_recommendation/phase06a/p06a2/musicbrainz"
    private_path(base, 0o700, stat.S_ISDIR)
    plans = private_path(base / "plans", 0o700, stat.S_ISDIR)
    auth = json.loads(private_path(plans / "musicbrainz-api-diagnostic-v1-schedule.json",
                                   0o600, stat.S_ISREG).read_bytes())
    plan_path = private_path(plans / "musicbrainz-api-diagnostic-v1.json", 0o600, stat.S_ISREG)
    plan_bytes = plan_path.read_bytes()
    if sha(plan_bytes) != PLAN_SHA or auth["plan_sha256"] != PLAN_SHA:
        raise ValueError("pinned authorization manifest changed")
    plan = json.loads(plan_bytes)
    run = base / plan["run_id"]
    if run.exists() or run.is_symlink():
        raise ValueError("a diagnostic run or previous attempt already exists")
    if (plan["sample"]["sample_id"] != "C02" or plan["status"] != "owner_authorized_after_cooldown"
            or auth["task_name"] != TASK or auth["state"] != "armed"
            or auth["scheduled_utc"] != START.isoformat()
            or plan["not_before_utc"] != NOT_BEFORE.isoformat()
            or auth["independent_adjudicator"] != "/root/reviewer: acknowledged"):
        raise ValueError("owner authorization or independent assignment failed verification")
    update = (ROOT / "UPDATE.md").read_bytes()
    tracking = (ROOT / "Tracking.md").read_bytes()
    if sha(update) != auth["update_sha256"] or sha(tracking) != auth["tracking_sha256"]:
        raise ValueError("project authorization record changed; revalidation required")
    match = re.search(rb"(?ms)^### U-0089 [^\r\n]+\r?\n(.*?)(?=^### |^## )", update)
    if (not match or sha(match[0]) != auth["u0089_entry_sha256"]
            or PLAN_SHA.encode() not in match[0] or b"acknowledged assignment" not in match[0]):
        raise ValueError("U-0089 scope or reviewer evidence failed verification")
    runner = ROOT / "scripts/acquire_musicbrainz_diagnostic.py"
    if sha(runner.read_bytes()) != RUNNER_SHA or auth["runner_sha256"] != RUNNER_SHA:
        raise ValueError("approved diagnostic runner changed")
    contact = auth["approved_user_agent_contact"]
    if sha(contact.encode("ascii")) != FROZEN_CONTACT_SHA:
        raise ValueError("owner-approved contact changed")
    return runner, contact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only", action="store_true")
    mode.add_argument("--scheduled", action="store_true")
    parser.add_argument("--windows-start-utc")
    args = parser.parse_args()
    if args.scheduled != bool(args.windows_start_utc):
        parser.error("only scheduled mode requires the Windows launch timestamp")
    try:
        runner, contact = verify()
        now = datetime.now(UTC)
        env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1",
                   ARROW_DEFAULT_MEMORY_POOL="system", MUSICBRAINZ_PILOT_CONTACT=contact)
        if args.verify_only:
            mode_arg = "--preflight"
        else:
            # The Windows wrapper gates task start to the exact scheduled second.
            # This additional bound allows WSL startup only for that launch.
            windows_start = datetime.fromisoformat(args.windows_start_utc)
            if (windows_start.utcoffset() != timedelta(0)
                    or not START <= windows_start < START + timedelta(seconds=1)
                    or now < NOT_BEFORE or not 0 <= (now - windows_start).total_seconds() < 15):
                raise ValueError("live launch is outside the one-time scheduled window")
            mode_arg = "--live"
        return subprocess.run([sys.executable, "-B", str(runner.relative_to(ROOT)), mode_arg],
                              env=env, cwd=ROOT, timeout=60).returncode
    except (KeyError, ValueError, OSError, subprocess.TimeoutExpired):
        print("C02 scheduled preflight failed or timed out; no continuation will run.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

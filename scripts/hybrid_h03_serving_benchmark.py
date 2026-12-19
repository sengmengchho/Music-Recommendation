"""H03 serving benchmark supervisor with historical workload reconciliation."""

import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import platform
import selectors
import signal
import stat
import subprocess
import sys
from time import monotonic, perf_counter_ns

import numpy as np

from scripts.hybrid_h01 import check_private, guard_historical_test
from scripts.hybrid_h02_serving_benchmark import (
    Limits, cold_summary, flatten_preflight, matched, resource_comparisons, rss, stop_process, summaries,
)
from scripts.hybrid_h02_serving_worker import write_private
from scripts.verify_phase06 import verify_deployment, verify_environment
from src.config import PROJECT_ROOT
from src.evaluation.hybrid_h02_serving import scenario_schedule
from src.preprocessing.clean import sha256
from src.preprocessing.finalize import read_json


CONFIG = PROJECT_ROOT / "configs/hybrid_h03_serving_benchmark.json"
REGISTERED_SHA = "b5d1b3bd1375dd1cdd5cb56a955e67b552f1e2083a52eb795e7e58a71a4f7d13"
PINS = PROJECT_ROOT / "configs/hybrid_h03_serving_execution_pins.json"
REVIEW = PROJECT_ROOT / "reports/phase06a/hybrid_h03_serving_benchmark_review.md"


def run_worker(parent, root, fixtures, limit, arm, scenario, block):
    output = root / f"{scenario}-{block:02d}-{arm}.json"
    args = [sys.executable, "-B", "-m", "scripts.hybrid_h03_serving_worker", "--config", str(CONFIG),
            "--model-root", str(parent), "--output", str(output), "--arm", str(arm), "--scenario", scenario,
            "--block", str(block)]
    if fixtures is not None:
        args += ["--fixtures", str(fixtures)]
    args += ["--spawn-ns", str(perf_counter_ns())]
    process = subprocess.Popen(args, cwd=PROJECT_ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               start_new_session=True)
    age, log, samples = 0, bytearray(), []
    measuring, buffer = False, b""
    coordinator_peak = peak = 0
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while True:
                for key, _ in selector.select(timeout=.12):
                    fragment = os.read(key.fileobj.fileno(), 8192)
                    if not fragment:
                        selector.unregister(key.fileobj)
                        continue
                    log.extend(fragment)
                    buffer += fragment
                    while b"\n" in buffer:
                        line, buffer = buffer.split(b"\n", 1)
                        if b'"phase": "measurement_begin"' in line:
                            measuring = True
                        elif b'"phase": "measurement_end"' in line:
                            measuring = False
                current_parent = rss(os.getpid())
                current = current_parent + rss(process.pid)
                coordinator_peak = max(coordinator_peak, current_parent)
                peak = max(peak, current)
                if measuring and process.poll() is None:
                    samples.append(current)
                age += 1
                if age % 8 == 0:
                    limit.check(peak)
                elif peak * 1024 > limit.cap:
                    limit.check(peak)
                if process.poll() is not None and not selector.get_map():
                    break
        if process.returncode != 0:
            error = root / f"{scenario}-{block:02d}-{arm}.error.json"
            write_private(error, {"exit": process.returncode, "log": log.decode(errors="replace")[-10000:]})
            raise RuntimeError(f"Service process failed in {scenario}, arm {arm}, block {block}")
        if (output.resolve() != output or output.stat().st_uid != os.getuid()
                or stat.S_IMODE(output.stat().st_mode) != 0o600):
            raise PermissionError("Service output must be a private regular file")
        data = read_json(output)
        peak = max(peak, coordinator_peak + data["service_high_water_kib"])
        limit.check(peak)
        steady = samples
        source = "coordinator_tree_polling"
        if not steady and "measurement_boundary_service_rss_kib" in data:
            # Cache-only waves can finish between coordinator ticks.
            steady = [value + current_parent for value in data["measurement_boundary_service_rss_kib"]]
            source = "service_boundary_plus_coordinator"
        info = {"peak_tree_rss_kib": peak, "measurement_rss_samples": len(steady),
                "steady_rss_source": source if steady else None,
                "steady_tree_rss_median_kib": float(np.median(steady)) if steady else None,
                "steady_tree_rss_mean_kib": float(np.mean(steady)) if steady else None}
        write_private(root / f"{scenario}-{block:02d}-{arm}.rss.json", info)
        return data, info
    finally:
        stop_process(process)
        process.stdout.close()


def measure(spec, parent, root, limit, fixture_path, expected_env, historical):
    summaries_by, cold = defaultdict(list), defaultdict(list)
    pending = {}
    schedule = list(scenario_schedule(spec))
    for step, (arm, name, block) in enumerate(schedule, 1):
        data, memory = run_worker(parent, root, fixture_path, limit, arm, name, block)
        matched(data, expected_env, ("affinity", "pools", "arrow_version"))
        count = 1 if name == "cold_start" else spec["measured_per_restart"]
        if data["count"] != count or data["errors"] or data["incomplete"]:
            raise ValueError("Registered full sample count was not completed")
        matched(data, historical["results"][name]["256"][block],
                ("sequence_sha256", "warmup_sha256", "protocol_counts", "count"))
        key = name, block
        if key in pending:
            matched(data, pending.pop(key), ("sequence_sha256", "warmup_sha256", "protocol_counts", "count"))
        else:
            pending[key] = data
        summaries_by[(name, arm)].append(summaries(data, memory, spec))
        if name == "cold_start":
            cold[arm].append(data)
        progress = root / f"status-{step:03d}.json"
        write_private(progress, {"completed_processes": step, "scenario": name, "arm": arm, "block": block,
                                 "measured_count": count, "elapsed_seconds": round(monotonic() - limit.start, 2)})
        stage = "observation" if name == "cold_start" else "restart"
        print(f"{step}/{len(schedule)} complete: {name}, {stage} {block + 1}, arm {arm}", flush=True)
    if pending:
        raise ValueError("Unpaired benchmark scenario")
    values = resource_comparisons(summaries_by, spec)
    return {
        "status": "complete", "results": {name: {str(arm): summaries_by[(name, arm)] for arm in spec["arms"]}
                                          for name in (*spec["scenarios"], "cold_start")},
        "cold": {str(arm): cold_summary(cold[arm], spec) for arm in spec["arms"]},
        "comparisons": values, "passes": all(x["passed"] for x in values),
        "measurement_count": sum(row["count"] for rows in summaries_by.values() for row in rows),
        "environment": expected_env,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-mount", type=Path, required=True)
    parser.add_argument("--windows-free-bytes", type=int, required=True)
    gate = parser.add_mutually_exclusive_group(required=True)
    gate.add_argument("--preflight", action="store_true")
    gate.add_argument("--review-sha")
    args = parser.parse_args()
    sys.addaudithook(guard_historical_test)
    if sha256(CONFIG) != REGISTERED_SHA:
        raise ValueError("Registered serving configuration changed")
    spec = read_json(CONFIG)
    if any(sha256(PROJECT_ROOT / f) != pin for f, pin in spec["public_pins"].items()):
        raise ValueError("A frozen or historical fingerprint differs from the H03 registry")
    pins = read_json(PINS)
    pin_sha = sha256(PINS)
    if pins["registered_sha256"] != REGISTERED_SHA or any(
        sha256(PROJECT_ROOT / f) != pin for f, pin in pins["code_sha256"].items()
    ):
        raise ValueError("Serving implementation or reviewed helper fingerprint changed")
    parent = Path(spec["paths"]["private_parent"]).expanduser()
    check_private(parent)
    path = parent / spec["paths"]["preflight" if args.preflight else "full"]
    if path.exists() or path.is_symlink():
        raise ValueError("Preserve the earlier run and refuse a duplicate benchmark launch")
    historical = read_json(PROJECT_ROOT / "reports/phase06a/hybrid_h02_serving_benchmark_results.json")
    historical_fixtures = parent / "p06a4-h02-serving-preflight-v1/fixtures.json"
    check_private(historical_fixtures.parent)
    if (historical_fixtures.resolve() != historical_fixtures
            or historical_fixtures.stat().st_uid != os.getuid()
            or stat.S_IMODE(historical_fixtures.stat().st_mode) != 0o600
            or sha256(historical_fixtures) != spec["historical_fixture_sha256"]):
        raise ValueError("Preserved H02 fixture evidence differs")
    preflight_path = parent / spec["paths"]["preflight"]
    if not args.preflight:
        check_private(preflight_path)
        review = REVIEW.read_text()
        if sha256(REVIEW) != args.review_sha or "**Serving preflight gate** — cleared." not in review:
            raise PermissionError("Cleared independent benchmark preflight not verified")
        preflight_summary = preflight_path / "preflight-summary.json"
        if sha256(preflight_summary) not in review or pin_sha not in review:
            raise ValueError("Preflight summary differs from the recorded review evidence")
        record = read_json(preflight_summary)
        fixture_path = preflight_path / "fixtures.json"
        if (sha256(fixture_path) != record["fixtures_sha256"]
                or record["registered_sha256"] != REGISTERED_SHA
                or record["execution_manifest_sha256"] != pin_sha
                or not record["historical_control_fixtures_matched"] or not record["resource_feasible"]):
            raise ValueError("Preflight workload or resource evidence changed")
    path.mkdir(mode=0o700)
    check_private(path)
    start = monotonic()
    try:
        limit = Limits(spec["limits"], path, args.host_mount, args.windows_free_bytes, args.preflight)
        verify_environment()
        model, deployment = verify_deployment()
        if (sha256(model / "deployment-v1/manifest.json") != spec["model_deployment_sha256"]
                or deployment["configuration"] != spec["frozen_policy"]):
            raise ValueError("Frozen serving configuration differs")
        env = dict(python=platform.python_version(), system=platform.release(),
                   host_volume_mount=str(args.host_mount), logical_cpu=os.cpu_count())
        cpu = Path("/proc/cpuinfo").read_text().splitlines()
        env["cpu_model"] = next((x.split(":", 1)[1].strip() for x in cpu if x.startswith("model name")), "unknown")
        env["numpy"] = np.__version__
        size = sum(deployment["dependency_bytes"].values())
        if args.preflight:
            records, memory = zip(*(run_worker(model, path, None, limit, arm, "preflight", 0)
                                    for arm in spec["arms"]), strict=True)
            fixtures, estimate = flatten_preflight(records, spec)
            if fixtures["minmax256"] != read_json(historical_fixtures)["256"]:
                raise ValueError("H03 control fixtures or outputs differ from the preserved H02 256 reference")
            pools = {k: records[0][k] for k in ("affinity", "pools", "arrow_version")}
            write_private(path / "fixtures.json", fixtures)
            result = {"registered_sha256": REGISTERED_SHA, "fixtures_sha256": sha256(path / "fixtures.json"),
                      "execution_manifest_sha256": pin_sha, "historical_control_fixtures_matched": True,
                      "resource_feasible": estimate < spec["limits"]["seconds"],
                      "projected_seconds": estimate, "paired_scenarios": len(records[0]["scenarios"]),
                      "preflight_peak_tree_rss_kib": max(r["peak_tree_rss_kib"] for r in memory),
                      "environment": env | pools, "referenced_artifact_bytes": size,
                      "resource_readout": limit.evidence()}
            write_private(path / "preflight-summary.json", result)
            print(json.dumps(result), flush=True)
            if not result["resource_feasible"]:
                raise RuntimeError("Bounded preflight estimates exceed the registered total runtime")
        else:
            for field, value in env.items():
                if record["environment"][field] != value:
                    raise RuntimeError("Serving environment changed after preflight")
            result = measure(spec, model, path, limit, fixture_path, record["environment"], historical)
            result.update(execution_manifest_sha256=pin_sha, historical_request_digests_matched=True)
            result.update(registration_sha256=REGISTERED_SHA, preflight_sha256=sha256(preflight_path / "preflight-summary.json"),
                          fixtures_sha256=record["fixtures_sha256"], artifact_bytes=size, resources=limit.evidence())
            write_private(path / "aggregate.json", result)
            print(f"Serving aggregate SHA-256 {sha256(path / 'aggregate.json')}", flush=True)
        signal.alarm(0)
    except BaseException as e:
        signal.alarm(0)
        write_private(path / "incomplete.json", {"status": "incomplete", "reason": type(e).__name__,
                                                "elapsed_seconds": round(monotonic() - start, 3)})
        raise


if __name__ == "__main__":
    main()

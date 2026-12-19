"""Supervisor for the registered serving-only benchmark; one service at a time."""

import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import platform
import resource
import selectors
import shutil
import signal
import stat
import subprocess
import sys
from time import monotonic, perf_counter_ns

import numpy as np

from scripts.hybrid_h01 import check_private, guard_historical_test, meminfo, swap_out
from scripts.hybrid_h02_serving_worker import write_private
from scripts.verify_phase06 import verify_deployment, verify_environment
from src.config import PROJECT_ROOT
from src.evaluation.hybrid_h02_serving import latency_ms, scenario_schedule
from src.preprocessing.clean import sha256
from src.preprocessing.finalize import read_json


CONFIG = PROJECT_ROOT / "configs/hybrid_h02_serving_benchmark.json"
REGISTERED_SHA = "80fcb8519830ccc78fb7c06b784ce81599c6d6dac662214ff01ed08bfdcb12b2"
REVIEW = PROJECT_ROOT / "reports/phase06a/hybrid_h02_serving_benchmark_review.md"


def rss(pid):
    path = Path(f"/proc/{pid}/status")
    try:
        return next((int(line.split()[1]) for line in path.read_text().splitlines()
                     if line.startswith("VmRSS:")), 0)
    except FileNotFoundError:
        return 0


def terminated(signum, frame):
    raise RuntimeError("Serving supervisor stopped by operating-system deadline or signal")


class Limits:
    def __init__(self, spec, root, host_mount, windows_free_bytes, bounded):
        self.start, self.swap_start = monotonic(), swap_out()
        self.spec, self.root, self.host = spec, root, host_mount
        self.mem = meminfo("MemAvailable")
        self.cap = min(spec["rss_bytes"], self.mem // 2)
        self.seconds = min(300, spec["seconds"]) if bounded else spec["seconds"]
        self.launch_wsl_free = shutil.disk_usage(root).free
        self.launch_windows_free = windows_free_bytes
        if windows_free_bytes < spec["free_bytes"]:
            raise RuntimeError("Insufficient actual Windows hosting volume free space")
        resource.setrlimit(resource.RLIMIT_FSIZE, (spec["scratch_bytes"], spec["scratch_bytes"]))
        signal.signal(signal.SIGTERM, terminated)
        signal.signal(signal.SIGALRM, terminated)
        signal.alarm(self.seconds)
        self.check(0)

    def check(self, tree_rss_kib):
        if monotonic() - self.start >= self.seconds:
            raise TimeoutError("Registered serving wall-time ceiling reached")
        if tree_rss_kib * 1024 > self.cap:
            raise RuntimeError("Registered process-tree RSS ceiling exceeded")
        if swap_out() != self.swap_start:
            raise RuntimeError("WSL swap-out increased")
        if min(shutil.disk_usage(self.root).free, shutil.disk_usage(self.host).free) < self.spec["free_bytes"]:
            raise RuntimeError("Registered WSL or Windows backing-volume free-space floor breached")
        if sum(p.stat().st_size for p in self.root.iterdir() if p.is_file()) > self.spec["scratch_bytes"]:
            raise RuntimeError("Registered private scratch ceiling exceeded")

    def evidence(self):
        return {
            "elapsed_seconds": round(monotonic() - self.start, 3), "rss_limit_bytes": self.cap,
            "launch_wsl_memory_available_bytes": self.mem, "launch_wsl_free_bytes": self.launch_wsl_free,
            "launch_windows_free_bytes": self.launch_windows_free, "swap_out_pages_delta": swap_out() - self.swap_start,
            "private_storage_bytes": sum(p.stat().st_size for p in self.root.iterdir() if p.is_file()),
        }


def stop_process(process):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=5)
    if Path(f"/proc/{process.pid}").exists():
        raise RuntimeError("Service process did not disappear after reap")


def run_worker(parent, root, fixtures, limit, arm, scenario, block):
    output = root / f"{scenario}-{block:02d}-{arm}.json"
    args = [sys.executable, "-B", "-m", "scripts.hybrid_h02_serving_worker", "--config", str(CONFIG),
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
        if output.resolve() != output or stat.S_IMODE(output.stat().st_mode) != 0o600:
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


def matched(left, right, fields):
    if any(left[key] != right[key] for key in fields):
        raise ValueError("Paired benchmark workload or environment drifted")


def flatten_preflight(records, spec):
    a, b = records
    matched(a["fixtures"], b["fixtures"], ("warm",))
    matched(a, b, ("affinity", "pools", "arrow_version"))
    for left, right in zip(a["scenarios"], b["scenarios"], strict=True):
        matched(left, right, ("scenario", "sequence_sha256", "warmup_sha256", "protocol_counts"))
    # Bound the projected full runtime before authorizing any measured production-size block.
    rough = sum(sum(x["wall_ns"] * (spec["measured_per_restart"] / x["count"])
                    for x in arm["scenarios"] if x["scenario"] != "cold_start")
                * spec["restarts"] + (arm["load_ns"] * (len(spec["scenarios"]) * spec["restarts"]
                                                         + spec["cold_observations"]))
                for arm in (a, b)) / 1e9
    return {str(x["arm"]): x["fixtures"] for x in records}, round(rough, 3)


def summaries(data, memory, spec):
    per_mode = {}
    for mode in spec["protocols"]:
        durations = [row[1] for row in data["samples"] if row[0] == mode]
        per_mode[mode] = latency_ms(durations, data["scenario"] != "cold_start")
        if durations:
            per_mode[mode]["throughput_contribution_per_second"] = len(durations) / (data["wall_ns"] / 1e9)
    keep = ("arm", "block", "scenario", "count", "planned", "incomplete", "errors",
            "load_ns", "startup_ns", "cache_entries", "cache_payload_bytes", "cache_shallow_container_bytes",
            "cache_hits", "cache_misses", "sequence_sha256", "warmup_sha256", "protocol_counts")
    out = {k: data[k] for k in keep}
    out["overall_throughput_per_second"] = data["count"] / (data["wall_ns"] / 1e9)
    out["latency"] = per_mode
    return out | memory


def cold_summary(rows, spec):
    out = {"launch_to_ready_ms": latency_ms([r["startup_ns"] for r in rows], False),
           "load_ms": latency_ms([r["load_ns"] for r in rows], False),
           "pooled_first_request_ms": latency_ms([r["samples"][0][1] for r in rows], False)}
    for mode in spec["protocols"]:
        out[mode] = latency_ms([r["samples"][0][1] for r in rows if r["samples"][0][0] == mode], False)
    return out


def resource_comparisons(summaries_by, spec):
    values = []
    for name in (*spec["scenarios"], "cold_start"):
        a, b = (summaries_by[(name, arm)] for arm in spec["arms"])
        peaks = [max(row["peak_tree_rss_kib"] for row in arm) for arm in (a, b)]
        if peaks[0] <= 0:
            raise ValueError("Control process-tree RSS is missing or invalid")
        values.append(dict(scenario=name, metric="max_restart_peak_tree_rss_kib", control=peaks[0],
                           candidate=peaks[1], change=peaks[1] / peaks[0] - 1,
                           passed=peaks[1] * 100 <= peaks[0] * 110))
        if name.startswith("warm_uncached"):
            for mode in spec["protocols"]:
                p95 = [float(np.median([row["latency"][mode]["p95"] for row in arm])) for arm in (a, b)]
                if p95[0] <= 0:
                    raise ValueError("Control p95 is missing or invalid")
                values.append(dict(scenario=name, protocol=mode, metric="median_restart_p95_ms",
                                   control=p95[0], candidate=p95[1], change=p95[1] / p95[0] - 1,
                                   passed=p95[1] <= p95[0] * 1.10))
    return values


def measure(spec, parent, root, limit, fixture_path, expected_env):
    summaries_by, cold = defaultdict(list), defaultdict(list)
    pending = {}
    schedule = list(scenario_schedule(spec))
    for step, (arm, name, block) in enumerate(schedule, 1):
        data, memory = run_worker(parent, root, fixture_path, limit, arm, name, block)
        matched(data, expected_env, ("affinity", "pools", "arrow_version"))
        count = 1 if name == "cold_start" else spec["measured_per_restart"]
        if data["count"] != count or data["errors"] or data["incomplete"]:
            raise ValueError("Registered full sample count was not completed")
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
        print(f"{step}/{len(schedule)} complete: {name}, {stage} {block + 1}, head {arm}", flush=True)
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
        raise ValueError("Frozen or H02 input fingerprint differs from the registry")
    parent = Path(spec["paths"]["private_parent"]).expanduser()
    check_private(parent)
    path = parent / spec["paths"]["preflight" if args.preflight else "full"]
    if path.exists() or path.is_symlink():
        raise ValueError("Preserve the earlier run and refuse a duplicate benchmark launch")
    preflight_path = parent / spec["paths"]["preflight"]
    if not args.preflight:
        check_private(preflight_path)
        review = REVIEW.read_text()
        if sha256(REVIEW) != args.review_sha or "**Serving preflight gate** — cleared." not in review:
            raise PermissionError("Cleared independent benchmark preflight not verified")
        preflight_summary = preflight_path / "preflight-summary.json"
        if sha256(preflight_summary) not in review:
            raise ValueError("Preflight summary differs from the recorded review evidence")
        record = read_json(preflight_summary)
        fixture_path = preflight_path / "fixtures.json"
        if (sha256(fixture_path) != record["fixtures_sha256"]
                or record["registered_sha256"] != REGISTERED_SHA or not record["resource_feasible"]):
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
            pools = {k: records[0][k] for k in ("affinity", "pools", "arrow_version")}
            write_private(path / "fixtures.json", fixtures)
            result = {"registered_sha256": REGISTERED_SHA, "fixtures_sha256": sha256(path / "fixtures.json"),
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
            result = measure(spec, model, path, limit, fixture_path, record["environment"])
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

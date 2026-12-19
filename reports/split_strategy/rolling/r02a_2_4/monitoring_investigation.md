# R02-A.2.4 | Monitoring interval investigation

19 December 2026 · Codex builder investigation · Artificial workloads only

**D — cause inconclusive. NO-GO for advancing the rolling experiment.** The original failure establishes a supervisor sampling gap above 100 ms. None of the six diagnostics reproduced it. Keep R023-01 open. The full historical replay remains incomplete.

[Prospective registry](diagnostic_registry.md) · [Measured results](diagnostic_results.json) · [Execution transcript](execution.txt) · [Decision proposal](correction_proposal.md) · [Diagnostic source](../../../../experiments/rolling_r02a_2_4/probe.py)

## Historical evidence

[Stop trace](../r02a_2_3/regression_stop.txt) · [Original results](../r02a_2_3/results.json) · [Cleanup evidence](../r02a_2_3/integrity.txt) · [Guard](../../../../experiments/rolling_r02a/guard.py) · [Runner](../../../../experiments/rolling_r02a/runner.py)

- The 46th and final completed check was `spent release False` at runner.py:186. Its 3,143,388 ns timing is a completion-to-completion interval. It does not measure the monitor gap. The next unverified check was `selection from suffix denied False`. Nine named outcomes and four fresh fingerprints remain unverified.
- At runner.py:211,188 the first, unmodified synthetic sequence had dispatched the artificial evaluation stage. In guard.py:170–188 a nonblocking stdout read and wait4 poll preceded the failing call at line 184. The poll had not returned a reaped worker. This cannot establish which operation the worker was performing.
- The supervisor's guard.py:93–97 reads monotonic time, calculates elapsed time from the previous sample start, updates last and the in-memory maximum, then raises for a gap above 100 ms. The failed attempt never reached that sample's CPU, RSS, swap, disk or sample-count update. **Exact gap, timestamps, previous sample state, worker progress and next telemetry state are UNVERIFIED.** No subsequent normal sample was recorded. The check identifies a late supervisor observation. It cannot distinguish slower prior telemetry, a scheduling delay, a slow launch or intervening work. A slow worker alone would not suspend independent polling.
- The guard's finally block at lines 192–208 attempts group termination and reaping. No replacement cleanup exception appears. The prior receipt records CLEAN and verified absent run directories and a 0600 failure marker. Handled cleanup is supported. There is no separate per-process exit trace establishing exact shutdown timings.

## Isolation comparison

[Older launcher](../../../../experiments/rolling_r02a_2_1/isolate.sh) · [Later launcher](../../../../experiments/rolling_r02a_2_3/isolate.sh) · [Later startup hook](../../../../experiments/rolling_r02a_2_3/sitecustomize.py)

| Area | Confirmed behavior | Relevance to the failed interval |
|---|---|---|
| Scheduling | Both probes bind to the lowest available CPU (lines 38 and 82 respectively). runner.py:206 repeats this. The worker inherits affinity. No priority adjustment was found. | Competition or a guest pause is plausible. No historical scheduler trace. |
| Namespaces | Both use Bubblewrap private user, PID, network, IPC and UTS namespaces, dropped capabilities, read-only project and runtime inputs, scratch and the same network filter. | No documented namespace change explaining the gap. |
| Startup and dependencies | The newer package adds a host FD inventory, Linux descriptor and seal checks at interpreter startup, a temporary archive, WSL extraction and runtime checksums. The older one mounts the installed packages directly. | Bulk staging precedes the timed sequence. Additional worker bootstrap work can contend for CPU. Different storage may also change import costs in either direction. |
| Lease and cleanup | The new lease is passed via --sync-fd 8. Directory checks and lease handling surround the sandbox. | No new per-sample lease check was found. |
| Instrumentation | Later sitecustomize.py:100–127 installs a startup profiler which removes itself at runner.main and observes only ok and expect returns. | Callback work is outside the guard's monitoring loop. No named completion is recorded between dispatch and failure. Indirect effects remain possible. |
| Telemetry | Both use the same pinned guard. It reads /proc, enumerates children and scratch and calls disk_usage on WSL and the Windows telemetry mount. A no-output iteration sleeps 8 ms. | Time in the preceding sample, blocking filesystem calls and sleep overshoot all count toward the next gap. No per-operation breakdown survived the incident. |

## Registered execution and outcomes

The [launch manifest](../../../../experiments/rolling_r02a_2_4/launch.sha256) was hashed before execution. Command from project root on PowerShell with WSL Ubuntu and isolated Python 3.12.9 follows for audit only. The authorized single series is spent.

```powershell
& ./experiments/rolling_r02a_2_4/isolated.ps1 -Sha256 55b4037fe446b735ce43c9ca3d144ded8913e08c8854d38a5657e9a6acf9dc75
```

Exit 0. Whole launch including staging and cleanup took 118.623 seconds against 900 seconds. Six executions, zero retries, no failed or unattempted cases. All 6,382 intervals completed. The harness called the unchanged monitor at every sample and retained its own start-to-start timestamps. Each case used a fresh namespace. No original suite, synthetic model fit or private inputs were involved.

| Case | Samples | Median ms | p95 ms | p99 ms | Max ms | >100 ms | CPU s | Wall s | Peak RSS MiB | Worker | Cleanup |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| idle | 884 | 9.001 | 9.452 | 9.843 | 14.377 | 0 | 0.516 | 8.004 | 31.87 | none | pass |
| cpu | 844 | 8.948 | 13.207 | 13.601 | 15.058 | 0 | 7.971 | 8.011 | 61.09 | cancelled, group reaped | pass |
| io | 675 | 11.753 | 12.692 | 14.544 | 22.162 | 0 | 0.537 | 8.014 | 31.87 | none | pass |
| plain | 882 | 9.033 | 9.479 | 9.898 | 17.752 | 0 | 0.523 | 8.008 | 31.87 | none | pass |
| instrumented | 884 | 9.016 | 9.494 | 9.752 | 10.231 | 0 | 0.533 | 8.006 | 33.74 | none | pass |
| scheduler | 2213 | 8.989 | 9.419 | 9.760 | 14.674 | 0 | 1.263 | 20.007 | 31.87 | none | pass |

CPU is supervisor plus reaped child time. RSS is the peak recorded by the original monitor. Separate process high-water marks and the context around each maximum are in the JSON. The 8 ms sleep target includes additional work between consecutive sample starts. Cleanup passed all six inner directory and outer scratch checks. The run directory was verified absent after exit.

### What the diagnostic differences show

- The CPU case raised total supervisor runnable wait from 5.17 ms idle to 475.58 ms over eight seconds. Its p95 was 13.207 ms. The runqueue total is cumulative. It cannot be read as a single stall. The CPU worker was intentionally cancelled and reaped.
- The I/O case produced the maximum 22.162 ms and a median 2.752 ms above idle across 673 writes. That is evidence of additional time in this artificial workload. The previous guard body at that maximum took 0.809 ms. Without direct operation spans the rest cannot be assigned to one syscall. The historical polling loop did not perform this fixture workload.
- The plain and instrumented p95 values differed by about 0.015 ms. The latter executed 28,224 callbacks. The instrumented maximum was smaller, which does not establish an improvement. There was one run per case, fixed order, different iteration counts and no randomization. These short probes cannot exclude a rare effect.
- The passive 20-second case accumulated 14.02 ms of guest runnable wait. Its maximum sleep overshoot was 1.63 ms. Windows scheduling and time when the VM was not running were not independently measured. There is insufficient evidence for a host-instability finding.

The harness adds its own small measurement overhead. No case combines all historical numerical imports, shared CPU pressure, file operations and evaluation traffic. Correlated samples within a single run are not independent reliability trials.

## Integrity and scope

After execution the 37-file [historical inventory](../../../../experiments/rolling_r02a_2_4/historical.sha256) matched byte-for-byte, as did the R02-A.2.3 18-entry manifest, earlier 8-entry remediation and all 87 public list entries including the 86 original pins. R02-A.2.3 SHA-256 remained `246635871ac82785f1408f4334eb6a5ebaf913347e11b32ac7916e5d99592e0a`. No old source, result, configuration or failure record was edited. The nine missing checks and four deterministic comparisons cannot be recovered from these diagnostics. No independent review or owner approval is implied.

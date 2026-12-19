# R02-A.2.4 | Prospective diagnostic registry

Registered 2026-12-19 before diagnostic execution. One launch only, six ordered cases, one execution each in a fresh isolated process. No repeats, replacement cases, private inputs or automatic recovery runs. No execution of runner.main. The launch manifest binds this file, the diagnostic harness, the historical public inventory and the R02-A.2.3 runtime and isolation pins. Trusted R02-A.2.3 SHA-256 `246635871ac82785f1408f4334eb6a5ebaf913347e11b32ac7916e5d99592e0a`.

| Order | Case | Target duration | Artificial workload |
|---|---|---:|---|
| 1 | idle | 8 s | Supervisor alone, 8 ms sleep before each sample |
| 2 | cpu | 8 s | Original stress CPU loop on one sealed worker, same core. Cancel and reap at target. |
| 3 | io | 8 s | Supervisor overwrites, flushes and fsyncs one 4 KiB scratch fixture before each sleep. At most 1,024 writes. |
| 4 | plain | 8 s | 32 successful artificial runner.ok calls per cycle, separate harness with no completion observer |
| 5 | instrumented | 8 s | Same calls and sleep with equivalent profile setup and local PY_RETURN observation. Observer removed from startup profiling at loop entry. |
| 6 | scheduler | 20 s | Longer passive sleep and scheduling observation without a worker, no host load injection |

All cases collect Linux /proc/self/schedstat runnable wait, involuntary context switches, supervisor and child CPU, monitor sample-body times and sampled RSS. The fifth case uses the original callback pattern at a deliberately higher event density. Neither condition changes registered source. Host scheduling outside the guest is unobserved.

## Limits and decisions

15 minutes absolute budget including staging. Subtract staging time from a 840-second WSL timeout with 5-second kill grace and skip launch if fewer than 120 seconds remain. Per-case monitored limits of 35 s wall, 32 CPU seconds and 1 MiB synthetic scratch, plus the original RSS limit of min(2 GiB, half available), ≥4 GiB launch memory, ≥8 GiB free on both volumes and zero new swap-out. One pinned CPU, one worker maximum, one numerical thread. Outer public staging is separate. No model work. Use the verified isolated launcher design, original sentinel, secrets-free environment and sealed worker. Preserve guard.Monitor.sample unchanged. Abort the case and all remaining cases on any violation including a sample interval strictly above 100 ms. Record failures and unattempted cases. Never change the bound.

Intervals use consecutive original sample start timestamps, including initialization from Monitor.last, end checks and a failing attempt if present. Linear interpolated percentiles. Report attempts and completed samples separately. Time is per measured case from scratch creation through cleanup. Peak RSS is the original guard's sampled supervisor plus worker estimate. Report process high-water separately. Context columns are gap ms, guard-body ms, cumulative guest runqueue ns, cumulative supervisor CPU ns, completed count, running RSS peak bytes and swap delta. Guest runqueue readings follow sample work and are approximate contextual signals.

A requires a directly evidenced implementation fault, B requires scheduling evidence explaining a breach, C requires direct linkage to instrumented or I/O work. Otherwise choose D. A single ordered series is diagnostic only. Differences below the threshold do not identify the historical cause or establish reliability. No advancement or correction is authorized.

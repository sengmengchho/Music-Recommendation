# P06A4-H02 serving benchmark review

## Bounded builder preflight

The benchmark used training-index fixtures and a synthetic unknown request. It read no validation rows or test evidence and ran no ranking-quality metrics. The P06A4-H02 quality report and original candidate fingerprint stayed unchanged. Verified WSL Python 3.12.9, 128 dependency pins, the frozen deployment manifest and its 17 referenced files, and the Windows C volume that actually hosts the Ubuntu VHD.

Two isolated service processes tested six matched scenarios. Each non-startup scenario had eight measured requests per arm after registered warmup. Both arms matched the trusted policy-specific ordered output and native boundaries, correct cache hit/bypass behavior and identical request and warmup manifests. Both workers were reaped. Preflight elapsed 79.041 s at peak process-tree RSS 930,344 KiB with zero new swap-out. It projects 4,210.646 s for the full workload, within the registered six-hour bound. This estimate is not a serving result. Owner-only preflight artifacts used 19,956 bytes. Preflight summary SHA-256 is `0df8e03792720f95ef67c521f47db908b8b0f591eb9d5fe3ce73712cf3d75134`. Registered private fixture/output-reference SHA-256 is `841805686f4b01802d86b3bf35f5155d73284ad23d95cbf5969755e44dcbbba7`.

| Registered-run file | SHA-256 |
| --- | --- |
| `scripts/hybrid_h02_serving_benchmark.py` | `9084976e0b323456b24016400fa1be9359806a2205de463bd05fbd9f10e57b87` |
| `scripts/hybrid_h02_serving_worker.py` | `c30a64fd9374b1f45ee2a194984078aefb44458c43b03ffe8a1e09ac43797a7e` |
| `src/evaluation/hybrid_h02_serving.py` | `51977e06c8a14d0390ef6a01c1eef207b9a404ad5479f86e95490247540b24d3` |
| `tests/test_hybrid_h02_serving.py` | `6d4de0e12f6ce649c260eedb79096081d6611781c3b7be646c3432f1393fc064` |

## Independent preflight

**Serving preflight gate** — cleared.

OpenCode (`opencode/deepseek-v4.1-flash-free`) returned **PASS WITH WARNINGS** with no confirmed blockers. It inspected the supervisor, worker, serving library and registry and ran no commands or tests. It verified sequencing, cache rules, per-request output checks and limits from source. The builder checked the immutable numeric configuration and trained-only workload via the bounded preflight. Its P3 warnings on early stop evidence, hard-coded progress labels and zero control ratios were addressed before the full run. Short cache workload RSS now uses service-boundary samples if both measurement markers occur between coordinator polls. Serving and supervisor logic otherwise use the preflight fixture manifest. The launch also binds the private preflight summary fingerprint from this report.

## Full benchmark and evidence

The full run verified the pre-append review SHA-256 `abd1bd1eab65a0de53688fed9cd522c286c2fc060fc0544ccb40ecd2829ce3e6`. Final synthetic and relevant regression tests passed **28/28 in 9.02 s** in the existing WSL CPython 3.12.9 environment, with no failures or skips. The full runner verified all 128 dependency pins and 17 frozen deployment dependencies. One registered run exited 0 after 110 isolated service processes. It completed 50,000 steady workloads plus 60 first-cold requests with zero errors, zero incomplete requests and matched output hashes, request/warmup sequence hashes, environment and cache behavior.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_hybrid_h02_serving.py tests/test_hybrid_h02.py tests/test_hybrid_h01.py tests/test_hybrid_contract.py tests/test_hybrid_validation.py tests/test_model_contracts.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python -B -m scripts.hybrid_h02_serving_benchmark --host-mount /mnt/c --windows-free-bytes 29488521216 --review-sha abd1bd1eab65a0de53688fed9cd522c286c2fc060fc0544ccb40ecd2829ce3e6
```

| Measure | Actual |
| --- | ---: |
| Benchmark wall time | 5,130.440 s |
| Max observed/conservative tree RSS, head 256 | 951,552 KiB |
| Max observed/conservative tree RSS, head 512 | 946,156 KiB |
| Effective hard RSS ceiling | 2,147,483,648 bytes |
| New WSL swap-out | 0 pages |
| Retained private benchmark scratch | 1,429,131 bytes |
| Pinned model dependencies shared by either arm | 350,508,631 bytes |
| Comparative guardrails passed | 12 / 12 |

The bounded estimate was 4,210.646 s. The actual full run took longer, under the 6-hour ceiling. Maximum relative increases from the registered matched scenario comparisons were 2.01% uncached p95 and 0.04% peak RSS. Results JSON is the aggregate-only byte-identical copy of the private output and has SHA-256 `157471e36b5e963d28ad355f702c26181271667cc6a6508dcd8c37a8e38c2959`. Individual timings, request fixtures, per-request expected output fingerprints and cold startup observations remain owner-only. Serving evidence is in-process on one WSL CPU host. The prior validation decision and limitations remain intact. No deployment promotion occurred.

[Benchmark results](hybrid_h02_serving_benchmark.md) · [Per-restart aggregate evidence](hybrid_h02_serving_benchmark_results.json)

## Independent post-execution review

OpenCode returned **PASS WITH WARNINGS** for the document-only review. It read the registry, benchmark report and review record, and independently recomputed the sample count and 12 guardrail ratios from the published tables. It found no P0–P2 defects. It did not run tests, access private artifacts or independently verify file hashes. Builder closeout recomputed all guardrails from the exported aggregate, verified completion of 110 service processes, checked pinned fingerprints and owner-only permissions, and confirmed the saved aggregate digest.

| Finding | Builder disposition |
| --- | --- |
| H02-SB-D1, Windows volume free-space transcription | Checked the original run aggregate, the recorded launch and the report. All give **29,488,521,216 bytes**, represented by the launch argument `29488521216`. The alternate figure appeared only in the review observation and was not used by the benchmark. |
| H02-SB-D2, sampling and variability disclosure | Added the nominal 120 ms polling interval, exact per-restart RSS and per-protocol throughput keys, and the limitation of sub-microsecond local cache timings. |
| H02-SB-D3, equal fresh-cold RSS maxima | Verified the independent private observation summaries. The maximum is 774,904 KiB at 256 observation 2 and 512 observation 18. Worker high-water values differ (652,128 and 651,808 KiB), and the resource measure includes the coordinator. Neither selected observation used the boundary fallback path. |

Only reporting changed after the result review. No serving rerun, validation replay or deployment promotion occurred. The results are ready for owner review.

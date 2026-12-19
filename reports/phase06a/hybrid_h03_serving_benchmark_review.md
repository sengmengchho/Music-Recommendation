# P06A4-H03 serving benchmark review

## Builder bounded preflight

The owner accepted H03 preliminary validation quality and its independent warning dispositions. RRF60 stays experimental at 256 heads. The frozen 256-head min-max deployment and H02 candidate eligibility stay in place. The benchmark uses no relevance or validation/test queries.

The first bounded attempt stopped at evidence publication due to a missing worker import for CPU affinity. No full workload ran. Preserved the failed attempt in its own owner-only directory, corrected the import and updated the execution code pins. The immutable benchmark and workload configuration stayed byte-identical. The final targeted suite exited 0 with `35 passed in 9.88s` under WSL Python 3.12.9, zero failures or skips.

The corrected bounded preflight exited 0. It used two isolated service processes, eight timed requests per steady scenario per arm after warmup, and one first-cold request per arm. It verified the original H02 256 outputs and all 16 warm fixtures, common synthetic cold fixture, protocol/warmup hashes, cache behavior, independent RRF reference outputs and process reap. It verified 128 dependency pins, the frozen deployment and 17 referenced files. The full runner additionally requires each measured request and warmup digest to match the corresponding preserved H02 control workload.

| Preflight evidence | Value |
| --- | ---: |
| Wall time | 78.703 s |
| Estimated full time | 4,209.911 s |
| Peak tree RSS | 945,464 KiB |
| Effective RSS ceiling | 2,147,483,648 bytes |
| WSL free storage | 1,018,458,218,496 bytes |
| Actual Windows VHD host free storage | 29,156,945,920 bytes |
| Swap-out increase | 0 pages |

Private preflight summary SHA-256 `305dde433f5863037069006b60d6f4dc048fb68d99d9582426e27b76f76d1747`. Reviewed execution manifest SHA-256 `1ab6da77d4f1fa2b44b5d7ccb429c18a164c65b0699690c85df1648b797fe5b7`. Private H03 fixture and output-reference SHA-256 `95f1935f9b526f8902fb113f7a27c858d8f5945c3bcd242a27fa595a80364760`. The full launch enforces these proofs and the [registered configuration](hybrid_h03_serving_benchmark_registry.md). Independent clearance is required before execution.

## Independent preflight approval

**Serving preflight gate** — cleared.

OpenCode reviewed the supervisor, worker, config, registry and bounded report and returned **PASS** to start the authorized full benchmark once the launch gate and historical shape check were recorded. It ran no commands or tests. H03-S1 was resolved by reconstructing request and warmup digests from the verified prior fixture manifest and matching both H02 arms for all 55 paired slots, including 30 cold observations. H03-S2 is the clearance record above. No private listener indices were exported.

The remaining P3 observations are documented. The supervisor enforces the config and reviewed code SHA before any work, and only launches isolated workers inside its gate; direct worker bypass is outside the registered entry point. The execution-pin SHA is anchored in the independently reviewed file and checked again at startup. The registered H02 Limits helper sets the alarm which the supervisor cancels at exit. No changes to the runner or configuration followed the independent approval.

## Full benchmark evidence

The original pre-append review SHA-256 at launch was `77de83b856f6e205a332bea7c7b780e2b1e70ac854690fc5d93b12cf087a42e6`. The full runner exited 0. It verified 128 dependency pins, the frozen deployment manifest and 17 referenced files. The final preflight synthetic and targeted regression suite returned `35 passed in 9.88s` (exit 0), no failures or skips. The full-run handoff reused that passing test evidence without rerunning the suite.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_hybrid_h03_serving.py tests/test_hybrid_h03.py tests/test_hybrid_h02_serving.py tests/test_hybrid_h02.py tests/test_hybrid_h01.py tests/test_hybrid_contract.py tests/test_hybrid_validation.py tests/test_model_contracts.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python -B -m scripts.hybrid_h03_serving_benchmark --host-mount /mnt/c --windows-free-bytes 29127675904 --review-sha 77de83b856f6e205a332bea7c7b780e2b1e70ac854690fc5d93b12cf087a42e6
```

All 110 isolated services finished. Both arms matched the saved H02 request/warmup hashes for the complete workload. Every result passed policy-specific output and cache checks. Exactly 50,000 steady requests and 60 fresh-process observations ran, with zero errors and zero incomplete requests. H02 historical fixtures and both H03 policies' private output fingerprints were used for integrity, with no relevance scoring.

| Measure | Actual |
| --- | ---: |
| Wall time | 4,993.499 s |
| Max measured/conservative tree RSS, min-max 256 | 942,448 KiB |
| Max measured/conservative tree RSS, RRF60 256 | 951,656 KiB |
| Effective memory ceiling | 2,147,483,648 bytes |
| New swap-out | 0 pages |
| Retained full-run scratch including aggregate | 1,431,465 bytes |
| Registered comparative guardrails | 12 / 12 passed |

The worst median restart uncached p95 change was +1.90%, warm sequential novel. The worst relative peak tree RSS change was +0.98%, warm uncached concurrency 4. The run exceeded the preflight estimate (4,209.911 s) while remaining below the six-hour limit. Read the per-restart latency, throughput, RSS, startup and cache summaries in the [benchmark report](hybrid_h03_serving_benchmark.md) and [aggregate JSON](hybrid_h03_serving_benchmark_results.json). The byte-identical private/public aggregate SHA-256 is `82c0577cf9ec39a312ca4b67145791d7f90081669172149d1e1c4070a6648207`. Raw timings, listener fixtures and expected per-request result hashes remain in owner-only WSL storage.

Serving evidence applies to the registered in-process WSL workload. No quality measurements, H04, historical test or deployment promotion were performed. The Frozen Hybrid remains 256-head min-max.

## Independent post-execution review

OpenCode returned **PASS WITH WARNINGS** after a read-only review of the three reports, with no confirmed acceptance blockers. It recomputed all 12 ratios from the tables and reconciled the counts, limits and owner gate. It executed no tests or commands and did not read private artifacts. Builder closeout separately checked public/private digest equality, permissions, all frozen and experimental pins, workload hashes against every historical H02 slot and raw cache/result counts.

The four P3 documentation observations were addressed without rerunning the benchmark. The report now distinguishes the 30 independent cold RSS observations from the five steady restarts, labels the reused preflight test evidence, inventories timing and RSS files, and discloses the novel sequential p95 spike and the mean/p50 aggregation. Guardrails and original aggregate bytes stayed intact.

| Retained private artifact group | Files | Bytes | Inventory SHA-256 |
| --- | ---: | ---: | --- |
| Raw per-service timing/workload records | 110 | 1,287,672 | `dd95e1d4b6296dd93cdce848fb2d72c424fdc66c1c188322a0983c205715caed` |
| Per-service RSS summaries | 110 | 19,795 | `837b0ee7d93ec9b3661afac43ca58aede0b6a241b08aa20be49e775e4293fe04` |
| Completion checkpoints | 110 | 14,047 | `79235ed2682a9335d87460f374eba8f0d297945de3e793fdef38cd0c6f1287fc` |
| Final aggregate | 1 | 109,951 | `c8edd8291f2d2fb79c3f4e408e66f120a0d8e3d78a4c66d1260ea681aba32ed1` |

Each inventory digest hashes filename-sorted UTF-8 lines containing filename, byte count and SHA-256, separated by tabs and ending in LF. Inventory groups are in the owner-only full-run WSL directory. The raw timing records and fixture manifest are withheld from this aggregate package. The four groups sum to 1,431,465 bytes. No further benchmark, quality replay, deployment change or next phase was authorized.

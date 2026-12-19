# R01 · Resource estimates and proposed R02 ceilings

**No live measurements in R01.** S01's count-only pass took 41.48 seconds and 513.06 MiB peak RSS. This does not time a fit. The historical [feature build](../phase04_completion_report.md) took 134.41 seconds across six listed stages, with 1,223.02 MiB maximum stage RSS and 318,002,079 bytes of stored features. [Standalone builds](../phase05_completion_report.md) totaled 230.11 seconds including historical selection trials, with 694.81 MiB maximum model-stage RSS and 207.93 MiB of files. Different thread settings, trial counts, decoding and stage isolation make these approximate planning references.

## Size model

For U listeners, I keys and P observed pairs, int32 CSR = 8P + 4(U+1) bytes, float32 ALS factors = 4 × 32 × (U+I). For content assume the earlier average 20,651,920 / 1,369,130 nonzeros per catalog item, eight bytes per entry and four bytes per row pointer. MiB = 2²⁰ bytes. The following are payload estimates, excluding Python objects, encoders, sparse products and copies.

| Origin | One interaction CSR MiB | ALS factors MiB | Content CSR MiB |
|---|---:|---:|---:|
| W1 | 12.17 | 163.78 | 159.51 |
| W2 | 12.26 | 164.86 | 160.55 |
| W3-roll | 12.34 | 165.90 | 161.56 |

W1's four simultaneous float32 catalog score vectors would occupy about 20.5 MiB before masks or copies. Stream sources one at a time when possible. The Hybrid union is at most 1,024 indices. Never materialize full cross-item similarities. The historical stored payload reference is about 511.20 MiB per origin. Three retained replicas at that scale would total about 1.50 GiB before intermediates. Process one origin and one heavy stage at a time.

For planning, reserve 10–40 minutes per origin (30–120 minutes across three if ever authorized). This is a rough allocation of about 1.6–6.6 times the historical 364.52-second combined build reference for single-thread work, staging, integrity checks and offline paths. Actual runtime and memory are unverified. Budget roughly 1.2–2 GiB RSS and 0.5–2 GiB private storage per run. Do not authorize a larger run from this estimate.

## Proposed hard pilot gates

- Existing WSL Ubuntu CPython 3.12.9 and locked dependencies. Single CPU affinity and one worker, one thread each for BLAS, OpenMP, Arrow and ALS. Project ≤32,768 rows per batch. Single-origin, single-stage processing.
- At launch require ≥4 GiB available WSL memory. Peak process-tree RSS ≤min(2 GiB, half launch available). Private footprint ≤2 GiB including staging, logs and receipts. Maintain ≥8 GiB free on WSL and the actual Windows volume hosting the WSL filesystem. Verify that volume independently of the project drive.
- No new swap-out. Maximum 3,600 wall seconds and 3,300 cumulative CPU seconds including all child stages. Supervisor sample interval ≤100 ms plus stage-exit and high-water checks. Require enforceable process-tree limits and private filesystem quotas before live access. Refuse launch if monitoring, volume identification or cleanup cannot be demonstrated.
- Terminate the full worker tree on privacy, digest, resource, support, chronology, mismatch or cancellation failures. Preserve sanitized evidence, mark incomplete results unverified, never shrink samples or retry. These are proposed audit limits, not serving targets. Synthetic counter checks do not establish OS enforcement.

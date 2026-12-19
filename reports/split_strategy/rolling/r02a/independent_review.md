# R02-A.1 | W1 artifact and source review

19 December 2026 · Codex same-provider second pass · Public evidence only

## Verdict

**Public integrity checks passed. Synthetic reproduction stopped before launch. R02-B remains blocked.** The approved command selects artificial inputs, but the launcher supplies no early filesystem boundary for its supervisor. The required assurance that it cannot read private inputs is UNVERIFIED. No private read was observed in the intended synthetic logic. No P0 defect was established. Four P1 gaps and four P2 limitations are detailed below.

This is a fresh source and artifact review by the same provider. External independent review remains outstanding. Scope included project instructions and status through U-0123, R01 protocol, registry and verification, the R02-A lock, supplement, verification, saved results, withheld B draft, launcher, adapter, supervisor, worker and relevant source dependencies. Only this report was added. No private input, historical holdout, scoring, fitting, later origin or live authorization was used.

## Integrity and evidence chain

I hashed public files directly from disk with SHA-256, checked the pin maps against file bytes, parsed the artificial allowlist as literal data and compared saved receipts without importing project modules. Path references below are project-relative. Bare script names refer to experiments/rolling_r02a/.

| Public object | Actual SHA-256 |
|---|---|
| execution_manifest.json | 6ecc91c10744857714cbdacc2fc590cfde532d8985389edaa9e846a8902662e3 |
| reports/rolling_strategy/r01_manifest.json | 383e43c5f3773dab2109aba2c4048ed767c1ba232a4531be1985391015bc26a4 |
| reports/split_strategy/rolling/r01_protocol.md | aece015ad7ce0beb68daa6dda5e12eb7a93afaec142d35daa92a9d483d09dbe2 |
| reports/split_strategy/rolling/r01_registry.md | 346201206b88088199a529901b806580adf21ff28d2adda680cc2377bee91732 |
| reports/phase06_evaluation_lock.json | f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472 |
| configs/diversity_w3_supplement.json | 56ea74d545ace99dc93b29c3f9267bb0612a9df63d54a027a9e0651443652173 |
| R01 public inventory, 227 paths | d2698aed5fd415e1e106647936e3354af745ae46b1813db67d2de5219efcc6c6 |
| [Saved builder results](synthetic_results.json), observed digest | 2e453467b70a51734fe3aa90b558fff2118cc6404b274324ddecf218a0db2f70 |

- The actual manifest matches the owner's exact digest and the saved result lock. All 86/86 public references matched, including the six R02-A implementation files, source dependencies, requirements lock, configurations and decision supplement. All 14/14 registry references and both original R01 manifest maps (8/8 files and 12/12 references) matched. These sets overlap. The reconstructed sorted path-to-hash inventory matched the historical tree digest. **Zero public pin mismatches.** These comparisons establish present byte equality within the defined scope.
- The standalone and Hybrid configuration objects match the Phase 06 lock. All four standalone selections match their Phase 05 validation reports. The explicit single-thread override and warm validation selector remain distinct from historical settings. The future input reference a0bf9f8f9524e94eb8cb0edd80d781d1f842b6a4d29cc3e5882855ddca121058 appears in both public Phase 03 validation and S01 results. Private file contents, deployed binaries and installed dependency parity are UNVERIFIED.
- execution_manifest.json:99,194 disables live execution and lists zero private inputs. permitted.py:2 contains seven distinct digests for one fixture, one prefix, two validation variants, two artificial evaluation variants and one artifact. The fixture entry agrees with the manifest and the artifact entry agrees with the stored model hash. Model, selection, validation and artificial evaluation digests in [verification.md](verification.md) agree with the saved JSON. The receipt itself is outside the 86 pins. Regeneration of the fixture, stage payloads and outputs is UNVERIFIED.

## Reproduction decision

I inspected the exact [approved command](execution_lock.md) and stopped before invoking synthetic.ps1. See P1-01. No substitute test command was used. Public file checks used PowerShell and WSL Ubuntu project Python 3.12.9 with isolated, no-site, no-bytecode flags.

| Evidence | Checks | Failures and skips | Timing |
|---|---|---|---|
| R02-A.1 | 0 executed | UNVERIFIED | No suite runtime |
| Historical builder | 55 distinct names, checks = 55, status PASS | Builder reports zero failures and skips | Normal 45.218 s, injected replay 45.949 s |

The stored environment reports Python 3.12.9 and host C. The sequence times exclude setup, negative cases and launcher overhead. Full command elapsed time is UNVERIFIED. runner.py:14–27,201–217 records named successful assertions and expected exceptions. The JSON is a completion summary without a separate failure or skip ledger. The earlier 27 R01 checks are separate.

## Recommendation and temporal review

| Component | Source and coverage |
|---|---|
| Popularity and content | a2.py:134–164,191–194 uses prefix counts, distinct listener popularity, latest metadata, 50,000 hash buckets, prefix DF/IDF and log-play profiles. src/models/popularity.py:28–38 and src/models/content_based.py:22–31 supply real score paths. |
| Item-KNN | a2.py:165–167,192 and src/models/item_knn.py:24–69,88–96 use binary co-listening, minimum support 3, overlap 2, zero shrinkage, graph construction up to 50, then 20 and log histories. See P2-01. |
| Implicit ALS | a2.py:106–108,168–178,193 and src/models/als.py:15–39 use 1 + 40 log1p(count), alpha 1, 32 factors, regularization 0.05, eight fit iterations with CG enabled, seed 42, CPU float32, one thread. The fixture checks confidence and shapes. |
| Hybrid | a2.py:195,212–218 and src/models/hybrid.py:20–43,68–89 apply eligibility before 256-head retrieval, min-max fusion, available-source renormalization and the 10,000 history threshold. No personalized support or empty history returns control to popularity. |
| Ranking and support | a2.py:196–230, src/models/contracts.py:21–67 and src/evaluation/benchmark.py:64–106 share queries and rank policy at 5/10/20. Novel masks prior items in relevance and retrieval. Repeat-allowed includes novel positives. Cold unknown indices are guarded. The assertions cover two unsupported queries, three fully fallback cold queries per personalized arm, unique in-range Top 20 and exclusions. |

These are integration paths, with a synthetic orchestrator. The saved support per segment is 120 warm listeners and 241 repeat-allowed pairs, 120 and 120 novel. Binary positives are deduplicated per listener. Accuracy averages eligible queries equally within segment. Unsupported queries stay in service counts. Cold users retain separate query rows despite a shared unknown index.

**Timing.** a2.py:8–9,54–73,134–155,181–188 uses midnight UTC on 22 September, 6 October and 20 October 2026. The intervals are t < A, [A,B), [B,C), then outside. Equal seconds remain together. Direct prefix keys, prefix-only alias fitting and later alias resolution agree with src/preprocessing/identity.py:66–96. The W1 training-file accounting reconciles 6,378,617 + 56,596 + 55,966 + 58,791 = 6,549,970. R01's broader outside count includes 60,025 additional events. No records were read.

**Selection and inference.** runner.py:55–66,168–189 selects the first maximum warm repeat-allowed validation NDCG@10 in registered model order. The same fitted bundle is used for the synthetic suffix. A suffix response is rejected as a decision input. The fixed primary Hybrid versus ALS contrast remains separate. The 100 eligible listener and 100 unique pair floors apply independently per protocol, decision segment and origin. runner.py:43–46,92–93 tests strict lower bounds above the negative margin for positive references and nonnegative bounds at zero. R01 requires averaging origin differences within listener before weighting each distinct listener equally, then whole-listener resampling and sign flips. Those procedures and power are UNVERIFIED here. W1 entered historical training and November 3–16 selection evidence informed the recipes after W1. Even chronological refits cannot establish independent generalization.

## Security and resource assessment

- **Kernel controls in source.** guard.py:151–163 seals a single 0600 memory descriptor and creates a separate session. worker.py:33–61 checks parent death signaling, affinity, seals, size and digest. It sets worker-only CPU (3,300 s), virtual address space (1,800 MiB), core and regular-file size limits. experiments/discovery_d02/isolation.py:12–35 applies synchronized syscall filters in two passes. Network restrictions precede numerical imports. New opens and process creation are restricted after imports and before intentional descriptor decoding. EPERM probes cover open, socket and fork. This review did not exercise the kernel.
- **Monitoring.** synthetic.ps1:6–11 resolves the Ubuntu volume. guard.py:71–114 checks initial available memory ≥4 GiB, RSS ≤min(2 GiB, half initial available), free space ≥8 GiB on each volume, 3,600 s wall, 3,300 s CPU, 2 GiB scratch and zero change in global swap-out. The saved successful sequences show maximum reported RSS 226,054,144 bytes, largest gap 41.149 ms, 22,034 scratch bytes and zero swap-out. Global swap is a conservative host signal.
- **Failure evidence.** runner.py:125–142 and the receipt distinguish reduced-limit wall, CPU, memory and cancellation trials from injected low free space, swap, missing fields and stale timing. The reported memory stop reached 61.82 MiB at a 56 MiB gate. A real 4,096-byte application budget test rejected the second write. guard.py:117–139,192–208 checks modes, publishes via exclusive temporary file and no-overwrite link, attempts group kill and reap on errors and checks for survivors. Temporary directories cover ordinary unwinding. Host failure cleanup and hard quota enforcement remain UNVERIFIED.

## Findings by severity

No confirmed P0. P1 items concern the replay precondition or major barriers to future private use. Several are acknowledged synthetic design limits. None establishes that historical private data was exposed.

| ID and exact source | Observation and potential impact | Required correction | Blocks B |
|---|---|---|---|
| P1-01 · synthetic.ps1:5,11 · runner.py:4–7,30–39,208 · worker.py:6–8,37–48 | PowerShell hashes the manifest then starts same-account Python. Imports precede pin verification. The supervisor has no enforced private-path or network boundary. Worker file denial starts after bootstrap. Python isolation flags and the empty manifest list cannot establish inaccessible private paths. | Establish and attest OS isolation before startup, exposing only verified public dependencies and controlled scratch for replay. Verify denial throughout bootstrap with harmless fixtures before rerunning. | Yes, also blocks this replay |
| P1-02 · guard.py:29–46,142–149 · runner.py:145–152,175–188 · worker.py:17–30,64–68 | The supervisor owns all synthetic partitions, issues both HMAC keys and consumes nonces only in temporary storage. Dispatch checks a stage string. Selection bypasses the body allowlist and the worker checks only phase and artifact hash. The normal path checks a local receipt, but the worker cannot independently authenticate that exact decision or owner release. | Require independently issued, digest-bound, durable one-use authority, including failed-launch consumption. Isolate routing from selection, withhold the suffix from B and verify the entire sealed decision at a separate C boundary. | Yes |
| P1-03 · a2.py:120–126,146,173–178 · guard.py:148–149,174–181 · worker.py:57–59 | The adapter fixes 120 × 39 and 723 interactions, expands arrays to JSON lists and limits messages to 4 MiB. W1 item factors alone would require 171,718,528 bytes at 1,341,551 × 32 × 4 before serialization. The current path cannot carry that state. | Require bounded streaming or protected binary descriptors, origin-specific shape reconciliation and representative synthetic scale tests. Keep the synthetic cap intact. | Yes |
| P1-04 · guard.py:60–68,84–114,124,175–184 · worker.py:40–43 | Sampled supervisor plus direct worker RSS and exit high-water data cannot guarantee simultaneous process-tree peaks. CPU limits apply per worker plus sampled totals. Top-level file lengths and publication checks provide no aggregate filesystem quota. A stall is seen only on the next sample. | Demonstrate hard aggregate memory, CPU and storage enforcement, whole-run accounting, independent timeout and cleanup under interruption. Verify real volume and swap telemetry. | Yes |
| P2-01 · a2.py:33–39,165–167,214 · src/models/item_knn.py:12–22,36–49 · src/models/contracts.py:21–32 · runner.py:211–213 | A 39-item catalog cannot truncate at 256 or span 128-row blocks. Six consecutive cyclic keys per user give at most ten other supported neighbors per key. The three singleton keys fail minimum support. Neither 50 nor 20 binds. Histories never reach 10,000. Repeated hashes could reproduce an incorrect tie order. | Add artificial 255/256/257 boundaries, tied expected IDs, >50 neighbors, multiblock sparse cases, partial fallback and 10,000/10,001 histories with explicit expected weights. | Yes for integration readiness |
| P2-02 · runner.py:55–66,169–174 · a2.py:209–221 · execution_manifest.json:9–18 | Shared queries and pair totals are consistent by construction, but equal counts cannot detect substituted identities or relevance. The selector checks floors, not exact W1 support. | Before any live selection bind ordered listener, history, eligibility and relevance digests per arm and enforce exact W1 receipts, including 123 warm, 5 cold and warm support 122/24,345 repeat-allowed and 110/3,238 novel on validation. | Yes |
| P2-03 · a2.py:54–71,135,183 · worker.py:21–23 · runner.py:84–98,154–160 | Strict availability is tested at helper level. The worker calls event mode. The outside event only challenges prefix membership, and mutated later metadata does not change target keys. These tests do not certify arrival-time isolation or all future-data changes. | Retain event-time labeling. Require trustworthy arrival evidence, end-to-end delayed and missing arrival tests and fresh support accounting before any strict claim. | No for registered event time, yes for strict claims |
| P2-04 · src/evaluation/benchmark.py:74–81 · a2.py:218–229 · reports/rolling_strategy/evaluation_plan.md:31 | The benchmark divides coverage by full catalog size. The eligible-union denominator can differ for novel or subgroup lists. The adapter also lacks explicit user coverage, tail and credit-diversity outputs. The registered reporting contract is incomplete. | Verify both coverage denominators and add expected-value fixtures for user coverage, exposure and credit statistics before relying on those outputs. | Yes for complete registered reporting |

## Readiness and next actions

The synthetic CLI accepts only the pinned synthetic form and exposes no live path or private file option. Stage allowlists reject extra partitions and A/B labels cannot request evaluation through the normal dispatch checks (runner.py:108–112, worker.py:13–25). The trusted router intentionally returns every artificial segment. Independent cross-stage isolation is therefore UNVERIFIED. No durable external owner authority was found in the package. A synthetic grant supplies no real launch permission.

Keep R02-B withheld. First resolve the replay isolation prerequisite under separate owner direction. Then reproduce the exact approved suite with end-to-end timing, retain its receipt and seek independent review. Resolve remaining B blockers before considering private use. No B authorization was prepared or executed. Tracking and historical records were left unchanged under the report-only restriction.

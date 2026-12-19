# S01 · Personalized split feasibility registry v1

Registered 2026-12-18 before input access. Codex builder, count-only development audit. The approved global baseline, W3 and Notebook 03 are outside this execution. No predictions, fitting of models or feature generation. Source [audit.py](../../experiments/split_s01/audit.py) SHA-256 2f9ae15754efec3cd0237d205fec529c17a03fc94cd618b215ac02e72ba327d1. Global baseline from [Phase 03](../phase03_completion_report.md) and [support evidence](../phase06a/cold_start_donor_fold_feasibility.md).

## Scope and hard gates

Only two fixed files in the owner-private WSL phase03/splits-v1 directory. Verify both hashes on the same read-only descriptors before Parquet parsing. Verify versioned schema, metadata, source row counts, UTC ranges, direct key reconstruction, 220 distinct users, source descriptor integrity and count reconciliation. No directory enumeration of private data. Native synchronized seccomp blocks opening further files, networking and subprocesses before hashing. Check inherited handles against standard streams and three known system handles. No private scratch or persistent partitions. Reject redirection, unowned or writable-by-others inputs and non-private phase03 storage. Stop on any failure. No automatic retries.

| Input | Rows | SHA-256 from phase03_validation.json |
|---|---:|---|
| train.parquet | 6,549,970 | a0bf9f8f9524e94eb8cb0edd80d781d1f842b6a4d29cc3e5882855ddca121058 |
| validation.parquet | 60,025 | 5ed0a849fcda96cefed716e15e2bf60ef78cad2c2fc02271856ce297c3168da3 |

WSL Ubuntu Python 3.12.9, one CPU affinity, single-thread numeric libraries and Arrow, 840 CPU seconds, 900 wall seconds from module entry, 2 GiB process address space, minimum 4 GiB available memory and 8 GiB free per WSL home and project filesystem at launch. Zero worker file writes and core dumps via resource limits. Project only user_id, timestamp, recording_msid, recording_mbid and direct_recording_key in 32,768-row batches. No private output. Export aggregate JSON under 128 KiB via stdout on success. Only quartiles over ≥5 listeners. Suppress positive listener cells below five and paired complements, omit associated small positive-pair counts. No individual query times, histories, or identifiers. Treat nested threshold differences cautiously.

## Per-listener partitions

Pool the two authorized sources through 2026-11-16 UTC. Primary minimum 20 total events. Sensitivities 10 and 50. Include genuine repeats. Report short listeners, tie-infeasible listeners, and all excluded events. Use ascending UTC seconds. For n events let G contain internal cumulative counts at complete timestamp boundaries. Choose a < b in G minimizing |10a−8n| + |10b−9n|. Break ties by smaller b then smaller a. With fewer than two internal boundaries exclude the listener. Keep every partition nonempty. Compare shares over retained events to 80/10/10 in percentage points. Events vector = prefix, development validation, experimental suffix, outside. Suffix is a development diagnostic only. No historical test data.

Report quartiles for retained listener activity, distinct direct keys, timestamps and UTC days. For training report unique pairs P, U listeners, I direct items, 100(1−P/(UI)) percent sparsity, theoretical int32 CSR bytes 8P+4(U+1). Shared items require ≥2 listeners, also count ≥3, shared pair fraction and listener reach. These are overlap diagnostics, insufficient to guarantee useful neighbors.

## Identity, support and leakage

Training uses direct MBID else namespaced MSID. Only prefix co-observations count for alias eligibility. First observation time and earliest competing target time determine whether exactly one MBID was observed strictly before a cutoff. No title merges, future overrides or original resolved keys. Holdout events without MBID may use a unique prior alias. Query once per listener per partition at its first event. Freeze each listener's prefix through both queries. Never use validation plays as suffix history.

Pooled diagnostic uses all eligible prefixes even if future. Safe diagnostic restricts shared prefixes to timestamps < query time. Compute effective counts by binary search, item availability by first prior occurrence, and aliases by the time rule above. Report distinct recording union with warm-only, cold-only and mixed availability across queries, binary listener–recording pairs, warm/cold users and in-catalog repeat-allowed, seen repeat and novel support for warm listeners. Novel removes seen pairs. Unsupported includes cold listeners. No scores. Eligibility floor ≥100 distinct listeners AND ≥100 positive pairs per required protocol per window. No power claim.

Count pooled prefix events at or after each cutoff, summed over queries, and affected listeners. Own future prefix events must be zero. Check whether every validation event precedes the earliest suffix query. A secondary fixed fence (2026-11-03 UTC) counts listeners whose entire validation ends before the fence and independently listeners whose suffix starts on/after it. Do not claim these are paired across windows. Report selection bias from full-history eligibility and missing arrival-time evidence even if as-of counts pass.

## Rolling check and decision

Use expanding prefixes and two consecutive 14-day UTC windows ending exclusively Oct 20, Nov 3 and Nov 17, 2026. Nonparticipants and later events remain outside. Use the same frozen prefix and support rules. No overlapping-window support pooling. Compare the official historical split only through archived counts. No threshold optimization. Stop advancement if support, chronology, model availability or selection isolation is insufficient. Separate authorization and an independent holdout are required for subsequent claims.

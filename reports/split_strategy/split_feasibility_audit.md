# S01 · Can we evaluate returning listeners with per-user splits?

**Decision — NO-GO for S02 under this design.** The proposed primary 20-event threshold retains 187 of 220 listeners. All have a training prefix. Both protocols clear the numerical floors when evaluated at individual cutoff times. Once validation-based selection must finish before a shared November 3 boundary, the later suffix contains only **23 repeat-allowed and 14 novel eligible listeners**. All three thresholds fail this check. No model was trained, selected or scored.

[Registry](split_feasibility_registry.md) · [Aggregate results](split_feasibility_results.json) · [Leakage analysis](temporal_leakage_assessment.md) · [Decision request](personalized_experiment_authorization.md)

## 1. Inputs and chronology

Five prepared files contributed to the original [audit](../dataset_audit.md). This investigation opened **only** 6,549,970 original training events and 60,025 original validation events. Both SHA-256 values matched the [approved validation evidence](../phase03_validation.json) before decoding. The audit did not open historical test records. The experimental suffix below is the final part of each listener’s **development** history. None of it is an independent test.

The [activity profile](../phase02_activity_profile.json) reports a median of 22 plays across the historical extract. That describes a different population. The November burst is outside S01. The 220 development listeners comprise 188 training listeners plus 32 newly observed validation listeners. Applying a history filter to these listeners cannot recover the much larger historical population.

## 2. Population and accounting

Sort each listener by UTC time, then choose the two complete timestamp boundaries closest in total absolute event-count distance to 80% and 90%. Smaller second boundary then smaller first boundary breaks ties. Every retained user has three nonempty partitions. No listener failed the timestamp condition. The thresholds are nested and must never be summed.

| Min events | Qualifying | Short | Tie failure | Prefix | Validation | Suffix | Excluded events | Reconciled |
|---|---|---|---|---|---|---|---|---|
| 10 | 196 | 24 | 0 | 5,287,947 | 660,970 | 661,019 | 59 | 6,609,995 |
| 20 | 187 | 33 | 0 | 5,287,853 | 660,960 | 661,006 | 176 | 6,609,995 |
| 50 | 180 | 40 | 0 | 5,287,675 | 660,939 | 660,983 | 398 | 6,609,995 |

Deviations from 80/10/10 in percentage points use retained events as denominator. Ties and integer rounding explain the small differences. The primary threshold was fixed before analysis.

| Minimum | Train Δ pp | Validation Δ pp | Suffix Δ pp |
|---|---|---|---|
| 10 | -0.00003 | -0.00036 | 0.00038 |
| 20 | -0.00003 | -0.00033 | 0.00036 |
| 50 | -0.00004 | -0.00031 | 0.00035 |

### Listener activity across the entire qualifying history

Each entry is the 25th percentile / median / 75th percentile. Counts use direct recording keys and UTC calendar days. Quartiles summarize individual distributions without exporting profiles.

| Minimum | Events | Distinct recordings | Timestamp groups | Active days |
|---|---|---|---|---|
| 10 | 1,052.25 / 15,016 / 46,532.25 | 578.25 / 4,312.5 / 12,557.5 | 1,052.25 / 14,490.5 / 45,599.25 | 79.75 / 664 / 1,300.5 |
| 20 | 2,072 / 17,294 / 48,115.5 | 893 / 4,745 / 12,673.5 | 2,065.5 / 16,051 / 47,384 | 108 / 715 / 1,316.5 |
| 50 | 3,195.75 / 18,367 / 49,222.25 | 1,295.5 / 5,164 / 12,734.5 | 3,179.25 / 17,786.5 / 49,161.5 | 142.25 / 736.5 / 1,327.25 |

## 3. Collaborative overlap and matrix estimates

These are **nominal pooled prefix** dimensions. No matrix was created. Sparsity is 1 − P/(U × I) for P distinct pairs. The int32 CSR estimate assumes four bytes each for values, column indices and row pointers. It excludes mappings, intermediate computations, similarities and model artifacts.

| Min | U | I | Pairs | Sparsity | CSR MiB | Items ≥2 listeners | Items ≥3 | Pairs on shared items | Users sharing ≥1 item |
|---|---|---|---|---|---|---|---|---|---|
| 10 | 196 | 1,158,339 | 1,364,867 | 99.3988% | 10.41 | 112,740 | 39,422 | 23.39% | 181 |
| 20 | 187 | 1,158,259 | 1,364,774 | 99.3699% | 10.41 | 112,732 | 39,420 | 23.39% | 177 |
| 50 | 180 | 1,158,111 | 1,364,608 | 99.3454% | 10.41 | 112,721 | 39,416 | 23.39% | 173 |

At 20 events, 177 listeners share at least one recording with a peer. Only 23.39% of training pairs concern a shared recording. This is real but limited overlap. Item co-occurrence strength, available neighbors at each query, predictive value and statistical power remain unverified. The primary pool has one fewer training listener than the [original 188](../phase04_completion_report.md). Redistributing development events alone does not materially expand the training population.

## 4. Holdout supply

All qualifying listeners are warm relative to their own prefixes, with zero cold listeners. Cold recordings remain common. An item's status can differ by query time. The three item groups below are mutually exclusive across all listeners in that window. Warm and cold **pairs** classify the item at its listener's particular cutoff. The prefix has only warm items by definition.

| Min | Window | Distinct keys | Warm only | Cold only | Both statuses | Unique pairs | Warm pairs | Cold pairs |
|---|---|---|---|---|---|---|---|---|
| 10 | validation | 245,927 | 130,197 | 114,390 | 1,340 | 265,853 | 148,354 | 117,499 |
| 10 | suffix | 248,987 | 119,953 | 128,242 | 792 | 270,185 | 138,326 | 131,859 |
| 20 | validation | 245,917 | 130,197 | 114,380 | 1,340 | 265,843 | 148,354 | 117,489 |
| 20 | suffix | 248,974 | 119,951 | 128,231 | 792 | 270,172 | 138,324 | 131,848 |
| 50 | validation | 245,896 | 130,194 | 114,362 | 1,340 | 265,822 | 148,351 | 117,471 |
| 50 | suffix | 248,953 | 119,948 | 128,213 | 792 | 270,149 | 138,320 | 131,829 |

The following cells show **eligible warm listeners / unique eligible positive pairs**. Allowed includes previously heard recordings. Repeat is the previously heard subset. Novel excludes all prefix recordings. Counts of pairs add across repeat and novel. The listener groups overlap. Unsupported counts are shown in allowed / novel order. No rankings or accuracy were computed.

| Min | Window | Allowed | Repeat | Novel | Unsupported |
|---|---|---|---|---|---|
| 10 | validation | 175 / 148,354 | 169 / 123,052 | 160 / 25,302 | 21 / 36 |
| 10 | suffix | 177 / 138,326 | 168 / 107,003 | 157 / 31,323 | 19 / 39 |
| 20 | validation | 175 / 148,354 | 169 / 123,052 | 160 / 25,302 | 12 / 27 |
| 20 | suffix | 175 / 138,324 | 167 / 107,002 | 156 / 31,322 | 12 / 31 |
| 50 | validation | 174 / 148,351 | 168 / 123,049 | 160 / 25,302 | 6 / 20 |
| 50 | suffix | 172 / 138,320 | 165 / 106,999 | 155 / 31,321 | 8 / 25 |

### Decision chart · Minimum 20, suffix eligible listeners

Each block represents approximately five listeners. The marker indicates the minimum of 100. Exact counts govern the decision.

```text
                         0                  100                 200
Allowed, individual      ████████████████████│███████████████      175
Novel, individual        ████████████████████│███████████          156
Allowed, fenced          █████               │                     23
Novel, fenced            ███                 │                     14
```

## 5. Compare strategies

**A · Official global split.** Keep approved UTC starts November 3 and 17. Archived [Phase 03](../phase03_completion_report.md) and [Stage B](../phase06a/cold_start_donor_fold_feasibility.md) report 134 / 24,595 warm allowed and 109 / 3,561 warm novel validation support. Historical test support was 162 / 22,161 and 141 / 3,713 respectively, with 28,268 cold listeners. Those are historical context only. No historical outcome was used to set cutoffs.

**B · Per-user.** The 20-event cohort increases nominal warm evaluation support and removes cold listeners by construction. Its dates overlap across people and it selects on total observed activity. All three variants fail the registered selection check. See [exact exposure](temporal_leakage_assessment.md).

**C · Rolling global.** Each exclusive end below defines two adjacent 14-day windows after an expanding training prefix. All dates UTC in 2026. Only events earlier than the indicated end participate. The first two rows exclude later development events, accounted for in the last column.

| Exclusive end | Train events | Val events | Suffix events | Train users | Val warm / cold | Suffix warm / cold | Outside |
|---|---|---|---|---|---|---|---|
| 2026-10-20 | 6,378,617 | 56,596 | 55,966 | 168 | 123 / 5 | 127 / 8 | 118,816 |
| 2026-11-03 | 6,435,213 | 55,966 | 58,791 | 173 | 129 / 6 | 130 / 12 | 60,025 |
| 2026-11-17 | 6,491,179 | 58,791 | 60,025 | 179 | 133 / 9 | 132 / 38 | 0 |

| End | Val allowed | Val novel | Suffix allowed | Suffix novel |
|---|---|---|---|---|
| 2026-10-20 | 122 / 24,345 | 110 / 3,238 | 122 / 24,932 | 102 / 3,332 |
| 2026-11-03 | 123 / 26,082 | 102 / 3,220 | 124 / 24,251 | 108 / 3,424 |
| 2026-11-17 | 128 / 25,575 | 111 / 3,478 | 128 / 23,350 | 106 / 3,696 |

All three windows individually meet both count floors with no pooled future training events. The narrowest novel count is 102 listeners. Overlapping windows reuse events and people. The final rolling suffix shares dates with the original validation period but has an earlier training cutoff, so its catalog and support differ. Keep model decisions chronological within each window. Never treat the three windows as independent studies.

## 6. Verification and scope

- WSL Ubuntu, CPython 3.12.9, NumPy 2.5.5, PyArrow 26.0.1. Registered worker exited 0. Wall 41.48 s, CPU 37.144 s, peak RSS 513.06 MiB. One CPU, 2 GiB address-space ceiling, zero private scratch. These costs are for counting only.
- The initial synthetic descriptor check rejected system handles before input access. Identified the transparent hugepage status file, random device and terminal. Limited the exception to those paths. Synthetic checks then passed, including protected in-memory Zstandard decoding, fingerprint handling, ties, future-only items, ambiguity, repeat/novel counts, time overlap and suppression. No failed live attempt.
- The worker verified schema and metadata, direct keys, both row counts, UTC bounds, both input fingerprints and descriptor stability. A synchronized native filter denied new opens before hashing. Exported aggregate JSON only. Small listener cells and their complements are withheld. The key queries_exposed_clean is an ordered pair of exposed and unexposed counts. The key safe denotes time-restricted event counts, with the limitations described in the leakage assessment.
- Registry SHA-256 `7017649f29f94c4649083047d07ad55bd8eb43e667346816fee68b1d36425aac`. Code fingerprint and input hashes are in the registry. Executed once using the existing environment, one numerical thread and `.venv/bin/python -B -m experiments.split_s01.audit --live <registry-sha256>`. Do not rerun on private inputs without authorization.
- Codex builder checks only. No private split persisted. Existing features, models and historical evidence were outside the write scope. No W3 or S02 execution.

# Phase 02 dataset audit and proposed policy

**Status:** Consolidated from the verified P02.2–P02.7 evidence on 2026-12-09. This report proposes cleaning, identity and temporal policy; it does not clean, deduplicate, split or train anything.

**Scope:** Five authorized Parquet files, 8,095,075 rows and 30 fields per file. All numbers are aggregate; no username or listener history appears here.

## 1. Integrity and row reconciliation

Cross-report reconciliation: **PASS** (42 checks, 42 passing). Every report agrees on the total row count: **8,095,075**.

| File | activity rows | file rows | identity rows | quality rows | temporal rows |
|---|---|---|---|---|---|
| `listenbrainz_2022_prepared.parquet` | 1,060,932 | 1,060,932 | 1,060,932 | 1,060,932 | 1,060,932 |
| `listenbrainz_2023_prepared.parquet` | 1,260,390 | 1,260,390 | 1,260,390 | 1,260,390 | 1,260,390 |
| `listenbrainz_2024_prepared.parquet` | 1,461,927 | 1,461,927 | 1,461,927 | 1,461,927 | 1,461,927 |
| `listenbrainz_2025_prepared.parquet` | 1,500,880 | 1,500,880 | 1,500,880 | 1,500,880 | 1,500,880 |
| `listenbrainz_2026_prepared.parquet` | 2,810,946 | 2,810,946 | 2,810,946 | 2,810,946 | 2,810,946 |

## 2. Dataset shape

| Measure | Value |
|---|---|
| Rows | 8,095,075 |
| Files / fields | 5 / 30 |
| Distinct users (`user_id`) | 28,459 |
| Distinct items (provisional MSID) | 2,130,618 |
| Unique user-item pairs | 2,704,231 |
| Repeated events | 5,390,844 |
| Sparsity | 99.9955% |
| First / last event (UTC) | 2022-01-01T00:01:23+00:00 / 2026-11-30T00:55:23+00:00 |
| Distinct timestamps / same-time groups | 6,486,171 / 326,437 |
| Largest same-time group | 59 |

### 2.1 Per-file activity

| File | Rows | Users | Items | Pairs | Sparsity | Median items/user | Top-1% user share |
|---|---|---|---|---|---|---|---|
| `listenbrainz_2022_prepared.parquet` | 1,060,932 | 107 | 345,528 | 379,455 | 98.9737% | 2515.0 | 4.36% |
| `listenbrainz_2023_prepared.parquet` | 1,260,390 | 117 | 382,714 | 425,064 | 99.0507% | 2579.0 | 4.12% |
| `listenbrainz_2024_prepared.parquet` | 1,461,927 | 125 | 396,597 | 444,705 | 99.1030% | 2299.0 | 9.31% |
| `listenbrainz_2025_prepared.parquet` | 1,500,880 | 135 | 433,381 | 486,902 | 99.1678% | 2608.0 | 5.96% |
| `listenbrainz_2026_prepared.parquet` | 2,810,946 | 28,458 | 1,207,043 | 1,504,029 | 99.9956% | 20.0 | 2.36% |

The annual cohorts are not comparable: 2022–2025 contain 107–135 users each, while 2026 contains 28,458. Earlier users almost all reappear in 2026, and their per-user histories are far longer. This is tracked as **R-006**.

## 3. Identity and missingness

| Check | Rows | Share |
|---|---|---|
| No usable `user_id` | 0 | 0.0000% |
| No `recording_msid` | 0 | 0.0000% |
| No `recording_mbid` | 7,858,064 | 97.0722% |
| No `title` | 0 | 0.0000% |
| No usable artist ID | 0 | 0.0000% |
| `user_id_issue` true | 0 | 0.0000% |
| `recording_id_issue` true | 0 | 0.0000% |

MBID coverage is **2.93%** against 100% MSID coverage. Distinct MBIDs: 131,571. Item identity therefore remains provisional `recording_msid` until P03.4.

## 4. Activity, popularity and sparsity

| Distribution | Population | Median | p90 | p99 | Max | Gini | Top-1% event share |
|---|---|---|---|---|---|---|---|
| Events per user | 28,459 | 22.0 | 113.0 | 748.0 | 354,736 | 0.935 | 84.04% |
| Item popularity | 2,130,618 | 1.0 | 6.0 | 46.0 | 5,454 | 0.659 | 27.18% |

1,376,421 items have a single event. A dense float32 user-item matrix would need 225.88 GiB, so sparse CSR is mandatory (20.74 MiB float32). Aggregate metrics can be dominated by a few heavy users, so evaluation must include per-user distributions and cold-start diagnostics.

## 5. Quality findings

| Stored flag | True rows |
|---|---|
| `possible_duplicate_event` | 0 |
| `album_conflict` | 9 |
| `album_conflict_title_mismatch` | 4 |
| `music_service_conflict` | 6 |
| `timestamp_issue` | 0 |
| `user_id_issue` | 0 |
| `recording_id_issue` | 0 |

| Finding | Value |
|---|---|
| Exact `user_id+recording_msid+timestamp` duplicate groups | 0 |
| Exact duplicate excess events | 0 |
| Normalized metadata duplicate-candidate groups | 82,148 |
| Metadata duplicate excess events | 83,000 |
| Largest metadata candidate group | 4 |
| `duration_ms` null share | 63.69% |
| Duration over 24 hours | 2 |
| Played rows | 89,402 |
| Genre non-empty rows / distinct | 623 / 107 |
| Tags non-empty rows / elements / distinct | 4,670 / 6,798 / 581 |

Repeated listens at different times are valid and must not be removed as duplicates. The metadata candidates are a Phase 03 review queue, not a decision to drop rows.

## 6. Provenance and privacy

No local archive, license, notice, consent record or source URL exists; Parquet footer metadata contains only `ARROW:schema` and `pandas`. The files mix Last.fm-importer and Spotify Extended-import populations, so they cannot be treated as a representative ListenBrainz sample (**R-003**, **R-006**). A privacy check found 0 long-name and 0 host-path matches across project text outputs; see `reports/phase02_provenance.md` and `reports/phase02_privacy_check.json`. The small 2022–2025 cohorts are disclosure-sensitive (**R-007**).

## 7. Proposed cleaning and exclusion policy

| ID | Proposed rule | Evidence |
|---|---|---|
| C-01 | Harmonize common types losslessly in P03.2: keep `null` versus `[]` for `tags`; widen `recording_mbid` and `spotify_reference` from `string` to `large_string`; do not cast null-only 2022-2025 tags into an empty list. | R-002; P02.2 schema differences and common representation. |
| C-02 | Retain genuine repeated listens. Do not collapse events by user-item; 5,390,844 rows repeat an existing user-item pair, which alone provides no evidence of duplication. | P02.4/P02.6 repeated events; P02.5 zero same-timestamp exact duplicates. |
| C-03 | Do not drop rows for the stored `possible_duplicate_event` flag; it is false on all 8,095,075 rows. Keep the column for lineage. | P02.5 flag partition. |
| C-04 | Treat the 82,148 normalized metadata duplicate-candidate groups as review candidates, not proven duplicates. Use exact stable IDs in P03.3 to adjudicate evidenced duplicates. Any decision requiring canonical identity waits for the leakage-safe mapping in P03.4. Keep one deterministic representative per confirmed duplicate group and log each exclusion. | P02.5 exact metadata-key groups; max group 4; 83,000 excess events. |
| C-05 | Keep `duration_ms` nullable and never impute it from title or other rows. Flag over-24h values for review; do not use duration as a model feature unless approved in P04. | 63.69% null; 2 rows over 24h; 824 over 1h. |
| C-06 | Do not use title-only merges. Resolve recordings in P03.4 with a valid MBID first and a namespaced MSID fallback; record many-to-many mappings and exclude ambiguous mappings from training features. | MBID on 2.93% of rows; MSID on 100%; many one-to-many mappings. |
| C-07 | Do not fabricate audio or genre features. Genre is non-empty on 623 rows and tags on 4,670 rows, so content features must rely on available metadata only and document the sparsity. | P02.5 genre/tag coverage; no audio fields in the schema. |
| C-08 | Keep `user_name` out of modelling keys and derived artifacts. Model on `user_id`; if a display value is ever needed, use an opaque surrogate. | P02.7 privacy review; R-007. |
| C-09 | Preserve source lineage for every retained and excluded row. Each exclusion receives one primary reason code, and input rows must equal retained plus excluded rows. | Plan P03.1/P03.3; Phase 03 gate. |

## 8. Proposed identity policy

| ID | Proposed rule |
|---|---|
| I-01 | Canonical item key: `mbid:<recording_mbid>` when the MBID is valid and non-empty; otherwise `msid:<recording_msid>`. Never key on title or artist alone. |
| I-02 | User key is `user_id`. `user_name` is not an identity key and is excluded from modelling outputs. |
| I-03 | Build user/item encoders and any identity mapping on training data only; apply them unchanged to validation and test to avoid future-derived information. |
| I-04 | Keep provisional MSID identity until P03.4 resolves canonical items, and report mapping ambiguity rather than silently merging. |

## 9. Proposed temporal split

The table shows the row-based 80/10/10 baseline. Split boundaries use UTC and keep each timestamp group together.

| Split | Start (UTC) | End (UTC) | Rows | Fraction |
|---|---|---|---|---|
| train | 2022-01-01T00:01:23+00:00 | 2026-10-15T22:31:58+00:00 | 6,476,059 | 80.00% |
| validation | 2026-10-15T22:32:36+00:00 | 2026-11-29T10:55:19+00:00 | 809,495 | 10.00% |
| test | 2026-11-29T10:55:20+00:00 | 2026-11-30T00:55:23+00:00 | 809,521 | 10.00% |

**Known risk:** The row-based test window spans 14 hours. Its 809,521 rows include only 6 outside November 29, 2026 (R-005).

Required diagnostics:
- Report train/validation/test user and item coverage, including cold users and cold items.
- Retain November 29 in the primary holdout. During evaluation, report the burst-excluded metric denominators and mark comparisons with insufficient support as inconclusive.
- Report per-user metric distributions, not only aggregate means, because the top 1% of users account for 84.04% of events.
- In P03.5, reassess the two 14-day validation and test windows evaluated in the EDA notebook. Compare row volume on and off November 29 and warm/cold coverage on cleaned data. Set cutoffs before training, without using model scores, and record the actual fractions.

The 14-day option leaves 107,558 test rows outside November 29, compared with 6 under 80/10/10. Its validation window contains 60,025 rows from 170 listeners (32 cold), and its test window contains 1,485,080 rows from 28,444 listeners (28,268 cold). Coverage is measured before cleaning with provisional item IDs. See [the EDA notebook](../notebooks/01_dataset_exploration.ipynb) for per-split listener and item counts. P03.5 sets final cutoffs after cleaning and exclusions.

## 10. Risks and unknowns

| ID | Issue | Required action |
|---|---|---|
| R-002 | Schema/type differences and null-only 2022–2025 tags | Harmonize losslessly in P03.2 |
| R-003 | Provenance, consent and redistribution terms unverified | Owner input before publication; keep private |
| R-005 | 2026-11-29 holds 49.0% of the 2026 file; test window is 14 hours | Burst sensitivity in P03.5; do not freeze blindly |
| R-006 | Annual cohorts differ sharply and earlier users almost all reappear in 2026 | Report warm/cold coverage and avoid representative claims |
| R-007 | Small earlier cohorts are disclosure-sensitive | Private data; synthetic or thresholded public output |
| PV-01…PV-06 | Source URL/query, extraction date, consent, terms, ID stability, archive | Owner decisions recorded in the provenance note |

## 11. Evidence and reproduction

| Report | Content |
|---|---|
| `reports/phase02_file_profile.json` | P02.2 file profile |
| `reports/phase02_temporal_profile.json` | P02.3 temporal profile |
| `reports/phase02_identity_profile.json` | P02.4 identity profile |
| `reports/phase02_quality_profile.json` | P02.5 quality profile |
| `reports/phase02_activity_profile.json` | P02.6 activity profile |
| `reports/phase02_provenance.md` | P02.7 provenance, privacy and license review |
| `reports/phase02_privacy_check.json` | P02.7 aggregate disclosure check |
| `reports/dataset_audit.md` | This consolidated policy report |

```bash
# Re-run the consolidated audit from the verified JSON reports
.venv/bin/python scripts/audit_data.py

# Re-run the full test suite
.venv/bin/python -m pytest -q
```

Source report timestamps (UTC):
- `phase02_file_profile.json`: 2026-12-09T01:14:22+00:00
- `phase02_temporal_profile.json`: 2026-12-09T01:32:17+00:00
- `phase02_identity_profile.json`: 2026-12-09T11:36:44+00:00
- `phase02_quality_profile.json`: 2026-12-09T11:53:21+00:00
- `phase02_activity_profile.json`: 2026-12-09T12:11:14+00:00

## 12. Limitations

- The consolidated report uses saved profiles. The EDA notebook recomputes aggregate split diagnostics from projected source columns.
- Item identity is provisional MSID until P03.4.
- The 2026 file is partial (ends 2026-11-30) and the annual files are not comparable cohorts.
- The provisional cutoffs are row-based and the test window is short; P03.5 must validate or replace them.
- No audio features exist, and genre/tag coverage is too sparse for a content-only model without documented fallbacks.

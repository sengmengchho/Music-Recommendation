# Phase 02 audit design (P02.1)

**Status:** Implemented in P02.1; the P02.2 source-file/`tags` profile, P02.3 temporal profile, P02.4 identity profile, P02.5 quality/coverage profile, P02.6 activity/sparsity profile and P02.7 provenance/privacy review are generated.  
**Scope:** Read-only investigation of the five authorized Parquet files. No cleaning, identity resolution, temporal splitting or model training is performed in Phase 02.

## 1. Inputs and invariants

- Source: the five extracted Parquet files in `data/raw/` (2022–2026), 8,095,075 footer rows and 30 top-level fields per file.
- Raw files are opened read-only. SHA-256 values and `reports/dataset_manifest.json` are not rewritten.
- Every event scan projects an explicit column list; no `SELECT *` scan of event values.
- Schema discovery uses the Parquet footer only, so the 30-field schema can be audited without loading rows.
- Row counts come from the footer and are exact.
- Distinct counts are either exact or explicitly approximate. The method is recorded with every reported number; an estimate is never presented as exact.
- No usernames, raw listener histories or private records are written to reports. Evidence uses aggregate statistics.

## 2. Projected columns

The default event-level projection is defined in `configs/data.yaml` under `audit.projected_columns`:

| Column | Audit purpose |
|---|---|
| `user_id` | User activity, cohort sizes and sparsity |
| `recording_mbid` | Recording identity, null/conflict checks |
| `recording_msid` | MSID fallback and MBID/MSID conflicts |
| `timestamp` | Event ordering and same-time groups |
| `timestamp_utc` | Time-zone consistency and year checks |
| `title` | Metadata conflicts and missingness |
| `artist` | Artist identity and metadata conflicts |
| `album` | Metadata completeness |
| `genre` | Genre coverage by year |
| `tags` | Actual tag values and representation by year |

Other fields (`duration_ms`, `duplicate`, `source`, provenance fields, and so on) are inspected from the footer schema and through targeted scans in P02.2 and P02.5. The projection is a default, not a claim that the remaining fields are irrelevant.

P02.4 uses targeted projections rather than the default list:

| Scan | Projection | Purpose |
|---|---|---|
| Cardinality and nulls | `user_id`, `user_name`, `recording_mbid`, `recording_msid`, `title`, `artist`, `artist_names`, `artist_mbids` | Exact low-cardinality counts for all years; exact 2022–2025 high-cardinality counts; sampled 2026 high-cardinality estimates |
| Repeated listens | `user_id`, `recording_msid`, `timestamp` | Unique user-item pairs and same-timestamp/excess-event checks |

`iter_audit_batches` accepts an explicit projection per scan, validates it against the file schema and still enforces the batch memory budget. Projection choice is recorded in the JSON report so the count method can be reproduced.

P02.5 scans the union of these targeted fields in one bounded pass:

| Scan | Projection | Purpose |
|---|---|---|
| Flags and conflicts | `possible_duplicate_event`, `album_conflict`, `album_conflict_title_mismatch`, `music_service_conflict`, `timestamp_issue`, `user_id_issue`, `recording_id_issue` | Boolean flag partitions and stored-conflict counts |
| Duration and played time | `duration_ms`, `played_ms` | Null/zero/negative checks, implausible thresholds and played-to-duration comparisons |
| Provenance | `duration_source`, `played_source`, `album_source`, `submission_client`, `submission_client_source`, `music_service`, `music_service_source`, `spotify_reference` | Null/empty/distinct coverage and label variants |
| Genre and tags | `genre`, `tags` | Coverage by year; tag elements and distinct values |
| Duplicate candidates | `user_id`, `recording_msid`, `timestamp`, `title`, `artist` | Exact user/MSID/time and normalized user/time/title/artist keys |

The P02.5 projection is site-specific and does not mean the default 10-column audit projection has changed.

P02.6 uses one bounded activity pass plus a small label-lookup pass:

| Scan | Projection | Purpose |
|---|---|---|
| Activity and pairs | `user_id`, `recording_msid`, `title`, `artist` | Exact user/item/pair hash unions, count distributions, repeated events and overlap |
| Top-item labels | `recording_msid`, `title`, `artist` | Public labels for the top 20 item hashes only |

Users, items and unique user-item pairs are exact 64-bit hash unions. The item universe is the distinct MSIDs observed in the source, not a complete catalog. Global items-per-user is reported as an average while the distribution is computed per file. User overlap is the exact intersection of IDs observed in each nominal-year file; it is not proof of the same person. A dense matrix is rejected; CSR estimates use float32/float64 values plus int32 indices and the observed user count.

## 3. Batch policy

| Setting | Value | Rationale |
|---|---|---|
| Batch size | 100,000 rows | 81 batches over 8,095,075 rows; bounded working set |
| Projection | 10 columns | Avoids decoding all 30 fields per scan |
| IO threads | 1 | Deterministic memory use; row order preserved |
| Batch order | Parquet row order | Supports row-group targeting and reproducible samples |

`iter_batches` validates the projection, batch size and row-group indices before reading. `iter_audit_batches` estimates the decoded batch size from the projected Arrow schema before opening the event scan and fails fast if the estimate exceeds the configured budget. The estimate includes 1 byte per field for validity overhead and uses configurable assumptions for variable-width values (`assumed_string_bytes`, `assumed_list_items`).

At the configured values the pre-flight estimate is 39.9 MiB per 100,000-row batch for 2022–2025 (where `tags` is Arrow `null`) and 88.7 MiB for 2026 (where `tags` is `list<string>`), all below the 256 MiB budget. The measured first-batch `nbytes` was 14.9–15.5 MiB. The P02.2 tags scan used bounded batches and completed in 7.13s with a maximum RSS of about 123 MiB.

The P02.3 temporal scan also uses bounded batches, but it keeps the valid integer timestamps so that global same-time groups and cutoffs are exact. That is a separate, measured allocation: 8,095,075 `int64` values (about 62 MiB) plus NumPy sort/unique workspace. The full P02.3 run completed in 17.42s with a maximum RSS of about 510 MiB, below the ~1 GiB audit target but above the per-batch 256 MiB budget. The batch budget continues to govern decoded batch memory; it is not a cap on the exact global grouping allocation.

The P02.4 identity scan uses two bounded passes (identity/cardinality and repeated listens) with targeted projections. It holds exact distinct sets for 2022–2025 low/high-cardinality fields and bounded conflict maps, but it does not hold all 8,095,075 rows. The full P02.4 run completed in 34.62s with a maximum RSS of 810,444 KB (~792 MiB), below the ~1 GiB audit target. The 2026 high-cardinality fields use the 1,000,000-row systematic sample, and 2026 estimates are never added to the exact 2022–2025 unions.

The P02.5 quality scan keeps two 64-bit duplicate-key hash arrays for exact global grouping plus bounded provenance counters and duration/played samples; it still does not hold all 8,095,075 rows as a DataFrame. The full P02.5 run completed in 27.81s with a maximum RSS of 918,320 KB (~897 MiB), below the ~1 GiB audit target but higher than P02.4 because of the duplicate-key arrays. If more headroom is needed, the duplicate-key computation can be split into separate passes before the batch size is reduced.

The P02.6 activity scan keeps exact 64-bit hashes for every valid user item and user-item pair, plus per-user counters and bounded rank/Lorenz points. That is the main measured allocation: about 8.1M item hashes and 8.1M pair hashes (roughly 130 MiB) plus concatenation workspace, and it still does not hold all rows as a DataFrame. The full P02.6 run completed in 33.62s with a maximum RSS of 817,076 KB (~798 MiB), below the ~1 GiB audit target. A second bounded pass retrieves labels only for the top 20 items. If headroom is needed, per-file hash arrays can be released after global aggregation or the pair union can be computed incrementally; sparse CSR is the required feature representation (dense float32 is 225.88 GiB).

## 4. Exact and approximate count policy

`audit.counts.mode` controls distinct counts:

- `auto` (default): exact when a file has at most `exact_max_rows` rows; otherwise approximate.
- `exact`: force exact counting and record why the memory cost is acceptable.
- `approximate`: force the documented estimator.

The current `auto` threshold is 2,000,000 rows. Under it, 2022–2025 are eligible for exact distinct counts; 2026 (2,810,946 rows) takes the approximate path unless a per-column override is justified and recorded.

For approximate counts the audit will use a deterministic systematic sample of `approximate_sample_rows` (1,000,000) rows with `sample_seed` controlling the starting offset. It will report:

1. the observed distinct count in the sample;
2. the sample fraction;
3. a bias-corrected Chao1 estimate for unseen values;
4. an explicit `method: approximate` label and the limitation that the estimate is not a unique-event count.

For the combined dataset, a full exact distinct count is allowed only when the counter's measured memory stays within the resource budget (for example, a low-cardinality column whose distinct set is small). Otherwise the per-file exact/approximate results and the documented estimator are reported. Exact and approximate values are never summed or compared as if they were the same quantity.

`count_rows` always uses the exact footer count; no sampling is applied to row reconciliation.

## 5. Resource budget

Measured at P02.1 design time in the WSL environment:

| Resource | Measured value | Audit target |
|---|---|---|
| Available RAM | 6.8 GiB (7.4 GiB total) | Keep the audit process below ~1 GiB working memory |
| Free disk on the data volume | 129 GiB | Reports and small intermediate evidence only |
| Logical CPUs | 16 | Single-threaded audit batches by default |

Rules:

- One batch and one counter at a time; no full-file pandas DataFrames.
- No dense user-item or item-item matrices in Phase 02.
- Exact distinct counters are bounded by measured cardinality, not by row count alone.
- If a scan approaches the memory target, stop, record the measurement and reduce the batch size or projection before continuing.
- Reports contain aggregate counts and distributions, not raw rows.

## 6. Evidence outputs

| Output | Content |
|---|---|
| `reports/phase02_file_profile.json` / `.md` | Per-file footer metadata, Arrow types, null/type profiles, actual `tags` values and proposed common representation (generated in P02.2) |
| `reports/phase02_temporal_profile.md` / `.json` | Timestamp ranges, invalid values, year mismatches, same-time groups, top UTC days, provisional group-safe cutoffs and checks (generated in P02.3) |
| `reports/phase02_identity_profile.md` / `.json` | User, recording and artist counts; null/conflict and repeated-listen findings (generated in P02.4) |
| `reports/phase02_quality_profile.md` / `.json` | Duplicate flags, metadata conflicts, duration/played validity, provenance and genre/tag coverage (generated in P02.5) |
| `reports/phase02_activity_profile.md` / `.json` / `.png` | Users, items, pairs, popularity, long tail, overlap, sparsity and resource feasibility (generated in P02.6) |
| `reports/phase02_provenance.md` | Provenance, sampling/completeness, privacy, license/redistribution unknowns, risks and owner decisions (generated in P02.7) |
| `reports/phase02_privacy_check.json` | Aggregate username/host-path disclosure scan; counts and relative paths only (generated in P02.7) |
| `reports/phase02_completion_report.md` | Task results, cleaning/identity/split proposal, gate checklist and owner decision request |

All outputs are aggregate. Any temporary per-user or per-recording working file stays under ignored `artifacts/` or `data/quarantine/` and is not committed.

### 6.1 Provenance and privacy method (P02.7)

P02.7 reads only the Parquet footer and, for the privacy probe, the `user_name` column:

| Check | Method | Output |
|---|---|---|
| Source integrity | Footer row counts, sizes, SHA-256 against `reports/dataset_manifest.json` | Aggregate integrity result |
| Provenance signals | Footer key-value keys plus existing P02.5 provenance counters; no external lookup | Source-level summary and unknowns |
| Username disclosure | Exact `user_name` set; exact-substring test for names ≥12 chars against project text outputs; host-path regex scan | Counts and relative paths only |
| Cohort disclosure | User counts and per-user medians from P02.6 | Narrative risk note |

The checker never prints or writes a name. Names shorter than 12 characters are excluded from substring testing because exact matching would produce false positives; that limitation is recorded in the JSON evidence. The check is re-run before any release.

## 7. Failure handling

- Missing or unreadable source file: stop the affected scan, record a linked issue and do not claim partial totals as complete.
- Batch estimate above budget: fail fast with a configuration error; reduce the batch size or projection.
- Unexpected Arrow type or `tags` representation: record the actual type/value profile; do not silently cast.
- Count method mismatch or reconciliation failure: report both values and the method; resolve before the phase report.
- Any proposed cleaning rule is a proposal only in Phase 02; no raw or interim data is produced until Phase 03 is authorized.

## 8. Out of scope

Cleaning, exclusion application, identity merges, split cutoffs, feature matrices, model training, test scoring, the Streamlit application and Phase 03 work. Those remain locked until the Phase 02 gate is approved.

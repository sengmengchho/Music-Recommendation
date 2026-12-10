# Phase 02 identity and interaction profile (P02.4)

**Generated:** 2026-12-09T11:36:44+00:00  
**Scope:** Read-only audit of users, recording/artist identifiers, null IDs, MBID/MSID and name conflicts, one-to-many mappings and repeated listens. No cleaning, identity merge or split was applied.  
**Source:** `data/raw/` (aggregate evidence only).

## 1. Per-file user and recording counts

| File | Year | Rows | User IDs | User names | Rec. MBIDs | Rec. MSIDs | Titles | Count method |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `listenbrainz_2022_prepared.parquet` | 2022 | 1,060,932 | 107 | 107 | 2,652 | 345,528 | 238,768 | `exact` |
| `listenbrainz_2023_prepared.parquet` | 2023 | 1,260,390 | 117 | 117 | 3,891 | 382,714 | 270,049 | `exact` |
| `listenbrainz_2024_prepared.parquet` | 2024 | 1,461,927 | 125 | 125 | 5,225 | 396,597 | 278,589 | `exact` |
| `listenbrainz_2025_prepared.parquet` | 2025 | 1,500,880 | 135 | 135 | 6,417 | 433,381 | 305,594 | `exact` |
| `listenbrainz_2026_prepared.parquet` | 2026 | 2,810,946 | 28,458 | 28,458 | 121,043 | 2,204,509 (observed 550,553) | 894,694 (observed 356,558) | `chao1_systematic_sample` |

## 2. Per-file artist counts

| File | Year | Scalar artists | Artist-name elements | Artist-MBID elements |
|---|---:|---:|---:|---:|
| `listenbrainz_2022_prepared.parquet` | 2022 | 76,792 | 2,484 | 896 |
| `listenbrainz_2023_prepared.parquet` | 2023 | 81,778 | 1,445 | 1,522 |
| `listenbrainz_2024_prepared.parquet` | 2024 | 87,494 | 1,215 | 1,816 |
| `listenbrainz_2025_prepared.parquet` | 2025 | 90,749 | 2,721 | 2,616 |
| `listenbrainz_2026_prepared.parquet` | 2026 | 296,113 (observed 139,599) | 93,531 | 35,288 |

**Key findings:**

- Exact distinct users (user_id): 28,459.
- Exact distinct user names: 28,459.
- Exact distinct recording MBIDs: 131,571.
- Exact distinct artist MBIDs (elements): 36,504.
- Exact distinct artist names (elements): 95,907.
- Exact distinct recording MSIDs in 2022–2025: 1,139,305 (exact 64-bit hash union).
- Exact distinct titles in 2022–2025: 703,434 (exact 64-bit hash union).
- Exact distinct artists in 2022–2025: 206,354 (exact 64-bit hash union).
- 2026 recording_msid is estimated at 2,204,509 from a 35.6% systematic sample (observed 550,553).
- 2026 title is estimated at 894,694 from a 35.6% systematic sample (observed 356,558).
- 2026 artist is estimated at 296,113 from a 35.6% systematic sample (observed 139,599).
- Recording MBID present on 237,011 rows (2.93%); recording MSID present on 8,095,075 rows (100.00%).
- Rows with no usable user ID: 0; no user name: 0; no recording MBID: 7,858,064; no recording MSID: 0; no usable recording ID: 0.
- Rows with no scalar artist: 0; no artist names: 7,478,365; no artist MBIDs: 7,825,378; no usable artist ID: 0; no title: 0.
- Structured artist names are present on 616,710 rows (7.62%) and artist MBIDs on 269,697 rows (3.33%).
- Rows flagged by user_id_issue: 0; by recording_id_issue: 0.
- User base: 2026 has 28,458 users; 2022–2025 files have 107–135 each; the combined exact union is 28,459.
- Recording MBID coverage: 192,669 rows in 2026 versus 44,342 rows in 2022–2025; 2026 contributes 121,043 of 131,571 distinct MBIDs.
- No same-user/same-item/same-timestamp duplicate groups were found; all repeated events occur at different timestamps.
- user_id/user_name: 8,095,075 rows with both values; 28,459 left keys, 28,459 right keys, 28,459 distinct pairs; 0 left keys map to multiple right values (max 1); 0 right keys map to multiple left values (max 1); 0 artist-list length mismatches.
- recording_msid/recording_mbid: 237,011 rows with both values; 155,371 left keys, 131,571 right keys, 156,117 distinct pairs; 735 left keys map to multiple right values (max 3); 15,309 right keys map to multiple left values (max 17); 0 artist-list length mismatches.
- artist_mbid/artist_name: 143,443 rows with both values; 25,562 left keys, 27,321 right keys, 27,889 distinct pairs; 1,771 left keys map to multiple right values (max 49); 512 right keys map to multiple left values (max 18); 2,188 artist-list length mismatches.
- 2022: sample 1,060,932 rows; 1,060,932 rows in scope; 379,455 unique user-MSID pairs; 681,477 repeated events; 0 same-timestamp duplicate groups with 0 excess events; 681,477 different-time repeats; max same-timestamp group 1.
- 2023: sample 1,260,390 rows; 1,260,390 rows in scope; 425,064 unique user-MSID pairs; 835,326 repeated events; 0 same-timestamp duplicate groups with 0 excess events; 835,326 different-time repeats; max same-timestamp group 1.
- 2024: sample 1,461,927 rows; 1,461,927 rows in scope; 444,705 unique user-MSID pairs; 1,017,222 repeated events; 0 same-timestamp duplicate groups with 0 excess events; 1,017,222 different-time repeats; max same-timestamp group 1.
- 2025: sample 1,500,880 rows; 1,500,880 rows in scope; 486,902 unique user-MSID pairs; 1,013,978 repeated events; 0 same-timestamp duplicate groups with 0 excess events; 1,013,978 different-time repeats; max same-timestamp group 1.
- 2026: sample 1,000,000 rows; 1,000,000 rows in scope; 648,875 unique user-MSID pairs; 351,125 repeated events; 0 same-timestamp duplicate groups with 0 excess events; 351,125 different-time repeats; max same-timestamp group 1.

## 3. Global distinct counts

| Field | Unit | Method | Count | Sample | f1/f2 |
|---|---|---|---:|---:|---:|
| `user_id` | rows | `exact` | 28,459 | exact | — |
| `user_name` | rows | `exact` | 28,459 | exact | — |
| `recording_mbid` | rows | `exact` | 131,571 | exact | — |
| `artist_mbid` | elements | `exact` | 36,504 | exact | — |
| `artist_name` | elements | `exact` | 95,907 | exact | — |
| `recording_msid_2022_2025` | rows | `exact_64bit_hash_union` | 1,139,305 (exact 64-bit hash union) | exact | — |
| `title_2022_2025` | rows | `exact_64bit_hash_union` | 703,434 (exact 64-bit hash union) | exact | — |
| `artist_2022_2025` | elements | `exact_64bit_hash_union` | 206,354 (exact 64-bit hash union) | exact | — |
| `recording_msid_2026` | rows | `chao1_systematic_sample` | 2,204,509 (observed 550,553) | 1,000,000 (35.58%) | 435,039/57,214 |
| `title_2026` | rows | `chao1_systematic_sample` | 894,694 (observed 356,558) | 1,000,000 (35.58%) | 235,596/51,572 |
| `artist_2026` | rows | `chao1_systematic_sample` | 296,113 (observed 139,599) | 1,000,000 (35.58%) | 79,410/20,145 |

Approximate counts use Chao1 on a deterministic systematic sample; `f1`/`f2` are singleton/doubleton counts in the sample. The systematic sample is not a simple random sample, so the estimate is a rough upper-range indicator, not a unique-event count. Bounds and exact per-file methods are recorded in the JSON profile.

## 4. Null and missing identity fields

### Scalar fields

| Field | Null rows | Non-null rows |
|---|---:|---:|
| `user_id` | 0 | 8,095,075 |
| `user_name` | 0 | 8,095,075 |
| `recording_mbid` | 7,858,064 | 237,011 |
| `recording_msid` | 0 | 8,095,075 |
| `title` | 0 | 8,095,075 |
| `artist` | 0 | 8,095,075 |

### List fields

| Field | Null lists | Empty lists | Non-empty lists | Elements | Null elements |
|---|---:|---:|---:|---:|---:|
| `artist_names` | 7,478,365 | 0 | 616,710 | 742,640 | 0 |
| `artist_mbids` | 7,825,378 | 0 | 269,697 | 298,593 | 0 |

### Missing usable identifiers

| Missing identity measure | Rows |
|---|---:|
| No user ID | 0 |
| No user name | 0 |
| No recording MBID | 7,858,064 |
| No recording MSID | 0 |
| No usable recording ID | 0 |
| No scalar artist | 0 |
| No artist names | 7,478,365 |
| No artist MBIDs | 7,825,378 |
| No usable artist ID | 0 |
| No title | 0 |
| `user_id_issue` true | 0 |
| `recording_id_issue` true | 0 |

## 5. Identifier conflicts and one-to-many mappings

| Mapping | Rows with both | Distinct left | Distinct right | Distinct pairs | Left→multiple right | Right→multiple left | Max right/left | Max left/right | Length mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| user_id/user_name | 8,095,075 | 28,459 | 28,459 | 28,459 | 0 | 0 | 1 | 1 | 0 |
| recording_msid/recording_mbid | 237,011 | 155,371 | 131,571 | 156,117 | 735 | 15,309 | 3 | 17 | 0 |
| artist_mbid/artist_name | 143,443 | 25,562 | 27,321 | 27,889 | 1,771 | 512 | 49 | 18 | 2,188 |

Length mismatches apply only to the artist list mapping; they are zero for the user and recording mappings. A one-to-many mapping does not by itself identify an error: it may reflect metadata updates, aliases or identity collisions that Phase 03 must resolve.

## 6. Repeated listens and same-timestamp candidates

| File | Rows | Sample rows | Rows in scope | Rows without MSID | Unique user-item pairs | Repeated events | Same-timestamp groups | Same-timestamp excess | Different-time repeats | Max group | Method |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `listenbrainz_2022_prepared.parquet` | 1,060,932 | 1,060,932 | 1,060,932 | 0 | 379,455 | 681,477 | 0 | 0 | 681,477 | 1 | `exact_64bit_hash` |
| `listenbrainz_2023_prepared.parquet` | 1,260,390 | 1,260,390 | 1,260,390 | 0 | 425,064 | 835,326 | 0 | 0 | 835,326 | 1 | `exact_64bit_hash` |
| `listenbrainz_2024_prepared.parquet` | 1,461,927 | 1,461,927 | 1,461,927 | 0 | 444,705 | 1,017,222 | 0 | 0 | 1,017,222 | 1 | `exact_64bit_hash` |
| `listenbrainz_2025_prepared.parquet` | 1,500,880 | 1,500,880 | 1,500,880 | 0 | 486,902 | 1,013,978 | 0 | 0 | 1,013,978 | 1 | `exact_64bit_hash` |
| `listenbrainz_2026_prepared.parquet` | 2,810,946 | 1,000,000 | 1,000,000 | 0 | 648,875 | 351,125 | 0 | 0 | 351,125 | 1 | `systematic_sample_64bit_hash` |

The 2026 repeat counts are based on the 1,000,000-row systematic sample and are not scaled to the full 2,810,946 rows. The same-timestamp columns count groups with more than one event for the same user and MSID at the same integer second; excess events are events beyond the first in each such group.

## 7. Checks

| Check | Result |
|---|---|
| `rows_reconcile` | PASS |
| `null_partitions_valid` | PASS |
| `distinct_methods_labeled` | PASS |
| `repeated_events_non_negative` | PASS |
| `same_timestamp_excess_within_repeats` | PASS |
| `repeat_rows_reconcile` | PASS |
| `sampled_rows_bounded` | PASS |
| `artist_length_mismatches_counted` | PASS |

## 8. Reproduce

```bash
.venv/bin/python scripts/audit_identity.py
```

## 9. Limitations

- This is a raw audit; no cleaning, identity merge or split was applied.
- Low-cardinality fields are exact; high-cardinality 2026 fields use a deterministic 1M-row systematic sample and Chao1. Estimates are not unique-event counts and are not added to exact counts.
- Cross-year high-cardinality unions use deterministic 64-bit hashes; a collision is extremely unlikely but not mathematically impossible.
- Repeated-listen pair/triple counts also use deterministic 64-bit hashes; collision risk is negligible.
- Distinct counts exclude null and empty-string values; null profiles still count nulls separately.
- Repeated listens are not all duplicates. Same-timestamp groups are duplicate candidates and require the P02.5 duplicate investigation.
- Repeated-listen counts use `recording_msid` provisionally; MBID/MSID identity resolution is deferred to Phase 03.
- Artist name/MBID pairs are aligned by list position; rows with length mismatches are counted but not force-aligned.
- Cross-file unique user-item pairs and sparsity are deferred to P02.6.
- No usernames, raw listener histories or host paths are included.

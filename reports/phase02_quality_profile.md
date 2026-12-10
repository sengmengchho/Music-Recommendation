# Phase 02 quality profile (P02.5)

Generated: 2026-12-09T11:53:21+00:00

Source: five extracted Parquet files in `data/raw`; **8,095,075 rows**. Read-only aggregate audit.

## Key findings

- `possible_duplicate_event` is true on 0 rows (0.00%); the stored flag does not identify any duplicate in this dataset.
- Stored metadata conflict flags: album_conflict 9, album_conflict_title_mismatch 4, music_service_conflict 6.
- Exact duplicate candidates: 0 groups with 0 excess events on the user/MSID/timestamp key; 82,148 groups with 83,000 excess events on the normalized user/timestamp/title/artist key.
- `duration_ms` is null on 5,155,598 of 8,095,075 rows (63.69%); 824 rows exceed one hour, 73 exceed six hours and 2 exceed 24 hours; max 1,730,455,161 ms.
- `played_ms` is present on 89,402 rows; 11,518 exceed `duration_ms`, 454 exceed twice the duration and 252 exceed ten times it.
- Genre is non-empty on 623 rows (0.01%); tags are present on 4,670 rows with 6,798 elements and 581 distinct tag values.
- `spotify_reference` is non-null on 381,001 rows (4.71%).
- 2022: 1,060,932 rows; duration null 65.69%; genre non-empty 0; tags non-empty 0; metadata duplicate groups 97.
- 2023: 1,260,390 rows; duration null 65.32%; genre non-empty 0; tags non-empty 0; metadata duplicate groups 772.
- 2024: 1,461,927 rows; duration null 69.06%; genre non-empty 0; tags non-empty 0; metadata duplicate groups 250.
- 2025: 1,500,880 rows; duration null 72.69%; genre non-empty 0; tags non-empty 0; metadata duplicate groups 38.
- 2026: 2,810,946 rows; duration null 54.61%; genre non-empty 623; tags non-empty 4,670; metadata duplicate groups 80,991.

## 1. Duplicate and conflict flags

| Flag | Rows | True | False | Null |
|---|---:|---:|---:|---:|
| `possible_duplicate_event` | 8,095,075 | 0 | 8,095,075 | 0 |
| `album_conflict` | 8,095,075 | 9 | 8,095,066 | 0 |
| `album_conflict_title_mismatch` | 8,095,075 | 4 | 8,095,071 | 0 |
| `music_service_conflict` | 8,095,075 | 6 | 8,095,069 | 0 |
| `timestamp_issue` | 8,095,075 | 0 | 8,095,075 | 0 |
| `user_id_issue` | 8,095,075 | 0 | 8,095,075 | 0 |
| `recording_id_issue` | 8,095,075 | 0 | 8,095,075 | 0 |

The stored `possible_duplicate_event` flag is false on every row. Duplicate candidates are therefore derived independently below.

## 2. Duration validity

| File | Rows | Null | Non-null | <=0 | <1s | >1h | >6h | >24h | Min ms | p50 ms | p99 ms | Max ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `listenbrainz_2022_prepared.parquet` | 1,060,932 | 696,904 | 364,028 | 0 | 0 | 4 | 0 | 0 | 2,000.00 | 217,603.00 | 577,242.00 | 10,828,190.00 |
| `listenbrainz_2023_prepared.parquet` | 1,260,390 | 823,230 | 437,160 | 0 | 0 | 6 | 0 | 0 | 1,040.00 | 210,493.00 | 529,973.60 | 4,452,124.00 |
| `listenbrainz_2024_prepared.parquet` | 1,461,927 | 1,009,580 | 452,347 | 0 | 0 | 26 | 0 | 0 | 2,099.00 | 210,873.00 | 557,871.44 | 5,596,182.00 |
| `listenbrainz_2025_prepared.parquet` | 1,500,880 | 1,090,946 | 409,934 | 0 | 0 | 44 | 0 | 0 | 2,866.00 | 215,906.00 | 560,586.00 | 5,750,870.00 |
| `listenbrainz_2026_prepared.parquet` | 2,810,946 | 1,534,938 | 1,276,008 | 0 | 3 | 744 | 73 | 2 | 1.00 | 202,760.00 | 580,002.88 | 1,730,455,161.00 |
| **Global** | 8,095,075 | 5,155,598 | 2,939,477 | 0 | 3 | 824 | 73 | 2 | 1.00 | 210,496.00 | 560,586.00 | 1,730,455,161.00 |

## 3. Played-time validity

| File | Rows | Null | Positive | <=0 | With duration | > duration | >1.5x | >2x | >10x | >24h | p50 ms | Max ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `listenbrainz_2022_prepared.parquet` | 1,060,932 | 1,060,932 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | — | — |
| `listenbrainz_2023_prepared.parquet` | 1,260,390 | 1,249,905 | 10,485 | 0 | 10,485 | 0 | 0 | 0 | 0 | 0 | 180,962.00 | 491,485.00 |
| `listenbrainz_2024_prepared.parquet` | 1,461,927 | 1,449,290 | 12,637 | 0 | 12,637 | 1,268 | 0 | 0 | 0 | 0 | 191,564.00 | 723,627.00 |
| `listenbrainz_2025_prepared.parquet` | 1,500,880 | 1,481,642 | 19,238 | 0 | 19,238 | 3,615 | 48 | 36 | 3 | 0 | 172,320.50 | 10,836,031.00 |
| `listenbrainz_2026_prepared.parquet` | 2,810,946 | 2,763,904 | 47,042 | 0 | 47,026 | 6,635 | 486 | 418 | 249 | 2 | 192,000.00 | 148,261,322.00 |
| **Global** | 8,095,075 | 8,005,673 | 89,402 | 0 | 89,386 | 11,518 | 534 | 454 | 252 | 2 | 185,373.00 | 148,261,322.00 |

Played values are compared with `duration_ms` only where both are present.

## 4. Provenance coverage

| Field | Rows | Null | Empty | Non-empty | Distinct | Method | Top values |
|---|---:|---:|---:|---:|---:|---|---|
| `duration_source` | 8,095,075 | 5,155,598 | 0 | 2,939,477 | 4 | `exact_value_counts` | `duration_ms` (2,760,574), `track_metadata.additional_info.duration` (178,810), `track_metadata.duration_ms` (88), `track_metadata.addtional_info.duration_ms` (5) |
| `played_source` | 8,095,075 | 8,005,673 | 0 | 89,402 | 2 | `exact_value_counts` | `track_metadata.additional_info.duration_played_ms` (63,803), `track_metadata.additional_info.duration_played` (25,599) |
| `album_source` | 8,095,075 | 417,835 | 0 | 7,677,240 | 3 | `exact_value_counts` | `album` (7,659,178), `track_metadata.additional_info.release_name` (18,016), `track_metadata.album_name` (46) |
| `submission_client` | 8,095,075 | 386,431 | 0 | 7,708,644 | 535 | `exact_value_counts` | `ListenBrainz lastfm importer v2` (4,229,158), `Spotify Extended Streaming History Importer` (1,818,838), `listenbrainz` (332,548), `navidrome` (192,191), `Audioscrobbler Archive Importer` (166,898) |
| `submission_client_source` | 8,095,075 | 386,431 | 0 | 7,708,644 | 3 | `exact_value_counts` | `track_metadata.additional_info.submission_client` (7,708,523), `track_metadata.submission_client` (116), `track_metadata.addtional_info.submission_client` (5) |
| `music_service` | 8,095,075 | 5,586,480 | 0 | 2,508,595 | 109 | `exact_value_counts` | `spotify` (2,206,471), `libre.fm` (90,121), `apple music` (81,346), `last.fm` (40,078), `youtube music` (36,792) |
| `music_service_source` | 8,095,075 | 5,586,480 | 0 | 2,508,595 | 3 | `exact_value_counts` | `track_metadata.additional_info.music_service` (2,419,036), `track_metadata.additional_info.music_service_name` (89,502), `track_metadata.music_service` (57) |
| `spotify_reference` | 8,095,075 | 7,714,074 | 0 | 381,001 | — | `coverage_only` | — |

## 5. Genre and tag coverage by year

| File | Rows | Genre null | Genre non-empty | Genre distinct | Tags null | Tags non-empty | Tag elements | Distinct tags |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `listenbrainz_2022_prepared.parquet` | 1,060,932 | 100.00% | 0 | 0 | 1,060,932 | 0 | 0 | 0 |
| `listenbrainz_2023_prepared.parquet` | 1,260,390 | 100.00% | 0 | 0 | 1,260,390 | 0 | 0 | 0 |
| `listenbrainz_2024_prepared.parquet` | 1,461,927 | 100.00% | 0 | 0 | 1,461,927 | 0 | 0 | 0 |
| `listenbrainz_2025_prepared.parquet` | 1,500,880 | 100.00% | 0 | 0 | 1,500,880 | 0 | 0 | 0 |
| `listenbrainz_2026_prepared.parquet` | 2,810,946 | 99.98% | 623 | 107 | 2,806,276 | 4,670 | 6,798 | 581 |
| **Global** | 8,095,075 | 99.99% | 623 | 107 | 8,090,405 | 4,670 | 6,798 | 581 |

## 6. Duplicate candidates

| Scope | Key | Rows with key | Rows without key | Distinct keys | Groups >1 | Excess events | Max group |
|---|---|---:|---:|---:|---:|---:|---:|
| global | `user_id+recording_msid+timestamp` | 8,095,075 | 0 | 8,095,075 | 0 | 0 | 1 |
| global | `user_id+timestamp+title+artist` | 8,095,075 | 0 | 8,012,075 | 82,148 | 83,000 | 4 |
| `listenbrainz_2022_prepared.parquet` | `user_id+recording_msid+timestamp` | 1,060,932 | 0 | 1,060,932 | 0 | 0 | 1 |
| `listenbrainz_2022_prepared.parquet` | `user_id+timestamp+title+artist` | 1,060,932 | 0 | 1,060,835 | 97 | 97 | 2 |
| `listenbrainz_2023_prepared.parquet` | `user_id+recording_msid+timestamp` | 1,260,390 | 0 | 1,260,390 | 0 | 0 | 1 |
| `listenbrainz_2023_prepared.parquet` | `user_id+timestamp+title+artist` | 1,260,390 | 0 | 1,259,618 | 772 | 772 | 2 |
| `listenbrainz_2024_prepared.parquet` | `user_id+recording_msid+timestamp` | 1,461,927 | 0 | 1,461,927 | 0 | 0 | 1 |
| `listenbrainz_2024_prepared.parquet` | `user_id+timestamp+title+artist` | 1,461,927 | 0 | 1,461,677 | 250 | 250 | 2 |
| `listenbrainz_2025_prepared.parquet` | `user_id+recording_msid+timestamp` | 1,500,880 | 0 | 1,500,880 | 0 | 0 | 1 |
| `listenbrainz_2025_prepared.parquet` | `user_id+timestamp+title+artist` | 1,500,880 | 0 | 1,500,842 | 38 | 38 | 2 |
| `listenbrainz_2026_prepared.parquet` | `user_id+recording_msid+timestamp` | 2,810,946 | 0 | 2,810,946 | 0 | 0 | 1 |
| `listenbrainz_2026_prepared.parquet` | `user_id+timestamp+title+artist` | 2,810,946 | 0 | 2,729,103 | 80,991 | 81,843 | 4 |

The normalized metadata key lowercases and strips `title` and `artist`. A duplicate candidate is not a confirmed duplicate and no row was removed.

## 7. Checks

| Check | Result |
|---|---|
| `rows_reconcile` | PASS |
| `flag_partitions_valid` | PASS |
| `duration_partition_valid` | PASS |
| `played_partition_valid` | PASS |
| `played_duration_subset_valid` | PASS |
| `provenance_partitions_valid` | PASS |
| `genre_partition_valid` | PASS |
| `tags_partition_valid` | PASS |
| `duplicate_keys_reconcile` | PASS |

## 8. Reproduce

```bash
.venv/bin/python scripts/audit_quality.py
```

## 9. Limitations

- This is a raw audit; no cleaning, duplicate removal, identity merge or split was applied.
- Duplicate flags are reported as stored; a false flag does not prove an event is unique.
- Duplicate candidates use exact 64-bit hashes; collision risk is negligible but not zero.
- Repeated listens at different timestamps are not duplicates.
- Duration and played quantiles come from a deterministic systematic sample; counts and thresholds are exact.
- Played-to-duration comparisons use only rows where both values are present.
- `spotify_reference` is coverage-only; its high-cardinality values are not materialised.
- No usernames, raw listener histories or host paths are included.

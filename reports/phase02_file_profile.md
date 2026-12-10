# Phase 02 source-file and tags profile (P02.2)

**Generated:** 2026-12-09T01:14:22+00:00  
**Scope:** Read-only profile of the five authorized Parquet files. No cleaning, identity resolution or temporal splitting was applied.  
**Source:** `data/raw/` (aggregate evidence only).

## 1. File summary

| File | Rows | Row groups | Fields | Tags type | Null tag rows | Empty lists | Non-empty | Distinct tags | Reconciled |
|---|---:|---:|---:|---|---:|---:|---:|---:|---|
| `listenbrainz_2022_prepared.parquet` | 1,060,932 | 2 | 30 | `null` | 1,060,932 | 0 | 0 | 0 | yes |
| `listenbrainz_2023_prepared.parquet` | 1,260,390 | 2 | 30 | `null` | 1,260,390 | 0 | 0 | 0 | yes |
| `listenbrainz_2024_prepared.parquet` | 1,461,927 | 2 | 30 | `null` | 1,461,927 | 0 | 0 | 0 | yes |
| `listenbrainz_2025_prepared.parquet` | 1,500,880 | 2 | 30 | `null` | 1,500,880 | 0 | 0 | 0 | yes |
| `listenbrainz_2026_prepared.parquet` | 2,810,946 | 3 | 30 | `list<string>` | 2,806,276 | 0 | 4,670 | 581 | yes |

## 2. Row reconciliation

| File | Footer rows | Row-group sum | Scanned tags rows | Matches |
|---|---:|---:|---:|---|
| `listenbrainz_2022_prepared.parquet` | 1,060,932 | 1,060,932 | 1,060,932 | yes |
| `listenbrainz_2023_prepared.parquet` | 1,260,390 | 1,260,390 | 1,260,390 | yes |
| `listenbrainz_2024_prepared.parquet` | 1,461,927 | 1,461,927 | 1,461,927 | yes |
| `listenbrainz_2025_prepared.parquet` | 1,500,880 | 1,500,880 | 1,500,880 | yes |
| `listenbrainz_2026_prepared.parquet` | 2,810,946 | 2,810,946 | 2,810,946 | yes |

## 3. Tags by year

| Year | Rows | Null | Empty lists | Non-empty | Elements | Null elements | Distinct tags | Top tags |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 2022 | 1,060,932 | 1,060,932 | 0 | 0 | 0 | 0 | 0 | — |
| 2023 | 1,260,390 | 1,260,390 | 0 | 0 | 0 | 0 | 0 | — |
| 2024 | 1,461,927 | 1,461,927 | 0 | 0 | 0 | 0 | 0 | — |
| 2025 | 1,500,880 | 1,500,880 | 0 | 0 | 0 | 0 | 0 | — |
| 2026 | 2,810,946 | 2,806,276 | 0 | 4,670 | 6,798 | 0 | 581 | jungle (738), pop (527), rock (405), electronic (290), alternative rock (171) |

## 4. Schema differences and proposed common representation

| Field | 2022 | 2023 | 2024 | 2025 | 2026 | Proposed common type | Rationale |
|---|---|---|---|---|---|---|---|
| `recording_mbid` | `string` | `string` | `string` | `string` | `large_string` | `large_string` | Widening string to large_string is lossless. |
| `spotify_reference` | `string` | `string` | `string` | `string` | `large_string` | `large_string` | Widening string to large_string is lossless. |
| `tags` | `null` | `null` | `null` | `null` | `list<string>` | `list<string>` | 2022–2025 are null-only; 2026 is list<string>. Preserve null versus empty; do not cast null to an empty list. |

## 5. Null profile by field

| Field | Common type | 2022 | 2023 | 2024 | 2025 | 2026 | Method |
|---|---|---|---|---|---|---|---|
| `user_id` | `int64` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `user_name` | `large_string` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `timestamp` | `int64` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `recording_msid` | `large_string` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `title` | `large_string` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `artist` | `large_string` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `album` | `large_string` | 6.36% | 4.82% | 4.97% | 5.61% | 4.72% | statistics |
| `duration_ms` | `double` | 65.69% | 65.32% | 69.06% | 72.69% | 54.61% | statistics |
| `artist_names` | `list<string>` | n/a | n/a | n/a | n/a | n/a | nested_leaf_statistics_not_row_level |
| `artist_mbids` | `list<string>` | n/a | n/a | n/a | n/a | n/a | nested_leaf_statistics_not_row_level |
| `recording_mbid` | `large_string` | 99.49% | 99.23% | 98.96% | 99.07% | 93.15% | statistics |
| `spotify_reference` | `large_string` | 99.55% | 98.93% | 99.27% | 99.28% | 87.87% | statistics |
| `submission_client` | `large_string` | 5.55% | 4.74% | 3.30% | 7.21% | 3.96% | statistics |
| `album_source` | `large_string` | 6.36% | 4.82% | 4.97% | 5.61% | 4.72% | statistics |
| `duration_source` | `large_string` | 65.69% | 65.32% | 69.06% | 72.69% | 54.61% | statistics |
| `submission_client_source` | `large_string` | 5.55% | 4.74% | 3.30% | 7.21% | 3.96% | statistics |
| `played_ms` | `double` | 100.00% | 99.17% | 99.14% | 98.72% | 98.33% | statistics |
| `played_source` | `large_string` | 100.00% | 99.17% | 99.14% | 98.72% | 98.33% | statistics |
| `music_service` | `large_string` | 65.91% | 63.83% | 67.10% | 71.52% | 72.16% | statistics |
| `music_service_source` | `large_string` | 65.91% | 63.83% | 67.10% | 71.52% | 72.16% | statistics |
| `genre` | `large_string` | 100.00% | 100.00% | 100.00% | 100.00% | 99.98% | statistics |
| `tags` | `list<string>` | 100.00% | 100.00% | 100.00% | 100.00% | 99.83% | scan |
| `album_conflict` | `bool` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `album_conflict_title_mismatch` | `bool` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `music_service_conflict` | `bool` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `timestamp_utc` | `timestamp[ms, tz=UTC]` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `timestamp_issue` | `bool` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `user_id_issue` | `bool` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `recording_id_issue` | `bool` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |
| `possible_duplicate_event` | `bool` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | statistics |

## 6. Common representation decision

- `tags`: nullable `list<string>`. The 2022–2025 files are null-only at the logical level (physical INT32 with logical type `Null`); the 2026 file contains `list<string>` values. Preserve `null` versus `[]`; do not silently cast null to an empty list.
- `recording_mbid` and `spotify_reference`: `large_string` for all years. The 2026 file already uses `large_string`; widening the earlier `string` columns is lossless.
- All other fields keep their observed type; no lossy cast is proposed.
- Null counts for scalar fields come from Parquet footer statistics. Nested list fields `artist_names` and `artist_mbids` are marked `n/a` because leaf statistics are not row-level; row-level profiling is deferred to P02.4/P02.5.
- The `tags` values are an exact scan; top tags are aggregate and display-safe. No usernames or listener histories are included.

## 7. Reproduce

```bash
.venv/bin/python scripts/audit_dataset.py
```

## 8. Limitations

- This is a Phase 02 audit artifact; it does not clean, merge identities or create splits.
- Top tags in this Markdown are capped at five per file; the JSON profile contains up to twenty.
- Batch memory figures and full-scan timings are not part of this report; P02.6 and the completion report cover activity, popularity and sparsity.

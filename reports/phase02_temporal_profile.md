# Phase 02 temporal profile (P02.3)

**Generated:** 2026-12-09T01:32:17+00:00  
**Scope:** Read-only audit of `timestamp`, `timestamp_utc`, time zones, invalid values, year mismatches, ranges and same-time groups. No cleaning or splitting was applied.  
**Source:** `data/raw/` (aggregate evidence only).

## 1. Per-file summary

| File | Nominal year | Rows | First event UTC | Last event UTC | Unique timestamps | Null timestamp | Null UTC | Invalid timestamp | Invalid UTC | Issue true | UTC mismatch | Year mismatch |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `listenbrainz_2022_prepared.parquet` | 2022 | 1,060,932 | 2022-01-01T00:01:23+00:00 | 2022-12-31T23:59:59+00:00 | 1,011,582 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `listenbrainz_2023_prepared.parquet` | 2023 | 1,260,390 | 2023-01-01T00:00:25+00:00 | 2023-12-31T23:59:39+00:00 | 1,212,330 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `listenbrainz_2024_prepared.parquet` | 2024 | 1,461,927 | 2024-01-01T00:00:33+00:00 | 2024-12-31T23:59:01+00:00 | 1,397,488 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `listenbrainz_2025_prepared.parquet` | 2025 | 1,500,880 | 2025-01-01T00:00:25+00:00 | 2025-12-31T23:59:53+00:00 | 1,436,279 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `listenbrainz_2026_prepared.parquet` | 2026 | 2,810,946 | 2026-01-01T00:00:20+00:00 | 2026-11-30T00:55:23+00:00 | 1,428,492 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

**Key findings:**

- All 8,095,075 rows have non-null, positive timestamps; timestamp and timestamp_utc agree and no year mismatches were found.
- The dataset spans 2022-01-01T00:01:23+00:00 to 2026-11-30T00:55:23+00:00.
- 6,486,171 distinct timestamps form 326,437 same-time groups covering 1,935,341 events; the largest group has 59 events.
- The largest UTC day in 2026 is 2026-11-29 with 1,377,522 rows (49.0% of that file).
- The provisional row-based 80/10/10 cutoffs produce a test window of 14.0 hours (2026-11-29T10:55:20+00:00 to 2026-11-30T00:55:23+00:00); P02.8/P03.5 must evaluate time-based or minimum-window cutoffs.

## 2. Global summary

| Measure | Value |
|---|---:|
| Rows | 8,095,075 |
| Valid timestamps | 8,095,075 |
| Unique timestamps | 6,486,171 |
| Same-time groups (>1 event) | 326,437 |
| Events in same-time groups | 1,935,341 |
| Largest group | 59 |
| First event UTC | 2022-01-01T00:01:23+00:00 |
| Last event UTC | 2026-11-30T00:55:23+00:00 |
| Timestamp issue true | 0 |
| Timestamp/UTC mismatches | 0 |
| Year mismatches | 0 |

## 3. Distribution by UTC year

| Year | 2022 | 2023 | 2024 | 2025 | 2026 | Total |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 1,060,932 | 0 | 0 | 0 | 0 | 1,060,932 |
| 2023 | 0 | 1,260,390 | 0 | 0 | 0 | 1,260,390 |
| 2024 | 0 | 0 | 1,461,927 | 0 | 0 | 1,461,927 |
| 2025 | 0 | 0 | 0 | 1,500,880 | 0 | 1,500,880 |
| 2026 | 0 | 0 | 0 | 0 | 2,810,946 | 2,810,946 |

## 4. Distribution by UTC month (all years)

| Month | Rows |
|---:|---:|
| 1 | 566,612 |
| 2 | 509,779 |
| 3 | 542,503 |
| 4 | 554,572 |
| 5 | 608,340 |
| 6 | 537,605 |
| 7 | 552,600 |
| 8 | 563,106 |
| 9 | 542,570 |
| 10 | 633,379 |
| 11 | 2,025,632 |
| 12 | 458,377 |

## 5. Same-time groups and top UTC days

### Largest same-time groups

| Rank | UTC timestamp | Events |
|---:|---|---:|
| 1 | 2022-06-13T17:39:58+00:00 | 59 |
| 2 | 2025-09-01T16:50:44+00:00 | 52 |
| 3 | 2026-11-29T17:58:49+00:00 | 50 |
| 4 | 2023-01-01T06:59:26+00:00 | 50 |
| 5 | 2024-12-04T08:58:45+00:00 | 49 |
| 6 | 2025-04-19T17:19:44+00:00 | 48 |
| 7 | 2022-07-24T09:53:24+00:00 | 48 |
| 8 | 2025-11-09T07:00:00+00:00 | 47 |
| 9 | 2023-01-26T09:23:13+00:00 | 47 |
| 10 | 2026-11-29T02:45:33+00:00 | 44 |

### Top UTC days by file

| File | Rank | UTC day | Rows | Share of file |
|---|---:|---|---:|---:|
| `listenbrainz_2022_prepared.parquet` | 1 | 2022-12-02 | 4,193 | 0.40% |
| `listenbrainz_2022_prepared.parquet` | 2 | 2022-11-30 | 4,099 | 0.39% |
| `listenbrainz_2022_prepared.parquet` | 3 | 2022-12-01 | 3,955 | 0.37% |
| `listenbrainz_2022_prepared.parquet` | 4 | 2022-10-05 | 3,944 | 0.37% |
| `listenbrainz_2022_prepared.parquet` | 5 | 2022-12-07 | 3,890 | 0.37% |
| `listenbrainz_2023_prepared.parquet` | 1 | 2023-11-17 | 4,816 | 0.38% |
| `listenbrainz_2023_prepared.parquet` | 2 | 2023-11-16 | 4,781 | 0.38% |
| `listenbrainz_2023_prepared.parquet` | 3 | 2023-11-15 | 4,720 | 0.37% |
| `listenbrainz_2023_prepared.parquet` | 4 | 2023-12-19 | 4,715 | 0.37% |
| `listenbrainz_2023_prepared.parquet` | 5 | 2023-11-28 | 4,668 | 0.37% |
| `listenbrainz_2024_prepared.parquet` | 1 | 2024-08-17 | 5,480 | 0.37% |
| `listenbrainz_2024_prepared.parquet` | 2 | 2024-06-17 | 5,162 | 0.35% |
| `listenbrainz_2024_prepared.parquet` | 3 | 2024-08-18 | 5,109 | 0.35% |
| `listenbrainz_2024_prepared.parquet` | 4 | 2024-01-11 | 5,043 | 0.34% |
| `listenbrainz_2024_prepared.parquet` | 5 | 2024-08-16 | 5,042 | 0.34% |
| `listenbrainz_2025_prepared.parquet` | 1 | 2025-10-13 | 8,839 | 0.59% |
| `listenbrainz_2025_prepared.parquet` | 2 | 2025-10-17 | 7,789 | 0.52% |
| `listenbrainz_2025_prepared.parquet` | 3 | 2025-10-18 | 7,591 | 0.51% |
| `listenbrainz_2025_prepared.parquet` | 4 | 2025-10-11 | 7,506 | 0.50% |
| `listenbrainz_2025_prepared.parquet` | 5 | 2025-10-23 | 7,440 | 0.50% |
| `listenbrainz_2026_prepared.parquet` | 1 | 2026-11-29 | 1,377,522 | 49.01% |
| `listenbrainz_2026_prepared.parquet` | 2 | 2026-11-28 | 47,001 | 1.67% |
| `listenbrainz_2026_prepared.parquet` | 3 | 2026-11-27 | 9,568 | 0.34% |
| `listenbrainz_2026_prepared.parquet` | 4 | 2026-05-04 | 8,899 | 0.32% |
| `listenbrainz_2026_prepared.parquet` | 5 | 2026-05-21 | 7,901 | 0.28% |

## 6. Provisional group-safe cutoffs

| Split | Start UTC | End UTC | Rows | Fraction |
|---|---|---|---:|---:|
| train | 2022-01-01T00:01:23+00:00 | 2026-10-15T22:31:58+00:00 | 6,476,059 | 80.00% |
| validation | 2026-10-15T22:32:36+00:00 | 2026-11-29T10:55:19+00:00 | 809,495 | 10.00% |
| test | 2026-11-29T10:55:20+00:00 | 2026-11-30T00:55:23+00:00 | 809,521 | 10.00% |

## 7. Proposed cutoff method

Global chronological split using distinct timestamp groups. The train boundary is the last whole group at or below 80% of valid timestamps; the validation boundary is the last whole group at or below 90%. If the 90% boundary equals the 80% boundary, validation advances by one group so it is not empty. Final cutoffs are set in P03.5 after cleaning and exclusions.

## 8. Checks

| Check | Result |
|---|---|
| `all_files_use_utc_timestamp` | PASS |
| `timestamp_utc_mismatch_zero` | PASS |
| `invalid_timestamp_zero` | PASS |
| `invalid_timestamp_utc_zero` | PASS |
| `year_mismatch_zero` | PASS |
| `same_time_groups_identified` | PASS |
| `cutoffs_cover_valid_rows` | PASS |

## 9. Reproduce

```bash
.venv/bin/python scripts/audit_temporal.py
```

## 10. Limitations

- This is a raw audit; invalid or excluded rows have not been removed.
- Candidate cutoffs are provisional and must be recomputed after P03 cleaning.
- Same-time groups use the integer timestamp (seconds); sub-second ordering is not available.
- The `timestamp_issue` flag is a provided indicator; a false value does not guarantee validity.
- All temporal analysis is in UTC; no local-time field is present.
- Top UTC days are capped at five per file in Markdown and ten in JSON; full daily histograms are not stored.
- The 2026 concentration is a reported finding, not a cleaning decision; P02.5/P02.7/P02.8 must investigate it before the split is frozen.
- No usernames or listener histories are included.

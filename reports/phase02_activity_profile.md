# Phase 02 activity, popularity and sparsity profile (P02.6)

Generated: 2026-12-09T12:11:14+00:00

Source: five extracted Parquet files in `data/raw`; **8,095,075 rows**. Read-only aggregate audit.

## Key findings

- Observed population: 28,459 users, 2,130,618 distinct MSID items and 2,704,231 unique user-item pairs across 8,095,075 rows (0 rows without a usable user/item key).
- Global sparsity is 99.9955%; repeated events (rows beyond the first for a user-item pair) are 5,390,844.
- Users have a median of 22 events and a maximum of 354,736; the top 1% of users account for 84.04% of events (Gini 0.935).
- The single most active user contributes 4.38% of all events; by year the top-user share is 2022 4.36%, 2023 4.12%, 2024 9.31%, 2025 5.96%, 2026 2.36%.
- Items have a median of 1 events; 1,376,421 items are heard once and the top 1% of items account for 27.18% of events (Gini 0.659).
- A dense user-item float32 matrix would need 225.88 GiB; a CSR float32 representation is about 20.74 MiB and a CSR float64 representation about 31.06 MiB.
- The average user has 95.02 distinct items and 284.45 events.
- Earlier files have 107–135 users versus 28,458 in 2026; exact overlap with 2026 is 106 of 107 list users, 116 of 117 list users, 124 of 125 list users, 134 of 135 list users.
- 2022: 1,060,932 rows; 107 users; 345,528 items; 379,455 pairs; sparsity 98.9737%; median items/user 2,515; top-user share 4.36%; top-1% item share 17.22%.
- 2023: 1,260,390 rows; 117 users; 382,714 items; 425,064 pairs; sparsity 99.0507%; median items/user 2,579; top-user share 4.12%; top-1% item share 19.59%.
- 2024: 1,461,927 rows; 125 users; 396,597 items; 444,705 pairs; sparsity 99.1030%; median items/user 2,299; top-user share 9.31%; top-1% item share 20.22%.
- 2025: 1,500,880 rows; 135 users; 433,381 items; 486,902 pairs; sparsity 99.1678%; median items/user 2,608; top-user share 5.96%; top-1% item share 21.76%.
- 2026: 2,810,946 rows; 28,458 users; 1,207,043 items; 1,504,029 pairs; sparsity 99.9956%; median items/user 20; top-user share 2.36%; top-1% item share 25.31%.

## 1. Per-file activity and sparsity

| File | Rows | Users | Items | Unique pairs | Sparsity | Avg events/user | Median events/user | Avg items/user | Median items/user | Top-user share | Top-1% user share |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `listenbrainz_2022_prepared.parquet` | 1,060,932 | 107 | 345,528 | 379,455 | 98.9737% | 9,915.25 | 7,253 | 3,546.31 | 2,515 | 4.36% | 8.38% |
| `listenbrainz_2023_prepared.parquet` | 1,260,390 | 117 | 382,714 | 425,064 | 99.0507% | 10,772.56 | 7,474 | 3,633.03 | 2,579 | 4.12% | 8.16% |
| `listenbrainz_2024_prepared.parquet` | 1,461,927 | 125 | 396,597 | 444,705 | 99.1030% | 11,695.42 | 8,073 | 3,557.64 | 2,299 | 9.31% | 14.90% |
| `listenbrainz_2025_prepared.parquet` | 1,500,880 | 135 | 433,381 | 486,902 | 99.1678% | 11,117.63 | 7,951 | 3,606.68 | 2,608 | 5.96% | 9.89% |
| `listenbrainz_2026_prepared.parquet` | 2,810,946 | 28,458 | 1,207,043 | 1,504,029 | 99.9956% | 98.78 | 22 | 52.85 | 20 | 2.36% | 54.45% |
| **Global** | 8,095,075 | 28,459 | 2,130,618 | 2,704,231 | 99.9955% | 284.45 | 22 | 95.02 | — | 4.38% | 84.04% |

## 2. Exact user overlap between years

| File A | File B | Users A | Users B | Shared users | Share of A | Share of B |
|---|---|---:|---:|---:|---:|---:|
| `listenbrainz_2022_prepared.parquet` | `listenbrainz_2023_prepared.parquet` | 107 | 117 | 106 | 99.07% | 90.60% |
| `listenbrainz_2022_prepared.parquet` | `listenbrainz_2024_prepared.parquet` | 107 | 125 | 105 | 98.13% | 84.00% |
| `listenbrainz_2022_prepared.parquet` | `listenbrainz_2025_prepared.parquet` | 107 | 135 | 104 | 97.20% | 77.04% |
| `listenbrainz_2022_prepared.parquet` | `listenbrainz_2026_prepared.parquet` | 107 | 28,458 | 106 | 99.07% | 0.37% |
| `listenbrainz_2023_prepared.parquet` | `listenbrainz_2024_prepared.parquet` | 117 | 125 | 115 | 98.29% | 92.00% |
| `listenbrainz_2023_prepared.parquet` | `listenbrainz_2025_prepared.parquet` | 117 | 135 | 115 | 98.29% | 85.19% |
| `listenbrainz_2023_prepared.parquet` | `listenbrainz_2026_prepared.parquet` | 117 | 28,458 | 116 | 99.15% | 0.41% |
| `listenbrainz_2024_prepared.parquet` | `listenbrainz_2025_prepared.parquet` | 125 | 135 | 124 | 99.20% | 91.85% |
| `listenbrainz_2024_prepared.parquet` | `listenbrainz_2026_prepared.parquet` | 125 | 28,458 | 124 | 99.20% | 0.44% |
| `listenbrainz_2025_prepared.parquet` | `listenbrainz_2026_prepared.parquet` | 135 | 28,458 | 134 | 99.26% | 0.47% |

Overlap is the intersection of exact user IDs observed in each nominal-year file. 
It does not prove the same person across files because user IDs may be reused or the files may be different samples.

## 3. Distribution and long-tail summary

| Distribution | Population | Total | Min | p50 | p90 | p99 | Max | Gini | Top 1% share | Top 10% share | Singletons |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `events_per_user` | 28,459 | 8,095,075 | 1 | 22 | 113 | 748 | 354,736 | 0.935 | 84.04% | 91.19% | 1,565 |
| `item_popularity` | 2,130,618 | 8,095,075 | 1 | 1 | 6 | 46 | 5,454 | 0.659 | 27.18% | 63.16% | 1,376,421 |

`events_per_user` counts events per user; `item_popularity` counts events per item. The top-share columns are the share of all events contributed by the largest 1% and 10% of entities.

## 4. Top items by events

| Rank | Title | Artist | Recording MSID | Events |
|---:|---|---|---|---:|
| 1 | SWIM | BTS | `b301e372-af31-462b-94c8-b460765943ad` | 5,454 |
| 2 | SWIM | BTS | `8c97a9ec-aee1-458e-be2e-a952bf2dc1e2` | 4,958 |
| 3 | Emotional Overdose (Sessions) | Juice WRLD | `3ac04245-7ff4-4fa1-af73-90ee678fc347` | 4,546 |
| 4 | Haegeum | Agust D | `e184fda3-935a-42df-aa43-8c46c3498ce9` | 4,392 |
| 5 | 2.0 | BTS | `3f801496-ac2e-45b6-b168-38ed38209dec` | 4,091 |
| 6 | Aliens | BTS | `f4f0b428-882e-41bb-bf01-26741ce4a6c7` | 3,643 |
| 7 | Body to Body | BTS | `512f5ba2-b6dc-477a-ae2d-e4d133843a78` | 3,617 |
| 8 | Haegeum | Agust D | `bc4e33fe-594a-40a0-9cbc-0802b1195ff4` | 3,501 |
| 9 | One More Night | BTS | `95972e7d-f797-46e7-9e07-32c99b444840` | 3,430 |
| 10 | Please | BTS | `d7359243-02da-4fa7-af03-d2bbecafac26` | 3,335 |
| 11 | Come Over | BTS | `8d3edbc2-d693-4c75-bc8f-b397357148fc` | 3,218 |
| 12 | No. 29 | BTS | `a8472087-aaf2-4da5-a7ba-5dc84f1ed7da` | 3,187 |
| 13 | Wild Flower (with youjeen) | RM, Youjeen | `7d38bc9b-a9a0-4abb-acd4-cdfdf1e535cb` | 3,119 |
| 14 | NORMAL | BTS | `37673002-cd9b-474a-91ef-ccbfe94a9ba2` | 2,884 |
| 15 | Come Over | BTS | `25a2ab9f-0227-4384-996d-0fc94301cc1c` | 2,833 |
| 16 | His | Selin | `9f045c5f-4e6d-4f88-b5b4-59c3ede1ae31` | 2,697 |
| 17 | Killin' It Girl (feat. GloRilla) | j-hope, GloRilla | `c3f595cd-8ff3-492d-ab3a-6413dfe26199` | 2,680 |
| 18 | NORMAL | BTS | `ce8c7f9a-5d7c-4ae2-b6f6-c95045f85dde` | 2,634 |
| 19 | Hooligan | BTS | `12943bd9-1c72-433e-8716-904fca1b77eb` | 2,623 |
| 20 | Into the Sun | BTS | `ec2aea43-3923-4025-afcf-6ba69eda6177` | 2,519 |

Top labels are public metadata and are for interpretation only; the ranking itself uses hash counts.

## 5. Lorenz points (items, ascending)

| Item share | Event share |
|---:|---:|
| 0.00% | 0.00% |
| 10.00% | 2.63% |
| 20.00% | 5.26% |
| 30.00% | 7.90% |
| 40.00% | 10.53% |
| 50.00% | 13.16% |
| 60.00% | 15.79% |
| 70.00% | 19.84% |
| 80.00% | 25.71% |
| 90.00% | 36.84% |
| 100.00% | 100.00% |

## 6. Resource feasibility

| Representation | Estimated bytes |
|---|---:|
| Dense user-item float32 | 225.88 GiB |
| CSR float32 (int32 indices) | 20.74 MiB |
| CSR float64 (int32 indices) | 31.06 MiB |

Estimates cover the users/items observed in the source and exclude Python object overhead. A dense matrix is not feasible at this scale.

## 7. Checks

| Check | Result |
|---|---|
| `rows_reconcile` | PASS |
| `key_rows_reconcile` | PASS |
| `user_events_reconcile` | PASS |
| `item_events_reconcile` | PASS |
| `pair_bounds_valid` | PASS |
| `items_per_user_reconcile` | PASS |
| `sparsity_range_valid` | PASS |
| `distribution_monotonic` | PASS |
| `lorenz_monotonic` | PASS |
| `top_items_ordered` | PASS |
| `item_rank_points_valid` | PASS |
| `top_user_share_valid` | PASS |
| `user_overlap_valid` | PASS |

## 8. Reproduce

```bash
.venv/bin/python scripts/audit_activity.py
```

## 9. Limitations

- This is a raw audit; no cleaning, duplicate removal or split was applied.
- Item identity uses `recording_msid` provisionally; Phase 03 owns canonical identities.
- Users, items and pairs use exact 64-bit hash unions; collision risk is negligible but not zero.
- The item universe is observed only; a complete catalog is not available.
- Sparsity excludes users/items absent from the source.
- Global items-per-user is an average; the distribution is per file.
- Exact user overlap compares user IDs observed in each nominal-year file; a shared ID is not proof of the same person.
- No usernames, raw listener histories or host paths are included.

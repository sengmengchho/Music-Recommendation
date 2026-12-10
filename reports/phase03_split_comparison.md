# Phase 03 provisional split comparison

**Status** — P03.5 owner decision checkpoint. Candidate boundaries are provisional.

The five source files match the authorized manifest. The pipeline retained 8,095,075 of 8,095,075 events and excluded 0. Each file reconciled independently. The exact duplicate check preserved metadata-only candidates.

## 2026-11-29 UTC

The [Phase 02 temporal profile](phase02_temporal_profile.md) reported 1,377,522 raw rows that day. The cleaned view retains 1,377,522, 49.01% of its UTC year. The busiest UTC hour starts at 16:00 with 72,138 rows. The largest same-second group contains 50 events.

| Cohort | Events | Listeners | Direct items | Observed MBID | Events from top 1% of listeners |
| --- | --- | --- | --- | --- | --- |
| Burst day | 1,377,522 | 27,900 | 809,687 | 10.84% | 16.21% |
| Rest of UTC year | 1,433,424 | 7,194 | 450,810 | 3.03% | 84.08% |

| Signal | Category | Burst events | Rest-of-year events |
| --- | --- | --- | --- |
| Submission client | Last.fm | 419,663 | 850,558 |
| Submission client | Spotify | 41 | 4,155 |
| Submission client | Spotify Extended | 0 | 289,262 |
| Submission client | missing | 51,147 | 60,077 |
| Submission client | other | 906,671 | 229,372 |
| Service | Last.fm | 1,265 | 16,423 |
| Service | Spotify | 347,900 | 303,279 |
| Service | missing | 968,697 | 1,059,593 |
| Service | other | 59,660 | 54,129 |

These are aggregate source signals. The extract does not establish the reason for the concentration.

## Candidate partitions

UTC boundaries group equal timestamps. Training uses directly observed recording keys. For a holdout event without an observed MBID, an unambiguous alias may come from that candidate’s training window. A held-out listener or item is cold when absent from training.

| Candidate | Validation starts (UTC) | Test starts (UTC) | Train aliases | Ambiguous training MSIDs |
| --- | --- | --- | --- | --- |
| Row-based | 2026-10-15T22:32:36+00:00 | 2026-11-29T10:55:21+00:00 | 24,669 | 226 |
| 14-day holdouts | 2026-11-03T00:00:00+00:00 | 2026-11-17T00:00:00+00:00 | 25,139 | 233 |

| Candidate | Split | Rows | Share | Warm listeners | Cold listeners | Warm items | Cold items | Rows outside burst |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Row-based | train | 6,476,059 | 80.00% | 176 | — | 1,356,371 | — | — |
| Row-based | validation | 809,512 | 10.00% | 160 | 19,782 | 101,869 | 359,077 | 241,488 |
| Row-based | test | 809,504 | 10.00% | 127 | 23,339 | 66,635 | 464,047 | 6 |
| 14-day holdouts | train | 6,549,970 | 80.91% | 188 | — | 1,369,130 | — | — |
| 14-day holdouts | validation | 60,025 | 0.74% | 138 | 32 | 24,199 | 11,820 | 60,025 |
| 14-day holdouts | test | 1,485,080 | 18.35% | 176 | 28,268 | 114,359 | 749,005 | 107,558 |

## Evaluation support

Catalog positives are held-out events for items present in training. Warm-listener positives also require prior listener history. Novel positives additionally require the listener-item pair to be absent from training. Counts are eligibility diagnostics before any scoring.

| Candidate | Split | Scope | Rows | Catalog positive rows | Warm positive rows | Warm listeners supported | Novel positive rows | Warm listeners with novelty support |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Row-based | validation | All dates | 809,512 | 284,499 | 120,097 | 153 | 16,510 | 140 |
| Row-based | validation | Outside burst | 241,488 | 135,942 | 118,996 | 149 | 16,236 | 135 |
| Row-based | test | All dates | 809,504 | 174,954 | 1,422 | 88 | 413 | 65 |
| Row-based | test | Outside burst | 6 | 0 | 0 | 0 | 0 | 0 |
| 14-day holdouts | validation | All dates | 60,025 | 42,246 | 41,877 | 134 | 5,159 | 109 |
| 14-day holdouts | validation | Outside burst | 60,025 | 42,246 | 41,877 | 134 | 5,159 | 109 |
| 14-day holdouts | test | All dates | 1,485,080 | 374,198 | 34,215 | 162 | 5,167 | 141 |
| 14-day holdouts | test | Outside burst | 107,558 | 47,260 | 31,444 | 145 | 4,474 | 123 |

The JSON companion records exact four-way listener/item cohorts and counts of held-out events whose aliases add support from the training catalog.

## Owner decision

The row-based candidate has substantially more validation support. The calendar candidate has substantially more test support outside the burst. Both candidates retain eligible burst events and exhibit severe cold start. Review the event and listener denominators together before choosing a cutoff policy. The configured cutoffs remain unset.

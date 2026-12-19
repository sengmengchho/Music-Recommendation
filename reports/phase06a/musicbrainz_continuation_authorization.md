# P06A.2 — MusicBrainz continuation authorization request

**Prepared** 2026-12-12 (Asia/Phnom_Penh) · **Status** Offline preparation complete. Separate owner approval required. No requests sent.

**Proposed run ID** `musicbrainz-api-continuation-v1`. The original `musicbrainz-api-v1` run remains **1 completed of 100 selected**, with one HTTP 503 and 98 unattempted. This proposal covers **10 of the 99 incomplete keys**. The other 89 stay outside the batch. U-0084 closed R01/R02 and did not authorize new acquisition. [Original pilot report](musicbrainz_api_pilot_report.md) · [Owner ledger](../../UPDATE.md)

## Frozen batch and identifiers

Use the original frozen training-only selection. Exclude the completed MBID using the original Parquet result. The prior HTTP 503 key comes first. For the 98 previously unattempted keys, sort by ascending SHA-256 of the UTF-8 bytes of `p06a2-mb-continuation-v1|mbid:` followed by the exact lowercase UUID. Break ties by UUID and take the first nine, retaining that order. Local verification reproduced these selections twice and confirmed they are unique and incomplete. The sampled keys span all four original strata. The small batch was not selected to estimate stratum-level or catalog-wide coverage.

The table gives stable pilot sample IDs and one-based positions in the original selection. The exact public recording MBIDs and original source digests are in the **owner-only** preparation manifest `~/.local/share/music_recommendation/phase06a/p06a2/musicbrainz/plans/musicbrainz-api-continuation-v1.json`. SHA-256 `a1b45c3e1e2a986343deaf0f3ef9f6608948562f6b6b32909640822e2d3a7a34`. Keeping the exact roster there preserves the project's treatment of private research selections.

| Sample ID | Original selection position | Original popularity stratum | Prior outcome |
| --- | ---: | ---: | --- |
| C01 | 2 | 1 | HTTP 503 |
| C02 | 71 | 2 | Unattempted |
| C03 | 62 | 2 | Unattempted |
| C04 | 96 | 2 | Unattempted |
| C05 | 41 | 1 | Unattempted |
| C06 | 51 | 3 | Unattempted |
| C07 | 5 | 4 | Unattempted |
| C08 | 60 | 2 | Unattempted |
| C09 | 39 | 4 | Unattempted |
| C10 | 64 | 4 | Unattempted |

## Proposed execution limits and stop conditions

| Control | Proposed rule |
| --- | --- |
| Client and source | Reuse the hardened client and projected MusicBrainz WS/2 recording lookup in WSL Python 3.12.9 with one sequential worker. Send only the selected public MBID and the owner-approved project User-Agent. Confirm that the same contact may be reused for this run. Preserve TLS verification and the existing core-field allowlist. |
| Request budget and spacing | **10 keys, at most 20 HTTP attempts** in total. Check and charge the cap before each attempt, including a retry. Wait at least **2.0 seconds** between starts (at most 0.5 requests per second). Set a **12-second** deadline and **128 KiB** response cap. Follow no redirects. |
| Retry policy | At most **one retry per key** for a transient transport failure, separated by the same pacing limit. An exhausted transport retry, TLS failure, invalid media/encoding or oversized response stops the batch. No HTTP response is retried. An ordinary 404 is recorded as unmatched. |
| Service stop | Stop on the **first** HTTP 503, 429, access denial, other unexpected HTTP error, or any Retry-After. This prevents repeated service errors. If C01 returns 503 again, stop without trying C02–C10. No racing workers, alternate endpoints, deferred retry or automatic resumption. |
| Input and resource checks | Before requests, reconcile the six original file digests, approved plan digest, ten MBIDs and order, frozen source hashes and hardened-client digest. Verify owner-only storage and at least 4 GiB free on the actual WSL destination. Use a 2 GiB peak RSS stop and a 2 GiB maximum pilot workspace, with one BLAS thread. Report wall time, peak RSS and private bytes. Stop if assumptions or approved controls fail. |

The current CLI pins the original run ID and refuses a second live execution. No runner or config was changed at this stage. After approval, a separate continuation entry point or narrowly scoped adapter must enforce this exact manifest, the new run ID and tighter caps while reusing the hardened transport and private writers. Verify that adapter with socket-denied fixtures before any live request. Retain the original run guard. These controls follow the earlier authorization's public API context and owner-only data policy. [Hardened client](../../scripts/acquire_musicbrainz_pilot.py) · [Prior API authorization](p06a2_authorization_request.md)

## Storage, measurements and acceptance

Use a new run directory `~/.local/share/music_recommendation/phase06a/p06a2/musicbrainz/musicbrainz-api-continuation-v1/` only after approval. The preparation manifest is separate from that directory. Use owner-owned 0700 directories and 0600 files, exclusive creation and no overwrites. Record planned sample and hashes, UTC requests and responses, status, safe allowlisted headers including Retry-After when supplied, permitted projection digest, independent adjudication and output manifest. Keep the projected cache, Parquet and journal private. Discard raw bodies and raw redirect headers. Keep transient data up to 7 calendar days after receipt and remaining pilot records up to 30 calendar days under the existing deletion policy. The original run has separate custody and retention.

The run report must reconcile the 10 selected keys to attempted and unattempted, terminal results and failures. A safe early stop yields a partial report. A completed batch requires a recorded disposition for each key and a reconciled manifest. Report:

1. Successful projections with a usable returned MBID, both as a count out of attempted keys and out of 10 selected.
2. HTTP status counts, stop reason, safe Retry-After evidence when present, transport retries and their outcomes, and total attempts.
3. Exact direct MBID matches separately from returned-ID changes, observed redirects and independently verified redirects. A redirect or alternative ID is unverified until independently adjudicated.
4. Completeness of ordered artist credits, including the presence of artist MBIDs, credited names and canonical names in every credit of each successful projection. Report field denominators and missing counts.
5. Duration completeness and missingness among successful projections. This is a metadata observation. The frozen catalog lacks comparable duration for the prior completed recording.
6. Ambiguous and unmatched records, separately from rejected requests and unattempted keys. Independently review all returned records before claiming semantic match accuracy.
7. WSL execution time, peak RSS, private disk footprint, sample and projection fingerprints, and original/frozen integrity checks.

Label all observations with the actual UTC retrieval time. This pilot cannot establish historical availability before the training cutoff or justify model or evaluation changes. No numerical coverage target is inferred from the original single result. Neither independent adjudication of this batch nor live runtime has occurred. A prior 503 without captured headers provides no confirmed cause or recovery window.

## Owner approval requested

Approve only the pinned **10-key** manifest, separate run ID, reuse of the approved User-Agent contact, limits and early stop, private storage and retention. Also authorize the narrow runner adaptation and socket-denied verification needed before execution. The first lookup specifically requires permission to reattempt C01. If approved, finish at the batch boundary or stop earlier and return the evidence. No automatic authorization extends to the remaining 89 keys, ListenBrainz, training, raw data changes, Phase 06 changes or Phase 07.

**Gate:** No API requests were made during preparation. The original six private file hashes matched, and the proposed acquisition run directory was not created. Await separate owner approval before any implementation or request.

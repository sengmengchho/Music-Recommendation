# P06A.2 MusicBrainz API pilot — partial result

**Date** 2026-12-12 (Asia/Phnom_Penh) · **Status** Stopped on the second request. Partial evidence reviewed. Pilot acceptance and any restart remain pending.

The single authorized run selected **100 direct training MBID keys**, 25 per frozen popularity stratum. The first request returned HTTP 200 with the requested recording MBID. The second returned **HTTP 503**. The client stopped immediately with no retry or redirect request. One row is insufficient to estimate catalog-wide enrichment coverage or match accuracy.

## Scope and source

The authorized academic run used the public MusicBrainz WS/2 recording lookup with artist credits. The owner approved the contact in the application User-Agent. The only record identifier transmitted was the selected public recording MBID. No listener identifiers, histories, local item indices, or frozen scores were transmitted. The script saved only the approved recording and ordered artist-credit fields and a SHA-256 digest of the canonical projection. The API response may include other default fields. The raw response was discarded. MusicBrainz describes non-commercial web-service use as free and licenses its core data under CC0. The application used one sequential worker and a minimum request spacing of 1.1 seconds. [API documentation](https://musicbrainz.org/doc/MusicBrainz_API) · [Rate and User-Agent rules](https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting) · [Data license](https://musicbrainz.org/doc/About/Data_License)

The live run took place on **2026-12-12**, from 00:38:12.235 to 00:38:19.798 UTC (07:38 local). The private journal contains per-request UTC times and source URLs, and the private metadata rows contain retrieval UTC time and the projected response digest. These are live observations. They supply no evidence of availability before the frozen training cutoff. The December 10 offline snapshot was untouched.

## Execution evidence

| Measure | Actual |
| --- | --- |
| Training sample | 100 selected, 25 per stratum. Sample output reproduced from the frozen item mapping and popularity order before requests. |
| HTTP attempts | 2 of 120 allowed. HTTP 200 once, HTTP 503 once. 0 retries and 0 redirects followed. |
| Completed recording rows | 1 direct ID, 0 returned-ID changes, 0 observed redirects, 0 independently verified redirects, 0 ambiguous, 0 unmatched. |
| Incomplete | 99 keys. One request rejected and 98 keys unattempted. A rejection is outside the match denominators. |
| Execution | WSL Python 3.12.9, one worker. Exit 1 on the configured stop. Elapsed 7.56 s, peak RSS 463,896 KiB, final private files 25,039 bytes. |
| Reconciliation | Two request-start events at 1.104 s spacing. One projected cache entry and one Parquet row, with matching projection hash and owner-only permissions. |

## HTTP 503 investigation

The journal contains exactly four events: request 1 start and HTTP 200 result, then request 2 start and HTTP 503 `stop_http`. Request 2 began at **2026-12-12T00:38:19.121998Z** and its stop entry was recorded at **00:38:19.772665Z**, about **0.651 s** later. The stop record contains the request number, request and retrieval times, source URL, HTTP status and stop event. It contains **no response headers or body**.

**Retry-After was not recorded.** The HTTP layer reads that header into memory, but the stop journal entry omits it. The status branch stops on HTTP 503 regardless of that header. The preserved evidence cannot establish whether MusicBrainz supplied it, what it said, or what caused the response. No requests were made during this review. [Acquisition code](../../scripts/acquire_musicbrainz_pilot.py)

## Private evidence reconciliation

The private run directory is `~/.local/share/music_recommendation/phase06a/p06a2/musicbrainz/musicbrainz-api-v1/`. It holds the frozen selection fingerprint and selected baseline comparison fields, request journal, projected cache, `metadata.parquet`, and `manifest.json`. It uses 0700 directories and 0600 files. Keep pilot data under the approved retention and deletion scope. The Parquet SHA-256 is `0744fcc842ce325aff6363bc869b34e0857c87768232852554cd4929a69baa3d`. No row identifiers or values appear in this report. A read-only check verified owner-only modes and confirmed all six file contents had identical SHA-256 digests before and after inspection. The cache and Parquet row matched field-for-field, including the canonical projection digest. The journal reconciles to the manifest: 100 distinct selections, 25 in each stratum, 2 attempts, 1 complete recording and 99 incomplete (1 rejected, 98 unattempted).

| Private artifact | Confirmed SHA-256 |
| --- | --- |
| Request journal | `9781ab9c6afc5da7677da1b16821a53cefa71ae6a3b71f8bd373755618a30f0b` |
| Run manifest | `815c12032393b73955a6a3a16eae6b82cd0a975add7766c2da4fe0f8c9d840bf` |

## Coverage and matching

| Field | Frozen training catalog on completed key | Live projection |
| --- | ---: | ---: |
| Recording MBID | 1/1 | 1/1 |
| Title | 1/1 | 1/1 |
| Artist display credit | 1/1 | 1/1 |
| Duration in milliseconds | Field absent | 1/1 |
| Ordered artist credits | Field absent | 1/1 |
| Artist MBID, credited name and canonical name in every credit | Structured fields absent | 1/1 for each |

Missing values among successful projections were **0 for each permitted field**. On the sole completed key, filling only missing comparable fields from direct-ID results leaves MBID, title and artist display coverage at **1/1**. The observed duration and structured credit fields are possible additions. No catalog or model was modified. The acquisition did not yield sufficient evidence for a broader claim.

### Independent record adjudication

**PASS for the sole completed record.** A separate read-only reviewer used WSL Python 3.12.9 with socket operations disabled. The reviewer projected the comparison fields from Parquet and decoded only that record's frozen baseline entry. The primary outcome and HTTP status were hidden. The reviewer reported agreement flags only.

- Requested and returned recording IDs were valid and equal. The title matched the frozen title exactly, including version wording.
- The frozen artist display matched the full credited name after Unicode normalization, case folding, and whitespace normalization. It differed from the canonical name. Preserve credited and canonical names separately. This row had one credit and required no join-phrase reconstruction.
- Duration was present and valid on the response. There was no frozen duration for comparison.

This confirms recording title and credited-artist consistency for **1 of 1 completed rows**. Population match accuracy and redirect verification remain unestablished. No record identifier or value was disclosed.

## Verification and gate

- **Historical pre-hardening run:** 10 synthetic-only targeted tests passed in 7.51 s, with 0 failures and 0 skips. Command `.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_musicbrainz_api_pilot.py`. [Tests](../../tests/test_musicbrainz_api_pilot.py)
- Read-only WSL checks reconciled selection and Parquet hashes, allowlisted projection hash, request count and timestamp spacing, owner-only modes, the approved lock and historical test aggregate hash. Frozen inputs were opened read-only. No test scoring or new full regression ran.
- **Independent OpenCode code review — PASS WITH WARNINGS.** The reviewer confirmed that the request cap and pacing cover retries, service rejection stops the client, redirects are not followed, only allowlisted metadata is kept, and acceptance claims are appropriately limited. It found no critical or high-priority code defect. It did not open private records, run tests, or contact the API. The reviewer’s code checks and the independent record adjudication are separate.
- Stop on HTTP 503 as required. Any retry or continuation requires a new owner decision. No full dump, ListenBrainz acquisition, training, tuning, frozen changes, Phase 07 work, commit or push occurred. [Registered proposal](p06a2_authorization_request.md) · [Runner](../../scripts/acquire_musicbrainz_pilot.py) · [Configuration](../../configs/musicbrainz_api_pilot.yaml)

## Review disposition and continuation recommendation

The OpenCode reviewer identified two medium-priority gaps. **P06A2-R01** calls for synthetic transport-layer tests for media/encoding and size limits, Retry-After and redirect non-follow. **P06A2-R02** calls for enforcing and testing owner-only permissions inside the run entry point. It also logged lower-priority improvements for an explicit verifying TLS context, separating changed-ID projection coverage, recording status on response rejection and accepting valid media-header case variants. The actual run's file permissions passed read-only verification. The acquisition code and all pilot artifacts were left unchanged during this review.

**Recommendation:** Keep the pilot stopped. The one completed record supports inspecting the API projection, with no reliable estimate of catalog-wide improvement or service availability. A new bounded run would be justified only if the owner still needs broader evidence after reviewing the successful one-record adjudication, and separately authorizes a run using the offline-verified transport, storage, status and Retry-After controls. Any such run needs separate explicit authorization and its own stop-on-rejection rule. Do not resume the 99 incomplete keys automatically.

Phase 06 stays frozen, ListenBrainz remains deferred and Phase 07 stays locked.

## Offline acquisition hardening

The owner accepted the partial-run review and authorized only P06A2-R01, P06A2-R02 and the accompanying TLS and response-metadata controls. This section describes the hardened client. The live run and its original script fingerprint remain historical evidence. No live run used the updated code.

| Finding | Implemented control |
| --- | --- |
| P06A2-R01 | Synthetic HTTP transport coverage includes HTTP 503, Retry-After on HTTP 200, retry budget and pacing, redirect non-follow, byte limit, media/encoding validation and status logging. The client uses an explicit verifying TLS context. For a received HTTP response, the journal records status and only sanitized Content-Type (without parameters), Content-Encoding and Retry-After values. Invalid header values are tagged without retaining their text. Neither raw response bodies nor raw redirect headers are stored. |
| P06A2-R02 | The acquisition entry point uses an owner-only umask and restores it on exit. It verifies the private root, run and cache directories. Exclusive, no-follow file creation reserves 0600 files and verifies both the containing directory and file ownership and modes before writing the cache, journal, Parquet, manifest or selection evidence. Existing paths cannot be overwritten. |

| Verification | Actual result |
| --- | --- |
| Synthetic pilot suite | WSL Python 3.12.9, socket operations denied, exit 0. **25 passed** in **6.69 s**, 0 failed, 0 skipped, including a synthetic response parsed with mixed-case header names. The preceding run passed 24 tests in 6.98 s. The first run identified a synthetic fixture's dependency on host free disk space (23 passed, 1 failed). The fixture now supplies an explicit disk-capacity input. The real disk guard was unchanged. |
| Targeted frozen lock and deployment regression | Same socket-denied WSL environment, exit 0. **6 passed** in **9.39 s**, 0 failed, 0 skipped. |
| Private and frozen artifacts | All six pilot file SHA-256 digests and owner-only modes matched before and after remediation. The Phase 06 lock, historical test aggregate and private deployment manifest matched their approved digests. The original HTTP 503 contains no recorded Retry-After value. Hardened journaling cannot recover that evidence retroactively. |
| Independent OpenCode follow-up | The new read-only review found no P0/P1 defects and confirmed the controls by inspection. Its initial verdict was insufficient evidence because the reviewer had not seen the new builder test results and ledger, and lowercase header names lacked explicit test evidence. The builder recorded U-0081/U-0082 and added a mixed-case header-name test using Python's HTTP header parser. On recheck, OpenCode returned **PASS WITH WARNINGS** and closed R01/R02 and the header-case and evidence gaps. The only remaining note was the labeling of the historical pre-hardening test run, corrected above. The reviewer executed no tests and opened no private pilot files. Owner acceptance remains pending. |

The hardened script SHA-256 is `89d3a71f74a5d4d596e38a2cbe3a9952773d6698ab6445d574bf6b1caeb68011`. See the [acquisition code](../../scripts/acquire_musicbrainz_pilot.py) and [synthetic tests](../../tests/test_musicbrainz_api_pilot.py). The original run is still stopped after two requests. No API activity, retries, acquisition, training, tuning, baseline or evaluation changes, or Phase 07 work occurred during hardening.

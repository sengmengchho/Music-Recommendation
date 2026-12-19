# P06A.2 MusicBrainz continuation — execution report

**Date** 2026-12-12 (Asia/Phnom_Penh) · **Run** `musicbrainz-api-continuation-v1` · **Outcome** Stopped on C01. Awaiting owner review.

C01 returned **HTTP 503** with **`Retry-After: 1`**. The runner stopped immediately under the approved protocol and sent no retry. C02–C10 were never attempted. The recorded header does not establish the cause of the 503. This run produced no metadata and supplies no new enrichment evidence. The original pilot remains **1 completed out of 100 selected**. [Authorized design](musicbrainz_continuation_authorization.md) · [Original pilot](musicbrainz_api_pilot_report.md) · [Owner ledger](../../UPDATE.md)

## Scope and verification before execution

The owner approved the exact C01–C10 plan under U-0086. The runner verified its private manifest SHA-256 `a1b45c3e1e2a986343deaf0f3ef9f6608948562f6b6b32909640822e2d3a7a34` before execution and matched all ten selected IDs and their order against the original training selection. It validated all six original pilot file hashes, the frozen evaluation lock and the approved hardened client digest. The separate runner did not alter the hardened client or original run. [Continuation runner](../../scripts/acquire_musicbrainz_continuation.py) · [Hardened client](../../scripts/acquire_musicbrainz_pilot.py)

WSL Python 3.12.9 passed **32 socket-denied synthetic tests** in **7.84 s** (0 failed, 0 skipped), using `pytest -q -p no:cacheprovider tests/test_musicbrainz_continuation.py tests/test_musicbrainz_api_pilot.py` with a Python socket audit guard. Tests covered manifest tampering, wrong sample order, immediate stop, no rerun and a 20-attempt ceiling with two-second pacing. The live invocation was `.venv/bin/python -B scripts/acquire_musicbrainz_continuation.py --live`, with one worker, one BLAS thread and the previously owner-approved User-Agent contact provided at runtime. [Continuation tests](../../tests/test_musicbrainz_continuation.py) · [Transport tests](../../tests/test_musicbrainz_api_pilot.py)

## Live attempts and outcomes

| Key | UTC request start | UTC response | HTTP status | Allowlisted response headers | Outcome |
| --- | --- | --- | --- | --- | --- |
| C01 | 2026-12-12T01:43:36.817230Z | 2026-12-12T01:43:41.858760Z | 503 | Content-Type: application/json. Retry-After: 1. | Rejected, then stopped |
| C02–C10 | — | — | — | — | Unattempted (9) |

The run started at `2026-12-12T01:43:36.814594Z` and finished at `2026-12-12T01:43:41.931725Z`. Elapsed time was **5.12 s** and peak RSS was **113,180 KiB** (110.53 MiB). The private workspace contains **8,541 bytes**. There was **1 HTTP attempt of 20 permitted**, **0 transport retries**, and **0 redirects followed**. The live command exited 1 on the required stop. No metadata retrieval timestamp exists for a successful response. The journal records the HTTP 503 response time shown above.

| Recording outcome | Count |
| --- | ---: |
| Selected | 10 |
| Successful metadata retrieval | 0 |
| Exact direct MBID match | 0 |
| Returned-ID change / observed redirect / independently verified redirect | 0 / 0 / 0 |
| Unmatched | 0 |
| Ambiguous | 0 |
| Rejected | 1 |
| Unattempted | 9 |

Artist MBID, credited and canonical name, ordered-credit and duration completeness are **not measurable** with zero returned metadata records. The private Parquet contains zero rows and the projected cache is empty. Do not read the zero missing-value counts as complete coverage. Independent adjudication was assigned before execution. The reviewer used a read-only, socket-denied check of the manifest and Parquet footer and confirmed **zero adjudicable records**. The match verdict is **not applicable** for this run.

## Artifact reconciliation and gate

The owner-only run directory is `~/.local/share/music_recommendation/phase06a/p06a2/musicbrainz/musicbrainz-api-continuation-v1/`. The run manifest SHA-256 is `682a6f151876958041938da32a414b124760481ef48abe14bc9206cc7a912080`. Read-only reconciliation matched its five listed file hashes, pinned selection, request journal, dispositions, empty Parquet/cache and 0700/0600 modes. The original six pilot files and Phase 06 lock, test aggregate and deployment manifest matched their frozen hashes. No private IDs, source URLs, contact details or response bodies are published in this report.

**Stop for owner review.** C02–C10 and the 89 keys outside this batch remain unattempted. No automatic retry, expansion or alternative source is authorized. ListenBrainz remains deferred. Phase 06 stays frozen and Phase 07 stays locked.

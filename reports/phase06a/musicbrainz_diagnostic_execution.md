# P06A.2 — Manual C02 MusicBrainz diagnostic

**Date** 2026-12-13 (Asia/Phnom_Penh) · **Run** `musicbrainz-api-diagnostic-v1` · **Outcome** One request, HTTP 500, stopped. Owner review pending.

## Scheduled launch and manual authorization

Windows Task Scheduler recorded the earlier launch at 08:43:42 local with exit code 1. The PowerShell operational log recorded the exact-second guard at 08:43:45.511939 local. The launcher stopped before WSL and before any API request. The old trigger has expired, with no next execution, repeat, missed-start catch-up, demand start or restart. U-0091 records this outcome and the separate owner authorization for one manual C02 attempt. [Scheduled preflight](musicbrainz_diagnostic_preflight.md) · [Owner ledger](../../UPDATE.md)

Before the manual request, WSL Python 3.12.9 verified the exact C02 plan SHA-256 `cdb9534ae6db5a1aef90d6cf1e2888f85d50d711fc96919e5939e145019625a5`, the approved diagnostic and hardened client fingerprints, absence of a prior run directory, the owner-approved User-Agent contact and the owner-only input permissions. The independent reviewer confirmed availability. The offline preflight at 02:17:15.533385 UTC verified the cooldown deadline of 01:43:41.858760 UTC had passed, a 2 GiB address-space limit and 64 MiB per-file limit. The Windows host volume had 27,489,656,832 free bytes. [Pinned runner](../../scripts/acquire_musicbrainz_diagnostic.py)

## Manual execution

Command in the WSL project root:

```bash
.venv/bin/python -B scripts/acquire_musicbrainz_diagnostic.py --live
```

The process used one worker and one BLAS thread. The approved contact was passed at runtime. There was no new schedule.

| Evidence | Recorded result |
| --- | --- |
| Selection | C02 only |
| UTC request start | 2026-12-13T02:17:32.726122Z |
| UTC response | 2026-12-13T02:17:33.484904Z |
| HTTP outcome | **500**, rejected, then stopped |
| Sanitized headers | Content-Type: text/plain. No Retry-After recorded. |
| Attempts / retries / redirects followed | **1 / 0 / 0** |
| Successful / unmatched / ambiguous / rejected / unattempted | **0 / 0 / 0 / 1 / 0** |
| Elapsed / peak RSS / workspace | **0.90 s / 112,548 KiB / 4,934 bytes** |
| Exit code | 1 on the configured stop |

No raw body was stored. The status and headers do not establish the cause of the HTTP 500. There was no successful retrieval, so there is no metadata coverage, semantic match result, or successful retrieval timestamp to report.

## Independent verification and reconciliation

The independent reviewer used socket-denied, read-only WSL Python. The manifest and the Parquet footer independently confirmed one HTTP 500 rejection and zero adjudicable rows. **Adjudication is not applicable.** The reviewer opened no row payloads or baseline records and sent no requests.

The private run directory is `~/.local/share/music_recommendation/phase06a/p06a2/musicbrainz/musicbrainz-api-diagnostic-v1/`. Manifest SHA-256 `5b7290e85f1eb729ed12c10df896cdd0f7113dca0268e3b2389ed4503ea48feb`. A separate socket-denied check matched the pinned selection, two journal events for the same one attempt, all four manifest-listed file hashes and the 0700/0600 ownership and permission checks. The Parquet contained zero rows and no projection file exists. All twelve files in the two historical pilot runs retained their hashes. The Phase 06 lock, historical test aggregate and private deployment manifest also matched.

**Stop for owner review.** The sole manual authorization has been used. No further request, retry, recording, schedule, source, model or evaluation work is authorized. ListenBrainz remains deferred, Phase 06 stays frozen and Phase 07 stays locked. [Tracking](../../Tracking.md) · [Update log](../../UPDATE.md)

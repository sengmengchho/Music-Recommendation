# P06A.2 MusicBrainz C02 diagnostic — preflight

**Date** 2026-12-12 (Asia/Phnom_Penh) · **Run ID** `musicbrainz-api-diagnostic-v1` · **State** Authorized for one attempt, live execution blocked by the cooldown.

The latest HTTP 503 was received at **2026-12-12T01:43:41.858760Z**, with `Retry-After: 1`. The 24-hour cooldown is the later deadline. Earliest eligibility is **2026-12-13T01:43:41.858760Z**, or **08:43:41.858760 on December 13 in Phnom Penh**. Socket-denied preflight at **2026-12-12T02:03:59.963078Z** returned `cooldown_passed: false`. The runner checks the pinned stop event and UTC time before creating the run directory and again before dispatch. [503 investigation](musicbrainz_503_investigation.md) · [Owner ledger](../../UPDATE.md)

## Prepared and verified

| Check | Evidence |
| --- | --- |
| Pinned one-record authorization | C02 was verified as unattempted and is position 71 of the original selection. The exact MBID is stored only in the owner-only plan `~/.local/share/music_recommendation/phase06a/p06a2/musicbrainz/plans/musicbrainz-api-diagnostic-v1.json`. SHA-256 `cdb9534ae6db5a1aef90d6cf1e2888f85d50d711fc96919e5939e145019625a5`. |
| Separate runner | Reuses the hardened client, allows one HTTPS attempt, zero retries and zero redirects, with a 12-second request deadline and a 128 KiB response limit. Requires the owner-approved User-Agent at runtime. Sanitizes allowed response headers and writes only the allowed projection. Runner SHA-256 `c090ac98284e2c09f97a12f8380eacf0b6fa2916bb12982c078d6ecedee6aa90`. [Runner](../../scripts/acquire_musicbrainz_diagnostic.py) |
| Owner-only storage and resources | Private root and plans directory verified at 0700, plan verified at 0600. Preflight applied a 2 GiB address-space ceiling and 64 MiB per file with at most six outputs in the new run. Peak preflight RSS was 107,348 KiB. The WSL guest reported 1,018,466,623,488 bytes free and the Ubuntu backing Windows volume had 24,626,925,568 bytes free. Recheck free space and placement at execution. |
| Socket-denied verification | WSL Python 3.12.9 passed **37 tests in 6.56 s** (0 failed, 0 skipped) across the diagnostic, continuation and hardened client. Tests covered the cooldown edge, exactly one request across success, HTTP stop, redirect and transport failure, header sanitization, owner-only modes and restart refusal. [Diagnostic tests](../../tests/test_musicbrainz_diagnostic.py) |
| Independent adjudication | Independent reviewer assigned and acknowledged before any live request. Review any successful C02 projection after execution, or independently verify zero adjudicable rows if none are returned. No adjudication result exists yet. |
| Historical preservation | Reconciled all 12 previous pilot file digests and the Phase 06 lock, test aggregate and private deployment manifest against their recorded hashes. The proposed diagnostic run directory does not exist. |

## Pending execution

A one-time continuation card was offered for **2026-12-13 08:43:42 Phnom Penh time**. The app requires activation of the exact-time schedule, and the task list showed no active diagnostic schedule at preflight. The owner's authorization is already recorded. Activation would schedule the approved attempt without granting any additional acquisition permission.

When the gate opens, recheck the current authorization, cooldown, host-backed free space and run directory. Run the single live command from the WSL project root with Python 3.12.9, one BLAS thread and the approved runtime contact. Stop after the first response or transport failure. Reconcile the new private run and obtain independent adjudication before issuing the complete execution report.

**No API request, retry, acquisition or live run occurred.** C01 and all other keys remain outside this authorization. The original pilot and continuation evidence, raw data and Phase 06 artifacts were preserved. ListenBrainz remains deferred and Phase 07 remains locked.

## Native Windows scheduling

U-0090 records the owner-requested one-time task `MusicBrainz-C02-Diagnostic-V1` for **2026-12-13 08:43:42 (Asia/Phnom_Penh, UTC+7)**. It uses the current user's interactive Windows token. The user must be signed in and Windows must launch inside that second. No catch-up or restart is allowed. The earlier app scheduling suggestion is superseded and should stay inactive. [Windows launcher](../../scripts/run_musicbrainz_c02_scheduled.ps1) · [WSL bootstrap](../../scripts/run_musicbrainz_c02_scheduled.py)

The existing live command is `.venv/bin/python -B scripts/acquire_musicbrainz_diagnostic.py --live` in the project root under WSL Ubuntu. The scheduled wrapper gates that exact command. The preflight-only path uses `--preflight` and makes no API requests.

Scheduler readback after enabling reported **Ready**, a single `MSFT_TaskTimeTrigger`, next run **2026-12-13T08:43:42+07:00**, trigger end **08:43:43 local**, no recurrence or missed-start catch-up, disabled demand start, zero restart count, and an interactive limited principal matching the current Windows account SID. The PowerShell action's working directory is the Music_Recommendation project root. WSL Ubuntu Python 3.12.9 passed wrapper verification with the pinned authorization and owner-only storage. The cooldown was active, the run directory was absent, and Task Scheduler showed no prior execution. No live request was dispatched.

Windows must start PowerShell in the exact scheduled second and the user must be signed in. A late or missed launch skips the request. The runtime also fails closed if Tracking.md or UPDATE.md changes after the authorization fingerprint was armed.

# P06A.2 MusicBrainz HTTP 503 investigation

**Date** 2026-12-12 (Asia/Phnom_Penh) · **Status** Read-only investigation complete. Any diagnostic request requires separate owner approval.

Both retained HTTP 503 responses came from requests for the same recording (continuation sample **C01**), approximately 65 minutes apart. The first run recorded no response headers. The continuation recorded `Retry-After: 1` and stopped without retrying. The journals cannot establish the provider-side cause. No API requests were made during this investigation.

## Historical request comparison

Times are UTC. Elapsed response times are differences between journal timestamps.

| Run and request | Request start | Response recorded | Elapsed | Status | Retained response headers and disposition |
| --- | --- | --- | ---: | ---: | --- |
| Original #1 | 2026-12-12T00:38:18.018124Z | 2026-12-12T00:38:18.990447Z | 0.972 s | 200 | Headers unrecorded. One permitted direct-ID projection. |
| Original #2, later designated C01 | 2026-12-12T00:38:19.121998Z | 2026-12-12T00:38:19.772665Z | 0.651 s | 503 | Headers and body unrecorded. `stop_http`. |
| Continuation #1, C01 | 2026-12-12T01:43:36.817230Z | 2026-12-12T01:43:41.858760Z | 5.042 s | 503 | `Content-Type: application/json` and `Retry-After: 1` retained. No body. `stop_http`. |

The original two starts were **1.103874 s** apart. The two 503 request starts were **1 h 5 min 17.695232 s** apart. The continuation start was **1 h 5 min 17.044565 s** after the first 503 response was recorded. The two 503 events targeted the same URL, compared locally without publishing its MBID. The sole HTTP 200 came from a different recording. The continuation made only one request, so it has no within-run spacing measurement. Neither run retried after HTTP 503. [Original pilot report](musicbrainz_api_pilot_report.md) · [Continuation execution report](musicbrainz_continuation_execution.md)

## Confirmed findings and unresolved questions

- The original pilot completed **1 of 100** selected records. The continuation completed **0 of 10**: C01 was rejected and C02–C10 were unattempted. The selection and counts had already been reconciled to the two manifests.
- The original journal cannot show whether the first 503 carried `Retry-After`. The earlier client checked it in memory but omitted response headers from the stop entry. The continuation client records allowlisted headers. Its journal contains the sanitized value `1`. Neither 503 has a retained response body. [Hardened transport and journal](../../scripts/acquire_musicbrainz_pilot.py)
- The longer time to the second 503 is an observed client-side interval between journal events. It cannot identify which network or service stage consumed the time.
- The data cannot establish whether the errors applied to other MBIDs, whether either response came from a specific provider component, whether the service was generally available, or whether any future wait would resolve the issue. The journal records one successful request and two rejected requests, with no independent service-side logs. It provides no basis for attributing the errors to rate, routing, load or the recording itself.

The comparison ran locally with socket operations denied. Both run-manifest and journal SHA-256 values matched prior evidence, and all **12 files** across the two private run directories retained identical before/after digests. No row identifiers, contact information or source URLs are disclosed here.

## Proposed cooldown and retry policy

| Event | Proposed action |
| --- | --- |
| HTTP 503, 429, or any response carrying Retry-After | Stop immediately, preserve the sanitized status/header in the journal, and send no more requests in that run. No timer may restart the run. |
| Minimum interval before an owner-approved diagnostic | At least **24 hours from receipt of the most recent service rejection**, or until the latest valid Retry-After instruction in that stopped run expires, **whichever is later**. Use UTC receipt for a delay and the UTC deadline for an HTTP-date. This is a proposed project guardrail. The captured value of one second is not treated as permission to resume, and the 24-hour choice is not evidence of likely recovery. |
| Missing, malformed or conflicting Retry-After | Preserve the missing or invalid status. Apply at least the 24-hour project cooldown and require owner review before proceeding. If timing is uncertain, pause and resolve it rather than guess. Access denial and TLS/certificate failures need a permission or trust review, regardless of elapsed time. |
| HTTP response or transport failure in the diagnostic | **Zero retries.** Every outbound attempt counts, including a failed connection. Stop on the first response or transport failure. Do not follow redirects, swap endpoints or networks, or substitute a second key. |
| Any later multi-record proposal | Require separate approval. Proposed default is no retry for any HTTP status, no automatic resume, and at most one charged retry per key for an eligible transient transport failure before a response, only under that future approval. TLS failures, policy rejections, invalid response media/encoding, size limits, and any known HTTP response are excluded from retry. Stop the run when its retry or request budget is reached. |

The continuation's most recent recorded rejection was received at **2026-12-12T01:43:41.858760Z**. On the current evidence, the proposed 24-hour rule makes **2026-12-13T01:43:41.858760Z** the earliest possible diagnostic time. This is a lower bound, not a scheduled execution or permission. Recalculate it at preflight if any later rejection has been recorded.

## Single-record diagnostic proposal

**Candidate: C02 only.** It is the first previously unattempted key after C01 in the pinned continuation plan, original training selection position **71**. Its zero-attempt disposition was verified. The exact public recording MBID remains in the existing owner-only continuation plan. No new selection manifest or run directory was created. C01, C03–C10 and the 89 keys outside the continuation batch are excluded.

| Control | Proposed limit |
| --- | --- |
| Run and custody | New run ID `musicbrainz-api-diagnostic-v1` only after approval. Pin a one-key authorization manifest, source selection digest and hardened-client digest. Use a separate owner-only WSL directory (0700) and files (0600) outside the repository and both historical runs. No overwrites. |
| Request | One permitted unauthenticated HTTPS GET to the same official recording lookup, using only the selected public MBID and the approved application User-Agent. Use the hardened client with explicit TLS verification and existing core-field allowlist. One sequential worker and at least **2 seconds** start spacing if the global client guard applies. No other requests may share this diagnostic run. |
| Caps | **1 selected key, 1 total HTTP attempt, 0 retries, 0 redirects**. **12 seconds** per request, **128 KiB** max response, **60 seconds** local execution, **2 GiB** workspace and peak RSS, and at least **4 GiB** free on the private host-backed destination. Run one worker and one BLAS thread. Fail closed before sending if the pins, contact, cooldown, isolation or resource checks fail. |
| Response stop | Stop after the one attempt regardless of outcome. Classify 200 as a projection outcome, 404 as unmatched, no-follow redirects or unverifiable ID changes as requiring separate adjudication, and 503/429/denial/unexpected HTTP errors or Retry-After as a service stop. Also stop on transport/TLS failure and malformed, oversized or disallowed responses. |
| Evidence | Record UTC times, attempt count, status and allowlisted headers, projected digest if eligible, stop reason, time, RSS and storage. Preserve no raw response bodies. Use frozen training identity evidence only and obtain independent adjudication before calling a successful return a verified match. Reconcile all outputs and apply the established pilot retention and deletion policy. |

A 200 would demonstrate the lookup worked for **one different recording at that time**. A 503 would establish another observed rejection on that key. Neither result identifies the cause of the earlier errors or supports a catalog-wide claim. A 404, redirect or transport failure stays a distinct result and does not trigger a replacement lookup. [Prior approved selection](musicbrainz_continuation_authorization.md) · [Data governance and custody](../../docs/model_development.md)

## Owner authorization requirements

1. Explicitly authorize **C02 and one attempt only**, the separate run ID, and the cooldown and zero-retry policy. Confirm continued permission to send that public MBID and reuse the approved project contact.
2. Authorize creation and verification of the one-key manifest and narrow adaptation for the one-attempt cap. Require socket-denied synthetic tests, unchanged historical artifacts, resource checks and an independent adjudicator assigned before sending.
3. Approve the private destination, retention and aggregate reporting, then stop for a separate owner decision after the diagnostic. No retry of C01, continuation of any batch, additional sources, model changes or Phase 07 work is implied.

**Stop:** This report is preparation only. No API requests, retries or acquisition were performed. ListenBrainz remains deferred, Phase 06 stays frozen and Phase 07 stays locked.

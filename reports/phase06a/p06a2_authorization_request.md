# P06A.2 authorization — bounded MusicBrainz API pilot

**Decision date** 2026-12-12 (Asia/Phnom_Penh) · **Scope** Non-commercial academic feasibility, up to 100 frozen training recording keys. The owner authorized this API route subject to source, privacy and permission checks and supplied the approved User-Agent contact. The offline route is superseded for this pilot. See the [historical offline preflight](musicbrainz_pilot_preflight.md). ListenBrainz remains deferred.

## Source and permissions

MusicBrainz identifies its public web service as free for non-commercial use. Authentication is needed for submissions and user-information requests. This pilot uses unauthenticated HTTPS GET of public recording MBIDs and requests only artist credits as an include. Core data is CC0. Supplementary tags, genres, ratings and annotations remain outside scope. The publisher requires a meaningful, contactable User-Agent and at most one call per second. Public WS/2 lookups are distinct from the publisher's data feed. [API terms and lookups](https://musicbrainz.org/doc/MusicBrainz_API) · [Rate and identification rules](https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting) · [Core data license](https://musicbrainz.org/doc/About/Data_License)

Owner authorization permits submission of only selected public recording MBIDs. No listener IDs, MSIDs, histories, titles, local item indices, popularity strata, account credentials or split/evaluation information leave WSL. Requests are ordered by selection hash across strata. The approved project contact is passed at runtime and kept out of project files and pilot outputs. The API may return standard fields by default. The script saves only the permitted projection and hashes its canonical bytes. It discards the raw response and excludes all supplementary fields. This scope does not clear baseline provenance or grant publication or redistribution rights.

## Registered experiment

| Control | Registered value |
| --- | --- |
| Run | `musicbrainz-api-v1`, one run, WSL Python 3.12.9, one sequential worker. |
| Selection | Four approved popularity strata over direct MBID training keys, 25 keys per stratum. Frozen item and fallback hashes, fixed salt and exact-key tie break from the offline design. Verify the Phase 06 lock and repeat selection before sending requests. |
| Request policy | HTTPS GET to `musicbrainz.org/ws/2/recording/`, 1.1 seconds minimum start spacing, 120 total attempted requests, 12 seconds per attempt, 128 KiB response cap, at most one transport retry per recording. Service rejection or throttling stops immediately. No redirects are followed. |
| Match categories | Exact direct ID, returned ID different from request, observed but unverified safe same-origin redirect, ambiguous, and unmatched. Independent verification of a redirect needs separate documented evidence, so observed redirects do not enter enrichment coverage or accuracy. |
| Endpoints | Report observed permitted fields and hypothetical direct-ID additions on the same denominator. Compare existing title and artist display coverage. Duration and structured credits are additional fields absent from the frozen catalog schema. No catalog is modified. |
| Evidence | Record append-only request starts, outcome and UTC retrieval times, source URLs, allowlisted response hashes, sample and input digests, Parquet digest, coverage/missingness, request counts, elapsed time/RSS, and failures. Keep row evidence private. |
| Stop | At 100 keys, request cap, guardrail failure, or service rejection. No restart after the run directory is claimed. No expansion, model changes, evaluation scoring, or Phase 07 work. |

Live metadata is labeled with actual retrieval timestamps. It is neither the December 10 archive nor evidence of availability before the frozen cutoff. The pilot can measure observed metadata coverage. Semantic match accuracy and redirect confirmation require a separate, independent adjudicator comparing private frozen titles/credits and the projection, with primary decisions withheld. Review every result because the sample is at most 100 and separate exact-ID and changed-ID and observed-redirect strata. Report denominator, confirmed results and unresolved cases. The OpenCode code review does not substitute for match adjudication.

Owner-only WSL storage, 0700 directories, 0600 files, a separate cache and Parquet, and the previous 7-day transient/30-day pilot-row retention limits apply. The source scope and full-dump estimates remain available historically in the preflight. [Pilot runner](../../scripts/acquire_musicbrainz_pilot.py) · [Configuration](../../configs/musicbrainz_api_pilot.yaml) · [Development rules](../../docs/model_development.md)

**Execution outcome** The single live run stopped on request 2 after HTTP 503. Only one projected recording row was retained. See the [partial pilot report](musicbrainz_api_pilot_report.md). Any further request needs separate owner authorization.

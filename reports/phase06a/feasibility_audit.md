# P06A.1 performance and data feasibility audit

**Date** 2026-12-11 · **Scope** Documentation, approved aggregate evidence and official source documentation. Source access, downloads, account access, joins, training, tuning and test scoring were outside this audit.

## Existing data and feasible sources

The five prepared files contain 8,095,075 reconciled events. Their extraction query, extraction date, sampling, consent and applicable license are unverified. Footer metadata shows no provenance or license notice. The recorded clients include Last.fm and Spotify imports. Earlier years have 107–135 users each with near-complete overlap with 2026, which has 28,458 users. Train has only 188 listeners, and November 29 represents 92.76% of test events. Additional history is valuable if it expands eligible listener or item support across dates, with particular attention to histories available before prediction. The owner needs to supply original source, preparation and permission evidence for the prepared files. [Provenance](../phase02_provenance.md) · [Phase 03 validation](../phase03_completion_report.md) · [Phase 06 analysis](../phase06_test_analysis.md)

| Baseline | Observed data-quality and metadata gaps |
| --- | --- |
| 8,095,075 raw events | Duration is null in 63.69%. Exact listener/MSID/timestamp duplicate groups were zero. Normalized metadata yielded 82,148 candidate groups, retained unless independently confirmed. |
| 1,369,130 frozen training-catalog items | All items have title and artist fields. Album is present for 1,267,180, tags for 670, and genre for zero. |

Event-level and training-item counts have different denominators. [Raw data quality](../dataset_audit.md) · [Training metadata](../phase04_completion_report.md)

| Candidate | What it could add | Feasibility decision |
| --- | --- | --- |
| Official ListenBrainz exports | Wider listening history and a prospective holdout, subject to actual temporal coverage and selection. | First history source to assess. The official site lists full and incremental exports and describes its public listen data as CC0. That statement does not establish provenance or permissions for the prepared files or authorize re-identification. Require a named snapshot, scoped extract with bounded storage, documented privacy basis and overlap audit before acquisition. [ListenBrainz data](https://listenbrainz.org/data/) |
| Consented first-party histories and seeds | Earlier context for actual cold listeners or a prospective evaluation cohort with recorded onboarding choices. | Consider an opt-in pilot after explicit approval. Use verified account linkage where needed, short retention and only relevant music events. Source availability and cohort size are unknown. |
| Last.fm | Timestamp-bounded scrobbles for opted-in users. | Defer as a secondary source. The endpoint requires a username and API key, and some baseline histories may already contain the same scrobbles. Confirm applicable API terms and permission for this use before any call. Exclude now-playing records from completed listens. [Recent tracks documentation](https://www.last.fm/ru/api/show/user.getRecentTracks) · [API terms](https://www.last.fm/tr/api/tos) |
| Spotify | Individual Extended Streaming History exports can include UTC end times and track URIs. | Defer. These exports may overlap existing imports and include unrelated private fields. Spotify's Developer Policy restricts use of the platform and Spotify content for ML. Personal export access does not establish approval for this project. Confirm applicability and rights separately before considering a consented export. [Export fields](https://support.spotify.com/tr-en/article/understanding-your-data/) · [Developer policy](https://developer.spotify.com/policy) |
| MusicBrainz | Recording and artist identifiers, release relationships and other core catalog fields. | First metadata source to assess. Prioritize core CC0 fields via a dated snapshot or a small approved lookup pilot. Supplementary annotations, tags and genre associations carry CC BY-NC-SA 3.0 per MusicBrainz and require a separate field-level use decision. Use its API only within the documented one request/second cap and identification policy. [Database field groups](https://musicbrainz.org/doc/MusicBrainz_Database) · [Data license](https://musicbrainz.org/doc/About/Data_License) · [API](https://musicbrainz.org/doc/MusicBrainz_API) |
| Discogs | Release and credit metadata where validated external identifiers exist. | Secondary candidate after MusicBrainz. Its API distinguishes CC0 and restricted content. Require a field-specific terms review and an approved linkage sample. Release or master IDs do not establish recording identity. [Discogs API terms](https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use) |

## Identity, overlap and time

- **Listener matching.** Use source-namespaced stable IDs. A same-source join needs proven ID lineage. A cross-platform link needs verified user-provided linking and consent. Keep unlinked listeners distinct. Display names, behavior and taste are insufficient linkage evidence. Strip unnecessary usernames, IP addresses, and device data from any approved derivative.
- **Recording matching.** Prefer a valid direct recording MBID, retain namespaced MSID fallback and keep a separate versioned crosswalk. Resolve exact external recording IDs only through verified mappings. ISRC and release/track links need ambiguity checks. Use artist credit, title, duration and version as adjudication evidence with no title-only merge. Separate match tiers and quarantine one-to-many or conflicting joins. Baseline MBIDs are present on 2.93% of event rows. Phase 03 verified 25,139 eligible training aliases and 233 ambiguous MSIDs. Raw coverage for a metadata join, distinct-recording coverage and hit precision must be measured separately. [Dataset audit](../dataset_audit.md) · [Phase 03 identity](../phase03_completion_report.md)
- **Pilot match gate.** For any later proposed automated tier, estimate precision on a stratified, independently adjudicated sample of at least 200 proposed links per tier, or review all links if fewer. Require a two-sided 95% Wilson lower bound of at least 0.98 to automate a fuzzy tier. A smaller sample that cannot clear the bound stays manual or excluded. Report unresolved, ambiguous and unmatched shares and availability by cohort. This is a proposed gate for owner review.
- **Overlap and chronology.** Before merging, inventory UTC event times and source availability by period, distinct listener and item counts, eligible query support, and source overlap. Classify exact confirmed duplicates, timestamp-offset or importer candidates, genuine repeat events and unverifiable links. Only confirmed duplicates can be excluded with a stable reason and row accounting. Timestamp proximity alone is insufficient. Respect equal timestamp groups at split boundaries and keep burst/outside-burst reporting. Compare the common catalog separately from any expanded-catalog track. Dates and overlap of potential new data are unverified.
- **Fresh evaluation.** The latest verified prepared event date is 2026-11-30. A prospective window after that date is a candidate, subject to provenance, availability and support. A newly acquired retrospective source is suitable for a final holdout only if its query outcomes are demonstrably disjoint and uninspected. Capture metadata snapshot and field availability separately from recording release dates. No Phase 06 test evidence can select settings, windows or candidates. [Evaluation plan](evaluation_plan.md)

## Experiments and resource feasibility

| Workstream | Next experiment if authorized | Feasibility and constraints |
| --- | --- | --- |
| Listening history and metadata | Count as-of eligible coverage gains from additional distinct users and lawful enrichment. Compare current features to a core-only metadata version. | Conditional on source approval and identity checks. Extra rows alone may add repeats or reinforce the burst. |
| Cold start | Compare unchanged popularity fallback, seed-artist/track retrieval with the existing content and Item-KNN components, and few-history Hybrid. | A prefix-censored warm proxy tests onboarding mechanics, with separate results from real unseen listeners. With no preference signal, personalization gains cannot be inferred. New items need a separately locked catalog track. |
| Hybrid, discovery and diversity | Remove one existing source at a time, compare a discovery-specific pool against Item-KNN, and rerank existing candidates with artist caps. | Feasible on bounded heads. Hybrid led ALS on repeat validation NDCG@10 (0.05471 vs 0.04916), while Item-KNN led Hybrid on novel validation (0.00607 vs 0.00159). All five models had zero cold-listener long-tail exposure at K=20 and low catalog coverage. Report diversity with relevance and missing artist IDs. |
| CPU speed and memory | Profile source scoring, top-head retrieval, normalization, fusion and fallback before choosing an optimization. Measure candidate allocation and cache behavior. | Existing reports establish end-to-end benchmark differences. They do not attribute latency to a particular stage. Try output-preserving reuse and bounded allocation first. Cache keys must include version, protocol, context and mask/history, with a size cap. |

Static inspection found three profiling targets. ALS multiplies each warm listener factor vector against the full item factor matrix. Item-KNN computes a sparse neighbor signal and then allocates a catalog-length score array. The Hybrid scores its sources once for each warm query and scans source vectors separately for repeat and novel retrieval. A bounded fusion union therefore does not eliminate upstream catalog scanning. Preserve the current cross-protocol score reuse and measure the cost of eligibility scans and temporary arrays before changing that path. These are code-path observations and the relative timing of these stages remains unverified. [ALS scorer](../../src/models/als.py) · [Item-KNN scorer](../../src/models/item_knn.py) · [Hybrid retrieval](../../src/evaluation/hybrid_validation.py) · [Head selection](../../src/models/hybrid.py)

Hybrid validation p95 was 231.96 ms for both protocols together versus 40.66 ms for ALS. Loaded RSS in the load-only check was 624.90 MiB versus 356.99 MiB. A fresh CPU profiling run is proposed for later authorization. Existing latency cannot support an SLA or claims about steady-state RSS, concurrent throughput or production latency. [Selection benchmark](../experiment_results.md) · [Coverage and latency](../phase06_test_analysis.md)

The P06A.1 WSL snapshot showed 16 logical CPUs, 7,566 MiB visible RAM, 6,979 MiB available, 2,048 MiB swap and about 129 GiB free on the repository drive. The WSL filesystem reported 949 GiB free within its virtual volume. That figure is not a host disk capacity commitment. Previously the feature bundle occupied 318,002,079 bytes and the largest feature-build peak was 1,252,372 KiB. Use one BLAS thread and one staged experiment at a time initially. For any approved pilot, measure compressed input, projected batches, indexes, sparse-array bytes, peak process-tree RSS, output, and temporary/rollback copies before scaling. Budget peak disk as input plus staged derivatives, workspace scratch and one rollback copy, measured against both WSL and its host volume. For the first pilot, propose a process-tree peak RSS below half of RAM available at launch and no new swap use. Stop and re-scope if the approved budget is exceeded. Full dump size, projected bytes per row, join throughput and actual resource requirements remain unverified. [Environment baseline](../phase01_environment.md) · [Feature statistics](../phase04_completion_report.md)

WSL capacity evidence from the audit command `getconf _NPROCESSORS_ONLN; free -m; df -h / /mnt/d` is recorded below. This is a timestamped feasibility snapshot and will need rechecking before any authorized run.

```text
Logical CPUs                        16
WSL RAM total / available (MiB)     7566 / 6979
WSL swap total / used (MiB)         2048 / 0
WSL root filesystem free           949 GiB
Repository volume free             129 GiB
```

A separate MusicBrainz lookup for every training-catalog recording would take about 16 days at one request per second before retries. An owner-approved, capped identifier sample or a bounded projection from an approved dated snapshot is a more practical feasibility test. No dataset or record payload was fetched. [MusicBrainz dump documentation](https://musicbrainz.org/doc/MusicBrainz_Database/Download)

## Open decisions at the P06A.1 gate

1. Confirm baseline provenance and terms (R-003), the privacy and consent basis (R-007), and any specific source, field, budget and retention scope to authorize later. Defer Spotify and Last.fm unless their proposed use is cleared.
2. Approve the proposed cohort and trade-off rules or revise them before any implementation. The burst and cold-start risks (R-005 and R-006) persist. No matching precision, new data overlap or additional cohort support was demonstrated in this desk audit.
3. Decide whether a prospective holdout can be collected independently. Holdout dates, sizes, fingerprint and scoring authorization remain pending.
4. Keep the serving measurements and Phase 07 locked behind separate approval. The frozen Phase 06 reference remains the rollback baseline.

## Builder verification

- WSL Python 3.12.9 passed **6 targeted tests** (0 failed, 0 skipped) in **7.66 s** using `.venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_phase06_lock.py tests/test_deployment_selection.py`. The full Phase 06 regression remains historical evidence. A new full regression was outside this documentation check.
- `.venv/bin/python -B scripts/select_deployment.py --verify` matched the private Frozen Hybrid deployment manifest and its approved dependency references. Read-only SHA-256 checks matched the Phase 06 lock, frozen test aggregate, execution record, test analysis and comparison figure to the digests in the [Phase 06 completion report](../phase06_completion_report.md).
- Local checks passed for the seven workstream IDs, evidence links, approval status, chronological UPDATE entries and the project host-path scan for new documents. No model or evaluation scoring ran. Independent review and tracker status are recorded in [UPDATE.md](../../UPDATE.md).

### Frozen reference fingerprints

Direct read-only SHA-256 checks matched the following approval digests. The selector's `--verify` check also matched the referenced frozen artifacts and validation lineage. Phase 06 files and private bundles were unchanged. [Original approval evidence](../experiment_results.md) · [Verification log](../../UPDATE.md)

| Evidence | Matched SHA-256 |
| --- | --- |
| Evaluation lock | `f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472` |
| Historical test aggregate | `0de3772bac2bf49e0fbe80d10808dd22c640193fa43696db908a1bd525e694f3` |
| Private deployment manifest | `3aaaa923aa38c94ff1004ce6706695daf68fbcd4a130c3be1231a6cea7b6ca57` |
| Private Frozen Hybrid manifest | `cc44d876caef085dc9b76d013ffa3b07825656ce2a73594a7ae024569baa7570` |
| Private standalone model index | `801eef7f0c65c3c9d87d3151409ca4e0d862b3139aff1791bc4f772271275fc8` |

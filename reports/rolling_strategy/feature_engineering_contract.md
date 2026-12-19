# R01 · Feature engineering contract

This is a specification for future authorized work. The synthetic harness tests small invariants and never calls a project feature builder. Source contracts are [Phase 03](../phase03_completion_report.md), [Phase 04](../phase04_completion_report.md), [Phase 05](../phase05_completion_report.md) and the [selected hybrid recipe](../../configs/hybrid.yaml).

## 1. Input and lineage

For each [origin](rolling_protocol.md) use only the source ranges permitted by its new lock. W1 and W2 end at or before November 3 and fit entirely inside the historical training file. Only the third origin would also require the historical validation file. Preserve all 33 source fields untouched. Project only timestamp, source_file, source_row, user_id, recording_msid, recording_mbid, direct_recording_key, title, artist, album, genre and tags where needed. Do not read the original effective recording_key as a feature. Never reconstruct raw records.

Catalog inputs and interactions use only prefix rows. Derive holdout membership and relevance separately. A source row belongs to exactly one segment per origin, including outside. All keys, indices, frequency counters and artifacts are scoped to the origin. Never derive ID order from a holdout. Sort observed numeric user IDs and bytewise direct recording keys ascending. Require contiguous int32 indices and reversible mappings. Unknown IDs map to −1 and must be masked before array, sparse, neighbor or factor lookup.

## 2. Identity and time

- Recompute the direct key using the [identity contract](../../src/preprocessing/identity.py). Prefer a usable namespaced MBID, otherwise a namespaced MSID. Check equality to the stored direct key. Never merge on metadata.
- Within t < A, collect distinct MBID targets per MSID. Exactly one permits a later alias. Multiple targets are ambiguous and cannot map. Keep prefix interactions, history and catalog on direct keys. Only holdout observations lacking a direct MBID may consult a unique prefix alias. Retain cold keys and count ambiguous cases. Do not learn from validation or suffix.
- Keep provenance for fitted inputs. Every contributing timestamp must be strictly earlier than A. A stronger availability-time contract also requires observed_at < A, including imported metadata. The prepared source lacks independently verified arrival timestamps. The primary S01-compatible contract is explicitly event-time only. Under strict availability, a missing timestamp blocks certification. Late arrivals stay out and require counts and a separately reviewed support change.

## 3. Sparse and content representations

| Representation | Origin-local rule | Required verification |
|---|---|---|
| Interactions | C[u,i] = number of eligible prefix plays. Retain repeats. Sparse CSR, positive integer data, sorted unique column indices per row. | Sum equals prefix events. Shape U × I. nnz equals unique pairs. No dense U × I or I × I. |
| Weighting | Binary support for KNN, log1p(C) for content profiles. Observed ALS confidence = 1 + 40 log1p(C), implicit alpha 1.0. Missing coordinates stay implicit. | Same coordinates, finite values, C=1 gives 28.72588722. No second scale. |
| Catalog | Latest usable observation separately per field. Skip blanks and empty lists. Preserve physical training stream order across batches for tied timestamps. The last usable observation wins. Record source file and row for replay. The synthetic row ordinal represents this stream order. Preserve per-field source and time. | Reproduce [catalog logic](../../src/features/catalog.py). Do not fill from later album, artist, title, tags or genre. |
| Content | Follow [field encoder](../../src/features/content.py). Casefold and namespace title, artist, album and genre unigrams/bigrams. Add normalized categorical artist, album, genre and tags. Hash without alternating sign into 50,000 buckets. | One document per local item. DF counts documents containing each bucket. Zero weights outside 2 ≤ df ≤ 0.95 I. Otherwise IDF = 1 + ln((1+I)/(1+df)). Multiply counts then L2 normalize sparse rows. Report zero vectors, collisions risk and missing metadata. |
| History | Hᵤ = distinct prefix catalog items of u. Count distinct items for routing. Validation never extends Hᵤ at B. | Same history digest for both protocols and both segments of an origin. Empty history means cold listener. |
| Tail | Sort raw prefix play totals ascending, then catalog index. Take the first floor(0.8 I). | Freeze membership by origin before validation. Track whole-credit diversity separately from unverified primary artists. |

### Aggregate reference contracts

| Origin | U | I | Unique pairs | Unique aliases | Conflicting MSIDs |
|---|---:|---:|---:|---:|---:|
| W1 | 168 | 1,341,551 | 1,595,351 | 24,334 | 219 |
| W2 | 173 | 1,350,369 | 1,606,637 | 24,424 | 223 |
| W3-roll | 179 | 1,358,871 | 1,617,706 | 24,750 | 228 |

## 4. Common eligibility

One query per distinct active listener per segment. Let I be the local catalog and Y the distinct effective outcome keys for that listener and segment. Allowed candidates I, positives Y ∩ I. Novel candidates I ∖ Hᵤ, positives (Y ∩ I) ∖ Hᵤ. Seen repeats (Y ∩ I) ∩ Hᵤ. Both subsets partition the eligible positives. Record Y ∖ I and its raw event burden separately. Empty positives exclude accuracy only. Never delete unsupported, cold or fallback queries from availability denominators. Cold listeners with eligible positives may have descriptive fallback accuracy, never enter warm decision counts. Each arm receives the same candidate universe, relevance and query identities. Candidate retrieval inside a model may be narrower.

## 5. Proposed artifacts and isolation

Under a new private run ID, bind origin, cutoffs, input hash, code and configuration hashes, stage name, seed, train-only max timestamp, dimensions, counts, sorted mapping digests, parent artifact hashes, output hashes and storage modes. Fit stages and label stages have separate access. Record per-protocol eligibility digests and per-arm ranking/fallback receipts privately. Require exact prefix checksums on reload, sparse shapes, nonnegative finite confidence, matching origin, and no missing parents. Do not load a global snapshot and trim rows afterward. All modeling and regeneration remain unauthorized.

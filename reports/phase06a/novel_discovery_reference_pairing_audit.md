# Reference pairing audit · D01

**Exact cross-arm pairing is unverified.** D01 compared saved aggregates and streamed file bytes through SHA-256. No validation rows were decoded. The Phase 05 validation query and relevance fingerprints equal both registered H04 values and the current feature files. The four private H01–H04 quality directories each contain only aggregate.json.

| Archived arm | Combined ordered ranking SHA-256 | Evidence boundary |
|---|---|---|
| Frozen | `18e921b2bc04fa634dbc258bf9bdc9fe4afeb86165a2884139fda3162dbb3e7e` | Recorded reference also matches H02/H03 control digests |
| H02 | `a5910fee154e97ba22123433fd688026272018da99eed2758a0eb061a40bdbd4` | Saved nesting flag and aggregate reach. Separate 512 head and union hashes unavailable |
| H03 | `b41a6b9b33d0cb22aaa685589ef9c4cc7eb52326c6213605be9134e20cbd56e9` | Separate 256 head and raw-union hashes per protocol available |
| Item-KNN | `f018470841b4a366da246b97cec6ef8e9707d2337e88adedcc3b22b3abba9843` | Separate per-list order and fill records unavailable. Aggregate warm novel fallback covers nine full lists and 180 positions at K=20 |

The [historical encoder](../../src/evaluation/benchmark.py) hashes list length, native count and ordered catalog indices at K=20 in query and protocol order. This binds both protocols and fallback boundaries jointly. It cannot recover listener identities, individual list contents, isolated boundary hashes or relevance sets. Matching these hashes against future outputs requires separately authorized reference scoring. The [configuration](../../configs/novel_discovery_d01.json) records H03's head and union digests and the four ranking anchors. [Phase 05](../phase05_model_comparison.json) · [Frozen](../phase06_hybrid_validation.json) · [H02](hybrid_h02_results.json) · [H03](hybrid_h03_results.json)

Warm supports are 134 listeners / 24,595 eligible pairs repeat and 109 / 3,561 novel. Item-KNN warm novel NDCG@10 is 0.006847, versus 0.006068 across all 123 eligible listeners. Frozen, H02 and H03 warm novel values are 0.001791, 0.002428 and 0.004711. Six Item-KNN hit listeners versus two, three and four respectively are sparse descriptive counts. They establish neither paired differences nor a winner. The 14 eligible cold listeners lack adequate support. [Accepted plan](novel_discovery_improvement_plan.md)

D02 would need the authorized validation query and relevance rows, training histories and mappings, private stable listener keys including distinct identities for unknown index −1, per-listener history and exact binary relevant sets under both masks. Check identity, order, history, cold-positive counts and exact sets before inference. Reject equal-count substitutions, duplicates and missing keys. Confirm combined reference hashes and the 256 head anchors. Compare freshly generated 512 heads and raw unions directly within the proposed run, label them prospective and retain their digests. Historical 512 identity remains unverified. Stop if the owner requires unavailable historical evidence. No earlier experiment can supply it through aggregate arithmetic.

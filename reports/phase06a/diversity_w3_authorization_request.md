# P06A.6 · W3 authorization proposal

16 December 2026 · **Proposal only. W3 remains open. No execution authorized.**

The owner accepted Stages 1–2 under [registration v1](diversity_experiment_registry.md), [manifest](../../configs/diversity_v1.json) SHA-256 `8201d87c1bc17ce66da99960c280cf2e6ce88c209a1f464e4ca385505b4f5538`. Keep that version unchanged. The [10 synthetic checks](diversity_stage12_verification.md) are Codex builder evidence. OpenCode’s [PASS WITH WARNINGS](diversity_stage12_review.md) covers static consistency. Neither establishes real opportunities or paired relevance bounds.

## Owner decision requested

**First decision — preparation only.** Authorize a separate W3 execution lock, protected readers, synthetic checks and independent read-only preflight review. Keep real inputs closed during preparation. Pin source, dependencies, v1, D02 provenance, inputs, training credit and play-count lineage, workload, protocol masks, cohort definitions, archived reference digests, deterministic resampling, resource enforcement and output schema. Return the lock digest for approval. No changes to registered artifacts or deployment.

**Second decision — execution only under the reviewed digest.** Require a separate explicit grant identifying the permitted private evidence, validation inputs, exact original routes and maximum one invocation without retries. Prefer local reuse of saved scores. Explicitly authorize any required original-list reconstruction before it occurs. Record the grant separately. No D02 five-arm replay, candidate swaps, reranked scoring, tuning, external access, historical test, holdout or benchmark. Any material change returns to the owner.

## Four required checks

| Check | Inputs and comparison | Required outcome |
|---|---|---|
| V-R opportunity | Original H03 256-head RRF60 repeat lists | At least ceil(N_R / 5) qualifying lists |
| V-N opportunity | Original standalone Item-KNN novel lists | At least ceil(N_N / 5) qualifying lists |
| V-R relevance | Original H03 repeat minus matched Frozen 256 min-max repeat | Paired one-sided 95% lower bound meets repeat margin |
| V-N relevance | Original Item-KNN novel minus matched Frozen 256 min-max novel | Paired one-sided 95% lower bound meets novel margin |

Here N_R and N_N denote separate all-warm list counts. Each outcome is **unverified**. Both routes and both safeguards are mandatory. No pooling or substitution of a stronger result from another route.

## Evidence strategy and stop points

1. Under an execution grant, authenticate the [D02 run record](novel_discovery_d02_run_record.json), [builder receipt](novel_discovery_d02_verification_receipt.json), execution anchor and private evidence hash against the independently retained trusted values. The [retention contract](novel_discovery_d02_e01_remediation.md) describes per-listener scores, eligibility, denominators, strata and protocol digests. Verify owner permissions, completeness, unique tokens, order, matching and archived support locally. Reject discrepancies. Never export row-level evidence.
2. Prefer computing only the two original-route relevance bounds from existing full-precision D02 scores, without loading models. Require paired records for the same protocol and its Frozen comparator. The earlier Combined contrasts cannot supply these bounds. Do not subtract published intervals. If the saved evidence is incomplete or the route cannot be matched, stop. Do not silently substitute fresh scoring.
3. If both relevance gates clear, use only verified original lists for opportunity counts. Ranking digests and aggregate summaries cannot reveal credits, tail status or the native boundary at positions 10–12. No reusable positional archive is assumed. If one exists, require exact lineage and hash agreement. Otherwise the grant must specifically permit reconstructing only H03 repeat and Item-KNN novel from frozen training artifacts and the authorized non-test workload. Any broader reference scoring requires a new decision. Check original per-protocol pairing, item order and native/fill boundaries against the retained D02 digests before accepting counts. If a digest covers the full query sequence, require that exact sequence including cold rows for parity and count only warm lists for exposure. Never compare a warm subset hash to a full-population hash.
4. Count opportunities without changing a ranking. Keep relevance labels outside the opportunity predicate. Report unperformed checks as unverified if an earlier gate stops execution. Retain a sanitized failure record and return to the owner.

## Opportunity definition

Keep one complete, ordered, eligible top 20 per warm listener per protocol. Include unsupported and entirely fallback lists. Retain the original repeat mask and remove history in novel retrieval, eligibility, fill and relevance. Reject duplicates, invalid catalog identities, incomplete lists or boundary mismatches. Verify frozen source ordering and ascending catalog-index ties. Never move independent popularity fill.

Use the bottom floor(4 × catalog size / 5) recordings by ascending raw training plays, then ascending catalog index. Use training-only whole-credit strings with casefolding and collapsed whitespace. A blank credit is unknown. Preserve ranks 1–9 inclusive (W1). Count a list once if rank 10 is native, non-tail and known, and the first qualifying rank in 11 then 12 is native, eligible, tail and known with a credit absent from known ranks 1–9. If neither qualifies, count zero. Never count both alternatives.

A shared outgoing and incoming whole credit is permitted. This can improve tail exposure with unchanged credit diversity. Record the same-credit subset as a descriptive count subject to privacy suppression. The accepted P3 limitation is the lack of a dedicated v1 test and explicit same-credit example. Keep the pinned files intact. Any separately approved W3 synthetic harness should cover this case. Primary-artist diversity remains unverified.

For each protocol separately, S opportunities among N complete all-warm lists imply a potential exposure increase of S/(10N). Require S ≥ ceil(N/5), or **28 per protocol at N = 138** (W2). Recalculate independently for an approved change in N. Investigate unexpected support drift before proceeding. Fewer relevance-eligible listeners alone do not change this denominator. Report native, partial and full-fill counts, unsupported counts, opportunities by first qualifying rank, disqualifications and shortfall. This arithmetic measures opportunity frequency only. It does not establish relevance or statistical superiority.

## Paired relevance safeguards

Use identical ordered warm listeners with at least one distinct eligible binary positive after the protocol mask. Require ≥100 distinct paired eligible listeners and ≥100 unique eligible listener–recording pairs **in each protocol**. Check counts against the locked D02 support. Exclude unsupported queries from quality means and keep them visible in exposure. Keep cold outcomes descriptive. Preserve all eligible fallback queries.

For each eligible listener compute original-route NDCG@10 minus the same listener’s Frozen NDCG@10 under the same protocol. Give listeners equal weight. Use 10,000 paired whole-listener bootstrap replicates with seed 42 within fixed training strata (≤10,000 versus >10,000 distinct items), keeping stratum sizes fixed. Pin generator, stratum order and percentile interpolation before execution. Report both means, absolute difference, two-sided 95% interval, one-sided fifth percentile L, margin, support and nonzero differences. Preserve full precision for decisions.

* V-R requires L ≥ −min(0.05 × Frozen repeat mean, 0.002).
* V-N requires L ≥ −min(0.05 × Frozen novel mean, 0.001).

A zero Frozen mean permits no loss. Failed, underpowered or inconclusive results block advancement. Predeclare how to flag unstable or degenerate intervals before accessing outcomes. Do not relax the floor or reinterpret non-inferiority as superiority. The v1 exposure superiority family, its paired permutation and Holm tests, and reranked comparisons against the original route and Frozen remain reserved for separately authorized work. Reused validation and route selection limit generalization. No independent holdout claim.

## Privacy, limits and handoff

Use existing WSL Ubuntu Python 3.12.9, locked dependencies, one worker and one thread each for BLAS, OpenMP and Arrow. Enforce verified-buffer input allowlists and native isolation. No network or unlisted reads. Use a fresh owner-only WSL directory (0700) and exclusive files (0600). Preserve original evidence read-only. Keep tokens, histories, scores, ordered lists and per-query diagnostics private. Minimize transient buffers and remove incomplete scratch safely. Retain only required private paired evidence, digests and a trusted receipt. Release reviewed aggregates only. Independent review receives no private rows.

Proposed hard ceilings across the execution are 900 seconds, process-tree RSS ≤ min(2 GiB, half available WSL memory at launch), private scratch ≤1 GiB, ≥8 GiB free in WSL and on its actual Windows hosting volume, and zero new swap-out. Use sparse query-local operations. Record start/end UTC, versions, source and output fingerprints, launch memory, effective limit, minimum free space, peak tree RSS, scratch peak, elapsed time and swap delta. Stop on missing telemetry, limit breach, isolation failure, unauthorized access, fingerprint drift, missing support, pairing or parity errors. No automatic retry.

Return all four statuses, denominators, gate decisions, limitations, resource evidence and a locally reproducible verification receipt for independent static review and owner decision. W3 stays blocked if any check fails or is unresolved. Even four passes authorize no reranking experiment. Frozen Hybrid stays at 256-head min-max and Phase 07 remains locked.

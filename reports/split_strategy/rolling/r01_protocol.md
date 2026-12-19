# R01 · Rolling global chronological protocol v1

**Design and synthetic checks only · 19 December 2026**  
The owner confirmed the [S01 rolling-design section](../personalized_experiment_authorization.md) and current instructions as the authority for R01. Codex builder evidence only. No live execution lock, new split files, trained artifacts or performance results.

[R01 registry](r01_registry.md) · [Design verification](r01_verification.md)

## 1. Research question and decision

How consistently do the five existing approaches serve returning listeners when every listener shares one historical cutoff? Preserve the official Phase 03 global baseline and frozen Phase 06 deployment. S01 found that a common selection fence left only 23 repeat-allowed and 14 novel listeners at the 20-event per-user threshold. Keep S02 stopped. No minimum-history screen is imported here. Retain everyone, including single-play donors, cold listeners, unavailable items and unsupported queries.

**Recommend only an earliest-window engineering pilot, pending a new owner decision.** The smallest S01 novel cohort is 102, just two above the minimum. Losing three eligible listeners would make that comparison descriptive. A count threshold cannot prove power or ranking performance.

## 2. Exact calendar

Use integer event seconds and half-open UTC intervals. Dates below are midnight UTC in 2026. Let A be the training cutoff, B = A + 14 days and C = B + 14 days. Use the complete expanding prefix t < A, validation A ≤ t < B, development suffix B ≤ t < C and outside t ≥ C. Tied seconds stay together. All inputs end strictly before the historical test boundary of November 17. No historical test file is admissible.

| Origin | A | B | C exclusive | Prefix | Validation | Suffix | Outside |
|---|---|---|---|---:|---:|---:|---:|
| W1 | Sep 22 | Oct 06 | Oct 20 | 6,378,617 | 56,596 | 55,966 | 118,816 |
| W2 | Oct 06 | Oct 20 | Nov 03 | 6,435,213 | 55,966 | 58,791 | 60,025 |
| W3-roll | Oct 20 | Nov 03 | Nov 17 | 6,491,179 | 58,791 | 60,025 | 0 |

W3-roll refers only to the third calendar origin. P06A.6 W3 remains blocked. Each row reconciles to 6,609,995 development events. Never sum across rows.

```text
                 Sep 22       Oct 06       Oct 20       Nov 03       Nov 17
W1     prefix ──────┤ validation ├── suffix ──┤ outside ──────────────────┤
W2     prefix ───────────────────┤ validation ├── suffix ──┤ outside ────┤
W3-roll prefix ───────────────────────────────┤ validation ├── suffix ───┤
```

Each suffix becomes the next origin's validation period. Earlier validation can enter a later prefix only after that origin's cutoff has passed it. Suffix periods are disjoint in time but share listeners and training donors. Future evidence may never revise earlier artifacts, settings or reports.

## 3. Count expectations

All figures come from [S01 aggregate evidence](../split_feasibility_results.json). Each protocol cell is eligible warm listeners / distinct positive listener–recording pairs. These are support counts before scoring. S01 measured direct-key donors with prefix-only aliases and froze histories for both segments.

| Origin | Segment | Warm / cold listeners | Repeat-allowed | Novel |
|---|---|---:|---:|---:|
| W1 | Validation | 123 / 5 | 122 / 24,345 | 110 / 3,238 |
| W1 | Suffix | 127 / 8 | 122 / 24,932 | 102 / 3,332 |
| W2 | Validation | 129 / 6 | 123 / 26,082 | 102 / 3,220 |
| W2 | Suffix | 130 / 12 | 124 / 24,251 | 108 / 3,424 |
| W3-roll | Validation | 133 / 9 | 128 / 25,575 | 111 / 3,478 |
| W3-roll | Suffix | 132 / 38 | 128 / 23,350 | 106 / 3,696 |

The last suffix has the dates of the original validation period, but freezes history two weeks earlier. Do not substitute the original 134/109 support. Rolling queries are retrospective and conditioned on activity in each segment. They cannot estimate request frequency among inactive users.

## 4. Execution order for a separately authorized origin

1. Bind only owner-approved input descriptors and verify fingerprints before decoding. Pin source, dependencies, runtime, calendars and output locations. Fail closed on any mismatch.
2. Check whole-time boundaries, source coverage and exclusion counts. Construct the isolated prefix described in the [feature contract](../../rolling_strategy/feature_engineering_contract.md). Never use another origin's fitted state.
3. Verify the training stage receipts and exact support definitions. A protected verifier may issue count-only gates without exposing suffix rows or rankings to selection. No use of suffix evidence to change settings.
4. Compare the five fixed recipes on validation under identical queries. Record the validation decision, all settings, artifacts, denominators and hashes in a write-once signed-off receipt before any subsequent suffix scoring.
5. Only after explicit scoring authorization, use the same A snapshot, mappings and user profiles through the suffix. No refit at B. Score once, preserve all results, report failure paths and guardrails. Stop on any mismatch. W1 permission never unlocks W2 or W3-roll.
6. Publish suppressed aggregates only. Keep all protected logs and lineage in isolated owner storage. Roll back by abandoning the new namespace, never replacing an approved pointer.

## 5. Interpretation

This protocol studies event-time development performance. The existing recipes were selected partly using November 3–16 evidence, later than W1 and W2 and overlapping the final suffix. Chronological refits cannot remove that design knowledge. A separate prospective holdout, data availability evidence, power design and owner lock are necessary for independent claims. No superiority, serving or deployment decision is supported by R01.

[Selection and statistics](../../rolling_strategy/evaluation_plan.md) · [Leakage checks](../../rolling_strategy/temporal_leakage_safeguards.md) · [Resources](../../rolling_strategy/resource_estimates.md) · [Verification](r01_verification.md) · [R02 proposal](../../rolling_strategy/r02_one_window_authorization.md)


## 6. Rules for comparing recommendations

For each active listener use the same catalog and prefix history for all five approaches. Keep repeat-allowed recommendations eligible across the catalog. For novel discovery remove prior recordings from both candidates and outcomes. Deduplicate positive recordings within listener and segment. Report unavailable recordings, unsupported queries, cold listeners and fallback use alongside accuracy. No recommendations were generated in R01.

The planned primary comparison is the origin-local Hybrid versus ALS on warm repeat-allowed NDCG@10. A separate validation leaderboard is descriptive and cannot change this comparison. For each listener, average paired suffix differences across eligible origins first. Then give each distinct listener equal weight. Preserve the entire listener across bootstrap draws and sign flips. Never pool counts to meet a minimum. Report each origin individually.

## 7. Temporal limits and failure handling

No shared statistic, alias, item feature, IDF weight or listener profile can use observations at or beyond A. With trustworthy arrival times, require arrival before A too. Without them, limit interpretation to recorded event time. Historical recipe choice used later evidence. Neither the synthetic checks nor overlapping rolling segments establish independent generalization.

Stop on mismatched inputs, late evidence, altered denominators, inadequate support, unverified isolation, or any resource breach. Leave the official baseline intact. The design registry cannot authorize private inputs, feature generation, fitting or scoring. The only current decision is owner review of R01.

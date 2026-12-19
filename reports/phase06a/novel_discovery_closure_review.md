# D03 independent closure review

16 December 2026 · **PASS WITH WARNINGS** · Owner sign-off pending

OpenCode read-only reviewer, opencode/hy4-flash-free, session `ses_d82cfa980ffeDyQHXWAfKkIyOK`, exit 0. The approved free model became available after the recorded quota failure. This record summarizes the independent findings and identifies the remaining owner decisions. No P0 or P1 issue was confirmed.

## Evidence reviewed

OpenCode opened the [closure](novel_discovery_closure.md), [unchanged proposal](diversity_improvement_plan.md), [D01 registry](novel_discovery_experiment_registry.md), [evaluation plan](evaluation_plan.md), [public aggregate](novel_discovery_d02_results.json), [validation tables](novel_discovery_d02_validation.md), [run record](novel_discovery_d02_run_record.json) and [receipt](novel_discovery_d02_verification_receipt.json). The reviewer also received a public JSON extract covering warm @10, paired results, decisions, source attribution, movement and flag count. D01 registered the experiment. D03 designates closure and has no separate experimental registration.

The reviewer checked the two-test Holm calculation and all four reported non-inferiority comparisons. The adjusted p-values round to 0.49920 and 0.74320. Both primary contrasts failed. Novel non-inferiority failed against Item-KNN. The repeat gains remain secondary. Reject Combined 512 RRF60, retain Frozen 256 min-max, preserve experimental H02/H03 and keep H04 rejected. Item-KNN's observed lead does not establish superiority.

## Seven questions and reviewer priorities

| Question | Independent conclusion | Disposition |
|---|---|---|
| 1. Ranking invariants | By design only 10 and either 11 or 12 exchange places. Ranks 1–9, top-20 membership, eligibility and the native/fill boundary stay fixed. Only native items participate. | P3 W1. The proposal explicitly says 1–8. Clarify 1–9 at future registration. No execution check performed. |
| 2. Exposure threshold | V-R and V-N each need at least 28 qualifying swaps for 138 complete ten-item lists per protocol. | P3 W2. Make the separate denominators explicit at registration. No pooling. |
| 3. Interpretation | Each qualifying swap adds 0.1 to that list’s tail share at ten. Otherwise change is zero. Top-20 exposure stays fixed. | The nonnegative mean primarily measures opportunity frequency. Relevance can decline. |
| 4. Real opportunity counts | Synthetic fixtures and existing summaries cannot establish qualifying positions, credits or native boundaries for actual lists. | P2 W3. Require a separately authorized non-test feasibility check with pinned reference digests before a scored experiment. |
| 5. Original routes vs Frozen | Unaltered H03 repeat and Item-KNN novel must each clear the corresponding paired relevance guard against Frozen. Better point estimates alone are insufficient. | P2 W3. Required paired lower bounds are absent from reviewed public evidence. Failed or inconclusive checks block advancement. |
| 6. Artist identity | Whole-credit diversity remains a proxy. Even complete credit coverage cannot identify primary artists reliably across collaborations. | Primary-artist diversity remains unverified. |
| 7. Generalization | Repeated validation use and selection bias are explicit. No adequate untouched independent holdout has been established. | Development evidence only. Historical test stays sealed. |

Arithmetic clarification for W2. The reviewer’s shorthand omitted the ten-position factor. For s swapped lists, the exposure change as a fraction is s / (138 × 10). Thus 27 swaps yield 1.9565 percentage points and 28 yield 2.0290 points in one protocol. Recompute the ceiling if the denominator changes.

## Verification boundary

OpenCode compared the displayed receipt and run identifiers to the closure report. The builder had verified D02 prospective REV-02 retention and reconstructed the paired statistics locally. The receipt was created by the builder after the D02 review. Historical H04 evidence limitations, unavailable per-input transcript, incomplete telemetry and historical H02 512 identity limitations remain. OpenCode did not observe runtime or privacy controls, recompute hashes or inspect private evidence.

The reviewer recorded the prior builder results of 265 full-suite passes in 54.27 s and 30 supplemental passes in 42.83 s, 128 locked versions and 176 public pins. No tests, scoring or experiments were rerun. The independent review supports D03 closure with W1–W3 carried forward. Owner sign-off remains separate. No change to the proposal or authority to proceed to implementation.

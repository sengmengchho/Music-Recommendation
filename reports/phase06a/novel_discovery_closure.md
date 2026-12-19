# P06A.5 · Novel discovery closure

16 December 2026 · D03 · Owner accepted D02 as a completed negative experiment. The discovery family is closed. **D03 accepted by the owner. P06A.5 is complete.** See [U-0113](../../UPDATE.md).

**Reject Combined RRF60 512.** Keep Frozen Hybrid adaptive_10000_minmax at 256-head min-max. H02 and H03 retain experimental eligibility. H04 remains a failed quality candidate. No serving request, replay, tuning, promotion or change to the closed H02–H04 family.

## Decision record

[D01 registration](novel_discovery_experiment_registry.md) fixed one candidate and two required contrasts. [E01](novel_discovery_d02_e01_remediation.md) corrected missing private statistics before launch. The [corrected grant](novel_discovery_d02_e01_live_approval.json) was consumed once on 15 December. D03 used the [public aggregate](novel_discovery_d02_results.json) and [validation tables](novel_discovery_d02_validation.md) for diagnosis. The tables retain every arm and cutoff, including unfavorable outcomes.

Warm novel support was 109 eligible listeners and 3,561 distinct positive pairs. Repeat support was 134 and 24,595. Both clear 100/100. Of 138 warm queries, 29 novel and four repeat had no eligible positives. Only 14 of 32 cold listeners qualified per protocol. All 32 received full fallback with zero hits through 20. Inference excludes unsupported queries. Exposure includes them.

| Warm @10 | Novel NDCG | Novel HR | Novel recall | Listeners hit | Repeat NDCG |
|---|---:|---:|---:|---:|---:|
| Frozen | 0.00179072 | 1.835% | 0.00094201 | 2 | 0.06042165 |
| Item-KNN | 0.00684743 | 5.505% | 0.00267856 | 6 | 0.03883758 |
| H02 | 0.00242771 | 2.752% | 0.00117724 | 3 | 0.06579162 |
| H03 | 0.00471108 | 3.670% | 0.00170537 | 4 | 0.07270200 |
| Combined | 0.00423882 | 2.752% | 0.00146394 | 3 | 0.07633688 |

Item-KNN led observed novel outcomes at ten. Six listeners with hits and no registered Item-KNN superiority test against every arm leave superiority unestablished. Combined reached 36 of 134 repeat listeners versus 30 for Frozen. This favorable secondary endpoint cannot reverse the discovery decision.

| Contrast | Novel Δ NDCG@10 | Two-sided paired 95% CI | Raw p | Final Holm p | Gain / positive CI / HR / recall / Holm |
|---|---:|---|---:|---:|---|
| D-F vs Frozen | +0.00244810 | [−0.00012376, 0.00674880] | 0.24959750 | 0.4991950080499195 | Pass / fail / pass / pass / fail |
| D-K vs Item-KNN | −0.00260861 | [−0.00906162, 0.00506090] | 0.74320257 | 0.7432025679743203 | Fail / fail / fail / fail / fail |

| Comparator | Repeat Δ and paired 95% CI | Repeat lower / NI floor | Novel lower / NI floor |
|---|---|---|---|
| Frozen | +0.01591523 [0.00461945, 0.02843556] | 0.00624007 / −0.00200000 pass | −0.00006188 / −0.00008954 pass |
| Item-KNN | +0.03749930 [0.01196206, 0.06507994] | 0.01558069 / −0.00194188 pass | −0.00803346 / −0.00034237 fail |

Both comparisons failed. The original gain requirement was ≥0.0005 and ≥5%, with strictly higher HR and recall, positive interval lower endpoint, two-test Holm at 0.05 and both one-sided 95% non-inferiority bounds. The saved results use 10,000 stratified bootstrap draws and 100,000 paired sign flips with seed 42. No inference was repeated at closure.

## What changed in retrieval and ranking

* Across all queries, 256→512 raised novel union reach from 165 to 271 of 3,838 pairs. At 512 there were 228 exclusive positives (16 popularity, 101 content, 76 KNN, 35 ALS), 43 shared and 3,567 absent. Repeat reached 5,296 of 24,872. See source_attribution for both widths and per-source shared counts.
* At fixed width 512, RRF retained 271 positive scores versus H02’s 268. One novel pair entered at ten, two moved up and one stayed. Both reached three listeners. At fixed RRF, widening H03 lost one pair at ten with no entries and reduced NDCG. Versus Frozen two entered, one rose and one fell. Versus Item-KNN three entered, five exited and one fell. These are paired movement totals, with no identities published. See rank_changes for all 24 comparisons by protocol and K.
* Combined’s four novel hits at ten were native. Fill hits were zero across arms and cutoffs. Warm novel tail share fell from Frozen’s 30.43% to 19.57% and eligible catalog coverage from 0.0881% to 0.0806%. Credits/list rose from 6.30 to 7.29 but remained below KNN’s 7.41. Repeat tail fell from 27.90% to 13.62%, coverage from 0.0870% to 0.0839% and recall from 0.008879 to 0.008861. Preserve all 109 overlapping adverse flags in owner_tradeoff_review and cohort details in metrics.
* The repeated validation cohort, sparse hits and prior selection prevent independent confirmation. No adequate untouched holdout is established. Historical evaluation stays sealed.

## Integrity and regression

WSL Ubuntu Python 3.12.9, OPENBLAS_NUM_THREADS, OMP_NUM_THREADS and MKL_NUM_THREADS each 1. The configured full suite `.venv/bin/python -B -m pytest -q -p no:cacheprovider` exited 0 with **265 passed, 0 failed, 0 skipped in 54.27 s**. The default testpaths covers tests/ only. A second invocation with the same flags and explicit paths `experiments/discovery_d02/test_runner.py experiments/discovery_e01/test_evidence.py` passed all 30 synthetic checks in 42.83 s, exit 0. No live scoring.

The builder used the historical-test guard and environment and deployment checks in [verify_phase06](../../scripts/verify_phase06.py), [E01 public verification](../../experiments/discovery_e01/runner.py) and descriptor-based SHA-256 without retaining or decoding any of the 27 private input payloads. All 128 package versions, interpreter, seccomp, deployment manifest and 17 referenced dependencies matched. All 176 public pins matched, including the nested 159 and 168 inventories, earlier H01–H04 aggregates and execution pins. Counts overlap. The protected evidence file was hashed locally only, with owner, regular path, single link and 0700/0600 checks. No historical test or holdout files were opened.

| Matched record | SHA-256 |
|---|---|
| Phase 06 evaluation lock | `f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472` |
| Deployment | `3aaaa923aa38c94ff1004ce6706695daf68fbcd4a130c3be1231a6cea7b6ca57` |
| D01 | `c53e547197ab8ee03ba32121191d40103ebf86726f4477346e56f59793d67ab3` |
| Original D02 | `4bc01baa42ecf9cab20f9ae42a5b38e2ddb004b838f66759d7e0e20ab60eeee7` |
| Corrected E01 and approval | `e049a55bd10a59c0e63cd083e68af6d903f21203728d3caad77799b4b8c4cb09` |
| [Run record](novel_discovery_d02_run_record.json) | `e912582b6510d178eef34fd010c9250d16c275c83b87b3692aa2c527a2ef53c6` |
| Private evidence | `f0c0bbace68c6c04e1648bf0ef4e5ca2f82b19e95c2adb40833eb1f7a7ae1c26` |
| Aggregate | `ae2c85add05d05b5e1c782853d68eb0e8da51aa7705ec92c9002fc1383757d8d` |
| [Builder receipt](novel_discovery_d02_verification_receipt.json), digest recorded at closure | `734e4a9e7dfd4fa8525ed83291946739b23bfe6f885dc747d878e2bb600c7dfa` |

Approval, run and receipt agree on the execution anchor. The receipt links the run, private evidence and projection. Exit codes were zero, reconstruction flags true and quality false. The receipt digest is a new observation. No external signature is implied.

## REV-02 and review boundary

D02 prospectively verified cross-arm pairing and retention of protocol-specific order and fallback boundaries locally. The separate local verifier reconstructed statistics exactly. The [D02 static review](novel_discovery_d02_review.md) passed with warnings. The subsequent receipt is builder-only evidence. The H04 historical trace and helper scope gaps remain. Fresh 512 parity passed within D02. Historical H02 512 identity and an external Combined anchor remain unavailable. The supervisor reported 120.422 s, 1,154,662,400 peak tree bytes, 315,392 scratch bytes and no observed swap-out increase. Exact launch memory, free-space minima and a per-input audit transcript were not exported. Runtime checks and privacy were outside independent observation.

[Next research proposal](diversity_improvement_plan.md) · Planning only. No implementation or deployment authority.

## Independent review outcome

16 December 2026 · [OpenCode closure review](novel_discovery_closure_review.md) returned **PASS WITH WARNINGS** after quota became available. The owner accepted the verdict and closed P06A.5 on 16 December 2026. The P06A.6 proposal is accepted as planning documentation only. All further work requires separate owner authorization.

| Finding | Condition carried forward |
|---|---|
| W1 · P3 | Any future immutable registration must state that ranks 1–9 stay fixed. |
| W2 · P3 | State the minimum separately for each protocol. With 138 complete top-ten lists, each requires at least 28 qualifying swaps for a two-percentage-point increase. Recalculate if support changes. |
| W3 · P2 | Block reranking advancement until real qualifying opportunities are established and unaltered H03 repeat and Item-KNN novel each pass paired relevance safeguards against Frozen. Feasibility execution remains unauthorized. |

### Historical quota handoff · Superseded on 16 December 2026

The successful review in session `ses_d82cfa980ffeDyQHXWAfKkIyOK` superseded the earlier handoff below. The original incident and instructions are retained for history only.

Independent D03 review pending. On 16 December the configured OpenCode reviewer hy4-flash-free returned a free usage limit error, exit 1, session `ses_d83c0c30fffeO826KxXoBrpDfr`. No verdict or independent verification. AGENTS.md §2 requires a stop without provider substitution. Resume only the read-only review of this closure, the diversity plan, registration, accepted protocol, public D02 validation report, run record and receipt when quota permits. Record its verdict before D03 sign-off. No scoring replay.

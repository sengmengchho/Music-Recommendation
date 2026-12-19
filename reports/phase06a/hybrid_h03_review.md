# P06A4-H03 independent reviews and run evidence

## Independent preflight and disposition

The first scoped OpenCode read-only review returned **INSUFFICIENT EVIDENCE** because the parity, resource and estimator helpers were outside its assigned files and because the initial registry did not pin all execution code. No reviewer ran commands, tests, scorers or private/historical test operations.

- **H03-P2-1 implementation pins.** Added a [separate execution manifest](../../configs/hybrid_h03_execution_pins.json) before any validation access. It binds the H03 runner, RRF module, validation guard, gate-order helper, estimator and frozen model/configuration helpers. The runner verifies all listed hashes and requires the independently reviewed execution manifest digest at launch. The original H03 experiment configuration remains byte-identical.
- **H03-P2-2 parity.** The pinned replay helper asserts archived 256-head ranking and denominator parity before invoking the candidate. The unchanged shared head cache is sealed and both protocol inputs are independently fingerprinted in each replay. A reused synthetic case proves that a parity failure does not invoke the candidate.
- **H03-P2-3 resources.** The pinned Budget helper arms a 900-second OS alarm, sets the 1 GiB file-size ceiling, verifies both launch storage floors and checks worker high-water RSS, elapsed time and swap-out at runtime. The builder verified the actual Ubuntu VHD hosting volume through Windows. An RSS checkpoint stops before finalization on a measured breach. It is not a kernel allocation cap.
- **Statistical and fallback checks.** The estimator is SHA-pinned and uses the registered point-estimate and NI margins, 10,000 stratified bootstrap draws and the 100,000-draw paired permutation. H04 remains a placeholder. Shared RankingPolicy resolves no-personalized-source cases through independent popularity fill. Tests cover this behavior.

The targeted independent follow-up confirmed parity ordering, the runtime execution manifest binding, and resource enforcement with no confirmed P0/P1/P2. Its remaining insufficient-evidence label asked for an expanded-head completed artifact. The owner expressly authorized only **256 vs 256** and requested this review **before execution**. No expanded-head H03 artifact can satisfy the registered workload. A final scope check was requested before live scoring to resolve that mistaken acceptance row.

Execution manifest SHA-256 `b0f9c700f2c8ef787a6777d9a8dc1a5f1a5a45cf7a4e71df34620ecf935464a6`.

Builder hash-only preflight verified the configuration and supplementary code fingerprints, pinned H02 result and serving evidence, 128 dependency pins, deployment and 17 referenced files, and the validation file hashes without reading validation rows. The revised preflight took 2.245 s, retained 119,960 KiB peak RSS under the effective 2 GiB ceiling, saw no new swap-out, and verified 30,199,803,904 bytes free on the Windows VHD host and 1,018,459,123,712 bytes free in WSL. The combined synthetic and relevant WSL suite passed 33/33 in 9.71 s with no failures or skips.

**Independent preflight gate** — cleared.

The final read-only OpenCode scope check returned **PASS** for this pre-execution gate, with no P0/P1/P2 blockers. It confirmed the original experiment and execution-code pins, parity before candidate fusion, resource checks and verified no-score evidence. The earlier expectation of an expanded-head artifact was withdrawn as outside the authorized H03 scope. H03 uses 256 heads per source in both arms. Post-execution evidence will come only from the single registered validation replay.

## Builder single-run verification

The launch verified the original review SHA-256 `f0239ec38637199c8de35a0b8283105539546d1a56b3c14f17c9d64defe682ad` before this execution record was appended.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_hybrid_h03.py tests/test_hybrid_h02.py tests/test_hybrid_h01.py tests/test_hybrid_contract.py tests/test_hybrid_validation.py tests/test_model_contracts.py tests/test_feature_evaluation.py tests/test_model_metrics.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 timeout 900 .venv/bin/python -B -m scripts.hybrid_h03 --host-free-bytes 30181969920 --review-sha f0239ec38637199c8de35a0b8283105539546d1a56b3c14f17c9d64defe682ad
```

The 33-test suite ran in WSL Python 3.12.9 with no failures or skips. The hash-only preflight and live launch verified 128 dependency pins and the 17 referenced deployment files. The live run exited 0. It matched the archived 256-head control digest `18e921b2bc04fa634dbc258bf9bdc9fe4afeb86165a2884139fda3162dbb3e7e` before candidate scoring. All source heads and raw union digests matched across both arms. Warm paired support was 134 listeners and 24,595 positives for repeat, and 109 listeners and 3,561 positives for novel. Aggregate candidate digest `b41a6b9b33d0cb22aaa685589ef9c4cc7eb52326c6213605be9134e20cbd56e9`. Result aggregate SHA-256 `150a9164f51d398c059691c94a1911890b4f1e9dd10bf8338802d677de40c24a`.

Live validation took 52.722 s, had 748,512 KiB peak worker RSS under the 2 GiB effective limit, zero swap-out increase and one 94,479-byte owner-only result file. Windows host free space was 30,181,969,920 bytes and WSL free space 1,018,458,746,880 bytes at launch. Only query-local full score vectors and bounded reusable heads were held, and no row-level outputs were published. Batch runtime is unqualified for serving guardrails.

Warm repeat point estimate improved 20.32% with a positive lower confidence endpoint and provisional Holm p=0.033600. Both NI guardrails passed. The lower CI endpoint lies below the registered minimum effect, and novel CI includes zero. The H02 raw p-value and original provisional decision record were preserved. Long-tail exposure fell in both protocols. See the [comparison report](hybrid_h03_rank_fusion.md), [aggregate](hybrid_h03_results.json) and [separate serving authorization request](hybrid_h03_serving_benchmark_authorization_request.md).

## Independent post-execution review

Recovered the saved OpenCode review transcript. Verdict **PASS WITH WARNINGS**, with no confirmed P0/P1. The reviewer used the three aggregate reports only, executed no commands or tests, and independently checked the reported paired deltas, NI arithmetic, Holm adjustment, workload totals, exact 256-vs-256 scope and deployment gate. It did not independently verify file hashes or the source aggregate. The builder checked those against the saved public-safe and owner-only evidence.

| Findings | Builder disposition |
| --- | --- |
| H03-W1/W2/W3 | Confirmed the exact immutable registry rule. Linked it, distinguished the point-estimate hurdle and confidence endpoint, showed negative NI floors and identified H03's p-value as the warm repeat primary. H04 remains an unexecuted placeholder. |
| H03-W4/W6 | Clarified that the cold cohort has catalog-eligible positives but no personalized head positives and no measured fallback hits. Kept effectiveness unverified. Added K=20 long-tail and catalog changes. |
| H03-W5/W8/W9 | Added the proposed fixed serving workload recipe, decision use, descriptive cache-hit boundary, restart variability and startup sizing from H02. An executable benchmark remains separately gated. |
| H03-W7/W10 | Preserved the pre-execution review digest as the launch-time hash. Final synthetic and relevant pytest exited 0 with `33 passed in 9.71s`. The single validation command exited 0. |

The findings above changed reporting only. The frozen, H02 and original H03 artifacts and all experimental code were preserved. No scoring or serving run was repeated. Stop at owner review.

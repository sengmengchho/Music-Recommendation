# P06A4-H02 independent review and execution record

**Independent preflight gate** — cleared.

OpenCode (`opencode/deepseek-v4.1-flash-free`) returned **PASS WITH WARNINGS**, with no P0/P1 blockers in the targeted review. It read the hardened H01 guard, H02 runner, H02 scoring/inference module and immutable config. It executed no commands or tests. It confirmed that live 512-head fusion sits behind 256 parity and that both arms share masks and frozen scoring. It noted that the Python audit hook is not a general filesystem sandbox. Validation Parquets pass through an explicit, symlink-free allowlist.

| Preflight finding | Disposition before live comparison |
| --- | --- |
| H02-PF-1, bootstrap allocation | Changed bootstrap sampling to batches of 1,000 replicates with fixed bands, replicate count and seed. |
| H02-PF-2, positional pairing | Added an explicit query-object/index order assertion in each protocol and each arm before accumulating results. |
| H02-PF-3, prefix buffer accounting | Confirmed the executed expression counts only expanded buffers. The control prefixes share the underlying memory. Added an explanatory comment. |

The builder hash-only preflight verified H01's private/public aggregate match, the approved deployment and its 17 referenced files, 128 dependency pins, registered input hashes and owner-only storage. It read no validation rows and ran no rankings. The runner requires this review file's exact SHA-256 at launch. In the live run it independently verifies frozen control parity and matched support before candidate fusion.

## Builder verification and single validation run

The launch checked the review prefix SHA-256 `9ba4653e5dd8b277fa969265f67dd8b074a94308c2c076d9581d40b36011dc68` before this execution section was appended. On the final WSL Python 3.12.9 code, **28 tests passed in 9.87 s**, zero failures or skips. This is five H02 synthetic cases, 16 H01 guard/route cases and seven frozen benchmark, model and feature regression cases. The preliminary suite also passed 28/28 in 9.51 s before preflight follow-up. H01 validation and its four ablations were not repeated.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_hybrid_h02.py tests/test_hybrid_h01.py tests/test_hybrid_contract.py tests/test_hybrid_validation.py tests/test_model_contracts.py tests/test_feature_evaluation.py tests/test_model_metrics.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 timeout 900 .venv/bin/python -B -m scripts.hybrid_h02 --host-free-bytes 29576540160 --review-sha 9ba4653e5dd8b277fa969265f67dd8b074a94308c2c076d9581d40b36011dc68
```

The live run exited 0 and matched ordered Frozen Hybrid reference SHA-256 `18e921b2bc04fa634dbc258bf9bdc9fe4afeb86165a2884139fda3162dbb3e7e` before candidate fusion. Expanded heads passed exact frozen-prefix comparisons for each query, source and protocol. Pair support passed with 134 warm listeners / 24,595 positive pairs for repeat and 109 / 3,561 for novel. The 14 eligible cold listeners per protocol remained descriptive. The candidate digest is `a5910fee154e97ba22123433fd688026272018da99eed2758a0eb061a40bdbd4`. The 79,099-byte private result and its aggregate-only copy both have SHA-256 `1dba23811ea9cdf433d8d86df42173c94cc473dc342364442714362946b46e75`.

Launch available WSL memory was 7,267,860,480 bytes, WSL free storage was 1,018,461,966,336 bytes and the actual Ubuntu VHD host volume had 29,576,540,160 bytes free. One scoring process used pinned single-thread BLAS/OpenMP and Arrow pools. Observed batch time was 72.820 s, peak RSS was 731,524 KiB under the 2 GiB effective ceiling, and swap-out did not increase. Output is the sole registered run file, mode 0600 under an owner-only 0700 run path. No per-listener output was retained. Batch timing is not a serving benchmark.

The preliminary quality gate passed with provisional Holm status. Serving resource guardrails remain unverified. See the [comparison report](hybrid_h02_head_expansion.md) and the [separate benchmark authorization request](hybrid_h02_serving_benchmark_authorization_request.md).

## Independent post-execution review

OpenCode returned **PASS WITH WARNINGS** from read-only inspection of the result report, execution evidence and proposed benchmark. It performed no tests or commands. It confirmed the published cohort, ranked-hit, Holm and relative-gain arithmetic, as well as the distinction between validation batch cost and serving evidence. Its two conditional approval blockers concerned interpretation of the gain hurdle and missing benchmark sizing. The following are builder dispositions, with no repeat validation run.

- **Quality hurdle.** The registered threshold applies to the point estimate, separately from the positive confidence lower bound requirement. The result report quotes that rule and states explicitly the interval does not establish a gain above the 0.003021 minimum. This clarifies the preliminary pass under the registered rule, without claiming the post-execution reviewer approved the follow-up.
- **Serving request.** Added the five matched workloads, fresh-process observations, request totals, planning estimates, numeric ceilings, reproducibility pins, first-cold tail limitation and the stop/owner-decision rule under the cited 10% comparative guardrail.
- **Inference and reporting.** Clarified negative NI bounds, the stratified percentile bootstrap method, draws, seed, primary-only permutation and Holm placeholders, zero novel lower quantiles without clipping, and absence of retained bootstrap draw mass. Added the adverse same-credit changes, unchanged novel K=5 results, minimal novel K=20 gain, zero supported cold fallback hits and rounded versus full-precision coverage distinction.

No change was made to experimental code or aggregate results in response to the post-execution review. The owner alone decides on H02 acceptance and the benchmark authorization.

| Executed experiment file | SHA-256 |
| --- | --- |
| `configs/hybrid_h02.json` | `31a737d305d7fb96bb8e61638b87d9e06c23a8b09403e84c96ab0c2dfff1187f` |
| `scripts/hybrid_h02.py` | `18514d33fd0a6d1a6745a7642b00a70d5b64581e6471ef505aefd5708864f7ae` |
| `src/evaluation/hybrid_h02.py` | `754339ce27f09c80e8cf0272793e93f488f51c686e42302367424a8a14b25edc` |
| `tests/test_hybrid_h02.py` | `dc4bc0fb7fe70f41996df3d73afb49907c64340db534be53e341e4e2d2331d07` |

# P06A4-H01 completion and owner review

## Outcome

H01 reproduced the Frozen Hybrid validation ranking and completed only the four registered descriptive removals at 256. Its ranking SHA-256 is `18e921b2bc04fa634dbc258bf9bdc9fe4afeb86165a2884139fda3162dbb3e7e`. It matches the approved reference, including ordered recording indices, list lengths and native/fill boundaries. The recording index fingerprint is recorded in the aggregate evidence. Both protocol masks, all archived protocol aggregates and the matched denominators across all four frozen standalones verified. Both warm comparison cohorts met the 100 paired eligible listener and 100 distinct positive-pair floors. The 14 eligible genuine cold listeners per protocol remain descriptive.

- [Registered configuration and stop conditions](hybrid_quality_experiment_registry.md)
- [Retrieval diagnosis](hybrid_retrieval_diagnostics.md)
- [Descriptive source ablations](hybrid_source_ablation.md)
- [Aggregate JSON](hybrid_retrieval_diagnostics.json)

## Tests, integrity and resources

| Check | Passed | Failed | Skipped | Time | Exit |
| --- | ---: | ---: | ---: | ---: | ---: |
| Final H01 synthetic suite | 10 | 0 | 0 | 7.85 s | 0 |
| Existing targeted regression | 10 | 0 | 0 | 10.20 s | 0 |
| H01 validation run | Parity and four descriptive ablations | 0 | — | 69.286 s | 0 |

All commands used Ubuntu WSL CPython 3.12.9. The runner verified 128 installed dependency pins and the approved deployment manifest and 17 referenced files. It also checked the registered public fingerprints and the current recording index payload before ranking. The first launch stopped before validation reads or ranking because a guard incorrectly demanded mode 0700 for the shared project namespace. The actual registered artifact parent was already owner-only and nonredirected. The guard was corrected to validate that parent without changing any directory permissions, and the added synthetic test checks that boundary.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_hybrid_h01.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_hybrid_contract.py tests/test_hybrid_validation.py tests/test_model_contracts.py tests/test_model_als.py tests/test_feature_evaluation.py tests/test_model_metrics.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 timeout 900 .venv/bin/python -B -m scripts.hybrid_h01 --host-free-bytes 30278950912
```

Measured peak RSS was **693,384 KiB**, below the 2 GiB effective ceiling. The process used one registered worker and one numerical thread per checked pool. Launch memory available was 7,270,076,416 bytes. WSL had 1,018,463,117,312 bytes free and the verified Windows volume hosting the Ubuntu VHD had 30,278,950,912 bytes free. WSL swap-out pages did not increase. The sole private output was 640,993 bytes, directory mode 0700 and file mode 0600. Its aggregate SHA-256 was `daac4f9810dd65c8b42f2accce633dbdc523a1ae329c1af67f2ac7d8555ca29d`. The workspace JSON is its aggregate-only, byte-identical copy. No per-listener lists or scores were retained. Instrumented elapsed time is for the batch diagnostic, and serving latency and steady-state memory remain unverified.

| File used in the successful validation run | SHA-256 |
| --- | --- |
| `scripts/hybrid_h01.py` | `5c959fab3f2325806ecb280b84ef879a6670a2da94b243d66c7db14a548ebe95` |
| `src/evaluation/hybrid_h01.py` | `9dc67cca6b2061497330e65422e2b0eba9bb922566aacec41cb01c5745302e1f` |
| `tests/test_hybrid_h01.py` | `78db1326b707ef1adfb2977e806432fc204fcba1ba950c76ccf15886372e253c` |

## Recommendation for H02–H04

- **H02 is the strongest next diagnostic proposal.** Warm raw union recall was 22.83% repeat and 7.22% novel. At K=10, 21,268 repeat and 3,396 novel eligible positive pairs had at least one meaningful full score but sat outside every retained head. These counts identify truncation at 256. They cannot tell how many will enter at 512 or whether final ranking improves. If separately approved, keep the registered matched comparison and cost checks.
- **H03 remains secondary.** Warm positive-fusion eligibility lost 19 repeat and 2 novel pairs from the raw union. A much larger group retained positive fused scores but landed below K=10, including 3,226 repeat and 161 novel pairs. That supports the existence of an ordering gap but establishes no gain from RRF. Review H02 before authorizing a normalization contrast.
- **H04 remains exploratory.** Removing Item-KNN reduced novel warm union reach and slightly lowered NDCG@10. Removing ALS or Content improved novel NDCG@10 while reducing retrieval reach. These single-source removals change both candidate membership and fusion, and the novel baseline had only two native hits at 10. That evidence does not establish the effect of the registered small weight transfer. Keep the current weight policy and do not run H04 without separate review.

All reference and ablation lists returned 20 positions under both protocols. Catalog coverage and the historical ranking metrics are in the aggregate JSON. H01 measured retrieval and ranking attribution. Long-tail exposure, artist diversity and comparative serving benchmarks remain unverified for these ablations. The counts describe existing validation outcomes and the ablations are descriptive. H02, H03, H04, deployment changes and Phase 07 remain locked. The historical test set stayed sealed.

## Independent OpenCode review and builder follow-up

OpenCode (`opencode/deepseek-v4.1-flash-free`) returned **PASS WITH WARNINGS**, with no confirmed P0 or P1. It inspected the executed code, public-safe reports and governance evidence. It ran no commands or tests and used no historical test outcomes. The original runtime and successful test timings above are builder evidence.

| Finding | Priority | Disposition |
| --- | --- | --- |
| P06A4-H01-01 | P2 | Builder normalized Python path-like audit inputs and rejects redirected paths at the explicit validation Parquet read boundary. Added a path-like fixture. The audit hook remains a Python hook rather than a filesystem sandbox. Native Parquet test protection depends on the allowlisted entry point. |
| P06A4-H01-02 | P2 | Builder added synthetic failure cases for time, peak RSS, swap growth, disk preflight and parity-before-ablation, plus assertions for alarm and file-size registration. The successful run's owner-only permissions and private file size were verified separately. |
| P06A4-H01-03 | P3 | Added explicit warm pooled per-source recall to the retrieval report. |
| P06A4-H01-04 | P3 | The 300 checks in U-0097 refer to saved aggregate reconciliations across five replay arms, two protocols, ten strata and three cutoffs. The runner also checked attribution separately for 5,100 query/protocol/arm/cutoff combinations. |
| P06A4-H01-05 | P3 | Peak RSS is the WSL Python worker's high-water mark. The H01 runner spawns no worker children. Size checks cover its sole output. There was no staging directory or per-query file output. |
| P06A4-H01-06 | P3 | Clarified the finite-but-nonmeaningful label while preserving the original aggregate bytes and JSON field names. |
| P06A4-H01-07 | P3 | The reviewer observed live ledger and report updates. The builder verified final links and fingerprints and kept the successful run artifacts byte-identical. |

The post-review WSL combined run passed **26 tests** in **10.30 s**, with zero failures or skips. It includes 16 H01 synthetic tests and the 10 original targeted regression tests listed above. Add the existing regression paths to the H01 pytest command to reproduce that combined suite. This follow-up ran synthetic and relevant regression tests only. The permitted validation experiment was not repeated and the independent verdict applies to the original run evidence and inspected code.

| File after guard and test follow-up | SHA-256 |
| --- | --- |
| `scripts/hybrid_h01.py` | `0ebb790436a1b4740ff0cc6ef45b5268d5821b7b7cb44e8493a59f96acf506c5` |
| `src/evaluation/hybrid_h01.py` | `9dc67cca6b2061497330e65422e2b0eba9bb922566aacec41cb01c5745302e1f` |
| `tests/test_hybrid_h01.py` | `0d6363947505476d64e6dadf9a2ac8873fab4fda30093ad08d4a808557d53351` |

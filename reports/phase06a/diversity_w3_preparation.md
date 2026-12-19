# P06A.6 W3 · Codex builder verification

16 December 2026 · U-0116 · Preparation complete. **Independent review pending. W3 remains blocked.** No real input, route calculation or experiment was authorized.

[Manifest](../../configs/diversity_w3_execution.json) SHA-256 `c43beacab001fd663bcb3d5d7bb311fb6c2a29b72c8dba49455d65587dc3580d`

[Execution lock](diversity_w3_lock.md) SHA-256 `de7d5e700d46ca35be6afbeb7feab3afe24aadc099d2366e31ff9e3dabeabd1d`

[Provenance](diversity_w3_provenance.md) · [Resource and privacy checks](diversity_w3_privacy_resources.md) · [Blank report and receipt](diversity_w3_templates.md) · [Execution request](diversity_w3_execution_request.md)

## Reproduction using only public files and artificial fixtures

WSL Ubuntu, existing CPython 3.12.9. From the project root verify the external digest on a trusted copy before importing any helper. Use a fresh interpreter for each command.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 ARROW_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
.venv/bin/python -B -m experiments.diversity_w3.verify_public --sha256 c43beacab001fd663bcb3d5d7bb311fb6c2a29b72c8dba49455d65587dc3580d
.venv/bin/python -B -m unittest -v experiments.diversity_w3.test_checks
```

The [public verifier](../../experiments/diversity_w3/verify_public.py) exited 0 in 4.187 s. Windows Get-FileHash separately matched the external anchor and all 198 entries. Both were builder checks. The [synthetic suite](../../experiments/diversity_w3/test_checks.py) exited 0 with **14 passed, 0 failed, 0 skipped** in 0.611 s, wall time 2.051 s including startup. No real paired metrics were calculated. No ranker or v1 swap was called.

| Synthetic scope | Evidence |
|---|---|
| Pairing and provenance | Fabricated E01-shaped records. Correct original arm selection and exclusion of cold and unsupported rows. Rejected insufficient support, duplicate token, order or stratum drift, wrong digest, missing proof, mismatched arm pairing and changed support. |
| Masks and opportunities | Fabricated forbidden-index set at ranks 1, 11 and 20. Repeat and novel differ as designed. Native prefix lengths 0–20, first/second qualifying position, same outgoing credit accepted, prefix duplication blocked, incomplete list rejected and original order preserved. Checked 27/28 boundaries and changed N. |
| Relevance logic | Artificial scalar pairs only. Confirmed direction, caps, zero and relative floors, reproducible stratified PCG64 draws, known stratum-weighted result, pass, fail and degenerate inconclusive branches. No real route scores used. |
| Protection | Temporary 0700/0600 input, authenticated byte round trip, modified bytes, wrong anchor, permissions, hard links and symlinks. Isolated child denied native file open and socket creation. Resource predicate rejected synthetic breaches. |

## Codex findings and handoff

* W3-PREP-01 resolved. First draft `54cf7200d9de8a8c6ee67158382829eee94dad0b81b613e7009671009dab5702` passed public checks but had 12 synthetic passes and one failure (0.550 s, exit 1). Exact comparison of −0.0004999999999999999 with −0.0005 failed. Only the fixture assertion uses a 1e−16 tolerance. Added a protected-buffer round trip and re-pinned the preparation manifest. No acceptance comparison, v1 file or historical evidence changed.
* W3-PREP-02 open. The source contract permits checking scores and protocol digests in principle. Actual private integrity, support, relevance and positional feasibility remain unverified. An authorized live supervisor, independent review and reviewed input binding are still required. No automatic fallback to reconstruction.
* W3-PREP-03 open. The proposed split-half stability check and collapsed-interval rule are conservative builder choices for review. They do not supply a power analysis. Confirm treatment of sparse discordant listeners and inconclusive results before seeing outcomes. The half-disagreement branch has no dedicated fixture. The registered numerical non-inferiority margins remain unchanged.
* The supplemental same-artist fixture covers the accepted interpretation. It leaves the historical v1 P3 record intact. Whole credits cannot verify primary-artist identity.

**Independent review required.** No OpenCode, additional provider or other reviewer was invoked. Codex self-checks are builder evidence only. A future authorized reviewer should check the public anchors and allowlists, D02 schema compatibility and retention gaps, statistical design and support gates, failure handling, protected I/O, output suppression and resource supervision. Review any executable supplement before a digest-specific owner decision. No test of the real workload, no historical test or holdout access and no promotion. Frozen remains 256-head min-max.

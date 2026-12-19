# R01 · Synthetic verification receipt

**Builder verdict — PASS within the design-only scope.** Codex, WSL Ubuntu, CPython 3.12.9, 19 December 2026. Owner confirmed the S01 rolling-design section plus current instructions. No other provider or independent reviewer was used.

[Machine-readable receipt, test log and hashes](r01_manifest.json) · SHA-256 `383e43c5f3773dab2109aba2c4048ed767c1ba232a4531be1985391015bc26a4`  
[Toy rules](../../experiments/rolling_r01/contract.py) · [Tests](../../experiments/rolling_r01/test_contract.py)

From the project root in WSL, using only the standard library and the existing native restriction helper:

```bash
.venv/bin/python -I -B -S experiments/rolling_r01/test_contract.py
```

The initial suite passed 21 checks. The final expanded suite passed **27 tests, zero failures, zero errors and zero skips**, exit 0 in 0.009 seconds of unittest time. These counts overlap. The timer excludes interpreter launch. The test runner loads the synthetic modules first, then applies synchronized seccomp restrictions before running tests. A denied /dev/null open checks enforcement. This verifies the synthetic process only.

| Check | Evidence |
|---|---|
| Calendar and grouping | Correct boundaries, tied seconds, expansion, overlap, historical upper bound |
| Chronology | Future donors, missing/late arrival, prefix-only links and conflicting links, direct MBID priority, metadata order, stale snapshot rejection |
| Feature arithmetic | Fixed toy counts for IDF and ALS confidence. No vectors, models or actual feature artifacts built |
| Eligibility and fairness | Single-play donors, frozen histories, binary positives, novel exclusion, cold listeners, unsupported queries, all-arm equality, fallback ordering and −1 rejection |
| Statistics | Hand-calculated K=5/10/20 metrics, repeated listener weighting, duplicate prevention, minimum support, Holm arithmetic, gain and non-inferiority boundary cases |
| Controls | Validation-only shadow decision, tie order, rejection of suffix and cross-origin inputs, simulated resource breaches and native open denial |

### Final test log

```text
test_arrival (__main__.Protocol.test_arrival) ... ok
test_calendar (__main__.Protocol.test_calendar) ... ok
test_cluster_weight (__main__.Protocol.test_cluster_weight) ... ok
test_cold_user_and_unsupported (__main__.Protocol.test_cold_user_and_unsupported) ... ok
test_common_denominators (__main__.Protocol.test_common_denominators) ... ok
test_confidence_no_double_scaling (__main__.Protocol.test_confidence_no_double_scaling) ... ok
test_df_gates (__main__.Protocol.test_df_gates) ... ok
test_donors_not_screened_on_lifetime (__main__.Protocol.test_donors_not_screened_on_lifetime) ... ok
test_duplicate_cluster_window (__main__.Protocol.test_duplicate_cluster_window) ... ok
test_equal_times_never_split (__main__.Protocol.test_equal_times_never_split) ... ok
test_expansion_and_overlap (__main__.Protocol.test_expansion_and_overlap) ... ok
test_fallback_and_unknown_index (__main__.Protocol.test_fallback_and_unknown_index) ... ok
test_field_time_and_tie (__main__.Protocol.test_field_time_and_tie) ... ok
test_future_donor_never_changes_catalog (__main__.Protocol.test_future_donor_never_changes_catalog) ... ok
test_historical_boundary (__main__.Protocol.test_historical_boundary) ... ok
test_metric_arithmetic (__main__.Protocol.test_metric_arithmetic) ... ok
test_minimum_not_pooled (__main__.Protocol.test_minimum_not_pooled) ... ok
test_multiplicity (__main__.Protocol.test_multiplicity) ... ok
test_ni_margins (__main__.Protocol.test_ni_margins) ... ok
test_open_blocked (__main__.Protocol.test_open_blocked) ... ok
test_prefix_frozen_novel_binary (__main__.Protocol.test_prefix_frozen_novel_binary) ... ok
test_quality_screen (__main__.Protocol.test_quality_screen) ... ok
test_repeat_allowed (__main__.Protocol.test_repeat_allowed) ... ok
test_synthetic_stop_counters (__main__.Protocol.test_synthetic_stop_counters) ... ok
test_time_local_alias_and_direct_priority (__main__.Protocol.test_time_local_alias_and_direct_priority) ... ok
test_validation_only_and_ties (__main__.Protocol.test_validation_only_and_ties) ... ok
test_wrong_snapshot_or_future_provenance (__main__.Protocol.test_wrong_snapshot_or_future_provenance) ... ok

----------------------------------------------------------------------
Ran 27 tests in 0.009s

OK
```

## Aggregate and integrity checks

A separate public-only Python check passed (exit 0). It read the S01 aggregate and matched each date, event partition, 6,609,995-event sum, both overlaps, three local matrix and alias rows, six warm/cold counts, twelve eligible listener and pair cells, zero late combinations, pooled/restricted support equality and nine payload estimates. It verified W1's single-file accounting and proposed SHA-256 against S01. No underlying events were checked again.

The before/after inventory of 227 existing files matched. Scope was .py, .md, .json, .yaml and .png under configs, reports, src and experiments excluding the new R01 directories and bytecode, plus requirements.lock. Digest over sorted JSON of project-relative paths and SHA-256 values was `d2698aed5fd415e1e106647936e3354af745ae46b1813db67d2de5219efcc6c6`. The Phase 06 lock, W3 supplement and S01 registry/results remained identical. This receipt pins the design documents and toy code, excluding itself, this verification summary and mutable project ledgers. It is not a live execution lock.

## What remains unverified

Private files and model artifacts were neither opened nor rehashed. No model execution, feature build, recommendation scoring, power estimation, serving measurement, private access control trial or OS-level resource enforcement trial was conducted. Full-cluster resampling and inference are specified only. Actual item support after a stricter availability rule, live RAM/time, deterministic ranking parity and independent generalization remain unverified. The one-window [R02 request](r02_one_window_authorization.md) is pending.

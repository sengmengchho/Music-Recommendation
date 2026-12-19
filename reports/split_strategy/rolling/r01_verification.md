# R01 · Verification of the separate protocol and registry

2026-12-19 · Codex builder check only · Owner review pending

| Evidence | SHA-256 |
|---|---|
| [Protocol](r01_protocol.md) | `aece015ad7ce0beb68daa6dda5e12eb7a93afaec142d35daa92a9d483d09dbe2` |
| [Registry](r01_registry.md) | `346201206b88088199a529901b806580adf21ff28d2adda680cc2377bee91732` |
| [Original R01 manifest](../../rolling_strategy/r01_manifest.json) | `383e43c5f3773dab2109aba2c4048ed767c1ba232a4531be1985391015bc26a4` |

The new documents retain the S01 scope, dates and support tables. Public-only checks matched all 14 registry fingerprints, three origin calendars, both overlap boundaries, six segments, twelve protocol support cells, feature dimensions and nine resource estimates. All origins reconcile to 6,609,995 development events each. The smallest novel support remains 102 listeners. No model results were computed.

The existing 227-file reference inventory still matches SHA-256 `d2698aed5fd415e1e106647936e3354af745ae46b1813db67d2de5219efcc6c6`. The inventory excludes both R01 report locations, the R01 synthetic module and mutable ledgers. The original R01 manifest and its referenced files were checked separately. No private files were opened or rehashed.

## Synthetic recheck

WSL Ubuntu CPython 3.12.9. Run from the project root with `.venv/bin/python -I -B -S experiments/rolling_r01/test_contract.py`. Exit 0. The same 27 synthetic tests passed, with zero failures, errors or skips. This is a rerun of the [original builder suite](../../rolling_strategy/synthetic_verification.md). The two runs must not be summed. The timer below excludes interpreter startup.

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
Ran 27 tests in 0.004s

OK
```

The checks demonstrate synthetic logic only. Production isolation, real resource enforcement, statistical power, historical availability and generalization remain unverified. No independent review or R02 work took place.

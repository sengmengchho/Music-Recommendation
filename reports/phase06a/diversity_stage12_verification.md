# P06A.6 · Registration and synthetic verification

16 December 2026 · Codex builder evidence · Owner grant U-0114 · Stages 1–2 only

## Stage 1

Registered before testing at 2026-12-16T06:00:55.609718Z. The fixed V-R and V-N contrasts share one bounded rule. W1 and W2 are resolved in the [registration](diversity_experiment_registry.md). W3 remains open. No command here performs real route selection or relevance verification.

| File | SHA-256 |
|---|---|
| [Manifest v1](../../configs/diversity_v1.json) | `8201d87c1bc17ce66da99960c280cf2e6ce88c209a1f464e4ca385505b4f5538` |
| Registration | `3a98559f3281244bccbe8ff72208beff11b392c569bcf7ad7af13e7ee37c2ad9` |
| [Synthetic rule](../../experiments/diversity_v1/rule.py) | `90bbaf5fb4270d18738e1ecbc0cf5fad801bd0497778ed60cb390728c30cbaf2` |
| [Synthetic tests](../../experiments/diversity_v1/test_rule.py) | `752caf6faa043946c544e98a9c4bfad01421a7e960b7aea66d54d2d3b31f91a7` |

The SHA-256 registration is tamper-evident. Preserve the external digest separately. The four new files total 17,735 bytes. The builder matched all 16 direct pins, including the unchanged plan, prior closure, receipt and the D02 public projection. The previously anchored E01 manifest and 176 nested project pins matched, including the H03 and standalone definitions and Phase 06 evaluation lock. The registered Python binary and 128 locked versions matched. The 27 private fingerprint declarations agree with D01. These sets overlap. No private bytes were accessed. The three archived ranking hashes in the manifest cover each reference across both protocols. Real input hashes, live order, relevance pairing and actual route outputs require separate verification.

## Stage 2

WSL Ubuntu x86_64, kernel 6.6.114.1-microsoft-standard-WSL2, CPython 3.12.9. The tests use only deterministic artificial slots and standard library arithmetic. No random draws or model imports. Reproduce from the project root after checking the external SHA-256 and all file pins.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -B -m unittest -v experiments.diversity_v1.test_rule
```

Exit 0. **10 passed, zero failed, zero skipped** in 0.034 s. Child wall time 0.248 s, child high-water RSS 21,796 KiB measured via RUSAGE_CHILDREN. These numbers describe only the synthetic test process.

| Builder check | Result |
|---|---|
| Native boundaries and exposure | All 21 prefix lengths × eight tail combinations at 10–12 matched expected order. Ranks 1–9, top-20 membership and exact fallback suffix held. Exposure changed by zero or +0.1 at ten and zero at five and twenty. Repeated calls agreed. |
| Eligibility and ties | Rejected invalid indices, ineligible items, duplicates, incomplete lists and invalid boundaries. Earlier qualifying rank won despite a larger index. Tied raw plays used ascending index. No promotion from 13. |
| Credits | A known prefix duplicate including rank nine blocks that incoming credit. Blank incoming or outgoing values disqualify the exchange at that position. Unknown prefix values are ignored in known-credit comparisons. Whole-credit matching cannot establish true primary-artist diversity. |
| Opportunity arithmetic | Checked the smallest passing count for every N from 1 through 500. At 138 complete lists, 27 gives 1.9565 points and 28 gives 2.0290 points. The 27/29 and 29/27 cases each fail one route. Recomputed thresholds independently at N=135 and N=141. |

## Limits

The synthetic harness lives alongside prior isolated experiments to preserve frozen source inventories. No inference, implementation of route loaders, historical test access, private data, live scoring or serving measurement. Only the pre-ranked slot transformation and threshold arithmetic were tested. A nonnegative exposure gain measures opportunity frequency. W3 blocks advancement pending separately approved real opportunity counts and paired original-route relevance checks against Frozen. No future execution is authorized. Repeated cohort selection bias and lack of independent holdout remain. No change to the Frozen Hybrid.

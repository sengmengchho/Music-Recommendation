# P06A.3 Stage B donor-fold feasibility

## Result

The registered design is feasible for isolation and counts. The current cohorts are too small for the default effectiveness decision. No donor fold was fitted and no ranking outcome was measured. [Registry](cold_start_experiment_registry.md) · [Aggregate run evidence and input SHA-256](cold_start_feasibility_evidence.json)

| Population | Distinct listeners | Repeat eligible listeners / positive pairs | Novel eligible listeners / positive pairs |
| --- | ---: | ---: | ---: |
| Genuine cold, no documented onboarding seed | 32 | 14 / 277 | 14 / 277 |
| Genuine warm, frozen catalog and full pre-cutoff history | 138 | 134 / 24,595 | 109 / 3,561 |
| Warm proxy, first 1 distinct recording, usable in its fold | 51 | 50 / 4,304 | 50 / 4,302 |
| Warm proxy, first 3 distinct recordings, all usable | 16 | 16 / 1,630 | 16 / 1,625 |
| Warm proxy, first 5 distinct recordings, all usable | 7 | 7 / 668 | 7 / 666 |

The 60,025 validation listens belong to 170 listeners. No verified onboarding seed or consented pre-query prompt is documented in the approved inputs. The validation schema has no explicit seed field. Listening events in validation are outcomes and cannot supply seeds. The 18 unsupported genuine cold listeners remain in availability and exclusion denominators. All three proxy rows use direct-key validation support after fold restriction. They overlap and must not be summed. Neither the genuine cold nor proxy population reaches the accepted floor of 100 distinct paired eligible listeners and 100 unique listener–recording pairs per protocol and decision cohort. Cold recording eligibility remains outside the matched catalog. [Accepted rules](evaluation_plan.md)

## Deterministic fold and catalog design

Use the 138 listeners present in both frozen training and validation. Order them by SHA-256 of the seed 42 and private listener key, breaking ties by key, then assign round-robin to five folds. Exclude every training row belonging to the fold's proxy listeners. Keep the other 50 training-only listeners in each donor catalog and fit. The query time is the frozen validation start, 2026-11-03T00:00:00Z. Pre-query context consists of the first distinct direct recording keys from that listener's training rows. For ties use ascending training catalog index, equivalent to ordered keys. Keep timestamps strictly before the boundary and do not backfill unavailable seeds with later events. Eligible positives are distinct later validation keys in the fold catalog. The scan uses the approved event-time chronology. The extract does not independently establish historical arrival times or that an imported listen was available to a live system at the simulated query time. Novel removes the supplied prefix. Comparing direct identities with historical alias-resolved indices changed the index for 1,835 validation rows. The separate historical-alias sensitivity in the JSON illustrates denominator sensitivity. Its mappings are ineligible for proxy scoring and the counts do not establish donor-alias support.

| Fold | Proxy listeners excluded | Donor listeners | Direct donor recording keys | Frozen catalog retained |
| --- | ---: | ---: | ---: | ---: |
| 0 | 28 | 160 | 1,075,237 | 78.53% |
| 1 | 28 | 160 | 1,148,692 | 83.90% |
| 2 | 28 | 160 | 1,251,340 | 91.40% |
| 3 | 27 | 161 | 1,069,884 | 78.14% |
| 4 | 27 | 161 | 1,214,985 | 88.74% |

The counts use a byte-sized per-recording membership mask, bounded batches and no row-level output. They establish exact direct recording eligibility and prefix support for the registered folds, independent of donor alias fitting. They do not establish Item-KNN neighbor support, credit uniqueness, match quality or sufficient statistical power after fitting. Independent cohort counts by fold are in the aggregate JSON.

## Isolation contract for a separately authorized fit

| Leakage path | Control and required acceptance check |
| --- | --- |
| Proxy or validation rows in any fitting stage | Filter at the source using allowlisted Phase 03 training rows strictly before validation start. Assert donor/proxy listener intersection is empty and reconcile filtered rows with source ordinals before every training transform. Do not read the Phase 06 test partitions. |
| Identity, title/artist and alias leakage | Start from direct keys and retained raw identifier fields, which were verified as available. Training keys remain direct. Derive aliases only from donor training raw pairs and apply them to outcomes under the approved identity policy, keeping ambiguity and unknowns. Build the item index, latest as-of catalog fields, credit groups and encoders from the donor subset; reuse only fixed normalization/hash algorithms and pinned configurations. Check provenance by row ordinal and timestamp. |
| Collaborative state or popularity leakage | Recompute counts, weighting, graph, any needed factors, global popularity and fill from donors only. The proxy never uses a fitted user index, profile or factor. ALS stays unavailable on both sides of a proxy request. Popularity, content, KNN and Hybrid reuse their approved scoring rules. |
| Query history, relevance and cache leakage | Expose the registered chronological prefix only. Reject any input at or after query time. A seed comes from an authorized pre-query observation. Compare on identical masks and unique positives. If caching is added, key it by fold fingerprint, route, protocol, seed/prefix, candidate mask and cutoff. Keep cache, row lineage and exclusion details in owner-only WSL storage. |
| Artifact or metric drift | Pin fold recipe, train/validation digests, feature/config/dependency fingerprints and query protocol. Prove two builds with changed proxy/validation rows produce identical fit fingerprints while keeping donor rows fixed. Check both fallbacks and unsupported-query denominators, and report lost candidate/positive support separately. |

Stage B verified the requisite raw and direct identity fields exist, donors and proxies can be partitioned on stable approved listener IDs, and that pre-query support and donor catalog eligibility can be computed without incorporating proxy events into donor membership. Isolation of newly fitted artifacts still requires the checks above. The original Frozen Hybrid remains the genuine-cold reference and the historical anchor. For warm-proxy comparisons, the fold-local control is the same Hybrid rule supplied no fitted proxy profile and no seed, which invokes donor-only popularity fill. Compare seeded/few-listen routes on the same donor artifacts and with the same supplied prefix mask applied to both arms. In novel mode the control excludes the prefix even though it receives no personalized scoring input. This isolates the effect of using available seed context.

## Resource estimates and proposed ceilings

The counts-only run took 14.04 s and peaked at 491,332 KiB process RSS. Input Parquet files total 334,841,018 bytes. As sizing anchors, the prior full training feature bundle was 318,002,079 bytes and its largest measured build was 1,252,372 KiB RSS. The full content stage took 71.71 s and the catalog stage 30.94 s. The frozen standalone fit-and-selection times and files provide planning bounds on the same CPU, not measurements of donor folds. Source and prior build artifacts will not be copied or regenerated for Stage B. [Phase 04](../phase04_completion_report.md) · [Phase 05](../phase05_completion_report.md)

| Resource | Planning estimate | Proposed Stage C ceiling |
| --- | --- | --- |
| CPU | One serial fold, one BLAS/OpenMP thread | One active worker and one BLAS/OpenMP thread |
| RAM | Roughly 1–2 GiB peak per fold, including in-memory projection and sparse build, unmeasured | Stop at the lower of 3 GiB process-tree RSS or half launch-time WSL MemAvailable, or any new swap use |
| Durable private artifacts | Roughly 0.3–0.5 GiB per fold for projected data/features/model manifests if retained together, unmeasured | Keep at most 0.75 GiB per active fold, 1 GiB retained across completed folds. Allow manifest and verification logs only after cleanup unless separately approved |
| Scratch | Roughly 1–2 GiB for one staging/reload cycle, with no simultaneous folds | 3 GiB total private experiment storage including outputs and scratch, with at least 8 GiB free on both WSL backing storage and hosting Windows volume at launch |
| Runtime | Roughly 4–10 minutes per fold with recomputation, fingerprinting and diagnostics, unmeasured | Pilot 15 minutes for one fold. At most 60 minutes total for five folds following owner approval and verified pilot limits |

WSL reported about 6.52 GiB MemAvailable and 948.5 GiB filesystem free during the scan; Windows C: showed about 26.67 GiB free. Recheck both layers at launch, including the actual WSL backing volume. Stop on allocation, time, permissions or isolation failures. Use serial owner-only temporary directories, bounded sparse graph row blocks, no dense item-by-item similarity, and delete temporary row-level artifacts after reconciliation unless retained under a separately approved owner-private plan. This is a proposed resource budget, not a measured serving limit.

# P06A.5 discovery registry · D01

15 December 2026 · Owner accepted the [design](novel_discovery_improvement_plan.md) and authorized synthetic work and fingerprint verification only. Registration precedes validation access. The [H02–H04 family](hybrid_quality_closure.md) is closed. The deployed reference is adaptive_10000_minmax at 256.

## Locked dependencies

[Configuration](../../configs/novel_discovery_d01.json) SHA-256 `0703479afcebcc41e830eff2cc3929412a062783eb02bde81d6cd61843e5a3dd`. [Execution manifest](../../configs/novel_discovery_d01_execution.json) SHA-256 `c53e547197ab8ee03ba32121191d40103ebf86726f4477346e56f59793d67ab3`. The launch passes this external digest. The manifest binds the interpreter, project source, scripts, tests, dependency lock, configuration, references and accepted design. Configuration binds 27 private files, including training, validation, features, catalog, mappings, deployed model files and dependencies. D01 has no live comparison entry point. Before D02 independently review an extended manifest including all new code, common utilities, registration and launch checks.

## Single candidate and endpoints

Use 512 candidates per source, popularity/content/Item-KNN/ALS weights (0.10, 0.40, 0.10, 0.40) through 10,000 distinct training items and (0.10, 0.20, 0.40, 0.30) above. Remove history before novel head truncation and relevance calculation. Keep full repeat eligibility. Use descending source score, ascending index ties, renormalize over available sources and sum w′ × 61/(60 + one-based rank) for present items. Absent items add zero. Use independent popularity fill after native scores, for empty histories and absent personalized sources. Require 256 prefixes, identical 512 heads and unions between H02 and candidate, protocol masks and paired relevance. H04 modifications excluded.

New family D-F and D-K compares warm novel NDCG@10 against Frozen and standalone Item-KNN respectively. Both must pass. H02 and H03 are descriptive mechanism references. No tuning or substitute contrasts. Use full-precision paired means throughout. For each reference require all of the following.

* At least 100 distinct paired eligible warm listeners and 100 unique positive pairs per protocol. Equal listener weight. Smaller cohorts, including cold and history bands below the floor, remain descriptive.
* Novel Δ ≥ max(0.0005, 0.05 × reference), strictly positive lower endpoint of the two-sided 95% paired percentile interval, and strictly higher novel Hit Rate@10 and Recall@10. Report absolute changes and listener counts before relative percentages.
* Bootstrap 10,000 listener clusters within fixed training-history bands, seed 42. Use 100,000 paired sign flips preserving listener strata, seed 42, one-sided add-one p. Holm at 0.05 across exactly two tests, using ordered multipliers 2 and 1 with cumulative maximum capped at one. An unexecuted contrast is unrejected at p=1.
* Repeat and novel NDCG@10 one-sided 95% lower bounds ≥ −min(5% of corresponding reference, 0.002 repeat or 0.001 novel). Zero reference permits no loss. Report Precision, Recall, NDCG, MAP and Hit Rate at 5/10/20, eligible and unsupported denominators, warm/cold items and listeners, history bands, source reach and exclusive positives, native/fill hits, fallback use and UTC sensitivity where feasible. Use [accepted definitions](evaluation_plan.md).
* Compare full and eligible catalog coverage, user coverage, bottom-80% exposure, known artist support, distinct credits and same-credit share at each K. Flag adverse reach, exposure, credit diversity or fallback changes for owner trade-off review. Whole credits are a proxy. Serving requires separate approval and all 12 matched checks within +10% against Frozen.

## Execution and rollback

WSL Python 3.12.9, one worker, BLAS/OpenMP/Arrow one thread. Peak RSS ≤ min(2 GiB, half available launch memory), private scratch ≤1 GiB, both hosting volumes ≥8 GiB free and zero new swap-out. Only a separately authorized D02 comparison has the 900 s limit. Stop on integrity, support, pairing, reference or resource failure. Preserve aggregate failure evidence, discard partial comparisons, and continue using Frozen. No automatic retries or promotion. Repeated split use, candidate selection after prior results, sparse hits and absence of an untouched holdout preclude independent confirmation. [Pairing audit](novel_discovery_reference_pairing_audit.md) · [Preflight](novel_discovery_d01_preflight.md)

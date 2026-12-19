# Music Recommendation System 🎵

A personalized music recommendation system built with Python and machine learning using prepared ListenBrainz listening-event data from 2022–2026. The project compares popularity-based, content-based, collaborative filtering and hybrid approaches to recommend relevant songs from user listening history and track metadata.

**Project name:** `Music_Recommendation`  
**Project status** — Phases 01–06 are approved. P06A.1 is accepted, P06A.2 closed inconclusive, and P06A.3 Stages A/B are accepted with effectiveness deferred. P06A.4 and P06A.5 are closed. The owner accepted P06A.6 Stages 1–2 and the W3 synthetic package as builder evidence. Independent W3 review remains pending. W3 execution is blocked and Phase 07 remains locked. See the [tracking ledger](Tracking.md).
**Dataset:** Five authorized extracted Parquet files in `data/raw/` (prepared ListenBrainz data; extracted from the supplied `data.zip`; the archive is not required).

[Notebook 03](notebooks/03_feature_engineering.ipynb) follows the approved global split through sparse feature construction using artificial examples and published project aggregates. Its training cutoff remains 3 November 2026 at 00:00 UTC.

**Rolling research deferred by the owner (U-0127).** S01 and R01 remain accepted. The [R02-A synthetic evidence](reports/split_strategy/rolling/r02a/verification.md) is preserved. R02-A.2.3 remains incomplete at 46 of 55 checks, with nine checks and four output fingerprint comparisons unverified. The owner accepted the [R02-A.2.4 investigation](reports/split_strategy/rolling/r02a_2_4/monitoring_investigation.md). Six artificial diagnostics passed and all 6,382 intervals met the 100 ms limit. The historical cause remains inconclusive (D). R023-01 stays open and deferred. All technical findings, independent reviews still due and approval gates remain in force. R02-B, R02-C, W2 and W3-roll are unauthorized. No real rolling training or recommendation-quality result exists.

## Table of contents

- [1. Project objectives](#1-project-objectives)
- [2. Dataset](#2-dataset)
- [3. System architecture](#3-system-architecture)
- [4. Project structure](#4-project-structure)
- [5. End-to-end workflow](#5-end-to-end-workflow)
- [6. Recommendation models](#6-recommendation-models)
- [7. Evaluation strategy](#7-evaluation-strategy)
- [8. Development roadmap](#8-development-roadmap)
- [9. Application features](#9-application-features)
- [10. Technology stack](#10-technology-stack)
- [11. Getting started](#11-getting-started)
- [12. Engineering and quality rules](#12-engineering-and-quality-rules)
- [13. Expected deliverables](#13-expected-deliverables)
- [14. References](#14-references)

## 1. Project objectives

The system aims to answer three questions:

1. What songs should we recommend to a listener based on their past listening behavior?
2. What other songs are similar to a given song?
3. Which recommendation approach performs best on unseen future listening events?

The project will:

- Explore and validate a multi-year listening-event dataset.
- Build a consistent catalog of recordings and user–item interactions.
- Train and compare five recommendation approaches with reproducible experiments.
- Handle cold-start users and recordings using fallback strategies.
- Provide an interactive application for personalized and similar-song recommendations.
- Document data quality, model performance, limitations and reproducibility.

**Scope:** This is an implicit-feedback recommendation project. A listen is evidence of engagement, not necessarily a positive rating. Audio playback, streaming integrations, raw audio analysis and large-scale external metadata enrichment are not required for the initial version. Audio features such as tempo, energy and danceability are not present in the inspected schema.

## 2. Dataset

### 2.1 Dataset inventory

The owner has confirmed that the five Parquet files already extracted into `data/raw/` are the authorized source dataset. The original `data.zip` is not required and must not be recreated or downloaded. Row counts and column schemas below were read directly from the Parquet footers, not estimated from file sizes. P01.5 records the five files, sizes, SHA-256, row counts and 30-field schemas in `reports/dataset_manifest.json`.

| File | Rows |
|---|---:|
| `listenbrainz_2022_prepared.parquet` | 1,060,932 |
| `listenbrainz_2023_prepared.parquet` | 1,260,390 |
| `listenbrainz_2024_prepared.parquet` | 1,461,927 |
| `listenbrainz_2025_prepared.parquet` | 1,500,880 |
| `listenbrainz_2026_prepared.parquet` | 2,810,946 |
| **Total** | **8,095,075** |

The five extracted files total 276,198,349 bytes (about 263 MiB). The [exploration notebook](notebooks/01_dataset_exploration.ipynb) describes 8,095,075 submitted listens from January 1, 2022 through November 30, 2026 UTC. Sampling, completeness, source provenance and licensing remain unresolved.

[Notebook 02](notebooks/02_data_preprocessing.ipynb) demonstrates preprocessing with synthetic events and approved aggregate evidence. Each file has 30 fields. Projection removes `user_name`, then `source_file` and `source_row` bring the staged schema to 31 fields. Adding `direct_recording_key` and `recording_key` produces 33 fields in each event partition. The [approved run](reports/phase03_completion_report.md) retained all 8,095,075 rows with zero exclusions. Repeated plays and metadata-only duplicate candidates remain. Row-level outputs are private.

### 2.2 Data dictionary

| Field(s) | Interpretation |
|---|---|
| `user_id`, `user_name` | Only the numeric ID enters preprocessing. Usernames stay in the private source. |
| `timestamp`, `timestamp_utc` | Event time and chronological split |
| `recording_msid`, `recording_mbid` | Recording identifiers; resolve identity carefully |
| `title`, `artist`, `album` | Display metadata and content similarity |
| `artist_names`, `artist_mbids` | Artist lists and identity information |
| `duration_ms`, `played_ms` | Track duration and listening duration; optional engagement features |
| `spotify_reference` | Optional external track reference |
| `genre`, `tags` | Sparse metadata. The audit found 623 events with genre and 4,670 with tags. |
| `submission_client`, `music_service` | Listening source metadata; primarily for data quality analysis |
| `album_source`, `duration_source`, `submission_client_source`, `played_source`, `music_service_source` | Metadata provenance |
| `album_conflict`, `album_conflict_title_mismatch`, `music_service_conflict` | Existing conflict indicators |
| `timestamp_issue`, `user_id_issue`, `recording_id_issue`, `possible_duplicate_event` | Source flags retained for audit. Flags alone do not exclude events. |

**Verified schema differences** — Phase 02 confirmed null-only `tags` in 2022–2025 and list-valued tags in 2026. Phase 03 preserves missing and empty lists separately. It widens earlier `recording_mbid` and `spotify_reference` strings to match the 2026 `large_string` fields.

### 2.3 Dataset audit checklist

- [x] Identify authorized source files, row counts and physical schemas.
- [x] Verify file sizes, SHA-256, footer schemas and readability (P01.5).
- [x] Verified tag values and harmonized Arrow types.
- [x] Measured UTC coverage, listener counts and provisional recording identities.
- [x] Checked nulls, invalid identifiers, duplicates and metadata conflicts.
- [x] Measured genre and tag availability and playback quality.
- [x] Profiled activity, popularity and sparsity.
- [ ] Verify source provenance, redistribution permissions and dataset sampling.
- [x] Completed the [audit](reports/dataset_audit.md) and obtained preprocessing approval.

## 3. System architecture

```mermaid
flowchart TD
    A[ListenBrainz Parquet files 2022–2026] --> B[Dataset validation and EDA]
    B --> C[Schema harmonization and event cleaning]
    C --> D[Recording identity resolution]
    D --> E[Chronological train / validation / test split]
    E --> F[Training interaction matrix]
    E --> G[Training or as-of-time item metadata]
    F --> H[Popularity baseline]
    F --> I[Item-KNN collaborative filtering]
    F --> J[Implicit ALS]
    G --> K[Content-based filtering]
    H --> L[Candidate generation and hybrid ranking]
    I --> L
    J --> L
    K --> L
    L --> M[Offline evaluation and model selection]
    M --> N[Saved model artifacts and catalog]
    N --> O[Recommendation service]
    O --> P[Streamlit application]
```

Training, validation and test data remain isolated. The validation split is used to tune models and hybrid weights; the test split is used only for final evaluation. The application loads versioned model artifacts rather than training on each request.

## 4. Project structure

The following is the **planned** repository layout. The README does not imply these modules already exist.

```text
Music_Recommendation/
├── README.md
├── .gitignore
├── requirements.txt
├── pyproject.toml
├── configs/
│   ├── data.yaml
│   ├── models.yaml
│   └── evaluation.yaml
├── data/
│   ├── raw/                          # Original prepared Parquet files (read-only)
│   │   ├── listenbrainz_2022_prepared.parquet
│   │   ├── listenbrainz_2023_prepared.parquet
│   │   ├── listenbrainz_2024_prepared.parquet
│   │   ├── listenbrainz_2025_prepared.parquet
│   │   └── listenbrainz_2026_prepared.parquet
│   ├── interim/                      # Cleaned events and identity mapping
│   ├── processed/                    # Splits, catalog, interactions, sparse matrices
│   └── quarantine/                   # Excluded records and reasons (private)
├── notebooks/
│   ├── 01_dataset_exploration.ipynb
│   ├── 02_data_preprocessing.ipynb
│   ├── 03_feature_engineering.ipynb
│   ├── 04_popularity_based.ipynb
│   ├── 05_content_based.ipynb
│   ├── 06_item_knn.ipynb
│   ├── 07_implicit_als.ipynb
│   ├── 08_hybrid_recommendation.ipynb
│   └── 09_model_evaluation.ipynb
├── src/
│   ├── __init__.py
│   ├── data/
│   │   ├── __init__.py
│   │   ├── load.py
│   │   └── audit.py
│   ├── preprocessing/
│   │   ├── __init__.py
│   │   ├── clean.py
│   │   ├── identity.py
│   │   └── split.py
│   ├── features/
│   │   ├── __init__.py
│   │   ├── interactions.py
│   │   └── content.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── popularity.py
│   │   ├── content_based.py
│   │   ├── item_knn.py
│   │   ├── als.py
│   │   └── hybrid.py
│   ├── evaluation/
│   │   ├── __init__.py
│   │   ├── metrics.py
│   │   └── benchmark.py
│   └── serving/
│       ├── __init__.py
│       └── recommender.py
├── scripts/
│   ├── audit_data.py
│   ├── prepare_data.py
│   ├── train_models.py
│   └── evaluate_models.py
├── artifacts/
│   ├── models/                       # Trained model files
│   ├── mappings/                     # Versioned user/item indices
│   └── metrics/                      # Experiment results
├── app/
│   └── streamlit_app.py
├── tests/
│   ├── test_preprocessing.py
│   ├── test_split.py
│   ├── test_recommenders.py
│   └── test_metrics.py
└── reports/
    ├── figures/
    ├── dataset_audit.md
    ├── experiment_results.md
    └── final_report.md
```

Notebooks explain the experiments; reusable logic belongs in `src/`. Scripts orchestrate the pipeline. Configuration files hold paths, random seeds, hyperparameters and evaluation settings. Large data files and model artifacts should be excluded from Git unless a separate authorized artifact storage policy is established.

## 5. End-to-end workflow

| Step | Operation | Expected output |
|---|---|---|
| 1 | Load the five files individually using Parquet column projection or batches | Schema and file manifest |
| 2 | Explore data and verify quality flags | EDA plots and audit report |
| 3 | Harmonize types, normalize timestamps and validate identifiers | Consistent event schema |
| 4 | Investigate duplicate events and conflicts; retain an exclusion ledger | Cleaned events and quarantine ledger |
| 5 | Resolve recording identity using validated identifiers | Canonical item mapping |
| 6 | Split events chronologically; keep time-dependent features isolated | Train, validation and test Parquet files |
| 7 | Aggregate training listens by user and recording | Sparse user–item matrix and ID mappings |
| 8 | Construct content features from approved item metadata | Item catalog and sparse content vectors |
| 9 | Fit individual models on training data | Popularity, content, KNN and ALS artifacts |
| 10 | Tune hyperparameters and combine normalized candidate scores | Hybrid model configuration |
| 11 | Evaluate final models using identical test conditions | Ranking metrics, plots and comparison report |
| 12 | Export the selected artifacts and build the application | Working recommendation demo |

### 5.1 Cleaning and identity resolution

Do not assume that the prepared files are already clean. Preserve originals, normalize data types, and account for every removed row. A repeated listen is not necessarily a duplicate. Investigate duplicate candidates using the event timestamp, user, recording and source fields before applying a documented rule.

Prefer valid MusicBrainz recording identifiers (`recording_mbid`) where reliable. Use `recording_msid` as a separately namespaced fallback when appropriate. Investigate one-to-many mappings and conflicts; do not merge recordings only because their titles match. Title/artist-based fallback matching, if used, must be conservative and auditable. Avoid deriving mappings from future interactions for historical evaluation.

### 5.2 Chronological split

The owner approved two 14-calendar-day holdouts. Training ends before 2026-11-03 00:00 UTC, validation starts at that instant and test starts at 2026-11-17 00:00 UTC. Equal timestamps stay together. The earlier 80/10/10 alternative left only six test events outside November 29, compared with 107,558 under this policy. See the [split comparison](reports/phase03_split_comparison.md).

```text
Earlier events                                      Later events
|--------- Train 6,549,970 ---------| Val 60,025 | Test 1,485,080 |
                  Fit models                      Tune      Final score
```

Training-only mappings, popularity counts, TF-IDF document frequencies and interaction weights must not use validation or test interactions. Content metadata must have been available at the relevant recommendation time, or the limitation must be explicitly disclosed. Keep future-only users/items in the evaluation data and report their coverage separately.

### 5.3 Interaction and content features

For a user `u` and recording `i`, let `r_ui` be the number of valid training listens. The sparse matrix `R` has users as rows and recordings as columns. Start with play counts; optionally test `log1p(r_ui)` to reduce the influence of heavy repeat listening. For implicit ALS, use preference `p_ui = 1[r_ui > 0]` and configurable confidence `c_ui = 1 + alpha * log1p(r_ui)` as a conceptual objective; confirm the chosen library's confidence-matrix convention.

Content features may include artist, album, title, genre and tags, using TF-IDF and categorical encoding after coverage checks. Listening duration or completion ratio is optional and must only be used when valid. Do not use a future listening duration as an input to predict that same future listen.

Use SciPy sparse matrices, batch operations and top-K neighbors rather than dense user–item or item–item matrices. Unique user/item counts and sparsity will be measured before choosing compute settings.

## 6. Recommendation models

| Model | Main inputs | Main purpose |
|---|---|---|
| M1 — Popularity | Training listen counts or distinct listeners | Non-personalized baseline and cold-start fallback |
| M2 — Content-based | Track metadata, user profile or seed song | Similar-track and metadata-driven recommendations |
| M3 — Item-KNN | Sparse user–item interactions | Find recordings listened to by similar audiences |
| M4 — Implicit ALS | Sparse user–item confidence matrix | Learn latent user and item factors |
| M5 — Hybrid | Candidates and scores from selected models | Combine complementary signals |

### 6.1 Popularity baseline

Rank recordings by training play count or distinct-listener count. Compare both on validation data. Serve popular items when no personal history is available.

### 6.2 Content-based filtering

Build track vectors from available metadata. Use cosine similarity between a seed track and candidates, or between a user's aggregated training-history profile and candidates. Missing metadata reduces coverage; no synthetic genres or audio features should be treated as observed facts.

### 6.3 Item-KNN collaborative filtering

Find similar items from user interaction patterns using cosine similarity and optional minimum-support filtering. Keep only top-K neighbors or use batch candidate retrieval to control memory consumption.

### 6.4 Implicit Alternating Least Squares (ALS)

Factorize the sparse user–item interaction data into low-dimensional user and item vectors. Predict a ranking score using the dot product of their factors. Tune factor count, regularization, confidence scaling and iterations on validation data.

### 6.5 Hybrid recommendation

Combine eligible candidate lists, normalize component scores on a consistent scale and tune nonnegative weights on validation data. A conceptual score is:

```text
score(u, i) = w_pop * s_pop(u, i)
            + w_content * s_content(u, i)
            + w_knn * s_knn(u, i)
            + w_als * s_als(u, i)
```

Weights sum to 1. When a component is unavailable, use an explicit fallback policy or renormalize eligible weights. The hybrid is a candidate model, not a guaranteed improvement over ALS or other baselines.

## 7. Evaluation strategy

Use top-K ranking metrics appropriate for implicit feedback. Initial K values: 5, 10 and 20. Tune with validation NDCG@10 and report all planned metrics on the untouched test split. Compare models with the same query histories, relevance definition, eligibility rules and candidate universe. Prefer full eligible-catalog ranking where feasible; otherwise document and fix the negative-sampling procedure for every model.

| Metric | Interpretation |
|---|---|
| Precision@K | Fraction of recommended items that are relevant |
| Recall@K | Fraction of relevant items that are recommended |
| NDCG@K | Ranking quality, rewarding relevant items near the top |
| MAP@K | Mean average precision at the chosen cutoff |
| Hit Rate@K | Fraction of evaluated users with at least one relevant recommendation |
| Catalog coverage | Fraction of eligible recordings recommended across evaluated users |
| User coverage | Fraction of evaluation users for whom the system can produce recommendations |
| Latency | Time needed to generate recommendations under a documented environment |

Define relevance initially as a unique recording listened to in the held-out window. Report **repeat-allowed** recommendation as the primary task and **novel-item discovery** as a secondary task. For discovery, remove items in the user's observed history from both candidate eligibility and held-out relevance. Report the number of users with no eligible relevant items and the denominator of each metric. Unobserved listens are not necessarily disliked items.

Report results for warm-start users/items and cold-start cases separately. Pure collaborative models cannot score completely unseen items or users without a fallback. Track popularity bias, long-tail coverage, and data/feature coverage. Include a per-model comparison table, metric plots, and reproducible run metadata. No performance figures are claimed until actual experiments have been completed.

## 8. Development roadmap

`Plan.md` defines the seven-phase roadmap and the separately gated Phase 06A improvement track, including task IDs, deliverables and approval gates. Live status is in `Tracking.md`. The schedule is an estimate, not permission to bypass gates.

| Phase | Target | Main deliverable |
|---|---|---|
| 01 | Week 1 | Reproducible environment, manifest, configs and foundation tests |
| 02 | Week 1 | Dataset audit, EDA and cleaning proposal |
| 03 | Week 2 | Reconciled events, identity mapping and temporal splits |
| 04 | Week 3 | Sparse interaction/content features and evaluation contract |
| 05 | Weeks 4–5 | Four reproducible standalone models |
| 06 | Week 6 | Tuned hybrid, frozen evaluation and model selection |
| 06A | Separately gated | Feasibility audit and a staged plan to improve the five existing approaches |
| 07 | Week 7 | Locked pending separate authorization |

**Phase approval workflow:** Plan → Implement → Validate → Report → Owner approval → Next phase. No phase should begin before the required previous phase is approved. In particular, do not train models until the data audit, cleaning, split and feature engineering gates pass.

### 8.1 Phase 06A improvement track

Phase 06 is approved and closed under U-0073. The Frozen Hybrid (`adaptive_10000_minmax`), its configuration and artifacts, the evaluation lock, and historical test results remain frozen. Phase 06A is a separate improvement track for data quality and listening history, music metadata, cold-start personalization, Hybrid quality, novel discovery, diversity, and CPU inference efficiency. A sixth model is optional only after evidence shows a specific limitation the five approaches cannot adequately address and the owner separately approves the proposal.

The owner accepted P06A.1 under U-0077. Under U-0093 the owner closed MusicBrainz API feasibility as inconclusive after one successful record across four HTTP attempts. Further external metadata and ListenBrainz are deferred. The [P06A.3 cold-start plan](reports/phase06a/cold_start_improvement_plan.md) uses existing authorized data and approaches. The owner accepted Stage A synthetic verification, Stage B feasibility and the independent review under U-0096. Cold-start effectiveness is unverified, and [Stage C is deferred](reports/phase06a/cold_start_stage_c_authorization_request.md) under unchanged support thresholds. The experimental routes stay separate from Frozen Hybrid deployment. The [P06A.4 closure](reports/phase06a/hybrid_quality_closure.md) records H01 diagnostics, H02 and H03 experimental passes, and the accepted H04 negative result. The deployment reference remains 256-head min-max. The owner accepted the [P06A.5 discovery plan](reports/phase06a/novel_discovery_improvement_plan.md). [D01 preflight](reports/phase06a/novel_discovery_d01_preflight.md) used synthetic checks and hash-only verification. The owner rejected Combined RRF60 512 after both discovery comparisons failed. [D03 closure](reports/phase06a/novel_discovery_closure.md) records regression and integrity checks. The [closure review](reports/phase06a/novel_discovery_closure_review.md) records W1–W3. The owner accepted the [diversity proposal](reports/phase06a/diversity_improvement_plan.md) for planning only. The [immutable registration](reports/phase06a/diversity_experiment_registry.md) supersedes the proposal’s rank wording. Ranks 1–9 remain fixed. Each protocol independently requires at least 28 swaps for 138 complete warm lists. [Synthetic checks](reports/phase06a/diversity_stage12_verification.md) passed and [OpenCode](reports/phase06a/diversity_stage12_review.md) returned PASS WITH WARNINGS. The owner accepted the registration and synthetic stages. The [W3 synthetic preflight](reports/phase06a/diversity_w3_final_preflight.md) is accepted as builder evidence only. W3 blocks advancement. No real opportunity or relevance checks have been authorized. See the [development workflow](docs/model_development.md), [feasibility audit](reports/phase06a/feasibility_audit.md), and [accepted evaluation plan](reports/phase06a/evaluation_plan.md). Phase 07 remains locked.

## 9. Application features

Proposed Streamlit interface:

- **Home:** project overview and popular recordings.
- **For You:** choose a pseudonymous demo listener or enter a short preference profile to receive Top-N recommendations.
- **Similar Songs:** search the catalog and select a recording to find related tracks.
- **Explore:** browse artists and genres when metadata is available.
- **Model Comparison:** view actual offline metrics and select supported recommendation methods.

The output may show title, artist, album, available genre and an explanation of the recommendation method. Do not display private user histories or raw usernames in a public demo. Scores are ranking scores, not calibrated probabilities. The initial application recommends recordings; it does not host copyrighted audio.

## 10. Technology stack

| Technology | Purpose |
|---|---|
| Python 3.12.9 | Verified interpreter; run inside WSL/Linux |
| WSL2 Ubuntu 26.04 | Verified project environment; required because Windows Smart App Control blocks the unsigned `implicit` extension |
| Pandas, PyArrow | Data loading, schema inspection and batch processing |
| NumPy, SciPy | Numerical computation and sparse matrices |
| scikit-learn | TF-IDF, cosine similarity, baseline experiments |
| implicit | Implicit ALS model |
| Matplotlib | EDA and experiment plots |
| Jupyter Notebook | Learning, exploration and reproducible experiments |
| Streamlit | Interactive recommendation demo |
| PyYAML, joblib | Configuration and artifact serialization as appropriate |
| pytest | Automated testing |
| Git / GitHub | Source control and documentation |

Start with a CPU-based pipeline and measure memory and runtime before introducing additional infrastructure.

The verified environment is WSL Ubuntu 26.04 with CPython 3.12.9; see `docs/environment_setup.md`. Native Windows training is not supported because Smart App Control blocks the unsigned `implicit` ALS extension (D-004). Do not disable Smart App Control.

## 11. Getting started

### 11.1 Create the Python environment (WSL)

The verified environment is Ubuntu WSL with CPython 3.12.9. Run from the repository inside WSL. The repository, scripts and app are implemented progressively across the phases, so not every planned entry point exists yet.

```bash
cd /path/to/music_recommendation   # your WSL mount of the repository
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv python install 3.12.9
uv venv --python 3.12.9 --seed .venv
source .venv/bin/activate
uv pip install --link-mode=copy -r requirements.lock
python -m pip check
```

`requirements.txt` lists direct dependency pins; `requirements.lock` pins the exact resolved environment. The detailed setup, verification and troubleshooting steps are in `docs/environment_setup.md`.

Windows-native Python is not supported for the full stack: Smart App Control blocks the unsigned `implicit` ALS extension. Do not disable Smart App Control; use WSL.

### 11.2 Source dataset

The five authorized Parquet files are already extracted in `data/raw/`. The original `data.zip` is not required for this project and must not be recreated, downloaded or checked for an archive checksum. Do not extract an archive over the existing `data/raw/` files; treat them as the read-only source baseline.

### 11.3 Verify the input files

The following Python example works once PyArrow is installed. It reads metadata only from the authorized extracted files and prints schemas and row counts without loading all events into memory.

```python
from pathlib import Path
import pyarrow.parquet as pq

files = sorted(Path('data/raw').glob('listenbrainz_*_prepared.parquet'))
assert len(files) == 5, f'Expected 5 files; found {len(files)}'

total_rows = 0
for path in files:
    parquet = pq.ParquetFile(path)
    rows = parquet.metadata.num_rows
    total_rows += rows
    print(f'{path.name}: {rows:,} rows')
    print(parquet.schema_arrow)

print(f'Total rows: {total_rows:,}')
```

Expected total for the authorized extracted files: `8,095,075` rows. The verified manifest is `reports/dataset_manifest.json` (generated by `python scripts/generate_manifest.py`); it records sizes, SHA-256, row counts, Arrow/Parquet schemas and the known 2026 type differences. `python -m pytest -q` checks it. A full value-level audit remains Phase 02.

### 11.4 Planned pipeline commands

After implementing the corresponding scripts, run from the repository root:

```bash
python -m scripts.audit_data
python -m scripts.prepare_data
python -m scripts.train_models
python -m scripts.evaluate_models
python -m pytest -q
python -m streamlit run app/streamlit_app.py
```

These are proposed entry points, not commands that can be executed successfully before the modules are implemented. Notebooks can be launched with `python -m jupyter notebook` once the notebook package and files are available (install `notebook` if needed).

## 12. Engineering and quality rules

- **Raw data immutability:** never modify source Parquet files in place.
- **Traceability:** record dataset fingerprints, schema versions, exclusion reasons, split boundaries, model configurations and random seeds.
- **No leakage:** fit time-dependent features and models on training data only; use validation for tuning and test for final reporting.
- **Memory efficiency:** process projected columns/batches, use sparse matrices and avoid all-pairs dense similarity calculations.
- **Reproducibility:** centralize configuration, test metric implementations on small hand-calculated examples and version mappings with models.
- **Privacy:** remove or pseudonymize identifiers from outputs and avoid publishing listening histories or usernames.
- **Data governance:** verify source/license terms and redistribution permissions before publishing data or derived artifacts. Keep data local by default.
- **Owner control:** report verification results before moving to the next phase; do not commit or push without explicit owner authorization.

The repository `.gitignore` covers the authorized raw data, staged data, generated artifacts, virtual environments (including `.venv` and `.venv-win/`), caches, credentials and local OpenCode files. Do not weaken these rules when reconciling it in Phase 01.

## 13. Expected deliverables

- Dataset audit, EDA visualizations and a documented data dictionary.
- Cleaned data pipeline, recording identity mapping and leakage-safe splits.
- Sparse interaction and content feature pipelines.
- Four individual recommendation models and one hybrid model.
- Evaluation report with accuracy, coverage, latency and limitations.
- Streamlit demo, automated tests, documented environment and reproducible scripts.
- Final academic report and presentation.

The project's success is measured by reproducible, fair comparison and a working recommendation pipeline, not a predetermined accuracy target. Final model selection depends on measured results.

## 14. References

Background reading for the planned implementation (these links are not a verification of the uploaded dataset's provenance):

- [ListenBrainz](https://listenbrainz.org/)
- [ListenBrainz documentation](https://listenbrainz.readthedocs.io/)
- [MusicBrainz](https://musicbrainz.org/)
- [Hu, Koren and Volinsky (2008), Collaborative Filtering for Implicit Feedback Datasets](https://doi.org/10.1109/ICDM.2008.22)
- [implicit library documentation](https://benfred.github.io/implicit/)
- [scikit-learn documentation](https://scikit-learn.org/stable/)
- [Apache Arrow Python documentation](https://arrow.apache.org/docs/python/)
- [Streamlit documentation](https://docs.streamlit.io/)

---

**Next action** — Owner review of [Notebook 03](notebooks/03_feature_engineering.ipynb). The optional rolling track is deferred. P06A.6 W3 remains blocked and Phase 07 stays locked.

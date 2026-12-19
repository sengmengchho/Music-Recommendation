# H04 independent review and verification

## Builder preflight

Execution manifest SHA-256 `960091350375c65a734e8d36b9bdaef5413c7205bdc6c36039d0122bb99a5434`.

Hash-only preflight exited 0 in WSL Python 3.12.9. It verified the registered configuration, execution code and helper pins, 128 dependency pins, the deployment manifest and 17 referenced files, historical H02/H03 aggregate fingerprints, and the two registered validation input fingerprints without reading validation rows. It took 2.456 s, used 119,944 KiB peak RSS under the effective 2 GiB limit, and had zero new swap-out. Launch free space was 38,790,545,408 bytes on the actual Ubuntu VHD hosting volume and 1,018,463,780,864 bytes in WSL.

Synthetic and relevant regression tests passed 33/33 in 10.27 s, with zero failures or skips. The suite included H04, H01–H03, hybrid contract and validation, and metric tests.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_hybrid_h04.py tests/test_hybrid_h03.py tests/test_hybrid_h02.py tests/test_hybrid_h01.py tests/test_hybrid_contract.py tests/test_hybrid_validation.py tests/test_model_metrics.py
```

## Independent pre-execution review

OpenCode received only the registered experimental source and documentation for a read-only review. The initial service-backed attempt was interrupted. Standalone and resumed review attempts were requested.

OpenCode hy4-flash-free, session `ses_d8d698a0fffeQchdEXxXMfk9J7`, returned **PASS WITH WARNINGS — no confirmed blockers**. The review covered the registered novel transfer, exact repeat parity, shared heads, reference replay ordering, paired inference, Holm, input isolation and owner-only output. The reviewer performed no commands or scoring and inspected no private data. The builder resolved H04-R1 by confirming the pinned support helper raises before candidate scoring. Separate synthetic checks rejected 99 listeners and 99 positives in each protocol. For H04-R2 the builder verified the configured limits, every execution-manifest file digest, and the existing parity mismatch test. Hash-only preflight verified the bound Budget evidence. Budget checks observe peak RSS at checkpoints. They do not impose an operating-system allocation cap.

**Independent preflight gate** — cleared.


OpenCode deepseek-v4.1-flash-free also returned **PASS** for pre-execution in session `ses_d8d6f59c8ffe8rOaep764ZmQ4N`. It found zero blockers. Its H04-N1 observation is recorded here. The inherited estimator's original repeat-primary procedure supplies the seed-42 one-sided 100,000-draw permutation on the actual H04 novel listener differences. The H04 wrapper sets the novel NI margin explicitly. Original repeat values use the separate repeat NI margin. H04-N2 is the inherited support gate, verified with the below-floor fixtures above.

## Single-run verification

The authorized run exited 0. Launch review SHA-256 was `1fc891df8caea28cc9148d2d7a43880df3ac3bab00dee5ed53bfa89ab42c9f70`.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 timeout 900 .venv/bin/python -B -m scripts.hybrid_h04 --host-free-bytes 38723084288 --review-sha 1fc891df8caea28cc9148d2d7a43880df3ac3bab00dee5ed53bfa89ab42c9f70
```

The control matched archived digest `18e921b2bc04fa634dbc258bf9bdc9fe4afeb86165a2884139fda3162dbb3e7e` before the candidate ran. Repeat rankings matched item-for-item, in order, including fallback boundaries. Source-head digests, raw union digests and relevance denominators matched. Eligible paired support was 134 listeners and 24,595 unique positives for repeat and 109 listeners and 3,561 positives for novel. The aggregate SHA-256 is `19a4bbf494376e55d685e85e255a1434e10652ecfe768921b9ea1431ecb6cc39`. The private directory is 0700 and its 94,479-byte aggregate is 0600. The report JSON is byte-identical and contains only aggregates. Live resource checks recorded 51.689 s, 749,388 KiB peak RSS, base WSL memory availability 7,276,638,208 bytes, 38,723,084,288 bytes free on the Windows VHD host, 1,018,463,506,432 bytes free in WSL and zero new swap-out.

See the [registered contrast](hybrid_h04_experiment_registry.md), [quality decision](hybrid_h04_novel_weighting.md) and [aggregate](hybrid_h04_results.json).

The original OpenCode stream also retained comments on positional Fusion construction, the fixed three-hypothesis factor, success flags reachable only after parity assertions, and the locally writable review attestation. The pinned synthetic tests assert effective weights below, at and above 10,000. The Holm factor is specific to H02–H04, and its final family table leaves each earlier experiment's archived decision intact. The launch digest binds a recorded independent review to that launch. It is a local workflow control. The pinned Budget arms the runtime alarm before the runner resets it and checks peak RSS at checkpoints. The original configuration, registry and code fingerprints were preserved. No hardening change or replay followed these review observations.

The final aggregate check reconciled 72 arm/cohort/protocol/K rows, including published ranking metrics, support, coverage and fallback count invariants. It independently recalculated the three-step Holm adjustment and NI boundaries from stored aggregates. An initial check assumed empty cohort position counts were explicit; the successful check treated missing counters as zero when the cohort had zero queries. The source aggregate was unchanged. Frozen public and implementation pins, plus H02/H03 public and private validation aggregate hashes, matched.

The standalone mimo-v2.6-flash-free preflight review also returned PASS with P3 observations, recovered after execution. The inherited support gate explicitly counts warm eligible listeners and unique positives only. The preserved estimator computes the minimum gain as the greater of 5% of the reference and 0.0005. Three general helpers (project root, SHA-256, JSON loading) are outside the H04 execution pin list. This residual fingerprint-scope observation is open for owner review. No execution pins were changed after the single run.

## Independent post-execution review

OpenCode hy4-flash-free, session `ses_d8d654eb8ffeoq9TuYXgy56JoL`, returned **PASS WITH WARNINGS** on the report and supplied aggregate extract. It independently checked the quality decision, support, NI, Holm, exposure/diversity trade-offs and resource totals. It ran no commands, checked no private records and did not independently reproduce the ID-level replay. The H04 quality gate failed. Repeat NI is the unchanged-policy parity control. Published recall averages per eligible listener, with a per-list denominator. The immutable registry records the NI margins and the fixed three-comparison Holm family.

The runtime verified exact repeat item order and fallback boundary in memory for every issued query at K=20, which also verifies its K=5 and K=10 prefixes. Per-query ranks and fallback boundaries were not persisted. A standalone repeat-order artifact fingerprint is unavailable. The reviewed repeat parity claim therefore retains the independent evidence-scope warning. The public-safe hashes below were emitted by the single-run comparison, as recorded in the byte-identical aggregate.

| Protocol | Shared source-head SHA-256 | Shared raw-union SHA-256 |
| --- | --- | --- |
| novel | `90414c3f1d7aa7d614171828e2e7ab3cfbb3807b9b6f57e60b5ec13684d95564` | `0eb9cf4f51c65cb490bcefe712e246d47a3db92fdcd783deb37aa8b590051408` |
| repeat_allowed | `f824e3e607b56d3684e117866ff95bae1f3bb71356a37f800f5a3c3138c81c2c` | `a3ad865c91b1059bd1ad88aa5f6c27dcc8f1541e3bb762a2a262be7d5056d7ea` |

Combined control ranking SHA-256 `18e921b2bc04fa634dbc258bf9bdc9fe4afeb86165a2884139fda3162dbb3e7e`. Combined candidate ranking SHA-256 `c89a0328a7bc6fe767ac718039e6faa0c120517c90a1a61b39e8f05dbe93c777`. These combined fingerprints include both protocols. [Aggregate](hybrid_h04_results.json) · [Registry](hybrid_h04_experiment_registry.md) · [Report](hybrid_h04_novel_weighting.md)

# Phase 01 — Dependency resolution and import check (P01.4)

**Date/time:** 2026-12-06 19:15 +07:00  
**Scope:** P01.4 — resolve dependencies, record compatible versions, verify imports and dependency consistency.  
**Status:** 🟢 **RESOLVED** — the historical Windows blocker is preserved in §3; the verified WSL resolution is in §6. No full EDA, cleaning or training was performed.

## 1. Windows environment created in P01.3

| Item | Observed value |
|---|---|
| Environment | `.venv` in the project root |
| Python | CPython 3.12.9 (64-bit, MSC v.1942) |
| Interpreter | `.venv\Scripts\python.exe` |
| `sys.prefix` | `<project-root>/.venv` (host path redacted) |
| Base interpreter | `<host-python-3.12>` (host path redacted) |
| pip | 26.3 |
| OS | Windows 11 Home Single Language, 10.0.26300 |

The environment was created with `py -3.12 -m venv .venv`. Activation was checked in a fresh PowerShell process: `python --version` reported 3.12.9 and `Get-Command python` resolved to `.venv\Scripts\python.exe`.

## 2. Installed top-level versions

| Package | Version | Import result |
|---|---:|---|
| pandas | 3.0.6 | ✅ OK |
| pyarrow | 26.0.1 | ✅ OK |
| numpy | 2.5.5 | ✅ OK |
| scipy | 1.18.1 | ✅ OK |
| scikit-learn | 1.9.1 | ✅ OK |
| implicit | 0.7.3 | ❌ blocked by OS policy |
| matplotlib | 3.11.2 | ✅ OK |
| streamlit | 1.68.0 | ✅ OK |
| PyYAML | 6.0.4 | ✅ OK |
| joblib | 1.6.0 | ✅ OK |
| pytest | 9.2.0 | ✅ OK |
| jupyter | 1.1.1 | ✅ OK (via `jupyter_core` 5.9.1) |

`pip check` exited 0 with `No broken requirements found.` This checks declared metadata only; it does not detect the runtime DLL block below.

## 3. Blocker E-001 — Windows Smart App Control

### 3.1 Observed failure

```text
ImportError: DLL load failed while importing _als:
An Application Control policy has blocked this file.
```

- Package: `implicit==0.7.3` (the only release with a CPython 3.12 Windows wheel available from the configured index).
- File: `.venv\Lib\site-packages\implicit\_als.cp312-win_amd64.pyd` (compiled extension).
- The file is not digitally signed. Windows Application Control (Smart App Control) blocks unsigned/unreputable binaries before Python can load them.
- Registry `HKLM\SYSTEM\CurrentControlSet\Control\CI\Policy\VerifiedAndReputablePolicyState` is `1` (enforcement on).
- The same policy blocked `pandas 3.1.2` (`_libs/tslibs/offsets...pyd`); downgrading to `pandas 3.0.6` resolved pandas. No equivalent older CPython 3.12 wheel exists for `implicit`.

### 3.2 Attempts and results

| Attempt | Result |
|---|---|
| `pip install implicit==0.7.3` (binary wheel) | Installed; import blocked by Application Control |
| `pip install implicit==0.7.2` (source distribution) | Build started; no C++ build toolchain (`cl`, `nmake`, `ninja`, `cmake` absent), so a local extension build is not available |
| `pip download implicit==0.6.2 --only-binary=:all:` | No CPython 3.12 wheel |
| `pip download implicit==0.7.1 --only-binary=:all:` | No CPython 3.12 wheel |
| Disable Smart App Control | Not performed; security-policy change requiring owner decision and likely not reversible without a Windows reset |

### 3.3 WSL compatibility check

A temporary, isolated test outside the project confirmed that the standard Linux wheel works:

| Item | Result |
|---|---|
| WSL distribution | Ubuntu 26.04 LTS |
| Python manager | `uv 0.13.13` |
| Python | CPython 3.12.9 (uv-managed) |
| Test venv | `/tmp/implicit-test` (temporary; not the project environment) |
| Packages | `implicit==0.7.3`, `pandas==3.0.6`, `pyarrow==26.0.1`, `numpy==2.5.5`, `scipy==1.18.1` |
| Import | `implicit 0.7.3`, `pandas 3.0.6`, `pyarrow 26.0.1` all imported; `from implicit.als import AlternatingLeastSquares` succeeded |

The project directory is visible inside WSL under the mounted workspace path (host-specific path redacted).

## 4. Environment options

| Option | Description | Advantages | Drawbacks |
|---|---|---|---|
| **A — WSL project environment (recommended)** | Create the project `.venv` inside Ubuntu WSL with CPython 3.12.9; run scripts, tests, notebooks and Streamlit from WSL; keep the repository on the Windows host drive and access it through the WSL mount using a portable project-relative path. | One environment; full stack imports; Smart App Control stays enabled; standard Linux wheels; exact Python 3.12.9. | Setup/commands change to WSL; Windows-native `.venv` becomes redundant; Streamlit is accessed via `localhost`. |
| **B — Windows + custom ALS** | Keep the Windows `.venv`; implement implicit ALS in `src/models/als.py` with scipy/numpy instead of the `implicit` library. | No WSL; one native Windows environment. | Material deviation from the declared stack; more Phase 05 implementation, numerical and performance risk; Plan/README amendment needed. |
| **C — Windows + disable Smart App Control** | Turn off the OS policy so the unsigned `_als` DLL can load. | Native Windows stack works. | Security-policy change; likely irreversible without resetting Windows; not recommended. |
| **D — Dual environment** | Windows `.venv` for all work except ALS; WSL venv for ALS training; serve saved factors on Windows. | Keeps native Windows app/serving. | Two environments and lockfiles; split reproducibility; more documentation and failure modes. |

**Recommendation:** Option **A**. It is the only option that preserves the planned `implicit` ALS library, keeps the OS security policy unchanged, uses exactly Python 3.12.9 and avoids a custom model implementation.

## 5. P01.4 status

- **Not complete.** `requirements.txt`, `pyproject.toml` and final import checks are deferred until the owner selects an environment, because the dependency set and platform markers differ by option.
- `reports/dataset_manifest.json` was generated independently in P01.5 using the Windows `pyarrow` installation; it does not depend on `implicit`. (Historical note: the current manifest was later regenerated in WSL; see §6 and U-0014.)
- No raw data, model artifacts or Phase 02 work was created.

**Owner decision required:** approve Option A (WSL), or select Option B/C/D. Once decided, complete P01.4, rerun the import matrix and dependency check in the selected environment, and record the result before P01.6–P01.9.

## 6. Resolution addendum — WSL environment verified (2026-12-08)

**Status:** 🟢 **RESOLVED**. The owner approved Option A (D-004) on 2026-12-06. This addendum supersedes §5; the historical Windows failure above remains preserved as evidence.

| Item | Verified result |
|---|---|
| Environment | WSL2 Ubuntu 26.04 LTS, project-local `.venv` |
| Interpreter | CPython 3.12.9 (uv-managed) |
| `sys.prefix` | `<project-root>/.venv` |
| `sys.base_prefix` | uv-managed CPython 3.12.9 |
| Python manager / pip | uv 0.13.13 / pip 26.3 |
| Dependency records | `requirements.txt` direct pins; `requirements.lock` 128 exact packages; `pyproject.toml` requires Python `>=3.12,<3.13` |
| Import matrix | pandas 3.0.6, pyarrow 26.0.1, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1, implicit 0.7.3, matplotlib 3.11.2, streamlit 1.68.0, PyYAML 6.0.4, joblib 1.6.0, pytest 9.2.0, jupyter-core 5.9.1 — all import successfully |
| ALS import | `from implicit.als import AlternatingLeastSquares` succeeds |
| Dependency check | `python -m pip check` → `No broken requirements found.` (exit 0) |
| Test evidence | `python -m pytest -q` passed the foundation suite, including imports, configuration and manifest checks |

**Verification history:** U-0007 records the WSL environment creation and import matrix; U-0010 records this evidence reconciliation. The current `reports/dataset_manifest.json` was generated in the same WSL environment with Python 3.12.9 and PyArrow 26.0.1; its provenance is recorded in U-0014. No raw data, model artifacts or Phase 02 work was created.

The earlier Windows-native limitation remains: Smart App Control stays enabled and Windows-native `implicit` training is unsupported. Use the WSL environment documented in `docs/environment_setup.md`.

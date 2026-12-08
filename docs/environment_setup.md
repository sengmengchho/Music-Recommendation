# Environment setup (Phase 01)

**Verified:** 2026-12-06 on Windows 11 with WSL2 Ubuntu 26.04 and CPython 3.12.9.  
**Decision:** D-004 — use WSL for the project environment; keep Windows Smart App Control enabled.

## Why WSL

The project uses the `implicit` ALS library. Its Windows wheel contains an unsigned `_als` extension that Windows Smart App Control blocks at import time:

```text
ImportError: DLL load failed while importing _als:
An Application Control policy has blocked this file.
```

The owner selected WSL rather than disabling the OS security policy or replacing the ALS library. Keep Smart App Control enabled. Full evidence and alternatives are in `reports/phase01_dependencies.md`.

## Prerequisites

- Windows 11 with WSL2 and an Ubuntu distribution (`wsl -l -v`).
- Network access for uv, Python and PyPI.
- The repository on a Windows drive; inside WSL it appears under `/mnt/<drive>/...`.

The verified host used Ubuntu 26.04 LTS. Other recent Ubuntu versions should work if uv installs CPython 3.12.9.

## One-time setup

Open Ubuntu (or run `wsl -d Ubuntu`) and run:

```bash
cd /path/to/music_recommendation   # your WSL mount of the repository

# Install uv to ~/.local/bin (user-level; no sudo)
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

# Install the exact interpreter used by the project
uv python install 3.12.9

# Create the isolated environment with pip seeded
uv venv --python 3.12.9 --seed .venv

# Install the exact resolved environment
source .venv/bin/activate
uv pip install --link-mode=copy -r requirements.lock
```

`requirements.txt` lists direct dependencies; `requirements.lock` pins the full resolved environment (128 packages). Use the lock for reproduction.

The Windows `.venv-win/` directory is a preserved reference environment from the earlier native attempt. It is ignored by Git and is not used. Do not delete it unless the owner asks.

## Verify

```bash
source .venv/bin/activate
python --version                     # Python 3.12.9
python -c "import sys; print(sys.prefix)"
python -c "import pandas, pyarrow, numpy, scipy, sklearn, implicit, matplotlib, streamlit, yaml, joblib, pytest; from implicit.als import AlternatingLeastSquares; print('imports OK')"
python -m pip check                  # No broken requirements found.
```

Expected interpreter path inside the project: `.venv/bin/python`; `sys.prefix` ends with the project `.venv`.

## Run the foundation checks

```bash
python scripts/generate_manifest.py
python -m pytest -q
```

The manifest is written to `reports/dataset_manifest.json`. It records metadata and hashes only; no raw event values or usernames.

## Common issues

| Symptom | Cause / fix |
|---|---|
| `uv: command not found` | Run `export PATH="$HOME/.local/bin:$PATH"` or start a new shell. |
| `Failed to hardlink files; falling back to full copy` | The uv cache and `/mnt/d` are on different filesystems. This is expected; `--link-mode=copy` avoids the warning. |
| `ModuleNotFoundError: No module named 'src'` when running a script by absolute path | Run from the repository root with `PYTHONPATH=.` or use `python -m ...`; pytest is configured with `pythonpath = ["."]`. |
| `ImportError: ... _als ... Application Control policy` on Windows | Expected on native Windows. Use WSL; do not disable Smart App Control. |
| Slow installs on `/mnt/d` | WSL cross-filesystem I/O is slower. Keep data processing batched and measure memory before scaling. |

## Relationship to the Windows host

- The repository stays on `D:` and is editable from Windows or WSL.
- Git commands can run from Windows PowerShell or WSL; the repository preserves line endings.
- Streamlit (Phase 07) will run inside WSL and be opened in the Windows browser at `http://localhost:8501`.
- Do not run `pip install` into the Windows global Python or the preserved `.venv-win` for project work.

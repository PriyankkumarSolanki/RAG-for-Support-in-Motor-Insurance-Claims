# Clean-clone check (final brief G; release v1.0)

**Purpose:** show that a fresh checkout, with no `.env`, no cache, no vector index and no API key, installs from the lock file, passes every offline test and reproduces every committed artefact.

**Run on 23 November 2026, at commit `d7246e0` (tag `m5-results`):**

| Step | Command (in a fresh `git clone` in a temporary folder) | Result |
| --- | --- | --- |
| Clone | `git clone <repo> clean_clone` | 681 tracked files; no `.env`, `.venv`, `.cache` or `data/chroma` |
| Install | `uv sync --frozen` (with `VIRTUAL_ENV` and `OPENROUTER_API_KEY` unset) | Installed from `uv.lock` |
| Tests | `uv run pytest -q` | **299 passed** |
| Reproduction | `uv run python -m claimcheck.repro --offline` | **81 of 81 artefacts match** |
| Working tree after the run | `git status --short` | Clean: nothing rebuilt differs from the committed files |

**Environment:** uv 0.13.3; Python 3.12.8 (pinned by the project); macOS 26.2 on arm64.

**Between this commit and `v1.0`:** the only changes are documentation and the handbook build script, which neither the tests nor the reproduction use:
- the handbook and its PDF;
- FINAL_REPORT, README and the progress log;
- this file;
- `.gitignore` (`dist/`).

The same check is repeated at the `v1.0` commit before tagging, and its result is recorded in the `v1.0` tag message.

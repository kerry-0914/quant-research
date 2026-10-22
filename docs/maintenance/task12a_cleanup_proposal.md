# Repository cleanup proposal — updated for Task 12E

Review date: **2026-10-22 (Asia/Taipei)**. Repository: `/home/kerry/projects/quant-research`.

Task 12E authorized automatic removal of clearly disposable caches only. **111 files / 2,624,604 bytes (2.50 MiB) were removed.** No source, tests, historical research documents, datasets or experimental results were deleted or moved. This maintenance proposal is the only existing document changed.

The original Task 12A Buy & Hold admission blocker is superseded: Task 12C opened Development research, and Task 12D implemented and executed the benchmark. No new permission gate, refactor, package installation, data acquisition or historical calculation was introduced during cleanup.

Git status remains **UNKNOWN for every path in this proposal**: the Ubuntu project has no Git metadata, and `git rev-parse --show-toplevel` reports “not a git repository”. Ignore rules do not prove a file was never tracked. This uncertainty prevents recommending source deletion merely from apparent redundancy; the removed files were independently identified as regenerable caches.

## Files actually deleted

Only `.pyc` files with a corresponding retained `.py` source were removed from the exact directories below. No sourceless bytecode or unexpected cache entries were encountered.

| Exact cache location / file selector | Files deleted | Bytes |
| --- | ---: | ---: |
| `src/quant_research/__pycache__/*.pyc` | 1 | 228 |
| `src/quant_research/data/__pycache__/*.pyc` | 7 | 57,581 |
| `src/quant_research/backtest/__pycache__/*.pyc` | 7 | 96,599 |
| `src/quant_research/alphas/__pycache__/*.pyc` | 5 | 28,169 |
| `src/quant_research/analytics/__pycache__/*.pyc` | 2 | 34,400 |
| `src/quant_research/strategies/__pycache__/*.pyc` | 3 | 14,918 |
| `src/quant_research/research/__pycache__/*.pyc` | 12 | 112,004 |
| `src/quant_research/experiments/__pycache__/*.pyc` | 8 | 132,864 |
| `scripts/__pycache__/*.pyc` | 14 | 301,653 |
| `tests/__pycache__/*.pyc` | 2 | 5,491 |
| `tests/data/__pycache__/*.pyc` | 7 | 196,262 |
| `tests/backtest/__pycache__/*.pyc` | 5 | 467,623 |
| `tests/alphas/__pycache__/*.pyc` | 4 | 52,568 |
| `tests/analytics/__pycache__/*.pyc` | 1 | 75,345 |
| `tests/strategies/__pycache__/*.pyc` | 3 | 38,354 |
| `tests/research/__pycache__/*.pyc` | 17 | 627,500 |
| `tests/experiments/__pycache__/*.pyc` | 8 | 233,017 |
| `.pytest_cache/` | 5 | 150,028 |

The five pytest files were exactly:

- `.pytest_cache/.gitignore`
- `.pytest_cache/CACHEDIR.TAG`
- `.pytest_cache/README.md`
- `.pytest_cache/v/cache/nodeids`
- `.pytest_cache/v/cache/lastfailed`

The 106 bytecode files total 2,474,576 bytes; pytest state totals 150,028 bytes. Empty cache directories were also removed, including `.pytest_cache/v/cache/` and `.pytest_cache/v/`. Matching source files remain present. No repository source/configuration references these cache paths as application inputs; only Python and pytest consume them. Deletion risk is low: imports regenerate bytecode and pytest can regenerate its cache.

A relative/absolute path error interrupted empty-directory bookkeeping after cache-file deletion. Remaining empty directories were checked and removed separately; no additional file classes were deleted. Final inspection confirms that no `__pycache__` directory remains under `src/`, `scripts/` or `tests/`, and `.pytest_cache/` is absent.

## Exact later-removal recommendation — not executed

| Exact path | Recommendation and reason | Dependency / reproducibility assessment | Risk |
| --- | --- | --- | --- |
| `.cache/task10h_install/uv/` | Conditional DELETE in a separately approved follow-up, only if the owner no longer needs offline installer retention | Plotly, pandas and pytest resolve to installed `.venv/lib/python3.11/site-packages/` paths, not this cache. Cached wheels/archives may still support offline environment reconstruction. Confirm no active uv use and that retained installation evidence is sufficient before removal | Medium |

**No source, test, historical research document or experimental artifact is currently recommended for deletion.** Import/CLI/test references establish shared use, or historical reproduction value remains. Do not interpret an old task number, an inactive acquisition workflow, or generated output as proof of redundancy. No further deletion is authorized by this proposal itself.

## Files deliberately retained

| Exact path(s) | Classification, current references and reason | Action / deletion risk |
| --- | --- | --- |
| `src/quant_research/backtest/buy_and_hold.py`, `src/quant_research/experiments/buy_hold_reporting.py`, `scripts/backtest_btc_buy_hold.py`, `tests/backtest/test_buy_and_hold.py` | Active Task 12D benchmark: CLI imports calculator/reporting; focused tests exercise accounting, Decimal reconciliation, browser interaction and PNG export | KEEP / high |
| `src/quant_research/data/development.py`, `src/quant_research/data/storage.py`, `src/quant_research/data/access.py`, `src/quant_research/experiments/runner.py`, `src/quant_research/experiments/descriptive_gate.py`, `scripts/run_experiment.py` | Active Task 12C Development policy, ordinary loaders and modular entry points. No per-experiment Development owner grant is needed | KEEP / critical |
| `src/quant_research/backtest/development.py` | Its older task name does not make it obsolete: the new Buy & Hold calculator imports `checked_candles` from it. Legacy experiment and equivalence tests also depend on it | KEEP / high |
| `src/quant_research/backtest/performance.py`, `scripts/backtest_btc_development.py` | Legacy performance/replay implementation still referenced by historical CLI and analytics/preservation tests | KEEP / high |
| `scripts/research_btc_momentum.py`, `scripts/research_btc_rolling_rank_reversal.py`, `scripts/research_btc_momentum_reliability.py` | Legacy entry points also supply paths, summaries, loader wrappers and inference primitives imported by other scripts/tests. The rolling-rank loader now delegates to the Task 12C shared loader | KEEP / high |
| `src/quant_research/data/local_csv.py`, `src/quant_research/data/local_publication.py`, `src/quant_research/data/development_archive.py`, `src/quant_research/data/development_sources.py`, `src/quant_research/data/development_publication.py` | Superseded acquisition/publication routes retain test, cross-module and published-provenance roles. Inactivity does not establish safe deletion | KEEP / high |
| `src/quant_research/experiments/development.py`, `configs/acceptance/close_sma96_sign_development.json`, `data/development/` | Original January grant, configuration and data remain reproducibility inputs. Task 12C keeps the explicit legacy path without making it a requirement for ordinary research | KEEP / critical |
| `data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv` | Ubuntu-local source for active Development research. Contains mixed periods; preserve unchanged and use timestamp-first Development access | KEEP / critical |
| `src/quant_research/research/periods.py`, `docs/research/task7b2a_fingerprints.json` and its eight listed files | Frozen periods, protocols, configuration and execution primitives | KEEP / critical |
| `src/quant_research/`, `tests/`, `configs/` (remaining files) | Shared Alpha, strategy, resampling, analytics, experiment, timing/leakage and preservation infrastructure. No equivalent-coverage proof justifies test deletion | KEEP / high |
| `docs/research/`, `docs/architecture/` | Protocols, approvals, source inventories and engineering/statistical evidence. Earlier inventories describe prior states, not disposable duplicates | KEEP / high |
| `reports/buy_and_hold/20261021T092607_938ed91dc5304c6d8dc73c813ec49041/` | Final Task 12D HTML, three 2400×1200 PNGs, metrics, ledger, reconciliation, full equity history and provenance | KEEP / critical |
| `reports/buy_and_hold/20261021T092203_7618ab071ba24bcab1eac0bd2b1f0233/` | Earlier sealed layout revision; preserve historical results despite the newer primary report | KEEP / high |
| `.cache/experiments/`, `.cache/reporting/`, `.cache/research/`, `.cache/task7b2b_development/`, `.cache/task8a_postmortem/`, `.cache/task8b_review/`, `.cache/task9a_preregistration/`, `.cache/task10g_b_provisioning/` | Generated but reproducibility-relevant source receipts, qualified checksums, research/postmortem outputs, browser evidence and failed/successful publications. No blanket `.cache/` deletion | KEEP / high |
| `.cache/reporting/task10h_browser_probe/probe.html` | Standalone probe has historical evidence value; no proof it is disposable | KEEP / medium |
| `.venv/`, `src/quant_research.egg-info/`, `pyproject.toml`, `README.md`, `AGENTS.md`, `.gitignore` | Working environment, installed-package metadata, documentation and repository instructions | KEEP / high |

## Preservation and regression results

- All eight Task 7 fingerprints matched before and after cleanup.
- Both sealed Buy & Hold report directories passed the existing `verify_run` validator. Primary report manifest SHA-256: `cb5b4912e035a8b23e0419c22e3b17f74636d69b62548d15086cb9d41bfd4dbd`. Earlier report: `ab5b494cc9904b050963146c4f5e3b6f511cf9b1615fbd69570f812a118f4836`.
- Access-policy source hashes still match both benchmark provenance records. Development remains OPEN for [2020-01-01,2025-01-01) UTC. Validation [2025-01-01,2026-01-01) and Final [2026-01-01,2026-07-01) remain separately LOCKED.
- Metadata-only inventory retains **3,016 files** under `data/`, `.cache/` and `reports/`; their path/device/inode/size/mtime/ctime digest was unchanged across regression testing. Market-data bodies were not opened or hashed. Report verification read existing derived artifacts only.
- Source/test/configuration/document hashes were unchanged through the regression run. Only this expressly requested maintenance proposal was edited afterward.
- **624 passed in 66.98 seconds**; measured subprocess wall time 68.54 seconds. Includes Buy & Hold accounting/browser exports, shared backtesting/analytics, Development loading/Alpha integration, OOS-boundary guards, immutable artifacts, import checks and experiment CLI tests. No historical benchmark or Alpha experiment was rerun.
- Initial selected-file command: **511 passed, 6 fixture-discovery setup errors** (`config_value` not found for CLI cases). Those six were not counted as passes. Collecting the complete experiments directory loaded its shared fixtures; the final command below passed without source/test changes.
- Tests disabled Python bytecode writes and pytest's cache provider, so removed caches were not recreated.

Final command:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider \
  tests/backtest tests/data/test_development_policy.py \
  tests/data/test_storage.py tests/data/test_access.py tests/analytics \
  tests/experiments tests/research/test_periods.py tests/test_import.py \
  -q --disable-warnings --tb=short
```

**Cleanup complete. No source, test, research-document or result deletion should proceed without a separate owner-approved list.**

# Task 10F - Configuration-Driven Experiments, Immutable Artifacts and Reporting

Completed 2026-10-14 (Asia/Taipei) in `/home/kerry/projects/quant-research`. Task 10F is complete. Task 10G has not started.

## Scope and inspected interfaces

All six Task 10B design documents and the Task 10C, 10D and 10E implementation reports were reviewed. Actual data access/resampling, Alpha/Strategy, BacktestSpec/BacktestResult and AnalyticsSpec/functions were inspected. Implementation adds orchestration and serialization around these unchanged components.

The requested reporting extension is additive. Plotly was checked first with importlib.util.find_spec in the existing WSL environment: **not installed**. No dependency was installed, packaging changed or alternate visualization library substituted.

The approved design lacks complete auditable contracts for round-trip metrics, Sortino and BTC benchmark returns; these are explicitly deferred below.

## Files created

Production and CLI:

- src/quant_research/experiments/__init__.py
- src/quant_research/experiments/config.py
- src/quant_research/experiments/artifacts.py
- src/quant_research/experiments/runner.py
- src/quant_research/experiments/reporting.py (requested optional extension)
- scripts/run_experiment.py

Acceptance configurations:

- configs/acceptance/close_sma96_sign_synthetic.json
- configs/acceptance/close_sma96_sign_development.json

Tests:

- tests/experiments/conftest.py
- tests/experiments/test_config.py
- tests/experiments/test_artifacts.py
- tests/experiments/test_runner.py
- tests/experiments/test_cli.py
- tests/experiments/test_import_boundaries.py
- tests/experiments/test_reporting.py

Documentation:

- docs/architecture/task10f_implementation_report.md (this report).

New immutable synthetic run directories are listed below. No pre-existing source, test, script, configuration, fingerprint manifest, architecture report or historical output was edited. The Windows IDE checkout was left untouched.

## Public APIs and configuration schema

### Configuration

`ExperimentConfig` owns finite canonical JSON bytes and a frozen DatasetSpec. Nested `to_dict()` access returns a fresh copy. `parse_config(str | bytes | dict)` parses values, not file paths. Duplicate JSON keys, nonfinite constants, missing/unknown keys and invalid types fail. Factories `build_alpha(config)` and `build_strategy(config)` use explicit maps, never import strings or dynamic class loading.

Current approved registry: CloseSmaAlpha(window=96), RollingReversalAlpha(N,W), and SignStrategy. Alpha identity and signal schedule are independent of strategy identity/rebalance schedule. Additional production strategies require a reviewed registry/code addition; no extra strategy was invented. A test-local replacement strategy verifies that the orchestrator does not couple alpha or accounting to SignStrategy.

Version 1 root fields are exactly:

| Field | Contract |
| --- | --- |
| schema_version | Integer 1, not bool |
| experiment_id | Lowercase identifier: letter followed by letters/digits/underscores, max 64 characters |
| mode | Explicit synthetic or development; must match input_kind and CLI mode |
| dataset | Exact existing DatasetSpec fields, with explicit UTC strings and half-open bounds |
| alpha | id, version, parameters, signal_minutes; exact known parameter keys |
| strategy | id, version, parameters, rebalance_minutes; sign parameters are empty |
| initial_equity | Finite positive real, not bool |
| cost_scenarios | Nonempty ordered list of unique id/fee_rate/slippage_bps objects |
| funding_mode | excluded or provided; provided schedule is independently supplied by application |
| terminal_policy | flatten_last_open |
| fill_policy | full; partial-fill configuration is not added in this experiment version |
| risk_policy | halt_on_nonpositive_mark |
| research | enabled, target, groups, inference |
| seed | Explicit nonnegative integer |
| output_root | Exactly .cache/experiments; config cannot choose another filesystem root |
| reporting | Exact boolean html flag |

Dataset keys are schema_version, instrument, market, base_minutes, start_inclusive, end_exclusive, input_kind, artifact_id, relative_path, manifest_relative_path and synthetic_fixture_id. Existing DatasetSpec validation enforces BTCUSDT Binance USD-M, 15-minute base, canonical file paths and Development-only historical periods.

Disabled research requires target=null, groups=[] and inference=null. Explicitly enabled research supports NextOpenCloseTarget(H), predeclared non-overlapping Regime intervals and optional explicit BootstrapSpec settings. No inference runs by default. The label/inference branch starts only after all scenario engine runs complete, and no labels enter a strategy.

Canonical serialization sorts JSON keys, normalizes dataset/regime UTC strings and financial scalars, uses finite JSON with a final LF, and preserves scenario order. No parameter grids, stop/take-profit options, optimization loop, policy permission fields or OOS unlock flags exist.

### Acceptance configuration constants

Both acceptance files select SMA96 + Sign, 15-minute signal/execution/rebalance, 100,000 USDT, full fills, terminal flatten, the approved halt rule, funding excluded and research disabled. Cost order and values:

| Scenario | Fee rate | Slippage bps |
| --- | --- | --- |
| primary | 0.0004 | 1 |
| zero_cost | 0 | 0 |
| fee_only | 0.0004 | 0 |
| higher_slip | 0.0004 | 2 |

The synthetic fixture uses invented 288 bars over [2020-01-01,2020-01-04) UTC, named close_sma96_v1 with seed 20261013. Its prices are an explicit deterministic trend/sine fixture with prior-close-based invented opens; volume uses a local seeded default_rng. These dates do not describe historical observations. CLI fixture generation is application-owned, allows only this named generator and 2..4096 bars, and never falls back to files or a network.

The Development configuration requests the fixed January 2020 dedicated artifact/manifest paths from Task 10B. It does not imply that input has been provisioned or that a dataset digest has been approved.

### Orchestration and CLI

`preflight(config, policy, mode, project_root)` revalidates configuration, mode agreement, output paths and independent exact policy approval before dataset access. **All Development execution remains unconditionally blocked in Task 10F**, even if a caller supplies a policy. No configuration or CLI option can bypass this gate.

`synthetic_policy(config)` constructs the known invented fixture grant; policy is not deserialized from JSON.

`run_experiment(config, policy, ...)` creates one fresh immutable run and executes each ordered scenario with a fresh strategy/account through the unchanged runner. It records source hashes/environment, checks all eight frozen fingerprints before data access, validates the synthetic source, resamples completed bars, computes causal signals, executes scenarios, calls unchanged analytics and writes audits. Source hashes are rechecked before success publication.

Provided funding requires an explicit independent event tuple before dataset IO; the existing FundingManifest can be supplied independently. No funding acquisition or historical event loader is added.

`ExperimentRun` returns run path/status/reporting status/config hash. `ExperimentFailure` identifies the failed stage and output path. Failed runs retain available provenance and metadata, using explicit unavailable source/dataset identity when their stage did not complete. Exception text containing market values is not copied into failure artifacts.

`scripts/run_experiment.py` is a thin main(argv) entry point. It requires --config and --mode, supports --validate-only, reads only explicit nonsymlink single-link JSON under the project configs root and limits configuration size to 64 KiB. It offers no policy override, historical unlock, arbitrary output root, downloader or import mechanism.

Linux exit codes: 0 success/valid synthetic schema, 1 experiment failure, 2 invalid arguments/schema/path/mode/approval, 3 blocked Development. The PowerShell/native wrapper surfaced the direct blocked command as exit 1; a Linux Python subprocess explicitly verified the CLI itself exits 3.

## Artifact layout and integrity model

`RunWriter.create(root, config_bytes, run_id=None)` creates a fresh directory exclusively and publishes config.json first. `write(name, bytes, scientific=True)` validates canonical relative paths and reserves manifest/marker names. Every named file is written once.

The writer uses an exclusive temporary file, fsync, atomic no-replace hard-link publication, staging-link removal and directory fsync. A racing target cannot be overwritten. Canonical absolute roots/parents, symlinks, hardlinked reader inputs and special files are rejected; O_NONBLOCK prevents FIFO reads from waiting. Linux local filesystem primitives are required.

`finalize(identity)` rehashes all staged publications, rejects untracked/symlink/special files, writes manifest.json and publishes COMPLETED containing its SHA-256 last. `fail(stage,type,reason)` publishes FAILED.json and seals the writer. Finalized/failed runs cannot be reused or resumed. A killed/interrupted run without COMPLETED is untrusted even if some individual files are fully written.

`verify_run(path, approved_root=...)` reads one exact child of an independently approved output root. It rejects failed/incomplete runs, validates the marker and manifest schema/digest, exact file list, per-file byte counts/hashes and regular-file integrity, then returns defensive `VerifiedRun` artifact bytes/manifest copies.

Typical finalized run:

~~~text
.cache/experiments/<UTC timestamp>_<unique token>/
  config.json
  provenance.json
  run_metadata.json
  signals.csv
  reporting.json
  dashboard_payload.json
  report.md
  report.html                  # only when supported Plotly rendering succeeds
  scenarios/<scenario>/
    decisions.csv
    orders.csv
    fills.csv
    funding.csv
    ledger.csv.gz
    daily.csv
    monthly.csv
    annual.csv
    metrics.json
    reconciliation.json
  research/...                 # only when explicitly enabled
  manifest.json
  COMPLETED
~~~

FAILED.json replaces trusted completion for failed runs. Immutable run metadata records computation status and planned completion status; the marker and verified manifest determine publication success, not an anticipatory status inside a staged JSON file.

Canonical CSV uses fixed DataFrame column order, UTC ISO timestamps, float64 .17g, true/false booleans, explicit missing fields and LF. Empty tables retain headers. Gzip uses fixed mtime=0. JSON unavailable numeric values become null; infinities fail publication.

The manifest marks scientific payloads explicitly. Provenance/run metadata may vary in run identity, environment and source identity; configuration, decisions, fills, ledger, metrics, audits and report payloads must match byte-for-byte for identical scientific inputs/source/environment.

This is application-level integrity/immutability, not signed storage, OS WORM, hostile-filesystem isolation or a general checkpoint/resume system.

## Optional reporting implementation

`build_dashboard_payload(results)` consumes completed, audited BacktestResult snapshots and calls the unchanged Task 10E analytics. `render_dashboard(payload)` lazily loads Plotly >=5.9 and returns `DashboardResult` with available/unavailable status, reason, HTML and dependency version. `render_verified_dashboard(VerifiedRun)` consumes verified dashboard artifact bytes without opening arbitrary input paths.

When available, Plotly HTML embeds its JavaScript bundle once, uses stable chart IDs and no CDN or other visualization library. Metrics include initial/final equity, net PnL, total/annualized return, annualized daily Sharpe/volatility, maximum drawdown, fees, slippage, funding, turnover, exposure and order/fill counts. None values display the existing explicit unavailable status.

Seven chart sections: equity, cumulative net PnL, completed-close drawdown, daily returns, monthly returns, same-path gross versus net, and fixed cost-scenario comparison. Initial capital is included in equity/drawdown. Same-path gross uses the existing stored gross equity definition and is explicitly distinguished from a separately resized zero-cost replay.

**Actual dependency status:** Plotly absent. Core CLI experiments completed, reporting.json records unavailable with reason, and no report.html was fabricated. Markdown and dashboard_payload.json are present. Tests use a controlled Plotly API stand-in for the supported rendering branch; actual installed-Plotly/browser rendering remains unverified. No alternative library or dependency installation was used.

### Deferred metric definitions

- Win Rate, Profit Factor and Average Holding Time: no complete round-trip reconstruction contract covering partial exits, reversals, trade boundaries, fees/slippage and funding allocation. Individual fills are not counted as completed trades.
- Sortino: no approved downside-return threshold, sampling denominator, annualization or zero-downside convention.
- BTC Buy & Hold: no approved entry/exit price timing, initial capital, instrument/funding treatment and transaction-cost assumptions.

No proxy or display-only calculation for these metrics was added, and existing analytics/frozen modules were not altered.

## Actual validation commands and results

Commands used the existing WSL environment with this prefix:

~~~powershell
wsl.exe -d Ubuntu -u kerry --cd /home/kerry/projects/quant-research --exec
~~~

Python 3.11.17; NumPy 2.4.6; pandas 3.0.6; pytest 9.1.1. Bytecode/pytest-cache writes disabled.

Initial new tests:

~~~sh
.venv/bin/python -B -m pytest tests/experiments -q -p no:cacheprovider --basetemp /tmp/quant-task10f-new
~~~

115 passed in 65.54s. No failures, skips or warnings.

Focused regression after source/failure-provenance refinements:

~~~sh
.venv/bin/python -B -m pytest tests/experiments tests/backtest/test_modular_runner.py tests/backtest/test_modular_equivalence.py tests/analytics tests/data/test_access.py tests/data/test_resampling.py -q -p no:cacheprovider --basetemp /tmp/quant-task10f-focused
~~~

423 passed in 111.13s. No failures, skips or warnings.

Final special-file/CLI/publication checks, after adding three final edge cases:

~~~sh
.venv/bin/python -B -m pytest tests/experiments/test_artifacts.py tests/experiments/test_cli.py -q -p no:cacheprovider --basetemp /tmp/quant-task10f-publication-final
~~~

44 passed in 4.22s. No failures, skips or warnings.

Complete final regression:

~~~sh
.venv/bin/python -B -m pytest -q -p no:cacheprovider --basetemp /tmp/quant-task10f-full
~~~

**1,273 passed in 123.33s**, no failures, skips or warnings. Includes all 1,139 pre-existing configured tests and 134 new Task 10F tests. No prior-stage results are presented as newly executed. Optional cache-local postmortem tests were not separately invoked.

Coverage includes exact/invalid schema, independently selected implementations/schedules, denied mode/OOS/approval/path before dataset IO, all four costs, atomic no-replace publication, exclusivity, staging changes, process exit/interrupt/failure, checksum/manifest tampering, symlink/hardlink/FIFO denial, source changes before finalization, exact deterministic science, CLI argument/exit handling, import-time IO/process/Plotly absence, unchanged reporting/engine/analytics outputs, metric/figure value equality, optional-dependency behavior, explicit research/bootstrap outputs and frozen preservation.

## Actual synthetic execution and reproducibility

Executed:

~~~sh
.venv/bin/python -B scripts/run_experiment.py --config configs/acceptance/close_sma96_sign_synthetic.json --mode synthetic
~~~

A preliminary successful run was created before the last special-file guard refinement:
`.cache/experiments/20261014T081031_c1f5994bc8b84cdfa025e754fac6095a/`.

The identical command ran twice after final code changes; both exited 0:

- `.cache/experiments/20261014T081434_06cb7b6836914bf5b13eee051941b916/`
- `.cache/experiments/20261014T081517_73570ec6cdcc4672a2cc4d4095406e29/`

Both final runs verify all checksums: **47 artifacts each, all 45 scientific payloads exactly equal**. Source hashes and dataset identity also match between the final runs. Different run IDs/metadata are expected.

Canonical configuration SHA-256:
`aca8f343e12560c284e4b052108aadb346aa3fdba82e4036e7d4fca6a3250490`

Invented dataset identity:
`470395dcbf28254603f262eceac5e1c6fd893326dc554d47fec07a239eb2678a`

Git SHA: null, with explicit unavailable reason. Plotly dependency version: null.

Actual invented-fixture results (USDT; all scenarios completed, funding excluded/posted zero):

| Scenario | Final equity | Net PnL | Fees | Slippage | Orders/fills |
| --- | --- | --- | --- | --- | --- |
| primary | 106832.165662 | 6832.165662 | 248.575794 | 62.144020 | 106 |
| zero_cost | 107154.102240 | 7154.102240 | 0.000000 | 0.000000 | 78 |
| fee_only | 106896.518395 | 6896.518395 | 248.610293 | 0.000000 | 85 |
| higher_slip | 106767.830251 | 6767.830251 | 248.541288 | 124.270930 | 94 |

These are software-fixture outcomes, not historical performance, profitability evidence or parameter selection. Order counts can differ because costs alter engine sizing and exact quantity changes; no trading epsilon was introduced.

Executed the Development precheck only:

~~~sh
.venv/bin/python -B scripts/run_experiment.py --config configs/acceptance/close_sma96_sign_development.json --mode development --validate-only
~~~

Result: **BLOCKED**, Linux exit 3. A Python subprocess captured returncode/stdout/stderr to confirm the Linux code independently of the PowerShell wrapper. No historical input was opened or provisioned.

## Preservation and OOS isolation evidence

Before implementation and after the full suite, **all eight frozen SHA-256 entries match**. The manifest and expected hashes were never changed. Final verification read only the listed source/protocol/configuration files:

~~~python
from pathlib import Path
import hashlib, json
root = Path("/home/kerry/projects/quant-research")
frozen = json.loads((root / "docs/research/task7b2a_fingerprints.json").read_text())["files"]
for name, expected in frozen.items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected
~~~

A session-retained baseline confirms **101/101 pre-existing .py/.md/.json source/test/script/document hashes unchanged**. The retained Task 10A inventory also confirms **68/68 sizes and nanosecond modification timestamps unchanged**. Historical output directories were not opened or hashed.

The experiment runner checks frozen hashes before dataset access and source hashes again before finalization. Tests verify Development/OOS mode requests, missing policy approval, mode disagreement, unsafe output roots and funding omissions fail before dataset access. CLI config reads are restricted to explicit approved config files; synthetic fixtures have no market loader/network fallback. Reporting is downstream of completed execution and cannot alter decisions or account state.

No historical BTC observations, Validation or Final OOS input, original mixed archive, saved market ledger or legacy experiment artifact was read. Only newly created synthetic outputs were verified. No market download/provisioning, historical replay, old experiment rerun, Alpha optimization, Git mutation, dependency installation or Binance execution was performed.

## Known limitations and readiness for Task 10G

- Historical execution is deliberately disabled throughout Task 10F. Task 10G requires a separate explicit instruction and reviewed Development provisioning/execution authorization; this task did not implement that gate transition or provision data.
- Installed-Plotly/browser rendering cannot be verified in the current environment. Core completion works without it, and supported rendering behavior is unit-tested through a stand-in. No HTML dashboard is claimed to have been produced.
- Registry v1 has two approved alphas and one production strategy. No arbitrary runtime plugin/class discovery is supported.
- CLI fixture generation is deliberately bounded and named. Other synthetic inputs are supplied through an independent application-owned DataAccessPolicy.
- Experiment configuration exposes full fills only. Existing lower-level synthetic partial-fill support is unchanged and remains covered by regression tests.
- Output publication requires local Linux no-follow/hard-link/fsync primitives, one writer and a trusted application root. It is not WORM, signed provenance, a hostile-filesystem sandbox or a general resume mechanism. An abrupt process/storage failure can leave incomplete files, which readers reject without a valid COMPLETED marker.
- Source/data/config hashes and environment versions are recorded; stronger dependency locking and Git workflow remain separate decisions. No Git SHA is invented.
- Deterministic comparisons apply to identical source/input/environment. Cross-platform canonical compression/numerical equivalence is not claimed.
- Unavailable metrics and account-halt states remain explicit; deferred round-trip/Sortino/benchmark contracts are unresolved.
- Task 9A remains NOT READY TO FREEZE; no economic viability or deployment claim follows from engineering fixture results.

**Ready for separately authorized Task 10G engineering acceptance.** Configuration-driven synthetic runs, immutable artifacts, integrity readers, CLI and optional reporting boundary pass verification. Historical smoke and actual Plotly rendering retain the limitations above. Stop after Task 10F.

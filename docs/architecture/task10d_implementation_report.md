# Task 10D — Modular Alpha, Strategy and Research Contracts

Completed 2026-10-14 (Asia/Taipei) in `/home/kerry/projects/quant-research`, using the existing WSL Ubuntu environment. Task 10D is complete. Task 10E has not started.

## Scope and repository resolution

The IDE's Windows checkout `C:\codex-quant\quant-research` lacked all six Task 10B documents and Task 10C components. The repository specified in the handoff existed in WSL and contained them. Implementation and tests used that WSL repository; the Windows checkout was left untouched.

All six Task 10B design documents and the Task 10C implementation report were read, and the actual data/access.py, data/resampling.py, frozen research primitives, legacy summary/bootstrap helpers and execution/accounting interfaces were inspected. No redesign, historical replay or earlier-task implementation was performed.

Existing environment: Python 3.11.17, NumPy 2.4.6, pandas 3.0.6, pytest 9.1.1. No dependencies were installed or packaging changed.

## Files created

Production modules (nine):

- src/quant_research/alphas/__init__.py
- src/quant_research/alphas/base.py
- src/quant_research/alphas/close_sma.py
- src/quant_research/alphas/rolling_reversal.py
- src/quant_research/strategies/__init__.py
- src/quant_research/strategies/base.py
- src/quant_research/strategies/sign.py
- src/quant_research/research/evaluation.py
- src/quant_research/research/inference.py

Tests and support (ten):

- tests/conftest.py: Task 10D named synthetic factories only.
- tests/alphas/__init__.py
- tests/alphas/test_contracts.py
- tests/alphas/test_close_sma.py
- tests/alphas/test_rolling_reversal_adapter.py
- tests/strategies/__init__.py
- tests/strategies/test_contracts.py
- tests/strategies/test_sign.py
- tests/research/test_modular_evaluation.py
- tests/research/test_modular_inference.py

Documentation:

- docs/architecture/task10d_implementation_report.md (this report).

No pre-existing production module, script, test, protocol, configuration, fingerprint manifest or historical artifact was edited. Namespace modules contain docstrings only.

## Public APIs and behavior

### Alpha

`AlphaSpec` is a frozen versioned specification with independently chosen alpha identity, signal frequency, copied JSON parameters, required-observation count, warmup count and fail-on-computation-missing policy.

`Alpha` is a runtime-checkable structural protocol exposing `spec` and `compute(completed: ValidatedBars) -> SignalFrame`. No strategy, account, execution or target is passed to compute.

`SignalFrame` owns a validated defensive frame copy. It retains AlphaSpec, DatasetSpec, source identity, instrument/base frequency and schema version. `validate_signals` checks the exact columns, ordered contiguous completed-bar calendar, bounds, stable IDs, close/availability equality, finite valid values and NaN unavailable values. `latest(as_of)` returns a frozen scalar `SignalObservation`, including an explicit unavailable record instead of silently reusing an older valid record. Parameters, frames and observations do not expose shared writable views.

Stable signal IDs include alpha ID/version/parameters, signal frequency, instrument, source artifact ID and signal-bar open. The full source content identity is retained separately and checked for research joins. IDs therefore remain stable through causal prefixes; a changed full-source hash does not rename earlier interval signals.

`CloseSmaAlpha(window=96, signal_minutes=15)` computes close/current trailing 96-bar arithmetic mean minus one. Other window sizes are rejected for this fixed acceptance alpha. Rows 0–94 are warmup; index 95 is first valid. Constant positive closes produce exact zero. No expanding windows, pre-period history or trading epsilon is used.

`RollingReversalAlpha(N, W, signal_minutes=15)` imports unchanged `trailing_momentum` and `rolling_rank_reversal_alpha`. N is the trailing close lag; W is the number of previous valid momentum observations at the supplied signal frequency, excluding the current observation. Required observations are N+W+1, with first valid row N+W. Synthetic N=16/W=8640 equivalence is included.

Both implementations require ValidatedBars at the configured signal frequency and fail on unexpected post-warmup missing/nonfinite outputs.

### Strategy

`AccountView` is a frozen snapshot of actual quantity, entry price, cash, completed mark/equity, cumulative fees/slippage/funding and halted status. It performs no accounting or fill assumption.

`CompletedBaseBar` is a frozen canonical 15-minute completed candle. `StrategyContext` contains only decision time, an eligible scalar signal/status, AccountView, an optional already completed base bar and explicit schedule/instrument/schema metadata. Future signals, unfinished bars and mismatched statuses/frequencies fail. Neither labels nor next-open prices are fields.

`StrategyDecision` distinguishes `no_action/weight=None` from `target_weight/weight=0`; weights must be finite in [-1,1]. It retains decision time, source identity and source availability, reason and state version. Other order intentions are rejected.

`Strategy` is a structural initialize/on_rebalance protocol with strategy-specific state. `SignStrategy` uses frozen `SignState` to audit last seen signal and last desired weight. Positive/negative/exact-zero valid values request +1/-1/0. Absent, warmup or unavailable signals request no action. Halted snapshots also request no action. State never asserts inventory or successful execution. A newly missing record prevents reuse of its predecessor; a slower still-valid signal may be reused at subsequent rebalances with original identity/availability.

Synthetic tests combine each alpha with SignStrategy and a test-local AlwaysFlatStrategy, establishing all four independent combinations without adding another production strategy.

### Research

`ForwardTarget` is a research-only structural protocol. `NextOpenCloseTarget(H)` requires a positive integer H in 15-minute base bars. It validates the complete authorized base and matching source identity/spec, then reuses unchanged `tradable_forward_return`.

For signal availability a, entry_at=a and exit_at=a+H*15m. The label uses the base open at a and the close of the bar opening at a+(H-1)*15m. A coarse signal maps to its last completed constituent before a; H never counts coarse bars. A last in-period bar's close may support a target ending exactly at period_end. Unsupported tails remain NaN with `unsupported_tail`; no extra observations are requested.

`TargetFrame` retains exact signal IDs, entry/exit availability times, target identity/H, metadata, statuses and defensive ownership. Evaluation rejects source/alpha metadata mismatches and joins one-to-one by signal ID, revalidating timing.

`Regime` describes optional caller-predeclared non-overlapping UTC half-open intervals inside the source period. `evaluate(signals, targets, groups=()) -> EvaluationResult` returns copied paired observations and full/annual/optional-regime diagnostics. It includes every source calendar year even with no eligible pairs, explicit warmup/missing/tail/unpaired counts and internal-year target-crossing counts. Annual assignment uses signal_bar_open.

Pearson, tied-average-rank Spearman, directional hit rate, sign-conditioned ordinary means and value-based five-bin qcut definitions preserve the legacy helpers. Quantile membership is fixed on the full paired sample and retained in annual/regime subsets; it is retrospective, never a strategy filter. Decimal outputs remain decimal; explicitly named bps distributions/spreads reuse unchanged distribution_pair, including tail/trim disclosure floors. Empty/constant/duplicate-edge cases remain explicitly unavailable.

### Explicit inference

`BootstrapSpec(B, seed, block_length, ...)` requires explicit replications, seed and block length. Only noncircular blocks with replacement, final-block truncation and linear percentile intervals are supported.

`bootstrap_correlations(pairs, spec) -> BootstrapResult` accepts exactly timestamp/alpha/target columns selected by the caller, with strict chronological unique UTC times and finite real paired values. Every call resets NumPy default_rng. The same indices select both columns; ties are reranked for each resampled multiset.

The sampler, centered weighted Pearson and frequency-weighted rank arithmetic were minimally ported from scripts/research_btc_momentum_reliability.py, with source-origin notes. Production modules never import scripts or orchestration.

Results disclose copied Pearson/Spearman draws, percentile intervals, draw count, invalid count/reason, convention, conditional scope and schema. An undefined draw raises `UndefinedBootstrapDraw(ValueError)` with failing draw index, attempted count and reason. No partial CI, draw discard, retry or alternate invalid policy is permitted. Evaluation runs no inference automatically.

## Design concretizations and deviations

- Public metadata follows completed Task 10C: DatasetSpec and AlphaSpec carry instrument/source-period/frequency information rather than duplicating every field in each result.
- Scalar frozen SignalObservation and CompletedBaseBar make the context's ownership/timing requirements concrete. StrategyDecision also carries source_signal_available_at for explicit provenance.
- Stable ID generation uses artifact identity plus interval/alpha configuration, while full-content identity is independently retained and enforced for research alignment.
- ForwardTarget's compute returns TargetFrame; Regime, EvaluationResult, BootstrapResult and UndefinedBootstrapDraw make previously descriptive result/error contracts explicit.
- CloseSmaAlpha is restricted to the approved exact window 96; configurable signal frequencies remain supported.
- Minimal tests/conftest.py factories and two test-package markers supplement the seven catalog test files. Markers were necessary because pytest's default import mode otherwise conflates the two prescribed test_contracts.py basenames.
- Bootstrap returns immediately on an invalid draw with failure metadata. Successful draw arithmetic remains bit-for-bit equal to the legacy implementation. No invalid draws are removed.
- No later-task runner, analytics, configuration registry, experiment artifacts, visualization or execution integration was introduced.
- No behavioral relaxation of causality, frozen-source preservation, OOS isolation, zero/no-action semantics or statistical definitions was needed.

## Actual validation commands and results

All commands used the existing environment in the WSL repository. PowerShell invocation prefix:

~~~powershell
wsl.exe -d Ubuntu -u kerry --cd /home/kerry/projects/quant-research --exec
~~~

Bytecode and pytest cache writes were disabled. Synthetic pytest artifacts were directed to task-specific /tmp directories.

### Initial collection and development checks

Initial absolute-path invocation:

~~~sh
.venv/bin/python -B -m pytest /home/kerry/projects/quant-research/tests/alphas /home/kerry/projects/quant-research/tests/strategies /home/kerry/projects/quant-research/tests/research/test_modular_evaluation.py /home/kerry/projects/quant-research/tests/research/test_modular_inference.py -q -p no:cacheprovider --basetemp /tmp/quant-task10d-initial
~~~

Collection stopped with one import-file-mismatch error in 0.47s because both prescribed contract files had the same basename. The two added package markers fixed collection. An invalid-frequency test fixture was corrected from 45 (which divides 1440 and is supported) to 75 (unsupported); production interval rules were not changed.

~~~sh
.venv/bin/python -B -m pytest tests/alphas tests/strategies tests/research/test_modular_evaluation.py tests/research/test_modular_inference.py -q -p no:cacheprovider --basetemp /tmp/quant-task10d-new
~~~

194 passed, six warnings in 17.16s. Warnings were pandas chained-assignment warnings in mutation tests. Tests now mutate a named returned copy; explicit copy mutation and preservation checks still run.

### Final new tests

~~~sh
.venv/bin/python -B -m pytest tests/alphas tests/strategies tests/research/test_modular_evaluation.py tests/research/test_modular_inference.py -q -p no:cacheprovider --basetemp /tmp/quant-task10d-new-final
~~~

**205 passed in 16.29s**, no warnings, failures or skips.

### Focused regression suite

~~~sh
.venv/bin/python -B -m pytest tests/alphas tests/strategies tests/research tests/data/test_access.py tests/data/test_resampling.py tests/backtest/test_frozen_config.py -q -p no:cacheprovider --basetemp /tmp/quant-task10d-focused
~~~

**770 passed in 57.90s**, no warnings, failures or skips.

### Complete configured suite

~~~sh
.venv/bin/python -B -m pytest -q -p no:cacheprovider --basetemp /tmp/quant-task10d-full
~~~

**973 passed in 57.72s**, no warnings, failures or skips. This is the 768 pre-existing configured tests plus 205 new tests; these results were freshly executed during Task 10D. Optional cache-local postmortem tests were not separately invoked. Prior Task 10C results are not being presented as new runs.

Coverage includes independent SMA window sums and the hand calculation 96/48.5-1, exact zero/tiny-sign behavior, warmup, causal prefixes and future-only perturbations across 15m/1h/4h/1d, irrelevant OHLCV changes, exact primitive equality/masks, source IDs and completion timestamps, strategy replaceability, readonly context, actual-versus-desired state, missing-signal invalidation/reuse, label exclusion, 15m/coarse target timing/tails, identity joins, calendar groups, global quintile conditioning, ties/constants/unavailable diagnostics, draw-by-draw exact legacy RNG/arithmetic equality, independently expanded-sample correlations, invalid-draw failure, defensive copies and fail-closed invalid inputs.

## Frozen fingerprints and legacy preservation

All eight entries matched before implementation and after the complete suite. Expected digests and the manifest were never changed:

| Frozen path | Final SHA-256 |
| --- | --- |
| docs/research/task7b2a_backtest_protocol.md | 2ed8c1ed99a2e0c158a07399bbfa9a6bb2232cdde6b8c73362bfc9a0b8a6619d |
| docs/research/task7b2a_config.json | 12dd75c63eba9051e868b3473219e989db3a3abad9592a7bea5650f42bf6f2f2 |
| src/quant_research/backtest/config.py | 6f13c87449ee633478ed66176f394bb7bc8d45e239eef867ebf5b144c3953c91 |
| src/quant_research/backtest/execution.py | 5d27aa220abaa1379443033c731ee29e68446c05103945f70072e9d93c23def5 |
| src/quant_research/backtest/ledger.py | b2436c643b423df99b958107d5a6a99469932cfe3e6c9646e82d64b0f6e3539a |
| src/quant_research/research/features.py | 026dc100dea8c68914a2429894cee8cdaa7710dec4111ea931528a3af08adf22 |
| src/quant_research/research/periods.py | fba583bf704e69d9b54dc4f0419e9f3c93c64bb98b6a3fd574783af3881cb4c8 |
| src/quant_research/research/rolling_rank.py | 3c41930325c5378f69a617703e2c989c4f66bb4d30c03b72d51f374dc194f7b8 |

The exact source/document-only fingerprint command was run through the same existing Python environment:

~~~python
from pathlib import Path
import hashlib, json
root = Path("/home/kerry/projects/quant-research")
manifest = json.loads((root / "docs/research/task7b2a_fingerprints.json").read_text())
for name, expected in manifest["files"].items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
~~~

All 57 Python and 11 documentation/configuration files in task10a_inventory.json retain their recorded byte sizes and nanosecond modification timestamps: **68/68 unchanged**. This is metadata evidence, not a whole-repository content-hash claim. An additional transient /tmp source-digest snapshot was unavailable at final lookup; final preservation verification instead used the retained authoritative eight-file hash manifest and 68-file inventory metadata. No historical outputs were opened or hashed for verification.

## OOS and historical-data isolation

All new fixtures are invented in-memory OHLCV or explicit synthetic signal pairs. New production modules contain no filesystem, network, data-loader invocation, discovery, download or period-unlock operation. A test forbids builtins.open, Path.open, socket.connect, load_dataset, load_ohlcv and pandas.read_csv while exercising alpha, target, evaluation, inference and strategy computations. It passes.

The focused/full suites also exercise unchanged Task 10C denial-before-open, timestamp-first sentinel, source/calendar and Development policy tests. Unsupported forward tails remain explicit missing labels, never requests for future bars. A matching source identity and exact source period are mandatory.

No historical BTC observations, raw market CSV, saved market ledger, Validation or Final OOS input was read. No historical backtest, data download, provisioning, old experiment rerun, optimization, artifact regeneration, Git initialization/history change/commit/push or dependency installation occurred. Forward labels never enter StrategyContext, and tests verify that modifying returned research results cannot alter strategy decisions.

## Limitations and readiness for Task 10E

- These are batch contracts and synthetic engineering results, not economic significance, profitability, historical equivalence or exchange execution evidence. Task 9A remains NOT READY TO FREEZE.
- Scope remains one BTCUSDT linear perpetual, one USDT account and a 15-minute base. Supported signal/rebalance durations are multiples of 15 dividing a UTC day. Arbitrary calendars, multi-asset execution and streaming state are unsupported.
- Frozen snapshots/defensive copies protect ordinary ownership boundaries, not malicious Python or direct mutation of private attributes. Generic strategy implementers remain responsible for immutable private state and correct use of completed information.
- A caller must provide completed ValidatedBars and already authorized data. These pure contracts do not grant file access or certify an external data provider's completion attestation.
- Regimes must be predeclared by the caller; software can check names, bounds and overlap but cannot prove they were chosen before outcome inspection. Global qcut groups are explicitly retrospective.
- Bootstrap scope is paired Pearson/Spearman with explicit settings. No block-length calibration, stationarity guarantee, ESS, multiple-testing adjustment, economic spread inference or profitability claim is made. Undefined resamples fail the entire requested inference.
- Pandas floating-point summation may differ from independent window sums within the approved rtol=1e-12/atol=1e-14 diagnostic tolerance. Sign decisions have no epsilon, and all tested exact-zero/sign masks pass. Cross-platform equivalence is not claimed.
- Forward targets are gross research returns, without fees, slippage or funding; they are not realized strategy performance.
- No engine bridge, rebalance clock, ledger, terminal execution, cost/funding accounting, performance analytics, configuration-driven run or report visualization is part of Task 10D. Those remain assigned to later tasks.
- Historical provisioning and smoke execution remain separately gated.

**Ready for separately authorized Task 10E implementation.** The Alpha/Strategy/Research interfaces have passed synthetic and existing regressions, including preservation and isolation checks. The next task can map AccountView to unchanged SyntheticEngine Account fields and adapt StrategyDecision with separate original-signal and fresh-rebalance provenance, as prescribed by Task 10B. No Task 10E–10G implementation paths were created. Stop after Task 10D.

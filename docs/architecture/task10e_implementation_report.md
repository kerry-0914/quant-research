# Task 10E - Modular Backtest Runner and Generic Analytics

Completed 2026-10-14 (Asia/Taipei) in `/home/kerry/projects/quant-research`, using the existing WSL Ubuntu environment. Task 10E is complete. Task 10F has not started.

## Scope and inspected specifications

All six Task 10B architecture documents and the completed Task 10C and 10D implementation reports were reviewed. Actual data/access.py, data/resampling.py, alphas/base.py, strategies/base.py, strategies/sign.py, backtest/execution.py, backtest/ledger.py, backtest/development.py and backtest/performance.py were inspected.

The implementation is additive. The unchanged SyntheticEngine owns sizing, orders, fill prices, fee charging, cost basis, realized PnL, cash and funding. New reference-movement and virtual-cash calculations are independent audit evidence; none feeds execution.

The Windows IDE checkout was left untouched. No historical data, saved market ledger or OOS observations were read.

Environment: Python 3.11.17; NumPy 2.4.6; pandas 3.0.6; pytest 9.1.1. No dependencies were installed or packaging changed.

## Files created

Production:

- src/quant_research/backtest/runner.py
- src/quant_research/analytics/__init__.py
- src/quant_research/analytics/performance.py

Tests:

- tests/backtest/test_modular_runner.py
- tests/backtest/test_modular_equivalence.py
- tests/analytics/test_performance.py

Documentation:

- docs/architecture/task10e_implementation_report.md (this report).

No pre-existing source, test, script, architecture document, protocol, configuration, fingerprint manifest or historical output was edited. No additional namespace or later-task scaffolding was created.

## APIs implemented

### BacktestSpec and funding contracts

`BacktestSpec(initial_equity, fee_rate, slippage_bps, ...)` is a frozen, versioned specification. It requires positive explicit capital, nonnegative fees, slippage in [0,10000), BTCUSDT, 15-minute execution, independent signal/rebalance periods that are positive multiples of 15 dividing a UTC day, flatten_last_open and halt_on_nonpositive_mark.

Fill policy is either full or an immutable synthetic_fractions tuple with one fraction per base open, each in [0,1]. Synthetic partial outcomes are cancelled remainders, not liquidity estimates or retries. Development inputs reject partial-fill policy.

Funding mode is excluded or provided. Excluded rejects events. Provided requires an explicitly supplied tuple, including an explicitly empty synthetic schedule. Events require unique IDs, chronological order, permitted timestamps and exact 15-minute open boundaries. Multiple uniquely identified events at the same open retain caller order.

`FundingManifest` makes the approved provided-historical funding gate concrete: immutable UTC coverage, instrument/schema, event count, canonical event-schedule SHA-256 and independent approval reference. `funding_events_sha256(events)` hashes only the explicit in-memory event schedule. Neither opens a source file. Development-provided funding requires matching complete-period manifest coverage/count/digest; Development bars must also carry access_verified=true from authorized data access. These attestations are application-owned, not a security sandbox or permission granted by an experiment JSON.

### run_backtest

`run_backtest(base, signals, strategy, spec, funding_events=None) -> BacktestResult` validates complete source coverage and source/frequency alignment, then creates a fresh engine and strategy state. All complete signal intervals must have records; unavailable values remain explicit statuses. Partial leading/trailing coarse groups need no fabricated records.

At every base open:

1. The previous bar has already been valued at its completed close, before this boundary's funding.
2. Only signal records with available_at <= this open are published; a newly missing/warmup record invalidates previous valid reuse.
3. At eligible UTC-midnight-anchored rebalances, the strategy receives a scalar eligible signal and the actual engine account at its prior completed mark, plus the prior completed candle.
4. Each new engine-facing decision is stamped with decision_bar_open = decision_at - 15m. Original source signal ID, bar open and availability remain separate.
5. A newly observed nonpositive open can veto the causal requested intention. Boundary funding and fills execute through unchanged engine.open, with funding using prior holdings.
6. Actual quantities, orders, fills, cancelled remainders and postings are retained.
7. Current-bar close valuation is recorded only after that bar completes. A nonpositive close latches the runner halt before the next boundary.

The first boundary records no action without invoking the strategy: no prior completed bar/positive completed mark exists for AccountView. No initial price or invented historical mark is passed to a strategy.

An hourly signal available at 01:00 is unavailable at 00:45. Rebalances at 01:00/01:15/01:30/01:45 may retain its unchanged source identity while receiving fresh engine decision timestamps. With 15-minute signals/hourly rebalancing, intermediate opens still mark holdings and post funding but issue no strategy intention.

Terminal flattening is a calendar-known last-open target of zero, independent of rebalance/signal schedules, with ordinary fees/slippage. A runner halt suppresses it. Synthetic partial/zero terminal fills may leave actual residual quantity, which is retained explicitly.

Runner halt latches on unfunded open, funded pre-fill, post-fill or completed-close nonpositive equity. It never resets after recovery, fabricates liquidation or discards residual exposure. Engine and runner halt flags are separate. Funding and valuation continue on residual inventory after a halt. A strategy request produced before the current open/funding reveals insolvency is retained for audit and suppressed for execution; no further callbacks/intents run after the halt is known.

### BacktestResult

Frozen versioned result contains:

- Copied SignalFrame and original source identity/spec.
- Frozen final engine Account and exact immutable engine LedgerRow tuple.
- Defensive-copy decision, order, fill, funding and flat completed-close ledger tables.
- Copied reconciliation audits and scenario metadata.

Decision records distinguish strategy request, effective intention, source provenance, schedule/terminal boundary and halt suppression. Ledger records include open/funded/post-fill/close equities, actual and desired quantities, desired/actual weights, cash/basis/PnL, cumulative and per-bar costs/funding, cancellations, executed notional/turnover, long/short reference movement and cost/funding allocation, valuation times and both halt states.

Empty order/fill/funding tables retain their column headers. No file output, artifacts, configuration parser or experiment orchestration is implemented here.

### AnalyticsSpec and analytics functions

`AnalyticsSpec(initial_equity, period_start, period_end, ...)` requires explicit positive capital and complete UTC period metadata. Capital must equal the ledger's actual initial-equity column. The supported convention is 15-minute BTCUSDT, 365-day annualization and zero risk-free benchmark; tail fractions, quantiles and funding label are explicit immutable settings. Unsupported metadata, nonfinite values, calendars and funding assumptions fail.

Public functions:

- `calendar_returns(ledger, spec, frequency="day")`: day/month/year boundary equity ratios, grouped by UTC bar-open calendar date. Full source coverage includes all flat/warmup dates. Returns and explicit status columns remain unavailable from the first bucket containing any nonpositive open/funded/post-fill/close equity onward.
- `drawdown(ledger, spec)`: initial equity included; completed-close valuations; earliest deepest trough, latest preceding equal peak and first subsequent recovery. Unrecovered duration ends at declared period end. Dollar equity and uncapped drawdown remain available during insolvency.
- `performance_metrics(ledger, spec)`: initial/final equity, net PnL, same-path gross final equity/PnL including supplied funding, reference-price PnL excluding funding, fees/slippage/funding, total return, annualized return, daily Sharpe/volatility, daily moments/linear quantiles and worst ceil(p*n) tail means with the required n >= 1/p floors.
- `execution_metrics(ledger, spec)`: order/nonzero-fill counts, filled notionals, one-way filled-notional/positive-pre-fill-equity turnover, all-calendar-day average turnover, costs/funding, cancellations, exposure at engine open marks, actual long/short/flat time fractions, reversals and terminal residual.
- `reconcile(ledger, spec)`: independent every-row inventory/cash/basis/equity, open/funded/close timing, cumulative costs/funding, reference movement, virtual shadow-equity, turnover/exposure ratios, side allocations and terminal/aggregate identities.

Daily Sharpe is arithmetic daily return mean/sample std(ddof=1) * sqrt(365). Volatility is sample daily std * sqrt(365). Annualized return is (final/initial)^(365/elapsed_days)-1, evaluated using log/expm1; numerical overflow has an explicit unavailable status. Sharpe is unavailable with fewer than two daily returns or zero variance. Any insolvency makes whole-window return/Sharpe/annualized-return summaries unavailable, even after equity recovers; raw PnL/equity/drawdown evidence is retained. Exposure summaries also avoid selecting a surviving positive-equity subset.

Unavailable aggregate metrics use None and explicit statuses, suitable for strict JSON. Calendar missing returns remain NaN with status columns. No win rate, profit factor, holding-time, round-trip reconstruction, Sortino or benchmark contract was silently added.

## Contract clarifications

- AccountView's required positive completed mark makes an initial-boundary strategy callback inappropriate. The initial event is flat/no-action, and callbacks begin only once completed information exists. This was identified before coding; no frozen interface needed modification.
- funding_events defaults to None to distinguish omitted provided funding from an explicitly empty provided schedule. Excluded None means no events.
- FundingManifest and its canonical in-memory event digest concretize the documented historical funding-manifest gate without data IO or Task 10F infrastructure.
- Independent open-risk veto occurs after causal strategy evaluation; its current price is never supplied to StrategyContext. Both raw requested and effective/suppressed intentions are recorded.
- terminal_override marks the calendar terminal boundary; effective kind/weight, halt suppression, actual fill and remaining quantity determine whether flattening executed. It is not evidence of a full fill.
- Exposure summary uses the engine's actual weight at open; close_weight is retained separately and audited. Drawdown uses the approved completed-close path, rather than claiming an intrabar worst-equity calculation.
- Generic analytics consume a flat ledger and explicit AnalyticsSpec; they do not import frozen configuration or legacy performance code. Metadata/calendars/initial capital and known funding assumptions are checked.
- No behavioral relaxation of fees, next-open timing, OOS isolation, zero/no-action distinctions, halt persistence or reconciliation tolerances was needed.

## Actual test commands and results

All pytest commands ran through the existing WSL environment, with bytecode and pytest-cache writes disabled:

~~~powershell
wsl.exe -d Ubuntu -u kerry --cd /home/kerry/projects/quant-research --exec
~~~

### Initial new tests

~~~sh
.venv/bin/python -B -m pytest tests/backtest/test_modular_runner.py tests/backtest/test_modular_equivalence.py tests/analytics/test_performance.py -q -p no:cacheprovider --basetemp /tmp/quant-task10e-new
~~~

136 passed, 1 failed in 16.50s. The failing tampering test expected ArithmeticError after introducing nonzero funding into a funding-excluded ledger. The schema guard correctly raised ValueError earlier. The fixture was changed to explicitly provided empty synthetic funding, so the altered posting reaches the intended accounting-identity check. No production check or tolerance was relaxed.

### Refined new tests

~~~sh
.venv/bin/python -B -m pytest tests/backtest/test_modular_runner.py tests/backtest/test_modular_equivalence.py tests/analytics/test_performance.py -q -p no:cacheprovider --basetemp /tmp/quant-task10e-new-refined
~~~

157 passed in 20.28s. Subsequent metadata/ratio/import/IO tests increased new coverage to 166 tests; all are included in the final focused and full runs.

### Final focused suite

~~~sh
.venv/bin/python -B -m pytest tests/backtest tests/analytics tests/strategies tests/alphas tests/data/test_access.py tests/data/test_resampling.py -q -p no:cacheprovider --basetemp /tmp/quant-task10e-focused
~~~

**508 passed in 44.76s**, no failures, skips or warnings.

### Complete regression suite

~~~sh
.venv/bin/python -B -m pytest -q -p no:cacheprovider --basetemp /tmp/quant-task10e-full
~~~

**1,139 passed in 121.27s**, no failures, skips or warnings. This includes all 973 pre-existing configured tests plus 166 new Task 10E tests. These are newly executed Task 10E results; retained Task 10D results are reference history only. Optional cache-local postmortem tests were not separately invoked.

## Synthetic engine and legacy equivalence

- Exact engine-event comparisons cover 27 settings: capital 1,000/100,000/250,000; fill fraction 0/0.25/1; signal/rebalance combinations 15m/15m, 1h/15m and 15m/1h. Each uses 17 invented bars and explicit funding at two opens.
- The test independently reconstructs fresh engine-facing decisions from the eligible signal and schedule, then calls the unchanged SyntheticEngine directly. Every LedgerRow, nested order/fill/posting, funded sizing result, final Account and close valuation compares exactly.
- Eligible unchanged development.replay comparison uses 40 invented bars with explicit NaN/zero/long/short/fractional targets and four fixed fee/slippage settings. Status and fill masks/timestamps agree; accounting/quantity/PnL/cost fields use approved rtol=1e-12/atol=1e-8.
- Legacy calendar/Sharpe/drawdown/CAGR definitions were independently compared on 288 invented positive-equity bars at 100,000 capital with fee 0.0004/slippage 1bp and no funding.
- The close-only insolvency test intentionally differs: a short's completed close reaches zero equity, the next open recovers, and the frozen engine/legacy adapter may still trade. The new runner remains halted, preserves the short and suppresses terminal flattening.
- Deterministic repeats compare exact engine events, final account, decisions/orders/fills/funding/ledger frames and audits.
- Future-only price changes leave earlier decisions, orders, fills and ledger records unchanged for both implemented alphas and 15m/hourly rebalance schedules.
- The SMA96 path first fills at base open index 96, after signal index 95 completes.

No historical replay or historical-equivalence claim was made.

## Accounting reconciliation results

Every run invokes reconcile before returning. Tampered cash, quantity, basis, local equity, funding, cumulative/per-fill costs, notionals, cancellations, side movement, turnover and exposure are rejected. The independent identities use the approved audit bound:

~~~text
abs(error) <= 2e-7 + 1e-10 * max(initial_equity, abs(expected))
~~~

This bound never changes an alpha, target, quantity, fill or PnL.

The constant-price 100,000-capital round trip verifies long and short cases: fee total 80, slippage total 20, final equity 99,900. Both costs are charged on terminal fills, with slippage embedded once.

An additional fixed, invented-data audit matrix ran through the existing Python interpreter using `python -B -c` (base64-encoded transport through wsl --exec). It generated 384 synthetic bars with local default_rng seed 20261013, positive lognormal closes and independently perturbed opens, high/low bounds and unit volume. Configurations were capital 1,000/100,000/250,000, signal 15m/1h with unchanged RollingReversalAlpha(2,5), 15m rebalancing, fee 0.0004/slippage 1bp, fill fractions 1/0.25 and four explicit invented funding events. All 12 settings passed: **4,608 audited ledger rows**. No artifacts, parameter selection or profitability comparison was performed.

Observed maximum absolute residuals across that matrix:

| Identity | Maximum absolute residual |
| --- | --- |
| Local close-equity change | 8.731149137020111e-11 |
| Virtual shadow equity | 7.566995918750763e-10 |
| Aggregate equity bridge | 3.2014213502407074e-10 |
| Funded open-equity bridge | 2.9103830456733704e-11 |
| Side fee allocation | 2.842170943040401e-14 |
| Side slippage allocation | 7.105427357601002e-15 |
| Inventory, cash, close equity, cumulative fee/funding/slippage | 0 |
| Filled notional, cancellations, turnover and open/close exposure ratios | 0 |

Audits retain a witness timestamp for each maximum within each run and fail immediately on a bound exceedance. All observed residuals are below the approved bound.

## Frozen fingerprint and existing-file preservation

All eight expected SHA-256 fingerprints matched before implementation and after the complete suite. The manifest was never changed.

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

Executed source/document-only verification through the same Python environment:

~~~python
from pathlib import Path
import hashlib, json
root = Path("/home/kerry/projects/quant-research")
manifest = json.loads((root / "docs/research/task7b2a_fingerprints.json").read_text())
for name, expected in manifest["files"].items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
~~~

A session-retained SHA-256 baseline for **94 pre-existing .py/.md/.json files** under src/tests/scripts/docs matches after final tests. This includes all Task 10B documents, Task 10C/10D reports and modules, legacy source/tests and the fingerprint manifest. No snapshot relies on a transient /tmp file.

The retained Task 10A inventory also confirms **68/68** byte sizes and nanosecond modification times unchanged, including root instructions and retained cache-local source. No saved market output was read or hashed to conduct preservation verification.

## OOS isolation evidence

- The runner accepts only complete in-memory ValidatedBars and matching SignalFrame; it contains no load_dataset/load_ohlcv call, filesystem data read, network operation, downloader, period unlock, historical fallback or future-label input.
- Tests forbid builtins.open, Path.open, socket.connect and pandas.read_csv during a runner computation. Analytics likewise runs under denied file/network operations.
- Production import tests reject dependencies on frozen config, legacy development orchestration or research evaluation/inference. The new analytics namespace contains only a docstring.
- Invented Development-style containers test denial of missing access verification, historical partial-fill policy, absent funding manifest and mismatched manifest count. Their prices and attestations are test fixtures; no historical artifact was opened.
- Task 10C access/resampling regressions remain in the focused/full suites, preserving denied-before-open and timestamp-first sentinel behavior.
- Future price perturbation and context inspection tests confirm that decisions cannot see current unfinished OHLC, next-open prices, full future frames or forward targets.
- No historical BTC observation, Validation or Final OOS input, market CSV, saved market ledger or original mixed-period archive was accessed. No historical backtest, data provisioning/download, old experiment rerun or profitability optimization occurred.

No Git initialization/history mutation/commit/push, dependency installation, Binance paper/live integration or Task 10F/G implementation was performed.

## Known limitations and readiness for Task 10F

- Scope remains one BTCUSDT linear perpetual, one USDT account, 15-minute execution/valuation and supported UTC-day-dividing schedules. No arbitrary calendars, multi-asset execution or streaming state.
- Full historical fills are an idealized policy; partial/zero fractions are explicit synthetic outcomes. A terminal partial fill may retain exposure; there is no automatic retry, liquidation or fabricated flattening.
- The halt is a deterministic risk stop, not an exchange margin, maintenance-margin, liquidation or bankruptcy model. Residual inventory continues to earn marks/funding; raw equity may recover while the halt and unavailable return summaries remain latched.
- Drawdown is based on completed closes, with initial capital included. Nonpositive open/funded/post-fill equity is still retained and invalidates returns; the drawdown output does not claim an intrabar equity minimum.
- Same-path gross includes supplied funding and adds fees/slippage back to the actually executed path. It is not a separately resized zero-cost replay. Forward research labels never substitute for executed PnL.
- Caller-supplied completed bars, source identity, access verification and funding attestations rely on the existing application boundary. Arbitrary malicious Python/private-field tampering is not sandboxed.
- Custom strategies remain responsible for immutable private state and causal use of their narrow context. The runner validates decision time/type and declared signal provenance, not arbitrary strategy code.
- Very large annualized returns can overflow; they remain explicitly unavailable. This is a reporting limitation and does not alter raw account evidence.
- Reconciliation uses the approved floating-point audit tolerance. Exact same-environment event equivalence is tested; cross-platform numerical equivalence is not claimed.
- The unchanged engine's tuple storage remains a known scaling limitation; no engine optimization was authorized or implemented.
- Win Rate, Profit Factor and Average Holding Time require a later explicit round-trip reconstruction contract. No such metrics, Plotly report, benchmark, experiment config, immutable artifact writer or CLI was added.
- Historical funding/data integration remains unverified. Historical provisioning and smoke execution are separately gated. Task 9A remains NOT READY TO FREEZE, and no economic viability is claimed.

**Ready for separately authorized Task 10F implementation.** The in-memory pipeline, parameter-explicit analytics, engine bridge, synthetic equivalence, accounting, risk and preservation gates pass. Task 10F can compose these APIs into strict configuration-driven experiments and immutable outputs. No Task 10F/G paths were created. Stop after Task 10E.

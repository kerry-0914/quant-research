# Task10B - Target architecture

Date: 2026-10-13 (Asia/Taipei). Status: final design proposal for incremental implementation; **no framework implemented or experiment executed**. Production-quality here means explicit contracts, failures and reproducibility, not certification for live trading.

## Evidence and scope

All six Task10A reports are the current-state reference: [architecture](task10a_repository_inventory.md), [file inventory](task10a_file_inventory.md), [tests](task10a_tests.md), [environment/artifacts](task10a_environment_and_artifacts.md), [machine inventory](task10a_inventory.json), [verification](task10a_verification.json). Actual data/models.py, research/rolling_rank.py and forward_returns.py, backtest/execution.py, ledger.py, development.py, performance.py and the Task6A bounded loader were re-inspected as source. The eight existing frozen Task7 SHA-256 entries match. No raw or OOS observations were read.

Evolve the existing package through new files. Keep the legacy experiment callable and all existing files unchanged. In particular do not modify backtest/config.py, execution.py, ledger.py or the frozen feature/period/rolling-rank files, protocols, manifests or saved outputs. New analytics and adapters must not import the frozen experiment's C configuration. No historical equivalence is claimed.

Initial supported domain: one BTCUSDT linear perpetual, one account, 15-minute execution/valuation base, target weights in [-1,1], completed signal bars and independently scheduled rebalancing. Data/resampling contracts can describe coarser bars; execution base other than 15m fails explicitly. Signal and rebalance periods are positive multiples of 15m that divide one UTC day, e.g. 15m,30m,1h,4h,1d; anchored at UTC midnight. They are independent, not arbitrary exchange calendars. No multi-asset, live execution, asynchronous network engine, order book, limit orders, database, distributed runner or new dependency is proposed.

## Layer boundaries and flow

~~~mermaid
flowchart TD
    CFG[Validated independent alpha / strategy / cost specs] --> EXP[experiments.runner]
    EXP --> ACCESS[data.access: explicit authorized mode]
    ACCESS --> BARS[Validated 15m base bars and lineage]
    BARS --> RES[data.resampling: completed aggregate bars]
    RES --> AL[alphas: deterministic causal signals]
    AL --> ST[strategies: entry / exit / sizing intent]
    ST --> BT[backtest.runner: clock and adapter]
    BARS --> BT
    BT --> OLD[Unchanged execution and ledger primitives]
    OLD --> AN[analytics: generic account metrics]
    AN --> ART[Immutable experiment artifacts]
    AL --> RE[research.evaluation: label join and diagnostics]
    BARS --> TARGET[Research-only forward target]
    TARGET --> RE
    RE --> INF[Optional explicit inference]
    INF --> ART
~~~

The research branch receives future labels solely for evaluation. Neither StrategyContext nor backtest.runner receives TargetFrame, diagnostics or research results. SignalFrame contains no prices from the future. Alpha code has no execution/accounting imports. Strategy code emits intent, not fills or its own realized PnL. The runner reads actual Account state from the engine. Analytics cannot alter decisions.

Configuration selects alpha_id and strategy_id independently using a small explicit in-code factory map, not dynamic import strings, decorators or a plugin discovery framework. A second alpha adapter reuses existing rolling reversal; synthetic combinations establish independent replacement. The sign strategy has no knowledge of SMA or rolling rank. No generic abstraction is added for brokers, instruments or portfolio allocation beyond needed single-contract metadata.

## Proposed module catalog

All paths below are future additions. Tables enumerate every proposed production module, responsibility, interface, dependencies, reuse, tests and compatibility risk. Function/type signatures and schemas are in [interface contracts](task10b_interface_contracts.md). Tests are future files, not created in Task10B.

### Data

| Exact path | Responsibility / public interface | Dependencies / existing reuse | Tests to add | Compatibility risk |
| --- | --- | --- | --- | --- |
| src/quant_research/data/access.py | DatasetSpec, DataAccessPolicy, ValidatedBars; load_dataset(spec,policy); validate_bars(frame,spec); one strict permitted-read boundary | stdlib,pandas,numpy; unchanged models.validate_ohlcv and periods.DEVELOPMENT; adapt Task6A timestamp-first loader algorithm without importing scripts | tests/data/test_access.py: deny before open, sentinel streams, paths, bounds, manifests, quality/hash mismatch | Generic validator alone is weaker; preserve existing APIs, never silently fall back to whole-file storage |
| src/quant_research/data/resampling.py | completed_bars(base,minutes,as_of); OHLCV aggregation and availability | access.ValidatedBars,pandas; existing schema validator | tests/data/test_resampling.py: exact groups, missing constituents, UTC boundaries, prefix invariance | Ordinary resample defaults can expose incomplete bars; no change to raw source |

### Alpha and research

| Exact path | Responsibility / public interface | Dependencies / existing reuse | Tests to add | Compatibility risk |
| --- | --- | --- | --- | --- |
| src/quant_research/alphas/base.py | AlphaSpec, SignalFrame, Alpha protocol; validate_signals; lookback/warmup/availability | data access/resampling contracts,pandas,stdlib typing/dataclasses | tests/alphas/test_contracts.py: schemas, mutation, prefix invariance, unavailable statuses | Pandas frames are mutable; defensive copies and tests, not security sandbox |
| src/quant_research/alphas/close_sma.py | CloseSmaAlpha(window=96).compute(completed) | base, pandas; new acceptance-only formula, no strategy import | tests/alphas/test_close_sma.py: exact reference, warmup, zeros, finite values | SMA includes current completed close; first valid index95, unlike momentum warmup |
| src/quant_research/alphas/rolling_reversal.py | RollingReversalAlpha(N,W).compute(completed) | base plus unchanged trailing_momentum and rolling_rank_reversal_alpha | tests/alphas/test_rolling_reversal_adapter.py: values/NaNs/timing equal to original primitives on synthetic inputs | W is bars at supplied signal frequency; legacy W-days conversion not implicit |
| src/quant_research/research/evaluation.py | ForwardTarget protocol, NextOpenCloseTarget(H); TargetFrame; evaluate(signals,targets,groups) | unchanged forward_returns, distribution_diagnostics; package-local adaptation of base summarize/qcut helper logic | tests/research/test_modular_evaluation.py: joins, returns, ties, years, regimes, no target leakage | Do not silently alter global-bin conditioning or call labels strategies |
| src/quant_research/research/inference.py | BootstrapSpec; bootstrap_correlations(pairs,spec); explicit result/invalid-draw metadata | numpy,pandas; port isolated sampler/weighted-rank helpers from reliability script with origin recorded and synthetic equivalence tests; legacy script unchanged | tests/research/test_modular_inference.py: exact RNG arrays, expanded-sample arithmetic, invalid policy | No dependency on scripts/private imports; port is controlled duplication until equivalence established, not new methodology |

Inference scope is only existing paired Pearson/Spearman moving-block semantics (B/seed/L explicitly supplied, invalid draws fail). Do not silently turn the alpha-spread pilot or Task9 proposal into a new economic inference API. That requires a separate approved study. Basic diagnostics need no inference; no default bootstrap executes.

### Strategy and backtest

| Exact path | Responsibility / public interface | Dependencies / existing reuse | Tests to add | Compatibility risk |
| --- | --- | --- | --- | --- |
| src/quant_research/strategies/base.py | Strategy protocol, StrategyContext, AccountView, StrategyDecision, immutable state; initialize/on_rebalance | alphas.base for signal schema; dataclasses/typing; no ledger mutation or research labels | tests/strategies/test_contracts.py: explicit state, no-action vs zero, account read-only | Desired weight is not actual inventory; failed/partial fills cannot be presumed complete |
| src/quant_research/strategies/sign.py | SignStrategy returns +/-1/0 based on latest eligible signal; unavailable -> no action | strategies.base; no alpha implementation dependency | tests/strategies/test_sign.py: sign, exact zero, gaps, actual holdings, independent alpha swaps | Repeated sign can cause quantity resizing; no deadband/epsilon |
| src/quant_research/backtest/runner.py | BacktestSpec, BacktestResult; run_backtest(base,signals,strategy,spec,funding_events=()); clock,causal engine bridge,close ledger | unchanged SyntheticEngine,TargetDecision,FillModel,FundingEvent; strategies.base,data contracts | tests/backtest/test_modular_runner.py and test_modular_equivalence.py: clock,bridge,funding,partial fills,halts,reconciliation | Engine is fixed15m; signal provenance must remain distinct from rebalance-decision timestamp |

The new runner adapts the legacy engine; it does not copy apply_fill, apply_funding, target_quantity or order/fill pricing. Independent shadow reconciliation is an audit, not a second sizing/accounting engine. No modification for engine tuple-storage performance is authorized by this design.

### Analytics and experiment management

| Exact path | Responsibility / public interface | Dependencies / existing reuse | Tests to add | Compatibility risk |
| --- | --- | --- | --- | --- |
| src/quant_research/analytics/performance.py | AnalyticsSpec; calendar_returns, drawdown, performance_metrics, execution_metrics, reconcile | pandas,numpy; adapt formulas from legacy performance.py with explicit initial equity/time metadata, not frozen C | tests/analytics/test_performance.py: multiple capital sizes, hand metrics, legacy synthetic reference, insolvency | Same-path gross differs from a zero-cost-policy replay; funding labels must reconcile |
| src/quant_research/experiments/config.py | ExperimentConfig; parse_config, build_alpha, build_strategy; strict independent selections | stdlib dataclasses/json; new alpha/strategy factories and BacktestSpec/AnalyticsSpec | tests/experiments/test_config.py: unknown fields/IDs, bounds,modes,no unsafe import | No unrestricted constructor kwargs, grid expansion or arbitrary Python class loading |
| src/quant_research/experiments/artifacts.py | RunWriter: create,write,finalize,fail; canonical config/source/output identity | stdlib pathlib,json,hashlib,os,tempfile; reuse atomic-write pattern concept from checkpoint, not experiment-specific manifest | tests/experiments/test_artifacts.py: exclusive create, interruption, checksum, no overwrite | Immutable finalized output is application contract, not OS WORM storage; one writer per run, no resume promised |
| src/quant_research/experiments/runner.py | run_experiment(config,policy); orchestrate gates,data,alpha,strategy,engine,analytics,optional research | new package modules only; existing frozen fingerprint verification logic as reference | tests/experiments/test_runner.py: dependency order, forbidden opens, failed runs, cross-products, artifacts | Historical branch must not be reached from synthetic mode; no legacy main invocation |
| scripts/run_experiment.py | main(argv): parse one config and explicit mode; call package runner | experiments modules; stdlib argparse; installed package | tests/experiments/test_cli.py: dry-run config validation, exit codes, no arbitrary path fallback | CLI is thin; no automatic market download, OOS unlock or parameter loop |

New empty namespace files: src/quant_research/alphas/__init__.py, src/quant_research/strategies/__init__.py, src/quant_research/analytics/__init__.py, src/quant_research/experiments/__init__.py. Responsibility: namespace/docstring only; public interface none; dependencies/reuse none; test with tests/experiments/test_import_boundaries.py; risk: accidental import-time IO or broad exports, prohibited. Existing namespace files stay unchanged.

Proposed non-code acceptance inputs (created only in Task10F): configs/acceptance/close_sma96_sign_synthetic.json and close_sma96_sign_development.json. Responsibility: exact specs in acceptance document; public format strict ExperimentConfig; dependencies registered alpha/strategy/schema; reuse none; tests test_config.py/test_runner.py; risk unsafe historical auto-execution, prevented by explicit mode/policy/data prerequisites. No package manifest editing or dependency installation is required for this design; environment locking is separate follow-up.

## Engineering decisions and restrictions

Use current pandas/NumPy plus standard library; pytest already exists. Prefer simple protocols/dataclasses and pure helpers to inheritance trees or service buses. New files are introduced only in their assigned implementation task, not all scaffolded at once.

Support weight targets only in v1. General order-intention/limit-order support is explicitly unsupported and rejected. Entry, exit and sizing remain strategy responsibilities within that target contract: zero exits, nonzero weight opens/reverses/resizes, no-action preserves actual quantity. The acceptance strategy is a concrete mapping, not a framework restriction that all strategies equal sign(alpha).

The lack of local Development data blocks the historical smoke, not contract implementation or synthetic tests. Historical provisioning is a separately approved operation. Task9A economic blockers do not license an uncalibrated economic claim and do not prevent engineering-only synthetic acceptance.

Read next: [contracts](task10b_interface_contracts.md), [data/OOS](task10b_data_oos_design.md), [10C-10G plan](task10b_migration_plan.md), [acceptance](task10b_acceptance_tests.md), [risks](task10b_risk_register.md).

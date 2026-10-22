# Task10B - Interface contracts

Design only, 2026-10-13. All names below are proposed interfaces, not implemented APIs. Module ownership, dependencies, reuse and tests are listed in [target architecture](task10b_target_architecture.md). No existing public interface changes.

## 1. Common conventions

One instrument/account; linear USDT perpetual with BTC-equivalent signed quantity and unit multiplier1. UTC-aware timestamps only. Base OHLCV timestamps are opens; base interval15m. Prices finite and strictly positive, volume finite/nonnegative, no duplicated/gapped bars. Floats use float64 for deterministic research arithmetic. Numeric bools/infinities are invalid. Unavailability is explicit status, not a zero or silently filtered row.

All public results carry schema_version and instrument/base/signal frequency metadata where relevant. Dataclasses are frozen; arrays/frames are copied at ownership boundaries. A frozen dataclass containing a DataFrame is not intrinsically immutable, so mutation tests and no shared writable views are required. No contract promises protection from malicious arbitrary Python.

Errors are fail-closed: ValueError for bad schema/parameters, PermissionError for disallowed mode/path/period, FileNotFoundError for unavailable input, ArithmeticError for reconciliation failure. The experiment runner records stage/type/reason without embedding market data in errors. Invalid results cannot be labeled completed-successfully.

## 2. Data contracts

Proposed signatures:
- load_dataset(spec: DatasetSpec, policy: DataAccessPolicy) -> ValidatedBars
- validate_bars(frame: DataFrame, spec: DatasetSpec) -> ValidatedBars
- completed_bars(base: ValidatedBars, minutes: int, as_of: Timestamp) -> ValidatedBars

DatasetSpec: schema_version, instrument, market, base_minutes, start_inclusive, end_exclusive, input_kind (synthetic_fixture|development_csv), artifact_id, relative_path or synthetic_fixture_id, manifest_relative_path. No arbitrary URI/network handler or wildcard. No input field can select Validation/Final. DataAccessPolicy is supplied by the application, not deserialized from experiment config; it owns permitted root, mode, exact boundaries, approved artifact manifest identity and read permission.

ValidatedBars: canonical frame (timestamp,open,high,low,close,volume), interval_minutes, instrument, period, source identity, lineage, quality report. Availability is derived as timestamp+interval, never inferred from current wall time or file order. Resampling returns a separate object without overwriting raw input; lineage records exact source/aggregation rule.

Synthetic fixture generation is deterministic and approved by fixture ID/seed, not arbitrary code strings. Synthetic mode has no historical filesystem loader or network fallback. Development requires the provisioned artifact and policy described in [data/OOS](task10b_data_oos_design.md).

## 3. Alpha contract

AlphaSpec: alpha_id, version, signal_minutes, parameters, required_observations, warmup_unavailable_rows and missing_policy. required_observations counts total completed signal bars needed for a first output; it is not an elapsed duration guarantee if data is missing.

Alpha protocol: spec -> AlphaSpec; compute(completed: ValidatedBars) -> SignalFrame. Pure deterministic computation; no files, network, portfolio or future targets. This batch interface may evaluate a whole authorized sequence for efficiency, but each output must equal its causal-prefix recomputation. Synthetic prefix and future-perturbation tests are mandatory.

SignalFrame columns:
signal_id (stable alpha/version/source-interval identifier), signal_bar_open, signal_bar_close, available_at, value, status (valid|warmup|unavailable). One row per complete signal bar, unique ordered IDs; available_at=signal_bar_close for these close-only alphas. Valid value must be finite. Warmup rows remain present with unavailable value. Any later unavailable result on complete valid inputs is a computation failure for acceptance, not silently tolerated history loss.

CloseSmaAlpha(window=96):
SMA_t = arithmetic mean of close[t-95:t+1], exactly96 completed signal bars INCLUDING t; A_t=close[t]/SMA_t-1. required_observations=96; first valid index95, warmup rows0..94. No expanding mean or pre-period history. SMA cannot be zero under positive-price contract. Exact computed zero is zero; no epsilon added to force trading inactivity.

RollingReversalAlpha(N,W) calls existing primitives unchanged; required_observations=N+W+1, first valid indexN+W. W denotes prior valid momentum observations in bars at the configured signal frequency. The legacy N16,W8640,15m case can be checked synthetically; coarser frequency with the same W is a different configuration, never called legacy-equivalent.

Neither alpha sees strategy type or costs. Output contains forecasts, not target holdings.

## 4. Research-only contracts

ForwardTarget protocol: target_id, horizon_base_bars; compute(base: ValidatedBars, signals: SignalFrame) -> TargetFrame. v1 implementation NextOpenCloseTarget(H) is a positive integer H measured in15m base bars.

For signal availability a at a base-open boundary, entry is that base open; exit is close of base bar at a+(H-1)*15m. Same-frequency signals reproduce close[t+H]/open[t+1]-1 via existing tradable_forward_return, where t is the final constituent base bar preceding a. Coarser signals use that explicit boundary mapping, never an H shift on the coarse grid by accident. No future target support beyond the authorized dataset; mark unsupported_tail, do not extend reads.

TargetFrame: signal_id, entry_at, exit_at, target_value, status, target_id,H. exit_at denotes the close availability instant a+H*15m. No result is joined by raw row number or timestamp alone; require instrument/source identity and exact signal IDs. Neither TargetFrame nor an evaluated joined frame is a StrategyContext field.

evaluate(signals,targets,groups) returns full/annual optional predefined-regime diagnostics with explicit counts/unavailability. Units: decimal returns in, bps only on named converted outputs. Reuse tied-rank Pearson/Spearman and fixed full-paired-sample qcut semantics; bins are retrospective diagnostics. Annual grouping uses signal_bar_open, discloses internal-year target crossing and long warmups. Regimes are optional predeclared, non-overlapping UTC intervals fixed before outcome analysis; no automatic price-derived regime discovery or favorable-window search. Default groups are full period and every calendar year, including unavailable groups.

bootstrap_correlations(pairs,spec) accepts only explicitly selected finite paired columns and the declared chronological order. BootstrapSpec requires B,seed,block_length,noncircular/truncate-final semantics and percentile convention. Initially only the existing paired correlation procedure is supported: reset NumPy default_rng per setting, same paired draws, re-rank ties per draw; undefined correlation causes failure. Store draw count, invalid reason, CI type and conditional scope. No inference by default, no IID significance claim, no ESS or sufficient-L claim, no silent fallback to the pilot's different invalid-draw rule. Existing1000-replicate studies remain unchanged. Acceptance needs no bootstrap.

## 5. Strategy contract

Strategy protocol:
- initialize() -> immutable strategy-specific state
- on_rebalance(context: StrategyContext, state) -> (StrategyDecision, new_state)

Context: decision_at, latest_signal (or None), signal_status, AccountView, latest_completed_base_bar, schedule metadata. AccountView: actual_quantity, entry_price, cash, last_completed_mark, equity_at_that_mark, cumulative_costs/funding, halted. These are known before the next open; the strategy does NOT receive the next opening price or current unfinished high/low/close. Opening price/equity sizing belongs to the engine. Context contains no full future frame or labels. State is owned by one strategy instance; no shared global mutable position.

Decision: kind=no_action|target_weight, weight=None or finite[-1,1], decision_at, source_signal_id, reason, strategy_state_version. no_action preserves actual quantity; target_weight=0 requests flatten; nonzero targets express entry/exit/reversal/sizing without claiming a fill. Other order intentions are explicitly unsupported and rejected in v1. Engine sizing converts target weight to quantity at open.

SignStrategy state records last seen signal ID and last desired weight for audit, not an assumed position. Latest eligible valid signal gives +1 if value>0,-1 if<0,0 if==0. A scheduled rebalance may reuse the last valid signal while waiting for a slower signal bar, with source ID retained. A newly completed unavailable/warmup signal invalidates reuse of the older signal; no action until a new valid one. No ffill across an explicit missing-signal record. State updates never assert successful execution. Partial/unfilled outcomes remain visible through actual AccountView next time.

Entry, exit and sizing are independent of Alpha: another strategy can implement distinct rules through this contract without touching Alpha.compute or accounting. No separate entry/exit class hierarchy is needed for this first implementation.

## 6. Clock and bridge to the unchanged engine

BacktestSpec: instrument, base_minutes=15, rebalance_minutes, signal_minutes, initial_equity>0, fee_rate>=0, slippage_bps in[0,10000), funding_mode=excluded|provided, terminal_policy=flatten_last_open, fill_policy=full (historical) or synthetic_fractions, risk_policy=halt_on_nonpositive_mark.

run_backtest(base,signals,strategy,spec,funding_events=()) -> BacktestResult. One engine instance per scenario. Enforce base15m; reject other execution bases. Signal and rebalance minutes are independent integer multiples of15 dividing1440, anchored to00:00 UTC. Rebalance at T when minutes since UTC midnight is divisible by rebalance_minutes; process every base open for marks/funding regardless of rebalance frequency.

At each boundary T:
1. Finish/mark the preceding base bar using its close, record its valuation before T's funding/fill; complete any aggregate signal bar ending T.
2. Publish only signals with available_at<=T. New signal at T is usable for this rebalance because bar completion precedes next-open execution.
3. If scheduled, invoke strategy with only completed information; persist decision/provenance. If not scheduled, no new intent even if a signal arrived. Terminal override is an explicit schedule decision at the known final in-period open.
4. At open T, pass explicit funding events at T to the engine, then let the engine mark current holdings at open and convert the already-decided target using funded pre-trade equity/open. Funding is processed before the new fill.
5. Commit actual order/fill/account outcome, then value the new bar only when its close is reached. No unfinished prices enter strategy.

Legacy TargetDecision enforces available_at=signal_bar_open+15m and forbids stale decisions. The bridge therefore stamps each NEW rebalance decision with signal_bar_open=T-15m, which is the latest completed base decision bar, not necessarily the original alpha bar. Store decision_bar_open,decision_at,source_signal_id,source_signal_bar_open,source_signal_available_at separately in the new decision ledger. Never overwrite original signal timestamps or claim a fresh coarse alpha was computed on every15m rebalance. The engine-facing decision is freshly reaffirmed, not an old TargetDecision reused later. With15m signals/every-bar rebalance the two timestamps naturally coincide.

Example: a00:00-01:00 hourly signal becomes usable at01:00. With15m rebalancing, decisions at01:00,01:15,01:30,01:45 may use its unchanged signal ID until the02:00 signal arrives. With hourly rebalance and15m signals, use only the latest completed signal at each hour. No action at intermediate opens, but existing position still earns marks and funding.

Funding v1 is optional explicit FundingEvent input at base-open boundaries only; off-grid funding fails. The underlying engine can accept intra-interval events, but the new adapter initially rejects them to avoid silently assigning cash flow to the wrong close/day. At boundary T, preceding-bar close valuation is before boundary funding; funding is attributed to the new bar containing open T. Provided mode requires a complete approved event-source manifest or an explicit synthetic schedule; omitted events are not inferred as historical zero. Excluded mode rejects nonempty funding inputs and labels outputs excluding funding.

Terminal flatten at the last permitted base open overrides strategy/signal/rebalance frequency, derives from known calendar bounds, charges normal costs and leaves the last bar flat if executable. It never requires the first OOS open. Starting state is flat; initial boundary cannot use prior history. Synthetic runs require at least two base bars.

No direct accounting duplication: call unchanged engine methods. Shadow PnL is a test/audit identity only. Future partial-fill tests can inject fractions; historical full-fill acceptance cannot claim liquidity validation.

## 7. BacktestResult, halt and analytics

BacktestResult contains signal and decision records, engine open-event rows, flat close ledger, funding postings, audits and scenario metadata. Keep actual vs desired quantities/weights, cancelled remainder, raw alpha vs terminal override, and event/valuation timestamps separate. Closed-record table includes before/after fees/slippage/funding and cumulative fields sufficient to reconstruct accounting.

New runner latches its own stopped-intent state on any nonpositive open/post-fill/close equity. The legacy engine itself only latches at opens/post-fill; its frozen behavior is unchanged. On runner halt continue permissible valuation/funding records but issue no new strategy or terminal orders; retain residual exposure and reason. Distinguish engine_halted from runner_halted. No forced liquidation or reset equity. Synthetic legacy equivalence is limited to domains with matching rules; a close-only insolvency case intentionally differs and is tested as such.

AnalyticsSpec: initial_equity,period_start/end,base_minutes,annualization_days=365,zero risk-free rate,tail_fractions=(.01,.05),quantiles=(.01,.05,.10,.50,.90,.95,.99), funding_label. Initial equity is mandatory and must equal account initial equity; no hidden100000.

calendar_returns groups UTC bar-open dates with close-equity boundary ratios, includes warmup/flat days and all calendar dates in the complete supplied span. Daily Sharpe=arithmetic daily return mean/sample std(ddof1)*sqrt365; unavailable for<2 returns,zero variance or insolvency. Drawdown includes initial capital,earliest deepest trough/latest preceding peak and recovery. Tail mean uses worst ceil(p*n) daily returns,requires n>=1/p. Turnover=sum abs(fill_qty*fill_price)/positive pre-fill equity,including both reversal legs; daily average uses all evaluated UTC dates. No external deposits/withdrawals are supported.

With q_old,previous close and q_new, reference gross movement per bar is q_old*(open-prev_close)+q_new*(close-open). Equity change equals reference movement+funding-fee-slippage. Cost decomposition separately reports same-path gross INCLUDING supplied funding (equity+fees+slippage), and reference-price PnL excluding funding (equity-initial+fees+slippage-funding). Neither is the independently resized zero-cost strategy.

For nonpositive equity, retain raw equity/PnL and uncapped drawdown; mark the affected and subsequent returns unavailable; whole-window total-return/Sharpe/CAGR inference is unavailable. Never summarize a profitable surviving subset. No CAGR is required for acceptance. Reconcile accounting irrespective of viability.

## 8. Experiment contracts and reproducibility

ExperimentConfig: schema_version,experiment_id,mode, dataset spec,alpha{id,version,parameters,signal_minutes},strategy{id,version,parameters,rebalance_minutes},initial_equity,cost_scenarios,funding_mode,terminal_policy,research{enabled,target,groups,inference},seed. Strict allowed keys/types,canonical JSON,explicit independently chosen IDs. Config cannot override DataAccessPolicy. Each scenario is a separate account with the same causal signals. No grids/search expansion. Acceptance config has research.enabled=false.

RunWriter creates one unique run directory exclusively, writes config first, then named artifacts once via temporary-file+atomic rename; finalized/failed run is sealed and never reused. Mutable staging may exist only before finalization. Final manifest lists artifact hashes excluding itself plus source/config/allowed-data/environment identity; a COMPLETED marker publishes the manifest digest last. Interrupted runs without it are incomplete and rejected by readers, not silently resumed. Failure writes FAILED metadata with stage/reason; no COMPLETED marker. Readers verify markers/checksums before using outputs. This is logical application immutability, not system-wide security policy.

Determinism compares scientific artifact payloads/canonical CSV bytes excluding run IDs,timing,wall-clock provenance. Pin scenario order,float serialization,CSV column order and RNG identities. Repeat numerical runs in the same environment must be exact for ordinary deterministic signal/strategy/engine outputs; cross-platform tolerance is separately declared, never used to hide changed decisions. Record actual environment and source bytes even when Git SHA is unavailable.

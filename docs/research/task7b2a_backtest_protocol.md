# Task 7B-2A — Frozen first Development backtest protocol

Protocol ID: `task7b2a-development-v1`. Freeze date: 2026-10-09 (Asia/Taipei).

This document specifies Task 7B-2B; it does not execute it. No historical strategy performance is calculated in Task 7B-2A. Changes after observing performance require a disclosed new research version, not an overwritten freeze.

## 1. Configuration, scope and precedence

The immutable configuration is [config.py](../../src/quant_research/backtest/config.py), exported byte-for-byte as [task7b2a_config.json](task7b2a_config.json). [task7b2a_fingerprints.json](task7b2a_fingerprints.json) records SHA-256 of the protocol, canonical configuration, configuration source and existing engine/alpha dependencies. The manifest is not included in its own hash, and this document does not contain its own hash.

The configuration is a single frozen experiment, not a tuning interface. Construction rejects any changed field or noncanonical type. JSON serialization uses sorted keys, two-space indentation, UTF-8 without BOM, and one trailing LF. Hash the actual stored bytes; line-ending changes are detectable. The manifest hashes the configuration JSON, which is also the output of `DevelopmentBacktestConfig.fingerprint()`.

Read together with [Task 7A](task7a_strategy_design_review.md) and [Task 7B-1](task7b1_synthetic_engine.md). This task explicitly adopts Task 7B-1 execution-reference sizing, rather than Task 7A's earlier close-price sizing. It supplies hypothetical research costs, not the historical-cost verification required for exchange-realistic or holdout claims. It leaves the engine and alpha implementations unchanged.

## 2. Frozen values

| Item | Value/policy |
| --- | --- |
| Instrument | Binance USD-M Futures BTCUSDT perpetual, 15-minute candles |
| Sole input period | [2020-01-01 00:00 UTC, 2025-01-01 00:00 UTC) |
| Momentum | N=16 bars; Close_t/Close_(t−16)−1 |
| Rolling history | W_days=90; W=8640 previous valid momentum observations, excluding current |
| Percentile | P=(previous values less + 0.5×previous values equal)/8640 |
| Alpha and target | A=1−2P; target_weight=A, with no threshold/filter/ensemble |
| Initial equity/holdings | 100000 USDT; flat; no deposits or withdrawals |
| Exposure | Target in [-1,1]; no extra leverage factor; ordinary equity-based compounding |
| Sizing | desired BTC-equivalent quantity = target_weight × execution-open pre-trade equity / execution-open price |
| Rebalancing | Every completed bar; trade the difference from actual holdings at the next open |
| Fee | Hypothetical taker fee 0.0004 = 4 bps per executed notional |
| Slippage order | Primary 1 bps, then sensitivity 0 bps, then sensitivity 2 bps |
| Funding | Excluded, unverified; every result labeled **excluding funding** |
| Fills | Deterministic full taker fills; fill_fraction=1 |
| Trading constraints | No liquidity constraint, rounding, minimum quantity/notional, cooldown, smoothing, small-order suppression or rebalance deadband |
| Other mechanics | No margin interest, margin calls or liquidation model |
| Rejections/halt | Existing invalid-state protections and latched nonpositive-equity halt |

No stop-loss or take-profit is introduced. H is a research-label horizon, not a strategy holding period. N/W are the Task 7A mechanical choice, not selected again from results. A one-times target bound does not ensure actual exposure stays below one after price moves, costs or execution deviations; it is not a margin constraint.

## 3. Data access, warmup and terminal policy

Task 7B-2A reads code/documents and synthetic test inputs only. It does not open canonical market data or old OOS results. A future Task 7B-2B adapter must reuse the established Development-only loader, stop before requesting a 2025 row, and apply the authoritative period slice before constructing momentum or alpha. Do not hash the entire mixed-period market file: only a permitted Development representation may be fingerprinted after authorized loading.

The future adapter must require sorted unique UTC timestamps, complete 15-minute spacing, finite valid OHLCV and positive prices. Do not interpolate or skip missing market rows. These are integrity checks, not signal filters.

With complete data, momentum first becomes valid at zero-based row N=16, alpha at row N+W=8656, and the first eligible fill at row 8657. The current momentum is excluded from its reference history. W counts valid observations; the primitive's missing-value semantics remain unchanged. No pre-2020 warmup is used. Warmup NaN means no new target, preserving the initially flat holdings; explicit zero alpha means flatten. Unexpected post-warmup nonfinite alpha under a supposedly complete valid dataset is a data/implementation failure to report, not a silently repaired signal.

Preserve Task 7A's calendar-known terminal rule: override the pending alpha with a zero target at the **last in-period open**, 2024-12-31 23:45 UTC. Construct that terminal decision as available after the immediately preceding bar closes. Charge ordinary closing costs and make no new alpha-driven entry there. The final 15 minutes are deliberately flat if the close succeeds. No 2025 opening price is needed. An engine halt can prevent flattening; report the residual and incomplete terminal execution without fabricating a close.

The primary evaluation window is the full Development calendar, including flat warmup. A supplementary active window begins at the first eligible fill, with initial denominator 100000. Label its dates and denominators explicitly; it must not replace the primary window or exclude unfavorable years.

## 4. Timing and engine interfaces

Bar timestamp T denotes the open of [T,T+15 minutes). At its close, momentum and alpha become available. The decision then becomes eligible at the next bar's open, even though close availability and next-open timestamp coincide. They are distinct ordered events; no close-derived alpha can trade at its own bar's open.

Use `TargetDecision(signal_bar_open, weight)`, `FillModel(0.0004, slippage_bps)` and the existing `SyntheticEngine.open`. The next open's reference price and pre-trade marked equity convert the **already decided weight** to quantity. Do not use that bar's high, low or close for sizing or fill pricing. Its eventual close may be used only for subsequent valuation and the next decision.

Pre-trade equity is settlement cash plus unrealized PnL on old holdings marked to the reference open, after previously recognized fees and realized PnL. Supply no funding events in this experiment. Reversals realize the closing portion before establishing the opposite residual; fees cover all executed notional once. Exact zero quantity difference generates no executable order or fee. No floating-point epsilon is used as a trading threshold.

Default full fills are an idealized benchmark, not evidence of accessible next-open liquidity or achievable latency. Keep the engine's funding and partial-fill interfaces intact for separately authorized future work, but do not activate them here. Do not add contract constraints without a new protocol.

## 5. Fees, slippage and funding labels

For signed executed quantity q and reference next open O:

```text
buy:  fill_price = O * (1 + slippage_bps/10000)
sell: fill_price = O * (1 - slippage_bps/10000)
fee = abs(q * fill_price) * 0.0004
slippage attribution = q * (fill_price - O)
```

The fee applies to every executed buy/sell, including both portions of a reversal and the terminal close. No fee is charged merely for holding an unchanged position. Four bps is a **hypothetical fixed research assumption**, not Binance's historical schedule or the account's verified tier. The 0/1/2 bps slippage values are similarly scenarios, not measured historical spreads. Primary reporting always uses 1 bps, even if another scenario looks better. Present all three in their frozen order without ranking them as candidate strategies.

Each scenario uses identical alpha and timing rules but its own equity-based sizing and account. Consequently costs can change future quantities across scenarios. Compare their complete outcomes as distinct cost scenarios; do not apply one scenario's fees to another's quantity path.

Historical funding is unsupplied/unverified. The engine's funding accumulator stays zero because **no funding cash flows are modeled**, not because history is known to have zero funding. Tables, charts, series metadata, metric labels and headline conclusions must include `excluding funding`. Use `trading-cost-adjusted, excluding funding` rather than unqualified net profit. These are incomplete perpetual-futures economics; neither funding omission nor absent liquidation/margin modeling supports deployability claims.

## 6. Gross versus cost-adjusted accounting

For each scenario, preserve the executed quantity path from its cost-adjusted account. Let C_t be that account's marked equity, F_t cumulative fees and S_t cumulative adverse-slippage attribution at the same valuation time. With no external cash flows and no funding:

```text
cost-adjusted cash = 100000 + realized PnL - cumulative fees
C_t = cost-adjusted cash + unrealized PnL at actual entry/fill prices
G_t = C_t + F_t + S_t
cost-adjusted PnL = C_t - 100000
same-path gross PnL = G_t - 100000
```

G_t is an accounting counterfactual that reprices the **same actual quantities** at reference opens without trading costs. It is not a separately compounded zero-cost strategy. This same-path definition makes the additive cost bridge exact up to floating-point rounding. Slippage is already embedded in actual-fill realized/unrealized PnL; its separate attribution is **not subtracted again** from C_t. Do not add realized PnL a second time to settlement cash.

The primary run's gross and adjusted quantities are therefore identical by construction. No separate gross-policy replay is part of the freeze. A different hypothetical replay that sized from its own gross equity would generate different quantities and must not be presented as G_t or reconciled merely by subtracting fees/slippage.

## 7. Frozen evaluation definitions (to implement in Task 7B-2B only)

### Valuation, returns and annualization

Keep post-open engine rows for execution auditing and mark the resulting account at each completed bar's close for performance sampling. The close valuation is a read-only `account.equity(close)` calculation on holdings after that bar's open fill; it does not change fill timing or basis. Previous close → next open movement belongs to the previously held position; open → close movement belongs to post-fill holdings. Entry fees and slippage belong to the bar in which execution occurs.

For either equity series E, bar return is E_close,t/E_close,t−1−1; use initial capital for the first denominator. Group bars by their **UTC bar-open calendar date**, so a 23:45 candle's close is the ending valuation of its own day, before any following-day opening fill. Daily, monthly and annual returns compound constituent bar returns (equivalently consecutive boundary-equity ratios). Include flat warmup days/months, partial active-window calendar periods and all years. Total return is ending equity / starting capital −1. No annualization of individual research-label spreads or overlapping Y_t labels is permitted.

For descriptive annualized Sharpe, use daily returns, zero benchmark, arithmetic mean / sample standard deviation (ddof=1) × sqrt(365). Compute separately for gross and adjusted series and each labeled window/scenario; primary is full-calendar, 1 bps adjusted excluding funding. Require at least two finite daily observations and positive standard deviation; otherwise unavailable. Serial dependence limits the annualization interpretation: no IID significance claim or standalone Sharpe pass rule.

If equity becomes nonpositive, report its time and value, retain accounting evidence, and fail viability. Ratios with nonpositive denominators and subsequent compounded-return/Sharpe summaries are unavailable, not silently clipped, reset or forward-filled. Preserve the engine's open-event halt semantics; a nonpositive close valuation is also an explicit invalid economic outcome, not a fabricated liquidation or modification of engine state. Report the incomplete economic interpretation rather than presenting a recovered series as a valid viable account.

### Required metric set

| Metric | Definition/convention |
| --- | --- |
| Gross and adjusted PnL/return | Same-path definitions above; absolute USDT and percent, always excluding funding |
| Cumulative equity | Initial capital plus all sequential close valuations; retain open snapshots for fill-cost reconciliation |
| Maximum drawdown | Running peak including initial capital; loss fraction 1−E/peak, not capped at 100%; primary uses close equity. Intrabar worst drawdown is unknown |
| Largest drawdown period | Earliest deepest trough on ties; associated most recent preceding running-peak timestamp, first subsequent recovery to that peak, or unrecovered endpoint. Report peak-to-trough and underwater duration |
| Annual/monthly returns | UTC compounded returns, every calendar group shown; no adverse period exclusions |
| Executed notional | Sum abs(fill quantity × actual fill price), including terminal close and full reversals |
| Turnover | Sum over fills of executed notional / positive pre-fill equity. One-way convention; reversal includes both legs. Also report daily totals and total divided by evaluated calendar days |
| Nonzero fills | Number of actual nonzero Fill records; a net reversal is one fill with separate closing/opening attribution |
| Target weight statistics | Mean/median absolute finite raw decision targets; exclude warmup NaNs and disclose count. Report terminal override separately; never disguise warmup missing values as alpha zero |
| Realized exposure statistics | Equal-time post-open abs(quantity × reference open / post-fill equity); full and active windows, including flat observations. Nonpositive-equity weights unavailable. Report mean, median and maximum |
| Long/short exposure | Time fractions by actual post-open quantity sign and average signed/absolute exposure; report flat separately |
| Long/short contribution | Attribute reference-price movement to actual signed holdings in each gap/intrabar segment. Allocate fill fees/slippage to closing and opening sides by executed absolute quantity; reversals split across sides. Long + short gross contributions minus assigned costs must reconcile to adjusted PnL |
| Fees/slippage | Cumulative USDT, daily totals and fraction of starting equity; report cost bridge versus gross advantage and expose cost-driven losses |
| Worst day/distribution | Minimum daily adjusted return and date; retain full daily series; counts, mean, median, sample std, and linear 1/5/10/50/90/95/99 percentiles |
| Tail losses | For fraction p=1% and 5%, average the worst ceil(p×n) daily returns; report count, signed mean and loss magnitude max(0,−mean). Require n≥100/20 respectively; otherwise unavailable. All observations remain in headline equity |
| Halts/invalid states | Count first transition into latched halt, timestamp, equity, retained quantity, rejected target and any terminal residual; list nonpositive close valuations and input failures separately |

Target and realized statistics describe different objects; do not substitute one for the other. All averages are arithmetic unless stated otherwise. Cost sensitivities are presented together with yearly/monthly behavior, drawdown and tails; a large Sharpe alone cannot establish viability. This task implements no metric calculations.

## 8. Preregistered Development review and holdout gate

This is a research-stage gate, not trading thresholds, a guarantee of returns or a license to tune. Freeze these rules before any historical strategy output:

1. **Integrity prerequisite:** all accounting, causal timing, period boundaries and source/config fingerprints verify; every cost scenario and required metric is reported; no invalid-state halt, nonpositive equity, fabricated terminal fill or unexplained reconciliation discrepancy. Otherwise no-go for the reported run or inconclusive pending an error audit, never a clean pass.
2. **Economic screening:** both primary 1 bps and conservative 2 bps scenarios must have strictly positive full-Development trading-cost-adjusted total PnL, excluding funding. A positive gross result or a positive 0 bps result alone is insufficient. Failure is no-go for advancing this frozen prototype; do not rescue it with another N/W, mapping, scenario, lower fees or tail removal.
3. **Cost/turnover review:** report the actual notional and turnover behind that screening, the fee/slippage bridge and all scenario changes. The positive 2 bps gate is a fixed cost stress, not proof of realistic market impact. No empirically verified capacity or spread data means achievable execution remains unverified. If a credible execution assessment cannot support the turnover assumptions, the holdout-readiness conclusion is inconclusive, not pass.
4. **Risk/tail review:** maximum drawdown, duration, worst day and tail-loss averages must satisfy owner-precommitted capital-loss/risk limits, with all annual and monthly outcomes disclosed. No such numeric owner budget was supplied in Tasks 7A–7B-2A. Do not invent one, derive it from favorable Development results or silently treat profitability as sufficient. Record risk acceptance as **unresolved** until the owner registers the limits; preferably before Task 7B-2B, necessarily before any holdout-readiness decision. If results are seen first, disclose that exposure when setting any later budget and do not call the budget preregistered for Development.
5. **Funding and holdout readiness:** excluded/unverified funding cannot establish fully net perpetual economics. Even if Development screening passes, the outcome is at most **candidate for preparing a separate 2025 strategy holdout freeze**, contingent on the risk budget, execution assumptions and funding policy/evidence being resolved. No automatic OOS access is authorized. A funding-inclusive claim requires verified inputs or an explicitly supported preregistered conservative treatment; unspecified funding is not zero.

Thus the Development experiment can reject the frozen prototype or justify further holdout preparation, but cannot by itself certify a go to live trading or an unconditional go to 2025. This is consistent with Task 7A's outstanding risk/funding requirements while allowing the explicitly requested incomplete-economics Development experiment.

2025 remains a partially exposed alpha-level holdout: earlier raw momentum-reversal work used it; the rolling alpha/strategy has not been evaluated there. Before its first strategy test, separately freeze the exact source/config, costs, funding, risk gates, warmup, initial/terminal positions and metrics. Archive all results and make no favorable changes after seeing them. A failed result does not authorize 2026 access. Final OOS [2026-01-01,2026-07-01) remains untouched until the research/validation process is completed and its evaluation is separately authorized.

## 9. Implementation boundary and limitations

Task 7B-2B still needs an authorized Development adapter and the metric/report implementation above. Existing engine methods are sufficient for this intended baseline; Task 7B-2A changes neither the engine nor the alpha. Its funding interface remains available but unused by the configured experiment. No historical fee/rate data, margin mechanics, order-book model or contract rounding is inferred.

The freeze tests use synthetic prices/targets and code/document bytes only. They verify exact values, immutable types, rejection of overrides, alpha warmup, causal timing, fee/slippage units, funding labels, deterministic serialization and byte fingerprints. Tests do not run a BTC strategy or calculate its performance. Validation logs live separately from this document so test results do not change the frozen protocol hash.

Stop after configuration, documentation and verification. No historical backtest, performance metric computation, OOS access, alpha/engine modification, optimization, new filters, commit or push in Task 7B-2A.

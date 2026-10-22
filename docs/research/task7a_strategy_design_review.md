# Task 7A — Research decision review and minimal strategy design

Date: 2026-10-09 (Asia/Taipei). Specification: `task7a-minimal-v1`.

## 1. Executive summary

**Decision: PROCEED TO MINIMAL PROTOTYPE.** This is a recommendation for a future Development-only implementation task, not permission to trade or a claim of profitability. Task 7A implements nothing and runs no backtest.

Freeze one transparent baseline: the existing causal Rolling Rank Reversal Alpha, **N=16, W_days=90 (W=8640)**, mapped directly to signed target exposure **w_t=A_t**. Select these parameters using the lower central entry of each sorted predefined grid, independently of measured performance. Reconsider exposure at every completed 15-minute bar; H remains a research-label horizon and does not determine a holding period.

The completed work supports predictive rank information. Ordinary conditional mean advantages are small, inconsistent and sensitive to tails and block length. Executable profitability remains untested. The useful next question is whether a faithful accounting prototype exposes an economic failure after turnover and costs, rather than whether another parameter combination has a stronger research statistic.

The structural choices below are frozen for the first prototype. Historical cost inputs, contract specifications, starting capital and an owner-defined risk budget still require verification and registration before an economic run. This document is **not yet an executable holdout manifest**. Missing inputs must not silently become zero costs or optimistic execution assumptions.

Terminology throughout: **Fact** means supported by the saved experiments; **Recommendation** is a design decision made here; **Unverified assumption** requires evidence or explicit scenario labeling before use.

## 2. Evidence review and consistency

Only saved Development reports, result tables and metadata are reviewed. No experiment is rerun and no market-data file is opened for Task 7A.

| Completed work | Established facts | What it does not establish |
| --- | --- | --- |
| Task 6A | Spearman positive in 100/100 cells; Pearson positive in 83/100; median Spearman 0.0443786066 | Independent confirmation, calibrated expected returns, profitable exposure sizing |
| Task 6B-1 | Ordinary Q5−Q1 spread positive in 68/100; median 0.5405555979 bps; 2023 positive in 14/100 | An executable long-short return or sufficient compensation for costs |
| Task 6B-2 | Both 5% and 10% trimmed spreads positive in 100/100; medians 3.011087 and 4.988917 bps; all 32 negative ordinary spreads turn positive under either trim | Permission to remove trading losses; proof of a particular economic cause or regime explanation |
| Task 6B-3A | Nine pilot cells, four L values, B=1000; Spearman CIs above zero in 36/36 settings; ordinary spread CIs contain zero in 34/36; no cell has a positive spread CI at every L | Validity of a chosen block length, joint confidence across cells, or strategy profitability |

The two positive spread exclusions occur at different cell/L settings. One lower bound is only approximately 0.002517 bps. Neither is a selection rule. L=4096 remains unproven as sufficient; interval widths change in both directions, and the dependence diagnostics inspected lags only through 1024. Bootstrap results are conditional on frozen alpha and original quintile labels. Related cells, overlapping targets and repeated seeded settings are not independent evidence.

Ordinary yearly spreads were positive in 74/95 valid cells in 2020, 88/100 in 2021, 72/100 in 2022, 14/100 in 2023 and 70/100 in 2024. Annual groups retain global Development quintile memberships. The 365-day warmup leaves small or empty 2020 groups; Task 6B-2 has only 90 valid 5%-trimmed 2020 cells versus 95 ordinary cells because some groups cannot remove a single observation per tail. Those denominators are intentional, not contradictory findings.

Three distinct claims must remain separate:

1. **Predictive rank association:** higher alpha tends to align with higher ranked future returns in these Development samples. This is supported descriptively, with the stated dependence/inference limitations.
2. **Conditional mean-return advantage:** group means account for return magnitudes. Their differences can be negative even when rank association, median differences and positive-return frequencies are positive. The evidence here is weak and distribution-sensitive.
3. **Executable profitability:** requires actual filled exposure, timing, turnover, fees, slippage, funding and capital constraints. None of Tasks 6A–6B-3A tested it. A Q5−Q1 spread is neither the return of sign-only exposure nor that of proportional exposure.

### Local sources and audit scope

- [Task 6A report](../../.cache/task6a_rolling_rank/run_20261007T094924Z/TASK6A_REPORT.md), `cells_100.csv`, `quintiles_100.csv`, and metadata.
- [Task 6B-1 report](../../.cache/task6b1_magnitude/run_20261008T080832Z/TASK6B1_REPORT.md), `magnitude_100.csv`, `yearly_500.csv`, and regression verification.
- [Task 6B-2 report](../../.cache/task6b2_diagnostics/run_20261008T084336Z/TASK6B2_REPORT.md), `distribution_100.csv`, `yearly_distribution.csv`, and verification.
- [Task 6B-3A report](../../.cache/task6b3a_pilot/run_20261008T090528Z/TASK6B3A_REPORT.md), `pilot_bootstrap_36.csv`, `original_verification.csv`, and verification.

These `.cache` artifacts are local and may not travel with this document. Preserve their immutable copies and hashes in the eventual experiment manifest. The common recorded Development data fingerprint is `5107dc17f2d0d234b013008bdc8afbe9ee769b97405fdc7c1fc5c4865bc1f551`; it identifies the recorded canonical Development representation, not an independent certification of market data.

Saved verification records report exact cross-task agreement for ordinary spreads and counts, and Task 6B-2 rank-product means agree with Task 6A Spearman within 2.09e-17. Task 6B-3A records 54 exact original-statistic/count matches and exact reconciliation of summary statistics to its saved replicates. Review-time consistency checks are recorded at the end of this document; they concern saved results only.

## 3. Go/no-go reasoning

| Consideration | Assessment | Design consequence |
| --- | --- | --- |
| Rank information | Broad descriptive consistency | Enough motivation for a small falsifiable accounting prototype |
| Ordinary means and tails | Weak, uneven and tail-sensitive | Retain every realized gain and loss; do not use trimmed results in an equity ledger |
| Serial dependence | Strong at short lags, unresolved longer-term inference | No IID confidence claims; no Sharpe-only decision |
| Cost exposure | Frequent exposure decisions may incur material turnover | Measure filled turnover and cost drag explicitly; no claim that 0.5406 bps is a fee budget |
| Profitability | Unknown | Prototype is an investigation, not deployment approval |
| Selection risk | Many inspected N/W/H cells, no justified optimum | Freeze one mechanical choice; no performance competition or retries |

More statistical research may help inference, but it is not a prerequisite for discovering an obvious implementation or cost failure in a descriptive Development prototype. This decision does not reverse the recommendation to defer the full 100-cell bootstrap: that experiment remains unrun and is unnecessary to implement the minimal accounting model. Conversely, present evidence does not justify abandoning the entire alpha family as proven unprofitable.

## 4. Minimal strategy architecture and frozen alpha

Reuse unchanged:

`X_t(N) = Close_t / Close_(t-N) - 1`

`P_t = (count(previous W valid X < X_t) + 0.5*count(previous W valid X == X_t)) / W`

`A_t = 1 - 2*P_t`

The current observation is excluded from its reference window. Exactly W prior valid momentum observations are required. Preserve the existing missing-value and warmup semantics. The research grids remain N=[4,8,16,32,96], W_days=[30,90,180,365], H=[1,2,4,8,16]; no new alpha family, thresholds or filters are introduced.

The future implementation needs only these separate responsibilities; this is not authorization to scaffold a broader framework:

| Stage | Input and output | Required boundary |
| --- | --- | --- |
| Alpha | Completed historical candles → causal A_t | Existing primitives; never execution APIs |
| Target | A_t → desired signed equity exposure w_t | Pure mapping; not an order or fill |
| Order | Target, decision-time equity/price, actual filled position → quantity delta | Contract constraints and risk checks separate from alpha |
| Fill | Pending order, next-open benchmark, cost model → executed quantity/price and fees | Desired position never counted as filled |
| Ledger | Actual positions, prices, fills, fees and supported funding → equity and returns | Self-financing cash flows, no use of overlapping research labels as a strategy return series |

No broker connections, live execution, portfolio ensemble, optimization, stop-loss or take-profit rules belong in this prototype.

## 5. Position mapping recommendation

| Mapping | Merits | Limitations |
| --- | --- | --- |
| `w_t=sign(A_t)` | Very simple directional interpretation; makes no cardinal sizing distinction between nonzero signals | Almost always full intended exposure; arbitrarily small sign changes can demand a full reversal; rank evidence does not justify identical sizing for weak and strong signals |
| **`w_t=A_t` (primary)** | Identity map, bounded in [-1,1], no fitted coefficient or cutoffs; exposure approaches zero continuously | Rank distance is not calibrated expected return or optimal risk sizing; magnitude changes cause rebalancing even without a sign change; lower turnover or risk is not established |

Recommendation: use proportional exposure for the first prototype because it preserves the existing signal scale without an additional discontinuity or fitted sizing rule. This is a modeling choice, not a conclusion inferred from historical strategy returns. Do not backtest both mappings and retain the better one. Sign-only is a documented alternative, not an additional run in the first implementation scope.

`w_t` means **desired signed BTC-equivalent notional divided by net marked account equity at the decision time**. Positive means long, negative short; absolute intended exposure is at most one times that equity. It is not a BTC quantity, a contract count, a leverage setting or a guarantee that realized exposure cannot exceed one after price moves or costs.

| Event | Frozen behavior |
| --- | --- |
| Alpha NaN during initial warmup | Flat; no opening orders. Preserve NaN in diagnostics rather than pretending the alpha was zero |
| Alpha exactly zero | Target zero; submit only the quantity needed to close any actual position |
| Alpha changes sign | Target changes sign; close the existing side before opening any opposite residual; charge costs on all executed quantity |
| Alpha changes magnitude with the same sign | Recompute the target each bar and submit the quantity difference, including decreases; no deadband or minimum-alpha threshold |
| Alpha unchanged | Recompute desired quantity using current decision equity and price; quantity can still change as equity or price changes |
| Missing/invalid bar or unexpected post-warmup NaN | Fail the research run with an explicit data-integrity error. Do not fill gaps, carry stale signals into new trades, assume a free liquidation, or resume across the gap |
| Partial or rejected fill | Ledger changes only by filled quantity. Cancel the unfilled immediate-order remainder; record the deficit/rejection. At the next valid decision recompute from actual holdings, not from the previous desired holdings |

Contract rounding/minimum order rules, when verified, are disclosed execution constraints rather than hidden alpha filters. Unexpected values outside the mathematical alpha bounds are errors, not silently clipped signal changes.

## 6. Performance-independent parameter policy

For a sorted grid of m entries choose zero-based index `floor((m-1)/2)`. This yields **N=16** and **W_days=90**, hence W=8640. N corresponds to four hours of trailing candles; the window is 90 days on this complete 15-minute calendar. The even-sized W grid uses its lower central entry by the same rule, rather than choosing between 90 and 180 using results.

The rule is frozen here after Development evidence has been seen; it is performance-independent in construction but is not falsely described as preregistered before research. No per-cell score, IC, spread, hit rate or bootstrap exclusion is used to justify the selection. Do not inspect alternative strategy performance to change this choice. H is not selected for implementation: exposure is updated every bar with no fixed H-bar exit.

An equal-weight N/W ensemble could reduce reliance on one arbitrary configuration, but adds signals, joint warmup, aggregation and attribution choices and correlated components. A smallest-window baseline is simple but gives a different time-scale convention without stronger evidence. The central single configuration offers the shortest audit trail. No ensemble is implemented or evaluated here.

## 7. Execution and cost-model requirements

### Event timing and sizing

A bar stamped T covers [T,T+15 minutes). Its completed close and alpha become available at T+15 minutes. The next bar's open has that same clock time, but it is a **later logical execution event**. Record separate signal-bar timestamp, decision/availability timestamp, execution-bar timestamp and event ordering. Never execute the new alpha at bar t's open or apply it to the return that produced it.

At the close of t, mark actual holdings and determine net equity E_t after already accrued costs/funding. For a linear BTC-equivalent accounting convention, compute desired quantity `q*_BTC = w_t * E_t / Close_t`. Convert to exchange quantity using a verified contract multiplier and round toward zero on its valid quantity grid. Quantity is determined using decision-time information; do not size it using a future next-open price. The next-open gap can therefore make realized exposure differ from w_t.

At t+1 open submit the delta between desired quantity and actual filled quantity. Mark the old position across any close-to-open gap before the fill. Existing exposure then changes only through the fill event; the resulting position remains until a later actual fill, including across subsequent gaps. An exact next-open full fill is an **idealized bar-data benchmark**, not demonstrated achievable execution after computing the just-closed signal. Latency and unavailable opening liquidity remain limitations.

The initial fill model may assume full fills at the next-open benchmark adjusted adversely for slippage, explicitly labeled as an assumption. It must not claim volume or capacity validation from candle volume. Synthetic tests must exercise partial/rejected fills even if historical OHLCV cannot calibrate their frequency. Same-timestamp funding uses exposure held immediately before new fills under a documented conservative ordering, unless verified historical exchange event rules require another ordering registered before the run.

### Costs, contract and risk requirements

| Item | Requirement before an economically interpretable run |
| --- | --- |
| Maker/taker | Primary model assumes marketable/taker execution. No maker rebates, queue priority or passive-fill claims from OHLCV |
| Fees | Explicit historical applicable schedule/tier assumptions and provenance; charge each executed side on absolute filled notional, including entry, exit and reversals. Do not invent a numerical Binance rate |
| Slippage | Adverse price adjustment by order direction; declare benchmark and whether spread is included to avoid double charging. Freeze base and conservative sensitivity inputs before viewing performance |
| Funding | Use verified rates, settlement times, sign convention and applicable notional/mark reference. No fabricated constant rate or assumed regular schedule |
| Quantities | Record signed BTC-equivalent amount, exchange quantity, multiplier, rounding, minimum quantity/notional and filled notional. Historical rules and starting USDT capital must be explicit |
| Leverage/margin | No intentional exposure multiplier above the identity mapping. Check verified margin/collateral constraints at execution; disallow unsupported position increases and record failures. Exposure bounds do not replace margin accounting |
| Liquidation | One-times intended exposure does not eliminate liquidation risk, especially for short exposure or gaps. Historical mark prices, margin tiers and liquidation rules are needed for exchange-faithful modeling |

The reviewed canonical schema contains timestamp/open/high/low/close/volume only. It does **not** provide bid/ask, order-book depth, fee tier, funding, mark prices or margin rules. This is a statement about the reviewed inputs, not a claim that such datasets cannot exist elsewhere. Their availability and provenance remain unverified; no search through OOS market data is authorized to establish them here.

If funding or bid/ask data are unavailable, report gross returns and explicitly labeled scenario returns after fees and assumed slippage, **excluding funding where missing**. Such a series is not fully net exchange-realistic profit. A cost sensitivity table is not a replacement for identifying its assumptions. If liquidation/margin cannot be modeled reliably, describe the output as a linear-contract accounting scenario and withhold any deployability conclusion. Missing material inputs make an economic acceptance decision inconclusive; they are not zeros.

No optimized stop, loss cap, volatility target, signal threshold or regime rule is added. Data failures and execution/margin feasibility checks are operational constraints kept separate from alpha.

## 8. Future Development-only backtest evaluation plan

This section specifies a future task; no return or Sharpe is calculated in Task 7A.

Use only [2020-01-01,2025-01-01), starting flat with a registered USDT capital amount. Load and slice before all primitives. With complete data, the first valid alpha is row N+W; the first permitted fill is the following row's open. No pre-2020 warmup, backfill or research-label tail is used. Warmup is flat with zero trading turnover. Report both the full-calendar run and the explicitly dated post-warmup evaluation window; do not silently omit warmup or unfavorable years.

Freeze terminal handling: cancel new targets and flatten at the **last in-period bar's open**, a calendar-known terminal event (2024-12-31 23:45 UTC for Development). Charge exit costs. This deliberately forgoes the final 15-minute exposure and prevents reliance on the 2025 open; disclose this convention in metrics. A failed terminal fill leaves a marked residual and makes the run operationally incomplete, rather than inventing a successful close.

Use an actual quantity/cash-flow ledger. The old position earns movement until its actual replacement fill; the new position earns subsequent movement. Derive interval returns from consecutive marked equity observations, including fees, adverse fills and supported funding exactly once. Never sum overlapping Y_t(H) labels, treat qcut spreads as returns, or substitute trimmed returns. Reconcile starting equity plus all ledger cash flows and mark changes to ending equity. Keep signed long and short price contributions and their execution/funding costs attributable.

Required reporting:

| Category | Predefined output/convention |
| --- | --- |
| Gross and net | Same actual quantity path; gross price contribution and explicit fee/slippage/funding bridge. Label unsupported components; separate sensitivity scenarios without choosing a winner |
| Equity and return | Cumulative marked equity, total return, 15-minute equity returns and compounded daily UTC returns; no external deposits assumed |
| Sharpe | Descriptive annualized Sharpe from daily net returns: mean / sample standard deviation times sqrt(365), zero benchmark return stated explicitly; unavailable for zero variance or inadequate observations. Serial dependence limits this scaling; no IID significance claim |
| Drawdown | Maximum drawdown from the full marked equity path, duration and recovery; bar data cannot establish the true intrabar worst drawdown |
| Turnover and costs | Sum of absolute executed notional divided by corresponding positive pre-fill equity; state this one-way convention, so a full reversal counts both legs. Fee, slippage and supported funding totals and drag |
| Direction and time | Long/short contribution and cost attribution; every Development year shown, including partial first year, flat warmup and terminal flatten; no calendar exclusions |
| Exposure/fills | Desired and realized exposure distributions, average absolute exposure, time long/short/flat, reversals, fills, rejected/partial orders, residual quantities and holding durations |
| Tail losses | Worst bar/day returns, largest loss episodes, loss quantiles and average loss in the specified worst 1% and 5% of daily observations; explicit small-sample conventions. Retain all losses in headline equity |

Freeze scenario numbers and capital before any Development economic output. Do not tune them to break even, select a better mapping, or optimize N/W after inspecting results. Gross-positive but plausible-cost-negative results are a failure of the tested prototype, not permission to reduce cost assumptions. Sharpe alone is never a viability gate; data integrity, costs, drawdown, tails, exposure feasibility and yearly concentration must also be reviewed.

Future implementation tests should cover causal prefix invariance, warmup, distinct decision/fill events, long/short accounting, reversals, fees on both legs, adverse slippage, funding event ordering, partial fills, rounding, missing data, terminal liquidation and exact ledger reconciliation. These are requirements for the future code task, not tests added for this document.

## 9. Holdout freeze protocol

2025 is a **partially exposed Alpha-level holdout**: prior work evaluated the original momentum-reversal feature, but not the new rolling alpha or its strategy. Disclose this history in every future result. It is not a completely untouched independent dataset. Final OOS [2026-01-01,2026-07-01) remains untouched until the strategy research and validation process is complete and a separate final evaluation is authorized.

Before the first 2025 alpha/strategy run, register an immutable manifest containing:

1. This alpha definition, proportional mapping, mechanical N/W rule and resulting N=16/W_days=90; no H-based holding period, ensemble or extra trading filters.
2. Signal/decision/fill ordering, quantity sizing, contract conventions, initial capital and flat initial holdings, margin checks, fill/partial-fill policy and last-in-period-open flattening.
3. Numeric base and conservative fee/slippage assumptions, funding provenance/coverage, mark/margin inputs, cost-scenario scope and owner risk budget. Any missing required field blocks the holdout launch.
4. Warmup policy: permit preceding Development history only to initialize the causal alpha, carry no Development position/equity into 2025, start flat with the frozen capital, and allow the first 2025 open to use the just-completed 2024 bar's alpha. No 2025 information enters initialization. Development history is context only and contributes no holdout performance. The end-of-2025 terminal fill must not use any 2026 price.
5. The complete metrics and attribution conventions above, all scenario outputs to be reported, and the decision gates below. Any formal uncertainty claim requires a separately frozen dependence/multiplicity method; no automatic reuse of a supposedly validated L=4096.
6. SHA-256 fingerprints of source, serialized configuration, this design document, dependency versions, cost sources and authorized input data partitions; timestamp the freeze before accessing holdout prices. Hash Development and holdout partitions separately so no fingerprint process reads Final OOS. Preserve one immutable run record and full output, including failures.

### Predefined decision gates

These are research acceptance criteria, not trading thresholds or new signal filters.

- **Before launch:** all manifest fields resolved; meaningful net costs/funding coverage established or an explicit conservative supported bound registered; owner specifies an acceptable drawdown/capital-loss budget before seeing the holdout. Do not choose that number from the strategy's historical drawdown. No unresolved ledger, data, timing or margin errors. Otherwise **do not access 2025**.
- **Candidate for further validation:** positive total return after all applicable base costs and after the preregistered conservative cost scenario; no insolvency, unsupported liquidation, material reconciliation failure or violation of the owner-frozen risk budget. Report all yearly/directional/tail outcomes even if these gates pass. Passing authorizes consideration of the next validation stage only, not live trading or a claim of proven alpha.
- **No-go for this frozen prototype:** nonpositive net return in the base or conservative scenario, or a verified risk/operational gate failure. Do not rescue the same holdout by choosing another N/W, mapping or L, removing tails, or weakening costs.
- **Inconclusive:** missing material costs, inability to establish feasible fills/margin, or compromised data/protocol. Do not reclassify an incomplete result as a pass. Any software correction requires a documented error audit and disclosure that the holdout has been seen; a rerun is not a fresh independent test.

The owner-defined risk budget and numeric cost manifest are deliberately unresolved here because the repository evidence does not supply them. Their completion is mandatory before holdout access, not a discretion to set them after results. This prevents presenting the structural freeze as a completed holdout authorization.

Once 2025 is observed, archive the result and do not modify this strategy to improve its 2025 outcome. A changed strategy is a new research version with a compromised 2025 holdout; it needs a separately justified future validation plan. A failed 2025 result does not authorize opening 2026 H1. Final OOS access always requires a separate explicit task after the full freeze and validation review.

## 10. Open questions, limitations and next task

Unverified requirements are the historical execution/cost datasets, fee applicability, starting capital, contract/margin specifications, risk budget and achievable next-open execution. The identity mapping is not calibrated to expected return; its exposure and turnover must be measured rather than inferred from IC. Tail behavior, serial dependence, time variation, capacity and the validity of inference remain open. Success on Development would remain exploratory, including for this mechanically selected configuration.

**Recommended next implementation task:** build and test one small, deterministic, Development-only target/order/fill/ledger prototype using this frozen identity mapping and N=16/W_days=90. First validate accounting on synthetic cases; register the required cost and capital inputs before a real Development economic run. Keep unavailable-cost outputs explicitly incomplete. Do not implement a parameter search, competing mapping run, ensemble, full-grid bootstrap, OOS test or live execution.

Task 7A changes this document only. No backtest, strategy PnL/Sharpe calculation, experiment rerun, alpha modification, OOS access, commit or push is part of this task.

### Task 7A review-time verification

Read-only checks on the saved CSVs reproduced the headline counts and medians in Section 2. They verified identical 100-cell keys/order; exact Spearman agreement between Task 6A and 6B-1; exact ordinary spreads derived from Task 6A quintile means versus Task 6B-1; exact full-sample and yearly ordinary spread agreement between Task 6B-1 and 6B-2, including unavailable yearly values; and exact agreement of all 36 pilot original statistics with Task 6B-1. Pilot above-zero flags agree with their saved lower bounds. All four metadata files record the same Development data fingerprint.

No inconsistency was found in these checks. Previously saved verification records were inspected as supporting evidence; the original market calculations and bootstrap draws were not rerun. This is an internal saved-artifact consistency review, not a new independent audit of market-data provenance or statistical validity. Documentation was reviewed for timing, units, warmup, cost omissions and holdout gates; no code tests were created or rerun for this documentation-only change.

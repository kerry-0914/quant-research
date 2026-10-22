# Task 7B-1 — Synthetic execution and accounting engine

Date: 2026-10-09 (Asia/Taipei). Synthetic infrastructure only.

## Scope and relationship to Task 7A

The engine implements externally supplied target exposure → signed order → deterministic fill → linear perpetual accounting. It imports no alpha, momentum, rolling-rank, market-data loader or exchange client. It calculates no historical BTC performance, Sharpe, parameter selection or trading filters. Task 7A's N=16/W_days=90 and identity alpha mapping remain outside the engine and are not evaluated here.

Task 7B-1's explicit instructions supersede two details of [Task 7A](task7a_strategy_design_review.md):

- **Sizing:** Task 7A froze quantity at the decision close. This engine instead receives a previously decided weight and converts it to quantity at the eligible execution open using that open's pre-trade marked equity and reference price, as Task 7B-1 explicitly requires. The weight is not recomputed from the new price. This change must be reconciled in any future strategy/holdout manifest; Task 7A has not been silently rewritten.
- **Unavailable targets:** the generic engine treats None/NaN as no decision and preserves existing holdings. A future strategy adapter may still reject an unexpected post-warmup missing alpha as Task 7A specifies. It must not represent a missing alpha as an explicit zero target.

No earlier research or design artifacts are changed. The engine uses BTC-equivalent quantities with a unit linear USDT-per-price-change multiplier; this is an accounting convention, not a verified historical exchange contract specification.

## API and separation

- [execution.py](../../src/quant_research/backtest/execution.py): immutable `TargetDecision`, `Order`, `FillModel`, `Fill`; pure `target_quantity`, `make_order` and `price_fill` functions.
- [ledger.py](../../src/quant_research/backtest/ledger.py): immutable `Account`, funding events/postings and ledger rows; pure `apply_fill`/`apply_funding`; `SyntheticEngine` for event sequencing, transactional state updates and duplicate-funding protection.
- [Synthetic tests](../../tests/backtest/test_synthetic_engine.py): hand-calculated outcomes and an independent exact-rational reference. All dates, prices, exposures and costs in these tests are invented inputs.

Typical synthetic-only usage:

```python
from datetime import datetime, timedelta, timezone
from quant_research.backtest.execution import FillModel, TargetDecision
from quant_research.backtest.ledger import SyntheticEngine

signal_open = datetime(2000, 1, 1, tzinfo=timezone.utc)
engine = SyntheticEngine(100000, FillModel(taker_fee_rate=0, slippage_bps=0))
row = engine.open(
    signal_open + timedelta(minutes=15),
    price=100,
    decision=TargetDecision(signal_open, weight=0.5),
)
# This synthetic zero-cost, zero-funding example holds 500 BTC-equivalent units.
# Perpetual cash remains 100000; no 50000 notional purchase is deducted.
```

The example's zero costs and absence of funding are test assumptions, not historical claims. Fee and slippage configuration must always be supplied explicitly.

## Decision availability, event ordering and order lifecycle

Bar stamps are UTC candle **open** times on a 15-minute grid. `TargetDecision.signal_bar_open` identifies the completed signal bar; `available_at` is its open plus 15 minutes. The engine accepts that decision only at precisely the next open. Earlier and stale use are rejected. This deliberately narrow baseline does not implement a delayed-order queue.

Equal clock times do not collapse the logical events: signal bar closes → external weight becomes available → next-open execution reference becomes observable → funding/pre-trade valuation → quantity/order → fill → post-fill ledger. The engine stores the signal-bar timestamp, decision-availability timestamp and fill timestamp separately. It cannot verify how an external caller produced a weight; tests ensure it cannot execute the supplied decision early.

For each `open(timestamp, price, decision, funding_events=..., fill_fraction=...)` call:

1. Validate the entire request, chronological open, target timing and funding batch. Invalid input raises `ValueError` and leaves account, history and consumed event IDs unchanged.
2. Apply explicitly supplied funding events in chronological order on the position held since the previous open, including funding at the current open **before** any new fill.
3. Mark that old position at the current open. Pre-trade equity includes all realized PnL, fees and funding already recognized, plus unrealized PnL through this reference price.
4. If equity is nonpositive or a previous halt is latched, generate no new order. Otherwise interpret the supplied target.
5. Convert a valid weight to desired quantity; subtract actual held quantity to create the signed order. Price and apply the executed portion only.
6. Cancel any unexecuted remainder immediately. Record the result and commit the immutable account/row. No stale unfilled quantity is carried into the next decision.

The default outcome is a full fill. `fill_fraction` is an optional externally supplied synthetic outcome in [0,1], allowing deterministic partial/zero-fill tests. It is not a volume, liquidity or capacity estimator. Subsequent target orders always use actual holdings. A reversal is one signed net order: its fill first closes as much of the old side as possible and only then opens the opposite residual. Fees cover the entire executed quantity once, equivalent to charging both reversal portions.

Open events must strictly increase. Intermediate funding timestamps are allowed between them because this engine cannot fill between two supplied opens; the held quantity throughout that interval is known. Sparse synthetic event sequences do not imply that a future historical adapter may ignore missing candles. That adapter must enforce its own complete input calendar. This engine neither interpolates prices nor reads OHLCV.

## Target units and fill pricing

`target_weight` is signed desired notional / **pre-trade equity at the execution reference**. Bounds [-1,1] are validated rather than clipped; there is no additional leverage multiplier.

```text
pre_trade_equity = cash_balance + current_qty * (open_price - entry_price)
target_qty = target_weight * pre_trade_equity / open_price
order_qty = target_qty - current_qty
fill_qty = order_qty * fill_fraction
buy fill_price  = open_price * (1 + slippage_bps / 10000)
sell fill_price = open_price * (1 - slippage_bps / 10000)
fee = abs(fill_qty * fill_price) * taker_fee_rate
```

The scalar target is fixed by the prior-bar decision; only conversion to quantity uses the execution reference. The reference is not the adverse fill price. Post-fill equity includes execution costs, so realized exposure weight can exceed the target's magnitude and even one; the target bound is not a margin or liquidation guarantee. Repeating the same weight can require rebalancing when equity or reference price changes.

Exact zero order quantity produces no fill and no fee. There is no epsilon deadband, hidden rounding or signal threshold. Computation uses finite floating-point numbers; hand calculations and reference comparisons use numerical tolerances for representation error. Exchange quantity steps, minimum notional and rounding are not assumed without supplied specifications.

Fee rates must be finite and nonnegative. Slippage must be finite in [0,10000) bps, keeping adverse sell prices positive. These are input-validation bounds, not calibrated market costs. This is taker-only execution, with no maker rebates or queue model.

## Accounting identities

The account uses average entry price. Increasing a position updates its quantity-weighted entry price. Reducing it realizes the closed quantity's price difference with the sign of the old position; remaining inventory retains its entry price. A full close sets quantity and basis to zero. A reversal realizes the old position before establishing the residual at the fill price.

```text
cash = initial_equity + cumulative_realized_pnl - cumulative_fees
       + cumulative_funding_cash_flows
unrealized_pnl = signed_quantity * (mark_price - average_entry_price)
equity = cash + unrealized_pnl
signed_notional = signed_quantity * mark_price
gross_notional = abs(signed_notional)
actual_weight = signed_notional / equity  [only when equity > 0]
```

Opening perpetual notional does not reduce cash as a spot purchase would. Realized PnL is already included in cash and is not added again to equity. Funding is an independent settlement cash flow, not a fee or trading PnL. Fees are charged once, outside the price basis.

`cumulative_slippage` accumulates `fill_qty * (fill_price - reference_price)`: positive for adverse buys and sells. Slippage already affects realized/unrealized PnL through actual fill prices. Its separate attribution must **not** be deducted again. At an unchanged reference mark, a fill changes equity by minus its fee minus its slippage impact. Tests verify this conservation principle and the cash/equity identity.

Each open ledger row records cash, signed quantity, basis, cumulative realized PnL, unrealized PnL, fees, slippage attribution, funding, pre/post-trade equity, gross/signed notional, desired/actual weights, order/fill, cancelled signed quantity, funding postings, status and halt flag. The rows are available as an immutable tuple; account and individual records are frozen dataclasses.

## Funding interface

`FundingEvent(event_id, timestamp, cash_per_signed_btc)` is explicitly supplied by the caller. Settlement is `held_signed_quantity * cash_per_signed_btc`. Positive per-unit cash credits a long and debits a short; a negative amount does the reverse. This is a signed cash-per-unit interface, **not** an exchange funding-rate convention. Any conversion from historical rate and mark into this input would require separate verified data and rules; nothing is inferred from candles.

Events in a batch must be chronological and in `(previous_open, current_open]`; before the first open only events at that first timestamp are accepted, on initially flat holdings. Multiple distinct events at the same timestamp retain input order. All events precede the current fill, so a reversal or flatten at a funding timestamp settles on the old holdings, not the desired holdings. Each posting records its own timestamp, ID, actual held quantity and signed cash flow. These postings are auditable even when an intermediate funding time has no price mark or equity snapshot.

`SyntheticEngine` rejects duplicate IDs both within a batch and across completed calls. No duplicate is silently charged again or dropped. Zero-flow events still consume their ID; flat holdings generate a zero cash flow. The pure `apply_funding` arithmetic helper intentionally has no event history; use the engine for exactly-once event application. Omitting events is an explicit synthetic no-funding scenario, not evidence that historical funding was zero.

## Missing targets, invalid inputs and insolvency

- `None` or numeric NaN target means **no new decision**; preserve actual holdings, continue marking and post supplied funding. Ledger target is `None`, not zero. No stale target is reused.
- An explicit zero target requests flat. During initial warmup, unavailable targets therefore remain flat only because initial holdings are flat.
- Infinite weights, out-of-bounds weights, nonpositive/nonfinite prices, nonfinite capital, fees or funding, invalid fractions and invalid timestamps are rejected. Initial equity must be positive. Nonfinite computed results are rejected transactionally.
- At an observed open, nonpositive pre-trade equity latches a halt before order creation, including an otherwise requested close. Costs can also make post-fill equity nonpositive; the actual fill is retained and the halt is latched afterward.
- Once halted, later calls can record marks/funding but never resume trading, even if equity recovers. Holdings are retained and actual exposure weight is unavailable at nonpositive equity. There is no invented liquidation fill or free bankruptcy close. The status denotes the latched cause, not necessarily the latest equity sign.

Only supplied open marks are observed. The engine does not detect intrabar insolvency, model maintenance margin, margin calls, liquidation, insurance losses or exchange solvency rules. A retained insolvent position is an accounting limitation to be disclosed, not an executable account state promised by an exchange.

## Synthetic worked example

Use initial equity 100000 USDT, target +0.5, reference price 100, synthetic taker fee 0.001 and slippage 100 bps. These deliberately simple values are not historical Binance assumptions.

| Event | Quantity | Cash | Realized PnL | Unrealized PnL | Cumulative fees | Cumulative slippage | Equity |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Buy 500 at 101, mark at reference 100 | 500 | 99949.50 | 0 | -500 | 50.50 | 500 | 99449.50 |
| Later reference 110, no new decision | 500 | 99949.50 | 0 | 4500 | 50.50 | 500 | 104449.50 |
| Explicit flat: sell 500 at 108.9, reference 110 | 0 | 103845.05 | 3950 | 0 | 104.95 | 1050 | 103845.05 |

The full round trip gains 5000 from reference-price movement, loses 1050 through adverse fills and pays 104.95 in fees, leaving 3845.05 above initial equity. Subtracting the 1050 slippage attribution again would be incorrect. No funding event is supplied in this worked example.

## Independent verification and limitations

The independent test reference keeps separate exact-rational lots, closes each proportionally, and computes realized PnL from individual entry prices. It does not call the engine's average-cost update. A second, virtual trade-cash-plus-inventory identity verifies total equity from signed trade cash flows; this virtual balance is a verification device, not the actual perpetual settlement balance. Across increases, reductions, both reversal directions, funding and fees, tests compare cumulative realized PnL, unrealized PnL, fees, funding and equity. Important opening/closing, cost and funding cases also have manually calculated expected numbers.

This is a small in-memory model, not a broker simulator. It has no historical adapter, exchange connectivity, data ingestion, alpha calculation, calibrated liquidity/latency, quantity rules, margin/liquidation mechanics, return analytics or strategy performance report. The full-fill next-open convention and supplied partial fractions are synthetic assumptions. Costs, funding and starting capital must be separately registered and verified before any future historical economic evaluation. Neither OOS interval nor historical BTC prices are accessed by this implementation.

## Validation checkpoint

- Focused: `.venv/Scripts/python.exe -m pytest tests/backtest -q` — **60 passed in 0.20 seconds**.
- Full suite: `.venv/Scripts/python.exe -m pytest -q` — **584 passed in 46.91 seconds**.
- Logs: [focused](../../.cache/task7b1_synthetic/focused.txt) and [full suite](../../.cache/task7b1_synthetic/full.txt).
- Verified: cash/realized/fee/funding reconciliation; equity equals cash plus unrealized PnL; independent rational lot-book agreement; virtual trade-cash conservation; adverse slippage embedded exactly once; reversal basis reset; paired decision/fill timing; funding exactly once through the engine; deterministic repeated execution.
- The first focused run had one strict decimal equality assertion fail on a floating-point reversal quantity differing by about 6e-14. The hand expectation was retained with a numerical tolerance; no economic formula was changed to satisfy it.
- No new dependency, historical-data access, experiment rerun, alpha change, commit or push. Existing research outputs and Task 7A remain unchanged.

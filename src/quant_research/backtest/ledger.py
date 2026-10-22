"""Linear perpetual accounting and an in-memory synthetic open-event engine."""

from dataclasses import dataclass, replace
from datetime import datetime

from .execution import (
    Fill, FillModel, Order, TargetDecision, finite, make_order, positive, price_fill, utc_time,
)


@dataclass(frozen=True)
class Account:
    initial_equity: float
    quantity: float = 0.
    entry_price: float = 0.
    realized_pnl: float = 0.
    fees: float = 0.
    slippage: float = 0.
    funding: float = 0.

    def __post_init__(self) -> None:
        positive(self.initial_equity, "initial equity")
        for name in ("quantity", "entry_price", "realized_pnl", "fees", "slippage", "funding"):
            finite(getattr(self, name), name)
        if self.fees < 0 or (self.quantity == 0 and self.entry_price != 0) or (self.quantity != 0 and self.entry_price <= 0):
            raise ValueError("Invalid account basis or fees")
        finite(self.cash, "cash balance")

    @property
    def cash(self) -> float:
        return self.initial_equity+self.realized_pnl-self.fees+self.funding

    def unrealized(self, mark: float) -> float:
        return finite(self.quantity*(positive(mark, "mark price")-self.entry_price), "unrealized PnL")

    def equity(self, mark: float) -> float:
        return finite(self.cash+self.unrealized(mark), "equity")


def apply_fill(account: Account, fill: Fill) -> Account:
    """Average cost basis; realize closure before opening an opposite residual.

    Opening notional is not withdrawn. Slippage is embedded in fill prices;
    its separate attribution is never deducted again.
    """
    old, delta = account.quantity, fill.quantity
    new = finite(old+delta, "position quantity")
    realized = account.realized_pnl
    if old == 0:
        basis = fill.price
    elif (old > 0) == (delta > 0):
        basis = (abs(old)*account.entry_price+abs(delta)*fill.price)/abs(new)
    else:
        realized += min(abs(old), abs(delta))*(fill.price-account.entry_price)*(1 if old > 0 else -1)
        if new == 0:
            basis = 0.
        elif (new > 0) == (old > 0):
            basis = account.entry_price
        else:
            basis = fill.price
    return replace(account, quantity=new, entry_price=basis, realized_pnl=realized,
                   fees=account.fees+fill.fee, slippage=account.slippage+fill.slippage_impact)


@dataclass(frozen=True)
class FundingEvent:
    event_id: str
    timestamp: datetime
    cash_per_signed_btc: float

    def __post_init__(self) -> None:
        if not isinstance(self.event_id, str) or not self.event_id.strip():
            raise ValueError("Funding event needs a nonempty unique ID")
        utc_time(self.timestamp)
        finite(self.cash_per_signed_btc, "funding cash per signed BTC")


@dataclass(frozen=True)
class FundingPosting:
    event: FundingEvent
    held_quantity: float
    cash_flow: float


def apply_funding(account: Account, event: FundingEvent) -> tuple[Account, FundingPosting]:
    """Positive cash-per-signed-BTC credits longs and debits shorts; inverse if negative."""
    amount = finite(account.quantity*event.cash_per_signed_btc, "funding cash flow")
    return replace(account, funding=account.funding+amount), FundingPosting(event, account.quantity, amount)


@dataclass(frozen=True)
class LedgerRow:
    timestamp: datetime
    signal_bar_open: datetime | None
    decision_available_at: datetime | None
    mark_price: float
    pre_trade_equity: float
    cash_balance: float
    quantity: float
    entry_price: float
    realized_pnl: float
    unrealized_pnl: float
    cumulative_fees: float
    cumulative_slippage: float
    cumulative_funding: float
    equity: float
    gross_notional: float
    signed_notional: float
    target_weight: float | None
    actual_weight: float | None
    order: Order | None
    fill: Fill | None
    cancelled_quantity: float
    funding_postings: tuple[FundingPosting, ...]
    status: str
    halted: bool


class SyntheticEngine:
    """No file IO, alpha, margin or liquidation. Events are explicit and ordered.

    Funding in (previous open, this open] uses holdings from that interval,
    before this fill. Invalid input leaves state and consumed event IDs intact.
    """

    def __init__(self, initial_equity: float, fill_model: FillModel):
        self._account = Account(positive(initial_equity, "initial equity"))
        self._model = fill_model
        self._rows: tuple[LedgerRow, ...] = ()
        self._funding_ids: frozenset[str] = frozenset()
        self._halted = False

    @property
    def account(self) -> Account:
        return self._account

    @property
    def rows(self) -> tuple[LedgerRow, ...]:
        return self._rows

    def open(self, timestamp: datetime, price: float, decision: TargetDecision | None = None,
             *, funding_events: tuple[FundingEvent, ...] = (), fill_fraction: float = 1.) -> LedgerRow:
        utc_time(timestamp, bar_open=True)
        price = positive(price, "open price")
        fraction = finite(fill_fraction, "fill fraction")
        if not 0 <= fraction <= 1:
            raise ValueError("Fill fraction must lie in [0,1]")
        previous = self._rows[-1].timestamp if self._rows else None
        if previous is not None and timestamp <= previous:
            raise ValueError("Open timestamps must strictly increase")
        if decision is not None and decision.available_at != timestamp:
            raise ValueError("Decision may execute only at its next open; early/stale use rejected")
        seen = set(self._funding_ids)
        prior_event_time = previous
        events = tuple(funding_events)
        for event in events:
            if event.event_id in seen:
                raise ValueError("Duplicate funding event ID")
            if (event.timestamp > timestamp or (previous is None and event.timestamp != timestamp)
                    or (previous is not None and event.timestamp <= previous)
                    or (prior_event_time is not None and event.timestamp < prior_event_time)):
                raise ValueError("Funding must be chronological in (previous open, current open]")
            seen.add(event.event_id)
            prior_event_time = event.timestamp
        account = self._account
        postings = []
        for event in events:
            account, posting = apply_funding(account, event)
            postings.append(posting)
        pre_trade = account.equity(price)
        halted = self._halted or pre_trade <= 0
        order = fill = None
        cancelled = 0.
        if halted:
            status = "halted_nonpositive_equity"
        elif decision is None or decision.weight is None:
            status = "no_decision"
        else:
            order = make_order(decision, timestamp, pre_trade, price, account.quantity)
            if order is None:
                status = "no_op"
            else:
                fill = price_fill(order, self._model, fraction)
                cancelled = order.quantity-(fill.quantity if fill else 0.)
                if fill is not None:
                    account = apply_fill(account, fill)
                status = "filled" if cancelled == 0 else "unfilled_cancelled" if fill is None else "partial_cancelled"
        equity = account.equity(price)
        if equity <= 0:
            halted = True
        signed_notional = finite(account.quantity*price, "signed notional")
        row = LedgerRow(
            timestamp, decision.signal_bar_open if decision else None,
            decision.available_at if decision else None, price, pre_trade, account.cash,
            account.quantity, account.entry_price, account.realized_pnl, account.unrealized(price),
            account.fees, account.slippage, account.funding, equity, abs(signed_notional), signed_notional,
            decision.weight if decision else None, finite(signed_notional/equity, "actual weight") if equity > 0 else None,
            order, fill, cancelled, tuple(postings), status, halted,
        )
        self._account, self._halted = account, halted
        self._funding_ids = frozenset(seen)
        self._rows += (row,)
        return row

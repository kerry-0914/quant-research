"""Target conversion, signed orders and deterministic taker fills."""

from dataclasses import dataclass
from datetime import datetime, timedelta
import math
from numbers import Real

BAR = timedelta(minutes=15)


def finite(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a finite number")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def positive(value: float, name: str) -> float:
    result = finite(value, name)
    if result <= 0:
        raise ValueError(f"{name} must be positive")
    return result


def utc_time(value: datetime, *, bar_open: bool = False) -> None:
    if not isinstance(value, datetime) or value != value or value.utcoffset() != timedelta(0):
        raise ValueError("Timestamp must be an aware UTC datetime")
    if bar_open and (value.minute % 15 or value.second or value.microsecond):
        raise ValueError("Bar timestamp must lie on the UTC 15-minute grid")


def target_weight(value: float | None) -> float | None:
    """None/NaN is unavailable, not zero. Infinity is invalid."""
    if value is None:
        return None
    if isinstance(value, Real) and not isinstance(value, bool):
        try:
            if math.isnan(float(value)):
                return None
        except (TypeError, ValueError, OverflowError):
            pass
    result = finite(value, "target weight")
    if not -1 <= result <= 1:
        raise ValueError("Target weight must lie in [-1,1]")
    return result


@dataclass(frozen=True)
class TargetDecision:
    signal_bar_open: datetime
    weight: float | None

    def __post_init__(self) -> None:
        utc_time(self.signal_bar_open, bar_open=True)
        object.__setattr__(self, "weight", target_weight(self.weight))

    @property
    def available_at(self) -> datetime:
        return self.signal_bar_open + BAR


@dataclass(frozen=True)
class Order:
    timestamp: datetime
    decision: TargetDecision
    target_qty: float
    quantity: float
    reference_price: float
    pre_trade_equity: float

    def __post_init__(self) -> None:
        utc_time(self.timestamp, bar_open=True)
        if self.timestamp != self.decision.available_at:
            raise ValueError("Order must use the next open after the signal bar")
        if self.decision.weight is None:
            raise ValueError("Unavailable target cannot generate an order")
        finite(self.target_qty, "target quantity")
        finite(self.quantity, "order quantity")
        positive(self.reference_price, "reference price")
        positive(self.pre_trade_equity, "pre-trade equity")


def target_quantity(weight: float, equity: float, price: float) -> float:
    w = target_weight(weight)
    if w is None:
        raise ValueError("Unavailable target has no target quantity")
    return finite(w*positive(equity, "pre-trade equity")/positive(price, "reference price"), "target quantity")


def make_order(decision: TargetDecision, timestamp: datetime, equity: float,
               reference_price: float, current_qty: float) -> Order | None:
    utc_time(timestamp, bar_open=True)
    if timestamp != decision.available_at:
        raise ValueError("Decision is eligible only at its next open; early/stale use rejected")
    positive(reference_price, "reference price")
    positive(equity, "pre-trade equity")
    finite(current_qty, "current quantity")
    if decision.weight is None:
        return None
    desired = target_quantity(decision.weight, equity, reference_price)
    delta = finite(desired-current_qty, "order quantity")
    if delta == 0:
        return None
    return Order(timestamp, decision, desired, delta, reference_price, equity)


@dataclass(frozen=True)
class FillModel:
    taker_fee_rate: float
    slippage_bps: float

    def __post_init__(self) -> None:
        fee = finite(self.taker_fee_rate, "fee rate")
        slip = finite(self.slippage_bps, "slippage bps")
        if fee < 0 or not 0 <= slip < 10000:
            raise ValueError("Fee must be nonnegative and slippage in [0,10000) bps")
        object.__setattr__(self, "taker_fee_rate", fee)
        object.__setattr__(self, "slippage_bps", slip)


@dataclass(frozen=True)
class Fill:
    timestamp: datetime
    quantity: float
    price: float
    reference_price: float
    fee: float

    def __post_init__(self) -> None:
        utc_time(self.timestamp, bar_open=True)
        if finite(self.quantity, "fill quantity") == 0:
            raise ValueError("Zero quantity is not a fill")
        positive(self.price, "fill price")
        positive(self.reference_price, "reference price")
        if finite(self.fee, "fee") < 0:
            raise ValueError("Fee cannot be negative")

    @property
    def slippage_impact(self) -> float:
        return finite(self.quantity*(self.price-self.reference_price), "slippage impact")


def price_fill(order: Order, model: FillModel, fraction: float = 1.) -> Fill | None:
    """Fraction is an externally supplied synthetic outcome, not a liquidity estimate."""
    fraction = finite(fraction, "fill fraction")
    if not 0 <= fraction <= 1:
        raise ValueError("Fill fraction must lie in [0,1]")
    quantity = finite(order.quantity*fraction, "fill quantity")
    if quantity == 0:
        return None
    direction = 1 if quantity > 0 else -1
    price = positive(order.reference_price*(1+direction*model.slippage_bps/10000), "fill price")
    fee = finite(abs(quantity*price)*model.taker_fee_rate, "fee")
    return Fill(order.timestamp, quantity, price, order.reference_price, fee)

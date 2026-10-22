"""Read-only completed context and intentions; accounting remains engine-owned."""
from dataclasses import dataclass
from typing import Protocol, TypeVar, runtime_checkable

import pandas as pd

from quant_research.alphas.base import SignalObservation, finite_number, minutes, utc


@dataclass(frozen=True)
class AccountView:
    actual_quantity: float
    entry_price: float
    cash: float
    last_completed_mark: float
    equity_at_that_mark: float
    cumulative_fees: float = 0.
    cumulative_slippage: float = 0.
    cumulative_funding: float = 0.
    halted: bool = False

    def __post_init__(self) -> None:
        for name in ("actual_quantity", "entry_price", "cash", "last_completed_mark",
                     "equity_at_that_mark", "cumulative_fees", "cumulative_slippage", "cumulative_funding"):
            finite_number(getattr(self, name), name)
        if self.entry_price < 0 or (self.actual_quantity != 0 and self.entry_price <= 0):
            raise ValueError("Positive entry price required for actual inventory")
        if self.last_completed_mark <= 0 or min(self.cumulative_fees, self.cumulative_slippage) < 0:
            raise ValueError("Positive mark and nonnegative trading costs required")
        if type(self.halted) is not bool:
            raise ValueError("halted must be bool")


@dataclass(frozen=True)
class CompletedBaseBar:
    timestamp: pd.Timestamp
    open: float
    high: float
    low: float
    close: float
    volume: float

    def __post_init__(self) -> None:
        utc(self.timestamp)
        if self.timestamp != self.timestamp.floor("15min"):
            raise ValueError("Base bar must be on 15-minute UTC grid")
        for name in ("open", "high", "low", "close", "volume"):
            finite_number(getattr(self, name), name)
        if min(self.open, self.high, self.low, self.close) <= 0 or self.volume < 0:
            raise ValueError("Invalid completed OHLCV")
        if self.high < max(self.open, self.close, self.low) or self.low > min(self.open, self.close, self.high):
            raise ValueError("Invalid OHLC bounds")

    @property
    def available_at(self) -> pd.Timestamp:
        return self.timestamp + pd.Timedelta(minutes=15)


@dataclass(frozen=True)
class StrategyContext:
    decision_at: pd.Timestamp
    latest_signal: SignalObservation | None
    signal_status: str
    account: AccountView
    latest_completed_base_bar: CompletedBaseBar | None
    signal_minutes: int = 15
    rebalance_minutes: int = 15
    instrument: str = "BTCUSDT"
    schema_version: int = 1

    def __post_init__(self) -> None:
        utc(self.decision_at)
        minutes(self.signal_minutes)
        minutes(self.rebalance_minutes)
        if self.decision_at != self.decision_at.floor("15min"):
            raise ValueError("Decision must lie on base grid")
        if self.instrument != "BTCUSDT" or type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("Unsupported strategy instrument/schema")
        if not isinstance(self.account, AccountView):
            raise ValueError("Read-only AccountView required")
        if self.latest_signal is None:
            if self.signal_status != "unavailable":
                raise ValueError("Absent signal must be unavailable")
        elif not isinstance(self.latest_signal, SignalObservation):
            raise ValueError("A scalar SignalObservation is required")
        else:
            signal = self.latest_signal
            if self.signal_status != signal.status or signal.available_at > self.decision_at:
                raise ValueError("Signal must be eligible and status must match")
            if signal.signal_bar_close - signal.signal_bar_open != pd.Timedelta(minutes=self.signal_minutes):
                raise ValueError("Signal schedule mismatch")
            if signal.signal_bar_open != signal.signal_bar_open.floor(f"{self.signal_minutes}min"):
                raise ValueError("Misaligned signal schedule")
        if self.latest_completed_base_bar is not None:
            if not isinstance(self.latest_completed_base_bar, CompletedBaseBar) or self.latest_completed_base_bar.available_at > self.decision_at:
                raise ValueError("Only completed base bars may enter strategy context")


@dataclass(frozen=True)
class StrategyDecision:
    kind: str
    weight: float | None
    decision_at: pd.Timestamp
    source_signal_id: str | None
    reason: str
    strategy_state_version: str = "1"
    source_signal_available_at: pd.Timestamp | None = None
    schema_version: int = 1

    def __post_init__(self) -> None:
        utc(self.decision_at)
        if self.decision_at != self.decision_at.floor("15min"):
            raise ValueError("Decision must lie on 15-minute UTC grid")
        if self.kind == "no_action":
            if self.weight is not None:
                raise ValueError("No-action has no target weight")
        elif self.kind == "target_weight":
            finite_number(self.weight, "weight")
            if not -1 <= self.weight <= 1:
                raise ValueError("Target weight must be in [-1, 1]")
        else:
            raise ValueError("Unsupported intention")
        if self.source_signal_id is not None and (not isinstance(self.source_signal_id, str) or not self.source_signal_id):
            raise ValueError("Invalid source identity")
        if (self.source_signal_id is None) != (self.source_signal_available_at is None):
            raise ValueError("Source identity and availability must accompany each other")
        if self.source_signal_available_at is not None and utc(self.source_signal_available_at) > self.decision_at:
            raise ValueError("Future signal cannot support a decision")
        if not all(isinstance(x, str) and x for x in (self.reason, self.strategy_state_version)):
            raise ValueError("Reason/state version required")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("Unsupported decision schema")


State = TypeVar("State")


@runtime_checkable
class Strategy(Protocol[State]):
    def initialize(self) -> State: ...
    def on_rebalance(self, context: StrategyContext, state: State) -> tuple[StrategyDecision, State]: ...

"""Acceptance alpha: close divided by exactly 96 completed closes, minus one."""
from dataclasses import dataclass

from quant_research.data.access import ValidatedBars
from .base import AlphaSpec, SignalFrame, minutes, signals_from_values


@dataclass(frozen=True)
class CloseSmaAlpha:
    window: int = 96
    signal_minutes: int = 15

    def __post_init__(self) -> None:
        if type(self.window) is not int or self.window != 96:
            raise ValueError("CloseSmaAlpha requires exactly 96 completed signal bars")
        minutes(self.signal_minutes)

    @property
    def spec(self) -> AlphaSpec:
        return AlphaSpec("close_sma", "1", self.signal_minutes, {"window": self.window}, 96, 95)

    def compute(self, completed: ValidatedBars) -> SignalFrame:
        if not isinstance(completed, ValidatedBars) or completed.interval_minutes != self.signal_minutes:
            raise ValueError("Completed signal bars at configured frequency required")
        close = completed.frame.close
        value = close / close.rolling(96, min_periods=96).mean() - 1
        return signals_from_values(completed, self.spec, value)

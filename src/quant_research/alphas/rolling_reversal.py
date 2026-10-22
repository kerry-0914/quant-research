"""Adapter to unchanged trailing momentum and previous-W midrank primitives."""
from dataclasses import dataclass

from quant_research.data.access import ValidatedBars
from quant_research.research.features import trailing_momentum
from quant_research.research.rolling_rank import rolling_rank_reversal_alpha
from .base import AlphaSpec, SignalFrame, minutes, positive_int, signals_from_values


@dataclass(frozen=True)
class RollingReversalAlpha:
    N: int
    W: int
    signal_minutes: int = 15

    def __post_init__(self) -> None:
        positive_int(self.N, "N")
        positive_int(self.W, "W")
        minutes(self.signal_minutes)

    @property
    def spec(self) -> AlphaSpec:
        return AlphaSpec("rolling_reversal", "1", self.signal_minutes, {"N": self.N, "W": self.W},
                         self.N + self.W + 1, self.N + self.W)

    def compute(self, completed: ValidatedBars) -> SignalFrame:
        if not isinstance(completed, ValidatedBars) or completed.interval_minutes != self.signal_minutes:
            raise ValueError("Completed signal bars at configured frequency required")
        value = rolling_rank_reversal_alpha(trailing_momentum(completed.frame, self.N), self.W)
        return signals_from_values(completed, self.spec, value)

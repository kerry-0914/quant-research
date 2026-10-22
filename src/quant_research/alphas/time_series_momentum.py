"""Raw completed-4H momentum, with no strategy/account/target dependency."""
from dataclasses import dataclass

from quant_research.data.access import ValidatedBars
from quant_research.research.features import trailing_momentum
from .base import AlphaSpec, SignalFrame, signals_from_values

N_GRID = (3, 6, 12, 18, 42)


@dataclass(frozen=True)
class TimeSeriesMomentumAlpha:
    N: int
    signal_minutes: int = 240

    def __post_init__(self) -> None:
        if type(self.N) is not int or self.N not in N_GRID:
            raise ValueError("N must be one of the five Task 11A lookbacks")
        if type(self.signal_minutes) is not int or self.signal_minutes != 240:
            raise ValueError("Only completed 240-minute signals are supported")

    @property
    def spec(self) -> AlphaSpec:
        return AlphaSpec("time_series_momentum", "1", 240, {"N": self.N}, self.N+1, self.N)

    def compute(self, completed: ValidatedBars) -> SignalFrame:
        if not isinstance(completed, ValidatedBars) or completed.interval_minutes != 240:
            raise ValueError("Completed 4H ValidatedBars required")
        return signals_from_values(completed, self.spec, trailing_momentum(completed.frame, self.N))

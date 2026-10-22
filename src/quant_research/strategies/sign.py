"""Exact sign intentions; desired weight is never treated as actual inventory."""
from dataclasses import dataclass

from quant_research.alphas.base import finite_number
from .base import StrategyContext, StrategyDecision


@dataclass(frozen=True)
class SignState:
    last_seen_signal_id: str | None = None
    last_desired_weight: float | None = None
    version: str = "1"

    def __post_init__(self) -> None:
        if self.version != "1":
            raise ValueError("Unsupported SignState version")
        if self.last_seen_signal_id is not None and (not isinstance(self.last_seen_signal_id, str) or not self.last_seen_signal_id):
            raise ValueError("Invalid last seen signal identity")
        if self.last_desired_weight is not None:
            finite_number(self.last_desired_weight, "last_desired_weight")
            if self.last_desired_weight not in (-1., 0., 1.):
                raise ValueError("Invalid audited sign intention")


@dataclass(frozen=True)
class SignStrategy:
    def initialize(self) -> SignState:
        return SignState()

    def on_rebalance(self, context: StrategyContext, state: SignState) -> tuple[StrategyDecision, SignState]:
        if not isinstance(context, StrategyContext) or not isinstance(state, SignState) or state.version != "1":
            raise ValueError("StrategyContext and versioned SignState required")
        signal = context.latest_signal
        source = signal.signal_id if signal is not None else None
        available = signal.available_at if signal is not None else None
        desired = state.last_desired_weight
        if context.account.halted or signal is None or signal.status != "valid":
            reason = "account_halted" if context.account.halted else "signal_unavailable"
            decision = StrategyDecision("no_action", None, context.decision_at, source, reason,
                                        source_signal_available_at=available)
        else:
            desired = 1. if signal.value > 0 else -1. if signal.value < 0 else 0.
            decision = StrategyDecision("target_weight", desired, context.decision_at, source, "sign",
                                        source_signal_available_at=available)
        return decision, SignState(source, desired)

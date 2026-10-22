"""Causal candle adapter for the frozen Development experiment.

Accounting remains exclusively in SyntheticEngine. The independent reference-
price movement calculation below is an audit, never a sizing or fill input.
"""

from collections.abc import Callable

import numpy as np
import pandas as pd

from quant_research.data.models import validate_ohlcv
from quant_research.research.features import trailing_momentum
from quant_research.research.periods import DEVELOPMENT, get_development_data
from quant_research.research.rolling_rank import rolling_rank_reversal_alpha

from .config import FROZEN_DEVELOPMENT_CONFIG as C
from .execution import FillModel, TargetDecision
from .ledger import SyntheticEngine


# The additional gross-reference replay is explicitly requested in Task 7B-2B.
# Preserve the frozen primary/low/high order and same-path gross attribution.
SCENARIOS = (
    ("primary", C.taker_fee_rate, C.primary_slippage_bps),
    ("low_slippage", C.taker_fee_rate, C.sensitivity_slippage_bps[0]),
    ("high_slippage", C.taker_fee_rate, C.sensitivity_slippage_bps[1]),
    ("gross_reference", 0., 0.),
)


def checked_candles(data: pd.DataFrame) -> pd.DataFrame:
    """Validate without filling, dropping or silently sorting any candle."""
    data = validate_ohlcv(data).reset_index(drop=True)
    if len(data) < 2:
        raise ValueError("At least two candles required")
    times = pd.DatetimeIndex(data.timestamp)
    if not times.equals(pd.date_range(times[0], periods=len(data), freq="15min")):
        raise ValueError("Complete consecutive 15-minute candles required")
    if not times.equals(times.floor("15min")):
        raise ValueError("Candle opens must be on the 15-minute grid")
    if not np.isfinite(data.iloc[:, 1:].to_numpy(dtype=float)).all():
        raise ValueError("Finite OHLCV required")
    if not data[["open", "high", "low", "close"]].gt(0).all().all():
        raise ValueError("Positive OHLC required")
    return data


def prepare_development(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Require the entire permitted calendar before computing the frozen alpha.

    Caller must use the timestamp-first Development loader. This is an additional
    guard, not permission to first load a mixed-period dataset into memory.
    """
    times = pd.DatetimeIndex(data.timestamp)
    expected = pd.date_range(DEVELOPMENT.start, DEVELOPMENT.end, freq="15min", inclusive="left")
    if not times.equals(expected):
        raise ValueError("Exact Development calendar required; OOS input forbidden")
    data = checked_candles(get_development_data(data))
    momentum = trailing_momentum(data, C.N)
    alpha = rolling_rank_reversal_alpha(momentum, C.W)
    first = C.N + C.W
    if (not momentum.iloc[:C.N].isna().all()
            or not np.isfinite(momentum.iloc[C.N:]).all()
            or not alpha.iloc[:first].isna().all()
            or not np.isfinite(alpha.iloc[first:]).all()):
        raise ValueError("Unexpected momentum/alpha warmup or nonfinite alpha")
    if not alpha.dropna().between(-1, 1).all():
        raise ValueError("Alpha outside frozen target bounds")
    return data, alpha


def replay(data: pd.DataFrame, targets: pd.Series, model: FillModel,
           progress: Callable[[int], None] | None = None) -> pd.DataFrame:
    """Replay supplied causal targets, including a last-open terminal override.

    Small invented inputs are supported for integration tests. The historical
    runner must call prepare_development first. No IO, future-bar sizing,
    funding, alternate execution/accounting model or research-label returns.
    """
    data = checked_candles(data)
    if data.timestamp.ge(DEVELOPMENT.end).any():
        raise ValueError("OOS candles forbidden")
    if not targets.index.equals(data.index) or len(targets) != len(data):
        raise ValueError("Targets must align exactly with candle rows")
    target = targets.to_numpy(dtype=float, na_value=np.nan)
    if np.isinf(target).any() or (np.abs(target[np.isfinite(target)]) > 1).any():
        raise ValueError("Invalid target")
    names = ("open close raw_alpha applied_target pre_trade_equity open_equity equity "
             "same_path_gross_equity quantity entry_price cash realized_pnl unrealized_pnl "
             "cumulative_fees cumulative_slippage cumulative_funding order_quantity "
             "desired_quantity fill_quantity fill_price executed_notional turnover fee slippage "
             "actual_weight long_gross short_gross long_fee short_fee long_slippage short_slippage "
             "reconciliation_error shadow_equity_error").split()
    arrays = {name: np.full(len(data), np.nan) for name in names}
    statuses, halted = [], []
    timestamps = list(data.timestamp.dt.to_pydatetime())
    engine = SyntheticEngine(C.initial_equity_usdt, model)
    old_q, previous_close, previous_equity = 0., float(data.open.iloc[0]), C.initial_equity_usdt
    # Virtual reference-price trade cash + inventory, independent of cost basis.
    shadow_cash = C.initial_equity_usdt
    for i, (timestamp, opening, close) in enumerate(zip(timestamps, data.open, data.close)):
        terminal = i == len(data)-1
        weight = 0. if terminal else target[i-1] if i else None
        decision = TargetDecision(timestamps[i-1], weight) if i else None
        row = engine.open(timestamp, float(opening), decision)
        close_equity = engine.account.equity(float(close))
        fill = row.fill
        dq, fee, slip = (fill.quantity, fill.fee, fill.slippage_impact) if fill else (0., 0., 0.)
        notional = abs(dq*fill.price) if fill else 0.
        gap, intrabar = old_q*(opening-previous_close), row.quantity*(close-opening)
        long_gross = (gap if old_q > 0 else 0.) + (intrabar if row.quantity > 0 else 0.)
        short_gross = (gap if old_q < 0 else 0.) + (intrabar if row.quantity < 0 else 0.)
        long_fraction = 0.
        if dq:
            closing = min(abs(old_q), abs(dq)) if old_q*dq < 0 else 0.
            opening_qty = abs(dq)-closing
            long_fraction = ((closing if old_q > 0 else 0.) + (opening_qty if dq > 0 else 0.))/abs(dq)
        expected = previous_equity + gap + intrabar - fee - slip
        shadow_cash -= dq*opening
        shadow = shadow_cash + row.quantity*close - row.cumulative_fees - row.cumulative_slippage
        # Audit tolerance only: never suppress an order or alter an account.
        tolerance = 2e-7 + 1e-10*max(abs(close_equity), C.initial_equity_usdt)
        if abs(close_equity-expected) > tolerance or abs(close_equity-shadow) > tolerance:
            raise ArithmeticError(f"Equity reconciliation failed at {timestamp}")
        if row.cumulative_funding != 0 or row.funding_postings or row.cancelled_quantity != 0:
            raise ArithmeticError("Unexpected funding or incomplete fill")
        if fill:
            expected_price = opening*(1 + (1 if dq > 0 else -1)*model.slippage_bps/10000)
            if fill.price != expected_price or fee != abs(dq*fill.price)*model.taker_fee_rate:
                raise ArithmeticError("Incorrect fill price or fee")
            if fill.timestamp != timestamp or decision.available_at != timestamp:
                raise ArithmeticError("Incorrect fill timing")
        values = (
            opening, close, target[i], row.target_weight, row.pre_trade_equity, row.equity,
            close_equity, close_equity+row.cumulative_fees+row.cumulative_slippage,
            row.quantity, row.entry_price, row.cash_balance, row.realized_pnl,
            engine.account.unrealized(float(close)), row.cumulative_fees, row.cumulative_slippage,
            row.cumulative_funding, row.order.quantity if row.order else 0.,
            row.order.target_qty if row.order else np.nan, dq, fill.price if fill else np.nan,
            notional, notional/row.pre_trade_equity if row.pre_trade_equity > 0 else np.nan,
            fee, slip, row.actual_weight, long_gross, short_gross,
            fee*long_fraction, fee*(1-long_fraction), slip*long_fraction, slip*(1-long_fraction),
            close_equity-expected, close_equity-shadow,
        )
        for name, value in zip(names, values, strict=True):
            arrays[name][i] = value if value is not None else np.nan
        statuses.append(row.status)
        halted.append(row.halted)
        old_q, previous_close, previous_equity = row.quantity, close, close_equity
        if progress and (i+1) % 10000 == 0:
            progress(i+1)
    result = pd.DataFrame(arrays)
    result.insert(0, "timestamp", data.timestamp)
    result.insert(1, "signal_bar_open", data.timestamp.shift(1))
    result.insert(2, "decision_available_at", data.timestamp.where(data.index > 0))
    result["raw_target"] = pd.Series(target).shift(1)
    result["terminal_override"] = result.index == len(result)-1
    result["status"], result["halted"] = statuses, halted
    return result

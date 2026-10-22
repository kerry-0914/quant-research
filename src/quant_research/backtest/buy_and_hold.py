"""Frictionless spot Buy & Hold; independent of the perpetual execution engine."""
from dataclasses import dataclass
from decimal import Decimal, localcontext
import math

import numpy as np
import pandas as pd

from .development import checked_candles
from quant_research.research.periods import DEVELOPMENT


@dataclass(frozen=True)
class BuyHoldResult:
    curve: pd.DataFrame
    trades: pd.DataFrame
    metrics: dict
    reconciliation: dict


def _finite_cagr(ratio: float, years: float, *, analytical: bool = False) -> float | None:
    try:
        value = math.expm1(math.log(ratio)/years) if analytical else float(ratio**(1/years)-1)
    except OverflowError:
        return None
    return value if math.isfinite(value) else None


def buy_and_hold(candles: pd.DataFrame, initial_capital: float = 100000.) -> BuyHoldResult:
    """Buy at first open, hold fixed BTC, mark each completed 15m close.

    Zero fees/slippage/funding; no margin, leverage, shorting or terminal sale.
    Includes the entry-open equity anchor in returns and running-peak drawdown.
    Smaller invented Development calendars are supported for focused tests.
    """
    data = checked_candles(candles)
    if (data.timestamp.lt(DEVELOPMENT.start).any() or
            (data.timestamp + pd.Timedelta(minutes=15)).gt(DEVELOPMENT.end).any()):
        raise PermissionError("Development candles only")
    if isinstance(initial_capital, bool) or not math.isfinite(initial_capital) or initial_capital <= 0:
        raise ValueError("Positive finite initial USD capital required")
    initial_capital = float(initial_capital)
    entry = float(data.open.iloc[0])
    quantity = initial_capital / entry
    times = pd.DatetimeIndex([data.timestamp.iloc[0], *(data.timestamp + pd.Timedelta(minutes=15))])
    marks = np.r_[entry, data.close.to_numpy(dtype=float)]
    equity = np.r_[initial_capital, quantity * marks[1:]]
    if not math.isfinite(quantity) or not np.isfinite(equity).all():
        raise ValueError("Nonfinite spot inventory/equity")
    peak = np.maximum.accumulate(equity)
    drawdown = equity / peak - 1
    btc_normalized = marks / entry * 100
    equity_normalized = equity / initial_capital * 100
    curve = pd.DataFrame(dict(timestamp=times, btc_price_usd=marks, equity_usd=equity,
        btc_normalized=btc_normalized, equity_normalized=equity_normalized,
        drawdown=drawdown, quantity_btc=quantity, cash_usd=0.))
    daily = pd.Series(equity[1:], index=pd.DatetimeIndex(data.timestamp)).resample("D").last()
    daily_returns = daily.to_numpy() / np.r_[initial_capital, daily.to_numpy()[:-1]] - 1
    std = float(np.std(daily_returns, ddof=1)) if len(daily_returns) > 1 else 0.
    sharpe = float(np.mean(daily_returns) / std * math.sqrt(365)) if std > 0 else None
    years = (times[-1] - times[0]).total_seconds() / (365 * 86400)
    trough = int(np.argmin(drawdown))
    peak_index = int(np.argmax(equity[:trough + 1]))
    metrics = dict(initial_capital_usd=initial_capital, final_equity_usd=float(equity[-1]),
        total_return=float(equity[-1] / initial_capital - 1),
        cagr=_finite_cagr(float(equity[-1] / initial_capital), years),
        cagr_status="available" if _finite_cagr(float(equity[-1] / initial_capital), years) is not None else "unavailable: annualized value exceeds finite float range",
        sharpe_ratio=sharpe, sharpe_status="available" if sharpe is not None else "unavailable: fewer than two daily returns or zero sample standard deviation",
        sharpe_convention="UTC daily completed-close simple equity returns; first day starts at initial capital; risk-free rate 0; sample std ddof=1; arithmetic mean/std * sqrt(365)",
        daily_return_count=len(daily_returns), cagr_years=years,
        cagr_convention="Elapsed seconds / (365*86400), from entry open to final close availability",
        max_drawdown=float(-drawdown[trough]),
        drawdown_convention="15m completed-close equity plus initial open anchor; not intrabar high/low drawdown",
        drawdown_peak_timestamp=times[peak_index].isoformat(),
        drawdown_trough_timestamp=times[trough].isoformat(),
        drawdown_peak_equity_usd=float(equity[peak_index]),
        drawdown_trough_equity_usd=float(equity[trough]),
        entry_timestamp=times[0].isoformat(), entry_price_usd=entry, quantity_btc=quantity,
        final_bar_open=data.timestamp.iloc[-1].isoformat(),
        final_valuation_timestamp=times[-1].isoformat(), final_btc_price_usd=float(marks[-1]),
        max_normalized_difference=float(np.max(np.abs(btc_normalized - equity_normalized))),
        candle_count=len(data), valuation_count=len(curve), final_cash_usd=0.,
        final_quantity_btc=quantity, fee_rate=0., slippage_bps=0., funding_usd=0.,
        accounting="spot-equivalent USD/BTC; USD-equivalent valuation of USDT quotes; assumes USDT/USD parity",
        terminal_convention="Mark final Development bar close; retain BTC, no terminal sale",
        label="Frictionless diagnostic benchmark; not realistic net trading performance or an Alpha profitability claim")
    trades = pd.DataFrame([dict(timestamp=times[0].isoformat(), side="BUY",
        execution="first Development candle open", quantity_btc=quantity, price_usd=entry,
        notional_usd=initial_capital, cash_before_usd=initial_capital, cash_after_usd=0.,
        fee_usd=0., slippage_usd=0., funding_usd=0.)])
    # Independent decimal arithmetic, not recycled vector equity/peak results.
    with localcontext() as ctx:
        ctx.prec = 50
        capital = Decimal(str(initial_capital))
        expected_q = capital / Decimal(str(entry))
        expected_final = expected_q * Decimal(str(float(data.close.iloc[-1])))
        expected_return = expected_final / capital - 1
        running = capital
        independent_dd = Decimal(0)
        for price in data.close:
            value = expected_q * Decimal(str(float(price)))
            running = max(running, value)
            independent_dd = max(independent_dd, 1 - value / running)
    reference = dict(quantity_btc=float(expected_q), final_equity_usd=float(expected_final),
        total_return=float(expected_return), max_drawdown=float(independent_dd),
        cagr=_finite_cagr(float(expected_final / capital), years, analytical=True))
    differences = dict(quantity_btc=quantity-reference["quantity_btc"],
        final_equity_usd=metrics["final_equity_usd"]-reference["final_equity_usd"],
        total_return=metrics["total_return"]-reference["total_return"],
        max_drawdown=metrics["max_drawdown"]-reference["max_drawdown"],
        cagr=metrics["cagr"]-reference["cagr"] if metrics["cagr"] is not None and reference["cagr"] is not None else None)
    tolerances = dict(quantity_btc=1e-10, final_equity_usd=1e-6,
                      total_return=1e-12, max_drawdown=1e-12, cagr=1e-12)
    cash_error = float(np.max(np.abs(equity - quantity * marks)))
    reconciliation = dict(method="Independent 50-digit Decimal buy quantity, final mark, return and running-peak drawdown; log/expm1 CAGR",
        analytical=reference, benchmark={k:metrics[k] for k in reference},
        signed_differences=differences, absolute_tolerances=tolerances,
        cash_inventory_equity_max_abs_error_usd=cash_error,
        normalized_curve_max_abs_difference=metrics["max_normalized_difference"],
        normalized_convention="BTC close/entry execution open*100; equity/100000*100; same close-availability timestamps; entry-open anchor 100 for both",
        status="passed" if all((differences[k] is None and metrics[k] is None and reference[k] is None) or
            (differences[k] is not None and abs(differences[k]) <= tolerances[k]) for k in differences) and cash_error <= 1e-6 else "FAILED")
    return BuyHoldResult(curve, trades, metrics, reconciliation)

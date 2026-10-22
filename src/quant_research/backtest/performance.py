"""Frozen close-equity metrics; no signal or execution decisions."""

import math

import numpy as np
import pandas as pd

from .config import FROZEN_DEVELOPMENT_CONFIG as C


def calendar_equity(ledger: pd.DataFrame, equity_column: str, frequency: str) -> pd.DataFrame:
    """Boundary ratios equal compounded bar returns; group by UTC bar OPEN.

    Once any close is nonpositive, that period and all subsequent return
    summaries are unavailable. Equity/cost evidence is always retained.
    """
    formats = {"day": "%Y-%m-%d", "month": "%Y-%m", "year": "%Y"}
    keys = ledger.timestamp.dt.strftime(formats[frequency])
    grouped = ledger.groupby(keys, sort=True)
    out = grouped.agg(
        first_bar=("timestamp", "first"), last_bar=("timestamp", "last"),
        ending_equity=(equity_column, "last"), minimum_equity=(equity_column, "min"),
        fees=("fee", "sum"), slippage=("slippage", "sum"),
        turnover=("turnover", "sum"), executed_notional=("executed_notional", "sum"),
        long_gross=("long_gross", "sum"), short_gross=("short_gross", "sum"),
        long_fee=("long_fee", "sum"), short_fee=("short_fee", "sum"),
        long_slippage=("long_slippage", "sum"), short_slippage=("short_slippage", "sum"),
    )
    out.index.name = "period"
    out["starting_equity"] = out.ending_equity.shift(1, fill_value=C.initial_equity_usdt)
    out["return"] = (out.ending_equity/out.starting_equity-1).where(
        out.minimum_equity.gt(0).cummin() & out.starting_equity.gt(0))
    return out.reset_index()


def drawdown(equity: np.ndarray, timestamps: pd.Series) -> dict:
    values = np.r_[C.initial_equity_usdt, equity]
    # Valuation occurs at candle close; initial capital is at window start.
    times = [timestamps.iloc[0], *(timestamps + pd.Timedelta(minutes=15))]
    peaks = np.maximum.accumulate(values)
    losses = 1-values/peaks
    trough = int(np.argmax(losses))
    peak = int(np.flatnonzero(values[:trough+1] == peaks[trough])[-1])
    recoveries = np.flatnonzero(values[trough+1:] >= peaks[trough])
    recovery = trough+1+int(recoveries[0]) if len(recoveries) else None
    if losses[trough] == 0:
        recovery = trough
    endpoint = recovery if recovery is not None else len(values)-1
    return dict(max_drawdown=float(losses[trough]), drawdown_peak=times[peak].isoformat(),
                drawdown_trough=times[trough].isoformat(),
                drawdown_recovery=times[recovery].isoformat() if recovery is not None else None,
                peak_to_trough_days=(times[trough]-times[peak]).total_seconds()/86400,
                underwater_days=(times[endpoint]-times[peak]).total_seconds()/86400)


def performance_metrics(ledger: pd.DataFrame, equity_column: str, *, supplemental_cagr: bool = False) -> dict:
    """Full window starts at 100000; active window starts flat at the same capital.

    CAGR is optional, supplemental reporting only: (end/start) ** (365 / elapsed
    days) - 1, with exact 15-minute endpoints. It is absent from the frozen spec.
    """
    equity = ledger[equity_column].to_numpy()
    daily = calendar_equity(ledger, equity_column, "day")
    returns = daily["return"]
    valid = bool(np.isfinite(equity).all() and (equity > 0).all())
    days = (ledger.timestamp.iloc[-1]+pd.Timedelta(minutes=15)-ledger.timestamp.iloc[0]).total_seconds()/86400
    std = returns.std(ddof=1) if valid else np.nan
    result = dict(
        starting_equity=C.initial_equity_usdt, final_equity=float(equity[-1]),
        pnl=float(equity[-1]-C.initial_equity_usdt),
        total_return=float(equity[-1]/C.initial_equity_usdt-1) if valid else np.nan,
        supplemental_cagr_365=(float((equity[-1]/C.initial_equity_usdt)**(365/days)-1)
                               if valid and supplemental_cagr else np.nan),
        annualized_sharpe=float(returns.mean()/std*np.sqrt(365)) if valid and std > 0 and len(returns) >= 2 else np.nan,
        window_start=ledger.timestamp.iloc[0].isoformat(),
        window_end_exclusive=(ledger.timestamp.iloc[-1]+pd.Timedelta(minutes=15)).isoformat(),
        elapsed_days=days, daily_count=len(returns), valid_positive_equity=valid,
        worst_daily_return=float(returns.min()) if valid else np.nan,
        worst_day=daily.loc[returns.idxmin(), "period"] if valid else None,
        daily_mean=float(returns.mean()) if valid else np.nan,
        daily_median=float(returns.median()) if valid else np.nan, daily_sample_std=float(std),
    )
    result.update(drawdown(equity, ledger.timestamp))
    for p in C.daily_quantiles:
        result[f"daily_quantile_{int(p*100):02}"] = float(returns.quantile(p, interpolation="linear")) if valid else np.nan
    for p in C.tail_fractions:
        count = math.ceil(p*len(returns))
        mean = float(returns.nsmallest(count).mean()) if valid and len(returns) >= round(1/p) else np.nan
        result[f"tail_{int(p*100)}_count"] = count
        result[f"tail_{int(p*100)}_signed_mean"] = mean
        result[f"tail_{int(p*100)}_loss_magnitude"] = max(0., -mean) if np.isfinite(mean) else np.nan
    return result


def execution_metrics(ledger: pd.DataFrame) -> dict:
    fills = ledger.loc[ledger.fill_quantity.ne(0)]
    orders = ledger.loc[ledger.order_quantity.ne(0)]
    raw = ledger.raw_target.abs().dropna()
    # No warmup zeros invented; terminal substitution is reported independently.
    weight = ledger.actual_weight
    n_days = ledger.timestamp.dt.strftime("%Y-%m-%d").nunique()
    transitions = ledger.halted & ~ledger.halted.shift(1, fill_value=False)
    result = dict(
        bars=len(ledger), orders=len(orders), nonzero_fills=len(fills),
        order_fraction=len(orders)/len(ledger), fill_fraction=len(fills)/len(ledger),
        total_executed_notional=float(ledger.executed_notional.sum()),
        turnover=float(ledger.turnover.sum()), average_daily_turnover=float(ledger.turnover.sum()/n_days),
        fees=float(ledger.fee.sum()), slippage=float(ledger.slippage.sum()),
        fee_fraction_initial_equity=float(ledger.fee.sum()/C.initial_equity_usdt),
        slippage_fraction_initial_equity=float(ledger.slippage.sum()/C.initial_equity_usdt),
        raw_target_count=len(raw), mean_absolute_target=float(raw.mean()), median_absolute_target=float(raw.median()),
        mean_absolute_exposure=float(weight.abs().mean()), median_absolute_exposure=float(weight.abs().median()),
        maximum_absolute_exposure=float(weight.abs().max()), mean_signed_exposure=float(weight.mean()),
        long_time_fraction=float(ledger.quantity.gt(0).mean()), short_time_fraction=float(ledger.quantity.lt(0).mean()),
        flat_time_fraction=float(ledger.quantity.eq(0).mean()),
        reversals=int((ledger.quantity*ledger.quantity.shift(1)).lt(0).sum()),
        halt_transitions=int(transitions.sum()), nonpositive_closes=int(ledger.equity.le(0).sum()),
        terminal_residual=float(ledger.quantity.iloc[-1]), terminal_override_count=int(ledger.terminal_override.sum()),
        first_fill= fills.timestamp.iloc[0].isoformat() if len(fills) else None,
        last_fill=fills.timestamp.iloc[-1].isoformat() if len(fills) else None,
        max_local_equity_error=float(ledger.reconciliation_error.abs().max()),
        max_shadow_equity_error=float(ledger.shadow_equity_error.abs().max()),
    )
    for side in ("long", "short"):
        for part in ("gross", "fee", "slippage"):
            result[f"{side}_{part}"] = float(ledger[f"{side}_{part}"].sum())
        result[f"{side}_adjusted_pnl"] = result[f"{side}_gross"]-result[f"{side}_fee"]-result[f"{side}_slippage"]
    result["contribution_reconciliation_error"] = result["long_adjusted_pnl"]+result["short_adjusted_pnl"]-(ledger.equity.iloc[-1]-C.initial_equity_usdt)
    # Order notionals are measured at reference opens; fill notionals use actual prices.
    notionals = (orders.order_quantity*orders.open).abs()
    result["order_notional_mean"] = float(notionals.mean())
    for p in (0., .01, .05, .5, .95, .99, 1.):
        result[f"order_notional_quantile_{int(p*100):02}"] = float(notionals.quantile(p, interpolation="linear"))
    return result

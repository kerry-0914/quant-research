"""Parameter-explicit net account analytics and independent reconciliation.

Calendar, drawdown and daily statistics adapt the definitions in the unchanged
backtest/performance.py. No frozen configuration or strategy/research imports.
"""
from dataclasses import dataclass
import math

import numpy as np
import pandas as pd

from quant_research.alphas.base import finite_number, numeric, utc


@dataclass(frozen=True)
class AnalyticsSpec:
    initial_equity: float
    period_start: pd.Timestamp
    period_end: pd.Timestamp
    base_minutes: int = 15
    annualization_days: int = 365
    risk_free_rate: float = 0.
    tail_fractions: tuple[float, ...] = (.01, .05)
    quantiles: tuple[float, ...] = (.01, .05, .10, .50, .90, .95, .99)
    funding_label: str = "trading-cost-adjusted, excluding funding"
    instrument: str = "BTCUSDT"
    schema_version: int = 1

    def __post_init__(self) -> None:
        finite_number(self.initial_equity, "initial_equity")
        finite_number(self.risk_free_rate, "risk_free_rate")
        utc(self.period_start)
        utc(self.period_end)
        if self.initial_equity <= 0 or self.period_start >= self.period_end:
            raise ValueError("Positive initial equity and nonempty period required")
        if any(t != t.floor("15min") for t in (self.period_start, self.period_end)):
            raise ValueError("Period must lie on UTC 15-minute grid")
        if type(self.base_minutes) is not int or self.base_minutes != 15 or self.instrument != "BTCUSDT":
            raise ValueError("Only BTCUSDT 15-minute account analytics supported")
        if type(self.annualization_days) is not int or self.annualization_days != 365 or self.risk_free_rate != 0:
            raise ValueError("365-day annualization and zero benchmark required")
        for name in ("tail_fractions", "quantiles"):
            values = getattr(self, name)
            if not isinstance(values, tuple):
                raise ValueError("Immutable probability tuples required")
            for p in values:
                finite_number(p, name)
                if not 0 < p < 1:
                    raise ValueError("Probabilities must lie in (0,1)")
            if len(set(values)) != len(values):
                raise ValueError("Unique probabilities required")
        if self.funding_label not in ("trading-cost-adjusted, excluding funding",
                                     "trading-cost-adjusted, including explicit synthetic funding",
                                     "trading-cost-adjusted, including approved provided funding"):
            raise ValueError("Explicit supported funding label required")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("Unsupported analytics schema")


_BASE = ("timestamp", "valuation_at", "initial_equity", "funding_label", "equity",
         "unfunded_open_equity", "pre_trade_equity", "open_equity")


def _checked(ledger: pd.DataFrame, spec: AnalyticsSpec, extra: tuple[str, ...] = ()) -> pd.DataFrame:
    if not isinstance(spec, AnalyticsSpec) or not isinstance(ledger, pd.DataFrame) or ledger.empty or not ledger.columns.is_unique:
        raise ValueError("Nonempty ledger and AnalyticsSpec required")
    if not set(_BASE+extra).issubset(ledger.columns):
        raise ValueError("Ledger lacks required analytics columns")
    data = ledger.copy(deep=True).reset_index(drop=True)
    for column in ("timestamp", "valuation_at"):
        if not isinstance(data[column].dtype, pd.DatetimeTZDtype) or str(data[column].dt.tz) != "UTC":
            raise ValueError("UTC account event and valuation timestamps required")
    expected = pd.date_range(spec.period_start, spec.period_end, freq="15min", inclusive="left")
    if not pd.DatetimeIndex(data.timestamp).equals(expected):
        raise ValueError("Ledger must cover the exact complete declared period")
    if not data.valuation_at.equals((data.timestamp+pd.Timedelta(minutes=15)).rename("valuation_at")):
        raise ValueError("Valuation must occur at the completed close")
    if not data.funding_label.eq(spec.funding_label).all():
        raise ValueError("Funding assumption mismatch")
    for name, expected_value in (("instrument", spec.instrument), ("base_minutes", spec.base_minutes), ("schema_version", 1)):
        if name in data and not data[name].eq(expected_value).all():
            raise ValueError("Ledger instrument/frequency/schema mismatch")
    for name in ("base_minutes", "schema_version"):
        if name in data and any(type(value) is not int for value in data[name].tolist()):
            raise ValueError("Integer ledger metadata required")
    if not np.array_equal(numeric(data.initial_equity, "initial_equity"), np.full(len(data),spec.initial_equity)):
        raise ValueError("Account and analytics initial equity must match")
    for name in ("equity", "unfunded_open_equity", "pre_trade_equity", "open_equity")+extra:
        numeric(data[name], name, missing=name in ("fill_price", "actual_weight", "close_weight", "desired_quantity", "raw_target", "turnover"))
    if spec.funding_label.endswith("excluding funding"):
        for name in ("funding", "cumulative_funding"):
            if name in data and not data[name].eq(0).all():
                raise ValueError("Excluded funding ledger contains funding")
    for name in ("fee", "slippage", "executed_notional", "cumulative_fees", "cumulative_slippage"):
        if name in data and data[name].lt(0).any():
            raise ValueError("Trading costs and filled notionals must be nonnegative")
    data["_insolvent"] = data[["equity","unfunded_open_equity","pre_trade_equity","open_equity"]].le(0).any(axis=1).cummax()
    return data


def _metadata(spec: AnalyticsSpec) -> dict:
    return dict(schema_version=1, instrument=spec.instrument, base_minutes=spec.base_minutes,
                initial_equity=spec.initial_equity, period_start=spec.period_start.isoformat(),
                period_end=spec.period_end.isoformat(), funding_label=spec.funding_label)


def calendar_returns(ledger: pd.DataFrame, spec: AnalyticsSpec, frequency: str = "day") -> pd.DataFrame:
    """UTC bar-open calendar attribution; first period begins at explicit capital.

    Full calendar coverage includes flat/warmup dates. Intraperiod/open/funded
    insolvency invalidates that calendar bucket and all subsequent buckets.
    """
    formats = {"day":"%Y-%m-%d", "month":"%Y-%m", "year":"%Y"}
    if frequency not in formats:
        raise ValueError("Calendar frequency must be day/month/year")
    data = _checked(ledger, spec)
    keys = data.timestamp.dt.strftime(formats[frequency])
    rows, starting = [], spec.initial_equity
    for period, group in data.groupby(keys, sort=True):
        ending = float(group.equity.iloc[-1])
        invalid = bool(group._insolvent.any())
        value = ending/starting-1 if not invalid and starting > 0 else np.nan
        status = "unavailable: nonpositive equity" if invalid else "available"
        if not invalid and not np.isfinite(value):
            raise ArithmeticError("Nonfinite calendar return")
        row = dict(period=period, first_bar=group.timestamp.iloc[0], last_bar=group.timestamp.iloc[-1],
                   valuation_at=group.valuation_at.iloc[-1], starting_equity=starting, ending_equity=ending,
                   minimum_equity=float(group.equity.min()), return_status=status, **_metadata(spec))
        row["return"] = value
        for name in ("fee", "slippage", "funding", "turnover", "executed_notional",
                     "long_gross", "short_gross", "long_fee", "short_fee", "long_slippage",
                     "short_slippage", "long_funding", "short_funding"):
            if name in group:
                if name != "turnover":
                    numeric(group[name], name)
                row[name] = float(group[name].sum()) if not group[name].isna().any() else np.nan
        rows.append(row)
        starting = ending
    return pd.DataFrame(rows)


def drawdown(ledger: pd.DataFrame, spec: AnalyticsSpec) -> dict:
    """Initial capital included; earliest deepest trough/latest preceding equal peak."""
    data = _checked(ledger, spec)
    values = np.r_[spec.initial_equity,data.equity.to_numpy()]
    times = [spec.period_start, *data.valuation_at]
    peaks = np.maximum.accumulate(values)
    losses = 1-values/peaks
    trough = int(np.argmax(losses))
    peak = int(np.flatnonzero(values[:trough+1] == peaks[trough])[-1])
    recoveries = np.flatnonzero(values[trough+1:] >= peaks[trough])
    recovery = trough+1+int(recoveries[0]) if len(recoveries) else None
    if losses[trough] == 0:
        recovery = trough
    endpoint = recovery if recovery is not None else len(values)-1
    return dict(**_metadata(spec), max_drawdown=float(losses[trough]),
                drawdown_peak=times[peak].isoformat(), drawdown_trough=times[trough].isoformat(),
                drawdown_recovery=times[recovery].isoformat() if recovery is not None else None,
                peak_to_trough_days=(times[trough]-times[peak]).total_seconds()/86400,
                underwater_days=(times[endpoint]-times[peak]).total_seconds()/86400)


def performance_metrics(ledger: pd.DataFrame, spec: AnalyticsSpec) -> dict:
    data = _checked(ledger, spec, ("cumulative_fees","cumulative_slippage","cumulative_funding"))
    daily = calendar_returns(data, spec)
    returns = daily["return"]
    valid = not bool(data._insolvent.any())
    n = len(returns)
    std = float(returns.std(ddof=1)) if valid and n >= 2 else None
    final = float(data.equity.iloc[-1])
    fees, slip, funding = (float(data[name].iloc[-1]) for name in ("cumulative_fees","cumulative_slippage","cumulative_funding"))
    elapsed = (spec.period_end-spec.period_start).total_seconds()/86400
    annualized = None
    annualized_status = "unavailable: nonpositive equity"
    if valid:
        exponent = (math.log(final)-math.log(spec.initial_equity))*spec.annualization_days/elapsed
        try:
            annualized = math.expm1(exponent)
            annualized_status = "available" if math.isfinite(annualized) else "unavailable: numerical overflow"
            if not math.isfinite(annualized): annualized = None
        except OverflowError:
            annualized_status = "unavailable: numerical overflow"
    status = "available" if valid else "unavailable: nonpositive equity"
    sharpe_status = status if not valid else "unavailable: fewer than 2 daily returns" if n < 2 else (
        "unavailable: zero daily variance" if std == 0 else "available")
    result = dict(**_metadata(spec), final_equity=final, net_pnl=final-spec.initial_equity,
                  same_path_gross_final_equity=final+fees+slip,
                  same_path_gross_pnl=final-spec.initial_equity+fees+slip,
                  reference_price_pnl_excluding_funding=final-spec.initial_equity+fees+slip-funding,
                  fees=fees, slippage=slip, funding=funding,
                  total_return=final/spec.initial_equity-1 if valid else None, total_return_status=status,
                  annualized_return=annualized, annualized_return_status=annualized_status,
                  annualized_sharpe=float(returns.mean()/std*np.sqrt(spec.annualization_days)) if sharpe_status=="available" else None,
                  sharpe_status=sharpe_status, annualized_volatility=std*np.sqrt(spec.annualization_days) if std is not None else None,
                  volatility_status=status if not valid else "available" if n >= 2 else "unavailable: fewer than 2 daily returns",
                  daily_count=n, elapsed_days=elapsed, valid_positive_equity=valid,
                  daily_mean=float(returns.mean()) if valid else None,
                  daily_median=float(returns.median()) if valid else None, daily_sample_std=std,
                  worst_daily_return=float(returns.min()) if valid else None,
                  worst_day=str(daily.loc[returns.idxmin(),"period"]) if valid else None)
    result.update(drawdown(data,spec))
    for p in spec.quantiles:
        result[f"daily_quantile_{format(p,'.8g')}"] = float(returns.quantile(p, interpolation="linear")) if valid else None
    for p in spec.tail_fractions:
        count = math.ceil(p*n)
        available = valid and n >= math.ceil(1/p)
        mean = float(returns.nsmallest(count).mean()) if available else None
        key = f"tail_{format(p,'.8g')}"
        result[f"{key}_count"] = count
        result[f"{key}_signed_mean"] = mean
        result[f"{key}_loss_magnitude"] = max(0.,-mean) if available else None
        result[f"{key}_status"] = "available" if available else status if not valid else "unavailable: insufficient tail observations"
    return result


def execution_metrics(ledger: pd.DataFrame, spec: AnalyticsSpec) -> dict:
    data = _checked(ledger, spec, ("quantity","order_quantity","fill_quantity","executed_notional",
                                 "fee","slippage","funding","actual_weight","turnover","cancelled_quantity"))
    weight = data.actual_weight
    valid_exposure = not bool(data._insolvent.any()) and weight.notna().all()
    # Halted rows with no fill have zero notional and zero actual turnover even
    # though their per-equity ratio is undefined; nonzero notional requires >0.
    active = data.executed_notional.ne(0)
    if (active & data.pre_trade_equity.le(0)).any():
        raise ValueError("Filled notional requires positive pre-fill equity")
    ratios = data.loc[active,"executed_notional"]/data.loc[active,"pre_trade_equity"]
    turnover = float(ratios.sum())
    n_days = data.timestamp.dt.strftime("%Y-%m-%d").nunique()
    filled = data.loc[data.fill_quantity.ne(0)]
    result = dict(**_metadata(spec), bars=len(data), orders=int(data.order_quantity.ne(0).sum()),
                  nonzero_fills=len(filled), fees=float(data.fee.sum()), slippage=float(data.slippage.sum()),
                  funding=float(data.funding.sum()), total_executed_notional=float(data.executed_notional.sum()),
                  turnover=turnover, average_daily_turnover=turnover/n_days,
                  fee_fraction_initial_equity=float(data.fee.sum()/spec.initial_equity),
                  slippage_fraction_initial_equity=float(data.slippage.sum()/spec.initial_equity),
                  cancelled_absolute_quantity=float(data.cancelled_quantity.abs().sum()),
                  exposure_status="available" if valid_exposure else "unavailable: nonpositive equity",
                  mean_absolute_exposure=float(weight.abs().mean()) if valid_exposure else None,
                  median_absolute_exposure=float(weight.abs().median()) if valid_exposure else None,
                  maximum_absolute_exposure=float(weight.abs().max()) if valid_exposure else None,
                  mean_signed_exposure=float(weight.mean()) if valid_exposure else None,
                  long_time_fraction=float(data.quantity.gt(0).mean()), short_time_fraction=float(data.quantity.lt(0).mean()),
                  flat_time_fraction=float(data.quantity.eq(0).mean()),
                  reversals=int((data.quantity*data.quantity.shift(1)).lt(0).sum()),
                  terminal_residual=float(data.quantity.iloc[-1]),
                  first_fill=filled.timestamp.iloc[0].isoformat() if len(filled) else None,
                  last_fill=filled.timestamp.iloc[-1].isoformat() if len(filled) else None)
    for side in ("long","short"):
        for part in ("gross","fee","slippage","funding"):
            if f"{side}_{part}" in data: result[f"{side}_{part}"] = float(data[f"{side}_{part}"].sum())
    return result


def reconcile(ledger: pd.DataFrame, spec: AnalyticsSpec) -> dict:
    """Independent every-row inventory/cash/equity/cost/funding and shadow audit.

    Scale-aware bounds never affect positions or orders. First failing identity
    raises ArithmeticError with timestamp/residual; maxima retain witness times.
    """
    required = ("open","close","quantity","entry_price","cash","realized_pnl","unrealized_pnl",
                "cumulative_fees","cumulative_slippage","cumulative_funding","fill_quantity",
                "fill_price","fee","slippage","funding","order_quantity","cancelled_quantity",
                "executed_notional","turnover","actual_weight","close_weight","same_path_gross_equity","long_gross","short_gross",
                "long_fee","short_fee","long_slippage","short_slippage","long_funding","short_funding")
    data = _checked(ledger,spec,required)
    if not data[["open","close"]].gt(0).all().all():
        raise ValueError("Strictly positive reference prices required")
    maxima, timestamps = {}, {}
    old_q, previous_close, previous_equity = 0., float(data.open.iloc[0]), spec.initial_equity
    shadow_cash = spec.initial_equity
    prior_fee = prior_slip = prior_funding = gross_sum = 0.
    prior_cash, prior_basis = spec.initial_equity, 0.

    def check(name: str, actual: float, expected: float, t: pd.Timestamp) -> None:
        if not np.isfinite(actual) or not np.isfinite(expected):
            raise ArithmeticError(f"Nonfinite {name} at {t.isoformat()}")
        error = abs(actual-expected)
        tolerance = 2e-7+1e-10*max(spec.initial_equity,abs(expected))
        if name not in maxima or error > maxima[name]:
            maxima[name],timestamps[name] = float(error),t.isoformat()
        if error > tolerance:
            raise ArithmeticError(f"{name} failed at {t.isoformat()}: residual={error:.17g}, tolerance={tolerance:.17g}")

    for row in data.itertuples(index=False):
        t = row.timestamp
        q, dq = row.quantity,row.fill_quantity
        reference = old_q*(row.open-previous_close)+q*(row.close-row.open)
        gross_sum += reference
        shadow_cash -= dq*row.open
        check("inventory",q,old_q+dq,t)
        for name, expected_value in (
            ("turnover", row.executed_notional/row.pre_trade_equity if row.pre_trade_equity > 0 else np.nan),
            ("actual_weight", q*row.open/row.open_equity if row.open_equity > 0 else np.nan),
            ("close_weight", q*row.close/row.equity if row.equity > 0 else np.nan)):
            actual_value = getattr(row,name)
            if np.isnan(expected_value):
                if not pd.isna(actual_value):
                    raise ArithmeticError(f"Undefined {name} must remain unavailable at {t.isoformat()}")
            else:
                check(name,actual_value,expected_value,t)
        check("cancelled_quantity",row.cancelled_quantity,row.order_quantity-dq,t)
        check("cash",row.cash,spec.initial_equity+row.realized_pnl-row.cumulative_fees+row.cumulative_funding,t)
        check("unrealized",row.unrealized_pnl,q*(row.close-row.entry_price),t)
        check("close_equity",row.equity,row.cash+row.unrealized_pnl,t)
        check("unfunded_open",row.unfunded_open_equity,prior_cash+old_q*(row.open-prior_basis),t)
        check("funded_open",row.pre_trade_equity,row.unfunded_open_equity+row.funding,t)
        check("post_fill_equity",row.open_equity,row.cash+q*(row.open-row.entry_price),t)
        check("local_equity",row.equity,previous_equity+reference+row.funding-row.fee-row.slippage,t)
        check("shadow_equity",row.equity,shadow_cash+q*row.close-row.cumulative_fees-row.cumulative_slippage+row.cumulative_funding,t)
        check("cumulative_fee",row.cumulative_fees,prior_fee+row.fee,t)
        check("cumulative_slippage",row.cumulative_slippage,prior_slip+row.slippage,t)
        check("cumulative_funding",row.cumulative_funding,prior_funding+row.funding,t)
        check("gross_decomposition",row.same_path_gross_equity,row.equity+row.cumulative_fees+row.cumulative_slippage,t)
        check("side_movement",row.long_gross+row.short_gross,reference,t)
        check("side_fees",row.long_fee+row.short_fee,row.fee,t)
        check("side_slippage",row.long_slippage+row.short_slippage,row.slippage,t)
        check("side_funding",row.long_funding+row.short_funding,row.funding,t)
        check("aggregate_equity",row.equity,spec.initial_equity+gross_sum+row.cumulative_funding-row.cumulative_fees-row.cumulative_slippage,t)
        if dq:
            if not np.isfinite(row.fill_price) or row.fill_price <= 0 or row.fee < 0:
                raise ArithmeticError(f"Invalid fill evidence at {t.isoformat()}")
            check("slippage_attribution",row.slippage,dq*(row.fill_price-row.open),t)
            check("filled_notional",row.executed_notional,abs(dq*row.fill_price),t)
        else:
            if not pd.isna(row.fill_price):
                raise ArithmeticError(f"Unexpected fill price without fill at {t.isoformat()}")
            for name in ("fee","slippage","executed_notional"):
                check("no_fill_"+name,getattr(row,name),0.,t)
        old_q,previous_close,previous_equity = q,row.close,row.equity
        prior_cash,prior_basis = row.cash,row.entry_price
        prior_fee,prior_slip,prior_funding = row.cumulative_fees,row.cumulative_slippage,row.cumulative_funding
    return dict(**_metadata(spec), status="passed", rows=len(data), absolute_tolerance=2e-7,
                relative_tolerance=1e-10, maximum_absolute_errors=maxima, maximum_error_at=timestamps,
                terminal_equity=float(data.equity.iloc[-1]))

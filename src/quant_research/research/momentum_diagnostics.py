"""Task 11A descriptive statistics. Decimal returns unless explicitly _bps.

Global memberships are fixed before selecting years/UTC slots. Nothing here
selects parameters, estimates trading PnL, or grants data access.
"""
import numpy as np
import pandas as pd

from .distribution_diagnostics import rank_contribution, lag_autocorrelation, return_distribution

DEPENDENCE_LAGS = (1, 2, 3, 6, 12, 24, 42, 54, 126, 252)


def quantiles(x: pd.Series) -> tuple[pd.Series, np.ndarray, str]:
    if len(x) < 5:
        return pd.Series(np.nan, index=x.index), np.array([]), "unavailable: fewer than 5 pairs"
    try:
        bins, edges = pd.qcut(x, 5, labels=False, retbins=True, duplicates="raise")
        return bins, edges, "available"
    except ValueError:
        return pd.Series(np.nan, index=x.index), np.array([]), "unavailable: duplicate quantile edges"


def _ties(x: pd.Series, prefix: str) -> dict:
    counts = x.value_counts()
    return {prefix+"_unique": x.nunique(), prefix+"_zero": int(x.eq(0).sum()),
            prefix+"_tied_fraction": float(counts[counts.gt(1)].sum()/len(x)) if len(x) else None,
            prefix+"_max_tie": int(counts.max()) if len(counts) else 0}


def summary(frame: pd.DataFrame) -> tuple[dict, list[dict]]:
    x, y = frame.alpha, frame.target
    ok = len(frame) >= 2 and x.nunique() > 1 and y.nunique() > 1
    out = dict(n_obs=len(frame), units="decimal_return", pearson=x.corr(y) if ok else None,
               spearman=x.rank(method="average").corr(y.rank(method="average")) if ok else None,
               correlation_status="available" if ok else "unavailable: insufficient or constant paired column",
               **_ties(x, "alpha"), **_ties(y, "target"))
    stats = return_distribution(y)
    out.update(unconditional_mean=stats["mean_bps"]/10000,
               unconditional_median=stats["median_bps"]/10000,
               unconditional_status=stats["basic_status"],
               positive_fraction=stats["positive_fraction"], negative_fraction=stats["negative_fraction"],
               zero_fraction=stats["zero_fraction"])
    rows = []
    for q in range(5):
        values = y.loc[frame["quantile"].eq(q)]
        dist = return_distribution(values)
        rows.append(dict(quantile=q+1, n=len(values), mean=dist["mean_bps"]/10000,
                         median=dist["median_bps"]/10000, mean_bps=dist["mean_bps"],
                         median_bps=dist["median_bps"], status=dist["basic_status"]))
    out.update(unconditional_mean_bps=stats["mean_bps"],unconditional_median_bps=stats["median_bps"])
    a, b = rows[0], rows[-1]
    out.update(mean_spread=b["mean"]-a["mean"], median_spread=b["median"]-a["median"],
               spread_status="available" if min(a["n"], b["n"]) >= 2 else "unavailable: fewer than 2 observations per extreme bucket")
    out.update(mean_spread_bps=out["mean_spread"]*10000,median_spread_bps=out["median_spread"]*10000)
    for label, mask in (("positive", x.gt(0)), ("negative", x.lt(0)), ("zero", x.eq(0))):
        values = y.loc[mask]
        dist = return_distribution(values)
        mean, median = dist["mean_bps"]/10000, dist["median_bps"]/10000
        out.update({label+"_momentum_n": len(values), label+"_momentum_mean": mean,
                    label+"_momentum_median": median, label+"_momentum_status": dist["basic_status"],
                    label+"_mean_minus_unconditional": mean-out["unconditional_mean"],
                    label+"_median_minus_unconditional": median-out["unconditional_median"]})
    mask = x.ne(0) & y.ne(0)
    xx, yy = x[mask], y[mask]
    positive, negative = yy.gt(0), yy.lt(0)
    if len(yy):
        hit = float((xx.gt(0)==positive).mean())
        pplus = float(positive.mean())
        pminus = float(negative.mean())
        majority = max(pplus, pminus)
    else:
        hit = pplus = pminus = majority = None
    balanced = (.5*(xx.loc[positive].gt(0).mean()+xx.loc[negative].lt(0).mean())
                if positive.any() and negative.any() else None)
    out.update(n_directional=len(yy), directional_excluded=len(frame)-len(yy),
               n_positive_target=int(positive.sum()), n_negative_target=int(negative.sum()),
               hit_rate=hit, always_positive=pplus, always_negative=pminus, majority_direction=majority,
               advantage_positive=hit-pplus if len(yy) else None,
               advantage_majority=hit-majority if len(yy) else None,
               directional_status="available" if len(yy) else "unavailable: no nonzero pairs",
               balanced_accuracy=balanced,
               balanced_status="available" if balanced is not None else "unavailable: missing target sign class",
               n_cross_year_targets=int((frame.timestamp.dt.year!=frame.exit_at.dt.year).sum()))
    return out, rows


def describe(frame: pd.DataFrame, years: range) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Frame already has exact chronological paired timestamps/values."""
    if not isinstance(frame,pd.DataFrame) or not {"timestamp","exit_at","alpha","target"}<=set(frame.columns):
        raise ValueError("Explicit paired observations required")
    times=pd.DatetimeIndex(frame.timestamp)
    if str(times.tz)!="UTC" or times.hasnans or not times.is_unique or not times.is_monotonic_increasing:
        raise ValueError("Strict chronological UTC observations required; no sorting or dropping")
    if not np.isfinite(frame[["alpha","target"]].to_numpy(dtype=float)).all():
        raise ValueError("Finite paired values required; no omission")
    data = frame.copy(deep=True)
    data["quantile"], edges, qstatus = quantiles(data.alpha)
    summaries, buckets, slots, dependence = [], [], [], []
    for kind, group, mask in [("full", "full", np.ones(len(data), dtype=bool)),
                              *[("annual", str(y), data.timestamp.dt.year.eq(y)) for y in years]]:
        sample = data.loc[mask]
        values, rows = summary(sample)
        values.update(group_kind=kind, group=group, quantile_status=qstatus,
                      quantile_scope="global sample, retrospective")
        summaries.append(values)
        for row in rows:
            buckets.append(dict(group_kind=kind, group=group, quantile_status=qstatus,
                                lower=edges[row["quantile"]-1] if len(edges) else None,
                                upper=edges[row["quantile"]] if len(edges) else None, **row))
    for hour in (0, 4, 8, 12, 16, 20):
        values, _ = summary(data.loc[data.timestamp.dt.hour.eq(hour)])
        slots.append(dict(utc_open_hour=hour, **values))
    contribution = rank_contribution(data.alpha, data.target)
    for name, values in (("momentum", data.alpha.to_numpy()), ("target", data.target.to_numpy()),
                         ("rank_product_not_influence_function", contribution)):
        for lag in DEPENDENCE_LAGS:
            dependence.append(dict(series=name, lag_4h_bars=lag, **lag_autocorrelation(values, lag)))
    return data, pd.DataFrame(summaries), pd.DataFrame(buckets), pd.DataFrame(slots), pd.DataFrame(dependence)

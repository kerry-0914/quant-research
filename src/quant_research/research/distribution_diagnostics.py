"""Descriptive return distributions and serial dependence, without inference."""

import numpy as np
import pandas as pd

LAGS = (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024)


def return_distribution(values: pd.Series) -> dict:
    """Returns in decimal units in; bps statistics out; fractions remain [0,1].

    Basic statistics require two observations. Tail percentiles require at
    least one observation per nominal tail (100/20/10 for 1/5/10 percent).
    These are disclosure floors, not claims of statistical precision.
    """
    x = values.to_numpy(dtype=float)
    if not np.isfinite(x).all():
        raise ValueError("Finite observations required")
    n = len(x)
    result = dict(n=n, basic_status="available" if n>=2 else "unavailable: fewer than 2",
                  mean_bps=float(values.mean()*10000) if n>=2 else np.nan,
                  median_bps=float(values.median()*10000) if n>=2 else np.nan,
                  std_bps=float(values.std(ddof=1)*10000) if n>=2 else np.nan)
    for p, minimum in ((1,100),(5,20),(10,10),(90,10),(95,20),(99,100)):
        result[f"p{p}_bps"] = float(np.percentile(x,p,method="linear")*10000) if n>=minimum else np.nan
    for name, mask in (("positive",x>0),("negative",x<0),("zero",x==0)):
        result[f"{name}_fraction"] = float(mask.mean()) if n>=2 else np.nan
    ordered = np.sort(x)
    for pct in (5,10):
        removed = n*pct//100
        retained = n-2*removed
        result[f"trim{pct}_removed_each_tail"] = removed
        result[f"trim{pct}_retained_n"] = retained
        available = removed>=1 and retained>=2
        result[f"trim{pct}_status"] = "available" if available else "unavailable: no tail observation removable"
        result[f"trim{pct}_mean_bps"] = float(ordered[removed:n-removed].mean()*10000) if available else np.nan
    return result


def distribution_pair(pairs: pd.DataFrame, bins: pd.Series) -> dict:
    """Q1/Q5 statistics using externally fixed memberships, including for years."""
    if not pairs.index.equals(bins.index):
        raise ValueError("Membership index must match pairs")
    groups = {q:pairs.loc[bins.eq(q-1),"target"] for q in (1,5)}
    stats = {q:return_distribution(v) for q,v in groups.items()}
    result = dict(n_obs=len(pairs), unassigned=int(bins.isna().sum()))
    for q in (1,5):
        result.update({f"Q{q}_{name}":value for name,value in stats[q].items()})
    # Difference in decimal units before bps conversion reproduces Task 6B-1.
    result["ordinary_spread_bps"] = float((groups[5].mean()-groups[1].mean())*10000) if min(map(len,groups.values()))>=2 else np.nan
    for metric in ("median_bps","positive_fraction","trim5_mean_bps","trim10_mean_bps"):
        result[{"median_bps":"median_spread_bps", "positive_fraction":"positive_fraction_difference",
                "trim5_mean_bps":"trim5_spread_bps", "trim10_mean_bps":"trim10_spread_bps"}[metric]] = stats[5][metric]-stats[1][metric]
    return result


def rank_contribution(alpha: pd.Series, target: pd.Series) -> np.ndarray:
    """Product of full paired-sample average ranks standardized with ddof=0.

    Its sample mean equals Spearman (up to roundoff). Its ACF is a diagnostic,
    not an influence function or the sampling dependence of the estimator.
    """
    if not alpha.index.equals(target.index):
        raise ValueError("Paired indices required")
    if not np.isfinite(alpha.to_numpy(dtype=float)).all() or not np.isfinite(target.to_numpy(dtype=float)).all():
        raise ValueError("Finite paired observations required")
    if len(alpha)<2 or alpha.nunique()<2 or target.nunique()<2:
        return np.full(len(alpha),np.nan)
    a = alpha.rank(method="average").to_numpy(dtype=float)
    b = target.rank(method="average").to_numpy(dtype=float)
    return ((a-a.mean())/a.std(ddof=0))*((b-b.mean())/b.std(ddof=0))


def lag_autocorrelation(values: np.ndarray, lag: int) -> dict:
    """Pearson correlation of x[lag:] and x[:-lag], each centered separately.

    Require at least three lagged pairs and nonconstant slices; never compress
    missing observations or wrap the time axis. Negative ACF is retained.
    """
    if not isinstance(lag,int) or isinstance(lag,bool) or lag<1:
        raise ValueError("Positive integer lag required")
    x = np.asarray(values,dtype=float)
    if x.ndim!=1:
        raise ValueError("One-dimensional series required")
    pairs = max(0,len(x)-lag)
    if pairs<3:
        return dict(acf=np.nan,lag_pairs=pairs,status="unavailable: fewer than 3 lagged pairs")
    if not np.isfinite(x).all():
        return dict(acf=np.nan,lag_pairs=pairs,status="unavailable: nonfinite series")
    a,b = x[lag:]-x[lag:].mean(),x[:-lag]-x[:-lag].mean()
    aa,bb = np.einsum("i,i->",a,a),np.einsum("i,i->",b,b)
    if aa==0 or bb==0:
        return dict(acf=np.nan,lag_pairs=pairs,status="unavailable: constant lagged slice")
    return dict(acf=float(np.clip(np.einsum("i,i->",a,b)/np.sqrt(aa*bb),-1,1)),
                lag_pairs=pairs,status="available")

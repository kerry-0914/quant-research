"""Causal empirical percentiles against a fixed number of previous valid values."""

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_complex_dtype, is_numeric_dtype


def rolling_midrank_percentile(values: pd.Series, window: int) -> pd.Series:
    """Return (previous_less + 0.5 * previous_equal) / window at each row.

    Use exactly the previous ``window`` nonmissing observations in supplied row
    order. Missing current values produce NaN and never enter history. Infinities
    are invalid. Require a complete window; never expand, fill or use future rows.
    Preserve the input index, including duplicate labels, without mutating input.
    Values are represented as float64 (as are momentum and pandas rolling ranks).

    With a = previous_less and b = previous_equal, the current value's average
    rank in [previous window, current] is a + (b+2)/2. Subtracting 1 removes its
    own contribution exactly, leaving a + b/2. Divide by window, NOT window+1.
    This is an implementation identity, not inclusion in the reference CDF.

    pandas' rolling rank maintains a skip list: O(n log(window)) computation,
    O(window) rolling state plus O(n) input/output buffers; no full-sample ranks.
    """
    if type(window) is not int or window <= 0:
        raise ValueError("window must be a positive integer")
    if (not isinstance(values, pd.Series) or not is_numeric_dtype(values.dtype)
            or is_bool_dtype(values.dtype) or is_complex_dtype(values.dtype)):
        raise ValueError("values must be a real numeric pandas Series")
    array = values.to_numpy(dtype=float, na_value=np.nan)
    if np.isinf(array).any():
        raise ValueError("Infinite observations are invalid")
    valid = ~np.isnan(array)
    result = np.full(len(array), np.nan)
    if valid.sum() > window:
        compact = pd.Series(array[valid])
        ranks = compact.rolling(window+1, min_periods=window+1).rank(
            method="average", ascending=True, pct=False)
        result[valid] = (ranks.to_numpy()-1)/window
    return pd.Series(result, index=values.index, name=f"rolling_percentile_{window}")


def rolling_rank_reversal_alpha(momentum: pd.Series, window: int) -> pd.Series:
    """Continuous 1-2P forecast, known after the current momentum is available.

    For close-based momentum, signal t is known after bar t completes. Earliest
    target entry is open[t+1]. This is an alpha forecast, not a trading position.
    """
    return (1-2*rolling_midrank_percentile(momentum, window)).rename(f"reversal_alpha_{window}")

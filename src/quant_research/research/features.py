"""Deterministic trailing features for completed canonical OHLCV bars."""

import pandas as pd

from quant_research.data.models import validate_ohlcv


def trailing_momentum(df: pd.DataFrame, lookback: int) -> pd.Series:
    """Return close[t] / close[t-lookback] - 1 aligned to input row t.

    Timestamps denote candle OPEN time, but this feature is known only after
    bar t completes. Callers must supply completed bars; no wall-clock check is
    made. No price after t is used. Lookback counts supplied rows, not elapsed
    time; missing candles are not filled. The first lookback rows and ratios
    with a zero denominator are unavailable (NaN).

    Preserve the input index without mutating df. Return a Series named
    'momentum_{lookback}'. Invalid lookbacks or OHLCV inputs raise ValueError.
    """
    if type(lookback) is not int or lookback <= 0:
        raise ValueError("lookback must be a positive integer number of bars.")
    data = validate_ohlcv(df)
    previous_close = data["close"].shift(lookback)
    result = data["close"] / previous_close.mask(previous_close.eq(0)) - 1
    return result.rename(f"momentum_{lookback}")

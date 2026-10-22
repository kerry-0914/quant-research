"""Future research labels with explicit next-bar-open entry semantics."""

import pandas as pd

from quant_research.data.models import validate_ohlcv


def tradable_forward_return(df: pd.DataFrame, horizon: int) -> pd.Series:
    """Return close[t+horizon] / open[t+1] - 1 aligned to signal row t.

    OHLCV timestamps denote candle OPEN time. A feature using close[t] is known
    only after t completes; its earliest assumed entry is open[t+1]. H=1 ends
    at close[t+1], H=2 at close[t+2]. Movement from close[t] to open[t+1] is
    excluded. This is a gross research label, not an executed trade or net PnL.

    Labels use future prices and must never be used as contemporaneous features.
    Callers must supply completed bars and slice the intended research period
    before calculation to avoid labels crossing into a held-out period.
    Horizon counts supplied rows; missing candles are not filled. The final
    horizon rows and zero-entry-price ratios are unavailable (NaN).

    Preserve df and its index. Return a Series named 'forward_return_{horizon}'.
    Invalid horizons or canonical OHLCV inputs raise ValueError.
    """
    if type(horizon) is not int or horizon <= 0:
        raise ValueError("horizon must be a positive integer number of bars.")
    data = validate_ohlcv(df)
    entry = data["open"].shift(-1)
    exit_price = data["close"].shift(-horizon)
    result = exit_price / entry.mask(entry.eq(0)) - 1
    return result.rename(f"forward_return_{horizon}")

"""Download an open-time range by paginating the existing Binance adapter."""

from datetime import datetime

import pandas as pd

from quant_research.data.binance import fetch_klines
from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv


PAGE_SIZE = 500


def download_ohlcv(
    symbol: str,
    interval: str,
    start_time: datetime,
    end_time: datetime,
) -> pd.DataFrame:
    """Return candles with open times in [start_time, end_time).

    Bounds must be UTC-aware datetime objects (including pandas Timestamps),
    at or after the Unix epoch and representable at nanosecond precision.
    Symbol and interval validation is delegated to the existing adapter.

    Continue until the requested bound is reached or an empty page is returned,
    even after short pages. Overlapping timestamps keep the first occurrence.
    No missing candles are synthesized and no completed-candle policy is applied.
    An empty page ends collection; it does not certify gap-free market history.

    Raises:
        ValueError: For invalid bounds or invalid canonical data.
        RuntimeError: If pagination makes no progress or the adapter fails.
    """
    bounds = []
    for name, value in (("start_time", start_time), ("end_time", end_time)):
        if not isinstance(value, datetime) or pd.isna(value):
            raise ValueError(f"{name} must be a timezone-aware UTC datetime.")
        timestamp = pd.Timestamp(value)
        if timestamp.tz is None or str(timestamp.tz) != "UTC":
            raise ValueError(f"{name} must be a timezone-aware UTC datetime.")
        try:
            nanoseconds = timestamp.value
        except OverflowError as exc:
            raise ValueError(f"{name} is outside the supported timestamp range.") from exc
        if nanoseconds < 0:
            raise ValueError(f"{name} must be at or after the Unix epoch.")
        bounds.append(timestamp)
    start, end = bounds
    if start >= end:
        raise ValueError("start_time must be < end_time.")

    # Integer ceiling preserves sub-millisecond bounds without float rounding.
    cursor_ms = -(-start.value // 1_000_000)
    last_ms = -(-end.value // 1_000_000) - 1
    pages = []
    while cursor_ms <= last_ms:
        page = fetch_klines(
            symbol=symbol,
            interval=interval,
            limit=PAGE_SIZE,
            start_time=cursor_ms,
            end_time=last_ms,
        )
        if page.empty:
            break
        latest_ms = page["timestamp"].max().value // 1_000_000
        if latest_ms < cursor_ms:
            raise RuntimeError("Historical download made no progress in candle open timestamps.")
        pages.append(page)
        cursor_ms = latest_ms + 1

    if pages:
        data = pd.concat(pages, ignore_index=True)
        data = data.loc[(data["timestamp"] >= start) & (data["timestamp"] < end)]
        data = (
            data.drop_duplicates(subset="timestamp", keep="first")
            .sort_values("timestamp")
            .reset_index(drop=True)
        )
    else:
        data = pd.DataFrame({
            "timestamp": pd.Series(dtype="datetime64[ns, UTC]"),
            **{column: pd.Series(dtype="float64") for column in OHLCV_COLUMNS[1:]},
        })
    return validate_ohlcv(data)

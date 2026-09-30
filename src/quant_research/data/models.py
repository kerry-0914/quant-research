"""Canonical OHLCV data with UTC candle-open timestamps."""

import pandas as pd
from pandas.api.types import is_bool_dtype, is_complex_dtype, is_numeric_dtype


OHLCV_COLUMNS = ("timestamp", "open", "high", "low", "close", "volume")


def validate_ohlcv(data: pd.DataFrame) -> pd.DataFrame:
    """Validate candles and return an independent copy in canonical column order.

    Require exactly the canonical columns, a timezone-aware UTC datetime column,
    ascending unique timestamps, and real numeric OHLCV columns without missing
    values. Numeric strings, booleans, and complex numbers are not accepted.
    Rows are never sorted, deduplicated, or repaired. Empty frames are allowed
    if they have the required columns and dtypes. The input is never modified.

    Each timestamp denotes candle OPEN time. The caller must ensure this
    semantic meaning; it cannot be inferred from the values alone. A candle's
    completed OHLCV values are not available at its open time.

    Raises:
        ValueError: If the input violates the canonical schema.
    """
    if not isinstance(data, pd.DataFrame):
        raise ValueError("OHLCV data must be a pandas DataFrame.")

    if not data.columns.is_unique:
        raise ValueError("OHLCV column names must be unique.")
    missing = [column for column in OHLCV_COLUMNS if column not in data.columns]
    extra = [column for column in data.columns if column not in OHLCV_COLUMNS]
    if missing or extra:
        raise ValueError(f"Invalid OHLCV columns: missing={missing}, extra={extra}.")

    timestamps = data["timestamp"]
    if not isinstance(timestamps.dtype, pd.DatetimeTZDtype):
        raise ValueError("timestamp must have a timezone-aware UTC datetime dtype.")
    if str(timestamps.dt.tz) != "UTC":
        raise ValueError("timestamp timezone must be UTC.")
    if timestamps.isna().any():
        raise ValueError("timestamp must not contain missing values (NaT).")
    if timestamps.duplicated().any():
        raise ValueError("timestamp values must be unique.")
    if not timestamps.is_monotonic_increasing:
        raise ValueError("timestamp values must be sorted chronologically ascending.")

    for column in OHLCV_COLUMNS[1:]:
        values = data[column]
        if (
            not is_numeric_dtype(values.dtype)
            or is_bool_dtype(values.dtype)
            or is_complex_dtype(values.dtype)
        ):
            raise ValueError(f"{column} must contain real numeric values.")
        if values.isna().any():
            raise ValueError(f"{column} must not contain missing values (NaN).")

    if (
        (data["high"] < data["open"])
        | (data["high"] < data["close"])
        | (data["high"] < data["low"])
    ).any():
        raise ValueError("high must be >= open, close, and low.")
    if (
        (data["low"] > data["open"])
        | (data["low"] > data["close"])
        | (data["low"] > data["high"])
    ).any():
        raise ValueError("low must be <= open, close, and high.")
    if (data["volume"] < 0).any():
        raise ValueError("volume must be >= 0.")

    return data.loc[:, list(OHLCV_COLUMNS)].copy()

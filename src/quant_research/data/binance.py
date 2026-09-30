"""One-batch public Binance USDⓈ-M Futures kline adapter."""

import json
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

import pandas as pd

from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv


BASE_URL = "https://fapi.binance.com"
KLINES_ENDPOINT = "/fapi/v1/klines"
REQUEST_TIMEOUT_SECONDS = 10
SUPPORTED_INTERVALS = ("15m", "1h")


def fetch_klines(
    symbol: str,
    interval: str,
    limit: int = 500,
    start_time: int | None = None,
    end_time: int | None = None,
) -> pd.DataFrame:
    """Fetch one batch of candles without authentication or pagination.

    Time bounds are nonnegative integer Unix milliseconds. Omitted bounds use
    Binance's defaults (the latest candles when both are omitted). Symbols are
    stripped and uppercased. Only 15m and 1h intervals are supported in V1.

    Returned timestamps denote candle OPEN time in UTC. The response may include
    an unfinished candle; this function does not filter for closed candles.
    Empty responses return a typed, empty canonical DataFrame.

    Raises:
        ValueError: For invalid inputs or malformed/invalid candle data.
        RuntimeError: For HTTP, network, or Binance API failures.
    """
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("symbol must be a non-empty string.")
    if interval not in SUPPORTED_INTERVALS:
        raise ValueError("interval must be '15m' or '1h'.")
    if type(limit) is not int or not 1 <= limit <= 1500:
        raise ValueError("limit must be an integer between 1 and 1500.")
    for name, value in (("start_time", start_time), ("end_time", end_time)):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f"{name} must be nonnegative integer Unix milliseconds.")
    if start_time is not None and end_time is not None and start_time > end_time:
        raise ValueError("start_time must be <= end_time.")

    params: dict[str, str | int] = {
        "symbol": symbol.strip().upper(), "interval": interval, "limit": limit
    }
    if start_time is not None:
        params["startTime"] = start_time
    if end_time is not None:
        params["endTime"] = end_time
    url = f"{BASE_URL}{KLINES_ENDPOINT}?{urlencode(params)}"

    try:
        with urlopen(url, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            payload = json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f"Binance kline HTTP error {exc.code}: {exc.reason}") from exc
    except (URLError, OSError, HTTPException) as exc:
        raise RuntimeError(f"Binance kline network error: {exc}") from exc
    except (ValueError, UnicodeError) as exc:
        raise ValueError("Malformed Binance kline response: invalid JSON.") from exc

    if isinstance(payload, dict) and "code" in payload:
        raise RuntimeError(
            f"Binance API error {payload['code']}: {payload.get('msg', 'unknown error')}"
        )
    if not isinstance(payload, list) or any(
        not isinstance(row, list) or len(row) != 12 for row in payload
    ):
        raise ValueError("Malformed Binance kline response: expected a list of 12-field rows.")
    if any(type(row[0]) is not int for row in payload):
        raise ValueError("Malformed Binance kline response: open time must be integer milliseconds.")

    # Only the first six fields belong to the current canonical schema.
    data = pd.DataFrame([row[:6] for row in payload], columns=OHLCV_COLUMNS)
    try:
        data["timestamp"] = pd.to_datetime(data["timestamp"], unit="ms", utc=True)
        for column in OHLCV_COLUMNS[1:]:
            data[column] = pd.to_numeric(data[column], errors="raise")
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f"Malformed Binance kline response: {exc}") from exc

    return validate_ohlcv(data)

from unittest.mock import Mock, call

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from quant_research.data import downloader
from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv


START = pd.Timestamp("2024-01-01T00:00:00Z")
START_MS = 1704067200000


def candles(count: int, interval: str = "15min") -> pd.DataFrame:
    return pd.DataFrame({
        "timestamp": pd.date_range(START, periods=count, freq=interval),
        "open": [100.0] * count,
        "high": [102.0] * count,
        "low": [99.0] * count,
        "close": [101.0] * count,
        "volume": [10.0] * count,
    })


@pytest.fixture(autouse=True)
def fetch_mock(monkeypatch: pytest.MonkeyPatch) -> Mock:
    # Unexpected extra calls fail locally rather than reaching the internet.
    mock = Mock(side_effect=AssertionError("Unexpected adapter call"))
    monkeypatch.setattr(downloader, "fetch_klines", mock)
    return mock


@pytest.mark.parametrize(("interval", "frequency"), [("15m", "15min"), ("1h", "1h")])
def test_one_data_page(interval: str, frequency: str, fetch_mock: Mock) -> None:
    page = candles(3, frequency)
    fetch_mock.side_effect = [page, page.iloc[:0]]
    end = page["timestamp"].iloc[-1] + pd.Timedelta(frequency)

    result = downloader.download_ohlcv("BTCUSDT", interval, START, end)

    assert_frame_equal(result, page)
    assert fetch_mock.call_count == 2  # Empty response confirms exhaustion.


def test_multiple_pages_and_request_advancement(fetch_mock: Mock) -> None:
    expected = candles(503)
    fetch_mock.side_effect = [expected.iloc[:500], expected.iloc[500:], expected.iloc[:0]]
    end_ms = START_MS + 503 * 900_000

    result = downloader.download_ohlcv(
        "BTCUSDT", "15m", START, pd.Timestamp(end_ms, unit="ms", tz="UTC")
    )

    assert_frame_equal(result, expected)
    assert fetch_mock.call_args_list == [
        call(symbol="BTCUSDT", interval="15m", limit=500,
             start_time=START_MS, end_time=end_ms - 1),
        call(symbol="BTCUSDT", interval="15m", limit=500,
             start_time=START_MS + 499 * 900_000 + 1, end_time=end_ms - 1),
        call(symbol="BTCUSDT", interval="15m", limit=500,
             start_time=START_MS + 502 * 900_000 + 1, end_time=end_ms - 1),
    ]


def test_half_open_range_filters_both_bounds(fetch_mock: Mock) -> None:
    page = candles(5)
    original = page.copy()
    fetch_mock.side_effect = [page]

    result = downloader.download_ohlcv(
        "BTCUSDT", "15m", page["timestamp"].iloc[1], page["timestamp"].iloc[3]
    )

    assert_frame_equal(result, page.iloc[1:3].reset_index(drop=True))
    assert_frame_equal(page, original)
    fetch_mock.assert_called_once()


def test_boundary_overlap_keeps_first_and_orders_rows(fetch_mock: Mock) -> None:
    expected = candles(5)
    overlap = expected.iloc[2:].copy()
    overlap.loc[2, "volume"] = 20.0
    fetch_mock.side_effect = [expected.iloc[:3], overlap, expected.iloc[:0]]

    result = downloader.download_ohlcv("BTCUSDT", "15m", START, START + pd.Timedelta(hours=2))

    assert_frame_equal(result, expected)
    assert result["timestamp"].is_unique
    assert result["timestamp"].is_monotonic_increasing


def test_short_pages_do_not_stop_pagination(fetch_mock: Mock) -> None:
    expected = candles(4)
    fetch_mock.side_effect = [expected.iloc[:2], expected.iloc[2:], expected.iloc[:0]]

    result = downloader.download_ohlcv("BTCUSDT", "15m", START, START + pd.Timedelta(hours=1))

    assert_frame_equal(result, expected)
    assert fetch_mock.call_count == 3


def test_empty_first_response(fetch_mock: Mock) -> None:
    fetch_mock.side_effect = [candles(0)]

    result = downloader.download_ohlcv("BTCUSDT", "15m", START, START + pd.Timedelta(hours=1))

    assert result.empty
    assert list(result.columns) == list(OHLCV_COLUMNS)
    assert_frame_equal(validate_ohlcv(result), result)
    fetch_mock.assert_called_once()


@pytest.mark.parametrize("offset", [0, -1])
def test_invalid_bound_order(offset: int, fetch_mock: Mock) -> None:
    with pytest.raises(ValueError, match="start_time must be < end_time"):
        downloader.download_ohlcv("BTCUSDT", "15m", START, START + pd.Timedelta(hours=offset))
    fetch_mock.assert_not_called()


@pytest.mark.parametrize("bound", ["start_time", "end_time"])
@pytest.mark.parametrize("value", [
    START.tz_localize(None), START.tz_convert("Asia/Taipei"),
    START.tz_convert("Europe/London"), pd.NaT, "2024-01-01T00:00:00Z",
])
def test_invalid_bound_timezone_or_type(bound: str, value: object, fetch_mock: Mock) -> None:
    bounds = {"start_time": START, "end_time": START + pd.Timedelta(hours=1), bound: value}
    with pytest.raises(ValueError, match=f"{bound} must be a timezone-aware UTC datetime"):
        downloader.download_ohlcv("BTCUSDT", "15m", **bounds)
    fetch_mock.assert_not_called()


def test_pre_epoch_bound(fetch_mock: Mock) -> None:
    with pytest.raises(ValueError, match="Unix epoch"):
        downloader.download_ohlcv("BTCUSDT", "15m", pd.Timestamp("1969-01-01", tz="UTC"), START)
    fetch_mock.assert_not_called()


def test_no_progress_on_repeated_page(fetch_mock: Mock) -> None:
    page = candles(2)
    fetch_mock.side_effect = [page, page.copy()]

    with pytest.raises(RuntimeError, match="no progress"):
        downloader.download_ohlcv("BTCUSDT", "15m", START, START + pd.Timedelta(hours=1))
    assert fetch_mock.call_count == 2


def test_no_progress_on_first_stale_page(fetch_mock: Mock) -> None:
    fetch_mock.side_effect = [candles(1)]
    with pytest.raises(RuntimeError, match="no progress"):
        downloader.download_ohlcv(
            "BTCUSDT", "15m", START + pd.Timedelta(minutes=15), START + pd.Timedelta(hours=1)
        )
    fetch_mock.assert_called_once()


def test_sub_millisecond_bounds(fetch_mock: Mock) -> None:
    page = candles(2)
    fetch_mock.side_effect = [page]
    start = START + pd.Timedelta(microseconds=500)
    end = page["timestamp"].iloc[1] + pd.Timedelta(microseconds=500)

    result = downloader.download_ohlcv("BTCUSDT", "15m", start, end)

    assert_frame_equal(result, page.iloc[1:].reset_index(drop=True))
    fetch_mock.assert_called_once_with(
        symbol="BTCUSDT", interval="15m", limit=500,
        start_time=START_MS + 1, end_time=START_MS + 900_000,
    )


def test_range_without_representable_millisecond(fetch_mock: Mock) -> None:
    result = downloader.download_ohlcv(
        "BTCUSDT", "15m", START + pd.Timedelta(microseconds=100),
        START + pd.Timedelta(microseconds=500),
    )
    assert result.empty
    assert_frame_equal(validate_ohlcv(result), result)
    fetch_mock.assert_not_called()


def test_adapter_error_propagates(fetch_mock: Mock) -> None:
    fetch_mock.side_effect = RuntimeError("Binance network error")
    with pytest.raises(RuntimeError, match="Binance network error"):
        downloader.download_ohlcv("BTCUSDT", "15m", START, START + pd.Timedelta(hours=1))
    fetch_mock.assert_called_once()


def test_final_canonical_validation(monkeypatch: pytest.MonkeyPatch, fetch_mock: Mock) -> None:
    fetch_mock.side_effect = [candles(0)]
    validator = Mock(wraps=validate_ohlcv)
    monkeypatch.setattr(downloader, "validate_ohlcv", validator)

    result = downloader.download_ohlcv("BTCUSDT", "15m", START, START + pd.Timedelta(hours=1))

    validator.assert_called_once()
    assert_frame_equal(result, validator.call_args.args[0])

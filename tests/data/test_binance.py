import json
from io import BytesIO
from unittest.mock import Mock
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

import pandas as pd
import pytest
from pandas.api.types import is_numeric_dtype

from quant_research.data import binance
from quant_research.data.models import OHLCV_COLUMNS


@pytest.fixture
def raw_klines() -> list[list]:
    return [
        [1704067200000, "42000.50", "42100", "41900", "42050", "12.5",
         1704068099999, "525000", 100, "6", "252000", "0"],
        [1704070800000, "42050", "42200", "42000", "42150", "8",
         1704071699999, "336000", 80, "4", "168000", "0"],
    ]


@pytest.fixture(autouse=True)
def http_mock(monkeypatch: pytest.MonkeyPatch, raw_klines: list[list]) -> Mock:
    # Every test replaces the transport, so no test can call Binance through it.
    mock = Mock(return_value=BytesIO(json.dumps(raw_klines).encode()))
    monkeypatch.setattr(binance, "urlopen", mock)
    return mock


@pytest.mark.parametrize("interval", ["15m", "1h"])
def test_valid_response_conversion(interval: str, http_mock: Mock) -> None:
    result = binance.fetch_klines("BTCUSDT", interval)

    assert list(result.columns) == list(OHLCV_COLUMNS)
    assert result["timestamp"].tolist() == [
        pd.Timestamp("2024-01-01T00:00:00Z"),
        pd.Timestamp("2024-01-01T01:00:00Z"),
    ]
    assert str(result["timestamp"].dt.tz) == "UTC"
    assert result.iloc[:, 1:].values.tolist() == [
        [42000.5, 42100, 41900, 42050, 12.5],
        [42050, 42200, 42000, 42150, 8],
    ]
    assert all(is_numeric_dtype(result[column]) for column in OHLCV_COLUMNS[1:])
    http_mock.assert_called_once()
    request = urlsplit(http_mock.call_args.args[0])
    assert request.scheme == "https"
    assert request.netloc == "fapi.binance.com"
    assert request.path == "/fapi/v1/klines"
    assert parse_qs(request.query) == {
        "symbol": ["BTCUSDT"], "interval": [interval], "limit": ["500"]
    }
    assert http_mock.call_args.kwargs == {"timeout": 10}


@pytest.mark.parametrize("limit", [1, 1500])
def test_explicit_request_parameters(http_mock: Mock, limit: int) -> None:
    binance.fetch_klines(" btcusdt ", "15m", limit, start_time=0, end_time=1704070800000)

    assert parse_qs(urlsplit(http_mock.call_args.args[0]).query) == {
        "symbol": ["BTCUSDT"], "interval": ["15m"], "limit": [str(limit)],
        "startTime": ["0"], "endTime": ["1704070800000"],
    }


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"interval": "1m"}, "interval"),
        ({"symbol": ""}, "symbol"),
        ({"symbol": "  "}, "symbol"),
        ({"symbol": None}, "symbol"),
        ({"limit": 0}, "limit"),
        ({"limit": -1}, "limit"),
        ({"limit": 1501}, "limit"),
        ({"limit": 1.5}, "limit"),
        ({"limit": True}, "limit"),
        ({"start_time": -1}, "start_time"),
        ({"end_time": "2024-01-01"}, "end_time"),
        ({"start_time": True}, "start_time"),
        ({"start_time": 2, "end_time": 1}, "start_time must be <= end_time"),
    ],
)
def test_invalid_inputs_do_not_request(overrides: dict, message: str, http_mock: Mock) -> None:
    arguments = {"symbol": "BTCUSDT", "interval": "15m", **overrides}

    with pytest.raises(ValueError, match=message):
        binance.fetch_klines(**arguments)
    http_mock.assert_not_called()


@pytest.mark.parametrize("payload", [None, {}, "unexpected", [123], [[1, "2"]]])
def test_malformed_response_shape(payload: object, http_mock: Mock) -> None:
    http_mock.return_value = BytesIO(json.dumps(payload).encode())

    with pytest.raises(ValueError, match="Malformed Binance kline response"):
        binance.fetch_klines("BTCUSDT", "15m")


@pytest.mark.parametrize(("index", "value"), [(0, "bad time"), (0, True), (1, "bad price")])
def test_malformed_response_values(
    raw_klines: list[list], http_mock: Mock, index: int, value: object
) -> None:
    raw_klines[0][index] = value
    http_mock.return_value = BytesIO(json.dumps(raw_klines).encode())

    with pytest.raises(ValueError, match="Malformed Binance kline response"):
        binance.fetch_klines("BTCUSDT", "15m")


def test_invalid_json(http_mock: Mock) -> None:
    http_mock.return_value = BytesIO(b"not JSON")

    with pytest.raises(ValueError, match="invalid JSON"):
        binance.fetch_klines("BTCUSDT", "15m")


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (HTTPError("https://example.invalid", 429, "Too Many Requests", {}, None), "HTTP error 429"),
        (URLError("connection failed"), "network error"),
        (TimeoutError("timed out"), "network error"),
    ],
)
def test_transport_failure(error: Exception, message: str, http_mock: Mock) -> None:
    http_mock.side_effect = error

    with pytest.raises(RuntimeError, match=message):
        binance.fetch_klines("BTCUSDT", "15m")
    http_mock.assert_called_once()


def test_api_failure(http_mock: Mock) -> None:
    http_mock.return_value = BytesIO(b'{"code": -1121, "msg": "Invalid symbol."}')

    with pytest.raises(RuntimeError, match="Binance API error -1121: Invalid symbol"):
        binance.fetch_klines("BTCUSDT", "15m")


def test_empty_response(http_mock: Mock) -> None:
    http_mock.return_value = BytesIO(b"[]")

    result = binance.fetch_klines("BTCUSDT", "15m")

    assert result.empty
    assert list(result.columns) == list(OHLCV_COLUMNS)
    assert str(result["timestamp"].dt.tz) == "UTC"
    assert all(is_numeric_dtype(result[column]) for column in OHLCV_COLUMNS[1:])


def test_delegates_to_canonical_validator(monkeypatch: pytest.MonkeyPatch) -> None:
    validator = Mock(side_effect=ValueError("canonical validation failure"))
    monkeypatch.setattr(binance, "validate_ohlcv", validator)

    with pytest.raises(ValueError, match="canonical validation failure"):
        binance.fetch_klines("BTCUSDT", "15m")
    validator.assert_called_once()
    converted = validator.call_args.args[0]
    assert list(converted.columns) == list(OHLCV_COLUMNS)
    assert str(converted["timestamp"].dt.tz) == "UTC"

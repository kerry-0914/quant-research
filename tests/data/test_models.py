import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv


@pytest.fixture
def candles() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=3, freq="h", tz="UTC"),
            "open": [100.0, 102.0, 101.0],
            "high": [103.0, 104.0, 101.0],
            "low": [99.0, 100.0, 101.0],
            "close": [102.0, 101.0, 101.0],
            "volume": [10.0, 12.0, 0.0],
        }
    )


def test_valid_data_returns_independent_copy(candles: pd.DataFrame) -> None:
    original = candles.copy()
    result = validate_ohlcv(candles)

    assert_frame_equal(result, original)
    assert result is not candles
    result.loc[0, "close"] = 100.0
    assert_frame_equal(candles, original)


def test_column_order_is_normalized(candles: pd.DataFrame) -> None:
    reordered = candles.loc[:, list(reversed(OHLCV_COLUMNS))]
    original = reordered.copy()

    assert_frame_equal(validate_ohlcv(reordered), candles)
    assert_frame_equal(reordered, original)


def test_unsorted_timestamps_are_rejected(candles: pd.DataFrame) -> None:
    unsorted = candles.iloc[::-1].copy()
    original = unsorted.copy()

    with pytest.raises(ValueError, match="sorted chronologically ascending"):
        validate_ohlcv(unsorted)
    assert_frame_equal(unsorted, original)


def test_duplicate_timestamps_are_rejected(candles: pd.DataFrame) -> None:
    candles.loc[1, "timestamp"] = candles.loc[0, "timestamp"]

    with pytest.raises(ValueError, match="timestamp values must be unique"):
        validate_ohlcv(candles)


@pytest.mark.parametrize("timezone", ["Asia/Taipei", "Europe/London"])
def test_non_utc_timestamps_are_rejected(
    candles: pd.DataFrame, timezone: str
) -> None:
    candles["timestamp"] = candles["timestamp"].dt.tz_convert(timezone)

    with pytest.raises(ValueError, match="timezone must be UTC"):
        validate_ohlcv(candles)


def test_naive_timestamps_are_rejected(candles: pd.DataFrame) -> None:
    candles["timestamp"] = candles["timestamp"].dt.tz_localize(None)

    with pytest.raises(ValueError, match="timezone-aware UTC"):
        validate_ohlcv(candles)


def test_string_timestamps_are_rejected(candles: pd.DataFrame) -> None:
    candles["timestamp"] = candles["timestamp"].astype(str)

    with pytest.raises(ValueError, match="timezone-aware UTC"):
        validate_ohlcv(candles)


def test_missing_timestamps_are_rejected(candles: pd.DataFrame) -> None:
    candles.loc[0, "timestamp"] = pd.NaT

    with pytest.raises(ValueError, match="timestamp must not contain missing"):
        validate_ohlcv(candles)


@pytest.mark.parametrize("column", OHLCV_COLUMNS[1:])
def test_nan_values_are_rejected(candles: pd.DataFrame, column: str) -> None:
    candles.loc[0, column] = float("nan")

    with pytest.raises(ValueError, match=f"{column} must not contain missing"):
        validate_ohlcv(candles)


@pytest.mark.parametrize("column", OHLCV_COLUMNS[1:])
@pytest.mark.parametrize("value", ["100", True, 100 + 1j])
def test_invalid_numeric_types_are_rejected(
    candles: pd.DataFrame, column: str, value: object
) -> None:
    candles[column] = value

    with pytest.raises(ValueError, match=f"{column} must contain real numeric"):
        validate_ohlcv(candles)


@pytest.mark.parametrize(
    ("open_price", "high", "low", "close", "message"),
    [
        (104.0, 103.0, 99.0, 102.0, "high must be"),
        (100.0, 103.0, 99.0, 104.0, "high must be"),
        (100.0, 98.0, 99.0, 100.0, "high must be"),
        (98.0, 103.0, 99.0, 102.0, "low must be"),
        (100.0, 103.0, 99.0, 98.0, "low must be"),
    ],
)
def test_invalid_ohlc_relationships_are_rejected(
    candles: pd.DataFrame,
    open_price: float,
    high: float,
    low: float,
    close: float,
    message: str,
) -> None:
    candles.loc[0, ["open", "high", "low", "close"]] = [
        open_price, high, low, close
    ]

    with pytest.raises(ValueError, match=message):
        validate_ohlcv(candles)


def test_negative_volume_is_rejected(candles: pd.DataFrame) -> None:
    candles.loc[0, "volume"] = -1.0

    with pytest.raises(ValueError, match="volume must be >= 0"):
        validate_ohlcv(candles)


def test_missing_column_is_rejected(candles: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="missing=.*volume"):
        validate_ohlcv(candles.drop(columns="volume"))


def test_extra_column_is_rejected(candles: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="extra=.*symbol"):
        validate_ohlcv(candles.assign(symbol="BTCUSDT"))


def test_duplicate_column_names_are_rejected(candles: pd.DataFrame) -> None:
    duplicated = pd.concat([candles, candles[["volume"]]], axis=1)

    with pytest.raises(ValueError, match="column names must be unique"):
        validate_ohlcv(duplicated)


def test_non_dataframe_is_rejected() -> None:
    with pytest.raises(ValueError, match="must be a pandas DataFrame"):
        validate_ohlcv(None)  # type: ignore[arg-type]


def test_typed_empty_frame_is_valid(candles: pd.DataFrame) -> None:
    empty = candles.iloc[:0]

    assert_frame_equal(validate_ohlcv(empty), empty)

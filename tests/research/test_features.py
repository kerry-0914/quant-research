import pandas as pd
import pytest
from pandas.testing import assert_frame_equal, assert_series_equal

from quant_research.research.features import trailing_momentum


@pytest.fixture
def candles() -> pd.DataFrame:
    return pd.DataFrame({
        "timestamp": pd.date_range("2020-01-01", periods=4, freq="15min", tz="UTC"),
        "open": [100.0, 105.0, 115.0, 100.0],
        "high": [102.0, 112.0, 123.0, 102.0],
        "low": [99.0, 104.0, 114.0, 98.0],
        "close": [100.0, 110.0, 121.0, 99.0],
        "volume": [1.0] * 4,
    }, index=pd.Index([10, 20, 40, 80], name="row"))


@pytest.mark.parametrize(("lookback", "expected"), [
    (1, [float("nan"), 110 / 100 - 1, 121 / 110 - 1, 99 / 121 - 1]),
    (2, [float("nan"), float("nan"), 121 / 100 - 1, 99 / 110 - 1]),
])
def test_momentum_values_alignment_and_warmup(
    candles: pd.DataFrame, lookback: int, expected: list[float]
) -> None:
    result = trailing_momentum(candles, lookback)
    assert_series_equal(
        result, pd.Series(expected, index=candles.index, name=f"momentum_{lookback}"),
        check_exact=True,
    )
    assert result.iloc[:lookback].isna().all()


@pytest.mark.parametrize("lookback", [0, -1, True, False, 1.0, 1.5, "2", None])
def test_invalid_lookback(candles: pd.DataFrame, lookback: object) -> None:
    with pytest.raises(ValueError, match="lookback must be a positive integer"):
        trailing_momentum(candles, lookback)


def test_input_not_mutated(candles: pd.DataFrame) -> None:
    original = candles.copy(deep=True)
    result = trailing_momentum(candles, 1)
    result.iloc[1] = 999.0
    assert_frame_equal(candles, original)


def test_future_bars_do_not_change_past_features(candles: pd.DataFrame) -> None:
    expected = trailing_momentum(candles.iloc[:3], 1)
    changed = candles.copy()
    changed.loc[80, ["open", "high", "low", "close"]] = [200.0, 210.0, 190.0, 205.0]
    assert_series_equal(trailing_momentum(changed, 1).iloc[:3], expected)


def test_insufficient_history_and_empty_input(candles: pd.DataFrame) -> None:
    assert trailing_momentum(candles, len(candles)).isna().all()
    empty = trailing_momentum(candles.iloc[:0], 1)
    assert empty.empty
    assert empty.index.equals(candles.iloc[:0].index)


def test_zero_denominator_is_unavailable(candles: pd.DataFrame) -> None:
    candles.loc[10, ["open", "high", "low", "close"]] = 0.0
    assert pd.isna(trailing_momentum(candles, 1).iloc[1])


def test_invalid_canonical_input(candles: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="missing=.*volume"):
        trailing_momentum(candles.drop(columns="volume"), 1)

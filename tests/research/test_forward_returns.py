import pandas as pd
import pytest
from pandas.testing import assert_frame_equal, assert_series_equal

from quant_research.research.forward_returns import tradable_forward_return


@pytest.fixture
def candles() -> pd.DataFrame:
    return pd.DataFrame({
        "timestamp": pd.date_range("2020-01-01", periods=4, freq="15min", tz="UTC"),
        "open": [98.0, 102.0, 108.0, 120.0],
        "high": [101.0, 106.0, 112.0, 122.0],
        "low": [97.0, 101.0, 107.0, 118.0],
        "close": [100.0, 105.0, 110.0, 121.0],
        "volume": [1.0] * 4,
    }, index=pd.Index([10, 20, 40, 80], name="signal_row"))


@pytest.mark.parametrize(("horizon", "expected"), [
    (1, [105 / 102 - 1, 110 / 108 - 1, 121 / 120 - 1, float("nan")]),
    (2, [110 / 102 - 1, 121 / 108 - 1, float("nan"), float("nan")]),
])
def test_next_open_values_signal_alignment_and_unavailable_tail(
    candles: pd.DataFrame, horizon: int, expected: list[float]
) -> None:
    result = tradable_forward_return(candles, horizon)
    assert_series_equal(
        result, pd.Series(expected, index=candles.index, name=f"forward_return_{horizon}"),
        check_exact=True,
    )
    assert result.iloc[-horizon:].isna().all()


def test_excludes_gap_before_executable_open(candles: pd.DataFrame) -> None:
    result = tradable_forward_return(candles, 1)
    assert result.loc[10] == 105 / 102 - 1
    assert result.loc[10] != 105 / 100 - 1
    # Altering the signal close cannot alter its next-open forward label.
    changed = candles.copy()
    changed.loc[10, "close"] = 99.0
    assert tradable_forward_return(changed, 1).loc[10] == result.loc[10]


@pytest.mark.parametrize("horizon", [0, -1, True, False, 1.0, 1.5, "2", None])
def test_invalid_horizon(candles: pd.DataFrame, horizon: object) -> None:
    with pytest.raises(ValueError, match="horizon must be a positive integer"):
        tradable_forward_return(candles, horizon)


def test_input_not_mutated(candles: pd.DataFrame) -> None:
    original = candles.copy(deep=True)
    result = tradable_forward_return(candles, 1)
    result.iloc[0] = 999.0
    assert_frame_equal(candles, original)


def test_insufficient_future_and_empty_input(candles: pd.DataFrame) -> None:
    assert tradable_forward_return(candles, len(candles)).isna().all()
    empty = tradable_forward_return(candles.iloc[:0], 1)
    assert empty.empty
    assert empty.index.equals(candles.iloc[:0].index)


def test_zero_entry_is_unavailable(candles: pd.DataFrame) -> None:
    candles.loc[20, ["open", "low"]] = 0.0
    assert pd.isna(tradable_forward_return(candles, 1).iloc[0])


def test_invalid_canonical_input(candles: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="missing=.*volume"):
        tradable_forward_return(candles.drop(columns="volume"), 1)

from dataclasses import FrozenInstanceError
from unittest.mock import Mock

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv
from quant_research.research import periods


@pytest.fixture
def candles() -> pd.DataFrame:
    # Before, exactly at, and just before the next boundary for each period.
    timestamps = pd.to_datetime([
        "2019-12-31T23:59:59Z", "2020-01-01T00:00:00Z",
        "2024-12-31T23:59:59Z", "2025-01-01T00:00:00Z",
        "2025-12-31T23:59:59Z", "2026-01-01T00:00:00Z",
        "2026-06-30T23:59:59Z", "2026-07-01T00:00:00Z",
    ], utc=True)
    return pd.DataFrame({
        "timestamp": timestamps,
        "open": [100.0] * 8,
        "high": [102.0] * 8,
        "low": [99.0] * 8,
        "close": [101.0] * 8,
        "volume": [float(i) for i in range(8)],
    })


@pytest.mark.parametrize(("period", "start", "end"), [
    (periods.DEVELOPMENT, "2020-01-01", "2025-01-01"),
    (periods.VALIDATION_OOS, "2025-01-01", "2026-01-01"),
    (periods.FINAL_OOS, "2026-01-01", "2026-07-01"),
])
def test_exact_utc_boundaries(period: periods.ResearchPeriod, start: str, end: str) -> None:
    assert period.start == pd.Timestamp(start, tz="UTC")
    assert period.end == pd.Timestamp(end, tz="UTC")
    assert isinstance(period.start, pd.Timestamp)
    assert isinstance(period.end, pd.Timestamp)
    assert str(period.start.tz) == str(period.end.tz) == "UTC"


def test_period_is_immutable() -> None:
    with pytest.raises(FrozenInstanceError):
        periods.DEVELOPMENT.end = periods.FINAL_OOS.end


@pytest.mark.parametrize(("period", "indices"), [
    (periods.DEVELOPMENT, [1, 2]),
    (periods.VALIDATION_OOS, [3, 4]),
    (periods.FINAL_OOS, [5, 6]),
])
def test_half_open_boundaries(
    candles: pd.DataFrame, period: periods.ResearchPeriod, indices: list[int]
) -> None:
    result = periods.slice_period(candles, period, confirm_final_oos=True)
    assert_frame_equal(result, candles.iloc[indices])
    assert result["timestamp"].iloc[0] == period.start
    assert (result["timestamp"] < period.end).all()


def test_development_helper(candles: pd.DataFrame) -> None:
    assert_frame_equal(periods.get_development_data(candles), candles.iloc[1:3])


def test_validation_helper(candles: pd.DataFrame) -> None:
    assert_frame_equal(periods.get_validation_data(candles), candles.iloc[3:5])


def test_adjacent_periods_do_not_overlap(candles: pd.DataFrame) -> None:
    slices = [
        periods.get_development_data(candles),
        periods.get_validation_data(candles),
        periods.unlock_final_oos(candles, confirm=True),
    ]
    combined = pd.concat(slices)
    assert combined["timestamp"].is_unique
    assert_frame_equal(combined, candles.iloc[1:7])
    assert periods.DEVELOPMENT.end == periods.VALIDATION_OOS.start
    assert periods.VALIDATION_OOS.end == periods.FINAL_OOS.start


def test_final_oos_refuses_default_access(candles: pd.DataFrame) -> None:
    with pytest.raises(PermissionError, match="intentionally protected"):
        periods.unlock_final_oos(candles)


@pytest.mark.parametrize("confirmation", [False, None, 1, "True"])
def test_final_oos_requires_literal_confirmation(candles: pd.DataFrame, confirmation: object) -> None:
    with pytest.raises(PermissionError, match="confirm=True"):
        periods.unlock_final_oos(candles, confirm=confirmation)


def test_final_oos_explicit_unlock(candles: pd.DataFrame) -> None:
    assert_frame_equal(periods.unlock_final_oos(candles, confirm=True), candles.iloc[5:7])


def test_generic_slicer_protects_final_overlap(candles: pd.DataFrame) -> None:
    for period in (
        periods.FINAL_OOS,
        periods.ResearchPeriod("Custom", periods.DEVELOPMENT.start, periods.FINAL_OOS.end),
    ):
        with pytest.raises(PermissionError, match="intentionally protected"):
            periods.slice_period(candles, period)


def test_result_is_independent_and_canonical(candles: pd.DataFrame) -> None:
    reordered = candles.loc[:, list(reversed(OHLCV_COLUMNS))]
    original = reordered.copy(deep=True)
    result = periods.get_development_data(reordered)
    assert_frame_equal(result, candles.iloc[1:3])
    assert list(result.columns) == list(OHLCV_COLUMNS)
    assert result["timestamp"].dtype == candles["timestamp"].dtype
    assert result["timestamp"].is_monotonic_increasing
    result.loc[1, "volume"] = 999.0
    assert_frame_equal(reordered, original)


def test_invalid_canonical_input_is_rejected(candles: pd.DataFrame) -> None:
    # Validate the entire input, including rows outside the selected period.
    candles.loc[0, "volume"] = -1.0
    with pytest.raises(ValueError, match="volume must be >= 0"):
        periods.get_development_data(candles)


@pytest.mark.parametrize("empty_input", [False, True])
def test_empty_slice_is_valid(candles: pd.DataFrame, empty_input: bool) -> None:
    source = candles.iloc[:0] if empty_input else candles.iloc[5:7]
    result = periods.get_development_data(source)
    assert result.empty
    assert_frame_equal(result, source.iloc[:0])
    assert_frame_equal(validate_ohlcv(result), result)


def test_validator_is_called_on_input_and_output(
    candles: pd.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> None:
    validator = Mock(wraps=validate_ohlcv)
    monkeypatch.setattr(periods, "validate_ohlcv", validator)
    result = periods.get_development_data(candles)
    assert validator.call_count == 2
    assert validator.call_args_list[0].args[0] is candles
    assert_frame_equal(validator.call_args_list[1].args[0], result)


@pytest.mark.parametrize("invalid", [
    pd.Timestamp("2020-01-01"),
    pd.Timestamp("2020-01-01", tz="Asia/Taipei"),
    pd.NaT,
    "2020-01-01",
])
@pytest.mark.parametrize("bound", ["start", "end"])
def test_period_rejects_invalid_bounds(invalid: object, bound: str) -> None:
    bounds = {"start": periods.DEVELOPMENT.start, "end": periods.DEVELOPMENT.end, bound: invalid}
    with pytest.raises(ValueError, match="timezone-aware UTC pandas.Timestamp"):
        periods.ResearchPeriod("Invalid", **bounds)


@pytest.mark.parametrize("end", [periods.DEVELOPMENT.start, periods.DEVELOPMENT.start - pd.Timedelta(days=1)])
def test_period_rejects_invalid_order(end: pd.Timestamp) -> None:
    with pytest.raises(ValueError, match="start must be < end"):
        periods.ResearchPeriod("Invalid", periods.DEVELOPMENT.start, end)

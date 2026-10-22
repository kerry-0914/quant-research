from pathlib import Path

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv
from quant_research.data.storage import load_ohlcv, save_ohlcv


@pytest.fixture
def candles() -> pd.DataFrame:
    return pd.DataFrame({
        "timestamp": pd.date_range("2020-01-01", periods=3, freq="15min", tz="UTC"),
        "open": [100.25, 101.5, 102.0],
        "high": [103, 104, 105],
        "low": [99, 100, 101],
        "close": [101.5, 102.0, 103.25],
        "volume": [10.5, 0.0, 12.25],
    })


def test_save_creates_canonical_csv(tmp_path: Path, candles: pd.DataFrame) -> None:
    path = tmp_path / "candles.csv"
    assert save_ohlcv(candles, path) is None
    assert path.is_file()
    raw = pd.read_csv(path)
    assert list(raw.columns) == list(OHLCV_COLUMNS)
    assert raw["timestamp"].str.endswith("+00:00").all()
    assert_frame_equal(raw.drop(columns="timestamp"), candles.drop(columns="timestamp"))


def test_load_independent_csv(tmp_path: Path) -> None:
    path = tmp_path / "external.csv"
    path.write_text(
        "timestamp,open,high,low,close,volume\n"
        "2020-01-01T00:00:00Z,100.25,103,99,101.5,10.5\n", encoding="utf-8",
    )
    result = load_ohlcv(path)
    assert result.loc[0, "timestamp"] == pd.Timestamp("2020-01-01T00:00:00Z")
    assert result.iloc[0, 1:].tolist() == [100.25, 103, 99, 101.5, 10.5]
    assert all(pd.api.types.is_numeric_dtype(result[c]) for c in OHLCV_COLUMNS[1:])


@pytest.mark.parametrize("string_path", [False, True])
def test_round_trip(tmp_path: Path, candles: pd.DataFrame, string_path: bool) -> None:
    path = tmp_path / "round_trip.csv"
    argument = str(path) if string_path else path
    save_ohlcv(candles, argument)
    result = load_ohlcv(argument)
    assert_frame_equal(result, candles, check_dtype=False, check_exact=True)
    assert str(result["timestamp"].dt.tz) == "UTC"


def test_precise_values_and_nanosecond_timestamps(tmp_path: Path, candles: pd.DataFrame) -> None:
    candles["timestamp"] = candles["timestamp"].astype("datetime64[ns, UTC]")
    candles.loc[0, "timestamp"] += pd.Timedelta(nanoseconds=123456789)
    candles["volume"] = [0.12345678901234568, 1.0000000000000002, 123456789.12345679]
    path = tmp_path / "precise.csv"
    save_ohlcv(candles, path)
    assert_frame_equal(load_ohlcv(path), candles, check_dtype=False, check_exact=True)


def test_save_normalizes_without_mutation_or_index(tmp_path: Path, candles: pd.DataFrame) -> None:
    reordered = candles.loc[:, list(reversed(OHLCV_COLUMNS))]
    reordered.index = pd.Index([10, 20, 30], name="source_row")
    original = reordered.copy(deep=True)
    path = tmp_path / "canonical.csv"
    save_ohlcv(reordered, path)
    assert_frame_equal(reordered, original)
    assert path.read_text(encoding="utf-8").splitlines()[0] == ",".join(OHLCV_COLUMNS)
    assert_frame_equal(load_ohlcv(path), candles, check_dtype=False, check_exact=True)


def test_load_rejects_non_timestamp_first_header(tmp_path: Path, candles: pd.DataFrame) -> None:
    path = tmp_path / "reordered.csv"
    candles.loc[:, list(reversed(OHLCV_COLUMNS))].to_csv(path, index=False)
    with pytest.raises(ValueError, match="timestamp-first"):
        load_ohlcv(path)


def test_nested_directories(tmp_path: Path, candles: pd.DataFrame) -> None:
    path = tmp_path / "nested" / "history" / "candles.csv"
    save_ohlcv(candles, path)
    assert path.is_file()


def test_invalid_input_creates_nothing(tmp_path: Path, candles: pd.DataFrame) -> None:
    candles.loc[0, "volume"] = -1.0
    path = tmp_path / "not_created" / "invalid.csv"
    with pytest.raises(ValueError, match="volume must be >= 0"):
        save_ohlcv(candles, path)
    assert not path.parent.exists()


def test_invalid_input_preserves_existing_file(tmp_path: Path, candles: pd.DataFrame) -> None:
    path = tmp_path / "existing.csv"
    save_ohlcv(candles, path)
    original = path.read_bytes()
    with pytest.raises(ValueError, match="missing=.*volume"):
        save_ohlcv(candles.drop(columns="volume"), path)
    assert path.read_bytes() == original


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="CSV file not found.*missing.csv"):
        load_ohlcv(tmp_path / "missing.csv")


@pytest.mark.parametrize("kind", ["missing", "extra", "negative", "nonnumeric", "nan"])
def test_invalid_stored_data(tmp_path: Path, candles: pd.DataFrame, kind: str) -> None:
    if kind == "missing":
        candles = candles.drop(columns="volume")
    elif kind == "extra":
        candles = candles.assign(extra="unexpected")
    elif kind == "negative":
        candles.loc[0, "volume"] = -1.0
    elif kind == "nonnumeric":
        candles["volume"] = "invalid"
    else:
        candles.loc[0, "volume"] = float("nan")
    path = tmp_path / "invalid.csv"
    candles.to_csv(path, index=False)
    with pytest.raises(ValueError, match="Invalid stored OHLCV data.*invalid.csv"):
        load_ohlcv(path)


@pytest.mark.parametrize("timestamp", ["2020-01-01T00:00:00", "2020-01-01T08:00:00+08:00", "badZ"])
def test_invalid_timestamp(tmp_path: Path, candles: pd.DataFrame, timestamp: str) -> None:
    candles["timestamp"] = timestamp
    path = tmp_path / "timestamp.csv"
    candles.to_csv(path, index=False)
    with pytest.raises(ValueError, match="Invalid stored OHLCV data"):
        load_ohlcv(path)


@pytest.mark.parametrize("content", [
    "", 'timestamp,open,high,low,close,volume\n"unterminated',
    "timestamp,open,high,low,close,volume\n2020-01-01T00:00:00Z,100,102,99,101,10,extra\n",
])
def test_malformed_csv(tmp_path: Path, content: str) -> None:
    path = tmp_path / "malformed.csv"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid CSV file"):
        load_ohlcv(path)


def test_unreadable_path(tmp_path: Path) -> None:
    with pytest.raises(OSError, match="Could not read OHLCV CSV file"):
        load_ohlcv(tmp_path)


def test_write_failure(tmp_path: Path, candles: pd.DataFrame) -> None:
    blocked = tmp_path / "file_not_directory"
    blocked.write_text("existing", encoding="utf-8")
    with pytest.raises(OSError, match="Could not save OHLCV CSV file"):
        save_ohlcv(candles, blocked / "candles.csv")


def test_empty_dataset(tmp_path: Path, candles: pd.DataFrame) -> None:
    path = tmp_path / "empty.csv"
    save_ohlcv(candles.iloc[:0], path)
    result = load_ohlcv(path)
    assert result.empty
    assert str(result["timestamp"].dt.tz) == "UTC"
    assert_frame_equal(validate_ohlcv(result), result)

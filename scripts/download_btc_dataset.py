"""Create the BTCUSDT research CSVs using the existing data layer.

Run from the repository root in the environment with quant_research installed:
    python scripts/download_btc_dataset.py

This downloads the entire requested range without research-period splitting.
Gaps are reported and preserved, never filled or repaired.
"""

from pathlib import Path

import pandas as pd

from quant_research.data.downloader import download_ohlcv
from quant_research.data.models import validate_ohlcv
from quant_research.data.storage import load_ohlcv, save_ohlcv


SYMBOL = "BTCUSDT"
START_TIME = pd.Timestamp("2020-01-01 00:00:00", tz="UTC")
END_TIME = pd.Timestamp("2026-07-01 00:00:00", tz="UTC")
INTERVALS = {"15m": pd.Timedelta(minutes=15), "1h": pd.Timedelta(hours=1)}
OUTPUT_DIRECTORY = (
    Path(__file__).resolve().parents[1] / "data" / "market" / "binance" / "usdm" / SYMBOL
)


def timestamp_gaps(timestamps: pd.Series, expected: pd.Timedelta) -> pd.DataFrame:
    """Find consecutive open-time differences unequal to the expected interval."""
    differences = timestamps.diff()
    mask = differences.notna() & differences.ne(expected)
    return pd.DataFrame({
        "before": timestamps.shift(),
        "after": timestamps,
        "difference": differences,
    }).loc[mask]


def main() -> None:
    """Download, report, save, and verify each interval sequentially."""
    for interval, expected_difference in INTERVALS.items():
        print(f"Downloading {SYMBOL} {interval} from Binance USD-M Futures...", flush=True)
        data = download_ohlcv(SYMBOL, interval, START_TIME, END_TIME)
        timestamps = data["timestamp"]
        first = timestamps.iloc[0] if not data.empty else None
        last = timestamps.iloc[-1] if not data.empty else None
        differences = timestamps.diff().dropna()
        gaps = timestamp_gaps(timestamps, expected_difference)
        expected_last = END_TIME - expected_difference
        expected_rows = int((END_TIME - START_TIME) / expected_difference)

        print(f"Symbol: {SYMBOL}")
        print(f"Interval: {interval}")
        print(f"Requested start (inclusive): {START_TIME}")
        print(f"Requested end (exclusive): {END_TIME}")
        print(f"Rows: {len(data)} (theoretical count: {expected_rows})")
        print(f"First timestamp: {first}")
        print(f"Last timestamp: {last} (expected: {expected_last})")
        print(f"Monotonically increasing: {timestamps.is_monotonic_increasing}")
        print(f"Unique timestamps: {timestamps.is_unique}")
        print(f"Duplicate timestamp count: {int(timestamps.duplicated().sum())}")
        print(f"Minimum consecutive difference: {differences.min()}")
        print(f"Maximum consecutive difference: {differences.max()}")
        print(f"Consecutive gaps differing from {expected_difference}: {len(gaps)}")
        if not gaps.empty:
            print("Gap sample (up to 5):")
            print(gaps.head(5).to_string(index=False))
        try:
            data = validate_ohlcv(data)
        except ValueError as exc:
            print(f"Canonical OHLCV validation: FAILED ({exc}); dataset not saved.")
            raise
        print("Canonical OHLCV validation: PASSED")

        complete = (
            first == START_TIME and last == expected_last
            and len(data) == expected_rows and gaps.empty
        )
        print(f"Requested timestamp coverage complete: {complete}")
        if not complete:
            print("Saving available validated rows; timestamp coverage is incomplete.")

        path = OUTPUT_DIRECTORY / f"{SYMBOL}_{interval}.csv"
        save_ohlcv(data, path)
        print(f"Saved file: {path}", flush=True)
        try:
            reloaded = validate_ohlcv(load_ohlcv(path))
            restored_times = reloaded["timestamp"]
            restored_first = restored_times.iloc[0] if not reloaded.empty else None
            restored_last = restored_times.iloc[-1] if not reloaded.empty else None
            checks = {
                "Row count matches": len(reloaded) == len(data),
                "First timestamp matches": restored_first == first,
                "Last timestamp matches": restored_last == last,
                "Timestamps monotonically increasing": restored_times.is_monotonic_increasing,
                "Timestamps unique": restored_times.is_unique,
                "Duplicate count remains zero": int(restored_times.duplicated().sum()) == 0,
                "Gap count unchanged": len(timestamp_gaps(restored_times, expected_difference)) == len(gaps),
            }
            print("Reload canonical OHLCV validation: PASSED")
            for label, passed in checks.items():
                print(f"Reload {label}: {passed}")
            if not all(checks.values()):
                raise ValueError("Reload verification checks did not all pass.")
            # CSV restores values, not original dtype widths or datetime resolution.
            pd.testing.assert_frame_equal(reloaded, data, check_dtype=False, check_exact=True)
        except (OSError, ValueError, AssertionError) as exc:
            print(f"Final saved file: {path}")
            print(f"Final reload verification: FAILED ({exc})", flush=True)
            raise
        print("Reload full market-data value comparison: PASSED")
        print(f"Final saved file: {path}")
        print("Final reload verification: PASSED", flush=True)
        print(f"Historical timestamp coverage: {'COMPLETE' if complete else 'INCOMPLETE'}")


if __name__ == "__main__":
    main()

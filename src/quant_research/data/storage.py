"""Local CSV storage for canonical OHLCV DataFrames."""

from pathlib import Path
import warnings

import pandas as pd

from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv


def save_ohlcv(df: pd.DataFrame, path: Path | str) -> None:
    """Validate and write one local UTF-8 CSV file, creating parent directories.

    The input is not mutated. Only canonical columns are stored; the DataFrame
    index is not part of the schema and is omitted. An existing file is replaced.
    Invalid data raises ValueError before any directories or files are written.
    Filesystem failures raise OSError with the destination path.
    """
    data = validate_ohlcv(df)
    # Retain fractional seconds and an explicit UTC offset.
    data["timestamp"] = data["timestamp"].map(lambda value: value.isoformat())
    destination = Path(path)
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        data.to_csv(destination, index=False, encoding="utf-8")
    except OSError as exc:
        raise OSError(f"Could not save OHLCV CSV file '{destination}': {exc}") from exc


def load_ohlcv(path: Path | str) -> pd.DataFrame:
    """Read and validate one local CSV file in canonical column order.

    Missing files raise FileNotFoundError, unreadable files raise OSError,
    and malformed CSV or invalid stored OHLCV data raises ValueError.
    Timestamps must be ISO 8601 with Z or +00:00, not naive local times.
    Numeric values are restored, but CSV does not retain original dtype widths
    or pandas extension dtype metadata. Header-only canonical files are valid.
    """
    source = Path(path)
    try:
        with source.open("r", encoding="utf-8", newline="") as stream:
            with warnings.catch_warnings():
                # Reject excess fields rather than silently discarding them.
                warnings.simplefilter("error", pd.errors.ParserWarning)
                data = pd.read_csv(
                    stream, engine="c", index_col=False,
                    dtype={"timestamp": str}, float_precision="round_trip",
                )
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"OHLCV CSV file not found: '{source}'.") from exc
    except OSError as exc:
        raise OSError(f"Could not read OHLCV CSV file '{source}': {exc}") from exc
    except (ValueError, pd.errors.ParserWarning) as exc:
        raise ValueError(f"Invalid CSV file '{source}': {exc}") from exc

    try:
        if "timestamp" in data.columns:
            text = data["timestamp"]
            if not text.str.endswith(("Z", "+00:00"), na=False).all():
                raise ValueError("timestamp must explicitly specify UTC as Z or +00:00.")
            data["timestamp"] = pd.to_datetime(
                text, format="ISO8601", utc=True, errors="raise"
            )
        for column in OHLCV_COLUMNS[1:]:
            if column in data.columns:
                data[column] = pd.to_numeric(data[column], errors="raise")
        return validate_ohlcv(data)
    except ValueError as exc:
        raise ValueError(f"Invalid stored OHLCV data in '{source}': {exc}") from exc

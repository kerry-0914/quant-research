"""Local CSV storage for canonical OHLCV DataFrames."""

from pathlib import Path

import pandas as pd

from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv
from quant_research.research.periods import DEVELOPMENT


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


def load_ohlcv(path: Path | str | None = None, *,
               start: pd.Timestamp = DEVELOPMENT.start,
               end: pd.Timestamp = DEVELOPMENT.end) -> pd.DataFrame:
    """Load Development only, timestamp-first; OOS prices are never buffered.

    Optional start/end must be aware UTC timestamps wholly inside Development.
    Validation and Final OOS have no implicit unlock through this interface.
    """
    from .development import DATASET_PATH, load_development
    try:
        return load_development(DATASET_PATH if path is None else path, start=start, end=end)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"OHLCV CSV file not found: '{path}'.") from exc
    except PermissionError:
        raise
    except OSError as exc:
        raise OSError(f"Could not read OHLCV CSV file '{path}': {exc}") from exc
    except (ValueError, UnicodeError) as exc:
        raise ValueError(f"Invalid CSV file / Invalid stored OHLCV data in '{path}': {exc}") from exc

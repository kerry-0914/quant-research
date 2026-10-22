"""Open Development access; OOS has no implicit unlock or authorization flag."""
from io import BytesIO
from pathlib import Path
from typing import BinaryIO

import pandas as pd

from .models import OHLCV_COLUMNS, validate_ohlcv
from quant_research.research.periods import DEVELOPMENT

DATASET_PATH = Path(__file__).resolve().parents[3] / "data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv"


def development_interval(start: pd.Timestamp, end: pd.Timestamp) -> None:
    """Reject OOS/cross-boundary requests before opening a market file."""
    if any(not isinstance(t, pd.Timestamp) or pd.isna(t) or str(t.tz) != "UTC" for t in (start, end)):
        raise ValueError("Explicit UTC pandas timestamps required")
    if not DEVELOPMENT.start <= start < end <= DEVELOPMENT.end:
        raise PermissionError("Only Development is open; Validation and Final OOS require separate owner authorization")


def read_development(stream: BinaryIO, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    """Timestamp-first read on an UNBUFFERED binary stream, never OOS prices.

    No full-file pandas load or text buffering. On a complete 15m prefix, stop
    after the last requested bar without requesting the next timestamp. On a
    truncated prefix, at most the next timestamp/comma is inspected. An OOS
    timestamp fails before its price suffix is requested. No source repair.
    """
    development_interval(start, end)
    # Match the header before requesting any body bytes, including malformed
    # files that accidentally start with an observation instead of a header.
    expected_header = b"timestamp,open,high,low,close,volume"
    for expected in expected_header:
        if stream.read(1) != bytes([expected]):
            raise ValueError("Canonical timestamp-first header required; invalid OHLCV columns: missing or extra")
    newline = stream.read(1)
    if newline == b"\r":
        newline += stream.read(1)
    if newline not in (b"\n", b"\r\n"):
        raise ValueError("Malformed CSV header newline")
    header = expected_header + b"\n"
    rows = []
    previous = None
    while True:
        token = bytearray()
        while True:
            byte = stream.read(1)
            if byte in (b"", b","):
                break
            if byte in (b"\r", b"\n") or len(token) >= 40:
                raise ValueError("Malformed timestamp")
            token.extend(byte)
        if not byte:
            if token:
                raise ValueError("Truncated timestamp")
            break
        text = token.decode("ascii")
        if not text.endswith(("Z", "+00:00")):
            raise ValueError("Timestamp must explicitly specify UTC")
        timestamp = pd.Timestamp(text)
        if pd.isna(timestamp) or str(timestamp.tz) != "UTC":
            raise ValueError("Expected UTC timestamp")
        if previous is not None and timestamp <= previous:
            raise ValueError("CSV timestamps must strictly increase")
        if not DEVELOPMENT.start <= timestamp < DEVELOPMENT.end:
            raise PermissionError("OOS observations are locked; no price values were read")
        if timestamp >= end:
            break
        previous = timestamp
        suffix = stream.readline(1025)
        if not suffix or len(suffix) > 1024 or len(suffix.rstrip(b"\r\n").split(b",")) != 5:
            raise ValueError("Malformed or oversized OHLCV row")
        if timestamp >= start:
            rows.append(bytes(token) + b"," + suffix.rstrip(b"\r\n") + b"\n")
        if timestamp == end - pd.Timedelta(minutes=15):
            break
    # Only already-admitted Development bytes can reach pandas/numeric parsing.
    data = pd.read_csv(BytesIO(header.rstrip(b"\r\n") + b"\n" + b"".join(rows)),
                       dtype={"timestamp": str}, float_precision="round_trip")
    data["timestamp"] = pd.to_datetime(data.timestamp, format="ISO8601", utc=True)
    for column in OHLCV_COLUMNS[1:]:
        data[column] = pd.to_numeric(data[column], errors="raise")
    return validate_ohlcv(data)


def load_development(path: Path | str = DATASET_PATH, *,
                     start: pd.Timestamp = DEVELOPMENT.start,
                     end: pd.Timestamp = DEVELOPMENT.end) -> pd.DataFrame:
    """Load Ubuntu-local Development candles without per-experiment grants.

    Partial files are allowed here; structured runners additionally require
    their exact requested calendar through validate_bars.
    """
    development_interval(start, end)
    with Path(path).open("rb", buffering=0) as stream:
        return read_development(stream, start, end)

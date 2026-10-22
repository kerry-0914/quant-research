"""Fixed Development prefix parser. No network, historical opener or permission.

The injected stream must honor read(1) without internal read-ahead. Only the
fixture adapter opens files here; it uses the existing unbuffered no-follow
descriptor guard. Python callers and the filesystem are trusted, not sandboxed.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import io
import math
from pathlib import Path
import re
from typing import Protocol

import pandas as pd

from .access import (
    DatasetSpec, ValidatedBars, QUALITY_CHECKS, validate_bars,
    _canonical_bytes, _manifest, _open_regular,
)
from quant_research.experiments.artifacts import (
    RunWriter, canonical_json, safe_root, verify_run,
)

FUTURE_SOURCE_PATH = Path(
    "/mnt/c/codex-quant/quant-research/data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv"
)
START = datetime(2020, 1, 1, tzinfo=timezone.utc)
END = datetime(2025, 1, 1, tzinfo=timezone.utc)
STEP = timedelta(minutes=15)
ROW_COUNT = 175392
HEADER = b"timestamp,open,high,low,close,volume\n"
TIMESTAMP_LIMIT = 25
FIELD_LIMIT = 64
LINE_LIMIT = 256
LF_TOTAL_BYTE_LIMIT = len(HEADER) + ROW_COUNT * LINE_LIMIT + TIMESTAMP_LIMIT + 1
# CRLF adds exactly one byte to the header and each accepted Development row.
TOTAL_BYTE_LIMIT = LF_TOTAL_BYTE_LIMIT + ROW_COUNT + 1
OUTPUT_PATH = Path(".cache/research/task11h_b_synthetic")
TIMESTAMP = re.compile(rb"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:Z|\+00:00)")
NUMBER = re.compile(rb"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")

class ByteStream(Protocol):
    def read(self, size: int) -> bytes: ...

@dataclass(frozen=True)
class Extraction:
    bars: ValidatedBars
    prefix_sha256: str
    prefix_bytes: int
    total_read_bytes: int
    boundary: str
    newline: str

def validate_future_source_path(path: Path | str) -> Path:
    """Identity-only allowlist check: no stat/open, authorization or real adapter."""
    if str(path) != str(FUTURE_SOURCE_PATH):
        raise PermissionError("Only the exact future BTCUSDT 15m source path")
    return FUTURE_SOURCE_PATH

def parser_identity() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

class _Reader:
    def __init__(self, stream: ByteStream):
        if isinstance(stream, (io.TextIOBase, io.BufferedIOBase)) and not isinstance(stream, io.BytesIO):
            raise PermissionError("External streams must be raw and unbuffered")
        self.stream = stream
        self.total = 0
        self.line = 0
        self.newline = None
        self.total_limit = TOTAL_BYTE_LIMIT

    def one(self) -> bytes:
        # Check budgets before issuing a read; never ask for an oversize byte.
        if (self.total >= min(self.total_limit, TOTAL_BYTE_LIMIT) or
            self.line >= LINE_LIMIT + (self.newline == b"\r\n")):
            raise ValueError("Source total/line byte limit")
        value = self.stream.read(1)
        if not isinstance(value, bytes) or len(value) > 1:
            raise ValueError("Byte stream must return at most the requested byte")
        self.total += len(value)
        self.line += len(value)
        return value

    def endline(self, first: bytes | None = None) -> bytes:
        first = self.one() if first is None else first
        if first == b"\n":
            ending = b"\n"
        elif first == b"\r" and self.one() == b"\n":
            ending = b"\r\n"
        else:
            raise ValueError("Bare CR or invalid line ending")
        if self.newline is not None and ending != self.newline:
            raise ValueError("Mixed newline convention")
        self.newline = ending
        self.total_limit = LF_TOTAL_BYTE_LIMIT + (ROW_COUNT+1 if ending == b"\r\n" else 0)
        return ending

    def token(self, maximum: int, delimiter: bytes, *, eof_ok: bool = False) -> bytes | None:
        value = bytearray()
        for _ in range(maximum + 1):
            byte = self.one()
            if delimiter == b"\n" and byte in (b"\n", b"\r"):
                self.endline(byte)
                return bytes(value)
            if byte == delimiter:
                return bytes(value)
            if not byte:
                if eof_ok and not value:
                    return None
                raise ValueError("Truncated field or missing LF/comma")
            if byte in (b",", b"\n", b"\r"):
                raise ValueError("Unexpected CSV delimiter/line ending")
            if len(value) == maximum:
                raise ValueError("Source field byte limit")
            value.extend(byte)
        raise ValueError("Source field byte limit")

def _timestamp(token: bytes) -> datetime:
    if TIMESTAMP.fullmatch(token) is None:
        raise ValueError("Only second-precision ISO UTC Z/+00:00 timestamps")
    try:
        return datetime.fromisoformat(token.decode("ascii"))
    except ValueError as exc:
        raise ValueError("Invalid UTC timestamp") from exc

def _read_boundary(reader: _Reader) -> str:
    """Independently testable token-only stop, sharing the overall byte budget."""
    reader.line = 0
    token = reader.token(TIMESTAMP_LIMIT, b",", eof_ok=True)
    if token is None:
        return "eof"
    if _timestamp(token) != END:
        raise ValueError("Next row must start at the exact OOS boundary; no scanning")
    return END.isoformat()

def _spec(artifact_id: str) -> DatasetSpec:
    return DatasetSpec(pd.Timestamp(START), pd.Timestamp(END), "development_csv", artifact_id,
                       relative_path="canonical/ohlcv.csv",
                       manifest_relative_path="canonical/manifest.json")

def extract_development(stream: ByteStream) -> Extraction:
    """Read only the complete fixed prefix, plus an optional boundary timestamp.

    Header and accepted Development rows alone are hashed. The following token,
    if present, must be exactly END; its comma is consumed, its suffix is never
    requested. EOF immediately after the final Development LF is also allowed.
    No source path, permission, sorting, scanning or publication is implied.
    """
    reader = _Reader(stream)
    for expected in HEADER[:-1]:
        if reader.one() != bytes((expected,)):
            raise ValueError("Exact six-column LF/CRLF header required")
    try:
        newline = reader.endline()
    except ValueError as exc:
        raise ValueError("Exact six-column LF/CRLF header required") from exc
    raw_header = HEADER[:-1] + newline
    digest = hashlib.sha256(raw_header)
    prefix_bytes = len(raw_header)
    rows = []
    expected_time = START
    for _ in range(ROW_COUNT):
        reader.line = 0
        token = reader.token(TIMESTAMP_LIMIT, b",")
        if _timestamp(token) != expected_time:
            raise ValueError("Exact next Development timestamp required before prices")
        fields = []
        for column in range(5):
            field = reader.token(FIELD_LIMIT, b"\n" if column == 4 else b",")
            if NUMBER.fullmatch(field) is None:
                raise ValueError("Strict unquoted decimal OHLCV required")
            fields.append(field)
        values = tuple(float(field) for field in fields)
        op, high, low, close, volume = values
        if not all(math.isfinite(x) for x in values):
            raise ValueError("Finite OHLCV required")
        if min(op, high, low, close) <= 0 or volume < 0:
            raise ValueError("Positive OHLC and nonnegative volume required")
        if high < max(op, low, close) or low > min(op, high, close):
            raise ValueError("Invalid high/low relationships")
        raw = token + b"," + b",".join(fields) + newline
        digest.update(raw)
        prefix_bytes += len(raw)
        rows.append((expected_time, *values))
        expected_time += STEP
    assert expected_time == END
    boundary = _read_boundary(reader)
    frame = pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume"])
    bars = validate_bars(frame, _spec("local_csv_development_candidate_v1"))
    return Extraction(bars, digest.hexdigest(), prefix_bytes, reader.total,
                      boundary, "CRLF" if newline == b"\r\n" else "LF")

def _fixture_root(root: Path) -> Path:
    root = safe_root(root)
    if root.name != "task11h_b_fixtures" or any(p in ("mnt", "data", "Windows") for p in root.parts):
        raise PermissionError("Dedicated invented fixture directory required")
    return root

def _fixture_path(path: Path, fixture_root: Path) -> Path:
    root = _fixture_root(fixture_root)
    if Path(path) != root / "mixed.csv":
        raise PermissionError("Only the fixed invented fixture filename")
    return root

def extract_fixture_file(path: Path, *, fixture_root: Path) -> tuple[Extraction, dict]:
    """Open invented mixed.csv only; check descriptor/path identity before return."""
    root = _fixture_path(path, fixture_root)
    with _open_regular(root, "mixed.csv") as (stream, info):
        identity = dict(kind="invented_local_csv_fixture", path=str(path),
                        device=str(info.st_dev), inode=str(info.st_ino),
                        byte_count=info.st_size, mtime_ns=str(info.st_mtime_ns),
                        ctime_ns=str(info.st_ctime_ns), links=info.st_nlink)
        result = extract_development(stream)
    # _open_regular verifies descriptor AND current name identity on context exit.
    return result, identity

def publish_fixture(path: Path, *, fixture_root: Path, project_root: Path,
                    run_id: str | None = None) -> Path:
    """Synthetic-only immutable preparation. Never creates an access registration."""
    _fixture_path(path, fixture_root)  # deny real/nonfixture paths before writer/source IO
    project_root = safe_root(project_root)
    if any(p in ("mnt", "data", "Windows") for p in project_root.parts):
        raise PermissionError("Protected roots cannot host synthetic publications")
    root = project_root / OUTPUT_PATH / "datasets"
    artifact_id = "task11h_b_synthetic_local_csv_v1"
    writer = RunWriter.create(root, canonical_json(dict(
        mode="synthetic_local_csv", source_fixture=str(path),
        period_start=START.isoformat(), period_end=END.isoformat(),
        permission_registered=False, real_source_opened=False,
    )), run_id=run_id)
    stage = "extract"
    try:
        result, identity = extract_fixture_file(path, fixture_root=fixture_root)
        frame = result.bars.frame
        payload = _canonical_bytes(frame)
        content_hash = hashlib.sha256(payload).hexdigest()
        lineage = dict(
            schema_version=1, source_kind="invented_fixture_of_api_derived_local_csv",
            local_source_identity=identity,
            approved_development_interval=[START.isoformat(), END.isoformat()],
            approval_scope="Task 11H-B synthetic fixture only",
            parser_sha256=parser_identity(), consumed_development_prefix_sha256=result.prefix_sha256,
            consumed_development_prefix_bytes=result.prefix_bytes,
            total_stream_bytes_read=result.total_read_bytes, boundary=result.boundary,
            boundary_token_in_prefix_hash=False, source_newline=result.newline, canonical_csv_sha256=content_hash,
            candle_count=ROW_COUNT,
            original_binance_api_response_independently_authenticated=False,
            permission_registered=False,
        )
        raw_lineage = canonical_json(lineage)
        stage = "publish"
        writer.write("canonical/ohlcv.csv", payload)
        writer.write("local_source_lineage.json", raw_lineage)
        spec = _spec(artifact_id)
        reference = dict(kind="synthetic_local_csv", lineage_path="local_source_lineage.json",
                         lineage_sha256=hashlib.sha256(raw_lineage).hexdigest())
        manifest = dict(
            schema_version=1, artifact_id=artifact_id, instrument=spec.instrument,
            market=spec.market, base_minutes=15, period_start=START.isoformat(),
            period_end=END.isoformat(), first_open=START.isoformat(),
            last_open=(END-STEP).isoformat(), row_count=ROW_COUNT,
            canonical_columns=list(frame.columns), relative_path=spec.relative_path,
            byte_count=len(payload), content_sha256=content_hash,
            canonical_values_sha256=content_hash, serialization_version="canonical-ohlcv-v1",
            utc_convention="UTC bar-open", completion_semantics="available_at=open+interval",
            permitted_period="development", quality_checks={k: True for k in QUALITY_CHECKS},
            upstream_reference=canonical_json(reference).decode().strip(),
            provisioning_method="Invented local CSV; timestamp-first bounded prefix; no repair",
            provisioning_version="task11h-b-synthetic-v1",
            provisioned_at="2000-01-01T00:00:00+00:00",
            provisioning_approval="Task 11H-B synthetic-only; no historical grant",
        )
        raw_manifest = canonical_json(manifest)
        _manifest(raw_manifest, spec)
        writer.write(spec.manifest_relative_path, raw_manifest)
        stage = "finalize"
        writer.finalize(dict(mode="synthetic_local_csv", artifact_id=artifact_id,
                             row_count=ROW_COUNT, permission_registered=False))
        verify_run(writer.path, approved_root=root)
        return writer.path
    except BaseException as exc:
        if not (writer.path / "COMPLETED").exists():
            writer.fail(stage, type(exc).__name__, "Synthetic local publication rejected; unregistered")
        raise

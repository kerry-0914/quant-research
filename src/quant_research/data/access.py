"""Strict, explicit synthetic or approved Development artifact access.

This is a local application boundary, not a sandbox for untrusted Python.
No network, discovery, unrestricted CSV loader, or OOS unlock is used.
"""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
import hashlib
from io import StringIO
import json
import os
from pathlib import Path, PurePosixPath
import stat

import numpy as np
import pandas as pd

from .models import OHLCV_COLUMNS, validate_ohlcv
from quant_research.research.periods import DEVELOPMENT

MARKET = "binance_usdm_perpetual"
SERIALIZATION = "canonical-ohlcv-v1"
QUALITY_CHECKS = ("schema", "calendar", "finite", "positive_prices", "nonnegative_volume")


def _utc(value: pd.Timestamp, *, grid: bool = False) -> pd.Timestamp:
    if not isinstance(value, pd.Timestamp) or pd.isna(value) or str(value.tz) != "UTC":
        raise ValueError("Expected an aware UTC pandas Timestamp")
    if grid and value != value.floor("15min"):
        raise ValueError("Expected the UTC 15-minute grid")
    return value


def _relative(value: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise PermissionError("Only canonical relative artifact paths are allowed")
    parts = value.split("/")
    if any(x in ("", ".", "..") for x in parts) or PurePosixPath(value).is_absolute():
        raise PermissionError("Path traversal or absolute path forbidden")
    return value


def _digest(value: str) -> None:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError("Expected a lowercase SHA-256 digest")


def _minutes(value: int) -> None:
    if type(value) is not int or value < 15 or value % 15 or 1440 % value:
        raise ValueError("Interval must be a multiple of 15 dividing one UTC day")


@dataclass(frozen=True)
class DatasetSpec:
    """One exact request; constructing it does not authorize filesystem access."""
    start_inclusive: pd.Timestamp
    end_exclusive: pd.Timestamp
    input_kind: str
    artifact_id: str
    instrument: str = "BTCUSDT"
    market: str = MARKET
    base_minutes: int = 15
    schema_version: int = 1
    relative_path: str | None = None
    manifest_relative_path: str | None = None
    synthetic_fixture_id: str | None = None

    def __post_init__(self) -> None:
        _utc(self.start_inclusive, grid=True)
        _utc(self.end_exclusive, grid=True)
        if self.start_inclusive >= self.end_exclusive:
            raise ValueError("Expected a nonempty half-open period")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("Unsupported schema version")
        if self.instrument != "BTCUSDT" or self.market != MARKET:
            raise PermissionError("Unsupported instrument or market")
        if type(self.base_minutes) is not int or self.base_minutes != 15:
            raise PermissionError("Only a 15-minute base is authorized")
        if not isinstance(self.artifact_id, str) or not self.artifact_id.strip():
            raise ValueError("Nonempty artifact identity required")
        if self.input_kind == "synthetic_fixture":
            if self.relative_path is not None or self.manifest_relative_path is not None:
                raise PermissionError("Synthetic input cannot reference files")
            if not isinstance(self.synthetic_fixture_id, str) or not self.synthetic_fixture_id.strip():
                raise ValueError("Named synthetic fixture required")
        elif self.input_kind == "development_csv":
            if self.start_inclusive < DEVELOPMENT.start or self.end_exclusive > DEVELOPMENT.end:
                raise PermissionError("Request must be wholly inside Development")
            _relative(self.relative_path)
            if self.manifest_relative_path is not None:
                _relative(self.manifest_relative_path)
            if self.relative_path == self.manifest_relative_path or self.synthetic_fixture_id is not None:
                raise ValueError("Separate artifact/manifest paths and no synthetic fixture required")
        else:
            raise PermissionError("Unsupported input kind")


@dataclass(frozen=True, init=False)
class DataAccessPolicy:
    """Application-owned exact grant. Never construct it from experiment JSON.

    In-memory synthetic input is copied on construction and on retrieval.
    """
    mode: str
    approved_spec: DatasetSpec
    root: Path | None
    manifest_sha256: str | None
    read_allowed: bool
    _synthetic_frame: pd.DataFrame | None

    def __init__(self, mode: str, approved_spec: DatasetSpec, *, read_allowed: bool = False,
                 root: Path | None = None, manifest_sha256: str | None = None,
                 synthetic_frame: pd.DataFrame | None = None):
        if not isinstance(approved_spec, DatasetSpec):
            raise ValueError("DatasetSpec required")
        if type(read_allowed) is not bool:
            raise ValueError("read_allowed must be bool")
        expected = {"synthetic": "synthetic_fixture", "development": "development_csv"}
        if expected.get(mode) != approved_spec.input_kind:
            raise PermissionError("Policy mode and approved request disagree")
        if mode == "synthetic":
            if root is not None or manifest_sha256 is not None:
                raise PermissionError("Synthetic policy cannot grant file access")
            if not isinstance(synthetic_frame, pd.DataFrame):
                raise ValueError("Explicit synthetic frame required")
        else:
            if synthetic_frame is not None or root is None or not Path(root).is_absolute():
                raise ValueError("Development needs an absolute root and no synthetic data")
            _digest(manifest_sha256)
        for name, value in dict(mode=mode, approved_spec=approved_spec,
                                root=Path(root) if root is not None else None,
                                manifest_sha256=manifest_sha256, read_allowed=read_allowed,
                                _synthetic_frame=synthetic_frame.copy(deep=True) if synthetic_frame is not None else None).items():
            object.__setattr__(self, name, value)

    @property
    def synthetic_frame(self) -> pd.DataFrame | None:
        return None if self._synthetic_frame is None else self._synthetic_frame.copy(deep=True)


def _checked(frame: pd.DataFrame) -> pd.DataFrame:
    data = validate_ohlcv(frame)
    values = data.loc[:, list(OHLCV_COLUMNS[1:])].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("Finite OHLCV required")
    if not data[["open", "high", "low", "close"]].gt(0).all().all():
        raise ValueError("Strictly positive OHLC required")
    data = data.astype({column: "float64" for column in OHLCV_COLUMNS[1:]})
    return data.reset_index(drop=True)


def _canonical_bytes(frame: pd.DataFrame) -> bytes:
    """Versioned UTC/float64 .17g/LF representation, independent of dtype widths."""
    lines = [",".join(OHLCV_COLUMNS)]
    for row in frame.itertuples(index=False, name=None):
        lines.append(row[0].isoformat() + "," + ",".join(format(float(x), ".17g") for x in row[1:]))
    return ("\n".join(lines) + "\n").encode("utf-8")


@dataclass(frozen=True, init=False)
class ValidatedBars:
    """Validated values, not an authorization token; frame/quality access copies.

    spec describes the source request. Coarse frame coverage can be a shorter
    completed subset; availability is separate from the canonical six columns.
    """
    spec: DatasetSpec
    interval_minutes: int
    source_identity: str
    lineage: tuple[str, ...]
    _frame: pd.DataFrame
    _quality: dict

    def __init__(self, frame: pd.DataFrame, spec: DatasetSpec, *, interval_minutes: int = 15,
                 source_identity: str | None = None, lineage: tuple[str, ...] = (),
                 quality: dict | None = None):
        if not isinstance(spec, DatasetSpec):
            raise ValueError("DatasetSpec required")
        _minutes(interval_minutes)
        data = _checked(frame)
        times = pd.DatetimeIndex(data.timestamp)
        if len(times):
            if not times.equals(times.floor(f"{interval_minutes}min")):
                raise ValueError("Misaligned bar grid")
            if not times.equals(pd.date_range(times[0], periods=len(times), freq=f"{interval_minutes}min")):
                raise ValueError("Missing or out-of-order bars")
            if times[0] < spec.start_inclusive or times[-1] + pd.Timedelta(minutes=interval_minutes) > spec.end_exclusive:
                raise ValueError("Bars exceed source period")
        if not isinstance(lineage, tuple) or not all(isinstance(x, str) for x in lineage):
            raise ValueError("Lineage must be an immutable tuple of strings")
        identity = hashlib.sha256(_canonical_bytes(data)).hexdigest() if source_identity is None else source_identity
        if not isinstance(identity, str) or not identity:
            raise ValueError("Source identity required")
        for name, value in dict(spec=spec, interval_minutes=interval_minutes, source_identity=identity,
                                lineage=lineage, _frame=data.copy(deep=True),
                                _quality=deepcopy(quality or {})).items():
            object.__setattr__(self, name, value)

    @property
    def frame(self) -> pd.DataFrame:
        return self._frame.copy(deep=True)

    @property
    def available_at(self) -> pd.Series:
        return (self._frame.timestamp + pd.Timedelta(minutes=self.interval_minutes)).rename("available_at")

    @property
    def quality(self) -> dict:
        return deepcopy(self._quality)


def validate_bars(frame: pd.DataFrame, spec: DatasetSpec) -> ValidatedBars:
    """Validate a complete base calendar in memory; this grants no file access."""
    if not isinstance(spec, DatasetSpec):
        raise ValueError("DatasetSpec required")
    data = _checked(frame)
    expected = pd.date_range(spec.start_inclusive, spec.end_exclusive, freq="15min", inclusive="left")
    if not pd.DatetimeIndex(data.timestamp).equals(expected):
        raise ValueError("Exact expected calendar required")
    return ValidatedBars(data, spec, lineage=("in_memory_validation",),
                         quality={"checks": list(QUALITY_CHECKS), "access_verified": False})


@contextmanager
def _open_regular(root: Path, relative: str):
    """No-follow descriptor traversal on Linux; no fallback on unsupported OS."""
    _relative(relative)
    if not hasattr(os, "O_NOFOLLOW"):
        raise PermissionError("No-follow file access unavailable")
    if root != root.resolve(strict=True):
        raise PermissionError("Symlinked/noncanonical root forbidden")
    descriptors = []
    stream = None
    try:
        directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        descriptors.append(directory)
        parts = relative.split("/")
        for part in parts[:-1]:
            directory = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            descriptors.append(directory)
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        descriptors.append(fd)
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise PermissionError("Only regular, non-hardlinked artifacts allowed")
        stream = os.fdopen(fd, "rb", buffering=0)
        descriptors.pop()
        yield stream, before
        after = os.fstat(stream.fileno())
        current = os.stat(parts[-1], dir_fd=directory, follow_symlinks=False)
        fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
        if any(getattr(before, k) != getattr(x, k) for x in (after, current) for k in fields):
            raise ValueError("Artifact changed during reading")
    finally:
        if stream is not None:
            stream.close()
        for fd in reversed(descriptors):
            os.close(fd)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate manifest key")
        result[key] = value
    return result


def _manifest(raw: bytes, spec: DatasetSpec) -> dict:
    m = json.loads(raw, object_pairs_hook=_unique_object)
    expected = {
        "schema_version": 1, "artifact_id": spec.artifact_id,
        "instrument": spec.instrument, "market": spec.market, "base_minutes": 15,
        "period_start": spec.start_inclusive.isoformat(), "period_end": spec.end_exclusive.isoformat(),
        "first_open": spec.start_inclusive.isoformat(),
        "last_open": (spec.end_exclusive-pd.Timedelta(minutes=15)).isoformat(),
        "row_count": int((spec.end_exclusive-spec.start_inclusive)/pd.Timedelta(minutes=15)),
        "canonical_columns": list(OHLCV_COLUMNS), "relative_path": spec.relative_path,
        "serialization_version": SERIALIZATION, "utc_convention": "UTC bar-open",
        "completion_semantics": "available_at=open+interval", "permitted_period": "development",
        "quality_checks": {k: True for k in QUALITY_CHECKS},
    }
    extra = {"byte_count", "content_sha256", "canonical_values_sha256", "upstream_reference",
             "provisioning_method", "provisioning_version", "provisioned_at", "provisioning_approval"}
    if not isinstance(m, dict) or set(m) != set(expected) | extra:
        raise ValueError("Manifest fields differ from version 1")
    for k, v in expected.items():
        if type(m[k]) is not type(v) or m[k] != v:
            raise ValueError(f"Manifest identity mismatch: {k}")
    if any(type(v) is not bool for v in m["quality_checks"].values()):
        raise ValueError("Quality attestations must be booleans")
    if type(m["byte_count"]) is not int or m["byte_count"] <= 0:
        raise ValueError("Invalid artifact size")
    for k in ("content_sha256", "canonical_values_sha256"):
        _digest(m[k])
    for k in ("upstream_reference", "provisioning_method", "provisioning_version", "provisioned_at", "provisioning_approval"):
        if not isinstance(m[k], str) or not m[k].strip():
            raise ValueError(f"Missing provenance: {k}")
    _utc(pd.Timestamp(m["provisioned_at"]))
    return m


def _read_csv(stream, spec: DatasetSpec, size: int) -> tuple[pd.DataFrame, str]:
    header = stream.readline(128)
    if header != b"timestamp,open,high,low,close,volume\n":
        raise ValueError("Canonical timestamp-first LF header required")
    chunks = [header]
    consumed = len(header)
    for expected in pd.date_range(spec.start_inclusive, spec.end_exclusive, freq="15min", inclusive="left"):
        token = bytearray()
        for _ in range(65):
            char = stream.read(1)
            if char == b",":
                break
            if char in (b"", b"\n", b"\r"):
                raise ValueError("Incomplete or malformed timestamp")
            token.extend(char)
        else:
            raise ValueError("Timestamp too long")
        text = token.decode("ascii")
        if not text.endswith(("Z", "+00:00")):
            raise ValueError("Timestamp must explicitly identify UTC")
        actual = _utc(pd.Timestamp(text), grid=True)
        if actual != expected:
            raise ValueError("Unexpected calendar timestamp; price suffix not read")
        suffix = stream.readline(4097)
        if len(suffix) > 4096 or not suffix.endswith(b"\n") or suffix.count(b",") != 4 or b"\r" in suffix:
            raise ValueError("Malformed canonical price row")
        row = bytes(token) + b"," + suffix
        chunks.append(row)
        consumed += len(row)
    if consumed != size:
        raise ValueError("Artifact has trailing payload or incorrect size; trailing rows not read")
    raw = b"".join(chunks)
    data = pd.read_csv(StringIO(raw.decode("utf-8")), float_precision="round_trip")
    data["timestamp"] = pd.to_datetime(data.timestamp, format="ISO8601", utc=True)
    return data, hashlib.sha256(raw).hexdigest()


def load_dataset(spec: DatasetSpec, policy: DataAccessPolicy | None = None, *,
                 root: Path | None = None) -> ValidatedBars:
    """Development is open by default; explicit legacy policies retain integrity checks."""
    if isinstance(spec, DatasetSpec) and policy is None and spec.input_kind == "development_csv":
        from .development import read_development
        data_root = Path(root) if root is not None else Path(__file__).resolve().parents[3] / "data"
        if spec.manifest_relative_path is not None:
            # Optional manifests retain integrity checks; their provenance is
            # not an owner permission or a per-experiment access grant.
            with _open_regular(data_root, spec.manifest_relative_path) as (stream, info):
                if info.st_size > 65536:
                    raise ValueError("Manifest exceeds 64 KiB")
                raw = stream.read(65537)
                _manifest(raw, spec)
            policy = DataAccessPolicy("development", spec, root=data_root,
                manifest_sha256=hashlib.sha256(raw).hexdigest(), read_allowed=True)
        else:
            with _open_regular(data_root, spec.relative_path) as (stream, _):
                frame = read_development(stream, spec.start_inclusive, spec.end_exclusive)
            checked = validate_bars(frame, spec)
            return ValidatedBars(checked.frame, spec, source_identity=checked.source_identity,
                lineage=(f"local_csv:{data_root / spec.relative_path}", "policy:development_open"),
                quality={"checks": list(QUALITY_CHECKS), "access_verified": True,
                         "mode": "development", "access_policy": "development_open"})
    if not isinstance(spec, DatasetSpec) or not isinstance(policy, DataAccessPolicy):
        raise ValueError("DatasetSpec and independent DataAccessPolicy required")
    if not policy.read_allowed or spec != policy.approved_spec:
        raise PermissionError("Dataset request is not authorized by the application")
    if policy.mode == "synthetic":
        checked = validate_bars(policy.synthetic_frame, spec)
        return ValidatedBars(checked.frame, spec, source_identity=checked.source_identity,
                             lineage=(f"synthetic:{spec.synthetic_fixture_id}",),
                             quality={"checks": list(QUALITY_CHECKS), "access_verified": True, "mode": "synthetic"})
    with _open_regular(policy.root, spec.manifest_relative_path) as (stream, info):
        if info.st_size > 65536:
            raise ValueError("Manifest exceeds 64 KiB")
        raw = stream.read(65537)
        if hashlib.sha256(raw).hexdigest() != policy.manifest_sha256:
            raise ValueError("Approved manifest SHA-256 mismatch")
        manifest = _manifest(raw, spec)
    with _open_regular(policy.root, spec.relative_path) as (stream, info):
        if info.st_size != manifest["byte_count"]:
            raise ValueError("Artifact byte count mismatch")
        data, digest = _read_csv(stream, spec, info.st_size)
        if digest != manifest["content_sha256"]:
            raise ValueError("Artifact SHA-256 mismatch")
        checked = validate_bars(data, spec)
        if hashlib.sha256(_canonical_bytes(checked.frame)).hexdigest() != manifest["canonical_values_sha256"]:
            raise ValueError("Canonical values SHA-256 mismatch")
    return ValidatedBars(checked.frame, spec, source_identity=digest,
                         lineage=(f"artifact:{spec.artifact_id}", f"manifest:{policy.manifest_sha256}",
                                  f"upstream:{manifest['upstream_reference']}",
                                  f"approval:{manifest['provisioning_approval']}"),
                         quality={"checks": list(QUALITY_CHECKS), "access_verified": True,
                                  "mode": "development", "manifest": manifest})

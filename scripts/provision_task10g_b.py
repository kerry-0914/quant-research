"""One authorized January 2020 Binance USD-M artifact; no archive discovery.

Run only under the explicit Task 10G-B owner authorization. No arguments,
other months, repair, mixed-archive access, execution or dependency changes.
"""
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import urllib.request
import uuid
import zipfile

import numpy as np
import pandas as pd

from quant_research.data.access import DatasetSpec, validate_bars, _canonical_bytes, _manifest
from quant_research.experiments.artifacts import canonical_json, safe_root

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_NAME = "BTCUSDT-15m-2020-01.zip"
MEMBER_NAME = "BTCUSDT-15m-2020-01.csv"
URL = "https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/15m/" + ARCHIVE_NAME
UPSTREAM_SHA256 = "604e91a9db89202e87f10b610cf11d805a2a7915e28a07c53fc7d3921e384480"
ARCHIVE_BYTES = 139485
MEMBER_BYTES = 334510
AUTHORIZATION = "Task 10G-B owner request, attachment 4c1ff082-a568-4c6f-aa91-ef3e0dbf01a7; SHA-256 7c4e338ede6638bfc6f88b971c4c8e33ed3e6201386fbbf9eabdd1d769f8f059"
SPEC = DatasetSpec(pd.Timestamp("2020-01-01", tz="UTC"), pd.Timestamp("2020-02-01", tz="UTC"),
    "development_csv", "btc_usdm_15m_jan2020_development_v1",
    relative_path="development/BTCUSDT/15m/20200101_20200201/ohlcv.csv",
    manifest_relative_path="development/BTCUSDT/15m/20200101_20200201/manifest.json")


def fetch(url: str, limit: int, *, headers: dict | None = None) -> tuple[bytes, dict]:
    """Only these two reviewed monthly URLs; redirects and oversized bodies fail."""
    if url not in (URL, URL + ".CHECKSUM"):
        raise PermissionError("Only the reviewed January source is permitted")
    request = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(request, timeout=20) as response:
        if response.url != url:
            raise PermissionError("Source redirect forbidden")
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("Source exceeds the reviewed size bound")
        return raw, dict(status=response.status, headers=dict(response.headers), url=response.url)


def check_members(archive: zipfile.ZipFile) -> None:
    infos = archive.infolist()
    if len(infos) != 1 or infos[0].filename != MEMBER_NAME:
        raise ValueError("Archive must contain only the January BTCUSDT 15m CSV")
    info = infos[0]
    if info.file_size != MEMBER_BYTES or info.compress_size != 139289 or info.flag_bits != 0:
        raise ValueError("Unexpected archive member metadata")
    if info.compress_type != zipfile.ZIP_DEFLATED or info.is_dir():
        raise ValueError("Unexpected compression/member type")


def acquire() -> tuple[bytes, bytes, dict]:
    checksum, checksum_info = fetch(URL + ".CHECKSUM", 1024)
    tokens = checksum.decode("ascii").split()
    if tokens != [UPSTREAM_SHA256, ARCHIVE_NAME]:
        raise ValueError("Upstream checksum changed; source requires fresh review")
    tail, tail_info = fetch(URL, 4096, headers={"Range": "bytes=135389-139484"})
    if tail_info["status"] != 206 or tail_info["headers"].get("Content-Range") != "bytes 135389-139484/139485" or len(tail) != 4096:
        raise ValueError("Bounded ZIP metadata request was not honored")
    with zipfile.ZipFile(io.BytesIO(b"\0" * 135389 + tail)) as archive:
        check_members(archive)
    raw, source_info = fetch(URL, ARCHIVE_BYTES)
    if source_info["status"] != 200 or len(raw) != ARCHIVE_BYTES:
        raise ValueError("Unexpected monthly archive response")
    if hashlib.sha256(raw).hexdigest() != UPSTREAM_SHA256:
        raise ValueError("Upstream ZIP SHA-256 mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        check_members(archive)
    return raw, checksum, dict(source=source_info, checksum=checksum_info, directory=tail_info)


def parse_rows(stream) -> pd.DataFrame:
    """Timestamp first, exact grid before requesting any numeric suffix.

    This verified 2020 upstream has no header and millisecond open/close times.
    Reject every extra/missing/invalid row; never truncate or sort.
    """
    records = []
    for expected in pd.date_range(SPEC.start_inclusive, SPEC.end_exclusive, freq="15min", inclusive="left"):
        token = bytearray()
        for _ in range(15):
            char = stream.read(1)
            if char == b",":
                break
            if char not in b"0123456789" or not char:
                raise ValueError("Malformed upstream open timestamp")
            token.extend(char)
        else:
            raise ValueError("Overlong upstream open timestamp")
        # Do not request this row's OHLCV suffix until its calendar is approved.
        expected_ms = expected.value // 1_000_000
        if bytes(token) != str(expected_ms).encode("ascii"):
            raise ValueError("Unexpected timestamp; numeric suffix not requested")
        suffix = stream.readline(4097)
        if len(suffix) > 4096 or not suffix.endswith(b"\n") or b"\r" in suffix:
            raise ValueError("Invalid upstream row serialization")
        fields = suffix[:-1].split(b",")
        if len(fields) != 11:
            raise ValueError("Expected twelve upstream kline fields")
        if fields[5] != str(expected_ms + 900_000 - 1).encode("ascii"):
            raise ValueError("Unexpected upstream completed-candle close timestamp")
        # Validate all numeric fields; no silently ignored malformed columns.
        for field in fields:
            if re.fullmatch(rb"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", field) is None:
                raise ValueError("Invalid numeric upstream field")
        values = np.array([float(field) for field in fields], dtype=float)
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError("Nonfinite/negative upstream value")
        if b"." in fields[7] or fields[10] != b"0":
            raise ValueError("Invalid trade count or reserved field")
        records.append([expected, *values[:5]])
    if stream.read(1) != b"":
        raise ValueError("Unexpected trailing payload; no extra row parsed")
    frame = pd.DataFrame(records, columns=["timestamp", "open", "high", "low", "close", "volume"])
    return validate_bars(frame, SPEC).frame


def publish(directory: Path, name: str, payload: bytes) -> None:
    """Atomic no-replace local publication; read-only files are advisory."""
    directory = safe_root(directory)
    if "/" in name or name in ("", ".", ".."):
        raise PermissionError("Single publication name required")
    target = directory / name
    temporary = directory / ("." + uuid.uuid4().hex + ".tmp")
    try:
        with temporary.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, 0o444)
        os.link(temporary, target, follow_symlinks=False)
    finally:
        temporary.unlink(missing_ok=True)
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def main() -> None:
    root = safe_root(ROOT)
    directory = safe_root(root / "data" / Path(SPEC.relative_path).parent)
    source_directory = safe_root(root / ".cache/task10g_b_provisioning")
    if directory.exists() or source_directory.exists():
        raise FileExistsError("Task 10G-B provisioning destinations cannot be reused")
    raw, checksum, http = acquire()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        with archive.open(MEMBER_NAME) as stream:
            frame = parse_rows(stream)  # reads to EOF, also checks ZIP CRC
    payload = _canonical_bytes(frame)
    digest = hashlib.sha256(payload).hexdigest()
    now = datetime.now(timezone.utc).isoformat()
    upstream = dict(url=URL, checksum_url=URL + ".CHECKSUM", zip_sha256=UPSTREAM_SHA256,
                    zip_bytes=len(raw), member=MEMBER_NAME, member_bytes=MEMBER_BYTES,
                    schema="Binance USD-M klines /fapi/v1/klines, twelve fields, millisecond UTC open/close",
                    reference="https://github.com/binance/binance-public-data/blob/master/README.md")
    manifest = dict(schema_version=1, artifact_id=SPEC.artifact_id, instrument=SPEC.instrument,
        market=SPEC.market, base_minutes=15, period_start=SPEC.start_inclusive.isoformat(),
        period_end=SPEC.end_exclusive.isoformat(), first_open=SPEC.start_inclusive.isoformat(),
        last_open=(SPEC.end_exclusive-pd.Timedelta(minutes=15)).isoformat(), row_count=len(frame),
        canonical_columns=list(frame.columns), relative_path=SPEC.relative_path,
        byte_count=len(payload), content_sha256=digest, canonical_values_sha256=digest,
        serialization_version="canonical-ohlcv-v1", utc_convention="UTC bar-open",
        completion_semantics="available_at=open+interval", permitted_period="development",
        quality_checks={k: True for k in ("schema", "calendar", "finite", "positive_prices", "nonnegative_volume")},
        upstream_reference=json.dumps(upstream, sort_keys=True, separators=(",", ":")),
        provisioning_method="Verified month-specific ZIP, exact timestamp-first grid parser; no sorting/repair",
        provisioning_version="task10g-b-january-v1", provisioned_at=now, provisioning_approval=AUTHORIZATION)
    manifest_bytes = canonical_json(manifest)
    _manifest(manifest_bytes, SPEC)
    source_directory.mkdir(parents=True, exist_ok=False)
    publish(source_directory, ARCHIVE_NAME, raw)
    publish(source_directory, ARCHIVE_NAME + ".CHECKSUM", checksum)
    publish(source_directory, "source_metadata.json", canonical_json(dict(
        upstream=upstream, http=http, acquired_at=now, authorization=AUTHORIZATION,
        provisioner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())))
    directory.mkdir(parents=True, exist_ok=False)
    publish(directory, "ohlcv.csv", payload)
    publish(directory, "manifest.json", manifest_bytes)  # publish validated seal last
    print(json.dumps(dict(status="provisioned", rows=len(frame), byte_count=len(payload),
        content_sha256=digest, canonical_values_sha256=digest,
        manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(), upstream=upstream,
        approval=AUTHORIZATION, provisioned_at=now), sort_keys=True))


if __name__ == "__main__":
    main()

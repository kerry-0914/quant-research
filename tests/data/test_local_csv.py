"""Task 11H-B fixtures are invented. No real source or historical runner."""
from functools import lru_cache
import hashlib
import io
import json
import os
from pathlib import Path
import socket

import pandas as pd
import pytest

from quant_research.data import local_csv as lc
from quant_research.experiments.artifacts import verify_run

ROOT = Path(__file__).resolve().parents[2]
BOUNDARY = b"2025-01-01T00:00:00+00:00,"
SENTINEL = b"FORBIDDEN_OOS_OPEN,HIGH,LOW,CLOSE,VOLUME\n"

@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("No network in Task 11H-B")
    monkeypatch.setattr(socket, "create_connection", denied)
    monkeypatch.setattr(socket.socket, "connect", denied)

@lru_cache(maxsize=1)
def prefix():
    times = pd.date_range(lc.START, lc.END, freq="15min", inclusive="left")
    return lc.HEADER + b"".join(
        (t.isoformat() + ",100,101,99,100,1\n").encode() for t in times
    )

def row(timestamp="2020-01-01T00:00:00+00:00", values="100,101,99,100,1"):
    return (timestamp + "," + values + "\n").encode()

class SentinelStream:
    def __init__(self, raw, allowed):
        self.raw = raw
        self.allowed = allowed
        self.position = 0
        self.calls = 0
    def read(self, size):
        assert size == 1, "Read-ahead request forbidden"
        assert self.position < self.allowed, "OOS price suffix must not be consumed"
        self.calls += 1
        value = self.raw[self.position:self.position+1]
        self.position += len(value)
        return value

@pytest.fixture(scope="module")
def parsed():
    raw = prefix() + BOUNDARY + SENTINEL + b"2026-01-01T00:00:00Z,OTHER_FORBIDDEN_PRICES\n"
    stream = SentinelStream(raw, len(prefix()) + len(BOUNDARY))
    result = lc.extract_development(stream)
    return result, stream

@pytest.fixture(scope="module")
def publication(tmp_path_factory):
    project = tmp_path_factory.mktemp("local_csv")
    fixture_root = project / "task11h_b_fixtures"
    fixture_root.mkdir()
    source = fixture_root / "mixed.csv"
    source.write_bytes(prefix() + BOUNDARY + SENTINEL)
    published = lc.publish_fixture(source, fixture_root=fixture_root,
                                   project_root=project, run_id="complete")
    return project, fixture_root, source, published

def test_complete_fixed_calendar_and_suffix_never_read(parsed):
    result, stream = parsed
    frame = result.bars.frame
    assert len(frame) == lc.ROW_COUNT == 175392
    assert frame.timestamp.iloc[0] == pd.Timestamp(lc.START)
    assert frame.timestamp.iloc[-1] == pd.Timestamp(lc.END-lc.STEP)
    assert result.prefix_sha256 == hashlib.sha256(prefix()).hexdigest()
    assert result.prefix_bytes == len(prefix())
    assert result.total_read_bytes == stream.position == len(prefix()) + len(BOUNDARY)
    assert stream.raw[stream.position:].startswith(SENTINEL)
    assert result.boundary == lc.END.isoformat()
    assert result.newline == "LF"
    assert stream.calls == stream.position  # only read(1)
    assert not result.bars.quality["access_verified"]
    frame.loc[0, "close"] = 666
    assert result.bars.frame.close.iloc[0] == 100

def test_complete_development_only_eof():
    result = lc.extract_development(io.BytesIO(prefix()))
    assert result.boundary == "eof"
    assert result.total_read_bytes == result.prefix_bytes == len(prefix())

@pytest.mark.parametrize("timestamp", [
    "2020-01-01T00:15:00+00:00",  # missing first
    "2019-12-31T23:45:00+00:00",  # preperiod
    "2025-01-01T00:00:00+00:00",  # early OOS
    "2026-01-01T00:00:00Z",  # Final OOS token, never values
    "2020-01-01T00:00:00",  # naive
    "2020-01-01T00:00:00+01:00",
    "2020-02-30T00:00:00Z",
    "2020-01-01 00:00:00+00:00",
    "1577836800000",
    "2020-01-01T00:00:00.0Z",
])
def test_bad_first_timestamp_before_suffix(timestamp):
    token = timestamp.encode() + b","
    stream = SentinelStream(lc.HEADER + token + SENTINEL, len(lc.HEADER)+len(token))
    with pytest.raises(ValueError):
        lc.extract_development(stream)

@pytest.mark.parametrize("timestamps", [
    ["2020-01-01T00:00:00Z", "2020-01-01T00:30:00Z"],  # missing intermediate
    ["2020-01-01T00:00:00Z", "2020-01-01T00:00:00Z"],  # duplicate
    ["2020-01-01T00:00:00Z", "2019-12-31T23:45:00Z"],  # disorder
])
def test_gaps_duplicates_and_disorder_before_suffix(timestamps):
    before = lc.HEADER + row(timestamps[0])
    token = timestamps[1].encode() + b","
    stream = SentinelStream(before + token + SENTINEL, len(before)+len(token))
    with pytest.raises(ValueError, match="Exact next Development"):
        lc.extract_development(stream)
    assert stream.position == len(before)+len(token)

def test_missing_last_before_oos_suffix():
    raw = prefix()
    previous = raw.rfind(b"\n", 0, len(raw)-1)
    short = raw[:previous+1]
    stream = SentinelStream(short + BOUNDARY + SENTINEL, len(short)+len(BOUNDARY))
    with pytest.raises(ValueError, match="Exact next Development"):
        lc.extract_development(stream)
    assert stream.raw[stream.position:].startswith(SENTINEL)

@pytest.mark.parametrize("header", [
    b"timestamp,open,high,low,close,volume\rX",
    b"timestamp,open,high,low,close\n",
    b"timestamp,high,open,low,close,volume\n",
    b"Timestamp,open,high,low,close,volume\n",
    b"\xef\xbb\xbftimestamp,open,high,low,close,volume\n",
])
def test_exact_header(header):
    with pytest.raises(ValueError, match="header"):
        lc.extract_development(io.BytesIO(header + row()))

@pytest.mark.parametrize("values,reason", [
    ("0,101,99,100,1", "Positive"), ("-1,101,99,100,1", "Positive"),
    ("NaN,101,99,100,1", "decimal"), ("inf,101,99,100,1", "decimal"),
    ("1e999,1e999,99,100,1", "Finite"),
    ("1e-999,101,99,100,1", "Positive"),
    ("100,99,98,100,1", "high/low"),
    ("100,101,100.5,100,1", "high/low"),
    ("100,101,99,100,-1", "Positive"),
    ("100,101,99,100,1e999", "Finite"),
    ('"100",101,99,100,1', "decimal"),
    ("100,101,99,100,1,2", "delimiter"),
    ("100,101,99,100", "delimiter"),
])
def test_invalid_ohlcv(values, reason):
    with pytest.raises(ValueError, match=reason):
        lc.extract_development(io.BytesIO(lc.HEADER + row(values=values)))

@pytest.mark.parametrize("case", ["field", "line", "timestamp", "total", "crlf", "missing_lf"])
def test_byte_and_serialization_bounds(monkeypatch, case):
    raw = lc.HEADER + row()
    if case == "field":
        raw = lc.HEADER + row(values=("1"*65)+",101,99,100,1")
    elif case == "line":
        raw = lc.HEADER + row(values=",".join(["1"*60]*5))
    elif case == "timestamp":
        raw = lc.HEADER + row(timestamp="2"*26)
    elif case == "total":
        monkeypatch.setattr(lc, "TOTAL_BYTE_LIMIT", len(lc.HEADER)+5)
    elif case == "crlf":
        raw = raw[:-1] + b"\r\n"
    elif case == "missing_lf":
        raw = raw[:-1]
    stream = SentinelStream(raw, len(raw)+1)
    with pytest.raises(ValueError):
        lc.extract_development(stream)
    if case == "total":
        assert stream.position == lc.TOTAL_BYTE_LIMIT
    assert stream.position <= len(raw)

def test_standard_buffered_or_text_streams_denied():
    for stream in (io.BufferedReader(io.BytesIO(prefix()[:100])), io.StringIO("not bytes")):
        with pytest.raises(PermissionError):
            lc.extract_development(stream)

def test_injected_stream_cannot_return_extra_bytes():
    class BadStream:
        def read(self, size):
            return b"xx"
    with pytest.raises(ValueError, match="requested byte"):
        lc.extract_development(BadStream())

def test_real_allowlist_is_identity_only_and_no_opener(monkeypatch, tmp_path):
    def denied(*args, **kwargs):
        raise AssertionError("Must not stat/open actual source")
    monkeypatch.setattr(Path, "stat", denied)
    monkeypatch.setattr(Path, "open", denied)
    assert lc.validate_future_source_path(str(lc.FUTURE_SOURCE_PATH)) == lc.FUTURE_SOURCE_PATH
    for path in (str(lc.FUTURE_SOURCE_PATH)+"x", str(lc.FUTURE_SOURCE_PATH).replace("15m", "1h"),
                 "/tmp/mixed.csv", "/mnt/c/../mixed.csv"):
        with pytest.raises(PermissionError):
            lc.validate_future_source_path(path)

def test_wrong_fixture_path_denied_before_open_or_publication(tmp_path, monkeypatch):
    root = tmp_path / "task11h_b_fixtures"
    root.mkdir()
    def denied(*args, **kwargs):
        raise AssertionError("No source IO")
    monkeypatch.setattr(lc, "_open_regular", denied)
    for path in (lc.FUTURE_SOURCE_PATH, root/"other.csv", root/"../mixed.csv"):
        with pytest.raises(PermissionError):
            lc.extract_fixture_file(path, fixture_root=root)
        with pytest.raises(PermissionError):
            lc.publish_fixture(path, fixture_root=root, project_root=tmp_path)
    assert not (tmp_path/lc.OUTPUT_PATH).exists()

@pytest.mark.parametrize("case", ["append", "replace", "truncate"])
def test_descriptor_identity_and_mutation(tmp_path, monkeypatch, case):
    root = tmp_path / "task11h_b_fixtures"
    root.mkdir()
    path = root / "mixed.csv"
    path.write_bytes(b"invented")
    def mutate(stream):
        assert isinstance(stream, io.FileIO), "File adapter must use buffering=0"
        assert stream.read(1) == b"i"
        if case == "append":
            with path.open("ab") as out:
                out.write(b"changed")
        elif case == "truncate":
            path.write_bytes(b"x")
        else:
            other = root/"replacement"
            other.write_bytes(b"invented")
            os.replace(other, path)
        return None
    monkeypatch.setattr(lc, "extract_development", mutate)
    with pytest.raises(ValueError, match="changed"):
        lc.extract_fixture_file(path, fixture_root=root)

@pytest.mark.parametrize("case", ["symlink", "hardlink", "symlink_root"])
def test_unsafe_fixture_file_denied(tmp_path, case):
    root = tmp_path/"task11h_b_fixtures"
    root.mkdir()
    original = tmp_path/"original"
    original.write_bytes(b"invented")
    path = root/"mixed.csv"
    if case == "symlink":
        path.symlink_to(original)
    elif case == "hardlink":
        os.link(original, path)
    else:
        root.rmdir()
        real = tmp_path/"real"
        real.mkdir()
        root.symlink_to(real)
    with pytest.raises((OSError, PermissionError)):
        lc.extract_fixture_file(path, fixture_root=root)

def test_publication_lineage_canonical_validation_and_repeat(publication):
    project, root, source, path = publication
    first = verify_run(path, approved_root=path.parent)
    second_path = lc.publish_fixture(source, fixture_root=root, project_root=project, run_id="repeat")
    second = verify_run(second_path, approved_root=path.parent)
    assert first.artifacts == second.artifacts
    lineage = json.loads(first.artifacts["local_source_lineage.json"])
    manifest = json.loads(first.artifacts["canonical/manifest.json"])
    assert lineage["candle_count"] == manifest["row_count"] == 175392
    assert lineage["consumed_development_prefix_sha256"] == hashlib.sha256(prefix()).hexdigest()
    assert lineage["canonical_csv_sha256"] == hashlib.sha256(first.artifacts["canonical/ohlcv.csv"]).hexdigest()
    assert lineage["parser_sha256"] == lc.parser_identity()
    assert lineage["original_binance_api_response_independently_authenticated"] is False
    assert lineage["permission_registered"] is False
    assert not lineage["boundary_token_in_prefix_hash"]
    assert lineage["local_source_identity"]["kind"] == "invented_local_csv_fixture"
    assert "binance.vision" not in json.dumps(lineage)
    lc._manifest(first.artifacts["canonical/manifest.json"], lc._spec(manifest["artifact_id"]))
    with pytest.raises(FileExistsError):
        lc.publish_fixture(source, fixture_root=root, project_root=project, run_id="complete")

def test_failed_extraction_has_no_partial_success(tmp_path):
    root = tmp_path/"task11h_b_fixtures"
    root.mkdir()
    path = root/"mixed.csv"
    path.write_bytes(lc.HEADER + row("2025-01-01T00:00:00Z", "OOS_SENTINEL"))
    with pytest.raises(ValueError):
        lc.publish_fixture(path, fixture_root=root, project_root=tmp_path, run_id="failed")
    output = tmp_path/lc.OUTPUT_PATH/"datasets/failed"
    assert (output/"FAILED.json").exists()
    assert not (output/"COMPLETED").exists()
    assert not (output/"canonical/ohlcv.csv").exists()
    with pytest.raises(ValueError):
        verify_run(output, approved_root=output.parent)

def test_partial_publication_cannot_seal_or_overwrite(tmp_path, parsed, monkeypatch):
    root = tmp_path/"task11h_b_fixtures"
    root.mkdir()
    path = root/"mixed.csv"
    monkeypatch.setattr(lc, "extract_fixture_file", lambda *a, **k: (parsed[0], {"kind": "invented"}))
    original = lc.RunWriter.write
    def fail_manifest(self, name, payload, **kwargs):
        if name == "canonical/manifest.json":
            raise OSError("invented disk failure")
        return original(self, name, payload, **kwargs)
    monkeypatch.setattr(lc.RunWriter, "write", fail_manifest)
    with pytest.raises(OSError):
        lc.publish_fixture(path, fixture_root=root, project_root=tmp_path, run_id="partial")
    output = tmp_path/lc.OUTPUT_PATH/"datasets/partial"
    assert (output/"canonical/ohlcv.csv").exists()
    assert (output/"FAILED.json").exists() and not (output/"COMPLETED").exists()
    with pytest.raises(ValueError):
        verify_run(output, approved_root=output.parent)
    def denied(*a, **kw):
        raise AssertionError("Existing run must fail before source read")
    monkeypatch.setattr(lc, "extract_fixture_file", denied)
    with pytest.raises(FileExistsError):
        lc.publish_fixture(path, fixture_root=root, project_root=tmp_path, run_id="partial")

def test_frozen_fingerprints_and_gate_preserved():
    fingerprints = json.loads((ROOT/"docs/research/task7b2a_fingerprints.json").read_bytes())["files"]
    assert len(fingerprints) == 8
    assert all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == value
               for name, value in fingerprints.items())
    from quant_research.experiments import descriptive_gate
    assert descriptive_gate.ACTIVE_REGISTRATION is None


@pytest.mark.parametrize("token,valid", [
    (b"2025-01-01T00:00:00+00:00,", True),
    (b"2025-01-01T00:00:00Z,", True),
    (b"2024-12-31T23:45:00Z,", False),
    (b"2025-01-01T00:15:00Z,", False),
    (b"2026-01-01T00:00:00Z,", False),
    (b"bad,", False),
    (b"x"*26+b",", False),
])
def test_boundary_independently_never_reads_suffix_or_scans(token, valid):
    stream = SentinelStream(token+SENTINEL+row(), len(token))
    reader = lc._Reader(stream)
    if valid:
        assert lc._read_boundary(reader) == lc.END.isoformat()
        assert stream.position == len(token)
    else:
        with pytest.raises(ValueError):
            lc._read_boundary(reader)
    assert stream.position <= len(token)


def test_zero_volume_and_scientific_decimal_are_accepted_before_next_timestamp():
    beginning = lc.HEADER + row(values="1e2,1.01e2,9.9e1,100.0,0")
    token = b"2025-01-01T00:00:00Z,"
    stream = SentinelStream(beginning+token+SENTINEL, len(beginning)+len(token))
    with pytest.raises(ValueError, match="Exact next Development"):
        lc.extract_development(stream)
    assert stream.position == len(beginning)+len(token)


def test_complete_crlf_calendar_preserves_original_prefix_and_boundary(parsed):
    crlf = lc.HEADER[:-1]+b"\r\n"+b"".join(
        (t.isoformat()+",100,101,99,100,1").encode()+b"\r\n"
        for t in pd.date_range(lc.START,lc.END,freq="15min",inclusive="left")
    )
    stream = SentinelStream(crlf+BOUNDARY+SENTINEL, len(crlf)+len(BOUNDARY))
    result = lc.extract_development(stream)
    assert result.newline == "CRLF"
    assert len(result.bars.frame) == 175392
    assert result.prefix_sha256 == hashlib.sha256(crlf).hexdigest()
    assert result.prefix_sha256 != parsed[0].prefix_sha256
    assert result.prefix_bytes == len(prefix())+lc.ROW_COUNT+1
    assert result.total_read_bytes == stream.position == len(crlf)+len(BOUNDARY)
    assert result.bars.source_identity == parsed[0].bars.source_identity
    assert stream.raw[stream.position:].startswith(SENTINEL)

@pytest.mark.parametrize("header_end,row_end", [
    (b"\n",b"\r\n"), (b"\r\n",b"\n"),
    (b"\n",b"\r"), (b"\r\n",b"\r"),
    (b"\r\n",b"\rX"), (b"\n",b"\r\r\n"),
    (b"\r\n",b"\r\r\n"),
])
def test_mixed_bare_or_malformed_row_ending_rejected(header_end,row_end):
    raw = lc.HEADER[:-1]+header_end+row()[:-1]+row_end
    with pytest.raises(ValueError):
        lc.extract_development(io.BytesIO(raw))

@pytest.mark.parametrize("header_end", [b"\r",b"\rX",b"\r\r\n",b"X\n"])
def test_header_requires_exact_lf_or_crlf(header_end):
    with pytest.raises(ValueError,match="header"):
        lc.extract_development(io.BytesIO(lc.HEADER[:-1]+header_end))

@pytest.mark.parametrize("ending,cap",[(b"\n",256),(b"\r\n",257)])
def test_selected_newline_line_and_total_limits_prevent_extra_reads(ending,cap):
    stream = SentinelStream(ending+b"x"*300,len(ending)+300)
    reader = lc._Reader(stream)
    assert reader.endline() == ending
    expected_total = 44900415+(lc.ROW_COUNT+1 if ending==b"\r\n" else 0)
    assert reader.total_limit == expected_total
    reader.line = 0
    for _ in range(cap):
        assert reader.one() == b"x"
    with pytest.raises(ValueError,match="limit"):
        reader.one()
    assert stream.position == len(ending)+cap
    reader.line = 0
    reader.total = expected_total
    position = stream.position
    with pytest.raises(ValueError,match="limit"):
        reader.one()
    assert stream.position == position
    assert lc.TOTAL_BYTE_LIMIT == 45075808

"""Invented source rows only; never acquire or open historical observations."""
import importlib.util
import io
from pathlib import Path

import pandas as pd
import pytest


@pytest.fixture
def provisioner():
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("task10gb_provisioner", root / "scripts/provision_task10g_b.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def invented(provisioner):
    rows = []
    for t in pd.date_range(provisioner.SPEC.start_inclusive, provisioner.SPEC.end_exclusive, freq="15min", inclusive="left"):
        ms = t.value // 1_000_000
        rows.append(f"{ms},100,101,99,100,0,{ms+899999},0,1,0,0,0\n".encode())
    return rows


def test_complete_exact_grid_and_schema(provisioner):
    frame = provisioner.parse_rows(io.BytesIO(b"".join(invented(provisioner))))
    assert len(frame) == 2976
    assert list(frame.columns) == ["timestamp", "open", "high", "low", "close", "volume"]
    assert frame.timestamp.iloc[0] == provisioner.SPEC.start_inclusive
    assert frame.timestamp.iloc[-1] == provisioner.SPEC.end_exclusive - pd.Timedelta(minutes=15)


@pytest.mark.parametrize("case", ["duplicate", "missing", "before", "after", "reordered"])
def test_wrong_timestamp_rejected_before_price_suffix(provisioner, case):
    rows = invented(provisioner)
    index = 1
    token = rows[0].split(b",")[0]
    if case == "missing": token = rows[2].split(b",")[0]
    if case == "before": index, token = 0, b"1577835900000"
    if case == "after": index, token = 0, b"1580515200000"
    if case == "reordered": index, token = 0, rows[1].split(b",")[0]
    rows[index] = token + b",DO_NOT_PARSE_THIS_SUFFIX\n"
    class Guard(io.BytesIO):
        def readline(self, size=-1):
            if self.tell() == sum(map(len, rows[:index])) + len(token) + 1:
                raise AssertionError("Forbidden numeric suffix requested")
            return super().readline(size)
    with pytest.raises(ValueError, match="Unexpected timestamp"):
        provisioner.parse_rows(Guard(b"".join(rows)))


@pytest.mark.parametrize("case", ["extra", "short", "nonfinite", "negative_volume", "zero_price", "ohlc", "close_time", "field_count", "header", "crlf"])
def test_invalid_source_never_repaired(provisioner, case):
    rows = invented(provisioner)
    if case == "extra": rows.append(b"1580515200000,FORBIDDEN\n")
    elif case == "short": rows.pop()
    elif case == "nonfinite": rows[0] = rows[0].replace(b",100,", b",NaN,", 1)
    elif case == "negative_volume": rows[0] = rows[0].replace(b",100,0,", b",100,-1,")
    elif case == "zero_price": rows[0] = rows[0].replace(b",100,", b",0,", 1)
    elif case == "ohlc": rows[0] = rows[0].replace(b",101,", b",90,", 1)
    elif case == "close_time": rows[0] = rows[0].replace(b"1577837699999", b"1577837700000")
    elif case == "field_count": rows[0] = rows[0].replace(b",0,1,", b",1,")
    elif case == "header": rows.insert(0, b"open_time,open,high,low,close,volume\n")
    elif case == "crlf": rows[0] = rows[0].replace(b"\n", b"\r\n")
    with pytest.raises(ValueError):
        provisioner.parse_rows(io.BytesIO(b"".join(rows)))


def test_upstream_checksum_change_denies_archive_fetch(provisioner, monkeypatch):
    calls = []
    def fetch(url, limit, **kwargs):
        calls.append(url)
        return b"0"*64 + b"  BTCUSDT-15m-2020-01.zip\n", {}
    monkeypatch.setattr(provisioner, "fetch", fetch)
    with pytest.raises(ValueError, match="checksum changed"):
        provisioner.acquire()
    assert calls == [provisioner.URL + ".CHECKSUM"]


def test_no_other_source_url(provisioner):
    with pytest.raises(PermissionError):
        provisioner.fetch(provisioner.URL.replace("2020-01", "2020-02"), 1)


def test_publishing_is_no_replace(provisioner, tmp_path):
    provisioner.publish(tmp_path, "manifest.json", b"first")
    with pytest.raises(FileExistsError):
        provisioner.publish(tmp_path, "manifest.json", b"second")
    assert (tmp_path / "manifest.json").read_bytes() == b"first"
    assert (tmp_path / "manifest.json").stat().st_nlink == 1
    assert sorted(p.name for p in tmp_path.iterdir()) == ["manifest.json"]

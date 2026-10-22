"""Invented fixtures only: approved artifact IO, policy denial and integrity."""
from dataclasses import FrozenInstanceError, replace
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from quant_research.data import access
from quant_research.data.access import (
    DataAccessPolicy, DatasetSpec, ValidatedBars, load_dataset, validate_bars,
)


def candles(n=8, start="2020-01-01"):
    times = pd.date_range(start, periods=n, freq="15min", tz="UTC")
    x = np.arange(n, dtype=float)+100
    return pd.DataFrame(dict(timestamp=times, open=x, high=x+2, low=x-1, close=x+1, volume=x/10))


def spec_for(frame, kind="synthetic_fixture", **changes):
    fields = dict(start_inclusive=frame.timestamp.iloc[0],
                  end_exclusive=frame.timestamp.iloc[-1]+pd.Timedelta(minutes=15),
                  input_kind=kind, artifact_id="invented-v1")
    if kind == "synthetic_fixture":
        fields["synthetic_fixture_id"] = "invented"
    else:
        fields.update(relative_path="ohlcv.csv", manifest_relative_path="manifest.json")
    fields.update(changes)
    return DatasetSpec(**fields)


def canonical(frame):
    # Independent serialization reference, not production helper.
    return ("timestamp,open,high,low,close,volume\n" + "".join(
        row[0].isoformat()+","+",".join("%.17g" % float(v) for v in row[1:])+"\n"
        for row in frame.itertuples(index=False, name=None))).encode()


def approve(tmp_path, data=None, *, raw=None, changes=None):
    data = candles() if data is None else data
    spec = spec_for(data, "development_csv")
    content = canonical(data) if raw is None else raw
    (tmp_path/"ohlcv.csv").write_bytes(content)
    manifest = dict(schema_version=1, artifact_id=spec.artifact_id, instrument="BTCUSDT",
        market="binance_usdm_perpetual", base_minutes=15,
        period_start=spec.start_inclusive.isoformat(), period_end=spec.end_exclusive.isoformat(),
        first_open=data.timestamp.iloc[0].isoformat(), last_open=data.timestamp.iloc[-1].isoformat(),
        row_count=len(data), canonical_columns=list(data.columns), relative_path="ohlcv.csv",
        byte_count=len(content), content_sha256=hashlib.sha256(content).hexdigest(),
        canonical_values_sha256=hashlib.sha256(canonical(data)).hexdigest(),
        serialization_version="canonical-ohlcv-v1", utc_convention="UTC bar-open",
        completion_semantics="available_at=open+interval", permitted_period="development",
        quality_checks={k: True for k in ("schema","calendar","finite","positive_prices","nonnegative_volume")},
        upstream_reference="invented fixture only", provisioning_method="pytest fixture",
        provisioning_version="1", provisioned_at="2026-10-14T00:00:00+00:00",
        provisioning_approval="test-local approval")
    manifest.update(changes or {})
    raw_manifest = json.dumps(manifest).encode()
    (tmp_path/"manifest.json").write_bytes(raw_manifest)
    policy = DataAccessPolicy("development", spec, root=tmp_path,
        manifest_sha256=hashlib.sha256(raw_manifest).hexdigest(), read_allowed=True)
    return spec, policy


def test_synthetic_copy_metadata_and_no_io(monkeypatch):
    frame = candles()
    original = frame.copy(deep=True)
    spec = spec_for(frame)
    policy = DataAccessPolicy("synthetic", spec, synthetic_frame=frame, read_allowed=True)
    frame.loc[0,"close"] = 999
    for target in ("socket.socket", "urllib.request.urlopen"):
        monkeypatch.setattr(target, Mock(side_effect=AssertionError("network forbidden")))
    monkeypatch.setattr(access, "_open_regular", Mock(side_effect=AssertionError("file IO forbidden")))
    monkeypatch.setattr(Path, "open", Mock(side_effect=AssertionError("path open forbidden")))
    first = load_dataset(spec, policy)
    second = load_dataset(spec, policy)
    assert_frame_equal(first.frame, original)
    assert_frame_equal(first.frame, second.frame)
    assert first.source_identity == second.source_identity == hashlib.sha256(canonical(original)).hexdigest()
    assert first.lineage == ("synthetic:invented",)
    assert first.quality["access_verified"] is True
    copy = first.frame
    copy.loc[0, "close"] = 333
    metadata = first.quality
    metadata["checks"].clear()
    assert_frame_equal(first.frame, original)
    assert first.quality["checks"]
    assert first.available_at.iloc[0] == original.timestamp.iloc[0]+pd.Timedelta(minutes=15)
    times = first.available_at
    times.iloc[0] = pd.Timestamp("1999-01-01", tz="UTC")
    assert first.available_at.iloc[0] != times.iloc[0]
    with pytest.raises(FrozenInstanceError):
        first.interval_minutes = 60


def test_valid_approved_development_artifact(tmp_path):
    data = candles()
    spec, policy = approve(tmp_path, data)
    bars = load_dataset(spec, policy)
    assert_frame_equal(bars.frame, data, check_dtype=False)
    assert bars.spec == spec and bars.interval_minutes == 15
    assert bars.source_identity == hashlib.sha256(canonical(data)).hexdigest()
    assert bars.quality["mode"] == "development"
    assert "manifest:" + policy.manifest_sha256 in bars.lineage
    q = bars.quality
    q["manifest"]["quality_checks"]["finite"] = False
    assert bars.quality["manifest"]["quality_checks"]["finite"] is True


@pytest.mark.parametrize("field,value", [
    ("instrument","ETHUSDT"),("market","spot"),("base_minutes",60),("base_minutes",True),
    ("input_kind","validation"),("schema_version",True),
    ("start_inclusive",pd.Timestamp("2019-12-31",tz="UTC")),
    ("end_exclusive",pd.Timestamp("2025-01-01 00:15",tz="UTC")),
    ("end_exclusive",pd.Timestamp("2026-01-01",tz="UTC")),
])
def test_invalid_scope_before_open(tmp_path, monkeypatch, field, value):
    frame = candles()
    spy = Mock(side_effect=AssertionError("must not open"))
    monkeypatch.setattr(access, "_open_regular", spy)
    with pytest.raises((ValueError, PermissionError)):
        spec_for(frame, "development_csv", **{field:value})
    spy.assert_not_called()


def test_request_and_policy_independent_denial_before_open(monkeypatch):
    frame = candles()
    spec = spec_for(frame)
    spy = Mock(side_effect=AssertionError("must not open"))
    monkeypatch.setattr(access, "_open_regular", spy)
    denied = DataAccessPolicy("synthetic", spec, synthetic_frame=frame)
    with pytest.raises(PermissionError):
        load_dataset(spec, denied)
    allowed = DataAccessPolicy("synthetic", spec, synthetic_frame=frame, read_allowed=True)
    for changed in [replace(spec, artifact_id="other"),replace(spec,synthetic_fixture_id="other"),
                    replace(spec,end_exclusive=spec.end_exclusive+pd.Timedelta(minutes=15))]:
        with pytest.raises(PermissionError):
            load_dataset(changed, allowed)
    spy.assert_not_called()


@pytest.mark.parametrize("path", ["../escape.csv", "/etc/passwd", "a/../x", "./x", "a//x", "C:/x", "a\\b", ""])
@pytest.mark.parametrize("field", ["relative_path","manifest_relative_path"])
def test_forbidden_path_syntax(path, field):
    with pytest.raises(PermissionError):
        spec_for(candles(), "development_csv", **{field:path})


@pytest.mark.parametrize("which", ["data","manifest","parent","root","hardlink","fifo"])
def test_symlinks_hardlinks_and_special_files_rejected(tmp_path, which):
    root = tmp_path/"root"
    root.mkdir()
    spec, policy = approve(root)
    if which in ("data","manifest"):
        name = "ohlcv.csv" if which == "data" else "manifest.json"
        outside = tmp_path/name
        (root/name).rename(outside)
        (root/name).symlink_to(outside)
    elif which == "parent":
        outside = tmp_path/"outside"
        root.rename(outside)
        root.symlink_to(outside, target_is_directory=True)
    elif which == "root":
        alias = tmp_path/"alias"
        alias.symlink_to(root, target_is_directory=True)
        policy = DataAccessPolicy("development", spec, root=alias,
                                  manifest_sha256=policy.manifest_sha256, read_allowed=True)
    elif which == "hardlink":
        os.link(root/"ohlcv.csv",tmp_path/"hardlink.csv")
    else:
        (root/"ohlcv.csv").unlink()
        os.mkfifo(root/"ohlcv.csv")
    with pytest.raises((PermissionError,OSError)):
        load_dataset(spec,policy)


@pytest.mark.parametrize("name", ["ohlcv.csv","manifest.json"])
def test_missing_input_no_fallback(tmp_path, monkeypatch, name):
    spec, policy = approve(tmp_path)
    (tmp_path/name).unlink()
    monkeypatch.setattr("urllib.request.urlopen",Mock(side_effect=AssertionError("network")))
    with pytest.raises(FileNotFoundError):
        load_dataset(spec,policy)


@pytest.mark.parametrize("damage", ["nan","inf","negative","zero","volume","high","schema","gap","duplicate","order","naive","zone","grid"])
def test_strict_invalid_in_memory(damage):
    frame = candles()
    spec = spec_for(frame)
    if damage in ("nan","inf","negative","zero"):
        frame.loc[1,"close"] = {"nan":np.nan,"inf":np.inf,"negative":-1.,"zero":0.}[damage]
    elif damage == "volume":frame.loc[1,"volume"]=-1
    elif damage == "high":frame.loc[1,"high"]=1
    elif damage == "schema":frame["extra"]=1
    elif damage == "gap":frame=frame.drop(index=2)
    elif damage == "duplicate":frame.loc[2,"timestamp"]=frame.timestamp.iloc[1]
    elif damage == "order":frame=frame.iloc[::-1]
    elif damage == "naive":frame["timestamp"]=frame.timestamp.dt.tz_localize(None)
    elif damage == "zone":frame["timestamp"]=frame.timestamp.dt.tz_convert("Asia/Taipei")
    else:frame["timestamp"]=frame.timestamp+pd.Timedelta(minutes=1)
    with pytest.raises(ValueError):validate_bars(frame,spec)


@pytest.mark.parametrize("changes", [
    {"artifact_id":"other"},{"row_count":True},{"base_minutes":True},
    {"permitted_period":"validation"},{"relative_path":"else.csv"},
    {"quality_checks":{"schema":True}},{"canonical_values_sha256":"0"*64},
    {"content_sha256":"0"*64},{"byte_count":1},{"serialization_version":"other"},
    {"provisioning_approval":""},{"extra":"unknown"},
])
def test_manifest_and_integrity_fail_closed(tmp_path, changes):
    spec,policy=approve(tmp_path,changes=changes)
    with pytest.raises(ValueError):load_dataset(spec,policy)


def test_wrong_manifest_digest_before_market_open(tmp_path, monkeypatch):
    spec,policy=approve(tmp_path)
    policy=DataAccessPolicy("development",spec,root=tmp_path,manifest_sha256="0"*64,read_allowed=True)
    real=access._open_regular
    calls=[]
    def open_spy(root, relative):
        calls.append(relative)
        return real(root,relative)
    monkeypatch.setattr(access,"_open_regular",open_spy)
    with pytest.raises(ValueError,match="manifest SHA"):load_dataset(spec,policy)
    assert calls == ["manifest.json"]


def test_artifact_changed_after_approval(tmp_path):
    spec,policy=approve(tmp_path)
    p=tmp_path/"ohlcv.csv"
    p.write_bytes(p.read_bytes().replace(b",100,",b",101,",1))
    with pytest.raises(ValueError):load_dataset(spec,policy)


def test_mutation_during_read_detected(tmp_path, monkeypatch):
    spec,policy=approve(tmp_path)
    real=access._read_csv
    def mutate(stream,spec,size):
        result=real(stream,spec,size)
        p=tmp_path/"ohlcv.csv"
        before = p.stat()
        p.write_bytes(p.read_bytes().replace(b",100,",b",101,",1))
        # Force an observable metadata change even on coarse timestamp filesystems.
        os.utime(p, ns=(before.st_atime_ns, before.st_mtime_ns + 1_000_000_000))
        return result
    monkeypatch.setattr(access,"_read_csv",mutate)
    with pytest.raises(ValueError,match="changed during"):load_dataset(spec,policy)


def test_oos_timestamp_price_suffix_not_requested():
    spec=spec_for(candles(),"development_csv")
    prefix=b"timestamp,open,high,low,close,volume\n2025-01-01T00:00:00+00:00,"
    class Sentinel(BytesIO):
        def readline(self,*args):
            if self.tell() >= len(prefix):raise AssertionError("OOS suffix read")
            return super().readline(*args)
    with pytest.raises(ValueError,match="price suffix not read"):
        access._read_csv(Sentinel(prefix+b"FORBIDDEN"),spec,999)


def test_trailing_oos_row_not_requested():
    data=candles()
    raw=canonical(data)
    spec=spec_for(data,"development_csv")
    class Sentinel(BytesIO):
        def read(self,*args):
            if self.tell()>=len(raw):raise AssertionError("trailing row read")
            return super().read(*args)
        def readline(self,*args):
            if self.tell()>=len(raw):raise AssertionError("trailing row read")
            return super().readline(*args)
    with pytest.raises(ValueError,match="trailing payload"):
        access._read_csv(Sentinel(raw+b"2025-FORBIDDEN"),spec,len(raw)+14)


@pytest.mark.parametrize("raw", [b"bad header\n", b"timestamp,open,high,low,close,volume\n",
    b"timestamp,open,high,low,close,volume\n2020-01-01T00:00:00+00:00,1,2,0,1\n"])
def test_incomplete_malformed_artifact(tmp_path, raw):
    spec,policy=approve(tmp_path,raw=raw)
    with pytest.raises(ValueError):load_dataset(spec,policy)


def test_memory_validation_does_not_claim_authorized_io():
    frame=candles()
    bars=validate_bars(frame,spec_for(frame))
    assert bars.quality["access_verified"] is False
    assert bars.lineage == ("in_memory_validation",)


def test_nested_symlink_component_never_followed(tmp_path):
    approved=tmp_path/"approved"
    outside=tmp_path/"outside"
    approved.mkdir()
    outside.mkdir()
    (outside/"invented.csv").write_text("not market data")
    (approved/"link").symlink_to(outside,target_is_directory=True)
    with pytest.raises(OSError):
        with access._open_regular(approved,"link/invented.csv"):
            pytest.fail("escaped through directory symlink")


@pytest.mark.parametrize("changes",[{"artifact_id":"wrong"},{"instrument":"ETHUSDT"},
    {"period_end":"2025-01-01T00:15:00+00:00"},{"quality_checks":dict.fromkeys(access.QUALITY_CHECKS,1)}])
def test_manifest_scope_rejected_before_csv_open(tmp_path,monkeypatch,changes):
    spec,policy=approve(tmp_path,changes=changes)
    real=access._open_regular
    calls=[]
    def spy(root,name):
        calls.append(name)
        return real(root,name)
    monkeypatch.setattr(access,"_open_regular",spy)
    with pytest.raises(ValueError):load_dataset(spec,policy)
    assert calls==["manifest.json"]


def test_duplicate_manifest_keys_rejected_even_with_approved_bytes(tmp_path):
    spec,policy=approve(tmp_path)
    path=tmp_path/"manifest.json"
    raw=path.read_bytes()
    raw=b'{"schema_version":1,'+raw[1:]
    path.write_bytes(raw)
    policy=DataAccessPolicy("development",spec,root=tmp_path,
        manifest_sha256=hashlib.sha256(raw).hexdigest(),read_allowed=True)
    with pytest.raises(ValueError,match="Duplicate"):load_dataset(spec,policy)


def test_infinities_satisfying_ohlc_order_still_rejected():
    data=candles()
    spec=spec_for(data)
    data.loc[0,["open","high","low","close"]]=np.inf
    with pytest.raises(ValueError,match="Finite"):validate_bars(data,spec)


@pytest.mark.parametrize("change",[{"start_inclusive":pd.NaT},
    {"start_inclusive":pd.Timestamp("2020-01-01")},
    {"start_inclusive":pd.Timestamp("2020-01-01 00:01",tz="UTC")},
    {"end_exclusive":pd.Timestamp("2020-01-01",tz="UTC")}])
def test_invalid_request_calendar(change):
    with pytest.raises(ValueError):spec_for(candles(),**change)


def test_file_mode_cannot_fall_back_to_synthetic(tmp_path):
    spec=spec_for(candles(),"development_csv")
    with pytest.raises(ValueError):
        DataAccessPolicy("development",spec,root=tmp_path,manifest_sha256="0"*64,
                         synthetic_frame=candles(),read_allowed=True)


def test_missing_root_is_explicit(tmp_path):
    spec=spec_for(candles(),"development_csv")
    policy=DataAccessPolicy("development",spec,root=tmp_path/"absent",
                            manifest_sha256="0"*64,read_allowed=True)
    with pytest.raises(FileNotFoundError):load_dataset(spec,policy)


def test_numeric_columns_use_float64_without_mutating_input():
    data=candles()
    for column in data.columns[1:]:
        data[column]=data[column].astype("float32")
    original=data.copy(deep=True)
    result=validate_bars(data,spec_for(data))
    assert all(str(result.frame[c].dtype)=="float64" for c in data.columns[1:])
    assert_frame_equal(data,original)

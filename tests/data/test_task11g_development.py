"""Task 11G: invented HTTP/ZIP/candles only; real source input is metadata."""
from dataclasses import replace
from functools import lru_cache
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import socket
import stat
import struct
import subprocess
import sys
import zipfile

import numpy as np
import pandas as pd
import pytest
from quant_research.data.development_sources import (
    QualifiedSources,SyntheticSources,MonthlySource,MONTHS,INVENTORY_SHA256,
    qualified_metadata,sha256,source_inventory)
from quant_research.data import development_archive as archive
from quant_research.data.development_archive import HttpResponse,ZIP_LIMIT,ROW_LIMIT
from quant_research.data.development_publication import publish_fixture_dataset
from quant_research.experiments import descriptive_gate as gate
from quant_research.experiments.artifacts import verify_run,canonical_json

ROOT=Path(__file__).resolve().parents[2]

@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def denied(*args,**kwargs):raise AssertionError("Task 11G must never contact a network")
    monkeypatch.setattr(socket,"create_connection",denied)
    monkeypatch.setattr(socket.socket,"connect",denied)
    monkeypatch.setattr(socket.socket,"connect_ex",denied)

def source_for(raw,month="2020-01"):
    q=qualified_metadata().entries[MONTHS.index(month)]
    return MonthlySource(month,sha256(raw),q.zip_sha256)

@lru_cache(maxsize=60)
def invented_rows(month="2020-01"):
    src=qualified_metadata().entries[MONTHS.index(month)]
    return [f"{t.value//1000000},100,101,99,100,1,{t.value//1000000+899999},100,1,0,0,0\n".encode()
            for t in archive.month_calendar(src)]

def zipped(body,month="2020-01",name=None,method=zipfile.ZIP_DEFLATED,mode=stat.S_IFREG|0o444,extra=b"",second=False):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as z:
        info=zipfile.ZipInfo(name or "BTCUSDT-15m-"+month+".csv",date_time=(2000,1,1,0,0,0))
        info.compress_type=method;info.create_system=3;info.external_attr=mode<<16;info.extra=extra
        z.writestr(info,body,compresslevel=6)
        if second:z.writestr("second.csv",b"0\n")
    return out.getvalue()

@lru_cache(maxsize=1)
def invented_payloads():
    return {m:zipped(b"".join(invented_rows(m)),m) for m in MONTHS}

class CountingBody(io.BytesIO):
    def __init__(self,raw,reads):super().__init__(raw);self.reads=reads
    def read(self,n=-1):
        assert n>=0,"Unbounded HTTP read prohibited"
        self.reads.append(n);return super().read(n)

class FakeHttp:
    def __init__(self,payloads,*,status=200,url_override=None,length_override=None,encoding=None,fail_month=None):
        self.payloads=payloads;self.status=status;self.url_override=url_override
        self.length_override=length_override;self.encoding=encoding;self.fail_month=fail_month
        self.calls=[];self.reads=[]
    def get(self,url,*,timeout,allow_redirects):
        assert timeout==5 and allow_redirects is False
        assert url not in self.calls,"Retry attempted"
        self.calls.append(url);month=url.rsplit("-",2)[-2]+"-"+url.rsplit("-",1)[-1][:-4]
        raw=self.payloads[month]
        if self.fail_month==month:raw=raw+b"source_changed"
        headers=[("Content-Length",str(len(raw) if self.length_override is None else self.length_override))]
        if self.encoding:headers.append(("Content-Encoding",self.encoding))
        return HttpResponse(self.status,self.url_override or url,tuple(headers),CountingBody(raw,self.reads))

@pytest.fixture(scope="module")
def catalog():
    return SyntheticSources.from_invented_zips(qualified_metadata(),invented_payloads(),
        fixture_id="task11g_synthetic_complete")

def request(artifact_id):
    return gate.DescriptiveConfig(dict(schema_version=1,study_mode=gate.PROTOCOL,
        protocol_sha256=gate.PROTOCOL_SHA256,
        dataset=dict(artifact_id=artifact_id,instrument="BTCUSDT",market="binance_usdm_perpetual",base_minutes=15,
            start=archive.START.isoformat(),end=archive.END.isoformat(),
            relative_path="canonical/ohlcv.csv",manifest_relative_path="canonical/manifest.json"),
        N_grid=[3,6,12,18,42],H_4H_grid=[1,2,3,6,12],H_base_grid=[16,32,48,96,192],
        signal_minutes=240,base_minutes=15,inference="prohibited",selection="prohibited",execution="prohibited",
        output_root=".cache/research/task11g_synthetic/descriptive"))

def registration(publication,project_root):
    c=request(publication.artifact_id)
    manifest_raw=(publication.path/"canonical/manifest.json").read_bytes()
    m=json.loads(manifest_raw)
    owner=sha256(b"invented-owner-task11g-fixtures-only")
    r=gate.ResearchRegistration(project_root,publication.path,publication.artifact_id,sha256(c.canonical_bytes),
        gate.PROTOCOL_SHA256,gate.implementation_identity(),sha256(manifest_raw),m["content_sha256"],
        m["canonical_values_sha256"],sha256((publication.path/"source_inventory.json").read_bytes()),
        INVENTORY_SHA256,"invented_task11g_owner_fixture",owner,fixture_only=True)
    p=gate.OwnerApproval(r.owner_reference,owner,gate.CAPABILITY,r.config_sha256,r.protocol_sha256,r.manifest_sha256)
    return c,r,p

@pytest.fixture(scope="module")
def publication(tmp_path_factory,catalog):
    project_root=tmp_path_factory.mktemp("task11g")
    result=publish_fixture_dataset(catalog,FakeHttp(invented_payloads()),project_root=project_root,run_id="complete")
    return project_root,result

def test_frozen_qualified_catalog_and_fixture_separation(catalog):
    q=qualified_metadata()
    assert len(q.entries)==60 and q.entries[0].qualified_zip_sha256==q.entries[0].zip_sha256
    assert all(a.url==b.url and a.qualified_zip_sha256==b.zip_sha256 and a.zip_sha256!=b.zip_sha256
               for a,b in zip(catalog.entries,q.entries,strict=True))
    raw=(ROOT/"docs/research/task11f_checksum_inventory.json").read_bytes()
    assert sha256(raw)==INVENTORY_SHA256
    v=json.loads(raw)
    for changed in (v["entries"][:-1],v["entries"]+[v["entries"][0]],list(reversed(v["entries"]))):
        vv=dict(v);vv["entries"]=changed
        with pytest.raises(PermissionError):QualifiedSources.from_task11f(canonical_json(vv))

@pytest.mark.parametrize("bad",["missing","extra","wrong_id"])
def test_missing_months_before_publication(tmp_path,bad):
    p=dict(invented_payloads())
    fixture="task11g_synthetic_complete"
    if bad=="missing":p.pop("2024-12")
    elif bad=="extra":p["2025-01"]=b"not_allowed"
    else:fixture="historical"
    with pytest.raises(ValueError):SyntheticSources.from_invented_zips(qualified_metadata(),p,fixture_id=fixture)
    assert not list(tmp_path.iterdir())

def test_duplicate_or_changed_month_before_io(tmp_path,catalog):
    broken=SyntheticSources.__new__(SyntheticSources)
    object.__setattr__(broken,"fixture_id",catalog.fixture_id)
    object.__setattr__(broken,"entries",catalog.entries[:-1]+(catalog.entries[0],))
    http=FakeHttp(invented_payloads())
    with pytest.raises(PermissionError):publish_fixture_dataset(broken,http,project_root=tmp_path)
    assert not http.calls and not list(tmp_path.iterdir())

@pytest.mark.parametrize("month",["2020-01","2020-02","2024-02","2024-12"])
def test_month_calendar_and_exact_close(month):
    raw=invented_payloads()[month];s=source_for(raw,month)
    f=archive.validate_month(raw,s)
    assert len(f)==len(archive.month_calendar(s))
    pd.testing.assert_index_equal(pd.DatetimeIndex(f.timestamp),archive.month_calendar(s),check_names=False)
    assert (f.open==100).all() and (f.close==100).all()
    if month=="2024-12":assert f.timestamp.iloc[-1]+pd.Timedelta(minutes=15)==archive.END

def test_sha_before_zip_parser(monkeypatch):
    raw=invented_payloads()["2020-01"];real=qualified_metadata().entries[0]
    def forbidden(*a,**k):raise AssertionError("ZIP parser called before hash rejection")
    monkeypatch.setattr(archive.zipfile,"ZipFile",forbidden)
    with pytest.raises(ValueError,match="SHA256"):archive.verified_member(raw,real)

@pytest.mark.parametrize("case",["redirect","wrong_url","oversized","truncated","encoding","changed"])
def test_http_failure_closed(case):
    raw=invented_payloads()["2020-01"];src=source_for(raw)
    kw={}
    if case=="redirect":kw["status"]=302
    if case=="wrong_url":kw["url_override"]="https://unapproved.invalid/x.zip"
    if case=="oversized":kw["length_override"]=ZIP_LIMIT+1
    if case=="truncated":kw["length_override"]=len(raw)+1
    if case=="encoding":kw["encoding"]="gzip"
    if case=="changed":kw["fail_month"]="2020-01"
    h=FakeHttp(invented_payloads(),**kw)
    with pytest.raises(ValueError):archive.acquire_bytes(src,h)
    assert len(h.calls)==1
    if case in ("redirect","wrong_url","oversized","encoding"):assert not h.reads
    else:assert h.reads==[ZIP_LIMIT+1]

def test_actual_oversized_response():
    raw=b"x"*(ZIP_LIMIT+5);src=source_for(raw)
    http=FakeHttp({"2020-01":raw},length_override=ZIP_LIMIT)
    with pytest.raises(ValueError):archive.acquire_bytes(src,http)
    assert http.reads==[ZIP_LIMIT+1]

@pytest.mark.parametrize("name",["../BTCUSDT-15m-2020-01.csv","/tmp/evil.csv","folder/file.csv","wrong.csv","BTCUSDT-15m-2020-01.csv\x00evil"])
def test_zip_traversal_and_names(name):
    raw=zipped(b"".join(invented_rows()),name=name.replace("\x00", "X"))
    if "\x00" in name:
        raw=raw.replace(name.replace("\x00", "X").encode(), name.encode())
    with pytest.raises((ValueError,zipfile.BadZipFile)):archive.verified_member(raw,source_for(raw))

@pytest.mark.parametrize("case",["stored","symlink","multiple","extra","comment","trailing","crc","local_size","descriptor","encrypted","bomb","ratio","hidden_expansion"])
def test_zip_metadata_crc_bombs(case):
    body=b"".join(invented_rows())
    kw={}
    if case=="stored":kw["method"]=zipfile.ZIP_STORED
    if case=="symlink":kw["mode"]=stat.S_IFLNK|0o777
    if case=="multiple":kw["second"]=True
    if case=="extra":kw["extra"]=b"\x01\x00\x00\x00"
    if case=="bomb":body=b"0"*(7*1024*1024)
    if case in ("ratio","hidden_expansion"):body=b"0"*500000
    raw=bytearray(zipped(body,**kw));central=raw.index(b"PK\x01\x02")
    if case=="comment":
        struct.pack_into("<H",raw,len(raw)-2,1);raw+=b"X"
    if case=="trailing":raw+=b"trailing_payload"
    if case=="crc":
        crc=struct.unpack_from("<I",raw,14)[0]^1
        struct.pack_into("<I",raw,14,crc);struct.pack_into("<I",raw,central+16,crc)
    if case=="local_size":struct.pack_into("<I",raw,22,1)
    if case in ("descriptor","encrypted"):
        flag=8 if case=="descriptor" else 1
        struct.pack_into("<H",raw,6,flag);struct.pack_into("<H",raw,central+8,flag)
    if case=="hidden_expansion":
        struct.pack_into("<I",raw,22,2048);struct.pack_into("<I",raw,central+24,2048)
    raw=bytes(raw)
    with pytest.raises((ValueError,zipfile.BadZipFile,zlib_error())):archive.verified_member(raw,source_for(raw))

def zlib_error():
    import zlib
    return zlib.error

@pytest.mark.parametrize("case",["gap","duplicate","unordered","oos","microseconds","close","zero_price","negative_price",
    "nonfinite","negative_volume","high","count","reserved","extra_field","header","crlf","long_row","trailing_oos"])
def test_parser_rejects_no_repairs(case):
    rows=list(invented_rows())
    fields=rows[0].rstrip(b"\n").split(b",")
    if case=="gap":rows.pop(1)
    elif case=="duplicate":rows.insert(1,rows[0])
    elif case=="unordered":rows[0],rows[1]=rows[1],rows[0]
    elif case=="trailing_oos":rows.append(b"1735689600000,FORBIDDEN_PRICE_SUFFIX\n")
    else:
        if case=="oos":fields[0]=b"1735689600000"
        if case=="microseconds":fields[0]+=b"000"
        if case=="close":fields[6]=str(int(fields[0])+900000).encode()
        if case=="zero_price":fields[1]=b"0"
        if case=="negative_price":fields[1]=b"-1"
        if case=="nonfinite":fields[1]=b"9"*500
        if case=="negative_volume":fields[5]=b"-1"
        if case=="high":fields[2]=b"1"
        if case=="count":fields[8]=b"1.0"
        if case=="reserved":fields[11]=b"1"
        if case=="extra_field":fields.append(b"0")
        if case=="header":fields[0]=b"open_time"
        if case=="long_row":fields[5]=b"1"*ROW_LIMIT
        rows[0]=b",".join(fields)+(b"\r\n" if case=="crlf" else b"\n")
    with pytest.raises(ValueError):archive.parse_month(io.BytesIO(b"".join(rows)),qualified_metadata().entries[0])

def test_oos_timestamp_before_suffix_read():
    class Sentinel(io.BytesIO):
        def readline(self,n=-1):raise AssertionError("Forbidden numeric suffix requested")
    with pytest.raises(ValueError,match="suffix not read"):
        archive.parse_month(Sentinel(b"1735689600000,DO_NOT_READ\n"),qualified_metadata().entries[0])

def test_zero_volume_and_unknown_sources():
    body=b"".join(invented_rows()).replace(b",100,1,",b",100,0,")
    f=archive.parse_month(io.BytesIO(body),qualified_metadata().entries[0])
    assert f.volume.eq(0).all()
    with pytest.raises(PermissionError):MonthlySource("2025-01","0"*64,"0"*64)
    class Wrong:
        url="https://unapproved.invalid/"
    h=FakeHttp(invented_payloads())
    with pytest.raises(PermissionError):archive.acquire_bytes(Wrong(),h)
    assert not h.calls

def test_full_publication_repeat_and_gate(tmp_path,catalog,publication):
    project_root,published=publication
    checked=verify_run(published.path,approved_root=published.path.parent)
    assert checked.manifest["identity"]["row_count"]==175392
    m=json.loads(checked.artifacts["canonical/manifest.json"])
    assert m["row_count"]==175392 and len(m["canonical_columns"])==6
    c,r,p=registration(published,project_root)
    bars=gate.admit_fixture(c,r,p,project_root=project_root)
    assert len(bars.frame)==175392 and bars.quality["mode"]=="synthetic_gate_fixture"
    assert bars.frame.timestamp.iloc[0]==archive.START
    assert bars.frame.timestamp.iloc[-1]+pd.Timedelta(minutes=15)==archive.END
    assert gate.ACTIVE_REGISTRATION is None
    repeated=publish_fixture_dataset(catalog,FakeHttp(invented_payloads()),project_root=tmp_path,run_id="repeat")
    second=verify_run(repeated.path,approved_root=repeated.path.parent)
    assert checked.artifacts==second.artifacts
    h=FakeHttp(invented_payloads())
    with pytest.raises(FileExistsError):publish_fixture_dataset(catalog,h,project_root=project_root,run_id="complete")
    assert not h.calls

@pytest.mark.parametrize("case",["missing","owner_hash","capability","owner_reference","january","config","protocol","root","dataset","manifest","source_inventory","implementation","fixture_kind"])
def test_owner_and_registration_denial_before_metadata(publication,monkeypatch,tmp_path,case):
    root,published=publication;c,r,p=registration(published,root)
    def denied(*a,**k):raise AssertionError("No dataset metadata or prices allowed")
    monkeypatch.setattr(gate,"_read_metadata",denied);monkeypatch.setattr(gate,"load_dataset",denied)
    if case=="missing":p=None
    elif case=="owner_hash":p=replace(p,sha256="0"*64)
    elif case=="capability":p=replace(p,capability="trade")
    elif case=="owner_reference":p=replace(p,reference="self-granted")
    elif case=="january":
        r=replace(r,owner_sha256=gate.JANUARY_AUTHORIZATION)
        p=replace(p,sha256=gate.JANUARY_AUTHORIZATION)
    elif case=="config":r=replace(r,config_sha256="0"*64)
    elif case=="protocol":r=replace(r,protocol_sha256="0"*64)
    elif case=="root":r=replace(r,project_root=tmp_path)
    elif case=="dataset":r=replace(r,artifact_id="wrong")
    elif case=="manifest":r=replace(r,manifest_sha256="0"*64)
    elif case=="source_inventory":r=replace(r,task11f_inventory_sha256="0"*64)
    elif case=="implementation":r=replace(r,implementation_sha256="0"*64)
    elif case=="fixture_kind":r=replace(r,fixture_only=False)
    with pytest.raises((PermissionError,ValueError)):gate.admit_fixture(c,r,p,project_root=root)

@pytest.mark.parametrize("case",["bootstrap","optimization","strategy","permission","period","frequency","symbol","path","january","inference","mode","end_oos"])
def test_config_rejects_scope_and_self_grants(case):
    v=request("task11g_synthetic_complete").to_dict()
    if case in ("bootstrap","optimization","strategy","permission"):v[case]=True
    if case=="period":v["dataset"]["start"]="2019-12-31T00:00:00+00:00"
    if case=="frequency":v["signal_minutes"]=15
    if case=="symbol":v["dataset"]["instrument"]="ETHUSDT"
    if case=="path":v["dataset"]["relative_path"]="../market.csv"
    if case=="january":v["dataset"]["artifact_id"]="btc_usdm_15m_jan2020_development_v1"
    if case=="inference":v["inference"]="enabled"
    if case=="mode":v["study_mode"]="validation"
    if case=="end_oos":v["dataset"]["end"]="2026-07-01T00:00:00+00:00"
    with pytest.raises(PermissionError):gate.DescriptiveConfig(v)

def test_real_provisioning_stays_denied_but_descriptions_need_no_grant(tmp_path,monkeypatch):
    h=FakeHttp(invented_payloads())
    with pytest.raises(PermissionError):publish_fixture_dataset(qualified_metadata(),h,project_root=tmp_path)
    with pytest.raises(PermissionError):publish_fixture_dataset(None,h,project_root=tmp_path)
    assert not h.calls and not list(tmp_path.iterdir())
    def denied(*a,**kw):raise AssertionError("No metadata or canonical file should open")
    monkeypatch.setattr(gate,"_read_metadata",denied);monkeypatch.setattr(gate,"load_dataset",denied)
    calls=[]
    monkeypatch.setattr(gate,"load_dataset",lambda spec,**kw: calls.append((spec,kw)))
    gate.admit_descriptive(request("not_registered"),project_root=tmp_path)
    assert len(calls)==1 and calls[0][1]["root"]==tmp_path/"data"

@pytest.mark.parametrize("case",["manifest_changed","source_changed","incomplete","failed","manifest_scope","inventory_identity"])
def test_metadata_tamper_denied_before_prices(publication,tmp_path,monkeypatch,case):
    root,pub=publication
    cloned=tmp_path/".cache/research/task11g_synthetic/datasets"/pub.path.name
    shutil.copytree(pub.path,cloned)
    copied=replace(pub,path=cloned)
    c,r,p=registration(copied,tmp_path)
    if case=="manifest_changed":
        path=cloned/"canonical/manifest.json";path.write_bytes(path.read_bytes()+b" ")
    elif case=="source_changed":
        path=cloned/"source_inventory.json";path.write_bytes(path.read_bytes()+b" ")
    elif case=="incomplete":(cloned/"COMPLETED").unlink()
    elif case=="failed":(cloned/"FAILED.json").write_text("{}")
    else:
        path=cloned/("canonical/manifest.json" if case=="manifest_scope" else "source_inventory.json")
        value=json.loads(path.read_bytes())
        if case=="manifest_scope":value["period_end"]="2026-01-01T00:00:00+00:00"
        else:value["entries"][0]["url"]="https://unapproved.invalid/data.zip"
        path.write_bytes(canonical_json(value))
    def forbidden(*a,**kw):raise AssertionError("Prices must not open after metadata failure")
    monkeypatch.setattr(gate,"load_dataset",forbidden)
    with pytest.raises((ValueError,PermissionError,FileNotFoundError)):
        gate.admit_fixture(c,r,p,project_root=tmp_path)

def test_partial_publication_unregistered(tmp_path,catalog,monkeypatch):
    h=FakeHttp(invented_payloads(),fail_month="2020-03")
    with pytest.raises(ValueError):publish_fixture_dataset(catalog,h,project_root=tmp_path,run_id="failed")
    path=tmp_path/".cache/research/task11g_synthetic/datasets/failed"
    assert (path/"FAILED.json").exists() and not (path/"COMPLETED").exists()
    assert len(h.calls)==3 and not (path/"canonical/manifest.json").exists()
    with pytest.raises(ValueError):verify_run(path,approved_root=path.parent)
    h2=FakeHttp(invented_payloads())
    with pytest.raises(FileExistsError):publish_fixture_dataset(catalog,h2,project_root=tmp_path,run_id="failed")
    assert not h2.calls

def test_frozen_preservation_and_import_boundary():
    m=json.loads((ROOT/"docs/research/task7b2a_fingerprints.json").read_text())
    assert len(m["files"])==8
    assert all(sha256((ROOT/n).read_bytes())==h for n,h in m["files"].items())
    code="""import importlib.abc,sys,socket
class Guard(importlib.abc.MetaPathFinder):
 def find_spec(self,n,path=None,target=None):
  if n.startswith(('quant_research.alphas','quant_research.strategies','quant_research.backtest')) or n in ('quant_research.research.inference','quant_research.research.momentum_inference'):
   raise AssertionError('Trading/Alpha/inference import forbidden: '+n)
sys.meta_path.insert(0,Guard())
import quant_research.experiments.descriptive_gate as g
assert g.ACTIVE_REGISTRATION is None
"""
    subprocess.run([sys.executable,"-B","-c",code],check=True,cwd=ROOT)

"""Production entry point tests: only invented files behind a private IO seam."""
from contextlib import contextmanager
from functools import lru_cache
import hashlib
import io
import json
import os
from pathlib import Path
import socket

import pandas as pd
import pytest

from quant_research.data import local_publication as pub
from quant_research.data import local_csv as parser

BOUNDARY = b"2025-01-01T00:00:00+00:00,"
SENTINEL = b"FORBIDDEN_OOS_PRICE_SUFFIX\n2026-01-01T00:00:00Z,FORBIDDEN_FINAL_OOS\n"

@lru_cache(maxsize=2)
def prefix(newline=b"\n"):
    # Construct invented bytes in the requested format; no real data is normalized.
    return parser.HEADER[:-1]+newline+b"".join(
        (t.isoformat()+",100,101,99,100,1").encode()+newline
        for t in pd.date_range(parser.START,parser.END,freq="15min",inclusive="left"))

def row(time="2020-01-01T00:00:00Z", values="100,101,99,100,1"):
    return (time+","+values+"\n").encode()

@pytest.fixture(autouse=True)
def network_denied(monkeypatch):
    def denied(*args,**kwargs):
        raise AssertionError("Network forbidden")
    monkeypatch.setattr(socket,"create_connection",denied)
    monkeypatch.setattr(socket.socket,"connect",denied)

@pytest.fixture
def invented(tmp_path,monkeypatch):
    root=tmp_path/"source"
    root.mkdir()
    path=root/"mixed.csv"
    state=dict(opens=0,requests=0,bytes=0,stop=None,callback=None)
    original=pub._open_regular
    class SentinelFile(io.FileIO):
        def read(self,size):
            assert size==1,"No buffered/read-ahead request"
            if state["stop"] is not None:
                assert self.tell()<state["stop"],"OOS suffix must not be requested"
            value=super().read(size)
            state["requests"]+=1
            state["bytes"]+=len(value)
            callback=state["callback"]
            if callback is not None:
                state["callback"]=None
                callback()
            return value
    @contextmanager
    def injected_open(directory,relative):
        if directory==parser.FUTURE_SOURCE_PATH.parent and relative==parser.FUTURE_SOURCE_PATH.name:
            state["opens"]+=1
            with original(root,"mixed.csv") as (stream,info):
                with SentinelFile(os.dup(stream.fileno()),"rb") as guarded:
                    yield guarded,info
        else:
            with original(directory,relative) as result:
                yield result
    monkeypatch.setattr(pub,"APPROVED_PROJECT_ROOT",tmp_path)
    monkeypatch.setattr(pub,"_open_regular",injected_open)
    monkeypatch.setattr(pub,"_source_lstat",lambda source: path.lstat())
    return tmp_path,path,state

def call(invented,run_id="run",**kwargs):
    return pub.publish_authorized_local(run_id=run_id,**kwargs)

def failed(invented,run_id="run"):
    root,source,state=invented
    output=root/pub.OUTPUT_PATH/run_id
    assert not (output/"COMPLETED").exists()
    assert (output/"FAILED.json").exists()
    return json.loads((output/"failure_evidence.json").read_bytes())

@pytest.mark.parametrize("newline", [b"\n", b"\r\n"])
def test_production_valid_publication_boundary_and_nonoverwrite(invented, newline):
    root,source,state=invented
    raw_prefix=prefix(newline)
    source.write_bytes(raw_prefix+BOUNDARY+SENTINEL)
    state["stop"]=len(raw_prefix)+len(BOUNDARY)
    output=call(invented)
    result=pub.verify_publication(output)
    assert result["row_count"]==175392
    assert result["first_open"]==parser.START.isoformat()
    assert result["last_open"]==(parser.END-parser.STEP).isoformat()
    assert result["missing_candles"]==result["duplicate_candles"]==result["disordered_candles"]==0
    assert result["source_prefix_sha256"]==hashlib.sha256(raw_prefix).hexdigest()
    assert result["source_newline"]==("CRLF" if newline==b"\r\n" else "LF")
    assert result["source_read_audit"]["header_newline"]==result["source_newline"]
    assert state["bytes"]==result["source_read_audit"]["source_bytes_read"]==state["stop"]
    assert state["requests"]==state["bytes"] and state["opens"]==1
    manifest=json.loads((output/"canonical/manifest.json").read_bytes())
    lineage=json.loads((output/"local_source_lineage.json").read_bytes())
    assert manifest["artifact_id"]=="btc_usdm_15m_local_development_run"
    assert "synthetic" not in manifest["artifact_id"]
    assert manifest["provisioned_at"]!="2000-01-01T00:00:00+00:00"
    assert lineage["source_kind"]==pub.SOURCE_KIND
    assert lineage["source_path"]==str(parser.FUTURE_SOURCE_PATH)
    assert lineage["original_binance_api_response_independently_authenticated"] is False
    assert lineage["research_permission_registered"] is False
    assert lineage["source_before"]==lineage["source_after"]==lineage["source_current"]
    with pytest.raises(FileExistsError):
        call(invented)
    assert state["opens"]==1
    (output/"validation.json").write_text("{}")
    with pytest.raises(ValueError):
        pub.verify_publication(output)
    assert state["opens"]==1  # verification never reopens the mixed source

@pytest.mark.parametrize("kind",["missing_first","missing_intermediate","duplicate","disorder","early_oos"])
@pytest.mark.parametrize("newline",[b"\n",b"\r\n"])
def test_calendar_failures_stop_before_price_suffix(invented,kind,newline):
    root,source,state=invented
    beginning=parser.HEADER[:-1]+newline
    token=b"2020-01-01T00:15:00Z,"
    if kind!="missing_first":
        beginning+=row()[:-1]+newline
        token={
            "missing_intermediate":b"2020-01-01T00:30:00Z,",
            "duplicate":b"2020-01-01T00:00:00Z,",
            "disorder":b"2019-12-31T23:45:00Z,",
            "early_oos":BOUNDARY,
        }[kind]
    source.write_bytes(beginning+token+SENTINEL)
    state["stop"]=len(beginning)+len(token)
    with pytest.raises(ValueError,match="Exact next Development"):
        call(invented)
    evidence=failed(invented)
    assert evidence["source_identity_stable"] and state["bytes"]==state["stop"]
    assert not (root/pub.OUTPUT_PATH/"run/canonical/ohlcv.csv").exists()

@pytest.mark.parametrize("values",["0,101,99,100,1","100,99,98,100,1",
                                  "100,101,99,100,-1","1e999,101,99,100,1"])
@pytest.mark.parametrize("newline",[b"\n",b"\r\n"])
def test_invalid_ohlcv_rejected(invented,values,newline):
    root,source,state=invented
    source.write_bytes(parser.HEADER[:-1]+newline+row(values=values)[:-1]+newline)
    with pytest.raises(ValueError):
        call(invented)
    assert failed(invented)["stage"]=="extract"

def test_bare_cr_header_is_recorded_without_normalization(invented):
    root,source,state=invented
    source.write_bytes(parser.HEADER[:-1]+b"\rX"+row())
    with pytest.raises(ValueError,match="Exact six-column LF/CRLF header"):
        call(invented)
    evidence=failed(invented)
    assert state["bytes"]==len(parser.HEADER)+1
    assert evidence["first_header_mismatch"]==dict(
        offset_zero_based=37,expected_hex="0a",observed_hex="58")
    assert evidence["source_identity_stable"]

@pytest.mark.parametrize("kind",["append","replace"])
@pytest.mark.parametrize("newline",[b"\n",b"\r\n"])
def test_source_mutation_prevents_publication(invented,kind,newline):
    root,source,state=invented
    source.write_bytes(parser.HEADER[:-1]+newline+row()[:-1]+newline+BOUNDARY+SENTINEL)
    def mutate():
        if kind=="append":
            with source.open("ab") as stream:
                stream.write(b"changed")
        else:
            replacement=source.with_name("replacement")
            replacement.write_bytes(source.read_bytes())
            os.replace(replacement,source)
    state["callback"]=mutate
    with pytest.raises(ValueError,match="identity or metadata changed"):
        call(invented)
    evidence=failed(invented)
    assert evidence["source_before"]!=evidence["source_current"]

@pytest.mark.parametrize("kind",["source","project","parser"])
def test_request_identity_denied_before_open(invented,monkeypatch,kind):
    root,source,state=invented
    kwargs={}
    if kind=="source":
        kwargs["source"]=Path("/tmp/unapproved.csv")
    elif kind=="project":
        kwargs["project_root"]=root/"unapproved"
    else:
        monkeypatch.setattr(parser,"parser_identity",lambda:"0"*64)
    with pytest.raises(PermissionError):
        call(invented,**kwargs)
    assert state["opens"]==0 and not (root/pub.OUTPUT_PATH).exists()

@pytest.mark.parametrize("kind",["symlink","hardlink"])
def test_unsafe_source_file_denied(invented,kind):
    root,source,state=invented
    original=source.with_name("original")
    original.write_bytes(b"invented")
    if kind=="symlink":
        source.symlink_to(original)
    else:
        os.link(original,source)
    with pytest.raises((OSError,PermissionError)):
        call(invented)
    assert not failed(invented)["source_opened"]

def test_independent_validation_failure_never_completes(invented,monkeypatch):
    root,source,state=invented
    source.write_bytes(prefix()+BOUNDARY+SENTINEL)
    state["stop"]=len(prefix())+len(BOUNDARY)
    def denied(path):
        assert (path/"canonical/ohlcv.csv").exists()
        raise ValueError("invented independent validation failure")
    monkeypatch.setattr(pub,"_validate_candidate",denied)
    with pytest.raises(ValueError,match="independent validation failure"):
        call(invented)
    assert failed(invented)["stage"]=="independent_validation"
    assert state["opens"]==1
    with pytest.raises(FileExistsError):
        call(invented)
    assert state["opens"]==1

def test_research_gate_and_parser_unchanged():
    from quant_research.experiments.descriptive_gate import ACTIVE_REGISTRATION
    assert ACTIVE_REGISTRATION is None
    assert parser.parser_identity()==pub.REVIEWED_PARSER_SHA256
    fingerprints=json.loads((Path(__file__).resolve().parents[2]/"docs/research/task7b2a_fingerprints.json").read_bytes())["files"]
    assert len(fingerprints)==8
    root=Path(__file__).resolve().parents[2]
    assert all(hashlib.sha256((root/n).read_bytes()).hexdigest()==h for n,h in fingerprints.items())


@pytest.mark.parametrize("header_end,row_end",[(b"\n",b"\r\n"),(b"\r\n",b"\n")])
def test_production_rejects_mixed_newlines_without_read_ahead(invented,header_end,row_end):
    root,source,state=invented
    raw=parser.HEADER[:-1]+header_end+row()[:-1]+row_end
    source.write_bytes(raw+SENTINEL)
    state["stop"]=len(raw)
    with pytest.raises(ValueError,match="Mixed newline"):
        call(invented)
    evidence=failed(invented)
    assert evidence["source_identity_stable"]
    assert evidence["source_bytes_read"]==len(raw)
    assert not (root/pub.OUTPUT_PATH/"run/canonical/ohlcv.csv").exists()

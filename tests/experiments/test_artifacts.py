"""Atomic no-replace publication, checksums, failures and interrupted runs."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pandas as pd
import pytest

from quant_research.experiments.artifacts import RunWriter,verify_run,canonical_json,csv_bytes,gzip_bytes


def create(tmp_path):
    return RunWriter.create(tmp_path/"approved",b'{"schema_version":1}\n',run_id="run")


def test_exclusive_publication_sealing_and_verified_copies(tmp_path):
    writer=create(tmp_path)
    writer.write("scenario/empty.csv",b"x,y\n")
    writer.finalize({"id":"fixture"})
    with pytest.raises(PermissionError): writer.write("extra",b"forbidden")
    with pytest.raises(PermissionError): writer.fail("late","Error","late")
    with pytest.raises(FileExistsError): create(tmp_path)
    verified=verify_run(writer.path,approved_root=tmp_path/"approved")
    assert verified.artifacts["scenario/empty.csv"]==b"x,y\n"
    copy=verified.manifest
    copy["artifacts"]["scenario/empty.csv"]["sha256"]="bad"
    assert verified.manifest["artifacts"]["scenario/empty.csv"]["sha256"]==hashlib.sha256(b"x,y\n").hexdigest()


@pytest.mark.parametrize("name",["../escape","/absolute","a//b","a/./b","a/../b","a\\b","C:escape",
                                "manifest.json","COMPLETED","FAILED.json"])
def test_unsafe_and_reserved_paths(tmp_path,name):
    writer=create(tmp_path)
    with pytest.raises((PermissionError,FileExistsError)): writer.write(name,b"x")
    assert not (tmp_path/"escape").exists()


def test_symlink_output_root_and_parent_denied(tmp_path):
    real=tmp_path/"real"
    real.mkdir()
    link=tmp_path/"link"
    link.symlink_to(real,target_is_directory=True)
    with pytest.raises(PermissionError): RunWriter.create(link/"runs",b"{}")
    writer=create(tmp_path)
    (writer.path/"link").symlink_to(real,target_is_directory=True)
    with pytest.raises(PermissionError): writer.write("link/escape",b"x")
    assert not (real/"escape").exists()


def test_atomic_link_failure_leaves_no_partial_artifact(tmp_path,monkeypatch):
    writer=create(tmp_path)
    def fail(*args,**kwargs): raise OSError("publication interrupted")
    monkeypatch.setattr(os,"link",fail)
    with pytest.raises(OSError): writer.write("result.csv",b"large payload")
    assert not (writer.path/"result.csv").exists()
    assert not list(writer.path.glob("*.tmp"))
    assert not (writer.path/"COMPLETED").exists()


def test_existing_racing_target_not_overwritten(tmp_path,monkeypatch):
    writer=create(tmp_path)
    original=os.link
    def race(src,dst,**kwargs):
        Path(dst).write_bytes(b"other writer")
        original(src,dst,**kwargs)
    monkeypatch.setattr(os,"link",race)
    with pytest.raises(FileExistsError): writer.write("result.csv",b"ours")
    assert (writer.path/"result.csv").read_bytes()==b"other writer"


@pytest.mark.parametrize("case",["artifact","manifest","marker","extra","missing","symlink"])
def test_reader_rejects_modified_or_unlisted_outputs(tmp_path,case):
    writer=create(tmp_path)
    writer.write("result.csv",b"one,two\n")
    writer.finalize({})
    if case=="artifact": (writer.path/"result.csv").write_bytes(b"changed")
    elif case=="manifest": (writer.path/"manifest.json").write_bytes(b"{}")
    elif case=="marker": (writer.path/"COMPLETED").write_bytes(b"0"*64+b"\n")
    elif case=="extra": (writer.path/"extra").write_bytes(b"unlisted")
    elif case=="missing": (writer.path/"result.csv").unlink()
    elif case=="symlink":
        (writer.path/"result.csv").unlink()
        outside=tmp_path/"outside"
        outside.write_bytes(b"one,two\n")
        (writer.path/"result.csv").symlink_to(outside)
    with pytest.raises((ValueError,PermissionError)): verify_run(writer.path,approved_root=tmp_path/"approved")


def test_staged_tampering_and_explicit_failure_are_not_completed(tmp_path):
    writer=create(tmp_path)
    (writer.path/"config.json").write_bytes(b"altered")
    with pytest.raises(ValueError): writer.finalize({})
    writer.fail("integrity","ValueError","Artifact integrity failure")
    assert (writer.path/"FAILED.json").is_file() and not (writer.path/"COMPLETED").exists()
    with pytest.raises(ValueError): verify_run(writer.path,approved_root=tmp_path/"approved")
    with pytest.raises(PermissionError): writer.write("retry",b"x")


def test_process_exit_leaves_untrusted_incomplete_run(tmp_path):
    root=tmp_path/"approved"
    code="from pathlib import Path; import os; from quant_research.experiments.artifacts import RunWriter; w=RunWriter.create(Path("+repr(str(root))+"),b'{}',run_id='killed'); w.write('partial',b'complete bytes'); os._exit(9)"
    process=subprocess.run([sys.executable,"-B","-c",code],capture_output=True,text=True)
    assert process.returncode==9
    assert (root/"killed"/"partial").read_bytes()==b"complete bytes"
    assert not (root/"killed"/"COMPLETED").exists()
    with pytest.raises(ValueError): verify_run(root/"killed",approved_root=root)


def test_canonical_serialization_float_UTC_missing_and_gzip():
    f=pd.DataFrame(dict(timestamp=pd.to_datetime(["2020-01-01T00:00Z","2020-01-01T00:15Z"]),value=[1/3,float("nan")],flag=[True,False]))
    raw=csv_bytes(f)
    assert b"2020-01-01T00:00:00+00:00,0.33333333333333331,true\n" in raw
    assert raw.endswith(b",,false\n")
    assert gzip_bytes(raw)==gzip_bytes(raw)
    assert gzip.decompress(gzip_bytes(raw))==raw
    assert b"null" in canonical_json({"unavailable":float("nan")})
    with pytest.raises(ValueError): canonical_json({"bad":float("inf")})
    with pytest.raises(ValueError): csv_bytes(pd.DataFrame({"bad":[float("inf")]}))


def test_untracked_directory_symlink_prevents_finalization(tmp_path):
    writer=create(tmp_path)
    (writer.path/"hidden").symlink_to(tmp_path,target_is_directory=True)
    with pytest.raises(PermissionError): writer.finalize({})
    assert not (writer.path/"COMPLETED").exists()


def test_interrupted_success_marker_allows_failure_but_no_completed(tmp_path,monkeypatch):
    writer=create(tmp_path)
    original=writer._publish
    def interrupted(name,payload):
        if name=="COMPLETED": raise OSError("simulated stop before success marker")
        return original(name,payload)
    monkeypatch.setattr(writer,"_publish",interrupted)
    with pytest.raises(OSError): writer.finalize({})
    writer.fail("finalize","OSError","Publication interrupted")
    assert (writer.path/"manifest.json").exists() and (writer.path/"FAILED.json").exists()
    assert not (writer.path/"COMPLETED").exists()
    with pytest.raises(ValueError): verify_run(writer.path,approved_root=tmp_path/"approved")


def test_hardlinked_artifact_and_foreign_root_are_rejected(tmp_path):
    writer=create(tmp_path)
    writer.write("payload",b"same")
    writer.finalize({})
    os.link(writer.path/"payload",tmp_path/"linked")
    with pytest.raises(PermissionError): verify_run(writer.path,approved_root=tmp_path/"approved")
    with pytest.raises(PermissionError): verify_run(writer.path,approved_root=tmp_path/"foreign")

def test_FIFO_regular_reader_denial_is_nonblocking(tmp_path):
    from quant_research.experiments.artifacts import _regular
    fifo=tmp_path/"pipe"
    os.mkfifo(fifo)
    with pytest.raises(PermissionError): _regular(fifo)


def test_unlisted_special_file_prevents_finalization(tmp_path):
    writer=create(tmp_path)
    os.mkfifo(writer.path/"unlisted")
    with pytest.raises(PermissionError): writer.finalize({})
    assert not (writer.path/"COMPLETED").exists()

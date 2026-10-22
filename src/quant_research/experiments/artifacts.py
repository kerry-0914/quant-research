"""Exclusive, atomically published, checksummed experiment outputs.

Application immutability for a single trusted local writer, not OS WORM or a
signed hostile-filesystem protocol. Finalized/failed runs are never resumed.
"""
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime,timezone
import csv
import gzip
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
import re
import stat
import uuid

import numpy as np
import pandas as pd


def json_values(value):
    """Unavailable NaN -> JSON null; infinities and unsupported values fail."""
    if isinstance(value,dict): return {str(k):json_values(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)): return [json_values(v) for v in value]
    if isinstance(value,np.generic): return json_values(value.item())
    if isinstance(value,(pd.Timestamp,datetime)):
        if pd.isna(value): return None
        if value.utcoffset() is None or value.utcoffset().total_seconds()!=0: raise ValueError("UTC serialization required")
        return value.isoformat()
    if isinstance(value,float):
        if np.isnan(value): return None
        if not np.isfinite(value): raise ValueError("Infinite output cannot be published")
    if value is pd.NA or value is pd.NaT: return None
    return value


def canonical_json(value) -> bytes:
    return (json.dumps(json_values(value),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def csv_bytes(frame: pd.DataFrame) -> bytes:
    if not isinstance(frame,pd.DataFrame) or not frame.columns.is_unique:
        raise ValueError("Unique DataFrame columns required")
    out=StringIO(newline="")
    writer=csv.writer(out,lineterminator="\n")
    writer.writerow(frame.columns)
    for row in frame.itertuples(index=False,name=None):
        values=[]
        for value in row:
            if pd.isna(value): values.append("")
            elif isinstance(value,(pd.Timestamp,datetime)):
                values.append(json_values(value))
            elif isinstance(value,(bool,np.bool_)): values.append("true" if value else "false")
            elif isinstance(value,(float,np.floating)):
                if not np.isfinite(value): raise ValueError("Nonfinite CSV output")
                values.append(format(float(value),".17g"))
            elif isinstance(value,(int,np.integer,str)): values.append(value)
            else: raise ValueError("Unsupported CSV cell")
        writer.writerow(values)
    return out.getvalue().encode()


def gzip_bytes(payload: bytes) -> bytes:
    return gzip.compress(payload,compresslevel=9,mtime=0)


def safe_relative(name: str) -> str:
    if not isinstance(name,str) or not name or "\\" in name or ":" in name or name.startswith("/"):
        raise PermissionError("Canonical relative artifact path required")
    if any(p in ("",".","..") for p in name.split("/")):
        raise PermissionError("Unsafe artifact path")
    return name


def safe_root(root: Path) -> Path:
    root=Path(root)
    if not root.is_absolute() or ".." in root.parts or root != root.resolve(strict=False):
        raise PermissionError("Canonical absolute non-symlink output root required")
    for path in (root,*root.parents):
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise PermissionError("Output parent must be a non-symlink directory")
    return root


def _regular(path: Path) -> bytes:
    if path.is_symlink(): raise PermissionError("Artifact symlink forbidden")
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as stream:
        info=os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:
            raise PermissionError("Single-link regular artifact required")
        raw=stream.read()
        after=os.fstat(stream.fileno())
        if (info.st_size,info.st_mtime_ns,info.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
            raise ValueError("Artifact changed while verifying")
        return raw


def _strict_json(raw: bytes):
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out: raise ValueError("Duplicate manifest JSON key")
            out[k]=v
        return out
    def invalid(value): raise ValueError("Nonfinite JSON constant")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)


class RunWriter:
    """Use create; one writer per fresh run. Bytes are published once."""
    def __init__(self): raise TypeError("Use RunWriter.create")

    @classmethod
    def create(cls,root: Path,config_bytes: bytes,*,run_id: str | None=None):
        root=safe_root(root)
        if not isinstance(config_bytes,bytes): raise ValueError("Canonical config bytes required")
        _strict_json(config_bytes)
        run_id=run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")+"_"+uuid.uuid4().hex
        if not isinstance(run_id,str) or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}",run_id) is None:
            raise PermissionError("Unsafe run ID")
        root.mkdir(parents=True,exist_ok=True)
        path=root/run_id
        path.mkdir(exist_ok=False)
        obj=cls.__new__(cls)
        obj._path,obj._files,obj._sealed=path,{},False
        obj._created_at=datetime.now(timezone.utc).isoformat()
        try: obj.write("config.json",config_bytes)
        except BaseException:
            obj.fail("configuration","ArtifactError","Configuration publication failed")
            raise
        return obj

    @property
    def path(self) -> Path: return self._path

    def _open(self) -> None:
        if self._sealed or any((self.path/n).exists() for n in ("COMPLETED","FAILED.json")):
            raise PermissionError("Finalized/failed run is sealed")
        safe_root(self.path)

    def _publish(self,name: str,payload: bytes) -> None:
        safe_relative(name)
        if not isinstance(payload,bytes): raise ValueError("Artifact bytes required")
        target=self.path/name
        safe_root(target.parent)
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists() or target.is_symlink(): raise FileExistsError(name)
        temporary=target.parent/("."+uuid.uuid4().hex+".tmp")
        try:
            with os.fdopen(os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),"wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            # Link publication is atomic AND no-replace; a racing target cannot
            # be overwritten. Remove the staging link after successful publish.
            os.link(temporary,target,follow_symlinks=False)
        finally: temporary.unlink(missing_ok=True)
        fd=os.open(target.parent,os.O_RDONLY|os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)

    def write(self,name: str,payload: bytes,*,scientific: bool=True) -> None:
        self._open()
        safe_relative(name)
        if name in ("manifest.json","COMPLETED","FAILED.json") or name in self._files:
            raise FileExistsError("Reserved/already published artifact")
        if type(scientific) is not bool: raise ValueError("Scientific flag must be bool")
        self._publish(name,payload)
        self._files[name]=dict(sha256=hashlib.sha256(payload).hexdigest(),byte_count=len(payload),scientific=scientific)

    def finalize(self,identity: dict) -> Path:
        self._open()
        # Rehash actual publications before trusting the success marker.
        for name,info in self._files.items():
            raw=_regular(self.path/name)
            if len(raw)!=info["byte_count"] or hashlib.sha256(raw).hexdigest()!=info["sha256"]:
                raise ValueError("Staged artifact changed before finalization")
        actual=set()
        for path in self.path.rglob("*"):
            if path.is_symlink():
                raise PermissionError("Symlink in staging run forbidden")
            if path.is_file():
                actual.add(str(path.relative_to(self.path)))
            elif not path.is_dir():
                raise PermissionError("Special staging file forbidden")
        if actual!=set(self._files): raise ValueError("Untracked staging files")
        manifest=canonical_json(dict(schema_version=1,run_id=self.path.name,created_at=self._created_at,
                                     identity=identity,artifacts=self._files))
        self._publish("manifest.json",manifest)
        self._publish("COMPLETED",(hashlib.sha256(manifest).hexdigest()+"\n").encode())
        self._sealed=True
        return self.path

    def fail(self,stage: str,error_type: str,reason: str) -> None:
        self._open()
        payload=canonical_json(dict(schema_version=1,status="failed",stage=stage,error_type=error_type,reason=reason))
        self._publish("FAILED.json",payload)
        self._sealed=True


@dataclass(frozen=True,init=False)
class VerifiedRun:
    _manifest: dict
    _artifacts: dict[str,bytes]
    def __init__(self,manifest: dict,artifacts: dict[str,bytes]):
        object.__setattr__(self,"_manifest",deepcopy(manifest))
        object.__setattr__(self,"_artifacts",dict(artifacts))
    @property
    def manifest(self) -> dict: return deepcopy(self._manifest)
    @property
    def artifacts(self) -> dict[str,bytes]: return dict(self._artifacts)


def verify_run(path: Path,*,approved_root: Path) -> VerifiedRun:
    """Read only one explicitly approved output child, after marker validation."""
    root=safe_root(approved_root)
    path=Path(path)
    if path.parent!=root or path!=path.resolve(strict=True):
        raise PermissionError("Run must be a direct child of approved output root")
    safe_root(path)
    if (path/"FAILED.json").exists() or not (path/"COMPLETED").is_file():
        raise ValueError("Failed/incomplete run is not trusted")
    marker=_regular(path/"COMPLETED")
    if len(marker)!=65 or marker[-1:]!=b"\n" or any(c not in b"0123456789abcdef" for c in marker[:-1]):
        raise ValueError("Invalid success marker")
    raw_manifest=_regular(path/"manifest.json")
    if hashlib.sha256(raw_manifest).hexdigest().encode()!=marker.strip():
        raise ValueError("Manifest checksum mismatch")
    manifest=_strict_json(raw_manifest)
    if set(manifest)!={"schema_version","run_id","created_at","identity","artifacts"} or type(manifest["schema_version"]) is not int or manifest["schema_version"]!=1 or manifest["run_id"]!=path.name:
        raise ValueError("Invalid manifest schema")
    files=manifest["artifacts"]
    if not isinstance(files,dict) or "config.json" not in files or len(files)>4096:
        raise ValueError("Invalid artifact list")
    expected=set(files)|{"manifest.json","COMPLETED"}
    actual=set()
    for p in path.rglob("*"):
        if p.is_symlink(): raise PermissionError("Symlink in run forbidden")
        if p.is_file(): actual.add(str(p.relative_to(path)))
        elif not p.is_dir(): raise PermissionError("Special file in run forbidden")
    if actual!=expected: raise ValueError("Unlisted/missing artifacts")
    artifacts={}
    for name,info in files.items():
        safe_relative(name)
        if name in ("manifest.json","COMPLETED","FAILED.json") or not isinstance(info,dict) or set(info)!={"sha256","byte_count","scientific"}:
            raise ValueError("Invalid artifact descriptor")
        if type(info["byte_count"]) is not int or info["byte_count"]<0 or type(info["scientific"]) is not bool:
            raise ValueError("Invalid artifact descriptor types")
        payload=_regular(path/name)
        if len(payload)!=info["byte_count"] or hashlib.sha256(payload).hexdigest()!=info["sha256"]:
            raise ValueError("Artifact checksum mismatch")
        artifacts[name]=payload
    return VerifiedRun(manifest,artifacts)

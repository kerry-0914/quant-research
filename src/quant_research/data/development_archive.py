"""Bounded byte/ZIP/parser core for fixed Development months. No network or files."""
from dataclasses import dataclass
import io
import re
import struct
import zlib
import zipfile
from typing import BinaryIO,Protocol
import numpy as np
import pandas as pd

from .development_sources import MonthlySource,sha256
from .models import validate_ohlcv

ZIP_LIMIT=256*1024
ROW_LIMIT=2048
EXPANSION_RATIO_LIMIT=100
SOCKET_TIMEOUT=5
SCHEMA_ID="binance_usdm_12_headerless_ms_reserved_zero_v1"
NUMBER=re.compile(rb"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?")
START=pd.Timestamp("2020-01-01",tz="UTC")
END=pd.Timestamp("2025-01-01",tz="UTC")
TOTAL_ROWS=175392

def month_calendar(source: MonthlySource) -> pd.DatetimeIndex:
    if type(source) is not MonthlySource:raise ValueError("Fixed monthly identity required")
    first=pd.Timestamp(source.month+"-01",tz="UTC")
    last=first+pd.offsets.MonthBegin(1)
    return pd.date_range(first,last,freq="15min",inclusive="left")

@dataclass(frozen=True)
class HttpResponse:
    status: int
    url: str
    headers: tuple[tuple[str,str],...]
    body: BinaryIO

class InjectedHttp(Protocol):
    def get(self,url: str,*,timeout: int,allow_redirects: bool) -> HttpResponse: ...

def acquire_bytes(source: MonthlySource,http: InjectedHttp) -> bytes:
    """Caller must already be authorized; only injected transport, never a default."""
    if type(source) is not MonthlySource:raise PermissionError("Fixed source identity required")
    response=http.get(source.url,timeout=SOCKET_TIMEOUT,allow_redirects=False)
    if type(response) is not HttpResponse:raise ValueError("Explicit bounded response required")
    try:
        if type(response) is not HttpResponse or response.status!=200 or response.url!=source.url:
            raise ValueError("Exact original source HTTP 200 required; redirects rejected")
        headers={}
        for key,value in response.headers:
            key=key.lower()
            if key in headers:raise ValueError("Duplicate HTTP header")
            headers[key]=value
        text=headers.get("content-length","")
        if not text.isascii() or not text.isdigit() or not 0<int(text)<=ZIP_LIMIT:
            raise ValueError("Explicit bounded Content-Length required")
        if headers.get("content-encoding","identity")!="identity":
            raise ValueError("Encoded HTTP body forbidden")
        raw=response.body.read(ZIP_LIMIT+1)
        if not isinstance(raw,bytes) or len(raw)>ZIP_LIMIT or len(raw)!=int(text):
            raise ValueError("Oversized or incomplete response")
        if sha256(raw)!=source.zip_sha256:raise ValueError("Frozen ZIP SHA256 mismatch")
        return raw
    finally:
        response.body.close()

def verified_member(raw: bytes,source: MonthlySource) -> bytes:
    """Authenticate compressed bytes first. Inflate at most declared size+one."""
    if not isinstance(raw,bytes) or len(raw)>ZIP_LIMIT or sha256(raw)!=source.zip_sha256:
        raise ValueError("Frozen ZIP SHA256 mismatch or size limit")
    if len(raw)<22:raise ValueError("Truncated ZIP")
    end=struct.unpack("<4s4H2IH",raw[-22:])
    signature,disk,central_disk,on_disk,total,central_size,central_offset,comment=end
    if signature!=b"PK\x05\x06" or disk or central_disk or on_disk!=1 or total!=1 or comment:
        raise ValueError("One non-ZIP64, single-disk member with no ZIP comment required")
    if central_offset+central_size+22!=len(raw):
        raise ValueError("ZIP trailing data or inconsistent central directory")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos=archive.infolist()
        if len(infos)!=1:raise ValueError("Exactly one member required")
        info=infos[0]
        mode=(info.external_attr>>16)&0o170000
        expected=source.member.encode("ascii")
        if (info.filename!=source.member or info.orig_filename!=source.member or info.is_dir() or
            mode not in (0,0o100000) or info.flag_bits!=0 or info.compress_type!=zipfile.ZIP_DEFLATED or
            info.extra or info.comment or info.header_offset!=0):
            raise ValueError("Unknown/unsafe ZIP member, flags, method or metadata")
        if not 0<info.compress_size<=ZIP_LIMIT or not 0<info.file_size<=len(month_calendar(source))*ROW_LIMIT:
            raise ValueError("Compressed or uncompressed size bound")
        if info.file_size>info.compress_size*EXPANSION_RATIO_LIMIT:
            raise ValueError("Expansion ratio bound")
        local=struct.unpack("<4s5H3I2H",raw[:30])
        sig,version,flags,method,tm,dt,crc,compressed,expanded,name_len,extra_len=local
        if (sig!=b"PK\x03\x04" or flags or method!=zipfile.ZIP_DEFLATED or version!=info.extract_version or
            (crc,compressed,expanded)!=(info.CRC,info.compress_size,info.file_size) or
            name_len!=len(expected) or extra_len or raw[30:30+name_len]!=expected):
            raise ValueError("Local/central ZIP headers differ")
        data_start=30+name_len
        if data_start+compressed!=central_offset or archive.start_dir!=central_offset:
            raise ValueError("Unexpected ZIP prefix, data descriptor or hidden payload")
        if central_size!=46+len(expected):raise ValueError("Unknown central directory metadata")
        decoder=zlib.decompressobj(-zlib.MAX_WBITS)
        body=decoder.decompress(raw[data_start:central_offset],expanded+1)
        if (len(body)!=expanded or not decoder.eof or decoder.unconsumed_tail or decoder.unused_data):
            raise ValueError("Invalid, truncated or over-expanding DEFLATE stream")
        if zlib.crc32(body)&0xffffffff!=crc:raise ValueError("ZIP CRC mismatch")
        return body

def parse_month(stream: BinaryIO,source: MonthlySource) -> pd.DataFrame:
    """Headerless 12-field schema, ms open/close; validate timestamps before suffix."""
    rows=[]
    for timestamp in month_calendar(source):
        token=bytearray()
        for _ in range(15):
            c=stream.read(1)
            if c==b",":break
            if not c or c not in b"0123456789":
                raise ValueError("Unknown header/schema or malformed timestamp")
            token.extend(c)
        else:raise ValueError("Timestamp exceeds millisecond schema")
        expected=str(timestamp.value//1_000_000).encode("ascii")
        if bytes(token)!=expected:raise ValueError("Exact monthly UTC calendar required; suffix not read")
        suffix=stream.readline(ROW_LIMIT+1)
        if len(token)+1+len(suffix)>ROW_LIMIT or not suffix.endswith(b"\n") or b"\r" in suffix:
            raise ValueError("Unknown row serialization or row byte bound")
        values=suffix[:-1].split(b",")
        if len(values)!=11 or any(NUMBER.fullmatch(v) is None for v in values):
            raise ValueError("Exact twelve unsigned-decimal source fields required")
        if values[5]!=str(int(expected)+899999).encode() or not values[7].isdigit() or values[10]!=b"0":
            raise ValueError("Unknown close-time, trade-count or reserved-field semantics")
        numbers=np.array([float(v) for v in values])
        if not np.isfinite(numbers).all() or (numbers<0).any() or (numbers[:4]<=0).any():
            raise ValueError("Nonfinite, negative or nonpositive source field")
        if numbers[8]>numbers[4] or numbers[9]>numbers[6]:
            raise ValueError("Taker volumes exceed total volumes")
        rows.append([timestamp,*numbers[:5]])
    if stream.read(1)!=b"":raise ValueError("Extra monthly row/payload; no suffix parsed")
    return validate_ohlcv(pd.DataFrame(rows,columns=["timestamp","open","high","low","close","volume"]))

def validate_month(raw: bytes,source: MonthlySource) -> pd.DataFrame:
    return parse_month(io.BytesIO(verified_member(raw,source)),source)

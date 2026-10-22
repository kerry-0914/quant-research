"""Fixed Task 11F identities. Synthetic hashes have an explicitly separate type.

No filesystem discovery, HTTP implementation, permissions or market reads.
"""
from dataclasses import dataclass
import hashlib
from pathlib import Path
from quant_research.experiments.artifacts import _strict_json,canonical_json

INVENTORY_SHA256="927fd16142b18780021f6831ef49970f046a14848bf0b73d7a1e88e1316bae04"
PREFIX="https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/15m/"
MONTHS=tuple(f"{y}-{m:02d}" for y in range(2020,2025) for m in range(1,13))

def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def digest(value: str) -> str:
    if not isinstance(value,str) or len(value)!=64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError("Lowercase SHA256 required")
    return value

@dataclass(frozen=True)
class MonthlySource:
    month: str
    zip_sha256: str
    qualified_zip_sha256: str
    def __post_init__(self):
        if self.month not in MONTHS:raise PermissionError("Only the fixed 60 Development months")
        digest(self.zip_sha256);digest(self.qualified_zip_sha256)
    @property
    def filename(self) -> str:return "BTCUSDT-15m-"+self.month+".zip"
    @property
    def member(self) -> str:return self.filename[:-4]+".csv"
    @property
    def url(self) -> str:return PREFIX+self.filename

@dataclass(frozen=True,init=False)
class QualifiedSources:
    entries: tuple[MonthlySource,...]
    @classmethod
    def from_task11f(cls,raw: bytes) -> "QualifiedSources":
        if not isinstance(raw,bytes) or sha256(raw)!=INVENTORY_SHA256:
            raise PermissionError("Exact independently frozen Task 11F inventory required")
        value=_strict_json(raw)
        if value["expected_months"]!=list(MONTHS) or not value["validation"]["complete"]:
            raise ValueError("Incomplete qualified inventory")
        entries=[]
        for row,month in zip(value["entries"],MONTHS,strict=True):
            filename="BTCUSDT-15m-"+month+".zip"
            if (row["month"]!=month or row["zip_filename"]!=filename or
                row["zip_url"]!=PREFIX+filename or row["checksum_url"]!=PREFIX+filename+".CHECKSUM" or
                row["expected_csv_member"]!=filename[:-4]+".csv" or row["http_status"]!=200 or
                row["status"]!="verified_checksum_declaration" or row["errors"]):
                raise ValueError("Changed source identity")
            digest(row["checksum_sidecar_sha256"])
            h=digest(row["declared_zip_sha256"])
            entries.append(MonthlySource(month,h,h))
        obj=cls.__new__(cls);object.__setattr__(obj,"entries",tuple(entries));return obj

@dataclass(frozen=True,init=False)
class SyntheticSources:
    """Invented body hashes only. Cannot enter a real acquisition/admission path."""
    entries: tuple[MonthlySource,...]
    fixture_id: str
    @classmethod
    def from_invented_zips(cls,qualified: QualifiedSources,payloads: dict[str,bytes], *,
                           fixture_id: str) -> "SyntheticSources":
        if type(qualified) is not QualifiedSources or set(payloads)!=set(MONTHS) or len(payloads)!=60:
            raise ValueError("All 60 invented ZIPs and qualified source identities required")
        if not isinstance(fixture_id,str) or not fixture_id.startswith("task11g_synthetic_") or not fixture_id.isidentifier():
            raise ValueError("Explicit synthetic fixture identity required")
        if any(not isinstance(p,bytes) for p in payloads.values()):raise ValueError("Invented bytes required")
        obj=cls.__new__(cls)
        object.__setattr__(obj,"fixture_id",fixture_id)
        object.__setattr__(obj,"entries",tuple(MonthlySource(e.month,sha256(payloads[e.month]),e.zip_sha256)
                                               for e in qualified.entries))
        return obj

def source_inventory(sources: SyntheticSources) -> dict:
    if type(sources) is not SyntheticSources or tuple(e.month for e in sources.entries)!=MONTHS:
        raise PermissionError("Complete explicit synthetic catalog required")
    return dict(schema_version=1,kind="synthetic_fixture",fixture_id=sources.fixture_id,
        task11f_inventory_sha256=INVENTORY_SHA256,entries=[dict(month=e.month,url=e.url,
        checksum_url=e.url+".CHECKSUM",filename=e.filename,member=e.member,
        fixture_zip_sha256=e.zip_sha256,qualified_zip_sha256=e.qualified_zip_sha256) for e in sources.entries])

def catalog_bytes(sources: SyntheticSources) -> bytes:
    return canonical_json(source_inventory(sources))


def qualified_metadata() -> QualifiedSources:
    """Read the one explicitly required price-free Task 11F metadata artifact."""
    p=Path(__file__).resolve().parents[3]/"docs/research/task11f_checksum_inventory.json"
    if p.is_symlink() or p.stat().st_size>256*1024:
        raise PermissionError("Unsafe qualified metadata")
    return QualifiedSources.from_task11f(p.read_bytes())

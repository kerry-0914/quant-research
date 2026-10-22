"""Open Development descriptions; legacy synthetic publication admission below.

Task 12C supersedes the historical owner-registration requirement. The old
registration records and fixture checks remain for reproducibility; ordinary
Development descriptions use the shared local loader without approval.
Application guards are not an OS sandbox for arbitrary Python.
"""
from dataclasses import dataclass
from pathlib import Path
import json

from quant_research.data.access import DatasetSpec,DataAccessPolicy,ValidatedBars,load_dataset,_open_regular,_manifest
from quant_research.data.development_sources import INVENTORY_SHA256,MONTHS,PREFIX,digest,sha256,qualified_metadata
from quant_research.data.development_archive import START,END,TOTAL_ROWS,SCHEMA_ID,ZIP_LIMIT,ROW_LIMIT,EXPANSION_RATIO_LIMIT
from quant_research.data.development_publication import synthetic_root
from .artifacts import canonical_json,_strict_json,safe_root

PROTOCOL="task11d_4h_momentum_descriptive_v1"
PROTOCOL_SHA256="c8c62c54840e89d6a4e36fd36c79a65fd8ceeb925427b3962f721daaa76db960"
CAPABILITY="read_fixed_development_descriptions"
JANUARY_AUTHORIZATION="7c4e338ede6638bfc6f88b971c4c8e33ed3e6201386fbbf9eabdd1d769f8f059"

@dataclass(frozen=True,init=False)
class DescriptiveConfig:
    _canonical: bytes
    def __init__(self,value: dict):
        v=_strict_json(canonical_json(value))
        keys={"schema_version","study_mode","protocol_sha256","dataset","N_grid","H_4H_grid","H_base_grid",
              "signal_minutes","base_minutes","inference","selection","execution","output_root"}
        if not isinstance(v,dict) or set(v)!=keys:raise PermissionError("Exact descriptive request fields required; no self-grants")
        if (type(v["schema_version"]) is not int or v["schema_version"]!=1 or v["study_mode"]!=PROTOCOL or
            v["protocol_sha256"]!=PROTOCOL_SHA256):
            raise PermissionError("Fixed descriptive protocol identity required")
        for key,values in (("N_grid",[3,6,12,18,42]),("H_4H_grid",[1,2,3,6,12]),("H_base_grid",[16,32,48,96,192])):
            if v[key]!=values or any(type(n) is not int for n in v[key]):raise PermissionError("Entire ordered 25-cell grid required")
        if (type(v["signal_minutes"]) is not int or v["signal_minutes"]!=240 or
            type(v["base_minutes"]) is not int or v["base_minutes"]!=15 or
            v["inference"]!="prohibited" or v["selection"]!="prohibited" or
            v["execution"]!="prohibited" or v["output_root"]!=".cache/research/task11g_synthetic/descriptive"):
            raise PermissionError("Inference, selection, trading or output override prohibited")
        d=v["dataset"]
        if not isinstance(d,dict) or set(d)!={"artifact_id","instrument","market","base_minutes","start","end","relative_path","manifest_relative_path"}:
            raise PermissionError("Exact fixed dataset request required")
        if (d["instrument"]!="BTCUSDT" or d["market"]!="binance_usdm_perpetual" or
            type(d["base_minutes"]) is not int or d["base_minutes"]!=15 or
            d["start"]!=START.isoformat() or d["end"]!=END.isoformat() or
            d["relative_path"]!="canonical/ohlcv.csv" or d["manifest_relative_path"]!="canonical/manifest.json" or
            not isinstance(d["artifact_id"],str) or not d["artifact_id"] or "jan2020" in d["artifact_id"]):
            raise PermissionError("Only exact full Development scope, source identity and paths")
        object.__setattr__(self,"_canonical",canonical_json(v))
    @property
    def canonical_bytes(self) -> bytes:return self._canonical
    def to_dict(self) -> dict:return _strict_json(self._canonical)
    @property
    def dataset(self) -> DatasetSpec:
        d=self.to_dict()["dataset"]
        return DatasetSpec(START,END,"development_csv",d["artifact_id"],
            relative_path=d["relative_path"],manifest_relative_path=d["manifest_relative_path"])

@dataclass(frozen=True)
class OwnerApproval:
    reference: str
    sha256: str
    capability: str
    config_sha256: str
    protocol_sha256: str
    manifest_sha256: str

@dataclass(frozen=True)
class ResearchRegistration:
    project_root: Path
    data_root: Path
    artifact_id: str
    config_sha256: str
    protocol_sha256: str
    implementation_sha256: str
    manifest_sha256: str
    content_sha256: str
    canonical_values_sha256: str
    source_inventory_sha256: str
    task11f_inventory_sha256: str
    owner_reference: str
    owner_sha256: str
    fixture_only: bool = False

ACTIVE_REGISTRATION: ResearchRegistration | None=None

def implementation_identity() -> str:
    root=Path(__file__).resolve().parents[3]
    names=("src/quant_research/experiments/descriptive_gate.py",
           "src/quant_research/data/development_sources.py","src/quant_research/data/development_archive.py",
           "src/quant_research/data/development_publication.py")
    return sha256(canonical_json({n:sha256((root/n).read_bytes()) for n in names}))

def _check(config: DescriptiveConfig,registration: ResearchRegistration | None,
           approval: OwnerApproval | None,project_root: Path, *, fixture: bool) -> ResearchRegistration:
    # Everything through this function is admission/source IO only; no dataset metadata/price open.
    if type(config) is not DescriptiveConfig:raise PermissionError("Validated descriptive config required")
    config=DescriptiveConfig(config.to_dict())
    if type(registration) is not ResearchRegistration or type(approval) is not OwnerApproval:
        raise PermissionError("Independent application registration and owner approval required")
    r=registration
    for value in (r.config_sha256,r.protocol_sha256,r.implementation_sha256,r.manifest_sha256,
                  r.content_sha256,r.canonical_values_sha256,r.source_inventory_sha256,
                  r.task11f_inventory_sha256,r.owner_sha256,approval.sha256,approval.config_sha256,
                  approval.protocol_sha256,approval.manifest_sha256):digest(value)
    if type(r.fixture_only) is not bool or r.fixture_only!=fixture:
        raise PermissionError("Synthetic fixture and historical registrations cannot be interchanged")
    if r.owner_sha256==JANUARY_AUTHORIZATION or not r.owner_reference or r.owner_reference!=approval.reference:
        raise PermissionError("January smoke or mismatched owner permission denied")
    if (r.owner_sha256!=approval.sha256 or approval.capability!=CAPABILITY or
        r.config_sha256!=sha256(config.canonical_bytes) or r.config_sha256!=approval.config_sha256 or
        r.protocol_sha256!=PROTOCOL_SHA256 or r.protocol_sha256!=approval.protocol_sha256 or
        r.manifest_sha256!=approval.manifest_sha256 or r.task11f_inventory_sha256!=INVENTORY_SHA256 or
        r.artifact_id!=config.dataset.artifact_id):
        raise PermissionError("Independent scope/config/protocol/dataset permission mismatch")
    if safe_root(project_root)!=r.project_root or safe_root(r.data_root)!=r.data_root:
        raise PermissionError("Unregistered project/data root")
    if r.implementation_sha256!=implementation_identity():raise PermissionError("Application source changed")
    root=Path(__file__).resolve().parents[3]
    if sha256((root/"docs/research/task11d_development_readiness.md").read_bytes())!=PROTOCOL_SHA256:
        raise PermissionError("Protocol source changed")
    if fixture:
        datasets=synthetic_root(project_root)/"datasets"
        if r.data_root.parent!=datasets or not r.artifact_id.startswith("task11g_synthetic_"):
            raise PermissionError("Only dedicated invented publication fixtures accepted")
    elif r.owner_reference.startswith("invented"):
        raise PermissionError("Synthetic owner records cannot grant historical access")
    return r

def _read_metadata(root: Path,relative: str,limit: int) -> bytes:
    with _open_regular(root,relative) as (stream,info):
        if info.st_size>limit:raise ValueError("Metadata bound exceeded")
        raw=stream.read(limit+1)
        if len(raw)!=info.st_size:raise ValueError("Metadata changed or oversized")
    return raw

def _admit(config: DescriptiveConfig,r: ResearchRegistration) -> ValidatedBars:
    # Admitted metadata only, before the first canonical price read.
    marker=_read_metadata(r.data_root,"COMPLETED",65)
    bundle=_read_metadata(r.data_root,"manifest.json",65536)
    if marker!=(sha256(bundle)+"\n").encode():raise ValueError("Publication not complete")
    published=_strict_json(bundle)
    if (r.data_root/"FAILED.json").exists():raise ValueError("Failed publication unregistered")
    identity=published.get("identity",{})
    if (published.get("schema_version")!=1 or published.get("run_id")!=r.data_root.name or
        identity.get("mode")!="synthetic_dataset_fixture" or identity.get("artifact_id")!=r.artifact_id or
        identity.get("row_count")!=TOTAL_ROWS or identity.get("permission_registered") is not False):
        raise ValueError("Wrong publication mode/identity")
    artifacts=published.get("artifacts",{})
    for path,expected in ((config.dataset.manifest_relative_path,r.manifest_sha256),
                          ("source_inventory.json",r.source_inventory_sha256),
                          (config.dataset.relative_path,r.content_sha256)):
        if artifacts.get(path,{}).get("sha256")!=expected:raise ValueError("Bundle/registration identity mismatch")
    raw=_read_metadata(r.data_root,config.dataset.manifest_relative_path,65536)
    if sha256(raw)!=r.manifest_sha256:raise ValueError("Registered manifest changed")
    m=_manifest(raw,config.dataset)
    if m["content_sha256"]!=r.content_sha256 or m["canonical_values_sha256"]!=r.canonical_values_sha256:
        raise ValueError("Canonical byte/value registration mismatch")
    source_raw=_read_metadata(r.data_root,"source_inventory.json",65536)
    if sha256(source_raw)!=r.source_inventory_sha256:raise ValueError("Source catalog changed")
    source=_strict_json(source_raw)
    if (source.get("kind")!="synthetic_fixture" or source.get("fixture_id")!=r.artifact_id or
        source.get("task11f_inventory_sha256")!=INVENTORY_SHA256 or
        [e.get("month") for e in source.get("entries",[])]!=list(MONTHS)):
        raise PermissionError("Wrong fixture/source scope")
    qualified={e.month:e for e in qualified_metadata().entries}
    for e in source["entries"]:
        name="BTCUSDT-15m-"+e["month"]+".zip"
        if (e.get("filename")!=name or e.get("member")!=name[:-4]+".csv" or e.get("url")!=PREFIX+name or
            e.get("checksum_url")!=PREFIX+name+".CHECKSUM"):
            raise ValueError("Changed source identity")
        digest(e["fixture_zip_sha256"]);digest(e["qualified_zip_sha256"])
        if e["qualified_zip_sha256"]!=qualified[e["month"]].zip_sha256:
            raise ValueError("Source hash differs from frozen Task 11F")
        if artifacts.get("sources/"+name,{}).get("sha256")!=e["fixture_zip_sha256"]:
            raise ValueError("Source publication/catalog mismatch")
    reference=_strict_json(m["upstream_reference"])
    if (reference.get("kind")!="synthetic_fixture" or reference.get("fixture_id")!=r.artifact_id or
        reference.get("task11f_inventory_sha256")!=INVENTORY_SHA256 or
        reference.get("source_inventory_path")!="source_inventory.json" or
        reference.get("source_inventory_sha256")!=r.source_inventory_sha256 or
        reference.get("source_schema_id")!=SCHEMA_ID or m["row_count"]!=TOTAL_ROWS):
        raise ValueError("Unbound source/protocol provenance")
    if not r.fixture_only:
        raise PermissionError("Real historical admission is inactive; needs separately approved implementation/registration")
    policy=DataAccessPolicy("development",config.dataset,root=r.data_root,
        manifest_sha256=r.manifest_sha256,read_allowed=True)
    base=load_dataset(config.dataset,policy)  # invented files only through fixture admission
    quality=base.quality
    quality.update(mode="synthetic_gate_fixture",permission_registered=False)
    return ValidatedBars(base.frame,base.spec,source_identity=base.source_identity,
        lineage=base.lineage+("task11g:synthetic_gate_fixture",),quality=quality)

def admit_descriptive(config: DescriptiveConfig,approval: OwnerApproval | None=None, *,
                      project_root: Path) -> ValidatedBars:
    """Task 12C: Development descriptions need no owner approval/registration.

    Legacy fixture admission below retains its publication contract. Historical
    descriptions now use the ordinary Ubuntu-local Development loader.
    """
    if not isinstance(config, DescriptiveConfig):
        raise ValueError("Validated descriptive config required")
    DescriptiveConfig(config.to_dict())
    spec=DatasetSpec(config.dataset.start_inclusive, config.dataset.end_exclusive,
        "development_csv", "ubuntu_local_btcusdt_15m",
        relative_path="market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv")
    return load_dataset(spec, root=Path(project_root)/"data")

def admit_fixture(config: DescriptiveConfig,registration: ResearchRegistration | None=None,
                  approval: OwnerApproval | None=None,*,project_root: Path) -> ValidatedBars:
    r=_check(config,registration,approval,project_root,fixture=True)
    return _admit(config,r)

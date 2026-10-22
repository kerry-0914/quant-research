"""Exclusive full-calendar synthetic dataset publication. No real acquisition grant.

The byte/parser core can validate qualified hashes, but this orchestrator accepts
only explicitly invented catalogs and injected transports. No HTTP client or CLI.
"""
from dataclasses import dataclass
from pathlib import Path
import pandas as pd

from .access import DatasetSpec,validate_bars,_canonical_bytes,_manifest,QUALITY_CHECKS
from .development_sources import SyntheticSources,MONTHS,source_inventory,catalog_bytes,sha256,INVENTORY_SHA256
from .development_archive import acquire_bytes,validate_month,START,END,TOTAL_ROWS,SCHEMA_ID,ZIP_LIMIT,ROW_LIMIT,EXPANSION_RATIO_LIMIT,InjectedHttp
from quant_research.experiments.artifacts import RunWriter,canonical_json,verify_run,safe_root

SYNTHETIC_PATH=Path(".cache/research/task11g_synthetic")
SYNTHETIC_TIME="2000-01-01T00:00:00+00:00"

@dataclass(frozen=True)
class PublishedFixture:
    path: Path
    artifact_id: str
    row_count: int

def synthetic_root(project_root: Path) -> Path:
    project_root=safe_root(project_root)
    if any(p in ("data","mnt","Windows") for p in project_root.parts):
        raise PermissionError("Protected data/Windows roots are not synthetic output roots")
    return safe_root(project_root/SYNTHETIC_PATH)

def publish_fixture_dataset(sources: SyntheticSources,http: InjectedHttp | None=None, *,
                            project_root: Path,run_id: str | None=None) -> PublishedFixture:
    if type(sources) is not SyntheticSources or http is None:
        raise PermissionError("Synthetic catalog and explicit injected fixture transport required; real provisioning disabled")
    inventory=source_inventory(sources)  # reject missing/duplicate/reordered month before IO
    root=synthetic_root(project_root)/"datasets"
    config=dict(mode="synthetic_dataset_fixture",fixture_id=sources.fixture_id,
        task11f_inventory_sha256=INVENTORY_SHA256,source_catalog_sha256=sha256(catalog_bytes(sources)),
        period_start=START.isoformat(),period_end=END.isoformat(),schema_id=SCHEMA_ID,
        resource_bounds=dict(zip_bytes_per_month=ZIP_LIMIT,source_row_bytes=ROW_LIMIT,
                             maximum_expansion_ratio=EXPANSION_RATIO_LIMIT),
        actual_market_acquisition=False,permission_registered=False)
    writer=RunWriter.create(root,canonical_json(config),run_id=run_id)
    stage="source"
    try:
        frames=[]
        for source in sources.entries:
            stage="source_"+source.month
            raw=acquire_bytes(source,http)
            frame=validate_month(raw,source)
            writer.write("sources/"+source.filename,raw)
            frames.append(frame)
        stage="calendar"
        all_bars=pd.concat(frames,ignore_index=True)
        spec=DatasetSpec(START,END,"synthetic_fixture",sources.fixture_id,synthetic_fixture_id=sources.fixture_id)
        base=validate_bars(all_bars,spec)
        if len(base.frame)!=TOTAL_ROWS:raise ValueError("Full Development calendar required")
        payload=_canonical_bytes(base.frame)
        writer.write("canonical/ohlcv.csv",payload)
        writer.write("source_inventory.json",catalog_bytes(sources))
        stage="manifest"
        data_spec=DatasetSpec(START,END,"development_csv",sources.fixture_id,
            relative_path="canonical/ohlcv.csv",manifest_relative_path="canonical/manifest.json")
        reference=dict(kind="synthetic_fixture",fixture_id=sources.fixture_id,
            task11f_inventory_sha256=INVENTORY_SHA256,source_inventory_path="source_inventory.json",
            source_inventory_sha256=sha256(catalog_bytes(sources)),source_schema_id=SCHEMA_ID)
        manifest=dict(schema_version=1,artifact_id=sources.fixture_id,instrument=spec.instrument,
            market=spec.market,base_minutes=15,period_start=START.isoformat(),period_end=END.isoformat(),
            first_open=START.isoformat(),last_open=(END-pd.Timedelta(minutes=15)).isoformat(),
            row_count=TOTAL_ROWS,canonical_columns=list(base.frame.columns),relative_path=data_spec.relative_path,
            byte_count=len(payload),content_sha256=sha256(payload),canonical_values_sha256=sha256(payload),
            serialization_version="canonical-ohlcv-v1",utc_convention="UTC bar-open",
            completion_semantics="available_at=open+interval",permitted_period="development",
            quality_checks={k:True for k in QUALITY_CHECKS},upstream_reference=canonical_json(reference).decode().strip(),
            provisioning_method="Invented injected HTTP/ZIP fixture; strict timestamp-first parser; no repair",
            provisioning_version="task11g-synthetic-v1",provisioned_at=SYNTHETIC_TIME,
            provisioning_approval="Task 11G synthetic fixture only; NOT a historical owner grant")
        raw_manifest=canonical_json(manifest)
        if len(raw_manifest)>65536:raise ValueError("Manifest metadata bound")
        _manifest(raw_manifest,data_spec)
        writer.write(data_spec.manifest_relative_path,raw_manifest)
        stage="finalize"
        writer.finalize(dict(mode="synthetic_dataset_fixture",artifact_id=sources.fixture_id,
            row_count=TOTAL_ROWS,source_catalog_sha256=config["source_catalog_sha256"],
            actual_market_acquisition=False,permission_registered=False))
        verify_run(writer.path,approved_root=root)
        return PublishedFixture(writer.path,sources.fixture_id,TOTAL_ROWS)
    except BaseException as exc:
        if not (writer.path/"COMPLETED").exists():
            writer.fail(stage,type(exc).__name__,"Fixture publication rejected; remains unregistered")
        raise

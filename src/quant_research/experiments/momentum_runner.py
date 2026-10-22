"""Immutable research-only synthetic orchestration. No trading dependencies."""
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import io
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd

from quant_research.data.access import DataAccessPolicy, load_dataset
from quant_research.research.momentum_study import build_study, CELLS, H_GRID, horizon_metadata
from quant_research.research.inference import BootstrapSpec
from quant_research.research.momentum_inference import joint_bootstrap, JointInferenceError
from .artifacts import RunWriter, canonical_json, csv_bytes, gzip_bytes, safe_root, verify_run, _strict_json
from .momentum_config import MomentumResearchConfig


def project_directory() -> Path:
    return Path(__file__).resolve().parents[3]


def source_provenance() -> dict:
    root=project_directory()
    manifest=root/"docs/research/task7b2a_fingerprints.json"
    frozen=_strict_json(manifest.read_bytes())
    if frozen.get("algorithm")!="SHA-256" or len(frozen.get("files",{}))!=8:
        raise ValueError("Invalid frozen fingerprint manifest")
    for name,expected in frozen["files"].items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=expected:
            raise ValueError("Frozen fingerprint mismatch")
    paths=set(root.glob("src/**/*.py")) | set(root.glob("scripts/*.py"))
    paths.update(root/n for n in (*frozen["files"],"AGENTS.md","pyproject.toml",
        "docs/research/task7b2a_fingerprints.json","docs/research/task11a_4h_momentum_design.md"))
    if any(p.is_symlink() or not p.resolve().is_relative_to(root) for p in paths):
        raise PermissionError("Unsafe source provenance path")
    hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
    return dict(source_sha256=hashes,frozen_sha256=frozen["files"],git_sha=None,
        git_status="not queried; source hashes are authoritative",
        environment=dict(python=sys.version,executable=sys.executable,platform=platform.platform(),
            dependencies={n:importlib.metadata.version(n) for n in ("numpy","pandas","pytest")}))


def preflight_research(config: MomentumResearchConfig,policy: DataAccessPolicy | None) -> None:
    if not isinstance(config,MomentumResearchConfig):
        raise PermissionError("Validated synthetic-only research config required")
    config=MomentumResearchConfig(config.to_dict())
    if not isinstance(policy,DataAccessPolicy) or policy.mode!="synthetic" or not policy.read_allowed:
        raise PermissionError("Independent synthetic-only read grant required; historical grant denied")
    if policy.approved_spec!=config.dataset or policy.root is not None or policy.manifest_sha256 is not None:
        raise PermissionError("Exact synthetic study grant required; January smoke approval cannot be reused")


def _npy(values: np.ndarray) -> bytes:
    stream=io.BytesIO()
    np.save(stream,values,allow_pickle=False)
    return gzip_bytes(stream.getvalue())


@dataclass(frozen=True)
class ResearchRun:
    path: Path
    status: str
    scientific_artifacts: int


class ResearchFailure(RuntimeError):
    def __init__(self,path: Path,stage: str):
        self.path,self.stage=path,stage
        super().__init__("Synthetic research failed at "+stage+"; no trusted success: "+str(path))


def run_research(config: MomentumResearchConfig,policy: DataAccessPolicy, *,
                 project_root: Path | None=None,run_id: str | None=None) -> ResearchRun:
    preflight_research(config,policy)  # before output or dataset IO
    config=MomentumResearchConfig(config.to_dict())
    root=safe_root(project_root if project_root is not None else project_directory())
    provenance=source_provenance()
    writer=RunWriter.create(root/".cache/research/task11b",config.canonical_bytes,run_id=run_id)
    stage="data"
    try:
        base=load_dataset(config.dataset,policy)  # only copied invented memory, checked above
        stage="study"
        study=build_study(base)
        value=config.to_dict()
        writer.write("plan.md",(project_directory()/"docs/research/task11a_4h_momentum_design.md").read_bytes())
        writer.write("horizons.json",canonical_json([horizon_metadata(h) for h in H_GRID]))
        for n,signal in study.signals.items():
            writer.write("signals/N"+str(n)+".csv",csv_bytes(signal.frame))
        for (n,h),target in study.targets.items():
            writer.write(f"cells/N{n}_H{h}/targets.csv",csv_bytes(target.frame))
        for (sample,n,h),pairs in study.pairs.items():
            writer.write(f"cells/N{n}_H{h}/{sample}_pairs.csv.gz",gzip_bytes(csv_bytes(pairs)))
        for name,table in study.tables.items():
            writer.write("diagnostics/"+name+".csv.gz",gzip_bytes(csv_bytes(table)))
        writer.write("resampling_quality.json",canonical_json(study.quality))
        metadata=[]
        bands=[]
        if value["inference"]["enabled"]:
            times,x,y=study.panel()
            for length in value["inference"]["block_lengths"]:
                stage="bootstrap_L"+str(length)
                prefix="bootstrap/L"+str(length)+"/"
                try:
                    result=joint_bootstrap(times,x,y,BootstrapSpec(10000,20261015,length))
                except JointInferenceError as exc:
                    writer.write(prefix+"failure.json",canonical_json(exc.record()))
                    raise
                writer.write(prefix+"spearman_draws.csv.gz",gzip_bytes(csv_bytes(pd.DataFrame(result.draws,columns=[f"N{n}_H{h}" for n,h in CELLS]))))
                writer.write(prefix+"block_starts.npy.gz",_npy(result.starts))
                writer.write(prefix+"bands.csv",csv_bytes(result.bands))
                writer.write(prefix+"spread_intervals.csv",csv_bytes(result.spread_intervals))
                if result.spread_draws is not None:
                    writer.write(prefix+"spread_draws.npy.gz",_npy(result.spread_draws))
                writer.write(prefix+"metadata.json",canonical_json(result.metadata))
                metadata.append(result.metadata)
                bands.append(result.bands)
            flags=pd.DataFrame([dict(N=n,horizon_4h_bars=h,horizon_base_bars=16*h,
                horizon_minutes=240*h,
                positive_lower_bound_primary=bool(bands[0].iloc[j].positive_lower_bound),
                positive_lower_bound_all_fixed_lengths=all(bool(b.iloc[j].positive_lower_bound) for b in bands),
                interpretation="exploratory synthetic arithmetic; not validated inference or parameter selection")
                for j,(n,h) in enumerate(CELLS)])
            writer.write("bootstrap/fixed_length_comparison.csv",csv_bytes(flags))
        status="completed_with_spread_inference_failure" if any(m["spread_status"]["status"]=="failed" for m in metadata) else "completed"
        writer.write("inference_status.json",canonical_json(dict(
            enabled=value["inference"]["enabled"],status=status if metadata else "disabled",
            statistical_inference_validity="UNESTABLISHED",economic_alpha_validation="NOT PERFORMED",
            all_settings=metadata)))
        lines=["# Task 11B invented synthetic research","",
               "No historical observations, trading PnL or parameter selection.",
               "SOFTWARE ENGINEERING ACCEPTANCE: completed deterministic computation; see tests.",
               "STATISTICAL INFERENCE VALIDITY: UNESTABLISHED; no universal coverage claim.",
               "ECONOMIC ALPHA VALIDATION: NOT PERFORMED.",
               "Study status: "+status,"","N=(3,6,12,18,42); H_4H=(1,2,3,6,12); H_base=16*H_4H.",
               "Returns/spreads are gross price labels excluding funding/costs, not portfolio PnL."]
        writer.write("report.md",("\n".join(lines)+"\n").encode())
        provenance.update(schema_version=1,mode="synthetic",dataset=dict(source_identity=base.source_identity,
            artifact_id=base.spec.artifact_id,quality=base.quality,lineage=base.lineage,fixture=value["fixture"]),
            config_sha256=hashlib.sha256(config.canonical_bytes).hexdigest(),
            created_at=datetime.now(timezone.utc).isoformat())
        writer.write("provenance.json",canonical_json(provenance),scientific=False)
        writer.write("run_metadata.json",canonical_json(dict(run_id=writer.path.name,status=status)),scientific=False)
        stage="finalize"
        if source_provenance()["source_sha256"]!=provenance["source_sha256"]:
            raise ValueError("Source changed during synthetic research")
        writer.finalize(dict(mode="synthetic_research",status=status,source_identity=base.source_identity,
            config_sha256=provenance["config_sha256"]))
        verified=verify_run(writer.path,approved_root=root/".cache/research/task11b")
        return ResearchRun(writer.path,status,sum(d["scientific"] for d in verified.manifest["artifacts"].values()))
    except BaseException as exc:
        if not (writer.path/"COMPLETED").exists():
            writer.fail(stage,type(exc).__name__,"Research computation failed; historical access remains denied")
        if isinstance(exc,(KeyboardInterrupt,SystemExit)):raise
        raise ResearchFailure(writer.path,stage) from exc

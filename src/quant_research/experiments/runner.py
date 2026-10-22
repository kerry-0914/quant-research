"""Validated orchestration; open Development and explicit synthetic fixtures."""
from dataclasses import dataclass
import hashlib
import importlib.metadata
from pathlib import Path
import platform
import subprocess
import sys

import numpy as np
import pandas as pd

from quant_research.data.access import DataAccessPolicy, load_dataset
from quant_research.data.resampling import completed_bars
from quant_research.backtest.runner import BacktestSpec, FundingManifest, run_backtest
from quant_research.backtest.ledger import FundingEvent
from quant_research.analytics.performance import AnalyticsSpec, calendar_returns, performance_metrics, execution_metrics
from .config import ExperimentConfig, parse_config, build_alpha, build_strategy, OUTPUT_ROOT
from .artifacts import RunWriter, canonical_json, csv_bytes, gzip_bytes, safe_root, verify_run
from .reporting import build_dashboard_payload, render_dashboard, DEFERRED
from .development import validate_development_policy


def project_directory() -> Path:
    return Path(__file__).resolve().parents[3]


def preflight(config: ExperimentConfig, policy: DataAccessPolicy | None=None, *,
              mode: str | None=None, project_root: Path | None=None) -> dict:
    """No dataset open; Development is open; explicit legacy policies remain checked."""
    if not isinstance(config,ExperimentConfig): raise ValueError("Validated ExperimentConfig required")
    config=parse_config(config.canonical_bytes) # defensive revalidation
    if mode is not None and mode!=config.mode: raise PermissionError("CLI/config mode disagreement")
    root=safe_root(project_root if project_root is not None else project_directory())
    safe_root(root/OUTPUT_ROOT)
    if config.mode=="development":
        if policy is None:
            return dict(status="ready",reason=None)
        try:
            validate_development_policy(config,policy,project_root=root)
        except (ValueError,OSError) as exc:
            return dict(status="blocked",reason=str(exc))
        return dict(status="ready",reason=None)
    if policy is None or not isinstance(policy,DataAccessPolicy) or not policy.read_allowed or policy.mode!=config.mode or policy.approved_spec!=config.dataset:
        raise PermissionError("Independent exact synthetic fixture approval required before data access")
    return dict(status="ready",reason=None)


def synthetic_policy(config: ExperimentConfig) -> DataAccessPolicy:
    """Application-owned named fixture; no historical fallback or arbitrary generator."""
    if not isinstance(config,ExperimentConfig) or config.mode!="synthetic" or config.dataset.synthetic_fixture_id!="close_sma96_v1":
        raise PermissionError("Only the named invented fixture is supported by the CLI")
    d=config.dataset
    n=int((d.end_exclusive-d.start_inclusive)/pd.Timedelta(minutes=15))
    if not 2<=n<=4096: raise ValueError("Named fixture supports 2..4096 base bars")
    t=np.arange(n,dtype=float)
    close=100.+.04*t+2.*np.sin(t/18.)
    opening=np.r_[100.,close[:-1]]+.03*np.cos(t/8.)
    rng=np.random.default_rng(config.to_dict()["seed"])
    frame=pd.DataFrame(dict(timestamp=pd.date_range(d.start_inclusive,periods=n,freq="15min"),
        open=opening,high=np.maximum(opening,close)+1.,low=np.minimum(opening,close)-1.,
        close=close,volume=100.+rng.integers(0,10,size=n)))
    return DataAccessPolicy("synthetic",d,read_allowed=True,synthetic_frame=frame)


def _source_provenance() -> dict:
    root=project_directory()
    paths=sorted((root/"src").rglob("*.py"))
    paths.extend(root/n for n in ("scripts/run_experiment.py","pyproject.toml","AGENTS.md"))
    frozen_path=root/"docs/research/task7b2a_fingerprints.json"
    from .config import strict_json
    frozen_raw=frozen_path.read_bytes()
    frozen=strict_json(frozen_raw)
    if frozen.get("algorithm")!="SHA-256" or len(frozen.get("files",{}))!=8:
        raise ValueError("Invalid frozen source manifest")
    for name,expected in frozen["files"].items():
        path=root/name
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise PermissionError("Frozen source path escaped repository")
        if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise ValueError("Frozen source mismatch; execution prohibited")
        if path not in paths: paths.append(path)
    paths.append(frozen_path)
    hashes={}
    for path in sorted(paths):
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise PermissionError("Source provenance path escaped repository")
        hashes[str(path.relative_to(root))]=hashlib.sha256(path.read_bytes()).hexdigest()
    git_sha,git_reason=None,"Git metadata unavailable"
    if (root/".git").exists():
        try:
            process=subprocess.run(["git","-C",str(root),"rev-parse","--verify","HEAD"],
                                   capture_output=True,text=True,timeout=3,check=False)
            value=process.stdout.strip()
            if process.returncode==0 and len(value) in (40,64) and all(c in "0123456789abcdef" for c in value):
                git_sha,git_reason=value,None
        except (OSError,subprocess.TimeoutExpired): pass
    versions={}
    for package in ("numpy","pandas","pytest","plotly"):
        try: versions[package]=importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError: versions[package]=None
    return dict(source_sha256=hashes,git_sha=git_sha,git_unavailable_reason=git_reason,
                environment=dict(python=sys.version,executable=sys.executable,platform=platform.platform(),
                                 dependencies=versions))


@dataclass(frozen=True)
class ExperimentRun:
    path: Path
    status: str
    reporting_status: str
    config_sha256: str


class ExperimentFailure(RuntimeError):
    def __init__(self,stage: str,path: Path):
        self.stage,self.path=stage,path
        super().__init__(f"Experiment failed at {stage}; failure record: {path}")


def _funding_preflight(config,events,manifest):
    value=config.to_dict()
    if value["funding_mode"]=="excluded":
        if events not in (None,() ) or manifest is not None: raise ValueError("Excluded funding rejects inputs")
        return
    if not isinstance(events,tuple) or not all(isinstance(e,FundingEvent) for e in events):
        raise ValueError("Provided funding requires an explicit immutable schedule")
    if manifest is not None and not isinstance(manifest,FundingManifest): raise ValueError("Invalid funding manifest")
    seen,previous=set(),None
    for event in events:
        t=pd.Timestamp(event.timestamp)
        if str(t.tz)!="UTC" or pd.isna(t) or t!=t.floor("15min") or not config.dataset.start_inclusive<=t<config.dataset.end_exclusive:
            raise ValueError("Funding lies outside permitted open grid")
        if event.event_id in seen or (previous is not None and t<previous): raise ValueError("Invalid funding order/IDs")
        seen.add(event.event_id)
        previous=t


def run_experiment(config: ExperimentConfig, policy: DataAccessPolicy | None=None, *,
                   project_root: Path | None=None, mode: str | None=None, run_id: str | None=None,
                   funding_events: tuple[FundingEvent,...] | None=None,
                   funding_manifest: FundingManifest | None=None) -> ExperimentRun:
    """Granted experiment orchestration. Failures publish no trusted success marker."""
    check=preflight(config,policy,mode=mode,project_root=project_root)
    if check["status"]!="ready": raise PermissionError(check["reason"])
    config=parse_config(config.canonical_bytes)
    _funding_preflight(config,funding_events,funding_manifest)
    root=safe_root(project_root if project_root is not None else project_directory())
    value=config.to_dict()
    config_hash=hashlib.sha256(config.canonical_bytes).hexdigest()
    writer=RunWriter.create(root/OUTPUT_ROOT,config.canonical_bytes,run_id=run_id)
    stage="provenance"
    provenance,base,results=None,None,{}
    try:
        provenance=_source_provenance()
        stage="data"
        base=(load_dataset(config.dataset, root=root/"data") if config.mode=="development" and policy is None
              else load_dataset(config.dataset,policy))
        stage="alpha"
        signals=build_alpha(config).compute(completed_bars(base,value["alpha"]["signal_minutes"],config.dataset.end_exclusive))
        writer.write("signals.csv",csv_bytes(signals.frame))
        results,metrics={},{}
        for scenario in value["cost_scenarios"]:
            ident=scenario["id"]
            stage="scenario:"+ident
            spec=BacktestSpec(value["initial_equity"],scenario["fee_rate"],scenario["slippage_bps"],
                signal_minutes=value["alpha"]["signal_minutes"],rebalance_minutes=value["strategy"]["rebalance_minutes"],
                funding_mode=value["funding_mode"],terminal_policy=value["terminal_policy"],
                fill_policy=value["fill_policy"],risk_policy=value["risk_policy"],funding_manifest=funding_manifest)
            result=run_backtest(base,signals,build_strategy(config),spec,funding_events)
            results[ident]=result
            analytics=AnalyticsSpec(spec.initial_equity,config.dataset.start_inclusive,config.dataset.end_exclusive,
                                    funding_label=result.metadata["funding_label"])
            metric=dict(performance=performance_metrics(result.ledger,analytics),
                        execution=execution_metrics(result.ledger,analytics),scenario=result.metadata|scenario)
            metrics[ident]=metric
            prefix="scenarios/"+ident+"/"
            for name in ("decisions","orders","fills","funding"):
                writer.write(prefix+name+".csv",csv_bytes(getattr(result,name)))
            writer.write(prefix+"ledger.csv.gz",gzip_bytes(csv_bytes(result.ledger)))
            for name,frequency in (("daily","day"),("monthly","month"),("annual","year")):
                writer.write(prefix+name+".csv",csv_bytes(calendar_returns(result.ledger,analytics,frequency)))
            writer.write(prefix+"metrics.json",canonical_json(metric))
            writer.write(prefix+"reconciliation.json",canonical_json(result.audits))
        # Label/inference branch starts only AFTER all engine runs complete.
        if value["research"]["enabled"]:
            stage="research"
            from quant_research.research.evaluation import NextOpenCloseTarget,Regime,evaluate
            from quant_research.research.inference import BootstrapSpec,bootstrap_correlations
            research=value["research"]
            target=NextOpenCloseTarget(research["target"]["H"]).compute(base,signals)
            groups=tuple(Regime(g["name"],pd.Timestamp(g["start_inclusive"]),pd.Timestamp(g["end_exclusive"])) for g in research["groups"])
            evaluation=evaluate(signals,target,groups)
            writer.write("research/targets.csv",csv_bytes(target.frame))
            writer.write("research/pairs.csv",csv_bytes(evaluation.pairs))
            writer.write("research/diagnostics.csv",csv_bytes(evaluation.diagnostics))
            if research["inference"] is not None:
                inference=bootstrap_correlations(evaluation.pairs[["timestamp","alpha","target"]],BootstrapSpec(**research["inference"]))
                writer.write("research/bootstrap_draws.csv",csv_bytes(pd.DataFrame(inference.draws,columns=["pearson","spearman"])))
                writer.write("research/bootstrap_intervals.csv",csv_bytes(inference.intervals))
                writer.write("research/inference.json",canonical_json(dict(spec=research["inference"],draw_count=inference.draw_count,
                    invalid_draw_count=inference.invalid_draw_count,invalid_reason=inference.invalid_reason,
                    ci_type=inference.ci_type,conditional_scope=inference.conditional_scope)))
        stage="reporting"
        payload=build_dashboard_payload(results)
        writer.write("dashboard_payload.json",canonical_json(payload))
        report=render_dashboard(payload) if value["reporting"]["html"] else None
        report_status=report.status if report is not None else "disabled"
        reporting=dict(status=report_status,reason=report.reason if report is not None else "HTML report disabled by configuration",
                       dependency_version=report.dependency_version if report is not None else None,deferred_metrics=DEFERRED)
        writer.write("reporting.json",canonical_json(reporting))
        if report is not None and report.html is not None: writer.write("report.html",report.html.encode())
        lines=["# "+config.experiment_id,"",("Invented synthetic engineering run; no economic viability claim." if config.mode=="synthetic" else "Authorized January Development engineering smoke; no economic alpha validation claim." if policy is not None
               else "Development-only research run; no OOS validation claim."),"",
               "Funding: "+next(iter(results.values())).metadata["funding_label"],
               "HTML reporting: "+report_status+"; "+str(reporting["reason"]),"",
               "| Scenario | Status | Final equity | Net PnL | Total Return | Fees | Slippage |",
               "| --- | --- | --- | --- | --- | --- | --- |"]
        for ident,m in metrics.items():
            p=m["performance"]
            ret=format(p["total_return"],".17g") if p["total_return"] is not None else p["total_return_status"]
            lines.append("| "+" | ".join([ident,m["scenario"]["status"],format(p["final_equity"],".17g"),
                         format(p["net_pnl"],".17g"),ret,format(p["fees"],".17g"),format(p["slippage"],".17g")])+" |")
        lines.extend(["","Same-path gross adds fees/slippage to the actual path and includes supplied funding; it is not a zero-cost replay.","",
                      *[k+": "+v for k,v in DEFERRED.items()]])
        writer.write("report.md",("\n".join(lines)+"\n").encode())
        provenance.update(schema_version=1,config_sha256=config_hash,mode=config.mode,
            dataset=dict(spec=value["dataset"],source_identity=base.source_identity,lineage=base.lineage,quality=base.quality,
                         fixture_seed=value["seed"] if config.mode=="synthetic" else None,approved_manifest_sha256=policy.manifest_sha256 if policy is not None else None),
            alpha=value["alpha"],strategy=value["strategy"],cost_scenarios=value["cost_scenarios"],
            funding_mode=value["funding_mode"],funding_schedule_sha256=next(iter(results.values())).metadata["funding_events_sha256"])
        writer.write("provenance.json",canonical_json(provenance),scientific=False)
        status="completed_with_account_halt" if any(r.metadata["runner_halted"] for r in results.values()) else "completed"
        writer.write("run_metadata.json",canonical_json(dict(schema_version=1,run_id=writer.path.name,
                     status="computed",planned_completion_status=status,scenarios={k:r.metadata["status"] for k,r in results.items()},reporting_status=report_status)),scientific=False)
        stage="finalize"
        if _source_provenance()["source_sha256"]!=provenance["source_sha256"]:
            raise ValueError("Source code changed during experiment")
        writer.finalize(dict(config_sha256=config_hash,source_identity=base.source_identity,mode=config.mode,status=status))
        return ExperimentRun(writer.path,status,report_status,config_hash)
    except BaseException as exc:
        # No market values or arbitrary exception text copied into failure artifacts.
        if not (writer.path/"provenance.json").exists():
            failed_provenance=provenance if provenance is not None else dict(
                source_sha256=None,source_status="unavailable: provenance stage failed",git_sha=None,
                git_unavailable_reason="Provenance stage failed",
                environment=dict(python=sys.version,executable=sys.executable,platform=platform.platform()))
            failed_provenance.update(schema_version=1,config_sha256=config_hash,mode=config.mode,
                dataset=dict(spec=value["dataset"],source_identity=base.source_identity if base is not None else None,
                             status="validated" if base is not None else "unavailable: data stage not completed"),
                alpha=value["alpha"],strategy=value["strategy"],cost_scenarios=value["cost_scenarios"],
                funding_mode=value["funding_mode"])
            writer.write("provenance.json",canonical_json(failed_provenance),scientific=False)
        if not (writer.path/"run_metadata.json").exists():
            writer.write("run_metadata.json",canonical_json(dict(schema_version=1,run_id=writer.path.name,
                         status="failed",stage=stage,completed_scenarios=list(results))),scientific=False)
        writer.fail(stage,type(exc).__name__,"Stage failed; no successful experiment was published")
        if isinstance(exc,(KeyboardInterrupt,SystemExit)): raise
        raise ExperimentFailure(stage,writer.path) from exc

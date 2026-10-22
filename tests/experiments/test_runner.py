"""Synthetic end-to-end artifact contracts, approval gates and determinism."""
from pathlib import Path
import gzip
import json

import pandas as pd
import pytest

from quant_research.experiments.config import parse_config
from quant_research.experiments.artifacts import verify_run
from quant_research.experiments.runner import preflight,run_experiment,synthetic_policy,ExperimentFailure
from quant_research.data.access import DataAccessPolicy


def verified(result,root):
    return verify_run(result.path,approved_root=root/".cache/experiments")


def test_four_scenarios_complete_artifact_layout_and_deterministic_science(config,policy,tmp_path):
    a=run_experiment(config,policy,project_root=tmp_path,run_id="first")
    b=run_experiment(config,policy,project_root=tmp_path,run_id="second")
    assert a.status==b.status=="completed" and a.path!=b.path
    av,bv=verified(a,tmp_path),verified(b,tmp_path)
    names=["primary","zero_cost","fee_only","higher_slip"]
    for scenario in names:
        for artifact in ("decisions.csv","orders.csv","fills.csv","funding.csv","ledger.csv.gz","daily.csv",
                         "monthly.csv","annual.csv","metrics.json","reconciliation.json"):
            assert "scenarios/"+scenario+"/"+artifact in av.artifacts
        metric=json.loads(av.artifacts["scenarios/"+scenario+"/metrics.json"])
        assert metric["scenario"]["funding_label"]=="trading-cost-adjusted, excluding funding"
        assert json.loads(av.artifacts["scenarios/"+scenario+"/reconciliation.json"])["status"]=="passed"
        ledger=gzip.decompress(av.artifacts["scenarios/"+scenario+"/ledger.csv.gz"])
        assert ledger.count(b"\n")==289
    for name,descriptor in av.manifest["artifacts"].items():
        if descriptor["scientific"]: assert av.artifacts[name]==bv.artifacts[name],name
    assert av.artifacts["run_metadata.json"]!=bv.artifacts["run_metadata.json"]
    provenance=json.loads(av.artifacts["provenance.json"])
    assert provenance["source_sha256"] and provenance["dataset"]["source_identity"]
    assert "git_sha" in provenance and "dependencies" in provenance["environment"]


@pytest.mark.parametrize("case",["missing","denied","mismatch","mode"])
def test_approval_and_mode_fail_before_dataset_and_output_IO(config,policy,tmp_path,monkeypatch,case):
    import quant_research.experiments.runner as runner
    def denied(*a,**k): raise AssertionError("Dataset open attempted")
    monkeypatch.setattr(runner,"load_dataset",denied)
    supplied=policy
    mode=None
    if case=="missing": supplied=None
    elif case=="denied": supplied=DataAccessPolicy("synthetic",config.dataset,synthetic_frame=policy.synthetic_frame)
    elif case=="mismatch":
        value=config.to_dict()
        value["dataset"]["artifact_id"]="other"
        config=parse_config(value)
    elif case=="mode": mode="development"
    with pytest.raises(PermissionError):
        run_experiment(config,supplied,project_root=tmp_path,mode=mode)
    assert not (tmp_path/".cache").exists()


def test_development_precheck_is_open_without_market_io(config,tmp_path,monkeypatch):
    import quant_research.experiments.runner as runner
    root=Path(__file__).resolve().parents[2]
    development=parse_config((root/"configs/acceptance/close_sma96_sign_development.json").read_bytes())
    def denied(*a,**k): raise AssertionError("Historical access/execution attempted")
    monkeypatch.setattr(runner,"load_dataset",denied)
    monkeypatch.setattr(runner,"run_backtest",denied)
    assert preflight(development,project_root=tmp_path)["status"]=="ready"
    assert not (tmp_path/".cache").exists()


@pytest.mark.parametrize("stage",["data","alpha","backtest","reporting"])
def test_failures_publish_FAILED_without_COMPLETED(config,policy,tmp_path,monkeypatch,stage):
    import quant_research.experiments.runner as runner
    def fail(*args,**kwargs): raise ValueError("Sensitive market values must not be copied")
    if stage=="data": monkeypatch.setattr(runner,"load_dataset",fail)
    elif stage=="alpha": monkeypatch.setattr(runner,"build_alpha",fail)
    elif stage=="backtest": monkeypatch.setattr(runner,"run_backtest",fail)
    elif stage=="reporting": monkeypatch.setattr(runner,"build_dashboard_payload",fail)
    with pytest.raises(ExperimentFailure) as error: run_experiment(config,policy,project_root=tmp_path,run_id="failed")
    path=error.value.path
    assert (path/"FAILED.json").exists() and not (path/"COMPLETED").exists()
    failure=json.loads((path/"FAILED.json").read_bytes())
    assert "Sensitive" not in json.dumps(failure)
    with pytest.raises(ValueError): verify_run(path,approved_root=tmp_path/".cache/experiments")


def test_interrupt_records_failure(config,policy,tmp_path,monkeypatch):
    import quant_research.experiments.runner as runner
    def interrupted(*a,**k): raise KeyboardInterrupt
    monkeypatch.setattr(runner,"load_dataset",interrupted)
    with pytest.raises(KeyboardInterrupt): run_experiment(config,policy,project_root=tmp_path,run_id="interrupted")
    assert (tmp_path/".cache/experiments/interrupted/FAILED.json").exists()
    assert not (tmp_path/".cache/experiments/interrupted/COMPLETED").exists()


@pytest.mark.parametrize("alpha,params",[("close_sma",{"window":96}),("rolling_reversal",{"N":2,"W":5})])
def test_independent_registered_alphas_keep_strategy_selection(config_value,tmp_path,alpha,params):
    config_value["alpha"].update(id=alpha,parameters=params)
    config_value["reporting"]["html"]=False
    config=parse_config(config_value)
    result=run_experiment(config,synthetic_policy(config),project_root=tmp_path)
    saved=json.loads(verified(result,tmp_path).artifacts["config.json"])
    assert saved["strategy"]["id"]=="sign"
    assert saved["alpha"]["id"]==alpha


def test_reporting_toggle_leaves_scientific_engine_and_metric_outputs_unchanged(config_value,tmp_path):
    config_value["reporting"]["html"]=False
    off=parse_config(config_value)
    a=run_experiment(off,synthetic_policy(off),project_root=tmp_path,run_id="off")
    config_value["reporting"]["html"]=True
    on=parse_config(config_value)
    b=run_experiment(on,synthetic_policy(on),project_root=tmp_path,run_id="on")
    av,bv=verified(a,tmp_path),verified(b,tmp_path)
    for name in av.artifacts:
        if name.startswith("scenarios/") or name=="signals.csv":
            assert av.artifacts[name]==bv.artifacts[name],name


def test_research_is_separate_and_explicit(config_value,tmp_path):
    config_value["reporting"]["html"]=False
    config_value["research"]={"enabled":True,"target":{"id":"next_open_close","H":2},"groups":[],"inference":None}
    config=parse_config(config_value)
    a=run_experiment(config,synthetic_policy(config),project_root=tmp_path,run_id="research")
    av=verified(a,tmp_path)
    assert "research/targets.csv" in av.artifacts and "research/diagnostics.csv" in av.artifacts
    config_value["research"]={"enabled":False,"target":None,"groups":[],"inference":None}
    off=parse_config(config_value)
    b=run_experiment(off,synthetic_policy(off),project_root=tmp_path,run_id="no_research")
    bv=verified(b,tmp_path)
    for name in bv.artifacts:
        if name.startswith("scenarios/"): assert av.artifacts[name]==bv.artifacts[name]


def test_unsafe_output_symlink_fails_before_dataset(config,policy,tmp_path,monkeypatch):
    import quant_research.experiments.runner as runner
    external=tmp_path/"outside"
    external.mkdir()
    (tmp_path/".cache").symlink_to(external,target_is_directory=True)
    def denied(*a,**k): raise AssertionError("Dataset opened")
    monkeypatch.setattr(runner,"load_dataset",denied)
    with pytest.raises(PermissionError): run_experiment(config,policy,project_root=tmp_path)
    assert not list(external.iterdir())


def test_failure_retains_available_provenance_and_metadata(config,policy,tmp_path,monkeypatch):
    import quant_research.experiments.runner as runner
    def fail(*a,**k): raise ValueError("data failure")
    monkeypatch.setattr(runner,"load_dataset",fail)
    with pytest.raises(ExperimentFailure) as error: run_experiment(config,policy,project_root=tmp_path,run_id="metadata_failure")
    path=error.value.path
    provenance=json.loads((path/"provenance.json").read_bytes())
    metadata=json.loads((path/"run_metadata.json").read_bytes())
    assert provenance["source_sha256"] and provenance["dataset"]["source_identity"] is None
    assert metadata["status"]=="failed" and metadata["stage"]=="data"


def test_frozen_provenance_gate_denies_before_dataset(config,policy,tmp_path,monkeypatch):
    import quant_research.experiments.runner as runner
    def source_failure(): raise ValueError("frozen mismatch")
    def data_denied(*a,**k): raise AssertionError("Dataset opened despite frozen mismatch")
    monkeypatch.setattr(runner,"_source_provenance",source_failure)
    monkeypatch.setattr(runner,"load_dataset",data_denied)
    with pytest.raises(ExperimentFailure) as error: run_experiment(config,policy,project_root=tmp_path)
    assert error.value.stage=="provenance"
    assert (error.value.path/"FAILED.json").exists()


def test_source_change_before_finalization_never_publishes_success(config,policy,tmp_path,monkeypatch):
    import quant_research.experiments.runner as runner
    original=runner._source_provenance
    calls=[]
    def changed():
        value=original()
        calls.append(1)
        if len(calls)>1: value["source_sha256"]["synthetic-change.py"]="not-an-actual-source-edit"
        return value
    monkeypatch.setattr(runner,"_source_provenance",changed)
    with pytest.raises(ExperimentFailure) as error: run_experiment(config,policy,project_root=tmp_path)
    assert error.value.stage=="finalize"
    assert not (error.value.path/"COMPLETED").exists()
    assert (error.value.path/"FAILED.json").exists()


def test_explicit_research_bootstrap_outputs(config_value,tmp_path):
    config_value["reporting"]["html"]=False
    config_value["research"]={"enabled":True,"target":{"id":"next_open_close","H":2},"groups":[],
        "inference":{"B":3,"seed":123,"block_length":10,"block_semantics":"noncircular_truncate_final",
                     "percentile_method":"linear","confidence_level":.95}}
    config=parse_config(config_value)
    result=run_experiment(config,synthetic_policy(config),project_root=tmp_path)
    artifacts=verified(result,tmp_path).artifacts
    assert "research/bootstrap_draws.csv" in artifacts and "research/bootstrap_intervals.csv" in artifacts
    assert json.loads(artifacts["research/inference.json"])["draw_count"]==3


def test_replacing_strategy_factory_does_not_require_alpha_or_engine_changes(config,policy,tmp_path,monkeypatch):
    import quant_research.experiments.runner as runner
    from quant_research.strategies.base import StrategyDecision
    class Flat:
        def initialize(self): return ()
        def on_rebalance(self,c,state):
            return StrategyDecision("target_weight",0.,c.decision_at,None,"test-only flat"),state
    monkeypatch.setattr(runner,"build_strategy",lambda c:Flat())
    result=run_experiment(config,policy,project_root=tmp_path)
    artifact=verified(result,tmp_path).artifacts
    for name in ("primary","zero_cost","fee_only","higher_slip"):
        metric=json.loads(artifact["scenarios/"+name+"/metrics.json"])
        assert metric["execution"]["nonzero_fills"]==0
        assert metric["performance"]["final_equity"]==100000


def test_provided_funding_missing_schedule_denied_before_IO(config_value,tmp_path,monkeypatch):
    import quant_research.experiments.runner as runner
    config_value["funding_mode"]="provided"
    config=parse_config(config_value)
    def denied(*a,**k): raise AssertionError("Dataset opened")
    monkeypatch.setattr(runner,"load_dataset",denied)
    with pytest.raises(ValueError): run_experiment(config,synthetic_policy(config),project_root=tmp_path)
    assert not (tmp_path/".cache").exists()

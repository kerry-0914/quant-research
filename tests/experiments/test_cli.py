"""Explicit CLI modes, safe config paths and return codes."""
import importlib.util
from pathlib import Path
import json

import pytest


@pytest.fixture
def cli():
    root=Path(__file__).resolve().parents[2]
    spec=importlib.util.spec_from_file_location("task10f_cli",root/"scripts/run_experiment.py")
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_config(tmp_path,value):
    path=tmp_path/"configs/input.json"
    path.parent.mkdir()
    path.write_text(json.dumps(value))
    return "configs/input.json"


@pytest.mark.parametrize("args",[[],["--config","configs/input.json"],["--config","configs/input.json","--mode","final_oos"],
                                ["--config","configs/input.json","--mode","synthetic","--unlock-oos"]])
def test_argparse_rejects_invalid_arguments(cli,args):
    with pytest.raises(SystemExit) as error: cli.main(args)
    assert error.value.code==2


def test_validate_only_has_no_dataset_execution(cli,config_value,tmp_path,monkeypatch,capsys):
    path=write_config(tmp_path,config_value)
    def denied(*a,**k): raise AssertionError("Execution attempted")
    monkeypatch.setattr(cli,"run_experiment",denied)
    assert cli.main(["--config",path,"--mode","synthetic","--validate-only"],project_root=tmp_path)==0
    assert "VALID" in capsys.readouterr().out
    assert not (tmp_path/".cache").exists()


def test_mode_disagreement_and_bad_schema_return_two(cli,config_value,tmp_path):
    path=write_config(tmp_path,config_value)
    assert cli.main(["--config",path,"--mode","development"],project_root=tmp_path)==2
    config_value["unknown"]=0
    (tmp_path/path).write_text(json.dumps(config_value))
    assert cli.main(["--config",path,"--mode","synthetic"],project_root=tmp_path)==2


def test_development_validate_only_is_open_without_data_read(cli,tmp_path,capsys,monkeypatch):
    root=Path(__file__).resolve().parents[2]
    value=json.loads((root/"configs/acceptance/close_sma96_sign_development.json").read_text())
    path=write_config(tmp_path,value)
    def denied(*a,**k): raise AssertionError("Historical execution attempted")
    monkeypatch.setattr(cli,"run_experiment",denied)
    assert cli.main(["--config",path,"--mode","development","--validate-only"],project_root=tmp_path)==0
    assert "VALID" in capsys.readouterr().out
    assert not (tmp_path/".cache").exists()


def test_synthetic_cli_creates_one_run(cli,config_value,tmp_path,capsys):
    path=write_config(tmp_path,config_value)
    assert cli.main(["--config",path,"--mode","synthetic"],project_root=tmp_path)==0
    out=capsys.readouterr().out
    assert "COMPLETED" in out and "HTML reporting" in out
    runs=list((tmp_path/".cache/experiments").iterdir())
    assert len(runs)==1 and (runs[0]/"COMPLETED").exists()


@pytest.mark.parametrize("path",["../market.csv","data/market.csv","/tmp/unapproved.json","configs/../other.json"])
def test_config_path_cannot_read_market_or_other_artifacts(cli,tmp_path,path):
    assert cli.main(["--config",path,"--mode","synthetic"],project_root=tmp_path)==2


def test_config_symlink_is_denied(cli,config_value,tmp_path):
    external=tmp_path/"external.json"
    external.write_text(json.dumps(config_value))
    folder=tmp_path/"configs"
    folder.mkdir()
    (folder/"input.json").symlink_to(external)
    assert cli.main(["--config","configs/input.json","--mode","synthetic"],project_root=tmp_path)==2


def test_validate_only_rejects_output_symlinks(cli,config_value,tmp_path):
    path=write_config(tmp_path,config_value)
    other=tmp_path/"outside"
    other.mkdir()
    (tmp_path/".cache").symlink_to(other,target_is_directory=True)
    assert cli.main(["--config",path,"--mode","synthetic","--validate-only"],project_root=tmp_path)==2
    assert not list(other.iterdir())


def test_runtime_failure_exit_one(cli,config_value,tmp_path,monkeypatch):
    from quant_research.experiments.runner import ExperimentFailure
    path=write_config(tmp_path,config_value)
    def fail(*a,**k): raise ExperimentFailure("data",tmp_path/"failed")
    monkeypatch.setattr(cli,"run_experiment",fail)
    assert cli.main(["--config",path,"--mode","synthetic"],project_root=tmp_path)==1

def test_special_config_file_returns_denied_without_reading(cli,tmp_path):
    import os
    folder=tmp_path/"configs"
    folder.mkdir()
    os.mkfifo(folder/"input.json")
    assert cli.main(["--config","configs/input.json","--mode","synthetic"],project_root=tmp_path)==2

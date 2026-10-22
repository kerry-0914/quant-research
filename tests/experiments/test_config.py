"""Strict finite schemas and independent fixed implementation selection."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
import json
from pathlib import Path

import pytest
from quant_research.experiments.config import parse_config,build_alpha,build_strategy


def test_canonical_configuration_ownership_and_factories(config_value):
    original=deepcopy(config_value)
    config=parse_config(config_value)
    config_value["alpha"]["parameters"]["window"]=1
    assert config.to_dict()["alpha"]["parameters"]=={"window":96}
    assert parse_config(config.canonical_bytes).canonical_bytes==config.canonical_bytes
    result=config.to_dict()
    result["strategy"]["id"]="bad"
    assert config.to_dict()["strategy"]["id"]=="sign"
    with pytest.raises(FrozenInstanceError): config.dataset=None
    assert build_alpha(config).spec.alpha_id=="close_sma"
    assert type(build_strategy(config)).__name__=="SignStrategy"


@pytest.mark.parametrize("alpha,params",[("close_sma",{"window":96}),("rolling_reversal",{"N":2,"W":5})])
@pytest.mark.parametrize("signal,rebalance",[(15,15),(60,15),(15,60),(240,1440)])
def test_independent_alpha_strategy_and_schedules(config_value,alpha,params,signal,rebalance):
    config_value["alpha"].update(id=alpha,parameters=params,signal_minutes=signal)
    config_value["strategy"]["rebalance_minutes"]=rebalance
    config=parse_config(config_value)
    assert build_alpha(config).spec.signal_minutes==signal
    assert type(build_strategy(config)).__name__=="SignStrategy"


@pytest.mark.parametrize("section",["root","dataset","alpha","strategy","scenario","research","reporting"])
def test_unknown_fields_denied(config_value,section):
    obj={"root":config_value,"dataset":config_value["dataset"],"alpha":config_value["alpha"],
         "strategy":config_value["strategy"],"scenario":config_value["cost_scenarios"][0],
         "research":config_value["research"],"reporting":config_value["reporting"]}[section]
    obj["unexpected"]=True
    with pytest.raises(ValueError): parse_config(config_value)


@pytest.mark.parametrize("field,value",[
    ("schema_version",True),("schema_version",2),("initial_equity",0),("initial_equity",True),
    ("seed",-1),("seed",True),("mode","final_oos"),("output_root","../escape"),("output_root","/tmp"),
    ("output_root",".cache/experiments/../other"),("fill_policy","synthetic_fractions"),
    ("funding_mode","automatic"),("terminal_policy","next_period"),("risk_policy","stop_loss")])
def test_invalid_root_fields(config_value,field,value):
    config_value[field]=value
    with pytest.raises((ValueError,PermissionError)): parse_config(config_value)


@pytest.mark.parametrize("case",["alpha","strategy","alpha_version","strategy_version","window","params","signal","rebalance",
                               "bool_fee","negative_fee","slip","empty_scenarios","duplicate_scenarios","nan","grid","report_bool"])
def test_invalid_implementation_and_cost_inputs(config_value,case):
    if case=="alpha": config_value["alpha"]["id"]="os.system"
    elif case=="strategy": config_value["strategy"]["id"]="custom"
    elif case=="alpha_version": config_value["alpha"]["version"]="2"
    elif case=="strategy_version": config_value["strategy"]["version"]="2"
    elif case=="window": config_value["alpha"]["parameters"]["window"]=95
    elif case=="params": config_value["strategy"]["parameters"]={"threshold":0}
    elif case=="signal": config_value["alpha"]["signal_minutes"]=75
    elif case=="rebalance": config_value["strategy"]["rebalance_minutes"]=True
    elif case=="bool_fee": config_value["cost_scenarios"][0]["fee_rate"]=True
    elif case=="negative_fee": config_value["cost_scenarios"][0]["fee_rate"]=-1
    elif case=="slip": config_value["cost_scenarios"][0]["slippage_bps"]=10000
    elif case=="empty_scenarios": config_value["cost_scenarios"]=[]
    elif case=="duplicate_scenarios": config_value["cost_scenarios"].append(config_value["cost_scenarios"][0])
    elif case=="nan": config_value["initial_equity"]=float("nan")
    elif case=="grid": config_value["dataset"]["start_inclusive"]="2020-01-01T00:01:00Z"
    elif case=="report_bool": config_value["reporting"]["html"]=1
    with pytest.raises((ValueError,PermissionError)): parse_config(config_value)


@pytest.mark.parametrize("text",['{"schema_version":1,"schema_version":1}', '{"x":NaN}', '{"x":Infinity}',"not json"])
def test_duplicate_nonfinite_and_bad_JSON(text):
    with pytest.raises(ValueError): parse_config(text)


@pytest.mark.parametrize("start,end",[("2025-01-01T00:00:00Z","2025-02-01T00:00:00Z"),
                                     ("2026-01-01T00:00:00Z","2026-02-01T00:00:00Z"),
                                     ("2024-12-31T00:00:00Z","2025-01-02T00:00:00Z")])
def test_protected_development_requests_fail_before_IO(config_value,start,end,monkeypatch):
    import quant_research.data.access as access
    def denied(*a,**k): raise AssertionError("Data opened")
    monkeypatch.setattr(access,"_open_regular",denied)
    config_value["mode"]="development"
    config_value["dataset"].update(input_kind="development_csv",start_inclusive=start,end_exclusive=end,
        relative_path="approved.csv",manifest_relative_path="manifest.json",synthetic_fixture_id=None)
    with pytest.raises(PermissionError): parse_config(config_value)


def test_fixed_acceptance_constants_and_development_config(config):
    root=Path(__file__).resolve().parents[2]
    development=parse_config((root/"configs/acceptance/close_sma96_sign_development.json").read_bytes())
    value=config.to_dict()
    assert value["initial_equity"]==100000
    assert [s["id"] for s in value["cost_scenarios"]]==["primary","zero_cost","fee_only","higher_slip"]
    assert [(s["fee_rate"],s["slippage_bps"]) for s in value["cost_scenarios"]]==[(.0004,1),(0,0),(.0004,0),(.0004,2)]
    assert value["research"]["enabled"] is False and value["funding_mode"]=="excluded"
    assert development.mode=="development"
    assert str(development.dataset.end_exclusive)=="2020-02-01 00:00:00+00:00"


def test_research_settings_explicit_and_not_in_factories(config_value):
    config_value["research"]={"enabled":True,"target":{"id":"next_open_close","H":2},"groups":[],
                             "inference":{"B":3,"seed":123,"block_length":10,"block_semantics":"noncircular_truncate_final",
                                          "percentile_method":"linear","confidence_level":.95}}
    c=parse_config(config_value)
    assert build_alpha(c).spec.alpha_id=="close_sma"
    assert type(build_strategy(c)).__name__=="SignStrategy"
    config_value["research"]["target"]["H"]=True
    with pytest.raises(ValueError): parse_config(config_value)


@pytest.mark.parametrize("section",["alpha","strategy"])
def test_nonstring_implementation_ID_is_invalid(config_value,section):
    config_value[section]["id"]=[]
    with pytest.raises(ValueError): parse_config(config_value)


@pytest.mark.parametrize("field,value",[("relative_path","../escape.csv"),("relative_path","/tmp/market.csv"),
                                       ("manifest_relative_path","a\\b.json")])
def test_development_unsafe_paths_rejected(config_value,field,value):
    config_value["mode"]="development"
    config_value["dataset"].update(input_kind="development_csv",relative_path="approved.csv",
                                  manifest_relative_path="manifest.json",synthetic_fixture_id=None)
    config_value["dataset"][field]=value
    with pytest.raises(PermissionError): parse_config(config_value)

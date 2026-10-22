"""Strict independent experiment configuration; pure parsing, fixed factories."""
from copy import deepcopy
from dataclasses import dataclass
import json
import re

import pandas as pd

from quant_research.alphas.base import finite_number, minutes, positive_int
from quant_research.alphas.close_sma import CloseSmaAlpha
from quant_research.alphas.rolling_reversal import RollingReversalAlpha
from quant_research.strategies.sign import SignStrategy
from quant_research.data.access import DatasetSpec
from quant_research.backtest.runner import BacktestSpec
from quant_research.research.inference import BootstrapSpec
from quant_research.research.evaluation import Regime

ALPHA_REGISTRY = {"close_sma": CloseSmaAlpha, "rolling_reversal": RollingReversalAlpha}
STRATEGY_REGISTRY = {"sign": SignStrategy}
OUTPUT_ROOT = ".cache/experiments"


def name(value: str) -> str:
    if not isinstance(value,str) or re.fullmatch(r"[a-z][a-z0-9_]{0,63}",value) is None:
        raise ValueError("Canonical lowercase identifier required")
    return value


def fields(value: dict, expected: set[str]) -> None:
    if not isinstance(value,dict) or set(value) != expected:
        raise ValueError("Missing or unknown configuration fields")


def _unique(pairs):
    value={}
    for key,item in pairs:
        if key in value: raise ValueError("Duplicate JSON field")
        value[key]=item
    return value


def strict_json(text: str | bytes):
    def bad_constant(value): raise ValueError("Nonfinite JSON constant")
    return json.loads(text,object_pairs_hook=_unique,parse_constant=bad_constant)


def _timestamp(value: str) -> pd.Timestamp:
    if not isinstance(value,str) or not value.endswith(("Z","+00:00")):
        raise ValueError("Explicit UTC ISO timestamp string required")
    try: result=pd.Timestamp(value)
    except (ValueError,TypeError) as exc: raise ValueError("Invalid timestamp") from exc
    if pd.isna(result) or str(result.tz)!="UTC": raise ValueError("UTC timestamp required")
    return result


def _alpha(value: dict):
    fields(value,{"id","version","parameters","signal_minutes"})
    if not isinstance(value["id"],str) or value["id"] not in ALPHA_REGISTRY or value["version"]!="1":
        raise ValueError("Unsupported alpha identity/version")
    params=value["parameters"]
    fields(params,{"window"} if value["id"]=="close_sma" else {"N","W"})
    return ALPHA_REGISTRY[value["id"]](**params,signal_minutes=value["signal_minutes"])


def _strategy(value: dict):
    fields(value,{"id","version","parameters","rebalance_minutes"})
    if not isinstance(value["id"],str) or value["id"] not in STRATEGY_REGISTRY or value["version"]!="1":
        raise ValueError("Unsupported strategy identity/version")
    fields(value["parameters"],set())
    minutes(value["rebalance_minutes"])
    return STRATEGY_REGISTRY[value["id"]]()


@dataclass(frozen=True,init=False)
class ExperimentConfig:
    """Own canonical finite JSON bytes; all nested access returns fresh objects."""
    dataset: DatasetSpec
    _canonical: bytes

    def __init__(self,value: dict):
        # A strict JSON round trip rejects non-JSON Python objects, duplicate
        # decoded keys, NaN/Infinity and mutable shared configuration views.
        try: value=strict_json(json.dumps(value,allow_nan=False))
        except (ValueError,TypeError) as exc: raise ValueError("Finite JSON configuration required") from exc
        fields(value,{"schema_version","experiment_id","mode","dataset","alpha","strategy","initial_equity",
                      "cost_scenarios","funding_mode","terminal_policy","fill_policy","risk_policy",
                      "research","seed","output_root","reporting"})
        if type(value["schema_version"]) is not int or value["schema_version"]!=1:
            raise ValueError("Unsupported experiment schema")
        name(value["experiment_id"])
        if value["mode"] not in ("synthetic","development"):
            raise PermissionError("Unsupported execution mode")
        if value["output_root"] != OUTPUT_ROOT:
            raise PermissionError("Only the approved relative output root is permitted")
        if type(value["seed"]) is not int or value["seed"]<0:
            raise ValueError("Explicit nonnegative integer seed required")
        d=value["dataset"]
        fields(d,{"schema_version","instrument","market","base_minutes","start_inclusive","end_exclusive",
                  "input_kind","artifact_id","relative_path","manifest_relative_path","synthetic_fixture_id"})
        d=deepcopy(d)
        d["start_inclusive"]=_timestamp(d["start_inclusive"])
        d["end_exclusive"]=_timestamp(d["end_exclusive"])
        dataset=DatasetSpec(**d)
        if dataset.input_kind != {"synthetic":"synthetic_fixture","development":"development_csv"}[value["mode"]]:
            raise PermissionError("Dataset and explicit execution mode disagree")
        count=int((dataset.end_exclusive-dataset.start_inclusive)/pd.Timedelta(minutes=15))
        if count<2: raise ValueError("At least two base bars required")
        alpha=_alpha(value["alpha"])
        _strategy(value["strategy"])
        scenarios=value["cost_scenarios"]
        if not isinstance(scenarios,list) or not scenarios:
            raise ValueError("Explicit ordered cost scenarios required")
        ids=[]
        if value["fill_policy"]!="full":
            raise ValueError("Experiment v1 supports explicit full fills only")
        for scenario in scenarios:
            fields(scenario,{"id","fee_rate","slippage_bps"})
            ids.append(name(scenario["id"]))
            BacktestSpec(value["initial_equity"],scenario["fee_rate"],scenario["slippage_bps"],
                         signal_minutes=alpha.spec.signal_minutes,rebalance_minutes=value["strategy"]["rebalance_minutes"],
                         funding_mode=value["funding_mode"],terminal_policy=value["terminal_policy"],
                         fill_policy=value["fill_policy"],risk_policy=value["risk_policy"])
        if len(set(ids))!=len(ids): raise ValueError("Duplicate cost scenario identities")
        research=value["research"]
        fields(research,{"enabled","target","groups","inference"})
        if type(research["enabled"]) is not bool or not isinstance(research["groups"],list):
            raise ValueError("Explicit research flag/groups required")
        if not research["enabled"]:
            if research["target"] is not None or research["groups"] or research["inference"] is not None:
                raise ValueError("Disabled research cannot carry active settings")
        else:
            fields(research["target"],{"id","H"})
            if research["target"]["id"]!="next_open_close": raise ValueError("Unsupported target")
            positive_int(research["target"]["H"],"H")
            regimes=[]
            for g in research["groups"]:
                fields(g,{"name","start_inclusive","end_exclusive"})
                name(g["name"])
                regime=Regime(g["name"],_timestamp(g["start_inclusive"]),_timestamp(g["end_exclusive"]))
                if regime.start_inclusive<dataset.start_inclusive or regime.end_exclusive>dataset.end_exclusive:
                    raise ValueError("Regimes exceed dataset period")
                g["start_inclusive"]=regime.start_inclusive.isoformat()
                g["end_exclusive"]=regime.end_exclusive.isoformat()
                regimes.append(regime)
            ordered=sorted(regimes,key=lambda g:g.start_inclusive)
            if len({g.name for g in regimes})!=len(regimes) or any(a.end_exclusive>b.start_inclusive for a,b in zip(ordered,ordered[1:])):
                raise ValueError("Duplicate/overlapping regimes")
            if research["inference"] is not None:
                fields(research["inference"],{"B","seed","block_length","block_semantics","percentile_method","confidence_level"})
                BootstrapSpec(**research["inference"])
        fields(value["reporting"],{"html"})
        if type(value["reporting"]["html"]) is not bool: raise ValueError("Boolean HTML report flag required")
        # Normalize UTC strings and real financial scalars for canonical identity.
        value["dataset"]["start_inclusive"]=dataset.start_inclusive.isoformat()
        value["dataset"]["end_exclusive"]=dataset.end_exclusive.isoformat()
        value["initial_equity"]=float(value["initial_equity"])
        for s in scenarios:
            s["fee_rate"],s["slippage_bps"]=float(s["fee_rate"]),float(s["slippage_bps"])
        object.__setattr__(self,"dataset",dataset)
        object.__setattr__(self,"_canonical",(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode())

    def to_dict(self) -> dict: return strict_json(self._canonical)
    @property
    def canonical_bytes(self) -> bytes: return self._canonical
    @property
    def mode(self) -> str: return self.to_dict()["mode"]
    @property
    def experiment_id(self) -> str: return self.to_dict()["experiment_id"]


def parse_config(value: str | bytes | dict) -> ExperimentConfig:
    """Parse values only; never opens a path, constructs grants or imports classes."""
    if isinstance(value,(str,bytes)):
        try: value=strict_json(value)
        except (json.JSONDecodeError,UnicodeDecodeError) as exc: raise ValueError("Invalid configuration JSON") from exc
    return ExperimentConfig(value)


def build_alpha(config: ExperimentConfig):
    if not isinstance(config,ExperimentConfig): raise ValueError("Validated ExperimentConfig required")
    return _alpha(config.to_dict()["alpha"])


def build_strategy(config: ExperimentConfig):
    if not isinstance(config,ExperimentConfig): raise ValueError("Validated ExperimentConfig required")
    return _strategy(config.to_dict()["strategy"])

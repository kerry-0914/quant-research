"""Strict synthetic-only Task 11A plan; no historical grant or strategy config."""
from dataclasses import dataclass
from datetime import timedelta
import numpy as np
import pandas as pd

from quant_research.data.access import DatasetSpec, DataAccessPolicy
from .artifacts import canonical_json, _strict_json

N_GRID=(3,6,12,18,42)
H_GRID=(1,2,3,6,12)
BLOCK_LENGTHS=(126,54,252)
BOOTSTRAP_SEED=20261015


@dataclass(frozen=True,init=False)
class MomentumResearchConfig:
    _canonical: bytes

    def __init__(self,value: dict):
        value=_strict_json(canonical_json(value))
        if not isinstance(value,dict) or value.get("mode")!="synthetic":
            raise PermissionError("Task 11B historical/Validation/Final access is unconditionally denied")
        if set(value)!={"schema_version","mode","study_id","fixture","N_grid","H_4H_grid","H_base_grid",
                         "signal_minutes","base_minutes","inference","output_root"}:
            raise ValueError("Exact research configuration fields required")
        if type(value["schema_version"]) is not int or value["schema_version"]!=1 or value["study_id"]!="btc_4h_momentum_v1":
            raise ValueError("Fixed research identity required")
        for key,expected in (("N_grid",list(N_GRID)),("H_4H_grid",list(H_GRID)),("H_base_grid",[16*h for h in H_GRID])):
            if value[key]!=expected or any(type(x) is not int for x in value[key]):
                raise ValueError("The entire ordered 25-cell grid and both horizon units are fixed")
        if type(value["signal_minutes"]) is not int or value["signal_minutes"]!=240 or type(value["base_minutes"]) is not int or value["base_minutes"]!=15:
            raise ValueError("240m signals and 15m base required")
        if value["output_root"]!=".cache/research/task11b":
            raise PermissionError("Fixed separate research output root required")
        fixture=value["fixture"]
        if not isinstance(fixture,dict) or set(fixture)!={"id","coarse_bars","seed","start"} or fixture["id"]!="momentum_iid_v1":
            raise ValueError("Explicit named invented fixture required")
        if type(fixture["coarse_bars"]) is not int or not 56<=fixture["coarse_bars"]<=4096:
            raise ValueError("56..4096 complete synthetic 4H bars required")
        if type(fixture["seed"]) is not int or fixture["seed"]<0:
            raise ValueError("Explicit nonnegative fixture seed required")
        if not isinstance(fixture["start"],str) or not fixture["start"].endswith(("Z","+00:00")):
            raise ValueError("Explicit UTC fixture start required")
        start=pd.Timestamp(fixture["start"])
        end=start+pd.Timedelta(hours=4*fixture["coarse_bars"])
        if pd.isna(start) or str(start.tz)!="UTC" or start!=start.floor("4h") or start<pd.Timestamp("2000-01-01",tz="UTC") or end>pd.Timestamp("2010-01-01",tz="UTC"):
            raise PermissionError("Invented fixture calendar must remain within 2000..2009")
        fixture["start"]=start.isoformat()
        inf=value["inference"]
        if not isinstance(inf,dict) or set(inf)!={"enabled","B","seed","block_lengths","confidence_level"}:
            raise ValueError("Explicit inference fields required")
        if type(inf["enabled"]) is not bool or type(inf["B"]) is not int or inf["B"]!=10000 or type(inf["seed"]) is not int or inf["seed"]!=BOOTSTRAP_SEED:
            raise ValueError("Fixed B=10000 and seed=20261015 required")
        if inf["block_lengths"]!=list(BLOCK_LENGTHS) or any(type(x) is not int for x in inf["block_lengths"]) or type(inf["confidence_level"]) is not float or inf["confidence_level"]!=.95:
            raise ValueError("Fixed L=(126,54,252) and 95% bands required")
        if inf["enabled"] and fixture["coarse_bars"]-54<max(BLOCK_LENGTHS):
            raise ValueError("Common sample must support every fixed block length")
        object.__setattr__(self,"_canonical",canonical_json(value))

    @property
    def canonical_bytes(self) -> bytes: return self._canonical
    def to_dict(self) -> dict: return _strict_json(self._canonical)

    @property
    def dataset(self) -> DatasetSpec:
        f=self.to_dict()["fixture"]
        start=pd.Timestamp(f["start"])
        return DatasetSpec(start,start+pd.Timedelta(hours=4*f["coarse_bars"]),
            "synthetic_fixture","task11b_"+f["id"],synthetic_fixture_id=f["id"])


def parse_research_config(raw: bytes | str | dict) -> MomentumResearchConfig:
    return MomentumResearchConfig(_strict_json(raw) if isinstance(raw,(bytes,str)) else raw)


def synthetic_research_policy(config: MomentumResearchConfig) -> DataAccessPolicy:
    if not isinstance(config,MomentumResearchConfig): raise ValueError("Validated research config required")
    value=MomentumResearchConfig(config.to_dict()).to_dict()
    f=value["fixture"]
    n=16*f["coarse_bars"]
    rng=np.random.default_rng(f["seed"])
    close=100*np.exp(np.cumsum(rng.normal(0,.002,n)))
    opening=np.r_[100.,close[:-1]]
    frame=pd.DataFrame(dict(timestamp=pd.date_range(config.dataset.start_inclusive,periods=n,freq="15min"),
        open=opening,high=np.maximum(opening,close)*1.001,low=np.minimum(opening,close)*.999,
        close=close,volume=np.full(n,100.)))
    return DataAccessPolicy("synthetic",config.dataset,read_allowed=True,synthetic_frame=frame)

"""Signal schema, ownership and explicit unavailable status."""
from dataclasses import FrozenInstanceError
import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from quant_research.alphas.base import Alpha, AlphaSpec, SignalFrame, SignalObservation, validate_signals
from quant_research.alphas.close_sma import CloseSmaAlpha


def test_protocol_and_defensive_ownership(task10d_bars):
    alpha = CloseSmaAlpha()
    assert isinstance(alpha, Alpha)
    bars = task10d_bars()
    output = alpha.compute(bars)
    before = output.frame
    returned = output.frame
    returned.loc[95,"value"] = 12
    output.spec.parameters["window"] = 2
    assert output.spec.parameters == {"window":96}
    assert_frame_equal(output.frame,before)
    input_frame = before.copy()
    copied = SignalFrame(input_frame,output.spec,output.dataset_spec,output.source_identity)
    input_frame.loc[95,"value"] = 99
    assert_frame_equal(copied.frame,before)
    with pytest.raises(FrozenInstanceError):
        output.source_identity = "different"


@pytest.mark.parametrize("change", ["columns","id","order","gap","naive","future","close","inf","bool","complex","valid_nan","missing_zero","status"])
def test_invalid_signal_frames(task10d_bars, change):
    output = CloseSmaAlpha().compute(task10d_bars())
    f = output.frame
    if change=="columns": f["target"]=0.
    elif change=="id": f.loc[95,"signal_id"]="wrong"
    elif change=="order": f=f.iloc[::-1]
    elif change=="gap": f=f.drop(index=110)
    elif change=="naive": f["available_at"]=f.available_at.dt.tz_localize(None)
    elif change=="future": f.loc[95,"available_at"]+=pd.Timedelta(minutes=15)
    elif change=="close": f.loc[95,"signal_bar_close"]+=pd.Timedelta(minutes=15)
    elif change=="inf": f.loc[95,"value"]=np.inf
    elif change=="bool": f["value"]=True
    elif change=="complex": f["value"]=f.value.astype(complex)
    elif change=="valid_nan": f.loc[95,"value"]=np.nan
    elif change=="missing_zero": f.loc[0,"value"]=0.
    elif change=="status": f.loc[95,"status"]="filled"
    with pytest.raises(ValueError):
        validate_signals(f,output.spec,output.dataset_spec)


def test_latest_explicit_missing_invalidates_old_record(task10d_bars,task10d_signals):
    bars=task10d_bars(3)
    signals=task10d_signals(bars,[1,np.nan,0],["valid","unavailable","valid"])
    assert signals.latest(bars.spec.start_inclusive) is None
    missing=signals.latest(bars.available_at.iloc[1])
    assert missing.status=="unavailable" and np.isnan(missing.value)
    assert signals.latest(bars.spec.end_exclusive).value==0.


@pytest.mark.parametrize("field,value", [("signal_minutes",20),("signal_minutes",True),("required_observations",0),
                                       ("warmup_unavailable_rows",2),("missing_policy","fill"),("schema_version",True),
                                       ("parameters",{"x":np.inf}),("parameters",{"x":object()})])
def test_invalid_alpha_specs(field,value):
    args=dict(alpha_id="a",version="1",signal_minutes=15,parameters={},required_observations=1,warmup_unavailable_rows=0)
    args[field]=value
    with pytest.raises(ValueError): AlphaSpec(**args)


def test_observation_rejects_future_and_numeric_bool():
    t=pd.Timestamp("2020-01-01",tz="UTC")
    with pytest.raises(ValueError):
        SignalObservation("s",t,t+pd.Timedelta(minutes=15),t+pd.Timedelta(minutes=30),1.,"valid")
    with pytest.raises(ValueError):
        SignalObservation("s",t,t+pd.Timedelta(minutes=15),t+pd.Timedelta(minutes=15),True,"valid")


def test_pure_components_have_no_dataset_or_network_io(task10d_bars, monkeypatch):
    import builtins
    import socket
    from pathlib import Path
    from quant_research.research.evaluation import NextOpenCloseTarget, evaluate
    from quant_research.research.inference import BootstrapSpec, bootstrap_correlations
    from quant_research.strategies.base import AccountView, StrategyContext
    from quant_research.strategies.sign import SignStrategy
    import quant_research.data.access as access
    import quant_research.data.storage as storage

    bars=task10d_bars()
    def forbidden(*args,**kwargs):
        raise AssertionError("Pure Task 10D computation attempted IO")
    with monkeypatch.context() as guard:
        guard.setattr(builtins,"open",forbidden)
        guard.setattr(Path,"open",forbidden)
        guard.setattr(socket.socket,"connect",forbidden)
        guard.setattr(access,"load_dataset",forbidden)
        guard.setattr(storage,"load_ohlcv",forbidden)
        guard.setattr(pd,"read_csv",forbidden)
        signals=CloseSmaAlpha().compute(bars)
        targets=NextOpenCloseTarget(2).compute(bars,signals)
        evaluation=evaluate(signals,targets)
        bootstrap_correlations(evaluation.pairs[["timestamp","alpha","target"]],BootstrapSpec(2,123,20))
        t=bars.available_at.iloc[100]
        context=StrategyContext(t,signals.latest(t),"valid",AccountView(0.,0.,1000.,100.,1000.),None)
        SignStrategy().on_rebalance(context,SignStrategy().initialize())


def test_all_eight_frozen_fingerprints_unchanged():
    import hashlib
    import json
    from pathlib import Path
    root=Path(__file__).resolve().parents[2]
    manifest=json.loads((root/"docs/research/task7b2a_fingerprints.json").read_text())
    assert len(manifest["files"])==8
    for name,expected in manifest["files"].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected,name


def test_namespace_imports_have_no_io_or_broad_exports():
    import ast
    from pathlib import Path
    root=Path(__file__).resolve().parents[2]
    for area in ("alphas","strategies"):
        tree=ast.parse((root/f"src/quant_research/{area}/__init__.py").read_text())
        assert len(tree.body)==1 and isinstance(tree.body[0],ast.Expr) and isinstance(tree.body[0].value,ast.Constant)

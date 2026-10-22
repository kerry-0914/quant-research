"""Read-only account and narrow context prevent accidental labels/unfinished bars."""
from dataclasses import FrozenInstanceError, fields, replace
import numpy as np
import pandas as pd
import pytest

from quant_research.alphas.close_sma import CloseSmaAlpha
from quant_research.strategies.base import AccountView, CompletedBaseBar, StrategyContext, StrategyDecision
from quant_research.strategies.sign import SignStrategy


def test_readonly_context_has_only_completed_information(task10d_bars):
    bars=task10d_bars()
    t=bars.available_at.iloc[100]
    signal=CloseSmaAlpha().compute(bars).latest(t)
    bar=CompletedBaseBar(**bars.frame.iloc[100].to_dict())
    account=AccountView(2.,100.,1000.,bar.close,1002.)
    c=StrategyContext(t,signal,"valid",account,bar)
    with pytest.raises(FrozenInstanceError): c.account.actual_quantity=100.
    with pytest.raises(FrozenInstanceError): c.latest_completed_base_bar.close=0.
    with pytest.raises(FrozenInstanceError): c.latest_signal.value=100.
    names={f.name for f in fields(StrategyContext)}
    assert not names.intersection({"target","targets","future","next_open","next_open_price","orders","fills"})
    with pytest.raises(TypeError): StrategyContext(t,signal,"valid",account,bar,targets=object())
    assert SignStrategy().on_rebalance(c,SignStrategy().initialize())[0].kind=="target_weight"
    assert account.actual_quantity==2.


@pytest.mark.parametrize("change",["future_signal","future_bar","wrong_status","naive","bool_frequency","bad_frequency","wrong_signal_frequency"])
def test_invalid_context(task10d_bars,change):
    bars=task10d_bars()
    t=bars.available_at.iloc[100]
    s=CloseSmaAlpha().compute(bars).latest(t)
    args=dict(decision_at=t,latest_signal=s,signal_status="valid",
              account=AccountView(0.,0.,1000.,100.,1000.),
              latest_completed_base_bar=CompletedBaseBar(**bars.frame.iloc[100].to_dict()))
    if change=="future_signal": args["decision_at"]=t-pd.Timedelta(minutes=15)
    elif change=="future_bar": args["latest_completed_base_bar"]=CompletedBaseBar(**bars.frame.iloc[101].to_dict())
    elif change=="wrong_status": args["signal_status"]="unavailable"
    elif change=="naive": args["decision_at"]=t.tz_localize(None)
    elif change=="bool_frequency": args["rebalance_minutes"]=True
    elif change=="bad_frequency": args["rebalance_minutes"]=75
    elif change=="wrong_signal_frequency": args["signal_minutes"]=60
    with pytest.raises(ValueError): StrategyContext(**args)


@pytest.mark.parametrize("kind,weight",[("no_action",0.),("target_weight",None),("target_weight",2.),
                                      ("target_weight",True),("target_weight",np.inf),("limit_order",.5)])
def test_invalid_intentions(kind,weight):
    with pytest.raises(ValueError):
        StrategyDecision(kind,weight,pd.Timestamp("2020-01-01",tz="UTC"),None,"test")


@pytest.mark.parametrize("field,value",[("actual_quantity",True),("cash",np.inf),("entry_price",-1.),
                                       ("last_completed_mark",0.),("cumulative_fees",-1.),("halted",1)])
def test_invalid_account(field,value):
    kwargs=dict(actual_quantity=0.,entry_price=0.,cash=1000.,last_completed_mark=100.,equity_at_that_mark=1000.)
    kwargs[field]=value
    with pytest.raises(ValueError): AccountView(**kwargs)

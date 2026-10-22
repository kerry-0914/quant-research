"""Exact sign, no-action, replaceability and desired versus actual state."""
from dataclasses import dataclass, replace
import numpy as np
import pandas as pd
import pytest

from quant_research.alphas.close_sma import CloseSmaAlpha
from quant_research.alphas.rolling_reversal import RollingReversalAlpha
from quant_research.strategies.base import AccountView, Strategy, StrategyContext, StrategyDecision
from quant_research.strategies.sign import SignStrategy
from quant_research.data.resampling import completed_bars


def context(signals,t,quantity=7.,halted=False):
    s=signals.latest(t)
    return StrategyContext(t,s,s.status if s else "unavailable",
                           AccountView(quantity,100. if quantity else 0.,1000.,100.,1000.,halted=halted),
                           None,signal_minutes=signals.spec.signal_minutes)


@pytest.mark.parametrize("value,weight",[(1.,1.),(-1.,-1.),(0.,0.),(1e-300,1.),(-1e-300,-1.)])
def test_exact_sign_preserves_identity_and_availability(task10d_bars,task10d_signals,value,weight):
    bars=task10d_bars(2)
    signals=task10d_signals(bars,[value,value])
    c=context(signals,bars.available_at.iloc[0])
    a=SignStrategy()
    decision,state=a.on_rebalance(c,a.initialize())
    assert decision.kind=="target_weight" and decision.weight==weight
    assert decision.source_signal_id==c.latest_signal.signal_id
    assert decision.source_signal_available_at==c.latest_signal.available_at
    assert state.last_desired_weight==weight
    assert c.account.actual_quantity==7.


def test_missing_does_not_flatten_or_reuse_desired_weight(task10d_bars,task10d_signals):
    bars=task10d_bars(4)
    signals=task10d_signals(bars,[1,np.nan,0,-1],["valid","unavailable","valid","valid"])
    a=SignStrategy()
    state=a.initialize()
    kinds=[]
    for t in bars.available_at:
        d,state=a.on_rebalance(context(signals,t),state)
        kinds.append((d.kind,d.weight))
    assert kinds==[("target_weight",1.),("no_action",None),("target_weight",0.),("target_weight",-1.)]


def test_absent_warmup_halt_and_partial_fills(task10d_bars):
    bars=task10d_bars()
    signals=CloseSmaAlpha().compute(bars)
    a=SignStrategy()
    for t in [bars.spec.start_inclusive,bars.available_at.iloc[94]]:
        d,state=a.on_rebalance(context(signals,t),a.initialize())
        assert d.kind=="no_action"
    t=bars.available_at.iloc[100]
    d,state=a.on_rebalance(context(signals,t,quantity=0.),a.initialize())
    again,next_state=a.on_rebalance(context(signals,t,quantity=.25),state)
    assert again==d
    assert next_state.last_desired_weight==d.weight
    halted,_=a.on_rebalance(context(signals,t,halted=True),state)
    assert halted.kind=="no_action" and halted.reason=="account_halted"
    assert not hasattr(state,"actual_quantity")


def test_slow_signal_reuse_then_missing(task10d_bars,task10d_signals):
    bars=task10d_bars(12)
    coarse=completed_bars(bars,60,bars.spec.end_exclusive)
    signals=task10d_signals(coarse,[1,np.nan,-1],["valid","unavailable","valid"])
    a=SignStrategy()
    state=a.initialize()
    ids=[]
    for minute in [60,75,90,105]:
        d,state=a.on_rebalance(context(signals,bars.spec.start_inclusive+pd.Timedelta(minutes=minute)),state)
        ids.append(d.source_signal_id)
        assert d.weight==1.
    assert len(set(ids))==1
    d,state=a.on_rebalance(context(signals,bars.spec.start_inclusive+pd.Timedelta(minutes=120)),state)
    assert d.kind=="no_action" and d.source_signal_id!=ids[0]


@dataclass(frozen=True)
class AlwaysFlatStrategy:
    def initialize(self): return ()
    def on_rebalance(self,c,state):
        return StrategyDecision("target_weight",0.,c.decision_at,None,"test-local flat"),state


@pytest.mark.parametrize("alpha",[CloseSmaAlpha(),RollingReversalAlpha(2,5)])
@pytest.mark.parametrize("strategy",[SignStrategy(),AlwaysFlatStrategy()])
def test_alpha_strategy_independently_replaceable(task10d_bars,alpha,strategy):
    assert isinstance(strategy,Strategy)
    bars=task10d_bars()
    signals=alpha.compute(bars)
    d,state=strategy.on_rebalance(context(signals,bars.spec.end_exclusive),strategy.initialize())
    assert d.kind=="target_weight"
    if isinstance(strategy,AlwaysFlatStrategy): assert d.weight==0.


@pytest.mark.parametrize("alpha",[CloseSmaAlpha(),RollingReversalAlpha(2,5)])
def test_future_only_changes_preserve_prefix_decisions_and_states(task10d_bars,alpha):
    bars=task10d_bars()
    cutoff=bars.available_at.iloc[149]
    changed=bars.frame
    changed.loc[changed.timestamp.ge(cutoff),["open","high","low","close"]]*=3
    future=task10d_bars(frame=changed)
    a,b=alpha.compute(bars),alpha.compute(future)
    strategy=SignStrategy()
    states=[strategy.initialize(),strategy.initialize()]
    for t in bars.available_at.iloc[:150]:
        first,states[0]=strategy.on_rebalance(context(a,t),states[0])
        second,states[1]=strategy.on_rebalance(context(b,t),states[1])
        assert first==second and states[0]==states[1]


@pytest.mark.parametrize("weight",[True,np.inf,2.,.5])
def test_invalid_sign_state(weight):
    from quant_research.strategies.sign import SignState
    with pytest.raises(ValueError): SignState(last_desired_weight=weight)

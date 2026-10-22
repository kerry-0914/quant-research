"""Independent unchanged-engine and eligible legacy comparisons on invented inputs."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from quant_research.alphas.close_sma import CloseSmaAlpha
from quant_research.alphas.rolling_reversal import RollingReversalAlpha
from quant_research.backtest.execution import FillModel, TargetDecision
from quant_research.backtest.ledger import SyntheticEngine, FundingEvent
from quant_research.backtest.development import replay
from quant_research.backtest.runner import BacktestSpec, run_backtest
from quant_research.data.resampling import completed_bars
from quant_research.strategies.base import StrategyDecision
from quant_research.strategies.sign import SignStrategy


@dataclass(frozen=True)
class Identity:
    def initialize(self): return ()
    def on_rebalance(self,c,state):
        s=c.latest_signal
        valid=s is not None and s.status=="valid"
        return StrategyDecision("target_weight" if valid else "no_action",s.value if valid else None,
            c.decision_at,s.signal_id if s else None,"identity",
            source_signal_available_at=s.available_at if s else None),state


@pytest.mark.parametrize("capital",[1000.,100000.,250000.])
@pytest.mark.parametrize("fraction",[0.,.25,1.])
@pytest.mark.parametrize("frequency,rebalance",[(15,15),(60,15),(15,60)])
def test_exact_engine_events_account_orders_fills_and_funding(task10d_bars,task10d_signals,capital,fraction,frequency,rebalance):
    bars=task10d_bars(17)
    coarse=completed_bars(bars,frequency,bars.spec.end_exclusive)
    values=np.resize([.5,-.75,0.,.25],len(coarse.frame))
    signals=task10d_signals(coarse,values)
    events=(FundingEvent("a",bars.frame.timestamp.iloc[5],-.01),
            FundingEvent("b",bars.frame.timestamp.iloc[12],.02))
    spec=BacktestSpec(capital,.0004,2.,signal_minutes=frequency,rebalance_minutes=rebalance,
                      funding_mode="provided",fill_policy="synthetic_fractions",synthetic_fractions=(fraction,)*17)
    actual=run_backtest(bars,signals,Identity(),spec,events)
    reference=SyntheticEngine(capital,FillModel(.0004,2.))
    for i,row in enumerate(bars.frame.itertuples(index=False)):
        t=row.timestamp
        scheduled=(t.hour*60+t.minute)%rebalance==0
        terminal=i==16
        s=signals.latest(t)
        weight=0. if terminal else s.value if s is not None and s.status=="valid" else None
        decision=TargetDecision(t-pd.Timedelta(minutes=15),weight) if i and (scheduled or terminal) else None
        expected=reference.open(t,float(row.open),decision,
                    funding_events=tuple(e for e in events if e.timestamp==t),fill_fraction=fraction)
        assert actual.engine_rows[i]==expected
        assert actual.ledger.equity.iloc[i]==reference.account.equity(float(row.close))
    assert actual.account==reference.account
    assert actual.audits["status"]=="passed"


@pytest.mark.parametrize("fee,slip",[(0.,0.),(.0004,0.),(.0004,1.),(.0004,2.)])
def test_legacy_development_adapter_equivalence(task10d_bars,task10d_signals,fee,slip):
    bars=task10d_bars(40)
    target=np.resize([np.nan,.2,.8,-.7,0.,-.3],40)
    signals=task10d_signals(bars,target,["unavailable" if np.isnan(v) else "valid" for v in target])
    actual=run_backtest(bars,signals,Identity(),BacktestSpec(100000.,fee,slip)).ledger
    legacy=replay(bars.frame,pd.Series(target),FillModel(fee,slip))
    columns=("pre_trade_equity","open_equity","equity","same_path_gross_equity","quantity","entry_price",
             "cash","realized_pnl","unrealized_pnl","cumulative_fees","cumulative_slippage","cumulative_funding",
             "order_quantity","desired_quantity","fill_quantity","fill_price","executed_notional","turnover",
             "fee","slippage","actual_weight","long_gross","short_gross","long_fee","short_fee","long_slippage","short_slippage")
    for name in columns:
        np.testing.assert_allclose(actual[name],legacy[name],rtol=1e-12,atol=1e-8,equal_nan=True,err_msg=name)
    np.testing.assert_array_equal(actual.status,legacy.status)
    np.testing.assert_array_equal(actual.fill_quantity.ne(0),legacy.fill_quantity.ne(0))
    assert actual.timestamp.equals(legacy.timestamp)
    assert actual.decision_bar_open.equals(legacy.signal_bar_open.rename("decision_bar_open"))


def test_close_only_insolvency_is_intentionally_stricter_than_legacy(task10d_bars,task10d_signals):
    bars=task10d_bars(closes=[100.,200.,100.,100.],opens=[100.]*4)
    target=np.full(4,-1.)
    signals=task10d_signals(bars,target)
    actual=run_backtest(bars,signals,Identity(),BacktestSpec(100000.,0.,0.))
    legacy=replay(bars.frame,pd.Series(target),FillModel(0.,0.))
    assert actual.ledger.equity.iloc[1]==0.
    assert actual.ledger.runner_halted.iloc[1]
    assert not actual.ledger.engine_halted.any()
    assert actual.account.quantity==-1000.
    assert legacy.quantity.iloc[-1]==0.
    assert actual.decisions.kind.iloc[-1]=="no_action"


@pytest.mark.parametrize("alpha",[CloseSmaAlpha(),RollingReversalAlpha(2,5)])
@pytest.mark.parametrize("rebalance",[15,60])
def test_future_only_changes_do_not_change_earlier_decisions_orders_fills(task10d_bars,alpha,rebalance):
    bars=task10d_bars(140)
    signals=alpha.compute(bars)
    spec=BacktestSpec(100000.,.0004,1.,rebalance_minutes=rebalance)
    actual=run_backtest(bars,signals,SignStrategy(),spec)
    cutoff=bars.frame.timestamp.iloc[115]
    changed=bars.frame
    changed.loc[changed.timestamp.ge(cutoff),["open","high","low","close"]]*=1.5
    future=task10d_bars(frame=changed)
    later=run_backtest(future,alpha.compute(future),SignStrategy(),spec)
    for name,time_column in [("decisions","decision_at"),("orders","timestamp"),("fills","timestamp"),("ledger","timestamp")]:
        first,second=getattr(actual,name),getattr(later,name)
        assert_frame_equal(first.loc[first[time_column].lt(cutoff)].reset_index(drop=True),
                           second.loc[second[time_column].lt(cutoff)].reset_index(drop=True))


def test_exact_repeatability_and_all_frozen_hashes(task10d_bars):
    bars=task10d_bars(110)
    signals=CloseSmaAlpha().compute(bars)
    spec=BacktestSpec(250000.,.0004,1.)
    a,b=run_backtest(bars,signals,SignStrategy(),spec),run_backtest(bars,signals,SignStrategy(),spec)
    assert a.account==b.account and a.engine_rows==b.engine_rows
    for name in ("decisions","orders","fills","funding","ledger"): assert_frame_equal(getattr(a,name),getattr(b,name))
    assert a.audits==b.audits
    root=Path(__file__).resolve().parents[2]
    manifest=json.loads((root/"docs/research/task7b2a_fingerprints.json").read_text())
    assert len(manifest["files"])==8
    for path,digest in manifest["files"].items():
        assert hashlib.sha256((root/path).read_bytes()).hexdigest()==digest


@dataclass(frozen=True)
class Flat:
    def initialize(self): return ()
    def on_rebalance(self,c,state):
        return StrategyDecision("target_weight",0.,c.decision_at,None,"test-local flat"),state


@pytest.mark.parametrize("alpha",[CloseSmaAlpha(),RollingReversalAlpha(2,5)])
@pytest.mark.parametrize("strategy",[SignStrategy(),Flat()])
def test_independent_alpha_strategy_cross_product_in_runner(task10d_bars,alpha,strategy):
    bars=task10d_bars(110)
    result=run_backtest(bars,alpha.compute(bars),strategy,BacktestSpec(1000.,.0004,1.))
    if isinstance(strategy,Flat):
        assert result.orders.empty and result.fills.empty
        assert result.account.cash==1000.
    assert result.audits["status"]=="passed"

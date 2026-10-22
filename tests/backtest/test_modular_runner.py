"""Invented candles only: causal clock, execution bridge, fills, funding and halts."""
from dataclasses import dataclass, replace
from pathlib import Path
import builtins
import socket

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from quant_research.alphas.base import SignalFrame
from quant_research.alphas.close_sma import CloseSmaAlpha
from quant_research.backtest.runner import BacktestSpec, FundingManifest, funding_events_sha256, run_backtest
from quant_research.backtest.ledger import FundingEvent
from quant_research.data.access import DatasetSpec, ValidatedBars
from quant_research.data.resampling import completed_bars
from quant_research.strategies.base import StrategyDecision
from quant_research.strategies.sign import SignStrategy


@dataclass(frozen=True)
class IdentityStrategy:
    def initialize(self): return ()
    def on_rebalance(self,c,state):
        s=c.latest_signal
        available=s is not None and s.status=="valid"
        return StrategyDecision("target_weight" if available else "no_action",s.value if available else None,
            c.decision_at,s.signal_id if s else None,"identity",
            source_signal_available_at=s.available_at if s else None),state


def specification(**kwargs):
    return BacktestSpec(**(dict(initial_equity=100000.,fee_rate=0.,slippage_bps=0.)|kwargs))


@pytest.mark.parametrize("capital",[1000.,100000.,250000.])
@pytest.mark.parametrize("side",[-1.,1.])
def test_constant_round_trip_costs_terminal_and_initial_boundary(task10d_bars,task10d_signals,capital,side):
    bars=task10d_bars(closes=np.full(3,100.),opens=np.full(3,100.))
    signals=task10d_signals(bars,[side,side,side])
    out=run_backtest(bars,signals,SignStrategy(),specification(initial_equity=capital,fee_rate=.0004,slippage_bps=1.))
    ledger=out.ledger
    assert ledger.fill_quantity.iloc[0]==0
    assert ledger.fill_quantity.iloc[1]==side*capital/100
    assert ledger.fill_quantity.iloc[2]==-side*capital/100
    assert ledger.equity.iloc[-1]==pytest.approx(capital*.999,abs=1e-8)
    assert ledger.fee.sum()==pytest.approx(capital*.0008,abs=1e-8)
    assert ledger.slippage.sum()==pytest.approx(capital*.0002,abs=1e-8)
    assert out.account.quantity==0
    assert out.orders.timestamp.iloc[0]==bars.available_at.iloc[0]
    assert out.orders.decision_bar_open.iloc[0]==bars.frame.timestamp.iloc[0]
    assert out.decisions.reason.iloc[0]=="initial_boundary"
    assert out.decisions.reason.iloc[-1]=="terminal_flatten"
    assert out.audits["status"]=="passed"


def test_exact_zero_flatten_differs_from_missing_no_action(task10d_bars,task10d_signals):
    bars=task10d_bars(closes=np.full(5,100.),opens=np.full(5,100.))
    signals=task10d_signals(bars,[1,np.nan,0,-1,1],["valid","unavailable","valid","valid","valid"])
    out=run_backtest(bars,signals,SignStrategy(),specification())
    assert out.decisions.kind.tolist()==["no_action","target_weight","no_action","target_weight","target_weight"]
    assert out.ledger.quantity.tolist()==[0.,1000.,1000.,0.,0.]
    assert out.ledger.fill_quantity.tolist()==[0.,1000.,0.,-1000.,0.]


def test_hourly_signal_15m_rebalance_preserves_source_provenance(task10d_bars,task10d_signals):
    bars=task10d_bars(closes=np.full(13,100.),opens=np.full(13,100.))
    coarse=completed_bars(bars,60,bars.spec.end_exclusive)
    signals=task10d_signals(coarse,[1,-1,0])
    out=run_backtest(bars,signals,SignStrategy(),specification(signal_minutes=60,fee_rate=.0004))
    assert out.ledger.quantity.iloc[:4].eq(0).all()
    d=out.decisions.iloc[4:8]
    assert d.source_signal_id.nunique()==1
    assert d.source_signal_bar_open.eq(bars.spec.start_inclusive).all()
    assert d.source_signal_available_at.eq(bars.spec.start_inclusive+pd.Timedelta(hours=1)).all()
    assert d.decision_bar_open.nunique()==4
    assert out.orders.timestamp.iloc[0]==bars.spec.start_inclusive+pd.Timedelta(hours=1)
    assert out.decisions.raw_alpha.iloc[3]!=out.decisions.raw_alpha.iloc[3] # unavailable at 00:45
    assert out.ledger.quantity.iloc[8]<0


@pytest.mark.parametrize("start",["2020-01-01","2020-01-01 00:15","2020-12-31 23:15"])
def test_15m_signal_hourly_rebalance_UTC_anchor(task10d_bars,task10d_signals,start):
    bars=task10d_bars(13,start=start)
    signals=task10d_signals(bars,np.tile([1.,-1.],7)[:13])
    out=run_backtest(bars,signals,SignStrategy(),specification(rebalance_minutes=60))
    assert all(t.minute==0 for t in out.orders.timestamp.iloc[:-1])
    assert out.decisions.terminal_override.iloc[-1]
    unscheduled=out.decisions.loc[~out.decisions.scheduled & ~out.decisions.terminal_override]
    assert unscheduled.kind.eq("no_action").all()
    for row in out.orders.itertuples():
        assert row.timestamp==row.decision_bar_open+pd.Timedelta(minutes=15)
        assert row.timestamp<bars.spec.end_exclusive


@pytest.mark.parametrize("fraction",[0.,.25,1.])
def test_synthetic_fractions_cancel_remainder_and_use_actual_holdings(task10d_bars,task10d_signals,fraction):
    bars=task10d_bars(closes=np.full(4,100.),opens=np.full(4,100.))
    signals=task10d_signals(bars,[1,1,1,1])
    spec=specification(fill_policy="synthetic_fractions",synthetic_fractions=(1.,fraction,fraction,fraction))
    out=run_backtest(bars,signals,SignStrategy(),spec)
    first=out.engine_rows[1]
    assert first.order.target_qty==1000.
    assert first.quantity==1000*fraction
    assert first.cancelled_quantity==1000*(1-fraction)
    assert out.engine_rows[2].order.quantity==1000-first.quantity if fraction<1 else out.engine_rows[2].order is None
    assert out.ledger.fill_quantity.iloc[-1]==-out.ledger.quantity.iloc[-2]*fraction
    assert out.account.quantity==out.ledger.quantity.iloc[-1]
    if fraction<1 and fraction>0: assert out.account.quantity>0
    if fraction==0: assert out.fills.empty


def test_long_short_reversal_increase_reduce_and_zero(task10d_bars,task10d_signals):
    bars=task10d_bars(closes=np.full(7,100.),opens=np.full(7,100.))
    signals=task10d_signals(bars,[.2,.8,.4,-.7,0,.5,.5])
    out=run_backtest(bars,signals,IdentityStrategy(),specification())
    assert out.ledger.quantity.tolist()==[0.,200.,800.,400.,-700.,0.,0.]
    assert out.ledger.fill_quantity.tolist()==[0.,200.,600.,-400.,-1100.,700.,0.]
    assert out.ledger.order_quantity.equals(out.ledger.fill_quantity)


def test_funding_before_reversal_and_midnight_attribution(task10d_bars,task10d_signals):
    bars=task10d_bars(closes=np.full(5,100.),opens=np.full(5,100.),start="2020-12-31 23:30")
    signals=task10d_signals(bars,[1,-1,1,1,1])
    event=FundingEvent("f",bars.frame.timestamp.iloc[2],-.01)
    out=run_backtest(bars,signals,SignStrategy(),specification(funding_mode="provided"),(event,))
    row=out.engine_rows[2]
    assert row.funding_postings[0].held_quantity==1000.
    assert row.funding_postings[0].cash_flow==-10.
    assert row.pre_trade_equity==99990.
    assert row.order.target_qty==-999.9
    assert out.ledger.funding.iloc[1]==0.
    assert out.ledger.funding.iloc[2]==-10.
    assert out.funding.timestamp.iloc[0]==pd.Timestamp("2021-01-01",tz="UTC")


def test_provided_funding_requires_explicit_schedule(task10d_bars,task10d_signals):
    bars=task10d_bars(4)
    signals=task10d_signals(bars)
    spec=specification(funding_mode="provided")
    with pytest.raises(ValueError,match="explicit schedule"): run_backtest(bars,signals,SignStrategy(),spec)
    assert "explicit synthetic" in run_backtest(bars,signals,SignStrategy(),spec,()).metadata["funding_label"]


@pytest.mark.parametrize("case",["excluded","off_grid","before","end","duplicate","unordered"])
def test_invalid_funding_fails_before_strategy(task10d_bars,task10d_signals,case):
    bars=task10d_bars(5)
    signals=task10d_signals(bars)
    t=bars.frame.timestamp
    events=(FundingEvent("a",t.iloc[1],.1),)
    spec=specification(funding_mode="provided")
    if case=="excluded": spec=specification()
    elif case=="off_grid": events=(FundingEvent("a",t.iloc[1]+pd.Timedelta(minutes=1),.1),)
    elif case=="before": events=(FundingEvent("a",t.iloc[0]-pd.Timedelta(minutes=15),.1),)
    elif case=="end": events=(FundingEvent("a",bars.spec.end_exclusive,.1),)
    elif case=="duplicate": events=(events[0],events[0])
    elif case=="unordered": events=(FundingEvent("b",t.iloc[2],.1),events[0])
    with pytest.raises(ValueError): run_backtest(bars,signals,SignStrategy(),spec,events)


@pytest.mark.parametrize("stage",["close","open","funded","post_fill","rescued_open"])
def test_halts_preserve_residual_and_no_terminal_order(task10d_bars,task10d_signals,stage):
    close=np.full(5,100.)
    opens=np.full(5,100.)
    if stage=="close": close[1]=250.
    if stage in ("open","rescued_open"): opens[2]=300.
    bars=task10d_bars(closes=close,opens=opens)
    signals=task10d_signals(bars,np.full(5,-1.))
    kwargs={}
    events=None
    if stage=="funded":
        kwargs["funding_mode"]="provided"
        events=(FundingEvent("f",bars.frame.timestamp.iloc[2],200.),)
    if stage=="rescued_open":
        kwargs["funding_mode"]="provided"
        events=(FundingEvent("f",bars.frame.timestamp.iloc[2],-200.),)
    if stage=="post_fill": kwargs.update(fee_rate=3.,slippage_bps=1.)
    out=run_backtest(bars,signals,SignStrategy(),specification(initial_equity=1000.,**kwargs),events)
    assert out.metadata["runner_halted"]
    assert out.metadata["status"]=="completed_with_account_halt"
    assert out.account.quantity!=0
    assert out.decisions.kind.iloc[-1]=="no_action"
    assert out.engine_rows[-1].order is None
    assert out.ledger.runner_halted.iloc[-1]
    assert out.audits["status"]=="passed"
    if stage in ("close","rescued_open"):
        assert not out.metadata["engine_halted"]


def test_future_open_close_are_absent_from_strategy_context(task10d_bars,task10d_signals):
    seen=[]
    class Spy:
        def initialize(self): return ()
        def on_rebalance(self,c,state):
            seen.append(c)
            assert not hasattr(c,"targets") and not hasattr(c,"next_open")
            assert c.latest_completed_base_bar.available_at==c.decision_at
            return IdentityStrategy().on_rebalance(c,state)
    bars=task10d_bars(10)
    signals=task10d_signals(bars,np.ones(10))
    out=run_backtest(bars,signals,Spy(),specification())
    assert len(seen)==9
    for c in seen:
        prior=bars.frame.loc[bars.available_at.eq(c.decision_at)].iloc[0]
        assert c.latest_completed_base_bar.close==prior.close
        assert c.account.last_completed_mark==prior.close
    assert out.ledger.valuation_at.iloc[-1]==bars.spec.end_exclusive


@pytest.mark.parametrize("field,value",[("initial_equity",0.),("initial_equity",True),("fee_rate",-1.),
    ("slippage_bps",10000.),("base_minutes",60),("rebalance_minutes",75),("signal_minutes",True),
    ("instrument","ETHUSDT"),("terminal_policy","next_period"),("risk_policy","ignore"),("funding_mode","auto"),
    ("fill_policy","random"),("synthetic_fractions",[1.]),("schema_version",True)])
def test_invalid_spec(field,value):
    with pytest.raises(ValueError): specification(**{field:value})


def test_bad_source_frequency_coverage_and_partial_policy(task10d_bars,task10d_signals):
    bars=task10d_bars(8)
    signals=task10d_signals(bars)
    wrong=SignalFrame(signals.frame,signals.spec,signals.dataset_spec,"different")
    with pytest.raises(ValueError): run_backtest(bars,wrong,SignStrategy(),specification())
    with pytest.raises(ValueError): run_backtest(bars,signals,SignStrategy(),specification(signal_minutes=60))
    truncated=SignalFrame(signals.frame.iloc[:4],signals.spec,signals.dataset_spec,signals.source_identity)
    with pytest.raises(ValueError): run_backtest(bars,truncated,SignStrategy(),specification())
    with pytest.raises(ValueError):
        run_backtest(bars,signals,SignStrategy(),specification(fill_policy="synthetic_fractions",synthetic_fractions=(.25,)))


def test_missing_historical_authorization_and_manifest_are_denied(task10d_bars,task10d_signals):
    synthetic=task10d_bars(4)
    spec=DatasetSpec(synthetic.spec.start_inclusive,synthetic.spec.end_exclusive,"development_csv","invented",
                     relative_path="fixture.csv",manifest_relative_path="manifest.json")
    # All prices invented; no historical file opened.
    unapproved=ValidatedBars(synthetic.frame,spec)
    with pytest.raises(PermissionError):
        run_backtest(unapproved,task10d_signals(unapproved),SignStrategy(),specification())
    bars=ValidatedBars(synthetic.frame,spec,quality={"access_verified":True})
    signals=task10d_signals(bars)
    with pytest.raises(PermissionError,match="funding manifest"):
        run_backtest(bars,signals,SignStrategy(),specification(funding_mode="provided"),())
    m=FundingManifest(spec.start_inclusive,spec.end_exclusive,0,funding_events_sha256(()),"invented-test-approval")
    out=run_backtest(bars,signals,SignStrategy(),specification(funding_mode="provided",funding_manifest=m),())
    assert "approved provided" in out.metadata["funding_label"]
    with pytest.raises(ValueError):
        run_backtest(bars,signals,SignStrategy(),specification(funding_mode="provided",funding_manifest=replace(m,event_count=1)),())


def test_runner_ownership_and_no_io(task10d_bars,task10d_signals,monkeypatch):
    bars=task10d_bars(6)
    signals=task10d_signals(bars)
    import quant_research.analytics.performance
    def denied(*args,**kwargs): raise AssertionError("Runner attempted IO")
    with monkeypatch.context() as guard:
        guard.setattr(builtins,"open",denied)
        guard.setattr(Path,"open",denied)
        guard.setattr(socket.socket,"connect",denied)
        guard.setattr(pd,"read_csv",denied)
        out=run_backtest(bars,signals,SignStrategy(),specification())
    before=out.ledger
    returned=out.ledger
    returned.loc[1,"quantity"]=999
    assert_frame_equal(before,out.ledger)
    old=out.metadata
    out.metadata["runner_halted"]=True
    assert out.metadata==old
    original=out.audits
    out.audits["maximum_absolute_errors"]["inventory"]=999
    assert out.audits==original


def test_sma_first_fill_exactly_after_96_completed_bars(task10d_bars):
    bars=task10d_bars(closes=np.arange(1,111,dtype=float))
    signals=CloseSmaAlpha().compute(bars)
    out=run_backtest(bars,signals,SignStrategy(),specification())
    assert out.fills.timestamp.iloc[0]==bars.frame.timestamp.iloc[96]
    assert out.orders.source_signal_id.iloc[0]==signals.frame.signal_id.iloc[95]


@pytest.mark.parametrize("case",["wrong_time","wrong_source","bad_result"])
def test_bad_strategy_decisions_are_rejected(task10d_bars,task10d_signals,case):
    bars=task10d_bars(4)
    signals=task10d_signals(bars)
    class Bad:
        def initialize(self): return ()
        def on_rebalance(self,c,state):
            if case=="bad_result": return "invalid"
            s=c.latest_signal
            t=c.decision_at+pd.Timedelta(minutes=15) if case=="wrong_time" else c.decision_at
            d=StrategyDecision("target_weight",1.,t,"wrong" if case=="wrong_source" else s.signal_id,
                               "bad",source_signal_available_at=s.available_at)
            return d,state
    with pytest.raises(ValueError): run_backtest(bars,signals,Bad(),specification())


def test_short_series_empty_coarse_signals_and_trimmed_base(task10d_bars,task10d_signals):
    short=task10d_bars(1)
    with pytest.raises(ValueError): run_backtest(short,task10d_signals(short),SignStrategy(),specification())
    bars=task10d_bars(3)
    coarse=completed_bars(bars,60,bars.spec.end_exclusive)
    signals=task10d_signals(coarse)
    result=run_backtest(bars,signals,SignStrategy(),specification(signal_minutes=60))
    assert result.orders.empty and result.fills.empty and result.funding.empty
    assert tuple(result.orders.columns)==("timestamp","decision_bar_open","source_signal_id","target_weight","target_quantity",
                                         "quantity","reference_price","pre_trade_equity","cancelled_quantity")
    trimmed=ValidatedBars(bars.frame.iloc[:2],bars.spec,source_identity=bars.source_identity)
    with pytest.raises(ValueError): run_backtest(trimmed,signals,SignStrategy(),specification(signal_minutes=60))


def test_actual_partial_account_and_prior_costs_are_passed_to_strategy(task10d_bars,task10d_signals):
    snapshots=[]
    class Observe:
        def initialize(self): return ()
        def on_rebalance(self,c,state):
            snapshots.append(c.account)
            return IdentityStrategy().on_rebalance(c,state)
    bars=task10d_bars(closes=np.full(4,100.),opens=np.full(4,100.))
    signals=task10d_signals(bars,np.ones(4))
    result=run_backtest(bars,signals,Observe(),specification(fee_rate=.0004,slippage_bps=1.,
                        fill_policy="synthetic_fractions",synthetic_fractions=(1.,.25,0.,1.)))
    first=result.engine_rows[1]
    assert snapshots[1].actual_quantity==first.quantity==250.
    assert snapshots[1].entry_price==first.entry_price
    assert snapshots[1].cumulative_fees==first.cumulative_fees
    assert snapshots[1].equity_at_that_mark==result.ledger.equity.iloc[1]
    assert snapshots[2].actual_quantity==first.quantity
    assert result.engine_rows[2].cancelled_quantity==result.engine_rows[2].order.quantity


@pytest.mark.parametrize("value",[-.1,1.1,True,np.inf])
def test_invalid_fraction(value):
    with pytest.raises(ValueError):
        specification(fill_policy="synthetic_fractions",synthetic_fractions=(value,))


def test_historical_partial_fills_rejected_before_replay(task10d_bars,task10d_signals):
    synthetic=task10d_bars(4)
    d=DatasetSpec(synthetic.spec.start_inclusive,synthetic.spec.end_exclusive,"development_csv","invented",
                  relative_path="fixture.csv",manifest_relative_path="manifest.json")
    bars=ValidatedBars(synthetic.frame,d,quality={"access_verified":True})
    with pytest.raises(ValueError,match="Historical fill policy"):
        run_backtest(bars,task10d_signals(bars),SignStrategy(),
                     specification(fill_policy="synthetic_fractions",synthetic_fractions=(1.,)*4))


def test_funding_continues_on_residual_after_close_halt(task10d_bars,task10d_signals):
    bars=task10d_bars(closes=[100.,250.,100.,100.],opens=[100.]*4)
    signals=task10d_signals(bars,np.full(4,-1.))
    event=FundingEvent("after-halt",bars.frame.timestamp.iloc[2],-.01)
    result=run_backtest(bars,signals,SignStrategy(),specification(initial_equity=1000.,funding_mode="provided"),(event,))
    assert result.funding.held_quantity.iloc[0]==-10.
    assert result.funding.cash_flow.iloc[0]==.1
    assert result.ledger.runner_halted.iloc[2:].all()
    assert result.engine_rows[2].order is None
    assert result.ledger.equity.iloc[-1]==pytest.approx(1000.1)
    assert result.account.quantity==-10.

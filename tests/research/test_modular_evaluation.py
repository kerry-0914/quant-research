"""Invented research labels, identity joins and retrospective diagnostics only."""
import importlib.util
from pathlib import Path
from dataclasses import replace
import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from quant_research.alphas.base import SignalFrame
from quant_research.alphas.close_sma import CloseSmaAlpha
from quant_research.data.resampling import completed_bars
from quant_research.research.evaluation import ForwardTarget, NextOpenCloseTarget, TargetFrame, Regime, evaluate
from quant_research.research.forward_returns import tradable_forward_return
from quant_research.strategies.base import StrategyContext, AccountView
from quant_research.strategies.sign import SignStrategy


@pytest.mark.parametrize("H",[1,2,4,16])
@pytest.mark.parametrize("frequency",[15,60,240,1440])
def test_targets_against_independent_boundary_formula(task10d_bars,task10d_signals,H,frequency):
    bars=task10d_bars(4*frequency//15+20)
    coarse=completed_bars(bars,frequency,bars.spec.end_exclusive)
    signals=task10d_signals(coarse)
    target=NextOpenCloseTarget(H)
    assert isinstance(target,ForwardTarget)
    out=target.compute(bars,signals).frame
    data=bars.frame.set_index("timestamp")
    for row in out.itertuples():
        assert row.exit_at==row.entry_at+pd.Timedelta(minutes=15*H)
        if row.status=="valid":
            expected=data.loc[row.exit_at-pd.Timedelta(minutes=15),"close"]/data.loc[row.entry_at,"open"]-1
            assert row.target_value==expected
        else:
            assert row.status=="unsupported_tail" and np.isnan(row.target_value)
    if frequency==15:
        np.testing.assert_array_equal(out.target_value,tradable_forward_return(bars.frame,H))
    assert out.exit_at.iloc[-1] >= out.entry_at.iloc[-1]


def test_final_in_period_close_supported_no_later_open(task10d_bars,task10d_signals):
    bars=task10d_bars(4)
    target=NextOpenCloseTarget(1).compute(bars,task10d_signals(bars)).frame
    assert target.status.tolist()==["valid","valid","valid","unsupported_tail"]
    assert target.exit_at.iloc[-2]==bars.spec.end_exclusive
    assert target.entry_at.iloc[-1]==bars.spec.end_exclusive


def test_source_mismatch_order_and_ownership(task10d_bars,task10d_signals):
    bars=task10d_bars(30)
    signals=task10d_signals(bars)
    target=NextOpenCloseTarget(2).compute(bars,signals)
    before=target.frame
    returned=target.frame
    returned.loc[0,"target_value"]=123
    assert_frame_equal(before,target.frame)
    copy=before.copy()
    new=TargetFrame(copy,signals,target.target_id,2)
    copy.loc[0,"target_value"]=99
    assert_frame_equal(new.frame,before)
    changed=bars.frame
    changed["volume"]+=1.
    different=task10d_bars(frame=changed)
    with pytest.raises(ValueError): NextOpenCloseTarget(2).compute(different,signals)
    f=before.iloc[::-1]
    with pytest.raises(ValueError): TargetFrame(f,signals,target.target_id,2)
    other=SignalFrame(signals.frame,signals.spec,signals.dataset_spec,"wrong-source")
    with pytest.raises(ValueError): evaluate(other,target)


@pytest.mark.parametrize("change",["columns","entry","exit","nan","tail","status","H","bool_H","naive"])
def test_invalid_target_frames(task10d_bars,task10d_signals,change):
    bars=task10d_bars(10)
    signals=task10d_signals(bars)
    target=NextOpenCloseTarget(2).compute(bars,signals)
    f=target.frame
    if change=="columns": f["future_price"]=10
    elif change=="entry": f.loc[0,"entry_at"]+=pd.Timedelta(minutes=15)
    elif change=="exit": f.loc[0,"exit_at"]+=pd.Timedelta(minutes=15)
    elif change=="nan": f.loc[0,"target_value"]=np.nan
    elif change=="tail": f.loc[9,"target_value"]=0.
    elif change=="status": f.loc[0,"status"]="unavailable"
    elif change=="H": f["H"]=3
    elif change=="bool_H": f["H"]=True
    elif change=="naive": f["entry_at"]=f.entry_at.dt.tz_localize(None)
    with pytest.raises(ValueError): TargetFrame(f,signals,target.target_id,2)


@pytest.mark.parametrize("H",[0,-1,True,1.])
def test_invalid_horizon(H):
    with pytest.raises(ValueError): NextOpenCloseTarget(H)


def test_summary_global_quintiles_and_distributions_match_reference(task10d_bars,task10d_signals,monkeypatch):
    r=Path(__file__).resolve().parents[2]
    monkeypatch.syspath_prepend(str(r/"scripts"))
    spec=importlib.util.spec_from_file_location("task10d_summary_reference",r/"scripts/research_btc_momentum.py")
    old=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    bars=task10d_bars(300,start="2020-12-31")
    alpha=np.arange(300,dtype=float)-149
    signals=task10d_signals(bars,alpha)
    target=NextOpenCloseTarget(4).compute(bars,signals)
    out=evaluate(signals,target)
    pairs=out.pairs
    ref=pairs.rename(columns={"alpha":"momentum","target":"forward_return"})
    actual=out.diagnostics.loc[out.diagnostics.group.eq("full")].iloc[0]
    for key,value in old.summarize(ref).items():
        np.testing.assert_allclose(actual[key],value,rtol=0,atol=1e-14,equal_nan=True)
    for key,value in old.quantile_summary(ref).items():
        if isinstance(value,str): assert actual[key]==value
        else: np.testing.assert_allclose(actual[key],value,rtol=0,atol=1e-14,equal_nan=True)
    assert actual.ordinary_spread_bps==(actual.Q5_mean-actual.Q1_mean)*10000
    for year in ("2020","2021"):
        annual=out.diagnostics.loc[out.diagnostics.group.eq(year)].iloc[0]
        selected=pairs.loc[pairs.timestamp.dt.year.eq(int(year))]
        assert annual.n_obs==len(selected)
        for q in range(1,6):
            assert annual[f"Q{q}_n"]==selected["quantile"].eq(q-1).sum()
    assert out.diagnostics.loc[out.diagnostics.group.eq("2020"),"n_cross_year_targets"].iloc[0]>0
    assert actual.n_unsupported_tail==4
    before=out.pairs
    returned_pairs=out.pairs
    returned_pairs.loc[0,"target"]=999
    assert_frame_equal(before,out.pairs)
    before_d=out.diagnostics
    returned_diagnostics=out.diagnostics
    returned_diagnostics.loc[0,"pearson"]=100
    assert_frame_equal(before_d,out.diagnostics)


@pytest.mark.parametrize("kind",["ties","constant","short","warmup"])
def test_unavailable_diagnostics_and_tied_spearman(task10d_bars,task10d_signals,kind):
    bars=task10d_bars(40 if kind!="short" else 4)
    if kind=="warmup": signals=CloseSmaAlpha().compute(bars)
    else:
        values=np.arange(len(bars.frame))//4 if kind=="ties" else np.ones(len(bars.frame))
        signals=task10d_signals(bars,values)
    out=evaluate(signals,NextOpenCloseTarget(1).compute(bars,signals))
    full=out.diagnostics.iloc[0]
    assert len(out.diagnostics)==2 # full plus calendar year, even all unavailable
    if kind=="ties":
        expected=out.pairs.alpha.rank(method="average").corr(out.pairs.target.rank(method="average"))
        assert full.spearman==expected
    else:
        assert np.isnan(full.pearson)
        assert full.quantile_status.startswith("unavailable")
        assert full.unassigned==full.n_obs
    if kind=="warmup":
        assert full.n_obs==0 and full.n_warmup==40 and full.n_unpaired==40


def test_predeclared_regimes_and_missing_counts(task10d_bars,task10d_signals):
    bars=task10d_bars(20)
    values=np.arange(20,dtype=float)
    values[3]=np.nan
    statuses=["valid"]*20
    statuses[3]="unavailable"
    signals=task10d_signals(bars,values,statuses)
    target=NextOpenCloseTarget(2).compute(bars,signals)
    midpoint=bars.available_at.iloc[9]
    regimes=(Regime("early",bars.spec.start_inclusive,midpoint),
             Regime("later",midpoint,bars.spec.end_exclusive))
    result=evaluate(signals,target,regimes)
    full=result.diagnostics.iloc[0]
    assert full.n_unavailable_signal==1 and full.n_unsupported_tail==2 and full.n_unpaired==3
    assert result.diagnostics.group_kind.eq("regime").sum()==2
    with pytest.raises(ValueError): evaluate(signals,target,(regimes[0],regimes[0]))
    overlapping=(regimes[0],Regime("overlap",bars.spec.start_inclusive,bars.spec.end_exclusive))
    with pytest.raises(ValueError): evaluate(signals,target,overlapping)
    with pytest.raises(ValueError): evaluate(signals,target,[regimes[0]])


def test_labels_cannot_affect_strategy(task10d_bars):
    bars=task10d_bars()
    signals=CloseSmaAlpha().compute(bars)
    t=bars.available_at.iloc[100]
    c=StrategyContext(t,signals.latest(t),"valid",AccountView(0.,0.,1000.,100.,1000.),None)
    strategy=SignStrategy()
    before=strategy.on_rebalance(c,strategy.initialize())
    research=evaluate(signals,NextOpenCloseTarget(2).compute(bars,signals))
    returned_pairs=research.pairs
    returned_pairs["target"]=-1e9
    assert strategy.on_rebalance(c,strategy.initialize())==before
    with pytest.raises(ValueError):
        replace(c,latest_signal=research.pairs)


def test_empty_completed_signals_keep_all_calendar_years(task10d_bars):
    bars=task10d_bars(8,start="2020-12-31 23:00")
    coarse=completed_bars(bars,1440,bars.spec.end_exclusive)
    signals=CloseSmaAlpha(signal_minutes=1440).compute(coarse)
    assert signals.frame.empty
    targets=NextOpenCloseTarget(1).compute(bars,signals)
    out=evaluate(signals,targets)
    assert out.pairs.empty
    assert out.diagnostics.group.tolist()==["full","2020","2021"]
    assert out.diagnostics.n_obs.eq(0).all()


def test_constant_target_has_unavailable_correlations(task10d_bars,task10d_signals):
    bars=task10d_bars(closes=np.full(20,100.),opens=np.full(20,100.))
    signals=task10d_signals(bars)
    out=evaluate(signals,NextOpenCloseTarget(1).compute(bars,signals))
    assert out.diagnostics.correlation_status.eq("unavailable: constant paired column").all()
    assert out.diagnostics.pearson.isna().all()
    assert out.diagnostics.n_directional.eq(0).all()
    assert out.diagnostics.hit_rate.isna().all()

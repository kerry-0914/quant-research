"""Independent hand metrics and audit tampering tests on invented ledgers."""
from dataclasses import replace
import json
import math

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from quant_research.analytics.performance import AnalyticsSpec, calendar_returns, drawdown, performance_metrics, execution_metrics, reconcile
from quant_research.backtest.runner import BacktestSpec, run_backtest
from quant_research.strategies.sign import SignStrategy


def ledger_for(equity,initial=100.,start="2020-01-01"):
    values=np.asarray(equity,dtype=float)
    times=pd.date_range(start,periods=len(values),freq="15min",tz="UTC")
    spec=AnalyticsSpec(initial,times[0],times[-1]+pd.Timedelta(minutes=15))
    ledger=pd.DataFrame(dict(timestamp=times,valuation_at=times+pd.Timedelta(minutes=15),initial_equity=initial,
        funding_label=spec.funding_label,equity=values,unfunded_open_equity=values,pre_trade_equity=values,
        open_equity=values,cumulative_fees=0.,cumulative_slippage=0.,cumulative_funding=0.))
    return ledger,spec


def test_daily_returns_sharpe_volatility_and_CAGR_hand_calculation():
    # All 15m calendar rows remain present, with hand-set daily endpoints.
    values=np.r_[np.full(96,110.),np.full(96,99.),np.full(96,118.8)]
    ledger,spec=ledger_for(values)
    daily=calendar_returns(ledger,spec)
    expected=np.array([.1,-.1,.2])
    np.testing.assert_allclose(daily["return"],expected,atol=1e-15,rtol=0)
    metrics=performance_metrics(ledger,spec)
    assert metrics["total_return"]==pytest.approx(.188)
    assert metrics["annualized_sharpe"]==pytest.approx(expected.mean()/expected.std(ddof=1)*math.sqrt(365))
    assert metrics["annualized_volatility"]==pytest.approx(expected.std(ddof=1)*math.sqrt(365))
    assert metrics["annualized_return"]==pytest.approx((118.8/100)**(365/3)-1,rel=1e-12)
    assert metrics["daily_count"]==3
    assert metrics["sharpe_status"]=="available"
    json.dumps(metrics,allow_nan=False)


@pytest.mark.parametrize("frequency,expected",[("day",["2020-12-31","2021-01-01"]),
                                             ("month",["2020-12","2021-01"]),("year",["2020","2021"])])
def test_UTC_open_date_calendar_ratios_include_last_close(frequency,expected):
    ledger,spec=ledger_for([100.,110.,121.,121.],start="2020-12-31 23:30")
    output=calendar_returns(ledger,spec,frequency)
    assert output.period.tolist()==expected
    np.testing.assert_allclose(output["return"],[.1,.1])
    assert output.valuation_at.iloc[0]==pd.Timestamp("2021-01-01",tz="UTC")
    assert output.first_bar.iloc[1]==pd.Timestamp("2021-01-01",tz="UTC")
    assert output.starting_equity.tolist()==[100.,110.]


@pytest.mark.parametrize("values,peak,trough,recovery,loss",[
    ([90.,80.,100.,100.],"00:00","00:30","00:45",.2),
    ([110.,100.,110.,88.,88.,120.],"00:45","01:00","01:30",.2),
    ([100.,90.,80.,90.],"00:15","00:45",None,.2),
    ([-50.,20.,30.],"00:00","00:15",None,1.5)])
def test_drawdown_includes_initial_earliest_trough_latest_equal_peak(values,peak,trough,recovery,loss):
    ledger,spec=ledger_for(values)
    result=drawdown(ledger,spec)
    assert result["max_drawdown"]==pytest.approx(loss)
    def stamp(time): return pd.Timestamp("2020-01-01 "+time,tz="UTC").isoformat()
    assert result["drawdown_peak"]==stamp(peak)
    assert result["drawdown_trough"]==stamp(trough)
    assert result["drawdown_recovery"]==(stamp(recovery) if recovery else None)


def test_flat_zero_variance_and_single_day_are_explicitly_unavailable():
    ledger,spec=ledger_for(np.full(192,100.))
    result=performance_metrics(ledger,spec)
    assert result["total_return"]==0.
    assert result["annualized_sharpe"] is None
    assert result["sharpe_status"]=="unavailable: zero daily variance"
    assert result["annualized_volatility"]==0.
    daily=calendar_returns(ledger,spec)
    assert daily["return"].eq(0).all()
    ledger,spec=ledger_for([100.,101.])
    assert performance_metrics(ledger,spec)["sharpe_status"]=="unavailable: fewer than 2 daily returns"


@pytest.mark.parametrize("location",["equity","unfunded_open_equity","pre_trade_equity","open_equity"])
def test_any_nonpositive_valuation_invalidates_return_summaries_after_recovery(location):
    ledger,spec=ledger_for(np.full(288,110.))
    ledger.loc[100,location]=-1.
    daily=calendar_returns(ledger,spec)
    assert daily.return_status.tolist()==["available","unavailable: nonpositive equity","unavailable: nonpositive equity"]
    assert daily["return"].iloc[1:].isna().all()
    metrics=performance_metrics(ledger,spec)
    assert metrics["total_return"] is None and metrics["annualized_return"] is None
    assert metrics["annualized_sharpe"] is None and metrics["daily_mean"] is None
    assert metrics["net_pnl"]==10.
    json.dumps(metrics,allow_nan=False)


@pytest.mark.parametrize("days",[19,20,99,100])
def test_linear_quantiles_and_worst_ceil_tail_means(days):
    daily_returns=np.linspace(-.02,.03,days)
    endpoints=100*np.cumprod(1+daily_returns)
    ledger,spec=ledger_for(np.repeat(endpoints,96))
    out=performance_metrics(ledger,spec)
    for p in spec.quantiles:
        assert out[f"daily_quantile_{format(p,'.8g')}"]==pytest.approx(np.quantile(daily_returns,p,method="linear"),abs=1e-14)
    for p in spec.tail_fractions:
        k=math.ceil(p*days)
        key=f"tail_{format(p,'.8g')}"
        assert out[key+"_count"]==k
        if days>=math.ceil(1/p):
            assert out[key+"_signed_mean"]==pytest.approx(np.sort(daily_returns)[:k].mean(),abs=1e-14)
        else: assert out[key+"_signed_mean"] is None


@pytest.mark.parametrize("capital",[1000.,100000.,250000.])
def test_turnover_reversal_costs_exposure_gross_net_funding_and_reconcile(task10d_bars,task10d_signals,capital):
    from quant_research.backtest.ledger import FundingEvent
    bars=task10d_bars(closes=np.full(5,100.),opens=np.full(5,100.))
    signals=task10d_signals(bars,[1,-1,0,1,1])
    event=FundingEvent("f",bars.frame.timestamp.iloc[2],-.01)
    out=run_backtest(bars,signals,SignStrategy(),BacktestSpec(capital,.0004,1.,funding_mode="provided"),(event,))
    spec=AnalyticsSpec(capital,bars.spec.start_inclusive,bars.spec.end_exclusive,funding_label=out.metadata["funding_label"])
    execution=execution_metrics(out.ledger,spec)
    expected=sum(abs(row.fill.quantity*row.fill.price)/row.pre_trade_equity for row in out.engine_rows if row.fill)
    assert execution["turnover"]==expected
    assert execution["average_daily_turnover"]==expected
    assert execution["reversals"]==1
    assert execution["flat_time_fraction"]==3/5
    metrics=performance_metrics(out.ledger,spec)
    assert metrics["same_path_gross_pnl"]==pytest.approx(metrics["net_pnl"]+metrics["fees"]+metrics["slippage"])
    assert metrics["reference_price_pnl_excluding_funding"]==pytest.approx(0.,abs=1e-8)
    assert reconcile(out.ledger,spec)["status"]=="passed"
    assert metrics["same_path_gross_pnl"]==pytest.approx(metrics["funding"],abs=1e-8)
    assert not {"win_rate","profit_factor","average_holding_time"}.intersection(metrics)
    json.dumps(execution,allow_nan=False)


@pytest.mark.parametrize("column",["quantity","cash","entry_price","unrealized_pnl","equity","open_equity",
                                  "pre_trade_equity","cumulative_fees","fee","slippage","funding",
                                  "fill_quantity","cancelled_quantity","executed_notional","long_gross"])
def test_reconciliation_rejects_tampered_evidence(task10d_bars,task10d_signals,column):
    bars=task10d_bars(6)
    out=run_backtest(bars,task10d_signals(bars,np.ones(6)),SignStrategy(),BacktestSpec(1000.,.0004,1.,funding_mode="provided"),())
    spec=AnalyticsSpec(1000.,bars.spec.start_inclusive,bars.spec.end_exclusive,funding_label=out.metadata["funding_label"])
    ledger=out.ledger
    ledger.loc[1,column]+=1.
    with pytest.raises(ArithmeticError): reconcile(ledger,spec)


@pytest.mark.parametrize("change",["initial","missing_row","reversed","naive","future_valuation","inf","bool","funding_label"])
def test_invalid_ledger_metadata_or_values(change):
    ledger,spec=ledger_for([100.,110.,121.])
    if change=="initial": spec=replace(spec,initial_equity=1000.)
    elif change=="missing_row": ledger=ledger.drop(index=1)
    elif change=="reversed": ledger=ledger.iloc[::-1]
    elif change=="naive": ledger["timestamp"]=ledger.timestamp.dt.tz_localize(None)
    elif change=="future_valuation": ledger.loc[1,"valuation_at"]+=pd.Timedelta(minutes=15)
    elif change=="inf": ledger.loc[1,"equity"]=np.inf
    elif change=="bool": ledger["equity"]=True
    elif change=="funding_label": ledger["funding_label"]="unknown"
    with pytest.raises(ValueError): performance_metrics(ledger,spec)


@pytest.mark.parametrize("field,value",[("initial_equity",0.),("initial_equity",True),("base_minutes",60),
    ("annualization_days",252),("risk_free_rate",.01),("tail_fractions",[.01]),("quantiles",(.5,.5)),
    ("funding_label","net"),("schema_version",True)])
def test_invalid_analytics_spec(field,value):
    kwargs=dict(initial_equity=100.,period_start=pd.Timestamp("2020",tz="UTC"),period_end=pd.Timestamp("2020-01-02",tz="UTC"))
    kwargs[field]=value
    with pytest.raises(ValueError): AnalyticsSpec(**kwargs)


def test_analytics_do_not_mutate_inputs():
    ledger,spec=ledger_for([100.,110.,100.])
    before=ledger.copy(deep=True)
    performance_metrics(ledger,spec)
    calendar_returns(ledger,spec)
    drawdown(ledger,spec)
    assert_frame_equal(ledger,before)


def test_annualized_overflow_is_explicitly_unavailable():
    ledger,spec=ledger_for([100.,10000.])
    out=performance_metrics(ledger,spec)
    assert out["total_return"]==99.
    assert out["annualized_return"] is None
    assert out["annualized_return_status"]=="unavailable: numerical overflow"
    json.dumps(out,allow_nan=False)


def test_prior_warmup_flat_days_included_in_turnover_denominator(task10d_bars):
    from quant_research.alphas.close_sma import CloseSmaAlpha
    bars=task10d_bars(closes=np.arange(1,193,dtype=float))
    result=run_backtest(bars,CloseSmaAlpha().compute(bars),SignStrategy(),BacktestSpec(1000.,.0004,1.))
    spec=AnalyticsSpec(1000.,bars.spec.start_inclusive,bars.spec.end_exclusive)
    daily=calendar_returns(result.ledger,spec)
    assert len(daily)==2 and daily["return"].iloc[0]==0.
    assert execution_metrics(result.ledger,spec)["average_daily_turnover"]==execution_metrics(result.ledger,spec)["turnover"]/2


def test_legacy_metric_definitions_on_positive_synthetic_domain(task10d_bars,task10d_signals):
    from quant_research.backtest.performance import calendar_equity, drawdown as old_drawdown, performance_metrics as old_metrics
    from quant_research.backtest.development import replay
    from quant_research.backtest.execution import FillModel
    bars=task10d_bars(288)
    targets=np.resize([1.,-1.,0.,.5],288)
    # Identity means direct fractional targets in the legacy oracle.
    from quant_research.strategies.base import StrategyDecision
    class Identity:
        def initialize(self): return ()
        def on_rebalance(self,c,state):
            s=c.latest_signal
            return StrategyDecision("target_weight",s.value,c.decision_at,s.signal_id,"identity",
                                    source_signal_available_at=s.available_at),state
    result=run_backtest(bars,task10d_signals(bars,targets),Identity(),BacktestSpec(100000.,.0004,1.))
    legacy=replay(bars.frame,pd.Series(targets),FillModel(.0004,1.))
    spec=AnalyticsSpec(100000.,bars.spec.start_inclusive,bars.spec.end_exclusive)
    new=performance_metrics(result.ledger,spec)
    old=old_metrics(legacy,"equity",supplemental_cagr=True)
    for new_key,old_key in [("total_return","total_return"),("annualized_sharpe","annualized_sharpe"),
                            ("daily_mean","daily_mean"),("daily_sample_std","daily_sample_std"),
                            ("worst_daily_return","worst_daily_return"),("max_drawdown","max_drawdown"),
                            ("annualized_return","supplemental_cagr_365")]:
        np.testing.assert_allclose(new[new_key],old[old_key],rtol=1e-12,atol=1e-8)
    for frequency in ("day","month","year"):
        np.testing.assert_allclose(calendar_returns(result.ledger,spec,frequency)["return"],
                                   calendar_equity(legacy,"equity",frequency)["return"],rtol=1e-12,atol=1e-8)
    for key,value in old_drawdown(legacy.equity.to_numpy(),legacy.timestamp).items():
        actual=drawdown(result.ledger,spec)[key]
        if isinstance(value,float): assert actual==pytest.approx(value,rel=1e-12,abs=1e-8)
        else: assert actual==value


def test_reconciliation_bound_is_scale_aware_and_not_trading_epsilon(task10d_bars,task10d_signals):
    bars=task10d_bars(4)
    result=run_backtest(bars,task10d_signals(bars,[1e-15]*4),
                        SignStrategy(),BacktestSpec(250000.,0.,0.))
    # Tiny nonzero alpha still means a full long sign intention.
    assert result.orders.target_weight.iloc[0]==1.
    spec=AnalyticsSpec(250000.,bars.spec.start_inclusive,bars.spec.end_exclusive)
    ledger=result.ledger
    ledger.loc[1,"equity"]+=1e-6
    assert reconcile(ledger,spec)["status"]=="passed"
    ledger.loc[1,"equity"]+=.001
    with pytest.raises(ArithmeticError,match="failed at"): reconcile(ledger,spec)


def test_exposure_and_return_metrics_do_not_drop_halted_dates(task10d_bars,task10d_signals):
    bars=task10d_bars(closes=[100.,250.,100.,100.],opens=[100.]*4)
    result=run_backtest(bars,task10d_signals(bars,[-1.]*4),SignStrategy(),BacktestSpec(1000.,0.,0.))
    spec=AnalyticsSpec(1000.,bars.spec.start_inclusive,bars.spec.end_exclusive)
    metrics=execution_metrics(result.ledger,spec)
    assert metrics["mean_absolute_exposure"] is None
    assert metrics["exposure_status"]=="unavailable: nonpositive equity"
    assert metrics["short_time_fraction"]==.75
    assert metrics["terminal_residual"]==-10.
    assert performance_metrics(result.ledger,spec)["total_return"] is None


@pytest.mark.parametrize("field,value",[("instrument","ETHUSDT"),("base_minutes",60),("schema_version",True)])
def test_ledger_identity_cannot_be_mislabeled(field,value):
    ledger,spec=ledger_for([100.,110.,100.])
    ledger[field]=value
    with pytest.raises(ValueError): performance_metrics(ledger,spec)


@pytest.mark.parametrize("column",["turnover","actual_weight","close_weight"])
def test_reconcile_validates_ratios_against_account_evidence(task10d_bars,task10d_signals,column):
    bars=task10d_bars(4)
    out=run_backtest(bars,task10d_signals(bars,[1.]*4),SignStrategy(),BacktestSpec(1000.,0.,0.))
    spec=AnalyticsSpec(1000.,bars.spec.start_inclusive,bars.spec.end_exclusive)
    ledger=out.ledger
    ledger.loc[1,column]+=.1
    with pytest.raises(ArithmeticError): reconcile(ledger,spec)


def test_excluded_funding_rejects_nonzero_cumulative_funding():
    ledger,spec=ledger_for([100.,110.,100.])
    ledger["cumulative_funding"]=1.
    with pytest.raises(ValueError,match="Excluded funding"): performance_metrics(ledger,spec)


def test_new_production_imports_do_not_depend_on_frozen_configuration():
    import ast
    from pathlib import Path
    root=Path(__file__).resolve().parents[2]
    for name in ("backtest/runner.py","analytics/performance.py"):
        tree=ast.parse((root/"src/quant_research"/name).read_text())
        imports=[n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
        assert not any(module and module.endswith(("config","development","research.evaluation","research.inference")) for module in imports)
    tree=ast.parse((root/"src/quant_research/analytics/__init__.py").read_text())
    assert len(tree.body)==1 and isinstance(tree.body[0],ast.Expr)


def test_analytics_have_no_file_or_network_io(monkeypatch):
    import builtins
    from pathlib import Path
    import socket
    ledger,spec=ledger_for(np.full(192,100.))
    def denied(*args,**kwargs): raise AssertionError("Analytics attempted IO")
    with monkeypatch.context() as guard:
        guard.setattr(builtins,"open",denied)
        guard.setattr(Path,"open",denied)
        guard.setattr(socket.socket,"connect",denied)
        performance_metrics(ledger,spec)
        calendar_returns(ledger,spec)
        drawdown(ledger,spec)

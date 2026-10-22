"""Synthetic end-to-end checks; no historical data access."""

import numpy as np
import pandas as pd
import pytest

from quant_research.backtest.development import checked_candles, prepare_development, replay, SCENARIOS
from quant_research.backtest.execution import FillModel
from quant_research.backtest.performance import calendar_equity, drawdown, execution_metrics, performance_metrics
from quant_research.research.features import trailing_momentum
from quant_research.research.rolling_rank import rolling_rank_reversal_alpha


def candles(opens, closes=None, start="2000-01-01"):
    opens = np.array(opens, dtype=float)
    closes = opens.copy() if closes is None else np.array(closes, dtype=float)
    return pd.DataFrame(dict(timestamp=pd.date_range(start, periods=len(opens), freq="15min", tz="UTC"),
                             open=opens, high=np.maximum(opens, closes)+1,
                             low=np.minimum(opens, closes)-1, close=closes, volume=1.))


def test_manual_gap_reversal_and_terminal_close():
    data = candles([100,100,120,100], [100,110,110,150])
    weights = pd.Series([.5,-.5,1.,1.])
    result = replay(data, weights, FillModel(0,0))
    # +500 at100; gap120 marks110000; reverse to -458 1/3.
    # Terminal open100 closes before final close150 can affect the account.
    assert result.equity.to_list() == pytest.approx([100000,105000,114583.33333333333,119166.66666666667])
    assert result.quantity.to_list() == pytest.approx([0,500,-458.3333333333333,0])
    assert result.fill_quantity.to_list() == pytest.approx([0,500,-958.3333333333333,458.3333333333333])
    assert result.long_gross.sum() == pytest.approx(10000)
    assert result.short_gross.sum() == pytest.approx(9166.666666666667)
    assert result.terminal_override.to_list() == [False,False,False,True]
    assert result.applied_target.iloc[-1] == 0
    pd.testing.assert_frame_equal(result, replay(data, weights, FillModel(0,0)), check_exact=True)
    assert execution_metrics(result)['contribution_reconciliation_error'] == pytest.approx(0,abs=1e-9)


def test_manual_costs_missing_target_and_same_path_gross():
    result = replay(candles([100,100,110,110], [100,100,110,200]),
                    pd.Series([.5,np.nan,1.,-1.]), FillModel(.001,100))
    # Buy500@101 fee50.5; missing preserves holdings; sell500@108.9 fee54.45.
    assert result.quantity.to_list() == [0,500,500,0]
    assert result.equity.to_list() == pytest.approx([100000,99449.5,104449.5,103845.05])
    assert result.same_path_gross_equity.iloc[-1] == pytest.approx(105000)
    assert result.fee.sum() == pytest.approx(104.95)
    assert result.slippage.sum() == pytest.approx(1050)
    assert result.long_fee.sum() == pytest.approx(104.95)
    assert result.long_slippage.sum() == pytest.approx(1050)
    assert result.short_fee.sum() == 0 and result.short_gross.sum() == 0
    assert result.status.iloc[2] == 'no_decision'
    assert result.cumulative_funding.eq(0).all()


def test_cost_allocation_on_reversal_with_independent_numbers():
    result = replay(candles([100]*4), pd.Series([.5,-.5,1.,0.]), FillModel(.001,0))
    # Entry fee50; reverse from+500 to-499.75, fee99.975 split50/49.975; exit49.975.
    assert result.equity.iloc[-1] == pytest.approx(99800.05)
    assert result.long_fee.sum() == pytest.approx(100)
    assert result.short_fee.sum() == pytest.approx(99.95)
    assert result.fee.to_list() == pytest.approx([0,50,99.975,49.975])
    np.testing.assert_allclose(result.same_path_gross_equity,100000)


def test_separate_gross_replay_has_own_quantities():
    data, weights = candles([100,100,110,120]), pd.Series([.5,-.5,1.,0.])
    gross = replay(data, weights, FillModel(0,0))
    adjusted = replay(data, weights, FillModel(.0004,1))
    assert gross.quantity.iloc[2] != adjusted.quantity.iloc[2]
    assert abs(gross.equity.iloc[-1]-adjusted.same_path_gross_equity.iloc[-1]) > .01
    np.testing.assert_allclose(adjusted.same_path_gross_equity,
                               adjusted.equity+adjusted.cumulative_fees+adjusted.cumulative_slippage)
    assert len(SCENARIOS)==4


def test_alignment_future_close_does_not_change_current_fill():
    data, weights = candles([100]*5), pd.Series([np.nan,.5,-.5,1.,0.])
    a = replay(data, weights, FillModel(.0004,1))
    changed = data.copy()
    changed.loc[2,'close'], changed.loc[2,'high'] = 200,201
    b = replay(changed,weights,FillModel(.0004,1))
    assert a.fill_quantity.iloc[2] == b.fill_quantity.iloc[2] == 500
    assert a.fill_price.iloc[2] == b.fill_price.iloc[2]
    assert a.equity.iloc[2] != b.equity.iloc[2]
    filled=a.loc[a.fill_quantity.ne(0)]
    assert (filled.signal_bar_open+pd.Timedelta(minutes=15)).equals(filled.timestamp)
    assert filled.decision_available_at.equals(filled.timestamp)
    assert a.fill_quantity.iloc[:2].eq(0).all()


def test_frozen_alpha_prefix_invariance_and_first_fill():
    data=candles(100+np.arange(8662)/100)
    alpha=rolling_rank_reversal_alpha(trailing_momentum(data,16),8640)
    changed=data.copy()
    changed.loc[8658:,'close']+=50
    changed.loc[8658:,'high']+=50
    other=rolling_rank_reversal_alpha(trailing_momentum(changed,16),8640)
    pd.testing.assert_series_equal(alpha.iloc[:8658],other.iloc[:8658])
    result=replay(data,alpha,FillModel(0,0))
    assert alpha.first_valid_index()==8656
    assert result.fill_quantity.iloc[:8657].eq(0).all()
    assert result.fill_quantity.iloc[8657]!=0
    assert result.quantity.iloc[-1]==0
    active=execution_metrics(result.iloc[8657:])
    assert active['raw_target_count']==5 # includes first active row's prior signal


@pytest.mark.parametrize('mutation',['gap','zero','infinite','duplicate','off_grid'])
def test_invalid_candles_fail_without_repair(mutation):
    data=candles([100]*4)
    if mutation=='gap': data=data.drop(1)
    if mutation=='zero': data.loc[1,'low']=0
    if mutation=='infinite': data.loc[1,'high']=np.inf
    if mutation=='duplicate': data.loc[1,'timestamp']=data.timestamp.iloc[0]
    if mutation=='off_grid': data.timestamp+=pd.Timedelta(minutes=1)
    with pytest.raises(ValueError): checked_candles(data)


def test_oos_and_incomplete_development_rejected():
    with pytest.raises(ValueError,match='OOS'):
        replay(candles([100]*3,start='2024-12-31 23:45'),pd.Series([.5]*3),FillModel(0,0))
    with pytest.raises(ValueError,match='Development'):
        prepare_development(candles([100]*3,start='2020-01-01'))
    with pytest.raises(ValueError,match='align'):
        replay(candles([100]*3),pd.Series([.5]*3,index=[1,2,3]),FillModel(0,0))


def test_nonpositive_close_and_latched_open_halt_retain_evidence():
    result=replay(candles([100,100,300,50],[100,300,300,50]),pd.Series([-1.,0.,0.,0.]),FillModel(0,0))
    assert result.equity.iloc[1]==-100000
    assert result.halted.to_list()==[False,False,True,True]
    assert result.quantity.iloc[-1]==-1000 # terminal refused despite marked recovery
    m=performance_metrics(result,'equity',supplemental_cagr=True)
    assert not m['valid_positive_equity']
    assert np.isnan(m['total_return']) and np.isnan(m['annualized_sharpe'])
    assert m['max_drawdown']==2
    assert execution_metrics(result)['halt_transitions']==1


def metric_ledger(equities,start='2000-01-01',freq='D'):
    df=pd.DataFrame({'timestamp':pd.date_range(start,periods=len(equities),freq=freq,tz='UTC'),'equity':equities})
    for name in 'fee slippage turnover executed_notional long_gross short_gross long_fee short_fee long_slippage short_slippage'.split():
        df[name]=0.
    return df


def test_calendar_utc_open_day_and_boundary_compounding():
    result=replay(candles([100,100,110,121],[100,110,121,200],start='2000-12-31 23:30'),
                  pd.Series([1.,1.,1.,1.]),FillModel(0,0))
    daily=calendar_equity(result,'equity','day')
    assert daily.period.to_list()==['2000-12-31','2001-01-01']
    assert daily['return'].to_list()==pytest.approx([.1,.1])
    for frequency in ['month','year']:
        aggregated=calendar_equity(result,'equity',frequency)
        assert aggregated['return'].to_list()==pytest.approx([.1,.1])
        assert np.prod(1+aggregated['return'])-1==pytest.approx(.21)


def test_daily_sharpe_quantiles_and_tail_minimums():
    returns=np.linspace(-.02,.03,100)
    ledger=metric_ledger(100000*np.cumprod(1+returns))
    m=performance_metrics(ledger,'equity')
    assert m['annualized_sharpe']==pytest.approx(np.mean(returns)/np.std(returns,ddof=1)*np.sqrt(365))
    assert m['tail_1_count']==1 and m['tail_1_signed_mean']==pytest.approx(-.02)
    assert m['tail_5_count']==5 and m['tail_5_signed_mean']==pytest.approx(returns[:5].mean())
    assert m['daily_quantile_05']==pytest.approx(np.quantile(returns,.05))
    short=performance_metrics(ledger.iloc[:19],'equity')
    assert np.isnan(short['tail_1_signed_mean']) and np.isnan(short['tail_5_signed_mean'])
    flat=performance_metrics(metric_ledger([100000]*100),'equity')
    assert np.isnan(flat['annualized_sharpe']) and flat['max_drawdown']==0


def test_drawdown_ties_most_recent_peak_and_recovery():
    times=pd.Series(pd.date_range('2000-01-01',periods=7,freq='15min',tz='UTC'))
    m=drawdown(np.array([110000,110000,88000,99000,88000,110000,120000]),times)
    assert m['max_drawdown']==pytest.approx(.2)
    assert m['drawdown_peak']==(times.iloc[1]+pd.Timedelta(minutes=15)).isoformat()
    assert m['drawdown_trough']==(times.iloc[2]+pd.Timedelta(minutes=15)).isoformat()
    assert m['drawdown_recovery']==(times.iloc[5]+pd.Timedelta(minutes=15)).isoformat()
    assert m['underwater_days']==pytest.approx(1/24)


def test_supplemental_cagr_exact_elapsed_time():
    ledger=metric_ledger([100000,110000],start='2001-01-01',freq='365D')
    m=performance_metrics(ledger,'equity',supplemental_cagr=True)
    assert m['supplemental_cagr_365']==pytest.approx(1.1**(365/(365+1/96))-1)
    assert np.isnan(performance_metrics(ledger,'equity')['supplemental_cagr_365'])


@pytest.fixture
def runner(monkeypatch):
    import importlib
    from pathlib import Path
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]/'scripts'))
    return importlib.import_module('backtest_btc_development')


def test_runner_rejects_changed_freeze_before_data_io(runner,tmp_path,monkeypatch):
    target=tmp_path/'docs/research'
    target.mkdir(parents=True)
    (target/'task7b2a_backtest_protocol.md').write_text('changed protocol')
    def forbidden(*args,**kwargs):
        raise AssertionError('Unexpected market access')
    monkeypatch.setattr(runner,'load_development',forbidden)
    with pytest.raises(ValueError,match='fingerprint mismatch'):
        runner.verify_frozen(tmp_path)
    assert runner.verify_frozen()==__import__('json').loads(
        (runner.ROOT/'docs/research/task7b2a_fingerprints.json').read_text())['files']


def test_report_and_all_scenario_tables_on_invented_prices(runner):
    # Reporting test spans no real prices and never calls the historical loader.
    data=candles([100,100,110,120],start='2023-01-01')
    weights=pd.Series([.5,-.5,1.,0.])
    summaries,annual,executions,costs=[],[],[],[]
    meta=dict(data={'sha256':'synthetic'},audits={},replays={},tests=[{'suite':'synthetic','result':'fixture'}])
    for name,fee,slip in SCENARIOS:
        ledger=replay(data,weights,FillModel(fee,slip))
        tags=dict(scenario=name,window='full_development_primary',funding_label='excluding funding')
        executions.append({**tags,**execution_metrics(ledger)})
        for series,column in [('actual','equity'),('same_path_gross','same_path_gross_equity')]:
            summaries.append({**tags,'series':series,**performance_metrics(ledger,column,supplemental_cagr=True)})
            annual.append(calendar_equity(ledger,column,'year').assign(**tags,series=series))
        last=ledger.iloc[-1]
        costs.append(dict(scenario=name,same_path_gross_pnl=last.same_path_gross_equity-100000,
                          fees=last.cumulative_fees,slippage=last.cumulative_slippage,
                          adjusted_pnl=last.equity-100000,bridge_error=0.))
        meta['audits'][name]=dict(first_signal='synthetic',first_eligible_fill='synthetic',terminal_residual=0,
                                 halt_events=[],nonpositive_close_events=[],maximum_local_equity_error=0.,
                                 maximum_shadow_equity_error=0.,maximum_calendar_compounding_error=0.)
        meta['replays'][name]=dict(replay_seconds=0.,repeat_seconds=0.,exact_repeat_equal=True)
    tables=dict(scenario_summary=pd.DataFrame(summaries),annual_performance=pd.concat(annual),
                execution_summary=pd.DataFrame(executions),cost_breakdown=pd.DataFrame(costs))
    text=runner.report(runner.ROOT/'.cache/synthetic_report_test',tables,meta)
    assert all(f'## {i}.' in text for i in range(1,15))
    assert 'excluding funding' in text and 'same-path' in text
    assert meta['decision'] in ['STOP CURRENT STRATEGY PROTOTYPE','REQUIRE ADDITIONAL DEVELOPMENT RESEARCH']

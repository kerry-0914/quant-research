import importlib
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quant_research.research.distribution_diagnostics import (
    LAGS, distribution_pair, lag_autocorrelation, rank_contribution, return_distribution,
)


def test_distribution_units_percentiles_and_fractions():
    values=pd.Series(np.arange(-50.,50.)/10000)
    before=values.copy(deep=True)
    result=return_distribution(values)
    assert result["n"]==100
    assert result["mean_bps"]==pytest.approx(-.5)
    assert result["median_bps"]==pytest.approx(-.5)
    assert result["std_bps"]==pytest.approx(np.sqrt(100*101/12))
    for percentile in (1,5,10,90,95,99):
        assert result[f"p{percentile}_bps"]==pytest.approx(-50+99*percentile/100)
    assert result["positive_fraction"]==.49
    assert result["negative_fraction"]==.50
    assert result["zero_fraction"]==.01
    pd.testing.assert_series_equal(values,before)


def test_trim_arithmetic_floor_and_independent_groups():
    q1=np.array([-100.]+list(range(18))+[1000.])/10000
    q5=np.array([-900.,-800.]+list(range(36))+[1000.,2000.])/10000
    pairs=pd.DataFrame(dict(target=np.r_[q1,q5]))
    bins=pd.Series([0]*20+[4]*40)
    result=distribution_pair(pairs,bins)
    assert result["Q1_trim5_removed_each_tail"]==1
    assert result["Q5_trim5_removed_each_tail"]==2
    assert result["Q1_trim10_retained_n"]==16
    assert result["Q5_trim10_retained_n"]==32
    assert result["trim5_spread_bps"]==pytest.approx(17.5-8.5)
    assert result["trim10_spread_bps"]==pytest.approx(17.5-8.5)
    assert result["ordinary_spread_bps"]==((q5.mean()-q1.mean())*10000)
    # n=21 still removes exactly one from each tail for 5%.
    odd=return_distribution(pd.Series(np.arange(21.)))
    assert odd["trim5_removed_each_tail"]==1 and odd["trim5_retained_n"]==19


@pytest.mark.parametrize("n",[0,1,2,9,10,19,20,99,100])
def test_statistic_specific_availability(n):
    result=return_distribution(pd.Series(np.arange(n,dtype=float)))
    assert pd.notna(result["mean_bps"])==(n>=2)
    assert pd.notna(result["std_bps"])==(n>=2)
    for p,minimum in ((1,100),(5,20),(10,10),(90,10),(95,20),(99,100)):
        assert pd.notna(result[f"p{p}_bps"])==(n>=minimum)
    assert pd.notna(result["trim5_mean_bps"])==(n>=20)
    assert pd.notna(result["trim10_mean_bps"])==(n>=10)


@pytest.mark.parametrize("lag",LAGS)
def test_lag_alignment_against_explicit_pairs(lag):
    x=np.random.default_rng(78).normal(size=1100)
    before=x.copy()
    expected=np.corrcoef(np.array([(x[i],x[i-lag]) for i in range(lag,len(x))]).T)[0,1]
    result=lag_autocorrelation(x,lag)
    assert result["acf"]==pytest.approx(expected,abs=1e-14)
    assert result["lag_pairs"]==len(x)-lag
    np.testing.assert_array_equal(x,before)


def test_constants_insufficient_missing_and_negative_acf():
    assert np.isnan(lag_autocorrelation(np.ones(20),1)["acf"])
    assert np.isnan(lag_autocorrelation(np.arange(4.),2)["acf"])
    assert lag_autocorrelation(np.arange(4.),5)["lag_pairs"]==0
    assert np.isnan(lag_autocorrelation(np.array([0.,1.,np.nan,2.,3.]),1)["acf"])
    assert lag_autocorrelation(np.tile([-1.,1.],10),1)["acf"]==pytest.approx(-1)
    assert lag_autocorrelation(np.tile([-1.,1.],10),2)["acf"]==pytest.approx(1)


def test_rank_contribution_ties_and_constant_inputs():
    a=pd.Series([2.,2.,-1.,8.,4.,4.],index=np.arange(6)*2)
    b=pd.Series([-1.,5.,5.,4.,0.,3.],index=a.index)
    before=a.copy()
    result=rank_contribution(a,b)
    assert result.mean()==pytest.approx(a.rank().corr(b.rank()),abs=1e-15)
    np.testing.assert_array_equal(result,rank_contribution(a,b))
    assert np.isnan(rank_contribution(a,a*0)).all()
    pd.testing.assert_series_equal(a,before)
    with pytest.raises(ValueError,match="indices"):
        rank_contribution(a,b.reset_index(drop=True))


@pytest.fixture
def research(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]/"scripts"))
    return importlib.import_module("research_btc_alpha_diagnostics")


def candles(times):
    close=100+np.random.default_rng(12).normal(size=len(times))
    return pd.DataFrame(dict(timestamp=times,open=100.,high=np.maximum(close,100)+1,
                             low=np.minimum(close,100)-1,close=close,volume=1.))


def test_memberships_and_years_are_task6b1_global_bins(research):
    previous=importlib.import_module("research_btc_alpha_magnitude")
    assert research.quintile_membership is previous.quintile_membership
    pairs=pd.DataFrame(dict(alpha=np.arange(100.),target=np.arange(100.)/10000,
                            timestamp=pd.date_range("2020-12-31 11:30",periods=100,freq="15min",tz="UTC")))
    bins,_=research.quintile_membership(pairs)
    result=distribution_pair(pairs,bins)
    old=previous.quintile_magnitude(pairs,bins)
    assert result["ordinary_spread_bps"]==old["spread_bps"]
    for q in (1,5):
        assert result[f"Q{q}_n"]==old[f"Q{q}_n"]
    mask=pairs.timestamp.dt.year.eq(2020)
    early=distribution_pair(pairs.loc[mask],bins.loc[mask])
    late=distribution_pair(pairs.loc[~mask],bins.loc[~mask])
    assert early["Q5_n"]==late["Q1_n"]==0
    assert early["Q1_n"]==late["Q5_n"]==20
    assert np.isnan(early["ordinary_spread_bps"])


def test_orchestration_determinism_counts_and_internal_year_labels(research,monkeypatch):
    monkeypatch.setattr(research,"BARS_PER_DAY",1)
    data=candles(pd.date_range("2020-12-28",periods=600,freq="15min",tz="UTC"))
    original=data.copy(deep=True)
    first=research.diagnostic_tables(data)
    second=research.diagnostic_tables(data)
    for a,b in zip(first,second):
        pd.testing.assert_frame_equal(a,b)
    full,years,dependence=first
    assert len(full)==100 and len(years)==500 and len(dependence)==3300
    assert full.n_obs.eq(600-full.N-full.W-full.H).all()
    # All labeled final-2020 signals stay in 2020, even with targets in 2021.
    counts=years.loc[years.year.eq(2020)]
    assert counts.n_obs.eq(np.maximum(0,384-counts.N-counts.W)).all()
    for column in ("n_obs","Q1_n","Q5_n"):
        assert years.groupby(research.KEYS)[column].sum().to_dict()==full.set_index(research.KEYS)[column].to_dict()
    pd.testing.assert_frame_equal(data,original)


def test_boundaries_before_feature_and_target_generation(research,monkeypatch):
    monkeypatch.setattr(research,"BARS_PER_DAY",1)
    data=candles(pd.date_range("2024-12-25",periods=800,freq="15min",tz="UTC"))
    for name in ("trailing_momentum","tradable_forward_return"):
        original=getattr(research,name)
        def checked(frame,parameter,original=original):
            assert frame.timestamp.ge(research.DEVELOPMENT.start).all()
            assert frame.timestamp.lt(research.DEVELOPMENT.end).all()
            return original(frame,parameter)
        monkeypatch.setattr(research,name,checked)
    first=research.diagnostic_tables(data)
    data.loc[data.timestamp.ge(research.DEVELOPMENT.end),["open","high","low","close"]]*=100
    second=research.diagnostic_tables(data)
    for a,b in zip(first,second):
        pd.testing.assert_frame_equal(a,b)
    full=first[0]
    assert full.n_obs.eq(672-full.N-full.W-full.H).all()


def test_loader_stops_before_oos_sentinel(research,monkeypatch):
    base=importlib.import_module("research_btc_rolling_rank_reversal")
    from quant_research.research.periods import ResearchPeriod
    data=candles(pd.date_range("2024-12-31 23:30",periods=2,freq="15min",tz="UTC"))
    prefix=data.to_csv(index=False).encode("utf-8")
    class Guard(BytesIO):
        def read(self,n=-1):
            assert n==1 and n<=len(prefix)-self.tell(),"OOS access"
            return super().read(n)
        def readline(self,*args):
            assert self.tell()<len(prefix),"OOS access"
            return super().readline(*args)
    source_path=Path("/invented-development-prefix.csv")
    def fake_open(path,mode,*,buffering):
        assert path==source_path and mode=="rb" and buffering==0
        return Guard(prefix+b"VALIDATION AND FINAL OOS MUST NOT BE READ")
    monkeypatch.setattr(Path,"open",fake_open)
    monkeypatch.setattr(base,"DEVELOPMENT",ResearchPeriod("synthetic",data.timestamp.iloc[0],pd.Timestamp("2025-01-01",tz="UTC")))
    assert research.load_development is base.load_development
    assert len(research.load_development(source_path))==2


def test_tail_summary_counts_both_directions_and_unavailable(research):
    table=pd.DataFrame(dict(ordinary_spread_bps=[-1.,1.,0.,np.nan],trim5_spread_bps=[1.,-1.,0.,np.nan],
                            trim10_spread_bps=[1.,2.,0.,np.nan],median_spread_bps=[1.,1.,0.,np.nan]))
    result=research.tail_summary(table,[]).iloc[0]
    assert result.ordinary_valid==3
    assert result.trim5_negative_to_positive==result.trim5_positive_to_negative==1
    assert result.trim5_any_sign_change==2
    assert result.trim10_any_sign_change==1

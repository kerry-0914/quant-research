import importlib
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def research(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]/"scripts"))
    return importlib.import_module("research_btc_alpha_magnitude")


def candles(times):
    close = 100 + np.random.default_rng(21).normal(size=len(times))
    return pd.DataFrame(dict(timestamp=times, open=100., high=np.maximum(100,close)+1,
                             low=np.minimum(100,close)-1, close=close, volume=1.))


def test_exact_bps_spread_signs_and_zero_accounting(research):
    pairs = pd.DataFrame(dict(alpha=[-2.,-1.,0.,1.,2.], target=[.125,.25,.5,0.,1.]))
    original = pairs.copy(deep=True)
    bins, status = research.quintile_membership(pairs)
    result = research.quintile_magnitude(pairs, bins)
    assert status == "available"
    assert result["Q1_mean_bps"] == 1250
    assert result["Q5_mean_bps"] == 10000
    assert result["spread_bps"] == 8750
    assert result["Q1_n"] == result["Q5_n"] == 1
    signs = research.sign_magnitude(pairs)
    assert signs == dict(alpha_positive_n=2, alpha_negative_n=2, alpha_zero_n=1,
                         alpha_positive_mean_bps=5000., alpha_negative_mean_bps=1875.,
                         alpha_zero_mean_bps=5000., sign_difference_bps=3125.)
    pd.testing.assert_frame_equal(pairs, original)


@pytest.mark.parametrize("values", [[], [1.,2.,3.,4.], [0.]*10])
def test_insufficient_or_duplicate_quintiles(research, values):
    pairs = pd.DataFrame(dict(alpha=pd.Series(values,dtype=float), target=pd.Series(values,dtype=float)))
    bins, status = research.quintile_membership(pairs)
    assert status == research.alpha_quantiles(pairs)["quantile_status"]
    result = research.quintile_magnitude(pairs,bins)
    assert result["unassigned"] == len(values)
    assert result["Q1_n"] == result["Q5_n"] == 0
    assert np.isnan(result["spread_bps"]) and result["spread_positive"] is None


@pytest.mark.parametrize("values", [[], [0.,0.], [1.,2.], [-1.,-2.]])
def test_empty_sign_groups_unavailable(research, values):
    pairs = pd.DataFrame(dict(alpha=pd.Series(values,dtype=float),target=np.ones(len(values))))
    result = research.sign_magnitude(pairs)
    assert np.isnan(result["sign_difference_bps"])
    assert sum(result[f"alpha_{name}_n"] for name in ("positive","negative","zero")) == len(pairs)


def test_task6a_quintiles_with_ties_and_nondefault_index(research):
    pairs = pd.DataFrame(dict(alpha=np.repeat(np.arange(10.),3), target=np.arange(30.)**2),index=np.arange(30)*2)
    bins, status = research.quintile_membership(pairs)
    old = research.alpha_quantiles(pairs)
    assert status == old["quantile_status"]
    for q in range(1,6):
        group = pairs.loc[bins.eq(q-1),"target"]
        assert len(group) == old[f"Q{q}_n"]
        assert group.mean() == old[f"Q{q}_mean"]


def test_yearly_groups_retain_global_bins(research):
    pairs = pd.DataFrame(dict(timestamp=pd.date_range("2020-12-31 22:45",periods=10,freq="15min",tz="UTC"),
                              alpha=np.arange(10.),target=np.arange(10.)/10000))
    bins, _ = research.quintile_membership(pairs)
    early = pairs.timestamp.dt.year.eq(2020)
    a = research.quintile_magnitude(pairs.loc[early],bins.loc[early])
    b = research.quintile_magnitude(pairs.loc[~early],bins.loc[~early])
    assert a["Q1_n"] == b["Q5_n"] == 2
    assert a["Q5_n"] == b["Q1_n"] == 0
    assert a["spread_positive"] is b["spread_positive"] is None
    assert np.isnan(a["spread_bps"]) and np.isnan(b["spread_bps"])
    assert a["Q1_mean_bps"] == .5
    assert b["Q5_mean_bps"] == pytest.approx(8.5)


def test_fixed_surface_year_counts_and_nonmutation(research,monkeypatch):
    monkeypatch.setattr(research,"BARS_PER_DAY",1)
    data = candles(pd.date_range("2020-12-28",periods=600,freq="15min",tz="UTC"))
    original = data.copy(deep=True)
    full, yearly = research.magnitude_tables(data)
    assert len(full)==100 and len(yearly)==500
    assert list(full[["N","W_days","H"]].itertuples(index=False,name=None)) == [
        (n,w,h) for n in (4,8,16,32,96) for w in (30,90,180,365) for h in (1,2,4,8,16)]
    assert full.n_obs.eq(600-full.N-full.W-full.H).all()
    for column in ("n_obs","Q1_n","Q5_n","unassigned"):
        assert yearly.groupby(["N","W_days","H"])[column].sum().to_dict() == full.set_index(["N","W_days","H"])[column].to_dict()
    assert full.n_obs.eq(full.alpha_positive_n+full.alpha_negative_n+full.alpha_zero_n).all()
    pd.testing.assert_frame_equal(data, original)


def test_development_slice_before_primitives_and_target_tail(research,monkeypatch):
    monkeypatch.setattr(research,"BARS_PER_DAY",1)
    data = candles(pd.date_range("2024-12-25",periods=800,freq="15min",tz="UTC"))
    for name in ("trailing_momentum","tradable_forward_return"):
        original = getattr(research,name)
        def checked(frame, parameter, original=original):
            assert frame.timestamp.ge(research.DEVELOPMENT.start).all()
            assert frame.timestamp.lt(research.DEVELOPMENT.end).all()
            return original(frame,parameter)
        monkeypatch.setattr(research,name,checked)
    before = research.magnitude_tables(data)
    data.loc[data.timestamp.ge(research.DEVELOPMENT.end),["open","high","low","close"]] *= 100
    after = research.magnitude_tables(data)
    for a,b in zip(before,after):
        pd.testing.assert_frame_equal(a,b)
    expected_rows = int(data.timestamp.lt(research.DEVELOPMENT.end).sum())
    full = before[0]
    assert full.n_obs.eq(expected_rows-full.N-full.W-full.H).all()


def test_loader_never_requests_oos_row(research,monkeypatch):
    base = importlib.import_module("research_btc_rolling_rank_reversal")
    from quant_research.research.periods import ResearchPeriod
    data = candles(pd.date_range("2024-12-31 23:30",periods=2,freq="15min",tz="UTC"))
    prefix = data.to_csv(index=False).encode("utf-8")
    class Guard(BytesIO):
        def read(self,n=-1):
            assert n==1 and n<=len(prefix)-self.tell(), "OOS access"
            return super().read(n)
        def readline(self,*args):
            assert self.tell()<len(prefix), "OOS access"
            return super().readline(*args)
    source_path=Path("/invented-development-prefix.csv")
    def fake_open(path,mode,*,buffering):
        assert path==source_path and mode=="rb" and buffering==0
        return Guard(prefix+b"VALIDATION AND FINAL OOS MUST NOT BE READ")
    monkeypatch.setattr(Path,"open",fake_open)
    monkeypatch.setattr(base,"DEVELOPMENT",ResearchPeriod("synthetic",data.timestamp.iloc[0],pd.Timestamp("2025-01-01",tz="UTC")))
    assert research.load_development is base.load_development
    assert len(research.load_development(source_path)) == 2


def test_summary_sign_counts_and_unavailable(research):
    table = pd.DataFrame(dict(spread_bps=[-3.,0.,1.,np.nan],sign_difference_bps=[0.,1.,-1.,np.nan]))
    summary = research.grouped_summary(table,[]).iloc[0]
    for metric in ("spread_bps","sign_difference_bps"):
        for sign in ("positive","zero","negative","undefined"):
            assert summary[f"{metric}_{sign}"] == 1
    assert summary.spread_bps_median == 0
    assert summary.spread_bps_median_absolute == 1
    assert summary.spread_bps_min == -3 and summary.spread_bps_max == 1


def test_misaligned_membership_rejected(research):
    pairs = pd.DataFrame(dict(alpha=[1.],target=[1.]))
    with pytest.raises(ValueError,match="index"):
        research.quintile_magnitude(pairs,pd.Series([0],index=[1]))

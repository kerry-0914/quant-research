import importlib
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def pilot(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]/"scripts"))
    return importlib.import_module("research_btc_alpha_bootstrap_pilot")


def test_frozen_configuration(pilot):
    assert pilot.PILOT_CELLS==((4,30,1),(4,180,16),(4,365,4),(16,30,16),(16,180,4),
                              (16,365,1),(96,30,4),(96,180,1),(96,365,16))
    assert pilot.B==1000 and pilot.SEED==20261002
    assert pilot.BLOCK_LENGTHS==(64,256,1024,4096)


@pytest.mark.parametrize("length",[1,7,16,51])
def test_blocks_use_complete_inbounds_starts_and_truncate_only_final(pilot,length):
    class Starts:
        def integers(self,low,high,size):
            assert low==0 and high==51-length+1
            assert size==(51+length-1)//length
            return np.full(size,high-1)
    indices=pilot.moving_block_indices(51,length,Starts())
    assert len(indices)==51 and indices.min()>=0 and indices.max()<=50
    for start in range(0,51,length):
        block=indices[start:start+length]
        np.testing.assert_array_equal(block,np.arange(51-length,51-length+len(block)))
    triples=np.column_stack([np.arange(51),np.arange(51)*7,np.arange(51)%5])[indices]
    np.testing.assert_array_equal(triples[:,1],triples[:,0]*7)
    np.testing.assert_array_equal(triples[:,2],triples[:,0]%5)


@pytest.mark.parametrize("seed",[0,3,20261002])
@pytest.mark.parametrize("length",[1,7,16,51])
@pytest.mark.parametrize("ties",[False,True])
def test_exact_statistics_against_expansion_and_reranking(pilot,seed,length,ties):
    rng=np.random.default_rng(145)
    x,y=rng.normal(size=(2,51))
    if ties:
        x,y=np.round(x,1),np.round(y,1)
    sample=pd.DataFrame(dict(alpha=x,target=y/100,index_marker=np.arange(51)))
    bins,status=pilot.quintile_membership(sample)
    assert status=="available"
    sample["quintile"]=bins
    original=sample.copy(deep=True)
    actual=pilot.bootstrap_statistics(sample,length,replications=20,seed=seed)
    again=pilot.bootstrap_statistics(sample,length,replications=20,seed=seed)
    pd.testing.assert_frame_equal(actual,again)
    rng=np.random.default_rng(seed)
    for result in actual.itertuples():
        starts=rng.integers(0,len(sample)-length+1,size=(len(sample)+length-1)//length)
        idx=np.concatenate([np.arange(s,s+length) for s in starts])[:len(sample)]
        expanded=sample.iloc[idx].reset_index(drop=True)
        expected=expanded.alpha.rank(method="average").corr(expanded.target.rank(method="average"))
        assert result.spearman==pytest.approx(expected,abs=1e-12)
        q1=expanded.loc[expanded.quintile.eq(0),"target"]
        q5=expanded.loc[expanded.quintile.eq(4),"target"]
        assert result.Q1_n==len(q1) and result.Q5_n==len(q5)
        if min(len(q1),len(q5))>=2:
            assert result.spread_bps==pytest.approx((q5.mean()-q1.mean())*10000,abs=1e-10)
        else:
            assert np.isnan(result.spread_bps) and not result.spread_valid
    pd.testing.assert_frame_equal(sample,original)


def test_frozen_membership_not_recomputed(pilot,monkeypatch):
    sample=pd.DataFrame(dict(alpha=np.arange(10.),target=np.arange(10.)/10000,
                             quintile=[0,0,1,1,2,2,3,3,4,4]))
    # Duplicated interior rows would change fitted quantile boundaries.
    indices=np.array([0,0,2,2,3,3,5,5,8,9])
    monkeypatch.setattr(pilot,"moving_block_indices",lambda *args:indices)
    def forbidden(*args,**kwargs):
        raise AssertionError("Quintiles refitted")
    monkeypatch.setattr(pilot,"quintile_membership",forbidden)
    result=pilot.bootstrap_statistics(sample,2,replications=1).iloc[0]
    assert result.Q1_n==result.Q5_n==2
    assert result.spread_bps==pytest.approx(8.5)


def test_invalid_statistics_preserved_independently(pilot,monkeypatch):
    sample=pd.DataFrame(dict(alpha=[1.,2.,3.,4.],target=[1.,0.,2.,3.],quintile=[0,0,4,4]))
    monkeypatch.setattr(pilot,"moving_block_indices",lambda *args:np.array([0,1,1,1]))
    result=pilot.bootstrap_statistics(sample,2,replications=3)
    assert result.spearman_valid.all() and not result.spread_valid.any()
    assert result.Q5_n.eq(0).all()
    sample.alpha=1.
    monkeypatch.setattr(pilot,"moving_block_indices",lambda *args:np.arange(4))
    result=pilot.bootstrap_statistics(sample,4,replications=3)
    assert not result.spearman_valid.any() and result.spread_valid.all()
    assert result.spread_bps.eq(20000).all()


def test_percentile_summary_and_invalid_count(pilot):
    result=pilot.percentile_summary(pd.Series([0.,1.,2.,3.,4.,np.nan]))
    assert result["valid"]==5 and result["invalid"]==1
    assert result["mean"]==2 and result["std"]==pytest.approx(np.sqrt(2.5))
    assert result["lower"]==pytest.approx(.1)
    assert result["upper"]==pytest.approx(3.9)
    assert result["width"]==pytest.approx(3.8)
    assert result["above_zero"] and not result["below_zero"]
    assert pilot.percentile_summary(pd.Series([0.,0.]))["above_zero"] is False
    for values in ([np.nan,np.nan],[1.,np.nan]):
        summary=pilot.percentile_summary(pd.Series(values))
        assert np.isnan(summary["lower"]) and summary["above_zero"] is None


def candles(times):
    close=100+np.random.default_rng(13).normal(size=len(times))
    return pd.DataFrame(dict(timestamp=times,open=100.,high=np.maximum(close,100)+1,
                             low=np.minimum(close,100)-1,close=close,volume=1.))


def test_prepare_only_nine_samples_and_slice_before_primitives(pilot,monkeypatch):
    monkeypatch.setattr(pilot,"BARS_PER_DAY",1)
    data=candles(pd.date_range("2024-12-25",periods=800,freq="15min",tz="UTC"))
    original=data.copy(deep=True)
    for name in ("trailing_momentum","tradable_forward_return"):
        real=getattr(pilot,name)
        def checked(frame,parameter,real=real):
            assert frame.timestamp.ge(pilot.DEVELOPMENT.start).all()
            assert frame.timestamp.lt(pilot.DEVELOPMENT.end).all()
            return real(frame,parameter)
        monkeypatch.setattr(pilot,name,checked)
    samples=pilot.prepare_samples(data)
    assert tuple(samples)==pilot.PILOT_CELLS
    for (n,w,h),sample in samples.items():
        assert len(sample)==672-n-w-h
        bins,status=pilot.quintile_membership(sample)
        assert status=="available"
        pd.testing.assert_series_equal(sample.quintile,bins,check_names=False)
    pd.testing.assert_frame_equal(data,original)
    data.loc[data.timestamp.ge(pilot.DEVELOPMENT.end),["open","high","low","close"]]*=100
    after=pilot.prepare_samples(data)
    for key in samples:
        pd.testing.assert_frame_equal(samples[key],after[key])


def test_loader_stops_before_any_oos_row(pilot,monkeypatch):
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
    assert pilot.load_development is base.load_development
    assert len(pilot.load_development(source_path))==2

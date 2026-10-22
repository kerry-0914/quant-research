"""Exact RNG/weighted-multiset equivalence; explicit invalid-draw failures."""
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from quant_research.research.inference import (
    BootstrapSpec, UndefinedBootstrapDraw, bootstrap_correlations, moving_block_indices,
    _weighted_correlation, _resampled_ranks,
)


@pytest.fixture
def legacy(monkeypatch):
    scripts=Path(__file__).resolve().parents[2]/"scripts"
    monkeypatch.syspath_prepend(str(scripts))
    spec=importlib.util.spec_from_file_location("task10d_bootstrap_reference",scripts/"research_btc_momentum_reliability.py")
    old=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    return old


def sample(ties="both"):
    rng=np.random.default_rng(901)
    x,y=rng.normal(size=(2,23))
    if ties in ("alpha","both"): x=np.round(x)
    if ties in ("target","both"): y=np.round(y)
    return pd.DataFrame(dict(timestamp=pd.date_range("2020-01-01",periods=23,freq="15min",tz="UTC"),alpha=x,target=y))


@pytest.mark.parametrize("L",[1,7,16,64,256])
def test_exact_index_draw_stream(legacy,L):
    a,b=np.random.default_rng(20261002),np.random.default_rng(20261002)
    for _ in range(20):
        indices=moving_block_indices(301,L,a)
        np.testing.assert_array_equal(indices,legacy.moving_block_indices(301,L,b))
        assert len(indices)==301
        for i in range(0,301,L):
            assert np.all(np.diff(indices[i:i+L])==1)


@pytest.mark.parametrize("ties",["none","alpha","target","both"])
@pytest.mark.parametrize("seed",[0,123,20261002])
@pytest.mark.parametrize("L",[1,7,23])
def test_exact_legacy_draws_and_expanded_reference(legacy,ties,seed,L):
    pairs=sample(ties)
    spec=BootstrapSpec(20,seed,L)
    result=bootstrap_correlations(pairs,spec)
    old=legacy.bootstrap_ics(pairs.rename(columns={"alpha":"momentum"}),L,replications=20,seed=seed)
    np.testing.assert_array_equal(result.draws,old)
    np.testing.assert_array_equal(result.draws,bootstrap_correlations(pairs,spec).draws)
    rng=np.random.default_rng(seed)
    for draw in result.draws:
        expanded=pairs.iloc[moving_block_indices(len(pairs),L,rng)].reset_index(drop=True)
        expected=[expanded.alpha.corr(expanded.target),expanded.alpha.rank().corr(expanded.target.rank())]
        np.testing.assert_allclose(draw,expected,atol=1e-12,rtol=0)
    limits=np.quantile(old,[(1-.95)/2,1-(1-.95)/2],axis=0,method="linear")
    np.testing.assert_array_equal(result.intervals[["lower","upper"]].to_numpy(),limits.T)
    assert result.draw_count==20 and result.invalid_draw_count==0 and result.invalid_reason is None


def test_result_ownership():
    result=bootstrap_correlations(sample(),BootstrapSpec(4,123,7))
    before=result.draws
    result.draws[:]=1.
    np.testing.assert_array_equal(result.draws,before)
    before=result.intervals
    returned=result.intervals
    returned.loc[0,"lower"]=100
    pd.testing.assert_frame_equal(result.intervals,before)


@pytest.mark.parametrize("column",["alpha","target"])
def test_undefined_draw_fails_with_metadata(column):
    pairs=sample()
    pairs[column]=1.
    with pytest.raises(UndefinedBootstrapDraw) as error:
        bootstrap_correlations(pairs,BootstrapSpec(10,123,23))
    assert error.value.draw_index==0
    assert error.value.attempted_draws==1
    assert "constant" in error.value.invalid_reason


def test_invalid_resample_cannot_publish_partial_ci():
    pairs=pd.DataFrame(dict(timestamp=pd.date_range("2020",periods=2,freq="15min",tz="UTC"),alpha=[1.,2.],target=[2.,1.]))
    with pytest.raises(UndefinedBootstrapDraw):
        bootstrap_correlations(pairs,BootstrapSpec(50,123,1))


@pytest.mark.parametrize("field,value",[("B",0),("B",True),("seed",-1),("seed",True),("block_length",0),
                                       ("block_semantics","circular"),("percentile_method","nearest"),
                                       ("confidence_level",1.),("schema_version",True)])
def test_invalid_specs(field,value):
    args=dict(B=10,seed=1,block_length=3)
    args[field]=value
    with pytest.raises(ValueError): BootstrapSpec(**args)


@pytest.mark.parametrize("change",["reversed","duplicate","naive","nat","extra","inf","nan","bool","complex","short","long_block"])
def test_explicit_finite_chronological_pairs_required(change):
    pairs=sample()
    spec=BootstrapSpec(2,123,7)
    if change=="reversed": pairs=pairs.iloc[::-1]
    elif change=="duplicate": pairs.loc[1,"timestamp"]=pairs.timestamp.iloc[0]
    elif change=="naive": pairs["timestamp"]=pairs.timestamp.dt.tz_localize(None)
    elif change=="nat": pairs.loc[0,"timestamp"]=pd.NaT
    elif change=="extra": pairs["feature"]=0.
    elif change=="inf": pairs.loc[0,"alpha"]=np.inf
    elif change=="nan": pairs.loc[0,"target"]=np.nan
    elif change=="bool": pairs["alpha"]=True
    elif change=="complex": pairs["alpha"]=pairs.alpha.astype(complex)
    elif change=="short": pairs=pairs.iloc[:1]
    elif change=="long_block": spec=BootstrapSpec(2,123,24)
    with pytest.raises(ValueError): bootstrap_correlations(pairs,spec)


@pytest.mark.parametrize("counts",[[0,1,50,0,2,7],[3,0,1,17,0,2]])
def test_weighted_rank_multisets(counts):
    x=np.array([1.,1.,3.,8.,3.,4.])
    y=np.array([9.,2.,2.,1.,7.,4.])
    counts=np.array(counts,dtype=float)
    index=np.repeat(np.arange(len(x)),counts.astype(int))
    _,codes=np.unique(x,return_inverse=True)
    np.testing.assert_array_equal(_resampled_ranks(codes,counts)[index],pd.Series(x[index]).rank())
    np.testing.assert_allclose(_weighted_correlation(x,y,counts),pd.Series(x[index]).corr(pd.Series(y[index])),atol=1e-12,rtol=0)

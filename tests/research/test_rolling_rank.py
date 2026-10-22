import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_series_equal

from quant_research.research.rolling_rank import rolling_midrank_percentile, rolling_rank_reversal_alpha


def reference(values: pd.Series, window: int) -> np.ndarray:
    history=[]
    output=[]
    for value in values:
        if pd.isna(value):
            output.append(np.nan)
            continue
        if len(history)<window:
            output.append(np.nan)
        else:
            previous=np.asarray(history[-window:])
            output.append(((previous<value).sum()+.5*(previous==value).sum())/window)
        history.append(value)
    return np.asarray(output)


@pytest.mark.parametrize('seed',range(10))
@pytest.mark.parametrize('window',[1,2,7,31,200])
@pytest.mark.parametrize('ties',[False,True])
def test_exact_random_reference_and_determinism(seed,window,ties):
    rng=np.random.default_rng(seed)
    values=rng.normal(size=100)
    if ties:
        values=np.round(values)
    values[rng.random(100)<.12]=np.nan
    series=pd.Series(values,index=np.arange(100)*3+10)
    actual=rolling_midrank_percentile(series,window)
    np.testing.assert_array_equal(actual,reference(series,window))
    np.testing.assert_array_equal(rolling_rank_reversal_alpha(series,window),1-2*reference(series,window))
    assert_series_equal(actual,rolling_midrank_percentile(series,window))


def test_current_excluded_exact_extremes_and_ties():
    for current,expected in [(0.,0.),(1.,.125),(2.,.5),(3.,.75),(4.,.875),(5.,1.)]:
        values=pd.Series([1.,2.,2.,4.,current])
        assert rolling_midrank_percentile(values,4).iloc[-1]==expected
    # Including current in denominator would yield 0.1/0.9, not 0/1.
    assert rolling_rank_reversal_alpha(pd.Series([1.,2.,3.,10.]),3).iloc[-1]==-1.
    assert rolling_rank_reversal_alpha(pd.Series([1.,2.,3.,-10.]),3).iloc[-1]==1.
    assert rolling_rank_reversal_alpha(pd.Series([2.]*8),3).iloc[3:].eq(0).all()


def test_exact_warmup_counts_valid_not_rows():
    values=pd.Series([np.nan,1.,np.nan,2.,3.,np.nan,2.,4.])
    result=rolling_midrank_percentile(values,3)
    assert result.iloc[:6].isna().all()
    assert result.iloc[6]==.5
    assert result.iloc[7]==1.


def test_future_mutation_and_prefix_invariance():
    values=pd.Series([5.,1.,3.,2.,8.,4.,7.,6.])
    original=rolling_rank_reversal_alpha(values,3)
    changed=values.copy()
    changed.iloc[5:]=[-10000.,np.nan,10000.]
    np.testing.assert_array_equal(rolling_rank_reversal_alpha(changed,3).iloc[:5],original.iloc[:5])
    np.testing.assert_array_equal(rolling_rank_reversal_alpha(values.iloc[:5],3),original.iloc[:5])


def test_expiration_and_inside_history_mutation():
    values=pd.Series([100.,np.nan,1.,2.,3.,2.])
    before=rolling_midrank_percentile(values,3).iloc[-1]
    changed=values.copy()
    changed.iloc[0]=-1000.
    assert rolling_midrank_percentile(changed,3).iloc[-1]==before==.5
    changed.iloc[2]=99.
    assert rolling_midrank_percentile(changed,3).iloc[-1]==1/6


def test_index_input_preservation_and_missing_current():
    values=pd.Series([1.,2.,np.nan,3.,2.],index=['z','a','a','b','q'])
    original=values.copy(deep=True)
    result=rolling_rank_reversal_alpha(values,2)
    assert result.index.equals(values.index)
    assert pd.isna(result.iloc[2])
    assert_series_equal(values,original)
    result.iloc[-1]=100.
    assert_series_equal(values,original)


@pytest.mark.parametrize('window',[0,-1,True,1.0,'3',None])
def test_invalid_window(window):
    with pytest.raises(ValueError,match='positive integer'):
        rolling_midrank_percentile(pd.Series([1.,2.]),window)


@pytest.mark.parametrize('values',[pd.Series([np.inf]),pd.Series([-np.inf]),pd.Series(['1']),pd.Series([True]),pd.Series([1j]),[1.,2.]])
def test_invalid_values(values):
    with pytest.raises(ValueError):
        rolling_midrank_percentile(values,1)


def test_empty_nullable_and_all_missing():
    assert rolling_midrank_percentile(pd.Series([],dtype=float),2).empty
    assert rolling_midrank_percentile(pd.Series([np.nan]*5),2).isna().all()
    values=pd.Series([1.,pd.NA,2.,3.],dtype='Float64')
    np.testing.assert_array_equal(rolling_midrank_percentile(values,2),[np.nan,np.nan,np.nan,1.])

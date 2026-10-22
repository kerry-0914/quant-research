"""Exact unchanged-primitive values, masks, N/W meaning and causality."""
import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from quant_research.alphas.rolling_reversal import RollingReversalAlpha
from quant_research.research.features import trailing_momentum
from quant_research.research.rolling_rank import rolling_rank_reversal_alpha
from quant_research.data.resampling import completed_bars


@pytest.mark.parametrize("N,W",[(1,1),(4,7),(16,64),(16,8640)])
def test_exact_equivalence_and_warmup(task10d_bars,N,W):
    bars=task10d_bars(N+W+12)
    out=RollingReversalAlpha(N,W).compute(bars)
    expected=rolling_rank_reversal_alpha(trailing_momentum(bars.frame,N),W)
    np.testing.assert_array_equal(out.frame.value,expected)
    assert out.spec.required_observations==N+W+1
    assert out.frame.value.first_valid_index()==N+W
    assert out.frame.status.iloc[:N+W].eq("warmup").all()


@pytest.mark.parametrize("frequency",[15,60,240,1440])
def test_coarse_bar_W_and_prefix_future_invariance(task10d_bars,frequency):
    bars=task10d_bars(25*frequency//15)
    cutoff=bars.spec.start_inclusive+pd.Timedelta(minutes=20*frequency)
    a=RollingReversalAlpha(2,5,frequency)
    coarse=completed_bars(bars,frequency,bars.spec.end_exclusive)
    result=a.compute(coarse)
    np.testing.assert_array_equal(result.frame.value,rolling_rank_reversal_alpha(trailing_momentum(coarse.frame,2),5))
    before=a.compute(completed_bars(bars,frequency,cutoff))
    assert_frame_equal(result.frame.iloc[:20],before.frame)
    changed=bars.frame
    changed.loc[changed.timestamp.ge(cutoff),["open","high","low","close"]]*=3
    revised=task10d_bars(frame=changed)
    assert_frame_equal(result.frame.iloc[:20],a.compute(completed_bars(revised,frequency,revised.spec.end_exclusive)).frame.iloc[:20])


@pytest.mark.parametrize("N,W",[(0,2),(2,0),(True,2),(2,2.),(-1,3)])
def test_invalid_parameters(N,W):
    with pytest.raises(ValueError): RollingReversalAlpha(N,W)


def test_tied_momentum_is_exact_zero(task10d_bars):
    result=RollingReversalAlpha(2,5).compute(task10d_bars(closes=np.full(30,100.)))
    assert result.frame.value.iloc[7:].eq(0).all()

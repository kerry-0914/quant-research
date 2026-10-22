"""Independent SMA96 arithmetic, causality, zeros and completed schedules."""
import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from quant_research.alphas.close_sma import CloseSmaAlpha
from quant_research.data.resampling import completed_bars


@pytest.mark.parametrize("kind",["constant","increasing","decreasing","piecewise"])
def test_sma_against_independent_windows(task10d_bars,kind):
    close={"constant":np.full(240,100.),"increasing":np.arange(1,241,dtype=float),
           "decreasing":np.arange(240,0,-1,dtype=float),
           "piecewise":np.r_[np.arange(1,121),np.arange(120,0,-1)]}[kind]
    output=CloseSmaAlpha().compute(task10d_bars(closes=close)).frame
    expected=np.array([close[i]/(sum(close[i-95:i+1])/96)-1 for i in range(95,len(close))])
    np.testing.assert_allclose(output.value.iloc[95:],expected,rtol=1e-12,atol=1e-14)
    assert output.status.iloc[:95].eq("warmup").all()
    assert output.value.iloc[:95].isna().all()
    assert output.status.iloc[95:].eq("valid").all()
    np.testing.assert_array_equal(np.sign(output.value.iloc[95:]),np.sign(expected))
    if kind=="constant": assert output.value.iloc[95:].eq(0.).all()
    if kind=="increasing": assert output.value.iloc[95]==96/48.5-1


@pytest.mark.parametrize("n",[1,94,95,96,97])
def test_exact_warmup(task10d_bars,n):
    out=CloseSmaAlpha().compute(task10d_bars(n)).frame
    assert out.status.eq("valid").sum()==max(n-95,0)


@pytest.mark.parametrize("frequency",[15,60,240,1440])
def test_coarse_prefix_future_and_timestamp_invariance(task10d_bars,frequency):
    # At least 100 completed signal bars in each calendar.
    bars=task10d_bars(105*frequency//15)
    cutoff=bars.spec.start_inclusive+pd.Timedelta(minutes=100*frequency)
    coarse=completed_bars(bars,frequency,bars.spec.end_exclusive)
    output=CloseSmaAlpha(signal_minutes=frequency).compute(coarse)
    prefix_base=task10d_bars(frame=bars.frame.loc[bars.frame.timestamp.lt(cutoff)].copy())
    prefix=CloseSmaAlpha(signal_minutes=frequency).compute(completed_bars(prefix_base,frequency,cutoff))
    assert_frame_equal(output.frame.iloc[:100].reset_index(drop=True),prefix.frame)
    changed=bars.frame
    mask=changed.timestamp.ge(cutoff)
    changed.loc[mask,["open","high","low","close"]]*=2
    perturbed=task10d_bars(frame=changed)
    later=CloseSmaAlpha(signal_minutes=frequency).compute(completed_bars(perturbed,frequency,perturbed.spec.end_exclusive))
    assert_frame_equal(output.frame.iloc[:100],later.frame.iloc[:100])
    assert output.frame.available_at.equals((output.frame.signal_bar_open+pd.Timedelta(minutes=frequency)).rename("available_at"))


def test_irrelevant_ohlcv_and_input_preserved(task10d_bars):
    bars=task10d_bars()
    original=bars.frame
    first=CloseSmaAlpha().compute(bars)
    changed=original.copy()
    changed["high"]*=2
    changed["low"]*=.5
    changed["volume"]+=100
    second=CloseSmaAlpha().compute(task10d_bars(frame=changed))
    assert_frame_equal(first.frame,second.frame)
    assert_frame_equal(bars.frame,original)


@pytest.mark.parametrize("window",[95,97,True,96.])
def test_window_is_exactly_96(window):
    with pytest.raises(ValueError): CloseSmaAlpha(window=window)


def test_wrong_frequency_and_empty_completed_sequence(task10d_bars):
    bars=task10d_bars()
    coarse=completed_bars(bars,60,bars.spec.start_inclusive)
    assert CloseSmaAlpha(signal_minutes=60).compute(coarse).frame.empty
    with pytest.raises(ValueError): CloseSmaAlpha().compute(coarse)

"""Completed aggregate availability and causality on invented candles only."""
import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal, assert_series_equal

from quant_research.data.access import DatasetSpec, ValidatedBars, validate_bars
from quant_research.data.resampling import completed_bars


def base(n=24, start="2020-01-01", frame=None):
    if frame is None:
        x=np.arange(n,dtype=float)+100
        frame=pd.DataFrame(dict(timestamp=pd.date_range(start,periods=n,freq="15min",tz="UTC"),
                                open=x,high=x+3,low=x-2,close=x+1,volume=np.arange(n,dtype=float)))
    spec=DatasetSpec(frame.timestamp.iloc[0],frame.timestamp.iloc[-1]+pd.Timedelta(minutes=15),
                     "synthetic_fixture","synthetic-resampling",synthetic_fixture_id="resampling")
    return validate_bars(frame,spec)


def test_exact_hourly_ohlcv_and_availability():
    bars=base(8)
    output=completed_bars(bars,60,pd.Timestamp("2020-01-01 02:00",tz="UTC"))
    expected=pd.DataFrame(dict(timestamp=pd.date_range("2020-01-01",periods=2,freq="h",tz="UTC"),
        open=[100.,104.],high=[106.,110.],low=[98.,102.],close=[104.,108.],volume=[6.,22.]))
    assert_frame_equal(output.frame,expected)
    assert_series_equal(output.available_at,(expected.timestamp+pd.Timedelta(hours=1)).rename("available_at"))
    assert output.source_identity==bars.source_identity and output.spec==bars.spec
    assert output.lineage[:-1]==bars.lineage
    assert output.quality["checks"]==bars.quality["checks"]


def test_exact_four_hour_ohlcv():
    output=completed_bars(base(32),240,pd.Timestamp("2020-01-01 08:00",tz="UTC"))
    frame=output.frame
    assert frame.open.tolist()==[100.,116.]
    assert frame.high.tolist()==[118.,134.]
    assert frame.low.tolist()==[98.,114.]
    assert frame.close.tolist()==[116.,132.]
    assert frame.volume.tolist()==[120.,376.]
    assert output.available_at.tolist()==list(pd.date_range("2020-01-01 04:00",periods=2,freq="4h",tz="UTC"))


@pytest.mark.parametrize("time,count", [("00:00",0),("00:45",0),("00:59",0),("01:00",1),("01:45",1),("02:00",2)])
def test_unfinished_hour_never_exposed(time,count):
    output=completed_bars(base(8),60,pd.Timestamp("2020-01-01 "+time,tz="UTC"))
    assert len(output.frame)==count
    assert output.available_at.le(pd.Timestamp("2020-01-01 "+time,tz="UTC")).all()


def test_partial_final_and_leading_groups_are_disclosed():
    output=completed_bars(base(7),60,pd.Timestamp("2020-01-01 03:00",tz="UTC"))
    assert len(output.frame)==1
    assert output.quality["resampling"]["omitted_groups"]==[
        {"open":"2020-01-01T01:00:00+00:00","reason":"partial_trailing"}]
    crossing=completed_bars(base(8,"2020-01-01 23:30"),60,pd.Timestamp("2020-01-02 02:00",tz="UTC"))
    assert crossing.frame.timestamp.tolist()==[pd.Timestamp("2020-01-02",tz="UTC")]
    assert crossing.available_at.tolist()==[pd.Timestamp("2020-01-02 01:00",tz="UTC")]
    assert [x["reason"] for x in crossing.quality["resampling"]["omitted_groups"]]==["partial_leading","partial_trailing"]


def test_utc_daily_and_four_hour_boundaries():
    bars=base(192,"2020-12-31")
    daily=completed_bars(bars,1440,pd.Timestamp("2021-01-02",tz="UTC"))
    assert daily.frame.timestamp.tolist()==[pd.Timestamp("2020-12-31",tz="UTC"),pd.Timestamp("2021-01-01",tz="UTC")]
    assert daily.available_at.iloc[0]==pd.Timestamp("2021-01-01",tz="UTC")
    four=completed_bars(base(32,"2020-12-31 20:00"),240,pd.Timestamp("2021-01-01 04:00",tz="UTC"))
    assert four.frame.timestamp.iloc[1]==pd.Timestamp("2021-01-01",tz="UTC")


@pytest.mark.parametrize("minutes",[15,30,60,240,1440])
def test_prefix_and_future_only_price_invariance(minutes):
    full=base(200)
    as_of=pd.Timestamp("2020-01-02",tz="UTC")
    prefix=base(frame=full.frame.iloc[:96].copy())
    expected=completed_bars(full,minutes,as_of)
    actual=completed_bars(prefix,minutes,as_of)
    assert_frame_equal(actual.frame,expected.frame)
    assert_series_equal(actual.available_at,expected.available_at)
    altered=full.frame
    altered.loc[96:,["open","high","low","close"]]*=10
    future=completed_bars(base(frame=altered),minutes,as_of)
    assert_frame_equal(future.frame,expected.frame)


def test_internal_missing_bar_rejected_even_after_private_tamper():
    bars=base()
    object.__setattr__(bars,"_frame",bars.frame.drop(index=4))
    with pytest.raises(ValueError,match="calendar"):
        completed_bars(bars,60,pd.Timestamp("2020-01-02",tz="UTC"))


@pytest.mark.parametrize("minutes",[True,0,1,16,100,1500,2880,60.0])
def test_invalid_interval(minutes):
    with pytest.raises(ValueError):
        completed_bars(base(),minutes,pd.Timestamp("2020-01-02",tz="UTC"))


@pytest.mark.parametrize("minutes",[15,30,45,60,90,120,180,240,360,480,720,1440])
def test_supported_intervals(minutes):
    output=completed_bars(base(192),minutes,pd.Timestamp("2020-01-03",tz="UTC"))
    assert output.interval_minutes==minutes
    assert len(output.frame)==2880//minutes


@pytest.mark.parametrize("as_of",[pd.Timestamp("2020-01-01"),pd.Timestamp("2020-01-01",tz="Asia/Taipei"),pd.NaT,"2020-01-01"])
def test_invalid_as_of(as_of):
    with pytest.raises(ValueError):completed_bars(base(),60,as_of)


def test_empty_result_and_base_frequency_completion():
    bars=base(4)
    early=completed_bars(bars,60,pd.Timestamp("2019-12-31",tz="UTC"))
    assert early.frame.empty
    assert list(early.frame.columns)==list(bars.frame.columns)
    one=completed_bars(bars,15,pd.Timestamp("2020-01-01 00:15",tz="UTC"))
    assert len(one.frame)==1
    assert one.available_at.iloc[0]==pd.Timestamp("2020-01-01 00:15",tz="UTC")


def test_output_is_defensive_and_rejects_coarse_input():
    bars=base(8)
    original=bars.frame
    output=completed_bars(bars,60,pd.Timestamp("2020-01-01 02:00",tz="UTC"))
    view=output.frame
    view.loc[0,"open"]=1
    q=output.quality
    q["resampling"]["minutes"]=999
    assert output.frame.open.iloc[0]==100
    assert output.quality["resampling"]["minutes"]==60
    assert_frame_equal(bars.frame,original)
    with pytest.raises(ValueError):completed_bars(output,120,pd.Timestamp("2020-01-01 02:00",tz="UTC"))

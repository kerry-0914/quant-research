from io import BytesIO
import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def research(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]/'scripts'))
    return importlib.import_module('research_btc_rolling_rank_reversal')


def candles(times):
    rng=np.random.default_rng(9)
    close=100+rng.normal(size=len(times))
    return pd.DataFrame({'timestamp':times,'open':100.,'high':np.maximum(100,close)+1,
                         'low':np.minimum(100,close)-1,'close':close,'volume':1.})


def test_loader_stops_before_any_oos_row(research,monkeypatch):
    data=candles(pd.date_range('2024-12-31 23:30',periods=2,freq='15min',tz='UTC'))
    prefix=data.to_csv(index=False).encode()
    class Guard(BytesIO):
        def read(self,n=-1):
            assert self.tell()<len(prefix),'OOS read attempted'
            return super().read(n)
        def readline(self,*args):
            assert self.tell()<len(prefix),'OOS read attempted'
            return super().readline(*args)
    source=Path("/invented-only.csv")
    def fake_open(self, mode, *, buffering):
        assert self==source and mode=="rb" and buffering==0
        return Guard(prefix+b"OOS CONTENT MUST NEVER BE REQUESTED")
    monkeypatch.setattr(Path,"open",fake_open)
    # Narrow only the synthetic expected calendar, never production constants.
    from quant_research.research.periods import ResearchPeriod
    monkeypatch.setattr(research,'DEVELOPMENT',ResearchPeriod('synthetic',data.timestamp.iloc[0],pd.Timestamp('2025-01-01',tz='UTC')))
    result=research.load_development(source)
    assert len(result)==2


def test_fixed_grid_and_pair_counts_and_years(research,monkeypatch):
    assert research.WINDOW_DAYS==(30,90,180,365)
    assert [v*research.BARS_PER_DAY for v in research.WINDOW_DAYS]==[2880,8640,17280,35040]
    # Shorten observation conversion on synthetic data only for an orchestration test.
    monkeypatch.setattr(research,'BARS_PER_DAY',1)
    data=candles(pd.date_range('2020-12-28',periods=600,freq='15min',tz='UTC'))
    original=data.copy(deep=True)
    full,quintiles,yearly,warmup=research.research_tables(data)
    assert len(full)==len(quintiles)==100
    assert len(yearly)==500 and len(warmup)==20
    expected=[(n,w,h) for n in (4,8,16,32,96) for w in (30,90,180,365) for h in (1,2,4,8,16)]
    assert list(full[['N','W_days','H']].itertuples(index=False,name=None))==expected
    assert full.n_obs.eq(600-full.N-full.W-full.H).all()
    assert yearly.groupby(['N','W_days','H']).n_obs.sum().to_dict()==full.set_index(['N','W_days','H']).n_obs.to_dict()
    pd.testing.assert_frame_equal(data,original)


def test_slice_before_features_and_targets(research,monkeypatch):
    monkeypatch.setattr(research,'BARS_PER_DAY',1)
    data=candles(pd.date_range('2024-12-25',periods=800,freq='15min',tz='UTC'))
    real_feature,real_target=research.trailing_momentum,research.tradable_forward_return
    def feature(frame,n):
        assert frame.timestamp.lt(research.DEVELOPMENT.end).all()
        return real_feature(frame,n)
    def target(frame,h):
        assert frame.timestamp.lt(research.DEVELOPMENT.end).all()
        return real_target(frame,h)
    monkeypatch.setattr(research,'trailing_momentum',feature)
    monkeypatch.setattr(research,'tradable_forward_return',target)
    before=research.research_tables(data)
    data.loc[data.timestamp.ge(research.DEVELOPMENT.end),['open','high','low','close']]*=100
    after=research.research_tables(data)
    for first,second in zip(before,after):
        pd.testing.assert_frame_equal(first,second)


def test_hit_rate_and_asymmetric_baselines(research):
    pairs=pd.DataFrame({'alpha':[1.,1.,-1.,-1.,0.,1.],'target':[1.,2.,3.,-1.,4.,0.]})
    result=research.alpha_summary(pairs)
    assert result['n_obs']==6 and result['n_directional']==4
    assert result['hit_rate']==.75
    assert result['always_up_baseline']==result['majority_direction_baseline']==.75
    assert result['always_down_baseline']==.25
    assert result['independent_sign_baseline']==.5
    assert result['mean_positive']==1.
    assert result['mean_negative']==1.
    assert result['target_up_fraction']==4/6


def test_quintiles_and_unavailable_ties(research):
    pairs=pd.DataFrame({'alpha':np.arange(10.),'target':np.arange(10.)})
    q=research.alpha_quantiles(pairs)
    assert q['q5_gt_q1'] and q['strictly_increasing']
    assert sum(q[f'Q{k}_n'] for k in range(1,6))==10
    pairs['alpha']=0.
    q=research.alpha_quantiles(pairs)
    assert q['q5_gt_q1'] is None and q['strictly_increasing'] is None
    assert q['unassigned']==10


def test_365_day_leap_year_warmup(research):
    from quant_research.research.rolling_rank import rolling_rank_reversal_alpha
    data=candles(pd.date_range('2020-01-01',periods=35250,freq='15min',tz='UTC'))
    for n in (4,8,16,32,96):
        alpha=rolling_rank_reversal_alpha(research.trailing_momentum(data,n),35040)
        assert alpha.first_valid_index()==35040+n
        expected=pd.Timestamp('2020-12-31',tz='UTC')+pd.Timedelta(minutes=15*n)
        assert data.timestamp.iloc[alpha.first_valid_index()]==expected


def test_alpha_evaluation_undefined_is_explicit(research):
    pairs=pd.DataFrame({'alpha':pd.Series([],dtype=float),'target':pd.Series([],dtype=float)})
    result=research.alpha_summary(pairs)
    assert result['n_obs']==result['n_directional']==0
    assert np.isnan(result['pearson']) and np.isnan(result['spearman'])
    assert np.isnan(result['hit_rate'])

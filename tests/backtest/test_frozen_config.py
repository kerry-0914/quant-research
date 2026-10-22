"""Configuration verification only: no historical data or strategy replay."""

from dataclasses import FrozenInstanceError, asdict, replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quant_research.backtest.config import DevelopmentBacktestConfig, FROZEN_DEVELOPMENT_CONFIG as C
from quant_research.backtest.execution import BAR, FillModel, TargetDecision, make_order, price_fill
from quant_research.research.features import trailing_momentum
from quant_research.research.periods import DEVELOPMENT
from quant_research.research.rolling_rank import rolling_rank_reversal_alpha

ROOT = Path(__file__).resolve().parents[2]


def test_exact_frozen_values():
    assert (C.N,C.W_days,C.W)==(16,90,8640)
    assert C.W==C.W_days*96
    assert pd.Timestamp(C.period_start)==DEVELOPMENT.start
    assert pd.Timestamp(C.period_end_exclusive)==DEVELOPMENT.end
    assert C.initial_equity_usdt==100000.0 and C.initial_quantity_btc==0.0
    assert C.maximum_absolute_target_weight==C.additional_leverage==1.0
    assert C.target_mapping=="identity" and C.taker_fee_rate==.0004
    assert C.fill_fraction==1.0 and C.quantity_rounding=="none"
    assert C.minimum_notional==C.minimum_trade_quantity==0.0
    assert C.funding_policy=="excluded_unverified_not_historical_zero"
    assert C.sizing=="target_weight*execution_open_pre_trade_equity/execution_open"
    assert C.terminal_policy=="flat_at_last_in_period_open_override_alpha"


def test_immutable_including_nested_values():
    with pytest.raises(FrozenInstanceError):
        C.N=4
    with pytest.raises(TypeError):
        C.slippage_scenarios_bps[0]=0.
    copied=asdict(C)
    copied['N']=4
    assert C.N==16 and isinstance(C.metrics,tuple)


@pytest.mark.parametrize("changes",[
    {'N':4},{'N':16.0},{'N':True},{'W_days':180},{'W':8641},
    {'period_start':'2025-01-01T00:00:00+00:00'},
    {'period_end_exclusive':'2026-01-01T00:00:00+00:00'},
    {'initial_equity_usdt':0.0},{'initial_equity_usdt':float('nan')},
    {'taker_fee_rate':-.1},{'taker_fee_rate':float('inf')},{'taker_fee_rate':0.0},
    {'slippage_scenarios_bps':(0.,1.,2.)},{'slippage_scenarios_bps':[1.,0.,2.]},
    {'slippage_scenarios_bps':(1,0,2)},{'primary_slippage_bps':0.0},
    {'funding_policy':'verified_zero'},{'result_label':'net'},
    {'fill_fraction':.5},{'maximum_absolute_target_weight':2.0},
    {'execution_timing':'same_bar_open'},{'gross_method':'independent_zero_cost_replay'},
])
def test_overrides_and_invalid_types_are_rejected(changes):
    with pytest.raises(ValueError,match="frozen|noncanonical"):
        replace(C,**changes)


def test_primary_and_sensitivities_have_fixed_order():
    assert C.slippage_scenarios_bps==(1.,0.,2.)
    assert C.primary_slippage_bps==1.
    assert C.sensitivity_slippage_bps==(0.,2.)
    assert len(set(C.slippage_scenarios_bps))==3
    assert C.primary_slippage_bps not in C.sensitivity_slippage_bps


@pytest.mark.parametrize("bps,buy_price,sell_price,buy_fee",[
    (0.,100.,100.,20.), (1.,100.01,99.99,20.002), (2.,100.02,99.98,20.004),
])
def test_fee_and_slippage_units_with_synthetic_fills(bps,buy_price,sell_price,buy_fee):
    assert C.taker_fee_rate*10000==4
    t=datetime(2000,1,1,tzinfo=timezone.utc)
    buy=make_order(TargetDecision(t,.5),t+BAR,C.initial_equity_usdt,100.,0.)
    sell=make_order(TargetDecision(t,-.5),t+BAR,C.initial_equity_usdt,100.,0.)
    model=FillModel(C.taker_fee_rate,bps)
    a,b=price_fill(buy,model),price_fill(sell,model)
    assert a.quantity==500 and b.quantity==-500
    assert a.price==pytest.approx(buy_price)
    assert b.price==pytest.approx(sell_price)
    assert a.fee==pytest.approx(buy_fee)
    # Neither metrics nor a strategy sequence is run here.


def test_frozen_warmup_previous_valid_history_and_next_open():
    size=C.N+C.W+4
    close=100.+np.arange(size)/10
    synthetic=pd.DataFrame(dict(timestamp=pd.date_range('2000-01-01',periods=size,freq='15min',tz='UTC'),
                                 open=close,high=close+1,low=close-1,close=close,volume=1.))
    momentum=trailing_momentum(synthetic,C.N)
    alpha=rolling_rank_reversal_alpha(momentum,C.W)
    assert momentum.first_valid_index()==16
    assert alpha.first_valid_index()==8656
    assert alpha.iloc[:8656].isna().all()
    assert alpha.iloc[8656:].notna().all()
    i=8656
    history=momentum.iloc[i-C.W:i]
    p=(history.lt(momentum.iloc[i]).sum()+.5*history.eq(momentum.iloc[i]).sum())/C.W
    assert alpha.iloc[i]==1-2*p
    decision=TargetDecision(synthetic.timestamp.iloc[i],float(alpha.iloc[i]))
    assert decision.available_at==synthetic.timestamp.iloc[8657]
    with pytest.raises(ValueError,match="next open"):
        make_order(decision,synthetic.timestamp.iloc[i],100000.,100.,0.)
    make_order(decision,synthetic.timestamp.iloc[i+1],100000.,100.,0.)
    # Missing observations delay warmup rather than counting as valid history.
    missing=momentum.copy()
    missing.iloc[20]=np.nan
    assert rolling_rank_reversal_alpha(missing,C.W).first_valid_index()==8657


def test_missing_target_and_zero_remain_distinct():
    t=datetime(2000,1,1,tzinfo=timezone.utc)
    assert make_order(TargetDecision(t,float('nan')),t+BAR,100000.,100.,500.) is None
    flat=make_order(TargetDecision(t,0.),t+BAR,100000.,100.,500.)
    assert flat.quantity==-500


def test_funding_exclusion_and_metric_labels():
    assert C.result_label=='excluding funding'
    assert 'excluding funding' in C.adjusted_result_label
    assert 'excluding funding' in C.gross_result_label
    assert 'unverified' in C.funding_policy
    assert 'funding' in C.excluded_mechanics
    assert C.gross_method=='same_actual_quantity_path_add_back_cumulative_fees_and_slippage'
    assert C.valuation=='bar_close_mark_after_that_bars_open_fills'
    assert len(C.metrics)==20 and len(set(C.metrics))==20
    assert C.tail_fractions==(.01,.05)
    assert 'daily' in C.sharpe and 'sqrt365' in C.sharpe


def test_serialization_roundtrip_and_file_agreement():
    encoded=C.to_json().encode('utf-8')
    assert encoded.endswith(b'\n') and b'\r' not in encoded
    assert DevelopmentBacktestConfig.from_json(C.to_json())==C
    assert DevelopmentBacktestConfig().to_json()==C.to_json()
    assert (ROOT/'docs/research/task7b2a_config.json').read_bytes()==encoded
    assert C.fingerprint()==hashlib.sha256(encoded).hexdigest()


@pytest.mark.parametrize("change",['missing','extra','changed','duplicate','array'])
def test_bad_json_rejected(change):
    data=json.loads(C.to_json())
    if change=='missing':
        del data['W']
    elif change=='extra':
        data['new_parameter']=1
    elif change=='changed':
        data['primary_slippage_bps']=2.0
    text=json.dumps(data)
    if change=='duplicate':
        text='{"N":16,"N":16}'
    elif change=='array':
        text='[]'
    with pytest.raises(ValueError):
        DevelopmentBacktestConfig.from_json(text)


def test_fingerprint_manifest_reproduces_exact_bytes_without_circular_hash():
    path=ROOT/'docs/research/task7b2a_fingerprints.json'
    manifest=json.loads(path.read_text(encoding='utf-8'))
    assert manifest['protocol_id']==C.protocol_id and manifest['algorithm']=='SHA-256'
    assert 'docs/research/task7b2a_fingerprints.json' not in manifest['files']
    for name,expected in manifest['files'].items():
        assert name.startswith(('src/quant_research/','docs/research/'))
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected
    assert manifest['files']['docs/research/task7b2a_config.json']==C.fingerprint()
    protocol=(ROOT/'docs/research/task7b2a_backtest_protocol.md').read_text(encoding='utf-8')
    assert manifest['files']['docs/research/task7b2a_backtest_protocol.md'] not in protocol


def test_configuration_has_no_data_io_or_oos_access(monkeypatch):
    def forbidden(*args,**kwargs):
        raise AssertionError('Configuration attempted file/data access')
    monkeypatch.setattr('builtins.open',forbidden)
    monkeypatch.setattr(Path,'open',forbidden)
    monkeypatch.setattr(pd,'read_csv',forbidden)
    config=DevelopmentBacktestConfig.from_json(C.to_json())
    assert config.fingerprint()==C.fingerprint()
    assert pd.Timestamp(config.period_end_exclusive)==DEVELOPMENT.end

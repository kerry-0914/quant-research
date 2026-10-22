import importlib
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def validation(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]/"scripts"))
    return importlib.import_module("validate_btc_reversal")


@pytest.mark.parametrize("k", range(26))
def test_frozen_classification(validation, k):
    values = np.array([-np.nextafter(0.,1.)]*k + [0.]*(25-k))
    expected = "Confirmed" if k>=20 else "Mixed / Inconclusive" if k>=13 else "Failed"
    assert validation.classify(values) == (k,expected)


@pytest.mark.parametrize("values", [np.zeros(24), np.full(25,np.nan), np.full(25,np.inf)])
def test_invalid_surface_not_classified(validation, values):
    with pytest.raises(ValueError,match="25 finite"):
        validation.classify(values)


def test_protocol_mismatch_stops_before_load(validation, tmp_path, monkeypatch):
    changed = tmp_path/'changed.md'
    changed.write_text('not the frozen protocol')
    with pytest.raises(ValueError, match='hash mismatch'):
        validation.verify_protocol(changed)
    # Test main's ordering using an explicit failing verifier.
    def fail():
        raise ValueError('Protocol hash mismatch')
    monkeypatch.setattr(validation, 'verify_protocol', fail)
    monkeypatch.setattr(validation, 'load_validation_only', lambda *a: pytest.fail('market access'))
    with pytest.raises(ValueError, match='hash mismatch'):
        validation.main(tmp_path/'out')
    assert not (tmp_path/'out').exists()


def test_loader_never_requests_final_price_fields(validation):
    prefix = ('timestamp,open,high,low,close,volume\n'
              '2024-12-31T23:45:00+00:00,NOT_PARSED,NOT_PARSED,NOT_PARSED,NOT_PARSED,NOT_PARSED\n'
              '2025-01-01T00:00:00+00:00,100,102,99,101,1\n'
              '2025-12-31T23:45:00+00:00,101,103,100,102,1\n'
              '2026-01-01T00:00:00+00:00,')
    class GuardedStream(StringIO):
        def read(self, size=-1):
            assert size == 1 and self.tell() < len(prefix), 'Final prices requested'
            return super().read(size)
        def readline(self, *args):
            assert self.tell() < len(prefix), 'Final prices requested'
            return super().readline(*args)
    class Source:
        def open(self, **kwargs):
            return GuardedStream(prefix+'FORBIDDEN FINAL PRICE FIELDS\n')
    data = validation.load_validation_only(Source())
    assert len(data)==2
    assert data.close.tolist()==[101.,102.]


@pytest.fixture
def synthetic_year():
    rng=np.random.default_rng(37)
    close=100+rng.normal(size=35040)
    return pd.DataFrame({'timestamp':pd.date_range('2025-01-01', periods=35040, freq='15min', tz='UTC'),
                         'open':100.,'high':np.maximum(close,100)+1,'low':np.minimum(close,100)-1,
                         'close':close,'volume':1.})


def test_full_surface_boundaries_no_warmup_or_tail(validation, synthetic_year):
    samples=validation.prepare_validation(synthetic_year)
    assert list(samples)==[(n,h) for n in (4,8,16,32,96) for h in (1,2,4,8,16)]
    for (n,h),sample in samples.items():
        assert len(sample)==35040-n-h
        assert sample.timestamp.iloc[0]==synthetic_year.timestamp.iloc[n]
        assert sample.timestamp.iloc[-1]==synthetic_year.timestamp.iloc[-h-1]
        assert sample.target.iloc[-1]==synthetic_year.close.iloc[-1]/synthetic_year.open.iloc[-h]-1
        assert sample.momentum.iloc[0]==synthetic_year.close.iloc[n]/synthetic_year.close.iloc[0]-1


@pytest.mark.parametrize('damage',['gap','zero','inf'])
def test_invalid_data_stops(validation, synthetic_year, damage):
    if damage=='gap':
        synthetic_year=synthetic_year.drop(index=10)
    elif damage=='zero':
        synthetic_year.loc[10,['open','high','low','close']]=0.
    else:
        synthetic_year.loc[10,'volume']=np.inf
    with pytest.raises(ValueError):
        validation.prepare_validation(synthetic_year)


def test_bootstrap_is_existing_function(validation):
    import research_btc_momentum_reliability as original
    assert validation.bootstrap_ics is original.bootstrap_ics
    assert validation.ic is original.ic
    assert (validation.B, validation.SEED, validation.BLOCK_LENGTHS)==(1000,20261002,(16,64,256))

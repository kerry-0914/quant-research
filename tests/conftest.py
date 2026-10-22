"""Task 10D factories: invented in-memory candles only."""
import numpy as np
import pandas as pd
import pytest

from quant_research.data.access import DatasetSpec, validate_bars
from quant_research.alphas.base import AlphaSpec, SignalFrame, signal_id


@pytest.fixture
def task10d_bars():
    def make(n=220, start="2020-01-01", closes=None, opens=None, frame=None):
        if frame is None:
            close = np.asarray(closes if closes is not None else 100 + np.arange(n)*.1 + np.sin(np.arange(n)), dtype=float)
            opening = np.asarray(opens if opens is not None else close*.99, dtype=float)
            frame = pd.DataFrame(dict(timestamp=pd.date_range(start, periods=len(close), freq="15min", tz="UTC"),
                                      open=opening, high=np.maximum(opening,close)+1,
                                      low=np.minimum(opening,close)*.9, close=close, volume=np.ones(len(close))))
        spec = DatasetSpec(frame.timestamp.iloc[0], frame.timestamp.iloc[-1]+pd.Timedelta(minutes=15),
                           "synthetic_fixture", "task10d-invented", synthetic_fixture_id="task10d-v1")
        return validate_bars(frame, spec)
    return make


@pytest.fixture
def task10d_signals():
    def make(bars, values=None, statuses=None):
        opens = bars.frame.timestamp
        values = np.arange(len(opens),dtype=float) if values is None else np.asarray(values,dtype=float)
        statuses = ["valid"]*len(opens) if statuses is None else statuses
        spec = AlphaSpec("invented", "1", bars.interval_minutes, {}, 1, 0)
        closes = opens + pd.Timedelta(minutes=bars.interval_minutes)
        frame = pd.DataFrame(dict(signal_id=[signal_id(spec,bars.spec,t) for t in opens],
                                  signal_bar_open=opens, signal_bar_close=closes, available_at=closes,
                                  value=values, status=statuses))
        return SignalFrame(frame,spec,bars.spec,bars.source_identity)
    return make

"""Invented fixtures only: open Development, default-locked OOS, real components."""
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest

from quant_research.data.access import DatasetSpec, load_dataset
from quant_research.data.development import (
    DATASET_PATH, development_interval, load_development, read_development,
)
from quant_research.data.storage import load_ohlcv
from quant_research.data.resampling import completed_bars
from quant_research.alphas.close_sma import CloseSmaAlpha
from quant_research.backtest.runner import BacktestSpec, run_backtest
from quant_research.strategies.sign import SignStrategy
from quant_research.research.periods import DEVELOPMENT


HEADER = b"timestamp,open,high,low,close,volume"


class Guarded(BytesIO):
    """Fail on any request that could touch the forbidden price suffix."""
    def __init__(self, raw, permitted):
        super().__init__(raw)
        self.permitted = permitted

    def read(self, size=-1):
        assert size == 1, "No bulk reads or buffering"
        assert self.tell() + size <= self.permitted, "OOS price read attempted"
        return super().read(size)

    def readline(self, size=-1):
        assert size > 0, "Lines must be bounded"
        before = self.tell()
        result = super().readline(size)
        assert before + len(result) <= self.permitted, "OOS price read-ahead"
        return result


def invented(times, newline=b"\n"):
    return HEADER + newline + b"".join(
        t.isoformat().encode() + f",100,200,99,{100+i/100},1".encode() + newline
        for i,t in enumerate(times)
    )


@pytest.mark.parametrize("newline", [b"\n", b"\r\n"])
def test_complete_tail_stops_before_oos_timestamp_and_prices(newline):
    times = pd.date_range("2024-12-31T23:15Z", periods=3, freq="15min")
    prefix = invented(times, newline)
    raw = prefix + b"2025-01-01T00:00:00+00:00,NEVER_READ_VALIDATION\n2026-01-01T00:00:00Z,NEVER_READ_FINAL"
    stream = Guarded(raw, len(prefix))
    frame = read_development(stream, times[0], DEVELOPMENT.end)
    assert frame.timestamp.tolist() == list(times)
    assert stream.tell() == len(prefix)


@pytest.mark.parametrize("year", [2025, 2026])
def test_oos_only_file_rejected_before_price_suffix(year):
    prefix = HEADER + b"\n" + f"{year}-01-01T00:00:00Z,".encode()
    stream = Guarded(prefix + b"FORBIDDEN_PRICE_VALUES", len(prefix))
    with pytest.raises(PermissionError, match="OOS"):
        read_development(stream, DEVELOPMENT.start, DEVELOPMENT.end)
    assert stream.tell() == len(prefix)


def test_missing_last_bar_fails_before_reading_oos_prices():
    times = pd.date_range("2024-12-31T23:15Z", periods=2, freq="15min")
    prefix = invented(times) + b"2025-01-01T00:00:00Z,"
    stream = Guarded(prefix + b"FORBIDDEN", len(prefix))
    with pytest.raises(PermissionError):
        read_development(stream, times[0], DEVELOPMENT.end)
    assert stream.tell() == len(prefix)


@pytest.mark.parametrize("start,end", [
    ("2025-01-01", "2026-01-01"),  # Validation
    ("2026-01-01", "2026-07-01"),  # Final
    ("2024-12-31", "2025-01-02"),  # overlaps Validation
    ("2020-01-01", "2026-07-01"),  # both OOS periods
    ("2019-12-31", "2020-01-02"),
])
def test_unauthorized_period_rejected_before_file_open(monkeypatch, start, end):
    def denied(*args, **kwargs):
        raise AssertionError("File opened for a forbidden period")
    monkeypatch.setattr(Path, "open", denied)
    for loader in (load_development, load_ohlcv):
        with pytest.raises(PermissionError):
            loader(Path("/invented.csv"), start=pd.Timestamp(start, tz="UTC"),
                   end=pd.Timestamp(end, tz="UTC"))


def test_no_boolean_unlock_or_validation_permission_can_unlock_final(tmp_path):
    with pytest.raises(TypeError):
        load_ohlcv(tmp_path/"unused.csv", confirm_final_oos=True)
    with pytest.raises(TypeError):
        load_development(tmp_path/"unused.csv", validation_authorized=True)


@pytest.mark.parametrize("token", [b"bad", b"2020-01-01T00:00:00", b"2020-01-01T08:00:00+08:00"])
def test_invalid_timestamps_rejected_before_numeric_fields(token):
    prefix = HEADER+b"\n"+token+b","
    with pytest.raises(ValueError):
        read_development(Guarded(prefix+b"DO_NOT_READ", len(prefix)),
                         DEVELOPMENT.start, DEVELOPMENT.end)


def test_default_loader_uses_ubuntu_local_path_without_grant(monkeypatch):
    times = pd.date_range("2020-01-01", periods=2, freq="15min", tz="UTC")
    raw = invented(times)
    calls = []
    def fake_open(path, mode, *, buffering):
        assert path == DATASET_PATH and mode == "rb" and buffering == 0
        calls.append(path)
        return BytesIO(raw)
    monkeypatch.setattr(Path, "open", fake_open)
    assert len(load_development()) == 2
    assert len(load_ohlcv()) == 2
    assert len(calls) == 2


def test_development_alpha_and_backtest_need_no_special_grant(tmp_path):
    times = pd.date_range("2020-01-01", periods=128, freq="15min", tz="UTC")
    path = tmp_path/"market.csv"
    path.write_bytes(invented(times))
    end = times[-1]+pd.Timedelta(minutes=15)
    spec = DatasetSpec(times[0], end, "development_csv", "invented-development",
                       relative_path="market.csv")
    base = load_dataset(spec, root=tmp_path)
    assert base.quality["access_policy"] == "development_open"
    alpha = CloseSmaAlpha(window=96).compute(completed_bars(base, 15, end))
    assert alpha.frame.status.eq("valid").any()
    result = run_backtest(base, alpha, SignStrategy(), BacktestSpec(100000., 0., 0.))
    assert len(result.ledger) == len(times)
    assert result.ledger.fill_quantity.ne(0).any()
    assert result.ledger.cumulative_funding.eq(0).all()


@pytest.mark.parametrize("end", ["2025-01-01T00:15:00Z", "2026-07-01T00:00:00Z"])
def test_structured_dataset_request_cannot_cross_development(end):
    with pytest.raises(PermissionError):
        DatasetSpec(DEVELOPMENT.start, pd.Timestamp(end), "development_csv",
                    "invented", relative_path="market.csv")


def test_independent_oos_periods_and_frozen_definitions():
    from quant_research.research.periods import VALIDATION_OOS, FINAL_OOS
    assert VALIDATION_OOS.start == DEVELOPMENT.end
    assert FINAL_OOS.start == VALIDATION_OOS.end
    for period in (VALIDATION_OOS, FINAL_OOS):
        with pytest.raises(PermissionError):
            development_interval(period.start, period.end)


def test_modular_experiment_executes_without_owner_registration(tmp_path):
    import json
    from quant_research.experiments.config import parse_config
    from quant_research.experiments.runner import preflight, run_experiment
    from quant_research.experiments.artifacts import verify_run
    root = Path(__file__).resolve().parents[2]
    value = json.loads((root/"configs/acceptance/close_sma96_sign_synthetic.json").read_text())
    times = pd.date_range("2020-01-01", periods=128, freq="15min", tz="UTC")
    d = value["dataset"]
    d.update(input_kind="development_csv", artifact_id="invented-open-development",
             synthetic_fixture_id=None, relative_path="market.csv", manifest_relative_path=None,
             start_inclusive=times[0].isoformat(),
             end_exclusive=(times[-1]+pd.Timedelta(minutes=15)).isoformat())
    value.update(mode="development", experiment_id="task12c_invented")
    value["alpha"]["parameters"] = {"window": 96}
    value["alpha"]["signal_minutes"] = 15
    value["strategy"]["rebalance_minutes"] = 15
    value["research"] = {"enabled": True, "target": {"id": "next_open_close", "H": 1},
                         "groups": [], "inference": None}
    value["reporting"]["html"] = False
    (tmp_path/"data").mkdir()
    (tmp_path/"data/market.csv").write_bytes(invented(times))
    config = parse_config(value)
    assert preflight(config, project_root=tmp_path)["status"] == "ready"
    result = run_experiment(config, project_root=tmp_path, run_id="invented_task12c")
    assert result.status == "completed"
    assert (result.path/"COMPLETED").is_file()
    verified = verify_run(result.path, approved_root=tmp_path/".cache/experiments")
    assert verified.artifacts["research/diagnostics.csv"]

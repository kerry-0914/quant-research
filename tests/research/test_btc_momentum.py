import importlib.util
from pathlib import Path

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal


SCRIPT = Path(__file__).resolve().parents[2] / "scripts/research_btc_momentum.py"
spec = importlib.util.spec_from_file_location("research_btc_momentum", SCRIPT)
experiment = importlib.util.module_from_spec(spec)
spec.loader.exec_module(experiment)


def canonical(timestamps: pd.DatetimeIndex) -> pd.DataFrame:
    count = len(timestamps)
    return pd.DataFrame({
        "timestamp": timestamps,
        "open": [100.0 + i for i in range(count)],
        "high": [102.0 + i for i in range(count)],
        "low": [99.0 + i for i in range(count)],
        "close": [101.0 + i for i in range(count)],
        "volume": [1.0] * count,
    })


def test_pairwise_removal_and_index_alignment() -> None:
    times = pd.Series(pd.date_range("2020-01-01", periods=4, tz="UTC"), index=[10, 20, 30, 40])
    feature = pd.Series([1.0, float("nan"), 3.0, 0.0], index=times.index)
    target = pd.Series([float("nan"), 0.2, 0.3, 0.0], index=times.index)
    result = experiment.paired_observations(times, feature, target)
    assert result.index.tolist() == [30, 40]
    assert result["timestamp"].tolist() == times.loc[[30, 40]].tolist()
    assert len(result) == 2  # Zeros are available, not dropped here.


def test_directional_hit_rate_and_conditional_means() -> None:
    pairs = pd.DataFrame({"momentum": [1, -1, 1, -1, 0, 1], "forward_return": [2, -2, -2, 2, 9, 0]})
    result = experiment.summarize(pairs)
    assert result["n_obs"] == 6
    assert result["n_directional"] == 4
    assert result["hit_rate"] == 0.5
    assert result["mean_positive"] == 0
    assert result["mean_negative"] == 0


def test_spearman_uses_average_ranks_without_scipy() -> None:
    pairs = pd.DataFrame({"momentum": [1, 1, 2, 3], "forward_return": [1, 2, 2, 3]})
    assert experiment.summarize(pairs)["spearman"] == pytest.approx(5 / 6)


def test_undefined_statistics_are_nan() -> None:
    pairs = pd.DataFrame({"momentum": [0.0] * 3, "forward_return": [0.0] * 3})
    result = experiment.summarize(pairs)
    assert result["n_directional"] == 0
    for key in ("pearson", "spearman", "hit_rate", "mean_positive", "mean_negative"):
        assert pd.isna(result[key])


def test_quantile_order_and_counts() -> None:
    pairs = pd.DataFrame({"momentum": range(10), "forward_return": range(10)})
    result = experiment.quantile_summary(pairs)
    assert result["quantile_status"] == "available"
    assert result["unassigned"] == 0
    for q in range(1, 6):
        assert result[f"Q{q}_n"] == 2
        assert result[f"Q{q}_mean"] == 2 * (q - 1) + 0.5


def test_duplicate_quantile_edges_report_unassigned() -> None:
    pairs = pd.DataFrame({"momentum": [1.0] * 10, "forward_return": range(10)})
    result = experiment.quantile_summary(pairs)
    assert "duplicate quantile edges" in result["quantile_status"]
    assert result["unassigned"] == 10
    assert all(result[f"Q{q}_n"] == 0 and pd.isna(result[f"Q{q}_mean"]) for q in range(1, 6))


def test_small_quantile_sample_is_explicit() -> None:
    pairs = pd.DataFrame({"momentum": [1, 2], "forward_return": [3, 4]})
    result = experiment.quantile_summary(pairs)
    assert result["unassigned"] == 2
    assert "fewer than 5" in result["quantile_status"]


def test_fixed_grid_and_development_boundary_leakage(monkeypatch: pytest.MonkeyPatch) -> None:
    data = canonical(pd.date_range("2024-12-30", periods=200, freq="15min", tz="UTC"))
    original = data.copy(deep=True)
    real_target = experiment.tradable_forward_return
    calls = []

    def checked_target(frame: pd.DataFrame, horizon: int) -> pd.Series:
        assert (frame["timestamp"] < experiment.DEVELOPMENT.end).all()
        calls.append(horizon)
        return real_target(frame, horizon)

    monkeypatch.setattr(experiment, "tradable_forward_return", checked_target)
    development, full, quantiles, yearly = experiment.research_tables(data)
    assert calls == [1, 2, 4, 8, 16]
    expected_pairs = [(n, h) for n in (4, 8, 16, 32, 96) for h in (1, 2, 4, 8, 16)]
    assert list(full[["N", "H"]].itertuples(index=False, name=None)) == expected_pairs
    assert list(quantiles[["N", "H"]].itertuples(index=False, name=None)) == expected_pairs
    assert len(yearly) == 125
    for row in full.itertuples():
        assert row.n_obs == len(development) - row.N - row.H
    changed = data.copy()
    outside = changed["timestamp"].ge(experiment.DEVELOPMENT.end)
    changed.loc[outside, ["open", "high", "low", "close"]] *= 100
    altered = experiment.research_tables(changed)
    for before, after in zip((development, full, quantiles, yearly), altered):
        assert_frame_equal(before, after)
    assert_frame_equal(data, original)


def test_year_grouping_uses_signal_time() -> None:
    data = canonical(pd.date_range("2020-12-31 22:00", periods=20, freq="15min", tz="UTC"))
    _, full, _, yearly = experiment.research_tables(data)
    pair = yearly.loc[yearly["N"].eq(4) & yearly["H"].eq(2)].set_index("year")
    # Four usable 2020 signals, including 23:30 and 23:45 with 2021 exits.
    assert pair.loc[2020, "n_obs"] == 4
    assert pair.loc[2021, "n_obs"] == 10
    assert pair["n_obs"].sum() == full.loc[full["N"].eq(4) & full["H"].eq(2), "n_obs"].iloc[0]


def test_no_development_data_is_rejected() -> None:
    data = canonical(pd.date_range("2019-01-01", periods=3, freq="15min", tz="UTC"))
    with pytest.raises(ValueError, match="No Development data"):
        experiment.research_tables(data)

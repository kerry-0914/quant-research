import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def reliability(monkeypatch):
    scripts = Path(__file__).resolve().parents[2] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    spec = importlib.util.spec_from_file_location("reliability", scripts / "research_btc_momentum_reliability.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_year_is_signal_year(reliability):
    sample = pd.DataFrame({
        "timestamp": pd.to_datetime(["2020-12-31T23:45Z", "2021-01-01T00:00Z"]),
        "momentum": [1., 2.], "target": [3., 4.],
    })
    result = reliability.year_table(sample).set_index("year")
    assert result.loc[2020, "n_obs"] == result.loc[2021, "n_obs"] == 1
    assert result.loc[2022, "n_obs"] == 0


@pytest.mark.parametrize("h", [1, 2, 4, 8, 16])
def test_offsets_cover_once_with_nonoverlapping_targets(reliability, h):
    sample = pd.DataFrame({"position": np.arange(7, 87)})
    groups = reliability.offset_samples(sample, h)
    combined = pd.concat(groups)
    assert sorted(combined.position) == list(sample.position)
    assert combined.index.is_unique
    for offset, group in enumerate(groups):
        positions = group.position.to_numpy()
        assert (positions % h == offset).all()
        assert (np.diff(positions) == h).all()
        assert (positions[:-1] + h < positions[1:] + 1).all()


@pytest.mark.parametrize("length", [1, 4, 7, 23])
def test_block_indices_length_bounds_non_circular_and_determinism(reliability, length):
    first = reliability.moving_block_indices(23, length, np.random.default_rng(123))
    second = reliability.moving_block_indices(23, length, np.random.default_rng(123))
    np.testing.assert_array_equal(first, second)
    assert len(first) == 23
    assert first.min() >= 0 and first.max() < 23
    for start in range(0, 23, length):
        block = first[start:start+length]
        assert block[0] <= 23-length
        assert (np.diff(block) == 1).all()
    paired = np.column_stack([np.arange(23), 7*np.arange(23)+3])
    sampled = paired[first]
    np.testing.assert_array_equal(sampled[:, 1], 7*sampled[:, 0]+3)


@pytest.mark.parametrize("length", [0, -1, 24])
def test_invalid_block_length(reliability, length):
    with pytest.raises(ValueError, match="block length"):
        reliability.moving_block_indices(23, length, np.random.default_rng(1))


def test_weighted_bootstrap_matches_explicit_expansion_and_reranking(reliability):
    # Ties and repeated observations exercise resampling-induced rank changes.
    sample = pd.DataFrame({"momentum": [1., 1., 2., 4., 3., 7., 5., 8.], "target": [3., 2., 2., 8., 1., 6., 5., 9.]})
    draws = reliability.bootstrap_ics(sample, 3, replications=12, seed=123)
    again = reliability.bootstrap_ics(sample, 3, replications=12, seed=123)
    np.testing.assert_array_equal(draws, again)
    rng = np.random.default_rng(123)
    for row in draws:
        expanded = sample.iloc[reliability.moving_block_indices(len(sample), 3, rng)].reset_index(drop=True)
        expected = reliability.ic(expanded)
        np.testing.assert_allclose(row, [expected["pearson"], expected["spearman"]], atol=1e-12, rtol=0)
    assert np.isfinite(draws).all()


def test_block_equal_sample_size_reproduces_original(reliability):
    sample = pd.DataFrame({"momentum": [1., 3., 2., 4.], "target": [2., 1., 3., 4.]})
    draws = reliability.bootstrap_ics(sample, 4, replications=3)
    original = reliability.ic(sample)
    np.testing.assert_allclose(draws, np.tile([original["pearson"], original["spearman"]], (3, 1)), atol=1e-12)


def test_undefined_draws_are_not_silently_removed(reliability):
    sample = pd.DataFrame({"momentum": [1.] * 4, "target": [2.] * 4})
    with pytest.raises(ValueError, match="Undefined bootstrap IC"):
        reliability.bootstrap_ics(sample, 4, replications=2)


@pytest.fixture
def reference(reliability):
    import benchmark_btc_momentum_bootstrap
    return benchmark_btc_momentum_bootstrap


@pytest.mark.parametrize("ties", ["none", "feature", "target", "both"])
@pytest.mark.parametrize("seed", [0, 123, 20261002])
@pytest.mark.parametrize("length", [1, 7, 23])
def test_optimized_matches_old_and_expanded(reliability, reference, ties, seed, length):
    rng = np.random.default_rng(901)
    x, y = rng.normal(size=(2, 23))
    if ties in ("feature", "both"):
        x = np.round(x)
    if ties in ("target", "both"):
        y = np.round(y)
    sample = pd.DataFrame({"momentum": x, "target": y})
    actual = reliability.bootstrap_ics(sample, length, replications=20, seed=seed)
    old = reference.reference_bootstrap(sample, length, replications=20, seed=seed)
    np.testing.assert_allclose(actual, old, atol=1e-12, rtol=0)
    np.testing.assert_array_equal(actual, reliability.bootstrap_ics(sample, length, 20, seed))
    np.testing.assert_allclose(np.quantile(actual, [0.5, 0.025, 0.975], axis=0),
                               np.quantile(old, [0.5, 0.025, 0.975], axis=0), atol=1e-12, rtol=0)
    rng = np.random.default_rng(seed)
    for draw in actual:
        indices = reference.reference_indices(len(sample), length, rng)
        expanded = reliability.ic(sample.iloc[indices].reset_index(drop=True))
        np.testing.assert_allclose(draw, [expanded["pearson"], expanded["spearman"]],
                                   atol=1e-12, rtol=0)


@pytest.mark.parametrize("counts", [[0, 1, 50, 0, 2, 7], [3, 0, 1, 17, 0, 2]])
def test_weighted_ranks_and_correlations_with_missing_and_repeated_values(reliability, counts):
    x = np.array([1., 1., 3., 8., 3., 4.])
    y = np.array([9., 2., 2., 1., 7., 4.])
    counts = np.array(counts, dtype=float)
    expanded_indices = np.repeat(np.arange(len(x)), counts.astype(int))
    expanded_x, expanded_y = pd.Series(x[expanded_indices]), pd.Series(y[expanded_indices])
    ranks = []
    for values, expanded in ((x, expanded_x), (y, expanded_y)):
        _, codes = np.unique(values, return_inverse=True)
        rank = reliability.resampled_ranks(codes, counts)
        np.testing.assert_array_equal(rank[expanded_indices], expanded.rank(method="average"))
        ranks.append(rank)
    np.testing.assert_allclose(reliability.weighted_correlation(x, y, counts),
                               expanded_x.corr(expanded_y), atol=1e-12, rtol=0)
    mean_rank = (counts.sum() + 1) / 2
    np.testing.assert_allclose(reliability._centered_correlation(
        ranks[0]-mean_rank, ranks[1]-mean_rank, counts),
        expanded_x.rank().corr(expanded_y.rank()), atol=1e-12, rtol=0)


@pytest.mark.parametrize("shift,scale", [(0., 1.), (1e12, 1.), (0., 1e-12)])
def test_centered_pearson_stability(reliability, reference, shift, scale):
    x = shift + scale * np.array([1., 3., 2., 5., 7., 4.])
    y = shift + scale * np.array([7., 1., 5., 2., 9., 3.])
    counts = np.array([2., 0., 3., 4., 1., 6.])
    indices = np.repeat(np.arange(len(x)), counts.astype(int))
    actual = reliability.weighted_correlation(x, y, counts)
    np.testing.assert_allclose(actual, np.corrcoef(x[indices], y[indices])[0, 1], atol=1e-12, rtol=0)
    np.testing.assert_allclose(actual, reference.reference_correlation(x, y, counts), atol=1e-12, rtol=0)


@pytest.mark.parametrize("constant", ["momentum", "target", "both"])
def test_degenerate_bootstrap_still_raises(reliability, constant):
    sample = pd.DataFrame({"momentum": [1., 2., 3., 4.], "target": [4., 1., 3., 2.]})
    for column in (sample.columns if constant == "both" else [constant]):
        sample[column] = 2.
    with pytest.raises(ValueError, match="Undefined bootstrap IC"):
        reliability.bootstrap_ics(sample, 4, replications=3)


@pytest.mark.parametrize("length", [1, 7, 16, 64, 256])
def test_index_stream_matches_frozen_reference(reliability, reference, length):
    old_rng, new_rng = np.random.default_rng(20261002), np.random.default_rng(20261002)
    for _ in range(20):
        np.testing.assert_array_equal(reliability.moving_block_indices(301, length, new_rng),
                                      reference.reference_indices(301, length, old_rng))

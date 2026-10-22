"""Explicit paired noncircular moving-block correlation bootstrap only.

Pure sampler/weighted-rank arithmetic ported from
scripts/research_btc_momentum_reliability.py (moving_block_indices,
weighted_correlation, _centered_correlation, resampled_ranks, bootstrap_ics).
No script imports, default execution, block calibration or economic inference.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from quant_research.alphas.base import numeric, positive_int


@dataclass(frozen=True)
class BootstrapSpec:
    B: int
    seed: int
    block_length: int
    block_semantics: str = "noncircular_truncate_final"
    percentile_method: str = "linear"
    confidence_level: float = .95
    schema_version: int = 1

    def __post_init__(self) -> None:
        positive_int(self.B, "B")
        positive_int(self.block_length, "block_length")
        if type(self.seed) is not int or self.seed < 0:
            raise ValueError("Explicit nonnegative integer seed required")
        if self.block_semantics != "noncircular_truncate_final" or self.percentile_method != "linear":
            raise ValueError("Unsupported bootstrap/percentile convention")
        if type(self.confidence_level) is not float or not 0 < self.confidence_level < 1:
            raise ValueError("Confidence level must be a float in (0,1)")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("Unsupported bootstrap schema")


class UndefinedBootstrapDraw(ValueError):
    """No result/CI is published after an invalid draw."""
    def __init__(self, draw_index: int, reason: str):
        self.draw_index = draw_index
        self.attempted_draws = draw_index + 1
        self.invalid_reason = reason
        super().__init__(f"Undefined bootstrap IC at draw {draw_index}: {reason}; no draws discarded")


def moving_block_indices(size: int, length: int, rng: np.random.Generator) -> np.ndarray:
    positive_int(size, "size")
    positive_int(length, "block length")
    if length > size or not isinstance(rng, np.random.Generator):
        raise ValueError("Block length must not exceed size; Generator required")
    starts = rng.integers(0, size - length + 1, size=(size + length - 1) // length)
    return (starts[:, None] + np.arange(length)).ravel()[:size]


def _centered_correlation(dx: np.ndarray, dy: np.ndarray, counts: np.ndarray) -> float:
    xx = np.einsum("i,i,i->", counts, dx, dx, optimize=False)
    yy = np.einsum("i,i,i->", counts, dy, dy, optimize=False)
    xy = np.einsum("i,i,i->", counts, dx, dy, optimize=False)
    denominator = np.sqrt(xx * yy)
    return float(xy / denominator) if denominator > 0 else float("nan")


def _weighted_correlation(x: np.ndarray, y: np.ndarray, counts: np.ndarray) -> float:
    total = counts.sum()
    dx = x - np.einsum("i,i->", counts, x) / total
    dy = y - np.einsum("i,i->", counts, y) / total
    return _centered_correlation(dx, dy, counts)


def _resampled_ranks(codes: np.ndarray, counts: np.ndarray) -> np.ndarray:
    frequencies = np.bincount(codes, weights=counts)
    ranks = np.cumsum(frequencies)
    frequencies -= 1
    frequencies *= 0.5
    ranks -= frequencies
    return ranks[codes]


@dataclass(frozen=True, init=False)
class BootstrapResult:
    spec: BootstrapSpec
    n_obs: int
    draw_count: int
    invalid_draw_count: int
    invalid_reason: str | None
    ci_type: str
    conditional_scope: str
    schema_version: int
    _draws: np.ndarray
    _intervals: pd.DataFrame

    def __init__(self, spec: BootstrapSpec, n_obs: int, draws: np.ndarray):
        tail = (1-spec.confidence_level)/2
        limits = np.quantile(draws, [tail, 1-tail], axis=0, method=spec.percentile_method)
        intervals = pd.DataFrame(dict(metric=["pearson", "spearman"], lower=limits[0], upper=limits[1]))
        for key, value in dict(spec=spec, n_obs=n_obs, draw_count=len(draws), invalid_draw_count=0,
                               invalid_reason=None, ci_type="percentile",
                               conditional_scope="selected finite chronological pairs; fixed setting; no calibration claim",
                               schema_version=1, _draws=draws.copy(), _intervals=intervals.copy(deep=True)).items():
            object.__setattr__(self, key, value)

    @property
    def draws(self) -> np.ndarray:
        return self._draws.copy()

    @property
    def intervals(self) -> pd.DataFrame:
        return self._intervals.copy(deep=True)


def bootstrap_correlations(pairs: pd.DataFrame, spec: BootstrapSpec) -> BootstrapResult:
    """Only explicitly selected timestamp/alpha/target columns, in strict time order."""
    if not isinstance(spec, BootstrapSpec) or not isinstance(pairs, pd.DataFrame) or tuple(pairs.columns) != ("timestamp", "alpha", "target"):
        raise ValueError("Explicit timestamp/alpha/target pairs and BootstrapSpec required")
    times = pairs.timestamp
    if not isinstance(times.dtype, pd.DatetimeTZDtype) or str(times.dt.tz) != "UTC" or times.isna().any() or not times.is_unique or not times.is_monotonic_increasing:
        raise ValueError("Strict chronological UTC paired timestamps required")
    if len(pairs) < 2 or spec.block_length > len(pairs):
        raise ValueError("At least two pairs and block length <= sample size required")
    x, y = numeric(pairs.alpha, "alpha"), numeric(pairs.target, "target")
    _, x_codes = np.unique(x, return_inverse=True)
    _, y_codes = np.unique(y, return_inverse=True)
    rng = np.random.default_rng(spec.seed)
    draws = np.empty((spec.B, 2))
    for b in range(spec.B):
        indices = moving_block_indices(len(pairs), spec.block_length, rng)
        counts = np.bincount(indices, minlength=len(pairs)).astype(float)
        draws[b, 0] = _weighted_correlation(x, y, counts)
        rx = _resampled_ranks(x_codes, counts)
        ry = _resampled_ranks(y_codes, counts)
        rx -= (len(pairs) + 1) / 2
        ry -= (len(pairs) + 1) / 2
        draws[b, 1] = _centered_correlation(rx, ry, counts)
        if not np.isfinite(draws[b]).all():
            raise UndefinedBootstrapDraw(b, "constant or numerically undefined resampled column")
    return BootstrapResult(spec, len(pairs), draws)

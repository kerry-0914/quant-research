"""Development-only descriptive reliability of an exploratory reversal finding."""

import numpy as np
import pandas as pd

from audit_btc_momentum_research import load_development_only
from momentum_reliability_checkpoint import DEFAULT_CACHE, configuration, run_settings
from research_btc_momentum import DATASET_PATH, LOOKBACKS, HORIZONS, YEARS
from quant_research.research.features import trailing_momentum
from quant_research.research.forward_returns import tradable_forward_return
from quant_research.research.periods import DEVELOPMENT, get_development_data


SEED = 20261002
B = 1000
BLOCK_LENGTHS = (16, 64, 256)


def ic(sample: pd.DataFrame) -> dict[str, float | int]:
    x, y = sample["momentum"], sample["target"]
    pearson = spearman = float("nan")
    if len(sample) > 1 and x.nunique() > 1 and y.nunique() > 1:
        pearson = x.corr(y)
        spearman = x.rank(method="average").corr(y.rank(method="average"))
    return {"n_obs": len(sample), "pearson": pearson, "spearman": spearman}


def year_table(sample: pd.DataFrame) -> pd.DataFrame:
    """Assign observations by signal year, not target year."""
    return pd.DataFrame([
        {"year": year, **ic(sample.loc[sample.timestamp.dt.year.eq(year)])}
        for year in YEARS
    ])


def offset_samples(sample: pd.DataFrame, horizon: int) -> list[pd.DataFrame]:
    """Use original signal positions, never renumber the filtered sample.

    Signal t covers bars t+1 through t+H. The next signal t+H covers
    t+H+1 through t+2H: disjoint target bars. Features can remain dependent.
    """
    return [sample.loc[sample.position.mod(horizon).eq(offset)] for offset in range(horizon)]


def moving_block_indices(size: int, length: int, rng: np.random.Generator) -> np.ndarray:
    """Non-circular blocks with replacement; truncate the final block only."""
    if not 1 <= length <= size:
        raise ValueError("block length must be between 1 and sample size")
    starts = rng.integers(0, size - length + 1, size=(size + length - 1) // length)
    return (starts[:, None] + np.arange(length)).ravel()[:size]


def weighted_correlation(x: np.ndarray, y: np.ndarray, counts: np.ndarray) -> float:
    """Correlation of the expanded sample represented by frequency weights."""
    total = counts.sum()
    dx = x - np.einsum("i,i->", counts, x) / total
    dy = y - np.einsum("i,i->", counts, y) / total
    return _centered_correlation(dx, dy, counts)


def _centered_correlation(dx: np.ndarray, dy: np.ndarray, counts: np.ndarray) -> float:
    """Fuse weighted centered products without allocating product arrays.

    Keep centered sums rather than subtracting large raw second moments.
    optimize=False uses direct contractions, not BLAS/multithreaded dot paths.
    """
    xx = np.einsum("i,i,i->", counts, dx, dx, optimize=False)
    yy = np.einsum("i,i,i->", counts, dy, dy, optimize=False)
    xy = np.einsum("i,i,i->", counts, dx, dy, optimize=False)
    denominator = np.sqrt(xx * yy)
    return float(xy / denominator) if denominator > 0 else float("nan")


def resampled_ranks(codes: np.ndarray, counts: np.ndarray) -> np.ndarray:
    """Exact average ranks for each value in the resampled multiset.

    Sorted unique-value codes are fixed, but frequencies and thus ranks are
    recomputed every replication. Zero-frequency values have zero weight.
    """
    frequencies = np.bincount(codes, weights=counts)
    ranks = np.cumsum(frequencies)
    frequencies -= 1
    frequencies *= 0.5
    ranks -= frequencies
    return ranks[codes]


def bootstrap_ics(
    sample: pd.DataFrame, length: int, replications: int = B, seed: int = SEED,
) -> np.ndarray:
    """Moving-block Pearson/Spearman draws; exact frequency-weighted calculation.

    Each call resets the seeded generator, making N/H/L settings reproducible
    regardless of execution order. This is not a circular or iid bootstrap.
    Undefined draws raise an error rather than being silently discarded.
    """
    values = sample[["momentum", "target"]].to_numpy(dtype=float)
    if len(values) < 2 or not np.isfinite(values).all() or replications < 1:
        raise ValueError("Bootstrap requires finite paired data and positive replications.")
    x, y = values.T
    _, x_codes = np.unique(x, return_inverse=True)
    _, y_codes = np.unique(y, return_inverse=True)
    rng = np.random.default_rng(seed)
    draws = np.empty((replications, 2))
    for b in range(replications):
        indices = moving_block_indices(len(sample), length, rng)
        counts = np.bincount(indices, minlength=len(sample)).astype(float)
        draws[b, 0] = weighted_correlation(x, y, counts)
        # Average ranks, including ties, always sum to size*(size+1)/2.
        # Zero-frequency values carry no weight, regardless of their rank.
        rx = resampled_ranks(x_codes, counts)
        ry = resampled_ranks(y_codes, counts)
        rx -= (len(sample) + 1) / 2
        ry -= (len(sample) + 1) / 2
        draws[b, 1] = _centered_correlation(rx, ry, counts)
    if not np.isfinite(draws).all():
        raise ValueError("Undefined bootstrap IC encountered; no replications were discarded.")
    return draws


def stability(table: pd.DataFrame, unit: str) -> dict[str, int | float]:
    result = {f"n_{unit}": len(table)}
    for metric in ("pearson", "spearman"):
        values = table[metric]
        result[f"negative_{metric}"] = int(values.lt(0).sum())
        result[f"min_{metric}"] = values.min()
        result[f"max_{metric}"] = values.max()
        if unit == "offsets":
            result[f"median_{metric}"] = values.median()
    return result


def prepare_samples(data: pd.DataFrame) -> dict[tuple[int, int], pd.DataFrame]:
    development = get_development_data(data).reset_index(drop=True)
    if development.empty or not development.timestamp.diff().dropna().eq(pd.Timedelta(minutes=15)).all():
        raise ValueError("Development must be nonempty with exact 15-minute spacing.")
    features = {n: trailing_momentum(development, n) for n in LOOKBACKS}
    targets = {h: tradable_forward_return(development, h) for h in HORIZONS}
    samples = {}
    for n in LOOKBACKS:
        for h in HORIZONS:
            sample = pd.DataFrame({
                "timestamp": development.timestamp,
                "position": np.arange(len(development)),
                "momentum": features[n], "target": targets[h],
            }).dropna(subset=["momentum", "target"])
            if sample.empty or not sample.position.diff().dropna().eq(1).all():
                raise ValueError(f"N={n}, H={h}: empty or internally gapped paired sequence.")
            if not np.isfinite(sample[["momentum", "target"]].to_numpy()).all():
                raise ValueError("Non-finite research values encountered.")
            samples[n, h] = sample
    return samples


def print_table(title: str, table: pd.DataFrame) -> None:
    print(f"\n{title}", flush=True)
    print(table.to_string(index=False, float_format=lambda value: f"{value:.8f}"), flush=True)


def main() -> None:
    data = load_development_only(DATASET_PATH)
    config = configuration(data, DATASET_PATH, LOOKBACKS, HORIZONS, BLOCK_LENGTHS, B, SEED)
    samples = prepare_samples(data)
    bootstrap_results = run_settings(samples, config, DEFAULT_CACHE, bootstrap_ics, ic)
    print("1. EXPERIMENT METADATA", flush=True)
    print(f"BTCUSDT perpetual, Binance USD-M Futures, 15m; source={DATASET_PATH}")
    print(f"Development=[{DEVELOPMENT.start}, {DEVELOPMENT.end}); rows={len(data)}")
    print(f"First={data.timestamp.iloc[0]}; last={data.timestamp.iloc[-1]}")
    print(f"Lookbacks={LOOKBACKS}; horizons={HORIZONS}; seed={SEED}; B={B}; block lengths={BLOCK_LENGTHS}")
    print("Original hypothesis: momentum continuation. Reversal is exploratory, discovered in Development.")
    print("Validation and Final OOS price data were not accessed; Development is sliced before labels.")
    print("Labels: close[t+H]/open[t+1]-1, aligned to signal candle OPEN timestamp t.")
    print("Offsets use original signal position modulo H; target bar sets are disjoint within offsets.")
    print("Non-overlapping targets do not imply independent features or observations.")
    print("Non-circular paired moving blocks; final block truncated; seed reset for each N/H/L.")
    print("Spearman ranks are recomputed per bootstrap sample, including resampling-induced ties.")
    print("Percentile intervals are pointwise sensitivity summaries, not independent confirmation or multiplicity-adjusted intervals.")
    baseline, yearly, yearly_summary, offsets, offset_summary = [], [], [], [], []
    for (n, h), sample in samples.items():
        baseline.append({"N": n, "H": h, **ic(sample)})
        years = year_table(sample)
        phases = pd.DataFrame([{"offset": k, **ic(group)} for k, group in enumerate(offset_samples(sample, h))])
        yearly.extend({"N": n, "H": h, **row} for row in years.to_dict("records"))
        offsets.extend({"N": n, "H": h, **row} for row in phases.to_dict("records"))
        yearly_summary.append({"N": n, "H": h, **stability(years, "years")})
        offset_summary.append({"N": n, "H": h, **stability(phases, "offsets")})
    for title, rows in (
        ("2. FULL-SAMPLE IC", baseline), ("3. YEARLY IC", yearly),
        ("4. YEARLY STABILITY", yearly_summary), ("5. NON-OVERLAPPING OFFSETS", offsets),
        ("6. OFFSET ROBUSTNESS", offset_summary),
    ):
        print_table(title, pd.DataFrame(rows))
    print("\n7. BLOCK-BOOTSTRAP PERCENTILE INTERVALS", flush=True)
    print("N H L B original_P median_P p025_P p975_P original_S median_S p025_S p975_S", flush=True)
    for record in bootstrap_results:
        n, h, length = record["key"]
        print(n, h, length, B, *(f"{v:.8f}" for v in record["statistics"]), flush=True)
    print("\n8. GRID-LEVEL DESCRIPTIVE SUMMARY")
    base = pd.DataFrame(baseline)
    for metric in ("pearson", "spearman"):
        print(f"Full-sample negative {metric}: {int(base[metric].lt(0).sum())}/25")
        ys = pd.DataFrame(yearly_summary)[f"negative_{metric}"]
        print(f"Negative {metric} years per cell: min={ys.min()} max={ys.max()} of 5")
        for h in HORIZONS:
            os = pd.DataFrame(offset_summary)
            counts = os.loc[os.H.eq(h), f"negative_{metric}"]
            print(f"H={h}: negative {metric} offsets per cell min={counts.min()} max={counts.max()} of {h}")
    print("Development-only exploratory analysis; no parameter ranking or hypothesis confirmation.")


if __name__ == "__main__":
    main()

"""Predefined, descriptive BTC momentum research on Development data only."""

from pathlib import Path

import pandas as pd

from quant_research.data.storage import load_ohlcv
from quant_research.research.features import trailing_momentum
from quant_research.research.forward_returns import tradable_forward_return
from quant_research.research.periods import DEVELOPMENT, get_development_data


LOOKBACKS = (4, 8, 16, 32, 96)
HORIZONS = (1, 2, 4, 8, 16)
YEARS = tuple(range(DEVELOPMENT.start.year, DEVELOPMENT.end.year))
DATASET_PATH = (
    Path(__file__).resolve().parents[1]
    / "data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv"
)


def paired_observations(
    timestamps: pd.Series, feature: pd.Series, target: pd.Series
) -> pd.DataFrame:
    """Align by signal-row index and remove only unavailable feature/target pairs."""
    pairs = pd.DataFrame({"timestamp": timestamps, "momentum": feature, "forward_return": target})
    pairs = pairs.dropna(subset=["momentum", "forward_return"])
    if pairs[["momentum", "forward_return"]].isin([float("inf"), -float("inf")]).any().any():
        raise ValueError("Non-finite feature/target values cannot be summarized.")
    return pairs


def summarize(pairs: pd.DataFrame) -> dict[str, int | float]:
    """Descriptive statistics on available pairs; undefined statistics are NaN."""
    momentum = pairs["momentum"]
    target = pairs["forward_return"]
    pearson = spearman = float("nan")
    if len(pairs) >= 2 and momentum.nunique() > 1 and target.nunique() > 1:
        pearson = momentum.corr(target)
        # Spearman is Pearson correlation of average ranks (ties stay tied).
        spearman = momentum.rank(method="average").corr(target.rank(method="average"))
    directional = pairs.loc[momentum.ne(0) & target.ne(0)]
    hit_rate = float("nan")
    if not directional.empty:
        hit_rate = (directional["momentum"].gt(0) == directional["forward_return"].gt(0)).mean()
    return {
        "n_obs": len(pairs),
        "pearson": pearson,
        "spearman": spearman,
        "mean_positive": target.loc[momentum.gt(0)].mean(),
        "mean_negative": target.loc[momentum.lt(0)].mean(),
        "n_directional": len(directional),
        "hit_rate": hit_rate,
    }


def quantile_summary(pairs: pd.DataFrame) -> dict[str, object]:
    """Five value-based quintiles; report unavailable edges without splitting ties."""
    result = {"quantile_status": "available", "unassigned": 0}
    for q in range(1, 6):
        result[f"Q{q}_n"] = 0
        result[f"Q{q}_mean"] = float("nan")
    if len(pairs) < 5:
        result.update(quantile_status="unavailable: fewer than 5 pairs", unassigned=len(pairs))
        return result
    try:
        buckets = pd.qcut(pairs["momentum"], q=5, labels=False, duplicates="raise")
    except ValueError:
        result.update(quantile_status="unavailable: duplicate quantile edges", unassigned=len(pairs))
        return result
    for q in range(1, 6):
        values = pairs.loc[buckets.eq(q - 1), "forward_return"]
        result[f"Q{q}_n"] = len(values)
        result[f"Q{q}_mean"] = values.mean()
    return result


def research_tables(
    canonical: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Slice Development BEFORE either primitive, then report the fixed grid."""
    # This helper validates the canonical input and the resulting slice.
    development = get_development_data(canonical)
    if development.empty:
        raise ValueError("No Development data available for the experiment.")
    timestamps = development["timestamp"]
    if not (timestamps.ge(DEVELOPMENT.start) & timestamps.lt(DEVELOPMENT.end)).all():
        raise ValueError("Experiment contains timestamps outside Development.")
    features = {n: trailing_momentum(development, n) for n in LOOKBACKS}
    targets = {h: tradable_forward_return(development, h) for h in HORIZONS}
    full_rows, quantile_rows, yearly_rows = [], [], []
    for n in LOOKBACKS:
        for h in HORIZONS:
            pairs = paired_observations(timestamps, features[n], targets[h])
            full_rows.append({"N": n, "H": h, **summarize(pairs)})
            quantile_rows.append({"N": n, "H": h, **quantile_summary(pairs)})
            # Group by signal time, even when the target extends into next year
            # within Development. Targets never extend past Development.end.
            for year in YEARS:
                sample = pairs.loc[pairs["timestamp"].dt.year.eq(year)]
                yearly_rows.append({"N": n, "H": h, "year": year, **summarize(sample)})
    return development, pd.DataFrame(full_rows), pd.DataFrame(quantile_rows), pd.DataFrame(yearly_rows)


def main() -> None:
    """Load the 15m CSV, run the fixed Development experiment, print all tables."""
    development, full, quantiles, yearly = research_tables(load_ohlcv(DATASET_PATH))
    print("Instrument: Binance USD-M Futures BTCUSDT perpetual")
    print("Timeframe: 15m")
    print(f"Dataset: {DATASET_PATH}")
    print(f"Development start (inclusive): {DEVELOPMENT.start}")
    print(f"Development end (exclusive): {DEVELOPMENT.end}")
    print(f"Development rows: {len(development)}")
    print(f"First timestamp: {development['timestamp'].iloc[0]}")
    print(f"Last timestamp: {development['timestamp'].iloc[-1]}")
    print(f"Predefined lookbacks: {LOOKBACKS}")
    print(f"Predefined forward horizons: {HORIZONS}")
    print("Feature: close[t] / close[t-N] - 1, known after completed bar t.")
    print("Label: close[t+H] / open[t+1] - 1, aligned to signal bar t.")
    print("Timestamps are candle OPEN times; entry starts at next-bar open.")
    print("Validation OOS and Final OOS are excluded before feature/target calculation.")
    print("Hit rate: mean(sign(momentum) == sign(return)), excluding either value zero.")
    print("mean_positive/negative: mean forward return for momentum >0 / <0.")
    print("Returns are decimal fractions, gross of costs; these are research labels.")
    print("Quintiles: pandas qcut, Q1 lowest to Q5 highest; ties may yield unequal counts.")
    print("Duplicate quantile edges make all quintiles unavailable for that pair.")
    print("NaN means undefined/unavailable; rows retain the predefined N/H order.")
    print("Descriptive only: overlapping H>1 labels are serially dependent; no inference or ranking.")
    for title, table in (
        ("FULL DEVELOPMENT", full), ("QUINTILES", quantiles), ("YEARLY BY SIGNAL TIMESTAMP", yearly)
    ):
        print(f"\n{title}")
        print(table.to_string(index=False, float_format=lambda value: f"{value:.8f}"))


if __name__ == "__main__":
    main()

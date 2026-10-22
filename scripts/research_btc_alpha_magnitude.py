"""Task 6B-1: descriptive Development magnitude; no strategy or parameter selection."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
from time import perf_counter

import numpy as np
import pandas as pd

from research_btc_rolling_rank_reversal import (
    BARS_PER_DAY, DATASET_PATH, DEVELOPMENT, HORIZONS, LOOKBACKS, ROOT,
    WINDOW_DAYS, YEARS, alpha_quantiles, alpha_summary, get_development_data, load_development,
    markdown, rolling_rank_reversal_alpha, trailing_momentum, tradable_forward_return,
)


def quintile_membership(pairs: pd.DataFrame) -> tuple[pd.Series, str]:
    """Exactly Task 6A's qcut semantics, with explicit unavailable membership."""
    missing = pd.Series(np.nan, index=pairs.index, dtype=float)
    if len(pairs) < 5:
        return missing, "unavailable: fewer than 5 pairs"
    try:
        return pd.qcut(pairs.alpha, q=5, labels=False, duplicates="raise"), "available"
    except ValueError:
        return missing, "unavailable: duplicate quantile edges"


def quintile_magnitude(pairs: pd.DataFrame, membership: pd.Series) -> dict:
    """Use supplied full-sample bins, including for annual subsets; never refit."""
    if not pairs.index.equals(membership.index):
        raise ValueError("Membership index must match pairs")
    low = pairs.loc[membership.eq(0), "target"]
    high = pairs.loc[membership.eq(4), "target"]
    spread = float((high.mean() - low.mean()) * 10000)
    return dict(n_obs=len(pairs), Q1_n=len(low), Q5_n=len(high),
                unassigned=int(membership.isna().sum()),
                Q1_mean_bps=float(low.mean() * 10000),
                Q5_mean_bps=float(high.mean() * 10000), spread_bps=spread,
                spread_positive=bool(spread > 0) if np.isfinite(spread) else None)


def sign_magnitude(pairs: pd.DataFrame) -> dict:
    """Zero alpha is accounted separately; zero targets remain in all means."""
    result = {}
    means = {}
    for name, mask in (("positive", pairs.alpha.gt(0)),
                       ("negative", pairs.alpha.lt(0)), ("zero", pairs.alpha.eq(0))):
        group = pairs.loc[mask, "target"]
        means[name] = float(group.mean())
        result[f"alpha_{name}_n"] = len(group)
        result[f"alpha_{name}_mean_bps"] = means[name] * 10000
    result["sign_difference_bps"] = (means["positive"] - means["negative"]) * 10000
    return result


def magnitude_tables(data: pd.DataFrame, progress: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Slice first, then evaluate the frozen N/W/H surface in its original order."""
    data = get_development_data(data).reset_index(drop=True)
    if data.empty or not data.timestamp.diff().dropna().eq(pd.Timedelta(minutes=15)).all():
        raise ValueError("Nonempty, contiguous Development bars required")
    if not np.isfinite(data.iloc[:, 1:].to_numpy(dtype=float)).all():
        raise ValueError("Non-finite market values")
    if not data[["open", "high", "low", "close"]].gt(0).all().all():
        raise ValueError("Positive market prices required")
    features = {n: trailing_momentum(data, n) for n in LOOKBACKS}
    targets = {h: tradable_forward_return(data, h) for h in HORIZONS}
    full, yearly = [], []
    for n in LOOKBACKS:
        for days in WINDOW_DAYS:
            window = days * BARS_PER_DAY
            alpha = rolling_rank_reversal_alpha(features[n], window)
            if not alpha.iloc[:n+window].isna().all() or not alpha.iloc[n+window:].notna().all():
                raise ValueError("Unexpected alpha warmup")
            for h in HORIZONS:
                pairs = pd.DataFrame(dict(timestamp=data.timestamp, alpha=alpha, target=targets[h])).dropna()
                if len(pairs) != max(0, len(data)-n-window-h):
                    raise ValueError("Unexpected paired observation count")
                bins, status = quintile_membership(pairs)
                magnitude = quintile_magnitude(pairs, bins)
                # Check the new membership helper against the unchanged Task 6A implementation.
                previous = alpha_quantiles(pairs)
                if status != previous["quantile_status"]:
                    raise ValueError("Task 6A quintile status mismatch")
                for q in (1, 5):
                    if magnitude[f"Q{q}_n"] != previous[f"Q{q}_n"]:
                        raise ValueError("Task 6A quintile count mismatch")
                    np.testing.assert_equal(magnitude[f"Q{q}_mean_bps"], previous[f"Q{q}_mean"]*10000)
                spearman = alpha_summary(pairs)["spearman"]
                key = dict(N=n, W_days=days, W=window, H=h)
                full.append({**key, "quantile_status":status, **magnitude, **sign_magnitude(pairs),
                             "spearman":spearman,
                             "positive_spearman_negative_spread":bool(spearman>0 and magnitude["spread_bps"]<0)})
                for year in YEARS:
                    mask = pairs.timestamp.dt.year.eq(year)
                    yearly.append({**key, "year":year, "quantile_status":status,
                                   **quintile_magnitude(pairs.loc[mask], bins.loc[mask])})
            if progress:
                print(f"N={n}, W_days={days}: all horizons complete", file=sys.stderr, flush=True)
    return pd.DataFrame(full), pd.DataFrame(yearly)


def grouped_summary(table: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    rows = []
    groups = table.groupby(keys, sort=False) if keys else [((), table)]
    for key, group in groups:
        key = key if isinstance(key, tuple) else (key,)
        row = {**dict(zip(keys, key)), "cells":len(group)}
        for metric in ("spread_bps", "sign_difference_bps"):
            if metric not in group:
                continue
            values = group[metric]
            row.update({f"{metric}_{name}":int(mask.sum()) for name, mask in (
                ("valid", values.notna()), ("positive", values.gt(0)), ("zero", values.eq(0)),
                ("negative", values.lt(0)), ("undefined", values.isna()))})
            row.update({f"{metric}_median":values.median(), f"{metric}_min":values.min(),
                        f"{metric}_max":values.max(), f"{metric}_median_absolute":values.abs().median()})
        if "positive_spearman_negative_spread" in group:
            row["positive_spearman_negative_spread"] = int(group.positive_spearman_negative_spread.sum())
        rows.append(row)
    return pd.DataFrame(rows)


def main(output: Path) -> None:
    start = perf_counter()
    output.mkdir(parents=True, exist_ok=True)
    sources = ["scripts/research_btc_alpha_magnitude.py", "scripts/research_btc_rolling_rank_reversal.py",
               "scripts/research_btc_momentum.py", "src/quant_research/research/rolling_rank.py",
               "src/quant_research/research/features.py", "src/quant_research/research/forward_returns.py",
               "src/quant_research/research/periods.py", "src/quant_research/data/models.py"]
    hashes = {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources}
    data = load_development(DATASET_PATH)
    loaded = perf_counter()
    print(f"Loaded {len(data)} Development bars, ending {data.timestamp.iloc[-1]}", file=sys.stderr, flush=True)
    full, yearly = magnitude_tables(data, progress=True)
    tables = {"magnitude_100":full, "yearly_500":yearly,
              "surface":grouped_summary(full, []), "by_W":grouped_summary(full, ["W_days", "W"]),
              "by_N":grouped_summary(full, ["N"]), "by_H":grouped_summary(full, ["H"]),
              "yearly_surface":grouped_summary(yearly, ["year"]),
              "ic_spread_discrepancies":full.loc[full.positive_spearman_negative_spread]}
    for name, table in tables.items():
        table.to_csv(output/f"{name}.csv", index=False, float_format="%.17g")
    meta = dict(task="6B-1", executed_utc=datetime.now(timezone.utc).isoformat(),
                period=[DEVELOPMENT.start.isoformat(), DEVELOPMENT.end.isoformat()], rows=len(data),
                first=data.timestamp.iloc[0].isoformat(), last=data.timestamp.iloc[-1].isoformat(),
                dataset=str(DATASET_PATH),
                data_sha256=hashlib.sha256(data.to_csv(index=False,float_format="%.17g",lineterminator="\n").encode()).hexdigest(),
                source_sha256=hashes, python=platform.python_version(), executable=sys.executable,
                pandas=pd.__version__, numpy=np.__version__, N=LOOKBACKS, W_days=WINDOW_DAYS,
                W=[d*BARS_PER_DAY for d in WINDOW_DAYS], H=HORIZONS,
                quintiles="Task 6A full-Development paired-sample qcut; fixed memberships for years",
                load_seconds=loaded-start, analysis_export_seconds=perf_counter()-loaded,
                rng="none", bootstrap=False, oos_access=False)
    if any(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=v for p,v in hashes.items()):
        raise ValueError("Source changed during execution")
    (output/"metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    lines = ["# Task 6B-1: Development economic magnitude", "",
        "Development only: [2020-01-01, 2025-01-01) UTC. The canonical loader stops at the final 2024 candle, before requesting a 2025 row. Data is sliced before features, alpha and targets. No Validation or Final OOS data or results were read.", "",
        "## Frozen definitions and timing", "",
        "X_t(N)=Close_t/Close_{t-N}-1. P_t=(count(X_i<X_t)+0.5*count(X_i==X_t))/W, using exactly the previous W valid momentum observations, excluding current. A_t=1-2P_t. Y_t(H)=Close_{t+H}/Open_{t+1}-1. Alpha is available after bar t closes; target begins at the next open. No pre-Development warmup or post-Development target prices.", "",
        "N=[4,8,16,32,96]; W_days=[30,90,180,365], W=96*W_days; H=[1,2,4,8,16]. All 100 cells retained in N/W/H order. Frozen primitives unchanged. Warmup is N+W rows; paired count is 175392-N-W-H.", "",
        "## Grouping and arithmetic", "",
        "Quintiles exactly reuse Task 6A value-based pd.qcut(alpha,q=5,labels=False,duplicates='raise') on each cell's full-Development paired sample. Q1 is lowest alpha, Q5 highest. Ties are not split arbitrarily; fewer than five pairs or duplicate edges make bins unavailable. Empty group means/spreads are unavailable (NaN), never zero. Full-sample quintiles are retrospective descriptive evaluation groups, not causal signal thresholds.", "",
        "Mean_bps=mean(Y)*10000; Spread_Q5_Q1_bps=(mean(Y|Q5)-mean(Y|Q1))*10000. Sign_difference_bps=(mean(Y|A>0)-mean(Y|A<0))*10000. Alpha=0 is excluded from the two sign groups and reported with its own count and mean. Zero targets remain in all applicable means. No observations are dropped due to target sign.", "",
        "Annual groups retain full-Development quintile memberships; bins are NOT refitted annually. Task 6A reported full-Development quintiles and yearly correlations, not annual quintiles; this extends its memberships without changing their semantics. Years are assigned by signal candle timestamp; history continues across January 1. Targets may cross an internal year boundary but never Development's end. W=365 has very short 2020 exposure (none for N=96); annual counts expose these limitations.", "",
        "## Horizon interpretation", "",
        "H=1:15 minutes; H=2:30 minutes; H=4:1 hour; H=8:2 hours; H=16:4 hours. Raw bps spreads across H are not directly comparable as trading performance. No annualization, square-root scaling, or strategy-return normalization. Window groups also have different warmup/sample composition.", "",
        "## Interpretation limits", "",
        "A quintile spread is a conditional future-return difference, not executable long-short return, PnL, net profit, Sharpe, after-fee edge, or expected return from alpha-proportional positions. Positive Spearman need not imply positive mean spread. Cells and overlapping targets are dependent; these summaries are descriptive, without new significance claims, bootstrap, thresholds, optimal-parameter selection, or economic causation claims. Costs and trading feasibility are not evaluated."]
    for name in ("surface", "by_W", "by_N", "by_H", "yearly_surface", "ic_spread_discrepancies", "magnitude_100", "yearly_500"):
        lines += ["", f"## {name}", "", markdown(tables[name])]
    lines += ["", "## Reproducibility", "",
              "CSV files retain 17 significant digits; displayed tables use 10. metadata.json records Development-only data and source hashes, environment, definitions, and runtimes. Test results and execution logs are preserved alongside this report. No dependency/environment changes, bootstrap, positions, orders, costs, PnL, Sharpe, commit or push.", ""]
    (output/"TASK6B1_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Report written: {output}", flush=True)


if __name__ == "__main__":
    destination = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/".cache/task6b1_magnitude"/datetime.now(timezone.utc).strftime("run_%Y%m%dT%H%M%SZ")
    main(destination)

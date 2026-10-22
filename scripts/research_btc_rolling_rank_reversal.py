"""Task 6A: fixed-surface, Development-only causal alpha research; no trading."""

from datetime import datetime, timezone
import hashlib
from io import StringIO
import json
from pathlib import Path
import platform
import sys
from time import perf_counter

import numpy as np
import pandas as pd

from research_btc_momentum import DATASET_PATH, LOOKBACKS, HORIZONS, YEARS, summarize, quantile_summary
from quant_research.research.features import trailing_momentum
from quant_research.research.forward_returns import tradable_forward_return
from quant_research.research.periods import DEVELOPMENT, get_development_data
from quant_research.research.rolling_rank import rolling_rank_reversal_alpha

WINDOW_DAYS = (30, 90, 180, 365)
BARS_PER_DAY = 96
ROOT = Path(__file__).resolve().parents[1]


def load_development(path: Path) -> pd.DataFrame:
    """Compatibility wrapper around the shared unbuffered Development loader."""
    from quant_research.data.development import load_development as shared_load
    data = shared_load(path)
    expected = pd.date_range(DEVELOPMENT.start, DEVELOPMENT.end, freq="15min", inclusive="left")
    if not pd.DatetimeIndex(data.timestamp).equals(expected):
        raise ValueError("Expected complete Development calendar; no filling permitted")
    return data


def alpha_summary(pairs: pd.DataFrame) -> dict:
    """Reuse established pairwise statistics with alpha as the explanatory value.

    Column renaming is only an adapter to the existing descriptive functions;
    no raw momentum alternative is evaluated. Sign baselines use the exact same
    eligible rows as the hit rate. Report unconditional target signs separately.
    """
    adapted = pairs.rename(columns={"alpha": "momentum", "target": "forward_return"})
    result = summarize(adapted)
    eligible = pairs.loc[pairs.alpha.ne(0) & pairs.target.ne(0)]
    p = float(eligible.alpha.gt(0).mean())
    q = float(eligible.target.gt(0).mean())
    result.update(
        n_alpha_positive=int(pairs.alpha.gt(0).sum()), n_alpha_negative=int(pairs.alpha.lt(0).sum()),
        n_alpha_zero=int(pairs.alpha.eq(0).sum()), n_target_zero=int(pairs.target.eq(0).sum()),
        target_up_fraction=float(pairs.target.gt(0).mean()),
        target_down_fraction=float(pairs.target.lt(0).mean()),
        eligible_alpha_up_fraction=p, eligible_target_up_fraction=q,
        always_up_baseline=q, always_down_baseline=1-q,
        majority_direction_baseline=max(q, 1-q),
        independent_sign_baseline=p*q+(1-p)*(1-q),
    )
    return result


def alpha_quantiles(pairs: pd.DataFrame) -> dict:
    result = quantile_summary(pairs.rename(columns={"alpha": "momentum", "target": "forward_return"}))
    available = result["quantile_status"] == "available"
    means = [result[f"Q{q}_mean"] for q in range(1,6)]
    result.update(q5_gt_q1=bool(means[4] > means[0]) if available else None,
                  strictly_increasing=bool(np.all(np.diff(means)>0)) if available else None)
    return result


def research_tables(data: pd.DataFrame, progress: bool = False) -> tuple:
    data = get_development_data(data).reset_index(drop=True)
    if data.empty or not data.timestamp.diff().dropna().eq(pd.Timedelta(minutes=15)).all():
        raise ValueError("Nonempty, contiguous Development bars required")
    if not np.isfinite(data.iloc[:,1:].to_numpy(dtype=float)).all():
        raise ValueError("Non-finite market values")
    if not data[["open","high","low","close"]].gt(0).all().all():
        raise ValueError("Positive market prices required")
    features = {n: trailing_momentum(data,n) for n in LOOKBACKS}
    targets = {h: tradable_forward_return(data,h) for h in HORIZONS}
    full, quantiles, yearly, warmup = [], [], [], []
    completed = 0
    for n in LOOKBACKS:
        for days in WINDOW_DAYS:
            window = days * BARS_PER_DAY
            alpha = rolling_rank_reversal_alpha(features[n],window)
            first = n+window
            if not alpha.iloc[:first].isna().all() or not alpha.iloc[first:].notna().all():
                raise ValueError("Unexpected alpha warmup or missing values")
            warmup.append(dict(N=n,W_days=days,W=window,first_signal_position=first,
                               first_signal=data.timestamp.iloc[first].isoformat() if first<len(data) else None))
            for h in HORIZONS:
                pairs = pd.DataFrame({"timestamp":data.timestamp,"alpha":alpha,"target":targets[h]}).dropna(subset=["alpha","target"])
                if len(pairs) != max(0,len(data)-n-window-h):
                    raise ValueError("Unexpected paired observation count")
                key = dict(N=n,W_days=days,W=window,H=h)
                full.append({**key,**alpha_summary(pairs)})
                quantiles.append({**key,**alpha_quantiles(pairs)})
                for year in YEARS:
                    group = pairs.loc[pairs.timestamp.dt.year.eq(year)]
                    yearly.append({**key,"year":year,**alpha_summary(group)})
            completed += 1
            if progress:
                print(f"[{completed}/20] N={n} W_days={days}: all horizons and years complete",file=sys.stderr,flush=True)
    return pd.DataFrame(full),pd.DataFrame(quantiles),pd.DataFrame(yearly),pd.DataFrame(warmup)


def surface_summary(table: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    groups = table.groupby(keys,sort=False) if keys else [((),table)]
    rows=[]
    for key,group in groups:
        key = key if isinstance(key,tuple) else (key,)
        row = dict(zip(keys,key))
        row["cells"] = len(group)
        for metric in ("spearman","pearson"):
            v=group[metric]
            row.update({f"{metric}_positive":int(v.gt(0).sum()),f"{metric}_zero":int(v.eq(0).sum()),
                        f"{metric}_negative":int(v.lt(0).sum()),f"{metric}_undefined":int(v.isna().sum()),
                        f"{metric}_median":v.median(),f"{metric}_min":v.min(),f"{metric}_max":v.max()})
        rows.append(row)
    return pd.DataFrame(rows)


def markdown(table: pd.DataFrame) -> str:
    def fmt(value):
        if value is None or pd.isna(value):
            return "unavailable"
        return f"{value:.10g}" if isinstance(value,float) else str(value)
    return "\n".join(["| "+" | ".join(table.columns)+" |","| "+" | ".join(["---"]*len(table.columns))+" |"]+
                      ["| "+" | ".join(fmt(v) for v in row)+" |" for row in table.itertuples(index=False,name=None)])


def main(output: Path) -> None:
    start=perf_counter()
    output.mkdir(parents=True,exist_ok=True)
    sources=["scripts/research_btc_rolling_rank_reversal.py","scripts/research_btc_momentum.py",
             "src/quant_research/research/rolling_rank.py","src/quant_research/research/features.py",
             "src/quant_research/research/forward_returns.py","src/quant_research/research/periods.py",
             "src/quant_research/data/models.py"]
    hashes={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in sources}
    data=load_development(DATASET_PATH)
    print(f"Development loaded: {len(data)} bars; stopped at {data.timestamp.iloc[-1]}",file=sys.stderr,flush=True)
    loaded=perf_counter()
    full,quintiles,yearly,warmup=research_tables(data,progress=True)
    tables={"cells_100":full,"quintiles_100":quintiles,"yearly_500":yearly,"warmup_20":warmup,
            "surface":surface_summary(full,[]),"by_W":surface_summary(full,["W_days"]),
            "by_N":surface_summary(full,["N"]),"by_H":surface_summary(full,["H"]),
            "yearly_surface":surface_summary(yearly,["year"])}
    stability=[]
    for key,group in yearly.groupby(["N","W_days","H"],sort=False):
        row=dict(zip(["N","W_days","H"],key))
        for metric in ("spearman","pearson"):
            row[f"{metric}_available_years"]=int(group[metric].notna().sum())
            row[f"{metric}_positive_years"]=int(group[metric].gt(0).sum())
        stability.append(row)
    tables["yearly_stability_100"]=pd.DataFrame(stability)
    for name,table in tables.items():
        table.to_csv(output/f"{name}.csv",index=False,float_format="%.17g")
    meta=dict(task="6A",date="2026-10-07",period=[DEVELOPMENT.start.isoformat(),DEVELOPMENT.end.isoformat()],
              rows=len(data),dataset=str(DATASET_PATH),first=data.timestamp.iloc[0].isoformat(),last=data.timestamp.iloc[-1].isoformat(),
              data_sha256=hashlib.sha256(data.to_csv(index=False,float_format="%.17g",lineterminator="\n").encode()).hexdigest(),
              source_sha256=hashes,python=platform.python_version(),pandas=pd.__version__,numpy=np.__version__,
              N=LOOKBACKS,W_days=WINDOW_DAYS,W=[v*BARS_PER_DAY for v in WINDOW_DAYS],H=HORIZONS,
              load_seconds=loaded-start,analysis_and_export_seconds=perf_counter()-loaded,
              q5_gt_q1=int(quintiles.q5_gt_q1.fillna(False).sum()),
              strictly_increasing=int(quintiles.strictly_increasing.fillna(False).sum()),
              unavailable_quintiles=int(quintiles.quantile_status.ne("available").sum()))
    if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest for name,digest in hashes.items()):
        raise ValueError("Source changed during execution")
    (output/"metadata.json").write_text(json.dumps(meta,indent=2))
    lines=["# Task 6A: Development-only causal Rolling Rank Reversal Alpha", "",
        "New Alpha-stage Development hypothesis: Spearman(Alpha_t,Y_t(H)) > 0 across the predefined 100-cell surface. This alpha construction has NOT been validated in 2025.","",
        "History: original hypothesis was momentum continuation; Development instead discovered reversal. Audit and Development reliability supported the negative rank association. The prior frozen raw-momentum test was Confirmed in 2025 (user-provided chronology only; no 2025 data/results files read for this task). Its protocol hash was 9776d4d4d1014c6adcbdd359b9ec584e95596e9b0e31880c9da7c745fdd1c74b. That does not validate this new time-varying alpha transformation. 2025 is re-hidden; because earlier research already examined it, a future alpha holdout test must disclose that history rather than claim the year has never been examined. Final OOS remains untouched.","",
        "## Definition and timing", "",
        "X_t = close[t]/close[t-N]-1. P_t = (previous_less + 0.5*previous_equal)/W over exactly the previous W valid X observations; Alpha_t=1-2P_t. The current X is ranked against that history, not included in its reference CDF. Higher Alpha is a more bullish reversal forecast, not a position.","",
        "The feature and alpha are known after bar t completes; Y_t(H)=close[t+H]/open[t+1]-1 begins at the next-bar open. Timestamps identify candle opens. Inputs are sliced to [2020-01-01,2025-01-01) before any feature or label. No pre-2020 warmup or 2025 target tail.","",
        "N=[4,8,16,32,96]; W_days=[30,90,180,365] corresponds to W=[2880,8640,17280,35040]; H=[1,2,4,8,16]. Order is N, then W, then H; no ranking or selection. With complete positive-price data, the first available Alpha row is N+W, and paired count is 175392-N-W-H. For W=365 days, 2020 being a leap year leaves a small December 31 segment for N<96; N=96 first becomes available on 2021-01-01. Actual warmup timestamps and yearly counts are reported without backfilling.","",
        "Missing input observations are excluded from history; a missing current value yields NaN. Exactly W prior valid observations are mandatory. Infinities are rejected. For this complete research dataset, momentum has only the initial N missing rows, so W valid observations correspond to the specified elapsed duration.","",
        "## Implementation and numerical equivalence", "",
        "The implementation obtains current average rank R in a trailing W+1 valid-observation window and computes P=(R-1)/W. If a prior values are less and b equal, R=a+(b+2)/2; subtracting 1 gives a+b/2 exactly. No future value enters a rank window, and no full-sample rank generates Alpha. pandas uses an O(n log W) skip-list implementation, with O(W) rolling state plus O(n) buffers. No added dependencies.","",
        "References: [pandas Rolling.rank](https://pandas.pydata.org/pandas-docs/stable/reference/api/pandas.api.typing.Rolling.rank.html), [pandas 3.0.6 implementation](https://github.com/pandas-dev/pandas/blob/v3.0.6/pandas/_libs/window/aggregations.pyx#L1264). Synthetic reference agreement, leakage tests, and test runtimes are recorded in the execution verification appendix.","",
        "## Metric conventions", "",
        "Pearson uses paired finite Alpha and target values. Spearman is Pearson of full-analysis-sample average ranks, used only as an evaluation statistic (never to form Alpha). Means condition on Alpha>0 and Alpha<0, retaining zero targets. Undefined/empty correlations are unavailable, not zero.","",
        "Hit rate is sign agreement conditional on Alpha!=0 and target!=0. Report its eligible count, Alpha/target zero counts, and unconditional target-up/down fractions on all paired rows. On the same hit-rate-eligible rows, q=P(target>0), p=P(Alpha>0): always-up baseline=q; always-down=1-q; majority-direction baseline=max(q,1-q); independent-sign baseline=p*q+(1-p)*(1-q). These are descriptive reference rates, not independent-sample significance tests or trading strategies. 50% alone is not the benchmark.","",
        "Quintiles use existing value-based pandas qcut, Q1 lowest Alpha, Q5 highest. Ties are not split by arbitrary row order; duplicate edges or insufficient samples explicitly make quintiles unavailable. Report counts and mean gross targets, Q5>Q1, and strict Q1<Q2<Q3<Q4<Q5. Quantile bins are post-hoc descriptive groupings, never signal thresholds. Strict monotonicity is not a pass/fail gate.","",
        "Year grouping is by signal candle timestamp. History carries across Development years; labels may cross an internal year boundary but never Development's end. Report all five years including unavailable periods and actual counts.","",
        "## Surface summaries", "", markdown(tables["surface"])]
    for name in ("by_W","by_N","by_H","yearly_surface"):
        lines += ["",f"## {name}","",markdown(tables[name])]
    lines += ["","## Quintile behavior","",f"Q5 mean target > Q1: {meta['q5_gt_q1']}/100; strict increasing means: {meta['strictly_increasing']}/100; unavailable quintile partitions: {meta['unavailable_quintiles']}/100."]
    for name,title,table in [("warmup","Exact warmup",warmup),
                             ("full","Complete 100-cell metrics",full[["N","W_days","H","n_obs","pearson","spearman","mean_positive","mean_negative","n_directional","hit_rate","always_up_baseline","always_down_baseline","majority_direction_baseline","independent_sign_baseline"]]),
                             ("quantiles","Complete quintile results",quintiles),
                             ("yearly","All yearly ICs and counts",yearly[["N","W_days","H","year","n_obs","pearson","spearman"]]),
                             ("stability","Yearly sign stability",tables["yearly_stability_100"])]:
        lines += ["",f"## {title}","",markdown(table)]
    lines += ["","## Runtime and artifacts","",f"Load: {meta['load_seconds']:.3f}s; analysis and CSV export: {meta['analysis_and_export_seconds']:.3f}s. Total process wall time, stdout/stderr and test verification are preserved alongside this report. CSV files retain full precision; displayed tables use 10 significant digits. Source/data hashes and versions are in metadata.json.","",
        "## Limitations and interpretation","",
        "This is descriptive Alpha research on Development, without a newly calibrated significance or multiplicity-adjusted pass/fail rule. Cells share data and overlapping labels; annual subsets and quantiles are dependent. Larger windows have longer warmups and different sample composition, so window comparisons do not isolate adaptation speed. Rolling normalization varies through time: positive Alpha IC is not mechanically guaranteed by negating a global momentum rank.","",
        "A broad positive surface would support representing the historical reversal relationship as a signal-time causal rolling-rank Alpha. It would not establish profitability, tradability, economic significance, optimal parameters/windows, robustness after costs, or economic causation. Statistical reporting uses future labels only for evaluation. No positions, orders, fills, PnL, equity, Sharpe, drawdown, fees, slippage, turnover, leverage or entry/exit rules were computed. No raw reversal or extreme-only alternative was tested.",""]
    report="\n".join(lines)
    (output/"TASK6A_REPORT.md").write_text(report,encoding="utf-8")
    print(report,flush=True)


if __name__ == "__main__":
    destination=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/".cache/task6a_rolling_rank"/datetime.now(timezone.utc).strftime("run_%Y%m%dT%H%M%SZ")
    main(destination)

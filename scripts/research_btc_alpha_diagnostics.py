"""Task 6B-2: frozen-surface Development distribution and dependence diagnostics."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
from time import perf_counter

import numpy as np
import pandas as pd

from research_btc_alpha_magnitude import quintile_membership
from research_btc_rolling_rank_reversal import (
    BARS_PER_DAY, DATASET_PATH, DEVELOPMENT, HORIZONS, LOOKBACKS, ROOT,
    WINDOW_DAYS, YEARS, get_development_data, load_development, markdown,
    rolling_rank_reversal_alpha, trailing_momentum, tradable_forward_return,
)
from quant_research.research.distribution_diagnostics import (
    LAGS, distribution_pair, lag_autocorrelation, rank_contribution,
)

REFERENCE = ROOT/".cache/task6b1_magnitude/run_20261008T080832Z"
KEYS = ["N","W_days","W","H"]


def diagnostic_tables(data: pd.DataFrame, progress: bool = False) -> tuple:
    data = get_development_data(data).reset_index(drop=True)
    if data.empty or not data.timestamp.diff().dropna().eq(pd.Timedelta(minutes=15)).all():
        raise ValueError("Nonempty contiguous Development bars required")
    if not np.isfinite(data.iloc[:,1:].to_numpy(dtype=float)).all():
        raise ValueError("Finite market values required")
    if not data[["open","high","low","close"]].gt(0).all().all():
        raise ValueError("Positive market prices required")
    features = {n:trailing_momentum(data,n) for n in LOOKBACKS}
    targets = {h:tradable_forward_return(data,h) for h in HORIZONS}
    full, yearly, dependence = [],[],[]
    for n in LOOKBACKS:
        for days in WINDOW_DAYS:
            window = days*BARS_PER_DAY
            alpha = rolling_rank_reversal_alpha(features[n],window)
            if not alpha.iloc[:n+window].isna().all() or not alpha.iloc[n+window:].notna().all():
                raise ValueError("Unexpected alpha warmup")
            for h in HORIZONS:
                pairs = pd.DataFrame(dict(timestamp=data.timestamp,alpha=alpha,target=targets[h])).dropna()
                if len(pairs)!=max(0,len(data)-n-window-h):
                    raise ValueError("Unexpected paired count")
                if not pairs.timestamp.diff().dropna().eq(pd.Timedelta(minutes=15)).all():
                    raise ValueError("Lag diagnostics require contiguous paired timestamps")
                key = dict(N=n,W_days=days,W=window,H=h)
                bins,status = quintile_membership(pairs)
                contribution = rank_contribution(pairs.alpha,pairs.target)
                full.append({**key,"quintile_status":status,**distribution_pair(pairs,bins),
                             "spearman":float(contribution.mean()) if np.isfinite(contribution).all() and len(contribution) else np.nan})
                for year in YEARS:
                    mask = pairs.timestamp.dt.year.eq(year)
                    yearly.append({**key,"year":year,"quintile_status":status,
                                   **distribution_pair(pairs.loc[mask],bins.loc[mask])})
                for name,values in (("alpha",pairs.alpha.to_numpy()),("target",pairs.target.to_numpy()),
                                    ("rank_contribution",contribution)):
                    for lag in LAGS:
                        dependence.append({**key,"series":name,"lag":lag,
                                           **lag_autocorrelation(values,lag)})
            if progress:
                print(f"N={n}, W_days={days}: distributions, years and dependence complete",file=sys.stderr,flush=True)
    return pd.DataFrame(full),pd.DataFrame(yearly),pd.DataFrame(dependence)


def tail_summary(table: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    groups = table.groupby(keys,sort=False) if keys else [((),table)]
    rows = []
    for key,group in groups:
        key = key if isinstance(key,tuple) else (key,)
        row = {**dict(zip(keys,key)),"cells":len(group)}
        ordinary = group.ordinary_spread_bps
        for name in ("ordinary","trim5","trim10","median"):
            values = group[f"{name}_spread_bps"]
            for label,mask in (("valid",values.notna()),("positive",values.gt(0)),("negative",values.lt(0)),("zero",values.eq(0))):
                row[f"{name}_{label}"] = int(mask.sum())
            row[f"{name}_median_bps"] = values.median()
            if name.startswith("trim"):
                row[f"{name}_negative_to_positive"] = int((ordinary.lt(0)&values.gt(0)).sum())
                row[f"{name}_positive_to_negative"] = int((ordinary.gt(0)&values.lt(0)).sum())
                valid = ordinary.notna()&values.notna()
                row[f"{name}_any_sign_change"] = int((np.sign(ordinary[valid])!=np.sign(values[valid])).sum())
        rows.append(row)
    return pd.DataFrame(rows)


def dependence_summary(table: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    rows=[]
    for key,group in table.groupby(keys+["series","lag"],sort=False):
        values=group.acf
        rows.append({**dict(zip(keys+["series","lag"],key)),"cells":len(group),
                     "valid":int(values.notna().sum()),"median_acf":values.median(),
                     "min_acf":values.min(),"max_acf":values.max(),
                     "median_abs_acf":values.abs().median(),"max_abs_acf":values.abs().max()})
    return pd.DataFrame(rows)


def distribution_summary(table: pd.DataFrame) -> pd.DataFrame:
    rows=[]
    metrics=("mean_bps","median_bps","std_bps","p1_bps","p5_bps","p10_bps","p90_bps","p95_bps","p99_bps",
             "positive_fraction","negative_fraction","zero_fraction")
    for q in (1,5):
        for metric in metrics:
            values=table[f"Q{q}_{metric}"]
            rows.append(dict(group=f"Q{q}",metric=metric,valid=int(values.notna().sum()),
                             median=values.median(),minimum=values.min(),maximum=values.max()))
    for metric in ("ordinary_spread_bps","median_spread_bps","positive_fraction_difference"):
        values=table[metric]
        rows.append(dict(group="Q5-Q1",metric=metric,valid=int(values.notna().sum()),
                         median=values.median(),minimum=values.min(),maximum=values.max()))
    return pd.DataFrame(rows)


def compare_reference(full: pd.DataFrame, yearly: pd.DataFrame, reference: Path) -> pd.DataFrame:
    """Report every comparison, including unavailable differences; never overwrite a result."""
    rows=[]
    for name,current,filename,keys in (("full",full,"magnitude_100.csv",KEYS),
                                      ("yearly",yearly,"yearly_500.csv",KEYS+["year"])):
        previous=pd.read_csv(reference/filename,float_precision="round_trip")
        pd.testing.assert_frame_equal(current[keys],previous[keys])
        for new,old in (("ordinary_spread_bps","spread_bps"),("Q1_mean_bps","Q1_mean_bps"),
                        ("Q5_mean_bps","Q5_mean_bps"),("Q1_n","Q1_n"),("Q5_n","Q5_n"),("n_obs","n_obs")):
            for i in range(len(current)):
                a,b=current.iloc[i][new],previous.iloc[i][old]
                both_missing=pd.isna(a) and pd.isna(b)
                rows.append({"table":name,**current.iloc[i][keys].to_dict(),"metric":new,
                             "previous":b,"current":a,"absolute_difference":abs(a-b),
                             "matches":bool(both_missing or (pd.notna(a) and pd.notna(b) and a==b))})
    return pd.DataFrame(rows)


def main(output: Path) -> None:
    start=perf_counter()
    output.mkdir(parents=True,exist_ok=True)
    prior=json.loads((REFERENCE/"metadata.json").read_text())
    sources=list(prior["source_sha256"])+["scripts/research_btc_alpha_diagnostics.py",
                                          "src/quant_research/research/distribution_diagnostics.py"]
    hashes={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources}
    if any(hashes[p]!=v for p,v in prior["source_sha256"].items()):
        raise ValueError("Frozen source differs from Task 6B-1")
    data=load_development(DATASET_PATH)
    data_hash=hashlib.sha256(data.to_csv(index=False,float_format="%.17g",lineterminator="\n").encode()).hexdigest()
    if data_hash!=prior["data_sha256"]:
        raise ValueError("Development data differs from Task 6B-1")
    print(f"Loaded {len(data)} Development bars; last {data.timestamp.iloc[-1]}",file=sys.stderr,flush=True)
    full,yearly,dependence=diagnostic_tables(data,progress=True)
    verification=compare_reference(full,yearly,REFERENCE)
    trimmed_columns=KEYS+["ordinary_spread_bps","trim5_spread_bps","trim10_spread_bps"]
    trimmed_columns += [c for c in full if c.startswith(("Q1_trim","Q5_trim")) or c in ("Q1_n","Q5_n")]
    tables=dict(distribution_100=full,trimmed_spreads_100=full[trimmed_columns],
                yearly_distribution=yearly,dependence_diagnostics=dependence,reference_comparisons=verification,
                distribution_surface=distribution_summary(full),tail_surface=tail_summary(full,[]),
                yearly_summary=tail_summary(yearly,["year"]),dependence_surface=dependence_summary(dependence,[]))
    for key,label in (("N","N"),("W_days","W"),("H","H")):
        tables[f"dependence_by_{label}"]=dependence_summary(dependence,[key])
        tables[f"tail_by_{label}"]=tail_summary(full,[key])
    for name,table in tables.items():
        table.to_csv(output/f"{name}.csv",index=False,float_format="%.17g")
    mismatches=int((~verification.matches).sum())
    meta=dict(task="6B-2",executed_utc=datetime.now(timezone.utc).isoformat(),
              rows=len(data),period=[DEVELOPMENT.start.isoformat(),DEVELOPMENT.end.isoformat()],
              first=data.timestamp.iloc[0].isoformat(),last=data.timestamp.iloc[-1].isoformat(),
              data_sha256=data_hash,source_sha256=hashes,reference=str(REFERENCE),reference_mismatches=mismatches,
              python=platform.python_version(),executable=sys.executable,pandas=pd.__version__,numpy=np.__version__,
              N=LOOKBACKS,W_days=WINDOW_DAYS,H=HORIZONS,W=[w*BARS_PER_DAY for w in WINDOW_DAYS],lags=LAGS,
              bootstrap=False,ESS=False,significance_tests=False,oos_access=False,seconds=perf_counter()-start)
    if any(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=v for p,v in hashes.items()):
        raise ValueError("Source changed during execution")
    (output/"metadata.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    lines=["# Task 6B-2: Return distribution and dependence diagnostics", "",
           "## Objectives and frozen definitions", "",
           "Investigate the coexistence of positive rank association and negative conditional mean spreads, and describe serial dependence before any reliability design. No explanation involving extremes or regimes is assumed in advance.", "",
           "Development only [2020-01-01,2025-01-01) UTC, sliced before primitives. Existing loader stops at the final 2024 bar. X_t=Close_t/Close_{t-N}-1; P_t=(previous_W_less+0.5*previous_W_equal)/W using exactly W prior valid X values, excluding current; Alpha_t=1-2P_t. Y_t(H)=Close_{t+H}/Open_{t+1}-1. Alpha is known after bar t closes; labels begin at the next open. No external warmup or target tail.", "",
           "N=[4,8,16,32,96], W_days=[30,90,180,365], W=96*W_days, H=[1,2,4,8,16]; original N/W/H order, all 100 cells. H represents 15m,30m,1h,2h,4h. Raw bps across horizons are not comparable trading performance.", "",
           "## Distribution conventions and availability", "",
           "Q1/Q5 use the unchanged Task 6B-1 membership helper (Task 6A value-based qcut with five bins, duplicate edges unavailable, no arbitrary tie splitting). Annual groups retain global paired-sample memberships. Year is signal year; targets may cross internal year boundaries, never Development end. These full-sample bins are retrospective evaluation groups, not causal filters.", "",
           "Return statistics multiply decimal returns by 10000; fractions remain [0,1], and fraction differences are Q5 minus Q1 in fraction units. Sample standard deviation uses ddof=1. Percentiles use linear interpolation at (n-1)*p. All basic moments, medians and sign fractions require n>=2. Tail percentiles require n>=100 for 1/99, n>=20 for 5/95, n>=10 for 10/90. These fixed disclosure floors were set before data analysis, based on at least one nominal tail observation, and do not imply reliable estimation at those sizes. Missing values are unavailable, never replaced or zero-filled; counts are always disclosed.", "",
           "Symmetric trimming independently sorts Q1 and Q5 and removes floor(n*0.05) or floor(n*0.10) observations from EACH tail, retaining n-2*k. At least one removable observation per tail and two retained observations are required; otherwise trimmed means are unavailable rather than substituted by ordinary means. Exact ties at the cut are removed by count (equal values interchangeable). Trim counts, retained counts and statuses are exported. Trimmed spreads are diagnostics, not replacement trading returns. Ordinary spread subtracts means before bps conversion to reproduce Task 6B-1 arithmetic.", "",
           "## Dependence conventions", "",
           "For each cell, use the same contiguous finite paired sample for all three series, including alpha (rather than using extra unlabeled rows). Let R and S be full paired-sample average ranks of alpha and target. Define Z_R=(R-mean(R))/std(R,ddof=0), likewise Z_S; C_t=Z_R,t*Z_S,t. Mean(C) equals sample Spearman up to roundoff, but C_t is a descriptive product series, NOT an influence function or a claim that its ACF equals Spearman's sampling dependence. Ranks depend on the full evaluation sample and are not used to generate alpha.", "",
           "Lags=[1,2,4,8,16,32,64,128,256,512,1024] in 15-minute rows. At lag k use Pearson correlation of x[k:] and x[:-k], each centered using its own lagged-slice mean, no wraparound. Require >=3 lagged pairs and both slices nonconstant. Nonfinite or constant series are unavailable with reasons. Negative autocorrelations are retained, not clipped to zero; values are only bounded to [-1,1] for floating-point rounding. All lagged pair counts are exported. Maximum inspected lag 1024 is 10 days 16 hours.", "",
           "No effective sample size estimate is computed: the sparse lag grid is not an integrated autocorrelation sum, and no untested truncation/interpolation assumptions are introduced. No independence assumption, confidence intervals, significance tests or bootstrap draws.", "",
           "## Verification", "",f"Task 6B-1 reference comparisons: {len(verification)}; exact mismatches: {mismatches}. All comparisons (including unavailable values) are preserved in reference_comparisons.csv. Frozen shared source hashes and Development data hash match the saved Task 6B-1 run. Tests and execution logs are retained alongside this report."]
    for name in ("distribution_surface","tail_surface","yearly_summary","tail_by_N","tail_by_W","tail_by_H",
                 "dependence_surface","dependence_by_N","dependence_by_W","dependence_by_H"):
        lines += ["",f"## {name}","",markdown(tables[name])]
    lines += ["","## Complete per-cell results","",
              "Full-precision distribution_100.csv and trimmed_spreads_100.csv contain every cell. yearly_distribution.csv contains all 500 cell-year rows including unavailable statistics; dependence_diagnostics.csv contains all 3300 cell/series/lag rows with statuses and pair counts. Group tables and reference_comparisons.csv accompany them. CSVs use 17 significant digits; displayed tables use 10.","",
              "## Limitations and unresolved questions","",
              "Distribution changes under trimming establish sensitivity, not a specific economic cause or market-regime explanation. Tail observations can carry information; trimming is not a correction or alpha improvement. Global ACF can conceal time variation, nonlinear dependence, volatility dependence and long-memory behavior. The product-series ACF does not by itself validate a Spearman bootstrap. Overlapping horizons, rolling history, ties, changing yearly distributions, unequal warmups and shared observations across cells all constrain inference. No parameter is selected, and no filter, positions, PnL, Sharpe, cost model, strategy or OOS test is introduced.",""]
    (output/"TASK6B2_REPORT.md").write_text("\n".join(lines),encoding="utf-8")
    print(f"Saved {output}; reference mismatches={mismatches}")
    if mismatches:
        raise ValueError("Reference discrepancies reported; investigate before interpretation")


if __name__ == "__main__":
    destination=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/".cache/task6b2_diagnostics"/datetime.now(timezone.utc).strftime("run_%Y%m%dT%H%M%SZ")
    main(destination)

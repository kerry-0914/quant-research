"""Task 6B-3A: paired block-length sensitivity, frozen alpha and quintiles."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
from time import perf_counter

import numpy as np
import pandas as pd

from research_btc_alpha_magnitude import quintile_membership, quintile_magnitude
from research_btc_rolling_rank_reversal import (
    BARS_PER_DAY, DATASET_PATH, DEVELOPMENT, ROOT, alpha_summary,
    get_development_data, load_development, markdown, rolling_rank_reversal_alpha,
    trailing_momentum, tradable_forward_return,
)
from research_btc_momentum_reliability import (
    moving_block_indices, resampled_ranks, _centered_correlation,
)

PILOT_CELLS = ((4,30,1),(4,180,16),(4,365,4),(16,30,16),(16,180,4),
               (16,365,1),(96,30,4),(96,180,1),(96,365,16))
BLOCK_LENGTHS = (64,256,1024,4096)
B = 1000
SEED = 20261002
REFERENCE = ROOT/".cache/task6b1_magnitude/run_20261008T080832Z"
TASK6A = ROOT/".cache/task6a_rolling_rank/run_20261007T094924Z"


def prepare_samples(data: pd.DataFrame) -> dict:
    data = get_development_data(data).reset_index(drop=True)
    if data.empty or not data.timestamp.diff().dropna().eq(pd.Timedelta(minutes=15)).all():
        raise ValueError("Nonempty contiguous Development data required")
    if not np.isfinite(data.iloc[:,1:].to_numpy(dtype=float)).all():
        raise ValueError("Finite market values required")
    if not data[["open","high","low","close"]].gt(0).all().all():
        raise ValueError("Positive market prices required")
    features={n:trailing_momentum(data,n) for n in dict.fromkeys(c[0] for c in PILOT_CELLS)}
    targets={h:tradable_forward_return(data,h) for h in dict.fromkeys(c[2] for c in PILOT_CELLS)}
    samples={}
    for n,days,h in PILOT_CELLS:
        window=days*BARS_PER_DAY
        alpha=rolling_rank_reversal_alpha(features[n],window)
        if not alpha.iloc[:n+window].isna().all() or not alpha.iloc[n+window:].notna().all():
            raise ValueError("Unexpected alpha warmup")
        pairs=pd.DataFrame(dict(timestamp=data.timestamp,alpha=alpha,target=targets[h])).dropna()
        if len(pairs)!=max(0,len(data)-n-window-h) or pairs.empty:
            raise ValueError("Unexpected paired observation count")
        if not pairs.timestamp.diff().dropna().eq(pd.Timedelta(minutes=15)).all():
            raise ValueError("Paired observations must be contiguous")
        bins,status=quintile_membership(pairs)
        if status!="available":
            raise ValueError(f"Original quintiles unavailable: {status}")
        samples[n,days,h]=pairs.assign(quintile=bins)
    return samples


def bootstrap_statistics(sample: pd.DataFrame, length: int, replications: int = B, seed: int = SEED) -> pd.DataFrame:
    """Exact multiset statistics; one common index draw for alpha, target and bin.

    Frequency weighting changes neither the expanded-sample ranks nor means.
    Undefined statistics remain NaN independently; no redraw or replacement.
    """
    values=sample[["alpha","target","quintile"]].to_numpy(dtype=float)
    if len(sample)<2 or not np.isfinite(values).all() or replications<1:
        raise ValueError("Finite paired observations and positive replications required")
    x,y,q=values.T
    if not np.isin(q,np.arange(5)).all():
        raise ValueError("Frozen quintile codes must be 0 through 4")
    _,xc=np.unique(x,return_inverse=True)
    _,yc=np.unique(y,return_inverse=True)
    masks=[q==0,q==4]
    group_y=[y[mask] for mask in masks]
    rng=np.random.default_rng(seed)
    draws=np.full((replications,4),np.nan)
    for b in range(replications):
        indices=moving_block_indices(len(sample),length,rng)
        counts=np.bincount(indices,minlength=len(sample)).astype(float)
        rx=resampled_ranks(xc,counts)-(len(sample)+1)/2
        ry=resampled_ranks(yc,counts)-(len(sample)+1)/2
        draws[b,0]=_centered_correlation(rx,ry,counts)
        group_counts=[counts[mask] for mask in masks]
        totals=[int(c.sum()) for c in group_counts]
        draws[b,2:]=totals
        if min(totals)>=2:
            means=[np.einsum("i,i->",c,gy)/total for c,gy,total in zip(group_counts,group_y,totals)]
            draws[b,1]=(means[1]-means[0])*10000
    result=pd.DataFrame(draws,columns=["spearman","spread_bps","Q1_n","Q5_n"])
    result[["Q1_n","Q5_n"]]=result[["Q1_n","Q5_n"]].astype(int)
    result.insert(0,"replicate",np.arange(1,replications+1))
    result["spearman_valid"]=np.isfinite(result.spearman)
    result["spread_valid"]=np.isfinite(result.spread_bps)
    return result


def percentile_summary(values: pd.Series) -> dict:
    """Linear 2.5/97.5 percentiles of valid draws; report invalid count explicitly."""
    valid=values[np.isfinite(values)]
    result=dict(valid=len(valid),invalid=len(values)-len(valid))
    if len(valid)<2:
        return {**result,"mean":np.nan,"std":np.nan,"lower":np.nan,"upper":np.nan,
                "width":np.nan,"above_zero":None,"below_zero":None}
    lower,upper=np.quantile(valid,[.025,.975],method="linear")
    return {**result,"mean":float(valid.mean()),"std":float(valid.std(ddof=1)),
            "lower":float(lower),"upper":float(upper),"width":float(upper-lower),
            "above_zero":bool(lower>0),"below_zero":bool(upper<0)}


def sensitivity_table(results: pd.DataFrame) -> pd.DataFrame:
    rows=[]
    for key,group in results.groupby(["N","W_days","H"],sort=False):
        row=dict(zip(["N","W_days","H"],key))
        for name in ("spearman","spread"):
            row[f"{name}_above_zero_lengths"]=int(group[f"{name}_above_zero"].sum())
            row[f"{name}_below_zero_lengths"]=int(group[f"{name}_below_zero"].sum())
            row[f"{name}_above_zero_changes"]=bool(group[f"{name}_above_zero"].nunique()>1)
            row[f"{name}_below_zero_changes"]=bool(group[f"{name}_below_zero"].nunique()>1)
            widths=group[f"{name}_width"].to_numpy()
            row[f"{name}_width_nondecreasing"]=bool(np.all(np.diff(widths)>=0))
            row[f"{name}_width_4096_over_64"]=float(widths[-1]/widths[0]) if widths[0]>0 else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def main(output: Path) -> None:
    start=perf_counter()
    output.mkdir(parents=True,exist_ok=True)
    prior=json.loads((REFERENCE/"metadata.json").read_text())
    sources=list(prior["source_sha256"])+["scripts/research_btc_momentum_reliability.py",
                                           "scripts/research_btc_alpha_bootstrap_pilot.py"]
    hashes={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources}
    if any(hashes[p]!=v for p,v in prior["source_sha256"].items()):
        raise ValueError("Shared frozen source differs from Task 6B-1")
    data=load_development(DATASET_PATH)
    data_hash=hashlib.sha256(data.to_csv(index=False,float_format="%.17g",lineterminator="\n").encode()).hexdigest()
    if data_hash!=prior["data_sha256"]:
        raise ValueError("Development data differs from Task 6B-1")
    samples=prepare_samples(data)
    reference=pd.read_csv(REFERENCE/"magnitude_100.csv",float_precision="round_trip").set_index(["N","W_days","H"])
    ref6a=pd.read_csv(TASK6A/"cells_100.csv",float_precision="round_trip").set_index(["N","W_days","H"])
    originals,checks=[],[]
    for key,sample in samples.items():
        n,days,h=key
        spearman=alpha_summary(sample)["spearman"]
        magnitude=quintile_magnitude(sample,sample.quintile)
        originals.append(dict(N=n,W_days=days,W=days*BARS_PER_DAY,H=h,n_obs=len(sample),
                              original_spearman=spearman,original_spread_bps=magnitude["spread_bps"],
                              Q1_n=magnitude["Q1_n"],Q5_n=magnitude["Q5_n"]))
        for name,actual,old in (("spearman_Task6A",spearman,ref6a.loc[key,"spearman"]),
                               ("spearman_Task6B1",spearman,reference.loc[key,"spearman"]),
                               ("spread_bps",magnitude["spread_bps"],reference.loc[key,"spread_bps"]),
                               ("n_obs",len(sample),reference.loc[key,"n_obs"]),
                               ("Q1_n",magnitude["Q1_n"],reference.loc[key,"Q1_n"]),
                               ("Q5_n",magnitude["Q5_n"],reference.loc[key,"Q5_n"])):
            checks.append(dict(N=n,W_days=days,H=h,metric=name,previous=old,current=actual,
                               absolute_difference=abs(actual-old),matches=bool(actual==old)))
    pd.DataFrame(checks).to_csv(output/"original_verification.csv",index=False,float_format="%.17g")
    pd.DataFrame(originals).to_csv(output/"originals_9.csv",index=False,float_format="%.17g")
    if not all(row["matches"] for row in checks):
        raise ValueError("Original-statistic discrepancy reported; stopping before bootstrap")
    meta=dict(task="6B-3A",started_utc=datetime.now(timezone.utc).isoformat(),rows=len(data),
              period=[DEVELOPMENT.start.isoformat(),DEVELOPMENT.end.isoformat()],data_sha256=data_hash,
              source_sha256=hashes,python=platform.python_version(),executable=sys.executable,
              pandas=pd.__version__,numpy=np.__version__,pilot_cells=PILOT_CELLS,B=B,L=BLOCK_LENGTHS,seed=SEED,
              rng="default_rng reset to seed for each cell/L, same indices for both statistics",
              minimum_group_n=2,interval="95% percentile, linear quantiles",std_ddof=1,
              method="non-circular paired moving blocks, last block truncated; fixed quintile labels",
              oos_access=False,completed_settings=0,completed=False)
    (output/"metadata.json").write_text(json.dumps(meta,indent=2))
    results,replicates=[],[]
    for original,(key,sample) in zip(originals,samples.items()):
        for length in BLOCK_LENGTHS:
            print(f"[{len(results)+1}/36] {key}, L={length}, B={B}",flush=True)
            setting_start=perf_counter()
            draws=bootstrap_statistics(sample,length)
            seconds=perf_counter()-setting_start
            result={**original,"L":length,"B":B,"seconds":seconds}
            for name,column in (("spearman","spearman"),("spread","spread_bps")):
                result.update({f"{name}_{k}":v for k,v in percentile_summary(draws[column]).items()})
            results.append(result)
            replicates.append(draws.assign(N=key[0],W_days=key[1],H=key[2],L=length))
            # Persist completed work for review, without a new resume framework.
            pd.DataFrame(results).to_csv(output/"pilot_bootstrap_36.csv",index=False,float_format="%.17g")
            pd.concat(replicates,ignore_index=True).to_csv(output/"bootstrap_replicate_summary.csv",index=False,float_format="%.17g")
            meta.update(completed_settings=len(results),elapsed_seconds=perf_counter()-start)
            (output/"metadata.json").write_text(json.dumps(meta,indent=2))
            print(f"Completed in {seconds:.3f}s; valid IC={result['spearman_valid']}, spread={result['spread_valid']}",flush=True)
            # Operational guard, not a statistical parameter; never reduce the design.
            if seconds>120:
                raise RuntimeError("Unexpected cost: setting exceeded 120 seconds; results preserved, pilot stopped")
    table=pd.DataFrame(results)
    sensitivity=sensitivity_table(table)
    sensitivity.to_csv(output/"block_sensitivity_9.csv",index=False,float_format="%.17g")
    if any(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=v for p,v in hashes.items()):
        raise ValueError("Source changed during execution")
    meta.update(completed=True,elapsed_seconds=perf_counter()-start)
    (output/"metadata.json").write_text(json.dumps(meta,indent=2))
    lines=["# Task 6B-3A: Development block-length sensitivity pilot","",
           "## Frozen design and estimand","",
           "Development [2020-01-01,2025-01-01) UTC only; 175392 canonical 15m bars. Loader stops at the final 2024 bar. Slice before features, alpha and labels; no external warmup or target prices. Original pilot cells are listed below in their predefined order, selected for parameter coverage rather than observed results; no cells added, removed or ranked.","",
           "X_t=Close_t/Close_{t-N}-1; P_t=(count(previous W valid X < X_t)+0.5*count(equal))/W, excluding current; Alpha_t=1-2P_t; W=96*W_days. Y_t(H)=Close_{t+H}/Open_{t+1}-1. Alpha is available after bar t closes, before target starts at next open. H=1,4,16 represent 15 minutes,1 hour,4 hours here. No alpha or primitive changes.","",
           "B=1000; L=[64,256,1024,4096]; seed=20261002; 95% linear percentile intervals. For each cell/L reset NumPy default_rng to that seed, matching the prior reproducibility convention. Draw ceil(n/L) starts uniformly from integers 0 through n-L inclusive, with replacement. Concatenate complete length-L blocks in chronological within-block order, then truncate only the final block to n observations. No circular wrapping. A single index array resamples (alpha,target,original quintile) jointly for both statistics. Settings are not independent repetitions of evidence.","",
           "Quintiles are fixed full-Development paired-sample qcut labels from the unchanged Task 6B-1 helper. Never refit bins in a replicate. Spearman reranks the resampled observations with average ties, via the existing exact frequency-weighted implementation. Counts compress the sampled multiset for order-invariant correlations and means; the block sampler itself preserves within-block chronology. Original alpha values and labels are conditioned upon, not recomputed from bootstrapped prices.","",
           "Ordinary spread=(mean(Y|original Q5)-mean(Y|original Q1))*10000. Require at least two resampled observations in each group (multiplicities count); otherwise spread is invalid. Constant-rank samples yield invalid Spearman independently. No redraws, substitution or trimmed means. Bootstrap standard deviations use ddof=1. Summaries use finite draws and report every invalid draw; fewer than two valid draws makes summary unavailable. With invalid draws, intervals are explicitly conditional on the valid subset, not on a replacement sample. Entirely above zero means lower>0; entirely below zero means upper<0; touching zero does not exclude it.","",
           "These are pointwise block-bootstrap sensitivity intervals conditional on frozen alpha/quintile definitions, not multiplicity-adjusted confirmation, trading returns or a reconstruction of the price-generation process. Neither raw-return Pearson nor a fixed rank-contribution proxy replaces Spearman. B and all cells/lengths remain fixed.","",
           "## Original statistics", "",markdown(pd.DataFrame(originals)),"",
           "## All 36 settings","",markdown(table),"","## Block-length sensitivity","",markdown(sensitivity),"",
           "## Reproducibility and verification","",
           "All original statistics and counts match saved Task 6A/6B-1 references exactly; see original_verification.csv. Frozen shared source and Development data hashes match Task 6B-1. Source hashes are verified unchanged after execution. metadata.json and execution.json record configuration, environment and timing. Test logs accompany the run; synthetic reference tests precede this experiment. bootstrap_replicate_summary.csv retains all 36000 individual replicate statistics, group counts and validity flags, including invalid draws. CSVs retain 17 significant digits, displayed tables 10.","",
           "## Dependence-related limitations","",
           "Task 6B-2 found persistent alpha dependence (N=96 median ACF about 0.786 at lag16 and 0.271 at lag64), additional overlapping-target dependence, and residual ACF at lag1024. Rank-contribution ACF is descriptive, not the sampling dependence of Spearman. Its maximum absolute lag1024 ACF was about 0.00959, while alpha reached 0.03666. No diagnostics beyond lag1024 were run here. L=4096 represents 42 days 16 hours, exceeding the inspected lag range but much shorter than some rolling histories; neither comparison alone proves sufficiency.","",
           "Non-circular moving blocks only approximate dependence, introduce joins and have edge-inclusion effects. Large L reduces the number of blocks per replicate. Pooled resampling does not resolve changing yearly distributions, nonlinear dependence or stationarity assumptions. Frozen bins omit uncertainty from re-estimating quantile boundaries, by design. Cross-cell intervals share data, labels and seeded draws. Raw bps across H are not directly comparable trading performance. Stable intervals across four lengths do not establish statistical validity. No preferred L is chosen by narrowness or stronger zero exclusion.",""]
    (output/"TASK6B3A_REPORT.md").write_text("\n".join(lines),encoding="utf-8")


if __name__=="__main__":
    destination=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/".cache/task6b3a_pilot"/datetime.now(timezone.utc).strftime("run_%Y%m%dT%H%M%SZ")
    main(destination)

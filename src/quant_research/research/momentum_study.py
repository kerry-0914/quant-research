"""Pure 25-cell synthetic momentum study. No engine, strategy or file IO."""
from dataclasses import dataclass
import numpy as np
import pandas as pd

from quant_research.alphas.time_series_momentum import TimeSeriesMomentumAlpha, N_GRID
from quant_research.data.access import ValidatedBars, validate_bars
from quant_research.data.resampling import completed_bars
from .evaluation import NextOpenCloseTarget, evaluate
from .momentum_diagnostics import describe

H_GRID = (1, 2, 3, 6, 12)
CELLS = tuple((n, h) for n in N_GRID for h in H_GRID)


def horizon_metadata(H_4H: int) -> dict:
    if type(H_4H) is not int or H_4H not in H_GRID:
        raise ValueError("Unsupported fixed 4H horizon")
    return dict(horizon_4h_bars=H_4H, horizon_base_bars=16*H_4H,
                horizon_minutes=240*H_4H, target_id="next_open_close")


@dataclass(frozen=True, init=False)
class MomentumStudy:
    _signals: dict
    _targets: dict
    _pairs: dict
    _tables: dict
    _quality: dict

    @property
    def signals(self): return dict(self._signals)
    @property
    def targets(self): return dict(self._targets)
    @property
    def pairs(self): return {k:v.copy(deep=True) for k,v in self._pairs.items()}
    @property
    def tables(self): return {k:v.copy(deep=True) for k,v in self._tables.items()}
    @property
    def quality(self):
        from copy import deepcopy
        return deepcopy(self._quality)

    def panel(self) -> tuple[pd.DatetimeIndex, np.ndarray, np.ndarray]:
        first=self._pairs[("primary",3,1)]
        times=pd.DatetimeIndex(first.timestamp)
        x=np.column_stack([self._pairs[("primary",n,1)].alpha for n in N_GRID])
        y=np.column_stack([self._pairs[("primary",3,h)].target for h in H_GRID])
        for n,h in CELLS:
            cell=self._pairs[("primary",n,h)]
            if not pd.DatetimeIndex(cell.timestamp).equals(times):
                raise ValueError("Common timestamp grid differs")
            if not np.array_equal(cell.alpha,x[:,N_GRID.index(n)]) or not np.array_equal(cell.target,y[:,H_GRID.index(h)]):
                raise ValueError("Common source values differ")
        return times, x, y


def build_study(base: ValidatedBars) -> MomentumStudy:
    if not isinstance(base,ValidatedBars) or base.spec.input_kind!="synthetic_fixture":
        raise PermissionError("Task 11B pure study accepts synthetic input only")
    validate_bars(base.frame,base.spec)
    coarse=completed_bars(base,240,base.spec.end_exclusive)
    k=len(coarse.frame)
    if k<56 or coarse.quality["resampling"]["omitted_groups"]:
        raise ValueError("At least 56 complete 4H bars with no partial groups required")
    expected=pd.date_range(base.spec.start_inclusive,periods=k,freq="4h")
    if not pd.DatetimeIndex(coarse.frame.timestamp).equals(expected):
        raise ValueError("Full 4H grid required; no repair")
    signals={n:TimeSeriesMomentumAlpha(n).compute(coarse) for n in N_GRID}
    targets, full, audits={}, {}, []
    common=None
    for n,h in CELLS:
        signal=signals[n]
        target=NextOpenCloseTarget(16*h).compute(base,signal)
        targets[(n,h)]=target
        pairs=evaluate(signal,target).pairs.drop(columns="quantile")
        if len(pairs)!=k-n-h:
            raise ValueError("Unexpected pair exclusions")
        if not (pairs.available_at==pairs.timestamp+pd.Timedelta(hours=4)).all():
            raise ValueError("Invalid signal availability")
        full[(n,h)]=pairs
        index=pd.DatetimeIndex(pairs.timestamp)
        common=index if common is None else common.intersection(index,sort=False)
    expected_common=expected[42:k-12]
    if not common.equals(expected_common) or len(common)!=k-54:
        raise ValueError("Common support differs from fixed calendar")
    pair_tables={}
    output={name:[] for name in ("diagnostics","quintiles","slots","dependence")}
    years=range(base.spec.start_inclusive.year,(base.spec.end_exclusive-pd.Timedelta(nanoseconds=1)).year+1)
    for n,h in CELLS:
        signal=signals[n].frame
        target=targets[(n,h)].frame
        common_mask=signal.signal_bar_open.isin(common)
        warm=signal.status.eq("warmup")
        tail=target.status.eq("unsupported_tail")
        eligible=signal.signal_bar_open.isin(full[(n,h)].timestamp)
        reason=np.where(warm,"warmup",np.where(tail,"unsupported_tail",
                           np.where(~common_mask,"common_support_trim","included")))
        audit=pd.DataFrame(dict(timestamp=signal.signal_bar_open,signal_id=signal.signal_id,
            signal_status=signal.status,target_status=target.status,eligible_full=eligible,
            included_primary=common_mask,exclusion_reason=reason))
        audit["N"]=n
        for name,value in horizon_metadata(h).items():audit[name]=value
        audits.append(audit)
        for sample in ("primary","secondary"):
            pairs=full[(n,h)]
            if sample=="primary":pairs=pairs.loc[pairs.timestamp.isin(common)]
            pairs=pairs.reset_index(drop=True)
            enriched,stats,buckets,slots,dependence=describe(pairs,years)
            for name,value in dict(N=n,**horizon_metadata(h),sample=sample,
                                   source_identity=base.source_identity,instrument=base.spec.instrument).items():
                enriched[name]=value
            pair_tables[(sample,n,h)]=enriched
            for table in (stats,buckets,slots,dependence):
                table["N"]=n
                table["sample"]=sample
                for name,value in horizon_metadata(h).items():table[name]=value
            # Raw overlapping status counts plus disjoint reason counts per group.
            for row_index,row in stats.iterrows():
                selected=audit if row.group_kind=="full" else audit.loc[audit.timestamp.dt.year.eq(int(row.group))]
                stats.loc[row_index,"n_signals"]=len(selected)
                stats.loc[row_index,"n_warmup"]=selected.signal_status.eq("warmup").sum()
                stats.loc[row_index,"n_unsupported_tail"]=selected.target_status.eq("unsupported_tail").sum()
                stats.loc[row_index,"n_unavailable_signal"]=selected.signal_status.eq("unavailable").sum()
                stats.loc[row_index,"n_common_trim"]=selected.exclusion_reason.eq("common_support_trim").sum() if sample=="primary" else 0
                stats.loc[row_index,"n_excluded"]=len(selected)-row.n_obs
            for name,table in zip(output,(stats,buckets,slots,dependence)):output[name].append(table)
    tables={name:pd.concat(parts,ignore_index=True) for name,parts in output.items()}
    tables["support_audit"]=pd.concat(audits,ignore_index=True)
    tables["common_support"]=pd.DataFrame(dict(timestamp=common,available_at=common+pd.Timedelta(hours=4)))
    obj=MomentumStudy.__new__(MomentumStudy)
    for name,value in dict(_signals=signals,_targets=targets,_pairs=pair_tables,_tables=tables,_quality=coarse.quality).items():
        object.__setattr__(obj,name,value)
    obj.panel()
    return obj

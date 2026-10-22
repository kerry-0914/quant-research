"""Task 11A joint paired MBB; conditional approximation, not validity certification."""
from dataclasses import dataclass
import hashlib
import numpy as np
import pandas as pd

from quant_research.experiments.artifacts import canonical_json
from .inference import BootstrapSpec, moving_block_indices, _resampled_ranks, _centered_correlation
from .momentum_study import N_GRID, H_GRID, CELLS


class JointInferenceError(ValueError):
    def __init__(self,draw_index: int,cell: tuple,reason: str,plan_sha256: str):
        self.draw_index=draw_index
        self.attempted_draws=max(0,draw_index+1)
        self.cell=cell
        self.reason=reason
        self.plan_sha256=plan_sha256
        super().__init__("Undefined joint Spearman; entire family inference stopped")

    def record(self) -> dict:
        return dict(status="failed",draw_index=self.draw_index,attempted_draws=self.attempted_draws,
                    cell=self.cell,reason=self.reason,partial_index_plan_sha256=self.plan_sha256,
                    invalid_draw_count=1 if self.draw_index>=0 else 0,
                    intervals_published=False,no_draws_discarded=True)


def _matrix(values,rows: int) -> np.ndarray:
    a=np.asarray(values)
    if a.shape!=(rows,5) or a.dtype.kind not in "fi" or not np.isfinite(a).all():
        raise ValueError("Finite real n-by-five matrix required")
    return a.astype(float,copy=True)


def _codes(values: np.ndarray) -> list[np.ndarray]:
    return [np.unique(values[:,i],return_inverse=True)[1] for i in range(5)]


def _ranks(codes: list,counts: np.ndarray) -> np.ndarray:
    center=(counts.sum()+1)/2
    return np.column_stack([_resampled_ranks(c,counts)-center for c in codes])


def _correlations(xr: np.ndarray,yr: np.ndarray,counts: np.ndarray) -> np.ndarray:
    return np.array([_centered_correlation(xr[:,i],yr[:,j],counts)
                     for i in range(5) for j in range(5)])


def spread_statistics(x: np.ndarray,y: np.ndarray) -> tuple[np.ndarray,np.ndarray]:
    """Re-estimate linear qcut edges and right-closed memberships on each multiset.

    Use the actual pd.qcut q=5 implementation, including its floating-point
    probability adjustments. No tie splitting or dropped duplicate edges.
    """
    means,medians=np.empty((5,5)),np.empty((5,5))
    for i in range(5):
        try:
            bins,edges=pd.qcut(x[:,i],5,labels=False,retbins=True,duplicates="raise")
        except ValueError as exc:
            raise ValueError("unavailable: duplicate quantile edges") from exc
        low,high=y[bins==0],y[bins==4]
        if min(len(low),len(high))<2:
            raise ValueError("unavailable: fewer than 2 observations per extreme bucket")
        means[i]=high.mean(axis=0)-low.mean(axis=0)
        medians[i]=np.median(high,axis=0)-np.median(low,axis=0)
    return means.ravel(),medians.ravel()


@dataclass(frozen=True,init=False)
class JointBootstrapResult:
    _draws: np.ndarray
    _starts: np.ndarray
    _spreads: np.ndarray | None
    _bands: pd.DataFrame
    _spread_intervals: pd.DataFrame
    _metadata: dict

    @property
    def draws(self): return self._draws.copy()
    @property
    def starts(self): return self._starts.copy()
    @property
    def spread_draws(self): return None if self._spreads is None else self._spreads.copy()
    @property
    def bands(self): return self._bands.copy(deep=True)
    @property
    def spread_intervals(self): return self._spread_intervals.copy(deep=True)
    @property
    def metadata(self):
        from copy import deepcopy
        return deepcopy(self._metadata)


def joint_bootstrap(times: pd.DatetimeIndex,x: np.ndarray,y: np.ndarray,
                    spec: BootstrapSpec, *, spreads: bool=True) -> JointBootstrapResult:
    if not isinstance(times,pd.DatetimeIndex) or str(times.tz)!="UTC" or times.hasnans:
        raise ValueError("Aware UTC timestamp panel required")
    if not len(times) or not times.equals(times.floor("4h")) or not times.equals(pd.date_range(times[0],periods=len(times),freq="4h")):
        raise ValueError("Contiguous chronological 4H panel required; never compress gaps")
    if not isinstance(spec,BootstrapSpec) or type(spreads) is not bool:
        raise ValueError("Explicit BootstrapSpec and spreads flag required")
    n=len(times)
    if n<2 or spec.block_length>n or spec.confidence_level!=.95:
        raise ValueError("n>=2, L<=n, and fixed 95% bands required")
    x,y=_matrix(x,n),_matrix(y,n)
    xc,yc=_codes(x),_codes(y)
    header=dict(schema_version=1,n=n,B=spec.B,seed=spec.seed,L=spec.block_length,
        block_semantics=spec.block_semantics,rng="numpy.default_rng/PCG64",numpy_version=np.__version__,
        timestamp_sha256=hashlib.sha256(times.asi8.astype("<i8").tobytes()).hexdigest(),
        index_serialization="canonical-json header then each full sampled index vector, int64 little endian",
        family=[list(c) for c in CELLS])
    digest=hashlib.sha256(canonical_json(header))
    unit=np.ones(n)
    observed=_correlations(_ranks(xc,unit),_ranks(yc,unit),unit)
    if not np.isfinite(observed).all():
        cell=CELLS[int(np.flatnonzero(~np.isfinite(observed))[0])]
        raise JointInferenceError(-1,cell,"observed constant or undefined column",digest.hexdigest())
    rng=np.random.default_rng(spec.seed)
    draws=np.empty((spec.B,25))
    starts=np.empty((spec.B,(n+spec.block_length-1)//spec.block_length),dtype=np.int64)
    spread_draws=np.empty((spec.B,2,25)) if spreads else None
    spread_failure=None
    for b in range(spec.B):
        indices=moving_block_indices(n,spec.block_length,rng)
        starts[b]=indices[::spec.block_length]
        digest.update(indices.astype("<i8").tobytes())
        counts=np.bincount(indices,minlength=n).astype(float)
        draws[b]=_correlations(_ranks(xc,counts),_ranks(yc,counts),counts)
        if not np.isfinite(draws[b]).all():
            cell=CELLS[int(np.flatnonzero(~np.isfinite(draws[b]))[0])]
            raise JointInferenceError(b,cell,"constant or undefined resampled column",digest.hexdigest())
        if spreads and spread_failure is None:
            try:
                mean,median=spread_statistics(x[indices],y[indices])
                spread_draws[b,0],spread_draws[b,1]=mean,median
            except ValueError as exc:
                spread_failure=dict(draw_index=b,attempted_draws=b+1,reason=str(exc),
                                    status="failed",intervals_published=False,
                                    stopped_on_first_invalid_draw=True,no_draws_discarded=True)
    delta=np.max(np.abs(draws-observed),axis=1)
    q=float(np.quantile(delta,.95,method="linear"))
    bands=pd.DataFrame([dict(N=N,**dict(horizon_4h_bars=H,horizon_base_bars=16*H,horizon_minutes=240*H),
        estimate=observed[j],lower=observed[j]-q,upper=observed[j]+q,critical_value=q,
        method="joint_two_sided_single_step_max_absolute_deviation",
        positive_lower_bound=bool(observed[j]-q>0),statistical_validity="unestablished")
        for j,(N,H) in enumerate(CELLS)])
    interval_rows=[]
    if spreads and spread_failure is None:
        limits=np.quantile(spread_draws,[.025,.975],axis=0,method="linear")
        for j,(N,H) in enumerate(CELLS):
            for k,name in enumerate(("mean_spread","median_spread")):
                interval_rows.append(dict(N=N,horizon_4h_bars=H,horizon_base_bars=16*H,
                    horizon_minutes=240*H,metric=name,lower=limits[0,k,j],upper=limits[1,k,j],
                    method="pointwise_percentile_exploratory",units="decimal_return",
                    statistical_validity="unestablished"))
    else:
        spread_draws=None
    metadata=dict(**header,index_plan_sha256=digest.hexdigest(),status="computed",
        draw_count=spec.B,invalid_draw_count=0,q=q,confidence_level=.95,quantile_method="linear",
        spread_status=spread_failure or dict(status="computed" if spreads else "disabled",
            draw_count=spec.B if spreads else 0,invalid_draw_count=0),
        statistical_inference_validity="UNESTABLISHED: synthetic arithmetic is not bootstrap coverage calibration",
        no_parameter_selection=True)
    result=JointBootstrapResult.__new__(JointBootstrapResult)
    for name,value in dict(_draws=draws,_starts=starts,_spreads=spread_draws,_bands=bands,
                           _spread_intervals=pd.DataFrame(interval_rows,columns=[
                            "N","horizon_4h_bars","horizon_base_bars","horizon_minutes","metric","lower","upper",
                            "method","units","statistical_validity"]),_metadata=metadata).items():
        object.__setattr__(result,name,value)
    return result

"""Independent synthetic references and safety boundaries for Task 11B."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from quant_research.alphas.time_series_momentum import TimeSeriesMomentumAlpha,N_GRID
from quant_research.data.access import load_dataset,ValidatedBars,DatasetSpec,DataAccessPolicy
from quant_research.data.resampling import completed_bars
from quant_research.experiments.momentum_config import MomentumResearchConfig,synthetic_research_policy
from quant_research.experiments.momentum_runner import run_research,preflight_research,source_provenance
from quant_research.experiments.artifacts import verify_run,canonical_json
from quant_research.research.momentum_study import build_study,CELLS
from quant_research.research.momentum_diagnostics import describe
from quant_research.research.momentum_inference import joint_bootstrap,JointInferenceError,spread_statistics
from quant_research.research.inference import BootstrapSpec,moving_block_indices
ROOT=Path(__file__).resolve().parents[2]

def config(k=80):
    v=json.loads((ROOT/"configs/research/task11b_momentum_synthetic.json").read_text())
    v["inference"]["enabled"]=False
    v["fixture"]["coarse_bars"]=k
    v["fixture"]["start"]="2000-12-25T00:00:00+00:00"
    return MomentumResearchConfig(v)

def base(k=80):
    c=config(k)
    return load_dataset(c.dataset,synthetic_research_policy(c))

@pytest.mark.parametrize("n",N_GRID)
def test_alpha_arithmetic_timing_prefix_and_future(n):
    b=base()
    coarse=completed_bars(b,240,b.spec.end_exclusive)
    alpha=TimeSeriesMomentumAlpha(n)
    signal=alpha.compute(coarse).frame
    assert signal.status.eq("warmup").sum()==n
    np.testing.assert_allclose(signal.value.iloc[n:],coarse.frame.close.iloc[n:].to_numpy()/coarse.frame.close.iloc[:-n].to_numpy()-1)
    assert (signal.available_at==signal.signal_bar_open+pd.Timedelta(hours=4)).all()
    prefix=completed_bars(b,240,b.spec.start_inclusive+pd.Timedelta(hours=4*60))
    pd.testing.assert_frame_equal(signal.iloc[:60].reset_index(drop=True),alpha.compute(prefix).frame)
    f=coarse.frame
    f.loc[60:,["open","high","low","close"]]*=2
    modified=ValidatedBars(f,coarse.spec,interval_minutes=240,source_identity=coarse.source_identity)
    pd.testing.assert_frame_equal(signal.iloc[:60].reset_index(drop=True),alpha.compute(modified).frame.iloc[:60].reset_index(drop=True))

def test_zero_and_invalid_alpha():
    b=base(); coarse=completed_bars(b,240,b.spec.end_exclusive)
    f=coarse.frame; f[["open","high","low","close"]]=100.
    s=TimeSeriesMomentumAlpha(3).compute(ValidatedBars(f,coarse.spec,interval_minutes=240)).frame
    assert s.value.iloc[3:].eq(0).all()
    for n in (1,True,3.0,0):
        with pytest.raises(ValueError):TimeSeriesMomentumAlpha(n)
    with pytest.raises(ValueError):TimeSeriesMomentumAlpha(3).compute(b)
    with pytest.raises(ValueError):ValidatedBars(f.drop(index=10),coarse.spec,interval_minutes=240)

@pytest.fixture(scope="module")
def study():return build_study(base())

def test_targets_all_cells_independent_reference(study):
    b=base(); coarse=completed_bars(b,240,b.spec.end_exclusive).frame
    for n,h in CELLS:
        p=study.pairs[("secondary",n,h)]
        assert len(p)==80-n-h
        idx=np.arange(n,80-h)
        entry=b.frame.open.to_numpy()[(idx+1)*16]
        exit_price=coarse.close.to_numpy()[idx+h]
        np.testing.assert_allclose(p.target,exit_price/entry-1,rtol=0,atol=1e-14)
        assert (p.entry_at==p.timestamp+pd.Timedelta(hours=4)).all()
        assert (p.exit_at==p.entry_at+pd.Timedelta(hours=4*h)).all()
        assert p.exit_at.max()<=b.spec.end_exclusive
        assert p.horizon_base_bars.eq(16*h).all()
        assert len(study.pairs[("primary",n,h)])==26
    times,x,y=study.panel()
    assert times[0]==coarse.timestamp.iloc[42]
    assert times[-1]==coarse.timestamp.iloc[67]
    assert x.shape==y.shape==(26,5)
    assert study.signals[3].frame.signal_id.iloc[42]!=study.signals[6].frame.signal_id.iloc[42]

def test_quintiles_annual_baselines_counts(study):
    for n,h in CELLS:
        for sample in ("primary","secondary"):
            p=study.pairs[(sample,n,h)]
            q=pd.qcut(p.alpha,5,labels=False,duplicates="raise")
            np.testing.assert_array_equal(q,p["quantile"])
            stats=study.tables["diagnostics"]
            row=stats[(stats.N==n)&(stats.horizon_4h_bars==h)&(stats["sample"]==sample)&(stats.group_kind=="full")].iloc[0]
            assert row.spearman==pytest.approx(p.alpha.rank().corr(p.target.rank()))
            assert row.mean_spread==pytest.approx(p.target[q==4].mean()-p.target[q==0].mean())
            assert row.median_spread==pytest.approx(p.target[q==4].median()-p.target[q==0].median())
            assert row.n_obs+row.n_excluded==80
            mask=(p.alpha!=0)&(p.target!=0)
            assert row.hit_rate==pytest.approx(((p.alpha[mask]>0)==(p.target[mask]>0)).mean())
            _,_,buckets,slots,acf=describe(p,range(2000,2002))
            assert slots.n_obs.sum()==len(p)
            for year in (2000,2001):
                for qi in range(5):
                    vals=p.target[(p.timestamp.dt.year==year)&(q==qi)]
                    r=buckets[(buckets.group==str(year))&(buckets["quantile"]==qi+1)].iloc[0]
                    assert r.n==len(vals)
                    if len(vals)>=2:assert r["median"]==pytest.approx(vals.median())
            assert len(acf)==30

def panel(n=90):
    rng=np.random.default_rng(47)
    return pd.date_range("2000-01-01",periods=n,freq="4h",tz="UTC"),rng.normal(size=(n,5)),rng.normal(size=(n,5))

def test_joint_draws_rerank_max_bands_and_spreads():
    t,x,y=panel(); spec=BootstrapSpec(9,20261015,8)
    result=joint_bootstrap(t,x,y,spec)
    rng=np.random.default_rng(spec.seed); expected=[]; spreads=[]
    for b in range(spec.B):
        idx=moving_block_indices(len(t),8,rng)
        np.testing.assert_array_equal(result.starts[b],idx[::8])
        expected.append([pd.Series(x[idx,i]).rank().corr(pd.Series(y[idx,j]).rank()) for i in range(5) for j in range(5)])
        means=[]; medians=[]
        for i in range(5):
            bins=pd.qcut(x[idx,i],5,labels=False)
            for j in range(5):
                v=y[idx,j]
                means.append(v[bins==4].mean()-v[bins==0].mean())
                medians.append(np.median(v[bins==4])-np.median(v[bins==0]))
        spreads.append([means,medians])
    np.testing.assert_allclose(result.draws,expected,atol=1e-14)
    np.testing.assert_allclose(result.spread_draws,spreads,atol=1e-14)
    obs=np.array([pd.Series(x[:,i]).rank().corr(pd.Series(y[:,j]).rank()) for i in range(5) for j in range(5)])
    q=np.quantile(np.max(np.abs(np.array(expected)-obs),axis=1),.95)
    np.testing.assert_allclose(result.bands.lower,obs-q)
    np.testing.assert_allclose(result.bands.upper,obs+q)
    limits=np.quantile(spreads,[.025,.975],axis=0)
    np.testing.assert_allclose(result.spread_intervals.lower,limits[0].T.ravel())
    other=joint_bootstrap(t,x,y,spec)
    assert other.metadata==result.metadata
    np.testing.assert_array_equal(other.draws,result.draws)

def test_ties_and_strict_invalid_draws(monkeypatch):
    t,x,y=panel()
    x=np.round(x)
    result=joint_bootstrap(t,x,y,BootstrapSpec(7,19,8))
    assert result.metadata["spread_status"]["status"]=="failed"
    assert result.spread_draws is None and result.spread_intervals.empty
    with pytest.raises(JointInferenceError) as e:joint_bootstrap(t,x*0,y,BootstrapSpec(3,19,8))
    assert e.value.draw_index==-1 and not e.value.record()["intervals_published"]
    monkeypatch.setattr("quant_research.research.momentum_inference.moving_block_indices",lambda n,l,rng:np.zeros(n,dtype=int))
    with pytest.raises(JointInferenceError) as e:joint_bootstrap(t,x,y,BootstrapSpec(3,19,8))
    assert e.value.draw_index==0 and e.value.attempted_draws==1

def test_invalid_panel_and_unavailable_diagnostics():
    t,x,y=panel()
    with pytest.raises(ValueError):joint_bootstrap(t[::-1],x,y,BootstrapSpec(2,1,8))
    with pytest.raises(ValueError):joint_bootstrap(t,x[:,:4],y,BootstrapSpec(2,1,8))
    f=pd.DataFrame(dict(timestamp=t,exit_at=t+pd.Timedelta(hours=4),alpha=np.zeros(len(t)),target=np.zeros(len(t))))
    _,s,b,_,_=describe(f,range(2000,2001))
    assert s.correlation_status.str.startswith("unavailable").all()
    assert b.status.str.startswith("unavailable").all()
    assert s.n_directional.eq(0).all()

@pytest.mark.parametrize("mode",["development","validation","final","historical"])
def test_historical_modes_closed(mode):
    v=config().to_dict();v["mode"]=mode
    with pytest.raises(PermissionError):MomentumResearchConfig(v)

@pytest.mark.parametrize("start",["2025-01-01T00:00:00Z","2026-01-01T00:00:00Z","2020-01-01T00:00:00Z"])
def test_no_calendar_scope_escalation(start):
    v=config().to_dict();v["fixture"]["start"]=start
    with pytest.raises(PermissionError):MomentumResearchConfig(v)

def test_january_grant_and_default_denial_before_io(tmp_path,monkeypatch):
    c=config()
    def forbidden(*a,**kw):raise AssertionError("No dataset IO allowed")
    monkeypatch.setattr("quant_research.experiments.momentum_runner.load_dataset",forbidden)
    spec=DatasetSpec(pd.Timestamp("2020-01-01",tz="UTC"),pd.Timestamp("2020-02-01",tz="UTC"),
        "development_csv","january",relative_path="unused.csv",manifest_relative_path="unused.json")
    january=DataAccessPolicy("development",spec,root=tmp_path,manifest_sha256="0"*64,read_allowed=True)
    for p in (None,january,DataAccessPolicy("synthetic",c.dataset,synthetic_frame=synthetic_research_policy(c).synthetic_frame)):
        with pytest.raises(PermissionError):run_research(c,p,project_root=tmp_path)
    assert not list(tmp_path.iterdir())

def test_immutable_repeat_no_market_or_trading_io(tmp_path,monkeypatch):
    import socket
    def forbidden(*a,**kw):raise AssertionError("Forbidden historical/network/trading path")
    monkeypatch.setattr("quant_research.data.access._open_regular",forbidden)
    monkeypatch.setattr(socket,"create_connection",forbidden)
    # Any research import of execution components is also forbidden by inspection.
    for name in ("momentum_runner","momentum_config"):
        code=(ROOT/"src/quant_research/experiments"/(name+".py")).read_text()
        assert "run_backtest(" not in code and "Strategy(" not in code and "Account(" not in code
    c=config()
    a=run_research(c,synthetic_research_policy(c),project_root=tmp_path,run_id="first")
    b=run_research(c,synthetic_research_policy(c),project_root=tmp_path,run_id="second")
    root=tmp_path/".cache/research/task11b"
    aa,bb=verify_run(a.path,approved_root=root),verify_run(b.path,approved_root=root)
    names=[n for n,d in aa.manifest["artifacts"].items() if d["scientific"]]
    assert names and all(aa.artifacts[n]==bb.artifacts[n] for n in names)
    with pytest.raises(FileExistsError):run_research(c,synthetic_research_policy(c),project_root=tmp_path,run_id="first")
    target=a.path/names[0];target.write_bytes(target.read_bytes()+b"x")
    with pytest.raises(ValueError):verify_run(a.path,approved_root=root)

def test_frozen_fingerprints():assert len(source_provenance()["frozen_sha256"])==8


@pytest.mark.parametrize("direction",[-1,1])
def test_monotone_sign_and_bad_ohlcv(direction):
    b=base(); c=completed_bars(b,240,b.spec.end_exclusive)
    f=c.frame
    prices=200+direction*np.arange(len(f))
    for col in ("open","high","low","close"):f[col]=prices.astype(float)
    bars=ValidatedBars(f,c.spec,interval_minutes=240)
    for n in N_GRID:
        values=TimeSeriesMomentumAlpha(n).compute(bars).frame.value.iloc[n:]
        assert (np.sign(values)==direction).all()
    for value in (np.nan,np.inf,0.,-1.):
        invalid=f.copy();invalid.loc[5,"close"]=value
        with pytest.raises(ValueError):ValidatedBars(invalid,c.spec,interval_minutes=240)

def test_failed_inference_never_sealed_as_success(tmp_path,monkeypatch):
    from quant_research.experiments.momentum_runner import ResearchFailure
    v=json.loads((ROOT/"configs/research/task11b_momentum_synthetic.json").read_text())
    c=MomentumResearchConfig(v);p=synthetic_research_policy(c)
    f=p.synthetic_frame;f[["open","high","low","close"]]=100.
    p=DataAccessPolicy("synthetic",c.dataset,read_allowed=True,synthetic_frame=f)
    with pytest.raises(ResearchFailure) as exc:run_research(c,p,project_root=tmp_path)
    run=exc.value.path
    assert (run/"FAILED.json").is_file() and not (run/"COMPLETED").exists()
    failure=json.loads((run/"bootstrap/L126/failure.json").read_text())
    assert failure["draw_index"]==-1 and not failure["intervals_published"]
    with pytest.raises(ValueError):verify_run(run,approved_root=run.parent)

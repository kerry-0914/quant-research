"""Invented calibration diagnostics; limited Monte Carlo is not a validity proof."""
import numpy as np
import pandas as pd
from .inference import BootstrapSpec
from .momentum_inference import joint_bootstrap, JointInferenceError

def coverage_diagnostics(replicates: int=20, B: int=199, n: int=180, L: int=12, seed: int=20261017) -> dict:
    """Fixed four DGPs with known population family correlations (zero or one)."""
    rng=np.random.default_rng(seed)
    times=pd.date_range("2000-01-01",periods=n,freq="4h",tz="UTC")
    rows=[]
    for kind in ("independent","dependent_null","tied_null","known_association"):
        for r in range(replicates):
            x=rng.normal(size=(n+500,5)); y=rng.normal(size=(n+500,5))
            if kind=="dependent_null":
                for i in range(1,n+500):
                    x[i]+=.8*x[i-1]; y[i]+=.8*y[i-1]
            x,y=x[-n:],y[-n:]
            truth=0.
            if kind=="tied_null":
                x=(x>0).astype(float); y=(y>0).astype(float)
            if kind=="known_association":
                x=np.repeat(x[:,0,None],5,axis=1); y=x.copy(); truth=1.
            try:
                result=joint_bootstrap(times,x,y,BootstrapSpec(B,seed+r,L))
                bands=result.bands
                rows.append(dict(fixture=kind,replicate=r,status="computed",
                    family_covered=bool(((bands.lower<=truth+1e-14)&(bands.upper>=truth-1e-14)).all()),
                    spread_status=result.metadata["spread_status"]["status"],
                    critical_value=result.metadata["q"]))
            except JointInferenceError as exc:
                rows.append(dict(fixture=kind,replicate=r,status="failed",
                    family_covered=False,spread_status="not_completed",failure=exc.record()))
    summaries=[]
    for kind in ("independent","dependent_null","tied_null","known_association"):
        selected=[v for v in rows if v["fixture"]==kind]
        p=sum(v["family_covered"] for v in selected)/replicates
        summaries.append(dict(fixture=kind,replicates=replicates,
            failed=sum(v["status"]=="failed" for v in selected),
            spread_failed=sum(v["spread_status"]=="failed" for v in selected),
            unconditional_family_coverage=p,mc_standard_error=float(np.sqrt(p*(1-p)/replicates))))
    return dict(settings=dict(replicates=replicates,B=B,n=n,L=L,seed=seed,
        dependence="independent Gaussian AR(1) columns phi=.8 with 500 burn-in",
        known_association="all columns equal continuous iid Gaussian; population Spearman=1",
        ties="independent Bernoulli .5; population Spearman=0"),
        summaries=summaries,replicates=rows,statistical_validity="UNESTABLISHED",
        limitations=["Small Monte Carlo; boundary p=1 gives zero plug-in SE, not certainty.",
        "Not calibrated for the 4H momentum/overlapping-label DGP or fixed long block lengths.",
        "No invalid replicates discarded; failures count as noncoverage.",
        "Tied qcut failure is explicit; no substitute inference."])

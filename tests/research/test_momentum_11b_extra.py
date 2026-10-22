"""Safety and independent index-plan/tied-rank references."""
import hashlib
import importlib.util
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import pytest
from quant_research.research.momentum_inference import joint_bootstrap
from quant_research.research.inference import BootstrapSpec,moving_block_indices
from quant_research.experiments.artifacts import canonical_json
from quant_research.research.momentum_coverage import coverage_diagnostics
ROOT=Path(__file__).resolve().parents[2]

def test_tied_ranks_and_serialized_shared_plan():
    rng=np.random.default_rng(31);n=60
    x=rng.integers(-2,3,(n,5)).astype(float); y=rng.integers(-3,4,(n,5)).astype(float)
    times=pd.date_range("2000-01-01",periods=n,freq="4h",tz="UTC")
    spec=BootstrapSpec(6,20261015,7)
    result=joint_bootstrap(times,x,y,spec,spreads=False)
    header={k:result.metadata[k] for k in ("schema_version","n","B","seed","L","block_semantics","rng","numpy_version","timestamp_sha256","index_serialization","family")}
    digest=hashlib.sha256(canonical_json(header))
    rng=np.random.default_rng(spec.seed)
    for b in range(spec.B):
        idx=moving_block_indices(n,7,rng);digest.update(idx.astype("<i8").tobytes())
        expected=[pd.Series(x[idx,i]).rank(method="average").corr(pd.Series(y[idx,j]).rank(method="average")) for i in range(5) for j in range(5)]
        np.testing.assert_allclose(result.draws[b],expected,atol=1e-14)
    assert digest.hexdigest()==result.metadata["index_plan_sha256"]
    result.draws[:]=0
    assert np.any(result.draws!=0)

def test_coverage_determinism_and_failures_explicit():
    a=coverage_diagnostics(replicates=2,B=5,n=60,L=6)
    assert canonical_json(a)==canonical_json(coverage_diagnostics(replicates=2,B=5,n=60,L=6))
    assert len(a["replicates"])==8
    tied=next(v for v in a["summaries"] if v["fixture"]=="tied_null")
    assert tied["spread_failed"]==2
    assert a["statistical_validity"]=="UNESTABLISHED"

def test_research_import_closure_excludes_trading_modules():
    import subprocess
    code="import sys; import quant_research.experiments.momentum_runner; assert not any(n.startswith(('quant_research.strategies','quant_research.accounts','quant_research.execution')) or n=='quant_research.backtest.engine' for n in sys.modules)"
    subprocess.run([sys.executable,"-B","-c",code],check=True,cwd=ROOT)

def test_cli_validation_and_rejection_without_dataset_io(monkeypatch,tmp_path,capsys):
    spec=importlib.util.spec_from_file_location("task11b_cli",ROOT/"scripts/research_4h_momentum.py")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    def forbidden(*a,**k):raise AssertionError("No dataset or output allowed")
    monkeypatch.setattr(mod,"run_research",forbidden)
    monkeypatch.setattr(mod,"synthetic_research_policy",forbidden)
    assert mod.main(["--config","configs/research/task11b_momentum_synthetic.json","--validate-only"])==0
    assert mod.main(["--config","data/raw/forbidden.csv","--validate-only"])==2
    for flag in ("--unlock-oos","--historical","--run-backtest"):
        with pytest.raises(SystemExit):mod.main(["--config","unused.json",flag])


def test_runner_under_import_and_archive_guards(tmp_path):
    import subprocess
    code="""import sys,importlib.abc,json
from pathlib import Path
class Guard(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.startswith(('quant_research.strategies','quant_research.backtest','quant_research.execution')) or fullname=='quant_research.data.storage':
   raise AssertionError('Trading/archive import forbidden: '+fullname)
sys.meta_path.insert(0,Guard())
from quant_research.experiments.momentum_config import MomentumResearchConfig,synthetic_research_policy
from quant_research.experiments.momentum_runner import run_research
v=json.loads(Path('configs/research/task11b_momentum_synthetic.json').read_text())
v['inference']['enabled']=False
v['fixture']['coarse_bars']=60
c=MomentumResearchConfig(v)
r=run_research(c,synthetic_research_policy(c),project_root=Path(sys.argv[1]))
assert r.status=='completed'
"""
    subprocess.run([sys.executable,"-B","-c",code,str(tmp_path)],check=True,cwd=ROOT)

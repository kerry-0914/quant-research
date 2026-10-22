"""Run invented-only diagnostics into a new sealed artifact directory."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from quant_research.research.momentum_coverage import coverage_diagnostics
from quant_research.experiments.artifacts import RunWriter, canonical_json, verify_run
from quant_research.experiments.momentum_runner import source_provenance
if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]/".cache/research/task11b_coverage"
    settings=dict(replicates=20,B=199,n=180,L=12,seed=20261017)
    writer=RunWriter.create(root,canonical_json(settings))
    try:
        writer.write("diagnostics.json",canonical_json(coverage_diagnostics(**settings)))
        writer.write("provenance.json",canonical_json(source_provenance()))
        writer.finalize(dict(mode="invented_coverage_diagnostics",validity="UNESTABLISHED"))
        verify_run(writer.path,approved_root=root)
        print(writer.path)
    except BaseException as exc:
        writer.fail("coverage",type(exc).__name__,"Invented calibration failed")
        raise

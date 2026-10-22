"""Fresh namespace/module imports and frozen source preservation."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def test_namespace_docstring_only_and_frozen_fingerprints():
    root=Path(__file__).resolve().parents[2]
    tree=ast.parse((root/"src/quant_research/experiments/__init__.py").read_text())
    assert len(tree.body)==1 and isinstance(tree.body[0],ast.Expr)
    manifest=json.loads((root/"docs/research/task7b2a_fingerprints.json").read_text())
    assert len(manifest["files"])==8
    for name,expected in manifest["files"].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected


def test_imports_have_no_data_IO_plotly_or_process_side_effects():
    code="""
import builtins, pathlib, socket, subprocess
import numpy,pandas
from quant_research.data import access,storage
from quant_research.backtest.runner import BacktestSpec
from quant_research.analytics import performance
from quant_research.research import inference,evaluation
def denied(*a,**k): raise AssertionError('Import-time side effect')
builtins.open=denied
pathlib.Path.open=denied
pathlib.Path.mkdir=denied
socket.socket.connect=denied
subprocess.run=denied
access.load_dataset=denied
storage.load_ohlcv=denied
import quant_research.experiments
import quant_research.experiments.config
import quant_research.experiments.artifacts
import quant_research.experiments.reporting
import quant_research.experiments.runner
import sys
assert not any(name=='plotly' or name.startswith('plotly.') for name in sys.modules)
"""
    process=subprocess.run([sys.executable,"-B","-c",code],capture_output=True,text=True)
    assert process.returncode==0,process.stderr

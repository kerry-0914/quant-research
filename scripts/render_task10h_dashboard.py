"""Render only the two verified Task 10G-B runs; no raw data or execution."""
from datetime import datetime, timezone
import hashlib
from html import escape
import importlib.metadata
import json
from pathlib import Path
import time

from quant_research.experiments.artifacts import RunWriter, canonical_json, verify_run, _regular
from quant_research.experiments.config import parse_config
from quant_research.experiments.reporting import render_verified_dashboard, verify_dashboard_html

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "20261014T101141_7253afdb18304cc3a5bf7eb388e7b4e6": "e4cb35c0058e05b26d7d2e54a3ff379fe16ac126a92a961aa1bd71ab71702fe4",
    "20261014T101159_b2615aab7a4d4566a500d51aa33eda76": "e963654d4f7ee71f61249f1c1b4db47f084457df9ee091a26f6308d96bfada30",
}
CONFIG_SHA256 = "ba3d5384cd4f66476e3e707932facb49b525ea875909ee4f1ba950d2422c1915"
DATA_SHA256 = "02ca4f15e6b81d41dbf8823a854e5ed4f34f282712121771cdf2f6a9292ab255"
DATA_MANIFEST_SHA256 = "ca80475e35887ef922af015ea1c57f33fe4e3f50882d28f8a0947a9eda208a76"
TITLE = "January 2020 Development Engineering Smoke"


def frozen_hashes() -> dict:
    manifest=json.loads((ROOT/"docs/research/task7b2a_fingerprints.json").read_bytes())
    if len(manifest["files"])!=8: raise ValueError("Eight frozen fingerprints required")
    actual={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in manifest["files"]}
    if actual!=manifest["files"]: raise ValueError("Frozen fingerprints differ")
    return actual


def main() -> None:
    started=time.perf_counter()
    frozen=frozen_hashes()
    source_root=ROOT/".cache/experiments"
    verified={}
    for name,expected in SOURCES.items():
        run=verify_run(source_root/name,approved_root=source_root)
        digest=hashlib.sha256(_regular(source_root/name/"manifest.json")).hexdigest()
        if digest!=expected: raise ValueError("Source manifest differs from Task 10G-B report")
        config=parse_config(run.artifacts["config.json"])
        if hashlib.sha256(config.canonical_bytes).hexdigest()!=CONFIG_SHA256 or config.mode!="development":
            raise ValueError("Source canonical configuration mismatch")
        provenance=json.loads(run.artifacts["provenance.json"])
        if provenance["dataset"]["source_identity"]!=DATA_SHA256 or provenance["dataset"]["approved_manifest_sha256"]!=DATA_MANIFEST_SHA256:
            raise ValueError("Historical Development identity mismatch")
        payload=json.loads(run.artifacts["dashboard_payload.json"])
        expected_names=[s["id"] for s in config.to_dict()["cost_scenarios"]]
        if [s["id"] for s in payload["scenarios"]]!=expected_names or len(expected_names)!=4:
            raise ValueError("Four fixed source scenarios required")
        for scenario,cost in zip(payload["scenarios"],config.to_dict()["cost_scenarios"]):
            metrics=json.loads(run.artifacts["scenarios/"+cost["id"]+"/metrics.json"])
            if scenario["metrics"]!=metrics["performance"]|metrics["execution"]:
                raise ValueError("Dashboard source metrics differ from verified financial artifacts")
            if scenario["fee_rate"]!=cost["fee_rate"] or scenario["slippage_bps"]!=cost["slippage_bps"]:
                raise ValueError("Source cost assumptions mismatch")
        if payload["period_start"]!="2020-01-01T00:00:00+00:00" or payload["period_end"]!="2020-02-01T00:00:00+00:00":
            raise ValueError("January reporting scope required")
        if "excluding funding" not in payload["funding_label"]:
            raise ValueError("Excluded funding label required")
        verified[name]=run
    source_name=next(iter(SOURCES))
    source=verified[source_name]
    companion=verified[next(name for name in SOURCES if name!=source_name)]
    science={name:d for name,d in source.manifest["artifacts"].items() if d["scientific"]}
    if len(science)!=45 or any(source.artifacts[n]!=companion.artifacts[n] for n in science):
        raise ValueError("Source scientific equality failed")
    generation=datetime.now(timezone.utc).isoformat()
    result=render_verified_dashboard(source,title=TITLE)
    if result.status!="available" or result.html is None:
        raise RuntimeError("Real Plotly rendering unavailable")
    footer=('<footer><p>Source run: '+escape(source_name)+'</p><p>Verified source manifest SHA-256: '+SOURCES[source_name]+
           '</p><p>Generated UTC: '+generation+'</p></footer>')
    html=result.html.replace("</body>",footer+"</body>")
    validation=verify_dashboard_html(html,json.loads(source.artifacts["dashboard_payload.json"]))
    html_bytes=html.encode("utf-8")
    html_sha=hashlib.sha256(html_bytes).hexdigest()
    code_paths=("src/quant_research/experiments/reporting.py","src/quant_research/experiments/artifacts.py","scripts/render_task10h_dashboard.py")
    code_identity={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in code_paths}
    metadata=dict(schema_version=1,kind="derived_reporting",title=TITLE,
        source_run=source_name,source_manifest_sha256=SOURCES[source_name],
        verified_companion_runs=SOURCES,source_config_sha256=CONFIG_SHA256,
        historical_source_identity=DATA_SHA256,approved_data_manifest_sha256=DATA_MANIFEST_SHA256,
        source_scientific_payloads=science,plotly_version=result.dependency_version,
        dependencies={n:importlib.metadata.version(n) for n in ("plotly","narwhals","packaging")},
        reporting_code_sha256=code_identity,generated_at=generation,html_sha256=html_sha,
        verification=validation,frozen_sha256=frozen,
        raw_market_data_read=False,historical_backtest_replayed=False,
        browser_verification="Separate browser inspection follows; structural verification alone is not visual evidence")
    writer=RunWriter.create(ROOT/".cache/reporting/task10h",source.artifacts["config.json"])
    try:
        writer.write("dashboard.html",html_bytes)
        writer.write("derivation.json",canonical_json(metadata),scientific=False)
        if frozen_hashes()!=frozen: raise ValueError("Frozen fingerprints changed")
        if {n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in code_paths}!=code_identity:
            raise ValueError("Reporting source changed during generation")
        for name,prior in verified.items():
            after=verify_run(source_root/name,approved_root=source_root)
            if prior.manifest!=after.manifest or prior.artifacts!=after.artifacts:
                raise ValueError("Completed historical source changed")
        writer.finalize(dict(kind="derived_reporting",source_run=source_name,
            source_manifest_sha256=SOURCES[source_name],html_sha256=html_sha,status="verified_structurally"))
        verify_run(writer.path,approved_root=ROOT/".cache/reporting/task10h")
    except BaseException as exc:
        if not (writer.path/"COMPLETED").exists():
            writer.fail("reporting",type(exc).__name__,"Derived report publication failed")
        raise
    print(json.dumps(dict(path=str(writer.path),html_sha256=html_sha,html_bytes=len(html_bytes),
        seconds=time.perf_counter()-started,source_run=source_name,plotly_version=result.dependency_version,
        verification=validation),sort_keys=True))


if __name__=="__main__":
    main()

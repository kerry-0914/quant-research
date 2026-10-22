"""Task 12D: execute the fixed Development-only frictionless Buy & Hold benchmark."""
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import time

import pandas as pd

from quant_research.backtest.buy_and_hold import buy_and_hold
from quant_research.data.development import DATASET_PATH, load_development
from quant_research.data.access import _canonical_bytes
from quant_research.experiments.artifacts import RunWriter, canonical_json, csv_bytes, gzip_bytes, verify_run
from quant_research.experiments.buy_hold_reporting import render_buy_hold, export_pngs
from quant_research.research.periods import DEVELOPMENT

ROOT = Path(__file__).resolve().parents[1]
POLICY_FILES = (
    "src/quant_research/data/development.py", "src/quant_research/data/access.py",
    "src/quant_research/data/storage.py", "src/quant_research/experiments/development.py",
    "src/quant_research/experiments/descriptive_gate.py",
    "src/quant_research/experiments/runner.py", "src/quant_research/research/periods.py",
)


def source_hashes(paths) -> dict:
    return {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in paths}


def frozen_hashes() -> dict:
    expected = json.loads((ROOT/"docs/research/task7b2a_fingerprints.json").read_text())["files"]
    if len(expected) != 8 or source_hashes(expected) != expected:
        raise ValueError("Frozen fingerprints differ")
    return expected


def main() -> None:
    started = time.perf_counter()
    frozen = frozen_hashes()
    policy = source_hashes(POLICY_FILES)
    source_before = DATASET_PATH.stat()
    print("Loading Development only with Task 12C unbuffered timestamp-first loader", flush=True)
    data = load_development()
    expected = pd.date_range(DEVELOPMENT.start, DEVELOPMENT.end, freq="15min", inclusive="left")
    if not pd.DatetimeIndex(data.timestamp).equals(expected):
        raise ValueError("Complete 175392-row Development calendar required; no source repair")
    result = buy_and_hold(data)
    if result.reconciliation["status"] != "passed":
        raise ArithmeticError("Independent reconciliation failed: "+json.dumps(result.reconciliation))
    print("Calculated real Development benchmark; exporting interactive report and PNGs", flush=True)
    config = dict(task="12D", kind="buy_and_hold_frictionless_diagnostic",
        dataset=str(DATASET_PATH), period_start=DEVELOPMENT.start.isoformat(),
        period_end_exclusive=DEVELOPMENT.end.isoformat(), initial_capital_usd=100000.,
        allocation=1., execution="buy_once_first_open", terminal="mark_last_close_no_sale",
        fees=0., slippage=0., funding="excluded_zero", leverage=False,
        accounting="spot-equivalent USD/BTC, assume USDT/USD parity")
    writer = RunWriter.create(ROOT/"reports/buy_and_hold", canonical_json(config))
    try:
        writer.write("metrics.json", canonical_json(result.metrics))
        writer.write("trade_ledger.csv", csv_bytes(result.trades))
        writer.write("reconciliation.json", canonical_json(result.reconciliation))
        writer.write("equity_history.csv.gz", gzip_bytes(csv_bytes(result.curve)))
        writer.write("report.html", render_buy_hold(result).encode("utf-8"))
        images, browser = export_pngs(writer.path/"report.html")
        for name,raw in images.items():
            writer.write(name, raw)
        writer.write("browser_verification.json", canonical_json(browser), scientific=False)
        source_after = DATASET_PATH.stat()
        source_fields = ("st_dev","st_ino","st_size","st_mtime_ns","st_ctime_ns")
        if any(getattr(source_before,k) != getattr(source_after,k) for k in source_fields):
            raise ValueError("Source metadata changed during benchmark")
        if frozen_hashes() != frozen or source_hashes(POLICY_FILES) != policy:
            raise ValueError("Frozen files or research access policy changed")
        elapsed = time.perf_counter()-started
        provenance = dict(generated_utc=datetime.now(timezone.utc).isoformat(),
            source_path=str(DATASET_PATH), source_metadata={k:str(getattr(source_before,k)) for k in source_fields},
            source_metadata_unchanged=True, source_file_full_hash_performed=False,
            source_provenance="Unauthenticated historical Binance USD-M API-derived local CSV; not Binance Vision checksum-qualified",
            loaded_development_values_sha256=hashlib.sha256(_canonical_bytes(data)).hexdigest(),
            input_rows=len(data), first_bar_open=data.timestamp.iloc[0].isoformat(),
            last_bar_open=data.timestamp.iloc[-1].isoformat(),
            oos_observations_accessed=False,
            oos_protection="Existing Task 12C loader: unbuffered timestamp-first read; stops after 2024-12-31T23:45 candle suffix, before next timestamp; synthetic sentinel regression tests",
            frozen_sha256=frozen, access_policy_sha256=policy,
            implementation_sha256=source_hashes((
                "src/quant_research/backtest/buy_and_hold.py",
                "src/quant_research/experiments/buy_hold_reporting.py",
                "scripts/backtest_btc_buy_hold.py")),
            dependencies={n:importlib.metadata.version(n) for n in ("numpy","pandas","plotly")},
            seconds_before_finalization=elapsed)
        writer.write("provenance.json", canonical_json(provenance), scientific=False)
        writer.finalize(dict(kind="buy_and_hold_development",status="completed",
            reconciliation="passed",input_rows=len(data),source_values_sha256=provenance["loaded_development_values_sha256"]))
        verify_run(writer.path, approved_root=ROOT/"reports/buy_and_hold")
    except BaseException as exc:
        if not (writer.path/"COMPLETED").exists():
            writer.fail("buy_hold_report",type(exc).__name__,"Benchmark/report generation failed; no trusted completion")
        raise
    print(json.dumps(dict(path=str(writer.path),metrics=result.metrics,
        reconciliation=result.reconciliation,seconds=time.perf_counter()-started),allow_nan=False))


if __name__ == "__main__":
    main()

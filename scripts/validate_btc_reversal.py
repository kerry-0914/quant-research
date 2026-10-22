"""One authorized 2025 test under the hash-locked protocol; no Final OOS prices."""

from datetime import datetime, timezone
import hashlib
from io import StringIO
import json
from pathlib import Path
import platform
import sys
from time import perf_counter

import numpy as np
import pandas as pd

import momentum_reliability_checkpoint as checkpoint
from research_btc_momentum_reliability import B, SEED, BLOCK_LENGTHS, bootstrap_ics, ic
from research_btc_momentum import DATASET_PATH, LOOKBACKS, HORIZONS
from quant_research.research.features import trailing_momentum
from quant_research.research.forward_returns import tradable_forward_return
from quant_research.research.periods import VALIDATION_OOS, get_validation_data

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "docs/research/btc_reversal_validation_protocol_v1.md"
EXPECTED_HASH = "9776d4d4d1014c6adcbdd359b9ec584e95596e9b0e31880c9da7c745fdd1c74b"


def verify_protocol(path: Path = PROTOCOL) -> str:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != EXPECTED_HASH:
        raise ValueError("Protocol hash mismatch; Validation access forbidden")
    return digest


def load_validation_only(path: Path) -> pd.DataFrame:
    """Consume timestamps separately; never request the Final OOS price suffix.

    Assumes the canonical CSV's timestamp-first, chronological format. Earlier
    period price text is discarded without numeric parsing. Only retained 2025
    rows reach pandas. At the upper boundary, stop immediately after timestamp.
    """
    with path.open(encoding="utf-8", newline="") as stream:
        header = stream.readline()
        if header.strip() != "timestamp,open,high,low,close,volume":
            raise ValueError("Expected canonical timestamp-first CSV header")
        lines = [header]
        previous = None
        while True:
            token = ""
            while True:
                character = stream.read(1)
                if character in ("", ","):
                    break
                if character in "\r\n":
                    raise ValueError("Malformed timestamp field")
                token += character
            if character == "":
                if token:
                    raise ValueError("Truncated CSV timestamp")
                break
            timestamp = pd.Timestamp(token.strip().strip('"'))
            if pd.isna(timestamp) or timestamp.tz is None or str(timestamp.tz) != "UTC":
                raise ValueError("Expected finite UTC timestamp")
            if previous is not None and timestamp <= previous:
                raise ValueError("CSV timestamps must strictly increase")
            if timestamp >= VALIDATION_OOS.end:
                break
            previous = timestamp
            suffix = stream.readline()
            if timestamp >= VALIDATION_OOS.start:
                lines.append(token + "," + suffix)
    data = pd.read_csv(StringIO("".join(lines)), float_precision="round_trip")
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True)
    return get_validation_data(data).reset_index(drop=True)


def prepare_validation(data: pd.DataFrame) -> dict:
    """Require the complete frozen calendar; no warmup, tail extension or repair."""
    data = get_validation_data(data).reset_index(drop=True)
    expected = pd.date_range(VALIDATION_OOS.start, VALIDATION_OOS.end,
                             freq="15min", inclusive="left")
    if len(data) != 35040 or not pd.DatetimeIndex(data.timestamp).equals(expected):
        raise ValueError("Invalid Validation calendar; expected exactly 35040 consecutive bars")
    if not np.isfinite(data.iloc[:, 1:].to_numpy(dtype=float)).all():
        raise ValueError("Non-finite canonical values")
    if not data[["open", "high", "low", "close"]].gt(0).all().all():
        raise ValueError("Validation prices must be positive")
    features = {n: trailing_momentum(data, n) for n in LOOKBACKS}
    targets = {h: tradable_forward_return(data, h) for h in HORIZONS}
    samples = {}
    for n in LOOKBACKS:
        for h in HORIZONS:
            sample = pd.DataFrame({"timestamp": data.timestamp, "momentum": features[n],
                                   "target": targets[h]}).dropna(subset=["momentum", "target"])
            if len(sample) != 35040-n-h or not sample.index.equals(data.index[n:-h]):
                raise ValueError("Unexpected missing pairs or alignment")
            if not np.isfinite(sample[["momentum", "target"]]).all().all():
                raise ValueError("Non-finite paired values")
            samples[n, h] = sample
    return samples


def classify(spearman: np.ndarray) -> tuple[int, str]:
    values = np.asarray(spearman, dtype=float)
    if values.shape != (25,) or not np.isfinite(values).all():
        raise ValueError("Classification requires 25 finite Spearman ICs")
    negative = int((values < 0).sum())
    return negative, ("Confirmed" if negative >= 20 else
                      "Mixed / Inconclusive" if negative >= 13 else "Failed")


def markdown(table: pd.DataFrame) -> str:
    def format_value(value):
        return f"{value:.12g}" if isinstance(value, float) else str(value)
    return "\n".join(["| " + " | ".join(table.columns) + " |",
                      "| " + " | ".join(["---"]*len(table.columns)) + " |"] +
                     ["| " + " | ".join(format_value(v) for v in row) + " |"
                      for row in table.itertuples(index=False, name=None)])


def main(output: Path) -> None:
    start = perf_counter()
    protocol_hash = verify_protocol()
    print(f"Protocol verified before Validation access: {protocol_hash}", file=sys.stderr, flush=True)
    if (LOOKBACKS, HORIZONS, BLOCK_LENGTHS, B, SEED) != (
            (4,8,16,32,96), (1,2,4,8,16), (16,64,256), 1000, 20261002):
        raise ValueError("Frozen configuration mismatch")
    output.mkdir(parents=True, exist_ok=True)
    data = load_validation_only(DATASET_PATH)
    samples = prepare_validation(data)
    table = pd.DataFrame([{"N": n, "H": h, **ic(sample),
                           "first_signal": sample.timestamp.iloc[0].isoformat(),
                           "last_signal": sample.timestamp.iloc[-1].isoformat(),
                           "latest_target_bar": data.timestamp.iloc[-1].isoformat()}
                          for (n,h),sample in samples.items()])
    if not np.isfinite(table[["pearson", "spearman"]]).all().all():
        raise ValueError("Undefined IC; no scientific classification")
    source_files = (*checkpoint.SOURCE_FILES, "scripts/validate_btc_reversal.py")
    config = {
        "protocol_sha256": protocol_hash,
        "period": [VALIDATION_OOS.start.isoformat(), VALIDATION_OOS.end.isoformat()],
        "dataset": str(DATASET_PATH), "rows": len(data),
        "data_sha256": hashlib.sha256(data.to_csv(index=False, float_format="%.17g",
                                                   lineterminator="\n").encode()).hexdigest(),
        "symbol": "BTCUSDT", "market": "Binance USD-M perpetual", "interval": "15m",
        "lookbacks": list(LOOKBACKS), "horizons": list(HORIZONS), "lengths": list(BLOCK_LENGTHS),
        "B": B, "seed": SEED, "percentiles": [0.5,0.025,0.975], "percentile_method": "linear",
        "bootstrap": "non-circular paired moving blocks; truncate final block; reset seed per setting",
        "pearson": "centered frequency weighted", "spearman": "exact per-resample average-tie ranks",
        "python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
        "sources": {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in source_files},
    }
    checkpoint.atomic_json(output/"configuration.json", config)
    table.to_csv(output/"ic_25.csv", index=False, float_format="%.17g")
    print(f"Validation integrity passed: {len(data)} bars; 25 paired samples. Starting frozen bootstrap.",
          file=sys.stderr, flush=True)
    results = checkpoint.run_settings(samples, config, output/"checkpoints", bootstrap_ics, ic)
    columns = ["pearson", "pearson_median", "pearson_p025", "pearson_p975",
               "spearman", "spearman_median", "spearman_p025", "spearman_p975"]
    boot = pd.DataFrame([dict(zip(["N","H","L"],r["key"]), **dict(zip(columns,r["statistics"]))) for r in results])
    boot.to_csv(output/"bootstrap_75.csv", index=False, float_format="%.17g")
    negative, classification = classify(table.spearman.to_numpy())
    secondary = []
    intervals = []
    for metric in ("spearman", "pearson"):
        values = table[metric]
        secondary.append(dict(metric=metric, negative=int(values.lt(0).sum()), zero=int(values.eq(0).sum()),
                              positive=int(values.gt(0).sum()), median=values.median(), minimum=values.min(), maximum=values.max()))
        for label,group in [("all",boot), *[(str(length),boot.loc[boot.L.eq(length)]) for length in BLOCK_LENGTHS]]:
            lo,hi=group[f"{metric}_p025"],group[f"{metric}_p975"]
            intervals.append(dict(metric=metric,L=label,below_zero=int(hi.lt(0).sum()),
                                  includes_zero=int((lo.le(0)&hi.ge(0)).sum()),above_zero=int(lo.gt(0).sum())))
    horizons = pd.DataFrame([dict(H=h, **{f"{m}_{stat}": int(table.loc[table.H.eq(h),m].lt(0).sum())
                                         if stat=="negative" else table.loc[table.H.eq(h),m].median()
                                         for m in ("spearman","pearson") for stat in ("negative","median")}) for h in HORIZONS])
    summary = dict(classification=classification,negative_spearman=negative,secondary=secondary,
                   horizon_summaries=horizons.to_dict("records"),interval_signs=intervals,
                   protocol_sha256=verify_protocol(),validation_bars=len(data),
                   first_bar=data.timestamp.iloc[0].isoformat(),last_bar=data.timestamp.iloc[-1].isoformat(),
                   analysis_wall_seconds=perf_counter()-start)
    if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest for name,digest in config["sources"].items()):
        raise ValueError("Source changed during execution")
    checkpoint.atomic_json(output/"summary.json", summary)
    meaning = {"Confirmed": "The broad negative rank association independently persisted in 2025 under the frozen directional replication rule.",
               "Mixed / Inconclusive": "Validation did not provide sufficiently broad replication, but retained a negative majority; the frozen result is inconclusive.",
               "Failed": "The exploratory Development relationship failed the frozen directional replication criterion."}[classification]
    report = f"""# 2025 Validation: {classification}

Primary: **{negative}/25 Spearman ICs strictly negative** at full precision.
Frozen thresholds: 20-25 Confirmed; 13-19 Mixed / Inconclusive; 0-12 Failed.
{meaning}

Protocol SHA-256 verified before access and after completion: `{protocol_hash}`.
The cells are dependent. This is directional breadth, not 25 independent tests,
a calibrated significance test or a global type-I-error guarantee.

## Secondary evidence (cannot change classification)

{markdown(pd.DataFrame(secondary))}

Horizon negative counts are out of five lookbacks; medians weight all five equally.

{markdown(horizons)}

## Full 25-cell surface and boundaries

Validation contains {len(data):,} exact 15-minute bars from {summary['first_bar']} through {summary['last_bar']}.
No Development warmup. The first N and final H rows are excluded; each cell has 35040-N-H pairs.
All latest target bars are 2025-12-31 23:45 UTC. No target uses a 2026 price.
The CSV reader stopped after reading the 2026 boundary timestamp, before requesting that row's price fields.

{markdown(table)}

## Descriptive bootstrap interval signs

B=1000, L=[16,64,256], seed=20261002. Existing validated non-circular paired
moving-block bootstrap, unchanged centered Pearson, exact resampled average-tie
Spearman; linear median/2.5th/97.5th percentiles. Zero inclusion is inclusive.
These marginal intervals are descriptive only and do not alter classification.
They are not simultaneous or multiplicity-adjusted; they are not a joint surface
bootstrap and do not guarantee coverage of long-range dependence/nonstationarity.

{markdown(pd.DataFrame(intervals))}

## Complete bootstrap surface

{markdown(boot)}

## History and interpretation boundaries

1. Original Development hypothesis: momentum continuation.
2. Development: continuation unsupported.
3. Exploratory Development finding: short-term reversal.
4. Development reliability: broad negative rank association.
5. Validation hypothesis and rules frozen under the hash above before access.
6. This run: first authorized independent 2025 test; no alternative variant.

Independent means held out from hypothesis selection, not stochastic independence
of adjacent years. No inference of profitable strategy, tradable alpha, economic
significance, optimal N/H, causality or future persistence. No favorable-cell
selection can rescue or strengthen the primary category. No new hypothesis test
is created from secondary diagnostics. Validation is now examined and cannot be
reused for retuning and called untouched validation.

Final OOS [2026-01-01,2026-07-01) remains untouched. No strategy, positions, PnL,
Sharpe, costs or trading rules were constructed. All displayed decimals are for
reporting; CSV files and checkpoint JSON retain full precision and all draws.
Configuration/data/source/dependency identities are in configuration.json;
stdout/stderr and wall-clock execution metadata are saved alongside this report.
"""
    (output/"VALIDATION_REPORT.md").write_text(report, encoding="utf-8")
    print(report, flush=True)


if __name__ == "__main__":
    # An explicit existing output path permits technical resume under identical identity.
    destination = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/".cache/btc_reversal_validation"/datetime.now(timezone.utc).strftime("run_%Y%m%dT%H%M%SZ")
    main(destination)

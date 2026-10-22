"""Disposable, single-writer checkpoints for the momentum reliability script.

Source identity includes this file (persistence/summary), the reliability script
(bootstrap/report), audit script (bounded loader), base research script (grid and
dataset identity), features/forward_returns (paired values), periods (boundaries),
and data/models (canonical validation). Unrelated files are not fingerprinted.
Incompatible caches are never overwritten: choose a different cache directory
or explicitly archive the old directory before rerunning.
"""

import hashlib
import json
import os
from pathlib import Path
import platform
import tempfile

import numpy as np
import pandas as pd

from quant_research.research.periods import DEVELOPMENT


SCHEMA = 1
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CACHE = ROOT / ".cache/momentum_reliability"
SOURCE_FILES = (
    "scripts/momentum_reliability_checkpoint.py",
    "scripts/research_btc_momentum_reliability.py",
    "scripts/audit_btc_momentum_research.py",
    "scripts/research_btc_momentum.py",
    "src/quant_research/research/features.py",
    "src/quant_research/research/forward_returns.py",
    "src/quant_research/research/periods.py",
    "src/quant_research/data/models.py",
)


def fingerprint(config: dict) -> str:
    return hashlib.sha256(json.dumps(config, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def configuration(data: pd.DataFrame, dataset: Path, lookbacks: tuple, horizons: tuple,
                  lengths: tuple, replications: int, seed: int) -> dict:
    """Hash only already-loaded Development values; never read the market CSV."""
    if data.empty or not (data.timestamp.ge(DEVELOPMENT.start)
                         & data.timestamp.lt(DEVELOPMENT.end)).all():
        raise ValueError("Checkpoint identity requires Development-only data")
    content = data.to_csv(index=False, float_format="%.17g", lineterminator="\n")
    return {
        "development": [DEVELOPMENT.start.isoformat(), DEVELOPMENT.end.isoformat()],
        "dataset": str(dataset.resolve()), "data_sha256": hashlib.sha256(content.encode()).hexdigest(),
        "rows": len(data), "dtypes": [str(dtype) for dtype in data.dtypes],
        "symbol": "BTCUSDT", "market": "Binance USD-M perpetual", "interval": "15m",
        "lookbacks": list(lookbacks), "horizons": list(horizons), "lengths": list(lengths),
        "B": replications, "seed": seed,
        "bootstrap": "paired non-circular moving blocks with replacement; truncate final block; reset default_rng per setting",
        "pearson": "frequency-weighted centered Pearson",
        "spearman": "Pearson of per-resample average-tie ranks, frequency weighted",
        "percentiles": [0.5, 0.025, 0.975], "percentile_method": "linear",
        "python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
        "sources": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCE_FILES},
    }


def atomic_json(path: Path, value: dict) -> None:
    """A failed or interrupted write cannot publish a completed setting."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".pending-", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(value, stream, sort_keys=True, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError("expected a JSON object")
        return value
    except (ValueError, OSError) as exc:
        raise ValueError(f"Malformed checkpoint {path}: {exc}") from exc


def validate_result(record: dict, key: tuple, identity: str, replications: int) -> None:
    try:
        if record["schema"] != SCHEMA or record["fingerprint"] != identity or record["key"] != list(key):
            raise ValueError("schema, fingerprint or setting key mismatch")
        draws = np.asarray(record["draws"], dtype=float)
        numbers = np.asarray(record["statistics"], dtype=float)
        if draws.shape != (replications, 2) or numbers.shape != (8,):
            raise ValueError("incomplete draws or statistics")
        if not np.isfinite(draws).all() or not np.isfinite(numbers).all():
            raise ValueError("non-finite values")
        percentiles = np.quantile(draws, [0.5, 0.025, 0.975], axis=0)
        if not np.array_equal(numbers[[1, 2, 3, 5, 6, 7]], percentiles.T.ravel()):
            raise ValueError("statistics disagree with draws")
        payload = {name: record[name] for name in ("draws", "statistics")}
        if record["checksum"] != fingerprint(payload):
            raise ValueError("result checksum mismatch")
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid checkpoint for {key}: {exc}") from exc


def run_settings(samples: dict, config: dict, cache: Path, bootstrap, original_ic) -> list[dict]:
    """Validate all saved settings before computing any; return in grid order.

    Progress goes to stderr so the scientific stdout report is identical on
    fresh and resumed runs. Only complete settings are committed. Single writer.
    """
    import sys

    keys = [(n, h, length) for n in config["lookbacks"] for h in config["horizons"]
            for length in config["lengths"]]
    identity = fingerprint(config)
    manifest = {"schema": SCHEMA, "fingerprint": identity, "configuration": config}
    cache.mkdir(parents=True, exist_ok=True)
    manifest_path = cache / "manifest.json"
    if manifest_path.exists():
        if read_json(manifest_path) != manifest:
            raise ValueError(f"Incompatible checkpoint manifest: {cache}. Use a new cache directory; old results preserved.")
    else:
        if list(cache.glob("*.json")):
            raise ValueError(f"Checkpoint files without manifest: {cache}")
        atomic_json(manifest_path, manifest)
    paths = {key: cache / f"N{key[0]}_H{key[1]}_L{key[2]}.json" for key in keys}
    unexpected = set(cache.glob("*.json")) - {manifest_path, *paths.values()}
    if unexpected:
        raise ValueError(f"Unexpected checkpoint files: {sorted(unexpected)}")
    completed = {}
    for key, path in paths.items():
        if path.exists():
            record = read_json(path)
            validate_result(record, key, identity, config["B"])
            completed[key] = record
    print(f"Bootstrap settings: total={len(keys)} valid={len(completed)} remaining={len(keys)-len(completed)}",
          file=sys.stderr, flush=True)
    results = []
    for position, key in enumerate(keys, 1):
        n, h, length = key
        if key in completed:
            record = completed[key]
            status = "reused checkpoint"
        else:
            sample = samples[n, h]
            original = original_ic(sample)
            draws = bootstrap(sample, length, replications=config["B"], seed=config["seed"])
            percentiles = np.quantile(draws, [0.5, 0.025, 0.975], axis=0)
            numbers = [original["pearson"], *percentiles[:, 0], original["spearman"], *percentiles[:, 1]]
            payload = {"draws": draws.tolist(), "statistics": [float(v) for v in numbers]}
            record = {"schema": SCHEMA, "fingerprint": identity, "key": list(key),
                      **payload, "checksum": fingerprint(payload)}
            validate_result(record, key, identity, config["B"])
            atomic_json(paths[key], record)
            status = "completed"
        results.append(record)
        print(f"[{position}/{len(keys)}] N={n} H={h} L={length} - {status}", file=sys.stderr, flush=True)
    return results

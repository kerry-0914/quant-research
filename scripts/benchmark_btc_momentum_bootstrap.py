"""Development-only, two-setting regression/benchmark; never run the full grid.

The frozen reference below preserves the pre-optimization arithmetic and RNG.
Run from the repository root with the project Python interpreter.
"""

import hashlib
import json
from pathlib import Path
import platform
import sys
from time import perf_counter
import tracemalloc

import numpy as np
import pandas as pd

import research_btc_momentum_reliability as research


def reference_indices(size: int, length: int, rng: np.random.Generator) -> np.ndarray:
    if not 1 <= length <= size:
        raise ValueError("block length must be between 1 and sample size")
    starts = rng.integers(0, size - length + 1, size=(size + length - 1) // length)
    return (starts[:, None] + np.arange(length)).ravel()[:size]


def reference_correlation(x: np.ndarray, y: np.ndarray, counts: np.ndarray) -> float:
    total = counts.sum()
    dx = x - np.sum(counts * x) / total
    dy = y - np.sum(counts * y) / total
    denominator = np.sqrt(np.sum(counts * dx * dx) * np.sum(counts * dy * dy))
    return float(np.sum(counts * dx * dy) / denominator) if denominator > 0 else float("nan")


def reference_ranks(codes: np.ndarray, counts: np.ndarray) -> np.ndarray:
    frequencies = np.bincount(codes, weights=counts)
    ranks = np.cumsum(frequencies) - (frequencies - 1) / 2
    return ranks[codes]


def reference_bootstrap(
    sample: pd.DataFrame, length: int, replications: int = 1000, seed: int = 20261002,
) -> np.ndarray:
    """Frozen pre-optimization bootstrap for numerical and timing comparison."""
    values = sample[["momentum", "target"]].to_numpy(dtype=float)
    if len(values) < 2 or not np.isfinite(values).all() or replications < 1:
        raise ValueError("Bootstrap requires finite paired data and positive replications.")
    x, y = values.T
    _, x_codes = np.unique(x, return_inverse=True)
    _, y_codes = np.unique(y, return_inverse=True)
    rng = np.random.default_rng(seed)
    draws = np.empty((replications, 2))
    for b in range(replications):
        indices = reference_indices(len(sample), length, rng)
        counts = np.bincount(indices, minlength=len(sample)).astype(float)
        draws[b, 0] = reference_correlation(x, y, counts)
        draws[b, 1] = reference_correlation(
            reference_ranks(x_codes, counts), reference_ranks(y_codes, counts), counts
        )
    if not np.isfinite(draws).all():
        raise ValueError("Undefined bootstrap IC encountered; no replications were discarded.")
    return draws


def main() -> None:
    output = Path(__file__).resolve().parents[1] / ".cache/momentum_optimization"
    output.mkdir(parents=True, exist_ok=True)
    data = research.load_development_only(research.DATASET_PATH)
    assert len(data) == 175392
    sample = research.prepare_samples(data)[4, 1]
    expected = {
        16: [[-0.02150312, -0.06122812], [-0.03616461, -0.06581975], [-0.00631353, -0.05604271]],
        64: [[-0.02149892, -0.06122314], [-0.03312371, -0.06569712], [-0.00805532, -0.05662324]],
    }
    report = dict(python=sys.version, platform=platform.platform(), numpy=np.__version__,
                  pandas=pd.__version__, B=research.B, seed=research.SEED,
                  grid=[research.LOOKBACKS, research.HORIZONS], block_lengths=research.BLOCK_LENGTHS,
                  development_rows=len(data), paired_rows=len(sample),
                  development_sha256=hashlib.sha256(
                      pd.util.hash_pandas_object(data, index=True).values.tobytes()).hexdigest(),
                  source_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in (Path(__file__), Path(research.__file__))}, settings=[])
    for length in (16, 64):
        print(f"N=4 H=1 L={length}: old implementation, B={research.B}", flush=True)
        start = perf_counter()
        old = reference_bootstrap(sample, length)
        old_seconds = perf_counter() - start
        print(f"Old: {old_seconds:.3f}s; optimized implementation next", flush=True)
        start = perf_counter()
        new = research.bootstrap_ics(sample, length)
        new_seconds = perf_counter() - start
        np.testing.assert_allclose(new, old, atol=1e-12, rtol=0)
        old_q = np.quantile(old, [0.5, 0.025, 0.975], axis=0)
        new_q = np.quantile(new, [0.5, 0.025, 0.975], axis=0)
        np.testing.assert_allclose(new_q, old_q, atol=1e-12, rtol=0)
        np.testing.assert_allclose(new_q, expected[length], atol=5e-9, rtol=0)
        old_rng = np.random.default_rng(research.SEED)
        new_rng = np.random.default_rng(research.SEED)
        for _ in range(research.B):
            np.testing.assert_array_equal(reference_indices(len(sample), length, old_rng),
                                          research.moving_block_indices(len(sample), length, new_rng))
        entry = dict(N=4, H=1, L=length, old_seconds=old_seconds, optimized_seconds=new_seconds,
                     speedup=old_seconds/new_seconds, rng_indices_identical=True,
                     max_draw_abs_difference=np.max(np.abs(new-old), axis=0).tolist(),
                     max_percentile_abs_difference=np.max(np.abs(new_q-old_q), axis=0).tolist(),
                     old_percentiles=old_q.tolist(), optimized_percentiles=new_q.tolist())
        np.savez(output / f"N4_H1_L{length}.npz", old=old, optimized=new)
        report["settings"].append(entry)
        (output / "benchmark.json").write_text(json.dumps(report, indent=2))
        print(json.dumps(entry), flush=True)
    # Separate memory probes: keep tracing overhead out of the wall-time benchmark.
    for name, function in (("old", reference_bootstrap), ("optimized", research.bootstrap_ics)):
        print(f"Separate B=1000 L=64 allocation probe: {name}", flush=True)
        tracemalloc.start()
        function(sample, 64)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        report[f"{name}_peak_traced_bytes"] = peak
        (output / "benchmark.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if "peak" in k}), flush=True)


if __name__ == "__main__":
    main()

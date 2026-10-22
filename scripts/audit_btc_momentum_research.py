"""Independent Development-only correctness audit; no production changes."""

from io import StringIO
from math import fsum, isfinite, sqrt
from pathlib import Path
from random import Random

import pandas as pd

import research_btc_momentum as experiment
from quant_research.data.models import validate_ohlcv
from quant_research.research.features import trailing_momentum
from quant_research.research.forward_returns import tradable_forward_return
from quant_research.research.periods import DEVELOPMENT, get_development_data


PAIRS = ((4, 1), (16, 8), (96, 16))
TOLERANCE = 1e-12
SEED = 20261002


def explicit_values(data: pd.DataFrame, n: int, h: int) -> tuple[pd.Series, pd.Series]:
    """Independent positional loops, without shifts or production helpers."""
    opens, closes = data["open"].tolist(), data["close"].tolist()
    positions = range(n, len(data) - h)
    feature = [closes[t] / closes[t - n] - 1 for t in positions]
    target = [closes[t + h] / opens[t + 1] - 1 for t in positions]
    index = data.index[n:len(data) - h]
    return pd.Series(feature, index=index), pd.Series(target, index=index)


def average_ranks(values: list[float]) -> list[float]:
    """Independent stable sort and explicit tie groups; no pandas rank calls."""
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.0] * len(values)
    start = 0
    while start < len(order):
        end = start + 1
        while end < len(order) and values[order[end]] == values[order[start]]:
            end += 1
        rank = (start + 1 + end) / 2
        for i in order[start:end]:
            ranks[i] = rank
        start = end
    return ranks


def covariance_correlation(x: list[float], y: list[float]) -> float:
    """Independent centered sums using math.fsum, without pandas corr."""
    if len(x) != len(y) or len(x) < 2:
        return float("nan")
    mx, my = fsum(x) / len(x), fsum(y) / len(y)
    dx, dy = [v - mx for v in x], [v - my for v in y]
    denominator = sqrt(fsum(v * v for v in dx) * fsum(v * v for v in dy))
    return fsum(a * b for a, b in zip(dx, dy)) / denominator if denominator else float("nan")


def reference_spearman(x: pd.Series, y: pd.Series) -> float:
    return covariance_correlation(average_ranks(x.tolist()), average_ranks(y.tolist()))


def comparison(expected: pd.Series, actual: pd.Series) -> tuple[float, int]:
    """Compare positionally; index agreement is checked separately by the caller."""
    if len(expected) != len(actual):
        return float("inf"), max(len(expected), len(actual))
    differences = [abs(float(a) - float(b)) for a, b in zip(expected, actual)]
    mismatches = sum(not isfinite(d) or d > TOLERANCE for d in differences)
    maximum = max(differences, default=0.0) if all(map(isfinite, differences)) else float("inf")
    return maximum, mismatches


def load_development_only(path: Path) -> pd.DataFrame:
    """Read this canonical chronological CSV without parsing any OOS prices.

    Inspect the leading timestamp before retaining a row. Stop at the exclusive
    end; only Development text reaches pandas numeric parsing. No storage API
    supports bounded loading yet, so this audit uses a local in-memory buffer.
    """
    with path.open(encoding="utf-8", newline="") as stream:
        lines = [next(stream)]
        for line in stream:
            timestamp = pd.Timestamp(line.partition(",")[0].strip().strip('"'))
            if timestamp >= DEVELOPMENT.end:
                break
            if timestamp >= DEVELOPMENT.start:
                lines.append(line)
    data = pd.read_csv(StringIO("".join(lines)), float_precision="round_trip")
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True)
    return get_development_data(validate_ohlcv(data))


def main() -> int:
    results: dict[str, bool] = {}

    def check(name: str, passed: bool) -> None:
        results[name] = results.get(name, True) and bool(passed)
        print(f"{name}: {'PASS' if passed else 'FAIL'}", flush=True)

    data = load_development_only(experiment.DATASET_PATH)
    times = data["timestamp"]
    expected = pd.date_range(DEVELOPMENT.start, DEVELOPMENT.end, freq="15min", inclusive="left")
    spacing = times.diff().dropna()
    print(f"Dataset: {experiment.DATASET_PATH}\nTolerance: {TOLERANCE}; shuffle seed: {SEED}")
    print(f"Development rows={len(data)} expected={len(expected)} first={times.iloc[0]} last={times.iloc[-1]}")
    print(f"Strictly increasing={spacing.gt(pd.Timedelta(0)).all()} unique={times.is_unique}")
    print(f"Exact 15m={spacing.eq(pd.Timedelta(minutes=15)).all()} missing={len(expected.difference(pd.DatetimeIndex(times)))}")
    check("Dataset integrity", len(data) == len(expected) and times.tolist() == expected.tolist())
    check("Canonical validation", validate_ohlcv(data).equals(data))
    # Establish all independent expected arrays before invoking production code.
    references = {(n, h): explicit_values(data, n, h) for n, h in PAIRS}
    # Run the actual pipeline on Development alone, never on OOS prices.
    _, report, quantiles, _ = experiment.research_tables(data)
    features = {n: trailing_momentum(data, n) for n in experiment.LOOKBACKS}
    targets = {h: tradable_forward_return(data, h) for h in experiment.HORIZONS}

    print("\nOBSERVATION COUNTS\nN H expected actual difference status")
    counts_ok = True
    for n in experiment.LOOKBACKS:
        for h in experiment.HORIZONS:
            want = len(data) - n - h
            actual = int((features[n].notna() & targets[h].notna()).sum())
            reported = int(report.loc[report.N.eq(n) & report.H.eq(h), "n_obs"].iloc[0])
            passed = want == actual == reported
            counts_ok &= passed
            print(n, h, want, actual, actual - want, "PASS" if passed else "FAIL")
    check("Observation counts", counts_ok)

    for n, h in PAIRS:
        x, y = references[n, h]
        fx, fy = features[n].iloc[n:len(data)-h], targets[h].iloc[n:len(data)-h]
        print(f"\nINDEPENDENT VALUES N={n} H={h} compared={len(x)}")
        for name, wanted, actual in (("Independent feature calculation", x, fx), ("Independent forward-return calculation", y, fy)):
            maximum, mismatches = comparison(wanted, actual)
            print(f"{name}: max_absolute_difference={maximum:.16g} mismatches={mismatches}")
            check(name, mismatches == 0 and wanted.index.equals(actual.index))
        aligned = x.index.equals(y.index) and len(x) == len(y) and not x.isna().any() and not y.isna().any()
        check("Paired index alignment", aligned)
        row = report.loc[report.N.eq(n) & report.H.eq(h)].iloc[0]
        pearson = x.corr(y, method="pearson")
        independent_rank = reference_spearman(x, y)
        print(f"Pearson experiment={row.pearson:.12g} pandas={pearson:.12g} difference={abs(row.pearson-pearson):.12g}")
        check("Pearson cross-check", abs(row.pearson-pearson) <= TOLERANCE)
        print(f"Spearman experiment={row.spearman:.12g} independent_sort_covariance={independent_rank:.12g} difference={abs(row.spearman-independent_rank):.12g}")
        check("Independent Spearman cross-check", abs(row.spearman-independent_rank) <= TOLERANCE)
        try:
            pandas_rank = x.corr(y, method="spearman")
        except ImportError as exc:
            print(f"Requested pandas Spearman reference UNAVAILABLE: {exc}")
            check("Pandas Spearman reference", False)
        else:
            print(f"Pandas Spearman={pandas_rank:.12g} difference={abs(row.spearman-pandas_rank):.12g}")
            check("Pandas Spearman reference", abs(row.spearman-pandas_rank) <= TOLERANCE)

        buckets = pd.qcut(x, 5, labels=False, duplicates="raise")
        production = quantiles.loc[quantiles.N.eq(n) & quantiles.H.eq(h)].iloc[0]
        print("Q count min_momentum median_momentum max_momentum mean_momentum mean_forward_return")
        assigned, previous_max, quantile_ok = 0, -float("inf"), True
        for q in range(5):
            xs, ys = x.loc[buckets.eq(q)], y.loc[buckets.eq(q)]
            print(q+1, len(xs), xs.min(), xs.median(), xs.max(), xs.mean(), ys.mean())
            quantile_ok &= len(xs) > 0 and xs.min() >= previous_max
            quantile_ok &= len(xs) == production[f"Q{q+1}_n"] and abs(ys.mean()-production[f"Q{q+1}_mean"]) <= TOLERANCE
            previous_max = xs.max()
            assigned += len(xs)
        memberships = pd.concat([buckets.eq(q) for q in range(5)], axis=1).sum(axis=1)
        check("Quantile assignment", quantile_ok and assigned == len(x) and memberships.eq(1).all() and production.unassigned == 0)

        shuffled_values = y.tolist()
        Random(SEED).shuffle(shuffled_values)
        shuffled = pd.Series(shuffled_values, index=x.index)
        print(f"PLACEBO seed={SEED} original_P={pearson:.12g} shuffled_P={x.corr(shuffled):.12g} original_S={independent_rank:.12g} shuffled_S={reference_spearman(x, shuffled):.12g}")

    print("\nREAL-BAR SPOT CHECKS (timestamps are bar OPEN times)")
    for n, h in ((4, 1), (96, 16)):
        positions = [int(times[times.eq(pd.Timestamp(date, tz="UTC"))].index[0]) for date in ("2020-06-01 12:00", "2022-06-01 12:00", "2024-06-01 12:00")]
        positions.append(len(data)-h-1)
        for t in positions:
            positions_used = [t-n, t, t+1, t+h]
            raw = data.iloc[positions_used].copy()
            raw.insert(0, "role", ["t-N", "t", "t+1", "t+H"])
            print(f"N={n} H={h} signal_position={t} signal_timestamp={times.iloc[t]}")
            print(raw.to_string(index=True))
            m = data.close.iloc[t] / data.close.iloc[t-n] - 1
            r = data.close.iloc[t+h] / data.open.iloc[t+1] - 1
            print(f"momentum independent={m:.16g} existing={features[n].iloc[t]:.16g} abs_diff={abs(m-features[n].iloc[t]):.16g}")
            print(f"forward independent={r:.16g} existing={targets[h].iloc[t]:.16g} abs_diff={abs(r-targets[h].iloc[t]):.16g}")

    print("\nBOUNDARY AUDIT: H latest_signal execution_open target_bar_open exclusive_end")
    for h in experiment.HORIZONS:
        t = len(data)-h-1
        passed = targets[h].iloc[-h:].isna().all() and targets[h].last_valid_index() == data.index[t]
        passed &= t+h == len(data)-1 and times.iloc[t+h] < DEVELOPMENT.end
        print(h, times.iloc[t], times.iloc[t+1], times.iloc[t+h], DEVELOPMENT.end)
        check("Development boundary safety", passed)

    # Relabel rows to detect accidental assumptions about integer index labels.
    relabeled = data.copy()
    relabeled.index = pd.Index(range(100, 100+3*len(data), 3))
    n, h = 16, 8
    x, y = references[n, h]
    check("Non-default index invariance", comparison(x, trailing_momentum(relabeled, n).iloc[n:-h])[1] == 0 and comparison(y, tradable_forward_return(relabeled, h).iloc[n:-h])[1] == 0)

    scaled = data.copy()
    scaled.loc[:, ["open", "high", "low", "close"]] *= 10.0
    sx, sy = explicit_values(scaled, n, h)
    scale_m, scale_r = comparison(x, sx), comparison(y, sy)
    scale_p = abs(covariance_correlation(x.tolist(), y.tolist()) - covariance_correlation(sx.tolist(), sy.tolist()))
    scale_s = abs(reference_spearman(x, y) - reference_spearman(sx, sy))
    print(f"\nSCALE x10: momentum_max={scale_m[0]:.16g} return_max={scale_r[0]:.16g} Pearson_diff={scale_p:.16g} Spearman_diff={scale_s:.16g}")
    for label, before, after in (("momentum", x, sx), ("forward_return", y, sy)):
        before_ranks = average_ranks(before.tolist())
        after_ranks = average_ranks(after.tolist())
        changed = [i for i, (a, b) in enumerate(zip(before_ranks, after_ranks)) if a != b]
        print(f"SCALE rank diagnostic {label}: changed_rank_count={len(changed)} unique_before={before.nunique()} unique_after={after.nunique()}")
        for i in changed[:3]:
            print(f"  signal_index={before.index[i]} value_before={before.iloc[i]:.17g} value_after={after.iloc[i]:.17g} rank_before={before_ranks[i]} rank_after={after_ranks[i]}")
    check("Price-scale invariance", scale_m[1] == scale_r[1] == 0 and scale_p <= TOLERANCE and scale_s <= TOLERANCE)
    check("Scaled primitive agreement", comparison(sx, trailing_momentum(scaled, n).iloc[n:-h])[1] == 0 and comparison(sy, tradable_forward_return(scaled, h).iloc[n:-h])[1] == 0)

    t = len(data)//2
    future, past = data.copy(), data.copy()
    columns = ["open", "high", "low", "close"]
    factors = pd.Series([100.0 + i for i in range(len(data)-t-1)], index=data.index[t+1:])
    future.loc[data.index[t+1:], columns] = future.loc[data.index[t+1:], columns].mul(factors, axis=0)
    past.loc[data.index[:t-n], columns] *= 1000.0
    baseline = features[n].iloc[t]
    after_future = trailing_momentum(future, n).iloc[t]
    after_past = trailing_momentum(past, n).iloc[t]
    changed_target = tradable_forward_return(future, h).iloc[t]
    print(f"MUTATION t={t} time={times.iloc[t]} momentum={baseline:.16g} after_future={after_future:.16g} after_past={after_past:.16g} target_before={targets[h].iloc[t]:.16g} target_after={changed_target:.16g}")
    check("Temporal leakage invariance", abs(baseline-after_future) <= TOLERANCE and abs(baseline-after_past) <= TOLERANCE and abs(changed_target-targets[h].iloc[t]) > TOLERANCE)

    print("\nFINAL AUDIT CHECKLIST")
    for name, passed in results.items():
        print(f"{name}: {'PASS' if passed else 'FAIL'}")
    print("Shuffled-label placebo: descriptive only; no threshold or significance claim.")
    print("No production changes, data writes, OOS price analysis, or parameter selection.")
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())

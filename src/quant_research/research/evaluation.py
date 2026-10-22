"""Research-only forward labels and retrospective diagnostics, never strategy input.

Summary/qcut definitions adapted from scripts/research_btc_momentum.py;
global-bin group conditioning follows scripts/research_btc_alpha_diagnostics.py
and the unchanged distribution_diagnostics.distribution_pair.
"""
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import numpy as np
import pandas as pd

from quant_research.alphas.base import AlphaSpec, SignalFrame, numeric, positive_int, utc
from quant_research.data.access import DatasetSpec, ValidatedBars, validate_bars
from .forward_returns import tradable_forward_return
from .distribution_diagnostics import distribution_pair


TARGET_COLUMNS = ("signal_id", "entry_at", "exit_at", "target_value", "status", "target_id", "H")


@dataclass(frozen=True, init=False)
class TargetFrame:
    source_identity: str
    dataset_spec: DatasetSpec
    signal_spec: AlphaSpec
    target_id: str
    horizon_base_bars: int
    schema_version: int
    _frame: pd.DataFrame

    def __init__(self, frame: pd.DataFrame, signals: SignalFrame, target_id: str,
                 horizon_base_bars: int, schema_version: int = 1):
        if not isinstance(signals, SignalFrame):
            raise ValueError("SignalFrame required")
        positive_int(horizon_base_bars, "H")
        if not isinstance(target_id, str) or not target_id or type(schema_version) is not int or schema_version != 1:
            raise ValueError("Target identity/version required")
        if not isinstance(frame, pd.DataFrame) or tuple(frame.columns) != TARGET_COLUMNS:
            raise ValueError("Exact TargetFrame columns required")
        data = frame.copy(deep=True).reset_index(drop=True)
        signal_data = signals.frame
        if data.signal_id.tolist() != signal_data.signal_id.tolist() or not data.signal_id.is_unique:
            raise ValueError("Targets must match exact ordered signal IDs")
        for name in ("entry_at", "exit_at"):
            if not isinstance(data[name].dtype, pd.DatetimeTZDtype) or str(data[name].dt.tz) != "UTC" or data[name].isna().any():
                raise ValueError("UTC target timestamps required")
        if not data.entry_at.equals(signal_data.available_at.rename("entry_at")):
            raise ValueError("Target entry must be signal availability")
        if not data.exit_at.equals((data.entry_at + pd.Timedelta(minutes=15*horizon_base_bars)).rename("exit_at")):
            raise ValueError("Target exit must be H base bars after entry")
        if not data.target_id.eq(target_id).all() or any(type(x) is not int or x != horizon_base_bars for x in data.H.tolist()):
            raise ValueError("Target identity/horizon mismatch")
        values = numeric(data.target_value, "target_value", missing=True)
        supported = data.entry_at.lt(signals.dataset_spec.end_exclusive) & data.exit_at.le(signals.dataset_spec.end_exclusive)
        expected = np.where(supported, "valid", "unsupported_tail")
        if not np.array_equal(data.status.to_numpy(), expected):
            raise ValueError("Unsupported target tails must be explicitly unavailable")
        if not np.isfinite(values[supported]).all() or not np.isnan(values[~supported]).all():
            raise ValueError("Invalid target values/status")
        data["target_value"] = values
        for key, value in dict(source_identity=signals.source_identity, dataset_spec=signals.dataset_spec,
                               signal_spec=signals.spec, target_id=target_id, horizon_base_bars=horizon_base_bars,
                               schema_version=schema_version, _frame=data).items():
            object.__setattr__(self, key, value)

    @property
    def frame(self) -> pd.DataFrame:
        return self._frame.copy(deep=True)

    @property
    def instrument(self) -> str:
        return self.dataset_spec.instrument

    @property
    def base_minutes(self) -> int:
        return self.dataset_spec.base_minutes

    @property
    def signal_minutes(self) -> int:
        return self.signal_spec.signal_minutes


@runtime_checkable
class ForwardTarget(Protocol):
    @property
    def target_id(self) -> str: ...
    @property
    def horizon_base_bars(self) -> int: ...
    def compute(self, base: ValidatedBars, signals: SignalFrame) -> TargetFrame: ...


@dataclass(frozen=True)
class NextOpenCloseTarget:
    H: int

    def __post_init__(self) -> None:
        positive_int(self.H, "H")

    @property
    def target_id(self) -> str:
        return "next_open_close"

    @property
    def horizon_base_bars(self) -> int:
        return self.H

    def compute(self, base: ValidatedBars, signals: SignalFrame) -> TargetFrame:
        if not isinstance(base, ValidatedBars) or base.interval_minutes != 15 or not isinstance(signals, SignalFrame):
            raise ValueError("Complete 15-minute base and SignalFrame required")
        if base.spec != signals.dataset_spec or base.source_identity != signals.source_identity:
            raise ValueError("Instrument/source request and identity must match")
        bars = validate_bars(base.frame, base.spec).frame
        s = signals.frame
        # Reuse the unchanged 15m primitive; map each coarse close to its LAST
        # completed constituent, not to a coarse-grid H shift.
        returns = tradable_forward_return(bars, self.H)
        prior = s.available_at - pd.Timedelta(minutes=15)
        positions = pd.Index(bars.timestamp).get_indexer(prior)
        if (positions < 0).any():
            raise ValueError("Signal completion not supported by supplied base")
        values = returns.iloc[positions].to_numpy(dtype=float)
        entry = s.available_at
        exit_at = entry + pd.Timedelta(minutes=15*self.H)
        supported = entry.lt(base.spec.end_exclusive) & exit_at.le(base.spec.end_exclusive)
        frame = pd.DataFrame(dict(signal_id=s.signal_id, entry_at=entry, exit_at=exit_at,
                                   target_value=values, status=np.where(supported, "valid", "unsupported_tail"),
                                   target_id=self.target_id, H=self.H))
        return TargetFrame(frame, signals, self.target_id, self.H)


@dataclass(frozen=True)
class Regime:
    """Caller-predeclared retrospective interval; no automatic outcome selection."""
    name: str
    start_inclusive: pd.Timestamp
    end_exclusive: pd.Timestamp

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name or self.name == "full":
            raise ValueError("Regime name required")
        utc(self.start_inclusive)
        utc(self.end_exclusive)
        if self.start_inclusive >= self.end_exclusive:
            raise ValueError("Regime must be nonempty")


@dataclass(frozen=True, init=False)
class EvaluationResult:
    schema_version: int
    instrument: str
    base_minutes: int
    signal_minutes: int
    source_identity: str
    target_id: str
    horizon_base_bars: int
    _pairs: pd.DataFrame
    _diagnostics: pd.DataFrame

    def __init__(self, signals: SignalFrame, targets: TargetFrame,
                 pairs: pd.DataFrame, diagnostics: pd.DataFrame):
        for key, value in dict(schema_version=1, instrument=signals.instrument,
                               base_minutes=signals.base_minutes, signal_minutes=signals.spec.signal_minutes,
                               source_identity=signals.source_identity, target_id=targets.target_id,
                               horizon_base_bars=targets.horizon_base_bars,
                               _pairs=pairs.copy(deep=True), _diagnostics=diagnostics.copy(deep=True)).items():
            object.__setattr__(self, key, value)

    @property
    def pairs(self) -> pd.DataFrame:
        return self._pairs.copy(deep=True)

    @property
    def diagnostics(self) -> pd.DataFrame:
        return self._diagnostics.copy(deep=True)


def _summary(pairs: pd.DataFrame) -> dict:
    x, y = pairs.alpha, pairs.target
    enough = len(pairs) >= 2
    available = enough and x.nunique() > 1 and y.nunique() > 1
    directional = x.ne(0) & y.ne(0)
    return dict(n_obs=len(pairs), pearson=x.corr(y) if available else np.nan,
                spearman=x.rank(method="average").corr(y.rank(method="average")) if available else np.nan,
                correlation_status="available" if available else "unavailable: fewer than 2 pairs" if not enough else "unavailable: constant paired column",
                mean_positive=y.loc[x.gt(0)].mean(), mean_negative=y.loc[x.lt(0)].mean(),
                n_directional=int(directional.sum()),
                hit_rate=(x.loc[directional].gt(0) == y.loc[directional].gt(0)).mean() if directional.any() else np.nan)


def evaluate(signals: SignalFrame, targets: TargetFrame, groups: tuple[Regime, ...] = ()) -> EvaluationResult:
    """Full/annual/predeclared-regime diagnostics; quintiles fixed on ALL pairs.

    Decimal means/correlations, explicitly named bps distributions. Annual
    assignment uses signal-bar open. Crossing-year targets are retained/countable.
    Empty and unavailable calendar years remain present. No inference executes.
    """
    if not isinstance(signals, SignalFrame) or not isinstance(targets, TargetFrame):
        raise ValueError("SignalFrame and research-only TargetFrame required")
    if signals.source_identity != targets.source_identity or signals.dataset_spec != targets.dataset_spec or signals.spec != targets.signal_spec:
        raise ValueError("Source/instrument/alpha metadata mismatch")
    # Revalidate copies, including timing/identity checks against current signals.
    t = TargetFrame(targets.frame, signals, targets.target_id, targets.horizon_base_bars).frame
    s = SignalFrame(signals.frame, signals.spec, signals.dataset_spec, signals.source_identity).frame
    joined = s.merge(t, on="signal_id", suffixes=("_signal", "_target"), validate="one_to_one", sort=False)
    valid = joined.status_signal.eq("valid") & joined.status_target.eq("valid")
    pairs = joined.loc[valid, ["signal_id", "signal_bar_open", "available_at", "entry_at", "exit_at", "value", "target_value"]].rename(
        columns={"signal_bar_open": "timestamp", "value": "alpha", "target_value": "target"})
    pairs = pairs.reset_index(drop=True)
    bins = pd.Series(np.nan, index=pairs.index, name="quantile")
    qstatus = "unavailable: fewer than 5 pairs"
    if len(pairs) >= 5:
        try:
            bins = pd.qcut(pairs.alpha, q=5, labels=False, duplicates="raise").rename("quantile")
            qstatus = "available"
        except ValueError:
            qstatus = "unavailable: duplicate quantile edges"
    pairs["quantile"] = bins
    if not isinstance(groups, tuple) or not all(isinstance(g, Regime) for g in groups):
        raise ValueError("Groups must be a tuple of predeclared Regime objects")
    ordered = sorted(groups, key=lambda g: g.start_inclusive)
    if len({g.name for g in groups}) != len(groups):
        raise ValueError("Unique regime names required")
    if any(a.end_exclusive > b.start_inclusive for a, b in zip(ordered, ordered[1:])):
        raise ValueError("Regimes must not overlap")
    start, end = signals.dataset_spec.start_inclusive, signals.dataset_spec.end_exclusive
    if any(g.start_inclusive < start or g.end_exclusive > end for g in groups):
        raise ValueError("Regimes must lie inside source period")
    selectors = [("full", "full", start, end)]
    for year in range(start.year, (end-pd.Timedelta(nanoseconds=1)).year+1):
        selectors.append(("annual", str(year), pd.Timestamp(year=year, month=1, day=1, tz="UTC"),
                          pd.Timestamp(year=year+1, month=1, day=1, tz="UTC")))
    selectors.extend(("regime", g.name, g.start_inclusive, g.end_exclusive) for g in groups)
    rows = []
    for kind, name, lo, hi in selectors:
        raw = joined.loc[joined.signal_bar_open.ge(lo) & joined.signal_bar_open.lt(hi)]
        sample = pairs.loc[pairs.timestamp.ge(lo) & pairs.timestamp.lt(hi)]
        row = dict(group_kind=kind, group=name, n_signals=len(raw),
                   n_warmup=int(raw.status_signal.eq("warmup").sum()),
                   n_unavailable_signal=int(raw.status_signal.eq("unavailable").sum()),
                   n_unsupported_tail=int(raw.status_target.eq("unsupported_tail").sum()),
                   n_unpaired=len(raw)-len(sample),
                   n_cross_year_targets=int((sample.timestamp.dt.year != sample.exit_at.dt.year).sum()),
                   quantile_status=qstatus, quantile_scope="full paired sample, retrospective",
                   **_summary(sample))
        for q in range(1, 6):
            values = sample.loc[sample["quantile"].eq(q-1), "target"]
            row[f"Q{q}_n"], row[f"Q{q}_mean"] = len(values), values.mean()
        row.update(distribution_pair(sample[["alpha", "target"]], sample["quantile"]))
        rows.append(row)
    return EvaluationResult(signals, targets, pairs, pd.DataFrame(rows))

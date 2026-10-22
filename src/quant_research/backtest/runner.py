"""Causal 15m clock and provenance bridge to the unchanged SyntheticEngine.

No data IO or research labels. Reference movement and shadow checks are audits;
sizing, fill prices, cash, basis, realized PnL and funding belong to the engine.
"""
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json

import numpy as np
import pandas as pd

from quant_research.alphas.base import SignalFrame, SignalObservation, finite_number, minutes, utc
from quant_research.data.access import ValidatedBars, validate_bars
from quant_research.strategies.base import AccountView, CompletedBaseBar, Strategy, StrategyContext, StrategyDecision
from .execution import FillModel, TargetDecision
from .ledger import Account, FundingEvent, LedgerRow, SyntheticEngine


def funding_events_sha256(events: tuple[FundingEvent, ...]) -> str:
    """Canonical identity of an explicit event schedule; never reads a source."""
    if not isinstance(events, tuple) or not all(isinstance(e, FundingEvent) for e in events):
        raise ValueError("Immutable FundingEvent schedule required")
    rows = [(e.event_id, pd.Timestamp(e.timestamp).isoformat(), format(e.cash_per_signed_btc, ".17g")) for e in events]
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class FundingManifest:
    """Application-supplied attestation; not a file loader or self-authorizing config."""
    period_start: pd.Timestamp
    period_end: pd.Timestamp
    event_count: int
    events_sha256: str
    approval_reference: str
    instrument: str = "BTCUSDT"
    schema_version: int = 1

    def __post_init__(self) -> None:
        utc(self.period_start)
        utc(self.period_end)
        if self.period_start >= self.period_end or self.instrument != "BTCUSDT":
            raise ValueError("Invalid funding coverage/instrument")
        if type(self.event_count) is not int or self.event_count < 0:
            raise ValueError("Nonnegative funding event count required")
        if not isinstance(self.events_sha256, str) or len(self.events_sha256) != 64 or any(c not in "0123456789abcdef" for c in self.events_sha256):
            raise ValueError("Funding SHA-256 required")
        if not isinstance(self.approval_reference, str) or not self.approval_reference.strip():
            raise ValueError("Independent funding approval reference required")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("Unsupported funding schema")


@dataclass(frozen=True)
class BacktestSpec:
    initial_equity: float
    fee_rate: float
    slippage_bps: float
    signal_minutes: int = 15
    rebalance_minutes: int = 15
    instrument: str = "BTCUSDT"
    base_minutes: int = 15
    funding_mode: str = "excluded"
    terminal_policy: str = "flatten_last_open"
    fill_policy: str = "full"
    synthetic_fractions: tuple[float, ...] = ()
    risk_policy: str = "halt_on_nonpositive_mark"
    funding_manifest: FundingManifest | None = None
    schema_version: int = 1

    def __post_init__(self) -> None:
        for name in ("initial_equity", "fee_rate", "slippage_bps"):
            finite_number(getattr(self, name), name)
        if self.initial_equity <= 0 or self.fee_rate < 0 or not 0 <= self.slippage_bps < 10000:
            raise ValueError("Invalid capital/cost assumptions")
        minutes(self.signal_minutes)
        minutes(self.rebalance_minutes)
        if self.instrument != "BTCUSDT" or type(self.base_minutes) is not int or self.base_minutes != 15:
            raise ValueError("Only BTCUSDT and 15-minute execution supported")
        if self.funding_mode not in ("excluded", "provided") or self.terminal_policy != "flatten_last_open" or self.risk_policy != "halt_on_nonpositive_mark":
            raise ValueError("Unsupported funding/terminal/risk policy")
        if self.fill_policy not in ("full", "synthetic_fractions") or not isinstance(self.synthetic_fractions, tuple):
            raise ValueError("Explicit full or immutable synthetic fill schedule required")
        if self.fill_policy == "full" and self.synthetic_fractions:
            raise ValueError("Full fills cannot supply synthetic fractions")
        for value in self.synthetic_fractions:
            finite_number(value, "fill fraction")
            if not 0 <= value <= 1:
                raise ValueError("Fill fractions must be in [0,1]")
        if self.funding_manifest is not None and (self.funding_mode != "provided" or not isinstance(self.funding_manifest, FundingManifest)):
            raise ValueError("FundingManifest is only valid for provided funding")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("Unsupported backtest schema")


@dataclass(frozen=True, init=False)
class BacktestResult:
    spec: BacktestSpec
    signals: SignalFrame
    account: Account
    engine_rows: tuple[LedgerRow, ...]
    schema_version: int
    _ledger: pd.DataFrame
    _decisions: pd.DataFrame
    _orders: pd.DataFrame
    _fills: pd.DataFrame
    _funding: pd.DataFrame
    _audits: dict
    _metadata: dict

    def __init__(self, spec: BacktestSpec, signals: SignalFrame, account: Account,
                 engine_rows: tuple[LedgerRow, ...], ledger: pd.DataFrame, decisions: pd.DataFrame,
                 orders: pd.DataFrame, fills: pd.DataFrame, funding: pd.DataFrame, audits: dict, metadata: dict):
        for name, value in dict(spec=spec, signals=signals, account=account, engine_rows=engine_rows,
                                schema_version=1, _ledger=ledger.copy(deep=True), _decisions=decisions.copy(deep=True),
                                _orders=orders.copy(deep=True), _fills=fills.copy(deep=True),
                                _funding=funding.copy(deep=True), _audits=deepcopy(audits), _metadata=deepcopy(metadata)).items():
            object.__setattr__(self, name, value)

    @property
    def ledger(self) -> pd.DataFrame: return self._ledger.copy(deep=True)
    @property
    def decisions(self) -> pd.DataFrame: return self._decisions.copy(deep=True)
    @property
    def orders(self) -> pd.DataFrame: return self._orders.copy(deep=True)
    @property
    def fills(self) -> pd.DataFrame: return self._fills.copy(deep=True)
    @property
    def funding(self) -> pd.DataFrame: return self._funding.copy(deep=True)
    @property
    def audits(self) -> dict: return deepcopy(self._audits)
    @property
    def metadata(self) -> dict: return deepcopy(self._metadata)


DECISION_COLUMNS = ("decision_at", "decision_bar_open", "scheduled", "terminal_override",
                    "source_signal_id", "source_signal_bar_open", "source_signal_available_at",
                    "signal_status", "raw_alpha", "strategy_kind", "strategy_weight",
                    "kind", "weight", "reason", "strategy_state_version", "suppressed_by_halt")
ORDER_COLUMNS = ("timestamp", "decision_bar_open", "source_signal_id", "target_weight",
                 "target_quantity", "quantity", "reference_price", "pre_trade_equity", "cancelled_quantity")
FILL_COLUMNS = ("timestamp", "source_signal_id", "quantity", "price", "reference_price", "fee", "slippage")
FUNDING_COLUMNS = ("event_id", "timestamp", "cash_per_signed_btc", "held_quantity", "cash_flow")


def _events(base: ValidatedBars, spec: BacktestSpec, events: tuple[FundingEvent, ...] | None) -> tuple[FundingEvent, ...]:
    if events is None:
        if spec.funding_mode == "provided":
            raise ValueError("Provided funding requires an explicit schedule, even if empty")
        events = ()
    if not isinstance(events, tuple) or not all(isinstance(e, FundingEvent) for e in events):
        raise ValueError("Immutable FundingEvent tuple required")
    if spec.funding_mode == "excluded" and events:
        raise ValueError("Excluded funding rejects events")
    seen, previous = set(), None
    for event in events:
        t = utc(pd.Timestamp(event.timestamp))
        if t != t.floor("15min") or not base.spec.start_inclusive <= t < base.spec.end_exclusive:
            raise ValueError("Funding must lie on permitted base-open boundaries")
        if event.event_id in seen or (previous is not None and t < previous):
            raise ValueError("Unique chronological funding events required")
        seen.add(event.event_id)
        previous = t
    if base.spec.input_kind == "development_csv":
        if spec.fill_policy != "full":
            raise ValueError("Historical fill policy must be full")
        if base.quality.get("access_verified") is not True:
            raise PermissionError("Historical bars require verified authorized access")
        if spec.funding_mode == "provided":
            m = spec.funding_manifest
            if m is None:
                raise PermissionError("Complete independently approved funding manifest required")
            if (m.period_start != base.spec.start_inclusive or m.period_end != base.spec.end_exclusive
                    or m.event_count != len(events) or m.events_sha256 != funding_events_sha256(events)):
                raise ValueError("Funding schedule does not match approved manifest")
    return events


def run_backtest(base: ValidatedBars, signals: SignalFrame, strategy: Strategy, spec: BacktestSpec,
                 funding_events: tuple[FundingEvent, ...] | None = None) -> BacktestResult:
    """One fresh account/state; strategy-before-open decisions, engine-before-fill funding.

    None funding distinguishes omission from an explicitly empty provided
    synthetic schedule. All input data is in memory; no loading or fallback.
    """
    if not isinstance(spec, BacktestSpec) or not isinstance(base, ValidatedBars) or base.interval_minutes != 15:
        raise ValueError("BacktestSpec and complete 15-minute ValidatedBars required")
    if not isinstance(signals, SignalFrame) or not isinstance(strategy, Strategy):
        raise ValueError("SignalFrame and Strategy protocol required")
    bars = validate_bars(base.frame, base.spec).frame
    if len(bars) < 2:
        raise ValueError("At least two base bars required")
    signals = SignalFrame(signals.frame, signals.spec, signals.dataset_spec, signals.source_identity)
    if signals.dataset_spec != base.spec or signals.source_identity != base.source_identity or signals.spec.signal_minutes != spec.signal_minutes:
        raise ValueError("Signal and base source/frequency must match")
    # All complete source signal intervals must have records (missing values
    # are explicit statuses). Partial leading/trailing intervals are omitted.
    expected = pd.date_range(base.spec.start_inclusive.ceil(f"{spec.signal_minutes}min"),
                             base.spec.end_exclusive-pd.Timedelta(minutes=spec.signal_minutes),
                             freq=f"{spec.signal_minutes}min")
    if not pd.DatetimeIndex(signals.frame.signal_bar_open).equals(expected):
        raise ValueError("One signal record per complete source interval required")
    events = _events(base, spec, funding_events)
    if spec.fill_policy == "synthetic_fractions":
        if base.spec.input_kind != "synthetic_fixture" or len(spec.synthetic_fractions) != len(bars):
            raise ValueError("Synthetic fraction schedule must cover every base open")
    event_map = {}
    for event in events:
        event_map.setdefault(pd.Timestamp(event.timestamp), []).append(event)
    label = "trading-cost-adjusted, excluding funding" if spec.funding_mode == "excluded" else (
        "trading-cost-adjusted, including explicit synthetic funding" if base.spec.input_kind == "synthetic_fixture"
        else "trading-cost-adjusted, including approved provided funding")
    engine = SyntheticEngine(spec.initial_equity, FillModel(spec.fee_rate, spec.slippage_bps))
    state = strategy.initialize()
    signal_records = signals.frame.to_dict("records")
    pointer, latest = 0, None
    ledger, decisions, orders, fills, postings = [], [], [], [], []
    runner_halted, halt_reason, halt_at = False, None, None
    previous_close = None

    def halt(reason: str, at: pd.Timestamp) -> None:
        nonlocal runner_halted, halt_reason, halt_at
        if not runner_halted:
            runner_halted, halt_reason, halt_at = True, reason, at

    for i, candle in enumerate(bars.itertuples(index=False)):
        t, opening, close = candle.timestamp, float(candle.open), float(candle.close)
        completed = CompletedBaseBar(**bars.iloc[i-1].to_dict()) if i else None
        while pointer < len(signal_records) and signal_records[pointer]["available_at"] <= t:
            latest = SignalObservation(**signal_records[pointer])
            pointer += 1
        scheduled = (t.hour*60+t.minute) % spec.rebalance_minutes == 0
        terminal = i == len(bars)-1
        decision_bar = t-pd.Timedelta(minutes=15) if i else pd.NaT
        strategy_decision = None
        account_before = engine.account
        if i and scheduled and not runner_halted:
            view = AccountView(account_before.quantity, account_before.entry_price, account_before.cash,
                               previous_close, account_before.equity(previous_close),
                               account_before.fees, account_before.slippage, account_before.funding, False)
            context = StrategyContext(t, latest, latest.status if latest else "unavailable",
                                      view, completed, spec.signal_minutes, spec.rebalance_minutes)
            returned = strategy.on_rebalance(context, state)
            if not isinstance(returned, tuple) or len(returned) != 2:
                raise ValueError("Strategy must return (StrategyDecision, immutable state)")
            strategy_decision, state = returned
            if not isinstance(strategy_decision, StrategyDecision) or strategy_decision.decision_at != t:
                raise ValueError("Strategy returned invalid decision time/type")
            if strategy_decision.source_signal_id is not None:
                if latest is None or strategy_decision.source_signal_id != latest.signal_id or strategy_decision.source_signal_available_at != latest.available_at:
                    raise ValueError("Strategy provenance must match latest eligible record")
        kind = strategy_decision.kind if strategy_decision else "no_action"
        weight = strategy_decision.weight if strategy_decision else None
        reason = strategy_decision.reason if strategy_decision else (
            "runner_halted" if runner_halted else "initial_boundary" if not i else "not_scheduled")
        if terminal and not runner_halted:
            kind, weight, reason = "target_weight", 0., "terminal_flatten"
        # This open mark is consulted AFTER causal strategy evaluation and is
        # never passed into its context. It can suppress today's intent.
        unfunded_open = account_before.equity(opening)
        if unfunded_open <= 0:
            halt("nonpositive_open_equity", t)
        suppressed = runner_halted
        if suppressed:
            kind, weight, reason = "no_action", None, "runner_halted"
        active = i and (scheduled or terminal) and not runner_halted
        engine_decision = TargetDecision(decision_bar, weight) if active else None
        fraction = spec.synthetic_fractions[i] if spec.fill_policy == "synthetic_fractions" else 1.
        row = engine.open(t, opening, engine_decision,
                          funding_events=tuple(event_map.get(t, ())), fill_fraction=fraction)
        if row.pre_trade_equity <= 0:
            halt("nonpositive_funded_open_equity", t)
        elif row.equity <= 0:
            halt("nonpositive_post_fill_equity", t)
        if row.halted:
            suppressed = True
            kind, weight, reason = "no_action", None, "engine_halted"
        account = engine.account
        close_equity = account.equity(close)
        valuation_at = t+pd.Timedelta(minutes=15)
        if close_equity <= 0:
            halt("nonpositive_close_equity", valuation_at)
        signal_source = latest if strategy_decision is None or strategy_decision.source_signal_id is not None else None
        source_id = signal_source.signal_id if signal_source else None
        decisions.append(dict(zip(DECISION_COLUMNS, (
            t, decision_bar, scheduled, terminal, source_id,
            signal_source.signal_bar_open if signal_source else pd.NaT,
            signal_source.available_at if signal_source else pd.NaT,
            latest.status if latest else "unavailable", latest.value if latest else np.nan,
            strategy_decision.kind if strategy_decision else None,
            strategy_decision.weight if strategy_decision else np.nan,
            kind, weight, reason, strategy_decision.strategy_state_version if strategy_decision else None, suppressed))))
        fill, order = row.fill, row.order
        dq, fee, slip = (fill.quantity, fill.fee, fill.slippage_impact) if fill else (0., 0., 0.)
        cash_flow = sum(p.cash_flow for p in row.funding_postings)
        old_q = account_before.quantity
        gap = old_q*(opening-previous_close) if previous_close is not None else 0.
        intrabar = row.quantity*(close-opening)
        # Attribution below is independent audit evidence, never engine inputs.
        closing_qty = min(abs(old_q), abs(dq)) if old_q*dq < 0 else 0.
        opening_qty = abs(dq)-closing_qty
        long_fraction = ((closing_qty if old_q > 0 else 0.)+(opening_qty if dq > 0 else 0.))/abs(dq) if dq else 0.
        notional = abs(dq*fill.price) if fill else 0.
        desired = order.target_qty if order else row.quantity if active and weight is not None and not row.halted else np.nan
        ledger.append(dict(
            schema_version=1, instrument=spec.instrument, base_minutes=15, initial_equity=spec.initial_equity,
            funding_label=label, timestamp=t, valuation_at=valuation_at, decision_bar_open=decision_bar,
            source_signal_id=source_id, source_signal_bar_open=signal_source.signal_bar_open if signal_source else pd.NaT,
            source_signal_available_at=signal_source.available_at if signal_source else pd.NaT,
            open=opening, close=close, unfunded_open_equity=unfunded_open, pre_trade_equity=row.pre_trade_equity,
            open_equity=row.equity, equity=close_equity, same_path_gross_equity=close_equity+account.fees+account.slippage,
            quantity=row.quantity, entry_price=account.entry_price, cash=account.cash, realized_pnl=account.realized_pnl,
            unrealized_pnl=account.unrealized(close), cumulative_fees=account.fees, cumulative_slippage=account.slippage,
            cumulative_funding=account.funding, raw_alpha=latest.value if latest else np.nan,
            raw_target=strategy_decision.weight if strategy_decision else np.nan, applied_target=row.target_weight,
            desired_quantity=desired, order_quantity=order.quantity if order else 0., fill_quantity=dq,
            fill_price=fill.price if fill else np.nan, cancelled_quantity=row.cancelled_quantity,
            fee=fee, slippage=slip, funding=cash_flow, executed_notional=notional,
            turnover=notional/row.pre_trade_equity if row.pre_trade_equity > 0 else np.nan,
            actual_weight=row.actual_weight,
            close_weight=row.quantity*close/close_equity if close_equity > 0 else np.nan,
            long_gross=(gap if old_q > 0 else 0.)+(intrabar if row.quantity > 0 else 0.),
            short_gross=(gap if old_q < 0 else 0.)+(intrabar if row.quantity < 0 else 0.),
            long_fee=fee*long_fraction, short_fee=fee*(1-long_fraction),
            long_slippage=slip*long_fraction, short_slippage=slip*(1-long_fraction),
            long_funding=cash_flow if old_q > 0 else 0., short_funding=cash_flow if old_q < 0 else 0.,
            terminal_override=terminal, status=row.status, engine_halted=row.halted, runner_halted=runner_halted,
            halt_reason=halt_reason, halt_at=halt_at))
        if order:
            orders.append(dict(zip(ORDER_COLUMNS, (t, decision_bar, source_id, order.decision.weight,
                          order.target_qty, order.quantity, order.reference_price, order.pre_trade_equity, row.cancelled_quantity))))
        if fill:
            fills.append(dict(zip(FILL_COLUMNS, (t, source_id, fill.quantity, fill.price, fill.reference_price, fill.fee, slip))))
        for posting in row.funding_postings:
            event = posting.event
            postings.append(dict(zip(FUNDING_COLUMNS, (event.event_id, pd.Timestamp(event.timestamp),
                            event.cash_per_signed_btc, posting.held_quantity, posting.cash_flow))))
        previous_close = close
    table = pd.DataFrame(ledger)
    from quant_research.analytics.performance import AnalyticsSpec, reconcile
    analytics = AnalyticsSpec(spec.initial_equity, base.spec.start_inclusive, base.spec.end_exclusive, funding_label=label)
    audits = reconcile(table, analytics)
    return BacktestResult(spec, signals, engine.account, engine.rows, table,
                          pd.DataFrame(decisions, columns=DECISION_COLUMNS), pd.DataFrame(orders, columns=ORDER_COLUMNS),
                          pd.DataFrame(fills, columns=FILL_COLUMNS), pd.DataFrame(postings, columns=FUNDING_COLUMNS),
                          audits, dict(instrument=spec.instrument, base_minutes=15, signal_minutes=spec.signal_minutes,
                          rebalance_minutes=spec.rebalance_minutes, period_start=base.spec.start_inclusive.isoformat(),
                          period_end=base.spec.end_exclusive.isoformat(), source_identity=base.source_identity,
                          funding_label=label, funding_events_sha256=funding_events_sha256(events),
                          status="completed_with_account_halt" if runner_halted else "completed",
                          runner_halted=runner_halted, engine_halted=engine.rows[-1].halted,
                          halt_reason=halt_reason, halt_at=halt_at.isoformat() if halt_at is not None else None))

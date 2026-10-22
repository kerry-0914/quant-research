"""One frozen Development experiment, not a parameter-search configuration."""

from dataclasses import asdict, dataclass, fields
import hashlib
import json


@dataclass(frozen=True, slots=True)
class DevelopmentBacktestConfig:
    protocol_id: str = "task7b2a-development-v1"
    instrument: str = "Binance USD-M BTCUSDT perpetual"
    period_start: str = "2020-01-01T00:00:00+00:00"
    period_end_exclusive: str = "2025-01-01T00:00:00+00:00"
    bar_minutes: int = 15
    N: int = 16
    W_days: int = 90
    W: int = 8640
    alpha_definition: str = "1-2*previous_W_valid_midrank_percentile_excluding_current"
    target_mapping: str = "identity"
    initial_equity_usdt: float = 100000.0
    initial_quantity_btc: float = 0.0
    maximum_absolute_target_weight: float = 1.0
    additional_leverage: float = 1.0
    external_cash_flows: str = "none"
    quantity_units: str = "BTC_equivalent_linear_USDT_unit_multiplier"
    sizing: str = "target_weight*execution_open_pre_trade_equity/execution_open"
    signal_availability: str = "after_signal_bar_close"
    execution_timing: str = "next_bar_open_after_close_event"
    rebalancing: str = "every_completed_bar_no_threshold_no_small_order_suppression"
    warmup_policy: str = "previous_W_valid_observations_no_pre_period_history"
    unavailable_target: str = "no_new_decision_preserve_actual_holdings"
    zero_target: str = "explicit_flat"
    invalid_data_policy: str = "fail_no_filling_or_gap_skipping"
    terminal_policy: str = "flat_at_last_in_period_open_override_alpha"
    nonpositive_equity: str = "existing_engine_latched_halt_no_invented_liquidation"
    taker_fee_rate: float = 0.0004
    fee_provenance: str = "hypothetical_research_assumption_not_historical_exchange_schedule"
    slippage_scenarios_bps: tuple[float, ...] = (1.0, 0.0, 2.0)
    primary_slippage_bps: float = 1.0
    sensitivity_slippage_bps: tuple[float, ...] = (0.0, 2.0)
    slippage_pricing: str = "adverse_buy_plus_sell_minus_reference_bps"
    funding_policy: str = "excluded_unverified_not_historical_zero"
    result_label: str = "excluding funding"
    adjusted_result_label: str = "trading-cost-adjusted, excluding funding"
    gross_result_label: str = "gross before trading costs, excluding funding"
    fill_fraction: float = 1.0
    execution_style: str = "taker_full_fill_no_liquidity_constraints"
    quantity_rounding: str = "none"
    minimum_notional: float = 0.0
    minimum_trade_quantity: float = 0.0
    rejection_policy: str = "invalid_state_protections_only"
    excluded_mechanics: tuple[str, ...] = ("funding", "margin_interest", "margin_calls", "liquidation")
    gross_method: str = "same_actual_quantity_path_add_back_cumulative_fees_and_slippage"
    valuation: str = "bar_close_mark_after_that_bars_open_fills"
    return_aggregation: str = "equity_ratios_compounded_by_UTC_signal_bar_open_calendar"
    evaluation_windows: tuple[str, ...] = ("full_development_primary", "post_warmup_supplement")
    sharpe: str = "daily_mean_over_sample_std_times_sqrt365_zero_benchmark_descriptive"
    turnover: str = "sum_abs_executed_notional_over_positive_pre_fill_equity_one_way"
    exposure_sampling: str = "equal_time_post_open_rows_full_and_active_windows"
    tail_fractions: tuple[float, ...] = (0.01, 0.05)
    tail_convention: str = "worst_ceil_fraction_times_daily_count_no_trimming_of_equity"
    daily_quantiles: tuple[float, ...] = (0.01, 0.05, 0.10, 0.50, 0.90, 0.95, 0.99)
    quantile_method: str = "linear"
    metrics: tuple[str, ...] = (
        "gross_pnl_return", "trading_cost_adjusted_pnl_return_excluding_funding",
        "cumulative_equity", "annualized_daily_sharpe", "maximum_drawdown",
        "annual_returns", "monthly_returns", "executed_notional", "turnover", "nonzero_fill_count",
        "mean_median_absolute_target_weight", "mean_median_absolute_realized_exposure",
        "long_short_exposure_and_contribution", "cumulative_fees", "cumulative_slippage",
        "worst_daily_return", "largest_drawdown_period", "daily_return_distribution",
        "tail_loss_diagnostics", "equity_halt_events",
    )
    development_review: str = "primary_and_2bps_positive_plus_integrity_cost_risk_turnover_tail_review"
    holdout_access: str = "blocked_pending_separate_freeze_risk_budget_and_funding_review"
    risk_budget_status: str = "owner_numeric_limits_unsupplied_do_not_infer_from_results"

    def __post_init__(self) -> None:
        # Every value belongs to this single freeze. Even plausible alternatives
        # require a new, explicitly reviewed protocol rather than overrides.
        for field in fields(self):
            value, expected = getattr(self, field.name), field.default
            if type(value) is not type(expected) or value != expected:
                raise ValueError(f"{field.name} differs from the frozen configuration")
            if isinstance(expected, tuple) and any(type(a) is not type(b) for a,b in zip(value, expected)):
                raise ValueError(f"{field.name} has noncanonical element types")

    def to_json(self) -> str:
        """Canonical UTF-8 JSON text: sorted keys, two spaces, trailing LF."""
        return json.dumps(asdict(self), sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False)+"\n"

    def fingerprint(self) -> str:
        return hashlib.sha256(self.to_json().encode("utf-8")).hexdigest()

    @classmethod
    def from_json(cls, text: str) -> "DevelopmentBacktestConfig":
        def unique_object(pairs):
            result = {}
            for key,value in pairs:
                if key in result:
                    raise ValueError(f"Duplicate configuration key: {key}")
                result[key] = value
            return result
        parsed = json.loads(text, object_pairs_hook=unique_object)
        defaults = {field.name:field.default for field in fields(cls)}
        if not isinstance(parsed, dict) or parsed.keys() != defaults.keys():
            raise ValueError("Configuration must contain exactly the frozen fields")
        for name,default in defaults.items():
            if isinstance(default, tuple) and isinstance(parsed[name], list):
                parsed[name] = tuple(parsed[name])
        return cls(**parsed)


FROZEN_DEVELOPMENT_CONFIG = DevelopmentBacktestConfig()

# Task10A test inventory and reproducibility

Source review only. No pytest collection or test execution in Task10A. Test-function counts below are AST definitions, not parametrized collected counts. All inventoried test modules use invented inputs/mocks; real market files and live API requests are not required. Source/config files are real fixtures where noted.

## Commands present in configuration and runners

From the Linux project root, the existing suite command is .venv/bin/python -m pytest -q; focused backtest command is .venv/bin/python -m pytest tests/backtest -q. pyproject.toml specifies testpaths=[tests]. For cache-local tests, an explicit path is required: .venv/bin/python -m pytest .cache/task8a_postmortem/test_postmortem.py -q. These commands are documented, not run. The Task7 runner itself invokes focused then full pytest before market-data IO.

## Prior results, not a fresh certification

ENV2 records migration and passing focused/full logs. Task8A records a completed existing suite (642 passed in retained log; wall time71.1574s in existing_test_result.json) and11 synthetic postmortem tests. This inventory does not rerun or inflate those counts. The test modules protect accounting and experiment semantics; passing tests do not validate alpha economics, executable liquidity, bootstrap adequacy, or untouched OOS status.

## .cache/task8a_postmortem/test_postmortem.py

Invented saved-ledger-shaped fixtures: exclusive fill categories, reversals, concentration denominators, drawdown, costs, calendar attribution and reconciliation errors; no saved ledger loads.

**Status/category:** Test-only; outside default testpaths; explicit invocation needed; F,G.

**Source coverage/dependencies:** import numpy as np; import pandas as pd; import pytest; from analyze import classify_fills, concentration, drawdown_episodes, enrich, period_table, cost_row, attribution, check_close; from analyze import audit_sizing

**Inputs/external files:** Needs adjacent .cache/task8a_postmortem/analyze.py importable; outside default tests/ discovery. Tests do not invoke analyze.main or verify_inputs.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (11, before parametrization):**

- test_categories_exclusive_and_reversal_split
- test_short_open_and_close_are_not_direction_reversals
- test_concentration_denominators_and_signed_remainder
- test_concentration_empty_sign_pool_is_unavailable
- test_drawdowns_tie_recovery_and_unrecovered
- test_monotone_equity_has_no_drawdowns
- test_accounting_realized_unrealized_not_double_counted
- test_calendar_boundary_and_attribution_denominators
- test_no_positive_net_reference_pnl_ratio_is_unavailable
- test_reconciliation_fails_on_material_error
- test_no_order_sizing_has_no_desired_quantity_field

## tests/backtest/test_development.py

Synthetic candle-to-ledger/metric integration, terminal flattening, gap/reversal accounting, independent reconciliation, same-path versus separate-zero-cost sizing, causality, input/period rejection, metrics, and runner freeze-before-IO.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import numpy as np; import pandas as pd; import pytest; from quant_research.backtest.development import checked_candles, prepare_development, replay, SCENARIOS; from quant_research.backtest.execution import FillModel; from quant_research.backtest.performance import calendar_equity, drawdown, execution_metrics, performance_metrics; from quant_research.research.features import trailing_momentum; from quant_research.research.rolling_rank import rolling_rank_reversal_alpha; import importlib; from pathlib import Path; monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / 'scripts')); importlib.import_module('backtest_btc_development')

**Inputs/external files:** Loads runner module via scripts path; reads freeze manifest and makes temporary mutated protocol fixture. Synthetic report test uses invented prices. Protects frozen adapter and metric behavior.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (15, before parametrization):**

- test_manual_gap_reversal_and_terminal_close
- test_manual_costs_missing_target_and_same_path_gross
- test_cost_allocation_on_reversal_with_independent_numbers
- test_separate_gross_replay_has_own_quantities
- test_alignment_future_close_does_not_change_current_fill
- test_frozen_alpha_prefix_invariance_and_first_fill
- test_invalid_candles_fail_without_repair
- test_oos_and_incomplete_development_rejected
- test_nonpositive_close_and_latched_open_halt_retain_evidence
- test_calendar_utc_open_day_and_boundary_compounding
- test_daily_sharpe_quantiles_and_tail_minimums
- test_drawdown_ties_most_recent_peak_and_recovery
- test_supplemental_cagr_exact_elapsed_time
- test_runner_rejects_changed_freeze_before_data_io
- test_report_and_all_scenario_tables_on_invented_prices

## tests/backtest/test_frozen_config.py

Exact immutable types/defaults/tuple values, rejection of overrides/JSON defects, fees, timing/warmup, omitted-funding labels and8 frozen byte digests.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** from dataclasses import FrozenInstanceError, asdict, replace; from datetime import datetime, timezone; import hashlib; import json; from pathlib import Path; import numpy as np; import pandas as pd; import pytest; from quant_research.backtest.config import DevelopmentBacktestConfig, FROZEN_DEVELOPMENT_CONFIG as C; from quant_research.backtest.execution import BAR, FillModel, TargetDecision, make_order, price_fill; from quant_research.research.features import trailing_momentum; from quant_research.research.periods import DEVELOPMENT; from quant_research.research.rolling_rank import rolling_rank_reversal_alpha

**Inputs/external files:** Reads docs/research/task7b2a_config.json, task7b2a_backtest_protocol.md and task7b2a_fingerprints.json plus the manifest source files. Protects exact frozen historical definitions, not new historical PnL.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Exact source/protocol fingerprint protection.

**Test functions (12, before parametrization):**

- test_exact_frozen_values
- test_immutable_including_nested_values
- test_overrides_and_invalid_types_are_rejected
- test_primary_and_sensitivities_have_fixed_order
- test_fee_and_slippage_units_with_synthetic_fills
- test_frozen_warmup_previous_valid_history_and_next_open
- test_missing_target_and_zero_remain_distinct
- test_funding_exclusion_and_metric_labels
- test_serialization_roundtrip_and_file_agreement
- test_bad_json_rejected
- test_fingerprint_manifest_reproduces_exact_bytes_without_circular_hash
- test_configuration_has_no_data_io_or_oos_access

## tests/backtest/test_synthetic_engine.py

Hand calculations and independent exact-rational lot book: long/short/reversal/basis, fee/slippage, partial cancellations, funding ordering/IDs, transactional failures, timestamps, halt and deterministic immutable rows.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** from dataclasses import FrozenInstanceError; from datetime import datetime, timedelta, timezone; from fractions import Fraction; import pytest; from quant_research.backtest.execution import BAR, Fill, FillModel, TargetDecision, make_order, price_fill, target_quantity; from quant_research.backtest.ledger import Account, FundingEvent, SyntheticEngine, apply_fill, apply_funding

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (25, before parametrization):**

- test_open_long_and_short_without_spot_cash_deduction
- test_closes_reversals_increases_and_reductions
- test_long_short_mark_moves_and_realization
- test_reversal_marks_closes_then_opens_and_sizes_at_execution_price
- test_unchanged_target_noop_and_equity_price_rebalancing
- test_costs_hand_worked_round_trip_no_slippage_double_count
- test_sell_slippage_and_fee_on_entire_reversal_notional
- test_zero_quantity_has_no_fill_or_fee_even_with_nonzero_rate
- test_missing_preserves_holdings_but_zero_explicitly_closes
- test_partial_and_unfilled_remainders_cancelled_actual_holdings_only
- test_multiple_funding_events_use_old_position_before_reversal
- test_funding_when_flat_zero_and_no_events_are_distinct
- test_duplicate_invalid_and_out_of_order_funding_is_transactional
- test_invalid_targets
- test_invalid_price_no_state_change
- test_invalid_initial_capital
- test_invalid_fill_configuration
- test_configurable_initial_capital
- test_nonpositive_equity_halts_without_invented_liquidation
- test_funding_and_fees_can_halt_equity
- test_decision_availability_close_then_next_open_no_earlier_fill
- test_bad_signal_timestamps
- test_account_and_rows_immutable_and_repeated_runs_identical
- test_independent_rational_lot_book_and_cash_flow_conservation
- test_pure_target_order_fill_stages

## tests/data/test_binance.py

Mocked urllib response conversion, parameters, malformed response/JSON and HTTP/network errors; no actual network.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import json; from io import BytesIO; from unittest.mock import Mock; from urllib.error import HTTPError, URLError; from urllib.parse import parse_qs, urlsplit; import pandas as pd; import pytest; from pandas.api.types import is_numeric_dtype; from quant_research.data import binance; from quant_research.data.models import OHLCV_COLUMNS

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (10, before parametrization):**

- test_valid_response_conversion
- test_explicit_request_parameters
- test_invalid_inputs_do_not_request
- test_malformed_response_shape
- test_malformed_response_values
- test_invalid_json
- test_transport_failure
- test_api_failure
- test_empty_response
- test_delegates_to_canonical_validator

## tests/data/test_downloader.py

Mocked pagination, interval/bounds, overlap-first semantics, short/empty/stale pages, nanosecond bounds and canonical validation.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** from unittest.mock import Mock, call; import pandas as pd; import pytest; from pandas.testing import assert_frame_equal; from quant_research.data import downloader; from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (15, before parametrization):**

- test_one_data_page
- test_multiple_pages_and_request_advancement
- test_half_open_range_filters_both_bounds
- test_boundary_overlap_keeps_first_and_orders_rows
- test_short_pages_do_not_stop_pagination
- test_empty_first_response
- test_invalid_bound_order
- test_invalid_bound_timezone_or_type
- test_pre_epoch_bound
- test_no_progress_on_repeated_page
- test_no_progress_on_first_stale_page
- test_sub_millisecond_bounds
- test_range_without_representable_millisecond
- test_adapter_error_propagates
- test_final_canonical_validation

## tests/data/test_models.py

Canonical schema, UTC, uniqueness/order, numeric dtypes, OHLC relationships, volume, empties and copy semantics.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import pandas as pd; import pytest; from pandas.testing import assert_frame_equal; from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (17, before parametrization):**

- test_valid_data_returns_independent_copy
- test_column_order_is_normalized
- test_unsorted_timestamps_are_rejected
- test_duplicate_timestamps_are_rejected
- test_non_utc_timestamps_are_rejected
- test_naive_timestamps_are_rejected
- test_string_timestamps_are_rejected
- test_missing_timestamps_are_rejected
- test_nan_values_are_rejected
- test_invalid_numeric_types_are_rejected
- test_invalid_ohlc_relationships_are_rejected
- test_negative_volume_is_rejected
- test_missing_column_is_rejected
- test_extra_column_is_rejected
- test_duplicate_column_names_are_rejected
- test_non_dataframe_is_rejected
- test_typed_empty_frame_is_valid

## tests/data/test_storage.py

Temporary CSV roundtrip including precision/timestamps; malformed/missing paths, canonicalization, write failures and preservation on invalid input.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** from pathlib import Path; import pandas as pd; import pytest; from pandas.testing import assert_frame_equal; from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv; from quant_research.data.storage import load_ohlcv, save_ohlcv

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (16, before parametrization):**

- test_save_creates_canonical_csv
- test_load_independent_csv
- test_round_trip
- test_precise_values_and_nanosecond_timestamps
- test_save_normalizes_without_mutation_or_index
- test_load_normalizes_column_order
- test_nested_directories
- test_invalid_input_creates_nothing
- test_invalid_input_preserves_existing_file
- test_missing_file
- test_invalid_stored_data
- test_invalid_timestamp
- test_malformed_csv
- test_unreadable_path
- test_write_failure
- test_empty_dataset

## tests/research/test_alpha_bootstrap_pilot.py

Frozen nine-cell configuration, block starts/truncation, expanded exact ranks/means with ties, original fixed membership and separately invalid draws.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import importlib; from io import StringIO; from pathlib import Path; import numpy as np; import pandas as pd; import pytest; from quant_research.research.periods import ResearchPeriod; monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / 'scripts')); importlib.import_module('research_btc_alpha_bootstrap_pilot'); importlib.import_module('research_btc_rolling_rank_reversal')

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (8, before parametrization):**

- test_frozen_configuration
- test_blocks_use_complete_inbounds_starts_and_truncate_only_final
- test_exact_statistics_against_expansion_and_reranking
- test_frozen_membership_not_recomputed
- test_invalid_statistics_preserved_independently
- test_percentile_summary_and_invalid_count
- test_prepare_only_nine_samples_and_slice_before_primitives
- test_loader_stops_before_any_oos_row

## tests/research/test_alpha_magnitude.py

Exact bps/sign/zero accounting, qcut ties, global annual bins, frozen grid, Development slicing/target tail and unavailable summaries.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import importlib; from io import StringIO; from pathlib import Path; import numpy as np; import pandas as pd; import pytest; from quant_research.research.periods import ResearchPeriod; monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / 'scripts')); importlib.import_module('research_btc_alpha_magnitude'); importlib.import_module('research_btc_rolling_rank_reversal')

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (10, before parametrization):**

- test_exact_bps_spread_signs_and_zero_accounting
- test_insufficient_or_duplicate_quintiles
- test_empty_sign_groups_unavailable
- test_task6a_quintiles_with_ties_and_nondefault_index
- test_yearly_groups_retain_global_bins
- test_fixed_surface_year_counts_and_nonmutation
- test_development_slice_before_primitives_and_target_tail
- test_loader_never_requests_oos_row
- test_summary_sign_counts_and_unavailable
- test_misaligned_membership_rejected

## tests/research/test_btc_momentum.py

Script pairing/index, tied rank IC, undefined stats, qcut ties, fixed grid, signal-year assignment and Development-before-primitives.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import importlib.util; from pathlib import Path; import pandas as pd; import pytest; from pandas.testing import assert_frame_equal; importlib.util.spec_from_file_location('research_btc_momentum', SCRIPT)

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (10, before parametrization):**

- test_pairwise_removal_and_index_alignment
- test_directional_hit_rate_and_conditional_means
- test_spearman_uses_average_ranks_without_scipy
- test_undefined_statistics_are_nan
- test_quantile_order_and_counts
- test_duplicate_quantile_edges_report_unassigned
- test_small_quantile_sample_is_explicit
- test_fixed_grid_and_development_boundary_leakage
- test_year_grouping_uses_signal_time
- test_no_development_data_is_rejected

## tests/research/test_distribution_diagnostics.py

Distribution units/minimums/trim floors, ACF lag alignment and degeneracy, rank contribution, global annual bins and orchestration/reference conventions.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import importlib; from io import StringIO; from pathlib import Path; import numpy as np; import pandas as pd; import pytest; from quant_research.research.distribution_diagnostics import LAGS, distribution_pair, lag_autocorrelation, rank_contribution, return_distribution; from quant_research.research.periods import ResearchPeriod; monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / 'scripts')); importlib.import_module('research_btc_alpha_diagnostics'); importlib.import_module('research_btc_alpha_magnitude'); importlib.import_module('research_btc_rolling_rank_reversal')

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (11, before parametrization):**

- test_distribution_units_percentiles_and_fractions
- test_trim_arithmetic_floor_and_independent_groups
- test_statistic_specific_availability
- test_lag_alignment_against_explicit_pairs
- test_constants_insufficient_missing_and_negative_acf
- test_rank_contribution_ties_and_constant_inputs
- test_memberships_and_years_are_task6b1_global_bins
- test_orchestration_determinism_counts_and_internal_year_labels
- test_boundaries_before_feature_and_target_generation
- test_loader_stops_before_oos_sentinel
- test_tail_summary_counts_both_directions_and_unavailable

## tests/research/test_features.py

Exact momentum/warmup, integer validation, nonmutation, zero denominator and future perturbation invariance.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import pandas as pd; import pytest; from pandas.testing import assert_frame_equal, assert_series_equal; from quant_research.research.features import trailing_momentum

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (7, before parametrization):**

- test_momentum_values_alignment_and_warmup
- test_invalid_lookback
- test_input_not_mutated
- test_future_bars_do_not_change_past_features
- test_insufficient_history_and_empty_input
- test_zero_denominator_is_unavailable
- test_invalid_canonical_input

## tests/research/test_forward_returns.py

Exact next-open label/gap exclusion, unavailable tail, alignment, integer validation and zero entry handling.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import pandas as pd; import pytest; from pandas.testing import assert_frame_equal, assert_series_equal; from quant_research.research.forward_returns import tradable_forward_return

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (7, before parametrization):**

- test_next_open_values_signal_alignment_and_unavailable_tail
- test_excludes_gap_before_executable_open
- test_invalid_horizon
- test_input_not_mutated
- test_insufficient_future_and_empty_input
- test_zero_entry_is_unavailable
- test_invalid_canonical_input

## tests/research/test_momentum_audit.py

Independent reference arithmetic/ranks and mismatches; temporary CSV with OOS sentinel checks numeric nonparsing.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import importlib.util; from pathlib import Path; import pandas as pd; import pytest; monkeypatch.syspath_prepend(str(scripts)); importlib.util.spec_from_file_location('momentum_audit', scripts / 'audit_btc_momentum_research.py')

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (4, before parametrization):**

- test_independent_positional_reference
- test_independent_tied_ranks_and_correlation
- test_comparison_detects_nan_and_mismatch
- test_loader_never_parses_oos_prices

## tests/research/test_momentum_checkpoint.py

Exact interrupted/uninterrupted results and stdout; atomic write failures; stale/malformed/tampered/missing manifests/settings; source/data/semantics identity.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import copy; import importlib; import json; from pathlib import Path; import numpy as np; import pandas as pd; import pytest; monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / 'scripts')); importlib.import_module('momentum_reliability_checkpoint'); importlib.import_module('research_btc_momentum_reliability')

**Inputs/external files:** Reads relevant source bytes for identity and creates checkpoint JSONs under tmp_path; no historical data. Protects exact resume and source/config invalidation behavior.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (9, before parametrization):**

- test_interrupted_resume_equals_uninterrupted_and_direct
- test_atomic_replacement_failure_preserves_old_file
- test_failed_setting_save_is_not_complete
- test_incompatible_manifest_rejected_without_overwrite
- test_malformed_setting_rejected_before_computation
- test_manifest_missing_or_malformed_rejected
- test_configuration_fingerprints_data_sources_and_semantics
- test_main_report_identical_after_resume
- test_unexpected_setting_file_rejected

## tests/research/test_momentum_reliability.py

Offsets, noncircular block bounds, frozen RNG stream, weighted ranks/correlations against explicit expansion and old reference, large-offset numerical stability and undefined draws.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import importlib.util; from pathlib import Path; import numpy as np; import pandas as pd; import pytest; import benchmark_btc_momentum_bootstrap; monkeypatch.syspath_prepend(str(scripts)); importlib.util.spec_from_file_location('reliability', scripts / 'research_btc_momentum_reliability.py')

**Inputs/external files:** Loads benchmark reference script via importlib; compares old/new arithmetic on synthetic arrays. The historical benchmark main is not called.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (12, before parametrization):**

- test_year_is_signal_year
- test_offsets_cover_once_with_nonoverlapping_targets
- test_block_indices_length_bounds_non_circular_and_determinism
- test_invalid_block_length
- test_weighted_bootstrap_matches_explicit_expansion_and_reranking
- test_block_equal_sample_size_reproduces_original
- test_undefined_draws_are_not_silently_removed
- test_optimized_matches_old_and_expanded
- test_weighted_ranks_and_correlations_with_missing_and_repeated_values
- test_centered_pearson_stability
- test_degenerate_bootstrap_still_raises
- test_index_stream_matches_frozen_reference

## tests/research/test_periods.py

Immutable calendars, UTC half-open endpoints and custom-overlap literal Final-OOS confirmation. Synthetic candles may have OOS dates; they are not OOS observations.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** from dataclasses import FrozenInstanceError; from unittest.mock import Mock; import pandas as pd; import pytest; from pandas.testing import assert_frame_equal; from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv; from quant_research.research import periods

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (16, before parametrization):**

- test_exact_utc_boundaries
- test_period_is_immutable
- test_half_open_boundaries
- test_development_helper
- test_validation_helper
- test_adjacent_periods_do_not_overlap
- test_final_oos_refuses_default_access
- test_final_oos_requires_literal_confirmation
- test_final_oos_explicit_unlock
- test_generic_slicer_protects_final_overlap
- test_result_is_independent_and_canonical
- test_invalid_canonical_input_is_rejected
- test_empty_slice_is_valid
- test_validator_is_called_on_input_and_output
- test_period_rejects_invalid_bounds
- test_period_rejects_invalid_order

## tests/research/test_rolling_rank.py

Explicit previous-valid-window reference, ties/extremes, missing rows, expiration, future/prefix invariance, index preservation and invalid inputs.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import numpy as np; import pandas as pd; import pytest; from pandas.testing import assert_series_equal; from quant_research.research.rolling_rank import rolling_midrank_percentile, rolling_rank_reversal_alpha

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (9, before parametrization):**

- test_exact_random_reference_and_determinism
- test_current_excluded_exact_extremes_and_ties
- test_exact_warmup_counts_valid_not_rows
- test_future_mutation_and_prefix_invariance
- test_expiration_and_inside_history_mutation
- test_index_input_preservation_and_missing_current
- test_invalid_window
- test_invalid_values
- test_empty_nullable_and_all_missing

## tests/research/test_rolling_rank_research.py

Strict Development loader stop, frozen100-cell grid/counts,365-day leap-year warmup, asymmetric hit baselines and unavailable statistics.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** from io import StringIO; import importlib; from pathlib import Path; import numpy as np; import pandas as pd; import pytest; from quant_research.research.periods import ResearchPeriod; from quant_research.research.rolling_rank import rolling_rank_reversal_alpha; monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / 'scripts')); importlib.import_module('research_btc_rolling_rank_reversal')

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (7, before parametrization):**

- test_loader_stops_before_any_oos_row
- test_fixed_grid_and_pair_counts_and_years
- test_slice_before_features_and_targets
- test_hit_rate_and_asymmetric_baselines
- test_quintiles_and_unavailable_ties
- test_365_day_leap_year_warmup
- test_alpha_evaluation_undefined_is_explicit

## tests/research/test_validation_protocol.py

Frozen25-cell classification, protocol mismatch before load, timestamp-first Final-price sentinel, synthetic full2025 calendar with no external warmup/tail, existing bootstrap reuse.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import importlib; from io import StringIO; from pathlib import Path; import numpy as np; import pandas as pd; import pytest; import research_btc_momentum_reliability as original; monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / 'scripts')); importlib.import_module('validate_btc_reversal')

**Inputs/external files:** Imports scripts using monkeypatched sys.path; verifies synthetic protocol mismatch and source-defined classification. Does not read real2025 prices.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (7, before parametrization):**

- test_frozen_classification
- test_invalid_surface_not_classified
- test_protocol_mismatch_stops_before_load
- test_loader_never_requests_final_price_fields
- test_full_surface_boundaries_no_warmup_or_tail
- test_invalid_data_stops
- test_bootstrap_is_existing_function

## tests/test_import.py

Package namespace import smoke check; no external fixture.

**Status/category:** Test-only; discoverable under configured tests/; F.

**Source coverage/dependencies:** import quant_research

**Inputs/external files:** Synthetic in-memory fixtures or temporary files only; local project imports shown above. Script tests adjust/import the scripts directory where shown.

**Outputs:** assertions and standard pytest results; temporary test artifacts where applicable.

**Frozen behavior:** Named regression invariants below; source behavior is checked, not historical economic success.

**Test functions (1, before parametrization):**

- test_package_can_be_imported


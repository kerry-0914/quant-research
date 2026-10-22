# quant-research
Personal quantitative research, backtesting, validation, and live trading framework.

## Historical research access (Task 12C)

Development [2020-01-01, 2025-01-01) UTC is open for analysis, Alpha research,
backtesting, optimization, inference and reporting without per-experiment grants.
This permission policy does not establish the statistical validity of a method.
Validation [2025-01-01, 2026-01-01) and Final [2026-01-01, 2026-07-01)
remain locked; each needs separate explicit owner authorization. No OOS unlock
is implemented by the ordinary loaders.

```python
from quant_research.data.development import load_development
candles = load_development()  # Ubuntu-local BTCUSDT CSV; Development only
```

`data.storage.load_ohlcv()` uses the same default path and safe loader. Both
support optional UTC pandas Timestamp `start` and `end` bounds inside Development.
They read unbuffered binary input, check timestamps before price suffixes and
stop at the requested endpoint; they never load the mixed-period CSV into pandas
before filtering. These are application guardrails, not an OS sandbox.

For modular Alpha/backtest components, use `load_dataset(spec)` with a
Development `DatasetSpec`, `relative_path` under project `data/`, and
`manifest_relative_path=None` for the local CSV. Its calendar is checked against
the exact request. `run_experiment(config)` and the Development CLI no longer
need a policy argument. `--validate-only` checks configuration without market IO.
Optional legacy manifests still enforce integrity; explicit January grant calls
retain their original checks. Existing January grants, frozen files, research
protocols and prior results are unchanged. Legacy Task 11B synthetic experiment
configs remain synthetic fixtures; ordinary historical research uses the shared
Development interface rather than relabeling those configs.

## Published source metadata

The price-free Task 11F checksum inventory is retained at
`docs/research/task11f_checksum_inventory.json` for self-contained synthetic
provisioner tests. Its original SHA-256 remains
`927fd16142b18780021f6831ef49970f046a14848bf0b73d7a1e88e1316bae04`.
The original cache artifact is preserved locally. Historical datasets,
generated reports, environments, credentials and temporary artifacts are not
part of the Git publication.

## Buy & Hold diagnostic

Run `python scripts/backtest_btc_buy_hold.py` from the Ubuntu project using its
existing Python 3.11 environment with pandas and Plotly. The local input is
`data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv`; it is intentionally not tracked.
The benchmark reads Development only, buys once with USD 100,000, holds fixed
BTC without rebalancing, and marks the last Development close. Fees, slippage
and funding are zero; this is spot-equivalent diagnostic accounting on
perpetual-source prices, not realistic net trading performance.

Immutable HTML, PNG, metrics and reconciliation outputs go to ignored
`reports/buy_and_hold/<run-id>/`. PNG export currently uses installed Windows
Chrome and PowerShell through WSL; no browser or package is auto-installed.

# Task 10G-A — Synthetic End-to-End Engineering Acceptance

Date: 2026-10-14. Repository tested: `/home/kerry/projects/quant-research` (WSL Ubuntu). The Windows checkout was not used or modified.

## Decision and scope

**Synthetic engineering acceptance: PASS.** The configured regression suite passed **1,273 tests**; the separately applicable Task 8A preservation/postmortem suite passed **11 tests**, for **1,284 passing tests**. Two fresh approved experiments completed, with **45/45 byte-identical scientific payloads**. All eight frozen Task 7 fingerprints matched before and after testing.

**HISTORICAL SMOKE BLOCKED.** The approved January 2020 Development dataset and manifest are absent at the configured destination. Independent historical provisioning/read/execution authorization is absent; the unconditional Task 10F Development gate remains in force. No historical observations were read, copied, downloaded, or replayed. Validation and Final OOS were not accessed.

**Real HTML rendering remains unavailable:** Plotly is absent. No dependency was installed and no substitute library was used.

This is synthetic engineering evidence only. Positive synthetic PnL, the three-day annualization, and synthetic Sharpe are not profitability or historical validation evidence. No parameters were optimized. No strategy, execution, accounting, source, existing configuration, or existing output was changed. This report and two new immutable synthetic runs are the deliverables; Task 10G-B has not begun.

## Review performed

Read the six Task 10B design documents:

- `task10b_target_architecture.md`
- `task10b_interface_contracts.md`
- `task10b_data_oos_design.md`
- `task10b_acceptance_tests.md`
- `task10b_migration_plan.md`
- `task10b_risk_register.md`

Read `task10c_implementation_report.md`, `task10d_implementation_report.md`, `task10e_implementation_report.md`, and `task10f_implementation_report.md`, plus repository instructions and the Task 10A preservation inventory.

Inspected the implemented data access/resampling, alpha/signal and strategy contracts, modular runner, analytics, experiment configuration/orchestration, artifact writer/reader, optional reporting, CLI, both acceptance JSON configurations, and corresponding regression tests. The cache postmortem module was inspected before importing: saved-ledger access is inside functions/main, guarded by `if __name__ == '__main__'`. Its 11 tests call pure calculations with invented inputs; the historical analysis entry point was not invoked.

The synthetic JSON specifies 288 invented BTCUSDT-format bars over [2020-01-01, 2020-01-04) UTC, fixture `close_sma96_v1`, seed 20261013, SMA window exactly 96, SignStrategy, 100,000 USDT, 15-minute signal/rebalance/base execution, full fills, funding excluded, final-open flattening, and halt-on-nonpositive-mark. Research and optimization are disabled. Dates identify invented fixture timestamps, not historical observations.

| Fixed scenario | Fee rate | Slippage |
| --- | ---: | ---: |
| primary | 0.0004 | 1 bp |
| zero_cost | 0 | 0 bp |
| fee_only | 0.0004 | 0 bp |
| higher_slip | 0.0004 | 2 bp |

## Actual commands and runtimes

Commands below ran from the WSL repository with its existing virtual environment. They were launched through PowerShell `wsl.exe -d Ubuntu -u kerry --exec ...`; subprocess timing excludes WSL startup. Python `-B` avoids bytecode writes and pytest caching was disabled. No installation or Git command ran.

```sh
.venv/bin/python -B -m pytest -q -p no:cacheprovider --basetemp /tmp/quant-task10g-a-regression-20261014
.venv/bin/python -B -m pytest .cache/task8a_postmortem/test_postmortem.py -q -p no:cacheprovider --basetemp /tmp/quant-task10g-a-postmortem-20261014
.venv/bin/python -B scripts/run_experiment.py --config configs/acceptance/close_sma96_sign_synthetic.json --mode synthetic
.venv/bin/python -B scripts/run_experiment.py --config configs/acceptance/close_sma96_sign_synthetic.json --mode synthetic
.venv/bin/python -B scripts/run_experiment.py --config configs/acceptance/close_sma96_sign_development.json --mode development --validate-only
```

| Check | Result | Reported test runtime | Subprocess wall time |
| --- | --- | ---: | ---: |
| Complete configured regression suite | 1,273 passed; exit 0 | 72.23 s | 74.688384 s |
| Separate cache postmortem suite | 11 passed; exit 0 | 0.54 s | 0.865677 s |
| Synthetic CLI run A | COMPLETED; exit 0 | — | 3.561266 s |
| Synthetic CLI run B | COMPLETED; exit 0 | — | 3.372294 s |
| Development validate-only | BLOCKED; exit 3 | — | 0.552142 s |
| Independent artifact/accounting assertions | PASS | — | 0.182167 s inside Python |

The Development check returned: “Historical Development execution requires separate authorization and approved provisioning; disabled in Task 10F.” Its actual Linux exit code 3 was captured by Python subprocess, independently of Windows exit-code translation.

New synthetic run directories:

- `.cache/experiments/20261014T090843_b29d67b2200d4091b24bc7e51ad9e3ca`
- `.cache/experiments/20261014T090847_45db5d5a254041999e57c7d0bcd0dae6`

Environment recorded in new provenance: Python 3.11.17; NumPy 2.4.6; pandas 3.0.6; pytest 9.1.1; Plotly unavailable. Git SHA is explicitly null with “Git metadata unavailable”; no commit identity was invented.

## Acceptance evidence

| Requirement | Actual evidence and outcome |
| --- | --- |
| Exact SMA96 warmup | Signals contain 288 rows. Rows 0–94 are warmup with unavailable values; rows 95–287 are valid. All values match the independently regenerated fixture's current-inclusive 96-close rolling formula exactly. |
| Completed-bar availability | Every signal's availability equals its bar close, exactly 15 minutes after bar open. First valid signal: bar open 2020-01-01 23:45 UTC; available 2020-01-02 00:00 UTC; value 0.0004505326326886827. |
| Signal/decision timing | Each scenario has 288 boundary decision records. Holdings are zero through ledger row 95. First fill is row 96 at 2020-01-02 00:00 UTC in all scenarios. Source availability is never after the decision/fill boundary; decision-bar open is the previous base-bar open. Initial boundary is explicit no_action. |
| No future-price leakage | Strategy contexts expose completed bars/account marks, not current/future openings or closes. Passed `test_future_open_close_are_absent_from_strategy_context` and `test_future_only_changes_do_not_change_earlier_decisions_orders_fills`; the latter changes future OHLC by 50% and requires identical earlier decisions, orders, fills and ledgers across alpha/frequency parametrizations. |
| Next-open execution | The first signal is computed from closes through bar 95 and fills at open 96. Persisted opening references, fill times, source timestamps and previous decision stamps agree. No same-bar-close fill is inferred. |
| Actual versus desired holdings | Independently checked all 1,152 ledger rows: actual quantity = previous actual quantity + executed fill; fill quantity equals order quantity; cancellations are zero. Target sizing is weight × pre-trade equity / opening reference price. Actual exposure after costs can differ from the desired ±1 weight. Missing signals preserve actual holdings; exact zero targets flatten, as covered by runner/strategy tests. |
| Fees, slippage, funding | Fill price = reference open × (1 + sign(fill) × bps/10,000); fee = abs(fill × fill price) × fee rate; slippage attribution = fill × (fill price − reference open). Independently checked all rows. Funding tables are empty, all row/cumulative funding is zero, and outputs explicitly say “trading-cost-adjusted, excluding funding.” |
| Accounting | Independently checked equity = cash + quantity × (close − entry price), and same-path gross = equity + cumulative fees + cumulative slippage. All published reconciliation audits passed. Same-path gross follows actual cost-affected holdings and is distinct from the zero-cost scenario. |
| Terminal flattening | Every scenario overrides exactly the last in-period open, 2020-01-03 23:45 UTC, to zero despite raw target +1; closing fill incurs normal configured costs. Final quantity and cancelled remainder are zero. No post-period fill is needed. |
| Halt behavior | Acceptance fixture remains solvent and does not halt. Separate passed synthetic halt tests exercise unfunded-open, funded-open, post-fill, close-only and funding-rescued opening cases: halt latches, retains residual inventory, suppresses subsequent/terminal orders, keeps marking/funding residual inventory and reconciles. This edge behavior is regression evidence, not a claim that the smooth acceptance fixture exercised insolvency. |
| Performance | Each run includes daily, monthly and annual returns, performance/execution metrics and independent reconciliation. Three UTC days include the initial flat warmup day. Independently checked daily close-equity ratios and Sharpe using sample standard deviation (ddof=1) × sqrt(365). Passed hand-calculation, drawdown, turnover, attribution and insolvency tests cover the remaining definitions. |
| Immutable artifacts | Both new runs passed `verify_run`: complete marker binds manifest SHA-256; every listed byte count/checksum and exact file set verifies. Each has 47 payloads plus manifest and COMPLETED marker (49 files). Regression covers no-overwrite, races, tampering, unsafe links, failed seals and source-change rejection. |
| Determinism | All 45 scientific payloads are exactly equal between A and B, including fixed-mtime compressed ledgers, signals, decisions, orders, fills, empty funding, calendars, metrics, reconciliations and dashboard/report payloads. Only provenance/run metadata are excluded from scientific comparison because run identity/time are operational metadata. Each run's entire manifest/checksums still verifies. |
| Unavailable metrics | 1%/5% daily tail means and loss magnitudes are null with “unavailable: insufficient tail observations” (three days, one selected tail observation). Deferred round-trip win rate/profit factor/holding time, Sortino and BTC buy-and-hold have explicit reasons. HTML is unavailable with dependency reason; nothing is silently replaced by zero. |
| OOS isolation | Synthetic configuration has null file paths; application policy supplies only invented memory. Historical preflight blocks before loader/execution. Passed access tests reject invalid intervals, missing/independent grants, scope/manifest mismatch, symlinks and trailing/out-of-scope timestamps before price suffix parsing. Test CSVs are invented temporary fixtures. No real historical/Validation/Final files were opened. |

Primary first fill: reference open 102.13655488212264; desired/full fill 979.08138878789805 BTC; fill price 102.14676853761085; fee 40.004000000000005 USDT; slippage 10.000000000002744 USDT. These deliberately low invented prices are engineering inputs, not market quotes.

| Scenario | Final equity USDT | Cumulative fees | Cumulative slippage | Orders/fills | Maximum close drawdown | Total turnover |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| primary | 106832.16566167 | 248.57579366 | 62.14401984 | 106 | 2.63041998% | 6.018668309 |
| zero_cost | 107154.10223975 | 0.00000000 | 0.00000000 | 78 | 2.49751190% | 6.016994728 |
| fee_only | 106896.51839462 | 248.61029327 | 0.00000000 | 85 | 2.59127371% | 6.018164780 |
| higher_slip | 106767.83025141 | 248.54128775 | 124.27092950 | 94 | 2.66956224% | 6.019172019 |

Funding is 0 in every scenario. All final holdings are 0. Maximum absolute audit residual across scenarios is 7.275957614183426e-11 USDT, below the documented bound `2e-7 + 1e-10 × max(initial_equity, abs(expected))`. This tolerance is for reconciliation, not a strategy/engine trading epsilon. Row-summed fee/slippage totals and accumulated account totals differ by ordinary floating-point summation order at about 1e-13; both reconcile.

Different exact order counts arise from scenario-specific actual equity/holdings and the frozen engine's exact sizing arithmetic, including tiny resizes. No epsilon, sizing logic or performance behavior was modified to equalize counts.

Config SHA-256: `aca8f343e12560c284e4b052108aadb346aa3fdba82e4036e7d4fca6a3250490`.

Invented source identity: `470395dcbf28254603f262eceac5e1c6fd893326dc554d47fec07a239eb2678a`.

Scientific comparison digest: `ee6ea7c15274e925d99d6ef6af46c3876b22b15397592e2dabf1362930b89517`. Computation: concatenate sorted scientific artifact names (UTF-8), NUL, then their exact bytes; SHA-256 the concatenation. This supplemental comparison digest does not replace per-artifact manifests.

The completed marker/verified manifest is authoritative. `run_metadata.json` intentionally records computation/planned-completion state; its “computed” status alone is not proof of publication. Filesystem immutability is the implemented local trusted-writer/no-replace protocol, not WORM storage or protection from a privileged hostile process.

## Frozen preservation

SHA-256 was compared against the existing, unchanged `docs/research/task7b2a_fingerprints.json` before testing and again after all tests/runs. All eight matched at both checkpoints.

| Frozen file | Expected and observed SHA-256 | Before | After |
| --- | --- | --- | --- |
| `docs/research/task7b2a_backtest_protocol.md` | `2ed8c1ed99a2e0c158a07399bbfa9a6bb2232cdde6b8c73362bfc9a0b8a6619d` | MATCH | MATCH |
| `docs/research/task7b2a_config.json` | `12dd75c63eba9051e868b3473219e989db3a3abad9592a7bea5650f42bf6f2f2` | MATCH | MATCH |
| `src/quant_research/backtest/config.py` | `6f13c87449ee633478ed66176f394bb7bc8d45e239eef867ebf5b144c3953c91` | MATCH | MATCH |
| `src/quant_research/backtest/execution.py` | `5d27aa220abaa1379443033c731ee29e68446c05103945f70072e9d93c23def5` | MATCH | MATCH |
| `src/quant_research/backtest/ledger.py` | `b2436c643b423df99b958107d5a6a99469932cfe3e6c9646e82d64b0f6e3539a` | MATCH | MATCH |
| `src/quant_research/research/features.py` | `026dc100dea8c68914a2429894cee8cdaa7710dec4111ea931528a3af08adf22` | MATCH | MATCH |
| `src/quant_research/research/periods.py` | `fba583bf704e69d9b54dc4f0419e9f3c93c64bb98b6a3fd574783af3881cb4c8` | MATCH | MATCH |
| `src/quant_research/research/rolling_rank.py` | `3c41930325c5378f69a617703e2c989c4f66bb4d30c03b72d51f374dc194f7b8` | MATCH | MATCH |

A separate before/after digest baseline of 121 pre-existing source, test, script, documentation and configuration files (including root instructions, pyproject, frozen manifest and cache postmortem source/tests) has zero changes. This report is newly added after that check. Existing synthetic runs, legacy experiments, historical outputs and protected data were not modified. Historical output blobs were not opened or hashed merely to claim preservation. No dependency, Git history or Binance execution changes occurred.

## Historical readiness — inspection only

**HISTORICAL SMOKE BLOCKED**

Fixed future interval: **[2020-01-01T00:00:00+00:00, 2020-02-01T00:00:00+00:00)**, exactly **2,976** contiguous BTCUSDT Binance USD-M perpetual 15-minute candle opens; last open **2020-01-31T23:45:00+00:00**. No pre-period warmup observations, subsequent candle, Validation or Final OOS extension is authorized.

Only configuration/source and filesystem existence metadata were inspected. `/home/kerry/projects/quant-research/data`, the dedicated January subdirectory, `ohlcv.csv` and `manifest.json` are absent. No alternate raw archives or saved historical results were searched/read. Therefore approved Development-only data does not currently exist at the configured destination; no assertion is made about uninspected external holdings.

### Required dataset and integrity contract

An independently approved absolute data root would contain:

- `development/BTCUSDT/15m/20200101_20200201/ohlcv.csv`
- `development/BTCUSDT/15m/20200101_20200201/manifest.json`

Artifact ID: `btc_usdm_15m_jan2020_development_v1`. CSV schema is exactly `timestamp,open,high,low,close,volume`, in that order. Explicit aware UTC timestamp-first unquoted rows, UTF-8/LF, final LF; canonical serialization `canonical-ohlcv-v1` uses UTC ISO timestamps and float64 `.17g` values. Prices must be finite/positive, volume finite/nonnegative, OHLC ordering valid, grid sorted/unique/complete, with no repair or resampling. Convention: `UTC bar-open`; completion: `available_at=open+interval`.

Manifest version 1 requires exactly:
`schema_version, artifact_id, instrument, market, base_minutes, period_start, period_end, first_open, last_open, row_count, canonical_columns, relative_path, byte_count, content_sha256, canonical_values_sha256, serialization_version, utc_convention, completion_semantics, permitted_period, quality_checks, upstream_reference, provisioning_method, provisioning_version, provisioned_at, provisioning_approval`.

Identity/calendar values must match the exact approved DatasetSpec; permitted_period must be development. Quality checks schema/calendar/finite/positive_prices/nonnegative_volume must each be boolean true. Provenance must name the upstream source/reference, bounded provisioning method/version, UTC provisioning time and independent approval. Include dedicated CSV byte count and SHA-256, canonical-values SHA-256, and independently approved manifest SHA-256; manifest is at most 64 KiB.

The application must independently construct the exact Development DataAccessPolicy with read_allowed true, approved DatasetSpec, absolute root and approved manifest digest. Experiment JSON is a request and cannot grant access. Loader checks grants before IO, manifest scope/hash before CSV open, regular single-link files/no-follow paths, unchanged descriptors before/after reads, byte count, expected timestamps before numeric suffixes, exact complete coverage and both content/value hashes. It rejects extra trailing payload without reading trailing price rows.

### Exact Task 10G-B actions and independent approvals

1. Obtain separate explicit authorization to provision **only the 2,976 January Development candles**, naming the upstream source/artifact and permitted read/download operation, destination data root, extraction bounds, provenance requirements and no overwrite policy. Current synthetic/documentation authorization does not permit this.
2. Prepare a source-specific bounded procedure before touching observations. Prefer an independently approved already isolated January artifact or bounded endpoint/range. For a mixed archive, require an approved timestamp/index-based extraction that never deserializes outside-period price suffixes, stops at the exclusive end and does not load/copy/hash the whole mixed archive. If safe bounded access cannot be demonstrated, stop and obtain an isolated approved source instead. Preserve all upstream raw files. This procedure has not been executed.
3. After provisioning authorization, create a new dedicated canonical artifact and manifest; validate exact count/grid/quality/coverage, hashes, source metadata and file integrity. Obtain independent approval of the resulting manifest digest and exact read grant; provisioning_approval text inside a manifest is not itself a grant.
4. Obtain separate explicit authorization for a narrowly scoped, reviewed/tested change to the **Task 10F unconditional Development gate** and the external application-owned grant mechanism. Even a correctly provisioned CSV and DataAccessPolicy cannot currently make experiment preflight ready. Do not bypass the gate by calling the lower-level loader/runner directly; JSON/CLI flags must not self-unlock.
5. Revalidate denial-before-read tests, frozen fingerprints, bounded reader behavior and OOS isolation following that separately authorized gate change.
6. Obtain explicit authorization to execute the fixed Development smoke configuration on this exact interval, four fixed costs, full fills, funding excluded, no optimization, repeated immutable outputs and engineering reconciliation. Then and only then run Task 10G-B; keep Validation/Final closed. Any future data/dependency scope must be separately authorized.

Missing today: approved source/provisioning permission, dedicated CSV/manifest, approved manifest digest/read policy, authorized gate change, and historical smoke execution permission. No one of these alone resolves all blockers.

## Plotly readiness

`importlib.util.find_spec('plotly')` returned None; provenance and both reporting artifacts record dependency_version null and status unavailable, reason “Optional Plotly dependency is not installed.” Dashboard payload construction succeeded (seven figures: equity, net PnL, drawdown, daily, monthly, gross/net and scenario comparison) without changing finance outputs. Existing tests cover unavailable/unsupported dependencies and mocked supported rendering; those tests do not establish real HTML or browser success.

Minimal later steps, requiring independent installation authorization:

1. Approve and install a pinned compatible **Plotly >=5.9** in this project's existing virtual environment; record the actual version. No other plotting library is needed by this implementation.
2. Verify a completed synthetic run first, then render via `render_verified_dashboard` into a new authorized reporting destination or new run. Never append HTML to or rewrite a sealed run/manifest.
3. Open actual self-contained HTML in a real browser and verify all seven figures and displayed metric/status values against the verified payload, UTC labels, hover/zoom/legend interaction, responsive layout and unavailable gaps/reasons. Check for JavaScript/console errors, duplicate chart IDs, missing assets and external/CDN requests; embedded Plotly JS should permit offline viewing.
4. Confirm rendering leaves ledgers, metrics and deterministic scientific payloads unchanged. Record browser/version, rendering commands and results. Authorize any additional browser automation dependency separately if required.

No HTML file was rendered and no browser verification was performed in Task 10G-A.

## Reproducible independent synthetic checker

The following is the executed Python assertion body. It was passed through `.venv/bin/python -B -c` using a base64 transport to preserve quoting across PowerShell/WSL. From the repository it can equivalently be run with `.venv/bin/python -B - <<'PY'` and the body below, then `PY`. It reads only the two new verified synthetic runs and regenerates their named invented fixture in memory.

```python
import sys,json,gzip,io,time,hashlib
from pathlib import Path
import numpy as np,pandas as pd
sys.path.insert(0,'/home/kerry/projects/quant-research/src')
from quant_research.experiments.artifacts import verify_run
from quant_research.experiments.config import parse_config
from quant_research.experiments.runner import synthetic_policy
t=time.perf_counter();root=Path('/home/kerry/projects/quant-research/.cache/experiments')
runs=[verify_run(root/n,approved_root=root) for n in ["20261014T090843_b29d67b2200d4091b24bc7e51ad9e3ca","20261014T090847_45db5d5a254041999e57c7d0bcd0dae6"]]
a,b=runs
science=[n for n in a.artifacts if n not in ('provenance.json','run_metadata.json')]
assert set(a.artifacts)==set(b.artifacts)
assert all(a.artifacts[n]==b.artifacts[n] for n in science)
def frame(name):
 data=a.artifacts[name]
 if name.endswith('.gz'):data=gzip.decompress(data)
 return pd.read_csv(io.BytesIO(data),float_precision='round_trip')
s=frame('signals.csv')
for col in ('signal_bar_open','signal_bar_close','available_at'):s[col]=pd.to_datetime(s[col],utc=True)
assert len(s)==288 and s.status.iloc[:95].eq('warmup').all() and s.value.iloc[:95].isna().all()
assert s.status.iloc[95:].eq('valid').all()
assert (s.available_at==s.signal_bar_close).all()
assert (s.signal_bar_close-s.signal_bar_open==pd.Timedelta(minutes=15)).all()
config=parse_config(a.artifacts['config.json']);fixture=synthetic_policy(config).synthetic_frame
expected=fixture.close/fixture.close.rolling(96,min_periods=96).mean()-1
np.testing.assert_array_equal(s.value.to_numpy(),expected.to_numpy())
summary={}
for cost in config.to_dict()['cost_scenarios']:
 name=cost['id'];prefix='scenarios/'+name+'/'
 l=frame(prefix+'ledger.csv.gz');d=frame(prefix+'decisions.csv');o=frame(prefix+'orders.csv');f=frame(prefix+'fills.csv')
 for col in ('timestamp','valuation_at','source_signal_available_at','decision_bar_open'):l[col]=pd.to_datetime(l[col],utc=True)
 assert len(l)==288 and len(d)==288
 assert (l.valuation_at-l.timestamp==pd.Timedelta(minutes=15)).all()
 assert l.quantity.iloc[:96].eq(0).all()
 assert l.timestamp.iloc[96].isoformat()=='2020-01-02T00:00:00+00:00'
 active=l.source_signal_available_at.notna()
 assert (l.loc[active,'source_signal_available_at']<=l.loc[active,'timestamp']).all()
 assert (l.loc[active,'decision_bar_open']==l.loc[active,'timestamp']-pd.Timedelta(minutes=15)).all()
 np.testing.assert_allclose(l.quantity,l.quantity.shift(fill_value=0)+l.fill_quantity,rtol=0,atol=1e-12)
 np.testing.assert_array_equal(l.fill_quantity,l.order_quantity)
 assert l.cancelled_quantity.eq(0).all()
 targets=l.applied_target.notna()
 np.testing.assert_allclose(l.loc[targets,'desired_quantity'],l.loc[targets,'applied_target']*l.loc[targets,'pre_trade_equity']/l.loc[targets,'open'],rtol=1e-15,atol=1e-12)
 fills=l.fill_quantity.ne(0)
 np.testing.assert_allclose(l.loc[fills,'fill_price'],l.loc[fills,'open']*(1+np.sign(l.loc[fills,'fill_quantity'])*cost['slippage_bps']/10000),rtol=1e-15)
 np.testing.assert_allclose(l.fee,abs(l.fill_quantity*l.fill_price).fillna(0)*cost['fee_rate'],rtol=1e-14,atol=1e-12)
 np.testing.assert_allclose(l.slippage,(l.fill_quantity*(l.fill_price-l.open)).fillna(0),rtol=1e-14,atol=1e-12)
 np.testing.assert_allclose(l.equity,l.cash+l.quantity*(l.close-l.entry_price),rtol=1e-15,atol=1e-9)
 np.testing.assert_allclose(l.same_path_gross_equity,l.equity+l.cumulative_fees+l.cumulative_slippage,rtol=1e-15,atol=1e-9)
 assert l.funding.eq(0).all() and l.cumulative_funding.eq(0).all() and frame(prefix+'funding.csv').empty
 assert not l.engine_halted.any() and not l.runner_halted.any()
 assert l.terminal_override.sum()==1 and bool(l.terminal_override.iloc[-1])
 assert l.quantity.iloc[-1]==0 and l.applied_target.iloc[-1]==0
 assert len(o)==len(f)==int(fills.sum())
 assert set(f.timestamp)==set(o.timestamp)
 metrics=json.loads(a.artifacts[prefix+'metrics.json']);audit=json.loads(a.artifacts[prefix+'reconciliation.json'])
 assert audit['status']=='passed'
 p=metrics['performance']
 assert p['tail_0.01_signed_mean'] is None and p['tail_0.05_signed_mean'] is None
 daily=frame(prefix+'daily.csv')
 np.testing.assert_allclose(daily['return'],daily.ending_equity/daily.starting_equity-1,rtol=1e-14,atol=1e-15)
 sharpe=daily['return'].mean()/daily['return'].std(ddof=1)*np.sqrt(365)
 np.testing.assert_allclose(sharpe,p['annualized_sharpe'],rtol=1e-14)
 summary[name]=dict(final_equity=p['final_equity'],fees=p['fees'],slippage=p['slippage'],funding=p['funding'],fills=len(f),max_drawdown=p['max_drawdown'],sharpe=p['annualized_sharpe'],turnover=metrics['execution']['turnover'],max_audit_error=max(audit['maximum_absolute_errors'].values()),first_fill=f.timestamp.iloc[0],last_fill=f.timestamp.iloc[-1],last_raw_target=float(l.raw_target.iloc[-1]),last_fill_quantity=float(l.fill_quantity.iloc[-1]))
out=dict(seconds=time.perf_counter()-t,artifact_count=len(a.artifacts),identical_scientific_payloads=len(science),scientific_payload_sha256=hashlib.sha256(b''.join(n.encode()+b'\0'+a.artifacts[n] for n in sorted(science))).hexdigest(),first_valid_signal=s.iloc[95].to_dict(),scenarios=summary,provenance=json.loads(a.artifacts['provenance.json']))
print(json.dumps(out,default=str))

```

## Stop point

Task 10G-A is complete. Historical provisioning/execution, gate changes, dependency installation and real browser rendering remain unperformed and require the separate approvals described above.

# Task 10G-B — Authorized Historical Provisioning and Engineering Smoke Test

Date: 2026-10-14. Repository: `/home/kerry/projects/quant-research` in WSL Ubuntu. Windows checkout left untouched.

## Decision

**ENGINEERING ACCEPTANCE PASSED.**

The authorized January BTCUSDT USD-M perpetual 15-minute artifact contains exactly **2,976** valid candles. The independently registered fixed acceptance experiment completed twice. Both immutable runs verify independently; **45/45 scientific payloads match byte-for-byte**. The full configured regression suite passed **1,317 tests**, and the separate invented-input postmortem suite passed **11 tests** (**1,328 total**, without double-counting the focused subset). All eight frozen Task 7 fingerprints match before and after.

**ECONOMIC ALPHA VALIDATION: NOT ESTABLISHED.** Primary net PnL is **−10,943.41597513 USDT**; the fee-only and higher-slippage scenarios also lose money. Positive zero-cost PnL does not establish profitability. No parameters, scenarios, interval or assumptions were changed in response. Acceptance concerns software correctness, not returns, Sharpe or deployment suitability.

No wider Development experiment, Validation/Final OOS access, mixed-period archive read/hash, optimization, funding acquisition, dependency change, Git initialization/commit/push, paper/live execution or Task 11 was performed. Stop after this report.

## Authoritative review and authorization

Read all six Task 10B documents (target architecture, interface contracts, data/OOS design, acceptance tests, migration plan and risk register), Task 10C–10F implementation reports, Task 10G-A acceptance report and root repository instructions. Inspected actual data contracts/loader, resampling, signal/strategy contracts, modular engine adapter, analytics, artifact publication/verification, reporting, experiment runner, CLI and unchanged acceptance configuration. Gates below follow the source interfaces rather than prior-message assumptions.

Owner authorization is the actual Task 10G-B request supplied in attachment `4c1ff082-a568-4c6f-aa91-ef3e0dbf01a7/Pasted text.txt`. SHA-256 of its original bytes:

`7c4e338ede6638bfc6f88b971c4c8e33ed3e6201386fbbf9eabdd1d769f8f059`.

That request explicitly authorizes January-only acquisition, immutable registration, independent application policy, the fixed historical smoke and its deterministic repeat. This reference is recorded in the dataset manifest and source receipt and pinned in application code. It is not a fabricated approval, a permission field in experiment JSON, or a signed security credential.

Before changing source, the existing frozen SHA-256 manifest was checked: **8/8 matched**. The historical inputs were absent and Task 10F's unconditional Development denial was confirmed in source.

## Source selection and bounded acquisition

Binance's [official public-data documentation](https://github.com/binance/binance-public-data/blob/master/README.md) identifies USD-M futures klines, monthly delivery, the twelve-field kline schema and adjacent SHA-256 checksum files. The reviewed source is the single USD-M BTCUSDT 15m January file, not spot, COIN-M, mark-price klines or a multi-year archive.

Exact upstream objects:

- [January monthly ZIP](https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-01.zip)
- [Adjacent checksum](https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/15m/BTCUSDT-15m-2020-01.zip.CHECKSUM)

Before full acquisition, HEAD requests returned 200 and sizes 139,485 and 90 bytes. The published checksum named exactly `BTCUSDT-15m-2020-01.zip`. A bounded 4,096-byte ZIP tail request (`Range: bytes=135389-139484`) returned **206**, with exact Content-Range `bytes 135389-139484/139485`. Central-directory metadata confirmed exactly one member: `BTCUSDT-15m-2020-01.csv`, uncompressed 334,510 bytes, compressed 139,289 bytes, flags 0, DEFLATE, CRC32 1165230072. No member-price rows were parsed during metadata review.

Only then was the reviewed 139,485-byte monthly ZIP acquired. Its SHA-256 matched the independently fetched upstream value:

`604e91a9db89202e87f10b610cf11d805a2a7915e28a07c53fc7d3921e384480`.

This is the actual upstream checksum, not a value fabricated from the download. The script pins it and rejects a changed source/checksum pending fresh review. Redirects, oversized bodies, changed member metadata or an unhonored range request fail closed; there is no alternate-source or entire-archive fallback.

`scripts/provision_task10g_b.py` is deliberately limited to these two URLs and this interval. It has no path/month arguments or downloader discovery. It verifies every expected millisecond open timestamp **before requesting that row's numeric suffix**, validates the twelve-field schema, exact close timestamp (open + 899,999 ms), numeric validity and OHLCV quality, reads exactly 2,976 rows and rejects trailing content. It neither skips nor sorts, truncates, deduplicates, interpolates, forward-fills or repairs. Reading the sole member to EOF also verifies ZIP CRC.

The provider archive has no header for this 2020 source. Its timestamp units were checked against exact expected UTC millisecond values, rather than inferred from modern spot conventions. The local canonical timestamp denotes bar open; availability is open + 15 minutes. A last permitted January candle may complete at February 1 00:00 UTC; no candle opening in February was acquired or consumed.

Acquisition/provisioning time: **2026-10-14T10:03:36.847962+00:00**. Source response metadata records Last-Modified **2021-06-14 06:12:38 GMT**, ETag `c7635a6139d8c6736a5f9df850b9ef85`, HTTP status, exact URLs, byte counts and source/provisioner identities. ETag is metadata, not substituted for SHA-256.

Retained new, read-only, no-replace source publications:

```text
.cache/task10g_b_provisioning/
  BTCUSDT-15m-2020-01.zip
  BTCUSDT-15m-2020-01.zip.CHECKSUM
  source_metadata.json
```

The original mixed-period historical archive was not located, read, parsed, copied or hashed.

## Dedicated Development artifact and manifest

Artifact ID: `btc_usdm_15m_jan2020_development_v1`.

```text
data/development/BTCUSDT/15m/20200101_20200201/
  ohlcv.csv
  manifest.json
```

| Contract | Observed value |
| --- | --- |
| Instrument/market | BTCUSDT; binance_usdm_perpetual |
| Exact interval | [2020-01-01T00:00:00+00:00, 2020-02-01T00:00:00+00:00) |
| Frequency/count | 15 minutes; 2,976 bars |
| First open | 2020-01-01T00:00:00+00:00 |
| Last open | 2020-01-31T23:45:00+00:00 |
| Canonical columns | timestamp,open,high,low,close,volume |
| CSV byte count | 311,403 |
| Serialization | canonical-ohlcv-v1; aware UTC ISO timestamps; float64 .17g; UTF-8/LF, final LF |
| Calendar/quality | Complete exact grid, ordered/unique; finite positive prices; finite nonnegative volume; valid OHLC relationships; no repair |
| Availability | UTC bar-open; available_at=open+interval |
| Scope attestation | permitted_period=development |

Identities remain separate:

| Identity | SHA-256 |
| --- | --- |
| Upstream ZIP | `604e91a9db89202e87f10b610cf11d805a2a7915e28a07c53fc7d3921e384480` |
| Dedicated CSV content | `02ca4f15e6b81d41dbf8823a854e5ed4f34f282712121771cdf2f6a9292ab255` |
| Canonical values | `02ca4f15e6b81d41dbf8823a854e5ed4f34f282712121771cdf2f6a9292ab255` |
| Dedicated data manifest | `ca80475e35887ef922af015ea1c57f33fe4e3f50882d28f8a0947a9eda208a76` |
| Canonical experiment configuration | `ba3d5384cd4f66476e3e707932facb49b525ea875909ee4f1ba950d2422c1915` |
| Original Development JSON bytes | `5e860a556d46e5821f704da60b64ef182d1026108d793db89a47a126066840af` |
| Provisioner source | `f429cbf861f225434a80cd5dff76eead665f59db0f1dcabaa6b4d7c71f58a4bc` |

CSV content and canonical-values digests coincide because the published CSV uses exactly the canonical-values serialization; the fields are independently checked. Neither is the source ZIP or manifest digest.

The immutable manifest uses the exact existing version-1 field set:
`schema_version, artifact_id, instrument, market, base_minutes, period_start, period_end, first_open, last_open, row_count, canonical_columns, relative_path, byte_count, content_sha256, canonical_values_sha256, serialization_version, utc_convention, completion_semantics, permitted_period, quality_checks, upstream_reference, provisioning_method, provisioning_version, provisioned_at, provisioning_approval`.

All five quality attestations are true booleans. Upstream reference contains the exact URLs, actual upstream checksum, sizes, member/schema and official documentation reference. Method/version identify the exact timestamp-first month parser; time/approval are recorded above.

All validations completed in memory before publication. Destinations were created exclusively. Files were fsynced and published by atomic no-replace links, then staging links removed and directory fsynced; the validated manifest was published last. CSV/manifest permissions are **0444**. Reuse/overwrite fails rather than refreshing a digest. These are local application integrity safeguards and advisory file permissions, not WORM storage.

Independent revalidation through the unchanged bounded loader reproduced all 2,976 rows and the exact canonical digest in **0.662031 s**. A recording guard observed only:
`development/BTCUSDT/15m/20200101_20200201/manifest.json` (grant check and loader check), then the approved adjacent `ohlcv.csv`. The dataset and manifest were revalidated again unchanged after all runs/tests.

## Minimum Development-gate transition

Changed only two pre-existing nonfrozen files:

- `src/quant_research/experiments/runner.py`: Development preflight now defaults to BLOCKED without a supplied independent grant; a supplied grant must pass the new exact registration and metadata checks. Historical Markdown is labeled correctly, and synthetic fixture seed is null for real data.
- `scripts/run_experiment.py`: constructs only the registered application policy for Development. No new permission, path, download or unlock flag was introduced. Validate-only checks config/grant/manifest metadata without market parsing or execution.

Added:

- `src/quant_research/experiments/development.py`: explicit independent registration of the project/data root, owner request digest, unchanged canonical smoke-config digest, approved manifest digest and content/value digest.
- `scripts/provision_task10g_b.py`: the reviewed one-month provisioning operation.
- `tests/experiments/test_development_grant.py` and `tests/data/test_task10g_b_provisioning.py`: 44 new tests using invented temporary inputs.

The registration permits only the exact project root, exact config (including all costs, seed, reporting, disabled research and schedules), exact artifact paths/spec and approved hashes. Changing any parameter, scenario, month, artifact ID, path or root denies before metadata/price parsing as appropriate. An absent, denied, mismatched or caller-invented policy cannot make preflight ready. JSON cannot self-grant, and there is no general Development or OOS unlock.

The factory validates the independently pinned manifest through no-follow single-link regular-file access before returning DataAccessPolicy; runner preflight repeats the registration check. The existing loader repeats manifest validation before opening CSV and verifies byte count, timestamp-before-suffix calendar, content/value hashes and before/after descriptor identity. No unrestricted storage loader is used. Supplied funding is impossible in this fixed excluded-funding configuration.

An initial focused test exposed Linux symlink denial as OSError errno 40 rather than the test's expected PermissionError. Access was already denied; no price parsing or historical execution occurred. The CLI/preflight now normalize filesystem errors to explicit denial/BLOCKED. The test retains the no-follow boundary and checks actual OS denial plus BLOCKED; an additional CLI symlink-denial test verifies no execution. The initial failure is recorded below rather than omitted. All final focused/full/acceptance checks passed.

Synthetic fixture, strategy, fill logic, accounting and valid synthetic execution behavior remain unchanged. Existing synthetic deterministic, denial, reporting, funding, halt and frozen-equivalence tests passed. No frozen file, existing loader, execution engine, strategy, alpha, analytics or artifact primitive was edited.

## Actual commands, exits and runtimes

Commands ran in the existing WSL virtual environment from this repository. PowerShell transported them through `wsl.exe -d Ubuntu -u kerry --exec`; timing below excludes WSL startup. Python `-B` and pytest no-cache prevent bytecode/cache writes. Full regression ran concurrently with the two historical smokes, so these are measured wall times, not isolated benchmarks.

```sh
.venv/bin/python -B -m pytest tests/data/test_task10g_b_provisioning.py -q -p no:cacheprovider --basetemp /tmp/quant-task10gb-provision
.venv/bin/python -B scripts/provision_task10g_b.py

# Initial focused command (one filesystem exception assertion failure):
.venv/bin/python -B -m pytest tests/experiments tests/data/test_task10g_b_provisioning.py tests/data/test_access.py tests/data/test_resampling.py tests/backtest/test_modular_runner.py tests/backtest/test_modular_equivalence.py tests/analytics -q -p no:cacheprovider --basetemp /tmp/quant-task10gb-focused

# Final focused command:
.venv/bin/python -B -m pytest tests/experiments tests/data/test_task10g_b_provisioning.py tests/data/test_access.py tests/data/test_resampling.py tests/backtest/test_modular_runner.py tests/backtest/test_modular_equivalence.py tests/analytics -q -p no:cacheprovider --basetemp /tmp/quant-task10gb-focused-final

.venv/bin/python -B scripts/run_experiment.py --config configs/acceptance/close_sma96_sign_development.json --mode development --validate-only
.venv/bin/python -B scripts/run_experiment.py --config configs/acceptance/close_sma96_sign_development.json --mode development
.venv/bin/python -B scripts/run_experiment.py --config configs/acceptance/close_sma96_sign_development.json --mode development

.venv/bin/python -B -m pytest -q -p no:cacheprovider --basetemp /tmp/quant-task10gb-full
.venv/bin/python -B -m pytest .cache/task8a_postmortem/test_postmortem.py -q -p no:cacheprovider --basetemp /tmp/quant-task10gb-postmortem
```

| Operation | Actual result | Test-reported runtime | Subprocess wall time |
| --- | --- | ---: | ---: |
| Provisioning tests before acquisition | 19 passed; exit 0 | 0.54 s | Not separately instrumented |
| January provisioning | 2,976 rows; exit 0 | — | 0.946936 s |
| Initial focused suite | 1 failed, 468 passed; exit 1 | 84.00 s | 85.384423 s |
| Final focused suite | 470 passed; exit 0 | 71.44 s | 73.098916 s |
| Registered validate-only | VALID; exit 0 | — | 0.803039 s |
| Historical run A | COMPLETED; exit 0 | — | 17.776939 s |
| Historical run B | COMPLETED; exit 0 | — | 22.066017 s |
| Full configured suite | 1,317 passed; exit 0 | 108.36 s | 109.333604 s |
| Separate postmortem suite | 11 passed; exit 0 | 0.50 s | 0.802321 s |
| Independent two-run acceptance checker | PASS | — | 0.654319 s inside Python |

Final suites have no failures/skips/warnings reported. All 44 added tests are included in the full suite. Focused tests cover independent grants, unchanged synthetic behavior, denied requests before IO, adversarial manifest/path/input handling, exact engine/accounting behavior and immutable artifacts. The separate postmortem tests use invented inputs and pure computations; the historical saved-ledger analysis entry point was not invoked.

Recorded environment: Python 3.11.17, NumPy 2.4.6, pandas 3.0.6, pytest 9.1.1. Plotly remains absent. Git SHA is explicitly null with “Git metadata unavailable.” No dependency lock/package or Git changes were made.

## Fixed historical experiment and results

Used unchanged `configs/acceptance/close_sma96_sign_development.json`: SMA96 + SignStrategy, 15-minute signals/rebalances/execution, initial equity 100,000 USDT, full fills, next-open fills, terminal flatten_last_open, halt_on_nonpositive_mark, funding excluded. No stop-loss, take-profit, research labels, bootstrap or optimization.

The four approved costs ran in the fixed order against identical bars and one shared causal SignalFrame, with a fresh strategy/account for each scenario.

| Scenario | Fee rate | Slippage |
| --- | ---: | ---: |
| primary | 0.0004 | 1 bp |
| zero_cost | 0 | 0 bp |
| fee_only | 0.0004 | 0 bp |
| higher_slip | 0.0004 | 2 bp |

| Scenario | Final equity USDT | Net PnL USDT | Total return | Orders | Fills | Cumulative fees USDT | Cumulative slippage USDT |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| primary | 89056.58402487 | -10943.41597513 | -10.94341598% | 1945 | 1945 | 11921.97235407 | 2980.49312811 |
| zero_cost | 104113.47547054 | 4113.47547054 | 4.11347547% | 1845 | 1845 | 0.00000000 | 0.00000000 |
| fee_only | 91884.71961284 | -8115.28038716 | -8.11528039% | 1881 | 1881 | 12101.49280206 | 0.00000000 |
| higher_slip | 86314.58530077 | -13685.41469923 | -13.68541470% | 1852 | 1852 | 11746.01383758 | 5873.00707614 |

Funding cash flow is exactly 0 in all four runs, with empty funding tables and label **“trading-cost-adjusted, excluding funding.”** This is an explicit exclusion, not a claim that actual January funding was zero.

| Scenario | Minimum close equity USDT | Maximum close drawdown | Annualized daily Sharpe | Total turnover | Executed notional USDT | Maximum absolute audit residual USDT |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| primary | 83388.30461868 | 24.46080846% | -1.904556124 | 312.195091091 | 29804930.88517817 | 5.675246939063072e-10 |
| zero_cost | 94406.25415190 | 17.58132915% | 1.118159372 | 312.094628517 | 32142609.44728608 | 7.130438461899757e-10 |
| fee_only | 85485.28609627 | 22.79373547% | -1.352978444 | 312.173687644 | 30253732.00513939 | 2.764863893389702e-10 |
| higher_slip | 81342.08876621 | 26.09242511% | -2.430958417 | 312.216652610 | 29365034.59396007 | 4.0745362639427185e-10 |

All scenarios have 153 direction reversals. Cost-driven differences in actual equity, resizing, holdings, order counts and PnL are expected. Small exact resizes are retained under the frozen engine; no trading epsilon or order-count normalization was introduced. Fills are not interpreted as completed round trips.

All four reconciliations report passed for **2,976 rows** each. Largest absolute residual is **7.130438461899757e-10 USDT**, below `2e-7 + 1e-10 × max(initial_equity, abs(expected))`. This is an audit tolerance only. Performance cost totals are cumulative account sums; execution/calendar costs are row sums and can differ at normal floating-point summation precision, within that bound.

## Historical acceptance evidence

1. **Scope/identity:** both run provenances and independently verified data match the exact artifact, manifest and configuration digests above; no preceding warmup or future support was supplied.
2. **SMA96:** all 2,976 signal rows are retained, first 95 unavailable/warmup, first valid index 95. Independently recomputed every valid value using explicit 96-close NumPy windows, including the current completed close. Maximum difference **4.440892098500626e-16**; all signs agree exactly. This numerical reference tolerance does not alter trading decisions.
3. **Availability and first fill:** first valid signal bar opens **2020-01-01 23:45 UTC**, completes/is available **2020-01-02 00:00 UTC**, value **−0.0022995431914574205**. Holdings remain zero through row 95. All four first fills occur at next open **index 96**, January 2 00:00 UTC.
4. **Timing/causality:** every source availability is at/before its boundary decision; engine-facing decision bar is T−15m. Every valuation is bar open +15m. Regression confirms completed-only strategy context, independent schedules and future-perturbation invariance of earlier signals/decisions/orders/fills/ledgers. No labels enter the backtest.
5. **Full-fill quantities:** independently checked all **11,904** ledger rows: q_new = q_old + fill; fill equals order quantity, cancellation is zero; desired quantity = effective target × pre-trade equity / reference open. Persisted orders/fills join on the same timestamps, and their quantities/prices match the ledgers.
6. **Costs/accounting:** independently checked fill price = open × (1 + sign(fill) × bps/10,000), fee = abs(fill × fill price) × fee rate, slippage = fill × (fill price − open), equity = cash + quantity × (close − entry), and same-path gross = net equity + cumulative fees + cumulative slippage. Published audits additionally check local/aggregate, side attribution, funding, turnover and independent shadow accounting.
7. **Funding:** no events supplied or posted; excluded assumption is explicit everywhere. No funding dataset was read.
8. **Terminal/solvency:** all four scenarios completed without runner/engine halt, null halt_at/reason, strictly positive equity, and zero residual quantity. Last-open override is exactly once at **2020-01-31 23:45 UTC**, effective target 0 despite raw target +1. It charges normal closing costs. Final valuation at February 1 00:00 UTC belongs to the last January candle; no February opening/candle/fill is used.
9. **Analytics:** 31 UTC daily observations include the flat initial warmup day; one monthly/annual observation covers the supplied interval. Independently checked daily close-equity ratios, total return and Sharpe using daily sample standard deviation (ddof=1) × sqrt(365). Whole-period positive-equity statuses are available. One-percent daily tail mean/loss magnitude is null with “unavailable: insufficient tail observations”; five-percent tail status is available. Unavailable/deferred metrics are not converted to zero.
10. **Halt edge cases:** this historical sample did not trigger insolvency. Passed synthetic tests retain residual inventory, latch nonpositive unfunded/funded/post-fill/close marks, suppress terminal orders on halt and retain valuation/funding and unavailable-return statuses. No historical halt is invented.
11. **Immutability/repeatability:** both newly finalized runs pass marker/manifest/exact file-list/checksum verification; every scientific payload agrees exactly as detailed next.
12. **Preservation/OOS:** unchanged fixed parameters, eight frozen files and fingerprint manifest; only the one registered January artifact is eligible. Validation/Final remain closed.

Primary first fill: **−13.893577971454254 BTC**, reference **7,197.57**, execution **7,196.850243**, fee **39.996 USDT**, slippage **9.999999999997847 USDT**.

Final terminal fills (all timestamps January 31 23:45 UTC):

| Scenario | Signed closing fill BTC | Execution price | Closing fee USDT | Closing slippage USDT | Final BTC | Status |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| primary | -9.481809313374 | 9396.120294 | 35.636888365293 | 8.910113102626 | 0 | completed; no halt |
| zero_cost | -11.079366894597 | 9397.060000 | 0.000000000000 | 0.000000000000 | 0 | completed; no halt |
| fee_only | -9.781941182468 | 9397.060000 | 36.768595283248 | 0.000000000000 | 0 | completed; no halt |
| higher_slip | -9.190789271368 | 9395.180588 | 34.539649980301 | 17.273279646082 | 0 | completed; no halt |

Same-path gross follows the actual cost-affected holdings; zero_cost is separately resized. They are not equivalent counterfactuals. No positive-profit or minimum-Sharpe hurdle was applied.

## Immutable outputs and exact determinism

New runs only:

- `.cache/experiments/20261014T101141_7253afdb18304cc3a5bf7eb388e7b4e6`
- `.cache/experiments/20261014T101159_b2615aab7a4d4566a500d51aa33eda76`

Each contains **47 payloads plus manifest.json and COMPLETED (49 files)**. Required payloads include canonical config, signal/provenance/metadata/report/dashboard records, and ten per-scenario files (decisions, orders, fills, funding, ledger, daily/monthly/annual, metrics and reconciliation). Plotly absence is a clean unavailable result, so no report.html is present.

Every run was verified independently using `verify_run`, including exact file lists, marker-bound manifest SHA-256, all byte counts/digests and regular-file checks.

| Run | Run-manifest SHA-256 |
| --- | --- |
| A | `e4cb35c0058e05b26d7d2e54a3ff379fe16ac126a92a961aa1bd71ab71702fe4` |
| B | `e963654d4f7ee71f61249f1c1b4db47f084457df9ee091a26f6308d96bfada30` |

All **45 scientific payloads** marked scientific in the manifests match byte-for-byte, including fixed-mtime gzip ledgers and financial reporting payloads. Supplemental comparison digest:

`a5594932ee06118dd5a6e1f26f4fd22dfb176927e7a99a7615c4dca3391edd9e`.

Computation: sorted scientific artifact names (UTF-8), NUL, then exact bytes, concatenated and SHA-256 hashed. Per-artifact manifests remain authoritative.

Among the 47 payloads, **only run_metadata.json differs**, because its run_id changes. Provenance bytes, source/environment/config/data identities are identical. Run manifests differ in run_id/created_at and the operational metadata checksum; COMPLETED markers consequently differ. These are recorded operational differences, not nondeterministic scientific outcomes.

The marker/verified manifest determines trusted success. Stored computation/planned-completion state alone is not a publication seal.

## Frozen fingerprints and preservation

Compared against the existing `docs/research/task7b2a_fingerprints.json` before changes and after implementation, tests and both runs; expected hashes were never regenerated.

| Frozen file | Expected/observed SHA-256 | Before | After |
| --- | --- | --- | --- |
| `docs/research/task7b2a_backtest_protocol.md` | `2ed8c1ed99a2e0c158a07399bbfa9a6bb2232cdde6b8c73362bfc9a0b8a6619d` | MATCH | MATCH |
| `docs/research/task7b2a_config.json` | `12dd75c63eba9051e868b3473219e989db3a3abad9592a7bea5650f42bf6f2f2` | MATCH | MATCH |
| `src/quant_research/backtest/config.py` | `6f13c87449ee633478ed66176f394bb7bc8d45e239eef867ebf5b144c3953c91` | MATCH | MATCH |
| `src/quant_research/backtest/execution.py` | `5d27aa220abaa1379443033c731ee29e68446c05103945f70072e9d93c23def5` | MATCH | MATCH |
| `src/quant_research/backtest/ledger.py` | `b2436c643b423df99b958107d5a6a99469932cfe3e6c9646e82d64b0f6e3539a` | MATCH | MATCH |
| `src/quant_research/research/features.py` | `026dc100dea8c68914a2429894cee8cdaa7710dec4111ea931528a3af08adf22` | MATCH | MATCH |
| `src/quant_research/research/periods.py` | `fba583bf704e69d9b54dc4f0419e9f3c93c64bb98b6a3fd574783af3881cb4c8` | MATCH | MATCH |
| `src/quant_research/research/rolling_rank.py` | `3c41930325c5378f69a617703e2c989c4f66bb4d30c03b72d51f374dc194f7b8` | MATCH | MATCH |

A current-task baseline of 120 pre-existing source/test/script/doc/config/root files confirms **118 unchanged**, with changes limited to the reviewed runner/CLI pair. Both acceptance JSON files, frozen manifest, root instructions and pyproject are unchanged. The newly added report follows that baseline check. Registered January CSV/manifest remain unchanged and mode 0444 after testing.

Existing legacy experiments and historical outputs were neither overwritten nor used as an oracle. Their market blobs were not reopened/hashed merely to claim preservation. Every new output uses an exclusive fresh directory. No Windows source/data, Git history, dependencies, frozen execution/ledger/config/feature/period/rank source or previous architecture report was changed.

## OOS isolation and remaining limitations

The acquisition URLs, ZIP member, parser calendar, DatasetSpec, registered absolute root, config digest, independent manifest/content digests and loader's timestamp-before-numeric sequence all agree on January only. New grant tests deny changed months/paths/costs/configs, missing/mismatched policies, malformed/out-of-scope manifests and unsafe links before market parsing/execution. Existing tests prove that unexpected/out-of-range/trailing timestamps do not request forbidden price suffixes. These adversarial tests use invented temporary inputs, never real OOS observations.

No Validation 2025 or Final 2026 price observations, original mixed archive, broader Development file or saved historical market ledger was read. The app has no OOS unlock option, arbitrary dataset root override, download fallback or label-tail extension.

Limitations remain explicit:

- Full fills, constant fees/slippage, one linear contract, no order book/capacity modeling and excluded historical funding are engineering assumptions.
- Halt-on-nonpositive-mark is not exchange liquidation, margin, bankruptcy or production execution risk management.
- January 2020 is a Development engineering sample, not an alpha-selection study or OOS proof. Returns and annualized metrics do not justify deployment; negative cost-inclusive results led to no tuning.
- Upstream archival delivery was later than the candle period and may reflect provider corrections. No point-in-time archive publication guarantee, signed upstream attestation or live feed latency validation is claimed.
- Local hashes, no-follow descriptors, no-replace publication and advisory read-only files are not a malicious-Python/privileged-user sandbox, signed approval service or WORM store.
- Registration remains pinned to this root/config/artifact. Relocation, replacement data or broader research requires separate reviewed authorization; it must not auto-update digests.
- Determinism was measured in the recorded unchanged environment; cross-platform numeric/compression identity is not claimed.
- Plotly remains absent; HTML/browser rendering is unavailable. Round-trip win rate/profit factor/holding time, Sortino and BTC benchmark retain their explicit deferred contracts. No substitute calculations or dependencies were introduced.
- Git metadata is unavailable; recorded source hashes/environment preserve local identity without inventing a commit.

## Reproducible independent acceptance checker

The following actual assertion body was transported through Python `-B -c` using base64 solely for PowerShell/WSL quoting. From this repository, the equivalent command is `.venv/bin/python -B - <<'PY'`, followed by this body and closing `PY`. It only reads the two new verified January output runs and performs calculations; it does not replay a backtest, open broader data or change parameters.

```python
import sys,json,gzip,io,time,hashlib,math
from pathlib import Path
import numpy as np,pandas as pd
sys.path.insert(0,'/home/kerry/projects/quant-research/src')
from quant_research.experiments.artifacts import verify_run
from quant_research.experiments.config import parse_config
t=time.perf_counter();root=Path('/home/kerry/projects/quant-research/.cache/experiments')
a,b=[verify_run(root/n,approved_root=root) for n in ["20261014T101141_7253afdb18304cc3a5bf7eb388e7b4e6","20261014T101159_b2615aab7a4d4566a500d51aa33eda76"]]
assert set(a.artifacts)==set(b.artifacts)
science=[n for n,d in a.manifest['artifacts'].items() if d['scientific']]
assert all(b.manifest['artifacts'][n]['scientific'] for n in science)
assert all(a.artifacts[n]==b.artifacts[n] for n in science)
def frame(name):
 raw=a.artifacts[name]
 if name.endswith('.gz'):raw=gzip.decompress(raw)
 return pd.read_csv(io.BytesIO(raw),float_precision='round_trip')
s=frame('signals.csv')
for col in ('signal_bar_open','signal_bar_close','available_at'):s[col]=pd.to_datetime(s[col],utc=True)
assert len(s)==2976
assert s.status.iloc[:95].eq('warmup').all() and s.value.iloc[:95].isna().all()
assert s.status.iloc[95:].eq('valid').all()
assert s.available_at.equals(s.signal_bar_close)
assert (s.signal_bar_close-s.signal_bar_open==pd.Timedelta(minutes=15)).all()
config=parse_config(a.artifacts['config.json'])
assert hashlib.sha256(config.canonical_bytes).hexdigest()=='ba3d5384cd4f66476e3e707932facb49b525ea875909ee4f1ba950d2422c1915'
close=frame('scenarios/primary/ledger.csv.gz').close.to_numpy()
reference=np.array([np.nan if i<95 else close[i]/np.mean(close[i-95:i+1])-1 for i in range(len(close))])
np.testing.assert_allclose(s.value,reference,rtol=0,atol=2e-15,equal_nan=True)
np.testing.assert_array_equal(np.sign(s.value.iloc[95:]),np.sign(reference[95:]))
summary={}
for cost in config.to_dict()['cost_scenarios']:
 name=cost['id'];prefix='scenarios/'+name+'/'
 l=frame(prefix+'ledger.csv.gz');d=frame(prefix+'decisions.csv');o=frame(prefix+'orders.csv');f=frame(prefix+'fills.csv')
 for col in ('timestamp','valuation_at','source_signal_available_at','decision_bar_open'):l[col]=pd.to_datetime(l[col],utc=True)
 assert len(l)==len(d)==2976
 np.testing.assert_array_equal(l.close.to_numpy(),close)
 assert l.timestamp.iloc[0]==config.dataset.start_inclusive and l.timestamp.iloc[-1]==config.dataset.end_exclusive-pd.Timedelta(minutes=15)
 assert l.valuation_at.iloc[-1]==config.dataset.end_exclusive
 assert (l.valuation_at-l.timestamp==pd.Timedelta(minutes=15)).all()
 assert l.quantity.iloc[:96].eq(0).all()
 assert f.timestamp.iloc[0]=='2020-01-02T00:00:00+00:00'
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
 np.testing.assert_array_equal(f.quantity,l.loc[fills,'fill_quantity'])
 np.testing.assert_array_equal(f.price,l.loc[fills,'fill_price'])
 assert len(o)==len(f)==int(fills.sum()) and set(f.timestamp)==set(o.timestamp)
 assert l.funding.eq(0).all() and l.cumulative_funding.eq(0).all() and frame(prefix+'funding.csv').empty
 assert not l.engine_halted.any() and not l.runner_halted.any() and l.equity.gt(0).all()
 assert l.terminal_override.sum()==1 and bool(l.terminal_override.iloc[-1])
 assert l.quantity.iloc[-1]==0 and l.applied_target.iloc[-1]==0
 metrics=json.loads(a.artifacts[prefix+'metrics.json']);audit=json.loads(a.artifacts[prefix+'reconciliation.json'])
 assert audit['status']=='passed'
 p=metrics['performance'];assert p['valid_positive_equity'] and p['total_return_status']=='available'
 assert p['tail_0.01_signed_mean'] is None and p['tail_0.01_status'].startswith('unavailable')
 assert p['tail_0.05_status']=='available'
 daily=frame(prefix+'daily.csv');monthly=frame(prefix+'monthly.csv')
 assert len(daily)==31 and len(monthly)==1
 np.testing.assert_allclose(daily['return'],daily.ending_equity/daily.starting_equity-1,rtol=1e-14,atol=1e-15)
 sharpe=daily['return'].mean()/daily['return'].std(ddof=1)*np.sqrt(365)
 np.testing.assert_allclose(sharpe,p['annualized_sharpe'],rtol=1e-14)
 np.testing.assert_allclose(p['total_return'],l.equity.iloc[-1]/100000-1,rtol=1e-14)
 summary[name]=dict(final_equity=p['final_equity'],net_pnl=p['net_pnl'],total_return=p['total_return'],
  fees=p['fees'],slippage=p['slippage'],funding=p['funding'],orders=len(o),fills=len(f),
  executed_notional=metrics['execution']['total_executed_notional'],reversals=metrics['execution']['reversals'],
  max_drawdown=p['max_drawdown'],sharpe=p['annualized_sharpe'],turnover=metrics['execution']['turnover'],
  max_audit_error=max(audit['maximum_absolute_errors'].values()),first_fill=f.iloc[0].to_dict(),
  last_fill=f.iloc[-1].to_dict(),last_raw_target=float(l.raw_target.iloc[-1]),
  residual=float(l.quantity.iloc[-1]),minimum_equity=float(l.equity.min()),runner_halted=metrics['scenario']['runner_halted'],
  engine_halted=metrics['scenario']['engine_halted'],halt_at=metrics['scenario']['halt_at'],
  halt_reason=metrics['scenario']['halt_reason'],status=metrics['scenario']['status'],
  tail_0_01=p['tail_0.01_status'],tail_0_05=p['tail_0.05_status'])
provenances=[json.loads(v.artifacts['provenance.json']) for v in (a,b)]
for pv in provenances:
 assert pv['dataset']['source_identity']=='02ca4f15e6b81d41dbf8823a854e5ed4f34f282712121771cdf2f6a9292ab255'
 assert pv['dataset']['approved_manifest_sha256']=='ca80475e35887ef922af015ea1c57f33fe4e3f50882d28f8a0947a9eda208a76'
 assert pv['dataset']['quality']['access_verified'] and pv['mode']=='development'
 assert pv['dataset']['fixture_seed'] is None
out=dict(seconds=time.perf_counter()-t,artifact_count=len(a.artifacts),scientific_payloads=len(science),
 scientific_payload_sha256=hashlib.sha256(b''.join(n.encode()+b'\0'+a.artifacts[n] for n in sorted(science))).hexdigest(),
 differing_artifacts=[n for n in a.artifacts if a.artifacts[n]!=b.artifacts[n]],
 first_valid_signal=s.iloc[95].to_dict(),explicit_window_max_error=float(np.nanmax(abs(s.value-reference))),
 scenarios=summary,provenance=provenances[0],reporting=json.loads(a.artifacts['reporting.json']),
 manifest_digests=[hashlib.sha256((root/n/'manifest.json').read_bytes()).hexdigest() for n in ["20261014T101141_7253afdb18304cc3a5bf7eb388e7b4e6","20261014T101159_b2615aab7a4d4566a500d51aa33eda76"]])
print(json.dumps(out,default=str))

```

## Stop point

Task 10G-B is complete: **ENGINEERING ACCEPTANCE PASSED**, with no economic alpha validation claim. No longer-term alpha research, OOS validation, Binance paper/live trading or Task 11 is started.

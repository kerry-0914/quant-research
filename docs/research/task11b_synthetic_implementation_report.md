# Task 11B: synthetic 4H momentum implementation

Status: **SOFTWARE ENGINEERING ACCEPTANCE PASSED** on invented synthetic inputs. **STATISTICAL INFERENCE VALIDITY UNESTABLISHED. ECONOMIC ALPHA VALIDATION NOT PERFORMED.** Historical research remains blocked pending separate authorization and methodological review.

## Scope and authoritative review

Implementation and invented synthetic observations only, in /home/kerry/projects/quant-research. Task 11A is authoritative. Reviewed its complete design, all six Task 10B documents (target architecture, interface contracts, data/OOS design, acceptance tests, migration plan and risk register), and Task 10C, 10D, 10E, 10F, 10G-A, 10G-B and 10H reports against the actual interfaces. Earlier engineering/historical outcomes are context, not new empirical evidence.

No historical observations, raw archives, saved market ledgers, old G-B/H scientific payloads or OOS observations were opened. No downloads, historical study, parameter selection, dependency installation or Git history operation was performed. The new research path never constructs a Strategy or Account, calls a backtest or generates trading PnL. The required existing regression suite separately exercises unchanged trading components on invented fixtures. Existing execution code, experiment runners, access grants and reporting entry points were preserved.

## Implemented interfaces

| New component | Responsibility |
| --- | --- |
| alphas/time_series_momentum.py | TimeSeriesMomentumAlpha; five allowed N, completed 240-minute AlphaSpec, raw frozen trailing_momentum |
| research/momentum_study.py | H conversion, original-base targets, timestamp-aligned 25-cell primary/secondary study and support audit |
| research/momentum_diagnostics.py | All-five means/medians, global bins, annual/slot summaries, ties, zeros, baseline comparisons and ACF |
| research/momentum_inference.py | Explicit shared noncircular paired MBB, reranked IC family bands, re-estimated spread quintiles, strict failure records |
| research/momentum_coverage.py | Four invented population-known behavior/calibration diagnostics |
| experiments/momentum_config.py | Strict fixed study configuration and independent named in-memory synthetic fixture policy |
| experiments/momentum_runner.py | Research-only orchestration, frozen/source checks, immutable publication and verification |
| scripts/research_4h_momentum.py | Config validation and synthetic-only execution; no historical/OOS/backtest switch |
| scripts/research_4h_coverage.py | Sealed invented Monte Carlo diagnostic artifacts |
| configs/research/task11b_momentum_synthetic.json | Fixed full acceptance configuration |
| tests/research/test_momentum_11b*.py | Independent arithmetic, timing, resampling, inference, immutability and denial tests |

Paths in the component table are relative to src/quant_research unless scripts/, configs/ or tests/ is shown. The Alpha is constructed explicitly by the new research runner; no existing strategy/config registry needed modification. No additional general-purpose execution or authorization infrastructure was introduced.

Reused unchanged: DatasetSpec, DataAccessPolicy, load_dataset, ValidatedBars, completed_bars, AlphaSpec, SignalFrame, signals_from_values, trailing_momentum, NextOpenCloseTarget, evaluate, return_distribution, rank_contribution, lag_autocorrelation, BootstrapSpec, moving_block_indices, weighted average-rank/correlation arithmetic, RunWriter and verify_run. Existing public per-cell evaluation preserves exact signal-ID target matching; cross-N common support is formed independently by timestamps and validated source values.

## Exact definitions and timing

N=(3,6,12,18,42), H_4H=(1,2,3,6,12): the complete N-major 25-cell family, without choosing a champion.

M_t(N)=C_t/C_(t-N)-1 on completed UTC 4H candles. A candle opens at t in UTC slots 00,04,08,12,16,20 and becomes available at t+4h. Exactly N initial values are warmup, first valid index N, with N+1 closes required. Zero momentum is valid. No prior-period warmup. Invalid/nonfinite observations, missing calendars and partial 4H groups fail rather than being repaired or omitted. Prefix and future-perturbation tests compare signal values, timestamps and identities.

R_t(H)=C_(t+H)/O_(t+1)-1. Existing NextOpenCloseTarget is called unchanged on the original 15-minute base with H_base=16*H_4H=(16,32,48,96,192). Entry is at the next 4H open, t+4h; exit is t+4h+4h*H. The last H signal rows are unsupported, with no next-period label access. Targets are retrospective gross price labels excluding costs/funding, not contemporaneous features or trading returns.

For K complete 4H candles, secondary cell count is K-N-H. Primary support is t indices 42 through K-13 inclusive, K-54 timestamps in every cell. Original signal IDs remain attached; different N are never joined by ID or arbitrary row position. Support audit records raw overlapping warmup/tail statuses and disjoint primary exclusions. Annual groups use signal-bar-open year and retain within-period cross-year exits.

Average-rank Spearman is primary; Pearson is descriptive. Global sample pd.qcut(...,5,duplicates="raise") memberships are computed separately on primary and secondary samples, then held fixed for annual/UTC-slot conditioning. Bins are retrospective research descriptions. No yearly refitting, tie jitter or dropped duplicate edges. All five buckets report mean/median in decimal and bps; fewer than two observations yields an explicit unavailable status. Mean and median Q5-Q1, unconditional mean/median, conditional positive/negative/zero momentum, positive/negative/zero target fractions, unique/tie/zero counts and maximum ties are retained.

Directional denominators exclude zero momentum or target; report excluded counts, sign hit, always-positive, always-negative, retrospective majority direction, advantages and balanced accuracy (unavailable without both target signs). These baselines do not represent implementable forecasts. Dependence diagnostics use lags (1,2,3,6,12,24,42,54,126,252) in 4H units for momentum, labels and rank products; rank products are not influence functions or ESS estimates.

## Joint inference

Prescribed full settings: B=10,000, seed=20261015, primary L=126 followed by sensitivity L=54 and L=252. Noncircular overlapping source blocks, ceil(n/L) sampled starts, final block truncated to n. Every draw's paired timestamp indices are shared across all five Alpha and five label columns, hence all 25 cells. Average ranks are recomputed with actual resample multiplicities. Tests compare against expanded resamples and direct pandas average ranks, including ties.

For each draw b, D_b=max_j |rho_star_bj-rho_hat_j| across all 25 cells; q is the linear empirical .95 quantile; each simultaneous band is [rho_hat_j-q,rho_hat_j+q], without clipping or studentization. This is a single-step max-deviation proposal, not Romano-Wolf stepdown, a null p-value or a finite-sample coverage guarantee. The full family and dependence sensitivity flags are reported; no favorable L/cell is selected.

For spreads, pd.qcut quintiles and means/medians are recomputed inside each paired draw. Pointwise linear .025/.975 percentiles are exploratory. Undefined observed or draw IC stops the whole family request and records the first invalid draw; no retries or omitted draws. A failed spread draw terminates that spread request with no partial spread draws/intervals while independently valid IC computation can finish. Failure artifacts cannot masquerade as completed scientific runs.

Each length records ordered grid, B/seed/n/L, block semantics, RNG/NumPy identity, timestamp digest and a SHA-256 plan digest over canonical header plus all sampled index vectors serialized little-endian int64. Saved block starts plus the documented truncation reconstruct all draws. Scientific outputs include all IC draws and, when valid, spread draws and intervals.

## Verification results

All commands ran from /home/kerry/projects/quant-research using the existing .venv; no dependency changes. Timings are measured subprocess wall seconds; pytest reports its own slightly shorter timing.

| Check / exact command | Result | Wall seconds |
| --- | --- | --- |
| .venv/bin/python -m pytest tests/research/test_momentum_11b.py tests/research/test_momentum_11b_extra.py -q | 29 passed (pytest 66.19s) | 67.130 |
| .venv/bin/python scripts/research_4h_momentum.py --config configs/research/task11b_momentum_synthetic.json | COMPLETED; 30,000 IC + 30,000 valid spread draws | 214.867 |
| .venv/bin/python scripts/research_4h_momentum.py --config configs/research/task11b_momentum_synthetic.json | COMPLETED; identical prescribed settings | 208.408 |
| .venv/bin/python scripts/research_4h_coverage.py | 80/80 IC requests computed; tied spreads explicitly failed | 60.023 |
| .venv/bin/python -m pytest -q | 1,349 passed (pytest 154.03s) | 155.053 |
| .venv/bin/python -m pytest .cache/task8a_postmortem/test_postmortem.py -q | 11 passed (pytest 0.46s) | 0.761 |

Small arithmetic tests preceded the full settings (initial 21 tests, then 25); the final expanded focused run had 29 tests. The regression count includes those 29. No skipped, xfailed or failed tests were reported. Separately applicable .cache/task8a_postmortem tests use invented ledgers and import a main-guarded analysis module; no saved market ledger or historical replay was executed.

Independent checks cover every N/H reference, exact availability/entry/exit boundaries, unsupported tails, K-N-H and K-54 counts, source-preserving ID alignment, global annual quintiles, medians, baseline denominators, reranked tied resamples, shared-plan digest reconstruction, simultaneous-band and spread-percentile arithmetic, strict observed/draw failures, data-quality failures, failed-run sealing, deny-before-read, OOS dates, CLI flags and fresh-process trading/archive import guards.

The acceptance fixture contains 5,760 invented 15m candles, aggregated to 360 complete 4H candles; common support has 306 observations. Secondary counts range from 306 to 356. Calendar [2000-12-01,2001-01-30) UTC deliberately crosses a year boundary and lies outside BTC market history. Fixture seed 20261016 and study configuration were fixed before outcome inspection. Five signals and all 25 cells were retained; no strategy or PnL was generated.

## Synthetic reproducibility

The two sealed runs are:

- /home/kerry/projects/quant-research/.cache/research/task11b/20261016T055931_23a9fd9693a34e4d9d064aee6821e17c
- /home/kerry/projects/quant-research/.cache/research/task11b/20261016T060306_ee9f04aeaf394e61848b0fc1ec0d8179

Both manifests and every payload checksum verified. Each run contains 113 tracked artifacts: **111 scientific payloads matched byte-for-byte, zero mismatches**. Only provenance.json (creation timestamp) and run_metadata.json (run identity) are excluded; source hashes and full dataset identities inside provenance were compared separately and matched. Manifest/COMPLETED wrappers naturally differ by run identity/time.

Aggregate SHA-256: 5cb495783b0227f884ac907b7ca5cb3d7f2e5cca3a22d69ed2c760e0976ef8d9. Construction: lexically sorted artifact names, each UTF-8 name followed by NUL and its binary payload SHA-256, concatenated and hashed.

| L (4H observations) | Shared index-plan SHA-256 | Max-deviation q | IC / spread status |
| --- | --- | --- | --- |
| 126 | 3541b7fe4378ebdc3695db1fc4daed379c386e86bc5e3417946608f939e837a7 | 0.406499226007 | 10,000 valid / 10,000 valid |
| 54 | d11730fd4dc3f4fb98fffdc64fb82f722094536192f16f6612156dcb3392dd2f | 0.393178544999 | 10,000 valid / 10,000 valid |
| 252 | ad54b0267da6bb12d070c1719cbb529b0684f460732eb699f717bae509ed7f73 | 0.124941645586 | 10,000 valid / 10,000 valid |

The saved fixed-length comparison reports all 25 primary and all-length positive-lower-bound flags. None is positive in this invented fixture. In general a primary flag lost at either sensitivity length is dependence-sensitive (primary=true, all_lengths=false); no alternative length replaces it. Synthetic flags have no economic interpretation.

Artifacts include the canonical Task 11A plan/config, source/environment and dataset identities, five signals, five horizon definitions, 25 target tables, primary/secondary paired tables, common support and exclusions, pooled/annual/bucket/baseline/slot/dependence tables, bootstrap plans/bands/draws/statuses and scientific SHA-256 descriptors. Publication reuses exclusive RunWriter, manifest checksums and COMPLETED-last sealing; failed runs have no trusted completion. Application immutability is not OS WORM or a hostile-filesystem signature guarantee. Tests additionally detect a changed payload and reject reuse of a run ID.

## Statistical behavior and blockers

Sealed diagnostic artifact: /home/kerry/projects/quant-research/.cache/research/task11b_coverage/20261016T060634_2b57f6f2812b43da81bcbf8aa045ea2d. Settings: 20 replicates per DGP, B=199, n=180, L=12, seed=20261017; these are small calibration diagnostics, distinct from the prescribed acceptance runs. Each replicate uses the full 25-cell family.

| Invented DGP | Population IC family | Family coverage | IC failures | Spread failures | Plug-in MC SE |
| --- | --- | --- | --- | --- | --- |
| independent | 0 | 20/20 | 0 | 0/20 | 0.0000 |
| dependent_null | 0 | 18/20 | 0 | 0/20 | 0.0671 |
| tied_null | 0 | 20/20 | 0 | 20/20 | 0.0000 |
| known_association | 1 (all columns identical) | 20/20 | 0 | 0/20 | 0.0000 |

Independent fixtures use independent Gaussian columns; the dependent null uses independent Gaussian AR(1) columns with phi=.8 and 500 burn-in observations. Tied-null columns are independent Bernoulli(.5); known-association columns share one continuous Gaussian series, giving population Spearman 1. Coverage includes all requested replicates, counting IC failure as noncoverage; no replicate was dropped. Known-association boundary containment permits only 1e-14 floating-point tolerance.

**Methodological blockers:** dependent-null observed family coverage is 90%, below the nominal 95%, with substantial MC SE .0671. Twenty replicates cannot establish either precise undercoverage or validity; larger independently reviewed calibration is required. Tied fixtures fail all spread requests because qcut has duplicate edges; this is an explicit unavailable inference outcome, not repaired ties. The perfect-association boundary case is a behavior check, not general coverage validation. Long-block critical values differ sharply (L126 .4065, L54 .3932, L252 .1249) in the short acceptance panel. Do not choose the narrower band as a methodological fix. Formal use of these proposed intervals remains blocked pending appropriate dependence/nonstationarity and finite-sample review.

The short acceptance fixture has only 306 primary observations. L=252 leaves two sampled blocks with very few possible starts; the long-L results cannot calibrate coverage for a five-year price process. Twenty simulation replicates and B=199 diagnostic draws have material Monte Carlo uncertainty and cover only four simple DGPs. Zero plug-in standard error at a boundary coverage estimate is not certainty. Dependence, nonstationarity, volatility clustering, empirical quantile nonregularity and overlapping labels need independent methodological review. No coverage claim follows from deterministic software arithmetic or positive bands on invented data. No estimator, sign, grid, seed or block length was changed to improve outcomes.

## Security, preservation and future readiness

Before implementation the eight SHA-256 fingerprints matched the existing frozen manifest. After all tests they match again (8/8). All **128 pre-existing source/document/configuration files** captured before implementation also match byte-for-byte. Only 13 new source, config, test, script and report files were added; new invented outputs are confined to separate Task 11B cache roots. The Windows mirror was not edited.

| Frozen file | Before / after SHA-256 (both match) |
| --- | --- |
| docs/research/task7b2a_backtest_protocol.md | 2ed8c1ed99a2e0c158a07399bbfa9a6bb2232cdde6b8c73362bfc9a0b8a6619d |
| docs/research/task7b2a_config.json | 12dd75c63eba9051e868b3473219e989db3a3abad9592a7bea5650f42bf6f2f2 |
| src/quant_research/backtest/config.py | 6f13c87449ee633478ed66176f394bb7bc8d45e239eef867ebf5b144c3953c91 |
| src/quant_research/backtest/execution.py | 5d27aa220abaa1379443033c731ee29e68446c05103945f70072e9d93c23def5 |
| src/quant_research/backtest/ledger.py | b2436c643b423df99b958107d5a6a99469932cfe3e6c9646e82d64b0f6e3539a |
| src/quant_research/research/features.py | 026dc100dea8c68914a2429894cee8cdaa7710dec4111ea931528a3af08adf22 |
| src/quant_research/research/periods.py | fba583bf704e69d9b54dc4f0419e9f3c93c64bb98b6a3fd574783af3881cb4c8 |
| src/quant_research/research/rolling_rank.py | 3c41930325c5378f69a617703e2c989c4f66bb4d30c03b72d51f374dc194f7b8 |

Sealed verification bundle: /home/kerry/projects/quant-research/.cache/research/task11b_audit/20261016T061200_2baa711106ba443e8518a8fb04fd5e8e. It includes exact command/stdout/stderr/exit-code/runtime records, every scientific comparison checksum and the complete 128-file before/after preservation map. No old G-B/H artifacts were read or changed. Their preservation follows scoped new-root writes, not a new read of their protected market payloads.

The research config accepts only the named invented in-memory fixture, on a deliberately pre-market 2000..2009 calendar, with no file paths, grant flags or historical mode. Policy defaults to read denial. An independent exact synthetic grant is checked before output/dataset IO. A Development/January-style policy is rejected even when read_allowed=True. No existing historical gate is bypassed or expanded. Tests guard market-file opens, network connections and runtime imports of trading/archive modules.

Future Development-only research remains BLOCKED. Required independent owner approvals and implementation review:

1. Study-specific read/execution authorization for [2020-01-01,2025-01-01) UTC BTCUSDT USD-M perpetual 15m input, completed 4H aggregation and this frozen 25-cell plan; no preperiod warmup or postperiod labels.
2. Separate bounded source/provisioning approval identifying exact Development-only objects and timestamp/schema/source checksums, without reading/copying/hashing a mixed-period archive or OOS suffix.
3. New immutable exact-calendar Development artifact and existing-schema manifest, independently validated hashes, source/provisioning identities and approval. Availability of a broader approved dataset was not investigated by opening observations.
4. A separately reviewed application-owned grant pinning exact DatasetSpec, root and manifest digest, plus a narrow research execution authorization path tested deny-before-read. Current synthetic-only CLI deliberately cannot run it; changing JSON or calling a low-level loader is not authorization.
5. Independent review of bootstrap validity/coverage and study configuration before historical outcomes. Until resolved, inference remains descriptive/exploratory. Any later economic study needs its own strategy/risk/cost/funding and confirmatory protocol.

Validation [2025-01-01,2026-01-01) and Final [2026-01-01,2026-07-01) remain CLOSED. Prior broader-program exposure of 2025, documented in Task 10B/11A, means it must not be represented as pristine. No OOS replacement window is selected.

SOFTWARE ENGINEERING ACCEPTANCE: PASSED (synthetic scope only).
STATISTICAL INFERENCE VALIDITY: UNESTABLISHED.
ECONOMIC ALPHA VALIDATION: NOT PERFORMED.

Stop after synthetic verification and this report; no historical access or execution follows.

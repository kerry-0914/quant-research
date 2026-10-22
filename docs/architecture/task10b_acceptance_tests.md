# Task10B - Engineering acceptance experiment and exact gates

Design only. No tests or historical backtests were run in Task10B. This is acceptance of software contracts, **not economic alpha validation**, and does not supersede Task9A or reopen the failed Task7 strategy.

## 1. Fixed acceptance specification

| Field | Proposed value |
| --- | --- |
| Instrument/account | BTCUSDT USD-M linear perpetual; one USDT account, BTC-equivalent signed units |
| Execution/valuation base | 15m UTC bar opens; marks at completed closes |
| Alpha | close / SMA(96) - 1; trailing96 completed15m closes INCLUDING current |
| Warmup | First95 alpha rows unavailable; first eligible signal index95 |
| Strategy | SignStrategy: +1 when alpha>0,-1 when<0,0 exactly; no-action for unavailable |
| Signal and rebalance frequency | Both15m in primary acceptance; coarser independent schedules tested synthetically |
| Initial capital/quantity | 100000 USDT; flat,zero costs/funding/PnL |
| Execution | Earliest next base open,full fills for historical smoke |
| Costs, fixed reporting order | primary fee0.0004/slip1bps; zero_cost fee0/slip0; fee_only fee0.0004/slip0; higher_slip fee0.0004/slip2bps |
| Funding | Explicitly excluded for acceptance smoke; zero cash posted is not a claim that historical funding was zero |
| Risk/exit | No stop-loss,take-profit or optimization; fail-safe halted intents on nonpositive equity; calendar-known terminal flat at last permitted open if executable |
| Research branch | Disabled in acceptance; no label/IC/bootstrap/PnL-based alpha selection |
| Synthetic inputs | Deterministic fixtures; RNG PCG64 seeded20261013 where random fixtures are needed, fixture/version recorded |
| Historical smoke | Only after approved provisioning: [2020-01-01,2020-02-01) UTC,2976 expected base bars; no prior warmup or later prices |

The earliest month is fixed by calendar, not outcome. No historical universe/search/run expansion is implied. Separate immutable configs proposed at configs/acceptance/close_sma96_sign_synthetic.json and close_sma96_sign_development.json in Task10F. Each scenario replays the same signals against its own account; cost-driven quantity changes are expected, not a reconciliation defect.

## 2. Signal correctness

PASS only if an independent explicit-window reference and Alpha.compute agree on every valid value and exact unavailable mask. Reference uses each96-bar close window including current; no full-sample or centered SMA. Compare finite values with rtol=1e-12,atol=1e-14 to allow summation-order differences. Require exact sign decisions for fixtures designed away from zero and exact zero on constant-price fixtures. A sign mismatch is a failure, never repaired by adding a trading epsilon.

Fixtures: constant positive prices; strictly increasing and decreasing positive closes; piecewise trends crossing zero; changing irrelevant high/low/volume within valid OHLC; future-only perturbations. For constant closes100, all eligible alpha values must be exactly0. On a simple sequence1..96, the first eligible SMA is48.5 and alpha96/48.5-1; this is hand arithmetic, not historical analysis.

PASS prefix-invariance if values/IDs/availability through a prefix agree with batch outputs through that prefix, including resampled signals. Future price mutations cannot change earlier signals,decisions or fills. The batch-alpha optimization never excuses causality failure.

## 3. Warmup and unavailable signals

Indices0..94 are unavailable; no orders before a valid signal can execute. Signal index95 becomes known at that bar's close; its earliest fill is open96. With a midnight start, first possible fill is2020-01-02 00:00 UTC for the proposed historical month (calendar arithmetic). No previous-day/month prices are loaded.

Runs with<96 completed signal bars remain flat; terminal override causes no nonzero fill. A synthetic explicitly unavailable post-warmup signal causes no action and does not flatten holdings or reuse an earlier now-invalid signal. Preserve desired/actual fields separately. In the actual SMA acceptance calculation, unexpected post-warmup NaN on complete positive input is a computation failure and stops the run.

A newly valid signal resumes decisions at the next eligible rebalance; no backfilled order for a missed event. Exact zero is distinct and must generate the flatten request if holdings are nonzero. PASS requires these branches to be tested independently.

## 4. Timestamp causality and frequencies

Require all output timestamps UTC and exact base grid; available_at=signal close. Every order must satisfy source_signal_available_at<=decision_at=fill_at and engine decision_bar_open+15m=fill_at. Never use the signal's own opening price as its fill.

The decision bridge must retain original coarse signal metadata. Example tests:
- Four15m bars at00:00/00:15/00:30/00:45 produce one hourly close available01:00, never00:45.
- Hourly signal +15m rebalance:01:00/01:15/01:30/01:45 decisions may refer to the01:00 available signal until replaced.
-15m signal +hourly rebalance: no intermediate rebalance orders; latest completed signal at each hour is used.
- Missing constituent bar fails; incomplete trailing aggregate is unavailable and never fabricated.
- Unknown/unsupported execution base (e.g.1h engine base),nondividing frequency,stale engine decision and future available_at fail.

Terminal override occurs at the last allowed base open regardless of rebalance clock, with ordinary costs. For the January smoke that open is2020-01-31 23:45 UTC. Do not read February prices,2025 or2026. No order/fill can occur after the requested end.

## 5. Positions, entry/exit/sizing and fills

On every eligible rebalance, desired_qty=weight*positive funded pre-trade equity/reference_open; order_qty=desired_qty-actual_qty. Full fill produces desired quantity; an equal target weight can still require a quantity change. Exactly zero difference yields no fill or fee.

Test long and short openings,reductions,increases,zero exits,reversals and repeated same-sign targets. Reversal closes old inventory and opens only the residual, with fee on entire absolute filled notional once. Future closes cannot affect current desired quantity. Strategy state must not fabricate inventory.

Synthetic partial fraction0,0.25,1 verifies actual holdings,remaining cancellation and next decision based on actual quantity. Historical smoke rejects any policy other than full fills. The fixture may directly inject invented signals to isolate position/cost logic; those tests are distinct from end-to-end SMA correctness.

Independent replaceability gate: CloseSmaAlpha and RollingReversalAlpha each run with SignStrategy and a test-local AlwaysFlatStrategy stub in synthetic tests. All four combinations must work without editing alpha/strategy/accounting code or importing labels. The flat stub lives only in tests, not an extra production strategy module. Actual acceptance results still come solely from SMA96+Sign; no ranking the four combinations.

## 6. Costs and funding

Verify exact model formulas: buy open*(1+s/10000),sell open*(1-s/10000),fee=abs(q*fill_price)*fee_rate. No extra deduction of slippage attribution. Nonzero fees/slippage apply on terminal closes. Do not estimate costs from outcomes or label a zero-cost scenario realistic.

Hand-worked constant-price unit case (invented signal, not SMA experiment):
initial100000,open100,target+1,fee4bps,slip1bps -> quantity1000,buy100.01,fee40.004,slippage10,open-mark equity99949.996. Flatten at another open100 -> sell99.99,fee39.996,slippage10,total fee80,total slippage20,final equity99900. Confirm within the reconciliation tolerance below. Mirror the short round-trip; both cost totals must reconcile.

Funding tests are separate synthetic cases. Explicit event at a base open acts on old quantity before reversal/flatten; positive cash_per_signed_btc credits longs. For1000 held units and cash_per_signed_btc=-0.01, cash flow=-10; distinguish from a future new position. Reject duplicate IDs,unordered/out-of-range/off-grid events,nonempty events under excluded mode and missing manifest under provided historical mode. An explicitly empty synthetic schedule is permitted and labeled synthetic.

Funding at T belongs after the previous-bar close valuation and before the new fill at T. Check midnight/day attribution. The frozen engine's wider intra-interval interface remains unchanged; the new adapter must reject unsupported off-grid posting rather than mis-time equity.

Historical acceptance funding_mode=excluded, funding total0 and label 'trading-cost-adjusted, excluding funding' in every financial output. Omission is not historical-zero funding or fully net perpetual profitability.

## 7. Ledger, accounting and reconciliation

PASS if every row is finite where defined and:
cash=initial+realized-fees+funding;
equity=cash+quantity*(mark-entry);
local equity change=old_quantity*(open-previous_close)+new_quantity*(close-open)+funding-fee-slippage.
Opening notional must not be debited as a spot purchase. Slippage is embedded exactly once. Independent cash/inventory shadow accounting agrees. Long+short reference PnL minus allocated trading costs plus funding equals account change; disclose funding allocation rather than double-count it.

Use row tolerance abs(error)<=2e-7+1e-10*max(initial_equity,abs(expected_equity)). This is an audit bound only: never clamp PnL, suppress small orders or turn small nonzero alpha into zero. Cumulative and terminal identities must satisfy the same scale-aware bound. Report maxima and offending timestamps; any exceedance fails immediately.

Test other initial equities (1000 and250000) to detect frozen100000 leakage, while primary acceptance remains100000. Verify cost units and scale, no hidden C import.

For insolvency fixtures: no new risk-increasing/terminal orders after the runner's nonpositive-mark halt, no fabricated liquidation, residual position and reason retained, continued marks/funding correctly accounted. Zero/negative equity must invalidate affected/subsequent return summaries and whole-window Sharpe/total-return summary, not discard bad dates. Drawdown may exceed100%; dollar PnL/equity remain reportable.

Historical smoke status separates engineering and economics. A real nonpositive-equity halt is not a passing viable strategy. The engineering run can be 'completed_with_account_halt' only if the predefined fail-safe/reconciliation/artifact checks pass and all invalid metrics/residuals are disclosed. No viable/deployable conclusion. Implementation errors or missing data are FAILED, never this economic-state status.

## 8. Analytics

Hand-computed invented ledgers must match:
- UTC open-date daily/monthly/yearly boundary equity ratios,including flat warmup and zero-trade days.
- Sharpe daily mean/sample std*sqrt365 with zero benchmark; unavailable for<2 points,zero variance or any insolvency in the analyzed window.
- Initial capital included in drawdown; earliest maximum trough/latest preceding equal peak,recovered and unrecovered cases.
- Linear quantiles; worst ceil(p*n) tail means with n>=100/20 for1%/5%.
- One-way filled notional/pre-fill-equity turnover,including reversal both legs; average divided by all observed UTC days.
- Same-path gross and funding decomposition distinguish from separate zero-cost-policy quantities.

No minimum profit,Sharpe,win rate,positive ordinary spread or superiority between costs is a pass rule. Larger costs may change quantities; do not assert monotonic pathwise performance without proof.

## 9. Deterministic replay and compatibility

New pipeline rerun twice on identical synthetic inputs/config/source/environment must have exact signal validity/IDs,decisions,orders,fills,account/ledger arrays and canonical scientific CSV payloads. Run IDs,timestamps,durations are metadata and intentionally excluded from payload equality. Random fixtures use explicit generator/seed; no global RNG or multiprocessing nondeterminism is needed.

Compare new adapter with direct unchanged SyntheticEngine on identical events: same decision mapping,initial capital,models,synthetic fractions/funding -> exact engine order/fill/Account fields. Compare with unchanged development.replay on invented aligned candles/targets at initial100000,15m,every-bar rebalance,full fills,no funding and same terminal override. Decision/no-action masks,fill timestamps and quantities must agree; floating PnL/metric computations use rtol1e-12/atol1e-8,plus both independent audit identities above. Any tolerance/sign-mask mismatch fails; do not regenerate old expected values.

Use a test-local identity strategy to feed the supplied synthetic targets for this comparison. Legacy adapter comparison deliberately excludes close-only insolvency because the new runner latches a stricter halt there; test/document that difference explicitly. No historical Task7 equivalence claim and no Task7 replay.

All preexisting test modules still pass unchanged, including exact eight-file frozen checks. Current reference is642 configured tests from retained logs,not a fresh Task10B result. New tests increase the count; preserve old collected node IDs rather than requiring the total remain642. Cache-local11 postmortem tests can be invoked explicitly as a separate preservation check with synthetic fixtures only.

## 10. Output artifacts and isolation

Required finalized run contents:
- config.json (canonical complete effective configuration);
- provenance.json (schema/code/config/data/manifest hashes,versions,mode,period,frequency,seed,instrument,cost/funding assumptions,Git SHA or explicit unavailable);
- signals.csv;
- for each fixed scenario: decisions.csv,ledger.csv.gz,orders.csv,fills.csv,funding.csv,daily.csv,annual.csv,metrics.json,reconciliation.json;
- report.md with all scenario results/statuses and realism labels;
- manifest.json enumerating exact artifact relative paths and hashes;
- COMPLETED marker containing manifest digest, or FAILED.json for failed/interrupted runs as applicable.

Empty order/fill/funding files retain schema/headers. JSON has explicit null/status for unavailable metrics; no nonstandard NaN/Infinity. Gzip determinism uses fixed mtime; canonical CSV column order,float17-digit formatting and UTC serialization. No overwritten finished runs. Kill/interruption tests must leave no trusted COMPLETED marker; reused destination is refused. Provenance records both original signal time and adapter decision time.

OOS isolation PASS requires forbidden requests rejected before open,original mixed CSV never opened,synthetic mode zero historical/network calls,all future target tails unavailable rather than read,and path/manifest tampering rejected. Assert exact mocked opens and sentinel read boundaries; period filtering after full load is a failure. Synthetic sentinel dates are invented,not OOS observations.

## 11. Staged final decision

SYNTHETIC ACCEPTED: all contract,oracle,equivalence,frequency,analytics,artifact,isolation and existing-frozen gates pass; every failing synthetic case fails as designed.

HISTORICAL SMOKE BLOCKED: no approved Development artifact or no explicit execution authorization. Do not count this as a successful historical test or silently run synthetic in its place.

HISTORICAL ENGINEERING ACCEPTED: after those prerequisites, all fixed scenarios on the fixed month complete with correct data/timing/accounting,deterministic scientific outputs,read-audit/provenance and artifacts; disclose account halt separately as above. Any implementation/data/isolation failure is FAILED. Profitability is never an acceptance criterion.

Task10G publishes actual test counts,commands,runtimes,known limitations and input/output identities. It must not claim cross-platform or historical equivalence that was not measured. No parameter search,Task9B inference,Validation or Final evaluation follows automatically.

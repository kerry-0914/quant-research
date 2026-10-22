# Task10A - Complete Repository Architecture Inventory

Inspection date: **2026-10-13, Asia/Taipei**. Project: **/home/kerry/projects/quant-research**. Static discovery/documentation only.

## A. Executive summary

This is a Python src-layout research package with experiment-specific entry scripts and synthetic regression tests. Implemented capabilities include public Binance USD-M candle acquisition/storage, research-period selection, trailing momentum and causal rolling-rank reversal, descriptive diagnostics and paired moving-block bootstrap, and a single frozen BTC strategy on a synthetic linear-perpetual execution/accounting engine.

The inventory covers **18 package Python files,12 scripts,21 configured test modules and6 cache-local Python files** (including another test module):57 Python files total. Eleven root/configuration/research-document files are listed individually. Large generated/historical directories are summarized; all four small package namespace markers are included.

Research labels and strategy PnL are different branches. The strategy maps frozen alpha to target weight, sizes at the next open using current equity and accounts for simulated fills/costs and actual holdings. There is no generic strategy registry, portfolio allocator, live trading, paper-trading service, walk-forward framework or LEAN integration. Roadmap text does not establish implemented capability.

The Linux project is a migrated filesystem snapshot with **no .git and no data/ directory**. Historical Development outputs exist; exact old Task6 reference caches required by some scripts are absent locally. Having the code is not sufficient to rerun its historical pipelines unchanged.

No existing code/configuration/artifact was modified. No project module was imported; static AST inspection and standard-library package metadata were used. No tests, market-data downloads, historical analyses, bootstrap, backtest or OOS observation reads occurred.

## B. Complete file inventory

- [Source/configuration inventory](task10a_file_inventory.md): every non-test Python file, purpose,status,categories,inputs/outputs,literal imports,constants,functions/classes,record fields and line numbers; each root/research document.
- [All test modules](task10a_tests.md): individual behaviors,source dependencies,synthetic/external fixtures,frozen behavior and test-function names.
- [Environment/data/artifacts](task10a_environment_and_artifacts.md): generated metadata,migration records,data availability,Git distinction and directory-level historical inventory.
- [Machine-readable inventory](task10a_inventory.json): all57 Python and11 root/research files,symbols,imports,return-expression evidence and file metadata.
- [Inspection verification](task10a_verification.json): completeness,preservation,existing frozen-hash comparisons and actions not performed.

Usage is a static classification, not a process-activity claim. Main guards identify retained entry points; historical code is not declared unused just because invocation is manual or dynamic.

## C. Architecture and dependency map

~~~mermaid
flowchart TD
    API[Public Binance klines] --> DL[data.binance / data.downloader]
    DL --> CSV[data.storage / CSV]
    CSV --> LD[Task6A bounded Development loader]
    LD --> V[models validation / periods / exact calendar]
    V --> X[features.trailing_momentum]
    X --> A[rolling_rank_reversal_alpha]
    V --> Y[tradable_forward_return]
    A --> R[Task6 statistics / diagnostics / bootstrap]
    Y --> R
    R --> RA[Research artifacts]
    A --> AD[development.replay / target weight]
    AD --> O[execution.make_order]
    O --> F[execution.price_fill]
    F --> L[ledger.SyntheticEngine / apply_fill]
    FUND[Explicit funding events] --> L
    L --> P[Adapter close ledger / performance]
    P --> BA[Task7 artifacts]
    BA --> PM[Task8A saved-ledger postmortem]
    PM --> REV[Task8B saved-aggregate review]
    RA --> REV
    REV --> DESIGN[Task9A design documents only]
~~~

This is a branched reference, not one universal execution pipeline. Storage has no period gate. Newer loaders restrict numeric reads before primitive calculation; generic period selectors require an already loaded DataFrame. Labels never feed strategy accounting. Funding is an engine interface but is absent from the frozen historical replay. Task9A is not executable infrastructure.

### Concrete module map

| Consumer | Direct project dependencies |
| --- | --- |
| data/binance.py | models.py; public API conversion |
| data/downloader.py | binance.py,models.py; pagination |
| data/storage.py | models.py; full-file persistence |
| research/periods.py,features.py,forward_returns.py | models.py |
| research/rolling_rank.py,distribution_diagnostics.py | NumPy/pandas; no loader/execution imports |
| research_btc_momentum.py | storage,features,forward_returns,periods; owns shared grids and DATASET_PATH |
| audit_btc_momentum_research.py | base script and primitives; reference calculations/older bounded loader |
| research_btc_momentum_reliability.py | audit loader,checkpoint helper,base grids/primitives |
| momentum_reliability_checkpoint.py | periods; source identity includes8 relevant files |
| benchmark_btc_momentum_bootstrap.py | reliability; preserved old arithmetic |
| research_btc_rolling_rank_reversal.py | base grids/statistics,primitives,rolling_rank; strict loader and report helpers |
| research_btc_alpha_magnitude.py | many re-exported globals/helpers from rolling-rank research script |
| research_btc_alpha_diagnostics.py | magnitude bins,rolling-rank script,distribution_diagnostics |
| research_btc_alpha_bootstrap_pilot.py | magnitude bins,rolling-rank script,reliability sampler/ranks/private _centered_correlation |
| validate_btc_reversal.py | base grids,reliability,checkpoint,Validation selector |
| backtest/execution.py | standard library only |
| backtest/ledger.py | execution.py |
| backtest/config.py | standard library only; immutable freeze |
| backtest/development.py | config,execution,ledger,models,periods,momentum,rolling_rank |
| backtest/performance.py | frozen config,NumPy/pandas |
| backtest_btc_development.py | base DATASET_PATH,Task6A loader,backtest modules |
| Task8A render/validate/test helpers | local analyze.py; saved Task7 outputs |
| Task8B write_documents.py | local review.py; hard-coded Linux/Windows saved-artifact paths |

All literal imports, including test importlib/sys.path wiring, are in the file inventories. scripts is not an installed console-entry package. Filename execution adds its directory to Python's import path; tests often reproduce that explicitly. Re-exporting helpers through experiment scripts is a real coupling.

Eleven of twelve scripts have main guards; momentum_reliability_checkpoint.py is an imported helper. Task6 scripts accept an optional output path, otherwise timestamped .cache directories. Task7,Validation and benchmark are dedicated runners. Cache-local analysis/report/validation generators also have guards. No scheduler/service exists.

Module-level state is largely ROOT/DATASET_PATH,grids,dates,reference paths and frozen C. SyntheticEngine holds mutable account/row/funding-ID/halt state, publishing immutable records. Task8B review.py accumulates a module-level inventory dictionary. Fixed assumptions include96 bars/day,15m events,N/H/W grids,Task7 N16/W8640,identity targets,every-bar resizing,100000 capital,4-bps hypothetical fees,0/1/2-bps slippage,zero supplied funding and exact run IDs/source hashes.

## D. Research pipeline walkthrough

Concrete example: scripts/research_btc_rolling_rank_reversal.main(output).

1. Create output directory and record selected source hashes; call load_development(DATASET_PATH).
2. The timestamp-first loader checks canonical header/UTC chronology, stops at the last expected2024 candle and requires the exact Development calendar. It never requests the next row on a complete input. It validates/selects/reset-indexes the allowed frame.
3. research_tables slices Development before primitives and checks15m continuity,finiteness,positive prices.
4. trailing_momentum computes close[t]/close[t-N]-1. This is row-positional; continuity makes N a duration.
5. rolling_midrank_percentile compacts valid observations and computes current average rank over W+1 valid values, then P=(rank-1)/W. This is exactly the midrank against the previous W valid observations excluding current. Alpha=1-2P; no full-sample rank forms the forecast.
6. tradable_forward_return forms close[t+H]/open[t+1]-1 in parallel. Pairing removes initial warmup and unsupported target tail; first alpha=N+W. Recorded complete-calendar pair count is175392-N-W-H.
7. alpha_summary reuses base statistics, including average-tied-rank Spearman. Directional hit rate excludes zero alpha/target and reports asymmetric baselines. alpha_quantiles uses qcut; duplicate edges yield unavailable groups without arbitrary tie splitting.
8. Process all100 N/W/H cells in declared order. Annual assignment is by signal time; targets can cross internal years but not Development end. Export CSVs,report and source/data/version provenance.

Task6B1 adds ordinary bps/sign contrasts and retains global quintile memberships for annual subsets. These retrospective evaluation bins are not causal trading thresholds. Task6B2 adds distributions,tail percentiles,symmetric trimming and sparse-lag ACF through1024 for alpha,return and rank-product. It does not infer effective sample size or significance.

Raw-momentum reliability additionally evaluates original-position modulo-H offsets and noncircular paired moving blocks. Frequency-weighted centered Pearson and newly re-ranked Spearman match expanded draws; seed resets per setting. B1000,L16/64/256 cover75 settings. Undefined draws raise instead of being dropped.

Checkpoint configuration includes serialized already-loaded Development values,absolute path,semantics,versions and8 source identities. No whole-market-file hash is computed. run_settings validates all saved entries before computing any; rejects stale/malformed/unexpected records,checks percentile/checksum consistency and returns fixed grid order. atomic_json uses temporary write,flush,fsync and os.replace. It is single-writer,experiment-specific persistence; migration path/version changes may intentionally invalidate compatibility.

Task6B3A uses nine alpha cells,L64/256/1024/4096,B1000 and paired fixed quintile memberships. Its invalid statistics remain independently unavailable; percentile_summary uses finite draws and reports invalid counts. Thus intervals are conditional on the valid subset when invalid draws exist. Incremental CSV/metadata writes do not implement the checkpoint helper's atomic resume policy.

No general HAC,cluster inference,joint economic hypothesis test or validated block-length selector is implemented. Task9A proposals remain NOT READY TO FREEZE and must not be counted as functioning research infrastructure.

## E. Backtesting pipeline walkthrough

### Engine versus experiment

execution.py handles decision/order/fill validation and conversion. ledger.py owns linear-perpetual accounting/open-event state. development.py prepares the frozen alpha,adapts candles into events,marks closes and audits accounting. performance.py derives frozen metrics. scripts/backtest_btc_development.py verifies/tests/runs/reports the single experiment.

Record schemas (full fields/signatures in file inventory):
- TargetDecision(signal_bar_open,weight), with available_at=open+15min; weight[-1,1],None/NaN unavailable.
- Order(timestamp,decision,target_qty,quantity,reference_price,pre_trade_equity).
- FillModel(taker_fee_rate,slippage_bps); Fill(timestamp,quantity,price,reference_price,fee).
- Account(initial_equity,quantity,entry_price,realized_pnl,fees,slippage,funding).
- FundingEvent(event_id,timestamp,cash_per_signed_btc); FundingPosting(event,held_quantity,cash_flow).
- LedgerRow stores timing,marks,equity/cash,basis/position,cumulative PnL/cost/funding,weights,nested order/fill/postings,cancelled quantity,status/halt.

verify_frozen checks embedded protocol/config hashes,source manifest and exact deserialization before market IO. main creates a unique run directory,runs focused/full tests,rechecks fingerprints,loads exact Development,prepares alpha and verifies its canonical data digest. prepare_development enforces the complete2020-2024 calendar and N16/W8640 warmup/range. replay separately supports small synthetic inputs and rejects timestamps>=Development.end; exact calendar/start assurance belongs to the historical caller.

At open i, alpha from completed bar i-1 becomes target. Warmup means no decision,not invented zeros. Missing preserves holdings; zero flattens. Last in-period open overrides target to zero. Current/future close never sizes the open fill. Every bar can resize an unchanged weight because equity or price moved; no epsilon or turnover band suppresses orders.

### Event ordering and accounting

SyntheticEngine.open validates UTC15m grid,increasing time,decision availability and funding IDs/order before committing state. It does not require consecutive opens; adapter continuity supplies that condition. Funding in(previous open,current open] applies to old holdings before this fill; first-open funding must occur exactly at that first open. Positive cash-per-signed-BTC credits longs/debits shorts.

Pre-trade equity is marked at reference open. Prior halt or nonpositive equity prevents orders. Desired quantity=weight*equity/open; order quantity=desired-actual. Exact zero delta means no fill. Buy fill=open*(1+slippage_bps/10000); sell uses minus. Fee=abs(filled quantity*fill price)*fee rate.

Externally supplied fill_fraction in[0,1] controls synthetic partial fills. Remainder is cancelled,not queued; next decision uses actual holdings. Frozen Task7 uses full fills and supplies no funding events, explicitly auditing both.

apply_fill uses weighted average basis on additions,realizes closure before opposite residuals and applies new fill basis on reversals. Perpetual opening notional is not deducted as a spot purchase. Cash=initial+realized-fees+funding; unrealized=quantity*(mark-entry); equity=cash+unrealized. Slippage is embedded in fills and never deducted again as attribution.

Invalid events leave state unchanged. Nonpositive open/post-fill equity latches halt without invented liquidation. Target bound[-1,1] is not a guarantee that realized post-cost/existing exposure remains<=1. Margin,liquidation,borrowing,lot/tick limits,stop losses and portfolio risk controls are absent. Engine rows accumulate via tuple concatenation,copying references per append: an observable scaling limitation,not profiled or changed here.


### Adapter ledger, metrics and artifacts

replay marks close equity after each open fill. Previous-close-to-open movement belongs to old quantity; open-to-close movement belongs to new quantity. Long/short fees/slippage are split across reversal closing/opening legs. Direct price-movement accounting and a separate reference-price shadow cash/inventory account reconcile with actual close equity; audit tolerances never alter fills.

Flat ledger columns include timestamp,signal_bar_open,decision_available_at,raw_target,terminal_override,status,halted; open,close,raw_alpha,applied_target; pre_trade_equity,open_equity,equity,same_path_gross_equity; quantity,entry_price,cash,realized_pnl,unrealized_pnl; cumulative_fees,cumulative_slippage,cumulative_funding; order_quantity,desired_quantity,fill_quantity,fill_price; executed_notional,turnover,fee,slippage,actual_weight; long/short gross,fee and slippage contributions; reconciliation_error,shadow_equity_error. This differs from nested engine LedgerRow records.

calendar_equity groups by UTC candle-open day/month/year; boundary equity ratios equal compounded bar returns. It hardcodes the frozen100000 baseline,so it is not a generic arbitrary-account metric API. drawdown includes initial capital,marks at open+15min,selects earliest deepest trough and latest preceding peak,and reports recovery or unrecovered duration. performance_metrics supplies total PnL/return,daily mean/sample-std Sharpe*sqrt365,daily linear quantiles,worst day,ceil-fraction tail losses and optional supplemental exact-duration CAGR. Nonpositive closes invalidate return summaries and are reported; the adapter does not itself latch a close-event engine halt before the next open.

execution_metrics reports orders/fills,one-way notional/pre-fill-equity turnover,exposure fractions,costs,side contributions,halt transitions,nonpositive closes,terminal residual and reconciliation. Same-path gross=actual equity+fees+slippage (funding excluded here),not an independently compounded zero-cost policy.

SCENARIOS order: primary(4bps fee,1bps slip),low(4,0),high(4,2),gross_reference(0,0). Each sizes from its own equity. The runner repeats each replay exactly for determinism,saves gzip ledgers/verification,exports full and post-warmup windows,and distinguishes same-path gross from separate zero-cost policy. It is not a resume/reuse engine: running main repeats tests and historical replays. None was run here.

Engine interfaces do not establish funding-inclusive realism or deployability. STOP CURRENT STRATEGY PROTOTYPE remains the recorded research decision.

## F. Data and OOS safeguards

| Area | Implemented | Remaining limitation |
| --- | --- | --- |
| Canonical model | Exact6 columns,UTC dtype,ascending unique timestamps,no NaNs,real numeric dtypes,OHLC relationships,nonnegative volume | No universal finite/positive-price/spacing/completed-candle checks |
| Pagination | UTC half-open bounds,progress guard,canonical validation | Sorts and retains first duplicate across pages; no gap repair/closed-candle filter |
| Storage | UTC CSV validation | Whole-file load; save replaces existing destination; raw immutability is workflow policy |
| Periods | Immutable UTC [start,end),Final overlap needs literal True | Validates already loaded frame; not an IO/security boundary; Validation has no confirmation gate |
| Original momentum main | Slice before features/labels | Whole CSV already read by load_ohlcv; insufficient for no-OOS-read tasks |
| Older audit/reliability loader | Only Development rows reach numeric parsing | Reads first OOS row text before break; weaker than no-OOS-row access |
| Task6A loader | Timestamp-first,stop at last2024 candle,exact calendar | Canonical format/chronology assumptions; no filesystem permission enforcement |
| Validation runner | Protocol hash before IO,Final price-suffix avoidance,exact35040-bar calendar | Dedicated callable entry,not one-time execution lock or external approval system |
| Task7 runner | Freeze/test/calendar/data hash/causal-event verification | Helpers alone do not enforce all orchestration prerequisites |
| Features/alpha | Prior-close shifts and current-excluded valid history | Caller supplies completed causal ordering; generic rolling helper preserves duplicate index labels |
| Labels | Next-open/future-close with unsupported tail missing | Future prices intentionally for evaluation only; no strategy return generation |
| Provenance | Selected source/config/data/output hashes,versions,seeds | Identity is not economic validity or source authenticity |

Periods in research/periods.py: Development[2020-01-01,2025-01-01),Validation[2025-01-01,2026-01-01),Final[2026-01-01,2026-07-01),UTC candle opens. Source inspection is not OOS observation access. Prior raw-momentum2025 exposure is acknowledged in the documents;2025 is not completely untouched for the broader program. The explicit Final unlock API does not grant task authorization.

No external warmup or post-Development label tail belongs to the frozen experiments. A signal becomes available after its candle closes. Close t and open t+1 can share a wall-clock instant but remain ordered information events. Signal-year grouping permits internal-year-crossing targets. The strategy terminal-flat rule is separate from research label eligibility.

## G. Tests and reproducibility

All21 tests/ modules and cache-local test_postmortem.py are inventoried. They use invented data/mocks; temporary IO is explicit. Freeze tests read real local document/source bytes. Synthetic2025/2026 timestamps test boundaries,not market observations.

Retained Task8A logs report642 existing tests passed in69.86s (wrapper wall71.1574s) and11 postmortem tests in1.84s. Earlier analysis.log records a sizing-audit failure; analysis_attempt2 and completion records document the later corrected audit/completion. Logs from different attempts must not be conflated. No tests were rerun for this documentation-only task.

CSV outputs typically use17 significant digits; Markdown rounds. Task6 hashes serialized permitted Development values. The benchmark uses a different pandas hash representation; those identities are not interchangeable. Source lists and provenance handling are experiment-local,not a central artifact service.

Task7's8-file frozen manifest excludes itself. Runner provenance adds adapter/performance/tests and generated-artifact hashes. Validation text has both a .sha256 and an embedded expected hash. This inspection compares existing frozen digests without rewriting them. Task9A has no frozen protocol hash and remains NOT READY TO FREEZE.

Task6 directories generally use mkdir(exist_ok=True) plus normal CSV/text writes: a reused destination may overwrite prior files. Task7 uses a unique nonexisting run directory. Atomic completed-setting persistence applies specifically to raw-momentum checkpoints,not every experiment or report. Cached results are ignored by Git; preservation relies on filesystem/provenance discipline.

## H. Code-supported limitations

1. No Linux raw input dataset or local Task6 reference caches; unchanged historical runners lack required inputs.
2. No Linux Git history/status and no dependency lock. Direct NumPy use is not an explicit project requirement. Migration provenance carries extra reproducibility context.
3. OOS IO safety differs across entry points; original whole-file load plus slice is not strict bounded loading.
4. Shared logic/constants live partly in experiment scripts,including re-export/path coupling and a private bootstrap-helper import.
5. Acquisition supports1h,but execution/adapter/window conversion/metrics assume15m. There is no generic multi-timeframe strategy engine.
6. Core linear-perpetual accounting is separated from alpha,but adapter/config/performance depend on one frozen experiment. No multi-instrument portfolio or general risk framework exists.
7. Full next-open fills,hypothetical fees/slippage and omitted funding/margin/contract constraints limit economics; synthetic interfaces do not prove executable liquidity.
8. ACF/pointwise bootstrap do not establish sufficient L,stationarity validity,effective sample size or joint economic significance.
9. No all-experiment resume or artifact immutability. Some entry points repeat tests/replays or overwrite explicitly reused directories.
10. Synthetic/frozen tests protect mechanics,not alpha profitability,exchange feasibility or external data authenticity.
11. Cache-local scripts and mounted Windows references are dependencies beyond the installed package.
12. Tuple accumulation in the engine has a visible scaling cost; no profiling or optimization was done.

These are inventory findings,not a replacement/refactor proposal.

## I. Questions and unknowns

- Where should a separately approved Development-only raw dataset reside in Linux? None is present; arbitrary external roots were not searched.
- Which Git workflow should govern the migrated copy? It lacks .git; Windows retains substantial untracked research work.
- What environment lock is authoritative for future runs? Installed versions/migration provenance exist,but pyproject is loose.
- Are mounted Windows Task6 outputs currently all present and hash-consistent? Their source references are documented; their numerical contents were not reopened here.
- Which retained scripts should remain operational versus archived? Static dependencies do not establish future user intent or current process activity.
- Independent costs/funding/capacity,owner risk limits,dependence validity and Task9 economic threshold remain unestablished.
- This task did not audit running services,external data authenticity or freshly execute the suite.

## J. File classification summary

| Category | Actual members/responsibilities |
| --- | --- |
| A Shared research infrastructure | data models/storage/periods/features/labels,rank primitive,distribution helpers; specialized checkpoint helper overlaps E |
| B Alpha-specific | reversal wrapper and raw/rolling momentum experiments; some generic primitives currently used by this family |
| C Strategy-specific | frozen config,Development adapter,performance assumptions,Task7 runner,Task8 attribution |
| D Backtest/execution | execution/ledger primitives plus C-overlapping config/adapter/metrics |
| E Orchestration | scripts and cache-local analysis/report generators; some expose shared helpers |
| F Tests/validation |21 configured tests,one cache test,audit/benchmark,freeze/checkpoint/completion validation |
| G Historical artifacts/docs | docs/research and .cache Task7/8/9; retained scripts overlap E/F/C |
| H Environment/config | AGENTS,README,pyproject,.gitignore,.venv,egg-info,migration records,frozen config |

Every file's memberships are in the companions. Categories overlap deliberately; package/folder location alone does not imply reusability.

## Inspection boundary and STOP

Only new Task10A documentation under docs/architecture/ was written. No existing code refactoring,dependencies,data copies,market reads,research execution,artifact regeneration or Git changes. Existing frozen byte comparisons and source/document preservation checks are recorded separately. Architecture discovery is complete; no subsequent implementation is begun.

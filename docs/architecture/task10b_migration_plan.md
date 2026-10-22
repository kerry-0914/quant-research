# Task10B - Incremental migration: Tasks10C-10G

This plan evolves the existing repository by additions, not a replacement. No implementation, directory scaffold, test run, market download or replay is part of Task10B. Each later task requires its own execution instruction and must stop at its gate.

## 1. Preservation baseline

Task10A inventories all57 Python files and11 root/research documents. Use that inventory to detect accidental old-file changes; use existing task7b2a_fingerprints.json as the authoritative eight-file freeze. Compare hashes, never rewrite the manifest. Preserve legacy Task7 source/config/protocols and saved results. Preserve Task9A NOT READY TO FREEZE; this engineering project does not solve or execute its economic hypothesis.

Actual source checks informing this design:
- execution.TargetDecision.available_at and make_order require exactly the next15m open; bridge metadata is needed for slower alpha and independent rebalance clocks.
- ledger.SyntheticEngine accepts initial_equity and explicit funding/fill fractions, owns accounting and transactional commit; reuse directly.
- development.replay and performance.py depend on frozen C and terminal/15m assumptions; leave unchanged and create separate new adapters/parameter-explicit metrics.
- existing validate_ohlcv lacks universal finite/positive/complete-calendar checks; new access boundary adds them.
- Task6A loader is a useful bounded-parsing reference; original load_ohlcv is unsuitable for mixed-period access.
- no local data directory exists; historical smoke must be separately provisioned.

New module paths, reuse sources and test files are normative in [target architecture](task10b_target_architecture.md). Types/scheduling in [contracts](task10b_interface_contracts.md), [data rules](task10b_data_oos_design.md) and [acceptance](task10b_acceptance_tests.md) must agree before implementation. No module described below may be silently generalized beyond that scope.

## 2. Task10C - Data boundary and completed bars

Add only data/access.py and data/resampling.py plus tests/data/test_access.py and test_resampling.py. Use stdlib/pandas/NumPy already installed. Model DatasetSpec, application-owned DataAccessPolicy and ValidatedBars; implement strict synthetic/approved Development modes and metadata/path/calendar validation. No market artifact is created or imported. Implement completed coarse bars while execution base remains15m.

Independent gate:
- Invented CSVs/in-memory fixtures round-trip into canonical validated objects.
- Unauthorized mode/period/path fails before market open; mocked open logs confirm denied paths untouched.
- Missing artifact fails closed with no Windows/full-CSV/network fallback.
- Gaps,duplicates,infinities,invalid OHLC/timezones/headers fail without repairs.
- UTC coarse aggregation,availability,prefix invariance and partial-group behavior match hand references.
- All existing data/period tests and8 frozen hashes remain unchanged/passing.
- Record actual test outputs; no invented historical-read success.

Completion: a tested input boundary with synthetic fixtures. It is useful independently of alpha/strategy and does not imply data provisioning.

## 3. Task10D - Independent alpha, strategy and statistical contracts

Add alphas/{__init__,base,close_sma,rolling_reversal}.py; strategies/{__init__,base,sign}.py; research/evaluation.py and inference.py, plus the exact associated tests in the module catalog. These are introduced only now, not pre-scaffolded in10C. Use new pure public interfaces; keep script helpers and frozen primitives untouched.

Move no old file. Reuse frozen momentum/rolling-rank/forward-target primitives by import. Where summaries/bootstrap functions currently live in scripts, adapt the minimal pure functions into the new package modules with source-origin notes. Do not import orchestration main,ROOT/DATASET_PATH,reference directories or private script names into the new package. Synthetic equivalence tests may import the old script helpers as references without running main.

Independent gate:
- SMA96 hand/reference tests and rolling-reversal synthetic equality pass with exact masks and timing.
- Two alpha implementations combine with SignStrategy and a test-local flat strategy without changing either implementation.
- Strategy sees only completed context/account snapshot; no labels/files/engine mutation; no-action and zero are distinct.
- Label mapping is correct on15m and coarse signals,with no out-of-period tails.
- Diagnostics reproduce existing tied ranks/ordinary means/global-bin annual conventions on invented pairs.
- Bootstrap exact draw arrays/reranked multiset arithmetic match old reference; invalid draws fail as specified. No historical bootstrap or chosen L/B from outcomes.
- Existing research tests and frozen hashes remain valid; no source edits.

Completion: independent components testable without replay. This is not economic validation of either alpha.

## 4. Task10E - Generic runner and parameter-explicit analytics

Add backtest/runner.py; analytics/{__init__,performance}.py; tests/backtest/test_modular_runner.py,test_modular_equivalence.py; tests/analytics/test_performance.py. No modification of frozen execution.py/ledger.py/config.py or legacy development/performance modules.

Reuse SyntheticEngine,Account,TargetDecision,FillModel and FundingEvent unchanged. The runner owns scheduling/provenance bridge/terminal override/close-risk gate, not account math. New analytics require explicit initial equity and timing. Implement only base15m,allowed signal/rebalance multiples,single instrument,weight targets and explicit supported funding.

Independent gate:
- Engine-event and eligible legacy-adapter equivalence pass on invented data with exact decision/fill timestamps and declared numerical comparisons.
- Hourly/15m cross-schedules preserve source signal identity and causal decision availability.
- Full/partial/zero synthetic fills and funding-before-fill tests match manual accounting.
- Close-only insolvency difference is explicit and tested; legacy behavior unchanged.
- Positive-capital cases at1000,100000,250000 prove no hidden frozen-C dependency.
- Every-row and aggregate reconciliation,performance edge cases and terminal flattening pass.
- Existing backtest tests remain passing; no historical replay or performance tuning.

Completion: a deterministic in-memory modular pipeline. It is independently usable by synthetic tests without experiment filesystem infrastructure.

## 5. Task10F - Strict experiments and immutable runs

Add experiments/{__init__,config,artifacts,runner}.py and scripts/run_experiment.py; tests/experiments/test_config.py,test_artifacts.py,test_runner.py,test_cli.py,test_import_boundaries.py. Create the two exact acceptance JSON configs only in this task. Do not edit pyproject or install packages; source-layout namespace additions are discovered by the current package setup.

Require strict independent alpha/strategy selection,explicit modes/costs/funding,application-owned data policy and thin CLI. No runtime arbitrary imports,parameter grids,market downloader or OOS-unlock option. New output root proposed: .cache/experiments/<UTC timestamp>_<unique token>/; run config/hash identity distinguishes scenarios and sources. A Git SHA may be unavailable; record that honestly with source-byte hashes.

Independent gate:
- Synthetic end-to-end command emits all required schema-valid artifacts for every fixed cost scenario.
- Unknown keys/IDs,mode disagreement between CLI/config,unsafe paths and bad schemas fail before dataset IO.
- No import-time IO in new namespace files.
- Exclusive run creation,interruption,failed runs,marker/hash verification and deterministic payload tests pass.
- The Development config PRECHECK is expected to be BLOCKED while the approved file is absent; it must not trigger acquisition.
- Source/freeze preservation and existing tests pass; no old artifacts overwritten.

Completion: configuration-driven synthetic experiments,not a historical smoke success. Generic resume/checkpointing is intentionally deferred; immutable fresh runs are enough for this stage.

## 6. Task10G - Acceptance and separately gated historical smoke

First run all synthetic acceptance and unchanged existing tests, including explicit cache-local postmortem tests if used in the preservation check. Record commands,test counts,versions,runtimes and failures. Retained642+11 logs are previous results only,not claimed current runs.

Then a distinct data gate:
1. Obtain explicit authorization for provisioning and the smoke execution. Task10B's design does not grant it.
2. Identify an acceptable upstream source and reviewed bounded extraction/delivery process for the fixed January2020 subset. No original full historical CSV copy or implicit OOS read.
3. Produce/verify an immutable Development-only artifact and approved manifest with the specified schema,period,2976 expected bars and lineage. This is input provisioning,not a research parameter decision. If unresolved, publish HISTORICAL SMOKE BLOCKED and stop that branch.
4. Once authorized and verified, execute the one fixed engineering acceptance configuration,all four predefined cost scenarios. Repeat the new pipeline once as specified for deterministic scientific payload comparison; this is validation of the same configuration,not a search. Do not rerun Task7 or compare historical PnL as an equivalence oracle.

Completion gates:
- All synthetic/mechanical/isolation/frozen gates pass.
- Historical smoke reports actual status,including account-halt semantics,without requiring profit or Sharpe.
- All artifacts,checksums,data access evidence and deterministic comparisons are present.
- No source/protocol/frozen-output changes; no Validation/Final access,optimization or wider Development grid.
- State precise unresolved realism limitations. Stop; no deployment or OOS task starts.

If data cannot be supplied, engineering synthetic acceptance may be complete while Task10G historical acceptance remains blocked. Do not claim the whole historical requirement complete in that situation.

## 7. Legacy/new mapping and claims allowed

| Existing component | New use | Claim allowed after gate |
| --- | --- | --- |
| models.validate_ohlcv | Reuse inside stronger access validation | Schema reuse; not proof of complete historical data |
| periods.DEVELOPMENT | Reuse immutable bound | No new OOS authorization |
| features/rolling_rank/forward_returns | Call unchanged in adapters | Synthetic primitive equality only until actually tested |
| execution/ledger | Direct unchanged engine calls | Same account math for identical tested events |
| development.replay | Synthetic comparison oracle | Conditional synthetic equivalence,not historical replay equivalence |
| performance.py | Formula/reference source for new explicit-parameter module | Synthetic metric equality for matching definitions |
| script statistical/bootstrap helpers | Minimal pure package adaptations | Equivalence only after exact synthetic/reference tests |
| momentum checkpoint | Atomic-write pattern reference | No claim that new runs support checkpoint/resume |
| Task7/8 saved artifacts | Preserved evidence | Not regenerated or used to tune acceptance |
| Task9A proposals | Preserved design-only status | No execution/readiness improvement implied |

No implementation task is permission to edit an old frozen file when a test fails. Stop and diagnose; revise the proposed adapter/design explicitly if necessary. Do not update expected hashes,relax tolerances or lower acceptance gates to make changed behavior pass.

## 8. Current blockers and non-blockers

Blocking historical smoke: no approved local Development-only input,unverified provisioning lineage,and no separate execution instruction yet. These do not block synthetic implementation once requested.

No unresolved primary acceptance parameter is left: SMA96,Sign,15m,100000,four cost scenarios,no funding,no stops,first Development month and terminal rule are specified. Costs are hypothetical engineering assumptions; real exchange tier/funding/capacity evidence is unnecessary for software tests and remains mandatory for any later economic/deployment claim.

Linux Git absence and loose dependency declarations are recorded reproducibility risks,not authorization to initialize Git or change packaging. Use source/environment manifests meanwhile. No commits or pushes in Tasks10B's work.

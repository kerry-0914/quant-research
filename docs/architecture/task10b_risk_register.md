# Task10B - Risk register and design status

Date: 2026-10-13. Scope: design of an additive, single-instrument research framework. Nothing here certifies live operation, meaningful alpha or economic success. Risks refer to code verified in Task10A and targeted source reinspection,not speculation about unimplemented exchange services.

## Risk register

| ID / severity | Evidence or failure mode | Design control / verification | Owner task and remaining limit |
| --- | --- | --- | --- |
| R01 Critical | Original storage/main can read whole mixed-period CSV before slicing | Dedicated approved Development-only artifact; application policy before open; bounded timestamp-first parse; mocked forbidden opens |10C/10G; no artifact currently exists; logical IO protection is not an OS security boundary |
| R02 Critical | Label/unfinished-bar leakage can make synthetic returns look correct | Separate TargetFrame research branch; completed signal availability; narrow StrategyContext; prefix/future-mutation tests |10D/10E; arbitrary malicious Python is not sandboxed |
| R03 High | Frozen engine requires exactly next15m-open decisions |15m execution base only; fresh rebalance decision stamped T-15m; retain original signal provenance separately |10E; arbitrary execution bases unsupported |
| R04 High | Desired target mistaken for actual holdings after fees/partial fills | Strategy emits intent; only unchanged engine owns Account; actual snapshot on next rebalance |10D/10E; full-fill historical acceptance is an idealization |
| R05 High | Duplicate accounting or double-counted slippage/funding | Reuse apply_fill/apply_funding engine; independent audit bridge; explicit cash/equity identities and unit cases |10E; linear perpetual unit multiplier1 only |
| R06 High | Hard-coded100000/15m in legacy metrics leaks into new runs | New parameter-explicit analytics; test1000/100000/250000; no import of frozen C |10E; matching legacy metrics is a synthetic claim only |
| R07 High | Funding recorded at wrong close/day if posted late | New adapter supports only base-open funding,processed before fill but after prior close; off-grid rejects |10E; engine's broader intra-interval support is not exposed yet |
| R08 High | New close-mark halt differs from original engine | Separate runner_halted field,explicit event rule; equivalence domain excludes intentional divergence; retain residuals/invalid metrics |10E; halt is not liquidation or a complete margin model |
| R09 Critical | Accidental frozen-source edits or renewed historical rerun | New modules only; compare8 existing hashes before/after tasks; never call legacy historical main or regenerate manifests |All; old code retained,not replaced |
| R10 High | Data missing in Linux; mounted source assumed usable | Explicit BLOCKED status with no download or Windows fallback; separate reviewed subset provisioning |10G; historical acceptance cannot finish without data/authorization |
| R11 High | Output overwrite/interrupted run mistaken for valid result | Exclusive new directory; atomic artifact publication; manifest+last COMPLETED marker; failed/incomplete readers reject |10F; finalized immutability is application-level; no general resume |
| R12 Medium | Dynamic registry becomes unsafe/import-coupled | Small explicit factories for known IDs; strict config keys and independent alpha/strategy selection; no script imports in new package |10D/10F; extensions require reviewed code changes,not arbitrary config imports |
| R13 High | Ported statistical helpers silently change old math/RNG | Record origin; explicit expanded/reference equivalence; exact draw stream; distinct invalid-draw semantics |10D; bootstrap implementation does not certify L/stationarity/inference validity |
| R14 High | Global bins or selected regimes treated as causal strategy filters | Research-only joins; fixed documented retrospective conditioning; optional predeclared calendar regimes; no outcome-derived splits |10D; economic inference/Task9A remains separate |
| R15 Medium | Unpinned manifest/transitive NumPy/no Linux Git undermine reproducibility | Record actual package versions,source bytes,config/data identities; Git unavailable explicit; no environment changes now |10F; environment lock and Git workflow remain separate decisions |
| R16 Medium | Tuple concatenation in unchanged engine scales poorly | Keep known limitation; bounded first-month smoke; measure actual runtime later without changing model |10E/10G; no optimization or multi-asset scale claim |
| R17 High | Full fills,hypothetical cost rates/no funding mistaken for viable trading | Label every scenario,keep exact assumptions,never use profit as acceptance; no live/paper execution integration |10G; execution realism and capacity remain unverified |
| R18 Medium | Cached prior test success presented as current acceptance | Every implementation task records fresh commands/results;642+11 are prior references only |10C-10G; Task10B runs no pytest |
| R19 High | Missing signal silently ffilled or flattened | Explicit warmup/unavailable/zero statuses; invalidate previous signal on a new missing record; actual position preserved by no-action |10D/10E; complete-data SMA unexpected post-warmup missing is fatal |
| R20 Medium | Floating noise/tolerance changes economic decisions | No epsilon in sign/target/order logic; only diagnostics have stated tolerances; exact zero fixtures and sign masks |10D/10G; future cross-platform numerical policy requires measured evidence |
| R21 High | Initial/task state confused across cost scenarios or runs | Independent strategy/engine state per run/scenario; immutable config; fixed scenario order; deterministic repeats |10E/10F; no shared global current position |
| R22 Medium | Partial resampled candles or misaligned frequency origin | Explicit UTC-day anchor and full constituent count; available_at at aggregate end; reject invalid frequencies/gaps |10C/10E; arbitrary sessions/time zones/holiday calendars unsupported |

## Decisions settled by this design

- Additive modules,unchanged frozen sources and protocols.
- Two execution modes,synthetic first and approved Development only.
- One instrument/account and15m execution base; separate completed signal/rebalance schedules.
- Independent Alpha and Strategy interfaces; weight-target intent only in v1.
- Existing engine owns fills/accounting; new adapter owns clock/provenance and additional close-halt rule.
- Generic initial equity analytics; no hidden frozen configuration dependency.
- Exact SMA96+Sign engineering acceptance,100000 capital,four hypothetical cost scenarios,funding excluded,no stop/take-profit,no optimization.
- Historical smoke uses the earliest Development month only after separate safe provisioning/execution gates.
- No general resume,live broker,multi-asset,limit-order,intra-base-bar funding or arbitrary execution-frequency support is claimed.

## Blocking decisions and facts

Historical execution is blocked by the absent approved Development-only input and uncompleted provisioning authorization/lineage review. Choosing a safe source and producing its manifest cannot be inferred from the architecture inventory. Task10G must report blocked rather than claim historical acceptance if this remains unresolved.

Later implementation requires the user's next task instruction; writing these documents is not implementation authorization. No numeric economic hurdle,inference calibration,owner loss budget or actual exchange cost evidence is needed for the engineering tests, but all remain relevant to any later economic/deployment work. Task9A remains NOT READY TO FREEZE. Do not treat its unresolved economic design as resolved by technical acceptance.

The Linux Git workflow and stronger dependency locking are unresolved operational decisions. They do not justify Git initialization,package changes or delays to purely synthetic testing within a separately authorized implementation task.

## Design review checklist

Before coding, cross-check these six files as one specification:
- [Target/module catalog](task10b_target_architecture.md)
- [Interface and timing contracts](task10b_interface_contracts.md)
- [Data/OOS design](task10b_data_oos_design.md)
- [10C-10G migration](task10b_migration_plan.md)
- [Acceptance tests](task10b_acceptance_tests.md)
- This risk register

Every production module has a path,responsibility,public interface,dependencies,reuse source,test path and risk in the catalog. No proposed source/config/test file is created by Task10B. Future implementation discrepancies must be resolved openly; do not silently relax gates,modify legacy expected hashes or relabel partial completion.

## Scope verification

Task10B uses all Task10A reports,inspects relevant actual source as text,and compares existing frozen digests. New documents alone are written under docs/architecture. No new alpha computation,synthetic tests,historical research/backtest,data download/OOS access,environment modification,artifact regeneration or Git mutation occurs. Final preservation and document-completeness checks are recorded below when performed.


### Final Task10B documentation verification

- All six requested design documents exist; all relative document links resolve.
- All19 proposed production module/namespace paths are still absent: no framework files were implemented or scaffolded.
- All68 Task10A-inventoried Python/source/root/research-document files retain their recorded sizes and modification timestamps.
- All eight existing Task7 frozen SHA-256 comparisons match; no manifest was rewritten.
- Task10A report sizes match their recorded verification inventory; its documents remain unchanged.
- Reviewed acceptance constants,15m engine boundary,independent schedules,source-versus-decision timing,funding restrictions,initial-equity parameters and10C-10G gates for consistency.
- No pytest,alpha calculation,bootstrap,historical backtest,market/OOS read,download,dependency change or Git operation was performed in Task10B.
- These are design/completeness/preservation checks,not empirical equivalence or acceptance-test results. Saved historical ledgers were not reopened or rehashed.

STOP after Task10B. Implementation and the gated historical smoke remain future tasks.

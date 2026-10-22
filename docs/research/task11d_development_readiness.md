# Task 11D - BTC 4H Momentum Development data readiness

Date: 2026-10-16 (Asia/Taipei). Repository: /home/kerry/projects/quant-research.

## Decision and authority

**Descriptive protocol: READY as a frozen design. Development data, application admission and historical execution: NOT READY. Formal inference remains BLOCKED and is prohibited in this mode.**

This document defines restricted study mode **task11d_4h_momentum_descriptive_v1** under the owner's Task 11D scope instruction. It is a visible descriptive-only addendum to [Task 11A](task11a_4h_momentum_design.md), not a replacement or a claim that the original inference deliverables have been completed. The current instruction authorizes this design document only. It grants no source-object acquisition, provisioning, data registration or historical execution permission.

Reviewed Task 11A, the [Task 11B implementation report](task11b_synthetic_implementation_report.md), the authoritative blockers in [Task 11C](task11c_readiness_review.md), [Task 10B data/OOS architecture](../architecture/task10b_data_oos_design.md), actual access/gate/research implementations and relevant existing denial-test source. Provider schema documentation was consulted; no market API, archive, checksum sidecar or protected data directory was accessed. Earlier synthetic test results are prior evidence, not newly executed checks.

Only this document is created. No code, config, grants, datasets, existing evidence or statistical method is changed. No historical observations, historical result payloads, mixed-period archive or OOS data are read or hashed. No research, simulation, pytest, provisioning, installation or backtest command is run.

## 1. Frozen descriptive-only study

### Scope, equations and timing

| Property | Frozen requirement |
| --- | --- |
| Mode | task11d_4h_momentum_descriptive_v1; descriptive only |
| Instrument / market | BTCUSDT perpetual, Binance USD-M; existing market identity binance_usdm_perpetual |
| Exact input interval | [2020-01-01T00:00:00Z,2025-01-01T00:00:00Z) |
| Original input | Complete 15-minute OHLCV, UTC bar-open timestamps |
| Signal | Completed 240-minute candles, UTC opens 00,04,08,12,16,20 |
| Ordered lookbacks | N=[3,6,12,18,42], measured in 4H intervals |
| Ordered horizons | H_4H=[1,2,3,6,12]; H_base=[16,32,48,96,192]; horizon_minutes=240*H_4H |
| Alpha | M_t(N)=C_t/C_(t-N)-1; unchanged frozen trailing_momentum |
| Forward label | R_t(H)=C_(t+H)/O_(t+1)-1; unchanged NextOpenCloseTarget on original 15m bars |
| Signal timestamps | signal_bar_open=T_t; available_at=signal_bar_close=T_t+4h |
| Label timestamps | entry_at=T_t+4h; exit_at=entry_at+4h*H_4H |
| Warmup | Exactly N unavailable rows; N+1 completed closes required; first valid index N; no pre-2020 input |
| End support | Last H_4H signal rows have unsupported labels; no 2025 label extension |

Each 4H candle requires exactly 16 consecutive base candles: first open, max high, min low, last close and summed base volume; left-closed/left-labeled and UTC-midnight anchored. Historical as_of is the fixed authorized endpoint, not the current clock. No partial groups are permitted in this aligned complete-period study.

A completed final in-period candle may close exactly at 2025-01-01T00:00:00Z. A candle opening at that instant is outside the dataset and must not be acquired/read. Next-open is a research label convention, not a promise of executable prices after publication.

All 25 cells remain in N-major order, with H varying in the fixed column order:

| N / H_4H | 1 | 2 | 3 | 6 | 12 |
| --- | --- | --- | --- | --- | --- |
| 3 | (3,1) | (3,2) | (3,3) | (3,6) | (3,12) |
| 6 | (6,1) | (6,2) | (6,3) | (6,6) | (6,12) |
| 12 | (12,1) | (12,2) | (12,3) | (12,6) | (12,12) |
| 18 | (18,1) | (18,2) | (18,3) | (18,6) | (18,12) |
| 42 | (42,1) | (42,2) | (42,3) | (42,6) | (42,12) |

### Samples and permitted outputs

For K complete coarse bars, primary common support is t=42 through K-13 inclusive, K-54 observations in every cell. Secondary full-cell support is t=N through K-1-H inclusive, K-N-H observations. Within a cell retain exact signal-ID target matching. Across N align by instrument, source identity and validated chronological signal-bar-open timestamps, verifying available_at=open+4h; never join differing N by signal ID or arbitrary row position.

Calendar expectations, not observed dataset counts:

| Calendar property | Expected value |
| --- | --- |
| Days | 1,827 |
| 15m input rows | 175,392; first open 2020-01-01 00:00, last open 2024-12-31 23:45 UTC |
| Complete 4H rows | K=10,962; last open 2024-12-31 20:00 UTC |
| Primary paired rows per cell | 10,908; signal opens 2020-01-08 00:00 through 2024-12-29 20:00 UTC |
| Secondary paired rows per cell | 10,962-N-H_4H, ranging from 10,908 to 10,958 |
| Annual base counts | 35,136 each in 2020/2024; 35,040 each in 2021/2022/2023 |

Permitted future outputs, preserving Task 11A definitions:

- Spearman as Pearson correlation of within-sample average ranks, plus labeled secondary Pearson; both dimensionless, with constant/insufficient samples explicitly unavailable. Report every cell on both supports without ordering by outcome.
- All five quintile conditional means/medians, counts and edges, plus mean and median Q5-minus-Q1 descriptive spreads. Returns/spreads are decimal gross price labels, with separately named bps displays; costs and funding are excluded, with no portfolio-PnL interpretation.
- pd.qcut(q=5,duplicates="raise") on each global primary/secondary sample. Primary memberships for a fixed N are shared across H; secondary memberships use each cell's own support. Keep those memberships for annual/slot conditioning. Duplicate edges make quintiles unavailable; no artificial tie-breaking or fewer-bin fallback. Require at least two observations for bucket means/medians, and disclose counts.
- Annual results for 2020-2024 assigned by signal_bar_open year; within-year ranks for annual IC, global memberships for annual buckets, no January warmup reset. Retain/count targets crossing internal year boundaries only when their entire support stays within Development.
- Unconditional forward-return mean/median and sign fractions/counts; returns conditional on positive/negative/zero momentum and differences from unconditional baselines. Directional mask is M!=0 and R!=0, with excluded zeros and sign-class counts, hit rate, always-positive/negative, retrospective majority direction, advantages and balanced accuracy when both classes exist. None is a funded buy-and-hold benchmark or proof of causality beyond drift.
- Fixed dependence lags [1,2,3,6,12,24,42,54,126,252] in 4H units for momentum, labels and rank products, plus six UTC-slot summaries. Rank-product ACF is descriptive, not an influence function, calibrated variance or effective sample size.
- Original signal identities, raw statuses and disjoint exclusion reasons; warmup, unsupported tails, common-support trim, eligible counts, ties/unique values/zeros, sparse/empty buckets and cross-year exits, pooled and by year. Data errors must not be hidden as missing signals.

Missing/nonfinite/nonpositive prices, invalid OHLC bounds, negative volume, wrong/duplicate/out-of-order timestamps, gaps, unexpected partial groups or unexpected post-warmup Alpha missingness stop the study. Never sort, deduplicate, fill, interpolate, winsorize, fabricate bars or silently shorten the sample to continue. Zero volume and exact zero momentum remain valid. Explicit undefined descriptive metrics may be reported with their status; they are not zeros and do not justify dropping a cell.

### Prohibited outputs and interpretation

For this historical mode, bootstrap computation and confidence intervals, adjusted or unadjusted inferential p-values, significance declarations/stars, rejected-null decisions and positive-confidence-bound flags are prohibited. Future config and report schemas must enforce this restriction; a user-settable enable-inference switch is not part of this mode.

Also prohibited: best-cell selection, parameter optimization, grid expansion, sign reversal to rescue results, outcome-selected regime segmentation, trading Strategy/Account construction, backtest execution, Sharpe, trading/net-profit claims and any Validation/Final access. Report all 25 descriptive outcomes without selecting an Alpha.

Joint IC bands, spread intervals and formal hypothesis decisions from Task 11A are **DEFERRED / PROHIBITED_IN_THIS_MODE**, not implicitly passed or replaced. Their frozen B/seed/L definitions remain unchanged in Task 11A; none is executed here or in this proposed descriptive run. Task 11C's coverage, dependence and nonstationarity blockers remain authoritative. Finite-sample descriptions do not establish predictive generalization, tradability, profitability or formal inference validity.

## 2. Existing mechanisms and actual gaps

| Inspected mechanism | Reusable behavior / restriction |
| --- | --- |
| [data/access.py](../../src/quant_research/data/access.py) | Exact DatasetSpec and independently supplied DataAccessPolicy; read_allowed defaults false; metadata digest, no-follow regular-file access, bounded timestamp-first parsing, exact calendar and byte/canonical-value checks |
| [experiments/development.py](../../src/quant_research/experiments/development.py) | Application registration pins January project/config/manifest/content/owner identities; not an approval for this study |
| [provision_task10g_b.py](../../scripts/provision_task10g_b.py) | Hard-coded January 2020 ZIP/member/checksum/size/ranges/schema; validates calendar and publishes new canonical output without replacement; not a five-year provisioner |
| [momentum_config.py](../../src/quant_research/experiments/momentum_config.py) | Synthetic-only, 2000..2009 fixture dates and at most 4,096 coarse bars; JSON cannot request this historical interval |
| [momentum_runner.py](../../src/quant_research/experiments/momentum_runner.py) | Preflight rejects non-synthetic policies before dataset/output IO; disabling inference does not enable historical input |
| [momentum_study.py](../../src/quant_research/research/momentum_study.py) | Independently rejects non-synthetic input; descriptions are reusable but an approved historical admission design still needs implementation |
| [experiments/runner.py](../../src/quant_research/experiments/runner.py) | Existing experiment path executes strategy backtests; must not be used for this descriptive study |

Do not change the January script, January grant or existing synthetic admission rules to broaden permission. Do not relabel observations as synthetic, monkeypatch production guards, pass a directly constructed historical policy to lower-level code or use generic load_ohlcv to bypass application authorization.

The existing January dataset's documented existence does not establish full-period availability. No data directory, source archive or protected manifest was inspected. A complete approved five-year dataset is **UNVERIFIED**, not declared absent.

## 3. Source identity, schema and integrity requirements

### Candidate source, not an approval

The inspectable January mechanism points to Binance's month-specific USD-M klines distribution. Provider documentation distinguishes USD-M from COIN-M, describes a twelve-field kline format, provides ZIP checksum sidecars and warns that archives can be revised. These facts support a candidate source review, not approval or verified coverage of the 60 requested months. See [Binance public-data documentation](https://github.com/binance/binance-public-data/blob/master/README.md).

The exact **candidate object-name set**, derived from that existing naming mechanism, is:

    Origin: https://data.binance.vision
    Prefix: /data/futures/um/monthly/klines/BTCUSDT/15m/
    Object: BTCUSDT-15m-YYYY-MM.zip
    Expected CSV member: BTCUSDT-15m-YYYY-MM.csv
    Checksum object: BTCUSDT-15m-YYYY-MM.zip.CHECKSUM
    YYYY in {2020,2021,2022,2023,2024}
    MM in {01,02,03,04,05,06,07,08,09,10,11,12}

This specifies 60 candidate data URLs and their 60 sidecars without discovery of other periods. Each object is intended to contain exactly [month_start,next_month_start); December 2024 ends at the exclusive boundary. There are no 2019/2025 objects, symbol scans, all-history exports, spot, COIN-M, index-price, mark-price or continuous-contract substitutions. If this source cannot supply the exact scope, stop for another reviewed source plan; no API/daily/archive fallback is approved.

Candidate names are not immutable byte identities. Current existence, completeness, schemas, ZIP directory metadata, compressed/uncompressed sizes, SHA-256 digests, source revision identities and any new local artifact identity/path remain **UNKNOWN / NOT APPROVED**. None is fabricated. January constants in the old script identify only its old approved source version; do not treat them as freshly verified or reuse their approval for other objects. Matching provider data documentation does not establish that all months share January's exact reserved-field/header/parser assumptions.

A future source inventory must record each exact URL/filename, requested month, expected member set, source version/checksum and checksum-file identity, size/decompression bounds, timestamp unit/header/schema version, upstream attestation of instrument/market/interval/scope and acquisition metadata. Pin the reviewed documentation revision as well. A URL, ETag or retrieval timestamp alone is not a content version. Source updates require a new reviewed identity; never silently refresh hashes to accept changed data.

### Required schema, units and calendar

| Field / representation | Required interpretation |
| --- | --- |
| Source open_time | Explicitly attested UTC Unix milliseconds for the reviewed 2020-2024 USD-M format; do not guess units by magnitude |
| Source close_time | Under that format, open_time+900,000-1 milliseconds; exclusive availability is open_time+900,000 milliseconds |
| Source twelve fields | open time, O,H,L,C, volume, close time, quote volume, trade count, taker-buy base volume, taker-buy quote volume, reserved/ignore; exact header policy/field semantics must be reviewed per schema |
| Canonical timestamp | Aware UTC bar-open time, exactly on the 15m grid, serialized by existing canonical-ohlcv-v1 |
| Canonical O,H,L,C | USDT per BTC; finite strictly positive real values and valid high/low relationships |
| Canonical volume | Traded base-asset BTC quantity for this contract schema, not quote-USDT volume, trade count or COIN-M contract count; provider units must be attested before ingestion |
| Canonical columns | Exactly timestamp,open,high,low,close,volume in that order |
| Canonical values | Float64 OHLCV with existing versioned .17g / LF UTC serialization; no in-place source transformation |

The source unit/header/close-time statements are the required prospective source contract, not observations verified over 60 files. Any different documented format requires source-parser design review before provisioning; no automatic heuristic conversion is allowed. Extra upstream fields must be validated under the reviewed schema rather than ignored when malformed. In particular, January's reserved-field-equals-zero check must not be assumed universal without review.

Require all 175,392 expected base opens exactly once in chronological order. Per-month counts are days_in_month*96: 2,688/2,784/2,880/2,976 for 28/29/30/31-day months. Check month transitions, leap days in 2020/2024, first/last timestamps, no overlap or missing row, no extra/trailing payload and complete final candles. The 4H aggregation must then have exactly 10,962 rows and no omitted groups. These are deterministic calendar requirements, not empirical completeness findings.

### Manifest and version contract

Reuse the strict existing v1 manifest, whose parser rejects unknown/missing top-level fields:

| Group | Required fields / fixed values |
| --- | --- |
| Identity | schema_version=1; new independently approved artifact_id; instrument=BTCUSDT; market=binance_usdm_perpetual; base_minutes=15 |
| Coverage | period_start,period_end; first_open,last_open; row_count=175392; exact boundaries and first/last opens above |
| Storage | canonical_columns; approved relative_path; positive exact byte_count; content_sha256; canonical_values_sha256 |
| Semantics | serialization_version=canonical-ohlcv-v1; utc_convention=UTC bar-open; completion_semantics=available_at=open+interval; permitted_period=development |
| Quality | quality_checks with boolean schema,calendar,finite,positive_prices,nonnegative_volume attestations, backed by actual validation |
| Lineage | upstream_reference; provisioning_method; provisioning_version; UTC provisioned_at; provisioning_approval |

Unknown digests/paths/artifact IDs are not populated by this design. Actual canonical file byte count and digests are computed only during separately authorized provisioning. Provider object hashes, canonical byte hash, canonical-value hash, source-inventory hash, manifest hash and code/protocol/config hashes have different roles; record them separately. If canonical serialization makes the byte/value digests equal, establish that by calculation, not assumption.

Keep the manifest within the existing 64 KiB metadata bound. Use compact, versioned JSON inside upstream_reference for the ordered source inventory or an approved metadata sidecar path plus its SHA-256. Do not append new top-level manifest keys to evade the strict parser. If a sidecar is used, the new application gate must verify its bounded metadata identity and inventory binding before market-file admission; the existing generic loader does not automatically validate a referenced sidecar. Full HTTP/source metadata can be retained separately under immutable, approved paths.

Provisioning provenance must identify the explicit owner permission and its digest, provisioner/parser source hashes and versions, source documentation revision, all source object/member identities and checksums, and exact transformations. The canonical manifest itself is pinned independently in application registration after review. A checksum is integrity evidence, not owner authorization or proof of source truth.

## 4. Safe bounded provisioning procedure - future approval only

No step in this procedure is executed by Task 11D.

1. Obtain owner approval for source-identification work, a finite allowlist and explicit request/byte/time bounds. Resolve unknown object metadata/checksums through that approved process before freezing acquisition identities. No broad bucket listing or market endpoint request. Metadata work is not permission to inspect member prices; an arbitrary ZIP tail range can include compressed member bytes and must not be called metadata-only. If safe directory-only retrieval cannot be established, request a separately reviewed bounded read of that exact Development object or stop.
2. Freeze the source inventory and reviewed parser, then obtain explicit bounded provisioning approval for those source versions, the complete fixed interval and new non-overwriting destinations. Do not begin while required checksum, member, byte or expansion bounds are unknown. Source inventory/metadata and actual data acquisition approvals may be staged; neither is provided here.
3. Acquire only the approved objects and their matching sidecars. Reject redirects, unexpected responses, over-bound bodies, changed hashes or unreviewed variants. Validate SHA-256 before decompression; verify expected single CSV member, central/local metadata consistency, allowed compression, CRC, path safety and per-member/aggregate expansion bounds. Do not use extract-all, traverse nested archives or access a mixed-period object.
4. Parse each approved month in fixed chronological order. Compare each timestamp token against the exact expected UTC month grid before requesting/parsing its numeric suffix; validate close-time and every required upstream field. Reject bad header policy, duplicate/gap/out-of-period timestamps, malformed numbers and extra rows. Do not sort/skip/truncate/repair. A source/member name is not sufficient proof of calendar correctness.
5. Preserve source objects unchanged in the newly approved versioned location. Serialize separately transformed canonical OHLCV into a fresh staging path; validate per-month and whole-period continuity/schema, hashes, counts and complete 4H support. Missing data stops provisioning. No historical Alpha or descriptive result is calculated during provisioning.
6. Publish the verified canonical artifact, source inventory and manifest with exclusive no-replace publication and a final valid seal; no incomplete staging dataset is eligible for registration. Record source/parser/environment/approval identities. On failure leave clearly failed/unregistered staging evidence; do not overwrite existing January, Task 7, Task 10G-B/10H or Task 11B evidence.
7. Submit actual immutable identities and quality/provenance audit for independent registration approval. Provisioning alone never enables the historical research application.

No original mixed-period CSV/ZIP may be opened, hashed, copied, extracted or filtered for this plan, even if its desired rows precede OOS. Reusing a previously approved January component in a newly assembled dataset would itself need explicit scope/source/provenance approval; the January permission does not propagate.

Timestamp-first parsing and verified Development-only artifacts limit accidental leakage. They are not guarantees about arbitrary hostile archive contents, filesystem buffering or kernel prefetch. Approvals, known dedicated scope, bounded parsing and independent manifest identity are all required.

## 5. Minimal application-owned authorization design

### Independent approval record

A small dedicated research application registration is required, separate from the existing January registration. It must bind:

- This restricted study/mode and exact interval, instrument/market/frequencies/grid.
- Canonical protocol-document and descriptive config hashes, the reviewed application implementation identity and permitted output schema/root.
- Exact new DatasetSpec including artifact ID and canonical relative paths, one approved non-symlink absolute data/project root, independently pinned manifest/content/canonical-value and source-inventory digests.
- Explicit owner provisioning, registration and descriptive historical execution references/digests with their distinct scopes. A registration prepared without execution permission must remain non-executable.

The experiment config describes a request only. It cannot supply authority, replace expected hashes/root, choose a loader, add an OOS unlock, assert owner_approved/read_allowed or enable inference. Registration is application-owned and reviewed against owner instructions; a matching string inside a manifest cannot create it. No generic trust-any-manifest mode or arbitrary Python plugin is needed. DataAccessPolicy is constructed by the approved application only after independent admission checks; its constructor alone is not an authorization workflow or OS sandbox.

### Required admission order

| Stage | Check | Permitted IO at this point |
| --- | --- | --- |
| 1 | Strict config/mode/schema, exact fixed scope and prohibited-feature rejection | Explicit config and source/protocol documents only |
| 2 | Independent owner execution permission and exact registration/config/spec/root/path/digest match | No market data or unapproved manifest/source discovery |
| 3 | Pinned regular manifest and any pinned inventory metadata; verify hashes, scope/schema/count/size/approval links | Only registered bounded metadata; no canonical prices yet |
| 4 | Approved canonical regular file through existing no-follow loader; size/stability, timestamp-first calendar, content/value digests and quality | Exactly the authorized Development artifact |
| 5 | Completed 4H Alpha/targets and descriptive tables; immutable output verification | Approved data only, new research output root only |

Both stages 1 and 2 precede any market-file open and any attempt to resolve missing datasets by discovery. Missing/invalid metadata at stage 3 fails before canonical prices are opened. Stage 4 integrity problems may require inspecting the admitted file to detect them; they are not falsely advertised as all detectable before file open.

The dedicated path must reuse pure research components and exclude Strategy, Account, run_backtest and bootstrap/inference imports/calls from historical orchestration. Do not call the existing trading experiment runner. Narrow implementation changes to support the new approved input type need future authorization and synthetic tests; neither simply removing a synthetic guard nor bypassing it is acceptable.

### Denial verification: what is established and what is pending

Static inspection confirms current denial order: MomentumResearchConfig rejects historical mode; momentum_runner.run_research calls preflight_research before load_dataset/output creation; that preflight rejects any Development/January policy; build_study additionally rejects historical input. The low-level loader rejects default-denied or mismatched requests before _open_regular. The January _check_request rejects a different config/root before metadata reads, and its subsequent policy checks independently pin its January identities.

Existing invented-input tests inspected in [test_access.py](../../tests/data/test_access.py), [test_development_grant.py](../../tests/experiments/test_development_grant.py) and [test_momentum_11b.py](../../tests/research/test_momentum_11b.py) contain no-open/no-loader sentinels for invalid scope, missing independent permission, wrong root/spec/digest/config and January-policy reuse. Task 11B's passing results are prior evidence only; no tests are rerun here.

The new historical descriptive gate is unimplemented, so its runtime denial guarantee is **BLOCKED pending implementation and synthetic verification**. Required future cases:

| Request / failure | Required denial point |
| --- | --- |
| Missing owner permission, absent registration or self-grant fields | Before market or unregistered metadata open |
| Wrong instrument, market, dates, preperiod warmup or postperiod labels; either OOS period | Before market open |
| Wrong root, traversal, symlink/special-file path, wrong artifact/config/protocol/digest, January grant reused | Admission/path guard before market open |
| Inference/p-value/strategy/backtest switch or arbitrary loader | Config/admission rejection before market open |
| Missing/changed/wrong-scope registered manifest or inventory | Bounded metadata verification before canonical price open |
| Missing dataset or failed integrity | Stop; no network, mixed archive, Windows mirror, old ledger, cache or OOS fallback |
| Invalid in-file timestamp or extra suffix | Timestamp/count guard; do not parse out-of-period numeric prices |
| Unauthorized computation despite correct admitted data | Bootstrap/trading sentinel tests fail the new implementation; no successful publication |

Future synthetic tests must also cover all 25 identities/timing/supports at the intended full calendar size, failure/no-COMPLETED behavior, prohibited output-field absence and repeated scientific-payload equality. No new test or code infrastructure is added in this design task.

## 6. Readiness checklist

Statuses are exactly READY, BLOCKED or REQUIRES OWNER APPROVAL. READY describes the specified requirement, not permission to execute another stage.

| Area | Requirement | Status | Evidence / remaining action |
| --- | --- | --- | --- |
| 1. Descriptive protocol | Fixed scope, equations, grid, samples, outputs and prohibitions | READY | Frozen by the current scope instruction in this document; Task 11A unchanged |
| 1. Descriptive protocol | Reusable Alpha/target/diagnostic arithmetic | READY | Task 11B synthetic implementation; no inference-validity implication |
| 1. Descriptive protocol | Dedicated historical descriptive config/admission/output implementation | BLOCKED | Current config/runner/study remain synthetic-only |
| 1. Descriptive protocol | Permission to implement/test the new path | REQUIRES OWNER APPROVAL | Current task is documentation only |
| 2. Data source/provenance | Candidate monthly-object set and required schema/calendar | READY | Precisely specified candidate set and contract, not approved bytes |
| 2. Data source/provenance | Actual 60 source versions, checksums, bounds and unit/header attestations | BLOCKED | Unknown; no source objects or sidecars opened |
| 2. Data source/provenance | Source-identification/metadata requests and acceptance of source inventory | REQUIRES OWNER APPROVAL | Finite request scope and source trust must be approved independently |
| 2. Data source/provenance | New dataset identity, manifest and verified complete coverage | BLOCKED | No five-year approved identity established; physical availability unverified |
| 3. Data provisioning | Bounded procedure and non-overwrite/integrity requirements | READY | Design above; not an acquisition capability already tested across 60 months |
| 3. Data provisioning | Reviewed full-period provisioner/parser and synthetic acceptance | BLOCKED | January code cannot be generalized by approval assumption |
| 3. Data provisioning | Actual acquisition/transformation/publication permission | REQUIRES OWNER APPROVAL | Exact source inventory, versions, bounds and destinations required |
| 4. Application access authorization | Minimal independent registration/admission contract | READY | Design only; no active registration created |
| 4. Application access authorization | Dedicated gate implementation and deny-before-open verification | BLOCKED | Future synthetic implementation/test stage |
| 4. Application access authorization | Register real dataset/root/manifest and activate approved permissions | REQUIRES OWNER APPROVAL | Actual independently checked immutable identities required |
| 4. Application access authorization | Existing January gate unchanged | READY | Source preserved; no broader authority inferred |
| 5. Historical execution authorization | Study-specific descriptive read/execution permission | REQUIRES OWNER APPROVAL | Must bind final protocol/config/code and registered dataset/output identities |
| 5. Historical execution authorization | Safe executable end-to-end historical path | BLOCKED | Source/provisioning/integrity/registration/gate requirements unresolved |
| 5. Historical execution authorization | Validation and Final remain excluded | READY | Explicit scope prohibition and existing admission restrictions; no OOS access |
| 6. Statistical inference validity | Validated bootstrap/family/spread coverage | BLOCKED | Task 11C limitations unchanged; no new calibration |
| 6. Statistical inference validity | Exclude confidence intervals, p-values and significance from this mode | READY | Frozen prohibition; future runtime/output enforcement still required above |

Historical execution is not ready merely because Task 11B tests passed. Formal-inference readiness is unnecessary for finite-sample descriptive tables but cannot be inferred from them or from this restricted protocol.

## 7. Missing approvals, proposed stages and stop conditions

The missing permissions are: synthetic implementation of the new application/provisioner; bounded source-identification work; actual provisioning of the independently reviewed source set; registration of actual immutable dataset identities; and historical descriptive execution. No present instruction supplies these. Owner approval of one stage does not imply another. A later instruction may explicitly authorize several named stages, but unknown identities must still be resolved and reviewed before admission.

Minimal proposed progression:

1. **Next: Task 11E - synthetic-only descriptive gate and bounded provisioner implementation**, only after explicit owner authorization. Implement the smallest dedicated config/registration/admission/report path and finite-source parser/provisioner functions. Keep real registration inactive and source identities pending. Test exclusively invented calendars, fake HTTP/ZIP/manifest inputs and sentinels, including full intended row count; no live metadata requests or observations, no statistical method changes, no dependency installation, no old grant edits.
2. **Separately authorized source qualification/provisioning:** resolve and freeze the exact 60-object metadata inventory under bounded permission; obtain actual provisioning authority; validate/publish only the fixed Development dataset to new approved locations and report its real hashes/quality. No Alpha research at this stage.
3. **Independent registration review:** obtain permission to bind the actual dataset/root/manifest/source-inventory identities to the dedicated application. Preserve January permission and fail if any identity differs. Registration without execution permission leaves execution denied.
4. **Separately authorized descriptive historical study:** only after all gates pass, run the frozen restricted mode and immutable reporting on the exact authorized dataset. No bootstrap, significance, optimization, backtest or OOS. No command to do so is executed or enabled here.

Stop on missing/ambiguous approval or identity, unavailable/unattested source object, unknown required bounds/hash, unexpected source revision/redirect/schema/member, source containing mixed/OOS scope, malformed/gapped/extra calendar, quality/integrity mismatch, changed code/config/protocol, unsafe path or data mutation, attempted inference/trading feature, scientific non-reproducibility, or any need to modify frozen files/old artifacts. Do not repair, broaden access, change period or choose favorable cells to continue. A failed stage cannot publish a trusted successful study.

Validation [2025-01-01,2026-01-01) and Final [2026-01-01,2026-07-01) stay CLOSED. Task 10B/11C's prior broader-program exposure caveat for 2025 remains; this task neither treats it as pristine nor proposes opening a replacement OOS sample.

## 8. Preservation and verification

All eight frozen Task 7 fingerprints are verified against the unchanged [fingerprint manifest](task7b2a_fingerprints.json) before and after the document-only change. All 142 pre-existing source/test/script/config/document/project files captured at entry retain their original SHA-256 values, including Task 11A-11C and the January grant/provisioner. Only this report is added.

Existing evidence is preserved by no writes/access to its payloads; no historical output was hashed to claim preservation. No market source or checksum object was requested, no protected data path was opened and no access registration was modified. Final document review checks local references, fixed interval/count/timing consistency and scope/status distinctions. No tests were run, consistent with the repository documentation-only workflow.

**STOP after this readiness document. Provisioning, registration, historical execution and either OOS period remain unauthorized.**

# Task 11C - Statistical readiness and historical research gate review

Date: 2026-10-16 (Asia/Taipei). Repository: /home/kerry/projects/quant-research.

## Decision

**Engineering:** the Task 11B synthetic research implementation has credible, reproducible acceptance evidence for the specified arithmetic and timing. **Historical execution: BLOCKED. Formal inference: NOT READY. Economic alpha validation: NOT PERFORMED.**

Descriptive-only Development research is methodologically acceptable in principle, subject to an explicitly approved protocol addendum, a dedicated historical application gate, an independently identified and authorized dataset, and synthetic acceptance of that path. This review grants none of these permissions. The current code deliberately accepts synthetic inputs only; passing an authorized-looking low-level policy or disabling inference does not make it a historical runner.

No historical observations, protected market manifests, raw archives, saved market ledgers or OOS observations were read. No tests, simulations, signal calculations, bootstrap draws, experiments, provisioning, downloads of market data, dependency changes or fixes were executed. Work consisted of source/report/test inspection, read-only verification of existing invented Task 11B artifacts, scalar arithmetic on documented settings, academic-method references and this new document.

## Evidence inspected and engineering finding

Authoritative documents: [Task 11A](task11a_4h_momentum_design.md) in full and [Task 11B report](task11b_synthetic_implementation_report.md). Actual code reviewed:

- [Alpha adapter](../../src/quant_research/alphas/time_series_momentum.py), [resampling](../../src/quant_research/data/resampling.py), unchanged NextOpenCloseTarget in [evaluation](../../src/quant_research/research/evaluation.py).
- [Study/panel construction](../../src/quant_research/research/momentum_study.py), [diagnostics](../../src/quant_research/research/momentum_diagnostics.py), [joint inference](../../src/quant_research/research/momentum_inference.py), reused [bootstrap primitives](../../src/quant_research/research/inference.py), [coverage generator](../../src/quant_research/research/momentum_coverage.py).
- [Config](../../src/quant_research/experiments/momentum_config.py), [runner](../../src/quant_research/experiments/momentum_runner.py), [research CLI](../../scripts/research_4h_momentum.py), [acceptance config](../../configs/research/task11b_momentum_synthetic.json).
- Both synthetic [test modules](../../tests/research/test_momentum_11b.py), [additional tests](../../tests/research/test_momentum_11b_extra.py), [artifact verifier](../../src/quant_research/experiments/artifacts.py), [data access](../../src/quant_research/data/access.py), [January registration](../../src/quant_research/experiments/development.py) and [January provisioner source](../../scripts/provision_task10g_b.py). No provisioner or historical grant function was invoked.

Read-only verify_run checks succeeded for these existing directories, relative to repository root:

| Existing synthetic evidence | Manifest SHA-256, verified against COMPLETED |
| --- | --- |
| .cache/research/task11b/20261016T055931_23a9fd9693a34e4d9d064aee6821e17c | 73244fb23a1dddf0559a4e1238317a790dd3556c5a45121fdb66e352b85855df |
| .cache/research/task11b/20261016T060306_ee9f04aeaf394e61848b0fc1ec0d8179 | b042e3bcc173a14014fef0c87b0f874ea5fd909d63dcfdeee142b4a672836dce |
| .cache/research/task11b_coverage/20261016T060634_2b57f6f2812b43da81bcbf8aa045ea2d | 0c5b6f6601a95adcdf241c14fd2bd1fde991512090c35a86b3b339923b3da7d9 |
| .cache/research/task11b_audit/20261016T061200_2baa711106ba443e8518a8fb04fd5e8e | 5206372cde954b30db2e8848edb1bd97fbc4e8c4b0b325826ef6d8c3eb3882c9 |

Each main run has 113 tracked payloads. The 111 scientific payloads were compared again and match byte-for-byte. All 68 source/document/configuration identities recorded by each main run still match the current files. Source/dataset equality was documented in the sealed comparison evidence; provenance/run identity fields are intentionally outside the scientific byte comparison. Checksums establish consistency with the local manifests, not signatures or hostile-filesystem immutability.

Stored logs show 29 focused tests, 1,349 full regression tests and 11 separate postmortem tests passed in Task 11B. These are inspected prior results, not newly run tests. Main runs took 214.867 and 208.408 seconds; their B=10,000 computations completed at all three L values without invalid IC or spread draws. Deterministic reruns of one invented dataset are not independent coverage replications.

Supported engineering claims include exact N warmups and first-valid index N, completed-bar availability, prefix/future-perturbation invariance, raw zero momentum, original-15m target conversion, all 25 hand-aligned 4H target references, tail exclusion, timestamp-based common support, global annual quintiles, direct expanded-rank/bootstrap arithmetic, shared-plan hashing, explicit failures and immutable publication. Tests also exercise default historical denial, January-style grant rejection, OOS-date rejection and runtime trading/archive import guards.

No discrepancy with the prescribed bootstrap arithmetic was identified. Synthetic acceptance is not proof that every possible input is correct, that a five-year dataset is clean, or that the existing CLI can process historical input.

## Statistical implementation audit

### Paired moving-block construction and shared indices

The source sampler draws ceil(n/L) starts uniformly with replacement from 0 through n-L, expands contiguous length-L blocks, concatenates and truncates to n. It does not wrap the source calendar. The joint implementation validates a contiguous UTC 4H panel, then draws one index vector per replicate for all five momentum and five target columns; their Cartesian combinations are the fixed N-major 25 cells. Neither separate Alpha/label sampling nor incidental same-seed cell alignment is used.

Within each draw, multiplicity counts rebuild average ranks separately for every column. Weighted correlation of these ranks equals correlation on the expanded resample; inspected tests compare against direct pandas average ranks, including ties. Sampling order remains relevant to block selection even though the resulting correlation depends only on paired multiplicities.

Metadata records n, B, seed, L, RNG/NumPy identity, ordered family, timestamp hash and a SHA-256 digest of the canonical header plus every complete sampled index vector. Saved block starts reconstruct the vectors under the documented truncation convention. Tests independently reproduce the digest. Shared indices preserve dependence represented by this paired empirical panel; they do not establish that its sampling distribution approximates the unknown historical process.

The resampling unit is already-computed paired observations, as frozen by Task 11A. Signals/labels are not recomputed across artificial block joins. This is compliance with the plan, not a newly validated bootstrap for an underlying price process.

### Simultaneous band and multiplicity

The implementation exactly computes:

    rho_hat_j = common-support average-rank Spearman, j=1..25
    D_b = max_j abs(rho_star_bj - rho_hat_j)
    q = linear empirical quantile(D, .95)
    band_j = [rho_hat_j-q, rho_hat_j+q]

It uses all 25 centered deviations, not 25 marginal percentiles or an observed best cell. The common n means omission of a common sqrt(n) scale does not alter this formula; lack of studentization is prescribed, not by itself an implementation defect. Endpoints are not clipped. Correlation is dimensionless; return and spread tables carry decimal/bps units.

If the joint centered bootstrap consistently approximates the estimator error distribution and the maximum's quantile is regular, simultaneous coverage can justify familywise interpretation of positive lower bounds. These assumptions have not been established here. The literature distinguishes single-step from stepdown procedures and requires suitable joint resampling approximation; using a maximum does not supply that approximation. See [Romano, Shaikh and Wolf, Multiple Testing](https://www.econ.uzh.ch/dam/jcr:e2d4e460-63dd-4908-8502-7357c570c5a0/palgrave_2010.pdf).

This is not Romano-Wolf stepdown, an exact randomization test, an adjusted-p-value calculation, or a validated finite-sample 95% statement. Ordinary bootstrap estimates above zero are not null p-values. Annual/slot/directional/spread diagnostics and earlier broader-program experimentation are outside this 25-cell error allocation. Searching them or choosing a favorable L would create additional multiplicity. Even reviewed Development inference remains exploratory under Task 11A.

### Ties, undefined observations and spread inference

Average ranks retain ties and zero values. A constant observed IC or any undefined resampled IC stops the requested family at its first failure, with draw/cell/reason and no interval publication. The runner records a failed run without COMPLETED. Metadata's first-invalid count is not an estimate of the failure probability over all unattempted draws.

Each spread draw refits pd.qcut(q=5, duplicates="raise") and recomputes extreme-bucket means/medians. Duplicate edges or fewer than two observations per extreme bucket fail that spread request. No tie jitter, fewer-bin fallback, surviving-draw percentile or silent retry occurs. Valid IC computation may finish while spread inference is unavailable. Successful spread limits are pointwise .025/.975 percentiles, not simultaneous coverage across cells or metrics.

These are correct, conservative disclosure behaviors. They do not show that percentile spread intervals have calibrated coverage, especially for discrete quantiles, sparse buckets, regime changes or heavy tails. No population spread-coverage study is present in the existing evidence.

## Coverage evidence and its limits

The only repeated-dataset coverage exercise uses R=20 datasets per model, n=180, L=12, B=199 and generator seed 20261017. Bootstrap seeds are seed+r. It does not test prescribed L=54/126/252 or B=10,000.

| Invented model | Known population Spearman family | Observed joint coverage | IC requests failed | Spread requests failed |
| --- | --- | --- | --- | --- |
| Independent Gaussian columns | All zero | 20/20 | 0/20 | 0/20 |
| Independent AR(1) columns, phi=.8, 500 burn-in | All zero | 18/20 | 0/20 | 0/20 |
| Independent Bernoulli(.5) tied columns | All zero | 20/20 | 0/20 | 20/20 |
| All X/Y columns equal one Gaussian series | All one | 20/20 | 0/20 | 0/20 |

The dependent-null result is an unresolved warning, not a demonstration of nominal-coverage failure. Under independent Bernoulli coverage events with true probability .95, the probability of at least two misses in 20 is 1-.95^20-20*.05*.95^19 = .2642. Its observed plug-in MC SE is .0671. At .95, R=20 itself gives MC SE about .0487. A 20/20 result has a two-sided exact 95% binomial lower bound of only .025^(1/20)=.8316; stored plug-in SE=0 does not mean certainty. These scalar calculations interpret existing counts; no new experiment was run.

The perfect-association model is degenerate: all 25 cells coincide at rho=1 and the stored critical values are zero. Its coverage checks a boundary arithmetic case. It supplies no weak-alternative power curve or realistic mixed-null family evidence. The diagnostic records coverage, not rejection power. Its 1e-14 boundary tolerance is disclosed in source.

The other models have independent columns before temporal dependence is introduced; they do not reproduce the five nested lookbacks and five overlapping forward labels built from one price series. Missing evidence includes nondegenerate weak/moderate alternatives, mixed true/false hypotheses, realistic shared-price dependence, volatility clustering, long memory, regime/seasonal shifts and spread-interval coverage. These gaps do not authorize adding favorable models or changing the estimator now.

### Block lengths, sample sizes and nonstationarity

| L, 4H observations | Duration | L/306, main fixture | Source starts, n=306 | Blocks sampled per draw | Stored q |
| --- | --- | --- | --- | --- | --- |
| 54, sensitivity | 9 days | .1765 | 253 | 6 | .3931785450 |
| 126, primary | 21 days | .4118 | 181 | 3 | .4064992260 |
| 252, sensitivity | 42 days | .8235 | 55 | 2 | .1249416456 |

The n=306 acceptance panel verifies execution of long blocks but is poor coverage evidence for them. L=252 nearly preserves the whole sample in one block and has pronounced edge/inclusion restrictions. Its narrower critical value is consistent with limited resampling variability; this is an interpretation of the construction, not a newly proven causal explanation or permission to choose that L.

For a perfectly complete future Development calendar, Task 11A expects K=10,962 and common n=10,908. The corresponding sampled block counts would be 202, 87 and 44 for L=54,126,252. These are calendar expectations, not observed samples or effective independent observation counts. The much smaller L/n ratios remove the particular short-fixture geometry but do not establish adequate block lengths.

The feature-plus-label mechanical span is at most 54 observations. Covering that span does not prove dependence ends there. The relevant object is the joint momentum/target process, not an assumption that price levels themselves are stationary. Weak-dependence/stability assumptions, empirical-rank regularity and appropriate block-length behavior remain unverified. Stationary short-range conditions are central to the block-bootstrap setting reviewed in [Buhlmann and Kunsch, Block length selection in the bootstrap for time series](https://www.sciencedirect.com/science/article/pii/S0167947399000146).

Whole-sample blocks can mix distributions across changing regimes and UTC seasonality. Larger B cannot repair this. Annual/slot heterogeneity and ACFs are diagnostic warnings, not stationarity certificates. The rank-product ACF is not a Spearman influence-function calculation, calibrated variance estimate or ESS. No outcome-selected segmentation, thinning, new L or revised estimator is recommended as a silent fix.

### B=10,000 Monte Carlo precision

B controls numerical approximation to the chosen conditional bootstrap distribution, not validity of that distribution. With independent bootstrap draws conditional on a dataset and a continuous distribution near q, the binomial empirical-CDF SE at p=.95 is sqrt(.95*.05/10000)=.00218, about .218 percentage points. Roughly 95% rank uncertainty is +/-43 order positions around the 9,500th; the reported linear quantile interpolates adjacent order statistics.

There is no justified corresponding IC-endpoint error without information about the local density of D: the usual quantile approximation divides that probability-scale SE by the density at q. Ties/discrete maxima can invalidate that smooth approximation. For spread .025/.975 endpoints there are about 250 observations in each nominal tail; that count does not establish spread-coverage accuracy.

The B=199 coverage exercise has much coarser bootstrap quantiles; its .95 empirical-CDF SE is about .01545. The 20-dataset coverage uncertainty is a separate outer Monte Carlo problem. Repeating the same B=10,000 seed/dataset reproduces the same draws and adds no independent calibration precision. No threshold-adjacent positive flag should be promoted to a formal finding on this evidence.

## Claims: supported, unsupported and contradicted

| Claim | Assessment |
| --- | --- |
| Code matches the frozen joint MBB and max-deviation formula | Supported by source and independent arithmetic tests; no identified formula discrepancy |
| All 25 cells share paired resampling indices and rerank ties | Supported by explicit joint loop, stored plan identities and tests |
| Two main runs reproduce scientific payloads | Supported; 111/111 compared again |
| Prescribed settings completed on the invented main fixture | Supported; 10,000 valid draws for each L in each run |
| All four coverage models achieved 20/20 family coverage | Contradicted: dependent null achieved 18/20 |
| All tied-model spread requests were available | Contradicted: 20/20 failed explicitly |
| Coverage exercise tested B=10,000 and L=54/126/252 | Contradicted by source/artifact settings B=199, L=12 |
| Dependent-null observations prove true coverage below .95 | Unsupported at this Monte Carlo precision |
| Passing tests, 20/20 coverage, or B=10,000 establish valid historical 95% bands | Unsupported |
| The alternative fixture demonstrates realistic power or strong FWER control under mixed nulls | Unsupported; neither is measured |
| Ten percent noncoverage means ten percent positive-direction FWER | Unsupported; noncoverage includes either direction and the record does not measure that rejection rate |
| The maximum automatically controls multiplicity across all diagnostics and prior research | Unsupported |
| The current CLI can run five-year Development research after changing JSON | Contradicted by the synthetic-only config, policy preflight and study input checks |
| BTC predictive association, tradability or profitability has been established | Unsupported; no historical/economic validation was performed |

## Capability-by-capability readiness

All historical execution is currently BLOCKED independently of the methodological status below.

| Capability | Engineering / methodological status | What remains before a historical use |
| --- | --- | --- |
| Descriptive Spearman IC, all 25 cells and both supports | CONDITIONALLY READY for finite-sample description | Dedicated approved gate/data; all sample/exclusion/tie counts; dimensionless IC with no significance claim |
| Quintile mean/median and Q5-Q1 tables | CONDITIONALLY READY, with explicit unavailable cases | Preserve global primary/secondary bins, all five counts/edges and decimal/bps units; no trading-PnL interpretation |
| Annual stability diagnostics | CONDITIONALLY READY as heterogeneity descriptions | 2020-2024 groups, signal-open year, global bins, cross-year exits; no claim of stable predictive law from five descriptive groups |
| Directional/drift baselines | CONDITIONALLY READY as retrospective comparisons | Same nonzero directional mask; class/exclusion counts, unconditional comparisons and majority baseline labels; no causal/drift-removal claim |
| Exploratory confidence intervals | COMPUTATION READY; COVERAGE UNESTABLISHED | Separate explicit approval of approximate uncertainty output, validity warnings and all fixed lengths; current recommendation is defer intervals from the first descriptive release |
| Confirmatory statistical conclusions | NOT READY and outside the Development plan | Independent methodology review/calibration, prospective confirmatory hypothesis/decision protocol and independent authorization; Development remains exploratory even if calibration improves |

Global quintiles are retrospective summaries, not contemporaneously available trading rules. Dependence/nonstationarity does not prevent exact description of the authorized finite sample, but it limits extrapolation, uncertainty and causal/predictive claims.

Task 11A already permits descriptive interpretation when inference assumptions are unresolved. Nevertheless, dropping its planned bootstrap deliverables must be visible: approve and freeze a separately versioned descriptive-only addendum before historical outcomes, referencing the unchanged Task 11A and this review. Preserve equations, N/H grid/order, common/secondary supports, timing, warmup/tail rules, annual/baseline/slot/dependence definitions and unavailable statuses. Explicitly mark joint bands, spread intervals and significance flags DEFERRED, not successfully completed. No p-values, stars, rejected-null language, confidence-based selection or best N/H choice belongs in that release.

The existing inference.enabled=False branch demonstrates separation of descriptive computation on synthetic inputs; it does not grant historical access or remove build_study's synthetic-only restriction. Required-inference failure must not be silently relabeled success for the original complete protocol.

## Development data and application authorization audit

Fixed intended interval: **[2020-01-01,2025-01-01) UTC**, BTCUSDT Binance USD-M perpetual, original 15m input. Mathematical expectations are 175,392 input candles, 10,962 complete 4H candles and 10,908 common pairs. No pre-2020 warmup and no candle opening at 2025-01-01 or later may be read for labels; an in-period candle may close exactly at the endpoint.

| Prerequisite | Existing support / missing evidence |
| --- | --- |
| Exact dataset identity | DatasetSpec can represent Development-only requests; no reviewed five-year study-specific artifact ID, immutable root/path and approved manifest/content digests are registered |
| Canonical schema | Existing timestamp,open,high,low,close,volume contract; UTC 15m bar-open grid, finite positive OHLC, valid relationships, nonnegative volume, exact coverage and no repairs |
| Provenance/manifest | Existing schema records market/instrument/base interval, half-open bounds, first/last opens, row/byte counts, serialization/completion conventions, content and canonical-value SHA-256, quality attestations, upstream reference, provisioning method/version/time and approval; no new full-period values established |
| Bounded provisioning | January source pins one month/object/member/checksum/size and timestamp-first parsing; it is not a generic or approved five-year provisioner |
| Independent owner authority | January smoke approval is specific to its artifact and experiment; this review, Task 11B and possession of a file do not extend it |
| Application registration | Existing Development grant pins January config/root/manifest/content/authorization; no dedicated five-year research registration or approved historical entry point |
| Research admission | MomentumResearchConfig allows only synthetic mode, 2000..2009 fixture calendar and at most 4,096 coarse bars; preflight rejects Development policies; build_study separately rejects historical input |
| Integrity and output admission | Existing no-follow bounded loader and exclusive artifact writer are reusable; new historical path still needs synthetic denial/integrity/identity tests and an explicit success/failed protocol status |

The loader validates approved manifest digest, strict identity/size, exact timestamp-before-price calendar, content digest and canonical-value digest, with no mixed-archive fallback. It does not prove a source is accurate, authenticate owner consent itself or create a grant. DataAccessPolicy and period helpers are trusted-application guardrails, not an OS sandbox against arbitrary Python. Constructing a Development DatasetSpec/policy directly or relabeling market data as synthetic would bypass the intended application approval and is prohibited.

A future bounded acquisition plan must enumerate immutable objects containing only the intended Development scope; independently attest each object's boundaries/schema/member metadata, byte/decompression limits and checksums before ingestion; fail redirects, unexpected members, timestamps or sizes; and parse only the exact authorized calendar. Never open/hash/copy/filter a mixed-period original to create the authorized subset. Unknown provider checksums, dataset hashes or approval references must remain unknown until separately authorized verification. Preserve raw objects; publish separately transformed canonical data and a new immutable manifest without overwriting January or other historical outputs. Unexpected missing/extra bars stop readiness rather than trigger a downloader/repair fallback.

No protected data tree was inventoried to determine whether a broad artifact physically exists. **Availability is unverified; a study-approved five-year dataset/grant is not established by the inspected registrations.** This is an authorization/identity blocker, not a claim that no such file exists.

Validation [2025-01-01,2026-01-01) and Final [2026-01-01,2026-07-01) remain CLOSED. Task 10B/11A documents prior broader-program exposure of 2025; it is not a pristine holdout. No OOS replacement period, read, provisioning or future opening is proposed.

## Minimal corrective actions and next authorized task

No correction was implemented in Task 11C.

1. Freeze a visible descriptive-only protocol addendum and owner decision before any historical cell outcome. Defer inference rather than changing its estimator, block lengths, invalid-draw rules or thresholds.
2. Separately authorize a narrowly scoped historical research gate/config/entry point that pins exact study, interval, canonical protocol/config, dataset identity/root/manifest digest and owner approval. Keep existing January grant, runners and frozen primitives unchanged; retain default denial and no Strategy/Account/backtest construction.
3. Define/review the bounded Development-only source plan and manifest contract before requesting provisioning authority. Provisioning and study execution each require explicit scope approval; neither follows from a synthetic implementation approval.
4. On a separate formal-inference track, predeclare an adequately precise coverage/power assessment and theory review before more simulations. Cover all three frozen L values at relevant sample sizes, realistic paired-price overlap, mixed nulls, nondegenerate alternatives, ties and dependence/nonstationarity stresses, with explicit coverage tolerance/Monte Carlo uncertainty and failure rules. For scale, about 1,825 independent datasets give nominal-.95 binomial SE .005; this is an illustrative precision calculation, not an approved simulation setting or sufficiency guarantee. Do not tune methods against favorable results.
5. Any later method change needs its own approved protocol version and synthetic evidence. No historical data is needed to fix the readiness gate or investigate these statistical blockers.

**Recommended next task, only if separately authorized: Task 11D - descriptive-only protocol and Development research gate implementation, SYNTHETIC-ONLY.** Its exact scope should be: write/freeze the addendum; implement the smallest dedicated application-owned admission/config/reporting path for the fixed five-year interval; preserve the statistical definitions and old grants; validate it exclusively with invented observations and fake manifests, including full intended calendar size, default denial, wrong interval/root/digest/config, January-grant reuse, mixed/archive/OOS rejection, integrity/failure sealing and no trading execution; and produce a gate-readiness report plus bounded provisioning specification with unknown identities explicitly pending.

That proposed task does **not** include actual grant activation against an unidentified dataset, market observations, source downloads, provisioning, historical calculations, new bootstrap experiments/methods, dependency installation or OOS. A later separately authorized provisioning/registration stage must establish and independently pin the real immutable identities. Only after those gates pass could a separate owner-approved descriptive historical execution occur. Formal inference would remain disabled/deferred until its own blockers are resolved; confirmatory conclusions are not enabled by any Development-only approval.

## Preservation and review verification

All eight frozen Task 7 SHA-256 fingerprints matched the unchanged [manifest](task7b2a_fingerprints.json) before and after this review:

| Frozen file | SHA-256, before = after = manifest |
| --- | --- |
| docs/research/task7b2a_backtest_protocol.md | 2ed8c1ed99a2e0c158a07399bbfa9a6bb2232cdde6b8c73362bfc9a0b8a6619d |
| docs/research/task7b2a_config.json | 12dd75c63eba9051e868b3473219e989db3a3abad9592a7bea5650f42bf6f2f2 |
| src/quant_research/backtest/config.py | 6f13c87449ee633478ed66176f394bb7bc8d45e239eef867ebf5b144c3953c91 |
| src/quant_research/backtest/execution.py | 5d27aa220abaa1379443033c731ee29e68446c05103945f70072e9d93c23def5 |
| src/quant_research/backtest/ledger.py | b2436c643b423df99b958107d5a6a99469932cfe3e6c9646e82d64b0f6e3539a |
| src/quant_research/research/features.py | 026dc100dea8c68914a2429894cee8cdaa7710dec4111ea931528a3af08adf22 |
| src/quant_research/research/periods.py | fba583bf704e69d9b54dc4f0419e9f3c93c64bb98b6a3fd574783af3881cb4c8 |
| src/quant_research/research/rolling_rank.py | 3c41930325c5378f69a617703e2c989c4f66bb4d30c03b72d51f374dc194f7b8 |

Review checks: unchanged hashes for all 141 pre-existing source/test/script/config/document/project files captured at entry; unchanged hashes for all 248 files in the four inspected synthetic evidence directories; existing manifests/checksums and 111-payload comparison verified read-only; report's local links/scope reviewed. Other historical outputs were preserved through no access/writes, not by hashing protected market payloads. Only this review document was created. No pytest or research command was run in Task 11C.

**STOP: no historical execution authorization, formal-inference approval or OOS access follows from this review.**

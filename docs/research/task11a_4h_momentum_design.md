# Task 11A — BTC 4H Time-Series Momentum Research Design

Date: **2026-10-15 (Asia/Taipei)**. Repository: `/home/kerry/projects/quant-research`.

## 1. Status and research question

**Design and readiness review only. No numerical research findings.**

Question: Does BTCUSDT Binance USD-M linear perpetual **4H time-series momentum** have positive predictive association with subsequent **4H–48H price returns**?

The owner-fixed grids are N = [3, 6, 12, 18, 42] and H = [1, 2, 3, 6, 12]. N and H count **4H candles**, not 15-minute bars or days. Every cell must be reported in fixed grid order. There is no search for a winning N/H, no Development-performance-based parameter selection and no strategy/backtest proposed by this design.

**Ready to scope separately authorized synthetic implementation; not ready or authorized for historical execution.** Required work includes a raw momentum Alpha adapter, research-only orchestration, complete diagnostics and reviewed joint inference. The existing historical grant and January-only provisioning script authorize/support only the January engineering smoke, not this experiment. No broader data identity or access grant is approved here.

This task creates this document only. No production/config/test changes, historical data/outputs inspection, Alpha calculation, bootstrap, pytest, backtest, provisioning, installation or OOS access occurred.

## 2. Hypothesis and estimand

Economic hypothesis: delayed response to information and persistent buying/selling pressure could make a contract's own past return informative about the ordering of its future returns. A positive IC means larger past momentum tends to precede larger forward returns; it does not require every positive-momentum observation to have a positive target.

Time-series momentum literature motivates the hypothesis, but evidence from other instruments and horizons does not establish an intraday BTC result. See [Moskowitz, Ooi and Pedersen, Time Series Momentum (2012), original paper](https://fairmodel.econ.yale.edu/ec439/mosk.pdf).

For each cell j=(N,H), the primary estimand is the **Spearman association of raw momentum and gross next-open-to-close returns** on the common chronological Development support specified below. Null H0_j: rho_j <= 0; directional alternative rho_j > 0. All 25 nulls form one primary family. A result confined to particular cells would concern those cells, not prove a universal trend effect over the grid.

This is single-instrument **time-series**, not cross-sectional, momentum. Alpha is a feature, not a desired holding, strategy, order or fill. No volatility normalization, rolling reversal, sign transformation, fitted threshold, leverage, stop-loss or take-profit is part of the Alpha. Labels exclude fees, slippage and funding and are not account returns or net profitability.

## 3. Alpha, calendar and availability

Let Delta=4 hours and T_t=P_start+t*Delta. Candle t covers [T_t,T_t+Delta); O_t and C_t denote its open and completed close.

**Alpha equation:**

```text
M_t(N) = C_t / C_(t-N) - 1
```

| N, 4H intervals | Lookback duration | Required completed candles | Warmup rows | First valid index |
| ---: | --- | ---: | ---: | ---: |
| 3 | 12 hours | 4 | 3 | 3 |
| 6 | 24 hours | 7 | 6 | 6 |
| 12 | 48 hours | 13 | 12 | 12 |
| 18 | 72 hours | 19 | 18 | 18 |
| 42 | 168 hours / 7 days | 43 | 42 | 42 |

The N+1 observations are needed for two closes N intervals apart; first valid index is **N**, not N−1. No prior-period warmup is fetched. Exact zero momentum is a valid zero, not missing. Ties retain their true values; no jitter or trading epsilon is added.

Signal record contract:

- `signal_bar_open=T_t` identifies the candle, rather than claiming the feature is available then.
- `signal_bar_close=available_at=T_t+Delta`.
- `value=M_t(N)`; indices 0 through N−1 have NaN/warmup, subsequent values must be finite/valid.
- AlphaSpec should identify a new `time_series_momentum` version, parameters {N}, signal_minutes=240, required_observations=N+1, warmup_unavailable_rows=N, missing_policy=fail. This is a proposal, not a registered current Alpha.
- Signal identity includes Alpha/version/N/frequency/source artifact and interval. It must not include the target H; one causal signal series per N serves all five horizons.

Use the existing exact **15-minute input contract**, then `completed_bars(base, minutes=240, as_of=authorized_period_end)`. Each 4H candle needs exactly **16** consecutive 15-minute candles. UTC opens are 00:00, 04:00, 08:00, 12:00, 16:00 and 20:00. Aggregation is first open, maximum high, minimum low, last close and sum of volume, left-closed/left-labeled, UTC-midnight anchored.

As-of is explicit; do not use today's wall clock to decide historical availability. Partial edge groups are not emitted. The intended midnight-aligned source should have no partial groups; any unexpected omission must be disclosed and investigated before research proceeds.

Data errors are not signal gaps: nonfinite/nonpositive prices, invalid OHLC relationships, negative volume, duplicates, gaps, wrong grid/coverage or unexpected post-warmup missing Alpha values fail the study. Never sort, interpolate, forward-fill, fabricate a candle, silently shorten the lookback or compress an irregular sequence into equally spaced bootstrap rows.

## 4. Exact forward target and compatibility finding

**Requested label:**

```text
R_t(H_4H) = C_(t+H_4H) / O_(t+1) - 1
entry_at = T_t + Delta
exit_at  = entry_at + H_4H * Delta
```

Thus H=1 uses the **next** 4H candle's open and close. The close[t]-to-open[t+1] movement is excluded. The label is known only at exit_at; it is never supplied to Alpha or a contemporaneous strategy context.

**Existing NextOpenCloseTarget supports this exactly, with explicit unit conversion.** Its H counts **15-minute base bars** and compute requires the original complete 15-minute base, even if SignalFrame is 4H. TargetFrame also validates exit_at using 15*H minutes. Passing the raw requested H would silently produce 15m–3H labels, not 4H–48H labels, and is forbidden.

| H_4H | Label duration | NextOpenCloseTarget H_base |
| ---: | --- | ---: |
| 1 | 4 hours | 16 |
| 2 | 8 hours | 32 |
| 3 | 12 hours | 48 |
| 6 | 24 hours | 96 |
| 12 | 48 hours | 192 |

Mapping proof: for 4H candle t, the last completed 15m constituent has index k=16t+15. Existing target computation maps availability to k and returns:

```text
base_close[k + 16*H_4H] / base_open[k + 1] - 1
= C_(t+H_4H) / O_(t+1) - 1.
```

Store both `horizon_4h_bars` and `horizon_base_bars=16*horizon_4h_bars`, plus horizon_minutes=240*H_4H, in future study configuration/results. Retain the existing target's H field as a base-bar count; do not relabel it as 4H without a separate field. No target primitive or frozen source change is needed, but conversion/metadata and alignment tests are required. The existing research target computes on the original 15m base, not by passing a 4H ValidatedBars object to its base argument.

Calendar illustration only: a signal using the [2020-01-10 08:00,12:00) candle is available at 12:00. Entry is the 12:00 open. Exits for H=[1,2,3,6,12] are January 10 16:00, 20:00, January 11 00:00, 12:00 and January 12 12:00 UTC. No market prices were examined to construct this example.

Entry candle and all exit-support candles must lie within the authorized source. A last in-period candle may close exactly at P_end, but no candle opening at P_end may be read. Unsupported tails remain NaN/`unsupported_tail`; no OOS fetch or label extension is permitted. Assuming a complete K-row 4H sequence, the final H_4H signal rows have unsupported labels.

Next-open is the label's idealized timing convention. It does not establish that a real order can receive that price immediately after a candle is published; latency/execution realism would belong to a separately designed strategy study.

## 5. Fixed 25-cell grid and sample accounting

Rows and columns stay in this order in tables, plots and artifacts; do not sort by IC/spread.

| N \\ H_4H | 1: 4H | 2: 8H | 3: 12H | 6: 24H | 12: 48H |
| --- | --- | --- | --- | --- | --- |
| 3 | (3,1) | (3,2) | (3,3) | (3,6) | (3,12) |
| 6 | (6,1) | (6,2) | (6,3) | (6,6) | (6,12) |
| 12 | (12,1) | (12,2) | (12,3) | (12,6) | (12,12) |
| 18 | (18,1) | (18,2) | (18,3) | (18,6) | (18,12) |
| 42 | (42,1) | (42,2) | (42,3) | (42,6) | (42,12) |

Maintain two explicitly distinguished samples:

1. **Primary common support:** t from max(N)=42 through K−1−max(H_4H)=K−13 inclusive, with all 25 finite pairs. Use this for comparing the grid, joint inference and primary quintiles. It avoids different warmup/tail windows masquerading as a parameter effect.
2. **Secondary cell support:** t from N through K−1−H_4H inclusive, using every valid pair for that cell. Report all 25 descriptively, with counts; it is a sensitivity analysis, not a source of replacement primary estimates or a different winning cell.

Within a cell, join SignalFrame and TargetFrame by exact signal_id with source/spec validation. Across different N, signal IDs **differ**. Build common support on instrument, source identity and the validated common 4H signal-bar-open timestamp, verifying availability=open+4H; do not intersect IDs from different Alphas or join by arbitrary row number. Keep original cell-specific IDs in the panel.

**Calendar expectations only, not observed data counts:** [2020-01-01,2025-01-01) has 1,827 days, hence 175,392 15m bars and K=10,962 complete 4H bars if the future artifact is valid. Cell support then has K−N−H rows and common support K−42−12=**10,908** rows. Unexpected counts are an integrity problem, not a license to repair data.

For each cell and calendar year, record raw signals, N warmup exclusions, unavailable signals, H_4H unsupported tails, finite eligible pairs, extra exclusions for common support, final analysis count, ties/zeros, quantile assignment and cross-year target counts. Preserve raw status flags and provide a separate disjoint exclusion-reason ledger so overlapping flags are not incorrectly summed.

## 6. Descriptive statistical analysis plan

### Association

Report Spearman IC for all 25 cells on both supports, with the common-support estimate primary. Spearman is Pearson correlation of within-sample **average ranks**, preserving ties. Report undefined/constant-series/insufficient-pair statuses explicitly. Pearson is an optional labeled secondary output already supplied by the API; it cannot replace an unfavorable Spearman result.

Record number of unique values, fraction of observations belonging to a non-singleton tie group, maximum tie-group size and exact zero counts separately for momentum and targets. Missing observations are not treated as zero. No asymptotic IID Spearman p-value is used.

### Quintiles and spread

For each cell's specified sample, assign Q1–Q5 by the existing `pd.qcut(q=5, duplicates="raise")` rule on momentum. Q1 is smallest and Q5 largest. Report counts, signal-value edges, and **mean and median target return for every quintile**.

Primary memberships use the common Development panel. For a fixed N those memberships are the same across H because the primary timestamp sample is identical. Secondary full-cell memberships are recomputed on that cell's different support and labeled separately.

Define:

```text
mean spread   = mean(R | Q5)   - mean(R | Q1)
median spread = median(R | Q5) - median(R | Q1)
```

These are descriptive overlapping forward-return contrasts, not realizable long/short portfolio PnL. Store decimal returns; only explicitly named display fields convert to basis points. Report all five conditional medians, not just the extremes.

Repeated quantile edges make five-way analysis unavailable. Never use rank(method="first"), random tie-breaking, duplicate-edge dropping or silently fewer bins to manufacture quintiles. Even successful qcut need not yield exactly 20% per bin; show actual counts. For new bucket summaries, require at least two observations for a mean or median, matching the existing distribution helper's basic-statistics floor; show the count and an explicit unavailable status otherwise. This floor is only definitional, not evidence of statistical precision. An empty/sparse annual bucket is never replaced by a zero estimate.

### Annual results

Report 2020, 2021, 2022, 2023 and 2024, including empty/undefined groups. Match existing `evaluate`: year is assigned by **signal_bar_open**, and targets that cross an internal year boundary remain included/countable as long as they remain in Development. Availability/entry can be in the next year for a year-end signal; disclose that convention.

Use global Development memberships for annual quintile tables within the corresponding primary/secondary sample; do not re-fit annual bins. Existing evaluate computes such global bins on its full-cell pairs. A new common-support summarizer must explicitly recompute global bins on the common panel, rather than reuse different full-cell bin labels.

Annual IC is recalculated from that year's paired observations, with within-year average ranks. Do not reset the Alpha warmup every January or import prices before Development starts. Year-specific ICs, bucket means/medians and counts are exploratory heterogeneity diagnostics; no unadjusted 125-cell annual significance search is proposed.

### Direction and market drift

For each H on common support, show unconditional target mean/median, positive/negative/zero fractions and counts. These horizon baselines are identical across N on that support.

For each cell report mean/median target conditional on M>0, M<0 and M=0, together with differences from the unconditional target baseline. On the **same** directional mask M!=0 and R!=0, show:

- Momentum sign hit rate.
- Always-positive hit rate p_plus and always-negative hit rate p_minus.
- Majority-direction baseline max(p_plus,p_minus).
- Hit-rate advantage over always-positive and over majority; balanced accuracy when both target-sign classes exist.

The majority label is estimated retrospectively for a descriptive comparator, not an implementable ex ante forecast. Show excluded zero counts and both class supports. A hit rate above 50% alone is not evidence beyond drift. Do not call this a funded buy-and-hold benchmark.

Compare pooled with all five annual results to expose regime composition. Subtracting one unconditional return constant cannot change Spearman or remove time-varying regime confounding; similarly, a Q5−Q1 difference cancels a constant drift but can retain unequal regime exposure. Do not present either operation as proof of incremental causal predictability.

## 7. Dependence-aware bootstrap and multiplicity

### Resampling proposal

The following are **proposed frozen implementation settings**, chosen without observing this experiment's historical outcomes; they are not a claim of calibrated coverage:

| Setting | Proposed value |
| --- | --- |
| Resampling unit | One paired chronological 4H observation, all 25 cells jointly |
| Primary block length | L=126 observations, 21 calendar days |
| Predeclared sensitivities | L=54 and L=252, 9 and 42 calendar days |
| Replicates | B=10,000 for every fixed L |
| Seed | 20261015, reset per L; shared indices across cells |
| Blocks | Overlapping source blocks, sampled starts with replacement |
| Edges | Noncircular; concatenate blocks and truncate the final block to n |
| Confidence level/quantiles | 95%; linear quantile convention |

The longest specified feature-plus-target span is (42+12)*4H=216 hours. L choices cover different multiples of this **mechanical span**, but that span is not a proof of finite dependence, adequate L or effective sample size. Features persist, H>1 labels overlap, volatility clusters, and cells share many prices. Even H=1 can have dependent feature/label pairs across t. At one t, feature and label supports are temporally separate; overlap across observations is not itself within-pair lookahead.

Bootstrap the **paired observation panel**, never momentum and target separately. Use the same sampled timestamp indices across all 25 cells, retaining the joint cross-horizon/lookback dependence. Recompute average ranks inside every draw, including tie multiplicities; do not resample once-computed ranks as though ranks were fixed data.

Existing `moving_block_indices` and `bootstrap_correlations` can support the single-cell calculations. On an identical common time grid, equal seed/n/L currently generate equal index sequences across calls, but joint alignment must be explicit and tested, with an index-plan/hash recorded; incidental same-seed behavior is not an adequate permanent cross-cell contract.

For secondary spread intervals, apply those paired draws and **recompute quintile edges/memberships in each draw**, then all relevant means/medians/spreads. That includes uncertainty in estimated quantiles; retaining full-sample bins would instead be a conditional-on-membership analysis and must not be substituted silently. These secondary pointwise intervals are exploratory and do not certify a profitable spread.

A constant/undefined IC draw stops the requested joint inference; record draw index/reason, no retries, discarded draws, seed substitution or dropped cell. Duplicate quantile edges in a draw make that spread-inference request fail explicitly; valid IC diagnostics can remain separately reported. Undefined draws cannot be hidden by percentiles of surviving draws.

Report n, L, B, seed, planned block/draw counts, finite/invalid status and Monte Carlo limitations. Neither n/L nor a fixed thinning rate is asserted to be an effective number of independent observations.

### Primary 25-cell family

Twenty-five pointwise 95% intervals are **not** a 95% simultaneous statement. Existing BootstrapResult provides pointwise percentile Pearson/Spearman intervals only; it does not provide a null test, adjusted p-values, a joint family or spread inference.

Proposed minimum family extension is a **single-step, two-sided simultaneous max-deviation band** on common support:

```text
rho_hat_j = common-support Spearman for cell j
D_b       = max over all 25 j of abs(rho_star_(b,j) - rho_hat_j)
q         = empirical 0.95 quantile of D_b, linear convention
band_j    = [rho_hat_j - q, rho_hat_j + q]
```

Use all 25 centered deviations in the same resample, with no observed-best-cell reduction. Unstudentized ICs share the same correlation scale; this does not promise optimal power or exact small-sample balance. Do not describe this simple proposal as an implemented Romano–Wolf stepdown algorithm or derive p-values by counting ordinary uncentered bootstrap estimates above zero.

A positive lower bound is a candidate positive-association flag for that cell under the method's assumptions. Report the entire family. A primary flag that disappears at either fixed sensitivity L is labeled dependence-sensitive, not replaced with a favorable L. Annual, directional and spread diagnostics do not create additional confirmatory tests by default. Any later confirmatory spread family would require its own preapproved joint family/error allocation; it cannot be added opportunistically.

Resampling-based family control requires an appropriate joint sampling approximation; see [Romano and Wolf (2005), original paper](https://www.econ.uzh.ch/dam/jcr:ffffffff-935a-b0d6-ffff-ffffd823d949/jasa.pdf). Our proposed band is an implementation design requiring independent methodological review and synthetic coverage checks, not a claim of exact finite-sample control. Its use relies on sufficiently stable/weakly dependent paired data and bootstrap consistency for the rank statistics. A cryptocurrency regime mixture may violate those conditions.

Predeclare dependence diagnostics for momentum, targets and the existing rank-product series at lags [1,2,3,6,12,24,42,54,126,252] in **4H observations**, plus annual heterogeneity and six UTC candle-slot summaries. The rank-product ACF is a descriptive dependence diagnostic, **not a Spearman influence function** or validated estimator-variance/ESS calculation. If unresolved dependence, seasonality or nonstationarity invalidates the approximation, retain descriptive tables and mark formal inference unestablished; do not select a different estimator/block length after seeing favorable outcomes.

### Exploratory versus confirmatory interpretation

All future Development outputs remain **exploratory**, even if a reviewed multiplicity-aware band excludes zero. They can falsify or motivate a theory, not establish OOS alpha, causality, economic profitability or an approved parameter choice. Predeclare and archive every cell, baseline and sensitivity. No champion cell is chosen for a strategy or future validation based on these results.

Future confirmatory work would need a separately frozen hypothesis/decision rule, reviewed inference/economic thresholds and independent data authorization. This document grants none and does not propose opening either OOS period. An absence of statistical evidence is not proof of no effect.

## 8. Confounding and interpretation risks

| Risk | Required treatment |
| --- | --- |
| Persistent bull/bear drift and unequal exposure across calendar regimes | Unconditional/directional baselines, all annual summaries and explicit pooled-versus-annual interpretation |
| Lookback/target overlap across observations and correlated grid cells | Paired common-panel block resampling and primary family adjustment; no IID t-tests |
| Price changes during data publication/execution delay | Treat next-open as a label convention; no tradability claim |
| Funding and trading frictions | Labels are gross price returns excluding funding/costs; no conversion into net strategy PnL |
| Extreme returns/volatility clustering | Report means and medians, counts and rank diagnostics; retain extremes without outcome-based winsorization |
| Ties/flat prices/zero signs | Average ranks, explicit tie/zero counts and unavailable quintiles rather than artificial rankings |
| Data corrections, outages, bar aggregation, timestamp units | Source/version/completion attestation and exact-grid validation; fail, do not repair |
| One venue/contract and chosen research family | Limited external validity; the stated 25-cell family does not erase earlier broader-program experimentation |
| Seasonal UTC effects and changing market structure | Fixed slot/annual diagnostics; no assumption that long blocks automatically resolve nonstationarity |
| Retrospective global quintiles | Research description only; memberships never become contemporaneous features or an OOS rule |

No post hoc market-regime segmentation, new horizon, reversed signal, sign flip, outlier deletion or expanded grid is permitted to rescue a result. A negative relation is reported as evidence against this momentum direction, not silently rebranded as a reversal strategy.

## 9. Reuse and source-grounded capability gaps

Authoritative review: [Task 10B architecture](../architecture/task10b_target_architecture.md), [interfaces](../architecture/task10b_interface_contracts.md), [data/OOS](../architecture/task10b_data_oos_design.md), and implementation reports [10C](../architecture/task10c_implementation_report.md), [10D](../architecture/task10d_implementation_report.md), [10E](../architecture/task10e_implementation_report.md), [10F](../architecture/task10f_implementation_report.md), [10G-A](../architecture/task10g_a_acceptance_report.md), [10G-B](../architecture/task10g_b_historical_smoke_report.md), [10H](../architecture/task10h_plotly_reporting_report.md). Implementation-report pass counts are historical evidence, not newly executed tests in Task 11A.

| Actual component | Reuse and precise limitation |
| --- | --- |
| data/access.py: DatasetSpec, DataAccessPolicy, load_dataset | Exact UTC Development request/independent manifest grant, finite complete 15m bars, no-follow bounded parsing. DatasetSpec permits a full Development **request**, not authorization to read it. No new base-frequency support is needed. |
| data/resampling.py: completed_bars | Already supports 240 minutes and preserves original source lineage. Requires the complete original 15m base; do not pass an already trimmed resampling result. |
| research/features.py: trailing_momentum | Exact requested C_t/C_(t−N)−1 primitive; call unchanged on completed 4H data. It is frozen: reuse by import, never edit it. |
| alphas/base.py | AlphaSpec, SignalFrame, stable IDs, defensive copies, availability validation and signals_from_values already fit N+1/N warmup. |
| Existing CloseSmaAlpha / RollingReversalAlpha | Neither is raw momentum. RollingReversalAlpha applies an additional rolling-rank reversal with W and different warmup; no parameter setting/name substitution is approved as this Alpha. |
| research/evaluation.py: NextOpenCloseTarget / TargetFrame | Exact requested target through H_base=16*H_4H. Preserve base units and separate research horizon metadata; add tests, not a new target formula. |
| research/evaluation.py: evaluate | Exact per-cell ID joins, full/annual groups, Spearman, global qcut, all five means, directional summaries, exclusion/cross-year counts. No primary common-panel option or complete all-five-median/tie/drift output. Do not fabricate SignalFrames to trick the validator into trimming samples. |
| research/distribution_diagnostics.py | Reuse Q1/Q5 median/mean and spread helpers, average-rank contributions and ACF definitions. Q2–Q4 medians, full tie accounting and several baselines need additions. Existing Q1/Q5 median outputs are bps while Q1–Q5 mean fields are decimals; preserve explicit units. |
| research/inference.py | Explicit deterministic noncircular blocks; reranked paired Pearson/Spearman, invalid-draw failure, pointwise percentile intervals. Missing joint-family record/bands and spread bootstrap; no L calibration, stationarity guarantee, ESS or p-value machinery. |
| experiments/config.py | Current registry has only close_sma and rolling_reversal; parameter dispatch recognizes their specific keys. Merely adding a raw-momentum registry entry is insufficient. Current schema is one Alpha/one target, requires strategy/capital/costs and has no fixed 25-cell research-only mode. |
| experiments/runner.py | Research executes **after all strategy backtests**. Calling run_experiment for this study would execute unwanted trading runs. Reuse pure components/artifact utilities through a separate research-only entry point. |
| experiments/development.py | Pins one January smoke config, project root and manifest/content hashes. This study cannot pass that gate. Preserve it; no flag/config or low-level-call bypass. |
| experiments/artifacts.py | Reuse exclusive immutable RunWriter, canonical serialization and verify_run for new research outputs; no change to old experiments. |
| experiments/reporting.py / Task 10H renderer | Plotly/report-integrity patterns are useful, but existing dashboard expects BacktestResult/account metrics and the Task 10H script pins the old runs. Do not present IC as account performance or modify that script to admit broader data. A research table/report is sufficient initially. |
| Backtest runner/strategy/analytics | Not needed for this price-association study. No strategy, execution model, capital or performance optimization is authorized. |

Current framework engineering acceptance and installed Plotly do not establish readiness for new economic inference or broader historical access.

## 10. Data boundaries and future authorization

| Period | Exact UTC boundaries | Task 11A status |
| --- | --- | --- |
| Intended Development | [2020-01-01, 2025-01-01) | Proposed only; no acquisition/read/execution grant |
| Validation OOS | [2025-01-01, 2026-01-01) | CLOSED |
| Final OOS | [2026-01-01, 2026-07-01) | CLOSED |

The frozen periods.py source matches these dates and remains unchanged. The Task 10B data/OOS document states that 2025 was previously examined for raw momentum in the broader program. Keep it closed here and do not describe it as a pristine, never-examined holdout. This is a documented provenance caveat, not new access or authorization. Final OOS remains closed; no new OOS sample or replacement window is selected.

No protected data directory, raw file, saved market ledger or old experiment payload was opened to assess readiness. The January artifact's existence/approval is documented by earlier reports; no approved broader Development identity was established by this review. Availability of such broader data is **unverified**, not inferred from the month smoke.

Before any future historical study, obtain separately:

1. Explicit owner approval for **this study** and only [2020-01-01,2025-01-01) UTC, BTCUSDT USD-M perpetual 15m input to completed 4H aggregation, fixed grid/diagnostics/inference plan and outputs. No pre-2020 warmup or 2025 label extension.
2. Separately reviewed bounded provisioning/source approval, including exact upstream objects, timestamp/schema conventions, checksums/version and a method that never loads/hashes/copies an original mixed-period archive or OOS price suffixes. No provisioning is performed now.
3. A new dedicated immutable Development-only artifact/manifest satisfying the existing schema, exact calendar, hashes, quality checks, source/provisioner/version/time and owner approval. Unknown provider checksums or artifact digests must not be invented. Missing candles fail readiness.
4. Independent application-owned approval pinning the exact new DatasetSpec, data root and manifest digest. Experiment JSON cannot self-grant. January's artifact ID, manifest, hashes, smoke config and existing grant remain untouched.
5. Explicit approval of a narrowly scoped research authorization mechanism and execution entry point, tested deny-before-read. Do not call lower-level load_dataset to circumvent the smoke-only application gate.
6. Review/freeze the study configuration and inference extensions after synthetic tests, before looking at any historical cell outcome. Historical execution itself needs explicit authorization separate from synthetic implementation.

No future Validation/Final provisioning procedure or read grant is proposed here.

## 11. Falsification, non-support and hard stops

**Engineering/scope stops:** stop before historical work if source/scope/approval cannot be independently represented, exact data quality fails, a future value reaches a feature, conversion/timing tests disagree, a frozen file must change, an OOS row would be needed, source identity/checksum changes, required inference is undefined or a scientific payload cannot reproduce. Do not relax the gate, change expected fingerprints, repair data or drop a cell.

**Empirical interpretation, if later authorized:**

- If no common-support IC has a positive simultaneous lower bound, positive association is **not established** by this study; do not optimize until something passes.
- If all family simultaneous upper bounds are <=0 under a validated approximation, that is evidence against positive association across the specified family for the studied distribution. Nonpositive point estimates alone are descriptive non-support, not proof that all true effects are zero.
- A purported effect confined to favorable years, a favorable L, sparse/tied bins, or drift-only directional accuracy is reported as fragile/insufficient evidence, not a rescued specification.
- An IC finding does not imply monotonic quintile returns; negative/unstable spreads are conflicting evidence to disclose for every cell.
- A result unresolved under dependence/nonstationarity assumptions is descriptive only. Do not turn pointwise intervals, IID tests or shuffled/circular fake nulls into confirmatory evidence.
- No transaction-cost or deployment hurdle is invented here because there is no trading experiment. Any later economic claim requires a separate strategy/risk/cost/funding protocol and independently authorized validation.

No minimum effect size or economic loss budget has been supplied by the owner. Do not invent a “profitable enough” threshold; future confirmatory/economic design must freeze one before relevant outcome inspection.

## 12. Proposed Task 11B implementation scope

**Proposal only; this document is not an instruction to implement it now.** A separately authorized Task 11B should implement/test against invented inputs and default-deny historical access.

Minimum work packages, without new infrastructure or dependencies:

1. Small raw TimeSeriesMomentumAlpha adapter reusing frozen trailing_momentum; exact N+1/N warmup and completed-240m contracts. Test all five lookbacks, constant/positive/negative/zero cases, causal prefixes, future perturbation and ownership.
2. Explicit H_4H-to-H_base conversion and horizon metadata. Reuse NextOpenCloseTarget unchanged. Synthetic tests compare all five mapped horizons against hand-aligned coarse O_(t+1)/C_(t+H), first/last eligible rows, gap exclusion, period-end close allowance, tail unavailability and no OOS support reads.
3. Pure research diagnostics for all 25 cells, full/common support, consistent cross-N timestamps, all quintile medians/means/spreads, units, annual memberships, ties/missing reasons and directional/drift baselines. Test different cell masks, duplicated values and constant/undefined groups; no observed-best-cell selection.
4. Joint bootstrap orchestration/bands and secondary spread intervals with shared recorded index plans, tie reranking, quantile re-estimation and strict invalid-draw accounting. Synthetic independence, dependent-null, tied and known-association fixtures validate arithmetic/repeatability and investigate coverage. Coverage evidence is conditional on those synthetic models, not universal calibration.
5. A strict research-only config and thin research runner/CLI that computes signals/labels/diagnostics without constructing a strategy/account or invoking run_backtest. Proposed small nonfrozen modules could separate Alpha, diagnostics/joint inference and research configuration/orchestration; exact names should follow the smallest implementation, not pre-scaffolding a platform.
6. Immutable research artifacts: full canonical study plan, source/config/environment/RNG identities, allowed-data identity, resampling quality, five signal series, targets/pairs/cell metadata, common-panel/exclusion audit, 25-cell full/annual/bucket/baseline tables, bootstrap plan/draw identities/bands/statuses and comparison report. Persist N, H_4H, H_base and all counts. Repeat synthetic runs and compare scientific payloads.
7. Denial tests proving no unapproved historical grants, no original archive/OOS fallback and no strategy engine call. Run relevant/full regressions and frozen fingerprints at that implementation stage. Preserve all prior source/artifact identities and the January-only grant.

No historical acquisition, broader grant registration, historical study, parameter selection, OOS workflow, trading strategy, dependency upgrade or performance optimization belongs to the proposed initial synthetic Task 11B. A new authorized data/registration/execution step follows only after its own approval.

## 13. Task 11A verification and stop

This review inspected source/documentation text only; no research functions or tests executed. Calendar counts above are mathematical expectations, not observations or findings. Academic-method references were consulted; no historical market observations were obtained.

Before the document was written, all eight frozen Task 7 SHA-256 fingerprints matched the existing manifest. Final review checks this document's scope/alignment/links and verifies all pre-existing source/config/test/script/document hashes plus the eight fingerprints remain unchanged. No tests/code infrastructure was created merely to validate documentation.

**Task 11A ends with this design report. Both OOS periods remain closed. STOP.**

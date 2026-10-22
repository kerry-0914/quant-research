# BTC reversal Validation protocol v1

Date: 2026-10-05. Status: proposed frozen specification for review. No Validation
analysis is implemented or authorized by this document. Approval and a separate
execution instruction are required before opening Validation. No Validation-derived
values appear below. Any pre-access revision requires a new version and hash;
retain this version. After access, these rules cannot be revised for this test.

## Hypothesis and provenance

The broad negative association between trailing BTC momentum and subsequent
tradable forward return observed in Development will persist in untouched 2025
Validation, particularly as a monotonic/rank relationship. The expected sign is
negative; do not invert the feature.

The original hypothesis was momentum continuation. Development did not support
it; reversal was discovered afterward. This is an **Exploratory Development
finding**, not independent confirmation. Spearman is primary because its
Development evidence was more uniform than Pearson; that choice is explicitly
informed by Development and made before Validation access.

Development [2020-01-01, 2025-01-01) results: both full-sample ICs negative in
25/25 cells; Spearman negative in all five years for every cell; broadly negative
non-overlapping offsets, including 79/80 H=16 Spearman offsets. Bootstrap
intervals were entirely below zero in 56/75 Pearson and 75/75 Spearman settings.
Task 4 report: `.cache/momentum_reliability_reports/run_20261005T061330Z/TASK4_REPORT.md`.
Its configuration fingerprint is
`80e5ce10b6ce696bd67c2899bc7578cdbb24317e87f345bb4a2723cb48179b42`.

## Data, boundaries, feature, target and surface

- Instrument: Binance USD-M Futures BTCUSDT perpetual; completed 15-minute bars.
- Validation: [2025-01-01 00:00 UTC, 2026-01-01 00:00 UTC), half-open.
- Source identity: repository canonical
  `data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv`. This file must not be opened
  for this task. At authorized execution, record a SHA-256 of the loaded
  Validation-only canonical data, configuration, relevant source and dependency
  versions, and this protocol hash. Never hash/read the entire mixed-period file
  merely to identify Validation data.
- A bounded loader must exclude other-period price fields from parsing. Final
  OOS prices must not be read; stop at the end boundary using timestamps alone.
- Slice Validation BEFORE feature and target calculation. Use no Development
  warmup and no Final OOS target tail. This matches the within-period Development
  construction. Do not pool Development and Validation observations.
- `Momentum_t(N) = Close_t / Close_{t-N} - 1`.
- `Y_t(H) = Close_{t+H} / Open_{t+1} - 1`.
- Timestamps denote candle OPEN time. The feature is available after candle t
  completes; assumed entry is next-bar open and exit is close[t+H]. These are
  gross statistical labels, not executed trades or net returns.
- N order: [4, 8, 16, 32, 96]. H order: [1, 2, 4, 8, 16]. Evaluate all 25 cells,
  N outer/H inner; no selection, reweighting, new parameters or optimization.
- Pair feature and target by signal row; exclude only the first N and final H
  unavailable rows. The calendar implies 35,040 expected bars and 35,040-N-H
  pairs per cell; these are prospective calendar requirements, not observed data.
- Require canonical OHLCV validation, finite positive prices, complete unique
  chronological UTC bars at exactly 15-minute spacing, and those expected counts.
  Do not silently fill gaps, drop additional rows, winsorize, or remove outliers.
  A failed data check or undefined IC is a technical invalid/incomplete run:
  stop without assigning a scientific classification. Do not shrink the surface.
  Any proposed data repair requires explicit review and disclosure of prior access.

## Primary metric and exhaustive classification

For each cell compute annual Spearman IC as ordinary Pearson correlation of
independently computed average-tie ranks of the paired momentum and target.
Use full-precision values, with no rounding, tolerance band or transformation
before comparison. Exactly zero is not negative. All 25 ICs must be finite.

Let K be the number of the 25 Spearman ICs strictly below zero. Each predefined
cell contributes equally. K/25 is a descriptive breadth measure, not a sample
proportion based on independent trials.

| Classification | Exact primary rule |
| --- | --- |
| Confirmed | K >= 20 (at least 80% of cells strictly negative) |
| Mixed / Inconclusive | 13 <= K <= 19 |
| Failed | K <= 12 |

These categories are mutually exclusive and exhaustive for a valid complete
surface. "Confirmed" means confirmed **directional surface replication under
this rule**, not a calibrated significance claim or proof of a population effect.

Rationale: 80% demands broad agreement while permitting up to five departures;
requiring 25/25 would make a broad hypothesis hinge on one cell. A negative
majority below 80% is partial replication, not confirmation. With 12 or fewer
negative cells, even a majority-negative surface is absent: the proposed broad
replication has failed, although this does not prove a positive relationship or
an exact null. The thresholds are transparent design judgments, not statistically
derived critical values or thresholds chosen through Validation inspection.

The 25 cells share prices, horizons and feature histories. Do not use a binomial
test, independent-test counting, a standard error based on n=25, or a claim that
20 negative cells represent 20 independent confirmations. For 25 finite ICs,
K >= 13 already implies a negative surface median; a median-sign gate would be
redundant. No minimum magnitude is imposed: even small negatives count, so the
classification addresses direction and breadth, not strength or trading value.

## Secondary diagnostics (cannot override the primary rule)

Report all 25 Spearman and Pearson ICs in predefined order, their negative/zero/
positive counts, and each metric's equally weighted surface median, minimum and
maximum. No selected-cell headlines. For each of the five predefined horizons,
also report the negative count out of five lookbacks and median IC for both
metrics; these locate concentration or disagreement without introducing gates.
Do not add quarterly/monthly splits, new offsets, parameter subsets or other
post-hoc decision rules to this confirmatory report.

Report the uncertainty diagnostics below regardless of the classification.
Pearson disagreement, weak magnitudes and wide intervals must be stated but
cannot upgrade or downgrade the frozen primary category. A failed primary rule
cannot be rescued by Pearson, bootstrap results or an individually favorable cell.

## Dependence-aware uncertainty: descriptive only

Use the validated per-cell non-circular paired moving-block bootstrap unchanged:

- B = 1000; block lengths L = [16, 64, 256] observations, in that order.
- Seed = 20261002. Reset `np.random.default_rng(seed)` for each N/H/L call.
- On each cell's chronological finite paired sequence of size n, sample
  ceil(n/L) independent uniform integer starts in [0, n-L], with replacement.
  Concatenate paired contiguous length-L blocks and truncate the final block
  to retain exactly n pairs. No wraparound, iid replacement or new seed scheme.
- Retain centered Pearson semantics and exact frequency-weighted Spearman with
  per-resample average-tie ranks. Do not reuse original ranks as resampled ranks.
- Report median, 2.5th and 97.5th percentiles using NumPy quantile's linear
  method for each metric and all 75 settings. Undefined draws are errors, not
  draws to discard; stop and report the incomplete evaluation.
- Summarize below-zero / includes-zero / above-zero interval counts overall
  and per L, separately for Pearson and Spearman. Includes zero means
  lower <= 0 <= upper. Publish the complete table; do not select L afterward.

Moving blocks preserve local serial dependence in the sampled pairs, addressing
overlapping targets more appropriately than treating bars as iid. The same
three fixed lengths provide a predeclared sensitivity assessment for the shorter
one-year sample. They do not guarantee coverage of long-range dependence or
nonstationarity, and a one-year sample may yield wider/less stable intervals.

Intervals are **descriptive uncertainty only**, not primary gates, simultaneous
surface confidence intervals, or multiplicity-adjusted evidence. Do not combine
the marginal cell bootstrap draws into a confidence interval for K or the surface
median: cell samples have different boundaries, and this procedure is not a
joint synchronized surface bootstrap. No p-values or global 5% type-I-error claim.
Even if Confirmed, zero-crossing intervals must be disclosed as uncertainty;
the category must not be relabeled after seeing them. This deliberate separation
keeps the one-time test simple and its decision rule unambiguous.

## Interpretation, execution discipline and Final OOS

A successful valid test supplies independent held-out-period evidence that the
directional statistical reversal relationship persisted in 2025. "Independent"
means untouched by selection, not that adjacent market years are stochastically
independent. It does not imply profitable strategy, tradable alpha, economic
significance, an optimal N/H, causality, or future persistence.

Report Failed or Mixed / Inconclusive exactly as specified. Do not retune on
2025 and call the retuned result independently validated. Any later exploratory
use must disclose that 2025 is no longer untouched. Technical resume with the
same data/configuration/source identity is part of this one evaluation, not
permission for repeated methodological trials. Do not publish a complete
classification before the prespecified report and diagnostics finish.

Final OOS **[2026-01-01, 2026-07-01)** remains completely untouched. No Final OOS
price access, warmup, target completion, summary, feature, calibration or test.
No strategy, position, PnL, Sharpe, fee or slippage analysis is part of this protocol.

## Content identity

The adjacent `.sha256` file records SHA-256 of this document's exact UTF-8 bytes
(LF newlines, no BOM). The digest is outside the document to avoid a self-reference.
Record that digest in the review conversation and future execution metadata;
verify it before authorized access and after reporting. Preserve any revision
as a new document/hash. A local hash detects a changed document against a retained
digest; it is not independently timestamped proof and a rewritten sidecar alone
cannot establish that the protocol was unchanged before access.

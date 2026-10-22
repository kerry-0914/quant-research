# Task 11H-A — Existing historical data inventory

Date: 2026-10-19. Repository: `/home/kerry/projects/quant-research` (WSL).

The existing Windows-mounted BTCUSDT 15m CSV is a **candidate for local reuse**, not a verified or authorized Development dataset. Its size and the original downloader's intended date range are insufficient to certify 175,392 complete Development observations. A dedicated bounded extractor is feasible, but none was implemented or executed here.

## 1. Scope and inspection evidence

This task used filesystem metadata and source/documentation inspection only. No CSV, ZIP, gzip, Parquet or other price-data body was opened, sampled, hashed, parsed or copied, including the January data and invented Task 11G candles. No market observations from 2025 or 2026 were read.

The inspected trees were:

- `/home/kerry/projects/quant-research/data/`
- `/home/kerry/projects/quant-research/.cache/`
- `/mnt/c/codex-quant/quant-research/data/`

Directory traversal collected filenames, formats inferred from extensions, sizes and preservation metadata without following directory symlinks. Metadata-only inventory covered 2,981 files: two under Linux `data/`, 2,977 under Linux `.cache/`, and two under the Windows-mounted `data/`. Most cache files are results, fixtures or dependency/runtime files, not market inputs.

Only explicitly identified price-free metadata was opened: the January manifest and acquisition receipt, the Task 11F checksum inventory, and source/configuration/documentation files. The legacy source implementations in the Windows repository were also inspected by content hash and matched their WSL counterparts for all four acquisition/storage files listed below.

No network access, dependency installation, experiment, grant invocation or test execution occurred. This is a documentation-only change; no new code or test infrastructure was created.

## 2. Existing files and locations

Sizes below are observed filesystem metadata, not evidence of row counts or validated coverage.

| Location | Size and format evidence | Assessment |
| --- | --- | --- |
| `/mnt/c/codex-quant/quant-research/data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv` | 15,650,903 bytes; regular single-link file; CSV extension | Principal local reuse candidate. Header, contents, coverage, value quality and actual acquisition identity remain unverified. Not admitted as a research input. |
| Same directory, `BTCUSDT_1h.csv` | 3,945,552 bytes; regular single-link file; CSV extension | Wrong input frequency. Do not substitute or upsample it for original 15m candles. |
| Linux `data/development/BTCUSDT/15m/20200101_20200201/ohlcv.csv` | 311,403 bytes; regular single-link file; mode 0444 | Separate existing January engineering dataset. Its contents were not reopened. |
| Same January directory, `manifest.json` | 1,927 bytes; metadata JSON inspected | Declares artifact `btc_usdm_15m_jan2020_development_v1`, exact January interval, 2,976 rows and canonical schema. This is an existing attestation, not a new candle validation. |
| `.cache/task10g_b_provisioning/BTCUSDT-15m-2020-01.zip` | 139,485 bytes; ZIP extension; contents unopened | Retained real January Vision source only. Not a five-year source collection. |
| Same source cache, `BTCUSDT-15m-2020-01.zip.CHECKSUM` | 90 bytes; sidecar body unopened | Existing source-checksum artifact; this task did not fetch or revalidate the ZIP. |
| Same source cache, `source_metadata.json` | 2,749 bytes; metadata JSON inspected | January acquisition receipt with exact URLs, archive identity, member/schema, acquisition time and owner reference. |
| `.cache/research/task11g_synthetic/datasets/acceptance_88a69b53df21_a/` and `..._b/` | Each canonical `ohlcv.csv` is 7,541,893 bytes; each canonical manifest is 1,609 bytes | Explicitly invented full-calendar publications documented in Task 11G. Their 120 ZIP files are synthetic fixtures, not acquired Binance market archives. |
| `.cache/research/task11f_checksums/20261016T094628_fd79160ec35d4c9baeafa277887c9224/checksum_inventory.json` | Existing price-free checksum inventory; content identity rechecked | Qualifies 60 source declarations. It is not the corresponding 60 real ZIP files or a dataset. |

The Windows data tree contains just the two listed CSV files; no companion manifest, checksum, raw API-response archive or acquisition receipt was found there. Their modification times are September 30, 2026, consistent with the earlier inventory; an mtime does not identify the acquisition run or certify contents. The mounted files report mode 0777, which is not an immutability guarantee.

Linux `data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv` and the suggested full-period directory `data/development/BTCUSDT/15m/20200101_20250101/` are absent. Linux `data/` contains the January CSV and its manifest only.

The cache inventory also finds historical experiment outputs, postmortem tables, synthetic research results and small storage-test CSVs such as `candles.csv`, `canonical.csv` and `round_trip.csv`. Their paths, source tests and reports identify them as outputs or fixtures, not independently registered full-period inputs. Their bodies and opaque compressed result files were not inspected. No complete, real, five-year Development-only canonical dataset or registration was identified in the inspected scope; this is not a claim about every possible location outside that scope.

## 3. Original acquisition and storage methodology

The following implementations were read without running them. Each Windows copy matches the corresponding WSL source file.

### Intended source and requested scope

[`scripts/download_btc_dataset.py`](../../scripts/download_btc_dataset.py) requests BTCUSDT from 2020-01-01 inclusive to 2026-07-01 exclusive, sequentially at 15m and 1h. It writes `data/market/binance/usdm/BTCUSDT/BTCUSDT_<interval>.csv` relative to its repository.

[`src/quant_research/data/binance.py`](../../src/quant_research/data/binance.py) calls the public Binance USD-M Futures API at `https://fapi.binance.com/fapi/v1/klines`. This implementation does **not** use Binance Vision ZIP archives. It parses 12-field kline responses, retains their first six fields, converts integer Unix-millisecond opens into UTC timestamps, and converts OHLCV to numeric pandas values.

Thus the documented implementation targets Binance USD-M BTCUSDT candles and is consistent with the legacy filenames and paths. No retained receipt binds this particular CSV's bytes to an actual execution of that implementation. Actual file provenance is therefore an implementation-supported attribution, not authenticated acquisition evidence. The header or numeric body was not used to infer source identity.

### Ordering, duplicates and completeness

[`src/quant_research/data/downloader.py`](../../src/quant_research/data/downloader.py) paginates in batches of 500 using UTC bounds. It advances from each page's maximum open timestamp plus one millisecond, rejects lack of pagination progress, and stops at the requested end or an empty page.

The adapter's canonical validation rejects unordered or duplicated timestamps within a returned page. Across collected pages the downloader explicitly filters to the requested range, **drops duplicate timestamps keeping the first occurrence, then sorts**. Consequently, an orderly saved CSV would not prove that the upstream stream was originally ordered or duplicate-free. Duplicate provenance is lost.

There is no full 15m calendar requirement in the generic downloader. An empty response can terminate collection early; short pages are not themselves proof of completion. The script computes first/last timestamps, row count, uniqueness and consecutive gaps and prints a coverage flag. Critically, it explicitly saves available validated rows even when coverage is incomplete. Reload checks compare against what was saved, not against a mandatory complete requested calendar.

### Transformations and validation limitations

[`src/quant_research/data/storage.py`](../../src/quant_research/data/storage.py) writes only `timestamp,open,high,low,close,volume`, omits the DataFrame index and serializes timestamps as UTC ISO 8601. It writes UTF-8 CSV with pandas' default numeric formatting. Existing destinations are replaced.

The pipeline discards source close-time, quote-volume, trade-count, taker-volume and reserved fields. Numeric parsing and CSV serialization do not preserve the original response's decimal text, trailing zeros or dtype widths. There is no explicit price rounding, scaling, interpolation, adjustment or resampling in the inspected path, but exact original provider-text fidelity must not be claimed.

The script checks an exact numeric-value round trip after reload, with dtype differences allowed. That verifies its serialization against its in-memory output if the run completed; it does not recover raw source precision or prove the actual current file passed that check.

[`models.validate_ohlcv`](../../src/quant_research/data/models.py) checks canonical columns, UTC timestamp dtype, ascending uniqueness, missing values, real numeric types, high/low relationships and nonnegative volume. It does not explicitly enforce finite values, positive prices or exact 15m coverage. A future extractor must impose those stronger requirements itself.

No completed-candle filter is applied by the generic adapter/downloader. The fixed future Development prefix must independently use timestamp-open semantics and availability at open + 15 minutes.

### Acquisition records

The legacy download script prints verification to stdout; it does not publish an immutable manifest, source checksums, per-page HTTP receipts, raw response hashes, API acquisition timestamp or code-version receipt. None accompanying the Windows CSV was located in the inspected data tree. Source code reproduces the intended request, not the historical response bytes; rerunning it would also violate current permissions and may obtain a revised provider history.

The January Vision receipt is different: it records a verified month-specific ZIP and independent owner grant. Its recorded ZIP SHA-256 is `604e91a9db89202e87f10b610cf11d805a2a7915e28a07c53fc7d3921e384480`. Its canonical digest is `02ca4f15e6b81d41dbf8823a854e5ed4f34f282712121771cdf2f6a9292ab255`. These existing declarations certify neither the mixed Windows CSV nor its other months.

## 4. Development coverage and reuse feasibility

The fixed target remains **[2020-01-01T00:00:00Z, 2025-01-01T00:00:00Z)**, exactly **175,392 original 15m candles**, with last permitted open 2024-12-31T23:45:00Z.

| Question | Evidence and status |
| --- | --- |
| Could the legacy requested interval include all Development dates? | Yes: its configured range includes them. This is source-code scope, not observed coverage. |
| Does the current CSV actually start at 2020-01-01, contain every required timestamp exactly once, and reach the last Development open? | **UNVERIFIED.** No price-file header, timestamp or row was read. |
| Does it contain 2025/2026 observations? | Its original requested scope includes both OOS periods, so it must be treated as mixed-period and protected. Actual rows were not inspected to confirm their presence. |
| Are values finite, positive, correctly scaled and faithful to an identifiable acquisition version? | **UNVERIFIED.** Filename, byte size and generic validation code cannot certify this. |
| Is a complete real Development-only dataset already available and separately admitted? | None identified in the inspected paths/registrations. January covers only one month; Task 11G's full calendars are invented. |
| Can the mixed CSV be passed to a research loader now? | No. No full-file load, filtering in pandas, registration or historical execution is authorized. |

A future bounded local extraction path is technically feasible. It must be a new, separately authorized source adapter and lineage contract, rather than a shortcut through `storage.load_ohlcv` or the current experiment configuration.

The minimum proposed design is:

1. Allowlist the exact Windows source path and file type; reject symlinks, unexpected links, root changes or file-identity changes. Record descriptor metadata before and after the bounded read. Do not copy or hash the entire mixed-period file.
2. Pin a reviewed six-column CSV/header and ISO-UTC timestamp contract, with explicit row/token/total-byte bounds. Unknown formatting must fail rather than trigger schema guessing or a generic CSV scanner.
3. Read one timestamp token at a time and require the exact next Development calendar open **before** reading its price suffix. Reject a missing initial boundary, gap, duplicate, disorder, malformed timestamp or premature OOS token; never scan through unknown rows, sort, fill or repair.
4. Consume only the exact 175,392 permitted rows. Stop without reading any OOS price suffix. Any proposed next-token boundary check must be timestamp-only and explicitly authorized in that future task; no buffer/read-ahead may load the remainder of the OOS row. Synthetic sentinel streams must prove this boundary.
5. Validate finite positive OHLC, high/low relationships, nonnegative finite volume, exact calendar and completed-bar semantics. Hash only the authorized consumed Development source prefix/header and the new canonical payload; keep the mixed source immutable.
6. Under separately approved publication authority, write a new non-overwriting Development artifact and strict manifest with local-prefix lineage, parser/code version, source metadata, permitted-prefix hash, exact counts/range and approval reference. Seal only after validation; leave failures unregistered.

This validates an exact consumed prefix, not the ordering or integrity of the unopened OOS remainder. Timestamp-prefix streaming cannot prove that no later hidden Development row occurs after the stop point. Any reliance on the historical downloader's global ordering must be stated as a provenance limitation, not silently treated as a newly verified property.

A future prefix hash provides reproducibility of the extracted bytes; it does not retroactively authenticate their original Binance API response or establish a whole-file source checksum. If the owner requires independently qualified upstream content identities, local reuse cannot currently meet that requirement.

## 5. Local reuse versus qualified Vision acquisition

| Consideration | Option A — Existing local CSV | Option B — 60 qualified Vision ZIPs |
| --- | --- | --- |
| Expected work | One dedicated bounded CSV extractor, synthetic boundary tests, local-source provenance review and a reviewed publication/admission extension. No network client needed. | Reuse tested ZIP/calendar primitives, but add separately approved real transport/orchestration and publication/registration. Current real entry points remain disabled. |
| Available source | One identified 15m CSV; mixed-period and mutable, with no associated acquisition manifest found. | Exact 60 source identities and declared hashes already qualified in Task 11F. Only the real January ZIP was identified locally; Task 11G's 120 ZIPs are invented. |
| Provenance | API-based acquisition is supported by matching code, but actual CSV bytes are not tied to a retained run receipt. Sorting/deduplication and loss of extra fields are known transformations. | Stronger reproducible compressed-object identity, tied to the frozen SHA-256 inventory. Hashes identify qualified versions, not independent truth of prices. |
| Completeness | Entire Development prefix must be verified against all 175,392 expected opens; currently unverified. | All 60 monthly schemas/calendars and aggregate coverage still require actual validation after authorized acquisition. Qualification alone does not establish coverage. |
| OOS boundary | Mixed source requires a strict timestamp-before-suffix reader and a stop before OOS prices; ordinary whole-file readers are unsuitable. | Source allowlist excludes 2025/2026 objects; member rows still need explicit timestamp checks. |
| Task 11G compatibility | Reuse canonical serializer, validators, no-follow access, no-replace publication and independent approval principles. The six-field API-derived CSV is **not** the 12-field ZIP source contract or a 60-source catalog. | Direct match to the fixed archive identity/hash contract, subject to actual archive/schema/resource validation. |
| Remaining uncertainty | Actual source origin/version, exact coverage, original provider precision and unopened remainder. Owner must accept the explicitly limited provenance. | Real-source schema/bounds compatibility, source-version availability and actual successful SHA/calendar checks remain unverified. |
| Authority | Needs new local-source read/extraction/publication approval; registration and historical execution remain separate approvals. | Needs real ZIP acquisition/publication approval; registration and historical execution remain separate approvals. |

A local CSV cannot be relabeled as 60 checksum-qualified archives or supplied to the Task 11G gate under fabricated ZIP lineage. The current gate accepts only explicitly invented publications and has no active historical registration. A future local-source path needs explicit application review and independent identities; experiment configuration cannot authorize it.

The simplest defensible next step is **local reuse feasibility through a small synthetic-only bounded-extractor implementation**, not immediate redownloading and not immediate real extraction. This exploits an existing candidate while testing the difficult OOS boundary without touching historical observations. It avoids assuming that synthetic acceptance or the original script establishes coverage.

Proceed to actual local extraction only after the owner explicitly accepts the API-derived provenance limitations and authorizes the fixed source path, Development interval, bounded read/stop rules and new publication destination. If the owner instead requires upstream ZIP SHA-256 lineage, or a later authorized local check fails, stop and propose Option B under separate authorization. No automatic source fallback or data repair is permitted.

## 6. Recommended next authorization and preserved gates

Proposed next task: **synthetic-only bounded local CSV extractor and local-source manifest design**. Preserve all existing implementations and grants; use invented mixed-period fixtures to test a complete Development prefix, preperiod rows, missing/duplicate/unordered rows, malformed schema/values, early and boundary OOS timestamps, read-ahead sentinels, file mutation, partial publication and non-overwrite behavior.

That proposed implementation task must not itself read this real CSV. A later owner instruction must separately authorize the real bounded source read/extraction/publication. A subsequent registration review must bind exact local-prefix lineage, canonical/manifest/content identities, implementation, fixed Task 11D protocol and descriptive configuration. Historical descriptive execution requires its own explicit approval.

The January engineering grant remains restricted to its original artifact/configuration. Task 11D's Alpha/target definitions, full 25-cell grid, descriptive-only restrictions and Task 11C inference blockers are unchanged. Neither OOS period is opened. Earlier exclusion of the mixed source from acquisition is relaxed here only for metadata inventory and future feasibility design, not for actual data access.

## 7. Preservation verification

- All eight frozen Task 7 files matched [the authoritative fingerprint manifest](task7b2a_fingerprints.json) before publication of this report and after the inventory. No frozen source or manifest was edited.
- A content snapshot of **152 pre-existing source, test, script, configuration, documentation and root project files** is unchanged, including all Task 11G implementation/test/report files and both application-gate implementations.
- All **2,981 pre-existing files** across the three inspected data/cache roots retain the same metadata fingerprint before and after inspection. This includes January sources/artifacts, Task 11G synthetic publications, checksum metadata, previous results and both Windows CSVs.
- The combined metadata SHA-256 is `1a011b61e43728fec27a130a6aad5687c5391996258ba34355d675353e729ba7`. It covers path, mode/type, size, mtime/ctime, device/inode and link count, preserving nanosecond values as strings. This is metadata preservation evidence, not a new content-hash assertion for price files.
- The price-free Task 11F inventory's SHA-256 was rechecked as `927fd16142b18780021f6831ef49970f046a14848bf0b73d7a1e88e1316bae04`.
- The January manifest remains pinned by its unchanged grant; no new historical registration or permission was created. Source inspection confirms `ACTIVE_REGISTRATION = None` and the Task 11G historical admission entry point remains closed.
- No data download, price-file read/hash, extraction, new dataset, historical/synthetic experiment, Alpha calculation, backtest, dependency install, Git mutation or permission activation occurred. No regression tests were necessary for this documentation-only inventory.

Only `docs/research/task11h_a_existing_data_inventory.md` is newly published. The decision below identifies a candidate and a next review path; it is not a completeness certification, data-read grant or research approval.

LOCAL REUSE CANDIDATE

# Task 10C - Implementation and verification

Completed 2026-10-14 in /home/kerry/projects/quant-research using the existing WSL Ubuntu Python environment. Scope: strict data access and completed-bar resampling only. No Task 10D work started.

## Files created

- src/quant_research/data/access.py
- src/quant_research/data/resampling.py
- tests/data/test_access.py
- tests/data/test_resampling.py
- docs/architecture/task10c_implementation_report.md (this report)

No existing source, research script, frozen protocol, configuration, fingerprint manifest or historical output was changed. No dependency installation, Git initialization/commit/push or Windows repository change was performed.

## Public APIs and behavior

DatasetSpec is a frozen, versioned exact request: UTC half-open bounds, BTCUSDT Binance USDM perpetual market, 15-minute base, artifact identity, and either an explicit named synthetic fixture or dedicated Development CSV/manifest paths. File requests must lie wholly within [2020-01-01,2025-01-01). Unsupported identities, modes, frequencies, boundaries and noncanonical paths fail closed.

DataAccessPolicy is a separately supplied application grant containing an approved exact DatasetSpec, mode, read permission (false by default), and either copied in-memory fixture values or an absolute approved root and independently approved manifest SHA-256. There is no experiment-JSON policy constructor. Application ownership remains the caller's responsibility; Python objects are not a security sandbox.

load_dataset(spec, policy) checks the entire request against the grant before opening files. Synthetic mode copies explicit values, validates them and records fixture lineage; it has no file or network fallback. Development mode verifies the approved manifest before opening the dedicated CSV. Missing roots, manifests and files raise FileNotFoundError. Upstream references are metadata only and are never opened.

validate_bars(frame, spec) validates a complete in-memory 15-minute calendar, reusing existing validate_ohlcv and adding finite values, positive OHLC, exact grid and exact coverage. It returns copied float64 numeric values. It never sorts, fills, deduplicates or repairs observations. Pure in-memory validation records access_verified=false; it does not authorize filesystem access.

ValidatedBars owns a defensive frame copy, source identity, immutable lineage tuple, copied quality metadata, interval_minutes and source spec. Instrument, schema version, requested period and base frequency are accessed through spec. available_at is a separate copied Series derived from timestamp plus interval, preserving the canonical six OHLCV columns. General containers permit an empty or contiguous completed subset; validate_bars enforces complete base coverage.

completed_bars(base, minutes, as_of) requires the original complete validated 15-minute source and an explicit UTC timestamp. Intervals are positive multiples of 15 dividing 1440. UTC-midnight anchored left-closed groups emit only after every constituent completes. OHLCV uses first/max/min/last/sum. Partial boundary groups are omitted with reasons; missing internal base bars fail. Source identity/spec remain unchanged and aggregation lineage is appended. No wall-clock inference or earlier filling of higher-timeframe values occurs.

## Manifest and file contract

Version 1 requires an exact field set: schema_version, artifact_id, instrument, market, base_minutes, period_start, period_end, first_open, last_open, row_count, canonical_columns, relative_path, byte_count, content_sha256, canonical_values_sha256, serialization_version, utc_convention, completion_semantics, permitted_period, quality_checks, upstream_reference, provisioning_method, provisioning_version, provisioned_at and provisioning_approval. Duplicate and extra JSON fields fail. Quality attestations must be actual booleans, all true, for schema/calendar/finite/positive_prices/nonnegative_volume.

Manifest bytes are limited to 64 KiB. Dedicated CSVs use the exact timestamp-first header, UTF-8/LF, explicit UTC timestamps and one unquoted canonical row per candle; a numeric suffix is limited to 4096 bytes. The reader checks each timestamp token against the next permitted timestamp before requesting its price suffix. It reads only the expected row count and rejects trailing payload from the byte-count discrepancy without requesting the next row. No generic unrestricted CSV loader is called on a market path; pandas parses only retained permitted bytes.

Both artifact-byte and canonical-value SHA-256 identities are checked. Canonical serialization version canonical-ohlcv-v1 uses the six-column header, Timestamp.isoformat(), float64 values formatted with .17g, LF line endings and a final LF. Manifest identity is supplied independently in policy, never learned from experiment configuration.

Linux descriptor-relative O_NOFOLLOW traversal rejects symlink components, noncanonical/symlinked roots, special files and multiply linked files. Device/inode/size/mtime/ctime are compared before and after reading and against the current leaf. This is a local single-user integrity guard, not a hostile-filesystem sandbox. A concurrent same-size rewrite retaining identical metadata may evade the metadata check; the content digests still verify the bytes actually read against approval. Kernel prefetch is outside the logical read guarantee.

## Validation commands and actual results

Commands ran from /home/kerry/projects/quant-research through wsl.exe -d Ubuntu -u kerry -- bash -lc, using the existing .venv. All fixtures were invented; temporary artifacts were under /tmp. Bytecode and pytest cache writes were disabled.

Initial new tests:
~~~sh
.venv/bin/python -B -m pytest tests/data/test_access.py tests/data/test_resampling.py -q -p no:cacheprovider --basetemp /tmp/quant-task10c-new
~~~
102 passed in 2.10s. After adding edge cases, the next run at /tmp/quant-task10c-new-final yielded 124 passed and one failed in 2.42s: a mutation test assumed filesystem timestamps necessarily change after an immediate same-size write. The test now explicitly advances mtime, making the intended observable-mutation check deterministic. This limitation is disclosed above.

Final focused validation (126 new tests plus 155 existing data/period regressions):
~~~sh
.venv/bin/python -B -m pytest tests/data/test_access.py tests/data/test_resampling.py tests/data/test_models.py tests/data/test_storage.py tests/data/test_binance.py tests/data/test_downloader.py tests/research/test_periods.py -q -p no:cacheprovider --basetemp /tmp/quant-task10c-focused-complete
~~~
281 passed in 3.05s. Earlier focused run before the float64 contract test: 280 passed in 2.97s.

Final complete suite:
~~~sh
.venv/bin/python -B -m pytest -q -p no:cacheprovider --basetemp /tmp/quant-task10c-full-complete
~~~
768 passed in 24.03s (642 existing plus 126 new). Earlier full run before the float64 refinement: 767 passed in 23.16s. No remaining failures or skips were reported.

Coverage includes request denial before opening; traversal, symlink, hardlink and special-file denial; missing inputs; malformed manifests; altered bytes; duplicates and invalid calendars; nonfinite/nonpositive values; defensive ownership; exact hourly/four-hour/day aggregates; all supported intervals; completion boundaries; incomplete edges; causal prefix and future-price perturbation invariance. Sentinel streams assert that unexpected OOS timestamp suffixes and trailing rows are not requested. OOS-looking timestamps in tests are invented strings, not historical observations.

## Preservation and OOS verification

All eight SHA-256 entries in docs/research/task7b2a_fingerprints.json matched before implementation and again after final tests. The manifest was not updated. Final source/document-only verification recomputed SHA-256 for each listed path and compared against the manifest. Results:

- docs/research/task7b2a_backtest_protocol.md: MATCH (2ed8c1ed99a2e0c158a07399bbfa9a6bb2232cdde6b8c73362bfc9a0b8a6619d)
- docs/research/task7b2a_config.json: MATCH (12dd75c63eba9051e868b3473219e989db3a3abad9592a7bea5650f42bf6f2f2)
- src/quant_research/backtest/config.py: MATCH (6f13c87449ee633478ed66176f394bb7bc8d45e239eef867ebf5b144c3953c91)
- src/quant_research/backtest/execution.py: MATCH (5d27aa220abaa1379443033c731ee29e68446c05103945f70072e9d93c23def5)
- src/quant_research/backtest/ledger.py: MATCH (b2436c643b423df99b958107d5a6a99469932cfe3e6c9646e82d64b0f6e3539a)
- src/quant_research/research/features.py: MATCH (026dc100dea8c68914a2429894cee8cdaa7710dec4111ea931528a3af08adf22)
- src/quant_research/research/periods.py: MATCH (fba583bf704e69d9b54dc4f0419e9f3c93c64bb98b6a3fd574783af3881cb4c8)
- src/quant_research/research/rolling_rank.py: MATCH (3c41930325c5378f69a617703e2c989c4f66bb4d30c03b72d51f374dc194f7b8)

The 57 Python files and 11 documentation/configuration entries in task10a_inventory.json also retained their recorded byte sizes and nanosecond modification timestamps (68/68). This metadata comparison is additional preservation evidence, not a content hash for all repository files. The six Task 10B design documents were read as specifications and left unchanged.

No historical market observation, raw OHLCV file, saved market ledger, Validation dataset or Final OOS dataset was accessed. No historical backtest, data download, mixed-file hash or provisioning operation ran. New Development loader acceptance used only invented CSVs with test-local policies/manifests. New access code contains no discovery, network client, Windows mount fallback or OOS unlock path. The complete suite exercised its existing test fixtures, not a historical replay.

## Contract clarifications, limitations and readiness

- No behavioral relaxation of Development boundaries, exact calendars or availability semantics. Constructor details and manifest serialization were made concrete where Task 10B left them descriptive.
- Instrument/period/schema metadata are nested in ValidatedBars.spec rather than duplicated fields. Aggregate coverage is represented by its frame; source requested coverage remains in spec.
- Synthetic input is an explicitly supplied, copied deterministic fixture identified by name and canonical content hash. No generator registry, seed API or arbitrary-code fixture mechanism was added; future fixture generation must remain application-owned and deterministic.
- CSV format and Linux filesystem restrictions are deliberately stricter than a generic CSV reader. CRLF, quoted timestamp records, symlinks and hardlinks are unsupported. Approved future provisioning must satisfy the documented format; this task did not provision historical data.
- Resampling revalidates the full supplied base before selecting available rows. Prefix invariance covers emitted values and availability; source fingerprints and request metadata can differ when comparing genuinely different prefix artifacts. Invalid future values in a supplied source still cause whole-source validation failure.
- Call resampling with the original complete base, not a trimmed returned 15-minute subset. No streaming state, cache, partial-read extension, performance optimization or hostile-filesystem guarantee is implemented.
- No actual historical artifact was used, so production-data integration and upstream attestations remain unverified. Missing approved input remains an explicit gate; no path or missing approval is inferred.

Task 10C is complete and provides the foundation for separately authorized Task 10D synthetic Alpha/Strategy work. No unresolved design decision blocks that next engineering step. Historical smoke execution remains gated on separately authorized provisioning and an independently approved dedicated Development artifact. Task 10D has not begun.

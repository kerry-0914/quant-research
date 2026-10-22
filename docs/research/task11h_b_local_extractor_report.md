# Task 11H-B — Synthetic-only local CSV extractor

Date: 2026-10-20 (Asia/Taipei). Repository: `/home/kerry/projects/quant-research`.

The fixed Development-prefix extractor and synthetic publication preparation passed acceptance. No real historical source was opened. Readiness below applies to the tested implementation, not to the actual CSV's unverified schema, coverage, provenance or research authorization.

## Implemented scope and interfaces

Only these three files are new:

- `src/quant_research/data/local_csv.py`: fixed-calendar streaming parser, identity-only future path allowlist, guarded invented-file adapter and synthetic immutable publication.
- `tests/data/test_local_csv.py`: 62 focused synthetic cases.
- This report.

No existing production code, interface, manifest schema, grant, Task 11D protocol or Task 11G implementation was modified. No new dependency, research runner, CLI or historical permission was added.

| Interface | Contract |
| --- | --- |
| `ByteStream.read(size)` | Injected bytes-only stream. The parser requests exactly one byte per call. The stream must honor that request without internal read-ahead. |
| `validate_future_source_path(path)` | Accepts only the exact future source identity below. Performs no stat, open, read or authorization. |
| `extract_development(stream)` | Validates the fixed header, 175,392 exact Development rows and a token-only stop boundary. Returns `Extraction` with immutable validated bars, consumed-prefix SHA-256/byte count, total bytes read and boundary status. Does not open files, publish or grant access. |
| `extract_fixture_file(path, fixture_root=...)` | Opens only `mixed.csv` in a canonical directory named `task11h_b_fixtures`, outside protected `mnt/data/Windows` roots. Reuses the existing no-follow, regular-single-link, unbuffered descriptor guard and its before/after mutation checks. Returns only after those checks pass. |
| `publish_fixture(...)` | Synthetic-only publication under `<project_root>/.cache/research/task11h_b_synthetic/datasets/<exclusive-run-id>`. No historical registration. |
| `parser_identity()` | SHA-256 of the new module's source bytes. |

The exact future source allowlist is:

```
/mnt/c/codex-quant/quant-research/data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv
```

That path was never opened, hashed, sampled, copied or parsed. The current file-opening API deliberately accepts invented fixtures only. The allowlist function is not a real-data grant or a real-file opener.

Parser implementation SHA-256:

```
cbcc91bd2e51ea1549d4f897b210e8b4d73f4f244904abd2ce0994ef5953b919
```

## Fixed source contract and resource bounds

Market/instrument: Binance USD-M Futures BTCUSDT, original 15m candles. Exact interval: **[2020-01-01T00:00:00Z, 2025-01-01T00:00:00Z)**. Exactly **175,392** observations; first open 2020-01-01T00:00:00Z; last open 2024-12-31T23:45:00Z.

| Item | Enforced rule |
| --- | --- |
| Header | Exact 37-byte ASCII/LF header `timestamp,open,high,low,close,volume\n`; no BOM, reordered/missing/extra fields or CRLF. |
| Timestamp | Second-precision ISO UTC with `Z` or `+00:00`; no naive/local timestamps, fractional seconds or millisecond-number guessing. Maximum 25 token bytes. |
| Numeric fields | Exactly five unquoted decimal fields; optional negative sign and scientific exponent accepted syntactically, then value constraints enforced. No whitespace, quotes, NaN or infinity spellings. Maximum 64 bytes per numeric token. |
| Values | Finite positive OHLC; high >= open/low/close and low <= open/high/close; finite nonnegative volume. Overflow and positive-price underflow to zero fail. Zero volume is valid. |
| Row size | Maximum 256 bytes including timestamp, commas and LF. No newline skipping or repairs. |
| Overall consumption | Maximum **44,900,415 bytes** = header 37 + 175,392 × 256 + boundary allowance 26. Checked before issuing each read. |
| Oversize detection | A token may consume one additional byte to detect an overlong field, within line/total budgets. A valid timestamp plus comma occupies at most 26 bytes. |
| Memory | Only the validated Development subset is accumulated, then converted to a DataFrame for existing validation/serialization. This is bounded subset materialization, not constant-memory export or a full mixed-file pandas load. |

The existing `DatasetSpec`, `validate_bars`, `ValidatedBars`, canonical serializer and strict version-1 manifest validator are reused. No `pandas.read_csv`, whole-file load, sorting, filling, dropping, deduplication or resampling is used.

The actual legacy file may have an unsupported header, timestamp or numeric representation. Conformance remains unverified and must fail closed in a future authorized attempt. No heuristic fallback or schema repair is implemented.

## Exact read boundary

For each Development row, the reader consumes only its timestamp token and comma first. It parses UTC time and checks equality with the exact next expected 15m open **before requesting any OHLCV byte for that row**. A gap, duplicate, disorder, preperiod/early OOS timestamp or malformed timestamp aborts at that point.

After the final permitted row:

1. Immediate EOF is accepted as a complete Development-only file.
2. If another row exists, only its bounded timestamp token and comma may be consumed. It must equal exactly 2025-01-01T00:00:00Z; otherwise extraction fails.
3. The OHLCV suffix is never requested, including on boundary-check failure. The extractor never scans into subsequent rows to seek more Development observations.

The consumed-prefix hash includes the validated header and all accepted Development row bytes, preserving their source timestamp/numeric spelling. It excludes the optional OOS boundary token and comma. Total-read accounting includes that token when present.

Synthetic sentinel streams assert every request is `read(1)` and raise if the first OOS price byte would be requested. Independent boundary tests cover both permitted UTC spellings, a duplicated last Development timestamp, a later 2025 timestamp, a 2026 timestamp, malformed and overlong tokens. Full-calendar tests cover correct-boundary and EOF stops and failure on a missing last candle.

The file adapter uses `os.fdopen(..., buffering=0)` through the existing guard. Standard buffered/text streams are rejected; in-memory `BytesIO` is explicitly permitted for fixtures. An injected custom stream is trusted to implement the contract: the parser can reject oversized returned chunks but cannot undo hidden reads performed inside an arbitrary stream. No claim is made about kernel disk prefetch or protection from malicious Python/privileged filesystem actors.

Neither the unopened OOS remainder nor global mixed-file ordering is certified. A hidden later Development row after the stop point would remain unobserved. The prefix hash binds consumed bytes; it does not authenticate the original API response or hash the whole mixed-period source.

## Source identity and publication

The invented-file adapter rejects noncanonical roots, wrong fixture paths, symlink roots/files and hardlinked/nonregular inputs before parsing. The reused descriptor guard compares device, inode, size, mtime and ctime against both the open descriptor and current file name before returning. Tests demonstrate rejection of append, truncation and replacement during the read. The source is opened read-only.

Publication remains fixture-only. It writes:

```
config.json
canonical/ohlcv.csv
canonical/manifest.json
local_source_lineage.json
manifest.json
COMPLETED
```

The lineage sidecar records the invented local-source identity, file identity metadata, approved Development interval and synthetic approval scope, parser SHA-256, consumed Development-prefix hash/byte count, total read bytes, boundary status, canonical CSV SHA-256 and exact candle count. It explicitly sets:

```
original_binance_api_response_independently_authenticated = false
permission_registered = false
```

The strict canonical manifest binds the lineage sidecar's path/hash through the existing `upstream_reference` field. There are no fabricated Binance Vision hashes or claims that Task 11F qualification covers this CSV.

Publication reuses `RunWriter` and `verify_run`: exclusive run directory, fsynced atomic no-replace file publication, checksummed manifest and completion marker after validation. Invalid extraction leaves no canonical output; an injected later write failure can leave partial canonical/lineage files, but the directory has `FAILED.json`, no `COMPLETED`, cannot verify as success and cannot be overwritten/resumed. No result is registered.

The canonical manifest uses a declared fixture clock of 2000-01-01T00:00:00Z for repeatability; it is not a real acquisition time. Operational outer manifests retain their actual creation time/run ID. These are application integrity safeguards, not external WORM storage.

Two full-size invented publications from the same fixture have byte-identical four payloads: config, canonical CSV, canonical manifest and local lineage. Each outer manifest/completion marker is independently verified. The fixture contains constant invented O/H/L/C = 100/101/99/100 and volume = 1; no Alpha, returns or performance evidence is calculated.

The full sentinel fixture consumes **7,541,893 Development-prefix bytes** and **7,541,919 total bytes** through the following boundary comma. Its prefix SHA-256 is:

```
417eb6e8e42776fd641c02204156b3cff8298d36046b534b0642b624aefa6737
```

This identifies invented bytes only and must never be represented as the real local source's identity.

## Synthetic tests and regression results

All tests used invented inputs and the existing environment, with `PYTHONDONTWRITEBYTECODE=1`. Tests create synthetic files/publications under pytest temporary directories, not a real Development dataset in the repository. No dependency was installed.

| Check | Result | Runtime |
| --- | --- | --- |
| Final focused `.venv/bin/python -B -m pytest tests/data/test_local_csv.py -q` | **62 passed** | 38.77 s pytest; 40.162 s subprocess wall |
| Scoped existing and new data/publication/grant regressions | **472 passed, 1 deliberately deselected** | 75.39 s pytest; 77.252 s subprocess wall |

The regression invocation used `.venv/bin/python -B -c` with socket connection entry points replaced by denial sentinels, followed by:

```python
pytest.main([
    "tests/data",
    "tests/experiments/test_artifacts.py",
    "tests/experiments/test_development_grant.py",
    "-q",
    "-k", "not invented_registered_pipeline_and_historical_label",
])
```

The one deselected existing test executes a successful strategy/backtest pipeline. It was excluded to respect Task 11H-B's no-backtest restriction. Grant-denial and validate-only cases still ran against invented temporary records. Full strategy, inference and research regression suites were not invoked; this is a scoped data/publication compatibility check, not a claim that the complete repository suite was run.

Coverage includes every requested case: complete calendar; missing first, last and intermediate rows; duplicates/disorder; malformed headers and UTC times; nonfinite/nonpositive prices, invalid high/low and invalid volume; early OOS; exact boundary; OOS suffix/read-ahead sentinels; field/line/total budgets; file identity mutation/replacement; failed/partial output rejection; and non-overwrite publication. Both valid zero volume and exponent-format numbers are tested. Existing Task 11G validation/gate tests and immutable-publication tests also passed within the scoped run.

The first focused version passed 54 tests; an independently testable boundary helper and eight additional cases were then added. The final focused and scoped regression results above cover the final implementation.

## Preservation and permissions

All eight frozen Task 7 fingerprints match their authoritative manifest before and after this task. The pre-change snapshot of **153 existing source/test/script/configuration/documentation/root files** remains byte-identical, including Task 11D, all Task 11G source/tests/reports and the original January grant.

A before/after metadata-only fingerprint of **2,981 existing files** under Linux `data/`, Linux `.cache/` and the Windows-mounted `data/` remains identical:

```
1a011b61e43728fec27a130a6aad5687c5391996258ba34355d675353e729ba7
```

The metadata inventory includes file paths, mode/type, size, mtime/ctime, device/inode and link count; nanosecond values are preserved as strings. The new Task 11H-B synthetic output root is excluded from that comparison; no repository publication there was needed for this task's temporary-fixture acceptance. This is metadata preservation evidence, not a price-file content-hash assertion.

The price-free Task 11F inventory still has SHA-256 `927fd16142b18780021f6831ef49970f046a14848bf0b73d7a1e88e1316bae04`. January source/data/artifacts, existing historical outputs and Task 11G synthetic evidence remain preserved without reopening price bodies for preservation checks.

The new module creates no `DataAccessPolicy` or application registration. Task 11G `ACTIVE_REGISTRATION` remains `None`; its real admission entry point remains closed. The January engineering grant is unchanged and provides no authority for this study. The new local fixture publication is not an admission path through either grant.

No real historical price file, Validation or Final OOS observation was read. No network acquisition, 4H Momentum research, statistical inference, strategy/backtest execution, historical dataset registration, permission activation or Git-history change occurred.

## Remaining requirements for a real extraction

A separate explicit owner instruction must authorize the exact allowlisted real source, the fixed Development prefix, the token-only boundary rule, resource/schema bounds, source identity checks and a new non-overwriting real publication destination. This task's synthetic approval is not that permission.

The authorized real invocation must enforce the allowlist before opening, use the existing unbuffered no-follow descriptor guard and tested parser, and record actual local-source identity, prefix/canonical hashes, parser version and owner provenance. The fixture-only opener/publisher must not be bypassed or relabeled as real-source authority. A future real publication must carry honest local CSV lineage and its real approval, not the fixture identity/clock or Task 11F ZIP attestations.

The owner must accept that original Binance API response provenance is not independently authenticated. Actual CSV conformance and complete coverage are unverified until the separately authorized bounded attempt. Any unsupported header, timestamp, value, gap, duplication, mutation or boundary mismatch must stop without repair, scanning, fallback downloads or registration.

Successful real extraction would not authorize historical descriptive execution. Independent dataset admission and explicit research execution permission remain required; the existing default-deny gates and both OOS periods stay closed. Task 11D's descriptive scope and Task 11C's statistical inference blockers remain unchanged.

READY FOR SEPARATELY AUTHORIZED REAL LOCAL EXTRACTION

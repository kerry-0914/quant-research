# Task 11G — Synthetic Development provisioner and research gate

Date: 2026-10-19. Repository: `/home/kerry/projects/quant-research` (WSL). Scope: synthetic implementation and acceptance only.

**READY for the implemented synthetic acceptance. BLOCKED for real ZIP provisioning, real dataset registration and historical descriptive research.** No new historical permission is active. Statistical inference remains blocked under Task 11C; this task supplies no new evidence of inferential validity or investment performance.

## Inputs and source identity

Reviewed Task 11D Development readiness, Task 11E source inventory and Task 11F checksum qualification, together with the existing bounded data loader, immutable artifact writer, January application grant and synthetic-only momentum interfaces.

The exact required metadata artifact was read and its bytes verified:

```
.cache/research/task11f_checksums/20261016T094628_fd79160ec35d4c9baeafa277887c9224/checksum_inventory.json
SHA-256: 927fd16142b18780021f6831ef49970f046a14848bf0b73d7a1e88e1316bae04
```

Its 60 ordered monthly identities and declared ZIP hashes are authoritative. The only source namespace is:

```
https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/15m/
BTCUSDT-15m-YYYY-MM.zip
BTCUSDT-15m-YYYY-MM.zip.CHECKSUM
```

Months are exactly January 2020 through December 2024. Symbol, market, frequency, dates, URL and member paths are not caller-selectable. Task 11F metadata is the only real source artifact opened. No sidecar GET, ZIP GET or price-content read occurred.

The fixed descriptive protocol is `task11d_4h_momentum_descriptive_v1`, bound to the Task 11D document SHA-256:

```
c8c62c54840e89d6a4e36fd36c79a65fd8ceeb925427b3962f721daaa76db960
```

## Implemented files and interfaces

All five implementation/test files below are new. Existing source, configuration and grant files were not edited.

| File | Responsibility and principal interfaces |
| --- | --- |
| `src/quant_research/data/development_sources.py` | Fixed 60-month identities; `QualifiedSources.from_task11f` authenticates the exact inventory; `qualified_metadata` reads its fixed metadata path. `SyntheticSources.from_invented_zips` creates a separately typed fixture catalog retaining each real qualified hash alongside the invented ZIP hash. |
| `src/quant_research/data/development_archive.py` | Injected `InjectedHttp`/`HttpResponse` contract, `acquire_bytes`, `verified_member`, `parse_month`, `validate_month` and exact monthly calendars. No network client or filesystem source discovery. |
| `src/quant_research/data/development_publication.py` | `publish_fixture_dataset` exclusively publishes a complete invented dataset under `.cache/research/task11g_synthetic/datasets/<new-run-id>`. Qualified real catalogs are rejected by this orchestration entry point before HTTP. Returns `PublishedFixture`. |
| `src/quant_research/experiments/descriptive_gate.py` | Strict `DescriptiveConfig`, application-side `ResearchRegistration` and independent `OwnerApproval`, source/protocol implementation identities, default-denied `admit_descriptive` and explicit invented-data `admit_fixture`. No historical runner. |
| `tests/data/test_task11g_development.py` | 90 parameterized synthetic cases, fake HTTP responses, in-memory invented ZIPs/CSV rows, full-size calendar publication, repeatability and admission failure evidence. |

The existing canonical serializer, `DatasetSpec`, strict manifest validator, no-follow bounded file loader, `ValidatedBars`, `RunWriter` and `verify_run` are reused. Existing Alpha, strategy, execution and statistical methods are unchanged.

The four new production modules' aggregate implementation identity, as defined by `implementation_identity()`, is:

```
79901df85808e33ba4ed3ef350188dc470ee9d2aff17ea4a7dba66844fa68a0a
```

## Established source schema and bounds

The implemented schema is deliberately narrow: `binance_usdm_12_headerless_ms_reserved_zero_v1`. It encodes the reviewed USD-M contract and rejects unknown variants. This synthetic task does **not** establish that every real monthly archive conforms.

| Item | Enforced contract |
| --- | --- |
| Source CSV | Headerless ASCII numeric CSV; exactly 12 fields; LF-terminated rows; no CRLF, headers, extra fields or scientific notation. |
| Fields, in order | Open time; open, high, low, close; base volume; close time; quote volume; trade count; taker-buy base volume; taker-buy quote volume; reserved ignore field. |
| Units | Open/close timestamps are integer UTC milliseconds since Unix epoch; OHLC is USDT per BTC; base volume is BTC; quote volume is USDT; trade count is an integer; reserved field is exactly `0`. |
| Candle semantics | Source close time is exactly open time + 899,999 ms. A canonical bar is available at open time + 15 minutes. Canonical timestamps represent UTC opens. |
| Calendars | Exact ordered UTC 15-minute opens for each month; full half-open interval `[2020-01-01, 2025-01-01)`; exactly 175,392 candles. No warmup, OOS extension or source outside these 60 months is provisioned. |
| Values | Finite positive OHLC with valid high/low relationships; finite nonnegative base, quote and taker volumes; taker volumes cannot exceed corresponding totals. |
| Invalid data | Gaps, duplicates, disorder, out-of-period rows, timestamp-unit changes and unknown schema variants fail. No sorting, filling, repairing or dropping. Timestamp identity is checked before reading the numeric suffix; an extra trailing row is rejected before parsing its suffix. |
| HTTP | One injected GET per month, timeout argument 5 seconds, redirects disabled, exact original URL and HTTP 200. Explicit Content-Length required; duplicate headers and content encoding other than identity rejected. No automatic retries or replacement source versions. |
| Compressed bound | 262,144 bytes per ZIP; one bounded read of at most 262,145 bytes for oversize detection. Across 60 accepted sources, at most 15,728,640 compressed bytes. SHA-256 must match the catalog before ZIP parsing/decompression. |
| Expanded bound | At most 2,048 bytes per source row and monthly calendar count × 2,048 expanded bytes. Largest month: 6,094,848 bytes; full-calendar upper bound: 359,202,816 bytes. Expansion ratio at most 100. |
| ZIP structure | Exactly one correctly named regular CSV member; DEFLATE only; consistent local/central names, sizes, flags and CRC; single disk. Reject traversal, absolute/nested names, NUL names, symlinks, extra members, ZIP64/extra fields, comments, encryption, data descriptors, prefixes and trailing payloads. |
| Decompression | Bounded raw DEFLATE to declared expanded size + one byte; require exact size, EOF, no unused/unconsumed compressed payload, and matching CRC. No extract-all, member extraction or unbounded decompression. |

The byte/parser core receives a fixed monthly identity. The real catalog cannot silently substitute a new SHA-256. Fixture hashes are explicitly labeled and separate from the pinned Task 11F declarations. Socket behavior is a required contract of a future transport adapter; this task provides no actual HTTP adapter.

## Publication and application admission

Publication preserves the 60 original **invented** ZIPs under `sources/` and writes a separate canonical six-column UTC OHLCV CSV, strict canonical manifest and source inventory. All 60 exact source identities, qualified hashes and fixture byte hashes are bound in metadata. Canonical bytes and values receive SHA-256 identities.

Publication reuses exclusive, no-replace artifact creation with file and directory fsync. Every staged artifact is rehashed before the bundle manifest and atomic `COMPLETED` marker are published. Visibility of a staging directory alone is not completion: consumers require the marker and validated identities. This is an atomic completion protocol, not an atomic directory rename or external WORM storage guarantee.

Failed validation leaves an unregistered failed directory with no completion marker; validated source fixtures already written there may remain for inspection. Failed directories cannot be resumed or overwritten. Existing January paths and previous outputs are never replacement targets.

The deterministic fixture manifest uses `2000-01-01T00:00:00+00:00` as an explicitly synthetic provenance clock. It is not a real download timestamp. Outer artifact manifests retain actual run IDs and wall-clock creation metadata.

Admission requires independently matching application registration and owner approval identities for project/data root, artifact, canonical content, manifest, source inventory, protocol, implementation and exact configuration. Authorization checks precede dataset metadata access; metadata validation precedes the canonical price read. The existing no-follow loader validates canonical bytes, values and the exact calendar.

The fixed request retains the full ordered grid N = [3, 6, 12, 18, 42], H_4H = [1, 2, 3, 6, 12], H_base = [16, 32, 48, 96, 192], 4H signal frequency and 15m base frequency. Unknown/self-authorizing fields, changed grids, inference, bootstrap, optimization, selection, strategy, backtest and trading requests fail closed. These are admission constraints; this task does not implement or execute a historical descriptive calculation.

`ACTIVE_REGISTRATION is None`. `admit_descriptive` remains unconditionally closed after checking any supplied application identity; changing a Python global does not activate the historical path. The only positive admission is `admit_fixture`, restricted to a dedicated newly invented publication root and marked `synthetic_gate_fixture`, with `permission_registered=False`.

Owner records are trusted application-side identity bindings, not signatures or an OS security boundary. An experiment cannot supply them in its configuration. A future real application registry/activation path requires separate authorization and review. The January engineering grant is explicitly rejected for this study and remains unchanged. The existing momentum pipeline's synthetic-only restriction remains intact.

## Synthetic acceptance and regression evidence

Commands ran in the WSL repository using the existing virtual environment, with `PYTHONDONTWRITEBYTECODE=1`; nothing was installed.

| Command/check | Result | Pytest/runtime evidence |
| --- | --- | --- |
| `.venv/bin/python -B -m pytest tests/data/test_task11g_development.py -q -x` | 90 passed | 23.89 s pytest; 25.031 s subprocess wall time |
| `.venv/bin/python -B -m pytest -q` | 1,439 passed, including all final 90 Task 11G cases | 150.16 s pytest; 151.073 s subprocess wall time |
| `.venv/bin/python -B -m pytest .cache/task8a_postmortem/test_postmortem.py -q` | 11 passed | 0.43 s pytest; 0.679 s subprocess wall time |
| Two saved full-size synthetic publications plus fixture admission and verification | Both passed; 175,392 rows each | 24.416 s and 23.516 s, including publication/admission/verification; concurrent with regressions |

An initial focused run exposed a malformed-name **fixture** issue: Python's ZIP writer had sanitized the NUL before writing. The fixture now patches actual local/central filename bytes. After the focused pass, the cloned-publication test path was also corrected to preserve its run identity, ensuring tampering cases reach their intended checks. The final complete regression suite includes both fixture corrections.

The new tests cover incorrect ZIP SHA-256 before decompression, missing/duplicate/unexpected months, changed source identities, HTTP redirects/status/size/encoding failures, traversal and NUL names, CRC and ZIP metadata inconsistencies, declared and concealed expansion bombs, unexpected schema and timestamp units, gaps, duplicates, disorder, OOS rows, invalid prices/volumes, partial publication, non-overwrite behavior, altered/incomplete/failed metadata, unauthorized roots and missing/mismatched owner/config/protocol/application permissions. January grant reuse is denied.

Sentinels prove that failed owner admission cannot open dataset metadata or prices, and failed metadata validation cannot call the canonical loader. New tests patch socket connection entry points to reject network access. A fresh-process import guard verifies that gate import does not load Alpha, strategies, backtests or inference. Every ZIP/CSV fixture is invented locally; no Binance endpoint was contacted.

Saved evidence is under the new, non-overwriting root:

```
.cache/research/task11g_synthetic/acceptance/acceptance_88a69b53df21/
    results.json
    config.json
    manifest.json
    COMPLETED

.cache/research/task11g_synthetic/acceptance/verification_a7c8587e28cf/
    verification.json
    config.json
    manifest.json
    COMPLETED
```

The end-to-end acceptance command invoked `publish_fixture_dataset` twice with `SyntheticSources.from_invented_zips(qualified_metadata(), invented_payloads(), ...)` and `FakeHttp`, then `admit_fixture` and `verify_run`. Each run made exactly 60 unique fake HTTP calls and 60 bounded response reads. The same workflow is covered by `test_full_publication_repeat_and_gate`.

| Repeated-run item | Evidence |
| --- | --- |
| Invented publications | `.cache/research/task11g_synthetic/datasets/acceptance_88a69b53df21_a` and `..._b` |
| Calendar | First open 2020-01-01T00:00:00Z; last open 2024-12-31T23:45:00Z; 175,392 rows |
| Invented values | O/H/L/C = 100/101/99/100; base volume = 1. No Alpha or return calculations. |
| Payload comparison | All 64 payloads byte-identical: 60 ZIPs, config, source inventory, canonical CSV and canonical manifest |
| Canonical CSV SHA-256 | `417eb6e8e42776fd641c02204156b3cff8298d36046b534b0642b624aefa6737` |
| Canonical manifest SHA-256 | `a4107194922f4f30d87f566299d9cf49ed3a50fabd2c99d055931eacf4138644` |
| Fixture source inventory SHA-256 | `c4fdc796df799300bff15f30b9ec13cba15441e8c61e6d2578052614664c9e88` |
| Excluded operational bytes | Outer `manifest.json` (run ID/creation time) and `COMPLETED` (outer manifest checksum); each independently verified |

These hashes identify invented acceptance data only. They must never be registered as historical source identities. Positive synthetic PnL was neither calculated nor treated as profitability evidence.

## Preservation and isolation

All eight frozen Task 7 fingerprints matched their authoritative manifest before implementation and after testing. The post-test values are recorded in the sealed verification evidence.

| Frozen file | SHA-256 |
| --- | --- |
| `docs/research/task7b2a_backtest_protocol.md` | `2ed8c1ed99a2e0c158a07399bbfa9a6bb2232cdde6b8c73362bfc9a0b8a6619d` |
| `docs/research/task7b2a_config.json` | `12dd75c63eba9051e868b3473219e989db3a3abad9592a7bea5650f42bf6f2f2` |
| `src/quant_research/backtest/config.py` | `6f13c87449ee633478ed66176f394bb7bc8d45e239eef867ebf5b144c3953c91` |
| `src/quant_research/backtest/execution.py` | `5d27aa220abaa1379443033c731ee29e68446c05103945f70072e9d93c23def5` |
| `src/quant_research/backtest/ledger.py` | `b2436c643b423df99b958107d5a6a99469932cfe3e6c9646e82d64b0f6e3539a` |
| `src/quant_research/research/features.py` | `026dc100dea8c68914a2429894cee8cdaa7710dec4111ea931528a3af08adf22` |
| `src/quant_research/research/periods.py` | `fba583bf704e69d9b54dc4f0419e9f3c93c64bb98b6a3fd574783af3881cb4c8` |
| `src/quant_research/research/rolling_rank.py` | `3c41930325c5378f69a617703e2c989c4f66bb4d30c03b72d51f374dc194f7b8` |

All 145 pre-existing source/test/script/documentation/configuration/project instruction files in the pre-change content snapshot remained byte-identical, including the January grant implementation and frozen manifests. No legacy experiment or historical output was edited.

A separate **metadata-only** before/after inventory of all 2,839 existing files under `data` and `.cache`, excluding only the new `.cache/research/task11g_synthetic` subtree, matched exactly:

```
0b8c5685fc33c5bf8861008c5860460e6aa21a70cce98af85d3dfa648303d56f
```

The fingerprint covers file kind, mode, size, mtime/ctime, device/inode and link count, with nanosecond values preserved as strings. It is metadata evidence, not a new content-hash proof for protected price files: their bodies were deliberately not opened, hashed or copied.

No Windows mixed-period archive, Validation OOS observation or Final OOS observation was accessed. No permission was registered or expanded. No dependency installation, Git history change, real historical research, backtest, live/paper exchange execution or source-network operation was performed.

## Remaining blockers and next authorized scope

| Capability | Decision |
| --- | --- |
| Fixed-source catalog, bounded byte parser, invented publication and fixture gate | READY for the tested synthetic contract |
| Complete real 60-month archive/schema/resource compatibility | BLOCKED: intentionally unobserved in this task |
| Real ZIP provisioning | BLOCKED: no owner approval or real transport/orchestration activation |
| Real Development dataset registration/access | BLOCKED: no real dataset identity or active application registration |
| Historical descriptive execution | BLOCKED: no separate execution approval or active historical entry point |
| Bootstrap/formal inference | BLOCKED under Task 11C; unchanged |
| Validation and Final OOS | CLOSED |

Before any real ZIP acquisition, the owner must separately approve the exact 60 Task 11F source identities and hashes; the fixed Development-only interval and market; the proposed network/resource limits and schema; a new bounded staging/publication root; and provisioning without registration or research execution. A reviewed real transport must enforce one GET per source, socket timeout, no redirects/retries and response bounds. The current synthetic-only orchestrator must not be relabeled or bypassed.

Any real source exceeding the bounds, differing from its qualified hash or violating the reviewed schema must stop provisioning. No bounds/schema relaxation, alternate source, replacement checksum, fallback archive or automatic repair is authorized. A changed source version requires new independent qualification and approval. Checksum authenticity establishes identity and integrity against the frozen inventory, not independent truth of market prices.

Only a completely validated, newly published real dataset could later supply exact dataset, manifest, source inventory and canonical identities for an independently reviewed application registration. Owner approval must bind those identities, the fixed Task 11D protocol, exact descriptive configuration and reviewed implementation. January authorization cannot be reused. Separate explicit owner approval is required for historical descriptive execution; data acquisition approval alone does not authorize registration or research. Both OOS periods must remain closed.

The recommended next task is an explicitly authorized, bounded real provisioning task with these prerequisites and stop conditions. Task 11G stops here: no historical acquisition, activation or execution has begun.

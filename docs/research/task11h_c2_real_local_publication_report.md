# Task 11H-C2 — Real local dataset publication

Date: 2026-10-21 (Asia/Taipei). Repository: `/home/kerry/projects/quant-research`.

**BLOCKED by the real source's header representation.** The missing production publication path is implemented and passed synthetic acceptance and relevant regressions. The single authorized real attempt then stopped after 37 header bytes: the required LF byte was CR instead. No candle values were read and no validated Development dataset was published. The source contract was not changed and no retry occurred.

## 1. Original blocker and exact fix

Reviewed Task 11H-A's source/provenance inventory, Task 11H-B's implementation/acceptance report and Task 11H-C's blocked report. Task 11H-C identified one implementation blocker: the reviewed parser existed, but file access and publication were fixture-only. It did not identify an observed source-data failure, because no real source had then been opened.

Added two files:

- `src/quant_research/data/local_publication.py`
- `tests/data/test_local_publication.py`

The existing Task 11H-B parser, validators, canonical serializer, manifest contract, immutable artifact writer, January grant and research gates were reused unchanged. This report is the third new source/documentation file.

| New interface | Behavior |
| --- | --- |
| `publish_authorized_local(source=FUTURE_SOURCE_PATH, project_root=None, run_id=None)` | Accepts only the exact existing source allowlist and approved project root; checks the reviewed parser identity before source access; performs one bounded extraction without retries; writes real local-source lineage and validates the new canonical artifact before a completion marker. |
| `verify_publication(path)` | Restricts verification to the approved real publication root; verifies marker/manifest/artifact hashes, strict dataset manifest, local lineage and the canonical dataset through the existing loader. It never reopens the mixed source. |
| `implementation_identity()` | Hashes the new publisher module for lineage and execution pinning. |

The production output root is fixed to:

```
/home/kerry/projects/quant-research/.cache/research/task11h_c_local/datasets/
```

New artifact identities use `btc_usdm_15m_local_development_<run-id>`, real UTC provisioning time and `historical_binance_api_derived_local_csv` lineage. They do not reuse fixture IDs, fixture clocks or Binance Vision hashes.

The entry point records the Task 11H-C2 owner scope: exact source, Development interval, output root, accepted unauthenticated API provenance and no research registration/execution. This is publication authority, not a research grant or signed upstream attestation.

| Implementation/evidence identity | SHA-256 |
| --- | --- |
| Unchanged Task 11H-B parser | `cbcc91bd2e51ea1549d4f897b210e8b4d73f4f244904abd2ce0994ef5953b919` |
| New production publisher | `1dee2ad1f7ddcba0d8a78bb482a00516bdeb48eaf94e4ae8cc56c7267d1b17f5` |
| New production-path tests | `8ebde9923b7dff4d4fc9f592e1f231c5c3652ff178ba266f1c61837c590d11c9` |

## 2. Safeguards and publication behavior

The production adapter opens the fixed source read-only through the existing no-follow, regular-single-link guard, using raw unbuffered `FileIO`. Its audit wrapper permits only `read(1)`, records request/byte counts and descriptor position, and records the first header mismatch using only bytes already consumed by the reviewed parser.

The source's device/inode, mode, size, link count and modification/change timestamps are compared before and after reading and against the current pathname, including on parser failure. No whole mixed-file hash or source copy is performed.

The unchanged extractor enforces the exact six-column LF schema, UTC timestamp ordering, 175,392 expected Development opens, finite positive OHLC, valid high/low relationships and finite nonnegative volume. It never sorts, fills, repairs or skips rows. The original limits remain: 25-byte timestamp token, 64-byte numeric field, 256-byte row and 44,900,415 total bytes, with bounded delimiter/oversize detection.

Successful publication would contain config, canonical OHLCV CSV, strict canonical manifest, local lineage, independent validation results, bundle manifest and completion marker. Lineage records the consumed Development-prefix hash, canonical hash, exact count/range, before/after source identity, parser/publisher identities, owner scope and read-boundary evidence.

The candidate is independently loaded and validated through the existing strict loader before finalization; an explicit exact-15m-step check also fails on any interval mismatch. The transient exact-output `DataAccessPolicy` used by that validator is not registered with either research gate and grants no historical research admission.

The completion marker is published only after candidate validation and immutable artifact checks. Failed extraction/publication produces failure evidence and `FAILED.json`, remains unregistered and cannot be resumed or overwritten.

## 3. Phase 3 synthetic acceptance

All new production-path tests passed **before** the real source was opened. The tests invoke the production API with invented mixed-period files injected at its private file-I/O seam. They do not relax its public source allowlist or expose a runtime arbitrary-source option. Outputs are under pytest temporary roots.

Commands used the existing environment with `PYTHONDONTWRITEBYTECODE=1`; nothing was installed.

| Check | Outcome | Runtime |
| --- | --- | --- |
| `.venv/bin/python -B -m pytest tests/data/test_local_publication.py -q -x` | **20 passed** | 88.65 s pytest; 90.095 s subprocess wall |
| Relevant existing data/publication/grant regressions | **472 passed, 1 deliberately deselected** | 78.05 s pytest; 79.979 s subprocess wall |

The regression wrapper denied socket connection calls before invoking:

```python
pytest.main([
    "tests/data",
    "tests/experiments/test_artifacts.py",
    "tests/experiments/test_development_grant.py",
    "--ignore=tests/data/test_local_publication.py",
    "-q",
    "-k", "not invented_registered_pipeline_and_historical_label",
])
```

The new 20-case suite was not repeated inside the regression command. Across the two invocations, **492 tests passed**. The single deselected successful strategy/backtest pipeline is not counted as passed. Full research/inference/backtest suites were not run.

The new cases verify complete valid Development publication and independent verification; missing/duplicate/disordered/early-OOS timestamps; invalid OHLCV; one-byte/OOS-suffix sentinels; append/replacement mutation; changed request/parser/root denial before opening; symlink/hardlink rejection; unsuccessful independent validation without a completion marker; non-overwrite behavior; tampered-output rejection; and an unchanged inactive research gate.

A dedicated unsupported-header test verifies rejection when CR occurs where the LF-only contract requires LF. It checks the exact 37-byte stopping point and failure evidence. Thus the real incompatibility below follows a tested failure path rather than an ad hoc exception.

## 4. Single real extraction attempt

Only after both test commands passed, the owner-authorized entry point was invoked once, with socket connection entry points disabled and parser/publisher identities pinned to the hashes above. No fallback or retry was permitted.

Source:

```
/mnt/c/codex-quant/quant-research/data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv
```

Target, not observed coverage: `[2020-01-01T00:00:00Z, 2025-01-01T00:00:00Z)`, exactly 175,392 original 15m candles.

| Actual evidence | Result |
| --- | --- |
| Real extraction attempts | **1** |
| Outcome | `ValueError: Exact six-column LF header required` |
| First mismatch | Offset **36** zero-based / byte **37** one-based |
| Expected byte | LF, hex `0a` |
| Observed byte | CR, hex `0d` |
| Source bytes consumed | **37** |
| Read requests / maximum request | **37 / 1 byte** |
| Final source descriptor position | **37** |
| Source identity/metadata before, after and current name | **Identical** |
| Candle rows or OHLCV fields read | **0** |
| OOS timestamp tokens or price suffixes read | **0** |
| Attempt plus failed-state verification runtime | **0.077527 s** |

All preceding header bytes matched. The observed CR is incompatible with the frozen LF-only representation. It is consistent with a CRLF source, but byte 38 was **not** read, so an ensuing LF was not independently confirmed. No newline normalization or contract relaxation was attempted.

Stable source metadata recorded in the failure evidence:

```
st_dev       67
st_ino       16044073673266747
st_mode      33279
st_size      15650903
st_nlink     1
st_mtime_ns  1790773582781333900
st_ctime_ns  1791363991361183800
```

This identifies the file observed during the attempt; it does not authenticate its original Binance API response or supply a whole-file checksum.

## 5. Dataset and checksum outcome

The failed attempt directory is:

```
.cache/research/task11h_c_local/datasets/hc2_13502ff4c1b94f2882766b48a04b6cc5/
```

It contains only `config.json`, `failure_evidence.json` and `FAILED.json`. It is a failed staging record, **not a published Development dataset**.

| Requested dataset result | Actual outcome |
| --- | --- |
| Actual Development count and first/last timestamps | **Not measured** |
| Missing, duplicate and disordered candle counts | **Not measured**, not zero |
| OHLCV/calendar validation | **Not executed**: source header failed first |
| Complete authorized Development-prefix SHA-256 | **Not computed** |
| Canonical payload SHA-256 | **Not computed** |
| Canonical OHLCV CSV | **Not created** |
| Strict dataset manifest / manifest identity | **Not created / none** |
| Bundle manifest / completion marker | **Not created** |
| Existing `verify_run` handling | **Rejected failed/incomplete publication**, as required |
| Historical registration | **None** |

The partial 37-byte header read is not presented as a validated Development prefix. No expected count, synthetic fixture hash or expected first/last timestamp is substituted for a real validation finding.

Durable failure-record identities:

| Record | SHA-256 |
| --- | --- |
| `config.json` | `51025a63fbbdd356ac61afc886c4722862202c409bc9990fd2c2689f430c209a` |
| `failure_evidence.json` | `e76de2b915226dafcd29f3431998e8d5f8a555d86de8476d986e8a10672103ac` |
| `FAILED.json` | `6a702542afd4cdcf348bdaa9e7939d6d0d6412a202a0cff1a22e4ba1265c1a42` |

## 6. Provenance and OOS boundary

The local CSV remains an unauthenticated historical Binance API-derived source, as accepted by the owner. It is not checksum-qualified Binance Vision ZIP data. No Task 11F declaration was fabricated or applied to its bytes.

The reviewed extractor's successful path permits only an EOF or bounded first-OOS timestamp/comma check, never the price suffix, and never scans farther for Development rows. This behavior remains covered by the unchanged Task 11H-B tests and the new production-path sentinel test.

The real attempt did not reach any row or boundary token. Its OOS protection evidence is stronger and narrower: source descriptor position stopped at 37 in the header. No 2025/2026 price byte was requested. No statement about the unopened source calendar, numeric quality, remaining line endings or global ordering is made.

Raw unbuffered reads prevent user-space read-ahead in the production adapter. This is not an OS kernel-prefetch guarantee or a sandbox against malicious Python/privileged filesystem actors.

## 7. Preservation and inactive permissions

All eight frozen fingerprints matched before the attempt and after the stop:

| Frozen file | SHA-256 | Check |
| --- | --- | --- |
| `docs/research/task7b2a_backtest_protocol.md` | `2ed8c1ed99a2e0c158a07399bbfa9a6bb2232cdde6b8c73362bfc9a0b8a6619d` | MATCH |
| `docs/research/task7b2a_config.json` | `12dd75c63eba9051e868b3473219e989db3a3abad9592a7bea5650f42bf6f2f2` | MATCH |
| `src/quant_research/backtest/config.py` | `6f13c87449ee633478ed66176f394bb7bc8d45e239eef867ebf5b144c3953c91` | MATCH |
| `src/quant_research/backtest/execution.py` | `5d27aa220abaa1379443033c731ee29e68446c05103945f70072e9d93c23def5` | MATCH |
| `src/quant_research/backtest/ledger.py` | `b2436c643b423df99b958107d5a6a99469932cfe3e6c9646e82d64b0f6e3539a` | MATCH |
| `src/quant_research/research/features.py` | `026dc100dea8c68914a2429894cee8cdaa7710dec4111ea931528a3af08adf22` | MATCH |
| `src/quant_research/research/periods.py` | `fba583bf704e69d9b54dc4f0419e9f3c93c64bb98b6a3fd574783af3881cb4c8` | MATCH |
| `src/quant_research/research/rolling_rank.py` | `3c41930325c5378f69a617703e2c989c4f66bb4d30c03b72d51f374dc194f7b8` | MATCH |

All **157 pre-existing source/test/script/configuration/documentation/root files** remain byte-identical, including Task 11D, the Task 11H-B parser/acceptance evidence, January grants and Task 11G's default-deny implementation.

Metadata for all **2,981 pre-existing files** under Linux `data/`, Linux `.cache/` and the Windows-mounted `data/` remains identical, excluding only the new Task 11H-C output root, which was confirmed absent before this task:

```
1a011b61e43728fec27a130a6aad5687c5391996258ba34355d675353e729ba7
```

This covers paths, mode/type, size, modification/change times, device/inode and link count. Access time is not part of the fingerprint. It is metadata preservation evidence, not a new content-hash assertion for mixed/OOS price files.

The price-free Task 11F inventory remains `927fd16142b18780021f6831ef49970f046a14848bf0b73d7a1e88e1316bae04`. January data/source/artifacts, Task 11G artifacts and previous results were not modified or overwritten.

`ACTIVE_REGISTRATION` remains `None`. No historical research registration/admission was activated, and the January grant was neither reused nor expanded. No Alpha, IC/quintile calculation, inference, optimization, strategy, backtest, Sharpe/PnL computation, network download, dependency installation or Git-history modification occurred.

## 8. Final disposition

The original missing production integration is resolved and synthetically accepted. The real extraction is blocked by an observed source-contract incompatibility, so the required validated dataset and its identities do not exist. The failed attempt is retained for audit.

No change to the source, parser, source contract or frozen protocols was made to force acceptance. Any future handling of this representation mismatch requires explicit further authorization and review before another real read. No replacement acquisition, registration or Task 11I work has begun.

BLOCKED

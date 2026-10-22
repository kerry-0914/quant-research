# Task 11H-C3 — Strict CRLF compatibility and real Development extraction

Date: 2026-10-21 (Asia/Taipei). Repository: `/home/kerry/projects/quant-research`.

**The one authorized real attempt succeeded.** A new immutable Development-only dataset contains exactly 175,392 validated 15m candles. The source uses consistent CRLF throughout the consumed header and Development rows. Independent publication verification passed. Historical research registration and execution remain unauthorized and inactive.

## Parser change and scope

Reviewed the Task 11H-B extractor report, Task 11H-C2 publication report and actual parser/publisher. C2 had observed CR at header byte 37; it had not read byte 38. This task did not assume what followed CR.

Changes are confined to:

- `src/quant_research/data/local_csv.py`: explicit LF/CRLF parsing, header-selected newline consistency, original-byte prefix hashing and reported newline convention.
- `src/quant_research/data/local_publication.py`: matching header audit, updated reviewed-parser pin and C3 owner/version metadata, and newline lineage/verification.
- The two corresponding existing synthetic test files.
- This new report.

The parser reads each newline explicitly. A CR is accepted only when the next bounded one-byte read is LF. The header selects LF or CRLF; every authorized Development row must use that same sequence. Bare CR, mixed conventions, malformed headers and unexpected bytes fail. There is no generic CSV parser, newline translation, sorting, filling, dropping or repair.

The original timestamp-before-price checks, six-column schema, fixed calendar, OHLCV checks, source allowlist, raw unbuffered reads, source identity checks and OOS timestamp-only stop remain intact. Research gates, frozen protocols, January grants, canonical serializer and strict dataset manifest contract are unchanged.

The prefix SHA-256 includes the exact accepted header/row bytes and their selected line endings. It excludes the first OOS timestamp/comma. Source bytes are never rewritten. Canonical output remains the existing versioned LF/float64 serialization in a separate artifact.

### Necessary byte-bound adjustment

| Bound | LF | CRLF |
| --- | --- | --- |
| Header bytes | 37 | 38 |
| Accepted row bytes including terminator | 256 | 257 |
| Timestamp / numeric token limits | 25 / 64 | 25 / 64 |
| Total permitted source bytes, including boundary allowance | 44,900,415 | 45,075,808 |

CRLF adds exactly one byte to the header and each of the 175,392 rows: **175,393 extra bytes**. Both representations retain the same 255-byte maximum row content before its terminator. The LF budget stays unchanged; the selected CRLF budget alone receives the adjustment. Each budget is checked before the next byte request. Boundary allowance remains at most 26 bytes.

| Implementation/evidence | SHA-256 |
| --- | --- |
| Updated parser | `e0143547aeae3e36a61fc7d29c58e96549ccfeeb7f87314a0aaf51743a612fa0` |
| Updated publisher | `ad18ce35cb22bae354aa475c026c01600ed638a401ef6276e1c8ce3fa7c56023` |
| Parser synthetic tests | `bcad2a387c0146321c9f612ab55e77e05d6cb1015ee1a9059a5a930973761dad` |
| Publisher synthetic tests | `6ac152ea99c267881e930b7c34735fb63bb1f64c795795c29d534aaa86009a3b` |

## Synthetic acceptance before real access

All required tests passed before the source was opened. Inputs were invented; production-path tests injected invented files through the private I/O seam without relaxing the public source allowlist.

| Check | Result | Runtime |
| --- | --- | --- |
| `.venv/bin/python -B -m pytest tests/data/test_local_csv.py tests/data/test_local_publication.py -q -x` | **110 passed**: 76 parser cases and 34 publisher cases | 212.67 s pytest; 214.127 s subprocess wall |
| Relevant remaining data/publication/grant regressions | **410 passed, 1 deliberately deselected** | 44.90 s pytest; 45.942 s subprocess wall |

The regression invocation used a socket-denial wrapper and:

```python
pytest.main([
    "tests/data",
    "tests/experiments/test_artifacts.py",
    "tests/experiments/test_development_grant.py",
    "--ignore=tests/data/test_local_csv.py",
    "--ignore=tests/data/test_local_publication.py",
    "-q",
    "-k", "not invented_registered_pipeline_and_historical_label",
])
```

The focused suites were not repeated in that regression command. Across both commands, **520 tests passed**. The deselected successful backtest pipeline was not run and is not counted as passed. No full strategy, research or inference suite was invoked. Commands used the existing environment and `PYTHONDONTWRITEBYTECODE=1`; no dependency was installed.

Coverage includes complete LF and CRLF calendars, raw-byte hash preservation, equal canonical values across both representations, bare CR/mixed/malformed newline rejection, malformed headers, exact line/total budgets, missing/duplicate/disordered timestamps, invalid OHLCV, OOS-suffix/read-ahead sentinels, source mutation, non-overwrite behavior and successful independent publication verification. Calendar/OHLCV and source-mutation cases cover both LF and CRLF.

No required test failed.

## One real attempt and actual validation

Only after acceptance, the publisher was invoked once with the tested implementation hashes pinned and socket connections disabled.

Source:

```
/mnt/c/codex-quant/quant-research/data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv
```

The source was opened read-only with the existing no-follow, single-link, raw `FileIO` guard. It was not copied, rewritten or loaded wholesale into pandas. Source identity/metadata before, after and at the current pathname matched exactly.

| Actual result | Value |
| --- | --- |
| Additional real attempts in C3 | **1**; no automatic retry |
| Observed newline | **CRLF**, confirmed by normal bounded header parsing and enforced on every Development row |
| Row count | **175,392** |
| First open | **2020-01-01T00:00:00Z** |
| Last open | **2024-12-31T23:45:00Z** |
| Interval | **[2020-01-01T00:00:00Z, 2025-01-01T00:00:00Z)** |
| Missing / duplicate / disordered candles | **0 / 0 / 0** |
| Exact 15m UTC calendar | **PASS** |
| Finite positive OHLC / high-low relationships | **PASS / PASS** |
| Finite nonnegative volume | **PASS** |
| Source identity before/after/current | **MATCH** |
| Extraction, publication and independent verification | **3,145.289 s** (52 min 25.289 s) |

The real Windows-mounted source was much slower through the fixed one-byte reader than the Linux synthetic fixtures. The tested read path was retained throughout. Progress checks inspected process/descriptor metadata only; they opened no additional source-content reader.

Recorded source identity includes device 67, inode 16044073673266747, size 15,650,903 bytes, one link, mode 33279, mtime_ns 1790773582781333900 and ctime_ns 1791363991361183800. These fields remained unchanged. They identify the observed local file; they do not authenticate its original Binance response.

## Publication, identities and independent verification

Published dataset:

```
.cache/research/task11h_c_local/datasets/hc3_b52845f893f446c4b65617acf91ed6fe/
```

Artifact ID:

```
btc_usdm_15m_local_development_hc3_b52845f893f446c4b65617acf91ed6fe
```

Files:

```
config.json
canonical/ohlcv.csv
canonical/manifest.json
local_source_lineage.json
validation.json
manifest.json
COMPLETED
```

Canonical CSV size: **18,032,931 bytes**. Provisioning timestamp: **2026-10-21T07:58:17.315940+00:00**.

| Identity | SHA-256 |
| --- | --- |
| Consumed original Development prefix, 12,037,173 bytes | `21a6d9b32b6f4adbde628c09e23c1015e355b8b26872a17dfe75fbed83f2b5c7` |
| Canonical CSV / canonical values | `d9fea7c563ba6a1f25bd23ef60c0ec2a9f566de87ff237e19a48bc899d3d2f56` |
| Strict canonical dataset manifest | `66758f3db16df4475e89a51ef48ee62490bc1cf9aedda4f41537eea5c81e800d` |
| Local-source lineage | `8a5ac50ccf9fa93c63410b882691af0dc7f1987fe902f02b9961f9474126a5f2` |
| Validation record | `cee9d639cb496371cfcb61dd3af68ea6107aa962f23bee492e84e0cfa609dfec` |
| Outer publication manifest | `888aeb525e2a74122e23ee18854b4e3e00a4ee65081e229ae25e5a1416302447` |

The prefix digest identifies original consumed CRLF bytes; it is not the canonical payload digest or a whole mixed-file checksum. Canonical serialization expands some numeric representations to float64 `.17g`, explaining why canonical byte size differs from the source prefix.

Before the completion marker, the publisher independently reloaded the new canonical dataset using the existing strict manifest, byte/value hash, calendar and OHLCV validators. After publication, `verify_publication` independently reread the new canonical artifact and compared its results with `validation.json`. `verify_run` checked the complete artifact set, byte counts, checksums and marker-bound outer manifest. All passed. These verification reads concerned the new Development-only output, not the mixed source.

Publication used the existing exclusive, fsynced, atomic no-replace utilities. No failed marker is present. The earlier C2 failed staging record was preserved and was neither resumed nor overwritten.

## OOS boundary evidence

| Actual source-read audit | Value |
| --- | --- |
| Header convention | CRLF |
| Header mismatch | None |
| Source-prefix bytes hashed | **12,037,173** |
| First OOS token checked | **2025-01-01T00:00:00+00:00**, plus its comma only |
| Boundary bytes excluded from prefix hash | **26** |
| Total source bytes consumed / descriptor position | **12,037,199 / 12,037,199** |
| Read requests / maximum request size | **12,037,199 / 1 byte** |
| Source bytes remaining unread | **3,613,704** |

The parser stopped immediately after the boundary comma and closed the source. It never requested that row's OHLCV suffix, scanned later rows or opened a second source-content stream. The synthetic sentinels independently test this exact stopping behavior for both line-ending conventions.

No 2025/2026 price observation was read. The unopened remainder's contents and global ordering are not certified. Raw unbuffered reads prevent application read-ahead; this is not a kernel-prefetch or hostile-Python security guarantee.

## Provenance, preservation and research restrictions

The source remains an unauthenticated historical Binance USD-M API-derived local CSV. The original response receipt is not independently authenticated; lineage explicitly records that limitation. These local-prefix/canonical hashes are not Task 11F Binance Vision ZIP qualification. Source data was not repaired or replaced, and no network download occurred.

All eight frozen Task 7 fingerprints match the authoritative [fingerprint manifest](task7b2a_fingerprints.json) before and after the attempt. Task 11D, January grants and Task 11G's default-deny gate are unchanged.

Of 160 pre-existing source/test/script/configuration/documentation/root files, only the four authorized parser/publisher/test files changed. The other **156 remain byte-identical**. Older reports, including the C2 failure report, remain unchanged.

All **2,984 pre-existing data/cache files**, including the old C2 failure record, retain the same metadata fingerprint:

```
4d2de6b5d68162c4ced15c531fe1bd5ccc658d1045f791656b04cc221bb40a1b
```

The comparison excludes only this newly reserved C3 run directory and covers mode/type, size, modification/change times, device/inode and link count. Access time is excluded. Protected price bodies were not reopened or hashed for preservation checks.

The Task 11F price-free inventory remains `927fd16142b18780021f6831ef49970f046a14848bf0b73d7a1e88e1316bae04`. January artifacts, Task 11G artifacts, previous outputs and frozen research files were not overwritten.

`ACTIVE_REGISTRATION` remains `None`; no historical research admission or registration was activated. The exact transient policy used to verify the new canonical artifact is publication validation only and is not a research grant. The January engineering grant was not expanded.

No Alpha, IC, quintile return, inference, optimization, strategy, backtest, Sharpe or PnL calculation was executed. No dependency installation or Git-history modification occurred. Both OOS price periods remain closed.

The dataset is ready for an independent registration review only. Neither publication success nor this report authorizes historical research execution. No Task 11I work has begun.

READY FOR INDEPENDENT HISTORICAL RESEARCH REGISTRATION REVIEW

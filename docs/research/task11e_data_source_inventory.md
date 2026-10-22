# Task 11E - Development data source inventory

Date: 2026-10-16 (Asia/Taipei). Repository: /home/kerry/projects/quant-research.

## Decision

**Overall: BLOCKED for provisioning, registration and historical research.**

A plausible source path is identified: the 60 Binance USD-M BTCUSDT 15m monthly objects for January 2020 through December 2024. All 60 ZIP URLs and their 60 checksum-sidecar URLs returned HTTP 200 to bounded **HEAD-only** requests. This establishes endpoint metadata availability at the inspection time, not verified contents, checksums, completeness, source approval or execution authority.

The Linux data inventory contains only the January 2020 canonical dataset and its manifest. That dataset is documented and independently registered for the old January engineering smoke, not the five-year descriptive study. No complete five-year Development-only dataset with separate study authorization was found in the inspected metadata/config/registration scope. This is not a claim that no such dataset exists anywhere.

[Task 11D](task11d_development_readiness.md) remains the frozen protocol and readiness contract. Its suggested implementation task was a proposal; the owner's actual Task 11E instruction authorizes metadata/source inspection and this inventory report only. No production implementation is performed.

## Scope and inspection method

Fixed future dataset: Binance USD-M BTCUSDT perpetual, original 15m OHLCV, **[2020-01-01T00:00:00Z,2025-01-01T00:00:00Z)**. Calendar requirements remain 175,392 base candles, 10,962 completed 4H candles and 10,908 primary common pairs. These are expectations, not observed coverage.

Restricted study mode task11d_4h_momentum_descriptive_v1 retains N=[3,6,12,18,42], H_4H=[1,2,3,6,12], H_base=[16,32,48,96,192] and all 25 cells in fixed N-major order. No prior-period warmup or postperiod label extension. Future outputs are descriptive correlations, quintile means/medians/spreads, annual/directional/drift/dependence tables and sample audits. Bootstrap/intervals, p-values/significance, optimization/selection, Strategy/Account/backtest execution and Sharpe/net-profit claims remain prohibited.

Inspection performed:

- Read Task 11D in full; inspected the actual downloader, storage, access/manifest parser, January provisioner/registration, current acceptance configs and synthetic momentum admission restrictions. Repository documentation was used only as evidence of source/provenance and scope.
- Used directory listings and lstat for Linux data/, the January source-cache directory, shallow .cache/ entries and the two exact documented Windows legacy CSV paths. No market-data file was opened, hashed, parsed, sampled, copied or extracted.
- Read only two explicitly identified local metadata JSONs: the January manifest and source_metadata.json, using regular single-link no-follow reads capped at 64 KiB. Their declarations are distinguished below from freshly validated observations. Neither the adjacent CSV/ZIP nor the .CHECKSUM body was opened.
- Sent 120 HEAD requests to the exact 60 candidate ZIPs and 60 checksum URLs, with four workers, five-second socket-operation timeout, no retries or redirects, maximum 8,192-byte header line and 64 header lines. No response-body read or GET/range request occurred. Requests completed in 3.601 seconds; snapshot time **2026-10-16T07:45:38.801862+00:00**.
- No source acquisition, market API request, historical experiment, synthetic experiment, pytest run, grant invocation/activation, dependency installation or Git mutation occurred. Only this report is written.

Filesystem snapshot time: **2026-10-16T07:43:43.181371+00:00**. Listings did not follow final symlinks; all listed dataset/source files below were regular single-link files. No broad home-directory or Windows data-tree search occurred.

## Existing metadata-only evidence

Paths below are relative to the Linux repository unless absolute. Sizes and times are filesystem metadata, never row-count or completeness evidence.

| Path | Observed metadata | Interpretation |
| --- | --- | --- |
| data/ | Directory containing the Development/January subtree only in the bounded traversal | No other Linux input artifact found in that tree |
| data/development/BTCUSDT/15m/20200101_20200201/ohlcv.csv | Regular; 311,403 bytes; mode 0444; mtime 2026-10-14T10:03:36.871975Z | January candidate file exists; contents not opened/revalidated |
| Same directory: manifest.json | Regular metadata; 1,927 bytes; mode 0444 | Metadata read, declarations summarized below |
| .cache/task10g_b_provisioning/BTCUSDT-15m-2020-01.zip | Regular; 139,485 bytes; mode 0444; mtime 2026-10-14T10:03:36.843975Z | Retained source object exists; archive/member contents and digest not inspected |
| Same cache: BTCUSDT-15m-2020-01.zip.CHECKSUM | Regular; 90 bytes; mode 0444 | Existence/size only; sidecar body not read |
| Same cache: source_metadata.json | Regular metadata; 2,749 bytes; mode 0444 | Recorded acquisition provenance read; no new acquisition |
| data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv and BTCUSDT_1h.csv | Absent in Linux | Legacy downloader destinations are not available as Linux inputs |
| data/development/BTCUSDT/15m/20200101_20250101 | Absent | This exact suggested full-period location is absent; names alone do not define all possible locations |
| /mnt/c/codex-quant/quant-research/data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv | Regular; 15,650,903 bytes; mtime 2026-09-30T13:06:22.781334Z | Legacy Windows file only; no contents or hash read; excluded source |
| Same Windows directory: BTCUSDT_1h.csv | Regular; 3,945,552 bytes; mtime 2026-09-30T13:06:48.206488Z | Wrong frequency for required original input and no study authorization; excluded |

The Linux data traversal was depth-bounded to seven and completed the existing subtree without reaching a directory cutoff; a 350-entry safety cap was not reached. It found the two January files only. The source-cache listing found its January ZIP, sidecar and receipt only. No local 60-month source collection or full-period canonical manifest was identified in these locations.

Shallow cache metadata also identifies .cache/experiments, reporting, research, task10h_install, task7b2b_development, task8a_postmortem, task8b_review and task9a_preregistration. Their historical tables/ledgers/result payloads were not opened. Saved outputs, rendered reports, test fixtures and synthetic research artifacts are not alternate canonical market inputs.

### What the January metadata documents

The manifest declares artifact_id=btc_usdm_15m_jan2020_development_v1, market=binance_usdm_perpetual, instrument=BTCUSDT, base_minutes=15 and exactly **[2020-01-01,2020-02-01)**. It declares 2,976 rows, first open January 1 00:00, last open January 31 23:45 UTC, canonical-ohlcv-v1 serialization, UTC bar-open/available_at=open+interval and true quality attestations. These are existing declarations and prior validation evidence, not validation performed by this inventory.

The receipt records acquisition at 2026-10-14T10:03:36.847962+00:00; one BTCUSDT-15m-2020-01.csv member, declared 334,510 uncompressed bytes, a 139,485-byte ZIP and the twelve-field millisecond USD-M schema. Its historical response metadata names the exact monthly URL and sidecar. The January ZIP HEAD metadata now reports the same length, Last-Modified and opaque ETag as that receipt; matching metadata is not a new SHA-256/content verification.

| Documented identity | Existing SHA-256 value | Status of this task's evidence |
| --- | --- | --- |
| January upstream ZIP | 604e91a9db89202e87f10b610cf11d805a2a7915e28a07c53fc7d3921e384480 | Recorded in receipt/manifest/provisioner; no ZIP/sidecar body read or fresh hash |
| January canonical content and canonical values | 02ca4f15e6b81d41dbf8823a854e5ed4f34f282712121771cdf2f6a9292ab255 | Declared in manifest and pinned by application; no CSV read/hash |
| January manifest | ca80475e35887ef922af015ea1c57f33fe4e3f50882d28f8a0947a9eda208a76 | Expected application registration value, not a freshly calculated metadata hash |
| January canonical experiment config | ba3d5384cd4f66476e3e707932facb49b525ea875909ee4f1ba950d2422c1915 | Existing smoke registration only |
| January owner request | 7c4e338ede6638bfc6f88b971c4c8e33ed3e6201386fbbf9eabdd1d769f8f059 | Existing Task 10G-B scope reference; no authority for a new study |

The old approval binds a January SMA96/SignStrategy engineering experiment, including its particular config/root/manifest/content identities. No code or instruction inspected registers this five-year descriptive study. Reusing January as one source component of a new canonical dataset would need explicit source/provisioning/lineage approval; extending the old grant is not permitted.

## Candidate source inventory

The candidate is the same month-specific distribution named by the existing [January provisioner](../../scripts/provision_task10g_b.py) and Task 11D:

    https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/15m/
      BTCUSDT-15m-YYYY-MM.zip
      BTCUSDT-15m-YYYY-MM.zip.CHECKSUM

Use exactly YYYY in {2020,2021,2022,2023,2024} and MM in {01,...,12}. Expected sole CSV member is BTCUSDT-15m-YYYY-MM.csv. Each intended month is [month_start,next_month_start); the final requested month is December 2024. No 2019/2025/2026 object, spot/COIN-M/mark/index/continuous-contract substitution or broad listing is included.

HEAD results: 60/60 ZIP and 60/60 sidecar responses were 200 without redirects. Each sidecar declares 90 bytes (5,400 bytes summed); ZIP declarations sum to **8,565,164 bytes**, range 129,016-154,209 bytes. All responses reported binary/octet-stream and byte-range support; none supplied x-amz-version-id. These are server-declared metadata, not downloaded byte counts. No checksum values were obtained from current sidecars.

The complete ZIP-header snapshot follows. All corresponding sidecar HEAD responses were 200 with declared length 90; URLs are fixed by the naming set above. ETags are opaque metadata and are **not** SHA-256, owner approval or guaranteed immutable version identities.

| Month | Declared ZIP bytes | Last-Modified UTC | ZIP ETag (opaque) |
| --- | --- | --- | --- |
| 2020-01 | 139485 | 2021-06-14T06:12:38Z | "c7635a6139d8c6736a5f9df850b9ef85" |
| 2020-02 | 131623 | 2021-06-14T05:03:43Z | "a2d2fe0ee9990a3a2c1ec6ee15000e6d" |
| 2020-03 | 143581 | 2021-06-28T06:11:19Z | "25cc0bb32d185941a6eec22cd2f83111" |
| 2020-04 | 138390 | 2021-06-28T07:00:17Z | "39d1c57829e4cdfd2b577225c8c53f1e" |
| 2020-05 | 144024 | 2021-06-28T08:40:18Z | "15cb48c11589a06403594109a543a6d4" |
| 2020-06 | 135897 | 2021-06-28T10:10:01Z | "d46606ef59ba375228a37223f979b7ae" |
| 2020-07 | 138871 | 2021-06-28T11:24:37Z | "ad4d70fddc0c7e73efade3883bf6385d" |
| 2020-08 | 142759 | 2021-06-28T12:46:42Z | "cc64216df4a300f3e01b476993b266b8" |
| 2020-09 | 138064 | 2021-06-28T16:21:02Z | "6b64b2481dd1e551f7ea400a379942e0" |
| 2020-10 | 142405 | 2021-06-28T18:26:43Z | "fffaad8a99d33424df99fcfec9ac78c7" |
| 2020-11 | 142846 | 2021-06-28T21:15:36Z | "84fd1f549dc78c570bf44627ec15bc72" |
| 2020-12 | 147987 | 2021-06-28T23:47:08Z | "c9c1dc4dfd06bd44144dfb0ce865c081" |
| 2021-01 | 152367 | 2021-06-29T02:46:08Z | "854041628eb147db470efb64a6517175" |
| 2021-02 | 137417 | 2021-03-02T20:46:34Z | "1977eb8061699e0db8e3468e078b7979" |
| 2021-03 | 152137 | 2021-06-09T14:52:28Z | "91d1b02e7e3a0c01c5515bf111a6dd69" |
| 2021-04 | 146457 | 2021-06-09T11:16:01Z | "bf5314d0a06494f6a6fe2fbf21825d74" |
| 2021-05 | 154209 | 2021-06-17T19:50:21Z | "2a8e0cfab9a37d827c7f683410028e4e" |
| 2021-06 | 148508 | 2021-09-12T08:27:56Z | "76fed8ffe58fe81284b1f1dafd0d67ef" |
| 2021-07 | 151061 | 2021-08-01T20:58:59Z | "61e3354752664b9226cc38acbb90f76b" |
| 2021-08 | 151593 | 2021-09-02T15:34:32Z | "9a7c4064e8615ef4e415ee602ba97e8c" |
| 2021-09 | 146664 | 2021-10-01T14:11:37Z | "6e2c4776035a9702b7a8ca8518c0cfda" |
| 2021-10 | 151726 | 2021-11-01T14:57:28Z | "52e112171da98d8c3b2f1e47c504067d" |
| 2021-11 | 146206 | 2021-12-01T11:49:51Z | "0afdf2dd5c0a27c59c188166d2006a36" |
| 2021-12 | 151429 | 2022-01-07T16:18:06Z | "d4ee81b2ea928caf0bdbd5d93d9e57f6" |
| 2022-01 | 151020 | 2023-12-18T13:44:21Z | "a749208aa4236c0033419a7d49e3b375" |
| 2022-02 | 135101 | 2024-01-08T12:14:15Z | "86e08157587d8589bca16234abf5778f" |
| 2022-03 | 146333 | 2024-01-08T13:32:59Z | "9b7c34c630699854e6c707b1fbff7015" |
| 2022-04 | 140454 | 2024-01-08T14:17:05Z | "a61ba3ba0f1c6fb0bc354a571d9e2319" |
| 2022-05 | 146513 | 2024-08-20T18:09:41Z | "316624cd9742202044f4d5ab48630e9e" |
| 2022-06 | 141973 | 2023-12-20T14:51:49Z | "f51ce0cc0263338843eb15ea3f3b8a31" |
| 2022-07 | 145550 | 2023-09-21T06:14:00Z | "cb0d9ccc48851eb06afa8fc37ed09de3" |
| 2022-08 | 143927 | 2023-06-12T11:48:58Z | "0e5c8a1d9b8d6cfd72fe7e33a81b69fb" |
| 2022-09 | 139666 | 2022-10-26T14:11:26Z | "3e750c7eeb53d4dbca468d87ba783c43" |
| 2022-10 | 141497 | 2022-11-17T18:57:20Z | "0f87c144ce062cf6cffa442e00c5fc70" |
| 2022-11 | 137846 | 2022-12-25T20:57:03Z | "9b64df9de252eabd36d9bd329a741abb" |
| 2022-12 | 137311 | 2023-01-17T18:31:33Z | "56f60993772641cd05d58375f19f4c18" |
| 2023-01 | 140488 | 2023-02-17T16:28:52Z | "94bf473eaa2cbeb36102c4168a8c4b9f" |
| 2023-02 | 129016 | 2023-09-19T08:44:05Z | "4d741ccaf2a4e93ac99b16cfab294d37" |
| 2023-03 | 144941 | 2023-04-22T17:53:45Z | "9e744a6a304d9dd55667c9a7577ffab7" |
| 2023-04 | 138552 | 2023-08-07T08:15:56Z | "7c71a50fb8c70be7ee37dd467f27d1e1" |
| 2023-05 | 142660 | 2024-01-08T08:00:39Z | "4852d919b0404410409423aaca78135c" |
| 2023-06 | 138330 | 2023-07-02T16:46:25Z | "06b4794f0a63453de2df3cfd171f66cd" |
| 2023-07 | 140229 | 2024-01-08T07:28:22Z | "577733f96590a37527124b133811cc9a" |
| 2023-08 | 138936 | 2024-01-08T07:47:41Z | "612dd8a3c939ce7ecdac1976fbb4908a" |
| 2023-09 | 134048 | 2024-01-08T08:19:57Z | "c6a408e4ba49a4f5eb6ae8a7a97955eb" |
| 2023-10 | 140804 | 2024-01-08T08:25:28Z | "731c7fa6a9c8484a579cc1e66897e25c" |
| 2023-11 | 136797 | 2024-01-08T08:33:32Z | "c657d72e37679dd0b82b9a276a38d037" |
| 2023-12 | 143554 | 2024-01-08T08:41:51Z | "d3b1bc27e970f8a4b8472920aee58cc1" |
| 2024-01 | 145000 | 2024-02-18T13:55:42Z | "ccfdba28aa6dedf08ca64238b57936d8" |
| 2024-02 | 135641 | 2024-03-17T15:30:57Z | "f3c45cda0f92986588231f0430228607" |
| 2024-03 | 147580 | 2024-04-17T19:24:58Z | "00386a09391495fa783cac631f2ead21" |
| 2024-04 | 141412 | 2024-05-17T14:15:15Z | "e61fbd03e03f9321d14fb855d5672be8" |
| 2024-05 | 144408 | 2024-06-17T13:42:53Z | "a7dcbddc7ffdda40aa0e98d68e2be4ad" |
| 2024-06 | 137470 | 2024-07-17T14:15:02Z | "559845b4747a64b162486888825d2b3d" |
| 2024-07 | 145340 | 2024-08-17T13:29:19Z | "36720b1ad7645ce13d1f5df72c735bde" |
| 2024-08 | 145551 | 2024-09-17T13:56:10Z | "e58732659345308e89aaa39f2c60716f" |
| 2024-09 | 139696 | 2024-10-17T15:47:40Z | "fe3ddba50553868b6fc59382922aeb4f" |
| 2024-10 | 143532 | 2024-11-21T21:56:40Z | "46822864bf463a029e81407595aa9555" |
| 2024-11 | 141946 | 2024-12-17T13:51:49Z | "892ba82e712e8b7db99acf79cc160671" |
| 2024-12 | 146336 | 2025-01-17T13:29:11Z | "7514fc01eb56a572cf221a180a21c452" |

A Last-Modified date in 2025 or later would describe object publication/revision metadata, not permission to read 2025 candles. The requested objects remain the 2020-2024 monthly name set. Names, MIME types, ETags, dates and sizes cannot establish actual member timestamps or completeness. Availability may change after this snapshot; changed source metadata/digests require review rather than automatic acceptance.

Missing for the full set: approved current SHA-256 values and sidecar identities; member/directory/CRC/expansion metadata; explicit per-version header, twelve-field schema and timestamp/quantity-unit attestations; validated exact monthly calendars; source-revision/documentation pinning; and owner acceptance of the complete inventory. No unknown checksum or source-byte identity is invented. January's documented SHA-256 does not populate the other 59 months or certify that its current remote bytes are unchanged.

### Mechanisms that must not be used

[download_btc_dataset.py](../../scripts/download_btc_dataset.py) requests **[2020-01-01,2026-07-01)**, both 15m and 1h, without Development/OOS splitting. It is unsuitable for this task even if corresponding legacy files already exist. Do not run it, hash/read/filter those mixed-scope files or copy them into Linux.

The generic [downloader](../../src/quant_research/data/downloader.py) sorts and deduplicates received rows and can return incomplete ranges. The generic [storage](../../src/quant_research/data/storage.py) loader reads whole CSVs and its writer replaces destinations. Neither provides the strict approved-source, no-repair, exact-calendar, no-overwrite admission needed here. Changing parameters or invoking these directly would not create an independent grant.

The old January provisioner is safer but hard-coded to one ZIP, one checksum, fixed member/byte/range assumptions and one month's schema. Preserve it unchanged; do not assume its reserved-field/header rules are universal. The [current momentum config](../../src/quant_research/experiments/momentum_config.py), [runner](../../src/quant_research/experiments/momentum_runner.py) and [study builder](../../src/quant_research/research/momentum_study.py) reject historical input independently. Setting inference.enabled=False is not a historical access path.

## Smallest safe provisioning proposal - not executed

Retain Task 11D's finite monthly-object approach; no general ingestion platform is needed.

1. Complete metadata/source qualification before data acquisition: obtain separately authorized checksum-sidecar bodies, pin each exact filename/SHA-256 and sidecar identity, and review per-version schema/units and finite request/member/expansion bounds. Any required directory-range read that could include compressed member bytes needs explicit data-read approval; a ZIP-tail GET is not metadata-only.
2. Under separate synthetic implementation approval, implement a narrow allowlisted 60-month provisioner/parser and a dedicated descriptive research admission path. Reuse pure validation/canonical serialization/no-follow/immutable publication primitives. Test fake HTTP/ZIP/manifest and full-sized invented calendars. No real registration or market body read is enabled by those tests.
3. Obtain actual bounded provisioning approval for the frozen source versions, exact Development interval, approved byte/expansion limits and new non-overwriting source/canonical destinations. HEAD lengths are useful inputs to bounds, not substitutes for approved digests. Unknown mandatory identity or bound means stop.
4. Acquire only approved month ZIPs/sidecars; verify SHA-256 before decompression and approved member set/metadata/compression/CRC/expansion limits before accepting prices. No redirects, oversized content, mixed archives, extract-all, nested archives or alternate-source fallback.
5. Validate timestamp tokens against each exact UTC 15m calendar before requesting/parsing numeric suffixes; verify close-time and reviewed source fields/units, positive finite OHLC/relationships and nonnegative volume. Reject duplicates/gaps/unordered/extra rows, partial months or schema changes without sort/skip/fill/repair.
6. Preserve raw objects; publish separately serialized canonical data, compact source inventory and strict v1 manifest under new immutable paths, with final seal only after all validation. Validate 175,392 base rows and complete 4H support; no Alpha/target/descriptive calculation during provisioning. A failed stage stays unregistered.
7. Seek independent registration review, then separate historical descriptive execution approval. Neither source existence, successful provisioning nor a manifest permission string authorizes execution.

The manifest must match the exact existing v1 schema in [data/access.py](../../src/quant_research/data/access.py): instrument/market/base identity; precise bounds/first/last opens/count; canonical columns/path/byte count; content and canonical-value SHA-256; canonical-ohlcv-v1 and UTC/completion semantics; Development attestation and backed quality flags; upstream reference and method/version/time/owner approval. Keep metadata <=64 KiB; compact source inventory or a separately pinned metadata sidecar must bind all 60 source versions. The generic loader does not automatically verify a referenced inventory sidecar.

Provider source headers must be explicitly reviewed, not inferred from January or spot conventions. Required canonical units remain UTC bar-open time, USDT/BTC OHLC and BTC base volume; original millisecond open/close and per-version header/extra-field contracts require attestation. First/last expected base opens are 2020-01-01 00:00 and 2024-12-31 23:45 UTC. Period-end close at 2025-01-01 is allowed; an open there is not. No preperiod warmup or next-period label support may be acquired.

## Independent application gate and missing permissions

Preserve [experiments/development.py](../../src/quant_research/experiments/development.py), its January constants and the old acceptance config unchanged. A new small application-owned registration must independently pin the restricted study/protocol/config/code identity, exact DatasetSpec/artifact ID, canonical project/data/output roots and paths, manifest/content/value/source-inventory hashes and separate owner provisioning/registration/execution references.

Config is a request, never authority: no self-grant boolean, arbitrary root/loader, trust-any-manifest digest, inference switch or OOS override. Check owner execution permission and exact request/registration identity **before market or unregistered metadata opens**. Then verify only pinned bounded metadata; only afterwards admit the dedicated canonical artifact via the existing strict loader. Missing/changed metadata fails before price opening. Integrity errors in an already admitted file may require reading it to detect; do not promise every corruption is detectable before open.

Required future synthetic denial evidence includes absent grants, January-grant reuse, wrong scope/root/spec/config/protocol/digest, preperiod or OOS support, symlinks/special files/traversal, mixed/archive/cache/Windows fallback, prohibited inference/trading calls, incomplete calendars and failed-publication behavior. The new gate remains unimplemented; prior Task 11B tests do not certify it.

### Exact next approval required

**Recommended next bounded task: checksum-source qualification only**, explicitly authorized as a limited metadata-body download exception to this task's no-download scope:

> Authorize at most 60 GET requests, one to each BTCUSDT-15m-YYYY-MM.zip.CHECKSUM URL in the fixed 2020-2024 monthly set above, with no redirects/retries and a five-second socket timeout. Read at most 1,024 bytes plus one oversize-detection byte per response; accept only a strict SHA-256 and its exact expected filename, consistent with the declared sidecar identity/length. Record a new immutable metadata inventory and review any header/version change. Do not GET or range-read ZIP/CSV/member bodies, use market APIs, provision data, register a dataset, run research or access either OOS period.

This is a proposed future approval text, not a permission request being executed now. The current HEAD-only metadata authority has been used and is not being requested again. Actual current sidecar checksum values are missing because their bodies were not downloaded. If source qualification requires member bytes beyond sidecars, stop for distinct approval.

Separate additional approvals remain necessary for synthetic production implementation, actual source-body acquisition/provisioning, binding real dataset identities in application registration, and historical descriptive execution. An owner may explicitly authorize several specified stages later; permission for one never implicitly grants another. No real data grant should be activated while required identities are unknown.

## Readiness and stop

| Requirement | Status | Reason |
| --- | --- | --- |
| Frozen descriptive-only protocol and calendar | READY | Task 11D, unchanged |
| Local source/path inventory and documented January scope | READY | Filesystem metadata, known metadata JSONs and source/config inspected |
| Remote candidate endpoint metadata availability | READY | 120/120 HEAD 200; no content/completeness implication |
| Full-period source content identities and accepted provenance | BLOCKED | Current checksum/member/schema qualifications and owner source acceptance missing |
| Complete separately approved Development-only dataset | BLOCKED | Only January documented/registered; full-period completeness/identity not established |
| Safe full-period provisioner and its synthetic verification | BLOCKED | Existing code is January-only or unsuitable generic downloader |
| Provisioning/data registration/historical execution permission | BLOCKED | Requires separate explicit owner approvals; none supplied here |
| Dedicated descriptive application gate | BLOCKED | Design exists; implementation/independent registration/denial evidence missing |
| Formal statistical inference | BLOCKED | Task 11C blockers remain; inference prohibited in restricted mode |
| Preservation of January permission and exclusion of OOS | READY | No grants changed or observations accessed |

Stop on missing approval, changed/unknown source identity or bounds, unapproved redirects/schema/members, possible mixed/OOS content, malformed/incomplete calendar, integrity/path/permission failure or any need to modify old grants/frozen evidence. No fallback to the Windows archive, existing ledgers or inferred candles is acceptable.

Validation [2025-01-01,2026-01-01) and Final [2026-01-01,2026-07-01) remain CLOSED. A legacy file's existence or a checksum's availability does not weaken that boundary.

## Preservation and verification

All eight frozen Task 7 fingerprints match the unchanged [manifest](task7b2a_fingerprints.json) before and after this report. All 143 pre-existing source/test/script/config/document/project file hashes captured at entry remain unchanged. Source/document hashes are separate from the forbidden market-data hashes; no CSV, ZIP, market member or historical result payload was hashed.

Final verification checks the report's local links, unchanged source/grant fingerprints and unchanged recorded filesystem metadata (type/size/mode/UTC mtime/device/link count) for the inventoried paths. Existing market artifacts were not opened to prove preservation. Metadata JSON inspection does not establish current price-file integrity; permission bits are advisory, not WORM storage.

Only docs/research/task11e_data_source_inventory.md is created. No production code, existing artifact, data file, access grant or OOS state is modified. No tests or experiments are run.

**STOP after this report. Data provisioning, registration and historical execution remain BLOCKED.**

# Task10B - Data access, availability and OOS design

Design only. No data loaded, copied, downloaded or provisioned. Task10A found no Linux data/ directory. Missing input is a real gate, not a reason to fall back to the original mixed-period CSV.

## 1. Access policy is separate from experiment configuration

Only two execution modes are proposed for Tasks10C-10G:
- synthetic: a named deterministic in-memory fixture, no historical file/network access.
- development: an explicitly approved immutable Development-only artifact and bounded request contained in [2020-01-01T00:00:00Z,2025-01-01T00:00:00Z).

The application supplies DataAccessPolicy; a JSON experiment cannot grant itself permissions. Reject Validation/Final/custom overlapping requests before opening any market file, including out-of-period warmup/target support. Do not route through unlock_final_oos or permit a confirm=True escape in the new entry point. Existing period APIs remain untouched but are not imported into a strategy or exposed as config switches.

Development is a label for all permitted subperiods, not permission to consume every available file. Require matching instrument,market,15m frequency,requested exact boundaries and approved manifest. Synthetic mode cannot switch to files because a fixture is missing. The runner must fail closed rather than download, find a Windows alternative, infer missing prices from ledgers or use cached research outcomes.

2025 was previously examined for raw momentum and is not a wholly untouched broader-program holdout. Neither2025 nor2026 is usable in this engineering project. Future OOS support would need a separate protocol and authorization, not a broader enum added silently.

## 2. Approved artifact and request

Proposed future location for the fixed smoke input:
data/development/BTCUSDT/15m/20200101_20200201/ohlcv.csv
with adjacent manifest.json.

The smoke request is the earliest complete Development calendar month, [2020-01-01,2020-02-01) UTC. This31-day interval is selected mechanically for an engineering smoke, not by returns. Expected2976 base bars is calendar arithmetic, not an observed data result. A full2020-2024 replay is unnecessary for engineering acceptance. Future broader Development experiments supply different approved artifacts/specs and are not automatically executed.

Manifest fields: schema_version,artifact_id,instrument,market,base_minutes,period_start/end,first_open,last_open,row_count,canonical_columns,byte_count,content_sha256,canonical_values_sha256,serialization_version,UTC convention,completion semantics,upstream reference,provisioning method/version/time,permitted-period attestation,quality checks and provisioning approval reference. Manifest identity is approved independently in policy; config cannot replace the expected digest. Do not create this manifest now or invent missing upstream digests.

Lineage may identify an upstream mixed archive by catalog reference, but the new loader must never open or hash that archive. Any extraction from the original archive belongs to a separately reviewed provisioning operation with its own bounded-read audit. Do not copy the full historical CSV. If the allowed subset cannot be safely supplied, Task10G historical smoke remains blocked.

## 3. Loader sequence

1. Parse/validate config and policy, reject mode/period/instrument/frequency mismatches before file IO. Resolve relative paths beneath the approved data root; reject absolute overrides,path traversal,symlink escape and special files. Only approved artifact ID/manifest pair is eligible. No user-supplied arbitrary Python loader.
2. Read approved metadata, verify its identity and schema/boundaries/count/size. Open the one canonical regular file using the approved handle/path; do not follow changing symlinks. Check file identity/size before and after read to detect mutation. These are local single-user safeguards, not a hardened hostile-filesystem security boundary.
3. Enforce exact timestamp-first header. Parse the expected UTC timestamp token before requesting that row's OHLCV suffix. Every timestamp must equal the next expected grid timestamp. Unexpected/duplicate/missing/out-of-range timestamps fail before numeric price parsing; never skip them or silently sort.
4. Read only the expected artifact row count with fixed permitted boundaries. Reject additional payload; do not parse trailing data as another price row. The artifact must be Development-only before acceptance. No pre-period warmup or next-period tail.
5. Validate permitted rows using existing validate_ohlcv plus finite OHLCV,strictly positive OHLC,nonnegative volume,grid alignment,exact calendar and completed-bar semantics. Verify approved byte/canonical identities for this dedicated artifact only. Hashing a known-approved Development-only artifact is different from hashing the original mixed file. A mismatch cannot be accepted by updating the manifest.
6. Return ValidatedBars and read/quality lineage; no mutable on-disk normalization or data repair.

Scope of guarantee: deny unauthorized artifacts before opening; prevent out-of-range numeric market parsing in adversarial synthetic tests. A text/file system may buffer physical bytes and a malformed permitted artifact can expose a timestamp token before rejection. This is not a claim that arbitrary hostile inputs or kernel prefetch can never expose bytes. A verified Development-only file and separate policy are essential; the generic full-file load_ohlcv API is deliberately not used for mixed-period access.

## 4. Quality and alignment rules

Reject gaps,duplicates,nonmonotonic/naive/non-UTC timestamps,extra/missing columns,NaNs/infinities,nonpositive prices,negative volume or violated high/low bounds. No automatic deduplication,sorting,interpolation,forward-fill,bar fabrication or stale-cache substitution. Zero volume is allowed. Prices are not assumed tradable solely because the schema is valid.

Data source timestamps denote opens, not completion. Available_at=open+duration for these historical candles; provider completion attestation and fixed ended period are required. Do not use the current wall clock to make outcomes depend on execution date. For synthetic streaming-style tests as_of is explicit.

Each stage retains instrument,period and source identity. Window warmup is inside the requested artifact only. Missing alpha during deterministic warmup is expected; invalid data is not converted into a missing signal to continue a backtest.

## 5. Resampling completed bars

Supported signal durations are positive15m multiples dividing1440, anchored at UTC midnight. Preserve the15m execution grid. For coarse interval [T,T+D):
- open=first constituent open;
- high=max(high),low=min(low);
- close=last constituent close;
- volume=sum(volume);
- timestamp=T,available_at=T+D.

Require exactly D/15 consecutive constituent bars. A partial leading/trailing aggregate is not emitted until complete; record why it is unavailable. An internal missing constituent is a data-quality failure, not an aggregation to fewer bars. Closed='left',label='left',origin='start_day' behavior must be specified explicitly rather than relying on pandas defaults. Never ffill a coarse close into earlier timestamps. A coarse signal arrives only at its close; the runner may reuse its last valid value later according to strategy scheduling, which is distinct from constructing bars.

Examples:00:00,00:15,00:30,00:45 bars form the00:00 hourly candle available01:00. At00:45 it is not yet complete. A signal at01:00 can be used at the base open01:00 after close-event processing, not at00:00. Prefix and future-price mutation tests must preserve earlier outputs. A 1h signal may rebalance every15m; a15m signal may rebalance hourly; neither changes fill frequency support beyond the base grid.

## 6. Period, target and research boundaries

NextOpenCloseTarget(H) operates on base bars; eligible entry=a,exit=a+H*15m. Both entry candle and final target candle must reside inside the permitted artifact. A final candle's close at period_end is allowed because its open is still in-period; reading a candle opening at period_end is not.

All unsupported target tails are marked unavailable and counted, never fetched. Research evaluation joins by signal identity/availability; future labels live only in the research branch. Annual diagnostics retain documented signal-year semantics and disclose internal-year crossings. Optional regimes are registered calendar intervals, not labels derived from future returns. Backtest holdings are computed from strategy intents, never from label signs.

## 7. Provisioning and preservation gates

Task10C tests this loader with invented CSVs/sentinel streams only. Task10F must fail its Development preflight while input is absent. Before Task10G's historical smoke, obtain separate explicit authorization and a reviewed source/provisioning plan, then validate the dedicated approved subset. Task10B does not authorize market downloads, full-CSV copies or historical execution.

Keep the Windows repository,legacy data,Task7 manifests and all saved outputs intact. Write new transforms/artifacts into new paths only. No package/security/Git changes are necessary for design. Source and existing frozen hashes are reverified in implementation gates; no legacy fingerprint is regenerated to bless a new implementation.

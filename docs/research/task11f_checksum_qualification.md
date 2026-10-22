# Task 11F - Binance checksum source qualification

Date: 2026-10-16 (Asia/Taipei). Repository: /home/kerry/projects/quant-research.

## Decision

**Checksum-source qualification COMPLETE: 60/60 verified checksum declarations.**

Exactly one GET was issued for each authorized January 2020-December 2024 checksum-sidecar URL. Every response was HTTP 200 and contained one valid declaration for its exact expected ZIP filename. No missing, duplicate, unexpected, oversized or malformed source was accepted. The 60 declarations are distinct.

**ZIP acquisition, archive/member/candle validation, data provisioning, application registration and historical execution remain BLOCKED pending their separate prerequisites and owner authorization.** A verified checksum declaration is not a verified archive, complete market dataset or historical access grant.

Read [Task 11E](task11e_data_source_inventory.md) and applied its finite-source restrictions. The present owner instruction authorizes checksum bodies only; no ZIP/CSV body, member, market endpoint, Windows dataset, Alpha, target, bootstrap or backtest was accessed/executed. No production source or old grant was changed.

## Published immutable metadata

Inventory:

[checksum_inventory.json](../../.cache/research/task11f_checksums/20261016T094628_fd79160ec35d4c9baeafa277887c9224/checksum_inventory.json)

Sealed bundle directory:

    /home/kerry/projects/quant-research/.cache/research/task11f_checksums/20261016T094628_fd79160ec35d4c9baeafa277887c9224

| Publication | SHA-256 |
| --- | --- |
| checksum_inventory.json | 927fd16142b18780021f6831ef49970f046a14848bf0b73d7a1e88e1316bae04 |
| manifest.json, pinned by COMPLETED | a2bc192207804a1e2cc26cede226038c156935c0e5661e4a23c5a0e9588a5a3e |

The new metadata directory was created without replacement. It contains **187 tracked artifacts** plus manifest.json and COMPLETED:

- config.json: fixed 60-month allowlist, limits, strict syntax and owner scope reference.
- qualification_code.py: exact one-shot qualification program, retained as audit metadata; no script or module was added to production paths.
- task11e_sidecar_head_metadata.json: prior HEAD ETag/content-length snapshot used for conditional requests and change checks.
- attempts/: 60 durable request-intent records, each published before its GET.
- responses/: 60 per-source HTTP/status/validation records.
- sidecars/: 60 original checksum bodies, retained byte-for-byte.
- checksum_inventory.json and validation.json: ordered identities, declarations, sidecar hashes, counters and rejection/change accounting.
- preservation_before.json and preservation.json: source/frozen identities and before/after filesystem-metadata evidence.

RunWriter's exclusive publication, manifest payload checks and COMPLETED-last sealing were reused without changes. The bundle's files are mode 0444 and directories mode 0555; verify_run independently validated the manifest, listed payloads and their hashes after sealing. These are local application immutability plus advisory permissions, not WORM storage, signatures or protection against an authorized filesystem owner rewriting files.

The inventory was created at **2026-10-16T09:46:30.117812+00:00**. It binds the Task 11E document hash and retains UTC per-request times, request headers, complete response headers, response URL/status, elapsed time, actual body length, declaration, sidecar hash and validation status. Transient HTTP headers are provenance, not cryptographic source authority.

## Request bounds and strict validation

Only this prefix was eligible:

    https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/15m/

For each month YYYY-MM in the exact ordered set 2020-01 through 2024-12:

    GET BTCUSDT-15m-YYYY-MM.zip.CHECKSUM

The corresponding ZIP identity is the same URL without .CHECKSUM; it is recorded but **was not requested**. Expected member names are recorded as prospective identities only; no member existence or contents were checked.

Enforcement:

1. Fixed 60-element URL/month allowlist, no caller-supplied source, with exactly 60 unique expected months/URLs. An urllib request audit hook rejected any non-GET, unlisted URL, request body or second request for a URL. The process also blocked opens of market CSV/ZIP paths and /mnt/c/ paths.
2. Four workers; five-second socket-operation timeout; redirects disabled; no retries. Every issued request was recorded durably before the network call. The operation root refuses restart, so the program cannot automatically rerun its GETs.
3. Accept-Encoding: identity and If-Match with the corresponding Task 11E sidecar ETag. Require HTTP 200 from the exact original URL. The ETag condition is a source-metadata change guard, not a replacement for SHA-256.
4. Read at most **1,025 bytes**, using one read capped at 1,024 plus one oversize-detection byte. Reject bodies over 1,024 bytes, encoded bodies, missing/ambiguous/non-numeric Content-Length, or body/header length mismatch. HTTP errors/redirects would be recorded without reading an error body or trying another URL.
5. Full-body byte validation: exactly 64 lowercase hexadecimal SHA-256 characters, two ASCII spaces, the exact expected BTCUSDT-15m-YYYY-MM.zip filename and one LF. No stripping, alternate filename, multiple entries, comments, CRLF or trailing whitespace was silently accepted.
6. Hash the original sidecar bytes separately from the declared archive digest. Reject changed January declaration relative to the documented Task 10G-B source identity. Compare current sidecar ETag/content length with the prior Task 11E HEAD snapshot; a detected change would reject qualification pending review.
7. Require 60 successes, exact month-set equality, no duplicate/extra/missing entries, 60 unique issued URLs and one attempt each before publishing a completion marker. Any failure would have sealed a failed inventory with no trusted COMPLETED marker.

The retained request audit and output validation show:

| Check | Actual result |
| --- | --- |
| Expected / received / verified | 60 / 60 / 60 |
| Per-year counts | 12 each for 2020, 2021, 2022, 2023 and 2024 |
| GETs | 60 total, one per URL |
| Redirects / retries / extra URLs | 0 / 0 / 0 |
| HTTP results | 60 HTTP 200 |
| Body lengths | 90 bytes each; 5,400 bytes total |
| Oversized / malformed / rejected | 0 / 0 / 0 |
| Missing / duplicate / unexpected months | 0 / 0 / 0 |
| Changed compared sidecar ETag/content length | 0 |
| January declaration vs documented approved source | Exact match |
| ZIP/CSV/member body bytes read | 0 |
| GET/collection/validation phase | 1.951381 seconds |

Five seconds is the socket-operation timeout, not a claim of a strict five-second whole-task deadline. There were no timeout/error responses. No HEAD, range, ZIP or market API requests were made in Task 11F.

## Exact declarations and source identities

For every table month M:

    checksum URL = prefix + BTCUSDT-15m-M.zip.CHECKSUM
    declared ZIP URL = prefix + BTCUSDT-15m-M.zip

Here prefix is the exact HTTPS prefix above. The machine inventory also stores both full URLs and the exact filename for every row, so identity does not depend on an inferred row position. First digest below is the provider's declared ZIP SHA-256; second is the independently calculated SHA-256 of the downloaded checksum-sidecar body. **No ZIP digest was calculated from ZIP bytes in this task.**

| Month | Declared ZIP SHA-256 | Checksum-sidecar body SHA-256 |
| --- | --- | --- |
| 2020-01 | 604e91a9db89202e87f10b610cf11d805a2a7915e28a07c53fc7d3921e384480 | 539bf81b7fbd65a9f5b6b579e32e292f72816d452ab2013426f6e58f58ca14f3 |
| 2020-02 | a89e0dfaf3bf187d4c86c0e96c2052110682f5980c370ece041184b4615b86d6 | f27ec64eb377ae338194e1f22f16fa313566e874fdff80b011f25ca7a22b998c |
| 2020-03 | da4596277f7e914e04497d36a733722b42a6c84b5710734e4076d50c0a6675b0 | ce6467bb62680b0b30c20ee06deaa4da412756ce8bb0ffe125d86359578ecc40 |
| 2020-04 | ebfe6813862b72c33b9defbc32317b89c0b59e03ec7d8b1a6cf4ff161716c100 | 3bd0bfe5588c5a314766f76c505cf7f1ca0e1b11f610b1470f30a3adc60618ae |
| 2020-05 | 8ef7d076102b7d7d5f0bbd6b0ac6b36d24c6194a4c51aa239ac68e614c1824b6 | e44e8d9dcaad0cf0b89bd9cceb46b5eefb5e2d7494a1329a0c7e9a96dbc24969 |
| 2020-06 | 5674187f592088659d55aaabc8d684ba8b504e5bc7f9863b2a79ad91d46d21c3 | bdbd7d0463a47a3793ef42a491321662e0847efc7123e4ea8fb0c2a7babf4462 |
| 2020-07 | 82c2528648b7202e329e4eb42f59fa2972ee4f59ea4720139160a4e683535193 | f6f8a3171ace4affe9a9cdbc65b5b9904f141cc3012f602d4c209d92abe60ef9 |
| 2020-08 | c3b8d9ff137e32f20b2793c4f7f7eed8bfd45648674f051cb51ce9e4ab366044 | a55c90aaa8b17988aaa4ad06088ceeb1c2be35602afa8a595c7faa9c05a3e270 |
| 2020-09 | b23fd2d1b8d09f8d2b10308539bbc1023b29452f2ff5365fce5bb08b7888072a | 3d55463e944365221d1a5e12248e4e71ccef69b037fda72d4d8a902a784e9744 |
| 2020-10 | 723f3a5297b718ac1ea766933c12042f422ceb43f3dbfb1430e0ea5f55fa1e39 | 9b6da03f65323f0319a47ebb928350ed0e5e77d8a1168e01506a64c075c2b7d8 |
| 2020-11 | 9442ac3d7c5aba02bfacfe0a35ce05756263e4f462a5a694941f27dfcd76f15d | c94a2fb1846e2c5746d03e26e020bd6d1a5b8f6b7d0cc70110c432eacae37199 |
| 2020-12 | c824e54aec2b63ace61d29166fcf12ac15729021b13bd1b5355f3825ecb50523 | c18d3c7f74ad7071a3dc7b0af24026feab3839f9f380e2e32309791c7160466b |
| 2021-01 | 3aa4530f2afd42d8cae441d2634e81a6d733a49fd33970c705afee325e4aee2c | 85b0dcd9ee56882da7bdc63ac67bcbea4cb7b2abfc80cd3a27ec6ff104620054 |
| 2021-02 | f0c941a7ecf452a3448e4a8951948518dd47e51ad7158629d5efcf410431939f | 03da5b6504794f92f5440e707818dff35dac0c6b80b1647d5088ad68583cb937 |
| 2021-03 | d1c4cfa8137848dc3373753f8d0437eddf8db43b0e835efbc4a6da3af6935286 | d35dc8de5630becfe01a2bf5643f994abfb5e4cd7f6c0eea5c84966111509d90 |
| 2021-04 | 124fab2a0fe7525a5e7b2a1dbb2b776ce12e6003770dd930a10bbd56db4cdc79 | 1f84e34f4ad15af773e90fdcb0c9244e99bea0b479762ff81e1f392b73e59525 |
| 2021-05 | f7ef372e125f87339f45fffaa329ea386d9e8be74998577fd75f807a90abae16 | b1d030c0e0c26f887cce737f4298c8fdebaa3e828a32ba52e54e0da74e2c071f |
| 2021-06 | 9853eae293ad9c5b4a1395fe6d5e6257bfd2ff27433c4ef00b0169b54853b7a2 | 5e52c8176609f05ddf3b935f7df373fb2b0b8f549495c0f9ab547fc0a314f4e9 |
| 2021-07 | 86ef554b5c3c392cff96180db24268d9273905f3e8c2ed4d5e63904b0d798096 | 2911ed1733a1672fcc591a2437ecb68a966bd9f5ef176daa9b8ef6bd43190b58 |
| 2021-08 | f6e0c79d84839f34de1c41993624b76b1c738101cf39622d31c926300681fc5a | 45aa5b1a0232e31736e2d32d2bdb6e89b9d3f1f2b6af42804d7a5ad959a6b491 |
| 2021-09 | 5c74e804831937235287f424a0c34eddf525b3a366249037a34288c69b2cc6ed | adb11e93fe65a6786f7fbbe04f4274828cd56bd8a8a6e8f1af4580b0681cf7e4 |
| 2021-10 | 6fbc1ced80b2d5b722114394ce145bfe4fbc40ad233b2ec0316d3bd45b8abcaa | dc5488ddbe426708e378042ec9f6af7ec227ca5dc15e7e33d088f7f538cf2347 |
| 2021-11 | 8c3170955683fc914da107d67d8ebde0cda6f3a6250e9b4b5f6ceb94f5593712 | c42000df1bc639ab3c784714fd8289f0597887f69e672a5d5cd4a10202a4e277 |
| 2021-12 | a216bab60744f399e55561df822644029178827b352d1878fd6116082f70273d | 14ad2e93ff94183d29ad200dd676ff14e171136308f05a2515f38d459e66d62b |
| 2022-01 | 46e0bc4607df992e4de6a6e76e2bf60b3a19db2b11f7b07d4a4bac4e26c6c35d | cee611e63f4c0f2332c39cbb64c5ecb5942b055305f4458ca622fb6acd7b24f6 |
| 2022-02 | 7b615ec48c6bc9f4a723e08d9990136554406640055c2fd084e0c0b63d405d74 | 8a4bf379a1966f77e184585593d776241e4bb904f8724d8e4244ce519c17fe1e |
| 2022-03 | 2ddcc24fbcf2661020a218f2251b1cb3af03bf32633efed028c0d0921468cafe | 7eb6e2104de8b55f4112e6ca83f66b0a47b273e35de94be1125dc30a05085bd0 |
| 2022-04 | 911e220f50a2a1798d35b31fce321cc4e61932a0a370c9e6837c27ff4dd8f0a8 | 62e22a47ae41b0856c0e7d1e243185b1e319e152c3014dd80595de580276ee41 |
| 2022-05 | 31a46b1ac257f1690e6b16c606b2fde22aebf2d605047943d885bf28fe813389 | dc520d0829a3a0fcb56ecef304443bfa8c981396e8836d213ef20eb84c01fff6 |
| 2022-06 | 7115895dc1e8425ee5ecedb18258e293decfc7769213362d928c42a29d8b6127 | 1894f9bd09ad1ec357e3f6e87502b85e8f6b200a32889d414658f4907ec35624 |
| 2022-07 | 6cd98667f9b7a127a413bd061103800f2707921a9a231e18f47d71816ef86ac8 | 221c7396cc0aa6e484b4c8ef8b681a979f61d61ac7de8a870b58a5eb3656302b |
| 2022-08 | 517e241a31c2062c50ca9861eb832fa9b3505b0ae67350135d5a74d812228eab | d391f1eb2169d24a7bcfd8db44d62348baf2c975b01789783561a45bd480f6d4 |
| 2022-09 | 776bd8021ee4b7dd8dd6530bd8b0d4f4a3287df2a72810f5dcb26e35714c8903 | bfc1119b357556234e323aa3a90f8c7a41a0d44d9d5e9dd32ac0c871486ac0bc |
| 2022-10 | bff25dbfad92e9c551ab77b6411e29462dbde298636144041a775330a126cd1b | 34c1735e8c64dfd76b708f85cb76e0b1ff8ee8b67f64555342bbed9377df315e |
| 2022-11 | 7f74daa2a5f1631e5b60d0dd035dfb60c0d8e5f0105820484fde8b8914d07986 | c94909e39697df59dd4570e7d9dea8254b77c479f888d2e8cc399e06cd460329 |
| 2022-12 | acf8b92a5cea478f7c32ab863b977836f629d4ff3373d20bb2b15673b57b87ae | 59b6a57966d29e0ecd94273a41704f6e4b5b094a4ba6ac5454a978b966cf9e05 |
| 2023-01 | 7d9c643f940a65eaae7f8618a5f997ada493076a5f91b02bdd77b559d2ab2514 | 1e20228079ba99f25cf60bb8d04fba7a003743570ad16c05b5423b614f1309cc |
| 2023-02 | 3d2bf498800e0526d9e7503d8f20f7dbd4fd1908e90570053a7ec5803b31118e | 90e0d912bce5ce8a0c29b507e93d1061a6e06dfedfc4ee1fc7e0e0f10d36baff |
| 2023-03 | 843bdaf3f134e74e6f0efecf46dbd92952c61b9d57c6ce8b556392d81526ec48 | c6ff05ce278302e591b61f07aef6076cd50ab0ba485486d6178bb38986bd9ba5 |
| 2023-04 | 4a9416010259d5219c25ba8d29eac0928ecf6876fc4d6cc751228110e97f5138 | 5bcaa61cd37cda74114fb253304142b27e268e1e413e0c100ee560bd1aab53da |
| 2023-05 | f584af353ef1a3bef7f45aa17d8826c622d04a2a817fe0c6289e37b933959b54 | 4294907c4644a3e2aa231f287eea229f84d5a533103d63cb94cf945f9ebe1536 |
| 2023-06 | 8fb734f8a60a161b2f17b5458ed3659017a61d2a5dd24d2d810243ce1f621032 | f13cccc3b0da896afbdc1ce726f954d9b4e23d8af52b3e26de319d6e01611cef |
| 2023-07 | c8df4ff96d804f2f57e51049bf94c11bf8bfa2f9333c0af29ab8f2504471966d | 7d8d3c5901d0183cdac95427dfd58285e7ab213335080b6ef823685e3eb93be6 |
| 2023-08 | 8ba91ecc5bf5573c3840a2f22f4b0b6d307fc659a9e11df3c3a6e7bcf332150f | 65c45532feb66e58103e09055ae31d9c9742eb266471d33257281a6a8dd873d0 |
| 2023-09 | f1f628bb4b1976ba632150bf999fde302ddcfc8899ff369a5119bdd5dba1e0d5 | 248d2953c0606c3155b0705d13f12e0926b7acd62f583e31f619a7da7c0f29d1 |
| 2023-10 | bf3f1b7d22b67155373cbc0334ec44c34c8861bf2127ccd432698d95aa31ead6 | 82610f9730f137def10599292bad25656c592b165d145384f00eb980ef2a7488 |
| 2023-11 | e70b84bec57cc0a76f9066cf5277b8c2ea3f4f4f03771f478a350160fa81b564 | 419d9214bef5ee70e7955d8477222c7af573935d5fb6dd36379e90204663358a |
| 2023-12 | f6b191e620d269d229dee0c5b9abfb6e9610bd0a8e6718d2a96e0e820a013bb0 | 6811f26fe22f8199f5ff44255f1d7cf222832a08401018457bb19c0bb3ee4b19 |
| 2024-01 | 76953983fcd4cc35ac181c4a1c69d28cbb4ef8b983021aac84a111ea4e82ef69 | f645b8f4d035eda9f9198399415bb6361e8fcff4f3b91e2d5250936f0b20d73c |
| 2024-02 | f6a9399826f593aa23746d920e595e9705addd1154d4ec53fcf7a2564755e67b | 2eb612b18c4883908bb479c68d21fa705b41e886764e149e9a75d8d91f38bc42 |
| 2024-03 | 0f7dbdf7859f36d41c1444065409b2c9c4d66f5b3008647436fbc1b7a0d9f080 | eaecca1f5e0780206430e3185083547ade15028cd2770512587b48079fba74bd |
| 2024-04 | e1e52aa89d7004e4b93af4cfa5d8f03826881604bf2a990fd2f6979ed754c7ff | 2f1b5161fe0ca3b64b6826b3ea0396808a622f9588b68be4803482fae64ef7e5 |
| 2024-05 | 180775c3969d5e1a4f80dab6d62639945db50ed26b7fb240e66cc384d572295b | b59e2bd8f9e79322bfbe0d0a74eee835b1f60de3551fa71738eae74f9e1626d7 |
| 2024-06 | ff353ea993bd5db2ac704c7ab30b0f706216208da92089875daed06177b7a805 | 0f143c2d8b44933857b4db7e5455ab9b63ae2de5d09a79ad97b51f176ba8ce9b |
| 2024-07 | 13cdc84f34becfaaaa9736896a0a0c92fa64bb20e84492569a1c1bb401634095 | 61c17395a1d414536366e26fa6198d03a409b72b6ee1878bd3ffcd63148f7e3e |
| 2024-08 | 7db2001bc9958a0f42748ab56319a067be0610eb3f69ae7360251f9c54b933e1 | 7f72d2bdc292da07726a36d7f61f8fe694deac823c8b3dd1baaf0f109b0a1848 |
| 2024-09 | ccc54f637eb90c3dd2bb190b3bfa40340c3812917726d203b5a9c94b8d27c727 | 12fefab18e2adfba26221c91c1e874e22efc89b525e80036af152d6fb1336838 |
| 2024-10 | 64c3283e3e1020fb99916e908ec129c7ed2829319889db87319f3b48c72f6217 | c62814b5bf30755b8705010518e36501556bb85af5d1b9c60350c73597d93e37 |
| 2024-11 | e54cdf3523373e2011ca133f12ee18ed54cf0e5a1a59426a9746fd2c39313a54 | 95445ce5ce93b43485a32cdd5014d5c96575143e94b68bda9b6017705c9851e4 |
| 2024-12 | 717d3e617fdc6f5c486c16d2f2c0e3e0929fd9158f75827bc603c003ad709544 | d36daadcd5ed9a4f08784c853fc025381ab5b5751d6a20ecc4d33874684c5fe2 |

Source-response identities and all header values are retained in the inventory/responses artifacts. All ETag/content-length comparisons matched the earlier HEAD metadata; Last-Modified and other response fields were recorded but were not used as substitutes for content digests. Publication times that fall after December 2024 are metadata dates, not evidence of OOS candle access.

### Missing, changed and malformed sources

None was missing, duplicated, unexpected, malformed or rejected in this qualification. No compared ETag/content-length changed. January's current declaration matches the old documented ZIP identity:

    604e91a9db89202e87f10b610cf11d805a2a7915e28a07c53fc7d3921e384480

The other 59 months had no previously qualified declaration/body hash in the inspected baseline. They now have first-qualified identities; this report does **not** claim their historical checksum declarations or archive bytes have never changed. An unchanged ETag/length is not itself an immutable version or SHA-256 proof.

Checksum-source qualification means successful bounded retrieval, strict parsing, exact-source/month identity and immutable recording of declarations. Provider declaration truth can only be tested against separately authorized archive bytes later. It does not establish sole-member identity, timestamp units/header semantics across all months, OHLCV quality, completeness or tradability.

## Preservation verification

- All **eight frozen Task 7 fingerprints** match the unchanged [fingerprint manifest](task7b2a_fingerprints.json) before and after qualification/reporting.
- All **144 pre-existing source/test/script/config/document/project files** captured at task entry retain their original SHA-256 values. This includes the January application registration, provisioner, acceptance config and Tasks 11A-11E. The new report is outside that entry baseline.
- Filesystem metadata for all **2,650 pre-existing files** under data/ and .cache/ matches before/after, excluding only the newly created task11f_checksums output root. Fields are type, mode, size, mtime_ns, ctime_ns, device, inode and link count. The aggregate metadata SHA-256 is **6aec0d03b973cab015d90472ebcd6a828c54d158162a51212c2cc99d05e7ccdd**. This hashes metadata descriptions, not historical payload bytes.
- The January dataset/source ZIP and all prior artifact payloads were not opened or hashed. No Windows path was accessed, including for metadata. Old artifacts were preserved through scoped writes and unchanged filesystem metadata; this is not a new content-integrity claim for their unexamined bytes.
- Independent read-back checked all 60 retained bodies against declaration+exact filename+LF, recomputed sidecar hashes, verified ordered/unique months and URLs, checked 60 attempt/response/body artifacts, read-only modes and the sealed manifest. This was local metadata validation only, with no additional GETs.
- No access grant was registered, activated or broadened. Source qualification permission is distinct from market-data read/provisioning/execution authority. No dependency or Git-history change occurred; no pytest or experiment was run.

Existing input and artifact preservation evidence is in the new preservation JSONs. The machine inventory is a metadata qualification artifact, **not** an active DatasetSpec/DataAccessPolicy registration.

## Remaining blockers and next separately authorized scope

| Requirement | Status after Task 11F |
| --- | --- |
| Exact 60 checksum sources and strict declarations | COMPLETE, 60/60 |
| New immutable sidecar/source inventory and checksums | COMPLETE |
| Verify actual ZIP bytes against these declarations | BLOCKED: ZIP acquisition/read not authorized |
| Verify sole members, directory/CRC/expansion bounds, header/schema/timestamp/quantity semantics | BLOCKED: archive/member validation unperformed; prospective bounds/parser review required |
| Complete canonical Development-only dataset and quality manifest | BLOCKED: not provisioned or validated |
| Narrow full-period provisioner/parser and descriptive gate synthetic acceptance | BLOCKED: current January-only and synthetic-only restrictions remain |
| Owner permission for acquisition/provisioning and new immutable destinations | REQUIRED separately; not implied by this qualification |
| New dataset application registration and historical descriptive execution | REQUIRED separately after actual immutable dataset/protocol/config identities are independently reviewed |
| Formal inference | BLOCKED; prohibited in the Task 11D restricted descriptive mode |

The smallest next implementation stage is a separately authorized synthetic-only bounded monthly provisioner/parser and dedicated descriptive application gate, using these recorded declarations as metadata inputs and fake HTTP/ZIP/manifest fixtures. It must preserve old grants and prove denial-before-market-open, finite byte/member/expansion bounds, exact-calendar/no-repair parsing and non-overwriting publication. No statistical method change is needed for that stage.

Actual ZIP acquisition/provisioning then needs its own explicit owner authorization binding this inventory's identity, all 60 ZIP URLs/declarations, reviewed compressed/member/expansion limits, source-schema contract, exact **[2020-01-01,2025-01-01) UTC** scope and new destinations. Stop on changed identities, unknown required bounds, bad members/schema/calendar or integrity failure; do not overwrite, refresh hashes, retry/fallback to the Windows mixed archive or repair missing observations.

Application registration must independently pin the eventual real dataset/root/manifest/content/value/source-inventory identities and the restricted protocol/config/code identity. Config cannot self-grant. Historical descriptive execution requires separate explicit permission and must exclude bootstrap, significance, best-cell selection and trading/backtests.

Validation **[2025-01-01,2026-01-01)** and Final **[2026-01-01,2026-07-01)** remain CLOSED. No new historical permission or OOS workflow was activated.

**STOP: checksum qualification is complete. Do not acquire ZIPs or proceed to provisioning/research without separate authorization.**

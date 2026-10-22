# Task 10H — Plotly Dashboard Integration and Historical Artifact Visualization

Date: 2026-10-14. Repository: `/home/kerry/projects/quant-research` (existing WSL Ubuntu project/virtual environment).

## Outcome

**Reporting integration and verification passed.** Plotly **6.3.1** rendered a separate self-contained dashboard for **January 2020 Development Engineering Smoke** from the already finalized Task 10G-B artifacts. All **60 metric cells**, **four scenarios** and **seven chart trace payloads** match the verified source. JavaScript is embedded locally exactly once; no external asset dependency was found.

Actual **headless Chrome 154.0.8037.98** opened the exact generated dashboard through a separate local verification harness. All seven charts rendered as live SVGs; source metric checks, hover, zoom, legend toggling and mobile chart sizing passed. A captured screenshot was inspected. Browser checks use Plotly APIs in the browser, not physical mouse clicks or an exhaustive manual UI review.

The full configured suite passed **1,320 tests**, plus **11** separate invented-input postmortem tests (**1,331 total**). Focused reporting/artifact and experiment subsets also passed. All eight frozen fingerprints match before/after. Both Task 10G-B source directories are **byte-for-byte unchanged across all 49 files each**.

No historical backtest was rerun. No raw OHLCV, original mixed archive, January source ZIP/data manifest, Validation or Final OOS observations were opened for this task. No scientific metrics were recalculated, trading parameters changed, alpha research started or economic viability inferred.

## Reviewed contracts and source selection

Read Task 10F's implementation report, Task 10G-A acceptance report, Task 10G-B historical smoke report and Task 10B reporting/artifact/funding/availability contracts. Inspected `experiments/reporting.py`, `experiments/artifacts.py`, current reporting tests and exact completed source-run contents.

Run paths were extracted from the **Task 10G-B report**, then verified independently with `verify_run`; they were not guessed or discovered by searching broader historical outputs.

| Source | Run directory under .cache/experiments | Verified manifest SHA-256 |
| --- | --- | --- |
| A, dashboard source | `20261014T101141_7253afdb18304cc3a5bf7eb388e7b4e6` | `e4cb35c0058e05b26d7d2e54a3ff379fe16ac126a92a961aa1bd71ab71702fe4` |
| B, verified companion | `20261014T101159_b2615aab7a4d4566a500d51aa33eda76` | `e963654d4f7ee71f61249f1c1b4db47f084457df9ee091a26f6308d96bfada30` |

For each source: valid COMPLETED marker; valid marker-bound manifest digest; exact 47-payload file set plus manifest/marker; every payload byte count/hash; regular-file/path integrity. Each has 45 scientific payloads. A and B retain identical scientific payloads, with their original run-specific metadata.

Required source identities:

- Canonical fixed config SHA-256: `ba3d5384cd4f66476e3e707932facb49b525ea875909ee4f1ba950d2422c1915`.
- Historical Development dataset identity: `02ca4f15e6b81d41dbf8823a854e5ed4f34f282712121771cdf2f6a9292ab255`.
- Original approved data-manifest identity, read from run provenance only: `ca80475e35887ef922af015ea1c57f33fe4e3f50882d28f8a0947a9eda208a76`.
- Period: [2020-01-01T00:00:00+00:00, 2020-02-01T00:00:00+00:00).
- Scenarios: primary fee 0.0004/slippage 1 bp; zero_cost 0/0; fee_only 0.0004/0; higher_slip 0.0004/2 bp.

Verified config, provenance, per-scenario metrics and dashboard payload agree on source/scenario identity and fixed costs. The renderer uses the stored dashboard arrays and metrics only. The data manifest/CSV themselves were not opened.

## Authorized environment installation

Owner Task 10H request, attachment `942aa811-8001-4143-b340-656cfd6fbe5f/Pasted text.txt`, explicitly authorizes Plotly and strictly necessary dependencies in the existing WSL `.venv`. Initially Plotly was absent. Existing package versions were captured before installation.

Selected compatible pinned packages:

| Package | Before | After | Reason |
| --- | --- | --- | --- |
| plotly | Absent | 6.3.1 | Actual HTML renderer |
| narwhals | Absent | 1.48.1 | Plotly mandatory dependency, requires >=1.15.1 |
| packaging | 26.3 | 26.3 | Plotly mandatory dependency already satisfied |
| NumPy | 2.4.6 | 2.4.6 | Unchanged |
| pandas | 3.0.6 | 3.0.6 | Unchanged |
| pytest | 9.1.1 | 9.1.1 | Unchanged |

All other pre-existing packages are also unchanged: python-dateutil 2.9.0.post0, six 1.17.0, Pygments 2.21.0, iniconfig 2.3.1, pluggy 1.6.0, quant-research 0.1.0. Python remains 3.11.17. No pip, browser automation package, Kaleido, Dash, Jupyter, other Plotly extras or unrelated package was installed. No pyproject/packaging file or Git history changed.

Exact release metadata and mandatory dependencies were checked through PyPI for [Plotly 6.3.1](https://pypi.org/project/plotly/6.3.1/) and [Narwhals 1.48.1](https://pypi.org/project/narwhals/1.48.1/). Metadata wheel SHA-256 values: Plotly `8b4420d1dcf2b040f5983eed433f95732ed24930e496d36eb70d211923532e64`; Narwhals `76e3b069cf20a2746d8e227686b959530e98e8018c594a04e5f4f6f77e0872d9`. These identify the published wheels; they are not presented as a separately computed hash of every installed package file.

The existing `/home/kerry/.local/bin/uv` installer was used; no new installer was installed. Dependency resolution/upgrades were disabled, with reviewed explicit packages. Preview showed exactly two additions.

```sh
/home/kerry/.local/bin/uv pip install --python /home/kerry/projects/quant-research/.venv/bin/python --cache-dir /home/kerry/projects/quant-research/.cache/task10h_install/uv --no-deps --dry-run plotly==6.3.1 narwhals==1.48.1
/home/kerry/.local/bin/uv pip install --python /home/kerry/projects/quant-research/.venv/bin/python --cache-dir /home/kerry/projects/quant-research/.cache/task10h_install/uv --no-deps plotly==6.3.1 narwhals==1.48.1
/home/kerry/.local/bin/uv pip check --python /home/kerry/projects/quant-research/.venv/bin/python
```

Preview exit 0, wall time 0.539589 s. Installation exit 0, wall time **3.837558 s**. Post-install environment comparison confirmed **only Plotly and Narwhals were added**. Dependency check: **12 packages checked, all compatible**.

## Presentation-only integration

Changed two existing nonfrozen files:

- `src/quant_research/experiments/reporting.py`: optional explicit title for `render_dashboard` and `render_verified_dashboard`; explicit “Funding status — Excluded; modeled cash flow 0 USDT” display; source unavailable-status notes; chart-section identifiers and responsive viewport; a structural HTML verifier.
- `tests/experiments/test_reporting.py`: three added tests, including actual installed-Plotly rendering/tamper checks and title escaping. Existing unavailable/unsupported/mocked-render tests remain useful and unchanged.

Added `scripts/render_task10h_dashboard.py`, a deliberately artifact-only renderer pinned to the exact report-identified source runs, configuration and dataset identities. It verifies both sources, checks stored dashboard metrics equal the existing performance|execution metric dictionaries, checks four fixed costs and source scientific equality, calls **render_verified_dashboard**, verifies the resulting HTML and publishes a separate sealed directory. No market loader, backtest, inference or provisioning entry point is invoked.

The renderer preserves all scientific values and trace arrays. It adds a January Development Engineering Smoke title, source-run/manifest footer and generation timestamp. Source metrics remain as originally recorded, including small account-versus-row-sum floating-point differences; no new financial definitions or unsupported substitutes are introduced.

`verify_dashboard_html` uses the actual installed Plotly bundle, an HTML parser and decoded Plotly initializers to verify displayed values/statuses, unique IDs, figure data/order/titles and absence of external assets. It computes no metric. A separate check confirms all historical unavailable-source statuses appear explicitly in the HTML.

## Derived immutable deliverables

Dashboard:

[dashboard.html](../../.cache/reporting/task10h/20261014T105452_ac8a8a16c99a4f9894ee038e9a109329/dashboard.html)

Absolute path:

`/home/kerry/projects/quant-research/.cache/reporting/task10h/20261014T105452_ac8a8a16c99a4f9894ee038e9a109329/dashboard.html`

Generated at **2026-10-14T10:54:51.230974+00:00**. HTML size: **7,663,604 bytes**.

**HTML SHA-256:**

`cf157ea0d0f4711605af696cf561b77d032fc00d4c282ce31f5cccfe6a7e4837`

The new derived directory contains config.json (copied exact source config), dashboard.html, derivation.json, manifest.json and COMPLETED. It verifies with the existing immutable-artifact API. It is a new report, not an appended file in a historical run.

`derivation.json` records source A identity/manifest digest; verified companion B identity/digest; **all 45 source scientific payload descriptors/hashes**; original config/data identities; actual Plotly/Narwhals/packaging versions; generation UTC; HTML SHA-256; frozen fingerprints; reporting code hashes; structural verification and explicit no-raw-read/no-historical-replay attestations. The HTML footer preserves source run, source manifest and generation time even when the HTML is viewed separately.

| Reporting code identity | SHA-256 |
| --- | --- |
| `scripts/render_task10h_dashboard.py` | `f70e20070f0bc67e018caf7b0c71749bd59ebc57660c18b124255b1ad76047e0` |
| `src/quant_research/experiments/artifacts.py` | `dddb3c6af96cd32a1fad16796a9d34a71e1a20b3a04baf66288fcbd61c67911f` |
| `src/quant_research/experiments/reporting.py` | `6acea56371ecd6aae8a7a734a6f6220ff13f6ee458568dae3ecb782b09faf0d2` |

Separately sealed browser evidence:

`/home/kerry/projects/quant-research/.cache/reporting/task10h_browser/20261014T110206_a530557cf4074b9b869be50a3aab0084`

Contains browser_verification.json, inspected dashboard_browser.png, probe.html, browser_stderr.txt, copied config and its manifest/COMPLETED. It is separate from both original runs and the sealed dashboard directory. Screenshot SHA-256: `7ff813df0d2821d69b4057b89a82aae0aeca801ff065eddc836d498d9a22e1c6`.

Source Task 10G-B provenance/reporting.json still honestly records Plotly absent when those experiments ran. It was not edited to describe today's renderer. The derived sidecar records the new reporting environment and points back to that original experiment.

## Metrics and chart verification

All **15 required metric fields × four scenarios = 60 cells** match source values exactly through their canonical data-value attributes, and browser DOM values also match. Fields: initial/final equity, net PnL, total/annualized return, annualized daily Sharpe, annualized volatility, maximum drawdown, fees, slippage, funding status, turnover, mean absolute exposure, orders and fills.

Selected displayed source values (USDT; rounding here is documentary only):

| Scenario | Final equity | Net PnL | Fees | Slippage | Orders | Fills |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| primary | 89056.58402487 | -10943.41597513 | 11921.97235407 | 2980.49312811 | 1945 | 1945 |
| zero_cost | 104113.47547054 | 4113.47547054 | 0.00000000 | 0.00000000 | 1845 | 1845 |
| fee_only | 91884.71961284 | -8115.28038716 | 12101.49280206 | 0.00000000 | 1881 | 1881 |
| higher_slip | 86314.58530077 | -13685.41469923 | 11746.01383758 | 5873.00707614 | 1852 | 1852 |

Initial equity is 100,000 USDT in every scenario. Funding is displayed **excluded**, with modeled cash flow 0; it is never presented as verified zero historical funding. The original stored numerical funding field remains 0 for traceability.

Missing-value semantics remain explicit. Actual source 1% daily tail metrics are unavailable with “insufficient tail observations”; these statuses are visible in source-status notes. Real-Plotly tests also exercise an unavailable displayed return and require its original reason rather than zero. Win rate, profit factor, holding time, Sortino and BTC benchmark remain deferred with their existing explanations, without metric values or proxy calculations.

| Chart | Source traces | Points per trace | Verification |
| --- | ---: | --- | --- |
| Equity curve | 4 | 2,977 | Initial capital + stored close valuations; exact source trace data |
| Cumulative net PnL | 4 | 2,977 | Exact stored chart arrays |
| Completed-close drawdown | 4 | 2,977 | Exact stored chart arrays |
| Daily returns | 4 | 31 | All calendar days, including warmup day |
| Monthly returns | 4 | 1 | January source aggregate |
| Same-path gross versus net | 8 | 2,977 | Net/gross for each scenario; no zero-cost-counterfactual substitution |
| Fixed cost-scenario comparison | 1 | 4 | Four stored net-PnL values |

The original gross-chart title describes the definition including supplied funding; the report's period/funding labels and all four funding-status rows explicitly state that funding is excluded in this sample. No chart data or gross definition was altered.

The actual Plotly.js **3.1.1** bundle from Plotly 6.3.1 appears exactly once, with stable chart IDs quant-chart-0 through quant-chart-6. There are no script src, external stylesheet/image/iframe asset dependencies in the dashboard. The generic bundled library contains code for other optional chart types; no CDN request is needed by these charts. Plotly's [to_html documentation](https://plotly.com/python-api-reference/generated/plotly.io.to_html.html) describes include_plotlyjs=True as embedding the bundle for offline use; actual structural and browser evidence confirms that behavior here.

## Actual browser verification

No Linux browser executable was found. Existing Windows Chrome was available, and **no browser dependency was installed**.

Chrome ran hidden/headless in a fresh task-only TEMP profile, opening the exact immutable dashboard through a local iframe harness. The harness did not change dashboard bytes. Background networking/extensions/components were disabled; a host-resolver rule blocked external hostname resolution.

Actual browser proof:

- Chrome product version **154.0.8037.98**, process exit **0**, wall time **3.042724 s**.
- All **7** chart DOM nodes have live SVG, positive width/height and correct title/trace/point counts.
- Desktop chart dimensions: **1,137 × 450 px** in the test frame.
- Four scenario identities and all **60 source metric values** match the DOM.
- Actual Plotly hover label, date-axis zoom and legend hide/restore passed through browser APIs.
- At iframe width 390 px, all chart widths became **327 px**, with no chart overflow; desktop dimensions were restored.
- Dashboard page resource entries: **[]**, no external/CDN resource request observed.
- Script errors observed during guarded interactions: **[]**. Browser stderr contains only the screenshot-write confirmation.
- Screenshot inspected: four equity curves with correct legend, visible hover, UTC axis and cumulative PnL chart. All remaining charts were verified as live SVGs; this is not a claim that every chart/viewport received an exhaustive manual visual review.

The actual command, profile/output paths and browser proof are preserved in browser_verification.json. Core launch:

```powershell
$browserPath = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$taskProfile = Join-Path $env:TEMP ('quant-task10h-' + [guid]::NewGuid().ToString('N'))
$stdoutPath = $taskProfile + '-dom.txt'
$stderrPath = $taskProfile + '-stderr.txt'
$imagePath = $taskProfile + '-dashboard.png'
$browserArguments = @('--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-sync','--disable-extensions','--disable-component-update','--allow-file-access-from-files','--disable-features=MediaRouter,OptimizationHints','"--host-resolver-rules=MAP * ~NOTFOUND"','--virtual-time-budget=15000','--window-size=1280,1000',('--user-data-dir=' + $taskProfile),('--screenshot=' + $imagePath),'--dump-dom','file://wsl.localhost/Ubuntu/home/kerry/projects/quant-research/.cache/reporting/task10h_browser_probe/probe.html')
$taskWatch = [Diagnostics.Stopwatch]::StartNew()
$taskProcess = Start-Process -FilePath $browserPath -ArgumentList $browserArguments -WindowStyle Hidden -PassThru -Wait -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
$taskWatch.Stop()
$domText = [IO.File]::ReadAllText($stdoutPath)
$proofMatch = [regex]::Match($domText, '<pre id="proof">([\s\S]*?)</pre>')
$proof = if ($proofMatch.Success) { [Net.WebUtility]::HtmlDecode($proofMatch.Groups[1].Value) } else { '' }
[PSCustomObject]@{ExitCode=$taskProcess.ExitCode;Seconds=$taskWatch.Elapsed.TotalSeconds;BrowserVersion=(Get-Item -LiteralPath $browserPath).VersionInfo.ProductVersion;Proof=$proof;DomPath=$stdoutPath;StderrPath=$stderrPath;Screenshot=$imagePath;Arguments=$browserArguments} | ConvertTo-Json -Depth 5 -Compress

```

Verification is real browser rendering with automated Plotly API interactions, not simulated to_html output or physical mouse-click testing.

## Actual regression commands/results

All commands use the existing WSL environment from the repository, Python -B and disabled pytest cache. These tests use invented inputs; the existing Development-mode pipeline test registers invented temporary January data and does not open/replay the real January artifact.

```sh
.venv/bin/python -B -m pytest tests/experiments/test_reporting.py tests/experiments/test_artifacts.py -q -p no:cacheprovider --basetemp /tmp/quant-task10h-reporting
.venv/bin/python -B -m pytest tests/experiments -q -p no:cacheprovider --basetemp /tmp/quant-task10h-experiments
.venv/bin/python -B -m pytest -q -p no:cacheprovider --basetemp /tmp/quant-task10h-full
.venv/bin/python -B -m pytest .cache/task8a_postmortem/test_postmortem.py -q -p no:cacheprovider --basetemp /tmp/quant-task10h-postmortem
.venv/bin/python -B scripts/render_task10h_dashboard.py
```

| Check | Result | Test-reported time | Subprocess wall time |
| --- | --- | ---: | ---: |
| Focused reporting/artifact suite | 37 passed; exit 0 | 10.53 s | 11.924467 s |
| Experiment regression suite | 162 passed; exit 0 | 47.02 s | 48.589257 s |
| Full configured suite | 1,320 passed; exit 0 | 85.55 s | 86.600604 s |
| Separate postmortem suite | 11 passed; exit 0 | 0.35 s | 0.640982 s |
| Derived HTML renderer | Passed; exit 0 | — | 2.679301 s (1.564951 s within renderer) |

All final test suites have no failures, skips or warnings reported. Full/postmortem total is 1,331; focused/experiment subsets are not counted again.

One initial renderer invocation caught a line-continuation SyntaxError before any output publication; it was corrected and source syntax checked, then the successful command above ran. A browser-evidence transport attempt also rejected a JSON boolean literal before creating its output writer; corrected JSON decoding then sealed the evidence. Neither attempt touched original scientific outputs or changed any financial check. A combined final-check shell request exceeded Windows command length before execution; the same preservation checks were split into smaller successful read-only commands.

## Frozen/source preservation and OOS isolation

SHA-256 comparisons against the existing frozen manifest match before installation/changes and after rendering/browser/tests:

| Frozen file | Expected and observed SHA-256 | Before | After |
| --- | --- | --- | --- |
| `docs/research/task7b2a_backtest_protocol.md` | `2ed8c1ed99a2e0c158a07399bbfa9a6bb2232cdde6b8c73362bfc9a0b8a6619d` | MATCH | MATCH |
| `docs/research/task7b2a_config.json` | `12dd75c63eba9051e868b3473219e989db3a3abad9592a7bea5650f42bf6f2f2` | MATCH | MATCH |
| `src/quant_research/backtest/config.py` | `6f13c87449ee633478ed66176f394bb7bc8d45e239eef867ebf5b144c3953c91` | MATCH | MATCH |
| `src/quant_research/backtest/execution.py` | `5d27aa220abaa1379443033c731ee29e68446c05103945f70072e9d93c23def5` | MATCH | MATCH |
| `src/quant_research/backtest/ledger.py` | `b2436c643b423df99b958107d5a6a99469932cfe3e6c9646e82d64b0f6e3539a` | MATCH | MATCH |
| `src/quant_research/research/features.py` | `026dc100dea8c68914a2429894cee8cdaa7710dec4111ea931528a3af08adf22` | MATCH | MATCH |
| `src/quant_research/research/periods.py` | `fba583bf704e69d9b54dc4f0419e9f3c93c64bb98b6a3fd574783af3881cb4c8` | MATCH | MATCH |
| `src/quant_research/research/rolling_rank.py` | `3c41930325c5378f69a617703e2c989c4f66bb4d30c03b72d51f374dc194f7b8` | MATCH | MATCH |

Both original Task 10G-B runs were snapshotted before changes and reverified afterward: **98/98 files total byte-for-byte unchanged**, including config, provenance, signals, all scenario artifacts, reporting payloads, both manifests and both COMPLETED markers. Their exact file lists still have 49 files each and all 45 scientific payloads retain their original hashes.

A current-task baseline confirms **123 of 125 pre-existing source/test/script/doc/config/root files unchanged**; the only changes are reporting.py and its reporting test file. A new artifact-only renderer and this report are added. Root instructions, pyproject, acceptance configs, execution/alpha/strategy/analytics/data/gate code and previous reports remain unchanged.

No raw market data, provisioned January CSV/manifest, upstream ZIP, mixed-period archive or Validation/Final observations were read. The reporting script uses exact verified historical scientific bytes and pinned source identities, not a dataset loader. Tests remain synthetic. Existing completed runs are read-only sources and never receive new HTML/manifests.

## Remaining limitations and stop

- This one-month Development engineering visualization does not establish economic alpha, profitability or deployment readiness; the cost-inclusive losses are shown without parameter changes.
- Funding is excluded. Full fills and hypothetical costs remain source assumptions; charting adds no execution realism.
- Browser verification is headless, with a screenshot spot-check and API interactions. Comprehensive manual review, physical mouse/touch interaction and a broader browser/device matrix are not claimed.
- Unsupported financial metric definitions remain deferred. Stored annualized one-month statistics are displayed as source values, not longer-term inference.
- Local checksums/no-replace publication are application integrity safeguards, not WORM storage or a hostile-process security boundary.
- Installation pins are documented in derived provenance, not added to project packaging; dependency locking remains a separate task.
- The Windows checkout is unchanged; the existing Windows Chrome binary and isolated TEMP profile were used for viewing only.

**Task 10H complete. STOP.** No new research, historical optimization/replay, OOS validation, paper/live trading or Task 11 begins.

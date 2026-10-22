# Task10A complete source and configuration inventory

Relative paths are rooted at /home/kerry/projects/quant-research. Static usage means import/call/entry-point evidence, not observed current process activity. Historical scripts are retained; none is declared dead solely because it has no static importer.

Categories: A shared research; B alpha-specific; C strategy-specific; D execution/backtest; E orchestration; F tests; G historical artifacts/docs; H environment/config. Overlaps are intentional. Tests have their own complete companion inventory.

## .cache/task8a_postmortem/analyze.py

**Purpose:** Task8A saved-ledger attribution and sizing/accounting postmortem.

**Classification/status:** C,E,G; Historical experiment/helper retained; main guard present

**Inputs/outputs:** Exact Task7B2B saved ledgers/summaries and hashes -> attribution/distribution/concentration/era tables and metadata; no engine replay.

**Imports/dependencies (literal source):**

```python
from __future__ import annotations
import argparse
import hashlib
import json
import math
import platform
from pathlib import Path
import sys
from datetime import datetime, timezone
import numpy as np
import pandas as pd
```

**Module constants/state:**

```python
ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / '.cache/task7b2b_development/run_20261010T023432429882Z'
OUTPUT = ROOT / '.cache/task8a_postmortem'
INITIAL = 100000.0
SCENARIOS = {'gross_reference': (0.0, 0.0), 'low_slippage': (0.0004, 0.0), 'primary': (0.0004, 1.0), 'high_slippage': (0.0004, 2.0)}
START = pd.Timestamp('2020-01-01', tz='UTC')
END = pd.Timestamp('2025-01-01', tz='UTC')
CATEGORIES = ['opening', 'closing', 'direction_reversal', 'unchanged_target_resizing', 'same_direction_quantity_increase', 'same_direction_quantity_decrease', 'roundoff_quantity_unchanged']
```

- Line 27: `sha(path: Path) -> str`
- Line 32: `verify_inputs() -> dict`
- Line 50: `classify_fills(d: pd.DataFrame) -> pd.DataFrame`
  Classify actual quantity transitions, not counterfactual signal causality.
- Line 77: `enrich(d: pd.DataFrame) -> pd.DataFrame`
- Line 97: `check_close(name: str, a, b, checks: dict, *, atol=2e-07, rtol=2e-10)`
- Line 105: `audit_sizing(d: pd.DataFrame, checks: dict)`
- Line 116: `audit_ledger(d: pd.DataFrame, scenario: str, summary: pd.DataFrame, execution: pd.DataFrame) -> dict`
- Line 158: `period_table(d: pd.DataFrame, key: str) -> pd.DataFrame`
- Line 181: `attribution(d: pd.DataFrame, scenario: str, period: str) -> list[dict]`
- Line 196: `concentration(values, times, frequency: str) -> pd.DataFrame`
- Line 212: `distribution(x, label: str) -> dict`
- Line 219: `drawdown_episodes(equity, times, initial=INITIAL) -> list[dict]`
  Disjoint below-running-peak episodes. Times are valuation times, not opens.
- Line 239: `cost_row(d: pd.DataFrame, scenario: str, period: str, starting: float) -> dict`
- Line 253: `markdown(df: pd.DataFrame, columns: list[str] | None=None) -> str`
- Line 262: `main()`

## .cache/task8a_postmortem/render_report.py

**Purpose:** Task8A completion report renderer.

**Classification/status:** E,G; Historical experiment/helper retained; main guard present

**Inputs/outputs:** Verified existing postmortem outputs -> report/research decision; imports analyze by local script path.

**Imports/dependencies (literal source):**

```python
from pathlib import Path
import json
import pandas as pd
from analyze import OUTPUT, INPUT, markdown, sha, verify_inputs
```

- Line 8: `main()`

## .cache/task8a_postmortem/validate_completion.py

**Purpose:** Task8A cross-table completion verification.

**Classification/status:** F,G; Historical experiment/helper retained; main guard present

**Inputs/outputs:** Saved summaries, hashes and completion artifacts -> validation records; not a unit test or no-write command despite read-only numerical verification.

**Imports/dependencies (literal source):**

```python
from pathlib import Path
from datetime import datetime, timezone
import json
import numpy as np
import pandas as pd
from analyze import OUTPUT, INPUT, ROOT, sha, verify_inputs
```

- Line 10: `main()`

## .cache/task8b_review/review.py

**Purpose:** Task8B allowlisted aggregate synthesis and provenance review.

**Classification/status:** E,G; Historical experiment/helper retained; main guard present

**Inputs/outputs:** Hard-coded Linux Task7/8 artifacts plus /mnt/c Task6 reports/aggregates -> evidence,temporal review,inventory; no price simulation.

**Imports/dependencies (literal source):**

```python
from pathlib import Path
from datetime import datetime, timezone
import json, hashlib, platform
import numpy as np
import pandas as pd
```

**Module constants/state:**

```python
R = Path('/home/kerry/projects/quant-research')
O = R / '.cache/task8b_review'
W = Path('/mnt/c/codex-quant/quant-research/.cache')
RUN = {'6A': W / 'task6a_rolling_rank/run_20261007T094924Z', '6B1': W / 'task6b1_magnitude/run_20261008T080832Z', '6B2': W / 'task6b2_diagnostics/run_20261008T084336Z', '6B3A': W / 'task6b3a_pilot/run_20261008T090528Z', '7B2B': R / '.cache/task7b2b_development/run_20261010T023432429882Z', '8A': R / '.cache/task8a_postmortem'}
ALLOW = {'6A': ['metadata.json', 'execution.json', 'TASK6A_REPORT.md', 'cells_100.csv', 'quintiles_100.csv', 'yearly_500.csv', 'yearly_surface.csv'], '6B1': ['metadata.json', 'execution.json', 'regression_verification.json', 'TASK6B1_REPORT.md', 'magnitude_100.csv', 'yearly_500.csv', 'yearly_surface.csv'], '6B2': ['metadata.json', 'execution.json', 'verification.json', 'TASK6B2_REPORT.md', 'distribution_100.csv', 'trimmed_spreads_100.csv', 'yearly_distribution.csv', 'yearly_summary.csv', 'yearly_availability.csv', 'dependence_surface.csv'], '6B3A': ['metadata.json', 'execution.json', 'verification.json', 'TASK6B3A_REPORT.md', 'pilot_bootstrap_36.csv', 'block_sensitivity_9.csv', 'additional_sensitivity_9.csv'], '7B2B': ['run_metadata.json', 'scenario_summary.csv'], '8A': ['run_metadata.json', 'output_inventory.json', 'validation.json', 'completion_metadata.json', 'TASK8A_REPORT.md', 'research_decision.md', 'era_comparison.csv', 'cost_decomposition.csv', 'annual_performance.csv', 'turnover_attribution.csv', 'gross_pnl_concentration.csv']}
K = ['N', 'W_days', 'W', 'H']
PERIOD = ['2020-01-01T00:00:00+00:00', '2025-01-01T00:00:00+00:00']
inventory = {}
```

- Line 11: `sha(p)`
- Line 13: `remember(p, role, expected=None)`
- Line 18: `js(t, n)`
- Line 20: `rd(t, n)`
- Line 22: `source(t, n)`
- Line 23: `write(n, v)`
- Line 25: `csv(n, d)`
- Line 27: `md(d)`
- Line 30: `main()`

## .cache/task8b_review/write_documents.py

**Purpose:** Task8B methodological document generator.

**Classification/status:** E,G; Historical experiment/helper retained; main guard present

**Inputs/outputs:** Saved review outputs -> decision/inference/direction/outline documents and output-hash metadata.

**Imports/dependencies (literal source):**

```python
from pathlib import Path
import json, hashlib
from datetime import datetime, timezone
import pandas as pd
from review import O, R, RUN, sha, md
import re
```

- Line 106: `finish()`

## scripts/audit_btc_momentum_research.py

**Purpose:** Independent positional feature/label, rank/correlation and boundary correctness audit.

**Classification/status:** E,F; Experiment entry point retained; not a running service or deployment

**Inputs/outputs:** Bounded Development CSV plus frozen pairs -> comparisons and stdout audit. Line-wise loader reads first OOS row text but does not parse its prices.

**Imports/dependencies (literal source):**

```python
from io import StringIO
from math import fsum, isfinite, sqrt
from pathlib import Path
from random import Random
import pandas as pd
import research_btc_momentum as experiment
from quant_research.data.models import validate_ohlcv
from quant_research.research.features import trailing_momentum
from quant_research.research.forward_returns import tradable_forward_return
from quant_research.research.periods import DEVELOPMENT, get_development_data
```

**Module constants/state:**

```python
PAIRS = ((4, 1), (16, 8), (96, 16))
TOLERANCE = 1e-12
SEED = 20261002
```

- Line 22: `explicit_values(data: pd.DataFrame, n: int, h: int) -> tuple[pd.Series, pd.Series]`
  Independent positional loops, without shifts or production helpers.
- Line 32: `average_ranks(values: list[float]) -> list[float]`
  Independent stable sort and explicit tie groups; no pandas rank calls.
- Line 48: `covariance_correlation(x: list[float], y: list[float]) -> float`
  Independent centered sums using math.fsum, without pandas corr.
- Line 58: `reference_spearman(x: pd.Series, y: pd.Series) -> float`
- Line 62: `comparison(expected: pd.Series, actual: pd.Series) -> tuple[float, int]`
  Compare positionally; index agreement is checked separately by the caller.
- Line 72: `load_development_only(path: Path) -> pd.DataFrame`
  Read this canonical chronological CSV without parsing any OOS prices.  Inspect the leading timestamp before retaining a row. Stop at the exclusive end; only Development text reaches pandas numeric parsing. No storage API supports bounded loading yet, so this audit uses a local in-memory buffer.
- Line 92: `main() -> int`

## scripts/backtest_btc_development.py

**Purpose:** Frozen Task7B-2B runner, source verification, tests, deterministic repeat, ledger audit and reporting.

**Classification/status:** C,E,F; Experiment entry point retained; not a running service or deployment

**Inputs/outputs:** Frozen files + exact Development CSV -> unique .cache/task7b2b_development/run_* directory with ledgers, tables, tests, hashes and report. Not a resumable generic engine.

**Imports/dependencies (literal source):**

```python
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter
import traceback
import numpy as np
import pandas as pd
from research_btc_momentum import DATASET_PATH
from research_btc_rolling_rank_reversal import load_development
from quant_research.backtest.config import DevelopmentBacktestConfig, FROZEN_DEVELOPMENT_CONFIG as C
from quant_research.backtest.development import SCENARIOS, prepare_development, replay
from quant_research.backtest.execution import FillModel
from quant_research.backtest.performance import calendar_equity, execution_metrics, performance_metrics
```

**Module constants/state:**

```python
ROOT = Path(__file__).resolve().parents[1]
REQUIRED_HASHES = {'docs/research/task7b2a_backtest_protocol.md': '2ed8c1ed99a2e0c158a07399bbfa9a6bb2232cdde6b8c73362bfc9a0b8a6619d', 'docs/research/task7b2a_config.json': '12dd75c63eba9051e868b3473219e989db3a3abad9592a7bea5650f42bf6f2f2'}
DEVELOPMENT_HASH = '5107dc17f2d0d234b013008bdc8afbe9ee769b97405fdc7c1fc5c4865bc1f551'
```

- Line 31: `sha(path: Path) -> str`
  For permitted source/artifact files only; never the mixed-period market CSV.
- Line 37: `verify_frozen(root: Path=ROOT) -> dict`
- Line 53: `write_json(path: Path, value: dict) -> None`
- Line 57: `audit_ledger(ledger: pd.DataFrame, alpha: pd.Series) -> dict`
  Independent vector identities, boundaries, aggregation and event checks.
- Line 117: `markdown(df: pd.DataFrame) -> str`
- Line 126: `report(out: Path, tables: dict, metadata: dict) -> str`
- Line 273: `main() -> None`

## scripts/benchmark_btc_momentum_bootstrap.py

**Purpose:** Preserved old arithmetic reference and optimized two-setting regression/runtime/memory benchmark.

**Classification/status:** E,F; Experiment entry point retained; not a running service or deployment

**Inputs/outputs:** Development sample N4,H1,L16/64,B1000 -> .cache/momentum_optimization NPZ arrays and benchmark.json; no full-grid benchmark.

**Imports/dependencies (literal source):**

```python
import hashlib
import json
from pathlib import Path
import platform
import sys
from time import perf_counter
import tracemalloc
import numpy as np
import pandas as pd
import research_btc_momentum_reliability as research
```

- Line 21: `reference_indices(size: int, length: int, rng: np.random.Generator) -> np.ndarray`
- Line 28: `reference_correlation(x: np.ndarray, y: np.ndarray, counts: np.ndarray) -> float`
- Line 36: `reference_ranks(codes: np.ndarray, counts: np.ndarray) -> np.ndarray`
- Line 42: `reference_bootstrap(sample: pd.DataFrame, length: int, replications: int=1000, seed: int=20261002) -> np.ndarray`
  Frozen pre-optimization bootstrap for numerical and timing comparison.
- Line 66: `main() -> None`

## scripts/download_btc_dataset.py

**Purpose:** BTC-only public historical download orchestration.

**Classification/status:** E; Experiment entry point retained; not a running service or deployment

**Inputs/outputs:** 2020-01-01 through2026-07-01,15m/1h -> data/market/binance/usdm/BTCUSDT CSVs and gap summaries. Includes OOS range; not authorized to run now.

**Imports/dependencies (literal source):**

```python
from pathlib import Path
import pandas as pd
from quant_research.data.downloader import download_ohlcv
from quant_research.data.models import validate_ohlcv
from quant_research.data.storage import load_ohlcv, save_ohlcv
```

**Module constants/state:**

```python
SYMBOL = 'BTCUSDT'
START_TIME = pd.Timestamp('2020-01-01 00:00:00', tz='UTC')
END_TIME = pd.Timestamp('2026-07-01 00:00:00', tz='UTC')
INTERVALS = {'15m': pd.Timedelta(minutes=15), '1h': pd.Timedelta(hours=1)}
OUTPUT_DIRECTORY = Path(__file__).resolve().parents[1] / 'data' / 'market' / 'binance' / 'usdm' / SYMBOL
```

- Line 28: `timestamp_gaps(timestamps: pd.Series, expected: pd.Timedelta) -> pd.DataFrame`
  Find consecutive open-time differences unequal to the expected interval.
- Line 39: `main() -> None`
  Download, report, save, and verify each interval sequentially.

## scripts/momentum_reliability_checkpoint.py

**Purpose:** Single-writer atomic setting checkpoints specialized to raw-momentum reliability.

**Classification/status:** A,E; Script helper imported by experiments

**Inputs/outputs:** Development frame + config/source identity + samples/callbacks -> manifest, N*_H*_L*.json and deterministic ordered results. Rejects stale/malformed entries.

**Imports/dependencies (literal source):**

```python
import hashlib
import json
import os
from pathlib import Path
import platform
import tempfile
import numpy as np
import pandas as pd
from quant_research.research.periods import DEVELOPMENT
import sys
```

**Module constants/state:**

```python
SCHEMA = 1
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CACHE = ROOT / '.cache/momentum_reliability'
SOURCE_FILES = ('scripts/momentum_reliability_checkpoint.py', 'scripts/research_btc_momentum_reliability.py', 'scripts/audit_btc_momentum_research.py', 'scripts/research_btc_momentum.py', 'src/quant_research/research/features.py', 'src/quant_research/research/forward_returns.py', 'src/quant_research/research/periods.py', 'src/quant_research/data/models.py')
```

- Line 39: `fingerprint(config: dict) -> str`
- Line 44: `configuration(data: pd.DataFrame, dataset: Path, lookbacks: tuple, horizons: tuple, lengths: tuple, replications: int, seed: int) -> dict`
  Hash only already-loaded Development values; never read the market CSV.
- Line 67: `atomic_json(path: Path, value: dict) -> None`
  A failed or interrupted write cannot publish a completed setting.
- Line 83: `read_json(path: Path) -> dict`
- Line 93: `validate_result(record: dict, key: tuple, identity: str, replications: int) -> None`
- Line 113: `run_settings(samples: dict, config: dict, cache: Path, bootstrap, original_ic) -> list[dict]`
  Validate all saved settings before computing any; return in grid order.  Progress goes to stderr so the scientific stdout report is identical on fresh and resumed runs. Only complete settings are committed. Single writer.

## scripts/research_btc_alpha_bootstrap_pilot.py

**Purpose:** Nine-cell Task6B3A paired block-length sensitivity pilot.

**Classification/status:** B,E; Experiment entry point retained; not a running service or deployment

**Inputs/outputs:** Development plus exact Task6A/6B1 references ->36 settings,36000 replicate rows, sensitivity CSVs, metadata/report; conditional fixed bins, re-ranked Spearman.

**Imports/dependencies (literal source):**

```python
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
from time import perf_counter
import numpy as np
import pandas as pd
from research_btc_alpha_magnitude import quintile_membership, quintile_magnitude
from research_btc_rolling_rank_reversal import BARS_PER_DAY, DATASET_PATH, DEVELOPMENT, ROOT, alpha_summary, get_development_data, load_development, markdown, rolling_rank_reversal_alpha, trailing_momentum, tradable_forward_return
from research_btc_momentum_reliability import moving_block_indices, resampled_ranks, _centered_correlation
```

**Module constants/state:**

```python
PILOT_CELLS = ((4, 30, 1), (4, 180, 16), (4, 365, 4), (16, 30, 16), (16, 180, 4), (16, 365, 1), (96, 30, 4), (96, 180, 1), (96, 365, 16))
BLOCK_LENGTHS = (64, 256, 1024, 4096)
B = 1000
SEED = 20261002
REFERENCE = ROOT / '.cache/task6b1_magnitude/run_20261008T080832Z'
TASK6A = ROOT / '.cache/task6a_rolling_rank/run_20261007T094924Z'
```

- Line 33: `prepare_samples(data: pd.DataFrame) -> dict`
- Line 61: `bootstrap_statistics(sample: pd.DataFrame, length: int, replications: int=B, seed: int=SEED) -> pd.DataFrame`
  Exact multiset statistics; one common index draw for alpha, target and bin.  Frequency weighting changes neither the expanded-sample ranks nor means. Undefined statistics remain NaN independently; no redraw or replacement.
- Line 99: `percentile_summary(values: pd.Series) -> dict`
  Linear 2.5/97.5 percentiles of valid draws; report invalid count explicitly.
- Line 112: `sensitivity_table(results: pd.DataFrame) -> pd.DataFrame`
- Line 128: `main(output: Path) -> None`

## scripts/research_btc_alpha_diagnostics.py

**Purpose:** Task6B2 distribution/tail and sparse-lag dependence surface.

**Classification/status:** B,E; Experiment entry point retained; not a running service or deployment

**Inputs/outputs:** Development and hard-coded Task6B1 reference ->100-cell/500-year/3300-lag rows, exact reference checks, CSVs/report.

**Imports/dependencies (literal source):**

```python
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
from time import perf_counter
import numpy as np
import pandas as pd
from research_btc_alpha_magnitude import quintile_membership
from research_btc_rolling_rank_reversal import BARS_PER_DAY, DATASET_PATH, DEVELOPMENT, HORIZONS, LOOKBACKS, ROOT, WINDOW_DAYS, YEARS, get_development_data, load_development, markdown, rolling_rank_reversal_alpha, trailing_momentum, tradable_forward_return
from quant_research.research.distribution_diagnostics import LAGS, distribution_pair, lag_autocorrelation, rank_contribution
```

**Module constants/state:**

```python
REFERENCE = ROOT / '.cache/task6b1_magnitude/run_20261008T080832Z'
KEYS = ['N', 'W_days', 'W', 'H']
```

- Line 28: `diagnostic_tables(data: pd.DataFrame, progress: bool=False) -> tuple`
- Line 70: `tail_summary(table: pd.DataFrame, keys: list[str]) -> pd.DataFrame`
- Line 91: `dependence_summary(table: pd.DataFrame, keys: list[str]) -> pd.DataFrame`
- Line 102: `distribution_summary(table: pd.DataFrame) -> pd.DataFrame`
- Line 118: `compare_reference(full: pd.DataFrame, yearly: pd.DataFrame, reference: Path) -> pd.DataFrame`
  Report every comparison, including unavailable differences; never overwrite a result.
- Line 136: `main(output: Path) -> None`

## scripts/research_btc_alpha_magnitude.py

**Purpose:** Task6B1 ordinary mean/sign contrasts with global annual quintile memberships.

**Classification/status:** B,E; Experiment entry point retained; not a running service or deployment

**Inputs/outputs:** Development -> full100-cell,yearly500-cell and grouped magnitude tables; output directory/metadata/report. Exposes shared quintile helpers from a script.

**Imports/dependencies (literal source):**

```python
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
from time import perf_counter
import numpy as np
import pandas as pd
from research_btc_rolling_rank_reversal import BARS_PER_DAY, DATASET_PATH, DEVELOPMENT, HORIZONS, LOOKBACKS, ROOT, WINDOW_DAYS, YEARS, alpha_quantiles, alpha_summary, get_development_data, load_development, markdown, rolling_rank_reversal_alpha, trailing_momentum, tradable_forward_return
```

- Line 21: `quintile_membership(pairs: pd.DataFrame) -> tuple[pd.Series, str]`
  Exactly Task 6A's qcut semantics, with explicit unavailable membership.
- Line 32: `quintile_magnitude(pairs: pd.DataFrame, membership: pd.Series) -> dict`
  Use supplied full-sample bins, including for annual subsets; never refit.
- Line 46: `sign_magnitude(pairs: pd.DataFrame) -> dict`
  Zero alpha is accounted separately; zero targets remain in all means.
- Line 60: `magnitude_tables(data: pd.DataFrame, progress: bool=False) -> tuple[pd.DataFrame, pd.DataFrame]`
  Slice first, then evaluate the frozen N/W/H surface in its original order.
- Line 106: `grouped_summary(table: pd.DataFrame, keys: list[str]) -> pd.DataFrame`
- Line 127: `main(output: Path) -> None`

## scripts/research_btc_momentum.py

**Purpose:** Original fixed25-cell raw-momentum descriptive experiment and common grid/statistics.

**Classification/status:** B,E; Experiment entry point retained; not a running service or deployment

**Inputs/outputs:** Full CSV via load_ohlcv then Development slice -> paired,IC,quintile,year tables printed to stdout. Its main loads all periods before slicing.

**Imports/dependencies (literal source):**

```python
from pathlib import Path
import pandas as pd
from quant_research.data.storage import load_ohlcv
from quant_research.research.features import trailing_momentum
from quant_research.research.forward_returns import tradable_forward_return
from quant_research.research.periods import DEVELOPMENT, get_development_data
```

**Module constants/state:**

```python
LOOKBACKS = (4, 8, 16, 32, 96)
HORIZONS = (1, 2, 4, 8, 16)
YEARS = tuple(range(DEVELOPMENT.start.year, DEVELOPMENT.end.year))
DATASET_PATH = Path(__file__).resolve().parents[1] / 'data/market/binance/usdm/BTCUSDT/BTCUSDT_15m.csv'
```

- Line 22: `paired_observations(timestamps: pd.Series, feature: pd.Series, target: pd.Series) -> pd.DataFrame`
  Align by signal-row index and remove only unavailable feature/target pairs.
- Line 33: `summarize(pairs: pd.DataFrame) -> dict[str, int | float]`
  Descriptive statistics on available pairs; undefined statistics are NaN.
- Line 57: `quantile_summary(pairs: pd.DataFrame) -> dict[str, object]`
  Five value-based quintiles; report unavailable edges without splitting ties.
- Line 78: `research_tables(canonical: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]`
  Slice Development BEFORE either primitive, then report the fixed grid.
- Line 105: `main() -> None`
  Load the 15m CSV, run the fixed Development experiment, print all tables.

## scripts/research_btc_momentum_reliability.py

**Purpose:** Raw-momentum annual/offset diagnostics and optimized paired block bootstrap.

**Classification/status:** A,B,E; Experiment entry point retained; not a running service or deployment

**Inputs/outputs:** Bounded Development ->25 samples,75 persisted N/H/L settings,stdout report; B1000,L16/64/256,seed20261002.

**Imports/dependencies (literal source):**

```python
import numpy as np
import pandas as pd
from audit_btc_momentum_research import load_development_only
from momentum_reliability_checkpoint import DEFAULT_CACHE, configuration, run_settings
from research_btc_momentum import DATASET_PATH, LOOKBACKS, HORIZONS, YEARS
from quant_research.research.features import trailing_momentum
from quant_research.research.forward_returns import tradable_forward_return
from quant_research.research.periods import DEVELOPMENT, get_development_data
```

**Module constants/state:**

```python
SEED = 20261002
B = 1000
BLOCK_LENGTHS = (16, 64, 256)
```

- Line 19: `ic(sample: pd.DataFrame) -> dict[str, float | int]`
- Line 28: `year_table(sample: pd.DataFrame) -> pd.DataFrame`
  Assign observations by signal year, not target year.
- Line 36: `offset_samples(sample: pd.DataFrame, horizon: int) -> list[pd.DataFrame]`
  Use original signal positions, never renumber the filtered sample.  Signal t covers bars t+1 through t+H. The next signal t+H covers t+H+1 through t+2H: disjoint target bars. Features can remain dependent.
- Line 45: `moving_block_indices(size: int, length: int, rng: np.random.Generator) -> np.ndarray`
  Non-circular blocks with replacement; truncate the final block only.
- Line 53: `weighted_correlation(x: np.ndarray, y: np.ndarray, counts: np.ndarray) -> float`
  Correlation of the expanded sample represented by frequency weights.
- Line 61: `_centered_correlation(dx: np.ndarray, dy: np.ndarray, counts: np.ndarray) -> float`
  Fuse weighted centered products without allocating product arrays.  Keep centered sums rather than subtracting large raw second moments. optimize=False uses direct contractions, not BLAS/multithreaded dot paths.
- Line 74: `resampled_ranks(codes: np.ndarray, counts: np.ndarray) -> np.ndarray`
  Exact average ranks for each value in the resampled multiset.  Sorted unique-value codes are fixed, but frequencies and thus ranks are recomputed every replication. Zero-frequency values have zero weight.
- Line 88: `bootstrap_ics(sample: pd.DataFrame, length: int, replications: int=B, seed: int=SEED) -> np.ndarray`
  Moving-block Pearson/Spearman draws; exact frequency-weighted calculation.  Each call resets the seeded generator, making N/H/L settings reproducible regardless of execution order. This is not a circular or iid bootstrap. Undefined draws raise an error rather than being silently discarded.
- Line 121: `stability(table: pd.DataFrame, unit: str) -> dict[str, int | float]`
- Line 133: `prepare_samples(data: pd.DataFrame) -> dict[tuple[int, int], pd.DataFrame]`
- Line 155: `print_table(title: str, table: pd.DataFrame) -> None`
- Line 160: `main() -> None`

## scripts/research_btc_rolling_rank_reversal.py

**Purpose:** Task6A rolling reversal surface, strict bounded loader and reusable report helpers.

**Classification/status:** B,E; Experiment entry point retained; not a running service or deployment

**Inputs/outputs:** Timestamp-first CSV -> exact Development calendar ->100-cell alpha/target diagnostics and run_* CSVs/metadata/report. Later scripts import many helpers/constants from here.

**Imports/dependencies (literal source):**

```python
from datetime import datetime, timezone
import hashlib
from io import StringIO
import json
from pathlib import Path
import platform
import sys
from time import perf_counter
import numpy as np
import pandas as pd
from research_btc_momentum import DATASET_PATH, LOOKBACKS, HORIZONS, YEARS, summarize, quantile_summary
from quant_research.research.features import trailing_momentum
from quant_research.research.forward_returns import tradable_forward_return
from quant_research.research.periods import DEVELOPMENT, get_development_data
from quant_research.research.rolling_rank import rolling_rank_reversal_alpha
```

**Module constants/state:**

```python
WINDOW_DAYS = (30, 90, 180, 365)
BARS_PER_DAY = 96
ROOT = Path(__file__).resolve().parents[1]
```

- Line 26: `load_development(path: Path) -> pd.DataFrame`
  Read only through the last expected Development candle, not the next row.  Timestamp-first parsing prevents any out-of-period price suffix from entering numeric parsing. On the complete canonical dataset the loader stops at the final 2024 bar without requesting even the next row's timestamp.
- Line 75: `alpha_summary(pairs: pd.DataFrame) -> dict`
  Reuse established pairwise statistics with alpha as the explanatory value.  Column renaming is only an adapter to the existing descriptive functions; no raw momentum alternative is evaluated. Sign baselines use the exact same eligible rows as the hit rate. Report unconditional target signs separately.
- Line 100: `alpha_quantiles(pairs: pd.DataFrame) -> dict`
- Line 109: `research_tables(data: pd.DataFrame, progress: bool=False) -> tuple`
- Line 146: `surface_summary(table: pd.DataFrame, keys: list[str]) -> pd.DataFrame`
- Line 162: `markdown(table: pd.DataFrame) -> str`
- Line 171: `main(output: Path) -> None`

## scripts/validate_btc_reversal.py

**Purpose:** Dedicated one-protocol raw-momentum Validation runner, not a generic validation framework.

**Classification/status:** B,E,F; Experiment entry point retained; not a running service or deployment

**Inputs/outputs:** Hash-locked protocol + authorized2025 CSV slice ->25-cell classification and secondary results. Source reviewed only; no OOS observations read.

**Imports/dependencies (literal source):**

```python
from datetime import datetime, timezone
import hashlib
from io import StringIO
import json
from pathlib import Path
import platform
import sys
from time import perf_counter
import numpy as np
import pandas as pd
import momentum_reliability_checkpoint as checkpoint
from research_btc_momentum_reliability import B, SEED, BLOCK_LENGTHS, bootstrap_ics, ic
from research_btc_momentum import DATASET_PATH, LOOKBACKS, HORIZONS
from quant_research.research.features import trailing_momentum
from quant_research.research.forward_returns import tradable_forward_return
from quant_research.research.periods import VALIDATION_OOS, get_validation_data
```

**Module constants/state:**

```python
ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / 'docs/research/btc_reversal_validation_protocol_v1.md'
EXPECTED_HASH = '9776d4d4d1014c6adcbdd359b9ec584e95596e9b0e31880c9da7c745fdd1c74b'
```

- Line 27: `verify_protocol(path: Path=PROTOCOL) -> str`
- Line 34: `load_validation_only(path: Path) -> pd.DataFrame`
  Consume timestamps separately; never request the Final OOS price suffix.  Assumes the canonical CSV's timestamp-first, chronological format. Earlier period price text is discarded without numeric parsing. Only retained 2025 rows reach pandas. At the upper boundary, stop immediately after timestamp.
- Line 76: `prepare_validation(data: pd.DataFrame) -> dict`
  Require the complete frozen calendar; no warmup, tail extension or repair.
- Line 102: `classify(spearman: np.ndarray) -> tuple[int, str]`
- Line 111: `markdown(table: pd.DataFrame) -> str`
- Line 120: `main(output: Path) -> None`

## src/quant_research/__init__.py

**Purpose:** Personal quantitative research package.

**Classification/status:** H; Package namespace marker

**Inputs/outputs:** Namespace marker; no exports or IO.

**Imports/dependencies (literal source):**

```python
```

No functions/classes; docstring-only namespace.


## src/quant_research/backtest/__init__.py

**Purpose:** Synthetic execution/accounting; no data loading or strategy calculations.

**Classification/status:** D; Package namespace marker

**Inputs/outputs:** Namespace marker; no exports or IO.

**Imports/dependencies (literal source):**

```python
```

No functions/classes; docstring-only namespace.


## src/quant_research/backtest/config.py

**Purpose:** Strict single-experiment frozen dataclass, JSON serialization and identity.

**Classification/status:** C,D,H; Shared imported implementation

**Inputs/outputs:** Only exact default values accepted; canonical JSON and SHA-256 returned; no market IO. Not a parameterizable research configuration.

**Imports/dependencies (literal source):**

```python
from dataclasses import asdict, dataclass, fields
import hashlib
import json
```

**Module constants/state:**

```python
FROZEN_DEVELOPMENT_CONFIG = DevelopmentBacktestConfig()
```

- Line 9: `class DevelopmentBacktestConfig`
  Record fields: `protocol_id: str = 'task7b2a-development-v1'`; `instrument: str = 'Binance USD-M BTCUSDT perpetual'`; `period_start: str = '2020-01-01T00:00:00+00:00'`; `period_end_exclusive: str = '2025-01-01T00:00:00+00:00'`; `bar_minutes: int = 15`; `N: int = 16`; `W_days: int = 90`; `W: int = 8640`; `alpha_definition: str = '1-2*previous_W_valid_midrank_percentile_excluding_current'`; `target_mapping: str = 'identity'`; `initial_equity_usdt: float = 100000.0`; `initial_quantity_btc: float = 0.0`; `maximum_absolute_target_weight: float = 1.0`; `additional_leverage: float = 1.0`; `external_cash_flows: str = 'none'`; `quantity_units: str = 'BTC_equivalent_linear_USDT_unit_multiplier'`; `sizing: str = 'target_weight*execution_open_pre_trade_equity/execution_open'`; `signal_availability: str = 'after_signal_bar_close'`; `execution_timing: str = 'next_bar_open_after_close_event'`; `rebalancing: str = 'every_completed_bar_no_threshold_no_small_order_suppression'`; `warmup_policy: str = 'previous_W_valid_observations_no_pre_period_history'`; `unavailable_target: str = 'no_new_decision_preserve_actual_holdings'`; `zero_target: str = 'explicit_flat'`; `invalid_data_policy: str = 'fail_no_filling_or_gap_skipping'`; `terminal_policy: str = 'flat_at_last_in_period_open_override_alpha'`; `nonpositive_equity: str = 'existing_engine_latched_halt_no_invented_liquidation'`; `taker_fee_rate: float = 0.0004`; `fee_provenance: str = 'hypothetical_research_assumption_not_historical_exchange_schedule'`; `slippage_scenarios_bps: tuple[float, ...] = (1.0, 0.0, 2.0)`; `primary_slippage_bps: float = 1.0`; `sensitivity_slippage_bps: tuple[float, ...] = (0.0, 2.0)`; `slippage_pricing: str = 'adverse_buy_plus_sell_minus_reference_bps'`; `funding_policy: str = 'excluded_unverified_not_historical_zero'`; `result_label: str = 'excluding funding'`; `adjusted_result_label: str = 'trading-cost-adjusted, excluding funding'`; `gross_result_label: str = 'gross before trading costs, excluding funding'`; `fill_fraction: float = 1.0`; `execution_style: str = 'taker_full_fill_no_liquidity_constraints'`; `quantity_rounding: str = 'none'`; `minimum_notional: float = 0.0`; `minimum_trade_quantity: float = 0.0`; `rejection_policy: str = 'invalid_state_protections_only'`; `excluded_mechanics: tuple[str, ...] = ('funding', 'margin_interest', 'margin_calls', 'liquidation')`; `gross_method: str = 'same_actual_quantity_path_add_back_cumulative_fees_and_slippage'`; `valuation: str = 'bar_close_mark_after_that_bars_open_fills'`; `return_aggregation: str = 'equity_ratios_compounded_by_UTC_signal_bar_open_calendar'`; `evaluation_windows: tuple[str, ...] = ('full_development_primary', 'post_warmup_supplement')`; `sharpe: str = 'daily_mean_over_sample_std_times_sqrt365_zero_benchmark_descriptive'`; `turnover: str = 'sum_abs_executed_notional_over_positive_pre_fill_equity_one_way'`; `exposure_sampling: str = 'equal_time_post_open_rows_full_and_active_windows'`; `tail_fractions: tuple[float, ...] = (0.01, 0.05)`; `tail_convention: str = 'worst_ceil_fraction_times_daily_count_no_trimming_of_equity'`; `daily_quantiles: tuple[float, ...] = (0.01, 0.05, 0.1, 0.5, 0.9, 0.95, 0.99)`; `quantile_method: str = 'linear'`; `metrics: tuple[str, ...] = ('gross_pnl_return', 'trading_cost_adjusted_pnl_return_excluding_funding', 'cumulative_equity', 'annualized_daily_sharpe', 'maximum_drawdown', 'annual_returns', 'monthly_returns', 'executed_notional', 'turnover', 'nonzero_fill_count', 'mean_median_absolute_target_weight', 'mean_median_absolute_realized_exposure', 'long_short_exposure_and_contribution', 'cumulative_fees', 'cumulative_slippage', 'worst_daily_return', 'largest_drawdown_period', 'daily_return_distribution', 'tail_loss_diagnostics', 'equity_halt_events')`; `development_review: str = 'primary_and_2bps_positive_plus_integrity_cost_risk_turnover_tail_review'`; `holdout_access: str = 'blocked_pending_separate_freeze_risk_budget_and_funding_review'`; `risk_budget_status: str = 'owner_numeric_limits_unsupplied_do_not_infer_from_results'`
- Line 77: `__post_init__(self) -> None`
- Line 87: `to_json(self) -> str`
  Canonical UTF-8 JSON text: sorted keys, two spaces, trailing LF.
- Line 91: `fingerprint(self) -> str`
- Line 95: `from_json(cls, text: str) -> 'DevelopmentBacktestConfig'`

## src/quant_research/backtest/development.py

**Purpose:** Frozen alpha preparation, candle adapter, every-open replay and independent accounting checks.

**Classification/status:** B,C,D; Shared imported implementation

**Inputs/outputs:** Complete Development OHLCV -> validated data/alpha; invented or permitted candles + aligned targets + FillModel -> rich bar ledger DataFrame. Hard-wired frozen config and terminal flattening.

**Imports/dependencies (literal source):**

```python
from collections.abc import Callable
import numpy as np
import pandas as pd
from quant_research.data.models import validate_ohlcv
from quant_research.research.features import trailing_momentum
from quant_research.research.periods import DEVELOPMENT, get_development_data
from quant_research.research.rolling_rank import rolling_rank_reversal_alpha
from .config import FROZEN_DEVELOPMENT_CONFIG as C
from .execution import FillModel, TargetDecision
from .ledger import SyntheticEngine
```

**Module constants/state:**

```python
SCENARIOS = (('primary', C.taker_fee_rate, C.primary_slippage_bps), ('low_slippage', C.taker_fee_rate, C.sensitivity_slippage_bps[0]), ('high_slippage', C.taker_fee_rate, C.sensitivity_slippage_bps[1]), ('gross_reference', 0.0, 0.0))
```

- Line 32: `checked_candles(data: pd.DataFrame) -> pd.DataFrame`
  Validate without filling, dropping or silently sorting any candle.
- Line 49: `prepare_development(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]`
  Require the entire permitted calendar before computing the frozen alpha.  Caller must use the timestamp-first Development loader. This is an additional guard, not permission to first load a mixed-period dataset into memory.
- Line 73: `replay(data: pd.DataFrame, targets: pd.Series, model: FillModel, progress: Callable[[int], None] | None=None) -> pd.DataFrame`
  Replay supplied causal targets, including a last-open terminal override.  Small invented inputs are supported for integration tests. The historical runner must call prepare_development first. No IO, future-bar sizing, funding, alternate execution/accounting model or research-label returns.

## src/quant_research/backtest/execution.py

**Purpose:** Target-to-order conversion and deterministic signed taker fills.

**Classification/status:** D; Shared imported implementation

**Inputs/outputs:** UTC TargetDecision, positive equity/open/current quantity -> Order or None -> Fill or None given model and supplied fill fraction. Fixed15m timing, [-1,1] targets.

**Imports/dependencies (literal source):**

```python
from dataclasses import dataclass
from datetime import datetime, timedelta
import math
from numbers import Real
```

**Module constants/state:**

```python
BAR = timedelta(minutes=15)
```

- Line 11: `finite(value: float, name: str) -> float`
- Line 23: `positive(value: float, name: str) -> float`
- Line 30: `utc_time(value: datetime, *, bar_open: bool=False) -> None`
- Line 37: `target_weight(value: float | None) -> float | None`
  None/NaN is unavailable, not zero. Infinity is invalid.
- Line 54: `class TargetDecision`
  Record fields: `signal_bar_open: datetime`; `weight: float | None`
- Line 58: `__post_init__(self) -> None`
- Line 63: `available_at(self) -> datetime`
- Line 68: `class Order`
  Record fields: `timestamp: datetime`; `decision: TargetDecision`; `target_qty: float`; `quantity: float`; `reference_price: float`; `pre_trade_equity: float`
- Line 76: `__post_init__(self) -> None`
- Line 88: `target_quantity(weight: float, equity: float, price: float) -> float`
- Line 95: `make_order(decision: TargetDecision, timestamp: datetime, equity: float, reference_price: float, current_qty: float) -> Order | None`
- Line 113: `class FillModel`
  Record fields: `taker_fee_rate: float`; `slippage_bps: float`
- Line 117: `__post_init__(self) -> None`
- Line 127: `class Fill`
  Record fields: `timestamp: datetime`; `quantity: float`; `price: float`; `reference_price: float`; `fee: float`
- Line 134: `__post_init__(self) -> None`
- Line 144: `slippage_impact(self) -> float`
- Line 148: `price_fill(order: Order, model: FillModel, fraction: float=1.0) -> Fill | None`
  Fraction is an externally supplied synthetic outcome, not a liquidity estimate.

## src/quant_research/backtest/ledger.py

**Purpose:** Immutable linear-perpetual account records and mutable in-memory event engine.

**Classification/status:** D; Shared imported implementation

**Inputs/outputs:** Open price/time, optional decision/funding/fill fraction -> committed Account and LedgerRow. No alpha, file IO, margin or liquidation.

**Imports/dependencies (literal source):**

```python
from dataclasses import dataclass, replace
from datetime import datetime
from .execution import Fill, FillModel, Order, TargetDecision, finite, make_order, positive, price_fill, utc_time
```

- Line 12: `class Account`
  Record fields: `initial_equity: float`; `quantity: float = 0.0`; `entry_price: float = 0.0`; `realized_pnl: float = 0.0`; `fees: float = 0.0`; `slippage: float = 0.0`; `funding: float = 0.0`
- Line 21: `__post_init__(self) -> None`
- Line 30: `cash(self) -> float`
- Line 33: `unrealized(self, mark: float) -> float`
- Line 36: `equity(self, mark: float) -> float`
- Line 40: `apply_fill(account: Account, fill: Fill) -> Account`
  Average cost basis; realize closure before opening an opposite residual.  Opening notional is not withdrawn. Slippage is embedded in fill prices; its separate attribution is never deducted again.
- Line 66: `class FundingEvent`
  Record fields: `event_id: str`; `timestamp: datetime`; `cash_per_signed_btc: float`
- Line 71: `__post_init__(self) -> None`
- Line 79: `class FundingPosting`
  Record fields: `event: FundingEvent`; `held_quantity: float`; `cash_flow: float`
- Line 85: `apply_funding(account: Account, event: FundingEvent) -> tuple[Account, FundingPosting]`
  Positive cash-per-signed-BTC credits longs and debits shorts; inverse if negative.
- Line 92: `class LedgerRow`
  Record fields: `timestamp: datetime`; `signal_bar_open: datetime | None`; `decision_available_at: datetime | None`; `mark_price: float`; `pre_trade_equity: float`; `cash_balance: float`; `quantity: float`; `entry_price: float`; `realized_pnl: float`; `unrealized_pnl: float`; `cumulative_fees: float`; `cumulative_slippage: float`; `cumulative_funding: float`; `equity: float`; `gross_notional: float`; `signed_notional: float`; `target_weight: float | None`; `actual_weight: float | None`; `order: Order | None`; `fill: Fill | None`; `cancelled_quantity: float`; `funding_postings: tuple[FundingPosting, ...]`; `status: str`; `halted: bool`
- Line 119: `class SyntheticEngine`
  No file IO, alpha, margin or liquidation. Events are explicit and ordered.  Funding in (previous open, this open] uses holdings from that interval, before this fill. Invalid input leaves state and consumed event IDs intact.
- Line 126: `__init__(self, initial_equity: float, fill_model: FillModel)`
- Line 134: `account(self) -> Account`
- Line 138: `rows(self) -> tuple[LedgerRow, ...]`
- Line 141: `open(self, timestamp: datetime, price: float, decision: TargetDecision | None=None, *, funding_events: tuple[FundingEvent, ...]=(), fill_fraction: float=1.0) -> LedgerRow`

## src/quant_research/backtest/performance.py

**Purpose:** Frozen ledger-to-metrics analytics, separate from signal and execution decisions.

**Classification/status:** C,D; Shared imported implementation

**Inputs/outputs:** Ledger and equity-column/window -> calendar DataFrames and metric dictionaries; fixed100000 baseline,15m close times,365 annualization and configured percentiles.

**Imports/dependencies (literal source):**

```python
import math
import numpy as np
import pandas as pd
from .config import FROZEN_DEVELOPMENT_CONFIG as C
```

- Line 11: `calendar_equity(ledger: pd.DataFrame, equity_column: str, frequency: str) -> pd.DataFrame`
  Boundary ratios equal compounded bar returns; group by UTC bar OPEN.  Once any close is nonpositive, that period and all subsequent return summaries are unavailable. Equity/cost evidence is always retained.
- Line 36: `drawdown(equity: np.ndarray, timestamps: pd.Series) -> dict`
- Line 56: `performance_metrics(ledger: pd.DataFrame, equity_column: str, *, supplemental_cagr: bool=False) -> dict`
  Full window starts at 100000; active window starts flat at the same capital.  CAGR is optional, supplemental reporting only: (end/start) ** (365 / elapsed days) - 1, with exact 15-minute endpoints. It is absent from the frozen spec.
- Line 95: `execution_metrics(ledger: pd.DataFrame) -> dict`

## src/quant_research/data/__init__.py

**Purpose:** Exchange-independent market-data definitions and validation.

**Classification/status:** A; Package namespace marker

**Inputs/outputs:** Namespace marker; no exports or IO.

**Imports/dependencies (literal source):**

```python
```

No functions/classes; docstring-only namespace.


## src/quant_research/data/binance.py

**Purpose:** Public Binance USD-M one-page kline adapter (exchange-specific infrastructure).

**Classification/status:** A; Shared imported implementation

**Inputs/outputs:** Symbol,15m/1h,limit,millisecond bounds -> canonical DataFrame; network IO via urllib; may include incomplete candles.

**Imports/dependencies (literal source):**

```python
import json
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen
import pandas as pd
from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv
```

**Module constants/state:**

```python
BASE_URL = 'https://fapi.binance.com'
KLINES_ENDPOINT = '/fapi/v1/klines'
REQUEST_TIMEOUT_SECONDS = 10
SUPPORTED_INTERVALS = ('15m', '1h')
```

- Line 20: `fetch_klines(symbol: str, interval: str, limit: int=500, start_time: int | None=None, end_time: int | None=None) -> pd.DataFrame`
  Fetch one batch of candles without authentication or pagination.  Time bounds are nonnegative integer Unix milliseconds. Omitted bounds use Binance's defaults (the latest candles when both are omitted). Symbols are stripped and uppercased. Only 15m and 1h intervals are supported in V1.  Returned timestamps denote candle OPEN time in UTC. The response may include an unfinished candle; this function does not filter for closed candles. Empty responses return a typed, empty canonical DataFrame.  Raises:     ValueError: For invalid inputs or malformed/invalid candle data.     RuntimeError: For HTTP, network, or Binance API failures.

## src/quant_research/data/downloader.py

**Purpose:** Paginate adapter and normalize page overlap.

**Classification/status:** A; Shared imported implementation

**Inputs/outputs:** UTC half-open bounds -> concatenated, filtered, first-duplicate-kept and sorted DataFrame; network via adapter. No filling of missing bars.

**Imports/dependencies (literal source):**

```python
from datetime import datetime
import pandas as pd
from quant_research.data.binance import fetch_klines
from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv
```

**Module constants/state:**

```python
PAGE_SIZE = 500
```

- Line 14: `download_ohlcv(symbol: str, interval: str, start_time: datetime, end_time: datetime) -> pd.DataFrame`
  Return candles with open times in [start_time, end_time).  Bounds must be UTC-aware datetime objects (including pandas Timestamps), at or after the Unix epoch and representable at nanosecond precision. Symbol and interval validation is delegated to the existing adapter.  Continue until the requested bound is reached or an empty page is returned, even after short pages. Overlapping timestamps keep the first occurrence. No missing candles are synthesized and no completed-candle policy is applied. An empty page ends collection; it does not certify gap-free market history.  Raises:     ValueError: For invalid bounds or invalid canonical data.     RuntimeError: If pagination makes no progress or the adapter fails.

## src/quant_research/data/models.py

**Purpose:** Shared canonical OHLCV schema and copy-returning validator.

**Classification/status:** A; Shared imported implementation

**Inputs/outputs:** DataFrame -> independent canonical DataFrame or ValueError. No IO. Does not enforce spacing, positive prices, or universal finiteness.

**Imports/dependencies (literal source):**

```python
import pandas as pd
from pandas.api.types import is_bool_dtype, is_complex_dtype, is_numeric_dtype
```

**Module constants/state:**

```python
OHLCV_COLUMNS = ('timestamp', 'open', 'high', 'low', 'close', 'volume')
```

- Line 10: `validate_ohlcv(data: pd.DataFrame) -> pd.DataFrame`
  Validate candles and return an independent copy in canonical column order.  Require exactly the canonical columns, a timezone-aware UTC datetime column, ascending unique timestamps, and real numeric OHLCV columns without missing values. Numeric strings, booleans, and complex numbers are not accepted. Rows are never sorted, deduplicated, or repaired. Empty frames are allowed if they have the required columns and dtypes. The input is never modified.  Each timestamp denotes candle OPEN time. The caller must ensure this semantic meaning; it cannot be inferred from the values alone. A candle's completed OHLCV values are not available at its open time.  Raises:     ValueError: If the input violates the canonical schema.

## src/quant_research/data/storage.py

**Purpose:** Local canonical CSV persistence.

**Classification/status:** A; Shared imported implementation

**Inputs/outputs:** DataFrame/path -> UTF-8 CSV; path -> fully loaded validated DataFrame. Existing destination may be replaced; no bounded loader.

**Imports/dependencies (literal source):**

```python
from pathlib import Path
import warnings
import pandas as pd
from quant_research.data.models import OHLCV_COLUMNS, validate_ohlcv
```

- Line 11: `save_ohlcv(df: pd.DataFrame, path: Path | str) -> None`
  Validate and write one local UTF-8 CSV file, creating parent directories.  The input is not mutated. Only canonical columns are stored; the DataFrame index is not part of the schema and is omitted. An existing file is replaced. Invalid data raises ValueError before any directories or files are written. Filesystem failures raise OSError with the destination path.
- Line 30: `load_ohlcv(path: Path | str) -> pd.DataFrame`
  Read and validate one local CSV file in canonical column order.  Missing files raise FileNotFoundError, unreadable files raise OSError, and malformed CSV or invalid stored OHLCV data raises ValueError. Timestamps must be ISO 8601 with Z or +00:00, not naive local times. Numeric values are restored, but CSV does not retain original dtype widths or pandas extension dtype metadata. Header-only canonical files are valid.

## src/quant_research/research/__init__.py

**Purpose:** Research-period definitions and explicit access to held-out data.

**Classification/status:** A; Package namespace marker

**Inputs/outputs:** Namespace marker; no exports or IO.

**Imports/dependencies (literal source):**

```python
```

No functions/classes; docstring-only namespace.


## src/quant_research/research/distribution_diagnostics.py

**Purpose:** Ordinary/trimmed distribution, fixed-bin pair and descriptive serial-dependence helpers.

**Classification/status:** A,B; Shared imported implementation

**Inputs/outputs:** Finite return Series, paired alpha/target/bins or array/lag -> dictionaries/array; no significance tests or files.

**Imports/dependencies (literal source):**

```python
import numpy as np
import pandas as pd
```

**Module constants/state:**

```python
LAGS = (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024)
```

- Line 9: `return_distribution(values: pd.Series) -> dict`
  Returns in decimal units in; bps statistics out; fractions remain [0,1].  Basic statistics require two observations. Tail percentiles require at least one observation per nominal tail (100/20/10 for 1/5/10 percent). These are disclosure floors, not claims of statistical precision.
- Line 40: `distribution_pair(pairs: pd.DataFrame, bins: pd.Series) -> dict`
  Q1/Q5 statistics using externally fixed memberships, including for years.
- Line 57: `rank_contribution(alpha: pd.Series, target: pd.Series) -> np.ndarray`
  Product of full paired-sample average ranks standardized with ddof=0.  Its sample mean equals Spearman (up to roundoff). Its ACF is a diagnostic, not an influence function or the sampling dependence of the estimator.
- Line 74: `lag_autocorrelation(values: np.ndarray, lag: int) -> dict`
  Pearson correlation of x[lag:] and x[:-lag], each centered separately.  Require at least three lagged pairs and nonconstant slices; never compress missing observations or wrap the time axis. Negative ACF is retained.

## src/quant_research/research/features.py

**Purpose:** Trailing close momentum primitive.

**Classification/status:** A,B; Shared imported implementation

**Inputs/outputs:** Canonical OHLCV and positive integer lookback -> same-index Series close/shift(close,N)-1, initial missing rows and masked zero denominator.

**Imports/dependencies (literal source):**

```python
import pandas as pd
from quant_research.data.models import validate_ohlcv
```

- Line 8: `trailing_momentum(df: pd.DataFrame, lookback: int) -> pd.Series`
  Return close[t] / close[t-lookback] - 1 aligned to input row t.  Timestamps denote candle OPEN time, but this feature is known only after bar t completes. Callers must supply completed bars; no wall-clock check is made. No price after t is used. Lookback counts supplied rows, not elapsed time; missing candles are not filled. The first lookback rows and ratios with a zero denominator are unavailable (NaN).  Preserve the input index without mutating df. Return a Series named 'momentum_{lookback}'. Invalid lookbacks or OHLCV inputs raise ValueError.

## src/quant_research/research/forward_returns.py

**Purpose:** Next-open executable-reference forward label primitive.

**Classification/status:** A; Shared imported implementation

**Inputs/outputs:** OHLCV and positive horizon -> same-index close.shift(-H)/open.shift(-1)-1 Series; unavailable tail; no period restriction by itself.

**Imports/dependencies (literal source):**

```python
import pandas as pd
from quant_research.data.models import validate_ohlcv
```

- Line 8: `tradable_forward_return(df: pd.DataFrame, horizon: int) -> pd.Series`
  Return close[t+horizon] / open[t+1] - 1 aligned to signal row t.  OHLCV timestamps denote candle OPEN time. A feature using close[t] is known only after t completes; its earliest assumed entry is open[t+1]. H=1 ends at close[t+1], H=2 at close[t+2]. Movement from close[t] to open[t+1] is excluded. This is a gross research label, not an executed trade or net PnL.  Labels use future prices and must never be used as contemporaneous features. Callers must supply completed bars and slice the intended research period before calculation to avoid labels crossing into a held-out period. Horizon counts supplied rows; missing candles are not filled. The final horizon rows and zero-entry-price ratios are unavailable (NaN).  Preserve df and its index. Return a Series named 'forward_return_{horizon}'. Invalid horizons or canonical OHLCV inputs raise ValueError.

## src/quant_research/research/periods.py

**Purpose:** Immutable UTC research calendars and accidental Final-OOS overlap guard.

**Classification/status:** A; Shared imported implementation

**Inputs/outputs:** Canonical frame/period/explicit confirmation -> independent in-period frame; validates all input before selection; not an IO/security boundary.

**Imports/dependencies (literal source):**

```python
from dataclasses import dataclass
import pandas as pd
from quant_research.data.models import validate_ohlcv
```

**Module constants/state:**

```python
DEVELOPMENT = ResearchPeriod(name='Development / IS', start=pd.Timestamp('2020-01-01', tz='UTC'), end=pd.Timestamp('2025-01-01', tz='UTC'))
VALIDATION_OOS = ResearchPeriod(name='Validation OOS', start=DEVELOPMENT.end, end=pd.Timestamp('2026-01-01', tz='UTC'))
FINAL_OOS = ResearchPeriod(name='Final untouched OOS', start=VALIDATION_OOS.end, end=pd.Timestamp('2026-07-01', tz='UTC'))
```

- Line 11: `class ResearchPeriod`
  An immutable UTC half-open interval [start, end).
  Record fields: `name: str`; `start: pd.Timestamp`; `end: pd.Timestamp`
- Line 18: `__post_init__(self) -> None`
- Line 48: `slice_period(df: pd.DataFrame, period: ResearchPeriod, *, confirm_final_oos: bool=False) -> pd.DataFrame`
  Validate, select candle opens in [start, end), and validate the copy.  Periods overlapping FINAL_OOS require confirm_final_oos=True, including custom periods. This is an accidental-access guardrail, not a security boundary. No dates are clipped, rows repaired, or missing data synthesized. The original row index and market-data values are preserved.
- Line 77: `get_development_data(df: pd.DataFrame) -> pd.DataFrame`
  Return only the authoritative Development / IS period.
- Line 82: `get_validation_data(df: pd.DataFrame) -> pd.DataFrame`
  Return only the authoritative Validation OOS period.
- Line 87: `unlock_final_oos(df: pd.DataFrame, *, confirm: bool=False) -> pd.DataFrame`
  Return Final OOS only with literal confirm=True; otherwise refuse access.

## src/quant_research/research/rolling_rank.py

**Purpose:** Past-valid-window midrank primitive and reversal-alpha wrapper.

**Classification/status:** A,B; Shared imported implementation

**Inputs/outputs:** Numeric Series/W -> percentile Series then 1-2P Series. Missing current stays missing, previous exactly W valid samples exclude current. Uses rolling rank on compact valid history.

**Imports/dependencies (literal source):**

```python
import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_complex_dtype, is_numeric_dtype
```

- Line 8: `rolling_midrank_percentile(values: pd.Series, window: int) -> pd.Series`
  Return (previous_less + 0.5 * previous_equal) / window at each row.  Use exactly the previous ``window`` nonmissing observations in supplied row order. Missing current values produce NaN and never enter history. Infinities are invalid. Require a complete window; never expand, fill or use future rows. Preserve the input index, including duplicate labels, without mutating input. Values are represented as float64 (as are momentum and pandas rolling ranks).  With a = previous_less and b = previous_equal, the current value's average rank in [previous window, current] is a + (b+2)/2. Subtracting 1 removes its own contribution exactly, leaving a + b/2. Divide by window, NOT window+1. This is an implementation identity, not inclusion in the reference CDF.  pandas' rolling rank maintains a skip list: O(n log(window)) computation, O(window) rolling state plus O(n) input/output buffers; no full-sample ranks.
- Line 43: `rolling_rank_reversal_alpha(momentum: pd.Series, window: int) -> pd.Series`
  Continuous 1-2P forecast, known after the current momentum is available.  For close-based momentum, signal t is known after bar t completes. Earliest target entry is open[t+1]. This is an alpha forecast, not a trading position.

# Configuration and research documentation

## AGENTS.md

Scope, engineering, causal research, safety and development workflow instructions; roadmap is not implemented functionality.

Classification: H. Inputs are human protocol/configuration or recorded digests; outputs are guidance/verification inputs, not an executable pipeline.

Sections: # Repository instructions; ## Purpose and scope; ## Architecture and engineering; ## Data and quantitative research; ## Trading safety and secrets; ## Development workflow; ## Initial repository setup

## README.md

One-line project description; aspirational live-trading wording is not implementation.

Classification: H. Inputs are human protocol/configuration or recorded digests; outputs are guidance/verification inputs, not an executable pipeline.

Sections: # quant-research

## pyproject.toml

Setuptools src-layout package,Python>=3.11,<3.12,pandas runtime,pytest dev,testpaths=tests; no console entry points or version lock.

Classification: H. Inputs are human protocol/configuration or recorded digests; outputs are guidance/verification inputs, not an executable pipeline.

## .gitignore

Ignores /data,.cache,.venv,pytest caches,bytecode and packaging outputs; does not protect access or make artifacts immutable.

Classification: H. Inputs are human protocol/configuration or recorded digests; outputs are guidance/verification inputs, not an executable pipeline.

Sections: # Byte-compiled / optimized / DLL files; # C extensions; # Distribution / packaging; # PyInstaller; #   Usually these files are written by a python script from a template; #   before PyInstaller builds the exe, so as to inject date/other infos into it.; # Installer logs; # Unit test / coverage reports; # Translations; # Django stuff:; # Flask stuff:; # Scrapy stuff:; # Sphinx documentation; # PyBuilder; # Jupyter Notebook; # IPython; # pyenv; #   For a library or package, you might want to ignore these files since the code is; #   intended to run in multiple environments; otherwise, check them in:; # .python-version; # pipenv; #   According to pypa/pipenv#598, it is recommended to include Pipfile.lock in version control.; #   However, in case of collaboration, if having platform-specific dependencies or dependencies; #   having no cross-platform support, pipenv may install dependencies that don't work, or not; #   install all needed dependencies.; # Pipfile.lock; # UV; #   Similar to Pipfile.lock, it is generally recommended to include uv.lock in version control.; #   This is especially recommended for binary packages to ensure reproducibility, and is more; #   commonly ignored for libraries.; # uv.lock; # poetry; #   Similar to Pipfile.lock, it is generally recommended to include poetry.lock in version control.; #   This is especially recommended for binary packages to ensure reproducibility, and is more; #   commonly ignored for libraries.; #   https://python-poetry.org/docs/basic-usage/#commit-your-poetrylock-file-to-version-control; # poetry.lock; # poetry.toml; # pdm; #   Similar to Pipfile.lock, it is generally recommended to include pdm.lock in version control.; #   pdm recommends including project-wide configuration in pdm.toml, but excluding .pdm-python.; #   https://pdm-project.org/en/latest/usage/project/#working-with-version-control; # pdm.lock; # pdm.toml; # pixi; #   Similar to Pipfile.lock, it is generally recommended to include pixi.lock in version control.; # pixi.lock; #   Pixi creates a virtual environment in the .pixi directory, just like venv module creates one; #   in the .venv directory. It is recommended not to include this directory in version control.; # PEP 582; used by e.g. github.com/David-OConnor/pyflow and github.com/pdm-project/pdm; # Celery stuff; # Redis; # RabbitMQ; # ActiveMQ; # SageMath parsed files; # Environments; # Spyder project settings; # Rope project settings; # mkdocs documentation; # mypy; # Pyre type checker; # pytype static type analyzer; # Cython debug symbols; # PyCharm; #   JetBrains specific template is maintained in a separate JetBrains.gitignore that can; #   be found at https://github.com/github/gitignore/blob/main/Global/JetBrains.gitignore; #   and can be added to the global gitignore or merged into this file.  For a more nuclear; #   option (not recommended) you can uncomment the following to ignore the entire idea folder.; # .idea/; # Abstra; #   Abstra is an AI-powered process automation framework.; #   Ignore directories containing user credentials, local state, and settings.; #   Learn more at https://abstra.io/docs; # Visual Studio Code; #   Visual Studio Code specific template is maintained in a separate VisualStudioCode.gitignore ; #   that can be found at https://github.com/github/gitignore/blob/main/Global/VisualStudioCode.gitignore; #   and can be added to the global gitignore or merged into this file. However, if you prefer, ; #   you could uncomment the following to ignore the entire vscode folder; # .vscode/; # Temporary file for partial code execution; # Ruff stuff:; # PyPI configuration file; # Marimo; # Streamlit; # Local research datasets (keep source packages named data tracked)

## docs/research/btc_reversal_validation_protocol_v1.md

Frozen one-time raw-momentum2025 protocol; definition,25-cell sign rule,secondary bootstrap and Final-OOS restriction.

Classification: G. Inputs are human protocol/configuration or recorded digests; outputs are guidance/verification inputs, not an executable pipeline.

Sections: # BTC reversal Validation protocol v1; ## Hypothesis and provenance; ## Data, boundaries, feature, target and surface; ## Primary metric and exhaustive classification; ## Secondary diagnostics (cannot override the primary rule); ## Dependence-aware uncertainty: descriptive only; ## Interpretation, execution discipline and Final OOS; ## Content identity

## docs/research/btc_reversal_validation_protocol_v1.sha256

Recorded text digest for the validation protocol; verification code also embeds EXPECTED_HASH.

Classification: G. Inputs are human protocol/configuration or recorded digests; outputs are guidance/verification inputs, not an executable pipeline.

## docs/research/task7a_strategy_design_review.md

Historical evidence-to-minimal-strategy design decision,execution/cost requirements,open questions.

Classification: G. Inputs are human protocol/configuration or recorded digests; outputs are guidance/verification inputs, not an executable pipeline.

Sections: # Task 7A — Research decision review and minimal strategy design; ## 1. Executive summary; ## 2. Evidence review and consistency; ### Local sources and audit scope; ## 3. Go/no-go reasoning; ## 4. Minimal strategy architecture and frozen alpha; ## 5. Position mapping recommendation; ## 6. Performance-independent parameter policy; ## 7. Execution and cost-model requirements; ### Event timing and sizing; ### Costs, contract and risk requirements; ## 8. Future Development-only backtest evaluation plan; ## 9. Holdout freeze protocol; ### Predefined decision gates; ## 10. Open questions, limitations and next task; ### Task 7A review-time verification

## docs/research/task7b1_synthetic_engine.md

Synthetic engine API,accounting identities,funding/event lifecycle,worked examples and prior test checkpoint.

Classification: G. Inputs are human protocol/configuration or recorded digests; outputs are guidance/verification inputs, not an executable pipeline.

Sections: # Task 7B-1 — Synthetic execution and accounting engine; ## Scope and relationship to Task 7A; ## API and separation; # This synthetic zero-cost, zero-funding example holds 500 BTC-equivalent units.; # Perpetual cash remains 100000; no 50000 notional purchase is deducted.; ## Decision availability, event ordering and order lifecycle; ## Target units and fill pricing; ## Accounting identities; ## Funding interface; ## Missing targets, invalid inputs and insolvency; ## Synthetic worked example; ## Independent verification and limitations; ## Validation checkpoint

## docs/research/task7b2a_backtest_protocol.md

Frozen single Development strategy parameters,timing,costs,metric definitions and research review gates.

Classification: C,G,H. Inputs are human protocol/configuration or recorded digests; outputs are guidance/verification inputs, not an executable pipeline.

Sections: # Task 7B-2A — Frozen first Development backtest protocol; ## 1. Configuration, scope and precedence; ## 2. Frozen values; ## 3. Data access, warmup and terminal policy; ## 4. Timing and engine interfaces; ## 5. Fees, slippage and funding labels; ## 6. Gross versus cost-adjusted accounting; ## 7. Frozen evaluation definitions (to implement in Task 7B-2B only); ### Valuation, returns and annualization; ### Required metric set; ## 8. Preregistered Development review and holdout gate; ## 9. Implementation boundary and limitations

## docs/research/task7b2a_config.json

Machine-readable exact frozen experiment configuration; must equal dataclass serialization.

Classification: C,G,H. Inputs are human protocol/configuration or recorded digests; outputs are guidance/verification inputs, not an executable pipeline.

## docs/research/task7b2a_fingerprints.json

SHA-256 map of8 frozen document/config/source files; no market observations and no circular self-hash.

Classification: C,G,H. Inputs are human protocol/configuration or recorded digests; outputs are guidance/verification inputs, not an executable pipeline.


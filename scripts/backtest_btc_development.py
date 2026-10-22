"""Task 7B-2B only: frozen Development replays, audits and report. No OOS IO."""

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

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_HASHES = {
    'docs/research/task7b2a_backtest_protocol.md': '2ed8c1ed99a2e0c158a07399bbfa9a6bb2232cdde6b8c73362bfc9a0b8a6619d',
    'docs/research/task7b2a_config.json': '12dd75c63eba9051e868b3473219e989db3a3abad9592a7bea5650f42bf6f2f2',
}
DEVELOPMENT_HASH = '5107dc17f2d0d234b013008bdc8afbe9ee769b97405fdc7c1fc5c4865bc1f551'


def sha(path: Path) -> str:
    """For permitted source/artifact files only; never the mixed-period market CSV."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_frozen(root: Path = ROOT) -> dict:
    for name, expected in REQUIRED_HASHES.items():
        actual = sha(root/name)
        if actual != expected:
            raise ValueError(f'Frozen fingerprint mismatch: {name}: {actual} != {expected}')
    manifest = json.loads((root/'docs/research/task7b2a_fingerprints.json').read_text(encoding='utf-8'))
    for name, expected in manifest['files'].items():
        if name not in REQUIRED_HASHES and not name.startswith('src/quant_research/'):
            raise ValueError('Unexpected manifest path')
        if sha(root/name) != expected:
            raise ValueError(f'Frozen source fingerprint mismatch: {name}')
    if DevelopmentBacktestConfig.from_json((root/'docs/research/task7b2a_config.json').read_text(encoding='utf-8')) != C:
        raise ValueError('Frozen configuration mismatch')
    return manifest['files']


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+'\n', encoding='utf-8')


def audit_ledger(ledger: pd.DataFrame, alpha: pd.Series) -> dict:
    """Independent vector identities, boundaries, aggregation and event checks."""
    first = C.N+C.W+1
    n = len(ledger)
    np.testing.assert_array_equal(ledger.raw_alpha, alpha)
    np.testing.assert_array_equal(ledger.applied_target.iloc[1:-1], alpha.iloc[:-2])
    if not ledger.fill_quantity.iloc[:first].eq(0).all() or not ledger.quantity.iloc[:first].eq(0).all():
        raise ArithmeticError('Trade before warmup')
    if ledger.timestamp.iloc[0] != pd.Timestamp(C.period_start) or ledger.timestamp.iloc[-1] != pd.Timestamp(C.period_end_exclusive)-pd.Timedelta(minutes=15):
        raise ArithmeticError('Wrong Development boundary')
    if not ledger.timestamp.is_unique or len(ledger) != 175392:
        raise ArithmeticError('Wrong candle count/duplicate timestamp')
    if not (ledger.signal_bar_open.iloc[1:]+pd.Timedelta(minutes=15)).equals(ledger.timestamp.iloc[1:]):
        raise ArithmeticError('Signal alignment')
    if not ledger.decision_available_at.iloc[1:].equals(ledger.timestamp.iloc[1:]):
        raise ArithmeticError('Decision availability')
    if ledger.applied_target.iloc[-1] != 0 or not ledger.terminal_override.iloc[-1]:
        raise ArithmeticError('Terminal override absent')
    if not ledger.cumulative_funding.eq(0).all():
        raise ArithmeticError('Unexpected funding')
    np.testing.assert_allclose(ledger.fee.cumsum(), ledger.cumulative_fees, rtol=1e-12, atol=1e-7)
    np.testing.assert_allclose(ledger.slippage.cumsum(), ledger.cumulative_slippage, rtol=1e-12, atol=1e-7)
    np.testing.assert_allclose(ledger.quantity.diff().fillna(ledger.quantity.iloc[0]), ledger.fill_quantity, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(ledger.equity, ledger.cash+ledger.unrealized_pnl, rtol=1e-12, atol=1e-7)
    np.testing.assert_allclose(ledger.cash, C.initial_equity_usdt+ledger.realized_pnl-ledger.cumulative_fees, rtol=1e-12, atol=1e-7)
    np.testing.assert_allclose(ledger.same_path_gross_equity,
                               C.initial_equity_usdt+(ledger.long_gross+ledger.short_gross).cumsum(), rtol=1e-10, atol=2e-5)
    np.testing.assert_allclose(ledger.long_fee+ledger.short_fee,ledger.fee,rtol=1e-12,atol=1e-10)
    np.testing.assert_allclose(ledger.long_slippage+ledger.short_slippage,ledger.slippage,rtol=1e-12,atol=1e-10)
    aggregate_error = 0.
    for column in ['equity','same_path_gross_equity']:
        for start in (0, first):
            part = ledger.iloc[start:]
            if part[column].le(0).any():
                continue # Invalid economics is retained and reported, not repaired.
            bar_return = part[column]/part[column].shift(1, fill_value=C.initial_equity_usdt)-1
            for frequency, fmt in [('day','%Y-%m-%d'),('month','%Y-%m'),('year','%Y')]:
                compounded = (1+bar_return).groupby(part.timestamp.dt.strftime(fmt)).prod()-1
                reported = calendar_equity(part,column,frequency)['return']
                difference = np.max(np.abs(compounded.to_numpy()-reported.to_numpy()))
                aggregate_error = max(aggregate_error, float(difference))
                np.testing.assert_allclose(compounded.to_numpy(),reported.to_numpy(),rtol=1e-9,atol=1e-10)
                np.testing.assert_allclose(np.prod(1+reported)-1,part[column].iloc[-1]/C.initial_equity_usdt-1,rtol=1e-9,atol=1e-10)
    halts = ledger.halted & ~ledger.halted.shift(1,fill_value=False)
    fields = ['timestamp','pre_trade_equity','open_equity','equity','quantity','applied_target']
    def events(mask):
        records = ledger.loc[mask,fields].copy()
        records['timestamp'] = records.timestamp.astype(str)
        return records.to_dict('records')
    return dict(bars=n, first_signal=ledger.timestamp.iloc[first-1].isoformat(),
                first_eligible_fill=ledger.timestamp.iloc[first].isoformat(),
                terminal_open=ledger.timestamp.iloc[-1].isoformat(),
                terminal_residual=float(ledger.quantity.iloc[-1]),
                halt_events=events(halts), nonpositive_close_events=events(ledger.equity.le(0)),
                maximum_calendar_compounding_error=aggregate_error,
                maximum_local_equity_error=float(ledger.reconciliation_error.abs().max()),
                maximum_shadow_equity_error=float(ledger.shadow_equity_error.abs().max()),
                all_accounting_checks_passed=True)


def markdown(df: pd.DataFrame) -> str:
    def cell(value):
        if pd.isna(value): return 'unavailable'
        if isinstance(value,(float,np.floating)): return f'{value:.9g}'
        return str(value).replace('|','/')
    rows = ['| '+' | '.join(df.columns)+' |', '| '+' | '.join(['---']*len(df.columns))+' |']
    return '\n'.join(rows+['| '+' | '.join(map(cell,row))+' |' for row in df.itertuples(index=False,name=None)])


def report(out: Path, tables: dict, metadata: dict) -> str:
    summary, annual, execution, costs = (tables[k] for k in ['scenario_summary','annual_performance','execution_summary','cost_breakdown'])
    actual = summary.loc[summary.window.eq('full_development_primary') & summary.series.eq('actual')]
    primary = actual.loc[actual.scenario.eq('primary')].iloc[0]
    high = actual.loc[actual.scenario.eq('high_slippage')].iloc[0]
    integrity = all(not a['halt_events'] and not a['nonpositive_close_events'] and a['terminal_residual']==0 for a in metadata['audits'].values())
    economic = bool(primary.pnl > 0 and high.pnl > 0)
    decision = ('STOP CURRENT STRATEGY PROTOTYPE' if not economic else
                'REQUIRE ADDITIONAL DEVELOPMENT RESEARCH')
    if not integrity:
        decision = 'STOP CURRENT STRATEGY PROTOTYPE'
    metadata['decision'] = decision
    metadata['integrity_prerequisite_passed'] = integrity
    metadata['economic_screen_passed'] = economic
    annual_actual = annual.loc[annual.window.eq('full_development_primary') & annual.series.eq('actual')]
    annual_returns = annual_actual.pivot(index='period',columns='scenario',values='return').reset_index()
    ex = execution.loc[execution.window.eq('full_development_primary')]
    pe = ex.loc[ex.scenario.eq('primary')].iloc[0]
    p2023 = annual_actual.loc[annual_actual.scenario.eq('primary') & annual_actual.period.eq('2023'),'return'].iloc[0]
    columns = ['scenario','final_equity','total_return','supplemental_cagr_365','annualized_sharpe','max_drawdown']
    report_text = f'''# Task 7B-2B — First Development-only BTC strategy backtest

Report date: 2026-10-10 (Asia/Taipei). All performance, contribution and cost tables below are **excluding funding**. Returns and drawdowns are fractions (0.01 = 1%); monetary values are USDT.

## 1. Executive summary

**{decision}.** The frozen primary 4-bps taker-fee / 1-bp slippage scenario ends at {primary.final_equity:.8f} USDT from 100000, with trading-cost-adjusted return {primary.total_return:.6%}, excluding funding. Its descriptive daily annualized Sharpe is {primary.annualized_sharpe:.6f}; maximum close-equity drawdown is {primary.max_drawdown:.6%}. The predefined primary-and-2-bps positive-PnL screen {'passes' if economic else 'fails'}. Integrity prerequisite: {'passes' if integrity else 'fails; inspect audit events'}.

Predictive rank evidence is a different claim from executable gross performance, performance after hypothetical trading costs, or deployability. This Development run is exploratory and does not confirm independent alpha. No OOS data was accessed.

## 2. Data and configuration verification

Exactly 175392 complete 15-minute UTC candle opens, [2020-01-01,2025-01-01), loaded using the existing timestamp-first Development loader. The last requested row is 2024-12-31 23:45 UTC; no 2025 row or mixed-period whole-file hash is requested. OHLCV schema, finite positive prices, spacing, order and uniqueness are checked without repair. Development serialization SHA-256: `{metadata['data']['sha256']}` (matches earlier Development research).

Protocol SHA-256: `{REQUIRED_HASHES['docs/research/task7b2a_backtest_protocol.md']}`.
Configuration SHA-256: `{REQUIRED_HASHES['docs/research/task7b2a_config.json']}`.
All eight frozen document/config/source fingerprints match before and after execution. The engine, alpha and frozen files are unchanged. Source and test hashes, dependency versions, inputs and artifact hashes are in run_metadata.json.

The new task explicitly requests a separate zero-cost replay, although the frozen protocol excludes that replay and instead defines same-path gross attribution. The explicit Task 7B-2B request is followed for that additional comparison; all three frozen cost scenarios and their same-path gross definitions are retained, with no overwritten freeze. The freeze does not define annualized return. As stated before results, supplemental CAGR is `(ending/100000)^(365/elapsed_days)-1`, using exact window endpoints. It is not represented as a frozen metric and has no role in the decision gate. Frozen Sharpe remains mean daily return / sample standard deviation × sqrt(365), zero benchmark.

## 3. Alpha and execution alignment verification

Existing momentum N=16 and previous-valid-observation rolling rank W=8640; identity target w=Alpha. First alpha is index 8656 at {metadata['audits']['primary']['first_signal']}; earliest fill is index 8657 at {metadata['audits']['primary']['first_eligible_fill']}. Warmup has no trades. The current observation is excluded from rank history. Every target is shifted to the next open; sizing uses that open's price and pre-trade equity, never its high/low/close. Synthetic future-close mutation and alpha-prefix tests verify causal behavior.

Every scenario uses the identical alpha/target sequence and its own equity/quantity path. At the last Development open, pending alpha is overridden with zero; ordinary costs apply. Final-bar alpha has no executable next-period order. Terminal residuals and any halt/nonpositive-close events are in metadata and detailed ledgers.

Primary metrics include flat warmup across the entire 1827-day calendar. Supplemental active-window metrics start at the first eligible fill with denominator 100000; exact dates and denominators are stored. Raw target statistics exclude warmup NaNs, include the pending raw terminal target before its explicit override, and exclude the last-bar signal with no next-period execution. No NaN is disguised as zero.

## 4. Gross performance

Separate gross-reference policy replay and same-path gross accounting are distinct. Each cost scenario's `same_path_gross` equity is actual equity plus its own cumulative fees and slippage. This bridge uses that scenario's actual quantities; it does not equate the independently compounded gross replay minus costs to a cost-adjusted replay.

{markdown(summary.loc[summary.window.eq('full_development_primary') & (summary.series.eq('same_path_gross') | summary.scenario.eq('gross_reference')), ['scenario','series','final_equity','pnl','total_return','annualized_sharpe']])}

## 5. Primary cost-adjusted performance

Trading-cost-adjusted, excluding funding; full Development calendar:

{markdown(actual.loc[actual.scenario.eq('primary'),columns])}

Daily close-equity series and costs are in daily_equity.csv; full 15-minute equity and actual fills are in ledger_primary.csv.gz. Same-path gross and active-window metrics are also preserved.

## 6. Slippage sensitivity

The primary remains 1 bp regardless of results. Fees are hypothetical research assumptions, not a verified historical Binance schedule. All scenarios exclude funding.

{markdown(actual[columns])}

## 7. Yearly performance

Compounded calendar returns, all years included, excluding funding:

{markdown(annual_returns)}

Primary 2023 return is {p2023:.6%}. This is a descriptive comparison with earlier weak ordinary-magnitude evidence, not a causal explanation or authorization to exclude 2023. Monthly results (including warmup) and active-window partial periods are in monthly_performance.csv. No year, tail observation or loss was removed.

## 8. Turnover and cost decomposition

One-way turnover sums actual absolute executed notional / positive pre-fill equity. Reversals include both legs. A reversal is one nonzero fill. Order notional distributions use reference-open prices; executed notionals use actual adverse fill prices. There is no minimum order, rounding or rebalance threshold.

{markdown(ex[['scenario','orders','nonzero_fills','order_fraction','fill_fraction','total_executed_notional','turnover','average_daily_turnover','fees','slippage']])}

{markdown(costs[['scenario','same_path_gross_pnl','fees','slippage','adjusted_pnl','bridge_error']])}

Primary yearly turnover and fee burden, excluding funding:

{markdown(annual_actual.loc[annual_actual.scenario.eq('primary'),['period','return','turnover','executed_notional','fees','slippage']])}

{markdown(ex[['scenario','order_notional_mean','order_notional_quantile_01','order_notional_quantile_50','order_notional_quantile_99','order_notional_quantile_100']])}

Cost ratios to starting capital and the complete order distribution are in execution_summary.csv. Fees and slippage are assigned once; slippage is embedded in fill prices, not subtracted a second time. Across separate replays, lower absolute fee totals may reflect a shrinking account rather than lower turnover.

## 9. Drawdown and tail-risk analysis

Close-equity drawdowns include initial capital and are not capped at 100%. Ties select the earliest deepest trough and most recent preceding peak. Recovery is first return to that peak; unavailable means unrecovered through the window end. Intrabar drawdowns are unknown.

{markdown(actual[['scenario','max_drawdown','drawdown_peak','drawdown_trough','drawdown_recovery','peak_to_trough_days','underwater_days','worst_day','worst_daily_return','tail_1_signed_mean','tail_5_signed_mean']])}

Tail means use the worst ceil(1% × daily count) and ceil(5% × daily count) days, untrimmed equity, with the frozen minimum sample sizes. Daily mean/median/sample std and linear 1/5/10/50/90/95/99% quantiles are in scenario_summary.csv. No numeric owner risk budget exists; risk acceptance remains unresolved and any later budget is not preregistered for these already-seen Development results.

## 10. Long versus short contribution

Reference-price gap PnL belongs to pre-fill holdings; intrabar PnL belongs to post-fill holdings. Reversal fees/slippage are split across closing/opening sides by absolute quantity. Contributions below are USDT, excluding funding, and reconcile to total adjusted PnL.

{markdown(ex[['scenario','long_gross','short_gross','long_fee','short_fee','long_slippage','short_slippage','long_adjusted_pnl','short_adjusted_pnl']])}

{markdown(ex[['scenario','mean_absolute_target','median_absolute_target','raw_target_count','mean_absolute_exposure','median_absolute_exposure','maximum_absolute_exposure','long_time_fraction','short_time_fraction','flat_time_fraction']])}

Exposure statistics sample every post-open row equally, including flat warmup; target statistics use available raw decision targets. Target bounds do not guarantee realized exposure remains within one after costs.

## 11. Accounting validation

{markdown(pd.DataFrame([dict(scenario=k, replay_seconds=v['replay_seconds'], repeat_seconds=v['repeat_seconds'], exact_repeat_equal=v['exact_repeat_equal'], max_local_error=metadata['audits'][k]['maximum_local_equity_error'], max_independent_shadow_error=metadata['audits'][k]['maximum_shadow_equity_error'], max_calendar_error=metadata['audits'][k]['maximum_calendar_compounding_error']) for k,v in metadata['replays'].items()]))}

Each complete replay is repeated with an exact DataFrame comparison; repeated bulk output is not duplicated. Every fill checks fee, adverse price, availability and full-fill accounting. Independent reference trade cash plus inventory and gap/intrabar contributions reconcile to the existing engine's cash/basis equity. Cumulative fee/slippage sums, quantity deltas, same-path gross bridge and daily/monthly/yearly compounding are independently checked. No funding event is supplied. Exact source/config hashes are rechecked after all replays.

{markdown(pd.DataFrame(metadata['tests']))}

Synthetic integration tests include hand-calculated long/short/reversal/cost outcomes, missing targets, zero targets/terminal close, future-close invariance, real frozen warmup on invented prices, invalid-data rejection, nonpositive-equity halts, and calendar/tail/drawdown definitions. Existing engine tests additionally cover partial fills and funding-event duplication. The resumed work corrected an unexecuted draft reporting issue: shifting raw alpha after active-window slicing dropped its first pending target; raw targets are now shifted before slicing and tested. No frozen engine or economic specification changed.

## 12. Frozen go/no-go criteria assessment

- Integrity prerequisite: {'PASS' if integrity else 'FAIL'}; inspect detailed audit events in metadata.
- Primary and conservative 2-bps full-Development PnL both strictly positive: {'PASS' if economic else 'FAIL'}. Primary PnL {primary.pnl:.8f}; conservative PnL {high.pnl:.8f} USDT, excluding funding.
- Turnover/cost review: all four explicitly requested scenarios disclosed; achievable execution, spread and capacity remain unverified.
- Risk/tail acceptance: UNRESOLVED, no owner-precommitted numerical limits supplied. No threshold inferred from results.
- Funding/holdout readiness: UNRESOLVED; excluded funding cannot establish fully net perpetual economics. No OOS access or unconditional holdout approval.

## 13. Limitations and unresolved prerequisites

Exploratory Development only; N/W were mechanically frozen but prior research informed the family. Hypothetical full taker fills at next opens, unverified costs/spreads/capacity, no rounding/minimum trade/liquidity constraints, funding, margin interest, liquidation or margin mechanics. BTC-equivalent linear accounting is not an exchange-faithful simulator. Serial dependence limits descriptive Sharpe interpretation. Bar data cannot establish intrabar risk or latency feasibility. Owner risk limits remain unsupplied.

2025 is a partially exposed alpha-level holdout from earlier raw-momentum work, not an untouched dataset. This task did not access it or 2026 Final OOS. Neither period is authorized by these results. There were no dependency/security changes, parameter optimization, alternate strategy designs, commits or pushes.

## 14. Recommended next research decision

**{decision}.** {'The frozen economic screen failed; do not advance or rescue this prototype by selecting another cost scenario, excluding 2023, trimming losses or tuning its mapping/parameters.' if not economic else 'Positive incomplete-economics screening is insufficient for holdout readiness while execution, funding and owner risk acceptance are unresolved.'} No further research or holdout run is performed here.

## Artifacts and reproduction

Run directory: `{out.relative_to(ROOT).as_posix()}`. Required files: TASK7B2B_REPORT.md, scenario_summary.csv, annual_performance.csv, monthly_performance.csv, daily_equity.csv, execution_summary.csv, cost_breakdown.csv, run_metadata.json. Four ledger_*.csv.gz files contain all 15-minute valuations, order/fill fields, target/decision timestamps, fees, slippage and attribution; select nonzero fill_quantity to extract fills without duplicate bulk artifacts. Compressed ledgers retain round-trip float precision. Their paired `*_verification.json` files record replay/audit checks.

Reproduce only when separately desired using `.venv\\Scripts\\python.exe scripts/backtest_btc_development.py`. It verifies the freeze, runs focused/full tests before data access, reads Development only, and creates a new timestamped directory without overwriting any old run. The full market CSV must never be hashed. Recorded hashes identify the permitted Development serialization, source files, logs and outputs; metadata is excluded from its own artifact hash list.
'''
    return report_text


def main() -> None:
    frozen = verify_frozen()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out = ROOT/'.cache/task7b2b_development'/f'run_{stamp}'
    out.mkdir(parents=True, exist_ok=False)
    sources = sorted(set(frozen) | {
        'scripts/backtest_btc_development.py', 'scripts/research_btc_rolling_rank_reversal.py',
        'scripts/research_btc_momentum.py', 'src/quant_research/data/models.py',
        'src/quant_research/backtest/development.py', 'src/quant_research/backtest/performance.py',
        'tests/backtest/test_development.py', 'tests/backtest/test_frozen_config.py',
        'tests/backtest/test_synthetic_engine.py',
    })
    metadata = dict(task='7B-2B', status='started', started_utc=stamp, reporting_date_local='2026-10-10',
                    frozen_hashes=frozen, source_hashes={p:sha(ROOT/p) for p in sources},
                    environment=dict(python=sys.version, executable=sys.executable, platform=platform.platform(),
                                     pandas=pd.__version__, numpy=np.__version__),
                    configuration=json.loads(C.to_json()), tests=[], replays={}, audits={},
                    scenarios=[dict(name=n,fee_rate=f,slippage_bps=s) for n,f,s in SCENARIOS],
                    funding_label='excluding funding',
                    reporting_additions=dict(separate_zero_cost_replay='explicit Task 7B-2B request; not same-path gross',
                                             annualized_return='supplemental (end/100000)^(365/exact elapsed days)-1; not frozen'),
                    resume_state='Draft adapter and metrics preserved. Prior tests/runner patch did not execute; no historical results existed.')
    write_json(out/'run_metadata.json',metadata)
    print(f'OUTPUT {out}',flush=True)
    try:
        for name, args in [('focused',['tests/backtest']),('full',[])]:
            cmd=[sys.executable,'-m','pytest',*args,'-q']
            start=perf_counter()
            with (out/f'tests_{name}.txt').open('w',encoding='utf-8') as log:
                completed=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=False)
            log_text=(out/f'tests_{name}.txt').read_text(encoding='utf-8')
            summary=next((line for line in reversed(log_text.splitlines()) if 'passed' in line or 'failed' in line),log_text[-500:])
            metadata['tests'].append(dict(suite=name,command=' '.join(cmd),exit_code=completed.returncode,
                                          wall_seconds=perf_counter()-start,result=summary))
            print(f'TEST {name}: {summary}',flush=True)
            if completed.returncode:
                raise RuntimeError(f'{name} tests failed; no historical data accessed')
        verify_frozen()
        data,alpha=prepare_development(load_development(DATASET_PATH))
        encoded=data.to_csv(index=False,float_format='%.17g',lineterminator='\n').encode()
        data_hash=hashlib.sha256(encoded).hexdigest()
        if data_hash != DEVELOPMENT_HASH:
            raise ValueError('Development identity differs from prior research; stop')
        metadata['data']=dict(path=str(DATASET_PATH.relative_to(ROOT)),sha256=data_hash,
                              representation='Development-only to_csv(index=False,float_format=%.17g,LF)',
                              bars=len(data),first_open=data.timestamp.iloc[0].isoformat(),last_open=data.timestamp.iloc[-1].isoformat(),
                              end_exclusive=C.period_end_exclusive,whole_market_file_hashed=False)
        metadata['alpha_sha256']=hashlib.sha256(alpha.to_csv(index=False,float_format='%.17g',lineterminator='\n').encode()).hexdigest()
        del encoded
        summary,annual,monthly,daily,execution,costs=[],[],[],[],[],[]
        for scenario,fee,slip in SCENARIOS:
            verify_frozen()
            start=perf_counter()
            print(f'START {scenario}',flush=True)
            ledger=replay(data,alpha,FillModel(fee,slip),lambda i:print(f'{scenario}: {i}/{len(data)}',flush=True))
            elapsed=perf_counter()-start
            audit=audit_ledger(ledger,alpha)
            # Preserve a completed first replay before the exact repeat check.
            ledger_path=out/f'ledger_{scenario}.csv.gz'
            ledger.to_csv(ledger_path,index=False,float_format='%.17g',compression={'method':'gzip','compresslevel':5,'mtime':0})
            print(f'REPEAT {scenario} for exact determinism',flush=True)
            start=perf_counter()
            repeated=replay(data,alpha,FillModel(fee,slip),lambda i:print(f'{scenario} repeat: {i}/{len(data)}',flush=True))
            repeat_seconds=perf_counter()-start
            pd.testing.assert_frame_equal(ledger,repeated,check_exact=True)
            del repeated
            verification=dict(replay_seconds=elapsed,repeat_seconds=repeat_seconds,exact_repeat_equal=True,
                              ledger_sha256=sha(ledger_path))
            metadata['replays'][scenario]=verification
            metadata['audits'][scenario]=audit
            write_json(out/f'{scenario}_verification.json',dict(replay=verification,audit=audit))
            for window,start in [('full_development_primary',0),('post_warmup_supplement',C.N+C.W+1)]:
                part=ledger.iloc[start:]
                key=dict(scenario=scenario,window=window,fee_rate=fee,slippage_bps=slip,funding_label='excluding funding')
                execution.append({**key,**execution_metrics(part)})
                series=[('actual','equity')]
                if scenario!='gross_reference': series.append(('same_path_gross','same_path_gross_equity'))
                for kind,column in series:
                    label = ('separate zero-cost policy replay, excluding funding' if scenario=='gross_reference' else
                             'same actual quantity path gross, excluding funding' if kind=='same_path_gross' else C.adjusted_result_label)
                    tags={**key,'series':kind,'result_label':label}
                    summary.append({**tags,**performance_metrics(part,column,supplemental_cagr=True)})
                    for frequency, destination in [('year',annual),('month',monthly),('day',daily)]:
                        table=calendar_equity(part,column,frequency)
                        for k,v in reversed(list(tags.items())): table.insert(0,k,v)
                        destination.append(table)
            last=ledger.iloc[-1]
            costs.append(dict(scenario=scenario,funding_label='excluding funding',
                              same_path_gross_pnl=last.same_path_gross_equity-C.initial_equity_usdt,
                              fees=last.cumulative_fees,slippage=last.cumulative_slippage,
                              adjusted_pnl=last.equity-C.initial_equity_usdt,
                              bridge_error=last.same_path_gross_equity-last.cumulative_fees-last.cumulative_slippage-last.equity))
            metadata['status']=f'completed_{scenario}'
            write_json(out/'run_metadata.json',metadata)
            print(f'COMPLETE {scenario}: replay {elapsed:.2f}s; repeat {repeat_seconds:.2f}s; exact match',flush=True)
            del ledger
        tables=dict(scenario_summary=pd.DataFrame(summary),annual_performance=pd.concat(annual,ignore_index=True),
                    monthly_performance=pd.concat(monthly,ignore_index=True),daily_equity=pd.concat(daily,ignore_index=True),
                    execution_summary=pd.DataFrame(execution),cost_breakdown=pd.DataFrame(costs))
        verify_frozen()
        if metadata['source_hashes'] != {p:sha(ROOT/p) for p in sources}:
            raise ValueError('Source changed during run')
        for name,table in tables.items(): table.to_csv(out/f'{name}.csv',index=False,float_format='%.17g')
        (out/'TASK7B2B_REPORT.md').write_text(report(out,tables,metadata),encoding='utf-8')
        metadata['status']='complete'
        metadata['completed_utc']=datetime.now(timezone.utc).isoformat()
        metadata['artifact_hashes']={p.name:sha(p) for p in sorted(out.iterdir()) if p.name!='run_metadata.json'}
        write_json(out/'run_metadata.json',metadata)
        print(f'COMPLETE {out}\n{metadata["decision"]}',flush=True)
    except Exception:
        metadata['status']='failed'
        metadata['failure']=traceback.format_exc()
        write_json(out/'run_metadata.json',metadata)
        (out/'FAILURE.txt').write_text(metadata['failure'],encoding='utf-8')
        raise


if __name__=='__main__':
    main()

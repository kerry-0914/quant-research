"""Optional Plotly dashboard from completed backtests and existing analytics only.

No execution/research decisions, external assets or added financial definitions.
Plotly >=5.9 is loaded only when HTML rendering is explicitly requested.
"""
from dataclasses import dataclass
from html import escape
import importlib
import importlib.metadata
import json
import math

import numpy as np
import pandas as pd

from quant_research.analytics.performance import AnalyticsSpec, calendar_returns, performance_metrics, execution_metrics
from quant_research.backtest.runner import BacktestResult
from .artifacts import json_values, VerifiedRun

DEFERRED = {
    "Win Rate / Profit Factor / Average Holding Time":
        "Deferred: no approved completed-round-trip reconstruction and partial-exit/reversal/cost/funding attribution contract.",
    "Sortino": "Deferred: no approved downside-return threshold, denominator and zero-downside convention.",
    "BTC Buy & Hold": "Deferred: no approved benchmark price timing, capital, terminal and cost/funding assumptions."
}
DISPLAY = (
    ("initial_equity","Initial equity",None),("final_equity","Final equity",None),("net_pnl","Net PnL",None),
    ("total_return","Total Return","total_return_status"),("annualized_return","Annualized Return","annualized_return_status"),
    ("annualized_sharpe","Daily Sharpe (annualized)","sharpe_status"),
    ("annualized_volatility","Volatility (annualized)","volatility_status"),
    ("max_drawdown","Maximum Drawdown",None),("fees","Total Fees",None),("slippage","Slippage",None),
    ("funding","Funding",None),("turnover","Turnover",None),("mean_absolute_exposure","Mean absolute exposure","exposure_status"),
    ("orders","Order count",None),("nonzero_fills","Fill count",None)
)


def _figure(title: str,traces: list,*,percent: bool=False) -> dict:
    return dict(data=traces,layout=dict(title=title,template="plotly_white",
                xaxis=dict(title="UTC"),yaxis=dict(title="Fraction" if percent else "USDT"),
                hovermode="x unified",legend=dict(orientation="h"),barmode="group"))


def build_dashboard_payload(results: dict[str,BacktestResult]) -> dict:
    """Read defensive snapshots; metrics come unchanged from Task 10E functions."""
    if not isinstance(results,dict) or not results: raise ValueError("Completed scenario results required")
    charts={k:[] for k in ("equity","net_pnl","drawdown","daily","monthly","gross_net","comparison")}
    scenarios=[]
    shared=None
    for name,result in results.items():
        if not isinstance(name,str) or not name.replace("_","").isalnum() or not isinstance(result,BacktestResult):
            raise ValueError("Canonical scenario identity and BacktestResult required")
        meta=result.metadata
        if meta["status"] not in ("completed","completed_with_account_halt") or result.audits["status"]!="passed":
            raise ValueError("Only audited completed results can be reported")
        spec=AnalyticsSpec(result.spec.initial_equity,pd.Timestamp(meta["period_start"]),pd.Timestamp(meta["period_end"]),
                           funding_label=meta["funding_label"])
        identity=(spec.initial_equity,spec.period_start,spec.period_end,spec.funding_label,result.signals.source_identity)
        if shared is not None and shared!=identity: raise ValueError("Scenario reporting source/period/capital mismatch")
        shared=identity
        ledger=result.ledger
        perf=performance_metrics(ledger,spec)
        execution=execution_metrics(ledger,spec)
        metrics=perf|execution
        daily=calendar_returns(ledger,spec,"day")
        monthly=calendar_returns(ledger,spec,"month")
        times=[spec.period_start.isoformat(),*(t.isoformat() for t in ledger.valuation_at)]
        equity=np.r_[spec.initial_equity,ledger.equity.to_numpy()]
        gross=np.r_[spec.initial_equity,ledger.same_path_gross_equity.to_numpy()]
        loss=1-equity/np.maximum.accumulate(equity)
        def line(values,label):
            return dict(type="scatter",mode="lines",name=label,x=times,y=json_values(values.tolist()))
        charts["equity"].append(line(equity,name))
        charts["net_pnl"].append(line(equity-spec.initial_equity,name))
        charts["drawdown"].append(line(loss,name))
        charts["gross_net"].extend([line(equity,name+" net"),line(gross,name+" same-path gross")])
        for key,table in (("daily",daily),("monthly",monthly)):
            charts[key].append(dict(type="bar",name=name,x=table.period.tolist(),y=json_values(table["return"].tolist()),
                                    text=table.return_status.tolist(),hovertemplate="%{x}: %{y}<br>%{text}<extra>%{fullData.name}</extra>"))
        scenarios.append(dict(id=name,status=meta["status"],fee_rate=result.spec.fee_rate,
                              slippage_bps=result.spec.slippage_bps,metrics=json_values(metrics),
                              halt_reason=meta["halt_reason"],terminal_residual=execution["terminal_residual"]))
    charts["comparison"]=[dict(type="bar",name="Net PnL",x=[s["id"] for s in scenarios],
                              y=[s["metrics"]["net_pnl"] for s in scenarios])]
    titles={"equity":"Equity curve","net_pnl":"Cumulative net PnL","drawdown":"Completed-close drawdown",
            "daily":"Daily returns","monthly":"Monthly returns",
            "gross_net":"Gross versus net: same executed path, supplied funding included",
            "comparison":"Fixed cost-scenario comparison"}
    return dict(schema_version=1,instrument="BTCUSDT",funding_label=shared[3],
                period_start=shared[1].isoformat(),period_end=shared[2].isoformat(),
                scenarios=scenarios,deferred_metrics=DEFERRED,
                figures=[_figure(titles[key],traces,percent=key in ("drawdown","daily","monthly")) for key,traces in charts.items()])


@dataclass(frozen=True)
class DashboardResult:
    status: str
    reason: str | None
    html: str | None
    dependency_version: str | None


def render_dashboard(payload: dict, *, title: str = "Quant research experiment") -> DashboardResult:
    """Self-contained HTML; missing/unsupported Plotly is an explicit optional result."""
    if not isinstance(payload,dict) or payload.get("schema_version")!=1 or not payload.get("scenarios") or not isinstance(payload.get("figures"),list):
        raise ValueError("Validated dashboard payload required")
    if not isinstance(title,str) or not title.strip(): raise ValueError("Explicit nonempty report title required")
    try:
        version=importlib.metadata.version("plotly")
        parts=version.split(".")
        supported=(int(parts[0]),int(parts[1])) >= (5,9)
        if not supported:
            return DashboardResult("unavailable","Plotly >=5.9 required",None,version)
        pio=importlib.import_module("plotly.io")
    except (ImportError,importlib.metadata.PackageNotFoundError):
        return DashboardResult("unavailable","Optional Plotly dependency is not installed",None,None)
    sections=[]
    for s in payload["scenarios"]:
        rows=[]
        for key,label,status_key in DISPLAY:
            if key not in s["metrics"]: raise ValueError("Dashboard metric missing")
            value=s["metrics"][key]
            status=s["metrics"].get(status_key,"available") if status_key else "available"
            if value is None:
                text=status if status!="available" else "unavailable: no value"
                raw=""
            else:
                if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
                    raise ValueError("Dashboard metric must be finite or unavailable")
                text=raw=format(value,".17g")
            if key=="funding" and "excluding funding" in payload["funding_label"]:
                label="Funding status"
                text="Excluded; modeled cash flow "+text+" USDT"
            rows.append('<tr><th>'+escape(label)+'</th><td data-metric="'+escape(key)+'" data-value="'+escape(raw)+'">'+escape(text)+'</td></tr>')
        unavailable=[key.removesuffix("_status")+": "+value for key,value in s["metrics"].items()
                     if key.endswith("_status") and isinstance(value,str) and value.startswith("unavailable")]
        notes="".join("<li>"+escape(value)+"</li>" for value in unavailable)
        sections.append('<section class="scenario" data-scenario="'+escape(s["id"])+'"><h2>'+escape(s["id"])+'</h2><p>Status: '+escape(s["status"])+'; fee '+escape(str(s["fee_rate"]))+
                        '; slippage '+escape(str(s["slippage_bps"]))+' bps</p><table>'+''.join(rows)+'</table>'+
                        ('<p>Unavailable source metrics</p><ul>'+notes+'</ul>' if notes else '')+'</section>')
    for i,figure in enumerate(payload["figures"]):
        chart=pio.to_html(figure,include_plotlyjs=True if i==0 else False,full_html=False,
                        div_id="quant-chart-"+str(i),config={"responsive":True},validate=True,auto_play=False)
        sections.append('<section class="chart" data-chart="'+str(i)+'">'+chart+'</section>')
    notes=''.join('<li>'+escape(label)+': '+escape(reason)+'</li>' for label,reason in payload["deferred_metrics"].items())
    html=('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+escape(title)+'</title><style>'+
         'body{font:16px Arial,sans-serif;max-width:1440px;margin:32px auto;padding:0 24px;color:#162333}'+
         'table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:8px;border-bottom:1px solid #ddd}'+
         'section{margin:24px 0}h1{font-size:28px}.chart{overflow:hidden}.scenario{max-width:100%}</style></head><body><h1>'+escape(title)+'</h1><p>'+
         escape(payload["instrument"]+' | '+payload["period_start"]+' to '+payload["period_end"])+'</p><p>'+
         escape(payload["funding_label"])+'</p><p>Engineering results; hypothetical costs. This sample does not establish economic alpha or profitability. Same-path gross is not a separately resized zero-cost replay.</p>'+
         ''.join(sections)+'<h2>Deferred metric contracts</h2><ul>'+notes+'</ul></body></html>')
    return DashboardResult("available",None,html,version)


def render_verified_dashboard(run: VerifiedRun, *, title: str = "Quant research experiment") -> DashboardResult:
    """Only already verified artifact bytes, never an arbitrary input path."""
    if not isinstance(run,VerifiedRun): raise ValueError("Verified completed run required")
    payload=run.artifacts.get("dashboard_payload.json")
    if payload is None: raise ValueError("Completed run has no dashboard payload")
    return render_dashboard(json.loads(payload),title=title)


def verify_dashboard_html(html: str, payload: dict) -> dict:
    """Check rendered values/assets/figure data against the supplied source payload.

    Structural verification is independent of browser rendering. No metrics are
    recomputed and no data files, network or backtest are used.
    """
    from html.parser import HTMLParser
    import re
    from plotly.offline import get_plotlyjs

    class Reader(HTMLParser):
        def __init__(self):
            super().__init__()
            self.scenario=None
            self.cell=None
            self.metrics={}
            self.charts=[]
            self.external=[]
            self.ids=[]
        def handle_starttag(self, tag, attrs):
            attrs=dict(attrs)
            if "id" in attrs: self.ids.append(attrs["id"])
            if tag in ("script","img","iframe","link"):
                asset=attrs.get("src") or (attrs.get("href") if tag=="link" else None)
                if asset: self.external.append(asset)
            if tag=="section" and "data-scenario" in attrs:
                self.scenario=attrs["data-scenario"]
                if self.scenario in self.metrics: raise ValueError("Duplicate scenario section")
                self.metrics[self.scenario]={}
            if tag=="section" and "data-chart" in attrs: self.charts.append(attrs["data-chart"])
            if tag=="td" and "data-metric" in attrs:
                key=attrs["data-metric"]
                if self.scenario is None or key in self.metrics[self.scenario]:
                    raise ValueError("Duplicate or unscoped rendered metric")
                self.cell=dict(value=attrs.get("data-value"),text="")
                self.metrics[self.scenario][key]=self.cell
        def handle_data(self,data):
            if self.cell is not None: self.cell["text"]+=data
        def handle_endtag(self,tag):
            if tag=="td": self.cell=None
            if tag=="section": self.scenario=None
    reader=Reader()
    reader.feed(html)
    if reader.external: raise ValueError("External report asset dependency")
    if len(reader.ids)!=len(set(reader.ids)): raise ValueError("Duplicate HTML IDs")
    scenarios=payload["scenarios"]
    if list(reader.metrics)!=[s["id"] for s in scenarios]:
        raise ValueError("Rendered scenario identities differ")
    for scenario in scenarios:
        cells=reader.metrics[scenario["id"]]
        if set(cells)!={key for key,_,_ in DISPLAY}: raise ValueError("Missing rendered metric")
        for key,_,status_key in DISPLAY:
            value=scenario["metrics"][key]
            cell=cells[key]
            expected="" if value is None else format(value,".17g")
            if cell["value"]!=expected: raise ValueError("Rendered metric value differs")
            if value is None:
                status=scenario["metrics"].get(status_key,"available") if status_key else "available"
                status=status if status!="available" else "unavailable: no value"
                if status not in cell["text"]: raise ValueError("Unavailable status lost")
            if key=="funding" and "excluding funding" in payload["funding_label"]:
                if not cell["text"].startswith("Excluded;"): raise ValueError("Funding exclusion lost")
    if reader.charts!=[str(i) for i in range(len(payload["figures"]))]:
        raise ValueError("Missing chart sections")
    bundle=get_plotlyjs()
    if html.count(bundle)!=1: raise ValueError("Plotly JavaScript must be embedded exactly once")
    decoder=json.JSONDecoder()
    matches=list(re.finditer(r'Plotly\.newPlot\(\s*"quant-chart-(\d+)"\s*,\s*',html))
    if len(matches)!=len(payload["figures"]): raise ValueError("Missing Plotly initializers")
    for i,match in enumerate(matches):
        if int(match.group(1))!=i: raise ValueError("Chart order differs")
        data,end=decoder.raw_decode(html,match.end())
        if data!=payload["figures"][i]["data"]: raise ValueError("Rendered chart trace data differs")
        comma=end
        while html[comma].isspace(): comma+=1
        if html[comma]!=",": raise ValueError("Malformed Plotly initializer")
        comma+=1
        while html[comma].isspace(): comma+=1
        layout,end=decoder.raw_decode(html,comma)
        title=layout["title"]
        if (title["text"] if isinstance(title,dict) else title)!=payload["figures"][i]["layout"]["title"]:
            raise ValueError("Chart title differs")
    return dict(status="passed",scenarios=len(scenarios),metric_cells=sum(map(len,reader.metrics.values())),
                charts=len(matches),embedded_plotly_bundles=1,external_assets=reader.external,
                unavailable_statuses_preserved=True,trace_data_matches=True,
                browser_verification="not performed by structural checker")

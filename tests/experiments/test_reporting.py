"""Reporting consumes validated results; optional dependency never changes finance."""
from copy import deepcopy
import json
from types import SimpleNamespace

import pytest
from pandas.testing import assert_frame_equal

from quant_research.experiments.config import build_alpha,build_strategy
from quant_research.experiments.runner import synthetic_policy
from quant_research.experiments.reporting import build_dashboard_payload,render_dashboard,render_verified_dashboard,DEFERRED
from quant_research.data.access import load_dataset
from quant_research.data.resampling import completed_bars
from quant_research.backtest.runner import BacktestSpec,run_backtest
from quant_research.analytics.performance import AnalyticsSpec,performance_metrics,execution_metrics
from quant_research.experiments.artifacts import VerifiedRun,canonical_json


@pytest.fixture
def results(config):
    value=config.to_dict()
    base=load_dataset(config.dataset,synthetic_policy(config))
    signals=build_alpha(config).compute(completed_bars(base,15,config.dataset.end_exclusive))
    return {s["id"]:run_backtest(base,signals,build_strategy(config),BacktestSpec(value["initial_equity"],s["fee_rate"],s["slippage_bps"]))
            for s in value["cost_scenarios"]}


def test_payload_matches_existing_analytics_charts_and_keeps_results_unchanged(results):
    before={name:result.ledger for name,result in results.items()}
    payload=build_dashboard_payload(results)
    assert [s["id"] for s in payload["scenarios"]]==["primary","zero_cost","fee_only","higher_slip"]
    assert len(payload["figures"])==7
    for scenario in payload["scenarios"]:
        result=results[scenario["id"]]
        meta=result.metadata
        spec=AnalyticsSpec(result.spec.initial_equity,result.signals.dataset_spec.start_inclusive,
                           result.signals.dataset_spec.end_exclusive,funding_label=meta["funding_label"])
        assert scenario["metrics"]==performance_metrics(result.ledger,spec)|execution_metrics(result.ledger,spec)
        assert_frame_equal(before[scenario["id"]],result.ledger)
    trace=payload["figures"][0]["data"][0]
    assert trace["y"][0]==100000
    assert trace["y"][1:]==results["primary"].ledger.equity.tolist()
    assert payload["figures"][2]["data"][0]["y"][-1]>=0
    assert "funding included" in payload["figures"][5]["layout"]["title"]
    json.dumps(payload,allow_nan=False)


def test_missing_Plotly_returns_clean_optional_status(results,monkeypatch):
    import quant_research.experiments.reporting as reporting
    def missing(name): raise reporting.importlib.metadata.PackageNotFoundError(name)
    monkeypatch.setattr(reporting.importlib.metadata,"version",missing)
    result=render_dashboard(build_dashboard_payload(results))
    assert result.status=="unavailable" and result.html is None
    assert "not installed" in result.reason


def test_old_Plotly_is_explicitly_unsupported(results,monkeypatch):
    import quant_research.experiments.reporting as reporting
    monkeypatch.setattr(reporting.importlib.metadata,"version",lambda name:"4.14.3")
    result=render_dashboard(build_dashboard_payload(results))
    assert result.status=="unavailable" and ">=5.9" in result.reason


def test_HTML_chart_payload_values_embedded_assets_and_unavailable_status(results,monkeypatch):
    import quant_research.experiments.reporting as reporting
    calls=[]
    def to_html(figure,**kwargs):
        calls.append((deepcopy(figure),kwargs))
        return '<div id="'+kwargs["div_id"]+'">chart</div>'
    monkeypatch.setattr(reporting.importlib.metadata,"version",lambda name:"6.0.0")
    monkeypatch.setattr(reporting.importlib,"import_module",lambda name:SimpleNamespace(to_html=to_html))
    payload=build_dashboard_payload(results)
    payload["scenarios"][0]["metrics"]["total_return"]=None
    payload["scenarios"][0]["metrics"]["total_return_status"]="unavailable: nonpositive equity"
    result=render_dashboard(payload)
    assert result.status=="available" and result.html.startswith("<!doctype html>")
    assert "unavailable: nonpositive equity" in result.html
    assert 'data-metric="initial_equity" data-value="100000"' in result.html
    assert len(calls)==7 and calls[0][1]["include_plotlyjs"] is True
    assert all(not opts["include_plotlyjs"] for _,opts in calls[1:])
    assert all(opts["full_html"] is False and opts["validate"] is True for _,opts in calls)
    assert calls[0][0]==payload["figures"][0]
    assert "cdn.plot.ly" not in result.html
    assert all(reason in result.html for reason in DEFERRED.values())


def test_verified_artifact_only_render_boundary(results,monkeypatch):
    import quant_research.experiments.reporting as reporting
    def missing(name): raise reporting.importlib.metadata.PackageNotFoundError(name)
    monkeypatch.setattr(reporting.importlib.metadata,"version",missing)
    payload=build_dashboard_payload(results)
    verified=VerifiedRun({},{"dashboard_payload.json":canonical_json(payload)})
    assert render_verified_dashboard(verified).status=="unavailable"
    with pytest.raises(ValueError): render_verified_dashboard("unverified-path")
    with pytest.raises(ValueError): render_verified_dashboard(VerifiedRun({},{}))


def test_missing_metric_contracts_are_explicitly_deferred(results):
    payload=build_dashboard_payload(results)
    assert payload["deferred_metrics"]==DEFERRED
    forbidden={"win_rate","profit_factor","average_holding_time","sortino","btc_buy_hold"}
    for scenario in payload["scenarios"]: assert not forbidden.intersection(scenario["metrics"])


def test_installed_plotly_self_contained_exact_payload_and_statuses(results):
    pytest.importorskip("plotly")
    from quant_research.experiments.reporting import verify_dashboard_html
    from plotly.offline import get_plotlyjs
    payload=build_dashboard_payload(results)
    payload["scenarios"][0]["metrics"]["total_return"]=None
    payload["scenarios"][0]["metrics"]["total_return_status"]="unavailable: nonpositive equity"
    before=deepcopy(payload)
    title="January 2020 Development Engineering Smoke"
    result=render_verified_dashboard(VerifiedRun({},{"dashboard_payload.json":canonical_json(payload)}),title=title)
    assert result.status=="available"
    check=verify_dashboard_html(result.html,payload)
    assert check["metric_cells"]==60 and check["charts"]==7
    assert check["external_assets"]==[] and check["trace_data_matches"]
    assert result.html.count(get_plotlyjs())==1
    assert title in result.html and "Excluded; modeled cash flow 0 USDT" in result.html
    assert "unavailable: nonpositive equity" in result.html
    assert payload==before


def test_installed_plotly_verifier_rejects_tampered_values_and_assets(results):
    pytest.importorskip("plotly")
    from quant_research.experiments.reporting import verify_dashboard_html
    payload=build_dashboard_payload(results)
    result=render_dashboard(payload)
    changed=result.html.replace('data-metric="initial_equity" data-value="100000"',
                                'data-metric="initial_equity" data-value="100001"',1)
    with pytest.raises(ValueError,match="metric value differs"):
        verify_dashboard_html(changed,payload)
    external=result.html.replace("</body>",'<script src="https://example.test/plotly.js"></script></body>')
    with pytest.raises(ValueError,match="External"):
        verify_dashboard_html(external,payload)
    source=deepcopy(payload)
    source["figures"][0]["data"][0]["y"][-1]+=1
    with pytest.raises(ValueError,match="trace data differs"):
        verify_dashboard_html(result.html,source)


def test_report_title_is_escaped_and_invalid_title_denied(results,monkeypatch):
    import quant_research.experiments.reporting as reporting
    monkeypatch.setattr(reporting.importlib.metadata,"version",lambda name:"6.3.1")
    monkeypatch.setattr(reporting.importlib,"import_module",lambda name:SimpleNamespace(to_html=lambda *a,**k:"<div>chart</div>"))
    payload=build_dashboard_payload(results)
    html=render_dashboard(payload,title="<January & Development>").html
    assert "<title>&lt;January &amp; Development&gt;</title>" in html
    for title in ("",None):
        with pytest.raises(ValueError,match="title"):
            render_dashboard(payload,title=title)

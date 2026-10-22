"""Hand-worked spot accounting and reporting tests; invented prices only."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quant_research.backtest.buy_and_hold import buy_and_hold
from quant_research.experiments.buy_hold_reporting import render_buy_hold, export_pngs, png_dimensions, POWERSHELL


def candles(close=(110.,80.,120.), opening=100., start="2020-01-01T00:00:00Z"):
    close=np.asarray(close)
    return pd.DataFrame(dict(timestamp=pd.date_range(start,periods=len(close),freq="15min"),
        open=opening,high=np.maximum(opening,close)+1,low=np.minimum(opening,close)-1,close=close,volume=1.))


def test_buy_once_fixed_inventory_and_close_timestamps():
    result=buy_and_hold(candles())
    m=result.metrics
    assert m["quantity_btc"]==1000.
    assert result.curve.equity_usd.tolist()==[100000.,110000.,80000.,120000.]
    assert m["final_equity_usd"]==120000.
    assert m["total_return"]==pytest.approx(.2)
    assert m["max_drawdown"]==pytest.approx(1-80000/110000)
    assert m["entry_timestamp"]=="2020-01-01T00:00:00+00:00"
    assert m["final_valuation_timestamp"]=="2020-01-01T00:45:00+00:00"
    assert len(result.trades)==1 and result.trades.side.tolist()==["BUY"]
    assert result.trades.cash_after_usd.iloc[0]==0.
    assert result.curve.quantity_btc.eq(1000.).all()
    assert result.reconciliation["status"]=="passed"
    assert m["max_normalized_difference"]<1e-10
    assert m["sharpe_ratio"] is None


def test_entry_open_anchor_and_first_candle_loss_are_included():
    result=buy_and_hold(candles((80.,90.),opening=100.))
    assert result.metrics["max_drawdown"]==pytest.approx(.2)
    assert result.curve.btc_normalized.tolist()==[100.,80.,90.]
    assert result.curve.equity_normalized.tolist()==[100.,80.,90.]
    assert result.metrics["entry_price_usd"]==100.
    assert result.metrics["final_btc_price_usd"]==90.


def test_daily_sharpe_and_elapsed_cagr_independent_hand_calculation():
    closes=np.r_[np.repeat(110.,96),np.repeat(99.,96),np.repeat(118.8,96)]
    result=buy_and_hold(candles(closes))
    returns=np.array([.1,-.1,.2])
    expected_sharpe=returns.mean()/returns.std(ddof=1)*np.sqrt(365)
    assert result.metrics["daily_return_count"]==3
    assert result.metrics["sharpe_ratio"]==pytest.approx(expected_sharpe)
    assert result.metrics["cagr"]==pytest.approx(1.188**(365/3)-1)
    assert result.reconciliation["analytical"]["max_drawdown"]==pytest.approx(.1)


@pytest.mark.parametrize("initial", [0.,-1.,float("nan"),float("inf"),True])
def test_invalid_capital(initial):
    with pytest.raises(ValueError): buy_and_hold(candles(),initial)


@pytest.mark.parametrize("start", ["2025-01-01T00:00:00Z","2026-01-01T00:00:00Z"])
def test_oos_frames_rejected(start):
    with pytest.raises(PermissionError):buy_and_hold(candles(start=start))


def test_last_development_close_is_allowed_without_oos_candle():
    result=buy_and_hold(candles((100.,101.),start="2024-12-31T23:30:00Z"))
    assert result.metrics["final_valuation_timestamp"]=="2025-01-01T00:00:00+00:00"
    assert result.metrics["final_bar_open"]=="2024-12-31T23:45:00+00:00"


def test_future_price_cannot_change_entry_quantity():
    a=buy_and_hold(candles())
    b=buy_and_hold(candles((110.,80.,12000.)))
    assert a.metrics["quantity_btc"]==b.metrics["quantity_btc"]
    pd.testing.assert_frame_equal(a.trades,b.trades)


def test_missing_calendar_rejected_without_repair():
    frame=candles().drop(index=1)
    with pytest.raises(ValueError,match="consecutive"):buy_and_hold(frame)


def test_decimal_oracle_reports_float_discrepancies():
    result=buy_and_hold(candles((113.3,80.1,127.9),opening=103.7))
    assert result.reconciliation["status"]=="passed"
    assert set(result.reconciliation["signed_differences"])=={"quantity_btc","final_equity_usd","total_return","max_drawdown","cagr"}
    assert result.reconciliation["analytical"]["final_equity_usd"]==pytest.approx(100000/103.7*127.9)


def test_html_is_standalone_has_metrics_before_figures_and_full_timestamps():
    result=buy_and_hold(candles())
    html=render_buy_hold(result)
    assert "plotly.js" in html
    assert '<script src=' not in html
    assert html.index("Final equity")<html.index("id='normalized-chart'")
    assert result.metrics["entry_timestamp"] in html
    assert result.metrics["final_valuation_timestamp"] in html
    assert "UTC daily completed-close" in html
    assert "initial open anchor" in html
    assert "risk-free rate 0" in html


def test_installed_browser_exports_three_high_resolution_charts(tmp_path):
    if not POWERSHELL.is_file():
        pytest.skip("Installed WSL Windows renderer unavailable")
    result=buy_and_hold(candles(np.linspace(80,120,192)))
    report=tmp_path/"report.html"
    report.write_text(render_buy_hold(result))
    images,proof=export_pngs(report)
    assert len(images)==3
    assert all(png_dimensions(raw)==(2400,1200) for raw in images.values())
    assert proof["zoom"] and proof["hover"] and proof["legend_toggle"]
    assert proof["chart_points"]==[193]*3
    assert not proof["external_resources"] and not proof["errors"]
    for exported in proof["export_proofs"]:
        assert all(label["width"]>=40 for label in exported["legend_labels"])

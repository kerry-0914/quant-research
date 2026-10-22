"""Standalone Plotly reporting and installed-browser PNG export; no market IO."""
import base64
from html import escape
import json
from pathlib import Path
import struct
import subprocess

from quant_research.backtest.buy_and_hold import BuyHoldResult

PNG_NAMES = ("normalized_comparison.png", "equity_curve.png", "drawdown.png")
POWERSHELL = Path("/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def render_buy_hold(result: BuyHoldResult) -> str:
    """Embed all 15m marks and Plotly JS; no CDN or remote assets."""
    from plotly.offline import get_plotlyjs
    m = result.metrics
    displays = [
        ("Initial capital", f'${m["initial_capital_usd"]:,.2f}'),
        ("Final equity", f'${m["final_equity_usd"]:,.2f}'),
        ("Total return", f'{m["total_return"]:.4%}'), ("CAGR", f'{m["cagr"]:.4%}' if m["cagr"] is not None else m["cagr_status"]),
        ("Daily annualized Sharpe", f'{m["sharpe_ratio"]:.6f}' if m["sharpe_ratio"] is not None else m["sharpe_status"]),
        ("Maximum drawdown depth", f'{m["max_drawdown"]:.4%}'),
        ("Entry UTC", m["entry_timestamp"]), ("Entry price", f'${m["entry_price_usd"]:,.8f}'),
        ("BTC held", f'{m["quantity_btc"]:.12f} BTC'),
        ("Final valuation UTC", m["final_valuation_timestamp"]),
        ("Final BTC price", f'${m["final_btc_price_usd"]:,.8f}'),
        ("Maximum normalized difference", format(m["max_normalized_difference"], ".17g")),
    ]
    cells = "".join("<div class='metric'><span>"+escape(label)+"</span><strong>"+escape(value)+"</strong></div>" for label,value in displays)
    curve = result.curve
    payload = dict(t=[t.isoformat() for t in curve.timestamp],
        btc=curve.btc_normalized.tolist(), normalized=curve.equity_normalized.tolist(),
        equity=curve.equity_usd.tolist(), dd=(curve.drawdown*100).tolist(), metrics=m)
    data = json.dumps(payload, allow_nan=False, separators=(",", ":")).replace("</", "<\\/")
    ledger = result.trades.to_html(index=False, border=0, float_format=lambda x:format(x,".12g"))
    reconciliation = escape(json.dumps(result.reconciliation, indent=2, allow_nan=False))
    script = r"""
const D=PAYLOAD, M=D.metrics, ids=['normalized-chart','equity-chart','drawdown-chart'];
window.reportErrors=[];window.addEventListener('error',e=>window.reportErrors.push(e.message));
function trace(name,y,color,dash) {
 return {type:'scatter',mode:'lines',name,x:D.t,y,
 line:{color,width:2,dash:dash||'solid'},hovertemplate:'%{x|%Y-%m-%d %H:%M} UTC<br>%{y:,.6f}<extra>%{fullData.name}</extra>'};
}
function layout(title,ytitle) {return {
 title:{text:title},template:'plotly_white',paper_bgcolor:'white',plot_bgcolor:'white',
 font:{family:'Arial, sans-serif',size:15},height:600,
 margin:{l:110,r:110,t:100,b:100},hovermode:'x unified',
 legend:{orientation:'v',x:.015,y:.99,xanchor:'left',yanchor:'top',
 bgcolor:'rgba(255,255,255,.92)',bordercolor:'#cbd5e1',borderwidth:1,font:{size:18}},
 xaxis:{title:{text:'Date (UTC; completed-close availability)'},type:'date',
 range:[D.t[0],D.t[D.t.length-1]],tickformat:'%Y-%m',hoverformat:'%Y-%m-%d %H:%M UTC',
 rangeslider:{visible:false},
 rangeselector:{buttons:[{count:1,label:'1m',step:'month',stepmode:'backward'},
 {count:1,label:'1y',step:'year',stepmode:'backward'},{label:'All',step:'all'}]}},
 yaxis:{title:{text:ytitle},gridcolor:'#e4e9ef',zerolinecolor:'#cbd5e1'}
};}
let equityLayout=layout('Portfolio equity — fixed BTC quantity, no rebalancing','Portfolio value (USD)');
equityLayout.annotations=[{x:M.drawdown_trough_timestamp,y:M.drawdown_trough_equity_usd,
 text:'Maximum drawdown: '+(M.max_drawdown*100).toFixed(2)+'%<br>from '+M.drawdown_peak_timestamp.slice(0,10),
 showarrow:true,arrowhead:2,ax:30,ay:65,bgcolor:'white',bordercolor:'#dc2626'}];
let marker=(name,x,y,color,symbol)=>({type:'scatter',mode:'markers',name,x:[x],y:[y],
 marker:{size:11,color,symbol},hovertemplate:'%{x}<br>$%{y:,.2f}<extra>%{fullData.name}</extra>'});
const figures=[
 {data:[trace('BTC close / entry open × 100',D.btc,'#2563eb'),
        trace('Buy & Hold equity / initial capital × 100',D.normalized,'#ea580c','dash')],
  layout:layout('BTC price vs Buy & Hold equity — normalized to entry = 100','Normalized value (entry = 100)')},
 {data:[trace('Buy & Hold equity (USD)',D.equity,'#0f766e'),
        marker('Entry',M.entry_timestamp,M.initial_capital_usd,'#16a34a','triangle-up'),
        marker('Final mark (BTC still held)',M.final_valuation_timestamp,M.final_equity_usd,'#2563eb','circle'),
        marker('Drawdown peak',M.drawdown_peak_timestamp,M.drawdown_peak_equity_usd,'#b45309','diamond'),
        marker('Drawdown trough',M.drawdown_trough_timestamp,M.drawdown_trough_equity_usd,'#dc2626','x')],
  layout:equityLayout},
 {data:[trace('Drawdown from running equity peak (%)',D.dd,'#dc2626')],
  layout:layout('Completed-close drawdown (including initial capital anchor)','Drawdown (%)')}
];
figures[2].data[0].fill='tozeroy';figures[2].data[0].fillcolor='rgba(220,38,38,.12)';
window.reportReady=document.fonts.ready.then(()=>Promise.all(figures.map((f,i)=>Plotly.newPlot(ids[i],f.data,f.layout,
 {responsive:true,displaylogo:false,toImageButtonOptions:{format:'png',width:2400,height:1200,scale:1}}))));
const exportMatch=location.hash.match(/^#export-([012])$/);
if(exportMatch) {
 window.reportReady.then(async()=>{
   const proof={status:'passed',plotly_version:Plotly.version,errors:window.reportErrors,
    chart_points:ids.map(id=>document.getElementById(id).data[0].x.length),
    png_width:2400,png_height:1200,external_resources:performance.getEntriesByType('resource').map(r=>r.name)};
   let graph=document.getElementById(ids[0]), prior=JSON.stringify(graph.layout.xaxis.range);
   await Plotly.relayout(graph,{'xaxis.range':[D.t[0],D.t[Math.max(1,Math.floor(D.t.length/4))]]});
   proof.zoom=JSON.stringify(graph.layout.xaxis.range)!==prior;
   await Plotly.relayout(graph,{'xaxis.range':[D.t[0],D.t[D.t.length-1]]});
   await Plotly.restyle(graph,{visible:'legendonly'},[1]);proof.legend_toggle=graph.data[1].visible==='legendonly';
   await Plotly.restyle(graph,{visible:true},[1]);
   Plotly.Fx.hover(graph,[{curveNumber:0,pointNumber:1},{curveNumber:1,pointNumber:1}]);
   proof.hover=!!graph.querySelector('.hoverlayer').textContent.trim();Plotly.Fx.unhover(graph);
   if(!proof.zoom||!proof.legend_toggle||!proof.hover||proof.errors.length||proof.external_resources.length)
     throw Error('Browser interaction/resource verification failed');
   const selected=document.getElementById(ids[Number(exportMatch[1])]);
   for(const child of document.body.children) child.style.display='none';
   selected.style.display='block';selected.style.width='2400px';selected.style.height='1200px';
   document.body.style.cssText='margin:0;padding:0;max-width:none;width:2400px';
   document.documentElement.style.overflow='hidden';
   await Plotly.relayout(selected,{width:2400,height:1200,'font.size':22});
   const labels=Array.from(selected.querySelectorAll('.legendtext')).map(e=>({text:e.textContent,
    width:e.getBoundingClientRect().width,top:e.getBoundingClientRect().top,bottom:e.getBoundingClientRect().bottom}));
   proof.legend_labels=labels;
   if(labels.some(e=>e.width<40)||labels.some((e,i)=>i>0&&e.top<labels[i-1].bottom-1))
     throw Error('Unreadable/overlapping chart legend');
   proof.export_chart=Number(exportMatch[1]);
   document.getElementById('export-proof').textContent=JSON.stringify(proof);
 }).catch(e=>document.getElementById('export-proof').textContent=JSON.stringify({status:'FAILED',error:String(e),errors:window.reportErrors}));
}
""".replace("PAYLOAD", data)
    notes = (
        "Frictionless diagnostic benchmark, not realistic net trading performance. "
        "Spot-equivalent cash/inventory accounting on Binance USD-M perpetual-source BTCUSDT quotes; "
        "USD assumes USDT parity. Fees, slippage and funding are zero. No margin, leverage, shorting or Alpha. "
        "The shared perpetual engine is not used because opening notional is not deducted there and its runner "
        "requires last-open flattening; those frozen accounting conventions remain unchanged. "
        "One purchase at the first Development open; BTC remains held at the final mark. "
        "Each candle close is plotted at open + 15 minutes, when completed OHLCV is available. "
        "The initial open anchor is 100 for both normalized curves, followed by the first candle's actual close; "
        "neither curve is rebased to that first close. Their only possible difference is floating-point rounding. "
        "The final plotted time is 2025-01-01 00:00 UTC, representing the close of the 2024-12-31 23:45 Development candle; "
        "no 2025 candle or OOS price is used. All 15m closes are retained; no daily chart downsampling. "
        "Drawdown uses completed-close marks and the initial capital anchor, not intrabar lows. "
        +m["sharpe_convention"]+". "+m["cagr_convention"]+".")
    return ("<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>BTC Buy & Hold — Development diagnostic</title><style>"
        "body{font:16px Arial,sans-serif;max-width:1600px;margin:28px auto;padding:0 24px;color:#17283b}"
        ".metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}"
        ".metric{padding:14px;background:#eff5fa;border-radius:8px}.metric span{display:block;font-size:14px;color:#506579}"
        ".metric strong{display:block;margin-top:6px}table{border-collapse:collapse;font-size:13px}td,th{padding:8px;border:1px solid #ddd}"
        "pre{white-space:pre-wrap;overflow-wrap:anywhere}p{line-height:1.6}.chart{min-height:600px}</style>"
        "<script>"+get_plotlyjs()+"</script></head><body>"
        "<h1>BTC Buy & Hold — 2020–2024 Development</h1>"
        "<p>100% long BTC · $100,000 initial capital · zero costs · frictionless diagnostic</p>"
        "<div class='metrics'>"+cells+"</div><p>"+escape(notes)+"</p>"
        +"".join("<div class='chart' id='"+id+"'></div>" for id in ("normalized-chart","equity-chart","drawdown-chart"))
        +"<h2>Trade ledger (USD and BTC)</h2>"+ledger
        +"<h2>Independent analytical reconciliation</h2><pre>"+reconciliation+"</pre>"
        +"<pre id='export-proof' hidden></pre><script>"+script+"</script></body></html>")


def png_dimensions(raw: bytes) -> tuple[int, int]:
    if raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[12:16] != b"IHDR":
        raise ValueError("Invalid PNG export")
    return struct.unpack(">II", raw[16:24])


def export_pngs(report_path: Path) -> tuple[dict[str, bytes], dict]:
    """Use existing Windows Chrome in WSL; no installation or network access.

    Browser profile/logs go to its OS temp directory, outside immutable results.
    Only rendered Development-report bytes are exposed to the browser.
    """
    if not POWERSHELL.is_file():
        raise RuntimeError("Installed Windows PowerShell/Chrome renderer unavailable")
    if not report_path.is_absolute() or not report_path.is_file():
        raise ValueError("Expected local WSL report path")
    uri = "file://wsl.localhost/Ubuntu" + report_path.as_posix()
    # All interpolated paths are application-produced; escape PS string literals.
    quote = lambda value: "'" + value.replace("'", "''") + "'"
    command = r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$proofs=@();$images=@()
$browserPath=BROWSER
foreach($chartIndex in 0..2) {
 $profilePath=Join-Path $env:TEMP ('quant-task12d-'+[guid]::NewGuid().ToString('N'))
 $stdoutPath=$profilePath+'-dom.txt';$stderrPath=$profilePath+'-stderr.txt';$imagePath=$profilePath+'-chart.png'
 $pageUri=URI+('#export-'+$chartIndex)
 $argsList=@('--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check',
  '--disable-background-networking','--disable-sync','--disable-extensions','--disable-component-update',
  '--allow-file-access-from-files','--disable-features=MediaRouter,OptimizationHints',
  '"--host-resolver-rules=MAP * ~NOTFOUND"','--virtual-time-budget=120000',
  '--window-size=2400,1200',('--user-data-dir='+$profilePath),('--screenshot='+$imagePath),'--dump-dom',$pageUri)
 $p=Start-Process -FilePath $browserPath -ArgumentList $argsList -WindowStyle Hidden -PassThru -Wait -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
 if($p.ExitCode -ne 0){throw ('Browser failed: '+$p.ExitCode+'; '+$stderrPath)}
 $dom=[IO.File]::ReadAllText($stdoutPath)
 $match=[regex]::Match($dom,'<pre id="export-proof"[^>]*>([\s\S]*?)</pre>')
 if(-not $match.Success){throw ('Missing browser proof; '+$stdoutPath)}
 $proof=[Net.WebUtility]::HtmlDecode($match.Groups[1].Value)
 if(-not $proof){throw ('Browser export not ready; '+$stdoutPath)}
 $obj=$proof|ConvertFrom-Json
 if($obj.status -ne 'passed'){throw $proof}
 $obj|Add-Member -NotePropertyName browser_version -NotePropertyValue ((Get-Item -LiteralPath $browserPath).VersionInfo.ProductVersion)
 $obj|Add-Member -NotePropertyName dom_log -NotePropertyValue $stdoutPath
 $obj|Add-Member -NotePropertyName stderr_log -NotePropertyValue $stderrPath
 $proofs+= $obj
 $images+= ('data:image/png;base64,'+[Convert]::ToBase64String([IO.File]::ReadAllBytes($imagePath)))
}
$result=($proofs[0]|ConvertTo-Json -Depth 5 -Compress)|ConvertFrom-Json
$result|Add-Member -NotePropertyName export_method -NotePropertyValue 'Installed Chrome headless rendered-chart screenshots; no Kaleido'
$result|Add-Member -NotePropertyName export_proofs -NotePropertyValue $proofs
$result|Add-Member -NotePropertyName images -NotePropertyValue $images
$result|ConvertTo-Json -Depth 10 -Compress
""".replace("BROWSER", quote(CHROME)).replace("URI", quote(uri))
    encoded = base64.b64encode(command.encode("utf-16le")).decode("ascii")
    process = subprocess.run([str(POWERSHELL), "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
        capture_output=True, timeout=240)
    if process.returncode:
        raise RuntimeError("PNG browser export failed: "+process.stderr.decode("utf-8", errors="replace")[:2000])
    proof = json.loads(process.stdout.decode("utf-8-sig").strip())
    if proof.get("status") != "passed":
        raise RuntimeError("Browser export verification failed: "+str(proof))
    images = proof.pop("images")
    if len(images) != 3:
        raise ValueError("Three PNG exports required")
    output = {}
    for name, uri in zip(PNG_NAMES, images, strict=True):
        if not uri.startswith("data:image/png;base64,"):
            raise ValueError("Expected PNG data URL")
        raw = base64.b64decode(uri.split(",",1)[1], validate=True)
        if png_dimensions(raw) != (2400,1200):
            raise ValueError("High-resolution export dimensions differ")
        output[name] = raw
    return output, proof

"""Build Previews/Studio/Benchmark.html and the docs table from the benchmark records."""
import json,html
from pathlib import Path
import studio
R=studio.R
DOCS=R/'Docs/Spindle'
PHASES=[('Morning','Morning deliveries',False),('Midday','Midday trade',False),('Evening','Evening cleanup, night',True)]
def build():
    records={}
    for key,_,_ in PHASES:
        p=DOCS/f'Bench{key}.json'
        if p.is_file():records[key]=json.loads(p.read_text(encoding='utf-8'))
    assert records,'No benchmark records'
    rows=[]
    cards=[]
    release=json.loads((DOCS/'Release.json').read_text(encoding='utf-8')) if (DOCS/'Release.json').is_file() else None
    films={f['name'].split('-')[1].split('.')[0]:f for f in json.loads((DOCS/'Films.json').read_text(encoding='utf-8'))['films']} if (DOCS/'Films.json').is_file() else {}
    for key,title,night in PHASES:
        rec=records.get(key)
        if not rec:continue
        assert rec['frames']==rec['rate']*rec['seconds'] and (not night or rec['night'])
        for s in rec['stops']:
            rows.append((title,s))
        stills=''.join(f'<figure><img loading="lazy" src="../../Docs/Spindle/{html.escape(s["still"])}" alt="{html.escape(s["name"])}"><figcaption>{html.escape(s["name"])}</figcaption></figure>' for s in rec['stops'])
        film=films.get(key)
        link=(f'<a href="https://github.com/dylandlr/torrid/releases/download/{release["tag"]}/{html.escape(film["name"])}">{html.escape(film["name"])}</a> ({film["bytes"]//1048576} MB, SHA-256 <code>{film["sha256"][:16]}…</code>, release <a href="{html.escape(release["url"])}">{release["tag"]}</a>)' if release and film else f'<code>{html.escape(rec["film"])}</code>, {rec["filmBytes"]//1048576} MB, kept locally')
        cards.append(f'<section><h2>{html.escape(title)}</h2><p>{rec["frames"]} frames at {rec["rate"]} fps, {rec["seconds"]} s, {rec["receipts"]} / 4 receipts. Film {link}.</p><div class="stills">{stills}</div></section>')
    def cell(ok):return '<td class="ok">pass</td>' if ok else '<td class="bad">fail</td>'
    table=['<table><thead><tr><th>Phase</th><th>Stop</th><th>Standing spot</th><th>Counter solid</th><th>Prompt</th><th>Receipts</th><th>Maps resident</th><th>Vendor maps</th><th>Fallback</th><th>Capture ms mean / p95</th><th>Notice</th></tr></thead><tbody>']
    md=['| Phase | Stop | Stand | Counter | Prompt | Receipts | Maps resident | Vendor maps | Fallback | Capture ms mean / p95 |','| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for title,s in rows:
        table.append(f'<tr><td>{html.escape(title)}</td><td>{html.escape(s["name"])}</td>{cell(s["stand"])}{cell(s["counterSolid"])}{cell(s["prompt"])}<td>{s["receipts"]}</td><td>{s["mapsResident"]} / {s["maps"]}</td><td>{s["vendorResident"]} / {s["vendorMaps"]}</td><td>{s["fallback"]}</td><td>{s["meanMs"]:.1f} / {s["p95Ms"]:.1f}</td><td>{html.escape(s["notice"])}</td></tr>')
        md.append(f'| {title} | {s["name"]} | {"pass" if s["stand"] else "fail"} | {"pass" if s["counterSolid"] else "fail"} | {"pass" if s["prompt"] else "fail"} | {s["receipts"]} | {s["mapsResident"]} / {s["maps"]} | {s["vendorResident"]} / {s["vendorMaps"]} | {s["fallback"]} | {s["meanMs"]:.1f} / {s["p95Ms"]:.1f} |')
    table.append('</tbody></table>')
    packaged=''
    cmp=DOCS/'BenchCompareChimes.json'
    if cmp.is_file():
        c=json.loads(cmp.read_text(encoding='utf-8'))
        rows=''.join(f'<tr><td>{html.escape(ph)}</td><td>{html.escape(s["name"])}</td><td>{s["meanDelta"]:.2f}</td><td>{s["editorMs"]:.1f} / {s["packagedMs"]:.1f}</td><td>{html.escape(s["mapsEditor"])} / {html.escape(s["mapsPackaged"])}</td></tr>' for ph in ('Morning','Midday','Evening') for s in c[ph]['stops'])
        packaged=f'<h2>Packaged Windows build against the editor launcher</h2><p>The same route on the Chimes-edition executable. Mean RGB difference per stop against the editor film (threshold {c["threshold"]:.0f} of 255), worst {c["worstMeanDelta"]:.2f}, {"pass" if c["passed"] else "fail"}. Capture frame time includes writing each frame to disk.</p><table><thead><tr><th>Phase</th><th>Stop</th><th>Mean RGB difference</th><th>Capture ms editor / packaged</th><th>Maps resident editor / packaged</th></tr></thead><tbody>{rows}</tbody></table>'
    page=f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Old Chimes benchmark · Torrid</title>
<style>
:root{{color-scheme:dark;--ink:#f3e9d5;--brass:#e4bd7d}}
*{{box-sizing:border-box}}
body{{margin:0;background:#131717;color:var(--ink);font:16px/1.5 system-ui,sans-serif}}
main{{width:min(1480px,94%);margin:0 auto 3rem}}
nav,header{{display:flex;align-items:center;gap:1rem;flex-wrap:wrap;justify-content:space-between}}
nav{{border-bottom:1px solid #364042;padding:1rem 0;font-size:.76rem;letter-spacing:.14em;text-transform:uppercase}}
a{{color:var(--brass);text-decoration:none}}a:hover{{text-decoration:underline}}
h1{{font:normal clamp(2.1rem,4vw,3.9rem)/1.05 Georgia,serif;margin:.8rem 0}}
h2{{font:normal 1.65rem Georgia,serif;margin:1.6rem 0 .25rem}}
header p,section p{{color:#b3bfbb;max-width:48em}}
.stills{{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:.7rem}}
figure{{margin:0}}figure img{{width:100%;aspect-ratio:16/9;object-fit:cover;background:#0c0f0f}}figcaption{{font-size:.82rem;color:#b3bfbb;padding:.2rem 0}}
table{{border-collapse:collapse;width:100%;font-size:.86rem;margin:1rem 0}}th,td{{border-bottom:1px solid #2b3436;padding:.35rem .5rem;text-align:left;vertical-align:top}}th{{color:#b3bfbb;font-weight:normal}}
td.ok{{color:#9fd3a8}}td.bad{{color:#e08a7a}}code{{color:#b3bfbb}}
footer{{border-top:1px solid #364042;padding:.8rem 0;color:#b3bfbb;font-size:.9rem;margin-top:2rem}}
</style></head>
<body><main>
<nav><a href="index.html">← Production room</a><span>Torrid &nbsp; / &nbsp; Old Chimes</span><a href="Moth.html">Orso Moth</a><a href="Skyline.html">Skyline</a></nav>
<header><h1>The benchmark</h1><p>A continuous five-minute route from the Tram 02 approach through Orso's counter, the ice cart, the pear house, the pottery, the instrument makers, a public tap and the skyline, filmed at twelve frames a second in each market phase from the editor launcher at 1280 × 720. The capture frame time includes writing every frame to disk; the engine's own frame time at the counter is in the vendor measurements.</p></header>
{''.join(cards)}
<h2>Per-stop checks</h2>
{''.join(table)}
{packaged}
<footer>Editor launcher · 1280 × 720 · Unreal Engine · records in <a href="../../Docs/Spindle/">Docs/Spindle</a></footer>
</main></body></html>
'''
    (R/'Previews/Studio/Benchmark.html').write_text(page,encoding='utf-8',newline='\n')
    return '\n'.join(md)
if __name__=='__main__':
    md=build()
    doc=R/'Docs/Spindle.md'
    s=doc.read_text(encoding='utf-8')
    if 'BENCH_TABLE' in s:doc.write_text(s.replace('BENCH_TABLE',md),encoding='utf-8',newline='\n')
    print(md)

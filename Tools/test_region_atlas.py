"""Exercise the shipped Greater Vey atlas in an isolated, offline Chrome profile.

Run from any directory with 'python -B Tools/test_region_atlas.py'. A temporary
copy of the page is instrumented after its own script. The archive stays intact.
"""
from pathlib import Path
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "Docs/GreaterVey.html"
VIEWPORTS = ((390, 844), (1366, 900), (320, 640), (750, 940), (751, 940))
CHROME = shutil.which("google-chrome") or shutil.which("chrome") or next(
    (p for p in (Path(os.environ.get(k, "")) / "Google/Chrome/Application/chrome.exe"
                 for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")) if p.is_file()), None)

# Use a frame to test the exact viewport dimensions even when the physical
# Chrome window has a larger minimum size. Only send a small text report back.
WRAPPER = """<!doctype html><meta charset=utf-8><title>Starting atlas</title>
<style>body{margin:0}iframe{border:0}</style>
<script>
onmessage=e=>{
 if(e.source!==document.querySelector('iframe')?.contentWindow)return;
 if(/^(PASS|FAIL) /.test(e.data))document.body.textContent=e.data;
 else document.title=e.data;
};
</script><iframe width="WIDTH" height="HEIGHT" src="atlas.html"></iframe>"""

PROBE = r"""
<script>
(async()=>{
const send=text=>parent.postMessage(text,'*');
const check=(ok,msg)=>{if(!ok)throw new Error(msg)};
const names=STOP_NAMES;
const q=id=>document.getElementById(id);
const all=selector=>Array.from(document.querySelectorAll(selector));
const close=(a,b)=>Math.abs(a-b)<.002;
const seen=new Set();
const widths=new Set();
let stage='load',links=0,markers=0,keys=0,polys=0;
const wait=()=>new Promise(resolve=>setTimeout(resolve,30));
const show=i=>{
  q('stop').value=String(i);
  q('stop').dispatchEvent(new Event('change',{bubbles:true}));
};
const layout=()=>{
  const viewport=document.documentElement.clientWidth;
  check(document.documentElement.scrollWidth<=viewport+1,'page overflow '+document.documentElement.scrollWidth+' vs '+viewport);
  for(const el of all('header,main,section,p,h1,h2,small,article,figure,figcaption,img,select,button,footer,#pick,#map,#links,#mode,#coord,.bar')){
    const box=el.getBoundingClientRect();
    if(!box.width)continue;
    const tag=el.id||el.nodeName;
    check(box.left>=-1 && box.right<=viewport+1,tag+' extends beyond viewport ('+box.left+'..'+box.right+')');
    // The deliberately clipped neighbourhood polygons extend beyond the SVG.
    if(tag!=='map' && el.clientWidth>0)
       check(el.scrollWidth<=el.clientWidth+1,tag+' overflow '+el.scrollWidth+' vs '+el.clientWidth);
  }
  const r=q('map').getBoundingClientRect();
  check(r.width>210 && r.height>185,'unusable map size '+r.width+'x'+r.height);
};
const selection=(i,detail)=>{
  check(q('title').textContent===names[i] && q('stop').selectedIndex===i,'wrong destination');
  const s=stops[i];
  check(q('coord').textContent===(s.n/1000).toFixed(2)+' N   /   '+(s.e/1000).toFixed(2)+' E','wrong position');
  check(all('#mode [aria-pressed=true]').length===1 && q(detail?'local':'region').getAttribute('aria-pressed')==='true','map mode');
  check(q('scale').textContent===(detail?'600 × 530 m':'54 × 68 km'),'scale');
  check(q('map').lastElementChild?.textContent===(detail?'100 m':'10 km'),'scale bar');
  const pic=i===15?2:i===12?1:0;
  check(q('photo').src===photos[pic] && q('photo').alt===q('caption').textContent,'photo assignment');
  layout();
};
const photograph=async()=>{
  const im=q('photo');
  if(seen.has(im.src))return;
  check(im.src.startsWith('data:image/jpeg;base64,'),'external photograph');
  if(!im.complete)await new Promise((resolve,reject)=>{im.onload=resolve;im.onerror=reject});
  check(im.naturalWidth>=640 && im.naturalHeight>=200,'image did not load');
  const canvas=document.createElement('canvas');canvas.width=24;canvas.height=10;
  const ctx=canvas.getContext('2d');
  ctx.drawImage(im,0,0,24,10);
  const bytes=ctx.getImageData(0,0,24,10).data;
  check(bytes[3]===255 && new Set(bytes).size>24,'image blank or undecodable');
  seen.add(im.src);widths.add(im.naturalWidth+'x'+im.naturalHeight);
};
const region=()=>{
  const points=all('#map g.point');
  check(points.length===16,'wrong marker count');
  const map=q('map').getBoundingClientRect();
  const disks=[];
  points.forEach((point,i)=>{
    check(point.getAttribute('aria-label')===names[i] && Number(point.dataset.i)===i && point.tabIndex===0,'marker label '+i);
    const [arrival,button]=point.querySelectorAll('circle');
    check(close(+arrival.getAttribute('cx'),stops[i].e*.007) && close(+arrival.getAttribute('cy'),-stops[i].n*.007),'map projection '+i);
    const b=button.getBoundingClientRect();
    check(b.left>=map.left && b.top>=map.top && b.right<=map.right && b.bottom<=map.bottom,'marker clipped '+i);
    const x=b.left+b.width/2,y=b.top+b.height/2,r=b.width/2;
    for(const d of disks)check(Math.hypot(x-d.x,y-d.y)>r+d.r,'overlapping markers '+i);
    disks.push({x,y,r});
  });
};
const street=i=>{
  const areas=all('#map polygon'),s=stops[i];
  check(areas.length===s.polys.length && areas.length>10,'missing blocks');
  for(const [k,area] of areas.entries()){
    const [type,pts]=s.polys[k];
    check(area.points.numberOfItems===pts.length && pts.length>=3,'missing vertices '+k);
    check(area.getAttribute('fill')===({park:'#4e735a',salt:'#996943',block:'#344946'})[type],'block type '+k);
    check(area.getBBox().width>0 && area.getBBox().height>0,'empty polygon '+k);
    ++polys;
  }
  check(all('#map circle').length===2 && all('#map circle').every(el=>el.cx.baseVal.value===0 && el.cy.baseVal.value===0),'arrival rings');
  if(i===15)check(areas.some(a=>a.getAttribute('fill')==='#996943'),'salt terrain');
};
try {
  await wait();
  check(innerWidth===WIDTH && innerHeight===HEIGHT,'unexpected viewport '+innerWidth+'x'+innerHeight);
  check(q('stop').options.length===16 && stops.length===16,'directory size');
  check(photos.length===3 && new Set(photos).size===3,'photograph count');
  for(let i=0;i<16;i++){
    stage=names[i]+' / region';send(stage);
    show(i);selection(i,false);region();await photograph();
    check(stops[i].name===names[i] && q('stop').options[i].text.includes(names[i]),'register mismatch');
    const j=(i+1)%16;
    const marker=all('#map .point')[j];
    marker.scrollIntoView({block:'center'});
    const rect=marker.querySelector('circle:last-of-type').getBoundingClientRect();
    const hit=document.elementFromPoint(rect.left+rect.width/2,rect.top+rect.height/2);
    check(hit?.closest('.point')===marker,'marker not clickable '+names[j]);
    hit.dispatchEvent(new MouseEvent('click',{bubbles:true}));selection(j,false);++markers;
    const back=all('#map .point')[i];
    back.focus();
    back.dispatchEvent(new KeyboardEvent('keydown',{key:i%2?'Enter':' ',bubbles:true,cancelable:true}));
    selection(i,false);++keys;
    stage=names[i]+' / local';q('local').click();selection(i,true);street(i);
    const s=stops[i];
    const near=stops.map((v,k)=>({k,d:Math.sqrt((v.e-s.e)**2+(v.n-s.n)**2)}))
      .filter(x=>x.k!==i).sort((a,b)=>a.d-b.d).slice(0,3);
    for(const [rank,target] of near.entries()){
      stage=names[i]+' / link '+(rank+1);
      const items=all('#links button');
      check(items.length===3,'nearest link count');
      const b=items[rank];
      check(Number(b.dataset.i)===target.k && b.firstElementChild.textContent.includes(names[target.k]),'wrong destination');
      check(b.lastElementChild.textContent===(target.d/1000).toFixed(2)+' km','wrong distance');
      b.click();selection(target.k,true);++links;
      show(i);selection(i,true);
    }
    q('region').click();selection(i,false);
  }
  check(!performance.getEntriesByType('resource').some(x=>/^https?:/.test(x.name)),'external request');
  check(seen.size===3 && links===48 && keys===16 && markers===16,'incomplete coverage');
  send('PASS '+innerWidth+'x'+innerHeight+' | 16 stops + 16 local maps, '+polys+' polygons, 16 clickable markers, 16 keyboard selections, 48 nearby links and distances, 3 decoded photos ('+[...widths].join(', ')+'), no overflow');
}catch(e){send('FAIL '+stage+' / '+e.message)}
})();
</script>
"""


def run():
    if not CHROME:
        raise RuntimeError("Google Chrome was not found")
    raw = ATLAS.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    source = raw.decode("utf-8-sig")
    game = (ROOT / "Source/Torrid/Borough.cpp").read_text(encoding="utf-8-sig")
    register = game.split("static const FStop Stops[]=", 1)[1].split("};", 1)[0]
    names = re.findall(r'TEXT\("([^"]+)"\)', register)
    assert len(names) == len(set(names)) == 16
    assert len(raw) < 2_000_000 and source.count("</html>") == 1
    print(f"Checking {ATLAS.name}, {len(raw):,} bytes, SHA-256 {digest}", flush=True)
    policy = """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; script-src 'unsafe-inline'; style-src 'unsafe-inline'">"""
    source = source.replace('<meta charset="utf-8">', '<meta charset="utf-8">'+policy, 1)
    probe = PROBE.replace("STOP_NAMES", json.dumps(names))
    failures = []
    with TemporaryDirectory(dir=ROOT / "Saved", prefix="GreaterVeyQA-") as temp:
        folder = Path(temp)
        path = folder / "check.html"
        page = folder / "atlas.html"
        args = [str(CHROME), "--headless", "--disable-gpu", "--no-first-run",
                "--disable-extensions", "--disable-default-apps", "--disable-sync",
                "--disable-background-networking", "--disable-component-update",
                "--host-resolver-rules=MAP * ~NOTFOUND", "--no-default-browser-check",
                "--disk-cache-size=1048576", "--media-cache-size=1048576",
                "--user-data-dir="+str(folder / "profile"), "--virtual-time-budget=20000", "--dump-dom"]
        for width, height in VIEWPORTS:
            def size(text):
                return text.replace("WIDTH", str(width)).replace("HEIGHT", str(height))
            path.write_text(size(WRAPPER), encoding="utf-8")
            page.write_text(source.replace("</html>", size(probe)+"</html>"), encoding="utf-8")
            result = subprocess.run([*args, f"--window-size={width+40},{height+120}", path.as_uri()],
                                    capture_output=True, timeout=65,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            dom = result.stdout.decode("utf-8", errors="replace")
            report = re.search(r"<body>((?:PASS|FAIL) [^<]+)</body>", dom)
            message = html.unescape(report[1]) if report else dom[:360] or result.stderr.decode(errors="replace")[:360]
            print(message, flush=True)
            if result.returncode or not message.startswith(f"PASS {width}x{height} "):
                failures.append(f"{width}x{height}: {message}")
        print(f"Temporary profile and test pages: {sum(p.stat().st_size for p in folder.rglob('*') if p.is_file())/1048576:.1f} MiB")
    assert hashlib.sha256(ATLAS.read_bytes()).hexdigest() == digest
    if failures:
        raise AssertionError("\n".join(failures))


if __name__ == "__main__":
    run()


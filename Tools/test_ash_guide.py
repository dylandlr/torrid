"""Desktop and narrow-layout checks for the local art desk in an isolated browser."""
import os,sys,shutil,subprocess,tempfile,re,html,urllib.parse
from pathlib import Path
root=Path(__file__).resolve().parents[1]
browser=shutil.which('chrome') or next((p for p in [
    Path(os.environ.get('PROGRAMFILES',''))/'Google/Chrome/Application/chrome.exe',
    Path(os.environ.get('PROGRAMFILES(X86)',''))/'Microsoft/Edge/Application/msedge.exe'] if p.is_file()),None)
assert browser
path=root/'Docs'/'AshStairs.html'
surfaces='--surfaces' in sys.argv
if surfaces:path=root/'Docs/SurfaceReview.html'
portable='--standalone' in sys.argv
if portable:
    path=Path(sys.argv[sys.argv.index('--standalone')+1]).resolve()/'Five Readings.html'
page=path.read_text(encoding='utf-8')
import json,struct
from decimal import Decimal
comm=root/'Art'/'Commissions'
batches=[json.loads(p.read_text(encoding='utf-8-sig')) for p in sorted(comm.glob('*Run.json'))]
jobs=[v for b in batches for v in b]
assert len(set(j['id'] for j in jobs))==len(jobs)==32
price=sum(Decimal(str(j['reported_usd'] or j['estimated_usd'])) for j in jobs)
assert Decimal(6)<price<Decimal(7),price
for j in jobs:
    model=j['id'].startswith('G_')
    f=comm/(j['id']+('.glb' if model else '.png'))
    with f.open('rb') as h:
        if model:
            prefix,version,length=struct.unpack('<4sII',h.read(12))
            assert (prefix,version,length)==(b'glTF',2,f.stat().st_size)
            p=comm/(j['source'][0].rstrip('b')+'.study')
            with p.open('rb') as s:
                signature,n=struct.unpack('<ii',s.read(8))
                assert signature==8723101 and p.stat().st_size==8+44*n
        else:
            header=h.read(24)
            assert header[:4]==b'\x89PNG' and min(struct.unpack('>II',header[16:]))>=1024
for f in ([path] if portable or surfaces else [path,path.with_suffix('.md')]):
    s=f.read_text(encoding='utf-8-sig').split('<script>')[0]
    links=re.findall('(?:href|src|poster)="([^"]*)"',s)+re.findall(r'\]\(([^)]+)\)',s)
    for ref in links:
        if not ref.startswith('#'):
            p=(f.parent/urllib.parse.unquote(ref.split('#')[0])).resolve()
            assert p.is_relative_to(root) and p.is_file() and p.stat().st_size,ref
print('PASS 20 studies, 12 GLBs and matching studies. Blended estimate USD',price)
test=r"""
<script>
(async function(){
 try{
 const fit=()=>{if(document.documentElement.scrollWidth>innerWidth+1)throw Error('overflow')}
 const sample=async n=>{if(!n.complete)await new Promise((done,fail)=>{n.onload=done;n.onerror=()=>fail(new Error(n.src))});if(!n.naturalWidth)throw Error('missing '+n.src)}
 if(e('taps').children.length!==5 || items.length!==12 || e('shops').children.length!==3)throw Error('missing entries')
 document.querySelector('details').open=true
 await Promise.all(Array.from(document.images).map(sample))
 for(const b of e('taps').children){b.click();await sample(e('scene'));fit();if(b.getAttribute('aria-pressed')!=='true')throw Error('place')}
 parent.postMessage('PASS workshop '+innerWidth,'*')
 }catch(e){parent.postMessage('FAIL '+e.message,'*')}
})()
</script>"""
if portable:
    test=test.replace("items.length!==12 || ","").replace("document.querySelector('details').open=true","")
    assert 'Play Ash Stairs.cmd' in page and '../' not in page
if surfaces:
    test=test.split(" if(e('taps')")[0]+r"""
 await Promise.all(Array.from(document.images).map(sample))
 if(el('strip').children.length!==12)throw Error('missing thumbnails')
 for(let i=0;i<12;i++){
    if(el('pick').selectedIndex!==i)throw Error('navigation')
    for(const b of document.querySelectorAll('[data-mode]')){
       b.click()
       await Promise.all([sample(el('before')),sample(el('after'))])
       fit()
       if(b.getAttribute('aria-pressed')!=='true')throw Error('inactive')
    }
    el('next').click()
 }
 el('prev').click()
 if(el('pick').selectedIndex!==11)throw Error('prev')
 document.querySelector('[data-mode=split]').click()
 el('slide').value=63
 el('slide').dispatchEvent(new Event('input'))
 if(el('frame').style.getPropertyValue('--cut')!=='63%')throw Error('divider')
 parent.postMessage('PASS workshop '+innerWidth,'*')
 }catch(e){parent.postMessage('FAIL '+e.message,'*')}
})()
</script>"""
for w,h in ((390,844),(1440,1024)):
    with tempfile.TemporaryDirectory(dir=root/'Saved',prefix='DeskQA-') as folder:
        file=Path(folder)/'test.html'
        file.write_text(page.replace('<head>','<head><base href="'+path.as_uri()+'">').replace('</body>',test+'</body>'),encoding='utf-8')
        flags=[str(browser),'--headless','--disable-gpu','--no-first-run','--disable-default-apps','--disable-extensions','--disable-sync','--disable-background-networking',
             '--hide-scrollbars','--force-device-scale-factor=1','--window-size=%d,%d'%(w,h),'--virtual-time-budget=25000','--user-data-dir='+str(Path(folder)/'profile')]
        def run(args):
            p=subprocess.run(flags+args,timeout=100,creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True)
            assert p.returncode==0,(p.returncode,p.stderr[-500:])
            return p.stdout.decode(errors='replace')
        host=Path(folder)/'host.html'
        def shell(target):
            host.write_text('<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#101715}iframe{border:none}</style><body><script>onmessage=e=>{document.body.textContent=e.data}</script><iframe width="'+str(w)+'" height="'+str(h)+'" src="'+target.as_uri()+'"></iframe>',encoding='utf-8')
        shell(file)
        result=run(['--dump-dom',host.as_uri()])
        msg=re.search('<body[^>]*>(PASS|FAIL)([^<]{0,220})',result)
        if not msg:print(re.findall(r'<title>(.*?)</title>',result),result[-175:],len(result),flush=True)
        assert msg and msg[1]=='PASS' and msg[2]==' workshop '+str(w),(w,msg[0] if msg else result.split('<body')[-1][:180])
        print(msg[0],flush=True)
        if '--pictures' in sys.argv:
            shell(path)
            run(['--screenshot='+str(root/'Saved'/(('Surfaces%d.png' if surfaces else 'PortableStops%d.png' if portable else 'FiveStops%d.png')%w)),host.as_uri()])

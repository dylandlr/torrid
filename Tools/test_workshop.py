"""Desktop and narrow-layout checks for the local art desk in an isolated browser."""
import os,sys,shutil,subprocess,tempfile,re,html,urllib.parse
from pathlib import Path
root=Path(__file__).resolve().parents[1]
browser=shutil.which('chrome') or next((p for p in [
    Path(os.environ.get('PROGRAMFILES',''))/'Google/Chrome/Application/chrome.exe',
    Path(os.environ.get('PROGRAMFILES(X86)',''))/'Microsoft/Edge/Application/msedge.exe'] if p.is_file()),None)
assert browser
path=root/'Docs'/'Workshop.html'
page=path.read_text(encoding='utf-8')
if '--links' in sys.argv:
    for attr in re.findall('(?:href|src|poster)="([^"]*)"',page.split('<script>')[0]):
        if not attr.startswith('#'):
            loc=(path.parent/urllib.parse.unquote(attr.split('#')[0])).resolve()
            assert loc.is_relative_to(root) and loc.is_file() and loc.stat().st_size,attr
test=r"""
<script>
(async function(){
 document.title='start'
 const check=(ok,msg)=>{if(!ok)throw Error(msg)}
 try{
 const fit=()=>check(document.documentElement.scrollWidth<=innerWidth+1,'width '+document.documentElement.scrollWidth+' / '+innerWidth+' '+Array.from(document.querySelectorAll('*')).filter(n=>n.getBoundingClientRect().right>innerWidth+1).map(n=>n.tagName+'.'+(n.id||n.className)+Math.round(n.getBoundingClientRect().right)).slice(-6).join('|'))
 const rows=()=>$('results').children
 const fill=(id,str)=>{$(id).value=str;$(id).dispatchEvent(new Event('input'))}
 const sample=async n=>{if(!n.complete)await new Promise((done,fail)=>{n.onload=done;n.onerror=()=>fail(new Error(n.src))});check(n.naturalWidth>0,'Image '+n.src)}
 check(D.parts.length===262,'parts')
 check(D.clips.length===56 && Object.keys(D.rig.actions).length===11,'timeline')
 check(D.jobs.length===32 && D.models.length===13,'assets')
 document.title='loaded '+document.images.length
 await Promise.all(Array.from(document.images).map(sample))
 document.title='decoded'
 fit()
 for(const b of $('stills').children){b.click();await sample($('plate'));check(b.getAttribute('aria-pressed')==='true','plate');fit()}
 for(const b of $('channels').children){b.click();await Promise.all(Array.from($('tiles').querySelectorAll('img')).map(sample));fit()}
 document.title='list'; for(const b of $('pages').children){
    b.click()
    while(!$('more').hidden)$('more').click()
    check(rows().length===D[b.dataset.page].length,'count '+b.dataset.page)
    for(let r of rows())r.open=true
    fit()
 }
 select('parts');fill('phase','P0');check(rows().length===30 && $('stats').textContent.includes('69 of'),'P0')
 fill('family','Clockworks');check(rows().length===14,'crick count')
 fill('type','generate');check(rows().length===1 && rows()[0].textContent.includes('CLK_SHELL'),'filter')
 fill('find','unmatched8');check(!$('results').querySelector('details') && $('more').hidden,'no matches')
 $('goClips').addEventListener('click',e=>e.preventDefault());$('goClips').click();fill('find','listen_open')
 check(rows().length===1 && rows()[0].textContent.includes('Blender action'),'gesture')
 select('jobs');fill('find','A01');check(rows().length>=1,'dependency search')
 fill('fund','1');fill('qa01','.4001');fill('qa04','0.40')
 check($('estimate').textContent==='A01 · $0.41 maximum' && $('rest').textContent.includes('$0.20 held') && $('rest').textContent.includes('$0.39 unassigned'),'rounding, reserve, order')
 fill('fund','1.02');check($('estimate').textContent==='A01 + A04 · $0.81 maximum','two candidates')
 fill('fund','0.999');check($('estimate').textContent.startsWith('Use dollars'),'invalid cap')
 fill('fund','0');check($('estimate').textContent.includes('No quoted'),'zero cap')
 fill('fund','2');fill('qa01','');check($('estimate').textContent.startsWith('A04 '),'unpriced')
 for(const b of $('pilots').children){
    b.click()
    await sample($('anchor'))
    check($('incoming').childElementCount===0 && $('divide').disabled && $('seam').hidden,'stale candidate')
    check($('pilotText').textContent===D.jobs.find(j=>j.id===b.dataset.id).prompt,'brief')
    const canvas=document.createElement('canvas')
    canvas.width=114;canvas.height=114
    const blob=new Blob([Uint8Array.from(atob(canvas.toDataURL().split(',')[1]),ch=>ch.charCodeAt(0))],{type:'image/png'})
    await previewPaint(blob)
    check($('incoming').firstChild && $('resolution').textContent.includes('below 1K') && $('resolution').textContent.includes('Frame differs'),'candidate check '+$('resolution').textContent)
    fill('divide','71');check($('seam').style.left==='71%' && $('incoming').style.clipPath.includes('29%'),'wipe')
    fit()
 }
 $('restore').click();check($('seam').hidden && !$('incoming').firstChild,'clear')
 await previewPaint(new Blob(['bad'],{type:'image/png'}))
 check($('resolution').textContent.startsWith('Choose') && $('divide').disabled,'bad data')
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
            run(['--screenshot='+str(root/'Saved'/('Workshop%d.png'%w)),host.as_uri()])
            host.write_text(host.read_text(encoding='utf-8').replace(path.as_uri(),path.as_uri()+'#compare'),encoding='utf-8')
            run(['--screenshot='+str(root/'Saved'/('Compare%d.png'%w)),host.as_uri()])

"""Desktop and narrow-layout checks for the city guide in an isolated browser."""
import os,sys,shutil,subprocess,tempfile,re,html,urllib.parse
from pathlib import Path
root=Path(__file__).resolve().parents[1]
browser=shutil.which('chrome') or next((p for p in [
    Path(os.environ.get('PROGRAMFILES',''))/'Google/Chrome/Application/chrome.exe',
    Path(os.environ.get('PROGRAMFILES(X86)',''))/'Microsoft/Edge/Application/msedge.exe'] if p.is_file()),None)
assert browser
path=root/'Docs/Copper.html'
page=path.read_text(encoding='utf-8-sig')
test=r"""
<script>
const samples=[]
for (const item of subjects)for (const key of ['studio','game','reference']){
 const shot=new Image()
 shot.src=stages[key][1]+item.id+'.png'
 samples.push([shot,key])
}
window.addEventListener('load',()=>{
 try{
    for (const [sample,label] of samples){
        if(sample.naturalWidth!==({studio:1536,reference:2048,game:1920})[label])throw Error('dimensions '+sample.src)
    }
    for(let i=0;i<4;i++){
        select(i);
        let id=subjects[i].id
        if(!el('glbFile').href.endsWith(id+'.glb') || !el('blendFile').href.endsWith(id+'.blend'))throw Error('links '+id)
        for(const mode of ['city','side']){
            el(mode).click()
            if(document.documentElement.scrollWidth>innerWidth+1)throw Error('overflow '+id+' '+mode+' '+document.documentElement.scrollWidth)
            if(mode==='side')for(const pane of ['studio','reference','game']){
                const im=el(pane).querySelector('img')
                if(!im.src.endsWith(id+'.png'))throw Error('source')
            }
        }
        show('game')
        if(!viewer.open)throw Error('viewer')
        viewer.close()
    }
    select(4)
    if(current!==0)throw Error('wrap')
    parent.postMessage('PASS Copper '+innerWidth,'*')
 }catch(e){parent.postMessage('FAIL '+e.message,'*')}
})
</script>"""
for w,h in ((390,844),(1440,1024)):
    with tempfile.TemporaryDirectory(dir=root/'Saved',prefix='DeskQA-') as folder:
        file=Path(folder)/'test.html'
        file.write_text(page.replace('../',root.as_uri()+'/').replace('</html>',test+'</html>'),encoding='utf-8')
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
        assert msg and msg[1]=='PASS' and 'Copper' in msg[2],result[-260:]
        print(msg[0],flush=True)
        if '--pictures' in sys.argv:
            shell(path)
            run(['--screenshot='+str(root/'Saved'/('CopperQA%d.png'%w)),host.as_uri()])

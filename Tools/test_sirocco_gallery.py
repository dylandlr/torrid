"""Desktop and narrow-layout checks for the city guide in an isolated browser."""
import os,sys,shutil,subprocess,tempfile,re,html,urllib.parse
from pathlib import Path
root=Path(__file__).resolve().parents[1]
browser=shutil.which('chrome') or next((p for p in [
    Path(os.environ.get('PROGRAMFILES',''))/'Google/Chrome/Application/chrome.exe',
    Path(os.environ.get('PROGRAMFILES(X86)',''))/'Microsoft/Edge/Application/msedge.exe'] if p.is_file()),None)
assert browser
path=root/'Docs/Sirocco.html'
page=path.read_text(encoding='utf-8')
for link in re.findall('(?:href|src)="([^"]*)"',page):
    assert (path.parent/link.split('#')[0]).is_file(),link
test=r"""
<script>
try{
for(const b of get('modes').children) {
 b.click()
 if(get('deck').children.length!==8)throw Error('materials')
 for(const option of get('material').options){
   get('material').value=option.value
   get('material').dispatchEvent(new Event('change'))
   if(!get('tileWindow').style.backgroundImage.includes(option.value))throw Error('tile')
   if(!/#hall[0-2][0-9]$/.test(get('inspect').href))throw Error('place')
 }
 get('width').value=2048
 get('width').dispatchEvent(new Event('input'))
 if(!get('tileWindow').style.backgroundSize.startsWith('2048px'))throw Error('scale')
 if(document.documentElement.scrollWidth>innerWidth+1)throw Error('width')
}
if(get('plates').children.length!==4)throw Error('emblems')
parent.postMessage('PASS workshop '+innerWidth,'*')
}catch(e){parent.postMessage('FAIL '+e.message,'*')}
</script>"""
for w,h in ((390,844),(1440,1024)):
    with tempfile.TemporaryDirectory(dir=root/'Saved',prefix='DeskQA-') as folder:
        file=Path(folder)/'test.html'
        file.write_text(page.replace('<title>','<base href="'+path.as_uri()+'"><title>').replace('</html>',test+'</html>'),encoding='utf-8')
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
            run(['--screenshot='+str(root/'Saved'/('Materials%d.png'%w)),host.as_uri()])

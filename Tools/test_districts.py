"""Desktop and narrow-layout checks for the city guide in an isolated browser."""
import os,sys,shutil,subprocess,tempfile,re,html,urllib.parse
from pathlib import Path
root=Path(__file__).resolve().parents[1]
browser=shutil.which('chrome') or next((p for p in [
    Path(os.environ.get('PROGRAMFILES',''))/'Google/Chrome/Application/chrome.exe',
    Path(os.environ.get('PROGRAMFILES(X86)',''))/'Microsoft/Edge/Application/msedge.exe'] if p.is_file()),None)
assert browser
portable='--standalone' in sys.argv
path=(Path(sys.argv[sys.argv.index('--standalone')+1]).resolve() if portable else root/'Docs')/'Districts.html'
page=path.read_text(encoding='utf-8')
import json
data=json.loads(page.split('const rows=')[1].split(',el=id')[0])
assert len(data)==(28 if portable else 38)
for row in data:
    for item in filter(None,row[1:3]):
        assert (path.parent/('Gallery' if portable else '../Previews')/item).is_file(),item
test=r"""
<script>
try{
let count=0
for(let b of Array.from(el('groups').children)){
 b.click()
 for(let item of Array.from(el('list').children)){
  item.click()
  if(el('pair').hidden!==(rows.length===28))throw Error('comparison visibility')
  if(el('now').alt!==item.textContent)throw Error('name mismatch')
  if(document.documentElement.scrollWidth>innerWidth+1)throw Error('overflow '+innerWidth)
  count++
 }
 el('next').click()
 if(el('pick').selectedIndex!==0)throw Error('wrap')
 el('prev').click()
 if(el('pick').selectedIndex!==el('list').children.length-1)throw Error('back')
}
if(count!==rows.length)throw Error('missing items')
if(count===38){
 if(el('pair').hidden)throw Error('comparison')
 el('before').click()
 if(el('slide').value!=='100')throw Error('before')
 el('after').click()
 if(el('slide').value!=='0')throw Error('current')
 el('split').click()
 el('slide').value=64
 el('slide').dispatchEvent(new Event('input'))
 if(el('stage').style.getPropertyValue('--divider')!=='64%')throw Error('divider')
}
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
            run(['--screenshot='+str(root/'Saved'/(('PortableCity%d.png' if portable else 'City%d.png')%w)),host.as_uri()])

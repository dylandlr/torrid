"""Check the linked contents and tables of the two illustrated guides in an isolated offline browser."""
import subprocess, shutil, os
from pathlib import Path
from tempfile import TemporaryDirectory
root=Path(__file__).resolve().parents[1]
browser=shutil.which('chrome') or next((p for p in [
    Path(os.environ.get('PROGRAMFILES',''))/'Google/Chrome/Application/chrome.exe',
    Path(os.environ.get('PROGRAMFILES(X86)',''))/'Microsoft/Edge/Application/msedge.exe'] if p.is_file()),None)
assert browser,'Install a Chromium browser for the QA run'
test=r"""
<script>
window.addEventListener('load',()=>{
  document.querySelectorAll('details').forEach(x=>x.open=true);
  const links=Array.from(document.querySelectorAll('a[href^="#"]'));
  const missing=links.filter(a=>a.hash&&!document.getElementById(a.hash.slice(1)));
  const chapters=Array.from(document.querySelectorAll('h2,h3'));
  let bad=[];
  for(const h of chapters){
    h.scrollIntoView({block:'center'});
    const b=h.getBoundingClientRect();
    if(b.bottom<5||b.top>innerHeight||b.width<3)bad.push(h.textContent)
  }
  const wide=Array.from(document.querySelectorAll('table')).filter(t=>t.getBoundingClientRect().right>innerWidth+1).map(t=>t.innerText.slice(0,20));
  const ok=chapters.length>7&&!missing.length&&!bad.length&&document.documentElement.scrollWidth<=innerWidth+1;
  parent.postMessage((ok?'PASS ':'FAIL ')+innerWidth+' px. '+links.length+' links, '+missing.length+' broken. '+chapters.length+' headings. Hidden '+bad.join(',')+'. Width '+document.documentElement.scrollWidth+'. Tables over width '+wide.join(','),'*');
});
</script>"""
with TemporaryDirectory(dir=root/'Saved',prefix='ReaderQA-') as td:
    path=Path(td)/'check.html'
    issues=[]
    for book in ['Vey','FieldGuide']:
        copy=(root/'Docs'/f'{book}.html').read_text(encoding='utf8')
        (Path(td)/'reader.html').write_text(copy.replace('</body>','').replace('</html>','')+test+'</body></html>',encoding='utf8')
        for w in (1320,390):
            path.write_text(f'<!doctype html><meta charset=utf-8><script>onmessage=e=>{{document.body.textContent=e.data}}</script><iframe height="844" width="{w}" src="reader.html"></iframe>',encoding='utf-8')
            args=[str(browser),'--headless','--disable-gpu','--no-first-run','--disable-default-apps','--disable-extensions','--disable-sync','--disable-background-networking',
                  '--virtual-time-budget=15000','--dump-dom','--user-data-dir='+str(Path(td)/'profile'),path.as_uri()]
            result=subprocess.run(args,capture_output=True,timeout=140,creationflags=subprocess.CREATE_NO_WINDOW)
            log=result.stdout.decode(errors='replace').split('<body>')[-1].split('</body>')[0]
            if not log.startswith('PASS'):issues.append((book,w))
            print(book,log[:290],flush=True)
    assert not issues,issues


"""Exercise all the address, zoom and plan controls in an isolated offline browser."""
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
(async()=>{
const check=(good,msg)=>{if(!good)throw new Error(msg)};
const tick=()=>new Promise(resolve=>setTimeout(resolve,80));
const click=async id=>{$(id).click();await tick()};
const photo=async(width,description)=>{
  parent.postMessage('AT '+description,'*');
  const image=$('picture');
  if(!image.complete)await new Promise((done,bad)=>{image.onload=done;image.onerror=bad});
  const sample=document.createElement('canvas');sample.width=sample.height=2;
  const ctx=sample.getContext('2d');
  ctx.drawImage(image,0,0,2,2);check(ctx.getImageData(0,0,2,2).data[3]>0,'Undecodable '+description);
  check($('picture').naturalWidth===width&&$('picture').alt,description);
  check($('photos').scrollWidth<=$('photos').clientWidth+1,'Photo overflow '+description);
  check($('viewer').querySelectorAll('[aria-pressed=true]').length===1,'View selection '+description)
};
const checkRoom=async u=>{
  await photo(1280,u.name);
  check(shown===u.home&&upstairs===u&&$('picture').src===lofts[u.index],'Upstairs image '+u.id);
  check($('building').textContent===rows[u.home].name&&$('caption').textContent.includes(u.name),'Room name '+u.id);
  check($('caption').textContent.includes(u.item),'Missing object '+u.id);
  check($('follow').hidden===(u.resident<0),'Room resident '+u.id);
  check($('level'+u.level).getAttribute('aria-pressed')==='true','Floor selection '+u.id)
};
try{
  parent.postMessage('START','*');await tick();
  check($('places').querySelectorAll('button').length===18,'Index size');
  check($('guide').scrollWidth<=$('guide').clientWidth+1,'Index overflow');
  check(marks.querySelectorAll('button').length===18,'Address markers');
  check(lofts.length===19&&rooms.length===19&&byResident.size===6,'Upstairs gallery');
  const batch=Number(location.search.slice(1));
  const lo=6*batch,hi=lo+6;
  if(batch<3){
  let floors=0;
  for(let k=lo;k<hi;k++){
    marks.querySelectorAll('button')[k].click();await tick();
    check(k===active&&!room&&$('name').textContent===rows[k].name,'address '+k+' opened '+active+' '+location.hash);
    check($('path').childElementCount===2,'Missing route '+k);
    check($('guide').scrollWidth<=$('guide').clientWidth+1,'Entry overflow '+k);
    await click('approach');await photo(1280,'Street '+k);
    check($('photos').open&&$('building').textContent===rows[k].name,'Street photo '+k);
    const upper=rows[k].upper;
    check($('rooms').children.length===upper.length&&$('floors').hidden===!upper.length,'Directory '+k);
    check($('level1').hidden===(upper.length<1)&&$('level2').hidden===(upper.length<2),'Floor controls '+k);
    for(const u of upper){await click('level'+u.level);await checkRoom(u);floors++}
    await click('objects');await photo(768,'Objects '+k);
    await click('nextPhoto');check(shown===(k+1)%18,'Next street '+k);
    await click('lastPhoto');await click('closePhoto');check(!$('photos').open&&active===k,'Close '+k);
    for(const u of upper){
      $('rooms').children[u.level-1].click();await tick();await checkRoom(u);
      await click('nextPhoto');await checkRoom(rooms[(u.index+1)%19]);
      await click('lastPhoto');await checkRoom(u);
      await click('street');check(!upstairs&&$('picture').src===photos[k].front,'Street toggle '+k);
      await click('closePhoto')
    }
    await click('mode');
    check(room&&marks.querySelectorAll('.pin').length===2,'Door and record '+k);
    check($('plate').src===plates[k+1],'Image '+k);
    await click('plus');check(ratio>1,'Zoom in');
    await click('fit');check(ratio===1,'Reset zoom');
    await click('labels');check(marks.childElementCount===0,'Clear map');
    await click('labels');await click('mode')
  }
  check(floors===rows.slice(lo,hi).reduce((sum,r)=>sum+r.upper.length,0),'All upstairs photographs');
  if(hi===18){
  await click('next');check(active===0,'Wrap next');await click('prev');check(active===17,'Wrap previous');
  await click('back');check(active<0&&$('info').hidden,'Directory');
  check($('plate').src===plates[0],'Overview');
  }
  }else{
  await click('peopleOpen');check(selected===0,'Residents');
  check($('who').options.length===22,'Resident count');
  let count=0,links=0;
  for(let i=0;i<22;i++){
    $('who').value=i;$('who').dispatchEvent(new Event('change'));await tick();
    check(selected===i&&!$('walker').hidden,'Resident '+i);
    const r=locals[i];
    const linked=byResident.get(i);
    check($('workerRoom').hidden===!linked,'Room link '+i);
    if(linked){
      await click('workerRoom');await checkRoom(linked);await click('closePhoto');
      check(selected===i,'Return to resident '+i);
      visit(linked.home);await tick();
      $('rooms').children[linked.level-1].click();await tick();await checkRoom(linked);
      await click('follow');await tick();
      check(selected===i&&!$('photos').open,'Resident link '+i);
      links++
    }
    check($('path').childElementCount===2&&marks.children.length===r.legs.length,'Route '+i);
    check($('guide').scrollWidth<=$('guide').clientWidth+1,'Residents overflow '+i);
    for(const [k,l] of r.legs.entries()){
      $('stops').children[k].click();
      check($('duty').textContent===l.work,'Work '+i+' '+k);
      check(Math.abs(parseFloat($('walker').style.left)-(50+l.path[0][0]*1.25))<.005,'Longitude');
      check(Math.abs(parseFloat($('walker').style.top)-(50-l.path[0][1]))<.005,'Latitude');
      $('seek').value=l.start+l.wait+l.move/2;$('seek').dispatchEvent(new Event('input'));
      check($('duty').textContent===r.travel,'Travel');
      count++;
    }
    await click('run');check(playing,'Play');await click('run');check(!playing,'Pause');
  }
  check(count===95&&links===6,'Stops and story links');
  await click('return');check(selected===-1&&$('walker').hidden&&!$('index').hidden,'Return to index');
  }
  parent.postMessage('PASS '+innerWidth,'*')
}catch(e){parent.postMessage('FAIL '+e.message,'*')}
})();
</script>"""
contents=(root/'Docs/Atlas.html').read_text(encoding='utf-8').replace('</html>',test+'</html>')
with TemporaryDirectory(dir=root/'Saved',prefix='AtlasQA-') as td:
    path=Path(td)/'check.html'
    (Path(td)/'atlas.html').write_text(contents,encoding='utf-8')
    path.write_text('<!doctype html><meta charset=utf-8><script>onmessage=e=>{if(!/^PASS |^FAIL /.test(e.data))document.title=e.data;else document.body.textContent=e.data}</script><iframe height="844" width="390" src="atlas.html"></iframe>',encoding='utf-8')
    for w in [390,1300]:
        if w>390:path.write_text(path.read_text(encoding='utf8').replace('width="390"','width="1300"'),encoding='utf8')
        args=[str(browser),'--headless','--disable-gpu','--no-first-run','--disable-default-apps','--disable-extensions','--disable-sync','--disable-background-networking',
              '--virtual-time-budget=240000','--dump-dom','--user-data-dir='+str(Path(td)/'profile'),path.as_uri()]
        for batch in range(4):
            check=path.read_text(encoding='utf-8')
            path.write_text(check.replace('atlas.html"','atlas.html?%d"'%batch),encoding='utf-8')
            result=subprocess.run(args,capture_output=True,timeout=140,creationflags=subprocess.CREATE_NO_WINDOW)
            log=result.stdout.decode(errors='replace')
            assert ('<body>PASS '+str(w)+'</body>') in log, log[:420]
            path.write_text(check,encoding='utf-8')
        print('PASS',w,'px. All 55 photographs, 18 routes and floor plans, 19 upper rooms, six linked stories, labels, zoom, 22 residents, 95 stops, playback and return.',flush=True)

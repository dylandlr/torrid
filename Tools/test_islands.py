"""Exercise the six-island ferry chart in an isolated offline browser."""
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
function check(test,why){if(!test)throw new Error(why)}
try{
 const art=by('picture'),canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');
 canvas.height=canvas.width=2;
 const decoder=new AudioContext();
 const hold=setInterval(()=>{},8);
 const report=value=>document.title=value;
 check(groups.length===6 && start.options.length===6,'island count');
 check(document.documentElement.scrollWidth<=innerWidth,'horizontal overflow');
 for(let i=0;i<6;i++){
  groups[i].dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));
  check(end===i&&by('name').textContent===places[i].name,'keyboard');
  check(by('actor').textContent===places[i].actor,'worker');
  check(by('quote').textContent.includes(places[i].quote),'transcript');
  const song=atob(places[i].audio.split(',')[1]),bytes=new Uint8Array(song.length);
  for(let j=0;j<song.length;j++)bytes[j]=song.charCodeAt(j);
  report('Decoding track '+i);
  const recording=await decoder.decodeAudioData(bytes.buffer);
  check(recording.duration>3 && recording.duration<20,'voice');
  for(let j=0;j<2;j++){
   report('Decoding view '+i+' '+j);
   if(!art.complete)await new Promise((done,bad)=>{art.onload=done;art.onerror=bad});
   check(art.naturalWidth===1152 && art.naturalHeight===648 && art.src===places[i].images[j],'image '+i+'/'+j);
   ctx.drawImage(art,0,0,2,2);check(ctx.getImageData(0,0,2,2).data[3]>0,'photo');
   by('view').click();
  }
  for(let j=0;j<6;j++){
    start.value=j;start.dispatchEvent(new Event('change'));
    const points=Array.from(by('route').points);
    const length=Math.abs(j%2-i%2)*52+Math.abs(Math.floor(j/2)-Math.floor(i/2))*34;
    const myDistance=by('route').getTotalLength()/10;
    check(Math.abs(myDistance-length)<.1 && points[0].x===240+520*(j%2) && points.at(-1).y===160+340*Math.floor(i/2),'route '+j+' to '+i);
  }
 }
 check(rooms.length===24 && by('address').options.length===24,'address count');
 let posters=0,sales=0,gifts=0;
 for(let i=0;i<24;i++){
   const room=rooms[i];
   by('address').value=i;by('address').dispatchEvent(new Event('change'));
   check(currentRoom===i && end===room.zone && by('area').textContent===places[end].name,'address route '+i);
   check(by('roomTitle').textContent===room.name && by('recordBody').textContent===room.note,'record '+i);
   check(by('titleRecord').textContent.includes(room.title) && !by('record').open,'record title '+i);
   check(by('local').children.length===4 && by('local').children[i%4].getAttribute('aria-pressed')==='true','address menu '+i);
   check(by('plan').querySelectorAll('rect').length===room.plan.walls.length+1 && by('plan').querySelectorAll('circle').length===2,'plan '+i);
   const img=by('inside');
   if(room.image){
     report('Decoding interior '+i);
     if(!img.complete)await new Promise((done,bad)=>{img.onload=done;img.onerror=bad});
     check(img.naturalWidth===576 && img.naturalHeight===324 && img.src===room.image,'interior photo '+i);
     ctx.drawImage(img,0,0,2,2);check(ctx.getImageData(0,0,2,2).data[3]>0,'interior decode '+i);
     check(!img.hidden && by('plan').hasAttribute('hidden'),'first view '+i);
     by('togglePlan').click();posters++;
   }
   check(img.hidden && !by('plan').hasAttribute('hidden'),'plan control '+i);
   if(room.offer){
     const instructions=room.offer.gift?'Support the '+room.name+' twice to collect this here. ':'';
     check(!by('offer').hidden && by('stock').textContent===room.offer.label && by('effect').textContent===instructions+room.offer.effect,'stock '+i);
     if(room.offer.gift)check(by('price').textContent==='Crew benefit','crew instruction '+i);
     if(room.offer.gift){gifts++}else{sales++;check(by('price').textContent==='1 copper','price '+i)}
   }else check(by('offer').hidden,'unexpected offer '+i);
   check(document.documentElement.scrollWidth<=innerWidth,'address overflow '+i);
 }
 check(sales===12 && gifts===2,'stock counts');
 for(let i=0;i<6;i++){
   choose(i);const job=places[i].favour;
   by('favour').open=true;
   check(by('caseName').textContent.includes(job.name) && by('caseRoute').textContent.includes(job.witness),'favour '+i);
   by('caseDoor').click();
   check(currentRoom===job.room && +start.value===i && by('roomFor').textContent.includes(job.name),'evidence route '+i);
 }
 by('gangs').open=true;
 const crewButtons=by('people').querySelectorAll('button');
 check(crewButtons.length===2 && by('people').querySelectorAll('audio').length===2,'crew count');
 for(let i=0;i<2;i++){
   const actor=places[5].crew[i];
   const data=Uint8Array.from(atob(actor.audio.split(',')[1]),c=>c.charCodeAt(0));
   const rec=await decoder.decodeAudioData(data.buffer);
   check(rec.duration>3 && rec.duration<20 && by('people').textContent.includes(actor.quote),'crew audio '+i);
   crewButtons[i].click();
   check(rooms[currentRoom].name===actor.side && rooms[currentRoom].offer.gift,'crew benefit '+i)
 }
 check(document.documentElement.scrollWidth<=innerWidth,'crew overflow');
 check(posters===rooms.filter(r=>r.image).length,'interior count');
 clearInterval(hold);parent.postMessage('PASS '+innerWidth,'*');
}catch(e){parent.postMessage('FAIL '+e,'*')}
})();
</script>"""
contents=(root/'Docs/Islands.html').read_text(encoding='utf-8')
for name in ('Atlas.html','FieldGuide.html','Vey.html','Start.txt'):
    assert 'href="'+name in contents and (root/'Docs'/name).exists()
with TemporaryDirectory(dir=root/'Saved',prefix='IslesQA-') as td:
    path=Path(td)/'check.html'
    (Path(td)/'ferry.html').write_text(contents.replace('</html>',test+'</html>'),encoding='utf-8')
    for w in (390,1300):
        path.write_text("""<!doctype html><meta charset=utf-8><script>onmessage=e=>document.body.textContent=e.data</script><iframe height="920" width="%d" src="ferry.html"></iframe>"""%w,encoding='utf-8')
        args=[str(browser),'--headless','--disable-gpu','--no-first-run','--disable-default-apps','--disable-extensions','--disable-sync','--disable-background-networking',
              '--virtual-time-budget=360000','--dump-dom','--window-size=%d,960'%w,'--user-data-dir='+str(Path(td)/'profile'),path.as_uri()]
        result=subprocess.run(args,capture_output=True,timeout=90,creationflags=subprocess.CREATE_NO_WINDOW)
        log=result.stdout.decode(errors='replace')
        assert '<body>PASS '+str(w)+'</body>' in log,(result.returncode,len(log),log[:110],log[log.find('<title>'):][:100],log[log.find('<body>'):][:180],result.stderr[-350:])
        print('PASS',w,'px. All 36 routes, 12 street views, 8 voices, 24 records and plans, available interior photos, 14 offers and 6 evidence shortcuts.')

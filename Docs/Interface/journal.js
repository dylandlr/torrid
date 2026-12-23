'use strict';
const $=id=>document.getElementById(id);
const db=JSON.parse($('content').textContent), images=JSON.parse($('plates').textContent);
const icon=name=>'<svg class="vey-glyph" aria-hidden="true"><use href="#i-'+name+'"/></svg>';
const labels={journal:['book','Journal','Campaign'],gear:['bag','Equipment','Equipment'],people:['people','People','Residents'],map:['map','Route','Itinerary']};
const sections=db.sections, num=x=>String(x+1).padStart(2,'0');
const prefs={size:1,sheet:'paper',pin:-1,still:false};
let persist=true;
try{
 const saved=JSON.parse(localStorage.getItem('vey.reader.v1')||'{}');
 if([0,1,2,3].includes(saved.size))prefs.size=saved.size;
 if(saved.sheet==='night')prefs.sheet='night';
 if(Number.isInteger(saved.pin)&&sections[saved.pin])prefs.pin=saved.pin;
 prefs.still=!!saved.still;
}catch(_){persist=false}
let mode='journal',index=0,chapter=0;
const last={journal:0,gear:0,people:0,map:0};
const route=(m,i)=>'#'+m+'-'+(i+1);
function url(step){
 const n=mode==='read'?sections.length:rows().length, ix=(index+n+step)%n;
 return mode==='read'?'#'+sections[ix][0]:route(mode,ix);
}
function rows(){return db[mode]||db.journal}
function tabHTML(k){
 const curr=mode==='read'?'journal':mode;
 return '<a href="'+route(k,last[k])+'" '+(k===curr?'aria-current="page"':'')+'>'+icon(labels[k][0])+labels[k][1]+'</a>';
}
function refreshPrefs(){
 document.body.style.setProperty('--read',['1.08rem','1.28rem','1.48rem','1.72rem'][prefs.size]);
 $('smaller').disabled=prefs.size===0;$('larger').disabled=prefs.size===3;
 document.body.dataset.sheet=prefs.sheet;
 document.body.toggleAttribute('data-still',prefs.still);
 $('typesize').value=String(prefs.size);$('sheet').value=prefs.sheet;$('still').checked=prefs.still;
 const on=prefs.pin===chapter;
 for(const b of [$('save'),$('markButton')]){
  if(!b)continue;
  b.setAttribute('aria-pressed',String(on));
  b.title=on?'Remove bookmark':'Bookmark chapter';
  b.setAttribute('aria-label',b.title);
  if(b.id==='markButton')b.innerHTML=icon('flag')+(on?'Bookmarked':'Bookmark');
 }
 $('bookmark').innerHTML=sections[prefs.pin]?'<a href="#'+sections[prefs.pin][0]+'">'+icon('flag')+' '+sections[prefs.pin][1]+' '+icon('arrow')+'</a>':'No bookmark saved';
 if(!persist)$('bookmark').innerHTML+='<small>This session only</small>';
}
function changePref(key,value){
 prefs[key]=value;
 try{localStorage.setItem('vey.reader.v1',JSON.stringify(prefs))}catch(_){persist=false}
 refreshPrefs();
 if(key==='pin'){
  document.querySelectorAll('.entry').forEach((e,i)=>{
   e.querySelector('.pin')?.remove();
   if(i===value&&mode==='journal')e.insertAdjacentHTML('beforeend','<i class="pin"></i>');
  });
  tip();
 }
}
function mark(){changePref('pin',prefs.pin===chapter?-1:chapter)}
function tip(){
 if(mode==='read')$('rail-tip').innerHTML='<a href="'+route('journal',chapter)+'">'+icon('back')+'All chapters</a>';
 else if(sections[prefs.pin])$('rail-tip').innerHTML='<a href="#'+sections[prefs.pin][0]+'">'+icon('flag')+' Resume '+num(prefs.pin)+'</a>';
 else $('rail-tip').innerHTML='<span class="vey-rule">Vey &ensp; &#10022; &ensp; Torrid</span>';
}
function rail(){
 const read=mode==='read';
 const entries=read?sections[chapter][2]:rows();
 $('group').textContent=read?'In this chapter':labels[mode][2];
 $('count').textContent=read?num(chapter)+' / 08':num(index)+' / '+num(entries.length-1);
 $('entries').innerHTML=entries.map((r,i)=>{
  const chosen=read?(location.hash==='#'+r[0]||(!i&&location.hash==='#'+sections[chapter][0])):i===index;
  const title=read?r[1]:['journal','map'].includes(mode)?sections[i][1]:r[1];
  const glyph=read?'list':mode==='people'?'people':mode==='gear'?['bag','rail','settings','key'][i]:r[1];
  return '<a class="entry" href="'+(read?'#'+r[0]:route(mode,i))+'" '+(chosen?'aria-current="page"':'')+'><i class="stud"></i>'+icon(glyph)+'<span>'+title+'</span><small class="no">'+num(i)+'</small>'+(mode==='journal'&&i===prefs.pin?'<i class="pin"></i>':'')+'</a>';
 }).join('');
 tip();
}
function nav(){
 const foot=$('foot');
 const main=mode==='read'?'chapter':'entry';
 const prev='<a class="step" aria-label="Previous '+main+'" href="'+url(-1)+'">'+icon('back')+'Previous</a>';
 const next='<a class="step" aria-label="Next '+main+'" href="'+url(1)+'">Next'+icon('arrow')+'</a>';
 const meter='<div class="meter" aria-hidden="true">'+rows().map((r,i)=>'<b class="'+(index===i?'on':'')+'"></b>').join('')+'</div>';
 const shortcuts='<div class="shortcuts"><kbd class="vey-key">↑</kbd><kbd class="vey-key">↓</kbd><span>Browse</span><kbd class="vey-key">Enter</kbd><span>Open</span><kbd class="vey-key">B</kbd><span>Bookmark</span></div>';
 foot.innerHTML=prev+meter+(mode==='read'?'':shortcuts)+next;
}
// Locations follow the painted landmarks in Harbour.png. The numbered links remain HTML.
const moorings=[[9.7,22],[29.5,18],[50.3,30],[89,17],[77,45],[78,76],[50,74],[17,68]];
const legs=['Q188 45 295 72','Q412 124 503 120','Q713 50 890 68','Q807 101 770 180','Q800 265 780 304','Q627 252 500 296','Q290 246 170 272'];
function routeArt(){
 const places=['Harbour wall','Naval school','Tender berth','The baths','Freight bridge','Dry dock','Battery','Pilots’ Row'];
 const paths=legs.map((d,i)=>'<path '+(i===index-1?'class="traced" ':'')+'d="M'+moorings[i][0]*10+' '+moorings[i][1]*4+d+'"/>').join('');
 return '<div class="chart"><img alt="Vey harbour, seen from above" src="'+images.Harbour+'"><svg viewBox="0 0 1000 400" preserveAspectRatio="none" aria-hidden="true"><g class="under">'+paths+'</g><g class="over">'+paths+'</g></svg>'+moorings.map((p,i)=>'<a style="left:'+p[0]+'%;top:'+p[1]+'%" '+(i===index?'aria-current="page"':'')+' href="'+route('map',i)+'" aria-label="'+places[i]+'" title="'+places[i]+'"><b>'+num(i)+'</b><span>'+places[i]+'</span></a>').join('')+'</div><button type="button" class="inspect chartview" data-zoom="Harbour">'+icon('compass')+'Inspect chart</button>';
}
const lens=$('loupe'),pan=$('glass'),art=$('original');
let factor=1,drag;
function magnify(change,spot){
 const ox=art.offsetWidth||1,oy=art.offsetHeight||1;
 const focus=spot||[(pan.scrollLeft+Math.min(pan.clientWidth,ox)/2)/ox,(pan.scrollTop+Math.min(pan.clientHeight,oy)/2)/oy];
 factor=Math.min(5,Math.max(1,change));
 const scale=factor*Math.min(pan.clientWidth/art.naturalWidth,pan.clientHeight/art.naturalHeight);
 art.width=Math.floor(scale*art.naturalWidth);art.height=Math.floor(scale*art.naturalHeight);
 pan.scrollLeft=art.width*focus[0]-pan.clientWidth/2;pan.scrollTop=art.height*focus[1]-pan.clientHeight/2;
 pan.classList.toggle('wide',factor>1);$('zoomin').disabled=factor>=5;$('zoomout').disabled=factor<=1;
}
$('figure').addEventListener('click',async e=>{
 const button=e.target.closest('[data-zoom]');if(!button)return;
 const id=button.dataset.zoom,isChart=id==='Harbour';
 $('caption').textContent=isChart?'Vey harbour · '+db.journal[index][2]:rows()[index][1];
 art.src=images[id];art.alt=$('caption').textContent;
 await art.decode();lens.showModal();pan.focus();
 magnify(isChart?1.65:1,isChart?moorings[index].map(c=>c/100):[.5,.5]);
});
$('zoomin').onclick=()=>magnify(factor*1.5);
$('zoomout').onclick=()=>magnify(factor/1.5);
$('fit').onclick=()=>magnify(1);
pan.onpointerdown=e=>{if(factor>1){pan.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,pan.scrollLeft,pan.scrollTop]}};
pan.onpointermove=e=>{if(drag){pan.scrollLeft=drag[2]+drag[0]-e.clientX;pan.scrollTop=drag[3]+drag[1]-e.clientY}};
pan.onlostpointercapture=()=>drag=null;
lens.onclick=e=>{if(e.target===lens)lens.close()};
lens.onkeydown=e=>{if(e.key==='+'||e.key==='=')magnify(factor*1.5);if(e.key==='-')magnify(factor/1.5)};
window.addEventListener('resize',()=>{if(lens.open)magnify(factor)});

function render(){
 if($('settings').open)$('settings').close();
 if(lens.open)lens.close();
 const hasFocus=document.activeElement,tab=hasFocus.closest('#tabs'),item=hasFocus.closest('#entries'),step=hasFocus.closest('#foot');
 const key=location.hash.slice(1);
 const found=sections.findIndex(([slug,title,heads])=>slug===key||heads.some(h=>h[0]===key));
 const link=key.match(/^(journal|people|gear|map)(?:-(\d+))?$/);
 mode=found>=0?'read':link?.[1]||'journal';
 index=found>=0?found:Math.min(rows().length-1,Math.max(0,Number(link?.[2]||1)-1));
 const row=rows()[index];
 chapter=['people','gear'].includes(mode)?row[3]:index;
 if(mode!=='read')last[mode]=index;
 last.journal=chapter;last.map=chapter;
 document.body.dataset.mode=mode;
 $('tabs').innerHTML=Object.keys(labels).map(tabHTML).join('');
 $('toc').href=route('journal',chapter);
 rail();nav();
 document.querySelectorAll('.chapter').forEach((node,i)=>node.classList.toggle('current',i===chapter));
 const sec=sections[chapter],j=db.journal[chapter];
 if(mode==='read'){
  const back=chapter?url(-1):'#journal-1',next=chapter<7?url(1):'#journal-8';
  document.querySelector('.turn').innerHTML='<a href="'+back+'">'+icon('back')+(chapter?'Previous':'Journal')+'</a><a href="#'+sec[0]+'">Top</a><a href="'+next+'">'+(chapter<7?'Next chapter':'Finish')+icon('arrow')+'</a>';
  document.title=sec[1]+' · Torrid';
 }else{
  const overview=mode==='journal'||mode==='map',title=overview?sec[1]:row[1];
  document.title=title+' · Torrid';
  $('scene').style.backgroundImage='url("'+images[overview?row[0]:'n12']+'")';
  $('corner').innerHTML=mode==='journal'?'<a class="waypoint" href="'+route('map',index)+'">'+icon('compass')+row[2]+'</a>':'';
  $('figure').innerHTML=mode==='map'?routeArt():overview?'':'<figure class="portrait"><button type="button" aria-label="Inspect '+title+'" data-zoom="'+row[0]+'"><img alt="'+title+'" src="'+images[row[0]]+'"><span>INSPECT &nbsp; '+num(index)+' &nbsp; ⤢</span></button></figure>';
  const loc=overview?(index===7?'Epilogue':'Mission '+num(index))+'<i class="diamond"></i>'+(mode==='map'?row[2]:row[3]):row[2];
  const extra=(mode==='journal'&&index===0)?'There’s a reason she’s never been to see him in prison.':row[5];
  $('copy').innerHTML='<div class="location">'+loc+'</div><h1>'+title+'</h1><p>'+row[4]+'</p>'+(extra?'<p class="aside">'+extra+'</p>':'')+'<div class="actions"><a class="vey-button primary" id="open" href="#'+sec[0]+'">'+(overview?(index===7?'Read epilogue':'Read chapter'):'Open chapter '+num(chapter))+icon('arrow')+'</a>'+(mode==='journal'?'<button id="markButton" class="simple"></button>':'')+'</div>';
  $('markButton')?.addEventListener('click',mark);
  $('copy').classList.remove('illuminate');void $('copy').offsetWidth;$('copy').classList.add('illuminate');
 }
 refreshPrefs();
 if(hasFocus.closest('.chart')) $('figure').querySelector('.chart [aria-current]')?.focus({preventScroll:true});
 if(tab||item||step){
  const target=tab?$('tabs').querySelector('[aria-current]'):item?$('entries').querySelector('[aria-current]'):$('foot').querySelectorAll('.step')[hasFocus.textContent.includes('Next')?1:0];
  if(target&&innerWidth>850)target.focus({preventScroll:true});
 }
 if(mode==='read'&&key!==sec[0])$(key).scrollIntoView();
 else window.scrollTo(0,0);
}
$('options').onclick=()=>$('settings').showModal();
$('settings').addEventListener('click',ev=>{if(ev.target===$('settings')){const r=ev.target.getBoundingClientRect();if(ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom)ev.target.close()}});
$('save').onclick=mark;
$('print').onclick=()=>{$('settings').close();window.print()};
$('smaller').onclick=()=>changePref('size',Math.max(0,prefs.size-1));
$('larger').onclick=()=>changePref('size',Math.min(3,prefs.size+1));
$('paper').onclick=()=>changePref('sheet',prefs.sheet==='night'?'paper':'night');
$('typesize').onchange=e=>changePref('size',Number(e.target.value));
$('sheet').onchange=e=>changePref('sheet',e.target.value);
$('still').onchange=e=>changePref('still',e.target.checked);
document.addEventListener('keydown',e=>{
 if(lens.open||e.metaKey||e.ctrlKey||e.altKey||$('settings').open)return;
 if(e.key.toLowerCase()==='b'){mark();return}
 if(e.key==='Escape'){location.hash=route('journal',chapter);return}
 if(mode!=='read'&&e.key==='Enter'&&!e.target.closest('a,button')){e.preventDefault();$('open').click();return}
 const k=e.key;
 if(k==='ArrowRight'||k==='ArrowLeft'||(mode!=='read'&&['ArrowUp','ArrowDown'].includes(k))){
  e.preventDefault();location.hash=url(k==='ArrowRight'||k==='ArrowDown'?1:-1);
 }
});
document.addEventListener('click',e=>{const a=e.target.closest('a');if(a?.hash&&a.hash===location.hash){e.preventDefault();render()}});
window.addEventListener('hashchange',render);
history.scrollRestoration='manual';render();

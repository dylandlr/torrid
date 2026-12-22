// A reader can try a different motion without changing the published vote.
const bench=byId('workshop'), study=byId('study');
const studies=[
 ['hero','The clerk’s view','Find the twelve numbered keys. The two dark keys at the left belong to the clerk, as do the dark key and the red one on the right. The clerk also has the handle.',
  'A walnut and green enamel machine with bright copper pipes, an ivory-coloured handle and a bank of sixteen keys.'],
 ['keys','Beneath the press bar','Each golden block can slide forward or back. Look for the round steel heads under the blocks. Those are the tops of the punches.',
  'A row of gold blocks sits over steel punches with narrow copper-coloured springs. Several blocks are out of line with their punch.'],
 ['line','Oil from the fourth key','Follow the copper tube from left to right. Pressing the key forces oil into the green cylinder. It pushes the slender rod to the right.',
  'A numbered key, a narrow bent pipe, a green cylinder, a rod, a sliding block and a punch shown together from the side.'],
 ['ready','Ready to punch','A small fork on the end of the rod has pushed the block into the gap. The handle has yet to turn. The paper is still in one piece.',
  'A brass block touches the top of a steel punch. Its pointed end is held above an unbroken strip of paper.'],
 ['yes','Seat 04  /  Yes','The bar comes down. The brass block pushes the steel punch through the paper. The fork slides down its vertical pin, so the oil piston can stay level.',
  'The brass block is in line with the punch. The spring is compressed and the tip is through the paper.'],
 ['no','Seat 05  /  No','The bar has come down just as far. The block passes to the left of the punch. Five millimetres of air separate the bar from the head, enough to leave the paper whole.',
  'A small gap separates the lowered bar from the punch. The spring remains extended and the tip is clear of the paper.'],
 ['crank','One turn of the handle','A pin runs in a slot at each end of the press bar. As the shaft turns, the pin slides across the slot and carries the bar down and back up. Engineers call this a Scotch yoke.',
  'An ivory-coloured grip on a brass crank turns a shaft between two upright wooden supports. A brass yoke joins the shaft to the bar.'],
 ['copy','The slip for order 41','Count seven holes and look for a V on the right. The V tells you that someone voted for an absent adviser. You have to turn the slip over to learn who.',
  'The finished ballot has holes at seats one, three, four, six, nine, ten and twelve. The notch sits at the right edge.']
].map(([code,title,caption,alt])=>({code,title,caption,alt,src:workshop.plates[code]}));
let studyIndex=0, chosen=[], proxy=true, done=false, reverseSlip=false;
const numbering=n=>String(n).padStart(2,'0');
const keys=workshop.votes.map((_,i)=>{
  const button=create('button','seat');
  button.append(create('b','',numbering(i+1)),create('span'));
  button.onclick=()=>{
    if(done)return;
    chosen[i]=!chosen[i];
    drawKeys();
  };
  byId('seatKeys').append(button);
  return button;
});
const tabs=studies.map((s,i)=>{
  const b=create('button','plateTab');
  b.setAttribute('aria-label','View '+(i+1)+' · '+s.title);
  b.title=s.title;
  const img=create('img');
  img.alt='';
  img.src=s.src;
  b.append(img,create('span','',numbering(i+1)));
  b.onclick=()=>setStudy(i);
  byId('plateButtons').append(b);
  return b;
});
function setStudy(i){
  studyIndex=i;
  const s=studies[i];
  study.alt=s.alt;
  study.src=s.src;
  place('plateCount','Blender  /  '+numbering(i+1)+' of '+numbering(studies.length));
  place('studyName',s.title);
  place('studyInfo',s.caption);
  tabs.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
}
function stepStudy(d){
  setStudy((studies.length+studyIndex+d)%studies.length);
}
byId('studyBack').onclick=()=>stepStudy(-1);
byId('studyNext').onclick=()=>stepStudy(1);
byId('still').onclick=byId('studyZoom').onclick=()=>enlarge(studies[studyIndex]);
function onFile(){
  return proxy && chosen.every((v,i)=>v===workshop.votes[i]);
}
function punchedSheet(){
  // Keep x positions and notch in the same ratio as the press forms on pp.589 and 597.
  const x=n=>reverseSlip ? 600-n : n;
  const slip=document.createElementNS('http://www.w3.org/2000/svg','svg');
  slip.setAttribute('viewBox','29 20 542 196');
  slip.setAttribute('role','img');
  const holes=chosen.flatMap((v,i)=>v?[i+1]:[]);
  const row=reverseSlip?holes.slice().reverse():holes;
  const desc=(reverseSlip?'Reverse. ':'Front. ')+(row.length?'Punched seats from left to right. '+row.join(', ')+'. ':'No holes. ')+
    (proxy?'Notch on the '+(reverseSlip?'left.':'right.'):'No notch.');
  slip.setAttribute('aria-label',desc);
  function add(tag,attrs,txt){
    const e=document.createElementNS('http://www.w3.org/2000/svg',tag);
    for(const [a,val] of Object.entries(attrs))e.setAttribute(a,val);
    if(txt)e.textContent=txt;
    slip.append(e);
  }
  const ink='#1b3433', stamp='#8f311e', page='#f5dfae', bed='#132e2e', brow='#ad8867';
  const path=[[39,29],[561,29],...(proxy?[[561,137],[546,148],[561,159]]:[]),[561,207],[39,207]];
  add('polygon',{points:path.map(([a,b])=>x(a)+','+b).join(' '),fill:page});
  function title(a,b,text,size=14,middle=false,fill=ink,serif=false){
    add('text',{x:a,y:b,fill,'font-family':serif?'Georgia,serif':'Consolas,monospace',
      'font-weight':'bold','font-size':size,'text-anchor':middle?'middle':'start'},text);
  }
  function rule(a,b,c,d,col=brow){
    add('path',{d:'M'+a+' '+b+'L'+c+' '+d,stroke:col,'stroke-width':1});
  }
  for(const p of [58,542]){
    for(let y=41;y<207;y+=19)if(y<130||y>165)add('circle',{cx:p,cy:y,r:3.6,fill:bed});
  }
  rule(69,29,69,207);rule(531,29,531,207);rule(78,65,522,65,ink);rule(78,68,522,68,ink);
  title(80,55,'RAIL ORDER  /  41',14);
  title(520,55,reverseSlip?'REVERSE':'VOTE  /  NOON',14);
  slip.lastChild.setAttribute('text-anchor','end');
  if(reverseSlip){
    title(300,95,proxy?'Proxy vote':'No proxy recorded',21,true,ink,true);
    title(300,116,proxy?'A signature is required from each party.':'These spaces are unused.',14,true);
    rule(300,124,300,197);
    title(181,186,'SECRETARY',15,true,stamp);
    title(415,186,'ADVISER',15,true,stamp);
  }else{
    title(300,96,'Inland evacuation route',21,true,ink,true);
    title(80,188,'PUNCHED / YES    BLANK / NO',13);
    title(509,188,holes.length+' FOR    '+(12-holes.length)+' AGAINST',13);
    slip.lastChild.setAttribute('text-anchor','end');
  }
  for(let i=0;i<12;i++){
    const a=x(101.5+36*i);
    if(!reverseSlip){
      add('rect',{x:a-18,y:107,width:36,height:56,fill:'none',stroke:brow});
      title(a,124,numbering(i+1),16,true,i===3?stamp:ink);
      rule(a-18,129,a+18,129);
    }
    if(chosen[i]||!reverseSlip)add('circle',{cx:a,cy:147,r:8.2,fill:chosen[i]?bed:'none',stroke:brow});
  }
  byId('punchCard').replaceChildren(slip);
  place('side',reverseSlip?'Reverse · unsigned':'Council copy');
}
function drawKeys(){
  const total=chosen.filter(Boolean).length;
  keys.forEach((k,i)=>{
    k.setAttribute('aria-pressed',String(chosen[i]));
    k.setAttribute('aria-label','Seat '+(i+1)+', '+(chosen[i]?'yes':'no'));
    k.lastChild.textContent=chosen[i]?'Yes':'No';
    k.disabled=done;
  });
  byId('proxy').setAttribute('aria-pressed',String(proxy));
  byId('proxy').disabled=done;
  place('proxyState',proxy?'On':'Off');
  place('setting',onFile()?'Order 41':'Trial vote');
  place('totals',total+' yes  /  '+(12-total)+' no');
  place('punch',done?'New slip':'Turn the handle');
  byId('pressOutput').hidden=!done;
  byId('fileCase').hidden=!done;
  if(done){
    punchedSheet();
    const front=chosen[3]?'Seat four has a hole.':'Seat four is blank.';
    const back=proxy?'The notch moves to the left when you turn the slip over. The machine leaves room for two signatures.':'The clerk’s key was up. There is no record of a proxy.';
    place('reading',reverseSlip?back:front+' '+(onFile()?
      'This matches order 41. Bess Corren was in the infirmary that day. Who pressed her key?':
      (proxy?'The notch records a proxy. It doesn’t say which vote was cast by somebody else.':'The edge is straight. A reader has no reason to turn this slip over.')));
  }else{
    byId('punchCard').replaceChildren();
    place('reading',onFile()?'The keys are set as they were for the evacuation vote. Try turning the handle, then change seat four or the clerk’s key.':'Try different keys, then turn the handle. A hole means yes. A blank means no.');
  }
}
function setKeys(useOrder){
  chosen=workshop.votes.map(v=>useOrder&&v);
  proxy=useOrder;
  done=reverseSlip=false;
  drawKeys();
}
byId('clearKeys').onclick=()=>setKeys(false);
byId('restoreKeys').onclick=()=>setKeys(true);
byId('proxy').onclick=()=>{if(!done){proxy=!proxy;drawKeys()}};
byId('punch').onclick=()=>{
  done=!done;
  reverseSlip=false;
  drawKeys();
  if(done){
    byId('pressOutput').scrollIntoView({block:'nearest'});
    byId('reading').scrollIntoView({block:'nearest'});
  }else byId('setting').scrollIntoView({block:'nearest'});
};
byId('reverse').onclick=()=>{reverseSlip=!reverseSlip;drawKeys()};
function startWorkshop(){
  if(bench.open)return;
  setKeys(true);
  setStudy(0);
  bench.showModal();
  byId('machine').scrollTop=byId('voting').scrollTop=byId('plates').scrollTop=0;
}
byId('leavePress').onclick=()=>bench.close();
byId('operate').onclick=byId('trywork').onclick=startWorkshop;
function toCase(n){
  bench.close();
  openWork(collection.get(n),cards,false);
}
byId('fileCase').onclick=()=>toCase(589);
byId('sourcePress').onclick=()=>toCase(563);


// Match the movie time to Blender's 1-based frame numbers. Changing the angle
// holds the same instant. Each clip is the same recorded vote, even if the
// reader has changed the separate set of practice keys.
const film=byId('film'), reel=byId('reel'), cursor=byId('playhead');
const views=[...byId('angles').children], stops=[...byId('filmStops').children];
const commentary={
  line:[
    ['Seat four votes yes','The fourth key descends. Oil from the wide cylinder under the key drives a narrower piston to the right.'],
    ['The brass block moves into place','The piston has pushed the block over the steel punch. As the clerk turns the handle, the bar starts to drive both pieces down.'],
    ['The paper gives way','The steel tip has reached the paper. Watch the spring get shorter as the tip passes through the slip.'],
    ['A hole in column four','At the bottom of the stroke the block fills the gap. As the bar rises, the spring pushes the punch back up. Look for the break in the paper.'],
    ['The key comes back up','The block slides back to the left. The hole stays in the fourth column. A hole tells you someone pressed the key. It can’t tell you who.']
  ],
  blank:[
    ['Seat five votes no','The fifth key stays up. The oil piston holds the brass block to the left of the punch.'],
    ['An empty space','The bar starts down with the block off to one side. The round steel head below it stays still.'],
    ['The fifth punch stays up','The fourth punch has just cut the paper. In the fifth column the spring stays at its full length.'],
    ['Five millimetres to spare','Even at the bottom of its stroke the bar stops five millimetres above the steel head. The paper runs straight across the opening.'],
    ['A blank in column five','The bar returns. Both seats have been through the same turn of the handle. Only seat four has a hole.']
  ],
  crank:[
    ['Before the turn','The handle stands still while the advisers set their keys. The clerk sets the red key for a vote cast on someone else’s behalf.'],
    ['The clerk turns the handle','A pin sits off centre on the wheel. It slides across a slot in the brass frame, pulling the bar down.'],
    ['Seven punches cut together','The handle has turned a quarter circle. The red key’s blade has already cut a V in the edge of the paper. The seven selected punches reach the slip.'],
    ['Half a turn','The pin has pulled the bar down 21 millimetres. The rest of the turn lifts the bar clear.'],
    ['A complete revolution','The keys rise. The clerk can now draw out the slip. Look for the triangular cut on the right of the council copy.']
  ]
};
let angle='line', frame=1, animationID=0;
function frameReadout(value){
  const f=Math.min(97,Math.max(1,value));
  const moment=f<24?0:f<39?1:f<54?2:f<84?3:4;
  frame=f;
  cursor.value=String(f);
  place('filmCounter','Frame '+numbering(f)+' / 97');
  const [heading,text]=(f>=32&&f<39)?
    ['The clerk’s notch','The red key has brought a blade down at the far right edge of the ballot. Its V-shaped cut marks a vote by proxy. The twelve numbered punches are still above the paper.']:
    commentary[angle][moment];
  if(byId('filmTitle').textContent!==heading){
    place('filmTitle',heading);
    place('filmText',text);
  }
  const copy=angle==='crank'?'Handle':angle==='blank'?'Seat five':'Seat four';
  const stamp=copy+'  /  Half speed';
  if(byId('filmStamp').textContent!==stamp)place('filmStamp',stamp);
  cursor.setAttribute('aria-valuetext','Frame '+f+' of 97. '+heading);
  stops.forEach(b=>b.setAttribute('aria-pressed',String(f===Number(b.dataset.frame))));
  byId('prevFrame').disabled=f===1;
  byId('nextFrame').disabled=f===97;
}
function refreshFrame(){
  if(!film.open||reel.paused)return;
  const t=Math.min(97,Math.floor(reel.currentTime*12+.0001)+1);
  if(frame!==t)frameReadout(t);
  animationID=requestAnimationFrame(refreshFrame);
}
function stopRolling(){
  reel.pause();
  byId('filmMoment').setAttribute('aria-live','polite');
  cancelAnimationFrame(animationID);
  place('roll',frame===97?'Replay':'Play');
}
function setFrame(f){
  stopRolling();
  frameReadout(f);
  if(reel.readyState>=1)reel.currentTime=(frame-1+.12)/12;
  place('roll',frame===97?'Replay':'Play');
}
function go(){
  if(!reel.paused){stopRolling();return}
  if(frame===97)setFrame(1);
  reel.play().catch(()=>{if(reel.paused)stopRolling()});
}
function chooseAngle(name){
  stopRolling();
  angle=name;
  views.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===name)));
  frameReadout(frame);
  reel.setAttribute('aria-label',name==='line'?'Seat four, selected':name==='blank'?'Seat five, unselected':'The clerk’s handle');
  byId('reelError').hidden=true;
  reel.hidden=false;
  if(reel.dataset.name===name&&reel.readyState>=1){
    setFrame(frame);
    return;
  }
  byId('loadingFilm').hidden=false;
  reel.dataset.name=name;
  reel.src=workshop.clips[name];
}
reel.onloadedmetadata=()=>{reel.currentTime=(frame-1+.12)/12};
reel.onloadeddata=()=>{byId('loadingFilm').hidden=true};
reel.onplaying=()=>{
  if(!film.open){stopRolling();return}
  byId('filmMoment').setAttribute('aria-live','off');
  place('roll','Pause');
  cancelAnimationFrame(animationID);
  refreshFrame();
};
reel.onended=()=>{frameReadout(97);stopRolling()};
reel.onerror=()=>{
  stopRolling();
  byId('loadingFilm').hidden=true;
  reel.hidden=true;
  byId('reelError').hidden=false;
};
function openFilm(start){
  if(film.open)return;
  film.showModal();
  frame=1;
  byId('filmNotes').open=false;
  const code=studies[studyIndex].code;
  chooseAngle(code==='no'?'blank':code==='crank'?'crank':'line');
  byId('filmBody').scrollTop=byId('filmGuide').scrollTop=0;
  if(start)go();
}
byId('showFilm').onclick=()=>openFilm(true);
byId('leaveFilm').onclick=()=>film.close();
film.onclose=stopRolling;
byId('seeSection').onclick=()=>{film.close();setStudy(angle==='line'?4:angle==='blank'?5:6)};
views.forEach(b=>{b.onclick=()=>chooseAngle(b.dataset.view)});
stops.forEach(b=>{b.onclick=()=>setFrame(Number(b.dataset.frame))});
byId('prevFrame').onclick=()=>setFrame(frame-1);
byId('nextFrame').onclick=()=>setFrame(frame+1);
cursor.oninput=()=>setFrame(Number(cursor.value));
byId('roll').onclick=go;
film.onkeydown=e=>{
  if(e.altKey||e.metaKey||e.ctrlKey||e.target===cursor)return;
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
    e.preventDefault();
    setFrame(frame+(e.key==='ArrowRight'?1:-1));
  }
};

const IN=96;const $=(h)=>{const d=document.createElement('div');d.innerHTML=h;return d.firstElementChild};
const S=JSON.parse(document.getElementById('src').textContent);const REP=[];
function el(page,cls,x,y,w,h){const d=document.createElement('div');d.className=cls;d.style.cssText=`left:${x}in;top:${y}in;width:${w}in;${h?`height:${h}in;`:''}`;page.querySelector('.sp').insertBefore(d,page.querySelector('.shade'));return d}
// tokens: {h:html}(whole block) or {p:text,c:class}
function pour(boxes,toks){ // fill boxes in order; true if all fits
  toks=toks.map(t=>({...t}));let i=0;boxes.forEach(b=>b.innerHTML='');
  for(const b of boxes){
    const H=b.clientHeight+1;
    while(i<toks.length){
      const t=toks[i];
      if(t.h){if(t.q&&b===boxes[0])break;const n=$(t.h);b.appendChild(n);if(b.scrollHeight>H){b.removeChild(n);break}i++;continue}
      const n=document.createElement('p');n.className=t.c||'';n.innerHTML=t.p;b.appendChild(n);
      if(b.scrollHeight<=H){i++;continue}
      if(t.c=='lab'){b.removeChild(n);break}
      const w=t.p.split(' ');let lo=0,hi=w.length-1;
      while(lo<hi){const m=(lo+hi+1)>>1;n.innerHTML=w.slice(0,m).join(' ');if(b.scrollHeight<=H)lo=m;else hi=m-1}
      if(lo<9||w.length-lo<6&&lo<20){b.removeChild(n)}
      else{ if(w.length-lo<6)lo=w.length-8;n.innerHTML=w.slice(0,lo).join(' ');toks[i]={p:w.slice(lo).join(' '),c:'c'}}
      break;
    }
  }
  return i>=toks.length}
function toks(e,o={}){const a=e.text.map((p,i)=>({p,c:i?'':'f'}));
  if(e.table&&!o.notable)a.push({h:e.table});if(o.facts&&e.facts)a.push({h:`<div class="fl">${e.facts}</div>`});
  if(o.labels&&e.labels)e.labels.forEach((l,i)=>a.push({p:l,c:'lab'}));return a}
function pic(pages,e,x,y,w,h,free){const m=free.split('').map((s,i)=>`url(../PL/board/m${s}${(e.id+i)%6}.png)`).join(',');
  for(const pg of pages){let d=pg.querySelector('.pic[data-e="'+e.id+'"]');if(!d){d=el(pg,'pic',0,0,1,1);d.dataset.e=e.id;(e.nums||[]).forEach(q=>{const n=$(`<span class="num">${q[0]}</span>`);d.appendChild(n)})}
   d.style.cssText=`left:${x}in;top:${y}in;width:${w}in;height:${h}in;background-image:url(${e.src});background-position:${e.pos||'50% 50%'};`+(m?`-webkit-mask-image:${m};mask-image:${m}`:'');
   const A=e.ar,s=Math.max(w/A,h),W=s*A,P=(e.pos||'50% 50%').split(' ').map(parseFloat);
   [...d.querySelectorAll('.num')].forEach((n,i)=>{const q=e.nums[i];n.style.left=(q[1]*W-(W-w)*P[0]/100)+'in';n.style.top=(q[2]*s-(s-h)*P[1]/100)+'in'})}}
function bis(lo,hi,f){ // largest v in [lo,hi] with f(v) true
  if(f(hi))return hi;if(!f(lo)){return null}for(let i=0;i<9;i++){const m=(lo+hi)/2;f(m)?lo=m:hi=m}f(lo);return lo}
const TI=.5,BOT=9.4;
function title(pg,e,x,y,w,al){const d=el(pg,'t',x,y,w);d.innerHTML=e.title;return y+d.offsetHeight/IN+.13}
function margin(pg,e,x,y,w,{facts=1,labels=1,cap=1,bot=0}={}){const d=el(pg,'mg',x,y,w);let h='';
  if(facts&&e.facts)h+=e.facts;if(labels&&e.labels)h+=(h?'<div style="height:8pt"></div>':'')+e.labels.map(l=>`<p class="lab">${l}</p>`).join('');d.innerHTML=h;
  if(cap&&e.cap){const c=$(`<p class="cp">${e.cap}</p>`);if(h&&!bot)c.style.marginTop='14pt';if(bot){const q=el(pg,'mg',x,0,w);q.appendChild(c);q.style.top=(BOT-c.offsetHeight/IN)+'in';if(q.offsetTop<d.offsetTop+d.offsetHeight+8)REP.push(e.title+': margin collides')}else d.appendChild(c)}
  if((d.offsetTop+d.offsetHeight)/IN>BOT+.05)REP.push(e.title+': margin over by '+((d.offsetTop+d.offsetHeight)/IN-BOT).toFixed(2));return d}
const L={
 F(e,[p,q],side){ // portrait picture on one page, text on the other, spill under the picture
  const R=side=='R',px=R?7.5:0,tp=R?p:q,pp=R?q:p,bw=4.72,mw=1.42;
  // outer margin column
  const tx=R?.55+mw+.28:8.1,mx=R?.55:8.1+bw+.28;
  let y=title(tp,e,R?.55:8.1,TI,6.35);
  const b1=el(tp,'box',tx,y,bw,BOT-y);const T=toks(e);
  const b2=el(pp,'box',R?8.1:.55+mw+.28,1,bw,1);const ord=R?[b1,b2]:[b2,b1];
  let h=10;pic([pp],e,px,0,7.5,10,'');
  if(!pour([b1],T)){
    // title must lead: when the picture is on the left the spill goes to the end anyway (right page first is wrong), so shrink type of page order
    if(R){h=bis(4.2,8.6,v=>{b2.style.top=(v+.22)+'in';b2.style.height=(BOT-v-.22)+'in';return pour([b1,b2],T)})}
    else{ // title and first part under the picture on the left page
      b1.style.top=TI+.06+'in';b1.style.height=(BOT-TI-.06)+'in';const t=[...tp.querySelectorAll('.t')].pop();t.remove();const pt=el(pp,'t',.55,0,6.4);pt.innerHTML=e.title;const th=pt.offsetHeight/IN+.13;
      h=bis(3.6,7.6,v=>{pt.style.top=(v+.2)+'in';const yy=v+.2+th;b2.style.top=yy+'in';b2.style.height=(BOT-yy)+'in';return pour([b2,b1],T)});y=TI+.06}
    if(h==null){REP.push(e.title+': does not fit F');h=4.2}
    pic([pp],e,px,0,7.5,h,'b');margin(pp,e,R?8.1+bw+.28:.55,parseFloat(b2.style.top)+.03,mw,{facts:0,labels:0});margin(tp,e,mx,y+.03,mw,{cap:0});
    pp.dataset.on=0;REP.push(`${e.title}: F spill, picture ${h.toFixed(1)}`)
  }else{b2.remove();margin(tp,e,mx,y+.04,mw,{bot:1});pp.dataset.on=1}
 },
 W(e,[p,q],v){ // wide picture in one corner over the gutter, four columns
  const top=v<3,left=v%2==1; // 1 top left,2 top right,3 bottom left,4 bottom right
  const lw=3.0,PW=11.05,X=left?0:15-PW,lx=left?11.45:.55;const cols=left?[.55,4.05,8.1]:[4.3,8.1,11.45];const cw=left?[3.15,2.85,2.95]:[2.65,2.95,3.0];
  const H0=Math.min(7.5,PW/e.ar);const T=toks(e,{facts:1,labels:1});T.push({h:`<p class="cp">${e.cap}</p>`});let long;
  const strips=cols.map((x,i)=>el(x<7.5?p:q,'box',x,1,cw[i],1));let th=0,tt;
  if(left){tt=el(p,'t',.55,0,6.5);tt.innerHTML=e.title;th=tt.offsetHeight/IN+.1;long=el(q,'box',lx,TI+.06,lw,BOT-TI-.06)}
  else{const y=title(p,e,.55,TI,lw+.15);long=el(p,'box',lx,y,lw,BOT-y)}
  const set=h=>{const y0=top?h+.2:TI+.03,y1=top?BOT:10-h-.22;strips.forEach((s,i)=>{const o=left?(i<2?th:0):0;s.style.top=(y0+o)+'in';s.style.height=Math.max(.1,y1-y0-o)+'in'});if(tt)tt.style.top=y0+'in';return pour(left?[...strips,long]:[long,...strips],T)};
  let h=bis(4.9,H0,set);if(h==null){REP.push(e.title+': does not fit W');h=4.9}
  const w=Math.min(PW,Math.max(h*e.ar,PW));pic([p,q],e,X,top?0:10-h,w,h,(top?'b':'t')+(left?'r':'l'));
  if(!left){let lo=.12,hi=1;const ok=k=>{set(h);strips.forEach(s=>s.style.height=(parseFloat(s.style.height)*k)+'in');return pour([long,...strips],T)};if(!ok(lo)){for(let i=0;i<9;i++){const m=(lo+hi)/2;ok(m)?hi=m:lo=m}ok(hi)}}
  REP.push(`${e.title}: W${v} h ${h.toFixed(1)} of ${H0.toFixed(1)}`);
  if(!top){p.dataset.on=left?1:0;q.dataset.on=1}
 },
 D(e,[p,q]){ // text page left; wide picture on the right page with the rest and the table under (or over) it
  const bw=4.72,mw=1.42,up=e.id%2;let y=title(p,e,.55,TI,6.4);const b1=el(p,'box',.55+mw+.28,y,bw,BOT-y);margin(p,e,.55,y+.04,mw,{cap:0});
  const T=toks(e,{notable:1});const b2=el(q,'box',8.1,1,6.35,1);const cap=el(q,'mg',8.1,0,6.3);cap.innerHTML=`<p class="cp">${e.cap}</p>`;const ch=cap.offsetHeight/IN+.1;
  if(e.tablew)T.push({h:e.tablew,q:1});
  const H0=Math.min(7.5/e.ar+(e.tablew?1.3:2.6),e.tablew?6.6:8.7);
  const set=h=>{b2.style.top=(up?h+.12+ch:TI)+'in';b2.style.height=(BOT-h-ch-.12-(up?0:TI)+(up?0:.45))+'in';return pour([b1,b2],T)};
  const h=bis(3.2,H0,set);if(h==null)REP.push(e.title+': does not fit D');const H=h??3.2;
  if(b1.querySelector('table'))REP.push(e.title+': table on text page');[...b2.querySelectorAll('p')].forEach(x=>x.style.width='5.6in');
  const u=b2.lastElementChild?(b2.lastElementChild.offsetTop+b2.lastElementChild.offsetHeight)/IN:0;
  if(up){cap.style.top=(H+.1)+'in'}else cap.style.top=(10-H-ch-.02)+'in';pic([q],e,7.5,up?0:10-H,7.5,H,up?'b':'t');q.dataset.on=up?0:1;REP.push(`${e.title}: D h ${H.toFixed(1)} text ${up?'under':'over'} ends ${(parseFloat(b2.style.top)+u).toFixed(1)}`)
 },
 C(e,[p],r){ // one page: portrait picture at the top outer corner, title beside it
  const o=r?7.5:0,sx=r?8.1:4.75;const cw=3.02;let h=0;const T=toks(e,{});
  const side=el(p,'t',r?8.1:0,TI,2.35);side.innerHTML=e.title;
  const a=el(p,'box',o+(r?.6:.55),1,cw,1),b=el(p,'box',o+(r?.6:.55)+cw+.31,1,cw,1);
  const pw=v=>Math.min(4.55,v*Math.max(e.ar,.72));
  h=bis(3.6,Math.min(6.3,4.55/e.ar),v=>{for(const x of [a,b]){x.style.top=(v+.25)+'in';x.style.height=(BOT-v-.25)+'in'}return pour([a,b],T)});
  if(h==null){REP.push(e.title+': does not fit C');h=3.6}
  // even out the two columns
  const top=h+.25;let lo=.3,hi=BOT-top;for(let i=0;i<9;i++){const m=(lo+hi)/2;a.style.height=b.style.height=m+'in';pour([a,b],T)?hi=m:lo=m}a.style.height=b.style.height=(hi+.01)+'in';pour([a,b],T);
  const w=pw(h),x=r?15-w:0;pic([p],e,x,0,w,h,(r?'l':'r')+'b');const tx=r?8.1:w+.25,tw=7.5-w-(r?.8:.75);side.style.left=tx+'in';side.style.width=tw+'in';side.style.fontSize=tw<2.4?'25pt':'29pt';
  const m=margin(p,e,tx,TI+side.offsetHeight/IN+.16,tw,{});if((m.offsetTop+m.offsetHeight)/IN>h+.1)REP.push(e.title+': C side column over picture height');
 },
 H(e,[p],r){ // one page: wide picture across the top
  const o=r?7.5:0,bx=o+(r?.6:.55),mw=1.42,bw=4.65;const H0=Math.min(6.1,7.5/e.ar+(e.ar>1.6?.6:.35));const T=toks(e);
  const t=el(p,'t',bx,0,6.3);t.innerHTML=e.title;const th=t.offsetHeight/IN+.12;const b=el(p,'box',r?bx:bx+mw+.28,1,bw,1);
  let h=bis(3.4,H0,v=>{t.style.top=(v+.2)+'in';b.style.top=(v+.2+th)+'in';b.style.height=(BOT-v-.2-th)+'in';return pour([b],T)});if(h==null){REP.push(e.title+': does not fit H');h=3.4}
  pic([p],e,o,0,7.5,h,'b');margin(p,e,r?bx+bw+.28:bx,h+.2+th+.03,mw)
 },
 N(es,[p],r){ // text only, one or more entries on a page
  const o=r?7.5:0,bx=o+(r?.6:.55),mw=1.42,bw=4.65;let y=TI;
  es.forEach((e,i)=>{if(i)y+=.38;y=title(p,e,bx,y,6.35);const b=el(p,'box',r?bx:bx+mw+.28,y,bw,BOT-y);const sc=bis(.86,S.big&&es.length==1?1.16:1,v=>{b.style.setProperty('--s',v);return pour([b],toks(e))});if(sc==null)REP.push(e.title+': does not fit N');
   const used=(b.lastElementChild.offsetTop+b.lastElementChild.offsetHeight)/IN;b.style.height=(used+.05)+'in';if(e.facts||e.labels)margin(p,e,r?bx+bw+.28:bx,y+.04,mw,{cap:0});y+=used});
  REP.push(es.map(e=>e.title).join(' + ')+`: N ends at ${y.toFixed(1)}`)
 },
 T(e,[p],r){ // a table on one page, picture above if there is one
  const o=r?7.5:0,bx=o+(r?.6:.55);const t=el(p,'t',bx,TI,6.35);t.innerHTML=e.title;const b=el(p,'box',bx,1,6.35,1);
  const T=toks(e,{notable:1});T.push({h:e.tablew});const th=t.offsetHeight/IN+.05;b.style.height='30in';pour([b],T);[...b.querySelectorAll('p')].forEach(x=>x.style.width='5.4in');
  const meas=()=>(b.lastElementChild.offsetTop+b.lastElementChild.offsetHeight)/IN+.05;
  if(e.src){const need=meas();const cap=el(p,'mg',bx,0,6.3);cap.innerHTML=`<p class="cp">${e.cap}</p>`;const ch=.32;let h=BOT-need-th-ch-.22;h=Math.min(h,7.5/e.ar+.9,6.4);pic([p],e,o,0,7.5,h,'b');cap.style.top=(h+.1)+'in';t.style.top=(h+.2+ch-.05)+'in';b.style.top=(h+.2+ch+th-.05)+'in';if(h<3)REP.push(e.title+': T picture only '+h.toFixed(1))}
  else{const k=bis(.9,1.36,v=>{b.style.setProperty('--k',v);return TI+th+meas()<BOT});if(k==null)REP.push(e.title+': table too long');b.style.top=(TI+th)+'in'}
  const need=meas();b.style.height=need+'in';REP.push(`${e.title}: T ends ${(parseFloat(b.style.top)+need).toFixed(1)}`)
 },
 TT(e,[p,q]){ // a table over two pages
  let y=title(p,e,.55,TI,6.35);const b0=el(p,'box',.55,y,6.35,9);const T=toks(e,{notable:1});let used=0;if(T.length){pour([b0],T);[...b0.querySelectorAll('p')].forEach(x=>x.style.width='5.4in');used=(b0.lastElementChild.offsetTop+b0.lastElementChild.offsetHeight)/IN+.1}b0.style.height=used+'in';y+=used;
  const mk=(pg,x,y0,rows)=>{const b=el(pg,'box',x,y0,6.35,9.4-y0);b.innerHTML=e.tablew;const R=[...b.querySelectorAll('tr')].slice(1);R.forEach((r,i)=>{if(i<rows[0]||i>=rows[1])r.remove()});const l=b.querySelector('table');return [(l.offsetTop+l.offsetHeight)/IN+y0,b]};
  const n=e.rows;let best;for(let k=1.36;k>=.88;k-=.06){p.style.setProperty('--k',k);q.style.setProperty('--k',k);best=null;
   for(let c=1;c<=n;c++){const [a,x1]=mk(p,.55,y,[0,c]);const [d,x2]=mk(q,8.1,TI,[c,n]);const s=Math.max(a,d+(e.src?5:0));if(!best||s<best[0])best=[s,c,a,d];x1.remove();x2.remove()}if(best[0]<=BOT)break}
  const c=best[1];mk(p,.55,y,[0,c]);const [d,x2]=mk(q,8.1,TI,[c,n]);if(best[0]>BOT+.05)REP.push(e.title+': TT too long '+best[0].toFixed(1));
  if(e.src){const h=10-d-.45;pic([q],e,7.5,10-h,7.5,h,'t');q.dataset.on=1}
  REP.push(`${e.title}: TT ${best.map(v=>v.toFixed(1))}`)
 },
 K(e,[p,q],side){ // a cast spread: full figure on one page, head studies over the text on the other
  const R=side=='R',fp=R?q:p,tp=R?p:q,fx=R?7.5:0,o=R?0:7.5,bx=o+(R?.55:.6);const T=toks(e);
  pic([fp],{...e,id:e.id,src:e.fig,ar:.667,pos:e.fpos||'50% 40%',nums:[]},fx,0,7.5,10,R?'l':'r');fp.dataset.on=1;
  const t=el(tp,'t',bx,0,6.3);t.innerHTML=e.title;const cw=3.02,a=el(tp,'box',bx,1,cw,1),b=el(tp,'box',bx+cw+.31,1,cw,1);
  const H={...e,id:e.id+1000,src:e.heads,ar:1.5,pos:'50% 50%',nums:[]};const ft=toks({...e,text:[]},{facts:1});
  const set=y=>{for(const x of [a,b]){x.style.top=y+'in';x.style.height=(BOT-y)+'in'}return pour([a,b],[...T,...ft])};
  let h=5,y=h+.2+t.offsetHeight/IN+.12,m='wide';
  if(set(y)){t.style.top=(h+.2)+'in';pic([tp],H,o,0,7.5,h,'b')}
  else{m='side';t.remove();const w0=5.3;let best=null;
   for(const z of [1,.96,.92,.89]){if(best)break;a.style.setProperty('--s',z);b.style.setProperty('--s',z);for(let w=w0;w>=4.3;w-=.1){const yy=w/1.5+.28;for(const x of [a,b]){x.style.top=yy+'in';x.style.height=(BOT-yy)+'in'}if(pour([a,b],T)){best=w;y=yy;break}}}
   if(!best){REP.push(e.title+': does not fit K');best=3.9;y=best/1.5+.28}
   h=best/1.5;pic([tp],H,R?0:15-best,0,best,h,R?'rb':'lb');const sx=R?best+.22:8.1,sw=7.5-best-(R?.72:.82);const s=el(tp,'t',sx,TI,sw);s.innerHTML=e.title;s.style.fontSize=sw<2?'24pt':'27pt';margin(tp,e,sx,TI+s.offsetHeight/IN+.14,sw,{cap:0})}
  let lo=.3,hi=BOT-y;const X=m=='wide'?[...T,...ft]:T;const f=v=>{a.style.height=b.style.height=v+'in';return pour([a,b],X)};for(let i=0;i<9;i++){const c=(lo+hi)/2;f(c)?hi=c:lo=c}f(hi+.01);
  REP.push(`${e.title}: K ${m} heads ${h.toFixed(1)} text ends ${(y+hi).toFixed(1)}`)
 },
 V(e,[p,q]){ // chapter opening of the main edition: words on the board, a plate cut from the section drawing below
  const H=e.ph||6;p.classList.add('open');q.classList.add('open');const h1=el(p,'vh',.5,.42,6.9);h1.innerHTML=e.title;const y=.42+h1.offsetHeight/IN+.2;
  const inn=el(p,'in',.55,y,6.2);inn.innerHTML=e.intro;const a=y+inn.offsetHeight/IN;const toc=el(q,'toc',8.1,.56,6.35);toc.innerHTML=e.toc;toc.style.columns=2;toc.style.columnGap='.4in';const b=(toc.offsetTop+toc.offsetHeight)/IN;
  pic([p,q],{...e,ar:15/H},0,10-H,15,H,'');p.dataset.on=q.dataset.on=0;p.querySelector('.no').remove();q.querySelector('.no').remove();REP.push(`${e.title}: open words end ${a.toFixed(2)} list ${b.toFixed(2)} plate from ${10-H}`)
 },
 Y(e,[p,q]){ // contents of the main edition
  pic([p],{...e,ar:.75},0,0,7.5,10,'');const h=el(q,'vh',8.1,.42,6.3);h.innerHTML='Contents';const l=el(q,'yy',8.1,1.72,6.3);l.innerHTML=e.list;REP.push('Contents ends '+((l.offsetTop+l.offsetHeight)/IN).toFixed(2))
 },
 Z(){}, // left empty: a picture page takes its place
 O(e,[p,q]){ // chapter opening
  const s=e.open;p.classList.add('open');q.classList.add('open');
  for(const g of [p,q]){}
  const h1=document.createElement('h1');h1.innerHTML=e.title;p.querySelector('.sp').insertBefore(h1,p.querySelector('.shade'));h1.style.cssText=`left:.5in;top:.5in;width:${s=='W'?7:6.7}in`;const th=h1.offsetHeight/IN+.5;
  const inn=el(p,'in',.55,th+.22,s=='W'?6.2:5.9);inn.innerHTML=e.intro;const ih=th+.22+inn.offsetHeight/IN;
  const toc=el(s=='W'?q:p,'toc',s=='W'?8.1:.55,s=='W'?.6:ih+.35,s=='W'?6.35:5.9);toc.innerHTML=e.toc;if(s=='W'){toc.style.columns=2;toc.style.columnGap='.4in'}
  const te=(toc.offsetTop+toc.offsetHeight)/IN;
  if(s=='W'){const y=Math.max(ih,te)+.2,h=10-y;pic([p,q],e,0,y,15,h,'t');p.dataset.on=q.dataset.on=1;REP.push(`open: picture ${h.toFixed(1)} high`)}
  else{pic([q],e,7.5,0,7.5,10,'l');q.dataset.on=1;REP.push(`open: list ends ${te.toFixed(1)}`)}
 }};
window.go=()=>{const P=[...document.querySelectorAll('.page')];
 for(const it of S.plan){const pg=it.p.map(i=>P[i]);const es=it.e.map(k=>k=='O'?S.open:S.E[k]);
  if(it.l=='Z')continue;if(it.l=='N')L.N(es,pg,it.r);else L[it.l](es[0],pg,it.v??it.r)}
 P.forEach(p=>{if(p.dataset.on==1)p.querySelector('.no').classList.add('on')});
 document.title=REP.join(' || ');document.body.dataset.done=1};
document.fonts.ready.then(async()=>{await Promise.all([...document.fonts].filter(f=>/goudy|gara/.test(f.family)).map(f=>f.load()));go()});

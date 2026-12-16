"""Rebuild Docs/GreaterVey.html from the tram register and local QA captures."""
import base64, io, json, math, re
from functools import lru_cache
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'Source/Torrid/Borough.cpp').read_text(encoding='utf-8-sig')
register=re.findall(r'\{TEXT\("([^"]+)"\),(-?\d+),(-?\d+)\}',src.split('static const FStop Stops[]=')[1].split('};')[0])
assert len(register)==16

def key(i,j,s):
    m=0xffffffff
    n=(i*0x8da6b343 ^ j*0xd8163841 ^ s*0xcb1ab31f)&m
    n=((n^(n>>16))*0x7feb352d)&m
    n=((n^(n>>15))*0x846ca68b)&m
    return (n^(n>>16))&0x7fffffff

@lru_cache(None)
def survey(i,j):
    s=key(i,j,19)
    a,b=i*115,j*89
    t=.62+.36*math.sin(a*.00094+b*.002)
    return complex(a+t*(s%2001-1000)*.032+69*math.sin(b*.0041+a*.00061)+28*math.sin(a*.00538-b*.0022),
                   b+t*((s//2001)%2001-1000)*.025+64*math.sin(a*.0026+b*.0012)+23*math.sin(b*.0067+a*.0038))

def border(i,j,curb):
    # Match Streets, Clip and Footprint. X is north and Y is east.
    site=survey(i,j)
    p=[-260-260j,260-260j,260+260j,-260+260j]
    for a in range(i-3,i+4):
        for b in range(j-3,j+4):
            d=survey(a,b)-site
            if not 0<abs(d)<=306:continue
            k=key(min(i,a),min(j,b),2 if a==i else 3 if b==j else 4)
            index=max(b,j) if a==i else max(a,i)
            rank=0 if i!=a and j!=b else 3 if index%7==0 else 2 if index%3==0 else k%2
            plane=abs(d)*.5-curb*([2.07,3.05,5.36,9.35][rank]+.041*(k%17))
            q=[]
            for u,v in zip(p[-1:]+p,p):
                x=(u*d.conjugate()).real/abs(d)-plane
                y=(v*d.conjugate()).real/abs(d)-plane
                if (x>0)!=(y>0):q.append(u+(v-u)*x/(x-y))
                if y<=0:q.append(v)
            p=q
    return [v+site for v,u in zip(p,p[1:]+p[:1]) if abs(u-v)>.0001]

def stop(name,i,j):
    p=border(i,j,False)
    u,v=max(zip(p,p[1:]+p[:1]),key=lambda pair:abs(pair[1]-pair[0]))
    at=(u+v)*.5
    shapes=[]
    for a in range(i-5,i+6):
        for b in range(j-6,j+7):
            site=survey(a,b)
            n,e=site.real,site.imag
            if abs(site-at)>450: continue
            out=abs(n)>33758+54*math.sin(e*.013) or abs(e)>26789+72*math.cos(n*.007)
            points=border(a,b,not out)
            if not points:continue
            coords=[(round((v-at).imag,1),round(-(v-at).real,1)) for v in points]
            shapes.append(['salt' if out else 'park' if key(a,b,1103)%27==0 else 'block',coords])
    assert abs(at.real)<34000 and abs(at.imag)<27000
    return dict(name=name,n=round(at.real,3),e=round(at.imag,3),polys=shapes)

data=[stop(n,int(a),int(b)) for n,a,b in register]
assert len({(p['e'],p['n']) for p in data})==16 and all(p['polys'] for p in data)
assert all(math.hypot(p['e']-q['e'],p['n']-q['n'])>100 for i,p in enumerate(data) for q in data[:i])

def capture(name):
    p=ROOT/'Saved/TorridQA-Borough/Saved/Screenshots'/(name+'.png')
    img=Image.open(p).convert('RGB')
    w,h=img.size
    img=img.crop((0,int(h*.147),w,int(h*.835)))
    img.thumbnail((970,405),Image.Resampling.LANCZOS)
    buf=io.BytesIO()
    img.save(buf,'JPEG',quality=87,optimize=True)
    return 'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode('ascii')

html="""<!DOCTYPE html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Greater Vey · Tram atlas | TORRID</title>
<style>
*{box-sizing:border-box}body{--chalk:#f3e6cb;--gold:#efbb76;--dim:#a6b7b0;margin:auto;max-width:1350px;padding:3vw 4vw;background:#101b1c;color:var(--chalk);font:16px/1.55 system-ui,sans-serif}
h1,h2,p,figure{margin:0}h1,h2{font:normal clamp(34px,5.4vw,80px)/1.16 Georgia,serif}h2{font-size:clamp(28px,3vw,47px);margin:14px 0 5px}
small,figcaption,.eyebrow{font:12px/1.55 monospace;letter-spacing:.13em;text-transform:uppercase;color:var(--gold)}header,.bar,button{display:flex;align-items:center;justify-content:space-between;gap:.7em}
header{border-bottom:1px solid #53625c;padding-bottom:20px}header p{text-align:right;max-width:265px}p{color:var(--dim)}main{display:grid;grid-template-columns:minmax(0,1.53fr) minmax(300px,1fr);gap:4vw;margin:22px 0}
.bar{flex-wrap:wrap;margin-bottom:12px}button,select{font:inherit;color:inherit;background:#192829;border:1px solid #4f625e;padding:8px 13px;cursor:pointer;border-radius:0}button:hover,button[aria-pressed=true]{background:#e8b572;color:#142021}
select{width:100%;margin-top:8px}button:focus-visible,select:focus-visible,g:focus-visible{outline:2px solid #edc484;outline-offset:2px}
#map{background:#111f20;display:block;width:100%;aspect-ratio:1.13;border:1px solid #485853;overflow:hidden}
svg text{font:14px monospace;fill:#bcd2c4}svg .point{cursor:pointer}svg .point:hover circle,svg .point:focus circle{fill:#ffdf91}
#mode{display:flex;gap:5px}#note{font-size:14px;margin-top:9px}#links button{width:100%;border:0;background:none;border-bottom:1px solid #354747;text-align:left;padding:10px 0}
#links button:hover{color:var(--gold)}#links span:last-child,output{white-space:pre;color:var(--gold);font:15px monospace}
figure{margin:20px 0}img{width:100%;display:block;margin-bottom:5px}article{border-top:1px solid #455a57;padding-top:20px;display:grid;grid-template-columns:repeat(3,1fr);gap:26px}
article h2{font-size:25px;margin-bottom:12px}kbd{color:var(--chalk);font:bold .91em monospace;padding:1px 4px;border-bottom:1px solid #907552}footer{margin-top:30px;font-size:13px;color:#9aadab} 
@media(max-width:750px){body{padding:18px}main,article{grid-template-columns:1fr}header p{display:none}aside{display:contents}#pick{grid-row:1}#picture{margin:0}main{gap:12px}}
</style>
<header><div><small>TORRID &nbsp; / &nbsp; Regional tram survey</small><h1>Greater Vey</h1></div><p>Sixteen arrivals across the city and the salt flats. Select a stop to inspect its streets.</p></header>
<main><section><div class="bar"><div id="mode"><button id="region">Region</button><button id="local">Local streets</button></div><span id="scale" class="eyebrow"></span></div>
<svg id="map" viewBox="-300 -265 600 530" aria-label="Tram atlas"></svg><p id="note"></p></section>
<aside><div id="pick"><label class="eyebrow" for="stop">Tram directory · in-game order</label><select id="stop"></select>
<h2 id="title"></h2><output id="coord"></output></div>
<figure id="picture"><img id="photo" alt=""><figcaption id="caption"></figcaption></figure>
<div><small>Closest arrivals · direct distance</small><div id="links"></div></div></aside></main>
<article>
<section><small>01 &nbsp; / &nbsp; Tram</small><h2>Choose a stop</h2><p>Press <kbd>M</kbd> from the Exchange on foot to enter Greater Vey. Outdoors on foot, press <kbd>J</kbd> or <kbd>Tab</kbd>, choose a stop with ↑ or ↓ and press <kbd>E</kbd> to travel. Press <kbd>M</kbd> again to return.</p></section>
<section><small>02 &nbsp; / &nbsp; Road</small><h2>Call a steam cab</h2><p>Stand near an open road and press <kbd>F</kbd>. Drive with <kbd>WASD</kbd> and brake with <kbd>Space</kbd>. Press <kbd>F</kbd> to park before using the tram. The Salt Apron lies on the northern edge, where open salt flats replace city blocks.</p></section>
<section><small>03 &nbsp; / &nbsp; Street</small><h2>Find an entrance</h2><p>Approach the centre of a frontage and use <kbd>E</kbd> when its name appears. Use <kbd>E</kbd> at the lift, choose the floor and confirm. <kbd>PgUp</kbd> and <kbd>PgDn</kbd> jump ten floors. <kbd>C</kbd> returns to the street.</p></section>
</article>
<footer>This offline atlas uses the arrival points in the game. Distances are straight lines between arrivals. Local outlines show blocks before corner rounding. Doorways, buildings, obstacles and underground routes are omitted. No connection to a live save.</footer>
<script>
const stops=DATA_HERE,photos=PIC_HERE,$=id=>document.getElementById(id);
let current=0,local=false;
const num=i=>String(i+1).padStart(2,'0');
$('stop').innerHTML=stops.map((s,i)=>'<option value="'+i+'">'+num(i)+'   '+s.name+'</option>').join('');
function render(){
 const s=stops[current],m=$('map');
 $('local').setAttribute('aria-pressed',local);$('region').setAttribute('aria-pressed',!local);
 $('stop').value=current;$('title').textContent=s.name;
 $('coord').value=(s.n/1000).toFixed(2)+' N   /   '+(s.e/1000).toFixed(2)+' E';
 const p=current===15?2:current===12?1:0;
 $('photo').src=photos[p];$('photo').alt=$('caption').textContent=['Street study · Kettle Mile','Steam cab · Blue Hospital','The Salt Apron · Northern edge'][p];
 const near=stops.map((q,i)=>({i,d:Math.hypot(s.n-q.n,s.e-q.e)})).sort((a,b)=>a.d-b.d).slice(1,4);
 $('links').innerHTML=near.map(q=>'<button data-i="'+q.i+'"><span>'+num(q.i)+' &nbsp; '+stops[q.i].name+'</span><span>'+(q.d/1000).toFixed(2)+' km</span></button>').join('');
 let html='';
 if(local){
   html=s.polys.map(([kind,pts])=>'<polygon fill="'+({salt:'#996943',block:'#344946',park:'#4e735a'})[kind]+'" stroke="'+(kind==='salt'?'#996943':'#86a399')+'" points="'+pts.join(' ')+'"/>').join('');
   html+='<circle r="14" fill="none" stroke="#ffe395" stroke-width="2"/><circle r="5" fill="#fff0c1"/>';
 }else{
   html='<rect x="-189" y="-238" width="378" height="476" fill="#213634" stroke="#698077"/>';
   for(let i=-3;i<=3;i++) html+='<path stroke="#334843" d="M-189 '+70*i+'h378'+(Math.abs(i)<3?'M'+70*i+' -238v476':'')+'"/>';
   // Leader lines keep nearby stops independently selectable.
   const markers=stops.map((q,i)=>{
     const x=q.e*.007,y=-q.n*.007;
     const [dx,dy]=({0:[-21,-14],1:[30,2],2:[-6,32],8:[-21,12],14:[25,-17],15:[-38,18],11:[27,4]})[i]||[0,0];
     return '<g class="point" data-i="'+i+'" tabindex="0" role="button" aria-label="'+q.name+'"><title>'+q.name+'</title><path stroke="#f5cea5" d="M'+x+' '+y+'l'+dx+' '+dy+'"/><circle cx="'+x+'" cy="'+y+'" r="3" fill="#f3d18e"/><circle cx="'+(x+dx)+'" cy="'+(y+dy)+'" r="15" stroke="#f6d7a1" fill="'+(i===current?'#ffd282':'#172323')+'"/><text text-anchor="middle" style="fill:'+(i===current?'#171b19':'#ebdbbd')+'" x="'+(x+dx)+'" y="'+(y+dy+5)+'">'+num(i)+'</text></g>';
   });
   html+=markers.join('');
 }
 const len=local?100:70;
 m.innerHTML=html+'<path d="M248 -191v-40l-6 12m6-12l6 12M-284 223v7h'+len+'v-7" stroke="#ffe3aa" fill="none" stroke-width="2"/><text x="243" y="-169">N</text><text x="-284" y="250">'+(local?'100 m':'10 km')+'</text>';
 $('scale').textContent=local?'600 × 530 m':'54 × 68 km';
 $('note').textContent=local?'The gold ring marks your arrival. Dark gaps are streets. Green indicates parks and ochre marks the salt flats.':'Choose a number on the map or select a name in the directory. Fine lines point to arrivals that are close together.';
}
function choose(i){current=Number(i);render()}
$('stop').onchange=e=>choose(e.target.value);
$('region').onclick=()=>{local=false;render()};$('local').onclick=()=>{local=true;render()};
function hit(e){const item=e.target.closest('[data-i]');if(item)choose(item.dataset.i)}
document.addEventListener('click',hit);
$('map').onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();hit(e)}};
render();
</script></html>"""
if __name__=='__main__':
    text=html.replace('DATA_HERE',json.dumps(data,separators=(',',':'))).replace('PIC_HERE',json.dumps([capture(p) for p in ('Kettle','SteamCab','SaltApron')]))
    assert len(text.encode())<2_000_000
    (ROOT/'Docs/GreaterVey.html').write_text(text,encoding='utf8')
    print(len(text),[(p['name'],round(p['n']),round(p['e'])) for p in data])


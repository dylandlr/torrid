"""The torn-out folding map of Miss Stroud's guide. Draws map.svg (inside a 1420 x 924 sheet, 100 units = 1 inch)."""
import math,random,numpy as np,re
from shapely.geometry import Polygon,LineString,Point,MultiPolygon,box
from shapely.ops import unary_union
from shapely import affinity
from scipy.spatial import Voronoi
from scipy.ndimage import gaussian_filter
random.seed(7);rng=np.random.default_rng(7)
W,H=1420,924
CX,CY,K=905,470,8.9          # centre of the city, units per kilometre
R=45                         # the wall: 6,400 square kilometres
def P(n,e): return (CX+e*K,CY-n*K)
STOPS={'Kettle Mile':(0,0),'Old Chimes':(-12,4),'The Rushes':(-26,16),'Cold Foundry':(-97,51),'Tower Exchange':(-201,104),'High Narrows':(-290,294),'Crane Orchard':(-280,-294),'The Nine Courts':(-111,-91),'Glass Hill':(8,-78),'Toll End':(137,-165),'Westing Yard':(290,-292),'Tern Gardens':(277,30),'Blue Hospital':(288,294),'Kiln Bank':(166,180),'White Steps':(31,28),'The Salt Apron':(294,-1)}
S={k:P(i*.115,j*.089) for k,(i,j) in STOPS.items()}
INK='#2b241d';SEP='#8d7f66';BLUE='#3f7c97';RED='#a33a2c'
def noisefield(seed,s):
    r=np.random.default_rng(seed);a=gaussian_filter(r.normal(size=(400,400)),s,mode='wrap');return a/a.std()
N1,N2=noisefield(1,14),noisefield(2,14)
def warp(p,a=5):
    i,j=int(p[1]/3)%400,int(p[0]/4)%400
    return (p[0]+a*N1[i,j],p[1]+a*N2[i,j])
def path(pts,close=False): return 'M'+'L'.join(f'{x:.1f} {y:.1f}' for x,y in pts)+('Z' if close else '')
def polys(g):
    if g.is_empty: return []
    if g.geom_type=="Polygon": return [g]
    return [q for q in getattr(g,'geoms',[]) if q.geom_type=='Polygon']
def pd(g): return ''.join(path(list(q.exterior.coords)[:-1],True)+''.join(path(list(r.coords)[:-1],True) for r in q.interiors) for q in polys(g))
def smooth(pts,n=14):
    pts=[pts[0]]+pts+[pts[-1]];o=[]
    for a,b,c,d in zip(pts,pts[1:],pts[2:],pts[3:]):
        for t in np.linspace(0,1,n,endpoint=False):
            o.append(tuple(.5*((2*b[k])+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+(-a[k]+3*b[k]-3*c[k]+d[k])*t**3) for k in (0,1)))
    return o+[pts[-1]]
def rough(pts,a=1.2,step=3):
    l=LineString(pts);n=int(l.length/step);o=[]
    v=gaussian_filter(rng.normal(size=n+1),1.6)*a*2
    for i in range(n+1):
        p=l.interpolate(i*step);o.append((p.x+v[i],p.y+v[(i*7)%(n+1)]))
    return o
out=[]
A=out.append
Z=.93;OX,OY=0,30   # the map group is drawn at .93 and moved down
TX,TY=CX-CX*Z+OX,CY-CY*Z+OY
frame=box((26-TX)/Z,(26-TY)/Z,(W-26-TX)/Z,(H-26-TY)/Z)
import json,os
KO=unary_union([box(*b) for b in json.load(open('ko.json'))]) if os.path.exists('ko.json') else Polygon()
boxes=[]
city=Point(CX,CY).buffer(R*K,128)
# ---- sea and harbour. The coast crosses the top of the sheet; the harbour bites through the wall
coast=[(440,60),(500,92),(560,74),(640,86),(720,60),(780,74),(822,84),(838,118),(826,158),(842,206),(836,246),(852,262),(866,240),(868,200),(880,168),(872,128),(886,98),(930,84),(990,78),(1080,86),(1160,60),(1250,72),(1330,54),(1400,66)]
coast=rough(smooth(coast,8),1.1)
flats=Polygon([(-200,-90)]+[(-200,70),(300,70)]+coast+[(1500,66),(1500,-90)]).buffer(0).intersection(frame)
sea=flats   # the old harbour: salt now, kept clear of streets
land=frame.difference(sea)
cityland=city.difference(sea)
# ---- the river that has gone: hills, High Ward, Bell Street, the Exchange, then north through the islands to the harbour
riv=[(470,640),(530,610),(580,560),(640,520),(700,492),(740,440),(790,392),(836,376),(880,372),(916,382),(922,416),(916,440),(936,452),(958,430),(954,388),(930,350),(900,322),(880,296),(858,262)]
riv=rough(smooth(riv,10),.8);river=LineString(riv).buffer(3.6)
canal2=LineString(smooth([(700,492),(730,540),(800,560),(880,540),(912,498),(916,441)],10)).buffer(1.7)   # Hopper's Cut and the rest
canal3=LineString(smooth([(916,498),(990,560),(1100,590),(1190,560),(1296,600)],10)).buffer(1.5)
dry=unary_union([river,canal2,canal3])
# ---- districts
pts=[S[k] for k in S]+[P(4,5.5)]
while len(pts)<150:
    a=rng.uniform(0,2*math.pi);r=R*K*math.sqrt(rng.uniform(0,1.05));q=(CX+r*math.cos(a),CY+r*math.sin(a))
    if min(math.dist(q,p) for p in pts)>31: pts.append(q)
far=[(CX+900*math.cos(t),CY+900*math.sin(t)) for t in np.linspace(0,6.2,16)]
V=Voronoi(np.array(pts+far));dist=[]
for i in range(len(pts)):
    reg=V.regions[V.point_region[i]]
    if -1 in reg or not reg: continue
    ring=[]
    vs=[tuple(V.vertices[k]) for k in reg]
    for a,b in zip(vs,vs[1:]+vs[:1]):
        m=max(2,int(math.dist(a,b)/6))
        ring+= [warp((a[0]+(b[0]-a[0])*t/m,a[1]+(b[1]-a[1])*t/m),3.4) for t in range(m)]
    g=Polygon(ring).buffer(0).intersection(city.buffer(-9)).difference(sea.buffer(5)).difference(dry.buffer(1.3))
    if not g.is_empty: dist.append((i,pts[i],g))
def cut(poly,ang,target):
    """recursive cutting of a district into blocks"""
    res=[];st=[(poly,0)]
    while st:
        g,d=st.pop()
        for q in polys(g):
            if q.area<target*rng.uniform(.8,1.9) or d>12:
                res.append(q);continue
            r=affinity.rotate(q,-ang,origin=(0,0));x0,y0,x1,y1=r.bounds
            t=rng.uniform(.38,.62);j=rng.normal(0,.05)
            if x1-x0>y1-y0:
                x=x0+(x1-x0)*t;l=LineString([(x-j*(y1-y0),y0-9),(x+j*(y1-y0),y1+9)])
            else:
                y=y0+(y1-y0)*t;l=LineString([(x0-9,y-j*(x1-x0)),(x1+9,y+j*(x1-x0))])
            l=affinity.rotate(l,ang,origin=(0,0)).buffer(.62 if d>2 else .95,cap_style=2)
            st.append((q.difference(l),d+1))
    return res
blocks=[];hatch=[];gard=[]
for i,c,g in dist:
    r=math.dist(c,(CX,CY))/(R*K)
    kind='b'
    if i>16 and rng.uniform()<.05+.20*max(0,r-.45): kind='salt'
    if i>16 and .3<r<.95 and rng.uniform()<.07: kind='gard'
    name=list(S)[i] if i<16 else ''
    if name in('Tern Gardens','Crane Orchard'): kind='gard'
    if name=='The Salt Apron': kind='salt'
    g=g.buffer(-1.15)
    if kind!='b': g=g.difference(KO)
    if kind=='b':
        ang=math.degrees(math.atan2(c[1]-CY,c[0]-CX))+rng.normal(0,14)
        blocks+=cut(g,ang,15+34*r*r+(rng.uniform(0,14)))
    elif kind=='gard': gard.append(g)
    else: hatch.append((g,i))
bl=[q for b in blocks if b.area>2.2 for q in polys(b.difference(KO)) if q.area>2.2]
print(len(bl),'blocks',len(gard),'gardens',len(hatch),'salt')
# paper colour under everything outside the sea
edge=rough(smooth([(300,-8),(480,6),(560,-6),(640,10),(730,0),(800,14),(842,34),(880,10),(960,18),(1040,2),(1130,16),(1230,4),(1330,20),(1500,2)],10),1.6)
openw=Polygon([(-200,-90),(-200,-8)]+edge+[(1500,-90)]).buffer(0)
chan=[LineString(smooth(c,10)).buffer(w) for c,w in [([(842,10),(836,60),(848,110),(836,160),(846,205),(846,240)],6.5),([(846,205),(862,180),(858,140),(872,100),(866,60),(880,8)],2.6),([(836,160),(828,120),(808,84),(790,50),(778,6)],2.4),([(872,100),(920,66),(990,58),(1040,30),(1046,4)],2.2),([(990,58),(1070,70),(1160,44),(1190,8)],1.7),([(808,84),(730,46),(640,34),(620,6)],1.8)]]
water=unary_union([openw]+chan).intersection(flats)
A(f'<g id="tint"><path d="{pd(flats)}" fill="#efe8d0"/><path d="{pd(water)}" fill="#a9c6cb" opacity=".72"/>')
A(f'<path d="{pd(cityland)}" fill="#e9dfbf" opacity=".75"/>')
tones={0:'#cfc09b',1:'#c4b28b',2:'#d8cba9',3:'#bda97f'}
g4={0:[],1:[],2:[],3:[]}
for b in bl: g4[int(rng.choice(4,p=[.4,.3,.2,.1]))].append(pd(b))
for t,v in g4.items(): A(f'<path d="{"".join(v)}" fill="{tones[t]}"/>')
for g in gard: A(f'<path d="{pd(g)}" fill="#b9bd97" opacity=".8"/>')
A('</g><g id="line" fill="none" stroke="'+INK+'">')
# shaded sides of every block: heavier to the south east
thin='';fat=''
for b in bl:
    thin+=pd(b);c=list(b.exterior.coords)
    ccw=b.exterior.is_ccw
    for p,q in zip(c,c[1:]):
        dx,dy=q[0]-p[0],q[1]-p[1]
        nx,ny=(dy,-dx) if ccw else (-dy,dx)
        if nx*.75+ny>0.2*math.hypot(dx,dy): fat+=path([p,q])
A(f'<path d="{thin}" stroke-width=".34"/><path d="{fat}" stroke-width=".95" stroke-linecap="round"/>')
# gardens: dead trees in rows; salt: dots
t=''
for g in [q for q in gard if not q.is_empty]:
    x0,y0,x1,y1=g.bounds
    for a in np.arange(x0,x1,4.4):
        for b in np.arange(y0,y1,4.4):
            q=(a+rng.normal(0,.35),b+rng.normal(0,.35))
            if g.contains(Point(q)): t+=f'M{q[0]:.1f} {q[1]+1.2:.1f}l-1.1-1.7m1.1 1.7v-2.3m0 2.3l1.1-1.7'
    t+=pd(g)
A(f'<path d="{t}" stroke-width=".42"/>')
t=''
for g,i in [q for q in hatch if not q[0].is_empty]:
    x0,y0,x1,y1=g.bounds
    for _ in range(int((x1-x0)*(y1-y0)/9)):
        q=(rng.uniform(x0,x1),rng.uniform(y0,y1))
        if g.contains(Point(q)): t+=f'M{q[0]:.1f} {q[1]:.1f}h.1'
A(f'<path d="{t}" stroke-width=".8" stroke-linecap="round"/>')
# dry river: two banks and a broken line of the old current
A(f'<path d="{pd(dry.intersection(land))}" fill="#ece5cd" stroke-width=".7"/>')
A(f'<path d="{path(riv)}" stroke-width=".55" stroke-dasharray="5 3.5"/>')
# the wall
wl=city.exterior.difference(sea.buffer(2))
def ld(g): return ''.join(path(list(l.coords)) for l in (g.geoms if hasattr(g,'geoms') else [g]))
A(f'<path d="{ld(wl)}" stroke-width="5.4"/><path d="{ld(wl)}" stroke="#e3e0c8" stroke-width="2.7"/><path d="{ld(wl)}" stroke-width="1.1"/>')
t=''
for a in np.arange(0,360,3):
    x,y=CX+R*K*math.cos(math.radians(a)),CY+R*K*math.sin(math.radians(a))
    if sea.buffer(6).contains(Point(x,y)): continue
    t+=pd(affinity.rotate(box(x-2.6,y-2.6,x+2.6,y+2.6),a))
A(f'<path d="{t}" fill="{INK}" stroke="none"/>')
A(f'<path d="{ld(city.buffer(-7).exterior.difference(sea.buffer(6)))}" stroke-width=".5"/>')
# hachured hills west and south west (the Sarn hills, where the springs were)
def hill(cx,cy,rx,ry,n=70,rot=0):
    t=''
    for ring,f in ((1,.72),(.66,.3)):
        for k in range(int(n*ring)):
            a=2*math.pi*k/(n*ring)+rng.normal(0,.02);w=1+.10*math.sin(3*a+cx)+.07*math.sin(5*a+cy)
            r1,r2=ring*w,f*w+rng.normal(0,.02)
            p,q=[(cx+rx*r*math.cos(a+rot),cy+ry*r*math.sin(a+rot)) for r in (r1,r2)]
            if Point(p).within(land) and not city.buffer(9).contains(Point(p)) and frame.buffer(-3).contains(Point(p)): t+=(path([p,q]),)[0]
    return t
t=''
for h in [(446,700,30,46),(490,770,42,34),(424,790,28,30)]: t+=hill(*h)
A(f'<path d="{t}" stroke-width=".55"/>')
# land outside: the salt, dotted; the ridge the Stacker made
A('</g><g id="blue" fill="none" stroke="'+BLUE+'">')
for d,w in [(0,1.3),(2.2,.7),(4.8,.55),(8,.48),(12,.42),(17,.38),(23,.34),(30,.3)]:
    g=openw.intersection(frame).union(unary_union(chan)).intersection(flats) if not d else openw.buffer(-d).intersection(frame)
    for q in polys(g): A(f'<path d="{ld(q.exterior.intersection(frame.buffer(-1.5)))}" stroke-width="{w}"/>')
A('</g>')
# deep brine in the harbour
A(f'<g id="deep">')
db=LineString(smooth([(846,238),(846,205),(836,160),(848,110),(836,60),(842,10),(850,-40)],10)).buffer(3.1)
t=''
for _ in range(5200):
    q=(rng.uniform(300,1480),rng.uniform(-40,265))
    if flats.buffer(-1.5).contains(Point(q)) and not water.buffer(1.5).contains(Point(q)): t+=f'M{q[0]:.1f} {q[1]:.1f}h.1'
A(f'<path d="{t}" stroke="{INK}" stroke-width=".7" stroke-linecap="round"/><path d="{ld(LineString(coast).intersection(frame))}" fill="none" stroke="{INK}" stroke-width=".8" stroke-dasharray="6 2.5"/>')
A(f'<path d="{pd(db)}" fill="#1c2a30"/></g>')
out_map='\n'.join(out);out.clear()
# ---- ridge
ridge=[(985,95),(1010,102),(1035,99),(1062,104)]
t=''
for x in np.arange(975,1055,2.1): 
    y=99+2*math.sin(x/9);y-=34;t+=f'M{x:.1f} {y-3.5+rng.normal(0,.7):.1f}l{rng.normal(0,.4):.1f} 7.5'
A(f'<path d="{t}" stroke="{INK}" stroke-width=".7" fill="none"/>')
out_ridge='\n'.join(out);out.clear()
# ---- trams (red). Night car order is the book's; the outer line is a loop
IS={'Freight Cut':(941,404),'Velvet Quay':(913,366),'City Hall':(891,343),'The Aquarium':(904,314),'Saffron Market':(882,286),'Net Wharf':(846,278)}
BELL=(918,424)
def tram(names,w=2.0):
    p=[]
    for n in names: p.append(n if isinstance(n,tuple) else S.get(n) or IS.get(n))
    l=smooth(p,12);return f'<path d="{path(l)}" stroke="#ebe3c8" stroke-width="{w+2.2}" fill="none"/><path d="{path(l)}" stroke="{RED}" stroke-width="{w}" fill="none" stroke-linejoin="round"/>'
A(tram(['Old Chimes',(880,488),'Glass Hill',(862,482),'Kettle Mile',(934,520),'Cold Foundry',(962,520),(944,452),BELL,'Freight Cut','Velvet Quay','City Hall','The Aquarium','Saffron Market','Net Wharf']))
A(tram(['Net Wharf',(818,268),(826,200),'The Salt Apron','Tern Gardens',(1010,196),(1080,220),'Blue Hospital',(1190,250),(1110,280),'Kiln Bank',(1090,380),(1130,470),(1150,600),'High Narrows',(1080,730),'Tower Exchange',(960,680),'Cold Foundry'],1.6))
A(tram(['Net Wharf',(800,250),(740,190),'Westing Yard',(630,230),'Toll End',(690,370),(620,480),(620,640),'Crane Orchard',(720,700),'The Nine Courts',(850,590),'Old Chimes'],1.6))
A(tram(['Kettle Mile','White Steps',BELL],1.6)+tram(['Old Chimes','The Rushes',(975,560),(1090,560),(1296,522)],1.3))
for k,(x,y) in list(S.items())+list(IS.items()):
    r=2.9 if k in S else 2.3
    A(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#efe9d2" stroke="{RED}" stroke-width="1.5"/>')
x,y=BELL
A(f'<g transform="translate({x},{y})" stroke="{INK}" stroke-width=".8" fill="#efe9d2"><path d="M-3.6 6V-9L0-14L3.6-9V6Z"/><circle cy="-6" r="2.2"/><path d="M0-6V-7.6M0-6H1.2" stroke-width=".6"/></g>')
out_tram='\n'.join(out);out.clear()
# ---- lettering
def lab(x,y,t,sz=9,cls='cap',anc='middle',rot=0,hal=2.6,sp=None,fill=INK,lead=None):
    wd=len(t)*sz*(.79 if t.isupper() else .5);x0=x-(wd/2 if anc=='middle' else wd if anc=='end' else 0)
    if not rot: boxes.append((x0-3,y-sz*.86-1,x0+wd+3,y+sz*.16+2))
    s=f' transform="rotate({rot} {x} {y})"' if rot else ''
    o=''
    if lead: o+=f'<path d="M{lead[0]} {lead[1]}L{lead[2]} {lead[3]}" stroke="#e9dfbf" stroke-width="2.6"/><path d="M{lead[0]} {lead[1]}L{lead[2]} {lead[3]}" stroke="{INK}" stroke-width=".6"/>'
    A(o+f'<text x="{x}" y="{y}" class="{cls}" font-size="{sz}" text-anchor="{anc}"{s} fill="{fill}"'+(f' letter-spacing="{sp}"' if sp else '')+f' stroke="#ebe3c8" stroke-width="{hal}" paint-order="stroke" stroke-linejoin="round">{t}</text>')
def st(k,dx,dy,anc='middle',t=None,sz=10.2,lead=False):
    x,y=S[k];x+=dx;y+=dy
    ld_=None
    if lead: ld_=(S[k][0]+(3 if dx>0 else -3),S[k][1]+(2 if dy>0 else -2),x-(2 if anc=='start' else -2 if anc=='end' else 0),y-(3 if anc!='middle' else (9 if dy>0 else -2)))
    lab(x,y,(t or k).upper(),sz,'cap',anc,lead=ld_,sp='.06em')
st('Kettle Mile',-60,-34,'end',lead=True);st('Old Chimes',-60,44,'end',lead=True);st('The Rushes',34,30,'start',lead=True)
st('White Steps',56,24,'start',lead=True);st('Glass Hill',-9,4,'end')
st('Cold Foundry',10,12,'start');lab(S['Cold Foundry'][0]+10,S['Cold Foundry'][1]+23,'(shut)',10.5,'it','start')
st('Tower Exchange',10,14,'start');st('High Narrows',-9,4,'end');st('Crane Orchard',12,4,'start');st('The Nine Courts',-9,14,'end')
st('Toll End',-9,-6,'end');st('Westing Yard',26,20);st('Tern Gardens',12,13,'start');st('Blue Hospital',-14,20);st('Kiln Bank',10,4,'start')
st('The Salt Apron',12,-11,'start');lab(S['The Salt Apron'][0]+13,S['The Salt Apron'][1]+.5,'our water',10.5,'it','start')
def il(k,x,y,anc):
    a=IS[k];lab(x,y,k.upper(),9.6,'cap',anc,sp='.05em',lead=(a[0]+(3 if anc=='start' else -3),a[1],x+(-2 if anc=='start' else 2),y-3))
il('Net Wharf',796,300,'end');il('Saffron Market',936,270,'start');il('The Aquarium',952,302,'start');il('City Hall',836,336,'end');il('Velvet Quay',852,366,'end');il('Freight Cut',990,368,'start')
lab(1004,406,'BELL STREET',11.4,'capb','start',sp='.05em',lead=(925,418,1002,402));lab(1004,418,'and the great clock',10.5,'it','start')
lab(1286,506,'Lampwick St.',10.5,'it','end')
lab(1262,-3,'THE SEA',17,'cap',sp='.34em',fill='#2f6680',hal=0)
lab(904,232,'TEN RINGS',9.6,'cap','start',sp='.05em',lead=(849,240,902,230));boxes.pop();lab(904,232,'TEN RINGS',9.6,'cap','start',sp='.05em',lead=None)
lab(790,136,'Black water',10.5,'it','end',fill='#1c2a30',lead=(840,132,792,133))
lab(1062,54,'The salt heap',10.5,'it','start',lead=None)
lab(640,58,'Salt, where the sea was',10.5,'it')
lab(690,478,'THE RIVER, gone',11,'it',rot=-18,sp='.06em')
lab(728,558,'Hopper’s Cut, dry',10.5,'it','end')
lab(414,654,'TO THE SARN HILLS',10.6,'cap',anc='start',sp='.1em')
json.dump(boxes,open('ko.json','w'))
# wall lettering along a circle
def arc(t,a0,a1,sz,r,idn,flip=False):
    a,b=[math.radians(q) for q in (a0,a1)]
    p=lambda q:(CX+r*math.cos(q),CY+r*math.sin(q))
    A(f'<path id="{idn}" d="M{p(a)[0]:.1f} {p(a)[1]:.1f}A{r} {r} 0 0 {0 if flip else 1} {p(b)[0]:.1f} {p(b)[1]:.1f}" fill="none"/><text class="cap" font-size="{sz}" letter-spacing=".32em" fill="{INK}"><textPath href="#{idn}" startOffset="50%" text-anchor="middle">{t}</textPath></text>')
arc('THE CITY WALL',62,18,12.5,R*K+17,'w1',True)
out_lab='\n'.join(out);out.clear()
def panel(x,y,w,h,title,inner):
    return f'<g transform="translate({x},{y})"><rect width="{w}" height="{h}" fill="#e6dfc6"/>{inner}<rect width="{w}" height="{h}" fill="none" stroke="{INK}" stroke-width="2.2"/><rect x="4" y="4" width="{w-8}" height="{h-8}" fill="none" stroke="{INK}" stroke-width=".6"/>{title}</g>'
exec(open('panels.py').read())
frame_=f'<rect x="26" y="26" width="{W-52}" height="{H-52}" fill="none" stroke="{INK}" stroke-width="2.4"/><rect x="31" y="31" width="{W-62}" height="{H-62}" fill="none" stroke="{INK}" stroke-width=".7"/>'
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><defs><clipPath id="fr"><rect x="31" y="31" width="{W-62}" height="{H-62}"/></clipPath></defs><g clip-path="url(#fr)"><g transform="translate({TX},{TY}) scale({Z})">{out_map}{out_ridge}{out_tram}<g>{out_lab}</g></g></g>{frame_}{PANELS}</svg>'
open('map.svg','w').write(svg);print(len(svg)//1000,'kB')

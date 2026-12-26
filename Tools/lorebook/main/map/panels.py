# two enlargements for the walk, the title and the key. Runs inside mkmap.py
def T(x,y,t,sz=10,c='cap',a='middle',sp='.05em',f=INK,rot=0,hal=2.2):
    r=f' transform="rotate({rot} {x} {y})"' if rot else ''
    return f'<text x="{x}" y="{y}" class="{c}" font-size="{sz}" text-anchor="{a}" letter-spacing="{sp}" fill="{f}" stroke="#e9e2ca" stroke-width="{hal}" paint-order="stroke" stroke-linejoin="round"{r}>{t}</text>'
KB=[]
def bk(g,ang,tar):
    o=[];hole=unary_union([box(*z) for z in KB]) if KB else Polygon()
    for b in [z for c0 in cut(g,ang,tar) for z in polys(c0.difference(hole))]:
        if b.area<tar*.1: continue
        th=pd(b);c=list(b.exterior.coords);f=''
        for p,q in zip(c,c[1:]):
            dx,dy=q[0]-p[0],q[1]-p[1];nx,ny=(dy,-dx) if b.exterior.is_ccw else (-dy,dx)
            if nx*.75+ny>.2*math.hypot(dx,dy): f+=path([p,q])
        # engraver's hatching on some roofs
        h=''
        if rng.uniform()<.42:
            x0,y0,x1,y1=b.bounds
            for k in np.arange(x0-(y1-y0),x1,2.1):
                i=LineString([(k,y1),(k+(y1-y0),y0)]).intersection(b)
                if i.geom_type=='LineString' and not i.is_empty: h+=path(list(i.coords))
        o.append(f'<path d="{th}" fill="{rng.choice(["#cfc09b","#c4b28b","#d8cba9"])}" stroke="{INK}" stroke-width=".4"/><path d="{h}" stroke="{INK}" stroke-width=".28"/><path d="{f}" stroke="{INK}" stroke-width="1.15" stroke-linecap="round"/>')
    return ''.join(o)
def hour(x,y,t): return f'<g transform="translate({x},{y})"><circle r="9.6" fill="{RED}"/><text y="2.9" text-anchor="middle" class="capb" font-size="8.2" fill="#f2ecd6">{t}</text></g>'
# ---------- morning: the harbour islands. x is east
w,h=372,392
wat=box(0,0,w,h)
isl={'net':[(26,60),(150,52),(158,128),(140,140),(24,132)],'saf':[(204,46),(336,58),(340,128),(214,138),(200,110)],
     'cit':[(22,164),(146,170),(154,236),(136,246),(28,240)],'aqu':[(208,170),(338,160),(346,232),(224,246),(204,226)],
     'vel':[(30,272),(140,278),(158,344),(30,350)],'fre':[(206,278),(344,266),(350,342),(214,352)]}
isl={k:Polygon(rough(v+[v[0]],.7,4)).buffer(0) for k,v in isl.items()}
allI=unary_union(list(isl.values()))
channel=wat.difference(allI)
tide=channel.intersection(box(0,0,w,150))
q=f'<path d="{pd(tide)}" fill="#a9c6cb" opacity=".7"/><path d="{pd(channel.intersection(box(0,146,w,h)))}" fill="#ece5cd"/>'
for d,sw in [(0,1),(2.4,.6),(5.2,.5),(8.6,.42),(12.6,.36)]:
    e=allI.buffer(d).exterior if allI.buffer(d).geom_type=='Polygon' else MultiPolygon(polys(allI.buffer(d))).boundary
    q+=f'<path d="{ld(e.intersection(box(5,5,w-5,150)))}" stroke="{BLUE}" stroke-width="{sw}" fill="none"/>'
t=''
for _ in range(1500):
    p=(rng.uniform(5,w-5),rng.uniform(150,h-6))
    if channel.buffer(-2).contains(Point(p)): t+=f'M{p[0]:.1f} {p[1]:.1f}h.1'
q+=f'<path d="{t}" stroke="{INK}" stroke-width=".75" stroke-linecap="round"/>'
q+=f'<path d="{pd(allI)}" fill="#e9dfbf" stroke="{INK}" stroke-width="1.3"/>'
KB+=[(26,68,138,84),(54,103,122,115),(204,67,340,81.5),(196,175,312,189),(56,176,140,191),(40,285,148,299),(212,285,326,299),(262,337,318,350)]
cord=LineString([(24,98),(156,92)]).buffer(3.4);
for k,g in isl.items():
    gg=g.buffer(-4)
    if k=='net': gg=gg.difference(cord)
    q+=bk(gg,{'net':-3,'saf':4,'cit':2,'aqu':-5,'vel':3,'fre':-4}[k],150)
# bridges
for y0,(xa,ya),(xb,yb) in [('n',(150,86),(206,88)),('m',(146,206),(212,204)),('s',(146,312),(212,314))]:
    l=LineString([(xa,ya),(xb,yb)])
    q+=f'<path d="{pd(l.buffer(4.5,cap_style=2))}" fill="#efe9d2" stroke="{INK}" stroke-width=".9"/>'+''.join(f'<path d="M{xa+f*(xb-xa):.1f} {ya-4.5}v9" stroke="{INK}" stroke-width=".5"/>' for f in np.linspace(.1,.9,8))
# causeways down each side for the walk and tram
for a,b in [((88,132),(88,168)),((276,130),(276,168)),((90,240),(90,276)),((276,238),(276,274))]:
    q+=f'<path d="{pd(LineString([a,b]).buffer(3.4,cap_style=2))}" fill="#efe9d2" stroke="{INK}" stroke-width=".8"/>'
# the walk, dotted red
walk=[(40,97),(148,92),(178,87),(214,88),(276,92),(276,204),(212,204),(146,206),(90,206),(90,312),(146,312),(212,314),(276,314)]
q+=f'<path d="{path(walk)}" fill="none" stroke="#efe9d2" stroke-width="4"/><path d="{path(walk)}" fill="none" stroke="{RED}" stroke-width="2" stroke-dasharray="4 3"/>'
# crane at quay twelve, aquarium dome, chapel, theatres (tiny engravings)
q+=f'<g stroke="{INK}" fill="#efe9d2" stroke-width=".9"><path d="M318 338V296L346 286M318 304L336 290M346 286V304" fill="none" stroke-width="1.6"/><path d="M288 222v-10a14 14 0 0 1 28 0v10z"/><path d="M302 198v24M293 200c-2 6-2 14-2 22M311 200c2 6 2 14 2 22" fill="none" stroke-width=".5"/><path d="M34 236v-16l8-8 8 8v16zM42 212v-9M39 206h6M50 236v-11h20v11z"/><path d="M44 346v-18h34v18zM44 328l17-9 17 9z"/></g>'
q+=T(82,80,'NET WHARF',12.5,'capb')+T(88,112,'Cordage St.',9.6,'it',hal=2.4)+T(276,78,'SAFFRON MARKET',11.4,'capb')+T(254,186,'THE AQUARIUM',11.4,'capb')+T(98,188,'CITY HALL',12,'capb')+T(94,296,'VELVET QUAY',11.6,'capb')+T(268,296,'FREIGHT CUT',11.6,'capb')
q+=T(290,352-6,'Quay Twelve',9,'it','middle')
q+=hour(38,90,'7')+hour(296,104,'8')+hour(290,204,'9')+hour(74,206,'10')+hour(90,326,'11')
q+=T(181,37,'tide in twice a day',10,'it','middle','.02em','#2f6680',hal=0)+T(262,259,'dry',9.4,'it','middle','.1em')
q+=T(w/2,h-14,'To Ten Rings, 12, and the Hanging Court, 1',10,'it','middle','.02em')
tit=f'<rect x="60" y="-9" width="{w-120}" height="32" fill="#e3e0c8" stroke="{INK}" stroke-width="1.4"/>'+T(w/2,12,'THE MORNING',14.5,'capb',sp='.2em',hal=0)
M=panel(46,54,w,h,tit,q)
KB.clear();KB+=[(40,56,140,73),(36,136,145,153),(38,209,142,226),(220,136,346,153),(228,209,340,226),(230,56,340,73)]
# ---------- afternoon
w,h=372,316
q=f'<rect width="{w}" height="{h}" fill="#e9dfbf"/>'
bell=(176,196)
rows=[(30,102,'HIGH WARD','LOW GARDENS'),(112,180,'BRASSWORKS','DYERS’ CLOSE'),(190,248,'PILOTS’ ROW','SALT COURT')]
for a,b,l,r in rows:
    q+=bk(box(8,a,172,b),0,120)
    if r=='LOW GARDENS':
        t=''
        for x in np.arange(206,w-10,7.4):
            for y in np.arange(a+3,b-2,7.4):
                x_,y_=x+rng.normal(0,.4),y+rng.normal(0,.4);t+='' if (230<x_<340 and 54<y_<75) else f'M{x_:.1f} {y_+2:.1f}l-1.9-3m1.9 3v-4m0 4l1.9-3'
        q+=f'<rect x="200" y="{a}" width="{w-208}" height="{b-a}" fill="#b9bd97" opacity=".75"/><rect x="200" y="{a}" width="{w-208}" height="{b-a}" fill="none" stroke="{INK}" stroke-width=".8"/><path d="{t}" stroke="{INK}" stroke-width=".55" fill="none"/>'
    else: q+=bk(box(200,a,w-8,b),0,120)
q+=f'<path d="M186 246V30" stroke="{RED}" stroke-width="2" stroke-dasharray="4 3"/>'
# the clock and the Exchange
q+=f'<g stroke="{INK}" fill="#efe9d2"><path d="M177 34V10h18V34z" stroke-width="1.2"/><circle cx="186" cy="20" r="5.4" stroke-width="1"/><path d="M186 20v-3.8M186 20h2.8" stroke-width=".9"/></g>'
cx,cy=186,272
q+=f'<g stroke="{INK}" fill="#efe9d2"><circle cx="{cx}" cy="{cy}" r="19" stroke-width="1.5"/><circle cx="{cx}" cy="{cy}" r="14" stroke-width=".6"/>'+''.join(f'<path d="M{cx} {cy}L{cx+14*math.sin(a+.2):.1f} {cy-14*math.cos(a+.2):.1f}L{cx+(14)*math.sin(a):.1f} {cy-14*math.cos(a):.1f}Z" fill="{INK}" stroke="none"/>' for a in np.linspace(0,2*math.pi,9)[:-1])+'</g>'
for (y,l) in [(107,'Hospital Reach'),(185,'Shuttle Row'),(253,'Fare Street')]:
    q+=T(12,y+3,l,9.4,'it','start','.02em')
for a,b,l,r in rows: q+=T(90,(a+b)/2+4,l,12,'capb')+T(284,(a+b)/2+4,r,12,'capb')
q+=T(214,270,'THE EXCHANGE',12,'capb','start')+T(214,283,'turn round',10,'it','start','.02em')+T(204,22,'The great clock',9.6,'it','start','.02em')
q+=hour(150,43,'4')+hour(186,147,'4.45')+hour(186,219,'5.20')+hour(158,275,'6')
tit=f'<rect x="60" y="{h-14}" width="{w-120}" height="30" fill="#e3e0c8" stroke="{INK}" stroke-width="1.4"/>'+T(w/2,h+6,'THE AFTERNOON',14.5,'capb',sp='.2em',hal=0)
N=panel(46,566,w,h,tit,q)
# ---------- title cartouche in the strip between the panels, and the key bottom right
ttl=f'<g transform="translate(232,517)">'+T(0,-14,'VEY',46,'ttl',sp='.16em',hal=0)+T(0,8,'WITHIN THE WALL',12.5,'cap',sp='.24em',hal=0)+T(0,26,'for Miss Stroud’s “Vey in a Day”, ninth edition',10.6,'it',sp='.02em',hal=0)+T(0,42,'with the trams of the Steam Office',10.6,'it',sp='.02em',hal=0)+'</g>'
kx,ky=1210,776
key=f'<g transform="translate({kx},{ky})"><rect width="172" height="110" fill="#e6dfc6" stroke="{INK}" stroke-width="1.4"/><rect x="3" y="3" width="166" height="104" fill="none" stroke="{INK}" stroke-width=".5"/>'
key+=f'<path d="M12 20h26" stroke="{RED}" stroke-width="2.2"/><circle cx="25" cy="20" r="2.9" fill="#efe9d2" stroke="{RED}" stroke-width="1.5"/>'+T(46,23.5,'Trams and stops',10,'it','start','.01em',hal=0)
key+=f'<path d="M12 36h26" stroke="{RED}" stroke-width="2" stroke-dasharray="4 3"/>'+T(46,39.5,'Your walk, by the hour',10,'it','start','.01em',hal=0)
key+=f'<path d="M12 49.5h26M12 54.5h26" stroke="{INK}" stroke-width=".7"/><path d="M12 52h26" stroke="{INK}" stroke-width=".5" stroke-dasharray="4 3"/>'+T(46,55.5,'River and canals, dry',10,'it','start','.01em',hal=0)
s=10*K
key+=f'<path d="M{86-s/2} 82h{s/2}" stroke="{INK}" stroke-width="3.4"/><path d="M86 82h{s/2}" stroke="{INK}" stroke-width="3.4"/><path d="M86 82h{s/2-1}" stroke="#e6dfc6" stroke-width="1.8"/>'+T(86-s/2,76,'0',9.4,'cap',hal=0)+T(86,76,'5',9.4,'cap',hal=0)+T(86+s/2,76,'10',9.4,'cap',hal=0)+T(86,99,'kilometres, large map only',9.6,'it',sp='.01em',hal=0)+'</g>'
# north
nn=f'<g transform="translate(1356,150)" stroke="{INK}"><path d="M0 34V-30" stroke-width="1"/><path d="M0-34L6-12L0-17L-6-12Z" fill="{INK}"/><circle r="7" fill="#e3e0c8" stroke-width="1"/><path d="M-13 0H13" stroke-width="1"/></g>'+T(1356,110,'N',14,'capb',hal=0)
PANELS=M+N+ttl+key+nn

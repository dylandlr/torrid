"""Office of Levels, section through Bell Street. Ruled ink and the old engineers' washes: cut brick red, water blue, iron grey, timber yellow, earth sepia."""
import math,random
from shapely.geometry import Polygon,LineString,box,Point
from shapely.ops import unary_union
random.seed(5);R=random.uniform
W,H=1500,1000;GY=432;F=38
INK='#241d18';BR='#d98f7c';WA='#a9cdd3';IR='#b4bdbd';TI='#e0c079';EA='#d3c3a2';PA='#efe9da';GL='#f3d489';HI='#d3a873'
back=[];wash=[];line_=[];top=[];txt=[]
def d(p,c=False): return 'M'+'L'.join(f'{x:.1f} {y:.1f}' for x,y in p)+('Z' if c else '')
def ln(L,p,w=.7,c=INK,ex=''): L.append(f'<path d="{d(p)}" fill="none" stroke="{c}" stroke-width="{w}" {ex}/>')
def pg(L,p,f='none',w=.9,s=INK,ex=''): L.append(f'<path d="{d(p,True)}" fill="{f}" stroke="{s}" stroke-width="{w}" {ex}/>')
def rc(L,x,y,w,h,f='none',sw=.9,s=INK,ex=''): L.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{f}" stroke="{s}" stroke-width="{sw}" {ex}/>')
def el(L,x,y,a,b,f='none',w=.8,s=INK): L.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{a}" ry="{b}" fill="{f}" stroke="{s}" stroke-width="{w}"/>')
def hatch(L,poly,ang=45,gap=2.6,w=.4,c=INK,j=0):
    if not isinstance(poly,(list,tuple)): g=poly
    else: g=Polygon(poly)
    x0,y0,x1,y1=g.bounds;cx,cy=(x0+x1)/2,(y0+y1)/2;D=math.hypot(x1-x0,y1-y0)/2+2;a=math.radians(ang);s=''
    k=-D
    while k<D:
        px,py=cx-k*math.sin(a),cy+k*math.cos(a)
        i=LineString([(px-D*math.cos(a),py-D*math.sin(a)),(px+D*math.cos(a),py+D*math.sin(a))]).intersection(g)
        for q in (i.geoms if hasattr(i,'geoms') else [i]):
            if q.geom_type=='LineString' and not q.is_empty: s+=d(list(q.coords))
        k+=gap+(R(-j,j) if j else 0)
    L.append(f'<path d="{s}" fill="none" stroke="{c}" stroke-width="{w}"/>')
def man(L,x,y,h=17,c=INK,step=0,face=1,coat=None,arm=None,hat=False):
    k=h/18;X=lambda v:x+v*k*face;Y=lambda v:y-v*k
    lean=1.2 if step else 0
    b=[(X(-1.7+lean),Y(14)),(X(1.5+lean),Y(14)),(X(2.3+lean*.6),Y(11)),(X(2.3),Y(6)),(X(-2.4),Y(6)),(X(-2.3+lean*.5),Y(11))]
    L.append(f'<path d="{d(b,True)}" fill="{coat or c}"/><ellipse cx="{X(.2+lean*1.3):.1f}" cy="{Y(16.2):.1f}" rx="{1.65*k:.2f}" ry="{1.95*k:.2f}" fill="{c}"/>')
    if hat: L.append(f'<path d="M{X(-2.4)} {Y(17.2)}H{X(2.8)}" stroke="{c}" stroke-width="{1*k}"/>')
    legs=f'M{X(-1):.1f} {Y(6.3):.1f}L{X(-1.5):.1f} {Y(0):.1f}M{X(1):.1f} {Y(6.3):.1f}L{X(3.2):.1f} {Y(4.6):.1f}L{X(2.4):.1f} {Y(1.4):.1f}' if step else f'M{X(-1):.1f} {Y(6.3):.1f}L{X(-1.3):.1f} {Y(0):.1f}M{X(1.1):.1f} {Y(6.3):.1f}L{X(1.5):.1f} {Y(0):.1f}'
    ar=arm or ((4.3,11.2) if step else (2.9,7.6))
    L.append(f'<path d="{legs}M{X(1.4+lean):.1f} {Y(13.3):.1f}L{X(ar[0]):.1f} {Y(ar[1]):.1f}" fill="none" stroke="{c}" stroke-width="{1.35*k:.2f}" stroke-linecap="round" stroke-linejoin="round"/>')
# ---------------------------------------------------------------- street side
def bricks(L,x,y,w,h,f=.35):
    s=''
    for k in range(int(h/2.6)):
        yy=y+k*2.6;s+=f'M{x:.1f} {yy:.1f}h{w:.1f}'
    L.append(f'<path d="{s}" stroke="{INK}" stroke-width=".22" fill="none"/>')
def house(L,x,w,h,base,tone,door=None,lit=.0,st=.9):
    y=base-h;rc(L,x,y,w,h,tone,st);
    # roof, party wall and chimneys
    pg(L,[(x-1.5,y),(x+w/2,y-w*.36),(x+w+1.5,y)],'#c3b7a2',st);hatch(L,[(x+w/2,y-w*.36),(x+w+1.5,y),(x+w/2,y)],64,1.7,.38);hatch(L,[(x-1.5,y),(x+w/2,y-w*.36),(x+w/2,y)],-64,3.2,.3)
    rc(L,x+w-11,y-w*.36-6,8,w*.30+4,BR if tone==BR else '#d8c8ab',st);hatch(L,box(x+w-7,y-w*.36-6,x+w-3,y-3),90,1.1,.35)
    for q in(0,3): rc(L,x+w-10.2+q*1.1,y-w*.36-11,2.4,5,'#d8c8ab',.6)
    hatch(L,box(x+w-6,y,x+w,base),90,1.25,.33);bricks(L,x,y,w-6,h)
    ln(L,[(x-1.5,y),(x+w+1.5,y)],1.6)
    n=3 if w>48 else 2;fl=int((h-8)/22)
    for r in range(fl):
        yy=y+8+r*22
        if door and yy>base-60: break
        if not door and yy>base-24: break
        for k in range(n):
            ww=7.4;xx=x+(k+.5)*(w-4)/n-ww/2+1
            rc(L,xx,yy,ww,12.5,GL if R(0,1)<lit else '#4a4440',.7);ln(L,[(xx+ww/2,yy),(xx+ww/2,yy+12.5)],.5,PA);ln(L,[(xx,yy+6.2),(xx+ww,yy+6.2)],.6,PA)
            rc(L,xx-1.2,yy+12.5,ww+2.4,1.6,PA,.5);ln(L,[(xx-1,yy-1.2),(xx+ww+1,yy-1.2)],1)
    return y
# pale far roofs
g='';
x=0
while x<1500:
    w=R(16,40);h=R(40,96)
    if not(400<x+w and x<560 or 780<x+w and x<1080):
        rc(back,x,GY-h,w,h,'#e3dccb',.35,'#8d8374');hatch(back,box(x+w*.6,GY-h,x+w,GY),90,1.8,.25,'#8d8374');pg(back,[(x-1,GY-h),(x+w/2,GY-h-w*.4),(x+w+1,GY-h)],'#d9d0bd',.35,'#8d8374')
        for q in range(int(h/14)):
            for k in range(int(w/9)): rc(back,x+3+k*9,GY-h+5+q*14,3,5,'#b3a995',.2,'#8d8374')
    x+=w+R(0,5)
# Pilots' Row: the front doors ten feet up, over the bed of the river
xs=[16,72,126,186,244,300];ws=[56,54,60,58,56,60];hs=[158,136,172,146,164,142]
for i in range(6):
    x,w,h=xs[i],ws[i],hs[i];house(top,x,w,h,GY,['#e4d6b8',BR,'#dccaa6','#e6dbc3',BR,'#dfd0b0'][i],door=1)
    dx=x+w/2-6.5;rc(top,dx-2,GY-57,15,25,PA,.8);rc(top,dx,GY-55,11,23,'#5a4a3c',.8);ln(top,[(dx+5.5,GY-55),(dx+5.5,GY-32)],.4,PA);el(top,dx+8.6,GY-43,.8,.8,GL,.3)
    rc(top,dx-5,GY-32,21,2.6,PA,.8)
    for q in (dx-1.5,dx+12.5): ln(top,[(q,GY-29.4),(q,GY)],1.5)      # ladder
    for q in range(8): ln(top,[(dx-1.5,GY-27+q*3.6),(dx+12.5,GY-27+q*3.6)],.7)
for k in range(6): el(top,34+k*61,GY-10,2.6,2.6,'none',1.1)  # mooring rings
# clock tower, cut
TX,TW=470,116;tp=GY-9*F
rc(top,TX-TW/2,tp,TW,9*F,'#f1e4c6',1);
for s_ in(-1,1):
    bx0=TX-TW/2 if s_<0 else TX+TW/2-9;rc(top,bx0,tp,9,9*F,BR,1.2);hatch(top,box(bx0,tp,bx0+9,GY),45,2.4,.45)
for k in range(1,9): 
    for q in(TX-TW/2+9,TX+TW/2-17): rc(top,q,tp+k*F-1.4,8,2.8,TI,.6)
# lantern, louvres shut
pg(top,[(TX-TW/2-7,tp),(TX-TW/2+7,tp-36),(TX+TW/2-7,tp-36),(TX+TW/2+7,tp)],'#d5c7ad',1.1)
for k in range(11):
    a=TX-46+k*8.4;pg(top,[(a,tp-31),(a+6.6,tp-31),(a+7.4,tp-5),(a-.4,tp-5)],'#c98455',.7);hatch(top,[(a,tp-31),(a+6.6,tp-31),(a+7.4,tp-5),(a-.4,tp-5)],0,2.2,.4)
pg(top,[(TX-42,tp-36),(TX,tp-60),(TX+42,tp-36)],'#b8ad9a',1.1);hatch(top,[(TX,tp-60),(TX+42,tp-36),(TX,tp-36)],60,1.8,.4);ln(top,[(TX,tp-60),(TX,GY-9*F-52)],1.2)
ln(top,[(TX,tp-60),(TX,18)],1.4);el(top,TX,17,2.6,2.6,INK)
# the lung: nine folds
b0,b1=tp+30,GY-44;fh=(b1-b0)/9;LO=[];RO=[]
for k in range(9):
    y=b0+k*fh
    for s_ in(-1,1):
        o,i=TX+s_*45,TX+s_*27
        up=[(TX,y+1.5),(o,y),(i,y+fh/2),(TX,y+fh/2+1)];dn=[(TX,y+fh/2+1),(i,y+fh/2),(o,y+fh),(TX,y+fh+1.5)]
        pg(top,up,HI,.01);pg(top,dn,'#b98852',.01)
        s=''
        for m in range(23): f=m/22;s+=f'M{TX+(o-TX)*f:.1f} {y+1.5*(1-f):.1f}L{TX+(i-TX)*f:.1f} {y+fh/2+1*(1-f):.1f}'
        top.append(f'<path d="{s}" stroke="{INK}" stroke-width=".32"/>')
        s=''
        for m in range(46): f=m/45;s+=f'M{TX+(i-TX)*f:.1f} {y+fh/2+1*(1-f):.1f}L{TX+(o-TX)*f:.1f} {y+fh+1.5*(1-f):.1f}'
        top.append(f'<path d="{s}" stroke="{INK}" stroke-width=".42"/>')
    pg(top,[(TX-45,y),(TX-27,y+fh/2),(TX-45,y+fh)],'none',0);ln(top,[(TX-45,y),(TX-27,y+fh/2),(TX-45,y+fh)],1.2);ln(top,[(TX+45,y),(TX+27,y+fh/2),(TX+45,y+fh)],1.2);ln(top,[(TX-45,y),(TX,y+1.5),(TX+45,y)],1.7)
rc(top,TX-47,b1,94,6,TI,1.1);hatch(top,box(TX-47,b1,TX+47,b1+6),0,1.5,.35)
# the small clock, the size of a wardrobe
rc(top,TX-15,tp-2,30,30,TI,1.2);el(top,TX,tp+13,12,12,PA,1.5);
for k in range(12): a=k*math.pi/6;ln(top,[(TX+9*math.sin(a),tp+13-9*math.cos(a)),(TX+11*math.sin(a),tp+13-11*math.cos(a))],.8)
ln(top,[(TX,tp+13),(TX,tp+3.5)],1.5);ln(top,[(TX,tp+13),(TX+.9,tp+6.5)],2.2)
rc(top,TX-22,GY-34,44,34,'#8f8472',1.1);pg(top,[(TX-22,GY),(TX-22,GY-34),(TX-14,GY-31),(TX-14,GY)],TI,.8);pg(top,[(TX+22,GY),(TX+22,GY-34),(TX+14,GY-31),(TX+14,GY)],TI,.8)
# the Exchange, cut
EX,EW=930,270;SP=GY-116;rr=EW/2
dome=lambda r,k=.88,n=40:[(EX-r*math.cos(t*math.pi/n),SP-r*k*math.sin(t*math.pi/n)) for t in range(n+1)]
inn=dome(rr-8);pg(top,[(EX-rr+8,GY)]+inn+[(EX+rr-8,GY)],'#f1e4c6',.9)
shell=Polygon([(EX-rr,GY)]+dome(rr)+[(EX+rr,GY),(EX+rr-8,GY)]+inn[::-1]+[(EX-rr+8,GY)])
pg(top,list(shell.exterior.coords)[:-1],BR,1.3);hatch(top,shell,45,2.4,.45)
# coffers: ribs and rings in perspective
for a in range(-6,7):
    p=[];
    for t in range(0,21): e=t/20*math.pi/2;p.append((EX+(rr-9)*math.cos(e)*math.sin(a*math.pi/14),SP-(rr-9)*.88*math.sin(e)))
    ln(top,p,.55)
for t in (.16,.33,.5,.66,.8): e=t*math.pi/2;y=SP-(rr-9)*.88*math.sin(e);w=(rr-9)*math.cos(e);ln(top,[(EX-w,y),(EX+w,y)],.5)
hatch(top,Polygon([(EX+20,SP)]+[(EX+(rr-9)*math.cos(t*math.pi/2/14),SP-(rr-9)*.88*math.sin(t*math.pi/2/14)) for t in range(12)]).buffer(0),90,2.1,.26)
pg(top,[(EX-20,SP-rr*.88+2),(EX-16,SP-rr*.88-26),(EX+16,SP-rr*.88-26),(EX+20,SP-rr*.88+2)],PA,1.1)
for k in range(5): rc(top,EX-13+k*5.6,SP-rr*.88-22,3.6,18,WA,.6)
pg(top,[(EX-19,SP-rr*.88-26),(EX,SP-rr*.88-38),(EX+19,SP-rr*.88-26)],'#b8ad9a',1.1);ln(top,[(EX,SP-rr*.88-38),(EX,SP-rr*.88-52)],1.3)
rc(top,EX-rr+8,SP-5,EW-16,5,PA,.9);rc(top,EX-rr+8,SP-8,EW-16,3,PA,.7)
for k in range(10):
    x=EX-rr+16+k*25.4;rc(top,x,SP,7,GY-SP-4,PA,.7);hatch(top,box(x+4,SP,x+7,GY-4),90,1,.32);rc(top,x-1.5,SP,10,3.4,PA,.7);rc(top,x-1.5,GY-6,10,6,PA,.7)
    if k<9: hatch(top,box(x+8.5,SP+3,x+24,GY-1),90,2.6,.2)
# law, orrery, scales
rc(top,EX-108,SP+12,84,30,PA,1.2)
for k in range(5): ln(top,[(EX-103,SP+18+k*4.8),(EX-29-(14 if k==4 else 0),SP+18+k*4.8)],1.2,INK,'stroke-dasharray="7 1.6 4 1.4 9 1.8"')
ox,oy=EX+40,SP-30
ln(top,[(ox,SP-96),(ox,SP+52)],2)
for r_,ry in((74,15),(54,11),(34,7)): el(top,ox,oy,r_,ry,'none',1.5)
for r_,ry,a,s,c in((74,15,2.55,7.4,INK),(54,11,.6,6,WA),(34,7,4.1,4.4,HI)):
    x,y=ox+r_*math.cos(a),oy+ry*math.sin(a);el(top,x,y,s,s,c,1);el(top,x-s*.3,y-s*.3,s*.3,s*.3,PA,.2)
el(top,ox,oy,12,12,GL,1.3);
for k in range(16): a=k*math.pi/8;ln(top,[(ox+13.5*math.cos(a),oy+13.5*math.sin(a)),(ox+17*math.cos(a),oy+17*math.sin(a))],.7)
pg(top,[(ox-15,GY),(ox-8,SP+52),(ox+8,SP+52),(ox+15,GY)],TI,1.1);hatch(top,[(ox+2,GY),(ox+2,SP+52),(ox+8,SP+52),(ox+15,GY)],90,1.3,.4)
for k in range(4): ln(top,[(ox-8+k*5,GY-20),(ox-11+k*6,GY-30)],1.5,'#4f7a72' if k==3 else INK)
sx=EX-62;ln(top,[(sx,GY),(sx,GY-60)],2.2);ln(top,[(sx-32,GY-57),(sx+32,GY-57)],2);el(top,sx,GY-60,2.6,2.6,INK)
for q in(-32,32):
    ln(top,[(sx+q-10,GY-31),(sx+q,GY-57),(sx+q+10,GY-31)],.7);pg(top,[(sx+q-13,GY-31),(sx+q+13,GY-31),(sx+q+7,GY-25),(sx+q-7,GY-25)],HI,1);pg(top,[(sx+q-9,GY-31),(sx+q-3,GY-37),(sx+q+4,GY-36),(sx+q+9,GY-31)],'#cfc6b2',.8)
for x,f in ((812,1),(822,1),(833,1),(887,-1),(899,-1),(1000,-1),(1012,-1),(1022,-1),(1033,1),(1046,-1)): man(top,x,GY,17,face=f,hat=R(0,1)<.5)
# the street: tram, tap, people
rc(top,606,GY-34,78,25,'#a8c0b2',1.1);rc(top,602,GY-40,86,6,'#8aa396',1);hatch(top,box(602,GY-40,688,GY-34),0,1.6,.35)
for k in range(6): rc(top,611+k*12,GY-31,9,12,PA,.7);man(top,615+k*12,GY-17,12) if k%2 else None
hatch(top,box(606,GY-17,684,GY-9),90,1.8,.35);
for q in(622,668): el(top,q,GY-5.4,5.4,5.4,IR,1.2);el(top,q,GY-5.4,1.4,1.4,INK)
ln(top,[(645,GY-40),(652,GY-58)],1.2)
for x,f in((556,1),(566,1),(703,-1),(716,1),(760,1),(771,-1)): man(top,x,GY,17,face=f,hat=True)
man(top,724,GY,11)
ln(top,[(742,GY),(742,GY-52)],2);el(top,742,GY-55,4,5,GL,1);ln(top,[(737,GY-60),(747,GY-60)],1.4)
rc(top,576,GY-2.5,20,3.5,INK,.6)   # the grating
# Kettle Mile
rc(top,1102,GY-92,116,92,BR,1.2);bricks(top,1102,GY-92,116,92);pg(top,[(1096,GY-92),(1160,GY-122),(1224,GY-92)],'#c3b7a2',1.2);hatch(top,[(1160,GY-122),(1224,GY-92),(1160,GY-92)],66,1.8,.4)
for q,h in((1122,206),(1156,236),(1190,198)):
    pg(back,[(q-8,GY-96),(q-5.5,GY-h),(q+5.5,GY-h),(q+8,GY-96)],BR,1.1);hatch(back,[(q+1,GY-96),(q+1,GY-h),(q+5.5,GY-h),(q+8,GY-96)],90,1.2,.4)
    s=''.join(f'M{q-7} {GY-h+4+m*2.8:.1f}h14' for m in range(int((h-104)/2.8)));back.append(f'<path d="{s}" stroke="{INK}" stroke-width=".22"/>');rc(back,q-8,GY-h-4,16,5,'#c3b7a2',1)
for k in range(5):
    x=1110+k*21;top.append(f'<path d="M{x} {GY-34}V{GY-58}a7.5 9 0 0 1 15 0V{GY-34}Z" fill="{GL}" stroke="{INK}" stroke-width="1"/>');ln(top,[(x+7.5,GY-67),(x+7.5,GY-34)],.6);ln(top,[(x,GY-56),(x+15,GY-56)],.6);ln(top,[(x,GY-45),(x+15,GY-45)],.6)
rc(top,1152,GY-26,18,26,'#5a4a3c',1)
# houses on jacks, on ground that has risen
LIFT=[15,18,14,17];JX=[1264,1320,1378,1434]
for i,x in enumerate(JX): house(top,x,54,[124,150,118,142][i],GY-LIFT[i],['#e4d6b8',BR,'#dccaa6','#e6dbc3'][i])
# ---------------------------------------------------------------- underground: rooms are holes in the earth
holes=[];walls=[]
LB=[]
exec(open('sec_labels.py').read())
LU=unary_union([box(*q).buffer(3) for q in LB])
def room(poly,fill,t=5,brick=True,h=45):
    g=Polygon(poly).buffer(0);o=g.buffer(t,join_style=2);holes.append(o)
    if brick:
        r=o.difference(g);wash.append(f'<path d="{d(list(o.exterior.coords)[:-1],True)}" fill="{BR}" stroke="{INK}" stroke-width=".9"/>');hatch(wash,r,h,2.2,.42)
    pg(wash,list(g.exterior.coords)[:-1],fill,1);return g
def arch(x,y,w,h,r,n=16): return [(x,y+h),(x,y+r)]+[(x+w/2-w/2*math.cos(t*math.pi/n),y+r-r*math.sin(t*math.pi/n)) for t in range(1,n)]+[(x+w,y+r),(x+w,y+h)]
# Undertow
f0,f1=(-14,668),(388,552);fl=lambda x:f0[1]+(f1[1]-f0[1])*(x-f0[0])/(f1[0]-f0[0])
und=[(-14,fl(-14)),(-14,fl(-14)-70),(388,fl(388)-62),(388,fl(388))]
room(und,'#d9e2e0',6)
for x in range(-8,388,22):   # ribs of the vault and the lamps
    ln(wash,[(x,fl(x)-66),(x+4,fl(x)-56),(x+4,fl(x))],.35,'#6d7f86')
hatch(wash,[(-14,fl(-14)-70),(388,fl(388)-62),(388,fl(388)-52),(-14,fl(-14)-58)],-16.1,1.7,.35)
for x in range(18,384,33):
    y=fl(x)-46;el(wash,x,y,12,12,'#b9dcec',0);el(wash,x,y,7,7,'#7fbbdc',0);ln(wash,[(x,fl(x)-65),(x,y-4)],.7);rc(wash,x-2,y-4,4,6.5,'#2f6f9a',.7)
def boat(x,l,cab):
    y=fl(x)-1;L=wash;L.append(f'<g transform="translate({x} {y:.1f}) rotate(-16.1)">')
    h=[(-l/2-7,-19),(l/2+9,-21),(l/2-5,0),(-l/2+5,0)];rc(L,-l/4,-33,l*.55,15,PA,.8);[rc(L,-l/4+4+k*9,-30,6,8,GL,.6) for k in range(3)];rc(L,-l/4-2,-35,l*.55+4,2.6,TI,.7)
    pg(L,h,TI,1.1);[ln(L,[(-l/2-5+k*1.6,-19+k*3.8),(l/2+7-k*2.2,-20.6+k*4)],.5) for k in range(1,5)];hatch(L,[(l/6,-20),(l/2+9,-21),(l/2-5,0),(l/6,0)],90,1.6,.35);L.append('</g>')
for x,l in((66,64),(196,60),(312,58)): boat(x,l,0)
for x in list(range(4,30,8))+[112,119,128,136,143,152,158,236,243,252,261,268,276,352,359,368,376]: man(wash,x,fl(x),14.5+R(-1,1),face=random.choice([-1,1]),hat=R(0,1)<.6)
for x in(122,147,246,270): y=fl(x);rc(wash,x-6,y-7,12,1.6,TI,.6);ln(wash,[(x-5,y-6),(x-5,y)],.7);ln(wash,[(x+5,y-6),(x+5,y)],.7)
rc(wash,30-6,fl(24)-18,13,17,IR,.9);el(wash,30.5,fl(24)-20,4.6,4.6,IR,.9)      # the one pump
# stair from Pilots' Row
sg=[(318,GY+1),(344,GY+1),(384,fl(384)-64),(356,fl(356)-66)];room(sg,'#d9e2e0',4)
s='M326 434';
for k in range(12): s+=f'h3.3v4.5'
wash.append(f'<path d="{s}" fill="none" stroke="{INK}" stroke-width="1"/>')
# brine beneath it
pg(wash,[(-14,fl(-14)+7),(394,fl(394)+7),(394,fl(394)+13),(-14,fl(-14)+24)],'#23343b',.8)
# culvert to the clock
room([(392,fl(392)-44),(446,576),(446,598),(392,fl(392)-20)],'#e4dcc8',4)
# clock shaft
room([(449,GY+1),(491,GY+1),(491,GY+7*F+16),(449,GY+7*F+16)],'#e4dcc8',5)
s=''
for y in range(GY-36,GY+7*F+16,7): s+=f'M470 {y}m{-2.4 if (y//7)%2 else -.9} 0a{2.4 if (y//7)%2 else .9} 4 0 1 0 {4.8 if (y//7)%2 else 1.8} 0a{2.4 if (y//7)%2 else .9} 4 0 1 0 {-4.8 if (y//7)%2 else -1.8} 0'
CH=f'<path d="{s}" fill="none" stroke="{INK}" stroke-width=".95"/>'
for k in range(8): rc(wash,449,GY+20+k*34,5,3,TI,.5);rc(wash,486,GY+20+k*34,5,3,TI,.5)
# cellars
g=room(arch(588,GY+44,140,40,12),'#ece0c6',5)
for k in range(5):
    for z in range(2): 
        x,y=602+k*26,GY+84-9-z*17;el(wash,x+4,y,8.4,8.4,TI,.9);el(wash,x+4,y,6.6,6.6,'none',.5);ln(wash,[(x-3,y),(x+11,y)],.5)
g=room(arch(800,GY+44,116,40,12),'#ece0c6',5)
for z in range(3):
    ln(wash,[(804,GY+55+z*12+9),(912,GY+55+z*12+9)],1)
    x=805
    while x<908: w=R(2,4.6);h=R(6,8.6);rc(wash,x,GY+64+z*12-h,w,h,random.choice([BR,TI,'#cbbfa6',HI]),.45);x+=w+.3
# lens
LX=952
room([(LX-10,GY+1),(LX+10,GY+1),(LX+10,GY+7*F+12),(LX-10,GY+7*F+12)],'#e4dcc8',4)
for k in range(6): y=GY+22+k*44;el(wash,LX,y,9.6,3.6,WA,1);ln(wash,[(LX-6,y-1),(LX+2,y-1.6)],.6,PA)
for q in(-5,0,5): ln(wash,[(LX+q,GY+4),(LX+q*.8,GY+7*F+8)],.3)
pg(top,[(LX-9,GY),(LX-6,GY-24),(LX+6,GY-24),(LX+9,GY)],HI,1.1);ln(top,[(LX-7,GY-18),(LX+7,GY-18)],.8);man(top,LX+13,GY,17,face=-1,step=1)
# clerks' stair, nine floors
SX=1016
room([(SX,GY+1),(SX+44,GY+1),(SX+44,GY+9*F),(SX,GY+9*F)],'#ece0c6',5)
for k in range(9):
    y=GY+k*F;a,b=(SX,SX+44) if k%2==0 else (SX+44,SX);s=f'M{a} {y+1:.1f}'
    for i in range(11): s+=f'h{(b-a)/11:.2f}v{F/11:.2f}'
    wash.append(f'<path d="{s}" fill="none" stroke="{INK}" stroke-width=".95"/>');ln(wash,[(a,y+5),(b,y+F+4 if k<8 else y+F)],.6);ln(wash,[(a,y-9),(b,y+F-10)],.6)
    txt.append(f'<text x="{SX+61}" y="{y+F-3}" class="n">{k+1}</text>');ln(top,[(SX+50,y+F),(SX+70,y+F)],.6)
man(wash,SX+26,GY+2*F-14,14,face=-1);man(wash,SX+16,GY+7*F-12,14)
# basin
bx,by,bw,bh=508,GY+5*F+8,424,2*F-10
room(arch(bx,by,bw,bh,16,30),'#ece0c6',7)
rc(wash,bx,by+25,bw,bh-25,WA,.0)
for k in range(13): 
    y=by+26+k*3.1;ln(wash,[(bx,y),(bx+bw,y)],.3+.25*(k==0)*4,'#2f6f86')
for q in range(17): x=bx+8+q*25.5;ln(wash,[(x,by+16-abs(q-8)*.0),(x,by+24)],.35)
# ballast
for z in range(3):
    x=bx+2+R(0,5)
    while x<bx+bw-14:
        w=R(9,15)
        if R(0,1)<[1,.7,.32][z]: rc(wash,x,by+bh-4.4-z*4.4,w,4.2,random.choice(['#c9c0ad','#b5ab97','#a59b88']),.6)
        x+=w+R(0,3)
for x in(bx+84,bx+300): pg(wash,[(x,by+bh-14),(x+3,by+bh-24),(x+9,by+bh-24),(x+12,by+bh-14)],HI,.8)
for x in(bx+30,bx+66,bx+128,bx+176,bx+212,bx+258,bx+334,bx+378):
    y=by+bh-14-R(0,2.5);wash.append(f'<path d="M{x-14} {y}q1-6.6 7-6.4q12-1.4 19 .6q5 2.6 1 5.6q-13 2.8-27 .2z" fill="#f1ead6" stroke="{INK}" stroke-width=".9"/><path d="M{x-7} {y-6}v6.6M{x-1} {y-6.6}v7M{x+6} {y-6}v6.4" stroke="{INK}" stroke-width=".7"/>')
el(wash,bx+38,by+24,5,5,HI,1);s=f'M{bx+38} {by+19}V{by+7}H{bx+62}V{by+16}';wash.append(f'<path d="{s}" fill="none" stroke="{INK}" stroke-width=".9"/>');el(wash,bx+62,by+16,3.4,3.4,PA,.9)
# dock
DX,DY,DW,DH=408,GY+7*F+15,594,2*F-15
room(arch(DX,DY,DW,DH,13,36),'#f2dfae',7)
for x in(560,716,1000-14): pass
for k in range(2):      # two rows of twenty-two treads
    y=DY+DH-3-(1-k)*30
    rc(wash,DX+6,y+1,290,2.2,TI,.7)
    for q in range(22):
        x=DX+14+q*13;up=q%2;pg(wash,[(x-4.4,y-(2.6 if up else .2)),(x+4.6,y-(4.4 if up else 1)),(x+4.6,y-(2.8 if up else -.6)),(x-4.4,y-(1 if up else -1.2))],'#b98852',.6)
        if not(k==1 and q==21): man(wash,x,y-(3 if up else .6),15,step=up)
    ln(wash,[(DX+8,y-9.6),(DX+296,y-9.6)],.8)
for x in(DX+306,): ln(wash,[(x-8,DY+10),(x+34,DY+10)],.6);pg(wash,[(x-4,DY+10),(x+12,DY+10),(x+12,DY+40),(x-4,DY+39)],PA,.8);pg(wash,[(x+15,DY+10),(x+31,DY+10),(x+31,DY+37),(x+15,DY+38)],PA,.8);hatch(wash,box(x+24,DY+10,x+31,DY+37),90,1.6,.3)
fy=DY+DH-7
for x in range(786,962,29): rc(wash,x,fy,11,7,TI,.7)
hull=[(764,fy-25),(990,fy-27),(972,fy),(784,fy)];pg(wash,hull,'#c08d58',1.3)
for k in range(1,6): ln(wash,[(764+k*3.4,fy-25+k*4.2),(989-k*3,fy-27+k*4.4)],.5)
hatch(wash,[(900,fy-26.2),(990,fy-27),(972,fy),(900,fy)],90,1.7,.35)
for x in range(796,966,11): ln(wash,[(x,fy-26),(x,fy-44)],.8)
pg(wash,[(784,fy-42),(794,fy-54),(958,fy-54),(970,fy-42)],'#cf5a45',1.2)
for k in range(19): ln(wash,[(797+k*8.8,fy-54),(788+k*9.8,fy-42)],.5)
for x in(801,812,820,835,846,861,870,883,898,909,925,936,948): man(wash,x,fy-26,12.5,face=random.choice([-1,1]))
for x in(738,776,880): el(wash,x,DY+7,4,4.6,GL,.9)
ln(wash,[(bx+bw-190,by+bh),(bx+bw-190,DY+4)],2.4);ln(wash,[(bx+bw-190,by+bh),(bx+bw-190,DY+4)],1.2,WA)
# the old orchard
O0,OH=GY+9*F+22,92;ox0,cw=336,82;n=9
cr=[(ox0,O0+OH)]
for k in range(n): cr+=[(ox0+k*cw+cw/2-cw/2*math.cos(t*math.pi/14),O0+30-28*math.sin(t*math.pi/14)) for t in range(15)]
cr+=[(ox0+n*cw,O0+OH)];room(cr,'#e6ddc6',6)
rc(wash,ox0,O0+OH-30,n*cw,30,'#23343b',.8)
for k in range(8): ln(wash,[(ox0+3,O0+OH-27+k*3.5),(ox0+n*cw-3,O0+OH-27+k*3.5)],.35,'#8fb0b0')
def tree(x,y,h,a,w,k):
    x2,y2=x+h*math.cos(a),y+h*math.sin(a);ln(wash,[(x,y),(x2,y2)],w,INK,'stroke-linecap="round"')
    if k<5:
        for s_ in((-.6,.5) if k else (-.66,.02,.62)): tree(x2,y2,h*R(.6,.76),a+s_+R(-.14,.14),max(.3,w*.62),k+1)
for k in range(n):
    if k: rc(wash,ox0+k*cw-3,O0+28,6,OH-28,BR,.8);hatch(wash,box(ox0+k*cw-3,O0+28,ox0+k*cw+3,O0+OH),45,2.2,.4)
    for q in(.27,.73): tree(ox0+(k+q)*cw,O0+OH-18,R(15,18),-math.pi/2+R(-.08,.08),2.7,0)
ln(wash,[(bx+13,by+bh+5),(bx+13,O0+8)],1.5,'#3f6f64','stroke-dasharray="5 3"')
# boiler stair, fish, beds
room([(1144,GY+1),(1176,GY+1),(1176,GY+9*F+66),(1144,GY+9*F+66)],'#e4dcc8',5)
s=''
for k in range(27):
    y=GY+8+k*15;s+=f'M1146 {y}l28 {7.5}M1174 {y+7.5}l-28 7.5'
wash.append(f'<path d="{s}" stroke="{INK}" stroke-width=".9" fill="none"/>');ln(wash,[(1160,GY+1),(1160,GY+9*F+66)],1.8)
room(arch(1098,GY+9*F+68,124,46,12),'#f2dfae',5)
rc(wash,1106,GY+9*F+85,64,24,WA,1.2);[ln(wash,[(1107,GY+9*F+88+k*3),(1169,GY+9*F+88+k*3)],.3,'#2f6f86') for k in range(7)]
wash.append(f'<path d="M1113 {GY+9*F+97}q15-9 38-1.6l10-5.4v12.4l-10-4.6q-20 8-38-.8z" fill="{PA}" stroke="{INK}" stroke-width="1"/><circle cx="1119" cy="{GY+9*F+96}" r="1" fill="{INK}"/>')
s=''.join(f'M{1128+k*3} {GY+9*F+94+abs(k-4)*.2:.1f}v5' for k in range(9));wash.append(f'<path d="{s}" stroke="{INK}" stroke-width=".4"/>')
man(wash,1196,GY+9*F+113,16.5,face=-1);rc(wash,1202,GY+9*F+105,10,1.8,TI,.6)
def bed(x0,x1,y0,fill,ink,seed):
    q=[(x0+(x1-x0)*t/30,y0+5*math.sin(t*.7+seed)+3*math.sin(t*1.9)) for t in range(31)]+[(x1,1010),(x0+6,1010)]
    pg(wash,q,fill,1.1);holes.append(Polygon(q).buffer(0));return Polygon(q).buffer(0)
b1_=bed(1066,1246,GY+9*F+136,'#eda45c',INK,0)
s=''
for k in range(260):
    x,y=R(1070,1240),R(GY+9*F+136,1000)
    if b1_.difference(LU).buffer(-6).contains(Point(x,y)): l=R(5,13);s+=f'M{x:.1f} {y:.1f}q{l/4:.1f}-2 {l/2:.1f} 0t{l/2:.1f} 0'
wash.append(f'<path d="{s}" stroke="#8c3b1c" stroke-width=".7" fill="none"/>')
b2_=bed(1266,1516,GY+9*F+122,'#dbe8e8',INK,2)
s=''
for k in range(230):
    x,y=R(1270,1496),R(GY+9*F+122,1000)
    if b2_.difference(LU).buffer(-6).contains(Point(x,y)):
        a=R(0,1);l=R(3,7);s+=''.join(f'M{x-l*math.cos(a+t):.1f} {y-l*math.sin(a+t):.1f}L{x+l*math.cos(a+t):.1f} {y+l*math.sin(a+t):.1f}' for t in(0,1.05,2.1))
wash.append(f'<path d="{s}" stroke="#5f7f88" stroke-width=".5" fill="none"/>')
# jacks in the cellars
for i,x in enumerate(JX):
    b=GY-LIFT[i];g=room([(x+1,b+3),(x+53,b+3),(x+53,GY+38),(x+1,GY+38)],'#ece0c6',4)
    rc(top,x-2,b-3,58,5.6,TI,1.1);hatch(top,box(x-2,b-3,x+56,b+2.6),0,1.5,.3)
    for q in(9,45):
        rc(wash,x+q-3,b+3,6,GY+38-b-3,IR,.9);s=''.join(f'M{x+q-3} {b+7+m*2.6:.1f}l6-1.8' for m in range(int((GY+36-b-5)/2.6)));wash.append(f'<path d="{s}" stroke="{INK}" stroke-width=".7"/>');rc(wash,x+q-6,GY+34,12,4,IR,.9)
man(wash,1348,GY+38,17,face=1,arm=(6.4,10));ln(wash,[(1351,GY+28),(1368,GY+29)],1.4)
# street mains with branches
pipes=[]
for a,b in((-5,318),(552,798-0),(1050+18,1140),(1182,1262)): pass
# ---------------------------------------------------------------- the earth, everywhere else
O=unary_union(holes)
earth=Polygon([(-20,GY),(1250,GY),(1258,GY-14),(1500,GY-14),(1520,GY-14),(1520,1020),(-20,1020)]).difference(O)
el_=earth.difference(LU)
E=[]
def pp(g): return ''.join(d(list(q.exterior.coords)[:-1],True)+''.join(d(list(r.coords)[:-1],True) for r in q.interiors) for q in (g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon')
E.append(f'<path d="{pp(earth)}" fill="{EA}" fill-rule="evenodd"/>')
for y0,y1,c in((560,700,.10),(700,880,.20),(880,1020,.32)): E.append(f'<path d="{pp(earth.intersection(box(-20,y0,1520,y1)))}" fill="#7a6248" opacity="{c}" fill-rule="evenodd"/>')
# strata: long broken lines that follow a gentle dip, denser downwards
s='';s2=''
y=GY+7
while y<1010:
    ph=R(0,6);p=[(x,y+4.5*math.sin(x/170+ph*.12+y/90)+2*math.sin(x/47+y)) for x in range(-20,1521,12)]
    i=LineString(p).intersection(el_.buffer(-1.2))
    for q in (i.geoms if hasattr(i,'geoms') else [i]):
        if q.is_empty or q.geom_type!='LineString': continue
        t=0
        while t<q.length:
            l=R(14,90);a=[q.interpolate(min(q.length,t+l*f/5)) for f in range(6)];s+=d([(z.x,z.y) for z in a]);t+=l+R(2,26)
    y+=max(3.0,6.6-(y-GY)/170)
E.append(f'<path d="{s}" fill="none" stroke="{INK}" stroke-width=".42"/>')
near=el_.intersection(O.buffer(9));hatch(E,near,45,2.0,.36)
hatch(E,earth.intersection(box(-20,GY-15,1520,GY+7)),45,1.9,.42)
s=''
for k in range(520):
    x,y=R(0,1500),R(GY+16,1000);q=Point(x,y)
    if el_.buffer(-5).contains(q): r=R(1,3.4);s+=f'M{x-r:.1f} {y:.1f}a{r:.1f} {r*.7:.1f} 0 1 0 {2*r:.1f} 0a{r:.1f} {r*.7:.1f} 0 1 0 {-2*r:.1f} 0'
E.append(f'<path d="{s}" fill="{PA}" fill-opacity=".55" stroke="{INK}" stroke-width=".5"/>')
# frost over the spent bed
s='';fz=Polygon([(1500,GY+46)]+[(1262+14*math.sin(q*.9)+9*math.sin(q*2.3)+q*1.1,GY+46+q*14) for q in range(32)]+[(1500,GY+480)]).buffer(0).intersection(earth.buffer(-3))
E.append(f'<path d="{pp(fz)}" fill="#e4eeee" opacity=".62"/>')
for k in range(420):
    x,y=R(1262,1500),GY+46+(R(0,1)**.7)*430
    if fz.difference(LU).contains(Point(x,y)):
        l=R(3,9);a=R(-.35,.35);s+=f'M{x-l:.1f} {y-l*math.sin(a):.1f}L{x+l:.1f} {y+l*math.sin(a):.1f}m{-l*.7:.1f} -2.4l-2.6 4.6'
E.append(f'<path d="{s}" stroke="#4f7480" stroke-width=".7" fill="none"/>')
# roots, from the orchard floor to the beds
def root(x,y,l,a,w):
    if l<4 or y>1000: return
    x2,y2=x+l*math.cos(a),y+l*math.sin(a);ln(E,[(x,y),(x2,y2)],w+1.6,'#efe2c4');ln(E,[(x,y),(x2,y2)],w,INK)
    root(x2,y2,l*R(.74,.93),a+R(-.4,.4),w*.8)
    if R(0,1)<.65: root(x2,y2,l*R(.5,.8),a+R(-1,1),w*.62)
for k in range(18): root(ox0+22+k*41,O0+OH+7,R(12,20),math.pi/2+R(-.35,.35),1.8)
for k in range(4): root(1040+k*9,O0+OH-10+k*9,R(16,20),.45+R(-.2,.3),1.7)
E.append(f'<path d="{pp(earth.intersection(box(-30,GY-16,1530,GY+.01)))}" fill="none"/>')
ln(E,[(-20,GY),(318,GY)],2);ln(E,[(344,GY),(449,GY)],2);ln(E,[(491,GY),(940,GY)],2);ln(E,[(964,GY),(1256,GY)],2)
# water main in the street, and taps
for a,b in((-5,312),(500,930),(972,1008),(1070,1136),(1186,1256)):
    rc(E,a,GY+17,b-a,7,IR,1);ln(E,[(a,GY+19.4),(b,GY+19.4)],.8,PA)
    for x in range(int(a)+22,int(b),40): rc(E,x,GY+15.4,3,10,IR,.8)
for x in(540,700,1090,1236): rc(E,x,GY-1,3,19,IR,.7)
# noon cloud and the rain that dries on the way down
C=''
def cloud(x0,x1,y,h):
    global C
    for r in range(9):
        yy=y+r*h/9;p=[];x=x0+R(0,40)+abs(r-3)*9
        while x<x1-abs(r-3)*12:
            l=R(18,60);C+=f'M{x:.0f} {yy:.1f}q{l/4:.0f} {-R(2,5):.1f} {l/2:.0f} 0t{l/2:.0f} 0';x+=l+R(3,22)
cloud(560,1235,44,30);cloud(600,1000,28,16)
for k in range(170): x=R(585,1215);y=R(76,88);l=R(8,40);C+=f'M{x:.0f} {y:.0f}l{-l*.14:.1f} {l:.0f}'
SK=f'<path d="{C}" fill="none" stroke="#6f7f86" stroke-width=".7"/>'
SK+=''.join(f'<path d="M{1362+58*math.cos(a):.1f} {74+58*math.sin(a):.1f}L{1362+(76 if k%2 else 68)*math.cos(a):.1f} {74+(76 if k%2 else 68)*math.sin(a):.1f}" stroke="{INK}" stroke-width=".6"/>' for k in range(72) for a in [k*math.pi/36])
SK+=f'<circle cx="1362" cy="74" r="50" fill="{GL}" stroke="{INK}" stroke-width="1"/><circle cx="1354" cy="71" r="46.5" fill="{INK}"/>'
B='/home/user/lorebook/book/'
ff=lambda n,f:f"@font-face{{font-family:'{n}';src:url('file://{B}fonts/{f}.woff2')}}"
css=ff('oss','old-standard-tt-latin-400-normal')+ff('ossi','old-standard-tt-latin-400-italic')+ff('ossb','old-standard-tt-latin-700-normal')
css+="body{margin:0;background:#efe9da}svg{display:block}.n{font:11px 'ossb';fill:#241d18}.t{font-family:'ossb';font-size:14.6px;letter-spacing:.02em}.s{font-family:'ossi';font-size:13px}text{paint-order:stroke}"
open('sec.html','w').write(f'<meta charset=utf8><style>{css}</style><svg viewBox="0 0 {W} {H}" width="{W}" height="{H}">{SK}{"".join(back)}{"".join(E)}{"".join(wash)}{"".join(top)}{CH}{"".join(txt)}</svg>')
import os;print(os.path.getsize('sec.html')//1000,'kB')

"""Draw original repeatable floor patterns for Vey in physical panel coordinates.
The 2K colour is independent of the grain, normal and roughness in Blender and UE.
"""
from pathlib import Path
from PIL import Image,ImageDraw
from math import sin,cos,tau,pi
import json,hashlib
import studio
OUT=studio.R/'Art/Inlay'
names=['Nine springs','Coastal survey','Governor','The rain seal','Recovery','Footlights','Salt road','The night guest']
bases=['Damask','Damask','Oxide','Damask','Travertine','Damask','Sail','Damask']
# Ground, inner field, penumbra, warm thread, old ivory, enamel.
dyes=[
 '642e25 9c4831 412e26 c18a49 dcba7e 356364',
 '55202c 7a3340 341f2c c18650 e1bf86 346164',
 '352f28 66503b 1e2929 b98343 e0b877 52605a',
 '163938 285450 112e32 b48a53 dabe81 4e8681',
 '28605d 719990 244546 c19653 ded4b6 a9c1ae',
 '531625 811f39 370f22 b06a3e dba965 39605e',
 '703319 a65428 3c2b2b d59344 e6c98a 2b625c',
 '152039 273957 0e172d ab7949 d5b584 427074']
def draw(k):
    pal=['#'+v for v in dyes[k].split()]
    out=Image.new('RGB',(2048,2048),pal[1])
    d=ImageDraw.Draw(out)
    def px(p):return (round(1024+2*p[0]),round(1024+2*p[1]))
    def line(points,c,w=4):d.line(list(map(px,points)),pal[c],max(1,int(w*2)),joint='curve')
    def poly(p,c):d.polygon(list(map(px,p)),pal[c])
    def box(x,y,w,h,c):d.rectangle([px((x-w/2,y-h/2)),px((x+w/2,y+h/2))],pal[c])
    def circ(x,y,r,c):d.ellipse([px((x-r,y-r)),px((x+r,y+r))],pal[c])
    def radial(x,y,r,a):return x+r*sin(a),y-r*cos(a)
    def dial(x,y,rs,c,n=64,offset=0):
        poly([radial(x,y,rs[i%len(rs)],offset+tau*i/n) for i in range(n)],c)
    def ring(x,y,rs):
        for r,c in rs:circ(x,y,r,c)
    def rh(x,y,w,h,c):poly([(x-w,y),(x,y-h),(x+w,y),(x,y+h)],c)
    def scallop(x,y,extent,origin,a,c):
        pts=[(x,y)]
        for i in range(21):
            t=i*pi/20
            along=origin+extent*sin(t)
            across=.29*extent*cos(t)*sin(t)**.45
            pts.append((x+along*sin(a)+across*cos(a),y-along*cos(a)+across*sin(a)))
        poly(pts,c)
    def waves(x,y,count,gap,width,c):
        for j in range(count):
            line([(x+t,y+j*gap+5*sin(t*pi/35)) for t in range(-width,width+1,2)],c,3)
    if k==0:
        # Nine measuring cups surround a still centre.
        for x in (-322,322):
            for y in (-512,0,512):
                rh(x,y,134,281,0);rh(x,y,116,244,3);rh(x,y,110,231,5)
                for i in range(4):rh(x,y+(i-1.5)*56,32,21,4)
        for y in (-512,512):
            ring(0,y,[(166,2),(159,3),(150,0),(125,3),(120,2),(83,5)])
            for i in range(8):scallop(0,y,69,50,tau*i/8,4)
            circ(0,y,40,3)
        ring(0,0,[(279,2),(270,3),(261,0),(253,2),(245,0)])
        for i in range(9):
            a=tau*i/9
            x,y=radial(0,0,201,a)
            line([(0,0),(x,y)],3,11)
            ring(x,y,[(55,3),(49,2),(43,5),(26,2),(19,4)])
            scallop(0,0,99,119,a+pi/9,3)
        ring(0,0,[(134,2),(125,3),(111,5),(95,2)])
        waves(0,-30,4,19,73,4)
    if k==1:
        # Compass rose on a field of rhumb lines.
        for i in range(-5,6):
            for side in (-1,1):line([(-384,i*256+side*192),(384,i*256-side*192)],0,6)
        for y in (-512,512):
            rh(0,y,311,199,2);rh(0,y,295,184,3);rh(0,y,281,173,0)
            waves(0,y-48,6,19,159,3)
        ring(0,0,[(306,2),(296,3),(287,0),(248,3),(242,2),(220,5),(211,0)])
        for i in range(72):
            a=i*tau/72
            line([radial(0,0,252,a),radial(0,0,281 if i%3==0 else 267,a)],4,4)
        for i in range(16):
            a=tau*i/16
            radius=[327,148,216,148][i%4]
            tip=radial(0,0,radius,a)
            for s in (-1,1):poly([(0,0),tip,radial(0,0,65,a+s*pi/8)],(4 if s>0 else 3) if i%2==0 else (5 if s>0 else 2))
        ring(0,0,[(43,2),(37,3),(27,2),(19,4)])
    if k==2:
        # Iron tread, rivets and directional brass inlays either side of a drain.
        box(0,0,1024,1024,0)
        for s in (-1,1):
            box(s*349,0,219,1024,2)
            box(s*349,0,202,1024,1)
            for i in range(-4,5):
                y=i*128
                line([(s*270,y+37),(s*329,y-12),(s*388,y+37)],0,24)
                line([(s*270,y+31),(s*329,y-18),(s*388,y+31)],3,13)
                ring(s*418,y,[(15,2),(10,3),(6,1)])
        for y in (-512,0,512):
            box(0,y,920,18,2);box(0,y,920,4,3)
            for x in range(-192,193,48):circ(x,y,5,3)
    if k==3:
        # Interlaced seal from the water office.
        for y in (-512,0,512):
            for x in (-310,310):
                for j in range(4):rh(x,y,176-38*j,252-45*j,0 if j%2==0 else 5)
            for j in range(9):
                ang=pi*j/9
                line([(210*cos(i*tau/120)*cos(ang)-128*sin(i*tau/120)*sin(ang),
                       y+210*cos(i*tau/120)*sin(ang)+128*sin(i*tau/120)*cos(ang)) for i in range(121)],5 if j%3 else 3,5)
            ring(0,y,[(119,0),(112,3),(104,0),(88,5),(79,2)])
            poly([(0,y-66),(35,y),(0,y+23),(-35,y)],4)
            circ(0,y+5,35,4);circ(9,y,20,3)
            waves(0,y+45,2,9,35,3)
    if k==4:
        # Octagonal ward tiles. Small crosses mark the centre every fourth row.
        box(0,0,1024,1024,2)
        for i in range(-3,4):
            for j in range(-4,5):
                x=i*128;y=j*128
                for half,c in [(63,1),(59,5),(54,4 if (i+j)%2==0 else 5)]:
                    dial(x,y,[half/cos(pi/8)],c,8,pi/8)
                if (i==0 and j%4==0) or (abs(i)==2 and j%4==2):
                    for w,h in [(24,76),(76,24)]:box(x,y,w,h,0)
                rh(x+64,y+64,33,33,0);rh(x+64,y+64,22,22,3 if i%2 else 1)
    if k==5:
        # Shell fans echo the folding screen over the orchestra pit.
        for i in range(-2,4):
            for x in ([-315,315] if i%2 else [0]):
                y=i*256+90
                for j in range(-6,7):
                    a=j*.16
                    scallop(x,y,282-abs(j)*11,0,a,2)
                    scallop(x,y,268-abs(j)*11,0,a,3)
                    scallop(x,y,248-abs(j)*11,0,a,1 if j%2 else 0)
                    circ(*radial(x,y,212-abs(j)*11,a),8,4)
                ring(x,y,[(55,2),(46,3),(37,0),(19,4)])
    if k==6:
        # Interlocking salt sacks and the hooked diamond of the dry road.
        for i in range(-3,4):
            y=i*256
            for x in (-312,0,312):
                for w,c in [(155,2),(147,4),(137,0),(128,3),(107,5 if bool(x)==bool(i%2) else 1),(73,2),(62,3),(39,0)]:
                    rh(x,y,w,w*.826,c)
                for a in (-1,1):
                    for b in (-1,1):
                        line([(x+80*a,y+62*b),(x+110*a,y+88*b),(x+141*a,y+59*b)],4,6)
                rh(x,y,25,21,4)
    if k==7:
        # A night pollinator under a waning moon.
        for y in (-512,512):
            ring(0,y,[(157,0),(149,3),(143,0),(121,2),(80,3),(73,4)])
            circ(22,y-12,66,2)
            for j in range(24):circ(*radial(0,y,133,tau*j/24),5,4)
        for s in (-1,1):
            for j in range(4):line([(0,-329+19*j),(327*s,-229+18*j),(320*s,-131),(261*s,110),(87*s,306-12*j),(0,327-18*j)],3 if not j else 0,6)
            for wing in [[(9,0),(41,149),(96,237),(161,208),(217,108),(211,20),(124,-48)],
                         [(11,-43),(114,-159),(308,-202),(268,-44),(166,31),(43,49)]]:
                for scale,c in [(1,2),(.965,3),(.886,5),(.74,0)]:
                    poly([(s*(x*scale+10),y*scale) for x,y in wing],c)
            for (x,y) in [(273,-167),(248,-58),(181,8),(113,166),(161,135)]:
                line([(s*21,0),(s*x,y)],3,5)
            for x,y,r in [(183,-78,45),(108,100,32)]:
                ring(s*x,y,[(r,3),(r*.77,2),(r*.48,4)])
            line([(0,-56),(36*s,-163),(92*s,-212)],4,5)
            circ(92*s,-212,10,4)
        rh(0,34,34,158,3);rh(0,26,17,135,2);circ(0,-85,24,4)
    # Bound edges. All cuts wrap in the length direction.
    for s in (-1,1):
        for x,w,c in [(454,123,0),(503,15,2),(493,6,3),(407,7,3),(417,8,2),(394,4,4)]:
            box(x*s,0,w,1025,c)
        for j in range(-8,9):
            x=s*456;y=j*64
            if k in (4,2):
                box(x,y,45,47,5 if k==4 else 1)
                box(x,y,29,31,0 if j%2 else 3)
            elif k in (6,0):
                rh(x,y,32,41,3);rh(x,y,22,28,2);rh(x,y,12,16,4)
            else:
                line([(x,y-33),(x+22*s,y),(x,y+33),(x-22*s,y),(x,y-33)],3,5)
                circ(x,y,9,4 if j%2 else 5)
    return out
def make():
    OUT.mkdir(exist_ok=True,parents=True)
    results=[]
    for k,name in enumerate(names):
        target=OUT/f'T_Bolt{k}.png'
        img=draw(k)
        assert img.size==(2048,2048)
        img.save(target)
        results.append(dict(name=name,base=bases[k],sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
        studio.job('Blender','Inlay / '+name,'Weaving and tiling the eight 2K patterns.','running',k+1,8)
        studio.event('Export',name,'2048 × 2048 colour plate, before material blending.',target,'Study')
    studio.write(OUT/'Patterns.json',json.dumps(results,indent=2))
if __name__=='__main__':make()

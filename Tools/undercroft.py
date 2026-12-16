"""The Undercroft. Blender geometry and matching pools of light for Vey.

Positions in this file are relative to the floor of the cathedral. North is
+Y, east is +X. The moving components have their own local origins so no
pivot offsets have to be reconstructed during play.
"""
from contextlib import contextmanager
from math import atan2, cos, hypot, pi, sin, sqrt, tau
from random import Random

ORIGIN = (0., -3., -68.)
BAYS = (-20., -12., -4., 4., 12., 20.)
PRACTICALS = [
    # x, y, flame center z, hue, power, attenuation radius in metres
    (-2.61, -22.12, 1.76, 'gold', 520, 5.2),
    ( 2.61, -22.12, 1.76, 'gold', 520, 5.2),
    (0, -23.7, 5.7, 'teal', 1380, 7.7),
    (0, -15.2, 6.64, 'teal', 2860, 12.4),
    (0, -5.9, 9.1, 'teal', 3140, 13.0),
    (0, 5.25, 11.72, 'gold', 2700, 14.6),
    (-18.4, -5.73, 2.04, 'gold', 550, 4.8),
    (-17.51, -10.72, 3.34, 'teal', 540, 4.9),
    (-17.51, -2.20, 3.34, 'teal', 540, 4.9),
    (0, 16.56, 2.48, 'teal', 1020, 6.25),
    (0, 19.03, 9.17, 'teal', 4800, 13.7),
]
for _s in (-1, 1):
    PRACTICALS.extend([
        (_s*7.63, -15.9, 3.75, 'gold', 1110, 8.7),
        (_s*14.83, -16.83, 2.57, 'teal', 950, 6.9),
        (_s*2.81, -12.39, 1.46, 'gold', 540, 5.6),
        (_s*4.32, -7.92, 2.05, 'gold', 920, 5.7),
        (_s*5.63, -4.62, 5.34, 'teal', 1310, 7.3),
        (_s*9.89, -8.07, 1.78, 'gold', 570, 5.3),
        (_s*12, -10.7, 5.84, 'teal', 1160, 8.2),
        (_s*12, -2.8, 4.17, 'gold', 1000, 7.7),
        (_s*12, 3.14, 2.47, 'gold' if _s == -1 else 'teal', 860, 6.4),
        (_s*14.53, 5.36, 5.82, 'teal' if _s == -1 else 'gold', 1140, 7.7),
        (_s*5.34, 2.55, 1.83, 'teal', 970, 7.8),
        (_s*2.79, 8.73, 1.48, 'gold', 730, 6.4),
        (_s*5.72, 13.69, 3.67, 'gold', 1440, 8.81),
        (_s*6.64, 19.26, 5.18, 'teal', 2150, 9.1),
        (_s*4.32, 20.57, 12.59, 'gold', 2380, 9.6),
    ])


def lights():
    """Return world-independent light descriptions for the Unreal scene."""
    return list(PRACTICALS)


@contextmanager
def at(g, x=0, y=0, z=0, yaw=0, vertical=False):
    """Place a complete assembly. A vertical lathe faces local -Y."""
    k = len(g.v)
    yield
    c, s = cos(yaw), sin(yaw)
    if vertical:
        g.v[k:] = [(x+c*u+s*w, y+s*u-c*w, z+v) for u, v, w in g.v[k:]]
    else:
        g.v[k:] = [(x+c*u-s*v, y+s*u+c*v, z+w) for u, v, w in g.v[k:]]


def tube(g, mat, path, radius, n=8):
    """A parallel-transport tube, with the same number of facets through bends."""
    from mathutils import Vector
    pts = [Vector(p) for p in path]
    ref = Vector((0, 0, 1))
    for i, center in enumerate(pts):
        axis = (pts[min(i+1, len(pts)-1)] - pts[max(0, i-1)]).normalized()
        if abs(ref.dot(axis)) > .99:
            ref = axis.orthogonal()
        normal = axis.cross(ref).normalized()
        ref = normal.cross(axis)
        p = g.points([center+(ref*cos(tau*j/n)+normal*sin(tau*j/n))*radius for j in range(n)])
        if i:
            g.strip(mat, p-n, n)
        else:
            g.face(mat, *reversed(range(p, p+n)))
    g.face(mat, *range(p, p+n))


def arc(g, mat, r0, r1, z, h, depth, y=0, n=24, start=0., end=pi):
    """Extruded elliptical arch, springing at (+/-r0,y,z)."""
    for i in range(n+1):
        t = start+(end-start)*i/n
        p = g.points([(-r*cos(t), y+d, z+h*r*sin(t))
                      for r,d in ((r0,-depth), (r0,depth), (r1,depth), (r1,-depth))])
        if i:
            g.strip(mat, p-4, 4)
        else:
            g.face(mat, p+3, p+2, p+1, p)
    g.face(mat, p, p+1, p+2, p+3)


def arcade(g, half, z, h, depth, style, detailed=True):
    """Stone voussoirs bounded by nested rims and a projecting key."""
    r = half
    arc(g, 'Basalt', r*.895, r*1.135, z, h, depth)
    arc(g, 'Brass', r*.872, r*.905, z, h, depth+.057)
    arc(g, 'Slate', r*1.127, r*1.175, z, h, depth+.099)
    arc(g, 'Gold', r*1.116, r*1.134, z, h, depth+.127)
    n = 27 if detailed else 15
    for j in range(n):
        key = j == n//2
        d = depth + (.26 if key else .11 if j%2 else .06)
        color = 'Brass' if key else style if j%2 else 'Slate'
        arc(g, color, r*(.816 if key else .909), r*(1.202 if key else 1.109), z,h,d,
            n=2, start=(j+.041)*pi/n, end=(j+.959)*pi/n)
        if detailed and j % 2:
            a = (j+.5)*pi/n
            for sign in (-1, 1):
                with at(g, -r*cos(a), sign*d, z+r*h*sin(a),
                        pi if sign>0 else 0, True):
                    g.turn('Brass',0,0,[(.107,0),(.124,.046),(.07,.096)],8)
    if detailed:
        # Recessed brass pendants on each side of the key.
        for sign in (-1,1):
            with at(g, 0, sign*(depth+.25), z+r*h, pi if sign>0 else 0, True):
                g.turn('Black',0,0,[(.307,0),(.325,.068),(.261,.14)],16)
                g.band('Gold',0,0,.264,.114,.04,.061,16)
                g.turn('Opal',0,0,[(.134,.133),(.11,.17),(.049,.225)],10)


def pier(g, x, y):
    with at(g,x,y):
        # Square piers resolve to eight compound flutes above the water line.
        for a,w,b,h,m in [
            (-5.,2.49,2.49,4.66,'Basalt'),(-.48,2.39,2.39,.59,'Slate'),
            (.11,2.19,2.19,.29,'Brass'),(.39,1.96,1.96,.29,'Slate'),
            (6.53,1.83,1.83,.39,'Lichen'),(6.85,2.05,2.05,.25,'Brass'),
            (7.10,2.32,2.32,.32,'Marble'),(7.42,2.23,2.23,.4,'Slate'),
            (7.81,1.81,1.81,5.69,'Basalt'),(12.95,2.17,2.17,.49,'Slate'),
            (13.46,2.46,2.46,.31,'Brass')]:
            g.box(m,0,0,a+h/2,w,b,h,0,.069)
        g.turn('Lichen',0,0,[(.934,.56),(.949,.84),(.698,1.11),(.66,5.89),(.852,6.36),(.94,6.61)],16)
        for r,z,h,m in [(.914,.68,.13,'Bronze'),(.793,1.11,.075,'Gold'),(.772,1.27,.18,'Slate'),
                         (.743,5.71,.123,'Gold'),(.86,6.21,.144,'Brass')]:
            g.turn(m,0,0,[(r-.081,z-.059),(r,z),(r,z+h),(r-.061,z+h+.047)],16)
        for i in range(8):
            a = tau*i/8+pi/8
            dx,dy = .676*cos(a),.676*sin(a)
            g.turn('Slate',dx,dy,[(.126,1.28),(.13,1.61),(.096,5.49),(.122,5.8)],7)
            g.turn('Brass',dx,dy,[(.133,1.38),(.159,1.47),(.128,1.53)],7)
            with at(g,0,0,0,a):
                for k in range(6):
                    t = k/5
                    x = .672+.35*t**2
                    z = 5.84+.923*t
                    w = .133+.249*sin(pi*t)
                    p = g.points([(x+u,v,z+q) for u,v,q in ((0,-w,.03),(.101,0,-.114),(0,w,.03),(-.072,0,.11))])
                    if k:
                        g.strip('Brass' if i%2 else 'Roof',p-4,4)
        for side in (-1,1):
            g.box('Brass',side*.91,0,10.37,.114,.34,5.26,0,.035)
            for j in range(8):
                g.box('Gold',side*.978,0,8.42+j*.526,.026,.118,.24)


def roof(g):
    # The enclosing shell also hides the salt basin above the cathedral.
    g.box('Basalt',0,0,-5.27,43,56,.54)
    g.box('Basalt',0,0,23.58,43,56,.73)
    for side in (-1,1):
        g.box('Slate',side*20.39,0,9,.78,55,28)
        g.box('Basalt',0,side*27.34,9,42,.71,28)
        g.box('Slate',side*14.34,0,12.95,13.59,54,.91)
        # Raised galleries over the pump corridors.
        for y in BAYS:
            pier(g,side*7.63,y)
        for y in BAYS[:-1]:
            with at(g, side*7.63,y+4,0,pi/2):
                arcade(g,4,7.48,1.195,.53,'Stone')
                for z,h,m in [(12.41,.35,'Brass'),(12.78,.51,'Slate'),(13.26,.114,'Gold')]:
                    g.box(m,0,0,z+h/2,8.06,2.13,h,0,.034)
                # Paired lancets on a recessed screened gallery.
                for dx in (-1.5,1.5):
                    with at(g, dx,0,0):
                        arc(g,'Brass',1.22,1.36,11.41,.83,.685,n=12)
                        for sign in (-1,1):
                            g.box('Brass',1.31*sign,0,10.91,.148,1.34,1.05)
                for k in range(-9,10):
                    x=k*.321
                    zz=7.48+1.195*sqrt(max(0.,4.52**2-x*x))
                    if zz<12.43:
                        g.box('Iron',x,0,(zz+12.43)/2,.061,.069,12.43-zz)

    def vault_point(a,y,d):
        return (-(7.64+d)*cos(a),y,13.63+(8.92+d)*sin(a))
    # Barrel vault with deeply recessed coffers and concentric rib bands.
    for i in range(48):
        a0=pi*i/48
        a1=pi*(i+1)/48
        g.quad('Basalt',vault_point(a0,-26,.19),vault_point(a1,-26,.19),
               vault_point(a1,25,.19),vault_point(a0,25,.19))
    for y in BAYS:
        with at(g,0,y):
            arcade(g,7.61,13.63,1.135,.31,'Lichen',False)
    for k in range(5):
        y0=BAYS[k]
        for j in range(24):
            for i in range(6):
                da=pi/24
                dy=8/6
                for b,(inset,r) in enumerate(((.022,.16),(.044,-.02),(.113,-.02),(.145,.09))):
                    p=g.points([vault_point((j+t)*da,y0+(i+u)*dy,r)
                                for t,u in ((inset,inset),(1-inset,inset),(1-inset,1-inset),(inset,1-inset))])
                    if b:
                        g.strip('Brass' if b==2 and j%6==0 else 'Slate',p-4,4)
                g.face('Cobalt' if (i+j)%2 else 'Lichen',p,p+1,p+2,p+3)
    for j in range(1,8):
        a=pi*j/8
        g.beam('Brass',vault_point(a,-20,-.09),vault_point(a,20,-.09),.108,7)
    # Spanning tie rods below the vault, with secondary hanging ribs.
    for y in (-12,4,20):
        g.beam('Bronze',(-7.63,y,13.4),(7.63,y,13.4),.146,10)
        for s in (-1,1):
            g.beam('Gold',(s*7.63,y,13.1),(s*3.5,y,13.1),.054,6)
            g.beam('Brass',(s*3.83,y,13.34),(s*3.83,y,20.6),.072,7)
            g.beam('Bronze',(s*7.21,y,14.91),(s*4.88,y,13.4),.091,8)
        for j in range(-2,3):
            with at(g,j*2.91,y,13.39,0,True):
                g.turn('Brass',0,0,[(.237,-.226),(.309,-.18),(.309,.18),(.226,.263)],12)


def grille(g,w,z,h,lit=True):
    """Arched backlit glass and a diamond grille in local XZ."""
    r=w/2
    bottom=z
    spring=z+h-r
    g.box('Black',0,.146,(bottom+spring)/2,w+.19,.29,spring-bottom)
    arc(g,'Slate',r,r+.321,spring,1,.194,n=18)
    for j in (-1,1):
        g.box('Slate',j*(r+.145),0,(spring+bottom)*.5,.302,.38,spring-bottom+.05,0,.038)
        g.box('Brass',j*r,-.207,(spring+bottom)*.5,.055,.058,spring-bottom+.05)
    arc(g,'Gold',r-.051,r+.018,spring,1,.037,-.19,n=16)
    g.box('Brass',0,0,bottom,w+.86,.61,.19,0,.048)
    for i in range(12):
        x0=w*((i+.053)/12-.5)
        x1=w*((i+.947)/12-.5)
        top0=spring+sqrt(max(0.,r*r-x0*x0))
        top1=spring+sqrt(max(0.,r*r-x1*x1))
        mat=('Mist' if i in (3,8) else 'Opal' if i in (1,10) else 'Roof') if lit else 'Cobalt'
        g.quad(mat,(x0,-.038,bottom),(x1,-.038,bottom),(x1,-.038,top1),(x0,-.038,top0))
        g.beam('Bronze',(x0,-.102,bottom),(x0,-.102,top0),.024,5)
    dz=.56
    for i in range(int((spring-bottom)/dz)):
        for j in (-1,1):
            u=(-1 if i%2 else 1)*j
            g.beam('Brass',(u*r,-.146,bottom+i*dz),(0,-.146,bottom+(i+1)*dz),.027,5)
    with at(g,0,-.17,spring,0,True):
        g.band('Gold',0,0,r*.55,.02,.067,.069,16)
        g.turn('Jade',0,0,[(r*.21,0),(r*.24,.063),(r*.13,.149)],10)


def side_walls(g):
    for s in (-1,1):
        with at(g,s*19.73,0,0,-s*pi/2):
            for k in range(7):
                y=7.48*(k-3)
                g.box('Basalt',y,0,3.8,1.21,1.03,17.6,0,.105)
                g.box('Brass',y,-.347,7.78,1.44,1.44,.36,0,.08)
                if k<6:
                    with at(g,y+3.74,-.014):
                        arcade(g,3.7,6.7,1.29,.39,'Lichen',False)
                        for u in (-1.48,1.48):
                            with at(g,u,-.24):
                                grille(g,1.85,3.81,6.07,lit=(k%3==0 or k==2))
        for y in (-24.,-19.8):
            g.box('Slate',s*11.62,y,4.5,16.76,.791,18.88)
            if y==-19.8:
                with at(g,s*11.62,y+.48,0,pi):
                    for j in (-1,1):
                        with at(g,j*3.84,0):
                            arcade(g,3.81,5.12,1.18,.31,'Lichen',False)
                            grille(g,3.2,.94,6.82,lit=j==-s)
                    for j in (-1,0,1):
                        g.box('Slate',j*7.61,0,2.61,1.04,1.12,5.22,0,.08)
        # Segment the service aisles with dry stone walls. Two unlit breaks
        # on the west side lead into the narrow maintenance passage.
        runs=[(-13.18,-12.),(-9.,-4.),(-1.,6.77)] if s==-1 else [(-13.18,6.77)]
        for a,b in runs:
            g.box('Basalt',s*15.51,(a+b)/2,1.24,.982,b-a,6.91)
            for z,w,mat in [(.13,1.077,'Slate'),(.55,1.119,'Brass'),(3.99,1.128,'Slate'),(4.49,1.25,'Lichen')]:
                g.box(mat,s*15.51,(a+b)/2,z,w,b-a,.254,0,.047)
            for k in range(int((b-a)/1.4)):
                yy=a+.739+1.4*k
                g.box('Slate',s*15.062,yy,2.22,.19,1.319,3.1,0,.053)
                g.box('Brass',s*14.953,yy,2.38,.037,.87,.869,0,.013)
        g.box('Basalt',s*15.52,-3.2,7.63,1.,20.9,6.03)
        for y in (-10.5,-2.5,3.5):
            with at(g,s*15.01,y,0,-s*pi/2):
                grille(g,2.1,5.19,4.99,lit=y==-2.5)
        for y in (-12.408,-7.,-.16,6.55):
            with at(g,s*12,y):
                if y!=-7.:
                    arcade(g,3.33,5.26,1.21,.41,'Stone',False)
                for off in (-1,1):
                    x=3.56*off
                    g.box('Slate',x,0,2.48,.913,.923,5.76,0,.064)
                    for z,m in [(.24,'Brass'),(4.94,'Stone'),(5.24,'Brass')]:
                        g.box(m,x,0,z,1.09,1.11,.237,0,.038)
                    g.box('Bronze',x,-.469,2.62,.23,.12,4.34)
    for y in (-10.5,-2.5):
        with at(g,-15.5,y,0,pi/2):
            arcade(g,1.64,2.35,1.14,.56,'Slate',False)
            for s in (-1,1):
                g.box('Slate',s*1.56,0,1.15,.21,1.21,2.37,0,.04)
            g.box('Basalt',0,0,4.53,3.06,1.03,.27)
    g.box('Slate',-17.65,-6.49,4.56,3.76,11.63,.47)
    for y in (-12.38,-.64):
        g.box('Slate',-17.65,y,2.12,4,.753,4.32)


def emblem(g,s,r,z=0.,lit=False):
    """Repeating western three-ray sun and eastern lunar intaglio."""
    if s<0:
        g.turn('Sun' if lit else 'Gold',0,0,[(.424*r,z),(.424*r,z+.015)],18)
        for i in range(12):
            a=i*tau/12
            def p(d,t):
                return (d*r*cos(t),d*r*sin(t),z+.009)
            g.quad('Gold',p(.459,a),p(.643,a-.16),p(1. if i%3==0 else .887,a),p(.643,a+.16))
    else:
        for j in range(21):
            a=pi*j/20
            u=pi/3+a*4/3
            outer=(r*cos(u),r*sin(u),z+.015)
            inner=(r*(.5-.696*sin(a)),r*.8660254*cos(a),z+.015)
            if j==1:
                g.quad('Glow' if lit else 'Opal',lo,outer,inner)
            elif j==20:
                g.quad('Glow' if lit else 'Opal',lo,outer,li)
            elif j:
                g.quad('Glow' if lit else 'Opal',lo,outer,inner,li)
            lo,li=outer,inner
        x=.412*r
        g.quad('Mist',(x,-.27*r,z+.009),(x+.169*r,0,z+.009),(x,.27*r,z+.009),(x-.169*r,0,z+.009))


def compass(g,r,n=16):
    g.turn('Basalt',0,0,[(r,-.033),(r,.003)],64)
    for d,w,m in [(1,.032,'Brass'),(.946,.033,'Lichen'),(.908,.014,'Gold'),
                  (.752,.081,'Jade'),(.659,.014,'Gold'),(.323,.066,'Brass'),(.23,.028,'Gold')]:
        g.band(m,0,0,r*d,.003,r*w,.009,64)
    for j in range(n*2):
        a=tau*j/(n*2)
        def p(t,d,z=.016):
            return (r*d*cos(t),r*d*sin(t),z)
        tip=p(a,.88 if j%4==0 else .792 if j%2==0 else .618)
        g.quad('Marble' if j%2==0 else 'Roof',p(a,.053),p(a-pi/(n*2),.301),tip)
        g.quad('Brass',p(a,.053),tip,p(a+pi/(n*2),.301))
        g.box('Gold',*p(a,.933,.014),r*.029,r*.027,.01,a+pi/4)
    g.turn('Black',0,0,[(.173*r,.014),(.173*r,.019)],24)
    g.band('Brass',0,0,r*.132,.019,r*.04,.01,32)


def tiles(g,x0,x1,y0,y1,rng,tone):
    width,depth=x1-x0,y1-y0
    g.box('Basalt',(x1+x0)/2,(y1+y0)/2,-2.602,width,depth,5.098)
    for z,h,d,mat in [(-.43,.238,.093,'Slate'),(-.214,.067,.112,'Brass'),(-1.61,.313,.153,'Lichen')]:
        g.box(mat,(x1+x0)/2,(y1+y0)/2,z,width+d,depth+d,h,0,.026)
    nx,ny=round(width),round(depth)
    dx,dy=width/nx,depth/ny
    for i in range(nx):
        for j in range(ny):
            edge=(i in (0,nx-1) or j in (0,ny-1))
            m=rng.choice(('Slate','Lichen','Slate','Slate','Basalt') if edge else tone)
            g.box(m,x0+(i+.5)*dx,y0+(j+.5)*dy,-.062-rng.uniform(.0,.007),
                  dx-.009,dy-.009,.124,0,rng.uniform(.008,.024))


def ribbon(g,x,y,angle,length,accent='Roof',gold=True):
    with at(g,x,y,0,angle):
        g.box(accent,0,0,.001,length,.243,.008)
        for s in (-1,1):
            g.box('Brass',0,s*.17,.002,length,.047,.01)
            if gold:
                g.box('Gold',0,s*.208,.002,length,.012,.009)
        count=round(length/.58)
        for j in range(count):
            a=(j+.5)*length/count-length/2
            g.box('Brass' if j%4 else 'Marble',a,0,.008,.129,.129,.009,pi/4)


def guard(g,x,y,ang,length):
    with at(g,x,y,0,ang):
        n=max(1,round(length/2.64))
        g.box('Slate',0,0,.093,length,.251,.186,0,.027)
        g.box('Brass',0,0,.182,length,.223,.044)
        for i in range(n+1):
            u=length*(i/n-.5)
            g.box('Basalt',u,0,.41,.303,.301,.764,0,.044)
            g.box('Brass',u,0,.789,.331,.327,.123,0,.026)
            g.turn('Bronze',u,0,[(.123,.812),(.146,.883),(.058,1.014)],8)
            if i<n:
                for h,sag in ((.777,.153),(.487,.161)):
                    tube(g,'Brass',[(u+(length/n)*j/9,0,h-sag*sin(pi*j/9)) for j in range(10)],.024,5)


def statue_plinth(g):
    g.turn('Slate',0,0,[(1.377,-5.1),(1.541,-.815),(1.633,-.711),(1.644,-.242),
                      (1.538,-.123),(1.479,.109),(1.264,.31),(1.251,.689),
                      (1.327,.854),(1.4,.912),(1.4,1.)],32)
    for i in range(16):
        a=tau*i/16
        g.box('Bronze',1.253*cos(a),1.253*sin(a),.47,.119,.231,.42,a,.027)
        g.box('Gold',1.311*cos(a),1.311*sin(a),.545,.021,.096,.172,a)
    for r,z,m in [(1.49,.082,'Brass'),(1.311,.251,'Gold'),(1.302,.666,'Brass'),(1.411,.864,'Gold')]:
        g.band(m,0,0,r,z,.064,.094,32)


def floors(g,rng):
    gray=('Slate','Slate','Slate','Lichen','Lichen','Ash')
    light=('Marble','Marble','Stone','Marble','Slate','Lichen','Marble')
    tiles(g,-3,3,-26,-19,rng,gray)
    tiles(g,-16,16,-19,-13,rng,gray)
    tiles(g,-3,3,-13,-4,rng,light)
    tiles(g,-6,6,8,20,rng,gray)
    tiles(g,-19,-16,-12,-1,rng,gray)
    for a,b in [(-12,-9),(-4,-1)]:
        tiles(g,-16,-15,a,b,rng,gray)
    with at(g,0,-16):
        compass(g,2.449)
    with at(g,0,14.83):
        compass(g,3.884,24)
    for s in (-1,1):
        tiles(g,12*s-3,12*s+3,-13,6,rng,gray)
        with at(g,5.7*s,-6.2):
            statue_plinth(g)
        with at(g,12*s,4.45):
            compass(g,1.2,12)
        for y in (-17.49,-14.51):
            ribbon(g,7.1*s,y,0,10.48,'Wine' if s==-1 else 'Jade')
        ribbon(g,2.267*s,-8.5,pi/2,8.83,'Cobalt')
        ribbon(g,1.837*s,-8.5,pi/2,8.83,'Slate',False)
        for x in (10.51,13.49):
            ribbon(g,x*s,-5.58,pi/2,17.54,'Wine' if s<0 else 'Jade')
        ribbon(g,4.638*s,14,pi/2,11.91,'Jade')
        ribbon(g,4.144*s,14,pi/2,11.92,'Slate',False)
        guard(g,6*s,-13.041,0,5.92)
        guard(g,2.942*s,-8.423,pi/2,8.79)
        guard(g,9.04*s,-3.66,pi/2,18.38)
        guard(g,5.89*s,13.94,pi/2,11.92)
        guard(g,4.04*s,8.098,0,3.81)
        guard(g,3.45*s,19.927,0,4.89)
        # A matching trail leads from the transept to each sluice.
        with at(g,12*s,-16.0):
            compass(g,1.286,10)
            with at(g,0,0,.036):
                emblem(g,s,.47)
        for i in range(7):
            x=(2.884+i*1.18)*s
            g.box('Brass',x,-16,.003,.34,.34,.01,pi/4)
            g.box('Wine' if s<0 else 'Jade',x,-16,.01,.24,.24,.007,pi/4)
    # Inlaid map of the intended flow. Three suns west, two crescents east.
    with at(g,0,-8.53):
        g.turn('Basalt',0,0,[(1.579,.002),(1.579,.011)],64)
        for r,w,m in [(1.62,.078,'Gold'),(1.5,.12,'Brass'),(1.341,.032,'Ivory')]:
            g.band(m,0,0,r,.011,w,.008,64)
        for i in range(32):
            a=tau*i/32
            g.box('Black',1.441*cos(a),1.441*sin(a),.023,.081,.081,.01,a+pi/4)
        g.box('Gold',0,0,.017,.017,2.63,.01)
        for s,n in [(-1,3),(1,2)]:
            for i in range(n):
                y=(i-(n-1)/2)*.738
                with at(g,s*(.704 if n==2 else .528),y,.018):
                    emblem(g,s,.312)
    for x in (-15.98,15.98):
        guard(g,x,-16.0,pi/2,5.61)


def lift(g):
    with at(g,0,-23):
        # The cable lift has an open front and brass safety lattice at the back.
        g.box('Iron',0,0,.011,5.81,5.67,.029,0,.012)
        for x in (-1.99,-1.34,1.34,1.99):
            for i in range(36):
                g.box('Basalt',x,(i-17.5)*.145,.029,.573,.093,.012)
        for i in range(10):
            g.box('Wood',(i-4.5)*.248,0,.029,.235,5.4,.02,0,.006)
        for s in (-1,1):
            g.box('Brass',s*2.593,0,.042,.113,5.591,.031,0,.014)
            g.box('Brass',0,s*2.697,.04,5.381,.131,.03,0,.014)
            for t in (-1,1):
                x,y=s*2.921,t*2.54
                g.turn('Bronze',x,y,[(.241,0),(.234,.331),(.133,.543),(.113,3.54),(.22,3.793),(.24,4.036)],12)
                for h in (.197,.426,1.14,2.59,3.65,3.96):
                    g.band('Gold',x,y,.192 if .45<h<3.6 else .257,h,.084,.048,12)
                g.beam('Iron',(x,y,4.),(x,y,12.26),.069)
                g.beam('Brass',(x,y,2.72),(x,y*.49,3.921),.053)
            g.box('Bronze',s*2.81,0,3.988,.254,5.26,.227,0,.041)
            g.box('Slate',s*2.86,0,.234,.19,5.29,.386,0,.044)
            for z in (.44,1.064,3.38):
                g.beam('Brass',(s*2.8,-2.521,z),(s*2.8,2.521,z),.042)
            for j in range(16):
                g.beam('Brass',(s*2.8,(j-7.5)*.289,.45),(s*2.8,(j-7.5)*.289,1.053),.021,5)
            g.box('Slate',s*3.38,0,5.33,.677,6.97,14.66)
            for j in range(4):
                y=(j-1.5)*1.569
                g.turn('Roof',s*3.16,y,[(.139,-.21),(.212,.26),(.212,7.67),(.179,8.23)],12)
                for k in range(4):
                    g.band('Brass',s*3.16,y,.251,.73+k*1.74,.078,.112,12)
        for y in (-2.54,2.54):
            g.box('Brass',0,y,3.993,5.787,.21,.285,0,.03)
        for j in range(13):
            x=(j-6)*.416
            g.beam('Brass',(x,-2.826,.06),(x,-2.826,3.95),.039,6)
            g.beam('Bronze',(x,-2.826,2.89),(x+.162,-2.826,3.69),.031,6)
            g.beam('Bronze',(x,-2.826,2.89),(x-.162,-2.826,3.69),.031,6)
        for z in (.18,1.066,3.71):
            g.box('Brass',0,-2.83,z,5.777,.107,.082)
        for j in range(5):
            x=(j-2)*1.073
            g.box('Slate',x,-3.427,4,.727,.71,11.)
            g.box('Opal',x,-3.042,3,.069,.024,5.746)
        for i in range(18):
            g.box('Bronze',(i-8.5)*.29,0,4.18,.143,5.23,.089,0,.021)
        g.box('Basalt',0,0,7.33,6.711,7.81,.65)
        g.box('Mist',0,0,6.93,2.39,3.41,.073)
    with at(g,0,-19.53):
        arcade(g,3.47,3.683,1.26,.521,'Stone')
        for side in (-1,1):
            g.box('Slate',side*3.426,0,1.832,.84,1.147,3.664,0,.083)
            for z in (.18,.65,3.37):
                g.box('Brass',side*3.426,0,z,.958,1.221,.224,0,.028)


def stud(g,x,y,z,r=.051,metal='Gold'):
    g.turn(metal,x,y,[(r,z),(r,z+r*.49),(r*.708,z+r*.743)],6)


def gear(g,r,z,depth,width,count,mat,teeth=.12):
    g.band(mat,0,0,r,z,width,depth,max(24,count*2))
    for k in range(count):
        a=k*tau/count
        d=r+teeth*.32
        g.box(mat,d*cos(a),d*sin(a),z+depth*.516,teeth*1.28,r*pi/count,depth*.868,a,min(.02,depth*.14))


def flanged(g,x,y,z,r,mat='Brass',detail=False):
    g.turn(mat,x,y,[(r*.93,z-.131*r),(r*1.17,z),(r*1.19,z+.23*r),(r*.95,z+.341*r)],12)
    if detail:
        for j in range(8):
            a=tau*j/8
            stud(g,x+1.047*r*cos(a),y+1.047*r*sin(a),z+.29*r,.09*r,'Iron')


def iris(g):
    # Viewed from the lift, the throat recedes more than five metres behind the vanes.
    with at(g,0,23.42,8.77,0,True):
        g.band('Slate',0,0,9.421,-1.07,3.02,1.13,72)
        g.band('Basalt',0,0,7.319,-1.31,4.995,1.34,72)
        for d,w,z,h,m in [(9.21,.379,.021,.58,'Lichen'),(8.902,.089,.39,.226,'Brass'),
                           (8.744,.221,.316,.341,'Roof'),(8.591,.169,.493,.24,'Gold'),
                           (8.432,.997,.02,.337,'Cobalt'),(7.481,.109,.214,.69,'Gold'),
                           (7.441,.21,.684,.44,'Brass'),(7.213,.128,.539,.2,'Black'),
                           (7.118,.063,.601,.12,'Opal'),(6.611,.216,.621,.34,'Bronze'),
                           (6.366,.178,.415,.44,'Gold'),(6.233,.115,.381,.211,'Glow'),
                           (6.093,.186,.211,.267,'Jade'),(6.041,3.86,.04,.057,'Iron')]:
            g.band(m,0,0,d,z,w,h,96)
        gear(g,6.838,.318,.36,.279,96,'Brass',.188)
        # A stepped dial, its face etched with tide marks and scale subdivisions.
        for i in range(144):
            a=tau*i/144
            r=7.971
            w=.684 if i%6==0 else .437 if i%3==0 else .216
            g.box('Gold' if i%6==0 else 'Marble',(r-.3+.5*w)*cos(a),(r-.3+.5*w)*sin(a),.376,
                  w,.088 if i%3==0 else .051,.073,a)
            if i%6==0:
                g.box('Brass',8.774*cos(a),8.774*sin(a),.502,1.22,.577,.616,a,.087)
                stud(g,8.819*cos(a),8.819*sin(a),.816,.157)
                g.box('Brass',6.452*cos(a),6.452*sin(a),.815,.507,.398,.39,a,.064)
                stud(g,6.427*cos(a),6.427*sin(a),1.011,.078,'Iron')
        for i in range(12):
            a=tau*(i+.5)/12
            with at(g,8.292*cos(a),8.292*sin(a),.522,a-pi/2):
                g.turn('Brass',0,0,[(.598,-.193),(.675,0),(.556,.369)],16)
                g.turn('Black',0,0,[(.511,.36),(.473,.418)],16)
                g.band('Gold',0,0,.454,.402,.04,.085,16)
                with at(g,0,0,.428):
                    emblem(g,-1 if i%2 else 1,.356,0,True)
        for r,z,h,m in [(2.601,.391,.48,'Bronze'),(2.526,.813,.271,'Brass'),
                        (2.462,1.044,.102,'Gold'),(2.319,.347,.411,'Glow'),
                        (2.214,-2.87,3.79,'Cobalt')]:
            g.band(m,0,0,r,z,.136,h,64)
        for j in range(11):
            z=.919-.315*j
            r=2.135-.132*j
            g.band('Bronze' if j%2 else 'Jade',0,0,r,z-.398,.201,.338,48)
            g.band('Opal' if j%3==0 else 'Brass',0,0,r,z-.071,.198,.046,48)
        g.turn('Eclipse',0,0,[(1.621,-3.21),(1.621,-2.331)],48)
        g.turn('Glow',0,0,[(.24,-2.36),(.41,-2.253),(.29,-2.09),(.05,-2.01)],20)
        for j in range(24):
            a=tau*j/24
            stud(g,2.394*cos(a),2.394*sin(a),1.074,.083,'Iron')
            if j%2==0:
                g.box('Brass',2.691*cos(a),2.691*sin(a),1.083,.431,.217,.238,a,.049)
        # The regulator's hand points back to the inaccessible high gallery.
        for j in range(4):
            a=tau*j/4+pi/4
            with at(g,0,0,0,a):
                g.box('Bronze',5.061,0,1.293,5.091,.303,.268,0,.052)
                g.box('Gold',5.076,0,1.424,4.44,.088,.069)
                for x in (2.84,6.37,7.35):
                    g.turn('Brass',x,0,[(.411,.841),(.349,1.421),(.251,1.532)],12)
                    g.turn('Opal',x,0,[(.145,1.526),(.126,1.622)],10)
    # Steps and monumental uprights separate the iris from the back wall.
    for s in (-1,1):
        for i in range(5):
            x=s*(7.47+i*1.056)
            h=14.33+1.71*sin(i*1.22)
            g.box('Basalt',x,24.72,h*.5-.42,.997,2.6,h+1.78,0,.173)
            g.box('Brass',x,23.326,h-.13,1.058,.43,.31,0,.06)
            g.box('Opal',x,23.393,h-2.7,.217,.087,4.13)
            g.turn('Bronze',x,22.62,[(.446,-3.5),(.481,.32),(.378,3.51),(.412,h-1.041)],12)
            for j in range(4):
                flanged(g,x,22.62,1.12+j*3.47,.427)
        for x in (11.9,16.4):
            with at(g,s*x,24.7):
                grille(g,3.62,1.473,12.81,lit=x<15)
        # Tall counterweights sliding in axially fluted guides.
        x=9.85*s
        g.turn('Iron',x,19.25,[(1.373,-3.8),(1.451,-.26),(.96,.115),(.919,9.743),(.677,11.407)],16)
        for j in range(12):
            a=tau*j/12
            dx,dy=1.008*cos(a),1.008*sin(a)
            g.beam('Brass',(x+dx,19.25+dy,.16),(x+dx,19.25+dy,9.523),.092,7)
        for z in (.981,2.488,7.642,8.373,9.152):
            flanged(g,x,19.25,z,1.109,'Bronze')
        g.turn('Opal',x,19.25,[(.641,9.97),(.613,12.47)],16)


def pump(g,s):
    """The overflow wheels are separate from the player-sized controls."""
    with at(g,s*12,8.97,0):
        g.box('Basalt',0,1.67,4.37,7.11,2.07,17.24,0,.139)
        for q in (-1,1):
            g.box('Slate',q*3.494,-.111,4.37,1.124,2.241,15.86,0,.133)
            for z in (.42,3.54,6.75,10.36):
                g.box('Brass',q*3.494,-.111,z,1.343,2.541,.367,0,.061)
        with at(g,0,0,4.327,0,True):
            g.band('Brass',0,0,3.413,-.774,.43,.82,48)
            g.band('Jade' if s>0 else 'Wine',0,0,3.09,-.612,3.009,.311,48)
            g.band('Opal' if s>0 else 'Window',0,0,2.89,-.277,.09,.161,48)
            gear(g,2.593,-.196,.389,.269,42,'Brass',.144)
            g.band('Gold',0,0,2.418,.154,.041,.071,48)
            for i in range(12):
                a=tau*i/12
                g.box('Bronze',1.521*cos(a),1.521*sin(a),.036,1.879,.233,.346,a,.059)
                g.box('Brass',1.521*cos(a),1.521*sin(a),.198,1.541,.094,.099,a,.029)
                stud(g,2.481*cos(a),2.481*sin(a),.181,.064,'Iron')
                if i%2==0:
                    g.box('Brass',3.34*cos(a),3.34*sin(a),-.048,.463,.492,.441,a,.067)
                    stud(g,3.351*cos(a),3.351*sin(a),.159,.136)
            g.turn('Bronze',0,0,[(.933,-.632),(.987,.164),(.782,.419),(.749,.572)],24)
            g.turn('Black',0,0,[(.631,.54),(.621,.632)],24)
            g.band('Gold',0,0,.779,.561,.124,.081,24)
            emblem(g,s,.523,.644,True)
        for t in (-1,1):
            x=t*2.667
            g.turn('Roof',x,-1.174,[(.433,-2.31),(.449,.41),(.381,6.79),(.462,9.87),(.236,10.431)],14)
            for j in range(5):
                flanged(g,x,-1.174,.67+1.84*j,.427,'Brass',j%2==0)
            # A mercury gauge sits behind articulated guard rails.
            g.turn('Opal' if s>0 else 'Window',x,-1.57,[(.128,1.09),(.128,6.047)],10)
            for j in range(13):
                z=1.279+.36*j
                g.box('Iron',x,-1.763,z,.342 if j%3 else .611,.071,.049)
            tube(g,'Bronze',[(x,-1.174,8.649),(x,-1.27,9.051),(x,-1.54,9.404),
                             (x,-1.99,9.554),(x,-8.1,9.554)],.39,12)


def pipes(g):
    # Mirror the main pressure lines, their stems only cross the public aisles overhead.
    for s in (-1,1):
        pump(g,s)
        for j in range(3):
            x=s*(5.432+j*.662)
            z=10.38+j*.83
            r=[.377,.231,.176][j]
            path=[(x,-19.947,-1.9),(x,-19.947,z-1.2)]
            for k in range(1,10):
                a=k*pi/18
                path.append((x,-18.747-1.2*cos(a),z-1.2+1.2*sin(a)))
            path.append((x,19.71,z))
            for k in range(1,10):
                a=k*pi/18
                path.append((x,19.71+1.2*sin(a),z-1.2+1.2*cos(a)))
            path.append((x,20.91,-3.87))
            tube(g,'Bronze' if j!=1 else 'Roof',path,r,14)
            for k in range(9):
                with at(g,x,-16.+4*k,z,0,True):
                    flanged(g,0,0,0,r,'Brass',j==0 and k%2==0)
        for y in (-11.08,-2.68,5.426,13.58):
            x=s*(6.498 if y>10 else 5.432)
            # Return branches drop from above into the cistern.
            t=[(x,y,-4.62),(x,y,6.879)]
            for k in range(1,9):
                a=k*pi/16
                t.append((x+s*(.831-.831*cos(a)),y,6.879+.831*sin(a)))
            t.append((s*8.284,y,7.71))
            tube(g,'Roof',t,.321,12)
            for j in range(6):
                flanged(g,x,y,-.913+j*1.401,.339,'Bronze')
            g.turn('Brass',x,y,[(.467,-1.99),(.411,-.19),(.365,.593)],12)
            g.band('Opal',x,y,.424,.423,.067,.088,14)
            for t in (-1,1):
                offset=y+.521*t
                g.beam('Bronze',(x,offset,-2.363),(x,offset,7.731),.076,7)
        # Small paired pipes along the base of the outer service wall.
        for z in (.603,.922):
            if s>0:
                g.beam('Bronze',(s*14.958,-12.92,z),(s*14.958,5.963,z),.127,10)
            else:
                for a,b in [(-8.99,-4.09),(-.992,5.963)]:
                    g.beam('Bronze',(s*14.958,a,z),(s*14.958,b,z),.127,10)
        for z in (.615,1.3,2.282):
            g.beam('Roof',(s*8.75,-13.426,z),(s*8.75,5.957,z),.119,9)
        # Vault arch behind the pump wheels.
        with at(g,s*12,8.51):
            arcade(g,3.71,7.75,1.09,.441,'Lichen',False)
    for j in range(4):
        x=-18.69+j*.296
        g.beam('Bronze' if j%2==0 else 'Roof',(x,-11.963,3.824),(x,-1.033,3.824),.126,9)
        for y in (-10.52,-8.113,-3.47):
            with at(g,x,y,3.824,0,True):
                flanged(g,0,0,0,.147,'Brass')


def gatehouse(g,s):
    with at(g,12*s,-7):
        arcade(g,2.4,4.63,1.22,.532,'Porphyry' if s<0 else 'Roof')
        for k in (-1,1):
            for z,w,h,d,m in [(.741,1.028,1.546,1.241,'Slate'),
                               (1.68,1.131,.184,1.374,'Brass'),
                               (3.26,.958,2.916,1.091,'Lichen'),
                               (4.681,1.074,.292,1.28,'Brass'),
                               (5.573,.981,1.417,1.039,'Basalt')]:
                g.box(m,2.653*k,0,z,w,d,h,0,.068)
            for j in (-1,1):
                g.turn('Bronze',k*2.234,j*.64,[(.15,-.15),(.146,9.38)],10)
                for z in (.326,1.71,4.41,6.78,8.83):
                    flanged(g,k*2.234,j*.64,z,.173,'Brass')
                g.box('Brass',k*2.654,j*.625,3.177,.571,.195,2.191,0,.064)
                g.box('Cobalt',k*2.654,j*.712,3.177,.419,.106,2.03,0,.039)
                for z in (2.36,3.18,3.99):
                    g.box('Gold',k*2.654,j*.786,z,.119,.079,.427,0,.037)
            g.beam('Iron',(k*1.75,0,4.38),(k*1.75,0,11.91),.071,8)
            with at(g,k*1.75,0,10.06,0,True):
                gear(g,.611,-.291,.507,.133,20,'Bronze',.071)
                for i in range(4):
                    g.box('Brass',0,0,-.059,1.122,.092,.162,i*pi/4)
                g.turn('Brass',0,0,[(.242,-.398),(.252,.31),(.147,.422)],12)
        for h,m in [(9.24,'Brass'),(10.07,'Iron'),(10.96,'Brass')]:
            g.box(m,0,0,h,6.37,.55,.33,0,.041)


def portcullis(g,s):
    # The portcullis translates in its entirety, with a clear sill after a 5m lift.
    color='Wine' if s<0 else 'Jade'
    for j in (-1,1):
        g.box('Iron',2.069*j,0,2.292,.23,.374,4.7,0,.053)
        g.box('Brass',2.049*j,0,2.35,.073,.425,4.444,0,.031)
    for h,d,m in [(.11,.262,'Brass'),(.32,.157,'Iron'),(1.031,.164,'Brass'),
                  (3.758,.115,'Brass'),(4.357,.138,'Iron'),(4.566,.239,'Bronze')]:
        g.box(m,0,0,h,4.186,.331,d,0,.046)
    g.box('Basalt',0,0,.683,4.103,.229,.622,0,.034)
    for i in range(-6,7):
        x=i*.291
        g.turn('Bronze',x,0,[(.038,.98),(.054,1.383),(.036,2.851),(.049,4.386)],7)
        for z in (1.26,3.527):
            g.turn('Brass',x,0,[(.083,z-.126),(.117,z),(.063,z+.178)],6)
        g.box(color,x,0,.653,.234,.271,.451,0,.028)
        if i%2==0:
            g.box('Gold',x,0,.654,.107,.311,.197,0,.021)
        if i!=6:
            for u in (0,1):
                g.beam('Gold',(x+.291*u,0,3.793),(x+.291*(1-u),0,4.339),.023,5)
    for k in (-1,1):
        with at(g,0,.03*k,2.29,pi if k>0 else 0,True):
            g.turn('Bronze',0,0,[(.903,.012),(.933,.107),(.893,.159)],36)
            g.turn(color,0,0,[(.834,.16),(.792,.211)],32)
            g.band('Gold',0,0,.886,.159,.046,.073,36)
            g.band('Brass',0,0,.621,.21,.041,.065,32)
            g.turn('Black',0,0,[(.526,.21),(.521,.233)],28)
            emblem(g,s,.446,.238,True)
            for j in range(16):
                a=tau*j/16
                stud(g,.713*cos(a),.713*sin(a),.216,.045)
                g.box('Brass',1.046*cos(a),1.046*sin(a),.101,.312,.084,.075,a,.026)
        for i in range(6):
            a=i*pi/3
            cx=1.398*k+.218*cos(a)
            cz=2.282+.584*sin(a)
            g.beam('Gold',(cx,0,cz),(1.398*k+.218*cos(a+pi/3),0,2.282+.584*sin(a+pi/3)),.027,6)
        for z in (.165,.989,3.745,4.532):
            for x in (-1.896,1.896,-.73,.73):
                with at(g,x,k*.172,z,pi if k>0 else 0,True):
                    stud(g,0,0,0,.073)
    g.finish('WestGate' if s<0 else 'EastGate',(12*s,-10,-68))


def bridge(g):
    g.box('Basalt',0,0,-.45,3.89,11.911,.627,0,.044)
    for j in range(24):
        y=(j-11.5)*.4985
        g.box('Slate',0,y,-.091,3.773,.484,.166,0,.019)
        for s in (-1,1):
            g.box('Iron',1.537*s,y,-.009,.536,.412,.029,0,.011)
            for k in range(4):
                g.box('Brass',s*1.537,y+(k-1.5)*.087,.009,.493,.036,.014)
            if j%3==0:
                g.box('Brass',s*.305,y,.006,.557,.087,.012,-s*.48)
    for s in (-1,1):
        g.box('Brass',s*1.179,0,.014,.047,11.934,.019)
        g.box('Brass',s*1.912,0,-.248,.203,11.977,.473,0,.023)
        g.box('Opal',s*1.932,0,-.529,.169,11.834,.069)
        g.box('Iron',s*1.944,0,-.763,.149,11.936,.181)
        for j in range(7):
            y=(j-3)*1.918
            g.turn('Brass',s*1.957,y,[(.123,-.797),(.144,.1),(.093,.171),(.061,.912),(.082,1.001)],8)
            g.turn('Opal',s*1.957,y,[(.076,.95),(.085,1.07),(.034,1.109)],8)
            if j<6:
                for j0 in range(4):
                    g.beam('Brass',(s*1.946,y+j0*.479,-.17 if j0%2 else -.74),
                           (s*1.946,y+(j0+1)*.479,-.74 if j0%2 else -.17),.038,6)
        for z,m,r in [(.19,'Bronze',.044),(.531,'Brass',.034),(.957,'Bronze',.069)]:
            g.beam(m,(s*1.957,-5.774,z),(s*1.957,5.774,z),r,8)
        for y in (-4.7,4.7):
            with at(g,s*1.892,y,-.38,-s*pi/2,True):
                gear(g,.469,-.046,.226,.121,18,'Bronze',.087)
                g.turn('Brass',0,0,[(.195,0),(.195,.244),(.07,.33)],10)
                for i in range(3):
                    g.box('Brass',0,0,.096,.883,.11,.134,i*pi/3)
    g.finish('VaultBridge',(0,-1,-68))


def lever(g,x,y,a,code):
    # Polished brass dogleg and ratchet, assembled around the pivot pin.
    with at(g,x,y,0,a):
        g.turn('Bronze',0,0,[(.389,-.021),(.403,.095),(.331,.169),(.232,.217),(.218,.736),(.327,.793)],12)
        for h,r in [(.127,.376),(.244,.261),(.624,.257),(.779,.321)]:
            g.band('Gold',0,0,r,h,.047,.043,12)
        for j in range(8):
            t=tau*j/8
            g.box('Cobalt',.214*cos(t),.214*sin(t),.44,.051,.079,.331,t,.018)
        g.box('Brass',0,0,.835,.687,.631,.14,0,.041)
        g.box('Black',0,0,.909,.58,.526,.067,0,.026)
        for s in (-1,1):
            g.box('Bronze',.194*s,0,1.007,.108,.461,.266,0,.049)
            with at(g,.24*s,0,1.058,s*pi/2,True):
                gear(g,.156,0,.067,.074,14,'Gold',.021)
                g.turn('Iron',0,0,[(.086,-.06),(.078,.113),(.041,.141)],10)
            g.beam('Gold',(.077*s,0,1.07),(.077*s,-.212,1.39),.032,7)
            g.beam('Gold',(.19*s,-.211,1.39),(.253*s,-.211,1.39),.068,9)
        g.beam('Red' if code<0 else 'Jade' if code==1 else 'Roof',
               (-.226,-.211,1.39),(.226,-.211,1.39),.077,14)
        g.box('Brass',0,-.287,.702,.349,.068,.313,0,.026)
        g.box('Black',0,-.336,.701,.298,.051,.264,0,.024)
        with at(g,0,-.369,.705,0,True):
            if code in (-1,1):
                emblem(g,code,.108,0,True)
            elif code==2:
                for i in (-1,0,1):
                    g.box('Opal',.073*i,0,.011,.041,.201,.023)
            else:
                for s in (-1,1):
                    g.box('Window',s*.049,.04,.011,.149,.044,.022,-s*.718)
                g.box('Window',0,-.021,.011,.043,.171,.024)


def valve(g,s):
    color='Wine' if s<0 else 'Jade'
    letter='Window' if s<0 else 'Opal'
    with at(g,s*12,4.45):
        g.turn('Bronze',0,0,[(.61,.035),(.633,.136),(.539,.241),(.39,.334),(.359,.917),(.48,1.368)],24)
        g.turn('Iron',0,0,[(.414,.306),(.43,.386),(.427,.845),(.389,.93)],16)
        for z,r,m in [(.152,.619,'Gold'),(.341,.464,'Brass'),(.414,.462,'Gold'),(.755,.452,'Brass'),(.896,.481,color)]:
            g.band(m,0,0,r,z,.069,.059,24)
        for i in range(12):
            a=tau*i/12
            stud(g,.56*cos(a),.56*sin(a),.166,.042,'Black')
            g.box('Brass',.431*cos(a),.431*sin(a),.641,.058,.054,.355,a,.011)
        tube(g,'Roof',[(0,0,1.15),(0,.247,1.02),(0,.43,.74),(0,.524,.416),(0,.558,-.233)],.242,12)
        with at(g,0,0,1.32,0,True):
            flanged(g,0,-.707,-.41,.26,'Bronze')
            g.turn('Bronze',0,0,[(.401,-.417),(.558,-.292),(.617,.047),(.594,.138)],28)
            g.band('Gold',0,0,.616,.114,.062,.072,36)
            g.turn('Black',0,0,[(.545,.136),(.545,.194)],32)
            g.band(color,0,0,.531,.181,.166,.047,32)
            for j in range(4):
                a=3*pi/8-j*pi/2
                g.box(letter,.453*cos(a),.453*sin(a),.238,.121,.053,.024,a)
        # Sight glass and scale behind the wheel.
        for k in (-1,1):
            x=.513*k
            g.turn('Brass',x,.313,[(.167,.13),(.151,.217),(.085,1.96),(.139,2.081)],10)
            g.turn(letter,x,.308,[(.095,1.311),(.113,1.921)],10)
            for j in range(4):
                g.band('Bronze',x,.311,.132,j*.187+1.33,.047,.043,10)
        g.beam('Brass',(-.543,.31,2.069),(.543,.31,2.069),.075,8)


def resonator(g):
    # A choir of seven organ pipes holds the original drop in suspension.
    with at(g,0,17.5):
        g.turn('Slate',0,0,[(.829,.014),(.829,.176),(.766,.218),(.729,.322),(.538,.414)],28)
        g.turn('Cobalt',0,0,[(.518,.407),(.434,.552),(.398,.733),(.564,.888),(.572,.972)],24)
        for z,r,m in [(.148,.831,'Brass'),(.293,.74,'Gold'),(.444,.509,'Brass'),(.622,.441,'Opal'),(.936,.603,'Gold')]:
            g.band(m,0,0,r,z,.068,.051,28)
        for j in range(7):
            a=(j-3)*.36
            x,y=.569*sin(a),.583*cos(a)
            top=1.907+.081*(j-2)**2
            g.turn('Bronze',x,y,[(.082,.317),(.091,.515),(.072,top-.073),(.103,top)],10)
            for z in (.911,top-.207,top-.038):
                g.band('Gold',x,y,.101,z,.049,.044,10)
            g.box('Black',x,y-.079,top-.359,.065,.019,.153)
            g.turn('Opal',x,y,[(.077,top),(.056,top+.021)],10)
        for j in range(43):
            a=j*tau/43
            g.turn('Window' if j%7 else 'Opal',.697*cos(a),.697*sin(a),[(.022,.253),(.018,.371)],7)
        g.turn('Gold',0,0,[(.128,.96),(.172,1.056),(.309,1.109),(.34,1.148)],24)
        g.turn('Opal',0,0,[(.209,1.144),(.287,1.18),(.14,1.201)],24)
        g.turn('Glow',0,-.091,[(.034,1.321),(.101,1.367),(.127,1.461),(.101,1.563),(.019,1.721),(.003,1.86)],20)
        with at(g,0,-.067,1.533,0,True):
            g.band('Brass',0,0,.479,-.058,.026,.111,40)
            g.band('Gold',0,0,.436,-.014,.017,.041,40)
            for j in range(16):
                a=tau*j/16
                g.box('Brass',.517*cos(a),.517*sin(a),0,.106 if j%4 else .22,.031,.036,a)
        for s in (-1,1):
            g.turn('Brass',s*.513,0,[(.056,.966),(.039,1.427),(.081,1.533),(.042,1.597)],9)


def register(g):
    # The scratched two-page ledger. Its dotted proportions repeat the flow code.
    with at(g,-18.,-5.8,0,pi/2):
        g.box('Wood',0,0,.846,1.38,.744,.128,0,.031)
        for s in (-1,1):
            g.box('Brass',s*.591,0,.862,.042,.778,.128)
            for j in (-1,1):
                g.turn('Bronze',s*.557,j*.284,[(.071,0),(.071,.128),(.048,.19),(.04,.694),(.089,.786)],8)
            g.box('Wine',s*.211,0,.941,.418,.619,.061,0,.021)
            g.box('Salt',s*.207,0,.978,.39,.574,.045,0,.012)
            g.box('Ivory',s*.204,0,1.003,.38,.567,.012)
            for j in range(8):
                g.box('Ash',s*.204,.202-.031*j,1.013,.237+.051*sin(j*2),.006,.004)
            for i in range(3 if s<0 else 2):
                g.turn('Red' if s<0 else 'Jade',s*.203+.073*(i-(1 if s<0 else .5)),-.191,
                       [(.022,1.008),(.019,1.022)],8)
        g.box('Gold',0,0,.997,.031,.594,.031)
        g.turn('Cobalt',.509,.151,[(.076,.918),(.083,1.032),(.049,1.051),(.052,1.086)],10)
        g.beam('Gold',(.501,.143,1.055),(.737,.226,1.386),.008,6)
        for j in range(15):
            u=j/14
            z=1.168+.222*u
            x=.584+.165*u
            g.beam('Ivory',(x,.19,z),(x+.071*sin(pi*u),.177,z+.087),.012,4)


def lamp(g,x,y,z,teal=False,scale=1.,post=None,ceiling=None):
    """Sealed lamp with a cast crown, raised ribs and fluted foot."""
    def profile(mat,coords):
        g.turn(mat,x,y,[(r*scale,z+h*scale) for r,h in coords],10)
    metal='Roof' if teal else 'Bronze'
    profile(metal,[(.056,-.51),(.081,-.44),(.119,-.39),(.229,-.322),(.244,-.254)])
    profile('Opal' if teal else 'Window',[(.142,-.261),(.157,-.152),(.181,.16),(.128,.242)])
    profile(metal,[(.241,.204),(.26,.252),(.189,.262),(.071,.382),(.056,.476)])
    profile('Gold',[(.071,.362),(.1,.424),(.059,.468)])
    for h in (-.269,.19):
        profile('Brass',[(.218,h),(.23,h+.049)])
    for j in range(5):
        a=tau*j/5
        def q(d,h):
            return x+d*scale*cos(a),y+d*scale*sin(a),z+scale*h
        g.beam('Brass',q(.181,-.267),q(.215,.236),.018*scale,5)
        g.beam('Gold',q(.211,.251),q(.061,.394),.013*scale,4)
    if post is not None:
        foot=z-.424*scale
        g.turn('Bronze',x,y,[(.208*scale,post),(.225*scale,post+.119*scale),
                             (.09*scale,post+.191*scale),(.065*scale,foot),(.111*scale,foot+.052*scale)],10)
        g.band('Gold',x,y,.098*scale,foot-.072*scale,.041*scale,.078*scale,10)
    if ceiling is not None:
        g.beam('Brass',(x,y,z+.386*scale),(x,y,ceiling),.024*scale,6)
        for i in range(3):
            h=z+(.533+.137*i)*scale
            if h<ceiling:
                g.turn('Brass',x,y,[(.051*scale,h),(.065*scale,h+.039*scale),(.042*scale,h+.082*scale)],6)


def chandelier(g,x,y,z,scale,teal,ceiling):
    with at(g,x,y,z):
        lamp(g,0,0,0,teal,scale*1.63)
        s=scale
        for r,h,w,m in [(.823,-.426,.071,'Bronze'),(.794,-.343,.041,'Gold'),
                        (.741,-.581,.031,'Brass'),(.953,.783,.042,'Brass'),
                        (1.004,.914,.067,'Bronze'),(.989,.977,.021,'Gold')]:
            g.band(m,0,0,r*s,h*s,w*s,.062*s,32)
        for j in range(10):
            a=tau*j/10
            def q(r,h):
                return r*s*cos(a),r*s*sin(a),h*s
            tube(g,'Brass',[q(.04,1.67),q(.68,1.46),q(.956,.947),q(.896,.631),
                            q(.773,-.437),q(.494,-.754),q(.18,-.807),q(.034,-.757)],.029*s,5)
            g.beam('Gold',q(.982,.92),q(.779,-.35),.019*s,5)
            g.turn('Opal' if teal else 'Window',.767*s*cos(a),.767*s*sin(a),
                   [(.028*s,-.641*s),(.072*s,-.51*s),(.061*s,-.43*s)],7)
            if not j%2:
                g.beam('Bronze',q(.939,.94),q(.131,2.887),.022*s,5)
        g.turn('Brass',0,0,[(.118*s,1.427*s),(.074*s,1.893*s),(.181*s,2.71*s),(.081*s,3.022*s)],10)
        g.beam('Bronze',(0,0,2.87*s),(0,0,ceiling-z),.043*s)
        for i in range(max(0,min(13,int((ceiling-z-3.05*s)/(.316*s))))):
            h=(3.19+i*.316)*s
            with at(g,0,0,h,i*pi/2,True):
                tube(g,'Brass',[(.106*s*cos(tau*j/10),.228*s*sin(tau*j/10),0) for j in range(11)],.028*s,4)


def lamps(g):
    chandelier(g,0,-15.2,6.64,1.029,True,22.53)
    chandelier(g,0,-5.9,9.1,1.471,True,22.53)
    chandelier(g,0,5.25,11.72,1.44,False,22.53)
    lamp(g,-18.47,-5.73,2.08,False,.763,None,4.2)
    for y in (-10.72,-2.2):
        lamp(g,-17.51,y,3.34,True,.863,None,4.23)
    for s in (-1,1):
        lamp(g,s*2.837,-22.12,1.76,False,.70,.379)
        chandelier(g,s*7.63,-15.91,3.75,.739,False,10.841)
        lamp(g,s*15.95,-16.83,2.57,True,1.019,.05)
        lamp(g,s*2.934,-12.39,1.46,False,.956,.036)
        lamp(g,s*4.32,-7.92,2.05,False,1.016,-4.3)
        lamp(g,s*5.63,-4.62,5.34,True,.913,None,10.402)
        lamp(g,s*9.139,-8.07,1.78,False,.756,.021)
        lamp(g,s*12,-10.7,5.84,True,1.186,None,12.648)
        chandelier(g,s*12,-2.8,4.17,.739,False,12.627)
        lamp(g,s*14.473,5.48,5.82,s<0,1.206,None,11.642)
        lamp(g,s*5.43,2.55,1.83,True,1.16,-4.58)
        lamp(g,s*2.79,8.026,1.479,False,1.014,.042)
        chandelier(g,s*5.794,13.69,3.67,.714,False,10.875)
        lamp(g,s*6.56,19.43,5.18,True,1.17,None,11.709)
        # Balancing pin lights around the basin, with the same finish as the gates.
        for y in (-11.67,-3.41,4.84,12.91):
            lamp(g,s*7.02,y,2.94,False,.694,None,7.073)


def bindery(g,rng):
    # A place to hide unsold records. All shelving is set back from the
    # passage and its bulkhead doors, so the map stays open in both directions.
    with at(g,-19.51,-6.51,0,pi/2):
        for h in (.21,.905,1.577,2.251,2.946,3.649):
            g.box('Wood',0,0,h,8.91,.732,.112,0,.029)
            g.box('Brass',0,-.376,h,8.84,.027,.038)
        for i in range(-3,4):
            g.box('Wood',i*1.479,0,1.94,.143,.754,3.68,0,.04)
            for z in (.44,1.448,2.871,3.47):
                g.box('Bronze',i*1.479,-.398,z,.163,.067,.176,0,.022)
        for bay in range(6):
            for row in range(5):
                h=[.261,.963,1.633,2.304,2.999][row]
                x0=(bay-3)*1.479+.087
                mode=(bay*3+row*7)%9
                if mode<5:
                    t=x0+.035
                    while t<x0+1.18:
                        w=rng.uniform(.116,.234)
                        r=rng.uniform(.289,.519)
                        y=rng.uniform(-.365,-.248)
                        m=rng.choice(('Roof','Bronze','Wine','Wood','Lichen','Cobalt','Porphyry'))
                        g.box(m,t+w*.5,y+.206,h+r*.5,w-.013,.412,r,0,.011)
                        if rng.random()<.8:
                            g.box('Salt',t+w*.5,y-.006,h+r*.641,w*.62,.018,r*.223)
                            g.box('Brass',t+w*.5,y-.009,h+.065,w*.95,.024,.024)
                        t+=w
                elif mode<7:
                    for j in range(7):
                        x=x0+.159+.253*(j%4)+.126*(j//4)
                        y=rng.uniform(-.397,-.267)
                        z=h+.119+.201*(j//4)
                        with at(g,x,y,z,0,True):
                            g.turn('Salt',0,0,[(.095,-.441),(.098,.008),(.081,.021)],8)
                            g.turn('Wood',0,0,[(.041,.016),(.037,.028)],7)
                elif mode==7:
                    g.box('Wood',x0+.698,0,h+.197,1.21,.63,.394,0,.029)
                    g.box('Brass',x0+.698,0,h+.386,1.245,.666,.079,0,.023)
                    g.box('Gold',x0+.698,-.359,h+.29,.107,.082,.127)
                else:
                    for j in range(3):
                        x=x0+.23+j*.396
                        g.turn('Roof' if j%2 else 'Slate',x,0,[(.107,h),(.162,h+.13),(.128,h+.268),
                                                          (.067,h+.301),(.067,h+.386),(.084,h+.391)],8)
                        g.turn('Gold',x,0,[(.086,h+.38),(.081,h+.404)],8)
    # Drain plaques on the wall at the back of the gate. A second reading
    # of the mosaic is available to players using the maintenance route.
    with at(g,-16.03,-6.42,0,-pi/2):
        g.box('Stone',0,0,1.73,3.51,.162,2.13,0,.083)
        g.box('Basalt',0,-.119,1.73,3.26,.13,1.873,0,.051)
        for j in (-1,1):
            g.box('Gold',j*1.591,-.19,1.73,.037,.03,1.79)
            g.box('Gold',0,-.19,1.73+j*.858,3.18,.031,.036)
        for x,count,sign in [(-.791,3,-1),(.791,2,1)]:
            for k in range(count):
                with at(g,x,-.193,1.73+.532*(k-(count-1)/2),0,True):
                    g.band('Brass',0,0,.243,0,.031,.043,16)
                    emblem(g,sign,.178,.023,True)
        for j in range(18):
            x0=.31*sin(j*pi/9)
            h=1.73+.694*cos(j*pi/9)
            g.box('Brass',x0,-.198,h,.046,.048,.083)
    for x,y in [(-19.083,-11.481),(-19.083,-1.509),(-16.005,-6.857)]:
        g.turn('Roof',x,y,[(.219,0),(.304,.214),(.338,.482),(.268,.594),(.184,.69),(.18,.813)],12)
        g.band('Brass',x,y,.217,.754,.047,.082,12)
    for j in range(17):
        a=rng.uniform(-.41,.51)
        with at(g,-18.462+rng.random()*1.521,-8.514+rng.random()*5.136,.014+j*.00037,a):
            g.box('Salt' if j%3 else 'Ivory',0,0,.002,.199,.291,.003)
            for k in range(4):
                g.box('Ash',0,.081-k*.021,.005,.111+.031*sin(1.728*k+j),.006,.002)


def banner(g,x,y,z,width,length,s,rng):
    # The same dye on the clock and its sluice has soaked into these streamers.
    phase=rng.uniform(0,tau)
    with at(g,x,y,z):
        g.beam('Brass',(-width*.64,0,0),(width*.64,0,0),.068)
        for j in (-1,1):
            g.beam('Bronze',(j*width*.54,0,0),(j*width*.54,.043,1.137),.043)
        def point(u,v):
            hem=1-.124*abs(2*u-1)-.049*(.5+.5*sin(47*u+phase))
            along=sin(u*pi)*.15*sin(v*8.2+phase)
            return ((u-.5)*width+s*(.226*v*v+along),
                    -.051+.157*sin(4*pi*u+v*3+phase)*(.4+.6*v)+.211*sin(v*5)*v,
                    -length*hem*v)
        for j in range(25):
            v=j/24
            for i in range(21):
                u=i/20
                p=g.points([point(u,v)])
                if i and j:
                    color='Wine' if s<0 else 'Jade'
                    if i in (2,19) or j in (2,22):
                        color='Brass'
                    elif i in (3,18) or j in (3,21):
                        color='Canvas' if s<0 else 'Roof'
                    elif abs(i-10.5)+abs(j-12.5)*1.5 in (5.25,6.25,1.25):
                        color='Gold'
                    g.face(color,p-22,p-1,p,p-21)
        for i in range(12):
            u=i/11
            d,e,f=point(u,.992)
            g.beam('Brass',(d,e,f),(d+.027,e,f-rng.uniform(.127,.251)),.012,4)


def lantern_window(g):
    # The lift has an illuminated clerestory. From the far end of the nave it
    # shows the way home even when the water hides the floor pattern.
    with at(g,0,-20.891,12.829,pi,True):
        for r,z,h,m in [(5.31,-.341,.565,'Lichen'),(5.12,.207,.197,'Brass'),(4.96,.242,.226,'Slate'),
                        (4.78,.211,.331,'Gold'),(4.58,.19,.241,'Basalt')]:
            g.band(m,0,0,r,z,.228,h,64)
        g.turn('Basalt',0,0,[(4.612,-.197),(4.612,-.061)],64)
        for k in range(16):
            a=tau*k/16
            with at(g,0,0,0,a):
                g.box('Brass',2.519,0,.019,3.869,.109,.221,0,.027)
                g.box('Gold',4.844,0,.494,.55,.451,.261,0,.067)
                stud(g,4.85,0,.622,.103)
                with at(g,0,0,0,pi/16):
                    for j in range(15):
                        t=j/14
                        d=1.112+3.027*t
                        w=.048+.392*sin(pi*t)
                        p=g.points([(d,-w,.009),(d,w,.009)])
                        if j:
                            g.face('Opal' if k%4==0 else 'Jade' if k%2 else 'Window',p-2,p,p+1,p-1)
                    g.band('Brass',3.716,0,.329,.041,.056,.112,16)
                    g.turn('Mist',3.716,0,[(.151,.05),(.114,.111)],10)
        g.turn('Bronze',0,0,[(1.26,-.24),(1.21,.089),(.98,.313)],24)
        g.band('Gold',0,0,1.002,.293,.094,.084,24)
        g.turn('Cobalt',0,0,[(.896,.278),(.881,.366)],24)
        emblem(g,1,.618,.381,True)
    with at(g,0,-21.397,0,pi):
        arcade(g,6.732,11.637,1.187,.582,'Stone',False)
        for s in (-1,1):
            g.box('Slate',6.821*s,0,10.632,1.37,2.59,4.391,0,.103)
            g.box('Brass',6.821*s,0,11.643,1.722,2.78,.362,0,.061)


def drain(g,x,y,a,active):
    # Cast iron drain with a scalloped sill and two nested bars.
    with at(g,x,y,1.93,a,True):
        g.turn('Slate',0,0,[(.839,-.047),(.783,.128),(.747,.17)],16)
        g.turn('Black',0,0,[(.637,.164),(.637,.198)],16)
        g.band('Bronze',0,0,.674,.147,.061,.103,20)
        g.band('Opal' if active else 'Brass',0,0,.558,.191,.027,.039,20)
        for k in range(-3,4):
            h=sqrt(.531**2-(.148*k)**2)
            g.box('Brass',.148*k,0,.251,.051,2*h,.074,0,.014)
        for k in range(8):
            t=k*tau/8
            stud(g,.715*cos(t),.715*sin(t),.171,.039,'Gold')


def finishing(g,rng):
    lantern_window(g)
    for s in (-1,1):
        banner(g,s*6.246,-11.563,10.617,1.49,5.894,s,rng)
        banner(g,s*6.293,11.46,10.669,1.75,6.828,s,rng)
        banner(g,s*14.136,6.238,8.474,.94,5.241,s,rng)
        for y in (-16.82,-8.082,.376,8.738,16.826):
            with at(g,s*7.297,y,0,pi/2):
                # The pointed lattice under the gallery spans.
                for h,r,mat in [(6.542,.063,'Brass'),(6.683,.022,'Gold')]:
                    g.beam(mat,(-2.68,0,h),(2.68,0,h),r)
                for j in range(9):
                    x=(j-4)*.491
                    g.beam('Bronze',(x,0,6.59),(x+.391,0,7.358),.038,6)
                    g.beam('Bronze',(x,0,6.59),(x-.391,0,7.358),.038,6)
        for y in (-14.54,-5.79,2.146,10.144,18.41):
            # High wall straps carry the overhead load above the gallery.
            g.beam('Brass',(s*7.733,y,13.254),(s*3.609,y,19.567),.123,7)
        # Drain inspection panels on the galleries.
        for y in ((-11.09,-5.291,-2.79,1.71,4.21) if s>0 else (-5.291,1.71,4.21)):
            drain(g,14.947*s,y,-s*pi/2,y<0)
        for z in (2.,1.53,1.03):
            for k in range(9):
                x=s*(10.223+.401*k)
                g.box('Brass',x,-18.947,z,.357,.134,.246,0,.027)
        for j in range(16):
            x=s*(4.543+.672*j)
            g.box('Slate',x,-19.205,.981,.642,.347,1.821,0,.071)
        for y in (-10.96,-7.91,-5.279,-2.478,.91,3.16):
            # Each pressure manifold has an access hatch between its uprights.
            if abs(y+7)<1.3:
                continue
            with at(g,s*8.571,y,0,s*pi/2):
                g.box('Brass',0,0,1.72,.91,.224,1.526,0,.056)
                g.box('Black',0,-.129,1.721,.783,.131,1.367,0,.036)
                for j in range(9):
                    g.box('Bronze',0,-.223,1.199+j*.121,.646,.069,.061)
        # Inlet pipes cross under the elevated sanctuary. Their outlet grilles
        # catch the reflection directly ahead of the bridge's approach.
        for x in (2.831,4.303,5.539):
            with at(g,x*s,7.94,-.783,0,True):
                g.turn('Black',0,0,[(.521,-.136),(.573,.114)],16)
                g.band('Bronze',0,0,.609,.071,.119,.181,20)
                g.band('Gold',0,0,.512,.224,.046,.068,16)
                for k in range(-2,3):
                    h=sqrt(.446**2-(.143*k)**2)
                    g.box('Brass',.143*k,0,.206,.051,2*h,.092,0,.017)
        # The bridge slides against four guide shoes. Each is mounted outside
        # the moving envelope and the player volume.
        for y in (-3.449,7.392):
            x=2.652*s
            g.turn('Iron',x,y,[(.325,-4.97),(.369,-1.02),(.307,.181),(.248,.521)],16)
            g.turn('Bronze',x,y,[(.241,.487),(.279,.649),(.229,.723)],12)
            g.band('Opal',x,y,.253,.475,.041,.077,12)
            for h in (-2.717,-1.272,-.572,.103):
                flanged(g,x,y,h,.327,'Brass',h==.103)
            with at(g,x,y,.22,0,True):
                gear(g,.348,-.146,.257,.086,16,'Bronze',.066)
                g.turn('Brass',0,0,[(.079,-.201),(.123,.187)],8)
                for j in range(3):
                    g.box('Brass',0,0,.081,.641,.058,.117,pi*j/3)
    for y in (-11.938,-1.047):
        for i in range(12):
            g.box('Lichen',-18.956+.252*i,y,1.981,.214,.153,3.861,0,.039)
        for h in (.408,2.711,3.01):
            g.box('Bronze',-17.539,y, h,3.193,.231,.113,0,.018)
        for x in (-18.517,-17.599,-16.691):
            g.box('Jade',x,y,1.7,.644,.247,1.424,0,.047)
            g.box('Brass',x,y,1.7,.447,.314,.621,0,.027)
            for k in range(5):
                g.box('Black',x,y,1.5+.093*k,.312,.36,.042)


def ivy(g,rng,x,y,z,angle,length,strands):
    """Trailing pothos. A ridged leaf catches glints on either side of its vein."""
    for stream in range(strands):
        offset=rng.uniform(-.482,.482)
        phase=rng.random()*tau
        lean=rng.uniform(-.29,.29)
        h=length*rng.uniform(.39,1.07)
        hue=rng.choice(('Cypress','Lichen','Green'))
        d=rng.uniform(.048,.293)
        with at(g,x,y,z,angle):
            def node(t):
                return (offset+.061*sin(phase+t*11)+lean*t,
                        -.052-.183*t-.083*sin(phase+t*7)-d*sin(t*pi), -t*h)
            count=min(16,6+int(h*1.6))
            tube(g,hue,[node(j/count) for j in range(count+1)],.014,4)
            for k in range(1,count+1):
                t=k/count
                x0,y0,z0=node(t)
                w=(1.244-.722*t)*rng.uniform(.084,.204)
                a=(-1 if (k+stream)%2 else 1)*rng.uniform(.487,1.913)
                with at(g,x0,y0,z0,a):
                    mat=rng.choice((hue,'Green','Cypress','Green','Lime'))
                    p=g.points([(0,0,0),(-w*.842,-.451*w,-.134*w),(-.88*w,-1.046*w,-.665*w),
                                (0,-1.451*w,-2.012*w),(.811*w,-.948*w,-.592*w),(.808*w,-.401*w,-.104*w),
                                (.062*w,-1.01*w,-.265*w)])
                    for i in range(6):
                        g.face(mat,p+i,p+(i+1)%6,p+6)


def fern(g,rng,x,y,z,size):
    for i in range(11):
        a=tau*i/11+rng.uniform(-.13,.13)
        w=rng.uniform(.036,.118)*size
        reach=rng.uniform(.413,1.132)*size
        h=rng.uniform(.328,.915)*size
        drop=rng.uniform(.319,1.341)
        mat=rng.choice(('Green','Green','Lime','Cypress','Lichen'))
        with at(g,x,y,z,a):
            for j in range(8):
                t=j/7
                u=.123*t+reach*t*t
                y0=.072*sin(7*t)
                z0=h*(1.84*t-drop*t*t)
                v=w*(.014+sin(pi*t)**.662)
                p=g.points([(u,y0-v,z0-v*.711),(u-.026*v,y0,z0),(u,y0+v,z0-v*.388)])
                if j:
                    g.strip(mat,p-3,3,False)


def overgrowth(g,rng):
    # Moisture collects on the capitals of the piers and inside the western
    # maintenance path. Keep the high center of the nave clear for the iris.
    for s in (-1,1):
        for y in (-12.,-4.,4.,12.,20.):
            ivy(g,rng,s*7.391,y-.921,7.347,0,4.767,5)
            ivy(g,rng,s*6.622,y+.219,7.347,-s*pi/2,3.953,6)
            fern(g,rng,s*6.887,y-.693,7.331,.871)
            fern(g,rng,s*7.078,y-1.01,.387,.731)
            ivy(g,rng,s*6.847,y-1.002,13.794,-s*pi/2,4.881,4)
        for y in (-12.403,-6.971,-.15,6.53):
            ivy(g,rng,s*14.945,y-.544,5.287,0,3.384,5)
            ivy(g,rng,s*8.883,y-.58,5.276,0,2.311,3)
        for y in (-9.864,-3.987):
            ivy(g,rng,s*14.928,y,4.395,-s*pi/2,2.753,4)
        for x,y in ((5.368,-7.182),(4.766,-6.062),(6.18,-5.812)):
            fern(g,rng,x*s,y,.831,.613)
        for x,y in ((4.77,-13.48),(7.85,-13.095),(5.892,9.88),(5.97,16.88)):
            fern(g,rng,x*s,y,-.106,.641)
        for y in (-10.33,1.441,4.426):
            fern(g,rng,s*8.954,y,-.071,.671)
    for y in (-10.56,-2.51):
        for offset in (-.985,.894):
            ivy(g,rng,-14.995,y+offset,3.713,pi/2,2.569,5)
        ivy(g,rng,-15.09,y,4.373,pi/2,2.431,7)
    for x,y,z in [(-18.861,-10.22,3.703),(-18.983,-3.488,3.706),(-16.16,-5.033,3.88)]:
        ivy(g,rng,x,y,z,pi/2,2.092,4)
    for y in (-11.709,-1.264):
        fern(g,rng,-18.739,y,-.032,.471)
    for s in (-1,1):
        for y in (-18.98,-18.369):
            fern(g,rng,15.18*s,y,-.012,.53)


def tide_marks(g,rng):
    # Mineral spalls concentrate along the old high water mark.
    for s in (-1,1):
        for x,y,run,direction in [(2.914,-8.531,8.76,1),(9.124,-3.495,18.822,-1),(5.882,14.,11.802,1)]:
            for j in range(int(run*2.7)):
                yy=y+rng.uniform(-run*.49,run*.49)
                xx=x-rng.uniform(.217,.624)*direction
                r=rng.uniform(.025,.119)
                h=r*rng.uniform(.217,.51)
                g.turn(rng.choice(('Slate','Lichen','Stone','Ash','Marl')),xx*s,yy,
                       [(r,-.031),(r*.91,h*.641),(r*.396,h)],5)
            for j in range(int(run*1.7)):
                yy=y+rng.uniform(-run*.491,run*.491)
                xx=x+(.11 if x>8 else .123)*direction
                h=rng.uniform(.117,.543)
                w=rng.uniform(.027,.114)
                g.quad('Lichen',(xx*s,yy,-.241),(xx*s,yy+w,-.241),(xx*s,yy+w*.344,-.236-h))
        for i in range(114):
            x=s*rng.uniform(3.661,6.362)
            y=rng.uniform(-13.81,17.544)
            z=rng.uniform(.079,8.18)
            r=rng.uniform(.004,.018)
            if -8.18<y<-4.77:
                continue
            g.turn('Opal' if i%4 else 'Mist',x,y,[(r*.28,z-.028),(r,z),(r*.31,z+r*2.53)],4)
        for x,y in ((5.211,-10.64),(5.782,3.29),(5.702,10.71)):
            for k in range(7):
                xx=x+rng.uniform(-.187,.187)
                yy=y+rng.uniform(-.142,.142)
                # Thin arrested drips descending from the aqueduct joints.
                for j in range(6):
                    z=.588+j*1.366+rng.random()
                    h=rng.uniform(.037,.133)
                    g.beam('Opal' if k%4==0 else 'Jade',(s*xx,yy,z),(s*xx,yy,z+h),.011,4)
        for y in (-14.533,-8.513,2.184,13.65):
            for j in range(21):
                xx=s*rng.uniform(2.62,5.733)
                yy=y+rng.uniform(-.671,.497)
                z=rng.uniform(1.049,5.794)
                g.turn('Window',xx,yy,[(.006,z-.013),(.012,z),(.005,z+.015)],4)
        for x,y,a in [(5.733,-7.421,.24),(4.689,-6.92,.05),(6.817,-6.812,.1)]:
            # Ceramic offerings set around the feet of the rain bearers.
            for i in range(5):
                h=rng.uniform(.109,.294)
                xx=s*(x+.092*i)
                yy=y+.061*sin(2*i+a)
                g.turn('Salt',xx,yy,[(.041,.94),(.041,1.+h),(.024,1.01+h)],8)
                g.turn('Window',xx,yy,[(.012,1.01+h),(.021,1.049+h),(.003,1.104+h)],6)


def wheel_group(g,s):
    color='Wine' if s<0 else 'Jade'
    with at(g,vertical=True):
        gear(g,.316,.187,.069,.103,24,'Brass',.035)
        g.turn('Black',0,0,[(.19,.204),(.194,.317),(.213,.429),(.189,.593)],24)
        g.band('Gold',0,0,.181,.587,.026,.041,24)
        emblem(g,s,.135,.605,True)
        # Spoked, scalloped valve wheel with four rounded grips.
        for j in range(8):
            a=tau*j/8
            g.box('Brass',.366*cos(a),.366*sin(a),.462,.417,.067,.072,a,.029)
            g.turn('Gold',.557*cos(a),.557*sin(a),[(.071,.407),(.084,.527),(.058,.569)],8)
            if j%2==0:
                g.turn(color,.56*cos(a),.56*sin(a),[(.063,.55),(.047,.68),(.065,.76),(.056,.796)],9)
                stud(g,.56*cos(a),.56*sin(a),.794,.037)
        tube(g,'Red' if s<0 else 'Roof',[(.557*cos(tau*i/64),.557*sin(tau*i/64),.468) for i in range(65)],.06,8)
        # Pointer follows the wheel. Its home mark is 22.5 degrees off vertical.
        with at(g,0,0,0,3*pi/8):
            g.box('Gold',.509,0,.529,.116,.094,.046,0,.014)
            g.quad('Mist',(.519,-.069,.554),(.519,.069,.554),(.37,0,.554))
    g.finish('WestWheel' if s<0 else 'EastWheel',(s*12,1.45,-66.68))


def rotor(g):
    with at(g,vertical=True):
        for i in range(15):
            # Each cupped blade is a bent ruled surface. Recessed enamel,
            # separate cast ribs and an irregular swept lip catch grazing light.
            a=tau*i/15
            def blade(t,v):
                q=a+.657*t-.243*t*t+.405*v
                r=2.293+3.899*t+.093*sin(pi*t)
                z=.146+.708*v+.61*sin(pi*t)*(1.163-v)+.258*(1-t)
                return (r*cos(q),r*sin(q),z)
            for j in range(17):
                t=j/16
                for k in range(9):
                    v=k/8
                    p=g.points([blade(t,v)])
                    if j and k:
                        color='Gold' if k==8 else ('Brass' if k==1 else ('Roof' if k in (3,4,5) else 'Bronze'))
                        g.face(color,p-10,p-1,p,p-9)
            for v,d,m in ((.031,.069,'Brass'),(.228,.047,'Gold'),(.697,.047,'Brass'),(.978,.079,'Gold')):
                tube(g,m,[blade(j/14,v) for j in range(15)],d,5)
            for k in range(5):
                x,y,z=blade(.15+.159*k,.793)
                stud(g,x,y,z,.084,'Iron')
            # Recessed light leaks between the massive overlapping vanes.
            tube(g,'Opal',[blade(j/14,.07) for j in range(1,14)],.044,5)
    g.finish('VaultIris',(0,20.42,-59.23))


def build(g):
    """Link the cathedral and six independent mechanical assemblies."""
    rng=Random(1029)
    roof(g)
    side_walls(g)
    floors(g,rng)
    lift(g)
    iris(g)
    pipes(g)
    for s in (-1,1):
        gatehouse(g,s)
        lever(g,10*s,-8.1,0,s)
        valve(g,s)
    lever(g,2,-5.3,0,2)
    lever(g,-1.8,-24,2,0)
    resonator(g)
    register(g)
    lamps(g)
    bindery(g,rng)
    finishing(g,rng)
    overgrowth(g,rng)
    tide_marks(g,rng)
    g.finish('Vault',ORIGIN)
    bridge(g)
    for side in (-1,1):
        portcullis(g,side)
        wheel_group(g,side)
    rotor(g)

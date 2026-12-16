"""Outer garments, cut in the coordinate system of each moving part.
The two halves of a long riding coat follow separate hip transforms.
"""
from math import sin,cos,pi,tau

# Length below hip, hem flare, shoulder drop, distinctive dyed lining, garment type.
patterns=(
    (25, .7,  3,'Ochre',   'tail'),       # Tovan
    (20, .4,  7,'Linen',   'tabard'),     # Della
    (36, .9, 13,'Rain',    'wrap'),       # Ossa
    (34, .5,  0,'Soot',    'tail'),       # Bero
    (32, .5,  0,'Bag',     'smith'),      # Kelm
    (38,1.1, 17,'Ochre',   'scholar'),    # Anet
    ( 0,  0,  0,'Sea',     'boat'),       # Ludo
    (33, .6,  8,'Blue',    'wrap'),       # Viri
    (30, .9, 17,'Tulip',   'scholar'),    # Bessa
    (22, .4,  0,'Sand',    'smith'),      # Yan
    ( 0,  0,  0,'Linen',   'tabard'),     # Rem
    (38,1.2, 15,'Linen',   'tabard'),     # Tess
    (24, .6, 13,'Soot',    'tail'),       # Aren
    (32, .3,  5,'Tulip',   'tail'),       # Leni
    (27,1.1, 18,'Plum',    'wrap'),       # Marit
    (39, .7, 14,'Silk',    'scholar'),    # Osric
    (35,1.18,11,'Rain',    'tabard'),     # Nessa
    (24, .63, 5,'Tea',     'smith'),      # Pavi
    (28, .68, 0,'Boot',    'tail'),       # Corin
    (37, .96,10,'Inkblue', 'wrap'),       # Elva
    ( 0, .42,13,'Linen',   'boat'),       # Rusk
    (37, .82,16,'Inkblue', 'scholar'))    # Sela

class Cut:
    def __init__(self,e):
        self.p=e['person']
        self.coat=e['coat']
        self.trim=e['trimcol']
        self.length,self.flare,self.drop,self.lining,self.kind=patterns[self.p]
        for k in ['loft','rod','oval','trim','cube','g']:
            setattr(self,'edge' if k=='trim' else k,e[k])
    def panels(self,s):
        # Bias the sweep towards the back for riders, and towards the front
        # for protective aprons. Turn back the hem to show the lining.
        if not self.length:
            self.loft(self.lining,[(-21,7.6,8.82),(-15,8.12,9.),(-10,8.37,9.1)],n=20,fold=.045)
            for k in (-19,-16.7):
                self.loft(self.trim,[(k,7.96,9.13),(k+.81,8.05,9.17)],n=20)
            return
        cloth=self.lining if self.kind=='smith' else self.coat
        a,b={'smith':(-.28,2.38),'tail':(-2.17,.83),'scholar':(-2.19,2.17),
             'tabard':(-1.98,2.25),'wrap':(-1.81,2.37)}[self.kind]
        def drape(u,v):
            t=a+(b-a)*u
            f=self.flare*v
            r=1+(.026+.067*v)*cos((u*5+.083*v)*tau)
            x=(9.18+1.36*f)*cos(t)*r
            y=(10.31+1.19*f)*sin(t)*r-.68*f
            hem=self.length+2.15*sin(2.3*t+.91)
            if self.kind=='tail':hem-=12.*u*u
            if self.kind=='wrap':hem+=2.44*s*cos(t)
            return (x*s,y,-3-(hem-3)*v)
        n=27
        # Use the two-sided cloth material and a narrow stitched edge.
        rows=(1.,.951,.921,.892,.716,.498,.249,0.)
        for r,v in enumerate(rows):
            points=[drape(i/(n-1),v) for i in range(n)]
            if s<0: points.reverse()
            p=self.g.points((.01*x,.01*y,.01*z) for x,y,z in points)
            if r:
                m=self.lining if r==1 else self.trim if r==3 else cloth
                self.g.strip(m,p-n,n,False)
        for u in (0,1,.45 if self.kind=='smith' else .11):
            self.edge('Strap' if self.kind=='smith' else self.trim,[drape(u,v) for v in rows],.21,5)
    def sleeve(self,s):
        if self.kind=='boat':
            for i in range(5):
                z=-18+3.25*i
                self.loft('Linen',[(z,6.16,6.93),(z+1.58,6.24,7.11)],n=20)
        if self.p in (1,10,11):
            self.loft('Linen',[(-17.29,6.12,6.59),(-13,6.39,6.88),(-8.49,6.43,7.12)],n=22)
            for w,h in [(4.03,1.41),(1.41,5.47)]:self.cube('Pine',s*6.32,0,-12.86,.52,w,h)
        if self.p in (2,4,7,9,14,16,17,19):
            for k in range(3):
                z=-26+1.97*k
                self.loft(self.lining if k==1 else 'Linen',[(z,5.68,5.95),(z+.91,6.29,6.51),(z+2,5.92,6.12)],n=18,fold=.068)
        if not self.drop:return
        # Lapped shoulder pieces move with the upper arm when working.
        d=self.drop
        m=self.lining if self.kind in ('scholar','wrap') or self.p==12 else self.coat
        self.loft(m,[(-d,7.55,8.52),(-d*.63,7.42,8.27),(-2,7.09,7.86),
            (1,7.16,7.77,-s*.29,0),(4.8,6.91,7.14,-s*1.85,.14),(7.3,4.41,4.87,-s*3.99,0),
            (8.1,2.75,3.33,-s*6.,0)],n=26,fold=.063)
        self.loft(self.trim,[(-d-.19,7.75,8.77),(-d+1.22,7.89,8.81)],n=26,fold=.063)
    def front(self,f):
        if self.kind in ('smith','wrap','tabard'):
            # Continuous chest piece, with a bib and straps carried over the shoulders.
            m=self.lining
            top={'smith':40.,'wrap':28.,'tabard':43.}[self.kind]
            profile=[(-10.,9.6),(0.,10.5),(6.,10.3),(12.,9.72),(19.,9.3),(top-5,7.1),(top,6.85)]
            g=self.g
            def pt(x,z):
                ease=2.99 if z in (6.,12.) else 1.87 if self.kind!='wrap' else 1.25
                return (x,f(x,z)+ease+sin(x*1.1)*.14,z)
            for j,(z,width) in enumerate(profile):
                p=g.points(tuple(.01*value for value in pt(width*(1-i/8),z)) for i in range(17))
                if j:g.strip(m,p-17,17,False)
            for s in (-1,1):
                self.edge(self.trim,[pt(s*w,z) for z,w in profile],.314)
                self.edge('Strap' if self.kind=='smith' else m,
                       [pt(x*s,z) for x,z in [(5.46,top),(6.4,(top+47.)*.5),(8.,47.),(9.77,50.3)]]+
                       [(s*10.54,4.21,52.),(s*10.59,-2.73,52.),(s*10.08,-6.1,49.54)],1.06,8)
                self.oval('Brass',*pt(s*5.54,top-1),.65,.58,.68)
            for z in (2.,3.,13.7,top-.32):
                self.edge(self.trim if self.p!=11 else 'Pine',[pt(j*.75,z) for j in range(-9,10)],.22)
        if self.kind=='scholar' or self.p==12:
            m=self.lining
            d=self.drop
            self.loft(m,[(44-d,20.2,7.9,0,-9.77),(44-.49*d,21.21,8.46,0,-8.36),
                (44,21.86,9.1,0,-5.51),(50,16.,9.79,0,-3.76),(54,8.,7.94,0,-1.52)],n=32,fold=.065)
            for s in (-1,1):
                self.edge(m,[(s*16.69,3.5,48.),(s*10.41,10.61,45.),(s*6.12,13.82,42.32),
                             (s*2.26,14.38,41.2)],1.52,9)
            self.oval('Gold',0,14.84,41.2,2.74,.85,2.59)
            self.oval(self.trim,0,15.53,41.2,1.74,.54,1.7)
        if self.p in (0,3,6,13,15,18,21):
            # Stitched diagonal with a contrasting stripe and two brass stays.
            direction=1 if self.p in (3,13) else -1
            curve=[(direction*x,f(x,z)+1.78,z) for x,z in [(-12,45),(-9,41),(-6,36),(-3,31),(0,26),(4,21),(8,16),(11,11)]]
            self.edge(self.lining,curve,1.55,9)
            self.edge('Linen' if self.p==6 else 'Brass',[(x,y+1.48,z) for x,y,z in curve],.227)
            for x,y,z in (curve[1],curve[-2]):self.oval('Brass',x,y+1.46,z,1.7,.48,1.26)
        if self.p>=16:
            self.detail(f)

    def detail(self,f):
        """Working pockets and embroidery follow the cut chest surface."""
        def stud(m,x,z,r,off=3.46):
            self.oval(m,x,f(x,z)+off,z,r,.45*r,r,8,4)
        def stitch(m,p,r=.25,off=3.42):
            self.edge(m,[(x,f(x,z)+off,z) for x,z in p],r,5)

        if self.p==16:
            # White measure loops over the blue waist panel.
            for side in (-1,1):
                x=side*5.66
                self.cube("Delft",x,f(x,19.3)+2.52,19.3,6.58,1.48,6.73)
                for k in (-1,0,1):
                    u=x+k*1.81
                    m=("Jade","Cobalt","Tea")[k+1]
                    self.loft(m,[(19,.49,.54),(23.2,.81,.66),(24.03,.57,.49)],u,f(x,21)+3.25,9)
                    self.oval("Gold",u,f(x,21)+3.21,24.21,.58,.59,.72,7,4)
                stitch("Linen",[(x-3.17,20.01),(x,19.76),(x+3.17,20.01)],.48,4.18)
        elif self.p==17:
            # Split front of the harvest apron, with a herringbone edge.
            for s in (-1,1):
                for j in range(4):
                    z=16+j*4.07
                    stitch("Pollen",[(s*2.46,z+3.),(s*6.17,z+1.39),(s*7.98,z+2.)],.367)
                    stud("Linen",s*6.17,z+1.39,.42)
                stitch("Strap",[(s*8.54,15),(s*8.47,19),(s*8.14,27),(s*7.13,34)],.403)
        elif self.p==18:
            # Tuners carry test weights in a graduated chain on their belt.
            stitch("Gold",[(-11.,18.),(-7.,15.26),(0.,13.49),(7.,15.26),(11.,18.)],.224,2.11)
            for j in range(-3,4):
                x=j*2.89
                z=13.49+.35*j*j
                self.loft("Brass",[(z-2.83,1.07,.81),(z-2.18,1.19,.98),
                          (z-.91,.41,.37),(z,.32,.31)],x,f(x,z)+2.4,8)
        elif self.p==19:
            # Three impressions of the same carved flower under the waist tie.
            for j in (-1,0,1):
                x=j*5.11
                for k in range(5):
                    a=k*tau/5
                    stud("Linen",x+1.21*cos(a),17.97+1.21*sin(a),.663,3.31)
                stud("Madder",x,17.97,.903,3.791)
            stitch("Rust",[(-8.14,21.8),(-3.14,21.36),(2.04,21.55),(8.16,22.12)],.41)
        elif self.p==20:
            # Heavy rope, dressed through two loops on the shoulder.
            for j in range(3):
                path=[(10.41+j*.37,43.89),(11.74+j*.76,37.14),(10.53+j*.76,29.61),
                      (6.34+j*.37,26.13-j*.94),(3.68-j*.42,29.81),
                      (5.01-j*.44,37.64),(8.83,44.14)]
                stitch("Sand" if j!=1 else "Ochre",path,.552,2.38+.12*j)
            stitch("Boot",[(6.14,41.27),(9.01,42.24),(12.87,41.47)],.938,3.07)
        else:
            # Court dress, with three rows of alternating enamel diamonds.
            for s in (-1,1):
                for j in range(3):
                    x,z=s*(5.481+j*1.741),19.64+j*4.07
                    stitch("Gold",[(x,z-2.114),(x-1.44,z),(x,z+2.114),
                                   (x+1.44,z),(x,z-2.114)],.21,2.15)
                    stud("Jade",x,z,.951,2.246)

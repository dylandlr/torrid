"""Vey, the capital of the salt basin. Static skyline in metres."""
from math import sin, cos, pi, tau, exp, hypot, atan2
from random import Random
import bpy


class Skyline:
    def __init__(self):
        self.rng = Random(1697)
        self.detail = Random(541)
        self.xyz, self.faces, self.ids, self.mats = [], [], [], []
        self.anchor(0, 0)

    def anchor(self, x, y, angle=0):
        self.x, self.y = x, y-3
        self.a, self.b = cos(angle), sin(angle)

    def points(self, seq):
        i = len(self.xyz)
        self.xyz.extend((self.x+self.a*x-self.b*y, self.y+self.b*x+self.a*y,z)
                        for x,y,z in seq)
        return i

    def face(self, m, *indices):
        if m not in self.mats:
            self.mats.append(m)
        self.ids.append(self.mats.index(m))
        self.faces.append(indices)

    def bridge(self, m, i, count, close=True):
        for k in range(count if close else count-1):
            j = (k+1) % count
            self.face(m, i+k, i+j, i+j+count, i+k+count)

    def pillar(self, m, x,y,z, profile, n=12):
        start = len(self.xyz)
        for j,(radius,h) in enumerate(profile):
            ring = self.points((x+radius*cos(tau*k/n),y+radius*sin(tau*k/n),z+h) for k in range(n))
            if j:
                self.bridge(m, ring-n, n)
        self.face(m, *reversed(range(start,start+n)))
        self.face(m, *range(ring,ring+n))

    def box(self, m, x,y,z, w,d,h, pitch=1):
        i = self.points((x+sx*w*t*.5,y+sy*d*t*.5,zz)
                        for t,zz in ((1,z),(pitch,z+h))
                        for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1)))
        self.bridge(m, i, 4)
        self.face(m, i+3,i+2,i+1,i)
        self.face(m, i+4,i+5,i+6,i+7)

    def arch(self, x, z, r, depth, height):
        # The spandrels meet over an open, physically extruded barrel vault.
        n=12
        ids = []
        for j in range(n+1):
            a = pi*j/n
            c, s = -cos(a), sin(a)
            base = x+r*c
            ids.append(self.points(((base,-depth,z+r*s),(base,depth,z+r*s),
                                    (base,depth,z+height),(base,-depth,z+height))))
            if j:
                self.bridge('Stone',ids[-2],4)
        self.face('Stone', *reversed(range(ids[0],ids[0]+4)))
        self.face('Stone', *range(ids[-1],ids[-1]+4))
        for side in (-1,1):
            yy = (depth+.046)*side
            for j in range(n+1):
                a = pi*j/n
                u = self.points((x-t*cos(a), yy, z+t*sin(a)) for t in (r,r+.44))
                if j:
                    order = (u-2,u,u+1,u-1)
                    self.face('Marble', *(order if side<0 else reversed(order)))

    def aqueduct(self, x,y,angle,bays,levels):
        self.anchor(x,y,angle)
        for level in range(levels):
            bottom = -29 + level*16
            width = 2.48-level*.53
            for i in range(bays+1):
                xx = (i-.5*bays)*14
                self.box('Stone',xx,0,bottom,3.8,2*width+.51,16)
                self.box('Marble',xx,0,bottom+9.25,4.4,2*width+.94,.52)
                self.box('Stone',xx,0,bottom+.14,4.81,2*width+1.35,3.5,.82)
                if i%4 == 0:
                    self.box('Marble',xx,0,bottom,2.54,2*width+1,15.71)
                    self.box('Bronze',xx,0,bottom+15,3.1,2*width+1.33,.72)
                if i < bays:
                    self.arch(xx+7, bottom+9.75, 5.13, width, 6.1)
            self.box('Stone',0,0,bottom+15.45,bays*14+4,2*width+.55,.55)
            self.box('Marble',0,0,bottom+15.86,bays*14+4,2*width+1,.4)
        top = -29+levels*16
        self.service_walk(bays,width,top)
        for side in (-1,1):
            self.box('Bronze',0,side*width,top+.12,bays*14+4,.43,.96)
        for i in range(0,bays+1,4):
            xx = (i-.5*bays)*14
            self.pillar('Stone',xx,0,top,[(2.9,0),(2.9,1),(2.4,1.6),(2.4,4.25)],8)
            self.pillar('Roof',xx,0,top,[(2.98,4.2),(1.36,5.85),(.24,7.19)],8)
            self.pillar('Gold',xx,0,top,[(.27,7),(.09,8.76)],6)

    def waterlift(self,z):
        # A waterworks crane, with a counterweighted wooden jib, a spoked
        # winch, and an iron-bound cargo sling suspended over the canal.
        for m,r,h,t in (('Stone',1.56,0,1.41),('Marble',1.62,1.41,.31),
                        ('Bronze',1.23,1.72,1.54),('Gold',1.34,3.26,.16)):
            self.pillar(m,0,0,z,[(r,h),(r,h+t)],12)
        for side in (-1,1):
            x=side*.67
            self.beam('Wood',(x,-.82,z+3.39),(x,0,z+11.84),.25,6)
            self.beam('Wood',(x,.82,z+3.39),(x,0,z+11.84),.25,6)
            self.beam('Bronze',(x,-6.6,z+8.68),(x,3.2,z+6.04),.19)
            self.beam('Iron',(x,-6.55,z+8.87),(x,0,z+11.83),.057)
            self.beam('Iron',(x,0,z+11.83),(x,3.18,z+6.09),.069)
            self.beam('Wood',(x,-3.74,z+7.86),(x,-.4,z+4.04),.16,4)
            self.beam('Bronze',(x,-6,z+8.56),(x,-6,z+3.72),.042)
            self.beam('Wood',(x,3,z+6.11),(x,3,z+4.59),.08)
        for j in range(9):
            yy=j-6
            zz=z+6.9-.27*yy
            self.box('Wood',0,yy,zz,1.63,.21,.21)
        for j in range(7):
            self.box('Wood',0,2.98,z+4.48+.16*j,1.93,1.71,.13)
        self.box('Bronze',0,3,z+4.38,2.09,1.88,.26)
        self.box('Bronze',0,-6,z+3.58,2.19,.18,.2)
        # Chunky lifting wheel with an inset hub.
        for x in (-1.2,-.93):
            ring=self.points((x,1.64*cos(tau*k/28),z+5.66+1.64*sin(tau*k/28)) for k in range(28))
        self.bridge('Bronze',ring-28,28)
        for j in range(12):
            a=tau*j/12
            self.beam('Wood',(-1.08,0,z+5.66),(-1.08,1.72*cos(a),z+5.66+1.72*sin(a)),.085,4)
        self.beam('Gold',(-1.5,0,z+5.66),(.99,0,z+5.66),.22,8)
        # Braided lines to a lift basket.
        for xx in (-.99,.99):
            for yy in (-.95,.95):
                self.beam('Iron',(xx,-6,z+3.58),(xx,-6+yy,z+2.24),.037,4)
        self.box('Wood',0,-6,z+.39,1.98,1.94,1.85)
        for off in (-.83,0,.83):
            self.box('Bronze',off,-6,z+.4,.11,2.1,1.87)
            self.box('Bronze',0,-6+off,z+.4,2.08,.13,1.87)
        self.pennant(-.67,0,z+11.66,.97,'Red')

    def quay(self,x,y,angle,z,lift=True):
        self.anchor(x,y,angle)
        rng=self.detail
        # Remnants of the cut-stone boat basins below the new roof line.
        self.box('Shale',0,.26,-29,19,7.56,z+29)
        for h,w,mat in ((-4.42,7.9,'Stone'),(-1.2,8.47,'Marl'),(-.44,8.67,'Marble')):
            self.box(mat,0,.26,z+h,19.45,w,.47)
        for j in range(6):
            a=3.52*(j-2.5)
            self.box('Stone',a,-3.67,-28,1.27,2.47,z+27.48,.67)
            self.box('Marble',a,-3.67,z-2.81,1.47,2.41,.49)
            self.box('Shale',a,-3.67,z-1.76,1.13,2.32,1.44)
            # Venetian striped bricole at the old high-water mark.
            h=z+rng.uniform(1.23,3.02)
            self.pillar('Wood',a,-4.97,-28,[(.21,0),(.18,h+28)],7)
            for m in range(5):
                t=h-.88*m-.61
                self.pillar('Ivory' if m%2 else 'Red',a,-4.97,t,[(.219,0),(.219,.43)],7)
            self.pillar('Bronze',a,-4.97,h-.14,[(.23,0),(.18,.33),(.023,.49)],7)
        if lift:
            self.waterlift(z)
        else:
            self.laundry(0,-1.88,z+3.05,7.32)
        for j in range(9):
            xp=rng.choice((-1,1))*rng.uniform(2.31,8.3)
            yp=rng.uniform(-3.12,.61)
            h=rng.uniform(.8,1.45)
            self.box('Wood',xp,yp,z,1.12,1.2,h)
            for side in (-1,1):
                self.box('Bronze',xp+.4*side,yp,z,.1,1.27,h+.04)
        # Cypresses are planted above the former salt line on the quay.
        for j in range(6):
            a=(1 if j%2 else -1)*(5.07+j*.73)
            yy=rng.uniform(1.14,2.32)
            self.pillar('Porphyry',a,yy,z,[(.82,0),(.96,.85),(1,.97)],8)
            self.cypress(a,yy,z+.77,rng.uniform(4.9,10.9))

    def service_walk(self,bays,width,top):
        # Service line on the near parapet. Horizontal dark cuts stop the
        # pale viaduct merging with its background at low solar elevations.
        y=-width-.7
        for h,mat in ((-.74,'Bronze'),(-.31,'Marl'),(.98,'Wood')):
            self.box(mat,0,y,top+h,bays*14+4.62,.19,.215)
        self.box('Marl',0,y+.39,top-.07,bays*14+4.22,.76,1.01)
        for j in range(bays+1):
            xx=14*(j-.5*bays)
            self.box('Marble',xx,y+.12,top-.28,1.83,.87,1.59)
            self.box('Bronze',xx,y+.12,top+1.28,2.11,1.08,.18)
            if j%4:
                self.box('Bronze',xx,y-.28,top+1.46,.43,.43,.89)
                self.box('Window',xx,y-.28,top+2.35,.48,.48,.76)
                self.box('Roof',xx,y-.28,top+3.1,.87,.87,.61,.16)
            if not j%4 and abs(xx)>35:
                self.pennant(xx,0,top+8.49,1.23,'Wine')
            if j==bays:
                break
            self.box('Ash',xx+7,y+.08,top+.29,11.51,.38,.39)
            for k in range(10):
                self.box('Marl',xx+1.54+k*1.209,y-.02,top+.24,.53,.39,.64)
            # Gilded keystones above the broad arches.
            self.box('Marble',xx+7,y+.49,top-1.93,1.21,.94,1.48,1.52)
            self.panel('Bronze',(xx+7,y-.011,top-1.77),(xx+7.5,y-.011,top-1.04),
                       (xx+7,y-.011,top-.51),(xx+6.5,y-.011,top-1.04))
            for side in (-1,1):
                self.box('Stone',xx+side*1.64,y+.61,top-5.9,.63,1.14,4.9)
                self.box('Marble',xx+side*1.64,y+.61,top-2.57,.87,1.37,.42)

    def aperture(self, x, y, z, w, h, trim=False):
        # Recess with a masonry reveal. Only front-facing facades need the cutout.
        m = self.rng.choice(('Black','Black','Iron','Iron','Window'))
        corners = [(x-w,y,z),(x+w,y,z)]
        for k in range(7):
            a=pi*k/6
            corners.append((x+w*cos(a),y,z+h+w*sin(a)))
        i = self.points(corners)
        self.face(m,*range(i,i+len(corners)))
        if trim:
            start = self.points((x+(xx-x)*1.25,yy+.11,zz+.21*(zz-z-h)/h if zz<z+h else zz+.22)
                                for xx,yy,zz in corners)
            for k in range(len(corners)):
                j = (k+1) % len(corners)
                self.face('Marble',i+k,start+k,start+j,i+j)
            self.box('Stone', x,y-.047,z-.098,2.7*w,.46,.16)
            self.box('Bronze',x,y-.05,z,.09,.09,h+w)
            self.box('Marble',x,y-.08,z+h*.86,2.42*w,.16,.098)

    def beam(self,mat,p,q,r,n=5):
        from mathutils import Vector
        p,q=Vector(p),Vector(q)
        axis=(q-p).normalized()
        u=axis.orthogonal().normalized()*r
        v=axis.cross(u)
        i=self.points(a+u*cos(tau*k/n)+v*sin(tau*k/n) for a in (p,q) for k in range(n))
        self.bridge(mat,i,n)

    def panel(self,mat,*points):
        i=self.points(points)
        self.face(mat,*range(i,i+len(points)))

    def pennant(self,x,y,z,size,color='Red'):
        self.pillar('Gold',x,y,z,[(.12*size,0),(.043*size,3.46*size),(.09*size,3.56*size)],6)
        for i in range(14):
            t=i/13
            b=self.points((x+size*(3.9*t-.51*f*t**4),y+size*(.32*sin(9*t-f*.49)*t+.22*t),
                           z+size*(3.29-.97*(1-t*.38)*f+.16*t*sin(5*t-f)))
                          for f in (0,.13,.86,1))
            if i:
                for j,mat in enumerate(('Gold',color,'Gold')):
                    self.face(mat,b+j-4,b+j,b+j+1,b+j-3)

    def laundry(self,x,y,z,width):
        # Clothes hanging on a sagging line, each piece catching the same wind.
        rng=self.detail
        for side in (-1,1):
            self.box('Wood',x+side*width/2,y,z-1.67,.12,.12,1.92)
        def line(t):
            return (x+(t-.5)*width, y-.16*sin(pi*t), z-.67*sin(pi*t))
        for i in range(9):
            self.beam('Iron',line(i/9),line((i+1)/9),.022,3)
        count=max(3,int(width/1.33))
        for j in range(count):
            mat=rng.choice(('Ivory','Ivory','Marble','Wine','Canvas','Roof','Salt'))
            length=rng.uniform(.76,1.62)
            for k in range(5):
                u=(k/4-.5)*.79
                a,b,h=line((j+u+.5)/count)
                r=self.points((a+.34*t+.023*sin(k*9)*t,b-.48*t+.11*sin(k*3+t*2),h-length*t+.09*t*sin(7*u+t))
                              for t in (0,.64,1))
                if k:
                    self.face(mat,r-3,r,r+1,r-2)
                    self.face(mat,r-2,r+1,r+2,r-1)

    def cypress(self,x,y,z,height):
        rng=self.detail
        self.pillar('Wood',x,y,z,[(.026*height,0),(.009*height,.37*height)],6)
        lean=rng.uniform(-.062,.062)
        # Ragged tufts on a slim columnar crown. Lighter shoots at the tip.
        for j,(t,r) in enumerate(((.12,.035),(.23,.085),(.37,.102),(.57,.077),
                                   (.72,.065),(.85,.041),(.96,.016),(1,.004))):
            ring=[]
            for k in range(10):
                a=tau*k/10+.19*j
                f=height*r*rng.uniform(.77,1.23)
                ring.append((x+lean*height*t*t+f*cos(a),y+f*sin(a),z+height*(t+rng.uniform(-.26,.26)*r)))
            b=self.points(ring)
            if j:
                for k in range(10):
                    i=b+k
                    h=b+(k+1)%10
                    self.face('Green' if rng.random()<.045*j else 'Cypress',i-10,h-10,h,i)

    def roof(self,w,d,z,wall,trim,rich):
        # Four sloping tile planes terminate in a short ventilated ridge.
        rng=self.detail
        tile=rng.choice(('Porphyry','Red','Wood','Porphyry','Roof','Marl','Shale'))
        u,v=.5*w+.38,.5*d+.38
        roof=rng.uniform(1.45,3.4)
        ridge=u*rng.uniform(.39,.89)
        eave=z+.12
        a,b=(-ridge,0,eave+roof),(ridge,0,eave+roof)
        corners=[(-u,-v,eave),(u,-v,eave),(u,v,eave),(-u,v,eave)]
        self.panel(tile,corners[0],corners[1],b,a)
        self.panel(tile,corners[1],corners[2],b)
        self.panel(tile,corners[2],corners[3],a,b)
        self.panel(tile,corners[3],corners[0],a)
        self.box('Wood',0,0,z+.044,2*u+.06,2*v+.05,.095)
        self.box('Porphyry',0,0,eave+roof-.061,2*ridge+.31,.29,.21)
        if rich:
            for p,q in zip(corners,(a,b,b,a)):
                self.beam('Porphyry',p,q,.13)
            for j in range(1,9):
                t=j/9
                span=u+(ridge-u)*t
                self.beam(tile,(-span,v*(t-1),eave+t*roof),(span,v*(t-1),eave+t*roof),.036,3)
        if rich or rng.random()<.37:
            # Attic dormer with an open shutter and a pair of pitched tiles.
            x=rng.uniform(-.33,.04)*w
            y=-v*.69
            h=eave+roof*.31
            self.box(wall,x,y+.93,h-.21,1.7,1.86,1.38)
            self.box('Iron',x,y-.035,h,.83,.14,.86)
            self.box('Roof',x+.61,y-.073,h,.39,.15,.88)
            for side in (-1,1):
                self.panel('Porphyry',(x,y-.23,h+1.61),(x+side,y-.23,h+1.05),
                           (x+side,y+2.7,h+1.05),(x,y+2.7,h+1.61))
            self.panel(trim,(x-.96,y,h+1.04),(x+.96,y,h+1.04),(x,y,h+1.61))
        # Bell-shaped Venetian flues with a soot-dark smoke outlet.
        for j in range(2 if rich else 1):
            x=(.24 if j==0 else -.29)*w
            y=rng.uniform(-.15,.23)*d
            h=z+roof+rng.uniform(.5,2.27)
            self.box(wall,x,y,z,.63,.63,h-z)
            self.box('Ash',x,y,h-.21,.71,.71,.25)
            self.box('Stone',x,y,h,.69,.69,.67,1.52)
            self.box(trim,x,y,h+.67,1.14,1.14,.17)
            if rich:
                self.box('Black',x,y,h+.845,.81,.81,.036)
        if rich or rng.random() < .119:
            # An altana, the timber roof terrace above the chimney line.
            h=eave+roof+.34
            for s in (-1,1):
                for t in (-1,1):
                    self.box('Wood',s*w*.288,t*d*.184,eave+roof*.57,.15,.15,h+1.26-eave-roof*.57)
                self.box('Ash',0,s*d*.184,h+.98,w*.59,.156,.12)
                self.box('Wood',s*w*.288,0,h+.98,.14,d*.39,.14)
            self.box('Wood',0,0,h-.25,w*.69,d*.46,.25)
            if rich and rng.random()<.57:
                self.laundry(0,-d*.16,h+2.43,w*.6)
            elif rng.random()<.68:
                self.pennant(-.27*w,0,h,.78,rng.choice(('Red','Roof','Wine')))

    def flank(self,w,d,top,floors,wall,rich):
        # Rows of shutters and slit windows continue around the corner.
        # On the closest blocks, stone reveals stand proud of the stucco.
        rng=self.detail
        trim='Stone' if wall=='Marble' else 'Marble'
        count=max(2,int(d/2.91))
        for side in (-1,1):
            x=side*(w/2+.046)
            for j in range(min(floors,4 if rich else 2)):
                z=top-4.25*(j+1)+.87
                for k in range(count):
                    y=d*((k+.5)/count-.5)
                    win=rng.choice(('Iron','Iron','Black','Black','Cobalt','Window'))
                    if rich:
                        self.panel(trim,*((x,y+a,z+b) for a,b in
                                   ((-.63,-.14),(.63,-.14),(.63,2.06),(0,2.52),(-.63,2.06))))
                    face=x+side*.051
                    self.panel(win,*((face,y+a,z+b) for a,b in
                               ((-.48,0),(.48,0),(.48,1.94),(0,2.29),(-.48,1.94))))
                    if rich:
                        self.box(trim,x,y,z-.15,.47,1.39,.17)
                        if rng.random() < .61:
                            shutter=rng.choice(('Wood','Roof','Cypress'))
                            for s in (-1,1):
                                self.box(shutter,face+s*.13,y+s*.72,z+.077,.16,.45,1.84)
            if rich:
                for j in range(floors*3):
                    self.box(trim,x,-d*.5,top-1.41*(j+1),.43,.73 if j%2 else 1.04,1.34)
        if not rich:
            return
        y=-d/2
        # Shaded canopy and scalloped valance along the public loggia.
        if rng.random()<.68:
            z=top-5.84
            col=rng.choice(('Red','Roof','Canvas','Wine'))
            for k in range(14):
                l,r=w*(k/14-.5),w*((k+1)/14-.5)
                mat=col if k%2 else 'Ivory'
                self.panel(mat,(l,y-.12,z),(l,y-1.71,z-.86),(r,y-1.71,z-.86),(r,y-.12,z))
                self.panel(mat,(l,y-1.71,z-.86),(l,y-1.71,z-1.16),((l+r)/2,y-1.71,z-1.27),
                           (r,y-1.71,z-1.16),(r,y-1.71,z-.86))
        # Planters on the projecting balcony.
        for k in (-1,1):
            x=k*w*.369
            z=top-4.06
            self.box('Porphyry',x,y-.81,z,.61,.61,.54,1.24)
            self.cypress(x,y-.81,z+.43,rng.uniform(2.18,3.31))

    def palace(self, x, y, w, d, top, rich, church=False):
        rng = self.rng
        angle = atan2(-x,y)
        self.anchor(x,y,angle)
        wall = rng.choice(('Stone','Stone','Marble'))
        cornice = 'Stone' if wall=='Marble' else 'Marble'
        self.box(wall,0,0,-29,w,d,top+29)
        self.box(cornice,0,0,-28,w+1.55,d+1.55,5,.91)
        self.box(cornice,0,0,top-.43,w+.89,d+.89,.52)
        self.box('Bronze',0,0,top-.79,w+.53,d+.53,.2)
        if not church:
            self.roof(w,d,top,wall,cornice,rich)
        floors = min(5 if rich else 2,int((top+27)/4.2))
        self.flank(w,d,top,floors,wall,rich)
        cols = max(3,int(w/2.57))
        for j in range(floors):
            base = top-4.25*(j+1)
            self.box(cornice,0,0,base,w+.34,d+.34,.25)
            for k in range(cols):
                a = ((k+.5)/cols-.5)*w
                self.aperture(a,-d*.5-.137,base+.84,.56,1.59,rich and j<2)
            if rich and j in (1,3):
                self.box('Bronze',0,-d*.5-.067,base+3.98,w,.18,.097)
                for k in range(cols+1):
                    a=(k/cols-.5)*w
                    self.box(cornice,a,-d*.5-.21,base,.32,.59,3.85)
                    self.box(cornice,a,-d*.5-.25,base+.13,.55,.73,.41,.73)
                    self.box(cornice,a,-d*.5-.25,base+3.56,.42,.56,.42,1.39)
            if rich and j==0:
                self.box('Marble',0,-d*.5,base-.35,w+.3,2.72,.55)
                self.box('Bronze',0,-d*.5-1.23,base+.86,w,.19,.14)
                for k in range(cols*3+1):
                    self.box('Marble',(k/(3*cols)-.5)*w,-d*.5-1.23,base+.17,.16,.16,.75)
        if rich:
            for x0 in (-w/2,w/2):
                self.box(cornice,x0,-d*.5,-27,.58,.67,top+26.62)

            for j in range(cols*3):
                self.box(cornice,w*((j+.5)/(cols*3)-.5),-d*.5-.155,top-1.04,.24,.44,.29)
            if church:
                for side in (-1,1):
                    self.banner(side*w*.39,-d*.5-1.58,top-1.19,1.64,10.2)
                self.box('Marble',0,-d*.5-.67,top,w+.67,2.11,.42)
                self.box('Bronze',0,-d*.5-.47,top+.76,w,.23,.22)
                for k in range(cols*3+1):
                    self.pillar('Marble',(k/(3*cols)-.5)*w,-d*.5-.47,top,[(.13,0),(.13,.87)],6)
                # Deep buttresses sit under a projecting arcade at the tide line.
                crest = top-4.25*floors
                self.box('Stone',0,-d*.5,crest-.77,w+1.41,4.43,.79)
                self.box('Marble',0,-d*.5,crest-.19,w+1.66,4.54,.25)
                for col in range(5):
                    xp=(col/4-.5)*w
                    self.box('Stone',xp,-d*.5,-29,2.01,4.6,crest+28.54,.75)
                    self.box('Marble',xp,-d*.5,crest-1.86,1.56,3.57,1.04,1.237)
            elif x*y < 0:
                self.banner(.29*w,-d*.5-1.62,top-1.62,1.04,7.87)

    def banner(self,x,y,z,w,h):
        self.box('Gold',x,y,z,w+1,.15,.15)
        for j in range(13):
            v=j/12
            for k in range(9):
                u=(k-4)/8
                wave=.22*sin(v*7+u*3)+.22*sin(v*3)
                m=self.points([(x+w*u+v*wave,y-.19*sin(u*18+v*6)-v*.51,z-h*v+abs(u)*w*v)])
                if k and j:
                    mat='Gold' if k in (1,8) or j in (3,11) else 'Red'
                    self.face(mat,m-10,m-1,m,m-9)
        for j in range(13):
            for k in range(9):
                x0,y0,z0 = self.xyz[-117]
                m = len(self.xyz)
                self.xyz.append((x0-self.b*.018,y0+self.a*.018,z0))
                if j and k:
                    mat='Gold' if k in (1,8) or j in (3,11) else 'Red'
                    self.face(mat,m-9,m,m-1,m-10)
        self.box('Bronze',x,y+.97,z,.16,2.19,.17)

    def dome(self, x,y,z,r,big=False):
        n=32 if big else 16
        def section(mat, profile):
            self.pillar(mat,x,y,z,[(r*a,r*h) for a,h in profile],n)
        section('Stone',[(1.12,0),(1,.12),(1,.74),(1.11,.81)])
        section('Marble',[(1.05,.78),(1.07,.84),(.99,.92)])
        section('Gold',[(1.02,.9),(1.02,.98)])
        drum = [(1,.96)] + [(cos(i*.174),.96+1.12*sin(i*.174)) for i in range(1,9)]
        section('Roof',drum)
        section('Gold',[(.26,2.03),(.29,2.12),(.16,2.17)])
        section('Marble',[(.18,2.1),(.18,2.43),(.23,2.48)])
        section('Roof',[(.25,2.47),(.105,2.71),(.028,2.84)])
        self.pillar('Gold',x,y,z,[(r*.041,r*2.73),(r*.012,r*3.21)],6)
        for i in range(n//2):
            a = tau*(2*i+1)/n
            self.pillar('Marble',x+r*cos(a),y+r*sin(a),z,[(.045*r,.1*r),(.045*r,.78*r)],6)
            if big:
                self.pillar('Window' if i%3 == 0 else 'Iron',x+r*.96*cos(a+.19635),
                            y+r*.96*sin(a+.19635),z,[(r*.079,.22*r),(r*.079,.623*r),(.01*r,.712*r)],6)
                for j,(rad,h) in enumerate(drum):
                    k=self.points((x+r*rad*1.019*cos(a+delta), y+r*rad*1.019*sin(a+delta), z+r*h)
                                  for delta in (-.019,.019))
                    if j:
                        self.face('Gold',k-2,k-1,k+1,k)

    def clockwork(self,x,y,z,s):
        # Four visible elevations each have a raised astronomical dial. Keep
        # the face dark and the hours luminous, tucked into a stepped bezel.
        for quarter in (0,1,3):
            a=quarter*pi*.5
            def dial(t,r,depth):
                px,py=r*cos(t),-1.006-depth
                return (x+s*(px*cos(a)-py*sin(a)),y+s*(px*sin(a)+py*cos(a)),z+s*r*sin(t))
            profile=[(.779,-.087),(.79,.017),(.81,.044),(.784,.077),(.74,.067),
                     (.687,.048),(.563,.056),(.546,.069),(.52,.056),(.08,.059)]
            for j,((r,off),mat) in enumerate(zip(profile,('','Stone','Bronze','Gold','Bronze',
                                                       'Gold','Cobalt','Gold','Bronze','Window'))):
                i=self.points(dial(k*tau/48,r,off) for k in range(48))
                if j:
                    self.bridge(mat,i-48,48)
            self.face('Gold',*range(i,i+48))
            for k in range(60):
                a0=k*tau/60
                t=.035 if not k%5 else .016
                r=.565 if not k%5 else .627
                self.panel('Gold' if k%5 else 'Window',dial(a0-t,r,.069),dial(a0-t,.68,.069),
                           dial(a0+t,.68,.069),dial(a0+t,r,.069))
            for theta,length,wid in ((.47,.48,.068),(2.57,.596,.04)):
                self.panel('Black',dial(theta+pi,.14,.087),dial(theta-pi/2,wid,.087),
                            dial(theta,length,.087),dial(theta+pi/2,wid,.087))
            for k in range(8):
                ang=pi*k/4
                self.panel('Bronze',dial(ang,.166,.109),dial(ang-.35,.076,.109),
                           dial(ang,.044,.109),dial(ang+.35,.076,.109))

    def campanile(self,x,y,base,s):
        def pt(u,v,h,ang):
            return (x+s*(u*cos(ang)-v*sin(ang)),y+s*(u*sin(ang)+v*cos(ang)),base+s*h)
        # The bell hangs free inside the open upper arcade.
        self.pillar('Bronze',x,y,base,[(s*r,s*h) for r,h in
                    ((.57,4.94),(.58,5.03),(.42,5.18),(.32,5.73),(.16,5.82),(.084,6.27))],16)
        self.pillar('Gold',x,y,base,[(s*r,s*h) for r,h in
                    ((.069,4.84),(.097,4.88),(.091,4.95),(.58,5),(.59,5.05))],16)
        for k in range(8):
            a=tau*(k+.5)/8
            for j in range(9):
                theta=pi*j/8
                p=self.points(pt(-.31*cos(theta),-.88,h,a) for h in (5.62+.54*sin(theta),6.21))
                if j:
                    self.face('Stone',p-2,p,p+1,p-1)
            # Decorative mouldings along the spire and the repeating lancets.
            for left,right,mat in ((-.24,-.074,'Black'),(.074,.24,'Black')):
                self.panel(mat,pt(left,-1.001,.41,a),pt(right,-1.001,.41,a),
                           pt(right,-1.001,1.35,a),pt((left+right)/2,-1.001,1.59,a),
                           pt(left,-1.001,1.35,a))
            self.beam('Gold',pt(0,1.24,6.7,a+pi/8),pt(0,.67,7.45,a+pi/8),s*.026)
            self.beam('Gold',pt(0,.67,7.45,a+pi/8),pt(0,.24,8.89,a+pi/8),s*.022)
            self.beam('Gold',pt(-.446,-1.103,4.99,a),pt(.446,-1.103,4.99,a),s*.026)
            for m in range(4):
                q=(m-1.5)*.202
                self.beam('Bronze',pt(q,-1.103,4.73,a),pt(q,-1.103,4.99,a),s*.017,4)
                self.beam('Stone',pt(q,-.97,4.12,a),pt(q,-1.061,4.57,a),s*.053,4)
        self.pennant(x,y,base+s*10.06,s*.63,'Wine')

    def spire(self, x,y,base,s,clock=False):
        def stack(mat, profile, n=8):
            self.pillar(mat,x,y,base,[(s*a,s*h) for a,h in profile],n)
        stack('Stone',[(1.04,0),(.92,3.8),(1,4.36),(1.17,4.55)])
        stack('Marble',[(1.14,4.5),(1.22,4.73),(1,4.82)])
        if clock or s>3:
            self.campanile(x,y,base,s)
        else:
            stack('Black',[(.72,4.8),(.72,6.22)])
        for k in range(8):
            a=k*pi*.25
            self.pillar('Marble',x+s*.93*cos(a),y+s*.93*sin(a),base,[(s*.12,s*4.79),(s*.12,s*6.28)],6)
        stack('Marble',[(1.03,6.2),(1.17,6.35),(1.19,6.58)])
        stack('Bronze',[(1.21,6.55),(1.21,6.71)])
        stack('Roof',[(1.25,6.69),(.66,7.43),(.24,8.87),(.12,9.7)])
        stack('Gold',[(.12,9.46),(.21,9.77),(.079,9.95),(.023,10.9)])
        if clock:
            z=base+3.24*s
            for j in range(8):
                a=tau*j/8
                self.pillar('Marble',x+.997*s*cos(a),y+.997*s*sin(a),base,[(.077*s,.01*s),(.042*s,4.44*s)],6)
            stack('Marble',[(1.05,1.87),(1.09,2),(1,2.14)])
            stack('Bronze',[(1.09,4.21),(1.09,4.34)])
            for side in (-1,1):
                self.box('Iron',x+side*.23*s,y-.948*s,base+.62*s,.22*s,.18*s,1.05*s)
            for j in range(8):
                a=tau*j/8
                self.pillar('Gold',x+1.119*s*cos(a),y+1.119*s*sin(a),base,[(.088*s,6.66*s),(.02*s,7.77*s)],5)
            self.clockwork(x,y,z,s)

    def outcrops(self):
        """Fractured sandstone buttresses between the outer wards and cliffs."""
        rng=Random(421)
        for sector in range(34):
            a=tau*(sector+rng.random())/34
            f=1-.84*exp(-((min(a,tau-a))/.44)**2)
            d=rng.uniform(158,179)
            self.anchor(d*sin(a),d*cos(a),-a)
            size=rng.uniform(9.1,18.2)
            h=rng.uniform(20,63)*f
            slope=rng.uniform(-.26,.26)
            for j in range(3):
                x=size*(1-j)*rng.uniform(.74,1.36)
                y=rng.uniform(-6,6)
                radius=size*(1-.21*j)
                top=h*(1-.24*j)*rng.uniform(.64,1.24)
                # The same vertical fracture persists through every layer.
                crack=[rng.uniform(.69,1.34) for _ in range(11)]
                layers=((0,1.52,'Shale'),(.21,1.33,'Shale'),(.39,.83,'Marl'),(.57,.78,'Marl'),
                        (.65,.72,'Shale'),(.66,.79,'Stone'),(.69,.78,'Marl'),(.79,.58,'Marl'),
                        (.85,.61,'Shale'),(.92,.53,'Marl'),(.94,.56,'Stone'),(1,.29,'Marl'))
                bend=rng.uniform(-.71,.71)*radius
                for k,(t,width,mat) in enumerate(layers):
                    z=top*t-31*(1-t)
                    ring=[]
                    for m,r in enumerate(crack):
                        theta=tau*m/len(crack)+.04*t
                        offset=radius*r*width
                        u=x+bend*t*t+offset*sin(theta)
                        v=y-offset*.68*cos(theta)
                        # Small differential weathering on the horizontal beds.
                        vz=z+slope*u+rng.uniform(-.64,.64)
                        ring.append((u,v,vz))
                    start=self.points(ring)
                    if k:
                        self.bridge(mat,start-len(crack),len(crack))
                self.face('Stone',*range(start,start+len(crack)))

    def mountains(self):
        """Three continuous belts of weathered stone above the evaporated lake.

        The former shore is low in the north. Leave an aperture above the
        aqueduct for the setting sun and the silhouette of the Little Mercy.
        """
        import numpy as np
        rng=np.random.default_rng(1697)
        self.anchor(0,0)
        for r in (21,520):
            start=self.points((r*sin(tau*k/256),r*cos(tau*k/256),-28) for k in range(256))
        self.bridge('Salt',start-256,256)

        def field(u, size, soft=.55):
            # Periodic value noise. Blend linear and cubic to get angular folds
            # running all the way down each face, with no north-facing seam.
            table=rng.uniform(-1,1,size)
            cell=np.floor(u*size).astype(int)
            f=u*size-cell
            f=f+soft*f*(1-f)*(2*f-1)
            return table[cell%size]*(1-f)+table[(cell+1)%size]*f

        for layer,(n,rows,toe,h) in enumerate(((1600,26,158,36),(1216,22,234,65),(992,15,330,100))):
            u=np.arange(n)/n
            a=u*tau
            q=(a+pi)%tau-pi
            opening=(1-.86*np.exp(-((q-.035)/.47)**2))*(1-.39*np.exp(-((q-.301)/.11)**2))
            massif=.33*field(u,13)+.23*field(u,29)+.16*field(u,61)
            divide=1-np.abs(field(u,85,.15))
            summit=h*(1+massif+.15*divide)+field(u,171,.08)*4+field(u,403,.12)*1.85
            summit=opening*summit+field(u,722,.07)*1.28+field(u,203,.09)*1.98+field(u,107,.12)*2.32
            # Fluvial channels: perturb the same drainage lines over the
            # whole slope, instead of pushing vertices independently.
            rib=field(u,147,.18)
            scree=field(u,387,.28)
            cut=np.exp(-np.square(rib*3.2))
            foot=toe+field(u,10)*14+field(u,39)*8+field(u,62)*4
            tilt=field(u,15)*3.6+field(u,26)*2+field(u,71)*.47
            fault=field(u,65)*4.4+field(u,313)*.82+field(u,624)*.53
            seam=field(u,39)*.64
            # Shale cleaves into ledges. The upper ridges have progressively
            # less local contrast as the distant ranges disappear into dust.
            bands=(('Shale','Shale','Marl','Marl','Marl','Marl','Stone','Marl','Marl','Marl','Shale','Marl'),
                   ('Marl','Marl','Marl','Stone','Marl','Marl','Marl','Marl','Marl','Marl','Marl','Marl'),
                   ('Highland',)*12)[layer]
            for j in range(rows+1):
                t=j/rows
                z=-32+(summit+32)*t
                z+=np.sin(pi*t)*(tilt+field(u,114)*.52+field(u,581,.25)*.37)
                strata=(z-tilt*1.4)/2.67+seam
                # Broad talus fan, vertical escarpment, broken shoulders.
                rise=27*(1-(1-t)**5)+11*t+14*t**6
                ledge=.83*np.tanh(4*np.sin(strata*1.37))+.55*np.cos(strata*2.62)
                channel=10*cut+4.6*rib+2.1*scree
                d=foot+rise+fault+channel*(.33+np.sin(t*2.37))*.68
                d+=ledge+1.4*field(u,126,.15)+.67*field(u,433)+.41*field(u,n)
                ring=self.points(zip(d*np.sin(a),d*np.cos(a),z))
                if j:
                    rock=np.floor((strata+last)*.5).astype(int)%len(bands)
                    for k in range(n):
                        p=ring+k
                        r=ring+(k+1)%n
                        self.face(bands[rock[k]],p-n,r-n,r,p)
                last=strata

    def finish(self):
        mesh=bpy.data.meshes.new('Vey')
        mesh.from_pydata(self.xyz,[],self.faces)
        fallback={'Marl':'Stone','Highland':'Ash','Shale':'Porphyry','Cypress':'Green'}
        for name in self.mats:
            mat=bpy.data.materials.get(name)
            mesh.materials.append(mat or bpy.data.materials[fallback[name]])
        for poly,index in zip(mesh.polygons,self.ids):
            poly.material_index=index
        mesh.update()
        obj=bpy.data.objects.new(mesh.name,mesh)
        obj['group']='City'
        bpy.context.collection.objects.link(obj)
        return obj


def build():
    city=Skyline()
    city.mountains()
    city.outcrops()
    city.aqueduct(0,103,0,28,2)
    city.aqueduct(-62,-23,pi/2,18,2)
    city.aqueduct(81,-24,pi/2,18,2)
    city.aqueduct(0,-64,0,24,2)
    city.aqueduct(0,53,0,14,1)
    landmarks=[(-31,40,19,7), (38.8,37.3,13.3,1.45), (22,-38,17,2), (-26,-29,13,-3),
               (-85,74,26,12), (55,72,15,5), (55,-95,24,8),(-97,-9,27,6)]
    for i,(x,y,w,h) in enumerate(landmarks):
        city.palace(x,y,w,w,h,True,True)
        if i in (1,3,5):
            city.spire(0,0,h,w*.273,i!=5)
            for side in (-1,1):
                city.dome(w*side*.36,-w*.33,h,w*.131)
        else:
            city.dome(0,0,h,w*.36,True)
            for side in (-1,1):
                for off in (-1,1):
                    city.spire(w*side*.405,w*off*.412,h,w*.069)
    rng=city.rng
    for j in range(-10,11):
        for i in range(-10,11):
            x,y=14*i+rng.uniform(-2,2),14*j+rng.uniform(-2,2)
            dist=hypot(x,y)
            if dist<33 or dist>157 or abs(x+62)<7 or abs(x-81)<8 or abs(y-103)<7 or abs(y+64)<8 or abs(y-53)<5:
                continue
            # Keep the entire ferry berth and the observatory sightline open.
            if -17<x<39 and 13<y<59:
                continue
            if any(hypot(x-a,y-b)<w*.74+8 for a,b,w,h in landmarks):
                continue
            if rng.random()<.12:
                continue
            w,d=rng.uniform(7,13),rng.uniform(8,13)
            h=rng.uniform(-15,1.3) + dist*.038
            channel=y>0 and abs(x)<y*.35
            if channel:
                h-=7
            feature=rng.random() if not channel else .92
            city.palace(x,y,w,d,h,dist<65,feature<.226)
            if feature<.106:
                s=rng.uniform(1.34,2.98)
                if y>0 and .18 < x/(y+10) < .46:
                    s=min(s,max(.76,((y+10)*.045-h)/11))
                city.spire(0,0,h,s,dist<89 and y<0)
            elif feature<.226:
                city.dome(0,0,h,min(w,d)*.407,dist<75)
    for x,y,theta,z,hoist in (
            (-19.4,29,.57,-6.1,True), (32,14,-1.12,-8.3,True),
            (-24,59,.24,-5.4,True), (30,60,-.33,-5.4,True),
            (9,62,.08,-7.4,False), (-33,-6,pi/2,-7.6,True),
            (-39,-24,2.09,-6.4,False), (4,-31,pi,-6.54,True),
            (31,-9,-1.65,-5.3,False), (37,-26,-2.22,-8.4,True)):
        city.quay(x,y,theta,z,hoist)
    return city.finish()

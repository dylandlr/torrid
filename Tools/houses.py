"""Ground-floor trades of Vey. Metre-space meshes and matching walk obstacles.

The central aisle and readable desks stay clear of the exterior door. All
rotations, including the three optional room orientations, are applied by
the city exporter after the geometry and interaction points are returned.
"""
from math import pi, tau, sin, cos
from random import Random
from undercroft import arc, at, gear, lamp, tube
from quay import barrel, crate, leaf, note, sphere, urn
import possessions
import ward_openings
import roof_tales

# Ground stone, trim, panelling, clerestory, roof, cloth, lamplight.
PALETTES = [
    ('Marble', 'Ivory', 'Cobalt', 'Salt', 'Roof', 'Jade', (.57,.91,1.)),
    ('Stone', 'Lichen', 'Wood', 'Marble', 'Cypress', 'Green', (1.,.84,.45)),
    ('Slate', 'Bronze', 'Black', 'Porphyry', 'Iron', 'Canvas', (1.,.42,.18)),
    ('Salt', 'Marble', 'Roof', 'Stone', 'Wood', 'Wine', (.75,.62,1.)),
    ('Ash', 'Stone', 'Wood', 'Cobalt', 'Roof', 'Canvas', (.33,.79,1.)),
    ('Ivory', 'Stone', 'Porphyry', 'Marble', 'Jade', 'Red', (1.,.71,.36)),
]

# Half width, north setback, ceiling, upper floors, desk offset and depth,
# counter run, aisle side with an interior screen. Positive Y goes inland.
PLANS = [
    (5.10,4.60,5.00,2, .00,.38,2.00,0),
    (4.40,3.56,4.25,1,-.54,.24,3.82,1),
    (4.82,4.39,4.63,0, .62,.02,1.86,-1),
    (5.12,4.20,4.68,1, .30,.17,3.38,0),
    (4.54,4.60,5.25,0,-.42,.61,1.74,1),
    (4.82,3.96,4.28,1, .84,.13,2.12,-1),
    (5.17,4.60,5.75,1,-.64,.36,1.89,0),
    (4.89,4.13,4.80,2, .00,.62,3.22,1),
    (4.51,4.37,4.42,1, .43,-.24,1.85,-1),
    (4.95,4.23,5.06,1,-.78,.17,1.95,1),
    (4.67,4.37,4.29,2, .00,.72,2.72,0),
    (5.10,4.60,4.50,0, .81,.00,1.92,-1),
    (4.53,4.18,4.27,1,-.46,.10,1.89,1),
    (4.99,3.79,4.47,2, .00,.55,3.78,0),
    (5.10,4.60,4.67,1, .59,.02,3.34,-1),
    (4.85,4.46,5.36,2,-.51,.58,2.38,1),
    (5.12,4.23,4.77,1, .40,.23,3.84,-1),
    (4.76,4.60,5.98,0, .00,.90,1.94,0),
]


def pane(g,x,z,width,height,lit,trim,arched):
    """High windows are recessed opaque lights. Ground windows are open."""
    with at(g,x,0,z):
        g.box('Window' if lit else 'Black',0,-.027,height*.5,width,.074,height)
        g.box(trim,0,-.074,-.03,width+.35,.26,.15)
        for s in (-1,1):
            g.box(trim,s*(width*.5+.053),-.068,height*.5,.113,.19,height+.08)
        g.box('Brass',0,-.078,height*.5,.046,.053,height)
        g.box('Bronze',0,-.079,height*.65,width,.059,.069)
        if arched:
            arc(g,trim,width*.5,width*.5+.12,height,.81,.09,-.07,10)
            verts=[(cos(pi*j/10)*width*.5,-.066,height+.405*width*sin(pi*j/10)) for j in range(11)]
            g.quad('Window' if lit else 'Black',*verts)
        else:
            g.box(trim,0,-.053,height+.034,width+.29,.26,.138)


def pitched(g,mat,width,length,h):
    """Ridge runs north–south. Solid bargeboards close the ends."""
    a,b=width/2,length/2
    for sign in (-1,1):
        with at(g,yaw=0 if sign==1 else pi):
            g.quad(mat,(0,-b,h),(a,-b,0),(a,b,0),(0,b,h))
            g.quad('Wood',(-a,-b,0),(a,-b,0),(0,-b,h))
            for s in (-1,1):
                g.beam('Brass',(s*a,-b-.023,0),(0,-b-.023,h),.076,6)
            for j in range(1,7):
                y=b*(j/3.5-1)
                g.beam('Iron',(a,y,0),(0,y,h),.036,5)
    g.beam('Bronze',(0,-b-.1,h),(0,b+.1,h),.1,8)


def cupola(g,x,y,z,r,h,roof):
    with at(g,x,y,z):
        g.turn('Marble',0,0,[(.96*r,-.05),(.94*r,.42*h),(.99*r,.46*h)],16)
        for j in range(10):
            with at(g,yaw=tau*j/10):
                g.box('Black',0,-.932*r,.25*h,.41*r,.08,.28*h)
                g.box('Window',0,-.963*r,.25*h,.22*r,.04,.23*h)
        g.turn(roof,0,0,[(1.12*r,.44*h),(1.09*r,.54*h),(.91*r,.72*h),
                           (.56*r,.83*h),(.12*r,.88*h),(.05*r,h)],20)
        for t,s in ((.44,1.14),(.55,1.09),(.88,.15)):
            g.turn('Brass',0,0,[(s*r,t*h),(s*r,t*h+.077)],20)


def crest(g,x,y,z,r,face,hand=False):
    with at(g,x,y,z,0,True):
        g.turn('Black',0,0,[(r*1.05,-.028),(r*1.03,.12)],20)
        g.turn(face,0,0,[(r,.123),(r*.96,.151)],20)
        g.band('Gold',0,0,r,.144,r*.075,.042,24)
        for k in range(12):
            a=k*tau/12
            g.box('Brass',r*.77*cos(a),r*.77*sin(a),.17,r*.18,r*.05,.04,a)
        if hand:
            for a,length in ((1.11,.75),(3.59,.48)):
                g.box('Gold',r*length*.5*cos(a),r*length*.5*sin(a),.207,r*length,.061,.042,a)
        else:
            g.box('Gold',0,0,.194,r*.57,r*.57,.072,pi/4)
        g.turn('Glow' if not hand else 'Black',0,0,[(r*.117,.20),(r*.09,.27)],10)


def stack(g,x,y,z,r,h):
    g.turn('Porphyry',x,y,[(r*1.15,z-.03),(r*.85,z+h*.5),(.78*r,z+h)],10)
    for f in (.21,.7,.93):
        g.turn('Iron',x,y,[(r*1.11,z+h*f),(r*1.11,z+h*f+.142)],10)
    g.turn('Black',x,y,[(r*.62,z+h),(r*.62,z+h+.021)],10)


class House:
    def __init__(self,g,index):
        self.g=g
        self.i=index
        self.d,self.k=divmod(index,3)
        self.rng=Random(8451+index*157)
        (self.stone,self.trim,self.dark,self.upper,self.roof,
         self.fabric,self.hue)=PALETTES[self.d]
        (self.w,self.n,self.h,self.levels,self.dx,
         self.dy,self.run,self.screen)=PLANS[index]
        self.upperrooms=[]
        self.walls=[]
        self.lights=[]

    def block(self,x,y,w,d):
        self.walls.append([x-w/2,y-d/2,x+w/2,y+d/2])

    def solid(self,mat,x,y,w,d,h):
        self.block(x,y,w,d)
        self.g.box(mat,x,y,h*.5,w,d,h)

    def base(self):
        g,w,n,h=self.g,self.w,self.n,self.h
        length=n+4.6
        mid=n-length/2
        g.box(self.dark,0,mid,-.084,2*w,length,.18)
        g.box(self.dark,0,mid,h+.07,2*w+.32,length+.26,.21)
        self.solid(self.stone,0,n-.15,2*w,.30,h)
        # The low sills are real obstacles. Empty panels above admit daylight.
        for s in (-1,1):
            self.solid(self.stone,s*(w-.14),mid,.28,length-.6,h)
            for x,width in ((w-.35,.70),(1.57,.72)):
                self.solid(self.stone,s*x,-4.45,width,.30,h)
            u=(w+1.23)/2
            width=w-2.63
            self.solid(self.dark,s*u,-4.45,width,.30,1.13)
            g.box(self.stone,s*u,-4.45,(h+3.15)*.5,width,.30,h-3.15)
            g.box(self.trim,s*u,-4.45,1.15,width+.11,.49,.17,0,.027)
            g.box(self.dark,s*u,-4.45,3.16,width+.17,.40,.13)
            ward_openings.opening(self,s*u,width,s)
            # Compound jambs visible from the street and from inside.
            x=1.345*s
            self.block(x,-4.48,.44,.69)
            for mat,z,a,b in ((self.dark,0,.22,.21),(self.trim,.36,.175,.16),
                              (self.dark,2.37,.2,.23),('Brass',2.53,.21,.20)):
                top={0:.36,.36:2.37,2.37:2.53,2.53:2.63}[z]
                g.turn(mat,x,-4.48,[(a,z),(b,top)],10)
            g.box(self.trim,s*(w-.078),mid,.47,.53,length,.94)
            for z in (.19,1.01,h-.31):
                g.box(self.dark,s*(w-.08),mid,z,.592,length,.131)
            for y in (-3.97,mid-1.45,mid+1.45,n-.46):
                g.box(self.dark,s*(w-.29),y,h*.5,.205,.22,h)
                g.box(self.trim,s*(w-.34),y,h-.37,.45,.43,.36)
            g.box(self.trim,s*(w-.24),-4.58,h/2,.40,.28,h)
        g.box(self.stone,0,-4.45,(3.36+h)*.5,2.44,.30,h-3.36)
        ward_openings.portal(self)
        # Street labels are attached to the dark fascia in Unreal.
        g.box(self.dark,0,-4.727,3.77,4.90,.266,.72)
        for z in (3.43,4.11):
            g.box('Brass',0,-4.856,z,4.95,.036,.042)
        for z,mat,hgt in ((.30,self.dark,.51),(1.,self.trim,.20),(h-.36,self.dark,.25)):
            g.box(mat,0,n-.27,z,w*2,.211,hgt)
        for y in (mid-2.62,mid,mid+2.62):
            g.box(self.trim,0,y,h-.18,2*w-.55,.231,.36)
            for s in (-1,1):
                g.beam(self.dark,(s*(w-.35),y,h-1.43),(s*(w-1.66),y,h-.16),.118,5)
        # Independent floorboards, tile bands and threshold inlays.
        if self.d in (0,5,2):
            for j in range(9):
                for k in range(8):
                    tone=self.rng.choice((self.trim,self.trim,self.stone)) if self.d!=2 else 'Ash'
                    g.box(tone,(j-4)*(2*w-.5)/9,mid+(k-3.5)*(length-.6)/8,.014,
                          (2*w-.5)/9-.014,(length-.6)/8-.014,.019)
        else:
            for j in range(32):
                g.box('Wood' if j%5 else 'Ash',0,mid+(j-15.5)*(length-.6)/32,
                      .014,w*2-.54,(length-.6)/32-.009,.019)
        g.box(self.fabric,self.dx*.36,-2.27,.032,2.02,3.64,.015)
        for s in (-1,1):
            for x in (.81,.924):
                g.box('Brass',self.dx*.36+s*x,-2.27,.043,.037,3.65,.01)
            for j in range(9):
                g.box(self.trim,self.dx*.36+s*.79,-3.8+j*.38,.054,.112,.112,.012,pi/4)
        if self.screen:
            x=self.screen*(w-1.46)
            self.solid(self.dark,x,-2.07,2.28,.143,1.075)
            for side in (-1,1):
                g.box(self.trim,x+side*1.087,-2.07,1.48,.132,.187,2.96)
            for j in range(7):
                g.box('Brass',x+(j-3)*.277,-2.07,1.87,.069,.072,1.75)
            g.box(self.trim,x,-2.07,2.77,2.37,.203,.149)


    def elevations(self):
        """The rear lanes receive finished elevations as well as the front."""
        g,w,n,h=self.g,self.w,self.n,self.h
        mid=(n-4.6)/2
        for side in (1,2,3):
            span=w if side==2 else (n+4.6)/2
            with at(g,0,mid,0,side*pi/2):
                with at(g,0,-(n-mid if side==2 else w)):
                    g.box(self.dark,0,-.073,.118,2*span,.207,.23)
                    for z in (.882,h-.604):
                        g.box(self.trim,0,-.038,z,2*span,.174,.122)
                    for j in (-1,0,1):
                        x=.617*j*span
                        pane(g,x,1.134,1.29,h-2.56,
                             self.rng.random()<.33,self.trim,self.d in (0,1,5))
                        for s in (-1,1):
                            g.box(self.dark,x+s*.422,-.077,h*.5-.15,.047,.07,h-2.57)
                            if self.d in (1,3,4):
                                g.box(self.dark,x+s*.964,-.083,h*.5-.15,.395,.107,h-2.55)
                                for t in (.25,.72):
                                    g.box('Brass',x+s*.962,-.151,1.134+t*(h-2.56),.417,.048,.092)
                    if self.d in (0,5):
                        for j in (-1,1):
                            x=j*.31*span
                            g.box(self.trim,x,-.077,h*.5,.264,.207,h-.12)
                            g.box('Brass',x,-.189,h*.5,.064,.032,h-1.01)
                            g.box(self.dark,x,-.096,h-.67,.493,.295,.251)
                    if self.d==2:
                        for z in (h-.86,.58):
                            g.beam('Bronze',(-span,-.185,z),(span,-.185,z),.075,8)
                            for s in (-1,1):
                                g.beam('Brass',(s*.37*span,-.185,z),(s*.37*span+.152,-.185,z),.133,8)

        for s in (-1,1):
            # Arched fanlights and swinging shop emblems over the open screens.
            u=s*(w+1.23)*.5
            length=w-2.63
            for x in (1.94*s,(w-.717)*s):
                g.box('Brass',x,-4.636,2.04,.071,.064,2.12)
            g.box(self.dark,u,-4.64,1.034,length+.103,.134,.14)
            g.box(self.trim,u,-4.695,.54,length-.197,.119,.636,0,.013)
            g.box(self.dark,u,-4.76,.54,length-.298,.035,.486)
            if self.k==0:
                for k in range(7):
                    g.box(self.trim,u+length*.109*(k-3),-4.789,.551,.161,.032,.156,pi/4)
            elif self.k==1:
                for j in range(-2,3):
                    g.box(self.trim,u+length*.145*j,-4.791,.558,length*.118,.058,.422,0,.015)
                    g.box(self.fabric,u+length*.145*j,-4.826,.558,length*.088,.018,.334)
            else:
                for j in (-1,1):
                    g.box('Brass',u,-4.799,.545+j*.132,length-.444,.042,.045)
                g.box(self.fabric,u,-4.804,.542,length*.64,.054,.179)
            if self.d in (0,5):
                if self.k==0:
                    with at(g,u,0):
                        arc(g,self.trim,length*.434,length*.481,2.625,.481,.108,-4.55,13)
                    for j in range(1,8):
                        a=j*pi/8
                        g.beam('Brass',(u,-4.558,2.61),(u+length*.46*cos(a),-4.558,2.625+.217*length*sin(a)),.022,5)
                x=s*(w-.295)
                for j in (-1,0,1):
                    g.turn('Ivory',x+.143*j,-4.693,[(.071,.237),(.053,h-.51)],7)
                for z in (.326,h-.477):
                    g.box(self.dark,x,-4.68,z,.654,.371,.145)
                    g.box('Gold',x,-4.694,z+.106,.621,.392,.048)
                crest(g,u,-4.62,3.716,.352,self.fabric)
            elif self.d==2:
                x=s*(w-.312)
                g.turn('Bronze',x,-4.769,[(.112,.061),(.123,h-.16)],9)
                for z in (.252,1.401,2.976,h-.343):
                    g.turn('Brass',x,-4.769,[(.156,z),(.144,z+.119)],9)
                with at(g,u,-4.645,3.708,0,True):
                    gear(g,.369,0,.123,.103,11,'Bronze',.092)
                    for j in range(3):
                        g.box('Gold',0,0,.033,.62,.093,.113,j*pi/3)
                    g.turn('Window',0,0,[(.128,.121),(.093,.163)],9)
            else:
                # Patch-seamed awnings with a scalloped border. The lintel
                # stays behind the lettering so neither jamb is obscured.
                for j in range(8):
                    a=u+length*(j/8-.5)
                    b=a+length/8
                    tint=self.fabric if j%2 else self.trim
                    g.quad(tint,(a,-5.071,2.984),(b,-5.071,2.984),
                           (b,-4.60,3.367),(a,-4.60,3.367))
                    g.quad(tint,(a,-4.60,3.342),(b,-4.60,3.342),
                           (b,-5.071,2.963),(a,-5.071,2.963))
                    g.quad(tint,(a,-5.071,2.99),(a,-5.071,2.841),((a+b)*.5,-5.071,2.744),
                           (b,-5.071,2.841),(b,-5.071,2.99))
                for a in (u-length/2,u+length/2):
                    g.beam('Bronze',(a,-4.653,2.609),(a,-5.052,2.984),.042,6)
                g.beam('Brass',(u-length/2,-5.064,2.981),(u+length/2,-5.064,2.981),.036,6)
                if self.d==1:
                    for j in range(3):
                        x=u+.54*(j-1)
                        urn(g,x,-4.653,1.238,'Stone',.136)
                        for p in range(12):
                            leaf(g,self.rng,x,-4.653,1.49,p*2.4,.315,self.rng.uniform(-.16,.52))
                elif self.d==4:
                    with at(g,u,-4.63,3.733,0,True):
                        g.band('Bronze',0,0,.364,0,.062,.13,20)
                        for j in range(4):
                            g.box('Wood',0,0,.05,.954,.073,.096,j*pi/4)
                        g.turn('Gold',0,0,[(.139,.077),(.098,.156)],8)
                else:
                    for j in range(3):
                        x=u+.39*(j-1)
                        g.box(('Wine','Canvas','Jade')[j],x,-4.678,3.807,.32,.137,.745)
                        g.box('Ivory',x,-4.756,3.674,.334,.051,.076)

        # Inward-facing door leaves fold flush against the window returns.
        for s in (-1,1):
            x=s*1.727
            g.box(self.dark,x,-4.247,1.236,.627,.144,2.43)
            for z in (.632,1.829):
                g.box(self.trim,x,-4.168,z,.463,.038,.955)
                g.box(self.dark,x,-4.129,z,.364,.052,.821)
            g.box('Brass',x,-4.094,1.227,.591,.064,.086)
            sphere(g,'Gold',x+.14*s,-4.02,1.214,.072)
        for j in range(16):
            a=pi*j/16
            b=pi*(j+1)/16
            # Visible stone between the door arch and the horizontal fascia.
            x0,x1=1.27*cos(a),1.27*cos(b)
            z0,z1=2.48+.88*sin(a),2.48+.88*sin(b)
            for y,facing in ((-4.575,1),(-4.324,-1)):
                verts=[(x1,y,z1),(x0,y,z0),(x0,y,3.388),(x1,y,3.388)]
                g.quad(self.stone,*verts[::facing])

        # Inlaid routes from threshold to register, and beam-end medallions.
        for s in (-1,1):
            for y in (mid-2.62,mid,mid+2.62):
                with at(g,s*(w-1.33),y-.124,h-.191,0,True):
                    g.turn('Brass',0,0,[(.156,0),(.148,.047)],9)
                    g.turn(self.fabric,0,0,[(.113,.049),(.071,.081)],8)
        for j in range(4):
            y=-3.531+j*.819
            g.box(self.trim,self.dx*.36,y,.046,.265,.265,.013,pi/4)
            g.box(self.fabric,self.dx*.36,y,.055,.183,.183,.014,pi/4)
        for t in (-.859,.859):
            g.box('Brass',t,-4.471,.026,.088,.422,.036)

    def skyline(self):
        g,w,n,h=self.g,self.w,self.n,self.h
        d,k=self.d,self.k
        mid=(n-4.6)*.5
        length=n+4.6
        for z,margin,mat in ((h-.096,.158,self.trim),(h+.07,.213,self.dark),(h+.175,.179,'Brass')):
            g.box(mat,0,mid,z,2*w+margin*2,length+margin*2,.14)
        for level in range(self.levels):
            sill=h+.22+level*2.84
            inset=(.06,.30,.11)[k]+level*(.42 if d!=4 else .05)
            a=w-inset
            b=length/2-inset
            import upper_rooms
            self.upperrooms.append(upper_rooms.shell(self,level,a,b,mid,sill))
            for side in range(4):
                span,bound=(a,b) if side%2==0 else (b,a)
                with at(g,0,mid,sill,side*pi/2):
                    with at(g,0,-bound):
                        for j in (-1,0,1):
                            pane(g,j*span*.635,.48,1.12 if d!=4 else 1.48,1.42,
                                 self.rng.random()>.53,self.trim,d in (0,5))
                        for s in (-1,1):
                            g.box(self.dark,(span-.112)*s,-.02,1.38,.202,.184,2.81)
                        if side==0 and d in (1,3,4):
                            for x in (-.316,.316):
                                g.box(self.dark,x*span,-.046,1.38,.136,.15,2.84)
                            for s in (-1,1):
                                g.beam(self.dark,(s*.4*span,-.059,.1),(s*.894*span,-.059,2.74),.088,4)
            g.box(self.trim,0,mid,sill+2.82,a*2+.33,b*2+.33,.22)
        z=h+.24+2.84*self.levels
        g.box(self.dark,0,mid,z,2*w+.06,length+.08,.19)
        if d==0:
            # Ward pavilion, chemist's corner lantern and mortuary cupola.
            x=(0.,-2.07,0.)[k]
            cupola(g,x,mid,z,(2.10,1.57,2.82)[k],(4.6,4.15,5.72)[k],self.roof)
            for s in (-1,1):
                for j in (-1,1):
                    a,b=s*(w-.49),mid+j*(length/2-.49)
                    g.box(self.trim,a,b,z+.40,.73,.73,.89)
                    g.turn('Roof',a,b,[(.44,z+.84),(.33,z+1.11),(.02,z+1.78)],8)
                g.box(self.trim,0,mid+s*(length/2-.18),z+.27,2*w,.32,.47)
            if k==0:
                roof_tales.hospital(self,z)
            if k==1:
                stack(g,2.62,mid+1.57,z,.46,2.83)
        elif d==1:
            # Sawtooth glasshouse, raised orchard ventilators and kitchen flue.
            count=(2,3,1)[k]
            for j in range(count):
                with at(g,2*w*((j+.5)/count-.5),mid,z+.07):
                    pitched(g,'Opal' if k==1 else self.roof,2*w/count,length+.40,2.32 if k==2 else 1.58)
            if k==2:
                stack(g,2.82,mid+1,z,.63,3.72)
            if k==0:
                for x in (-w*.5,w*.5):
                    cupola(g,x,mid,z+1.22,.71,2.3,'Bronze')
        elif d==2:
            # Brick flues, roof tank and an elevated inspection clock.
            if k==0:
                for x,t in ((-3.24,6.95),(-.45,4.25),(2.63,5.44)):
                    stack(g,x,mid+.75,z,.74,t)
                for x in (-3.24,-.45):
                    tube(g,'Bronze',[(x,mid,z+2.9),(x,mid-2.25,z+2.9),(x,mid-2.88,z+2.1),
                                     (x,mid-2.88,z+.06)],.32,10)
            if k==1:
                for x in (-2.15,2.15):
                    g.turn('Iron',x,mid,[(1.66,z),(1.66,z+2.63),(.14,z+3.25)],16)
                    for j in range(4):
                        g.turn('Brass',x,mid,[(1.72,z+.4+j*.65),(1.73,z+.51+j*.65)],16)
            if k==2:
                g.box('Porphyry',-.91,mid,z+2.13,3.74,3.84,4.22)
                crest(g,-.91,mid-1.925,z+2.31,1.52,'Marble',True)
                cupola(g,-.91,mid,z+4.18,2.04,3.08,'Bronze')
            for j in range(12):
                g.box('Iron',w*(j/6-.92),-4.51,z+.59,.07,.1,1.23)
            g.box('Bronze',0,-4.51,z+1.21,w*2,.128,.12)
        elif d==3:
            # Roof terraces and the long hanging silk of the dyers.
            for s in (-1,1):
                for y in (-4.05,n-.51):
                    g.turn('Wood',(w-.47)*s,y,[(.107,z),(.096,z+3.37)],8)
                g.box('Marble',s*(w-.12),mid,z+.44,.264,length,.81)
            for j in range(4):
                y=-3.92+j*2.24
                for s in (-1,1):
                    g.beam('Bronze',(s*(w-.47),y,z+3.04),(0,y,z+2.47),.038,4)
                for a in range(7):
                    x=(a-3)*1.09
                    top=z+2.49+.116*abs(x)
                    cloth=self.rng.choice(('Wine','Canvas','Red','Cobalt','Ivory'))
                    g.box(cloth,x,y,top-.81,.87,.042,1.74)
                    g.box('Gold',x,y,top-1.53,.88,.052,.041)
            for s in (-1,1):
                g.box(self.trim,0,mid+s*(length/2-.13),z+.39,w*2,.244,.62)
        elif d==4:
            # North-facing timber gables and a working pilot's mast.
            width=2*w/(1+k)
            for j in range(1+k):
                with at(g,width*(j-k/2),mid,z+.044):
                    pitched(g,self.roof,width,length+.38,3.58-k*.69)
            x=2.15 if k!=1 else -2.40
            g.turn('Wood',x,mid,[(.22,z),(.096,z+6.1)],10)
            for s in (-1,1):
                for y in (-3.,3.):
                    g.beam('Bronze',(x,mid,z+5.27),(s*(w-.37),mid+y,z+.31),.036,5)
            g.beam('Wood',(x-1.4,mid,z+4.49),(x+1.4,mid,z+4.49),.095)
            g.box('Red',x+.94,mid,z+5.61,1.88,.05,.72)
            g.box('Ivory',x+1.04,mid,z+5.61,.212,.079,.72)
        else:
            # Stacked civic parapets, flanking pinnacles, and a narrow sanctuary.
            for j in range(3):
                g.box(self.trim if j%2 else self.stone,0,mid,z+.27+j*.58,2*w-j*1.01,length-j*1.05,.61)
            for s in (-1,1):
                a=s*(w-.8)
                g.turn('Jade',a,-3.69,[(.62,z+.24),(.54,z+1.23),(.069,z+3.16)],8)
            if k==2:
                g.box(self.upper,0,mid,z+3.1,4.5,5.03,3.21)
                crest(g,0,mid-2.53,z+3.16,1.28,'Jade')
                cupola(g,0,mid,z+4.64,2.35,5.13,'Jade')
            elif k==0:
                for s in (-1,1):
                    cupola(g,s*2.18,mid,z+1.6,1.21,3.91,'Bronze')
            else:
                with at(g,0,mid,z+1.7):
                    pitched(g,'Jade',2*w-2.10,length-2,2.37)

    def desk(self):
        g,x,y,width=self.g,self.dx,self.dy,self.run
        self.block(x,y,width,1.03)
        with at(g,x,y):
            self.worktop()
            self.record()
        self.focus=[x,y-.18,1.17]
        self.lights.append([x-.54,y-.29,1.74,*self.hue,600,4.0])
        lamp(g,.15,-1.47,3.26,self.d in (0,4),.89,ceiling=self.h-.08)
        self.lights.append([.15,-1.47,3.07,1.,.71,.41,1150,6.])

    def chair(self,x,style):
        # Tucked inside a rear knee recess. Remains inside the desk footprint.
        g=self.g
        with at(g,x,.302):
            if style==0:
                g.turn('Wood',0,0,[(.207,.031),(.097,.138),(.065,.472),(.212,.541)],10)
                g.turn(self.fabric,0,0,[(.205,.521),(.205,.622),(.151,.652)],10)
                return
            mat='Iron' if style==1 else 'Wood'
            for s in (-1,1):
                for k in (-1,1):
                    g.box(mat,s*.209,k*.138,.29,.063,.067,.526)
                g.box(mat,s*.222,.154,.974,.067,.091,1.041+style*.046)
                g.turn('Brass',s*.222,.154,[(.05,1.483),(.066,1.528),(.021,1.615)],7)
            g.box(mat,0,0,.519,.511,.423,.12,0,.029)
            g.box(self.fabric,0,0,.595,.477,.402,.096,0,.03)
            g.box(mat,0,.154,1.457,.511,.093,.099)
            if style==2:
                for j in range(3):
                    g.box(mat,.094*(j-1),.16,1.004,.044,.045,.866)
            else:
                g.box(self.fabric,0,.154,1.014,.389,.074,.85,0,.017)
                g.box('Gold',0,.095,1.267,.136,.032,.136,pi/4)

    def worktop(self):
        g,w,i=self.g,self.run,self.i
        a=w/2
        # All work surfaces meet at 1.09. Shape the upper face around the
        # chair, retaining a common folded-paper clearance for the blue zero.
        mat=('Marble','Jade','Ash','Wood','Lichen','Wood','Bronze','Ash','Wood',
             'Wood','Wood','Marble','Roof','Iron','Wood','Porphyry','Slate','Ivory')[i]
        if i in (1,3,10,13,16):
            # The two drawer banks are separated by an open seat well.
            for s in (-1,1):
                b=a-.39
                x=s*(.333+b/2)
                g.box(self.dark,x,0,.544,b,.879,1.012)
                rows=3 if i in (13,16) else 4
                for j in range(rows):
                    z=.16+.82*(j+.5)/rows
                    for k in (-1,1):
                        u=x+k*b*.248
                        g.box(mat,u,-.45,z,b*.466,.073,.72/rows,0,.022)
                        g.box('Black',u,-.495,z,.209,.035,.086)
                        g.box('Brass',u,-.522,z,.132,.036,.057)
                g.box('Brass',x,0,.099,b+.062,.915,.133)
        elif i in (6,8,17):
            # Cast tripods with openwork braces and a stone reading shelf.
            for s in (-1,1):
                x=s*(a-.202)
                g.turn(self.dark,x,0,[(.201,.029),(.191,.108),(.133,.187),
                       (.072,.69),(.124,.836),(.173,1.)],10)
                g.box(mat,x,0,.102,.376,.771,.152,0,.024)
                g.beam('Brass',(x,-.01,.256),(x*.44,-.18,1.),.046,6)
                g.box(mat,x,0,.938,.34,.84,.134,0,.031)
            g.box('Bronze',0,-.231,.26,w-.39,.073,.098)
            g.box(self.fabric,0,-.436,.617,.632,.027,.79)
            for z in (.316,.371):
                g.box('Gold',0,-.458,z,.636,.019,.033)
        elif i==5:
            for s in (-1,1):
                g.box('Wood',s*(a-.19),0,.51,.173,.784,.967)
            g.box('Wood',0,0,.249,w-.287,.823,.106)
            for j in range(5):
                urn(g,(j-2)*.341,-.136,.309,'Marble' if j%2 else 'Porphyry',.148)
            for j in range(17):
                g.box('Ash' if j%3==0 else 'Wood',(j-8)*w/17,0,.917,w/17-.005,.927,.186)
        elif i in (0,2,14,15):
            for s in (-1,1):
                x=s*(a-.23)
                for v in (-1,1):
                    g.turn(mat,x,.318*v,[(.098,.026),(.107,.118),(.048,.291),
                           (.071,.676),(.147,.793),(.123,.982)],8)
                    g.turn('Brass',x,.318*v,[(.086,.13),(.074,.206)],8)
                g.box(self.dark,x,0,.216,.103,.686,.084)
            g.box(mat,0,-.325,.918,w-.328,.211,.181)
            g.box(self.dark,0,-.107,.236,w-.356,.092,.081)
        else:
            # Paired wooden trestles and a narrow, woven sill.
            for s in (-1,1):
                x=s*(a-.166)
                for v in (-1,1):
                    g.beam('Wood',(x,v*.368,.033),(x,-v*.231,1.061),.074,5)
                g.box('Brass',x,0,.484,.18,.146,.103)
            g.box('Wood',0,0,.478,w-.176,.138,.126)
            g.box('Bronze',0,-.299,.968,w-.025,.092,.101)
        # The open gap at back accommodates a pushed-in chair's backrest.
        g.box(mat,0,-.061,1.039,w,.875,.102,0,.026)
        g.box('Brass' if i in (0,6,8,15,16,17) else self.dark,0,-.511,1.044,w-.042,.026,.049)
        for s in (-1,1):
            g.box(mat,s*(a/2+.156),.441,1.039,a-.312,.13,.102,0,.021)
        self.chair(0,(1,2,3,0,0,0,0,1,2,0,2,0,2,0,3,1,2,0)[i])

    def record(self):
        g,i=self.g,self.i
        def paper(mat='Ivory',width=.713,ink='Ash'):
            if i not in (0,3,5,10,14):
                g.box(self.dark,0,-.18,1.109,width+.026,.531,.038)
            g.box(mat,0,-.18,1.147,width,.506,.046,0,.013)
            for j in range(7):
                g.box(ink,-width*.36,-.305+j*.044,1.173,.112+.058*sin(j),.01,.005)

        def inkwell(x,y):
            g.turn('Black',x,y,[(.103,1.09),(.111,1.18),(.063,1.229),(.076,1.263)],9)
            g.turn('Gold',x,y,[(.074,1.22),(.075,1.244)],9)
            g.beam('Gold',(x,y,1.194),(x+.154,y+.02,1.704),.015,6)
            g.quad('Ivory',(x+.07,y+.02,1.395),(x+.17,y+.019,1.478),
                   (x+.19,y+.018,1.782),(x+.078,y+.018,1.606))
            for j in range(4):
                r=.013+j*.006
                g.turn('Cobalt',x-.11-.125*cos(j*1.34),y-.078-.14*sin(j*2.4),
                       [(r,1.091),(r,1.095)],8)

        def bowl(x,y,r,m):
            g.turn(m,x,y,[(.52*r,1.09),(r,1.09+.62*r),(.88*r,1.09+.67*r),
                          (.41*r,1.09+.184*r)],11)

        def book(x,y,tint,w=.36,z=1.09):
            g.box(tint,x,y,z+.017,w,.474,.034)
            g.box('Marble',x,y,z+.053,w-.021,.448,.041)
            g.box(tint,x,y,z+.082,w,.474,.02)

        if i==0:  # The discharge book, open beside a travelling cot model.
            g.box('Roof',0,-.18,1.112,.944,.562,.044,0,.014)
            paper(width=.897)
            g.box('Gold',.194,-.161,1.175,.012,.462,.011)
            for x in (.32,-.326):
                g.box('Bronze',x,-.18,1.172,.073,.012,.011)
            for s in (-1,1):
                g.box('Iron',s*.732,.02,1.153,.342,.621,.127,0,.026)
            for k in range(3):
                g.turn('Marble',-.732,.18-k*.188,[(.075,1.213),(.074,1.333),(.04,1.361)],8)
            g.box('Ivory',.732,.02,1.258,.312,.539,.096,0,.026)
            g.box('Jade',.732,-.041,1.312,.301,.322,.021)
            lamp(g,-.462,.267,1.49,True,.65,post=1.09)
        elif i==1:  # Mint twists, apothecary scales and sorting wells.
            paper()
            for s in (-1,1):
                g.box('Wood',s*1.35,0,1.208,.93,.724,.236,0,.025)
                for j in range(3):
                    for k in range(2):
                        x=s*(1.04+j*.311)
                        y=.30-k*.41
                        h=1.52+self.rng.uniform(.05,.293)
                        g.turn(('Jade','Bronze','Cobalt')[j],x,y,[(.104,1.326),(.129,h-.14),(.07,h-.04),(.07,h)],8)
                        g.turn('Marble',x,y,[(.13,1.377),(.129,1.454)],8)
                        g.turn('Wood',x,y,[(.061,h),(.069,h+.081)],8)
            g.turn('Ivory',-.563,-.063,[(.042,1.09),(.217,1.488),(.189,1.505),(.081,1.191)],9)
            for j in range(6):
                a=tau*j/6
                g.beam('Green' if j%2 else 'Lime',(-.563,-.07,1.24),
                       (-.56+.213*cos(a),-.063+.215*sin(a),1.59+.107*sin(j*4.46)),.046,6)
            bowl(.584,-.09,.24,'Bronze')
            g.beam('Stone',(.566,-.09,1.187),(.787,-.14,1.588),.057,7)
        elif i==2:  # Ebony slate with a ruled box and spare tablets.
            paper('Slate',.792,'Ivory')
            for s in (-1,1):
                g.box('Marble',s*.181,-.18,1.173,.019,.38,.004)
                g.box('Marble',0,-.18+s*.19,1.173,.38,.019,.004)
                for j in range(4):
                    g.box('Black',s*(.489+j*.098),-.06,1.287+.057*j,.071,.597,.376+j*.114)
                    g.box('Brass',s*(.489+j*.098),-.37,1.226,.046,.029,.211)
                g.box('Wood',s*.654,-.376,1.177,.468,.083,.163)
        elif i==3:  # Eight loose beans in front of seed packets.
            g.box('Wood',0,-.18,1.113,.924,.617,.045)
            paper('Marble',.79)
            for k in range(8):
                a=tau*k/8
                sphere(g,'Porphyry' if k%3 else 'Cypress',.261*cos(a),-.18+.186*sin(a),1.196,.036,.678,6)
            for s in (-1,1):
                for j in range(3):
                    x=s*(.661+j*.403)
                    g.box('Bronze',x,.00,1.193,.391,.612,.209)
                    for k in range(4):
                        y=-.17+k*.126
                        g.box('Ivory',x,y,1.322+k*.053,.305,.058,.296+k*.077)
                        g.box(('Green','Red','Canvas')[j],x,y-.033,1.425+k*.082,.132,.014,.054)
        elif i==4:  # A row of graft tags, a chipped pot and a cutting.
            paper('Marble',.556)
            self.shrub(-.563,.046,1.094,.211)
            g.beam('Wood',(.52,-.06,1.09),(.68,.14,1.96),.049,6)
            g.beam('Wood',(.628,.111,1.712),(-.45,.152,1.704),.035,6)
            for j in range(3):
                x=.396-.235*j
                g.beam('Bronze',(x,.137,1.72),(x,.129,1.572),.014,5)
                g.box('Ivory',x,.124,1.478,.163,.023,.243)
                g.box('Roof',x,.107,1.426,.086,.011,.064)
            for j in range(7):
                leaf(g,self.rng,.62,.134,1.78,j*1.71,.189,.273*sin(j*1.81))
        elif i==5:  # Carved block, cooked pear halves and four stacked bowls.
            g.box('Wood',0,-.143,1.111,.819,.617,.04)
            paper('Marble',.648)
            bowl(-.691,-.132,.293,'Bronze')
            for k in range(6):
                t=tau*k/6
                sphere(g,'Canvas' if k%2 else 'Red',-.693+.156*cos(t),-.128+.156*sin(t),
                       1.259,.096,1.13,7)
            for j in range(4):
                z=1.09+j*.066
                g.turn('Ivory' if j%2 else 'Jade',.672,.044,[(.126,z),(.243,z+.134),(.226,z+.151),
                       (.161,z+.051)],12)
            g.beam('Wood',(.416,-.313,1.119),(.774,-.277,1.118),.028,6)
            sphere(g,'Wood',.844,-.266,1.129,.084,.412)
        elif i==6:  # The rejected chime.
            paper('Ash',.592,'Marble')
            for x in (-.479,-.841):
                g.box('Iron',x,.069,1.437,.06,.157,.692)
            g.box('Wood',-.659,.069,1.779,.514,.199,.074)
            for x,z,r in ((-.658,1.32,.158),(.482,1.145,.131),(.735,1.145,.10)):
                g.turn('Bronze',x,.069,[(r,z),(.76*r,z+.081),(.54*r,z+.218),(.097*r,z+.314)],13)
                g.turn('Gold',x,.069,[(r*1.01,z+.031),(.95*r,z+.052)],13)
                sphere(g,'Black',x,.069,z,.05,1.18)
            g.beam('Gold',(-.658,.069,1.59),(-.658,.069,1.764),.027)
            g.beam('Black',(-.687,-.094,1.325),(-.636,-.03,1.507),.01,4)
            g.beam('Wood',(.374,-.24,1.117),(.834,-.24,1.117),.032,6)
            sphere(g,'Iron',.798,-.249,1.164,.089,1.21,7)
        elif i==7:  # A drill console with three levers and a small ink pad.
            paper()
            for j in range(3):
                x=-1.36+.366*j
                g.box('Iron',x,-.039,1.197,.347,.624,.21,0,.022)
                g.box('Black',x,-.05,1.304,.09,.34,.022)
                y=.22 if j%2 else -.239
                g.beam('Brass',(x,-.087,1.222),(x,y,1.593),.041,6)
                sphere(g,'Red' if j==1 else 'Jade',x,y,1.597,.104,1.06)
            g.box('Wood',.745,-.147,1.152,.518,.449,.122)
            g.box('Cobalt',.745,-.147,1.22,.476,.379,.03)
            for j in range(3):
                with at(g,1.205,-.09,.0,0,True):
                    g.turn('Marble',0,1.177+.182*j,[(.088,-.363),(.088,.272)],9)
            for x in (.162,.209,.256):
                g.turn('Black',x,-.125,[(.015,1.17),(.017,1.182)],7)
        elif i==8:
            paper()
            g.box('Iron',-.613,.021,1.269,.559,.574,.36,0,.058)
            crest(g,-.613,.092,1.57,.267,'Marble',True)
            for j in range(3):
                g.box('Window',-.775+.163*j,-.286,1.235,.103,.028,.078)
            with at(g,.62,.05,1.108):
                gear(g,.226,0,.084,.067,11,'Brass',.054)
                g.box('Bronze',0,0,.04,.412,.059,.064)
                g.box('Bronze',0,0,.04,.061,.412,.064)
            g.box('Canvas',.225,-.17,1.176,.121,.266,.009,-.142)
            sphere(g,'Red',.209,-.121,1.186,.021,.683)
        elif i==9:
            g.box('Ivory',0,-.123,1.115,.834,.644,.049)
            g.box('Canvas',0,-.163,1.152,.598,.357,.036)
            for k in range(15):
                g.box('Wine',-.27+k*.039,-.318,1.173,.019,.011,.007)
            for s in (-1,1):
                for j in range(3):
                    with at(g,s*(.574+.086*(j%2)),.032,1.255+j*.281,0,True):
                        g.turn(('Wine','Roof','Jade')[j],0,0,[(.157,-.301),(.153,.382)],11)
                        g.turn('Marble',0,0,[(.086,.378),(.091,.414)],9)
                        g.turn('Ash',0,0,[(.051,.417),(.056,.428)],8)
            for x in (-.315,-.152,.326):
                g.turn('Wine',x,.20,[(.099,1.091),(.098,1.268)],9)
                g.turn('Brass',x,.20,[(.11,1.26),(.11,1.311)],9)
        elif i==10:
            g.box('Cobalt',0,-.18,1.111,.812,.532,.042)
            paper()
            inkwell(.855,-.038)
            for j in range(4):
                book(-.918,.017,('Wine','Black','Wood','Roof')[j],.472,1.09+.106*j)
            for j in range(4):
                g.beam('Canvas',(.409+j*.061,-.284,1.106),(.54+j*.061,.079,1.111),.019,6)
            for j in range(3):
                g.band('Jade',-.288+.068*j,.018,.028,1.172,.013,.007,10)
        elif i==11:
            for s in (-1,1):
                for j in range(6):
                    g.box('Ivory' if j%2 else 'Roof',s*.621,-.025,
                          1.136+.083*j,.52,.504,.081,0,.026)
            g.box('Marble',0,-.099,1.134,.65,.636,.072,0,.023)
            g.box('Cobalt',0,-.188,1.182,.467,.439,.021)
            for k in range(8):
                t=tau*k/8
                for q in range(5):
                    a=tau*q/5
                    sphere(g,'Ivory',.181*cos(t)+.023*cos(a),
                           -.18+.172*sin(t)+.023*sin(a),1.195,.017,.41,5)
                sphere(g,'Wood',.181*cos(t),-.18+.172*sin(t),1.201,.015,.7,6)
        elif i==12:
            for j in range(5):
                for k in range(3):
                    g.box(('Jade','Roof','Marble')[(j+k)%3],(j-2)*.352,(k-1)*.264-.061,1.122,
                          .342,.256,.061,0,.014)
            for j in range(6):
                g.band('Opal',(j-2.5)*.179,-.083,.042,.982,.012,.016,10)
            for s in (-1,1):
                g.beam('Ivory',(0,.155,1.162),(.189*s,.014,1.162),.014,5)
            for j in range(5):
                g.beam('Ivory',(-.253,-.276+j*.05,1.164),(-.414,-.269+j*.05,1.164),.011,4)
            bowl(-.691,.013,.166,'Marble')
            g.beam('Canvas',(.391,.219,1.174),(.742,-.19,1.173),.018,7)
        elif i==13:
            g.box('Wood',0,-.082,1.126,1.644,.728,.072)
            g.box('Black',0,-.395,1.166,.708,.058,.018)
            for j in range(4):
                x=-1.477+j*.224
                g.turn('Brass',x,-.066,[(.07,1.098),(.078,1.376)],10)
                g.turn('Jade',x,-.066,[(.064,1.377),(.063,1.418)],8)
            for j in range(13):
                t=2.4*j
                g.box('Gold',-.507+.188*cos(t),-.14+.19*sin(t),1.173,.017,.074,.018,t)
            g.box('Iron',.539,-.11,1.182,.446,.091,.044,.31)
            g.box('Bronze',.83,-.018,1.186,.163,.135,.079,.31)
            for j in range(2):
                g.box('Black',1.437,.012,1.158+j*.128,.652,.543,.122,0,.039)
                g.box('Gold',1.437,-.262,1.162+j*.128,.519,.039,.041)
        elif i==14:
            g.box('Wine',0,-.07,1.112,3.17,.755,.043)
            paper('Marble',.64)
            bowl(-.754,-.013,.279,'Ivory')
            for x in (-1.24,1.29):
                urn(g,x,-.026,1.138,'Bronze',.182,True)
            g.turn('Marble',.814,.04,[(.193,1.14),(.332,1.219)],12)
            sphere(g,'Canvas',.836,.041,1.26,.229,.531,11)
            for s in (-1,1):
                g.box('Gold',s*.471,-.017,1.144,.038,.376,.042)
                sphere(g,'Gold',s*.467,.164,1.138,.078,.312)
        elif i==15:
            # Sloping oak register with the old strip of silk left between pages.
            with at(g,0,-.18,1.158):
                start=len(g.v)
                g.box('Wood',0,.104,-.054,1.19,.797,.101,0,.023)
                g.box('Ivory',0,.051,.009,.929,.602,.018)
                g.box('Red',.238,-.027,.023,.064,.636,.012)
                for j in range(7):
                    g.box('Black',-.28,-.183+.068*j,.021,.238,.014,.009)
                g.v[start:]=[(x,y,z+max(-.044,y*.206)) for x,y,z in g.v[start:]]
            inkwell(.804,-.102)
            for j in range(3):
                book(-.842,-.017,'Wine',.367,1.09+j*.097)
        elif i==16:
            paper()
            g.quad('Marble',(-.362,-.394,1.178),(.36,-.395,1.178),(.062,-.062,1.186))
            for k in range(4):
                for j in range(3):
                    a=.73+.28*k
                    h=1.167+.044*((j+3*k)%7)
                    g.turn('Gold' if k%2 else 'Bronze',a,-.33+j*.193,[(.084,1.093),(.083,h)],10)
            for s in (-1,1):
                a=-1.047
                g.quad('Ivory',(a-.384,-.08,1.117),(a+.383,-.079,1.117),
                       (a+.533,-.074+s*.208,1.275),(a-.533,-.075+s*.208,1.275))
                g.quad('Marble',(a-.417,-.079+s*.125,1.191),(a+.418,-.079+s*.125,1.192),
                       (a,-.078,1.568))
            for j in range(3):
                book(-1.61,-.04,'Roof',.284,1.09+.094*j)
        else:
            paper('Marble',.428)
            for s in (-1,1):
                g.turn('Bronze',s*.871,.136,[(.078,1.09),(.046,2.19)],8)
                g.turn('Gold',s*.871,.136,[(.088,2.184),(.041,2.31)],8)
            g.box('Brass',0,.134,2.132,1.884,.066,.095)
            for j in range(6):
                x=(j-2.5)*.281
                z=1.70+.101*sin(j*1.7)
                g.beam('Gold',(x,.132,2.14),(x,.134,z+.168),.014,5)
                g.box('Ivory',x,.132,z,.212,.015,.393)
                with at(g,x,.112,z,0,True):
                    g.band('Jade',0,0,.054,.0,.016,.021,12)
                for v in (-.123,-.083,.108):
                    g.box('Ash',x,.111,z+v,.136,.01,.011)
            g.beam('Canvas',(.711,.127,1.325),(.682,.139,1.164),.023,6)

    def shelf(self,s,kind,y=.11):
        g=self.g
        x=(self.w-.712)*s
        self.block(x,y,.758,3.2)
        with at(g,x,y,0,-s*pi/2):
            g.box(self.dark,0,.297,1.49,3.16,.1,2.94)
            for a in (-1.54,0,1.54):
                g.box('Wood',a,0,1.52,.096,.62,3.03)
            for j in range(5):
                z=.26+j*.653
                g.box(self.dark,0,0,z,3.162,.733,.104)
                g.box('Bronze',0,-.37,z+.029,3.16,.044,.053)
                if j==4: break
                for a in (-.768,.768):
                    if kind=='vials' or (kind=='mixed' and j%2):
                        for m in range(4):
                            dx=a+(m-1.5)*.31
                            h=self.rng.uniform(.18,.425)
                            tint=self.rng.choice(('Black','Jade','Roof','Bronze','Marble'))
                            g.turn(tint,dx,-.045,[(.102,z+.054),(.104,z+h),(.059,z+h+.05),(.06,z+h+.096)],7)
                            g.turn('Gold',dx,-.045,[(.066,z+h+.093),(.069,z+h+.133)],7)
                    elif kind=='linen':
                        for m in range(4):
                            g.box(self.rng.choice(('Ivory','Jade','Canvas','Wine')),a,0,z+.12+m*.125,
                                  self.rng.uniform(.84,1.27),.512,.118,0,.034)
                    elif kind=='records':
                        for m in range(3):
                            g.box(self.trim,a+(m-1)*.45,-.027,z+.292,.413,.48,.47)
                            g.box('Black',a+(m-1)*.45,-.269,z+.31,.25,.02,.12)
                            g.box('Gold',a+(m-1)*.45,-.284,z+.32,.197,.021,.072)
                    else:
                        for m in range(8):
                            dx=a+(m-3.5)*.156
                            h=self.rng.uniform(.329,.559)
                            g.box(self.rng.choice(('Wine','Bronze','Wood','Jade','Black')),dx,-.03,
                                  z+.057+h*.5,.142,.341,h)
                            g.box('Brass',dx,-.209,z+.145,.147,.027,.044)

    def bench(self,x,y,width,depth=.78,mat='Wood'):
        g=self.g
        self.block(x,y,width,depth)
        g.box(mat,x,y,.892,width,depth,.151,0,.022)
        g.box('Bronze',x,y,.777,width-.14,depth-.17,.094)
        for s in (-1,1):
            g.box(mat,x+s*(width*.5-.18),y,.423,.157,depth-.176,.84)
        return .972

    def shrub(self,x,y,z,r):
        g=self.g
        urn(g,x,y,z,'Bronze',r)
        for j in range(19):
            leaf(g,self.rng,x,y,z+1.89*r,j*2.4,self.rng.uniform(.39,1.98)*r,self.rng.uniform(.56,2.2)*r)


    def ward(self):
        g,w,n=self.g,self.w,self.n
        if self.k==0:  # Iron hospital beds with enamel rails and privacy drapes.
            for s in (-1,1):
                x=s*(w-1.61)
                for y in (-2.46,.02,2.41):
                    self.block(x,y,2.24,1.08)
                    g.box('Iron',x,y,.461,2.125,1.038,.096)
                    g.box('Ivory',x,y,.612,2.07,.97,.246,0,.083)
                    g.box('Roof',x-s*.32,y,.734,1.424,1.032,.129,0,.035)
                    g.box('Marble',x+s*.716,y,.803,.468,.773,.197,0,.073)
                    for a in (-1,1):
                        for b in (-1,1):
                            g.turn('Iron',x+a*1.072,y+b*.49,[(.043,.011),(.046,1.09)],6)
                        g.beam('Brass',(x+a*1.072,y-.49,1.08),(x+a*1.072,y+.49,1.08),.043,6)
                    if y<1:
                        g.box('Bronze',x,y+1.16,2.85,2.23,.058,.064)
                        for t in range(6):
                            g.box('Canvas' if t%2 else 'Marble',x+s*(.27+t*.141),y+1.155,
                                  2.07,.154,.087,1.59)
                        self.block(x+s*.624,y+1.155,.88,.095)
            for a,b in ((.42,2.04),(2.04,.42)):
                g.box('Jade',0,n-.391,2.8,a,.182,b)
            self.bench(0,n-1.,2.8)
            for x in (-.91,-.42,.38,.89):
                urn(g,x,n-1.,.972,'Marble',.176)
        elif self.k==1:
            self.shelf(-1,'vials')
            self.shelf(1,'mixed',.14)
            self.bench(0,n-1.12,4.88,1.02)
            for x in (-1.38,-.45,.45,1.38):
                g.turn('Jade',x,n-1.12,[(.25,.97),(.348,1.14),(.31,1.53),
                      (.078,1.62),(.078,1.85),(.15,1.91)],12)
                g.turn('Gold',x,n-1.12,[(.143,1.91),(.06,2)],10)
                g.turn('Opal',x,n-1.12,[(.349,1.26),(.334,1.37)],12)
            crest(g,0,n-.34,2.94,.773,'Cobalt')
        else:
            self.shelf(-1,'records')
            for x,y in ((0,n-1.37),(w-1.4,.12)):
                self.block(x,y,2.48,1.13)
                with at(g,x,y):
                    for s in (-1,1):
                        g.box('Ash',s*.78,0,.36,.285,.92,.71)
                    for z,r,m in ((.70,.98,'Velvet'),(.84,.94,'Wood'),(1.19,1.,'Black'),(1.28,.84,'Bronze')):
                        ring=[(-1.31,-.31),(.51,-.546),(1.21,-.35),(1.21,.35),(.51,.546),(-1.31,.31)]
                        p=g.points([(a*r,b*r,t) for t in (z,z+(.35 if z==.84 else .14)) for a,b in ring])
                        g.strip(m,p,6)
                        g.face(m,*range(p+6,p+12))
                    for a in (-.73,0,.77):
                        g.box('Brass',a,-.48,1.,.26,.06,.062)
            for x in (-2.17,2.17):
                self.block(x,n-1.2,.92,.92)
                g.turn('Marble',x,n-1.2,[(.45,0),(.29,.16),(.24,1.09),(.43,1.2)],10)
                urn(g,x,n-1.2,1.2,'Black',.365,True)
            arc(g,'Brass',1.01,1.19,2.08,1.52,.123,n-.386,19)
            g.box('Velvet',0,n-.336,1.98,1.89,.125,3.17)

    def gardens(self):
        g,w,n=self.g,self.w,self.n
        if self.k==0:
            self.shelf(-1,'records')
            self.shelf(1,'records')
            self.bench(0,n-1.04,5.60,1.)
            for k in range(7):
                x=(k-3)*.75
                self.shrub(x,n-1.,.967,.223)
                g.box('Ivory',x,n-1.43,.949,.341,.21,.024)
            for s in (-1,1):
                for j in range(3):
                    x=s*(2.13+j*.72)
                    self.block(x,-3.54,.69,.69)
                    barrel(g,x,-3.54,0,.321)
        elif self.k==1:
            # The mother tree is staked and bound at every graft.
            y=n-1.42
            self.block(0,y,2.08,2.08)
            g.turn('Stone',0,y,[(.77,0),(1.01,.73),(1.04,.82)],16)
            g.turn('Ash',0,y,[(.96,.81),(.94,.89)],16)
            g.turn('Wood',0,y,[(.304,.81),(.173,2.04),(.106,3.09)],8)
            for j in range(13):
                a=2.4*j
                x,b=cos(a)*1.47,y+sin(a)*1.1
                z=2.18+j*.14
                tube(g,'Wood',[(0,y,1.21+.11*j),(.74*x,(b+y)*.5,z-.327),(x,b,z)],.068,6)
                for k in range(16):
                    leaf(g,self.rng,x,b,z,k*2.4,.218+k*.033,self.rng.uniform(-.39,.64))
                sphere(g,'Red' if j%2 else 'Canvas',x,b,z-.096,.118,1.15)
            for s in (-1,1):
                x=s*(w-.911)
                self.block(x,.30,1.02,3.81)
                g.box('Wood',x,.3,.38,.99,3.74,.73)
                for j in range(5):
                    self.shrub(x,.75*j-1.23,.75,.289)
        else:
            self.shelf(1,'vials')
            self.solid('Porphyry',-.22,n-1.14,3.51,1.61,2.58)
            g.box('Black',-.22,n-1.98,1.34,2.25,.16,1.73)
            arc(g,'Stone',1.076,1.302,1.33,.79,.24,n-1.96,16)
            for j in range(11):
                x=(j-5)*.157-.22
                g.turn('Sun' if j%2 else 'Window',x,n-2.084,[(.12,.49),(.08,.76),(.008,1.12+.26*sin(j*1.84))],6)
            g.box('Iron',-.22,n-1.14,2.72,3.65,1.71,.32)
            g.box('Ash',-.22,n-1.14,3.65,1.8,1.297,1.63)
            self.block(-w+1.01,0,1.16,4.38)
            g.box('Wood',-w+1.01,0,.51,1.15,4.33,.99)
            for k in range(6):
                y=k*.67-1.61
                g.turn('Bronze',-w+1.01,y,[(.184,1.),(.32,1.17)],10)
                for j in range(7):
                    a=j*tau/7
                    sphere(g,('Red','Canvas','Lime')[k%3],-w+1.01+.179*cos(a),y+.172*sin(a),1.19,.086,1.1,6)
            self.lights[1]=[-.22,n-2.28,1.24,1.,.36,.12,1170,5.99]

    def works(self):
        g,w,n=self.g,self.w,self.n
        y=n-1.55
        if self.k==0:
            # Tuning dais with a bell suspended between engine frames.
            self.block(0,y,4.01,1.88)
            g.box('Black',0,y,.191,4,1.78,.38)
            for s in (-1,1):
                g.box('Iron',s*1.73,y,2.2,.31,.71,4.21)
                g.beam('Bronze',(s*1.73,y,3.14),(s*.731,y,4.1),.144)
            g.box('Wood',0,y,4.09,4.24,.61,.41)
            g.turn('Bronze',0,y,[(1.22,1.2),(1.14,1.39),(.882,1.73),(.625,2.66),
                                  (.584,3.25),(.34,3.48),(.167,3.89)],20)
            for r,z in ((1.18,1.33),(.66,2.68),(.617,3.14)):
                g.turn('Gold',0,y,[(r,z),(r,z+.053)],20)
            sphere(g,'Iron',0,y,1.103,.23,1.3,10)
            for s in (-1,1):
                x=s*(w-1.05)
                for j in range(5):
                    a=j*.83-2.12
                    self.block(x,a,1.06,.82)
                    g.turn('Iron',x,a,[(.33,.02),(.39,.77),(.38,.86)],9)
                    g.turn('Sun',x,a,[(.314,.86),(.307,.886)],9)
                    g.beam('Bronze',(x,a,.89),(x,a,4.5),.065,6)
        elif self.k==1:
            self.shelf(-1,'books')
            self.shelf(1,'records',.06)
            self.bench(0,y+.31,4.08)
            for s in (-1,1):
                x=s*.949
                g.box('Iron',x,y+.32,1.19,.556,.38,.51)
                with at(g,x,y+.31,1.76,0,True):
                    gear(g,.52,0,.13,.143,14,'Brass',.115)
                    for a in (0,pi/3,2*pi/3):
                        g.box('Iron',0,0,.034,.92,.092,.111,a)
            for s in (-1,1):
                x=s*2.64
                self.block(x,-2.94,1.21,.81)
                crate(g,x,-2.94,0,1.17)
                crate(g,x,-2.94,.66,.863)
        else:
            self.shelf(1,'books')
            self.bench(.0,y+.44,5.66)
            for x in (-1.84,0,1.84):
                g.box('Wood',x,y+.43,2.27,1.54,.603,2.61)
                g.box('Black',x,y+.117,2.13,1.34,.049,2.22)
                crest(g,x,y+.06,2.91,.684,'Marble',True)
                g.beam('Brass',(x,y+.031,2.23),(x+.154,y+.031,1.39),.02)
                with at(g,x+.154,y,1.39,0,True):
                    g.turn('Brass',0,0,[(.175,0),(.197,.08),(.13,.157)],14)
            for j in range(4):
                with at(g,-w+.38,j*1.48-2.22,2.03+.46*sin(j*3.4),pi/2,True):
                    gear(g,.613,0,.086,.089,13,'Bronze',.11)
                    for a in (0,pi/3,2*pi/3):
                        g.box('Gold',0,0,.052,1.144,.076,.09,a)

    def cloth(self):
        g,w,n=self.g,self.w,self.n
        if self.k==0:
            self.shelf(1,'linen',.303)
            for j in range(4):
                x=-w+1.42
                y=1.89*j-2.81
                self.block(x,y,1.64,1.64)
                g.turn('Wood',x,y,[(.675,.01),(.791,1.1)],12)
                for z,r in ((.09,.734),(.81,.789),(1.03,.827)):
                    g.turn('Iron',x,y,[(r,z),(r,z+.093)],12)
                g.turn(('Wine','Jade','Opal','Canvas')[j],x,y,[(.74,1.108),(.758,1.139)],12)
                g.beam('Ash',(x,y,1.12),(x+.46,y-.49,2.16),.05,6)
            for j in range(8):
                x=(j-3.5)*.69
                g.box(('Red','Wine','Roof','Jade')[j%4],x,n-.58,2.36,.61,.034,3.51)
                for z in (.79,1.01,3.96):
                    g.box('Gold',x,n-.591,z,.616,.045,.08)
            self.block(0,n-.58,5.59,.18)
        elif self.k==1:
            self.shelf(1,'books')
            self.shelf(-1,'linen')
            g.box('Roof',0,n-.43,2.23,4.39,.171,2.31)
            for s in (-1,1):
                g.box('Wood',s*2.20,n-.49,2.23,.13,.187,2.46)
                g.box('Wood',0,n-.51,2.23+s*1.14,4.6,.204,.151)
            roof_tales.blackboard(self)
            for x in (-1.88,0,1.88):
                self.bench(x,2.66,1.47)
                note(g,x+.27,2.542,.982)
                for j in range(3):
                    with at(g,x-.37+j*.209,2.60,1.074,0,True):
                        g.turn(('Wine','Jade','Canvas')[j],0,0,[(.092,-.27),(.092,.274)],10)
                        g.turn('Black',0,0,[(.038,.275),(.038,.302)],8)
        else:
            roof_tales.window(self)
            for s in (-1,1):
                x=s*(w-1.29)
                self.solid('Marble',x,.33,1.56,5.5,.78)
                g.box('Roof',x,.33,.793,1.32,5.12,.061)
                for j in range(6):
                    y=j*.885-1.84
                    g.box('Ivory',x,y,.84,1.57,.115,.16)
                    tube(g,'Bronze',[(x+s*.704,y,.83),(x+s*.704,y,1.24),
                         (x+s*.515,y,1.39),(x+s*.275,y,1.39),(x+s*.275,y,1.262)],.054,6)
            for y in (.144,2.28):
                g.beam('Ash',(-w+.30,y,3.51),(w-.30,y,3.51),.044,5)
                for j in range(8):
                    x=(j-3.5)*1.066
                    g.box('Marble' if j%3 else 'Canvas',x,y,2.883,.93,.031,1.27)
                    g.box('Roof',x,y,2.36,.934,.043,.069)
            for x in (-1.33,0,1.33):
                self.block(x,n-.99,1.21,.87)
                crate(g,x,n-.99,0,1.14)
                for j in range(4):
                    g.box('Ivory' if j%2 else 'Marble',x,n-.99,.704+j*.124,.981,.636,.125,0,.049)

    def pilots(self):
        g,w,n=self.g,self.w,self.n
        y=n-1.18
        if self.k==0:
            # Split reeds and a small loom with a suspended half-finished sail.
            self.shelf(-1,'linen')
            for j in range(4):
                x=w-.974
                b=1.082*j-1.14
                self.block(x,b,1.057,1.06)
                barrel(g,x,b,.01,.458)
                for k in range(14):
                    a=k*tau/14
                    g.beam('Green' if k%3 else 'Canvas',(x+.227*cos(a),b+.23*sin(a),1.19),
                           (x+.46*cos(a),b+.46*sin(a),2.27+.63*sin(k*4.+.916*j)),.032,5)
            self.block(0,y,3.88,1.21)
            for s in (-1,1):
                g.box('Wood',s*1.79,y,1.55,.251,.461,3.1)
                g.box('Wood',s*1.79,y,.172,.384,1.21,.31)
            for z in (.86,1.83,2.91):
                g.beam('Bronze',(-1.96,y,z),(1.96,y,z),.114,10)
            for j in range(35):
                x=(j-17)*.086
                g.box('Ivory',x,y,1.92,.019,.028,2.04)
            for j in range(13):
                g.box('Canvas' if j%4 else 'Roof',0,y-.043,.949+j*.064,3.18,.053,.061)
        elif self.k==1:
            self.shelf(-1,'records')
            self.shelf(1,'records')
            self.bench(0,y,4.48)
            for j in range(6):
                x=(j-2.5)*.72
                g.box('Brass',x,y,1.224,.57,.546,.52,0,.048)
                g.box('Black',x,y-.285,1.306,.442,.043,.084)
                g.box('Ivory',x,y-.293,1.20,.19,.044,.211)
                g.turn('Black',x,y,[(.123,1.469),(.091,1.575)],9)
            crest(g,0,n-.432,2.81,1.03,'Marble',True)
            for x in (-2.57,-1.71,1.71,2.57):
                g.box('Wood',x,n-.44,2.43,.80,.21,1.82)
                for j in range(6):
                    g.box('Ivory',x,n-.561,1.77+j*.26,.642,.039,.148)
        else:
            self.shelf(1,'vials')
            for x in (-2.53,-1.28,0,1.28,2.53):
                self.block(x,y,1.19,1.19)
                barrel(g,x,y,.014,.55)
                if x:
                    barrel(g,x,y,1.468,.43)
            for j in range(3):
                x=-w+1.47
                b=2.154*j-2.69
                self.block(x,b,1.94,1.94)
                g.turn('Wood',x,b,[(.408,0),(.153,.282),(.132,.714),(.72,.807),(.72,.916)],12)
                for s in (-1,1):
                    g.turn('Wood',x+s*.79,b,[(.182,0),(.082,.44),(.185,.49)],8)
                    urn(g,x+s*.38,b,.917,'Bronze',.137)
                g.turn('Ivory',x,b,[(.224,.917),(.244,.953)],12)

    def civic(self):
        g,w,n=self.g,self.w,self.n
        y=n-1.23
        if self.k==0:
            for s in (-1,1):
                self.shelf(s,'records',.017)
            self.bench(0,y,5.05,1.07,'Marble')
            for x in (-1.57,0,1.57):
                g.turn('Brass',x,y,[(.313,.97),(.12,1.24),(.053,2.17),(.11,2.24)],10)
                g.beam('Gold',(x-.6,y,2.07),(x+.6,y,2.07),.062,6)
                for s in (-1,1):
                    u=x+s*.52
                    g.turn('Bronze',u,y,[(.082,1.261),(.263,1.364)],10)
                    for a in (0,2.1,4.2):
                        g.beam('Brass',(u+.238*cos(a),y+.238*sin(a),1.36),(u,y,2.092),.013,4)
                    if s>0:
                        g.turn('Salt',u,y,[(.191,1.37),(.021,1.58)],9)
            crest(g,0,n-.421,3.68,1.02,'Jade')
        elif self.k==1:
            roof_tales.notary(self)
            self.shelf(-1,'records',.121)
            self.shelf(1,'books')
            self.solid('Slate',0,y+.214,4.55,1.39,3.73)
            with at(g,0,y-.494,1.87,0,True):
                g.turn('Iron',0,0,[(1.64,0),(1.63,.22),(1.39,.331)],24)
                gear(g,1.343,.28,.223,.168,22,'Brass',.112)
                g.band('Bronze',0,0,.879,.337,.139,.155,20)
                for j in range(8):
                    g.box('Gold',0,0,.496,1.421,.099,.087,j*pi/8)
                g.turn('Jade',0,0,[(.321,.519),(.227,.61)],10)
            self.block(0,y-.81,3.24,.75)
        else:
            for s in (-1,1):
                x=s*(w-1.733)
                for j in range(4):
                    b=j*1.54-2.91
                    self.block(x,b,2.36,.692)
                    g.box('Wood',x,b,.468,2.34,.682,.148)
                    g.box('Wood',x,b-.29,.724,2.34,.101,.78)
                    for a in (-1,1):
                        g.box('Wood',x+a*.95,b,.277,.11,.617,.552)
                    if j%2:
                        note(g,x,b,.57,.151)
            self.bench(0,y,4.46,1.13,'Ivory')
            for j in range(22):
                x=(j-10.5)*.18
                u=1.19+.217*(.5+.5*cos(j*1.81))
                g.turn('Marble',x,y,[(.064,.964),(.063,u)],8)
                g.turn('Sun',x,y,[(.04,u),(.049,u+.06),(.004,u+.146)],6)
            crest(g,0,n-.43,3.47,1.68,'Roof')
            for x in (-2.31,2.31):
                g.box('Velvet',x,n-.51,3.08,1.18,.08,4.34)
                g.box('Brass',x,n-.571,2.97,.081,.064,3.98)
            self.lights[1]=[.05,y-.29,1.77,1.,.58,.244,1275,6.01]


def build(g,index):
    """Build a single unnamed batch for the city compositor."""
    room=House(g,index)
    room.base()
    room.skyline()
    room.elevations()
    room.desk()
    (room.ward,room.gardens,room.works,room.cloth,room.pilots,room.civic)[room.d]()
    possessions.add(room)
    import ward_traces
    ward_traces.add(room)
    import upper_rooms
    return dict(walls=room.walls,focus=room.focus,lights=room.lights,upper=room.upperrooms,lift=upper_rooms.ground_lift(room) if room.upperrooms else None)


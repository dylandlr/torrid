"""The hospital roof, the school exercise and Aren's two lamp stops.

These furnishings are attached to existing façades. All illumination uses
existing material slots. No movement, interaction or light sources change.
"""
from math import pi, tau, cos, sin
from undercroft import at, tube
from quay import sphere


# Cut lettering in the same hand on both sides of Shuttle Row. The reflection
# reverses the strokes, including the diagonal of the N, as well as their order.
LETTERS={
    "N":(((0,0),(0,1),(1,0),(1,1)),),
    "E":(((1,0),(0,0),(0,1),(1,1)),((0,.51),(.81,.51))),
    "V":(((0,1),(.5,0),(1,1)),),
    "O":(((.2,0),(0,.2),(0,.8),(.2,1),(.8,1),(1,.8),(1,.2),(.8,0),(.2,0)),),
    "T":(((0,1),(1,1)),((.5,1),(.5,0))),
    "A":(((0,0),(.5,1),(1,0)),((.178,.36),(.82,.36))),
    "R":(((0,0),(0,1),(.77,1),(1,.83),(1,.66),(.77,.5),(0,.5)),((.4,.5),(1,0))),
    "Y":(((0,1),(.5,.5),(1,1)),((.5,.5),(.5,0))),
    "S":(((1,.93),(.28,1),(0,.852),(0,.63),(.22,.52),(.77,.48),(1,.34),(1,.16),(.77,0),(0,.04)),),
    "C":(((1,.9),(.79,1),(.21,1),(0,.79),(0,.21),(.21,0),(.79,0),(1,.1)),),
    "U":(((0,1),(0,.21),(.21,0),(.79,0),(1,.21),(1,1)),),
    "'":(((.14,1),(.03,.76)),),
    "L":(((0,1),(0,0),(1,0)),),
    "K":(((0,1),(0,0)),((1,1),(0,.45),(1,0))),
    "B":(((0,0),(0,1),(.71,1),(1,.82),(.72,.52),(0,.52)),
         ((.72,.52),(1,.28),(.76,0),(0,0))),
    " ":()
}


def script(g,text,mat,pitch,height,radius,reverse=False):
    for j,letter in enumerate(text):
        for line in LETTERS[letter]:
            def point(p):
                x=(j-(len(text)-1)/2+.618*(p[0]-.5))*pitch
                return (-x if reverse else x,0,(p[1]-.5)*height)
            for a,b in zip(line,line[1:]):
                g.beam(mat,point(a),point(b),radius,6)


def blackboard(room):
    """Neve's exercise above the line of zeros at Roll School."""
    g=room.g
    with at(g,0,room.n-.539,2.634):
        script(g,'NEVE','Ivory',.742,.681,.029)
        for k in (-1,1):
            g.box('Marble',0,0,k*.428,3.72,.012,.014)
    for j in range(6):
        with at(g,(j-2.5)*.496,room.n-.519,1.802,0,True):
            g.band('Marble',0,0,.121,0,.021,.009,17)
    # Each pupil gets a line for a name beneath the chalk zero.
    g.box('Marble',0,room.n-.521,1.31,3.61,.009,.013)
    for j in range(6):
        x=(j-2.5)*.496
        g.box('Ivory',x,room.n-.521,1.474,.345,.009,.019)
        g.box('Marble',x-.149,room.n-.521,1.509,.014,.009,.072)


def lamp(g,metal,glass,r):
    """An octagonal lantern, dimensioned from its proper hanging ring."""
    g.turn(metal,0,0,[(.16*r,-3.8*r),(.98*r,-3.31*r),(1.04*r,-3.07*r),
                      (.81*r,-2.97*r)],8)
    g.turn(glass,0,0,[(.743*r,-3.026*r),(.896*r,-2.619*r),(.896*r,-1.307*r),
                        (.703*r,-1.126*r)],8)
    for k in range(8):
        a=tau*k/8
        x,y=.931*r*cos(a),.931*r*sin(a)
        g.beam('Iron',(x,y,-3.216*r),(x,y,-1.038*r),.068*r,6)
        sphere(g,'Gold',x,y,-2.11*r,.096*r,1.,6)
    for h in (-3.14,-2.11,-1.27):
        g.band('Brass',0,0,1.012*r,h*r,.14*r,.102*r,8)
    g.turn(metal,0,0,[(1.166*r,-1.166*r),(1.157*r,-.967*r),(.61*r,-.633*r),
                      (.221*r,-.516*r),(.12*r,-.278*r)],8)
    with at(g,0,0,-.18*r,0,True):
        g.band('Gold',0,0,.211*r,0,.072*r,.049*r,12)


def window(room):
    """Aren's school lamp and the glazed north window of Launderers' Court."""
    g=room.g
    x=-(room.w+1.23)/2
    step=(room.w-2.63)/6
    # This pane is set behind the five iron bars. Each letter fits in its
    # own bay, between the bars. Leave a view into the washhouse above it.
    with at(g,x,-4.398,1.905):
        g.box('Cobalt',0,0,0,step*4,.028,.918)
        for s in (-1,1):
            g.box('Brass',0,-.021,.46*s,step*4+.046,.044,.039)
            g.box('Roof',.042,0,.403*s,step*3.769,.04,.043)
            g.box('Iron',step*2*s,0,0,.047,.045,.949)
        for j in range(4):
            u=(j-1.5)*step
            g.beam('Roof',(u-.168,-.018,-.296),(u+.092,-.018,.383),.009,4)
        with at(g,0,-.023,0):
            script(g,'NEVE','Marble',step,.426,.014,True)
    # Fastened to the underside of the scalloped awning, outside the path.
    x+=2.49*step
    g.beam('Iron',(x,-4.912,3.108),(x,-4.912,2.808),.018,6)
    with at(g,x,-4.912,2.809):
        lamp(g,'Bronze','Window',.132)


def notary(room):
    """Wall bracket above the eastern alley beside the Relief Bank."""
    g=room.g
    # The lot was turned 180 degrees when it was placed in Salt Court.
    # This wall faces east. Its bracket is visible from Aren's inspection stop.
    with at(g,-room.w,-1.675,0,-pi/2):
        g.box('Bronze',0,-.031,3.077,.26,.107,1.383,0,.027)
        for z in (2.561,3.581):
            for s in (-1,1):
                sphere(g,'Gold',s*.072,-.098,z,.027)
        tube(g,'Iron',[(0,-.044,2.59),(0,-.333,2.759),
                        (0,-.434,3.044),(0,-.791,3.441)],.048,7)
        g.beam('Bronze',(0,-.028,3.441),(0,-1.302,3.441),.056,7)
        sphere(g,'Gold',0,-1.299,3.441,.078)
        g.beam('Brass',(0,-1.114,3.446),(0,-1.114,3.237),.016,6)
        with at(g,0,-1.114,3.241):
            lamp(g,'Roof','Window',.194)
        with at(g,0,-.079,2.128):
            g.box('Cobalt',0,0,0,1.41,.104,.362,0,.013)
            for s in (-1,1):
                g.box('Brass',0,-.055,.151*s,1.379,.02,.026)
                sphere(g,'Gold',.643*s,-.067,0,.032)
            with at(g,0,-.062,0):
                script(g,"NOTARY'S CUT",'Ivory',.099,.139,.008)


def hospital(room,z):
    """White lead catchment, gutters and two patient-named downpipes."""
    g,w,n=room.g,room.w,room.n
    mid=(n-4.6)*.5
    with at(g,0,mid,z):
        # The ridges step down toward the collecting troughs under the eaves.
        # Leave an opening in the middle for the existing ward cupola.
        for side in range(4):
            width=w if side%2==0 else (n+4.6)*.5
            depth=(n+4.6)*.5 if side%2==0 else w
            with at(g,yaw=side*pi/2):
                def roof(t):
                    a=(2*t-1)*pi/4
                    return ((2*t-1)*width,-depth,.473),(1.94*sin(a),-1.94*cos(a),1.479)
                for j in range(12):
                    a,b=roof(j/12)
                    c,d=roof((j+1)/12)
                    g.quad('Ivory' if j%3 else 'Marble',a,c,d,b)
                    g.beam('Ivory',a,b,.051,6)
                    if j%3==0:
                        g.beam('Brass',(a[0],a[1],a[2]+.048),(b[0],b[1],b[2]+.052),.022,6)
                g.box('Ivory',0,-depth,.267,width*2+.265,.304,.544,0,.031)
                g.box('Brass',0,-depth-.166,.143,width*2+.396,.121,.094)
                g.box('Roof',0,-depth-.144,.526,width*2+.389,.311,.052)
                g.box('Ivory',0,-depth-.276,.576,width*2+.476,.107,.148,0,.016)
                for j in range(15):
                    x=(j-7)*width/7.5
                    g.box('Bronze',x,-depth-.192,.351,.085,.236,.512)
        # A white flaring catch bowl at the top of the collector breaks the
        # skyline. Ribs descend into the roof around the existing cupola.
        g.turn('Ivory',0,0,[(.717,3.916),(1.172,4.28),(2.202,4.833),
                (2.272,5.122),(2.093,5.138),(1.921,4.896),(.44,4.36)],28)
        g.band('Gold',0,0,2.297,5.023,.122,.124,28)
        g.band('Jade',0,0,2.244,4.876,.181,.139,28)
        for j in range(12):
            a=tau*j/12
            tube(g,'Brass',[(r*cos(a),r*sin(a),h) for r,h in
                  ((2.211,4.89),(1.349,4.394),(1.576,3.674),(2.019,3.111),
                   (2.414,2.308),(2.281,1.247))],.04,6)
    # Keep lower pipes against the jambs, within the collision allowance.
    # The patients distinguish the treble drain, Lark, from its bass partner.
    for s,name in ((-1,'LARK'),(1,'BASS')):
        x=s*(w-.644)
        with at(g,x,-4.718,0):
            g.turn('Jade',0,0,[(.086,.064),(.085,z-.19),(.201,z+.031),(.213,z+.455)],12)
            for j in range(8):
                h=.349+j*(z-.941)/7
                g.turn('Brass',0,0,[(.105,h),(.103,h+.081)],10)
                g.box('Iron',0,.088,h+.036,.146,.14,.052)
            g.turn('Brass',0,0,[(.228,z+.348),(.231,z+.484)],12)
            g.box('Ivory',0,.026,z+.342,.623,.394,.193,0,.021)
            g.box('Bronze',0,.045,.118,.396,.284,.184,0,.012)
            g.box('Cobalt',0,-.063,1.675,.479,.048,.241,0,.012)
            for t in (-1,1):
                g.box('Gold',0,-.089,1.675+t*.106,.476,.021,.024)
            with at(g,0,-.098,1.675):
                script(g,name,'Ivory',.102,.122,.008)

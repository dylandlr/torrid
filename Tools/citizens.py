"""Dress and articulate the people of Vey. Bake each segment about its physical pivot.
Run python -B Tools/citizens.py from the project with the bundled bpy package."""
from court import *
from ward_trades import Trade
from ward_coats import Cut
bpy.context.preferences.filepaths.save_version=0
random.seed(50617)
# Court's reusable runtime material slots also accept new locally authored dye palettes.
def dye(name,hexcode,style=8,rough=.71,metal=0,repeat=.72,emission=0):
    paints[name]=(hexcode,rough,metal,emission,style,repeat)
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=tuple((v/255)**2.2 for v in bytes.fromhex(hexcode))+(1.,)
    mat.metallic=metal
    mat.roughness=rough
for name,c in [('Honey','bd8465'),('Clay','a57259'),('Cocoa','804d3d'),('Fair','cb947c'),
               ('Walnut','955a43'),('Russet','98583f'),('Rose','8f443d'),('Umber','562b28'),
               ('Coffee','31191c'),('Char','171419'),('Pearl','af9681'),('Grey','6b5d51'),
               ('Honeycomb','98623d'),('Iris','3b776f')]:
    dye(name,c,2,.61,0,2.6,.065)
for name,c in [('Pine','165255'),('Tea','406544'),('Sea','264c60'),('Blue','23325c'),('Tulip','813038'),
               ('Rust','b5532b'),('Plum','522642'),('Rain','7e989b'),('Linen','ead8b6'),('Ochre','ce8927'),
               ('Soot','211f2a'),('Silk','3b2531'),('Mistgrey','64676a'),('Sand','ac8e70')]:
    dye(name,c)
for name,c in [('Boot','391e20'),('Glove','51342a'),('Shoe','1f1922'),('Bag','76412d'),('Strap','915534')]:
    dye(name,c,4,.52,0,1.17)
# Artist dimensions are in cm, +Y faces down the street. Compass transform in Citizens.cpp.
def loft(m,profiles,x=0,y=0,n=16,fold=.0):
    for j,row in enumerate(profiles):
        z,w,d,*offset=row
        dx,dy=(offset+[0,0])[:2]
        def co(a):
            r=1+fold*sin(6*a+.08*z)
            return (.01*(x+dx+w*cos(a)*r),.01*(y+dy+d*sin(a)*r),.01*z)
        p=g.points(co(tau*i/n) for i in range(n))
        if j:g.strip(m,p-n,n)
        else:g.face(m,*reversed(range(p,p+n)))
    g.face(m,*range(p,p+n))
def oval(m,x,y,z,w,d,h,n=10,k=6):
    loft(m,[(z-h*cos(pi*i/k),max(.001,w*sin(pi*i/k)),max(.001,d*sin(pi*i/k))) for i in range(k+1)],x,y,n)
def rod(m,a,b,r=.3,n=6):
    beam(m,[v*.01 for v in a],[v*.01 for v in b],r*.01,n)
def trim(m,points,r=.27,n=6):
    for a,b in zip(points,points[1:]):rod(m,a,b,r,n)
def cube(m,x,y,z,w,d,h):
    box(m,x*.01,y*.01,z*.01,w*.01,d*.01,h*.01,0,min(w,d,h)*.001)
def loop(m,x,y,z,w,d,r=.2):
    trim(m,[(x+w*cos(tau*t/20),y,z+d*sin(tau*t/20)) for t in range(21)],r,5)
import sys
dock='--dock' in sys.argv
# Winders are the same residents rebuilt as automata. See Docs/Winders/README.md.
winders='--winders' in sys.argv
assert not (dock and winders)
if winders:
    import winder_parts
    winder_parts.dyes(dye)
crew=(6,8,15,9,5,4)
def section(label,x,y,z):
    name=('Bay'+str(crew.index(person)) if dock else ('Win' if winders else 'Pil')+str(person))+label
    assert len(name)<16
    g.finish(name,(0,0,0))
    obj=bpy.data.objects[name]
    assert not obj.data.validate(), 'Invalid mesh '+name
    obj['rest']=[x*.01,y*.01,z*.01]
    for polygon in obj.data.polygons:
        if len(polygon.vertices)==4:polygon.use_smooth=True

from math import exp
# Heads share a ring topology. Shape, face planes and pigment vary by trade.
def stroke(m,path,widths,n=7):
    pts=list(map(Vector,path))
    up=Vector((0,1,0))
    for j,P in enumerate(pts):
        axis=(pts[min(len(pts)-1,j+1)]-pts[max(j-1,0)]).normalized()
        if abs(axis.dot(up))>.98: up=axis.orthogonal().normalized()
        v=axis.cross(up).normalized()
        up=v.cross(axis).normalized()
        q=g.points((P+float(widths[j])*(up*cos(tau*t/n)+v*sin(tau*t/n)))*.01 for t in range(n))
        if j:g.strip(m,q-n,n)
        else:g.face(m,*reversed(range(q,q+n)))
    g.face(m,*range(q,q+n))
def head():
    if winders:return works.head()
    from ward_faces import build
    build(globals())

def torso_panel(m,points,w=.8):
    """Fold a trimmed cloth facing along each lapel's actual chest contour."""
    for q,(x,y,z) in enumerate(points):
        r=w*(1-.5*abs(2*q/(len(points)-1)-1))
        p=g.points((.01*(x+u*r),.01*(y+d),.01*z) for u,d in
                   [(1,-.48),(1,.09),(.8,.28),(-.8,.28),(-1,.09),(-1,-.48)])
        if q:g.strip(m,p-6,6)
        else:g.face(m,*reversed(range(p,p+6)))
    g.face(m,*range(p,p+6))

def body():
    # Pelvis pivot Z=94. Each pattern shares neck, shoulder and hip landmarks.
    narrow=person in (1,2,5,7,8,11,13,14,16,19,21)
    fitted=.83 if narrow else .96
    mantle=person in (1,5,7,8,11,12,14,15,16,19,20,21)
    # Offset the chest ahead of the spine, let the yoke slope into the shoulder.
    rows=[(-11.1,18.1,14.31,0,-.6),(-8.8,18.41,14.58,0,-.74),(-5,17.95,14.38,0,-.67),
          (1.05,17.19,13.27,0,-.39),(6,16.64*fitted,11.88),(12,16.4*fitted,11.29),
          (16,17.15*fitted,11.56,0,.07),(19,16.91*fitted,11.3,0,.32),(23,16.39,11.85,0,.52),
          (28,17.29,12.25,0,.8),(33,17.97,12.76,0,.96),(37,18.26,12.22,0,1.02),
          (40.15,18.14,11.85,0,1.05),(44,18.76,11.29,0,.73),(46,18.51,10.88,0,.43),
          (48.7,16.68,10.13),(50.5,13.73,9.07),(52.15,10.6,8.35),(54.45,7.26,6.89)]
    loft(coat,rows,n=32,fold=.019)
    if winders:works.neck()
    else:loft(skin,[(49,5.85,6.67),(52,5.33,5.73),(56,4.81,5.09),(61,4.83,4.81),(64,4.84,5.52)],n=18)
    loft('Boot',[(5.31,17.77*fitted,12.54),(6.14,17.97*fitted,12.49),
                 (10.85,17.51*fitted,11.93),(11.53,17.38*fitted,11.94)],n=32)
    for h,r in ((5.68,12.61),(10.67,12.05)):
        loft('Strap',[(h,18.04*fitted,r),(h+.48,18.04*fitted,r)],n=32)
    cube('Gold',0,12.26,8.36,6.16,1.19,4.82)
    cube('Glove',0,12.83,8.36,4.9,1.17,3.43)
    cube('Brass',.56,13.38,8.36,3.77,.84,.6)
    # Pattern mapping for buttons, piping and sewn dart seams.
    def front(x,z):
        j=next(i for i in range(1,len(rows)) if rows[i][0]>=z)
        a,b=rows[j-1],rows[j]; u=(z-a[0])/(b[0]-a[0])
        w,d,_,dy=[i+(k-i)*u for i,k in zip((list(a)+[0,0])[1:5],(list(b)+[0,0])[1:5])]
        return d*sqrt(max(0,1-(x/w)**2))+dy
    for s in (-1,1):
        path=[(.72,15.8),(2.29,23.4),(5.2,30.87),(8.4,38),(11.14,44.2),
              (10.76,47.3),(8.43,50.5),(5.71,53.13)]
        points=[(x*s,front(x,z)+.26,z) for x,z in path]
        torso_panel(trimcol if style in (0,2,4) else coat,points,1.37)
        trim('Brass',[(x,y+.37,z) for x,y,z in points],.133)
        for z in (15,20,25,30,35,40):
            x=s*(2.95 if style in (1,4) else 3.35)
            oval('Brass',x,front(x,z),z,.64,.64,.64,9,4)
        if style in (1,3,4):
            for j in range(3):
                z=19+j*2.45
                trim(trimcol,[(s*a,front(a,z+b)+.27,z+b) for a,b in
                     [(13,2.14),(10,.31),(7,0),(5.71,.29)]],.246)
        else:
            trim('Strap',[(s*x,front(x,z)+.22,z) for x,z in
                 [(10,15.2),(11,20.65),(11.69,24.7),(12.43,29.87),(13.58,36.64)]],.18)
    loft(trimcol,[(-11.4,18.35,14.82,0,-.72),(-10.75,18.67,14.97,0,-.72),
                  (-9.54,18.86,15.02,0,-.72)],n=32,fold=.019)
    loft('Brass',[(-9.51,18.87,15.02,0,-.72),(-9.21,18.87,15.02,0,-.72)],n=32,fold=.019)
    # Asymmetric stand collar, wrapped scarves and mantles identify different trades.
    if mantle:
        for j,(z,r) in enumerate([(49.01,10.67),(51.28,9.36),(53.5,8.75),(55.41,7.33)]):
            loft(trimcol,[(z-1.47,r-1,r),(z,r,r+.5),(z+1.89,r-.5,r),(z+2.53,r-1,r-.42)],y=.79,n=24,fold=.055)
        loft(trimcol,[(24,2.71,.8,4.47,13.8),(33,3.07,1.12,2,14.1),(42,3.59,.97,.8,13.14),
                      (46.16,3.44,1.48,.22,12.3),(50,4.3,2.91,0,10.45)],fold=.088)
        oval('Gold',.22,13.61,46.05,1.61,1.05,1.78)
    else:
        loft(coat,[(49,11.5,10.95),(51.87,9.76,9.52),(53,8.06,8.46),(56.53,7.55,7.72),(57.18,7.18,7.36)],n=23)
        loft(trimcol,[(55.26,7.98,8.23),(56.8,7.68,7.8)],n=24)
        for s in (1,-1):
            for k in range(2):
                trim('Gold',[(0,11.43,48.19-k),(s*3.22,11.09,47.03-k),
                    (s*7.2,10.66,47.65-k),(s*9.44,9.74,49.01-k)],.177)
        oval('Gold',0,11.64,48,1.81,.91,2.23)
        oval('Jade',0,12.34,48,1.17,.5,1.62)
    if person%2:
        path=[(-11,-8.88,47),(-8,-11,39),(-2,-12,26),(5,-11.05,15),(11,-10,4)]
        trim('Bag',path,1.62)
        trim('Strap',[(x,y-1.18,z) for x,y,z in path],.58)
        loft('Bag',[(-6,8.33,4),(-4,9.14,5),(7,9.51,4.8),(9,8.75,4)],x=7.51,y=-14.25,n=12)
        cube('Boot',7.51,-18.74,4,16,1.76,8.45)
        cube('Gold',7.51,-20.04,1.94,2.73,1.06,2.29)
    else:
        loft(coat,[(18,15.02,4.23,0,-10.26),(31,18.31,4.8,0,-10.72),
                   (43,19.52,6.92,0,-7.3),(50,15.49,7.92,0,-5),(53,8.85,7.04,0,0)],n=26,fold=.064)
        trim(trimcol,[(-14.5,-11,18.4),(-8,-14,18.04),(0,-15,17.63),(8,-14,18.04),(14.5,-11,18.4)],.46)
        if not winders:oval('Brass',0,-15.44,34,3.32,1.07,3.78)
    clothes.front(front)
    trade.insignia(front)
    if winders:works.back()
    section('T',0,0,94)
    if winders:works.key()

def arm(s,key):
    # Sleeve folds above the elbow, with a rounded shoulder cap and curved upper arm.
    slim=person in (1,2,5,7,8,11,13,14,16,19,21)
    shoulder=17.15
    loft(coat,[(-32,3.6,3.88),(-29.55,4.82,5.1),(-27.8,5.15,5.35),(-25,5.15,5.44),
        (-22.22,5.71,5.94),(-20.8,5.35,5.59),(-19.03,5.86,6.15),(-14,5.56,6.34),
        (-9,5.85,6.62),(-5,6.19,6.89),(-1,6.44,7.01),(1,6.26,6.85,-s*.27,.2),
        (3.24,5.9,6.4,-s*.83,.24),(5.21,4.6,5.13,-s*1.73,.23),(6.4,2.41,3.51,-s*2.71,.21),
        (6.78,1.32,1.88,-s*3.23,.24)],n=16,fold=.028)
    if person in (0,3,12,13,15,18,21):
        # A soft pauldron lies over the seam from clavicle to deltoid.
        loft(trimcol,[(-4.3,6.75,7.26),(-2,6.83,7.44),(1,6.61,7.33,-s*.31,.31),
            (3.12,6.41,6.81,-s*1.22,.25),(4.92,5.97,6.19,-s*2.42,.24),
            (6.38,4.7,4.88,-s*3.52,.16),(7.57,1.86,2.23,-s*5.35,.16)],n=18,fold=.02)
        loft('Brass',[(-4.65,6.85,7.4),(-4.04,6.97,7.57)],n=18)
        for j in range(7):
            angle=(j-3)*.37
            x,y=6.88*cos(angle)*s,7.49*sin(angle)
            trim('Brass',[(x,y,-4.26),(.991*x,.994*y,-6.93),(.926*x,.94*y,-7.61)],.157)
    else:
        for j in range(2):
            z=-12-j*1.56
            loft(trimcol,[ (z,5.98,6.76),(z+.75,6.11,6.84) ],n=18)
    clothes.sleeve(s)
    section(key+'B',s*shoulder,0,138.5)
    if winders:
        works.forearm(s);section(key+'F',s*20.04,-1.9,109)
        works.palm(s);section(key+'W',s*21.51,.74,82.5)
        works.fingers(s);section(key+'D',s*21.51,.74,82.5)
        return
    # Elbow insert remains tucked beneath the upper sleeve at full flexion.
    loft(coat,[(-27.05,3.2,3.35),(-23,3.72,4.01),(-15,4.16,4.9),(-10,4.95,5.63),
        (-6.73,5.01,5.71),(-3.32,5.02,5.07),(-1,5.17,5.48),(.79,5.03,5.19),
        (2,4.76,4.87),(3.47,3.39,3.81),(4.46,1.5,2.08)],n=15,fold=.043)
    loft('Glove',[(-26.91,3.58,3.92),(-25.63,3.88,4.11),(-22.13,4.12,4.63),
                  (-19.32,4.35,4.77),(-18.57,4.44,4.82)],n=16)
    loft('Brass',[(-25.82,3.99,4.28),(-25.37,4.05,4.36)],n=16)
    for j in range(3):
        oval('Brass',s*(3.83+.095*j),0,-24.25+1.97*j,.42,.42,.42,8,4)
    section(key+'F',s*20.04,-1.9,109)
    m='Glove' if style in (1,2,3,5) else skin
    # Asymmetric palm pad and the fleshy root of the opposed thumb.
    loft(m,[(-9.6,1.36,2.8,0,.23),(-8.56,1.91,3.66),(-7,2.02,3.99),(-5.44,2.12,3.84),
            (-3.02,2.31,3.55),(-1.22,2.09,3.04),(1,2.05,3.02),(2.99,2.47,3.14)],n=14)
    oval(m,-s*1.26,1.14,-5.01,1.47,2.31,3.37,11,7)
    if m=='Glove':
        loft('Boot',[(-2.23,2.41,3.56),(-.97,2.31,3.43)],n=14)
        oval('Brass',s*2.26,.11,-1.6,.33,.51,.39,7,5)
    section(key+'W',s*21.51,.74,82.5)
    # One mesh per hand. Keep each straight bind finger inside its own lane on
    # local Y for deterministic weighting in Citizens.cpp, independent of triangle order.
    for j,(base,length) in enumerate(((8.52,7.42),(8.74,8.16),(8.46,7.53),(7.89,5.81))):
        y=2.85-1.9*j
        r=.92-.038*j
        loft(m,[(-base-length-.08,.25*r,.28*r),(-base-length+.13,.65*r,.58*r),
            (-base-length*.94,.81*r,.72*r),(-base-length*.856,.84*r,.78*r),
            (-base-length*.78,.93*r,.84*r),(-base-length*.704,.85*r,.81*r),
            (-base-length*.54,.89*r,.85*r),(-base-length*.467,1.*r,.947*r),
            (-base-length*.385,.938*r,.91*r),(-base-length*.23,.95*r,.93*r),
            (-base-length*.06,.99*r,.972*r),(-base+.52,1.03*r,.971*r)],y=y,n=9)
    # Three thumb bones, running outward and forward from the palm.
    stroke(m,[(-s*x,y,z) for x,y,z in [(1.21,1.84,-2.92),(1.55,2.81,-3.62),
           (1.94,3.94,-4.84),(2.38,4.94,-6.1),(2.64,5.46,-7.38),
           (2.85,5.83,-8.42),(2.89,5.97,-9.37),(2.97,6.01,-10.16),
           (3.,6.,-10.56)]],[1.02,1.23,1.31,1.12,1.02,1.05,.95,.78,.36],10)
    section(key+'D',s*21.51,.74,82.5)

def last(s,m,sections):
    # Shoe lasts run heel to toe. Toe and back meet at the ball of the foot.
    for i,(y,w,sole,upper) in enumerate(sections):
        row=[(-.83*w,sole),(-w,sole+.49),(-w,sole+(upper-sole)*.59),
             (-.71*w,sole+(upper-sole)*.93),(0,upper),(.71*w,sole+(upper-sole)*.93),
             (w,sole+(upper-sole)*.59),(w,sole+.49),(.83*w,sole)]
        p=g.points((.01*(x-s*.19),.01*y,.01*z) for x,z in row)
        if i:g.strip(m,p-9,9)
        else:g.face(m,*reversed(range(p,p+9)))
    g.face(m,*range(p,p+9))

def leg(s,key):
    loft(pants,[(-45.5,4.34,4.88),(-43.62,5.44,5.97),(-40.71,5.85,6.77),
        (-36,6.15,6.87),(-32.24,6.11,7.19),(-27.15,6.54,7.86),(-20,7.19,8.37),
        (-14,7.58,8.75),(-10,7.72,8.42),(-7,7.84,8.53),(-3,7.78,8.56),
        (1.21,7.44,8.18)],n=18,fold=.035)
    clothes.panels(s)
    section(key+'U',s*8.21,0,94)
    if winders:works.shin(s)
    else:
        loft(pants,[(-22,4.97,5.87),(-19.81,5.71,6.55),(-14.44,6.38,7.27),(-11.5,6.01,7.04),
            (-9,6.24,7.31),(-4,5.41,6.35),(1,5.72,6.47),(3.52,4.74,5.28),(5.02,2.62,3.96)],n=16,fold=.03)
        loft('Boot',[(-45,3.78,4.23),(-42,4.26,5.04),(-40,4.58,5.23),(-37.2,4.12,5.43),
            (-33,4.34,5.57),(-25.63,5.25,6.44),(-17,6.21,7.13),(-14,6.44,7.61)],n=16)
        loft('Glove',[(-18,6.69,7.72),(-17,6.76,7.84),(-13.42,6.86,7.97)],n=16)
        for j in range(4):
            z=-35.83+j*3.75
            for o in (-1,1):
                rod('Strap',(-2*o,5.46+j*.44,z),(2*o,5.96+j*.44,z+2.51),.27)
    section(key+'L',s*8.21,2,50.5)
    last(s,'Shoe',[(-6.64,2.21,-7.7,-5.48),(-5.18,4.11,-7.7,-4.73),(1.48,4.19,-7.7,-4.53),
                   (4.28,4.42,-7.03,-4.61),(10.68,5.37,-7.7,-4.51),(12.04,5.27,-7.7,-4.58)])
    last(s,'Boot',[(-6.62,2.24,-6.11,1.79),(-5.05,4.27,-5.83,3.89),(.22,4.47,-5.58,4.59),
                   (3.77,4.71,-5.67,3.17),(6.49,4.99,-5.51,.79),(9.24,5.31,-5.49,-1.08),(12.,5.29,-5.71,-1.76)])
    section(key+'A',s*8.21,0,7.7)
    last(s,'Shoe',[(-1.28,5.34,0,3.16),(1.03,5.31,0,3.06),(4.71,4.27,.38,3.29),
                   (6.32,2.81,.84,3.61),(6.87,1.03,1.09,3.66)])
    last(s,'Boot',[(-1.31,5.28,1.97,6.11),(.76,5.16,1.83,5.79),(4.68,4.39,2.24,5.34),
                   (6.28,2.79,2.74,4.86),(6.81,1.23,3.03,4.46)])
    section(key+'Toe',s*8.21,12.,0)

# Coat, cuffs, trousers, hair, complexion, tailoring.
second_shift=(
    ('Delft','Linen','Sea','Grey','Walnut',5),
    ('Pollen','Tea','Mistgrey','Coffee','Clay',0),
    ('Foundry','Ochre','Soot','Char','Cocoa',3),
    ('Madder','Pine','Plum','Russet','Honey',2),
    ('Stormcloth','Rust','Inkblue','Grey','Fair',4),
    ('PearlGrey','Inkblue','Silk','Char','Russet',1),
)
for name,col in (('Delft','1d5779'),('Pollen','ba892e'),('Foundry','493643'),
                 ('Madder','a33352'),('Stormcloth','295760'),('PearlGrey','c2b4ae'),
                 ('Inkblue','28364e')):
    dye(name,col)
for person in (crew if dock else range(16+len(second_shift))):
    style=person%6
    if person>=16:
        coat,trimcol,pants,hair,skin,style=second_shift[person-16]
    else:
        coat=['Sea','Tulip','Tea','Blue','Rust','Plum','Mistgrey','Pine','Soot','Ochre','Silk','Rain','Sand','Blue','Pine','Tulip'][person]
        trimcol=['Ochre','Linen','Sand','Rain','Blue','Sea','Tulip','Rust'][person%8]
        pants=['Blue','Tulip','Tea','Soot','Boot','Plum','Sea','Blue','Soot','Mistgrey','Silk','Rain','Silk','Blue','Pine','Silk'][person]
        hair=['Char','Coffee','Grey','Honeycomb','Russet'][person%5]
        skin=['Clay','Honey','Cocoa','Fair','Walnut','Russet','Honey'][person%7]
    if dock:
        coat,trimcol,pants,hair,skin=(
            ('Stormcloth','Linen','Ochre','Char','Clay'),
            ('Madder','Sand','Green','Coffee','Honey'),
            ('Delft','Inkblue','Ash','Grey','Cocoa'),
            ('PearlGrey','Tea','Plum','Honeycomb','Walnut'),
            ('Foundry','Red','Blue','Grey','Fair'),
            ('Pollen','Wine','Inkblue','Coffee','Russet'))[crew.index(person)]
    shade='Umber' if skin in ('Cocoa','Walnut') else 'Russet'
    lips='Umber' if skin in ('Cocoa','Walnut','Russet') else 'Rose'
    trade=Trade(globals())
    clothes=Cut(globals())
    if winders:works=winder_parts.Works(globals())
    body();head()
    for s,key in ((1,'R'),(-1,'L')):arm(s,key);leg(s,key)
    trade.equip()
    section('Job',21.51,.74,82.5)
packet='Waterfolk.tide' if dock else 'Winders.tide' if winders else 'Citizens.tide'
export(packet)
# Bake anatomical ambient shading into the tint layer read by the shared UE shaders.
# This leaves the silk, stone and metal textures and channel layout intact.
def glaze(file):
    from ward_faces import finish_face
    stages=[]
    with file.open('rb') as f:
        header=f.read(8)
        for part in range(struct.unpack('<4si',header)[1]):
            group,style,x,y,z,n,packed=struct.unpack('<16si3fii',f.read(40))
            key=group.decode('ascii').rstrip(chr(0))
            name=key[3:].lstrip('0123456789')
            v=np.frombuffer(zlib.decompress(f.read(packed)),'<f4').reshape(-1,18).copy()
            fwd,side,up=v[:,:3].T
            color=v[:,14:17]
            def zone(x,y,rx,ry):
                return np.exp(-((abs(side)-x)/rx)**2-((up-y)/ry)**2)
            if name=='H' and style==2 and not winders:
                face=np.clip((fwd-3.)*.25,0,1)
                warmth=face*(zone(4.55,9.35,2.47,1.66)+.51*zone(0,8.3,1.4,1.3)+.53*zone(0,5.43,3.02,1.21))
                color[:,0]*=1+.122*warmth
                color[:,1]*=1-.207*warmth
                color[:,2]*=1-.117*warmth
                shadow=face*(.33*zone(3.33,11.77,2.08,1.38)+.14*zone(1.21,7.59,1.44,.61)+.19*zone(2.1,5.4,.8,.86)+.35*zone(0,1.3,6.7,1.36))
                falloff=.19*np.clip((abs(side)-4.8)*.36,0,1)+.2*zone(0,17,7.88,2.)
                color*=np.clip(1.04-shadow-falloff,.35,1.1)[:,None]
            elif name=='T':
                shade=.37*zone(0,44.6,17.8,4.3)+.22*zone(0,11.53,14.82,2.98)
                weave=.05*np.sin(2.95*side+.24*up)+.04*np.sin(1.81*up+fwd*.65)
                color*=np.clip(.993-shade+weave,.55,1.15)[:,None]
            elif name in ('LB','RB','LF','RF','LU','RU','LL','RL'):
                color*=(.87+.13*np.cos(.17*up)+.044*np.sin(1.81*up+.49*side))[:,None]
            if name in ('H','E','M','Teeth','U','J') and style==2 and not winders:
                source=int(key[3:len(key)-len(name)])
                finish_face(crew[source] if dock else source,name,v)
            v[:,14:17]=np.clip(color,0,1)
            stages.append((group,style,x,y,z,n,zlib.compress(v.tobytes(),4)))
    with file.open('wb') as f:
        f.write(header)
        for *row,data in stages:
            f.write(struct.pack('<16si3fii',*row,len(data)));f.write(data)
glaze(ROOT/'Content/Models'/packet)
with (ROOT/'Content/Models'/packet).open('rb') as f:
    magic,parts=struct.unpack('<4si',f.read(8))
    print('CITIZENS',len(bpy.context.scene.objects),'segments',parts,'parts')
    assert 1<=parts<=1200
for obj in bpy.context.scene.objects:
    if obj.type!='MESH':continue
    n=int(obj.name[3:5] if obj.name[4].isdigit() else obj.name[3])
    x,y,z=obj['rest']
    obj.location=((n%8)*1.2+x,(n//8)*2.3+y,z)
    if obj.name.endswith('M'): obj.scale.z=.24
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Art'/('Waterfolk.blend' if dock else 'Winders.blend' if winders else 'Citizens.blend')),compress=True)

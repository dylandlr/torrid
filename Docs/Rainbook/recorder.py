"""The council vote recorder on p.563. An animated tabletop interpretation.

Run Blender in factory-startup background mode. See README.md for command line.
Units in this file are decimetres. Rotary motion is around X. The clock starts
with a clean slip under the punches. Keys set from frame 1 to 24. One complete
turn occupies 24 to 84. The clerk releases the keys by frame 97.
"""
from pathlib import Path
import ast
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import (b, sc, V, pi, tau, sin, cos, random, mesh,
                      slab, block, solid, tube, lathe, label, light, material,
                      bronze, brass, edge, iron, silver, matt, black, ink,
                      red, copper, green, bone, wood, wood2, paper, here,
                      W, samples, assets, publish)

assert b.app.background, 'Use --background --factory-startup in a fresh process.'
def read_vote():
    # The printed and animated votes use one source, without importing ReportLab in Blender.
    tree = ast.parse((here/'warrants.py').read_text(encoding='utf-8-sig'))
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
                and getattr(n.targets[0],"id",None)=="votes")

voted = read_vote()
assert len(voted)==12 and sum(voted)==7 and voted[3] and not voted[4]
local = here.parents[1]/'Saved'/'Rainproof'/'abyss'
out = here/'recorder' if publish else local
local.mkdir(parents=True,exist_ok=True)
out.mkdir(parents=True,exist_ok=True)
b.ops.object.select_all(action='SELECT')
b.ops.object.delete(use_global=False)
sc.frame_start, sc.frame_end, sc.render.fps = 1,97,24
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=.1
sc.unit_settings.length_unit='MILLIMETERS'
sc.render.film_transparent=False
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.19,.235,.30,1)
random.seed(41)
enamel = material("Bottle green",(.031,.134,.094),.35,.27,.008,(.6,3,2),5,.63)
tarnish = material("Worn nickel",(.29,.302,.246),.88,.32,.006,(1,.29,1),5)
slip = material("Railway docket",(.74,.57,.32),0,.85,.01,(2,1,1),8,.09)
wine = material("Printer's red",(.31,.029,.016),0,.75,.002)
felt = material("Baize",(.012,.034,.038),.04,.90,.024,(1,1,1),7,.43)
gold = material("Buffed shoe",(.86,.37,.043),.74,.235,.003,(.32,2,.8),3,.25)

# Group the mechanism so any station can be inspected independently.
groups = {}
def collect(name):
    col = b.data.collections.new(name)
    groups[name]=col
    sc.collection.children.link(col)
    return col

def pack(col, items, name=None, parent=None):
    if not isinstance(items,(list,tuple)):
        items=[items]
    for o in items:
        if name:
            o.name=name
        if col is not None and col not in o.users_collection:
            for c in tuple(o.users_collection):
                c.objects.unlink(o)
            col.objects.link(o)
        if parent is not None:
            o.parent=parent
            o.location-=parent.location
    return items[-1]

def group_rest(col):
    for o in list(sc.collection.objects):
        pack(col,o)

def pivot(name,col,p=(0,0,0)):
    o=b.data.objects.new(name,None)
    col.objects.link(o)
    o.empty_display_type='PLAIN_AXES'
    o.empty_display_size=.055
    o.location=p
    return o

def cyl(x,y,z,r,h,m,bv=.004,N=40):
    # Mesh creation avoids the cost of an operator per fastener.
    o=solid([(r*cos(j*tau/N),r*sin(j*tau/N)) for j in range(N)],0,h,m,min(.42*h,r*.36,bv))
    o.location=x,y,z
    return o

def axle(a,d,r,m,bv=.004,N=40):
    v=V(d)-V(a)
    o=cyl(*((V(a)+V(d))*.5),r,v.length,m,bv,N)
    o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    return o

def xcyl(x,y,z,r,h,m,bv=.004,N=48):
    o=cyl(x,y,z,r,h,m,bv,N)
    o.rotation_euler.y=pi/2
    return o

def ycyl(x,y,z,r,h,m,bv=.004,N=40):
    o=cyl(x,y,z,r,h,m,bv,N)
    o.rotation_euler.x=pi/2
    return o

def sleeve(p,r,inner,h,m,axis='Z',bv=.004,N=40):
    coords=[(r-bv,-h/2),(r,-h/2+bv),(r,h/2-bv),(r-bv,h/2),
            (inner+bv,h/2),(inner,h/2-bv),(inner,-h/2+bv),(inner+bv,-h/2)]
    o=lathe(0,0,0,coords,m,N,True)
    o.location=p
    if axis=='X':
        o.rotation_euler.y=pi/2
    if axis=='Y':
        o.rotation_euler.x=pi/2
    return o

def cheek(x,d,points,m,bv=.018):
    # Extrude a yz outline into a side plate, with local Z along world X.
    o=solid([(-z,y) for y,z in points],x,d,m,bv)
    o.rotation_euler.y=pi/2
    return o

def screw(x,y,z,r=.029,m=silver,face=False):
    f=ycyl if face else cyl
    f(x,y,z,r*1.31,.008,bronze,.002,N=32)
    rr=random.random()*pi
    if face:
        f(x,y-.006,z,r,.012,m,.003,N=32)
        o=slab(x,y-.012,z,1.56*r,.003,.2*r,black,.001)
        o.rotation_euler.y=rr
    else:
        f(x,y,z+.006,r,.012,m,.003,N=32)
        slab(x,y,z+.012,1.56*r,.2*r,.003,black,.001,rr)

def front(t,x,y,z,size,m=bone,font='m',depth=.001):
    o=label(t,x,y,z,size,m,font,depth=depth)
    o.rotation_euler.x=pi/2
    return o

def pitch(y):
    return .565+(y+1.62)*.383

def incline(x,y,w,length,depth,m,offset=0,bv=.012):
    o=slab(x,y,pitch(y)+offset,w,length,depth,m,bv)
    o.rotation_euler.x=.3658
    return o

# Make a single strip of paper and a matching die plate. The curved boundaries
# below let the holes open cleanly on the first downward pass.
def sheet(z,mat,thickness=0):
    obj=[]
    def quad(a,d):
        return [(a,.145),(d,.145),(d,1.623),(a,1.623)]
    def patch(pts):
        if thickness:
            obj.append(solid(pts,z-thickness/2,thickness,mat,0))
        else:
            obj.append(mesh("Paper",[(x,y,z) for x,y in pts],[list(range(len(pts)))],mat))
    patch(quad(-2.04,-1.92))
    for k in range(12):
        x=(k-5.5)*.32
        r=.055 if thickness else .047
        # One square ring, extended to both edges of the strip.
        verts=[]
        faces=[]
        N=40
        for i in range(N):
            a=tau*i/N
            u,v=cos(a),sin(a)
            t=.155/max(abs(u),abs(v))
            verts.extend([(x+u*r,.9+v*r,z),(x+u*t,.9+v*t,z)])
        for i in range(N):
            j=2*i
            l=2*((i+1)%N)
            faces.append((j,j+1,l+1,l))
        if thickness:
            q=len(verts)
            verts.extend([(a,d,f-thickness) for a,d,f in verts])
            faces.extend([tuple(v+q for v in reversed(f)) for f in list(faces)])
            for i in range(N):
                j=i*2
                l=2*((i+1)%N)
                faces.extend([(j,l,l+q,j+q),(j+1,j+1+q,l+1+q,l+1)])
        obj.append(mesh("Pierced strip",verts,faces,mat))
        for a,d in [(x-.16,x-.155),(x+.155,x+.16)]:
            patch(quad(a,d))
        for a,d in [(.145,.745),(1.055,1.623)]:
            patch([(x-.155,a),(x+.155,a),(x+.155,d),(x-.155,d)])
        if not thickness:
            o=cyl(x,.9,z-.001,.0471,.002,mat,0)
            o.name=f"Paper disc {k+1:02}"
            if voted[k]:
                chads.append(o)
    # A triangular mark, different from the twelve circular punches.
    a,d,e=(1.944,.804,.996) if not thickness else (1.934,.794,1.006)
    patch([(1.92,.145),(2.04,.145),(2.04,d),(a,.9),(2.04,e),(2.04,1.623),(1.92,1.623)])
    if not thickness:
        o=mesh("Proxy offcut",[(a,.9,z),(2.04,d,z),(2.04,e,z)],[(0,1,2)],mat)
        chads.append(o)
    return obj

case=collect("01  |  Weigh House casting")
deck=collect("02  |  Keyboard")
base=collect("03  |  Paper bed")
doc=collect("04  |  Rail order 41")
turn=collect("05  |  Turner and crankshaft")
ram=collect("06  |  Crosshead")
station=[]
chads=[]

# Cast feet, two veneer layers and the drawer which catches spent punchings.
for x in (-2.52,2.52):
    for y in (-1.36,1.36):
        cyl(x,y,.052,.206,.098,matt,.018)
        cyl(x,y,.104,.189,.042,brass,.01)
block(0,0,.171,5.92,3.63,.144,.145,matt,.032)
block(0,0,.238,5.856,3.588,.039,.113,brass,.009)
block(0,0,.335,5.786,3.539,.175,.088,wood2,.019)
block(0,.04,.435,5.62,3.41,.103,.068,bronze,.014)
cheek(0,5.31,[(-1.63,.43),(1.64,.43),(1.64,.999),(-.317,.999),(-1.63,.496)],enamel,.019)
slab(0,-1.755,.332,3.92,.069,.162,wood,.015)
slab(0,-1.794,.333,3.28,.021,.106,iron,.009)
for hand in [-1,1]:
    for x in (hand*1.51,hand*1.821,hand*2.64):
        screw(x,-1.808,.335,.032,tarnish,True)
    block(hand*2.53,-1.644,.219,.777,.326,.138,.055,iron,.012)
    # Timber sides descend into a single rolled edge at the keyboard.
    wall=[(-1.711,.39),(1.682,.39),(1.682,2.33),(1.615,2.49),
          (1.428,2.642),(1.21,2.718),(.72,2.718),(.525,2.64),(.372,2.405),
          (.24,1.614),(.102,1.456),(-.23,1.286),(-1.602,.76),(-1.711,.64)]
    cheek(hand*2.754,.214,wall,wood,.035)
    skin=[(-1.602,.482),(1.581,.482),(1.581,2.31),(1.472,2.475),(1.25,2.57),
          (.68,2.57),(.53,2.378),(.382,1.645),(.181,1.363),(-1.501,.686)]
    cheek(hand*2.873,.06,skin,enamel,.014)
    for x,r,m in [(2.908,.015,bronze),(2.919,.008,brass)]:
        tube([(hand*x,y,z) for y,z in skin],r,m,False,True)
    for y,z in [(-1.37,.578),(1.407,.641),(.6,1.74),(1.436,2.229)]:
        xcyl(hand*2.921,y,z,.051,.04,bronze,.004)
        xcyl(hand*2.944,y,z,.039,.031,tarnish,.006,6)
    for y,z in [(1.50,1.43),(.89,1.198)]:
        xcyl(hand*2.916,y,z,.155,.026,bronze)
        xcyl(hand*2.943,y,z,.117,.04,brass)
        xcyl(hand*2.976,y,z,.08,.036,iron,.009,8)
    cheek(hand*2.60,.087,[(-1.617,.635),(-.206,1.17),(.178,1.413),(.36,1.92),
                           (.44,2.362),(.578,2.559),(.75,2.654),(.768,2.692),
                           (.554,2.603),(.37,2.405),(.20,1.63),(.047,1.464),
                           (-.233,1.278),(-1.591,.76)],tarnish,.012)
    for x in [2.134,2.33]:
        front('•',hand*x,-1.779,.336,.079,brass,'s')
# Drawer escutcheon, pull and engraved maker's mark.
for x in (-.62,.62):
    ycyl(x,-1.821,.334,.078,.055,bronze)
    ycyl(x,-1.872,.334,.036,.075,tarnish)
axle((-.677,-1.919,.334),(.677,-1.919,.334),.034,edge)
for hand in (-1,1):
    xcyl(.622*hand,-1.919,.334,.049,.093,brass,.012)
    front("VEY" if hand==-1 else "Nº 041",hand*1.088,-1.808,.332,.098,edge,'m')
# Roll on fixed bearings. The strip lies tangent to its bottom edge.
xcyl(0,1.623,1.484,.081,5.46,iron)
xcyl(0,1.623,1.484,.304,4.08,slip,.012,100)
for hand in (-1,1):
    for x,r,t,m in [(2.081,.344,.068,bronze),(2.121,.303,.023,brass),
                      (2.164,.166,.085,iron),(2.352,.121,.303,tarnish)]:
        xcyl(hand*x,1.623,1.484,r,t,m)
    for r in (.296,.274,.211,.144,.097):
        sleeve((hand*2.04,1.623,1.484),r,r-.005,.007,paper,'X',.001)
    # Pierced casting supporting the two ends of the roller.
    slab(hand*2.55,1.59,1.16,.133,.28,.66,matt,.031)
    xcyl(hand*2.55,1.623,1.484,.167,.146,enamel,.008)
    xcyl(hand*2.63,1.623,1.484,.098,.025,brass,.004)
    slab(hand*2.47,.912,1.227,.214,.394,.158,enamel,.033)
    cyl(hand*2.47,.912,1.568,.059,.603,silver)
    cyl(hand*2.47,.912,1.319,.098,.066,bronze)
    cyl(hand*2.47,.912,1.894,.087,.127,brass)
group_rest(case)

incline(0,-.893,5.318,1.65,.122,enamel,-.05,.027)
incline(0,-1.578,5.27,.101,.063,tarnish,.039)
incline(0,-.267,5.286,.129,.046,bronze,.031)
incline(0,-.262,5.212,.053,.023,brass,.057)
for x in (-2.508,-1.914,-.998,0,.998,1.914,2.508):
    for y in (-1.571,-.261):
        screw(x,y,pitch(y)+.077,.026,tarnish)
for side in (-1,1):
    incline(2.075*side,-.902,.036,1.344,.028,brass,.032,.006)
    for x in (1.68,2.34):
        for y in (-1.403,-1.433):
            incline(side*x,y,.282,.011,.011,bronze,.022)
slab(0,.057,1.08,5.292,.44,.155,iron,.015)
group_rest(deck)

slab(0,.944,1.02,4.56,1.779,.085,matt,.014)
slab(0,.127,1.084,4.534,.062,.149,bronze,.009)
for hand in (-1,1):
    slab(hand*2.15,.915,1.093,.161,1.55,.12,brass,.018)
    for y in (.245,.55,1.347):
        screw(hand*2.153,y,1.153,.036)
sheet(1.171,iron,.104)
group_rest(base)

sheet(1.18,slip)
for k in range(13):
    slab((k-6)*.32,.868,1.181,.005,.668,.001,ink,0)
for y in (.188,.532,1.056,1.201,1.438,1.451):
    slab(0,y,1.181,3.84,.006,.001,ink,0)
for k in range(12):
    label(f"{k+1:02}",(k-5.5)*.32,1.128,1.181,.132,
          wine if k==3 else ink,"m",depth=.001)
for hand in (-1,1):
    slab(1.735*hand,.378,1.181,.322,.013,.001,wine,0)
    slab(1.967*hand,.905,1.181,.005,1.216,.001,wine,0)
label("PUNCHED   /   YES          BLANK   /   NO",0,.357,1.181,.128,wine,'m',depth=.001)
label("RAIL ORDER  /  41",-1.328,1.524,1.181,.117,ink,'m',depth=.001)
label("VOTE  /  NOON",1.444,1.524,1.181,.117,ink,'m',depth=.001)
label("Inland evacuation route",0,1.314,1.181,.173,ink,'s',depth=.001)
group_rest(doc)

# Scotch yokes. A pin runs horizontally across each window while the frame
# can only move vertically. Both yokes and the ram travel as a single unit.
beam=pivot("Press bar   |   stroke 21 mm",ram)
spindle=pivot("Crankshaft   |   one revolution",turn,(0,.90,2.36))
def rotates(objs):
    return pack(turn,objs,parent=spindle)
def descends(objs):
    return pack(ram,objs,parent=beam)

rotates(xcyl(0,.9,2.36,.10,4.356,iron,.01))
for side in (-1,1):
    X=side*2.317
    for x in (2.144,2.486):
        rotates([xcyl(side*x,.9,2.36,.222,.088,iron,.017,72),
                 xcyl(side*(x+.04),.9,2.36,.206,.015,bronze),
                 xcyl(side*(x-.04),.9,2.36,.206,.015,bronze)])
    rotates([xcyl(X,.9,2.465,.092,.278,edge,.008),
             xcyl(side*2.,.9,2.36,.144,.18,tarnish,.013),
             xcyl(side*1.938,.9,2.36,.154,.021,brass),
             xcyl(side*2.803,.9,2.36,.091,.619,silver)])
    for x,r,h,m in [(2.625,.187,.114,iron),(2.9,.314,.063,bronze),(2.947,.276,.061,brass),
                    (2.989,.205,.038,green),(3.015,.147,.031,tarnish)]:
        sleeve((x*side,.9,2.36),r,.094,h,m,'X',.008,60)
    for j in range(6):
        xcyl(2.987*side,.9+.235*cos(j*pi/3),2.36+.235*sin(j*pi/3),.023,.026,iron,.002,6)
    if side<0:
        rotates(xcyl(-3.058,.90,2.36,.139,.129,brass,.021,8))
    for sign in (-1,1):
        descends([slab(X,.9,2.465+sign*.122,.213,.61,.052,brass,.009),
                  slab(X,.9,2.465+sign*.094,.19,.444,.004,tarnish,.001),
                  slab(X,.9+sign*.264,2.465,.214,.082,.24,brass,.011),
                  slab(X,.9+sign*.243,2.178,.15,.085,.283,enamel,.012)])
        for xx in (-.055,.055):
            descends(cyl(X+xx,.9+sign*.257,2.621,.028,.029,bronze,.002,6))
    descends([slab(X,.90,2.312,.183,.62,.081,bronze,.016),
              slab(X,.936,2.125,.186,.313,.122,enamel,.015)])
# Counterweighted handle. The painted ivory sleeve can rotate freely on the wrist pin.
rotates([xcyl(3.114,.9,2.36,.178,.139,brass,.012),
         xcyl(3.206,.9,2.36,.097,.052,iron,.006,8),
         xcyl(3.241,.9,2.36,.055,.025,edge),
         cheek(3.128,.113,[(.096,2.276),(.191,2.241),(.75,2.26),(1.124,2.201),
                          (1.26,2.261),(1.26,2.463),(1.124,2.519),(.743,2.46),
                          (.182,2.479),(.096,2.439)],brass,.02),
         cheek(3.186,.016,[(.18,2.31),(.56,2.314),(.83,2.299),(.83,2.423),
                          (.54,2.398),(.18,2.411)],bronze,.004),
         xcyl(3.157,1.189,2.36,.135,.132,enamel,.014),
         xcyl(3.224,1.189,2.36,.108,.015,edge),
         xcyl(3.123,.158,2.36,.143,.172,bronze,.017),
         xcyl(3.571,.158,2.36,.054,.827,iron,.01)])
profile=[(.056,0),(.114,.012),(.129,.057),(.113,.127),(.096,.242),(.101,.331),
         (.136,.448),(.145,.519),(.135,.568),(.112,.61),(.079,.633),(.054,.638)]
grip=lathe(0,0,0,profile,bone,68,True)
grip.rotation_euler.y=pi/2
grip.location=3.279,.158,2.36
rotates(grip)
for x,r,d,m in [(3.241,.128,.078,brass),(3.282,.099,.025,edge),
                (3.918,.092,.032,brass),(3.958,.071,.063,tarnish)]:
    rotates(xcyl(x,.158,2.36,r,d,m,.014))
# Front of the bridge, broken into three cast sections. The narrower brass
# bands keep the break between the voting keys and the clerk's keys legible.
descends([slab(0,.72,2.009,5.124,.855,.138,iron,.029),
          slab(0,.73,2.087,5.041,.803,.032,bronze,.012),
          slab(0,.703,1.951,4.959,.758,.022,tarnish,.006),
          slab(0,.32,2.032,4.447,.138,.18,enamel,.033),
          slab(0,.247,2.032,2.055,.028,.148,bronze,.015),
          slab(0,.23,2.032,1.997,.013,.128,brass,.005),
          front("V E Y    •    C O U N C I L",0,.220,2.032,.113,black,'m')])
for s in (-1,1):
    descends([slab(s*2.197,.319,2.024,.186,.161,.204,tarnish,.025),
              ycyl(s*2.197,.229,2.021,.056,.045,bronze,.008,8),
              ycyl(s*.952,.218,2.033,.024,.015,bronze),
              slab(s*1.624,.243,2.036,.905,.022,.018,brass,.006)])
for k in range(13):
    descends(slab((k-6)*.32,.723,2.107,.018,.692,.013,tarnish,.003))
for x in (-1.68,-1.62,1.62,1.68):
    rotates(xcyl(x,.9,2.36,.107,.018,brass))

# Keys, oil circuits and interposers. Displacing 16 mm in an 18 mm bore
# displaces 36 mm in a 12 mm bore, in the ideal sealed, incompressible case.
# The sliding fork lets the shoe follow the press bar down while the horizontal
# oil piston stays at a fixed height. The short key travel is shown latched.
moves=[]
presses=[]
springs=[]
def station_x(n):
    return (n-6.5)*.32

for n in range(-1,15):
    seat=1<=n<=12
    knife=n==14
    key=station_x(n)
    x=key if seat else (2.037 if knife else key)
    name=f"Seat {n:02}" if seat else {-1:"Clerk L1",0:"Clerk L2",13:"Clerk R1",14:"Clerk R2 • Proxy"}[n]
    col=collect("10  |  "+name)
    station.append(col)
    active=voted[n-1] if seat else knife
    K=pivot(name+"  |  Key",col)
    if active:
        moves.append((K,-.16,'Z'))
    kcol=brass if seat else (red if knife else iron)
    # Brushed counterbores, felt dust rings, a numbered moving cap.
    for z,r,inner,d,m in [(.80,.125,.09,.238,bronze),(.72,.141,.091,.056,enamel),
                           (.908,.133,.092,.051,brass),(.948,.117,.067,.043,tarnish),
                           (.978,.102,.059,.022,iron)]:
        sleeve((key,-1.256,z),r,inner,d,m)
    legend=f"{n:02}" if seat else {-1:'I',0:'II',13:'III',14:'V'}[n]
    pack(col,[cyl(key,-1.256,1.091,.053,.328,silver),
              cyl(key,-1.256,.934,.087,.024,bronze),
              cyl(key,-1.256,1.224,.082,.088,bronze,.012),
              cyl(key,-1.256,1.249,.097,.039,edge),
              cyl(key,-1.256,1.288,.138,.069,kcol,.016),
              cyl(key,-1.256,1.322,.12,.013,edge if seat else bronze,.004),
              cyl(key,-1.256,1.331,.104,.013,bone if seat else kcol,.005),
              label(legend,key,-1.256,1.338,.139 if seat else .106,ink if seat else bone,'m')],parent=K)
    if not seat and not knife:
        # Ancillary clerk controls are outside this mechanical section.
        ycyl(key,-1.109,.816,.062,.106,bronze,.009,6)
        incline(key,-.803,.112,.513,.038,iron,.025,.011)
        for j in range(5):
            incline(key,-.987+.092*j,.092,.032,.032,brass,.05)
        group_rest(col)
        continue

    # The oil leaves the lower end of the chamber. Three bends clear the lid.
    hx=1.403
    c1=key+(x-key)*.14
    c2=key+(x-key)*.78
    ycyl(key,-1.131,.76,.051,.139,brass,.006,6)
    tube([(key,-1.102,.76),(key,-.975,.802),(key,-.948,.923),
          (c1,-.859,1.035),(c2,-.671,1.197),(x,-.584,1.322),
          (x,-.517,hx),(x,-.426,hx)],.032,copper,True)
    for p,q in [((key,-1.112,.76),(key,-1.056,.768)),((x,-.481,hx),(x,-.429,hx))]:
        axle(p,q,.059,edge,.006,6)
    for y,r,h,m in [(-.388,.094,.106,bronze),(-.324,.12,.063,brass),
                    (-.146,.102,.348,enamel),(-.18,.109,.027,copper),(-.129,.109,.027,copper),
                    (.014,.126,.077,brass),(.07,.094,.038,iron)]:
        sleeve((x,y,hx),r,.06,h,m,'Y')
    ycyl(x,-.405,hx,.063,.055,brass)
    slab(x,-.158,1.194,.136,.228,.242,matt,.021)
    screw(x,-.345,1.517,.03,edge)
    plunger=pivot(name+"  |  Oil piston",col)
    shoe=pivot(name+"  |  Sliding block",col)
    presses.append(shoe)
    if active:
        moves.extend([(plunger,.36,'Y'),(shoe,.36,'Y')])
    pack(col,[ycyl(x,-.025,hx,.034,.566,silver),
              ycyl(x,-.31,hx,.059,.04,bronze),
              ycyl(x,.242,hx,.054,.052,brass,.006,8),
              cyl(x,.256,1.554,.021,.301,tarnish,.003),
              cyl(x,.256,1.716,.031,.017,bronze)],parent=plunger)
    pack(col,[sleeve((x,.256,1.685),.06,.023,.062,brass),
              slab(x,.351,1.692,.066,.143,.041,brass,.01),
              slab(x,.449,1.723,.077,.126,.10,brass,.013),
              slab(x,.54,1.81,.168,.178,.26,gold,.012),
              slab(x,.54,1.916,.223,.212,.048,bronze,.006),
              ycyl(x,.443,1.815,.045,.02,bronze),
              ycyl(x,.431,1.815,.031,.012,edge,.003,6)],parent=shoe)
    for side in (-1,1):
        descends(slab(x+side*.127,.746,1.91,.028,.642,.067,tarnish,.006))
    rod=pivot(name+"  |  Cutter" if knife else name+"  |  Punch",col)
    if active:
        presses.append(rod)
    if knife:
        # End blade held between two cheeks, cutting across the margin.
        cutter=solid([(1.944,.9),(2.057,.787),(2.057,1.013)],1.247,.068,iron,.003)
        part=[cutter,cyl(x,.9,1.438,.044,.324,tarnish)]
    else:
        part=[cyl(x,.90,1.442,.047,.326,silver,.002)]
    pack(col,part+[cyl(x,.9,1.595,.064,.062,iron,.006),
                   cyl(x,.9,1.65,.092,.06,tarnish,.008),
                   cyl(x,.9,1.668,.095,.017,iron)],parent=rod)
    if not knife:
        sleeve((x,.90,1.259),.092,.049,.068,iron)
        sleeve((x,.90,1.291),.088,.049,.022,brass)
    # Each guide is anchored to one of the comb teeth above the paper.
    if knife:
        sleeve((x,.90,1.3),.092,.049,.014,brass)
        slab(x+.153,.90,1.296,.138,.125,.022,iron,.003)
    else:
        for side in (-1,1):
            slab(x+side*.121,.90,1.25,.083,.125,.042,enamel,.005)
    # A spring's centre line is scaled between its two end faces.
    spring=pivot(name+"  |  Return spring",col,(x,.90,1.31))
    if active:
        springs.append(spring)
    pts=[(x+.068*cos(i*tau/32),.9+.068*sin(i*tau/32),1.31+.245*i/96) for i in range(97)]
    pack(col,tube(pts,.005,brass),parent=spring)
    group_rest(col)

for hand in (-1,1):
    slab(hand*1.96,.9,1.249,.11,.125,.041,enamel,.005)
    slab(hand*2.257,.90,1.244,.067,.113,.137,iron,.006)
    slab(hand*2.223,.90,1.296,.105,.126,.026,bronze,.006)
slab(-2.133,.9,1.265,.246,.119,.032,tarnish,.006)
group_rest(base)

for frame,t in [(1,0),(24,1),(84,1),(97,0)]:
    for o,direction,axis in moves:
        setattr(o.location,axis.lower(),direction*t)
        o.keyframe_insert('location',index='XYZ'.index(axis),frame=frame)
for f in range(24,85):
    angle=(f-24)*tau/60
    stroke=.105*(cos(angle)-1)
    spindle.rotation_euler.x=angle
    spindle.keyframe_insert("rotation_euler",index=0,frame=f)
    for o in [beam]+presses:
        o.location.z=stroke
        o.keyframe_insert('location',index=2,frame=f)
    for o in springs:
        o.scale.z=1+stroke/.245
        o.keyframe_insert('scale',index=2,frame=f)
for o in chads:
    when=32 if o is chads[-1] else 39
    for f,hide in [(when-1,False),(when,True)]:
        o.hide_render=o.hide_viewport=hide
        o.keyframe_insert('hide_render',frame=f)
        o.keyframe_insert('hide_viewport',frame=f)
for f,title in [(1,"Blank paper"),(24,"Seven keys plus proxy"),(32,"Edge cut"),(39,"First contact"),
                (54,"Bottom of stroke"),(84,"Full turn"),(97,"Release")]:
    sc.timeline_markers.new(title,frame=f)
light((-3.81,-3.16,6.87),645,(1,.827,.629),4.27,3.2,(0,0,1.12))
light((5.08,1.23,4.46),499,(.71,.84,1),1.39,4.25,(0,0,1.3))
light((-1.25,4.23,4.872),493,(1,.75,.462),3.39,1.973,(0,.15,1.3))
light((1.34,-4,2.85),152,(.79,.916,1),2.16,2.78,(0,-.47,1.162))
light((-.79,-.23,7.87),303,(.94,.94,1),4.92,4.67,(0,0,.7))
group_rest(collect("22  |  Key light and fill"))
desk=collect("20  |  Workbench")
block(0,0,-.112,60,60,.211,.16,felt,.02)
slab(0,11,1,50,.04,50,felt,.01)
for side in (-1,1):
    for d,m in [(2.337,bronze),(2.408,brass),(2.431,bronze)]:
        slab(0,side*d,0,14,.012,.003,m,0)
group_rest(desk)
studio=collect("21  |  Section table")
slab(-4.39,0,1.59,.12,70,62,felt,0)
slab(0,0,-.011,100,100,.05,felt,0)
group_rest(studio)
section_light=collect("23  |  Inspection lamps")
light((1.1,-.388,1.81),19,(.905,.983,1),1.49,1.19,(-.82,.791,1.51))
light((-1,2,2.66),35,(1,.67,.36),1.611,.88,(-.91,.661,1.71))
group_rest(section_light)
# Two removable 32 mm slices for inspection. The paper and bed are cut
# along the centre of the tool, so the neat gap under a raised punch is visible.
sections={}
for index in (4,5):
    x=station_x(index)
    sec=collect(f"30  |  Cut face {index:02}")
    sections[index]=sec
    pack(sec,[slab(x,.72,2.009,.31,.855,.138,iron,.012),
              slab(x,.73,2.087,.31,.803,.032,bronze,.006),
              slab(x,.703,1.951,.31,.758,.022,tarnish,.003),
              slab(x,.32,2.032,.31,.138,.18,enamel,.022),
              slab(x,.243,2.032,.298,.023,.131,brass,.005),
              front(f"{index:02}",x,.229,2.032,.108,black,'m'),
              slab(x+.153,.713,2.012,.005,.799,.095,green,.002),
              slab(x+.157,.703,2.013,.005,.566,.028,bronze,.002),
              xcyl(x+.161,.383,2.013,.032,.016,brass,.002,6),
              xcyl(x+.161,1.046,2.013,.032,.016,brass,.002,6)],parent=beam)
    for side in (-1,1):
        pack(sec,slab(x+side*.127,.746,1.91,.028,.642,.067,tarnish,.006),parent=beam)
    for a,d in [(.137,.846),(.954,1.471)]:
        slab(x-.069,(a+d)*.5,1.118,.184,d-a,.102,iron,.003)
        slab(x-.069,(a+d)*.5,1.174,.184,d-a,.011,slip,.001)
        slab(x+.026,(a+d)*.5,1.122,.009,d-a-.031,.059,bronze,.002)
        for t in range(int((d-a)*16)):
            y=a+.033+t*.0625
            axle((x+.037,y,1.096),(x+.037,y+.027,1.149),.004,tarnish,.001,12)
    disc=slab(x-.069,.9,1.174,.184,.108,.011,slip,0)
    if index==4:
        for frame,hide in [(38,False),(39,True)]:
            disc.hide_render=disc.hide_viewport=hide
            disc.keyframe_insert('hide_render',frame=frame)
            disc.keyframe_insert('hide_viewport',frame=frame)
    for y in (.534,1.052,1.201):
        slab(x-.069,y,1.181,.184,.008,.002,ink,0)
    label(f"{index:02}",x-.061,1.134,1.181,.098,wine,'m',depth=.001)
    slab(x,-.167,1.029,.192,.294,.125,enamel,.025)
    slab(x,-.167,1.068,.208,.288,.026,bronze,.006)
    slab(x,-.32,.957,.21,.601,.052,matt,.012)
    cheek(x,.21,[(-1.391,.591),(-.291,.94),(-.087,.953),(-.087,.984),
                 (-.313,.981),(-1.391,.654)],green,.011)
    slab(x,-1.264,.644,.25,.29,.063,bronze,.012)
    group_rest(sec)
cameras=collect("24  |  Plates")

def camera(name,pos,target,width,ortho=False):
    data=b.data.cameras.new(name)
    if ortho:
        data.type="ORTHO"
        data.ortho_scale=width
    else:
        data.lens=36*(V(pos)-V(target)).length/width
    obj=b.data.objects.new(name,data)
    cameras.objects.link(obj)
    obj.location=pos
    obj.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
    return obj

hero=camera("01  •  Council recorder",(6.84,-11.65,7.93),(.289,.004,1.132),8.844)
close=camera("02  •  The key and punch",(.19,-2.653,2.151),(-.016,.647,1.631),2.941)
profile=camera("03  •  Action of a key",(4.6,-.169,1.809),(-.8,.555,1.584),1.867,True)
crank=camera("04  •  Scotch yoke",(4.624,-4.237,4.904),(2.68,.791,2.168),3.535)
line=camera("05  •  Key, piston and punch",(5.07,-.74,2.496),(-.81,.03,1.356),3.336,True)
over=camera("06  •  Council copy",(0,.9,8.5),(0,.901,1.143),4.57,True)

def select(scene):
    visible=set(groups.values())-{section_light, studio}-set(sections.values())
    target=hero
    fr=24
    if scene=='crank':
        target=crank
        fr=39
    elif scene=='keys':
        visible-={turn,deck}
        visible.add(section_light)
        target=close
        fr=28
    elif scene in ('yes','no','line','ready'):
        index=4 if scene!='no' else 5
        visible={station[index+1],sections[index],studio,section_light,cameras,groups["22  |  Key light and fill"]}
        target=line if scene=='line' else profile
        fr=24 if scene in ('line','ready') else 54
        if index==5:
            target.location.x+=.32
    elif scene=='copy':
        visible={doc,desk,cameras,groups["22  |  Key light and fill"]}
        fr=97
        target=over
    elif scene=='hero':
        fr=15
    elif scene!='model':
        raise ValueError(scene)
    for col in groups.values():
        col.hide_render=col.hide_viewport=col not in visible
    sc.camera=target
    sc.frame_set(fr)
    b.context.view_layer.update()

def verify():
    assert len(chads)==8 and len(moves)==24
    select("model")
    for f in range(1,98):
        sc.frame_set(f)
        a=spindle.rotation_euler.x
        assert abs(.105*(cos(a)-1)-beam.location.z)<1e-5, f
        assert abs(presses[0].location.z-beam.location.z)<1e-5
        count=sum(o.hide_render for o in chads)
        assert count == (0 if f<32 else 1 if f<39 else 8), (f,count)
        # The lower face of the bar never touches an unselected punch.
        assert 1.94+beam.location.z-1.68 >= .04999
        assert abs(2.25*moves[0][0].location.z+moves[1][0].location.y)<1e-5
    print("Checked 97 frames, seven punched discs and one edge notch.",flush=True)

verify()
for view in assets:
    select(view)
    if view=='model':
        # Store an editable local file without bundling system fonts.
        sc.frame_set(24)
        sc.render.filepath="//frames/recorder-"
        for screen in b.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':
                    space=area.spaces.active
                    space.region_3d.view_perspective='CAMERA'
                    space.shading.color_type='MATERIAL'
                    space.shading.light='STUDIO'
                    space.overlay.show_overlays=False
        b.ops.wm.save_as_mainfile(filepath=str(local/'Council-Vote-Recorder.blend'),compress=True)
        continue
    sc.render.filepath=str(out/(view+'.jpg'))
    b.ops.render.render(write_still=True)
    if view=='no':
        profile.location.x-=.32
    print("Rendered",view,sc.render.filepath,flush=True)

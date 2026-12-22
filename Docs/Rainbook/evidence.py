"""Create the five evidence stills for Sages of the Abyss.
Run from the repository root with Blender 5.3 in factory-startup background mode.
See README.md. Coordinates are in decimetres on a tabletop, +Z toward the viewer.
The models are separate editorial studies, not rigged runtime assets.
"""
import bpy as b
from mathutils import Vector as V
from pathlib import Path
from math import sin, cos, pi, tau, atan2, radians, sqrt, exp
import sys, random

args=sys.argv[sys.argv.index("--")+1:]
assets=args[0].split(",")
W, samples = map(int,args[1:3])
publish=args[3]=="publish"
here=Path(__file__).resolve().parent
D=here/"plates" if publish else here.parents[1]/"Saved"/"Rainproof"/"abyss"
D.mkdir(parents=True,exist_ok=True)
sc=b.context.scene
sc.render.engine="CYCLES"
sc.cycles.samples=samples
sc.cycles.use_denoising=True
sc.cycles.max_bounces=5
sc.cycles.diffuse_bounces=2
sc.cycles.glossy_bounces=3
sc.cycles.sample_clamp_indirect=6
sc.render.resolution_x=W
sc.render.resolution_y=round(W*2/3)
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='JPEG'
sc.render.image_settings.quality=94
sc.world.use_nodes=True
sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.16,.21,.28,1)
sc.view_settings.look='AgX - Medium High Contrast'
fonts={k:b.data.fonts.load("C:/Windows/Fonts/"+fn+".ttf") for k,fn in
       [('n','framd'),('s','georgiab'),('m','consolab'),('i','georgiai'),('c','impact')]}

def material(name, col, metal=0, rough=.55, bump=.005, stretch=(1,1,1), grain=3, spread=.42):
    m=b.data.materials.new(name)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    con=m.node_tree.links.new
    surf=nodes.get("Principled BSDF")
    surf.inputs['Metallic'].default_value=metal
    m.diffuse_color=(*col,1)
    t=nodes.new("ShaderNodeTexCoord")
    mp=nodes.new("ShaderNodeVectorMath")
    mp.operation='MULTIPLY'
    mp.inputs[1].default_value=stretch
    con(t.outputs["Object"],mp.inputs[0])
    def noise(scale,detail):
        n=nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value=scale
        n.inputs["Detail"].default_value=detail
        n.inputs["Roughness"].default_value=.67
        con(mp.outputs[0],n.inputs[0])
        return n.outputs[0]
    def ramp(lo,hi,signal):
        r=nodes.new("ShaderNodeValToRGB")
        for e,v,pos in zip(r.color_ramp.elements,(lo,hi),(.28,.69)):
            e.position=pos
            e.color=(*v,1)
        con(signal,r.inputs[0])
        return r.outputs["Color"]
    n=noise(grain,5)
    c=ramp([v*(1-spread) for v in col],[v*(1+.7*spread) for v in col],n)
    con(c,surf.inputs["Base Color"])
    con(ramp([min(1,rough+.19)]*3,[max(.09,rough-.12)]*3,noise(2*grain,4)),surf.inputs['Roughness'])
    if bump:
        q=nodes.new("ShaderNodeBump")
        q.inputs["Strength"].default_value=.45
        q.inputs["Distance"].default_value=bump
        con(noise(89,3),q.inputs['Height'])
        con(q.outputs["Normal"],surf.inputs["Normal"])
    return m

brass=material("Hand rubbed brass",(.61,.315,.09),.91,.30,.005,(.26,3,1),4)
edge=material("Polished border",(.85,.52,.19),.9,.24,.002,(.85,1.5,.8),5,.18)
bronze=material("Oxide in the recesses",(.15,.077,.043),.77,.43,.008,(.3,2,1),7,.8)
iron=material("Blued steel",(.053,.065,.073),.85,.28,.005)
silver=material("Scratched steel",(.37,.39,.4),.85,.28,.003,(1,.3,2),5)
matt=material("Cast iron",(.03,.034,.035),.54,.51,.015,(1,1,1),7)
green=material("Quayside enamel",(.016,.111,.099),.43,.29,.004,(1,1,1),5)
black=material("India black",(.006,.009,.012),.14,.52,.004)
red=material("Vermilion enamel",(.5,.026,.008),.28,.31,.005)
bone=material("Aged ivory paint",(.83,.64,.39),.11,.43,.004,(1,1,1),7,.12)
amber=material("Phone cord",(.65,.38,.15),.07,.74,.012)
paper=material("Manila paper",(.55,.34,.146),.01,.89,.014,(1,1,1),14,.13)
ink=material("Blue-black ink",(.014,.022,.026),0,.84,.002)
wood=material("Walnut",(.086,.032,.018),.05,.48,.013,(.24,4.8,2),4,.84)
wood2=material("Stained teak",(.118,.047,.021),.08,.55,.014,(.28,5,2),3,.93)
slate=material("Salt-stained plaster",(.066,.081,.073),0,.95,.029,(1,1,1),1,.8)
copper=material("Pipe copper",(.48,.174,.07),.86,.39,.011,(2,.23,1),6,.77)
blue=material("Painted boards",(.017,.042,.058),.22,.57,.017,(.44,5,1),3,.68)

def mesh(name, verts, faces, mat, bevel=0, smooth=False):
    m=b.data.meshes.new(name)
    m.from_pydata(verts,[],faces)
    m.update()
    o=b.data.objects.new(name,m)
    sc.collection.objects.link(o)
    return finish(o,mat,bevel,smooth)

def finish(o,mat,bevel=0,smooth=False):
    o.name=mat.name if o.name.startswith(("Sphere","Cube","Cylinder","Torus")) else o.name
    o.data.materials.append(mat)
    if smooth:
        for f in o.data.polygons:f.use_smooth=True
    if bevel:
        mod=o.modifiers.new("Soft edge","BEVEL")
        mod.width=bevel
        mod.segments=4
        mod.limit_method='ANGLE'
        mod.harden_normals=True
        mod=o.modifiers.new("Weighted highlights","WEIGHTED_NORMAL")
        mod.keep_sharp=True
    return o

def slab(x,y,z,w,h,d,m,bv=.018,angle=0):
    v=[(i*w/2,j*h/2,k*d/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
    o=mesh(m.name,v,f,m,min(bv,min(w,h,d)*.48))
    o.location=(x,y,z)
    o.rotation_euler.z=angle
    return o

def block(x,y,z,w,h,d,r,m,bv=.01,clip=False):
    pts=[]
    for i,(a,f) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        cnt=1 if clip else 8
        for j in range(cnt+1):
            t=(i+j/cnt)*pi/2
            pts.append((x+a*(w/2-r)+r*cos(t),y+f*(h/2-r)+r*sin(t)))
    return solid(pts,z,d,m,bv)

def solid(pts,z,d,m,bv=.006):
    L=len(pts)
    verts=[(a,y,z+h*d/2) for h in [-1,1] for a,y in pts]
    faces=[tuple(reversed(range(L))),tuple(range(L,2*L))]
    for i in range(L):
        j=(i+1)%L
        faces.append((i,j,L+j,L+i))
    return mesh(m.name,verts,faces,m,bv)

def disk(x,y,z,r,d,m,bv=.01,sides=64):
    b.ops.mesh.primitive_cylinder_add(vertices=sides,radius=r,depth=d,location=(x,y,z))
    return finish(b.context.object,m,min(.44*d,bv,r*.36))

def rod(p,q,r,m,bv=.006,sides=24):
    dv=V(q)-V(p)
    o=disk(*((V(p)+V(q))*.5),r,dv.length,m,bv,sides)
    o.rotation_euler=dv.to_track_quat("Z","Y").to_euler()
    return o

def ball(x,y,z,r,m,scale=(1,1,1)):
    b.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,radius=r,location=(x,y,z))
    o=finish(b.context.object,m,0,True)
    o.scale=scale
    return o

def ring(x,y,z,r,minor,m,rot=(0,0,0)):
    b.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=minor,major_segments=80,minor_segments=12,location=(x,y,z),rotation=rot)
    return finish(b.context.object,m,0,True)

def tube(pts,r,m,bezier=False,cyclic=False):
    dat=b.data.curves.new("Wire","CURVE")
    dat.dimensions="3D"
    dat.bevel_depth=r
    dat.bevel_resolution=3
    dat.resolution_u=12
    dat.use_fill_caps=True
    sp=dat.splines.new("BEZIER" if bezier else "POLY")
    if bezier:
        sp.bezier_points.add(len(pts)-1)
        for u,p in zip(sp.bezier_points,pts):
            u.co=p
            u.handle_left_type=u.handle_right_type='AUTO'
    else:
        sp.points.add(len(pts)-1)
        for u,p in zip(sp.points,pts):u.co=(*p,1)
    sp.use_cyclic_u=cyclic
    dat.materials.append(m)
    o=b.data.objects.new(m.name,dat)
    sc.collection.objects.link(o)
    return o

def lathe(x,y,z,prof,m,N=96,closed=False):
    # increasing z traces the outer skin. Small inner return lips thicken open bells.
    vv=[(x+r*cos(i*tau/N),y+r*sin(i*tau/N),z+h) for r,h in prof for i in range(N)]
    f=[]
    for j in range(len(prof) if closed else len(prof)-1):
        nxt=(j+1)%len(prof)
        for i in range(N):
            l=(i+1)%N
            f.append((j*N+i,j*N+l,nxt*N+l,nxt*N+i))
    return mesh(m.name,vv,f,m,0,True)

def label(txt,x,y,z,sz,m=bone,font='n',rot=0,depth=.002):
    t=b.data.curves.new(txt,"FONT")
    t.body=txt
    t.extrude=depth
    t.align_x='CENTER'
    t.align_y='CENTER'
    t.size=sz
    t.font=fonts[font]
    t.resolution_u=9
    if depth>.003:t.bevel_depth=.001
    t.materials.append(m)
    o=b.data.objects.new("Legend",t)
    sc.collection.objects.link(o)
    o.location=(x,y,z)
    o.rotation_euler.z=rot
    return o

def bolt(x,y,z,r=.047,m=silver,slot=True):
    disk(x,y,z+.008,r*1.34,.018,bronze,.005,28)
    disk(x,y,z+.03,r,.04,m,.006,32 if slot else 6)
    if slot:slab(x,y,z+.05,1.65*r,.19*r,.004,iron,.001,random.random()*pi)

def cam(pos,target,width,tilt=0):
    c=b.data.cameras.new("Editorial camera")
    c.lens=36*(V(pos)-V(target)).length/width
    obj=b.data.objects.new("Editorial camera",c)
    sc.collection.objects.link(obj)
    obj.location=pos
    back=(V(pos)-V(target)).normalized()
    horizontal=V((0,1,0)).cross(back).normalized()
    from mathutils import Matrix
    obj.rotation_euler=Matrix((horizontal,back.cross(horizontal),back)).transposed().to_euler()
    obj.rotation_euler.rotate_axis("Z",radians(tilt))
    sc.camera=obj

def light(p,power,color,width,h,tgt=(0,0,0)):
    d=b.data.lights.new("Soft box","AREA")
    d.energy=power
    d.color=color
    d.shape="RECTANGLE"
    d.size=width
    d.size_y=h
    o=b.data.objects.new("Soft box",d)
    sc.collection.objects.link(o)
    o.location=p
    o.rotation_euler=(V(tgt)-V(p)).to_track_quat("-Z","Y").to_euler()

def studio(power=1):
    light((-3.1,4.2,4.8),530*power,(1,.79,.58),4.4,1.48)
    light((4.5,1.6,1.7),360*power,(.57,.76,1),.9,4.4)
    light((-5.2,-2.1,2.1),168*power,(1,.43,.20),.5,3.5)
    light((.4,-3.,6.2),155*power,(.92,.95,1),4.1,4.1)

def boards(tone=False):
    slab(0,0,-.22,17,14,.16,black)
    for i in range(-6,7):
        slab(0,i*.94,-.11,16,.928,.216,(wood if i%2 else wood2) if not tone else blue,.024)

def coils(x,y,z,ra,rb,height,n,m,ax='z'):
    def pt(f):
        u,v=ra*cos(n*tau*f),ra*sin(n*tau*f)
        return (x+u,y+v,z+height*f) if ax=='z' else (x+u,y+height*f,z+v)
    tube([pt(i/(n*22)) for i in range(n*22+1)],rb,m)

def union(x,y,z,r=.14):
    for off,rad,w,m,n in [(-.16,1.09,.09,bronze,40),(-.08,1.23,.08,brass,48),
                          (.015,1.34,.13,brass,6),(.14,1.1,.1,iron,48),(.2,1.13,.045,edge,48)]:
        rod((x,y+off-w/2,z),(x,y+off+w/2,z),r*rad,m,.009,n)

def masonry():
    for row in range(-3,4):
        for col in range(-3,4):
            x=(col+(row%2)*.5)*2.61
            slab(x,1.16*row,-.21,2.58,1.13,.412,slate,.055)
    for x in (-2.9,3.25):
        rod((x,-5,.2),(x,5,.2),.124,bronze)
        union(x,-1.19,.2,.125)
        union(x,1.16,.2,.125)

def alarm():
    masonry()
    for x,y in [(-1.97,-.99),(-1.97,.98),(1.85,.98),(1.85,-.98)]:
        disk(x,y,.12,.186,.24,iron)
    block(0,-.04,.27,4.67,2.55,.26,.3,matt,.05,True)
    block(0,-.04,.39,4.61,2.48,.11,.25,brass,.02,True)
    block(0,-.04,.45,4.55,2.41,.1,.23,green,.02,True)
    block(0,-.04,.505,4.24,2.14,.035,.24,bronze,.006,True)
    block(0,-.04,.531,4.19,2.09,.024,.21,green,.005,True)
    for i in (-1,1):
        for j in (-1,1):
            bolt(i*2.085,j*.98-.04,.502,.08,silver,False)
        bolt(i*2.174,-.04,.502,.045,edge)
    # A dished bronze gong with a short turned lip and a recessed steel fastener.
    x,y=-1.022,.041
    disk(x,y,.631,.56,.21,bronze)
    disk(x,y,.75,.85,.086,iron)
    ring(x,y,.76,.84,.03,silver)
    lathe(x,y,0,[(.905,.764),(.953,.774),(.97,.789),(.976,.85),(.962,.91),(.933,.977),(.897,1.036),(.83,1.11),(.74,1.172),(.63,1.219),(.52,1.253),(.4,1.28),(.3,1.283),(.24,1.274),(.15,1.245),(.06,1.24)],brass)
    ring(x,y,.86,.974,.014,edge)
    for r,h in [(.877,1.064),(.869,1.075),(.364,1.283)]:ring(x,y,h,r,.007,bronze)
    disk(x,y,1.277,.259,.048,iron)
    ring(x,y,1.31,.227,.017,edge)
    disk(x,y,1.335,.155,.093,brass,.018,6)
    bolt(x,y,1.38,.082)
    # Pressure tube, diaphragm case and the rod reaching the latch.
    x=1.46
    rod((x,-4,.762),(x,-.781,.762),.107,copper)
    union(x,-1.34,.762,.11)
    for i,(yy,rr,hh,m) in enumerate([(-.951,.216,.16,iron),(-.824,.29,.12,copper),(-.705,.366,.124,brass),
            (-.626,.416,.054,bronze),(-.555,.424,.092,brass),(-.493,.415,.039,edge),(-.405,.306,.123,bronze),(-.312,.193,.09,brass),(-.221,.096,.105,silver)]):
        rod((x,yy-hh/2,.863),(x,yy+hh/2,.863),rr,m,.02,48)
    rod((x,-1.1,.762),(x,-.85,.856),.096,iron)
    rod((x,-.235,.87),(x,.125,.87),.05,silver)
    # rising flag, its guide rail and return spring
    for z in [.75,.96]:
        rod((1.88,-.327,z),(1.88,1.758,z),.045,edge)
    rod((1.88,-.43,.853),(1.88,1.98,.853),.072,iron,.012)
    coils(1.88,-.26,.855,.108,.018,.643,9,brass,'y')
    for y in (-.345,.43,.875):
        slab(1.88,y,.71,.321,.13,.391,bronze)
        rod((1.88,y-.069,.859),(1.88,y+.069,.859),.136,brass,.008)
        bolt(1.88,y,.981,.042)
    ball(1.88,2,.854,.096,brass)
    block(1.199,1.638,.842,1.392,.562,.091,.054,brass,.016,True)
    block(1.199,1.638,.892,1.318,.494,.045,.046,red,.008,True)
    label('F L O O D',1.19,1.64,.921,.293,bone,'c')
    # Exposed hammer pivot, spring, arm, sliding trip and release
    disk(.596,-.226,.682,.264,.274,matt)
    ring(.596,-.226,.826,.216,.032,copper)
    coils(.596,-.226,.813,.192,.019,.122,3,silver)
    rod((.584,-.245,.914),(.183,.253,.914),.052,brass)
    ball(.159,.281,.914,.126,iron)
    ring(.159,.281,.914,.121,.011,edge)
    rod((.595,-.223,.922),(1.046,.018,.922),.058,edge)
    solid([(.869,.047),(1.24,-.114),(1.774,.067),(1.68,.19),(1.297,.062),(.9,.144)],.919,.12,iron)
    for a,p,r in [(.596,-.226,.161),(1.036,.072,.081),(1.645,.104,.065)]:
        disk(a,p,1.001,r,.102,brass)
        bolt(a,p,1.049,r*.48)
    rod((1.65,.104,.931),(1.886,.082,.922),.037,silver)
    slab(1.877,.082,.94,.158,.084,.085,iron)
    block(.96,.639,.608,1.48,.471,.112,.056,brass,.013,True)
    rod((1.65,.104,.931),(1.886,.082,.922),.037,silver)
    slab(1.877,.082,.94,.158,.084,.085,iron)
    block(.96,.639,.67,1.406,.403,.042,.035,iron,.006,True)
    label("N E T   W H A R F",.96,.69,.698,.144,bone,'s')
    label("STAIR    /    04",.96,.551,.698,.112,edge,'m')
    for x in (.314,1.606):bolt(x,.638,.688,.026)
    label("AIR  BELL",.486,-.811,.547,.22,bone,'c')
    for i in range(8):slab(.091+i*.112,-.967,.55,.061,.014,.009,edge)
    cam((3.7,-4.1,12.71),(0,.287,.58),6.88,-1.6)
    studio(.87)


def twist(pts,r,m,turns=7):
    # Two plies, parallel to the table for a tied label.
    pts=list(map(V,pts))
    for strand in (0,pi):
        wire=[]
        for i,p in enumerate(pts):
            u=i/(len(pts)-1)
            along=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            az=along.cross(V((0,0,1))).normalized()
            el=along.cross(az)
            wire.append(p+.47*r*(az*cos(turns*tau*u+strand)+el*sin(turns*tau*u+strand)))
        tube(wire,r*.61,m)

def ticket():
    boards()
    wax=material("Post office wax",(.368,.011,.011),.04,.34,.009,grain=6)
    cord=material("Red linen thread",(.328,.017,.004),0,.79,.014)
    felt=material("Felt tray",(.016,.022,.025),.03,.83,.018,(1,1,1),15,.9)
    # Inclinable issue desk, with matching spaces for the two fares
    block(0,0,.121,4.96,2.819,.24,.401,bronze,.034,True)
    block(0,0,.228,4.924,2.781,.111,.391,brass,.015,True)
    block(0,0,.301,4.788,2.657,.13,.356,iron,.023,True)
    block(0,0,.375,4.661,2.519,.052,.333,wood,.016,True)
    block(.189,0,.413,3.692,2.29,.051,.18,bronze,.011,True)
    for dy,txt in ((.524,"OUT"),(-.531,"HOME")):
        block(.175,dy,.454,3.587,.977,.058,.121,brass,.011,True)
        block(.175,dy,.49,3.522,.919,.04,.118,iron,.009,True)
        block(.175,dy,.508,3.477,.878,.031,.112,felt,.008,True)
        block(-1.929,dy,.427,.494,.842,.049,.065,brass,.012,True)
        label(txt,-1.925,dy-.269,.459,.184,ink,'c')
    for i in (-1,1):
        for j in (-1,1):
            bolt(2.164*i,j*1.026,.402,.046,brass)
        bolt(2.185*i,0,.402,.041,brass)
    # Green enamel ticket with clipped corners, two pairs of edge notches.
    def cut(w,h,z,d,m):
        pts=[(-w+.104,-h),(w*.45,-h),(w*.5,-h+.065),(w*.55,-h),(w-.109,-h),(w,-h+.093),
              (w,-.044),(w-.03,0),(w,.05),(w,h-.109),(w-.094,h),(w*.55,h),(w*.5,h-.065),
              (w*.45,h),(-w+.12,h),(-w,h-.102),(-w,.125),(-w+.076,.067),(-w+.076,-.067),(-w,-.12),(-w,-h+.11)]
        return solid([(x+.175,y+.524) for x,y in pts],z,d,m,.009)
    cut(1.647,.397,.58,.104,brass)
    cut(1.622,.374,.642,.034,green)
    cut(1.569,.322,.661,.012,bronze)
    cut(1.553,.305,.67,.012,green)
    block(-1.085,.52,.679,.107,.31,.022,.036,iron,.005)
    block(-1.085,.52,.699,.062,.273,.019,.029,black,.005)
    solid([(-.784,.451),(.814,.451),(.814,.29),(1.293,.523),(.814,.764),(.814,.602),(-.784,.602)],.708,.067,edge,.014)
    for i in range(3):
        slab(1.469,.39+.13*i,.687,.123,.028,.025,brass,.009)
    # Woven tie with a wax-sealed stub, cut short at issue.
    for j in (-1,1):
        twist([(-1.087-.93*t,.575+j*.148*sin(t*pi)+j*.043*t,.692+.11*sin(t*5.19)-.141*t) for t in (i/112 for i in range(113))],.036,cord,10)
    ball(-2.008,.579,.549,.185,wax,(1.28,1.098,.43))
    disk(-1.999,.576,.604,.162,.036,wax)
    ring(-1.999,.576,.64,.145,.019,wax)
    label('V',-1.999,.585,.63,.192,wax,'s',-.167,.018)
    for yy in (-.47,-.314,-.16):slab(-1.932,yy,.452,.191,.033,.014,bronze,.003)
    # Top rack, paper slips and one unused seal stick
    for k in range(3):
        slab(.853+.05*k,1.785+.031*k,.022+.02*k,3.79,.747,.021,paper,.003,-.042)
    label("N E T   W H A R F       /       T E R N    H O U S E",.803,1.662,.081,.16,ink,'m',-.042)
    rod((-3.143,1.846,.107),(-2.687,-2.084,.107),.112,red,.015,6)
    for k in (0,1,2):
        x,y=-2.04+.55*k,-1.946+.091*(k%2)
        disk(x,y,.048,.245,.078,brass,.012)
        ring(x,y,.098,.193,.008,bronze)
        label('2',x,y,.09,.242,edge,'s',.4*k)
    rod((2.99,-2.6,.178),(2.99,3,.178),.136,iron)
    union(2.99,.936,.178,.14)
    cam((1.42,-4.89,11.3),(-.08,.031,.49),6.8,8.25)
    studio(.76)


def petition():
    boards()
    velvet=material("Sewing cloth",(.014,.044,.053),0,.84,.036,(.66,1,1),14,.32)
    strip=[(.63,.39,.2),(.133,.226,.21),(.39,.073,.034),(.418,.301,.116),
           (.064,.147,.201),(.43,.231,.215),(.58,.445,.33),(.277,.036,.024),
           (.243,.311,.228),(.634,.391,.11),(.56,.452,.273),(.115,.067,.099),
           (.135,.178,.19),(.289,.044,.023),(.648,.557,.377),(.529,.204,.039)]
    cloth=[material("Scrap %02d"%(j+1),col,0,.79,.029,(1,1,1),15,.63) for j,col in enumerate(strip)]
    silk=material("Dark red thread",(.285,.012,.012),0,.61,.02,(1,1,1),21,.42)
    slab(-.23,.005,.041,4.79,3.446,.09,velvet,.046,-.02)
    for s in (-1,1):
        for k in range(48):
            x=-2.51+k*.095
            y=s*1.657-x*.02
            rod((x,y,.086),(x+.057,y-.001,.086),.005,amber,.001,8)
    # One line doubles back on itself at three soft bends.
    def yp(row,x):return 1.19-row*.763+.044*sin(3.4*x+row)
    cord=[]
    for row in range(4):
        side=1 if row%2==0 else -1
        for i in range(217):
            x=side*(i/216*3.606-1.803)-.191
            cord.append((x,yp(row,x),.146+.065*(.5-.5*cos(tau*(x+.19)/.929))))
        if row<3:
            x=cord[-1][0]
            top=yp(row,x)
            btm=yp(row+1,x)
            for i in range(1,71):
                a=i*pi/71
                cord.append((x+side*.349*sin(a),btm+.5*(top-btm)*(1+cos(a)),.148))
    twist(cord,.053,amber,126)
    tube([(-1.994,yp(0,-1.994),.152),(-2.36,1.269,.167),(-2.463,1.388,.148),(-2.256,1.465,.162),(-1.95,1.187,.149)],.031,amber,True)
    # A folded strip crosses the core, comes round a second time, trails onto the cloth.
    def ribbon(i,x,y):
        base=cloth[i]
        w=random.uniform(.112,.154)
        shear=random.uniform(-.23,.23)
        L=94
        end=random.uniform(.257,.357)
        kink=random.uniform(-.18,.11)
        def curve(t,v):
            a=2.5*pi*t
            z=.221
            if -1<=t<=1:
                return (x+.151*t-v*w*.62+shear*.27*sin(a),y+.106*sin(a)+.021*v*cos(a),z+.106*cos(a)+.013*sin(4*v+3*t))
            f=abs(t)-1
            sign=1 if t>0 else -1
            return (x+sign*(.153+f*shear)+v*(w*(.61+.156*f))+kink*f,
                    y+sign*(.107+f*(end-.106))+.05*v*f*shear+.03*v*v*f,
                    .106+(.115+.023*v)*exp(-5*f)+.014*(cos(7*v+5*f)+.66*sin(9*f+1.1*i))+.016*v*v)
        pts=[]
        faces=[]
        for j in range(L+1):
            for k in range(13):
                v=k/6-1
                p=V(curve(j/L*4-2,v))
                if j in (0,L):p.y+=random.uniform(-.018,.018)
                pts.append(p)
                if j and k:
                    ix=j*13+k
                    faces.append((ix-14,ix-13,ix,ix-1))
        obj=mesh("Knotted cloth %02d"%(i+1),pts,faces,base,0,True)
        sol=obj.modifiers.new("Linen selvedge","SOLIDIFY")
        sol.thickness=.008
        for v in (-.8,.8):
            thread=bone if i%3==0 else silk if i%3==2 else amber
            for sign in (-1,1):
                path=[V(curve((1.047+.902*h/26)*sign,v))+V((0,0,.007)) for h in range(27)]
                tube(path,.0038,thread)
        for k in range(7):
            endp=V(curve((2 if i%2==0 else -2),random.uniform(-.95,.95)))
            tip=endp+V((random.uniform(-.032,.032),(-1 if i%2 else 1)*random.uniform(.019,.071),.016))
            tube([endp,(tip+endp)*.5+V((.009,0,.013)),tip],.003,base,True)
    for i in range(16):
        row=i//4
        x=(i%4-1.5)*.929*(1 if not row%2 else -1)-.19+random.uniform(-.027,.027)
        ribbon(i,x,yp(row,x))
    # Scattered needles, a thimble and a spool suggest the witness's trade.
    for x,y,k in [(2.67,-.173,.2),(2.71,-.124,.34),(2.901,-.193,.33)]:
        rod((x,y,.033),(x-k,y-.916,.027),.013,silver,.004,14)
        ring(x,y,.033,.031,.009,silver)
    x,y=2.587,1.143
    disk(x,y,.217,.176,.377,silk)
    for z in [.047,.438]:
        disk(x,y,z,.244,.069,wood2,.018)
        ring(x,y,z,.235,.013,brass)
    for i in range(31):
        ring(x,y,.081+i*.0106,.176,.009,silk)
    disk(x,y,.476,.148,.015,paper)
    disk(x,y,.488,.058,.019,ink)
    tube([(x-.17,y,.212),(2.186,1.01,.126),(2.244,.555,.063),(2.847,.37,.041),(3.269,.538,.039),(3.517,.216,.028)],.012,silk,True)
    x,y=-2.879,-.591
    lathe(x,y,.016,[(.219,.012),(.219,.056),(.186,.073),(.168,.367),(.15,.396),(.001,.404)],brass,48)
    ring(x,y,.071,.212,.017,edge)
    for j in range(18):
        for k in range(4):
            a=(j+k*.5)*tau/18
            r=.184-.004*k
            ball(x+r*cos(a),y+r*sin(a),.169+.06*k,.016,bronze)
    cam((-.37,-4.3,15.4),(-.025,-.04,.17),6.559,2.25)
    studio(.85)


def wheel(x,y,z,r,teeth,spokes,m,phase=0):
    # A turned rim with through openings instead of black spokes painted on its face.
    outer=[]
    inner=[]
    for j in range(teeth):
        for k,dr in [(0,-.026),(.195,-.026),(.38,.018),(.62,.018),(.805,-.026)]:
            t=(j+k)*tau/teeth+phase
            outer.append((x+(r+dr)*cos(t),y+(r+dr)*sin(t)))
            inner.append((x+(r-.076)*cos(t),y+(r-.076)*sin(t)))
    N=len(outer)
    vert=[(a,p,z+off) for off in (-.032,.032) for a,p in outer+inner]
    faces=[]
    for i in range(N):
        q=(i+1)%N
        faces.extend([(i,q,q+2*N,i+2*N),(i+N,i+3*N,q+3*N,q+N),
                      (i,i+N,q+N,q),(i+2*N,q+2*N,q+3*N,i+3*N)])
    mesh("Pin wheel",vert,faces,m,.003)
    for j in range(spokes):
        a=tau*j/spokes+phase
        slab(x+.47*r*cos(a),y+.47*r*sin(a),z,r*.857,.044,.044,m,.006,a)
    ring(x,y,z+.033,r-.061,.006,edge)
    disk(x,y,z,.092,.101,m)
    bolt(x,y,z+.053,.044)

def spoon():
    boards(True)
    # The blank is drawn out into a low elliptical bowl with its original brass lip.
    bowl=material("Soup spoon",(.407,.238,.088),.67,.329,.006,(.23,1.74,.91),5,.61)
    bx=1.392
    profile=[(.014,.051),(.231,.055),(.39,.082),(.65,.161),(.808,.234),(.931,.32),(1,.43),(1.0,.446),(.99,.457),(.973,.453),(.895,.365),(.758,.274),(.595,.193),(.384,.137),(.17,.104),(.001,.1)]
    obj=lathe(0,0,0,profile,bowl,128)
    obj.scale=(1.061,.775,1)
    obj.location.x=bx
    tube([(bx+1.055*cos(tau*i/144),.772*sin(tau*i/144),.445) for i in range(144)],.018,edge,False,True)
    pts=[(-2.57,.003),(-2.51,-.139),(-2.31,-.204),(-1.94,-.159),(-1.681,-.128),(.34,-.119),(.529,-.18),(.606,-.132),(.515,.142),(.323,.127),(-1.721,.144),(-2.34,.205),(-2.512,.138)]
    handle=solid(pts,.195,.097,bowl,.039)
    handle.rotation_euler.y=-.118
    handle.location.z=.158
    for s in (-1,1):
        tube([(x,y*s,z) for x,y,z in [(-2.45,.069,.082),(-2.331,.152,.103),(-1.67,.087,.205),(-.58,.073,.326),(.209,.076,.416)]],.009,edge,True)
    for k in range(4):slab(-1.19+k*.104,.013,.262+.0124*k,.027,.148,.017,bronze,.004,-.26).rotation_euler.y=-.118
    label('W',-2.27,0,.134,.234,iron,'s').rotation_euler.y=-.118
    # One turn of the thumb drum presents four pins to the return spring.
    for ax,ay in [(1.194,.137),(1.835,-.043),(1.223,-.43)]:
        rod((ax,ay,.19),(ax,ay,.467),.064,bronze,.007)
    slab(1.548,-.039,.317,1.133,.121,.069,iron,.019,-.267)
    wheel(1.194,.137,.5,.389,24,4,edge,pi/8)
    wheel(1.835,-.043,.5,.276,17,5,brass,-.089)
    for j in range(4):
        a=j*pi/2+pi/8
        x,y=1.194+.332*cos(a),.137+.332*sin(a)
        disk(x,y,.562,.033,.102,bronze)
        disk(x,y,.62,.036,.012,silver)
    disk(1.225,-.432,.399,.189,.162,bronze)
    coils(1.225,-.432,.433,.147,.016,.137,4,silver)
    # The arm extends past the lip to strike a pipe, clear of the fast-running gears.
    solid([(1.095,-.437),(1.263,-.524),(1.764,-.591),(2.089,-.771),(2.172,-.73),
           (1.799,-.506),(1.356,-.403),(1.305,-.239),(1.245,-.128),(1.168,-.118),(1.2,-.291)],.596,.047,brass,.011)
    bolt(1.227,-.433,.626,.062,silver)
    ball(2.145,-.754,.604,.13,iron)
    ring(2.145,-.754,.608,.124,.014,edge)
    tube([(1.112,-.514,.501),(.88,-.503,.419),(.751,-.35,.449),(.72,-.165,.489)],.015,silver,True)
    # A file envelope and confiscation notation on the desk.
    for j in range(3):
        slab(-.831,1.05+.02*j,.013+.019*j,3.74,1.18,.019,paper,.005,.052)
    label("R A I L W A Y    W E I G H    H O U S E",-.932,1.367,.065,.152,ink,'s',.052)
    slab(-.91,1.199,.065,3.303,.012,.007,ink,.002,.052)
    label("I. SHAW    /    ROOM  08",-.933,1.012,.067,.203,ink,'m',.052)
    label("PROPERTY HELD",-.939,.754,.068,.161,red,'c',.052)
    for p in (-2.43,-2.177):disk(p,.591,.071,.044,.011,ink)
    # Worn enamel mug and a smear of tea.
    cx,cy=-2.25,-1.366
    lathe(cx,cy,.018,[(.024,0),(.534,0),(.577,.044),(.601,.82),(.596,.85),(.565,.85),(.55,.112),(.049,.108)],bone)
    ring(cx,cy,.854,.599,.035,iron)
    disk(cx,cy,.561,.568,.03,bronze)
    tube([(cx+.542,cy,.756),(cx+.867,cy,.749),(cx+1.014,cy,.469),(cx+.913,cy,.216),(cx+.532,cy,.163)],.055,bone,True)
    ring(-2.433,-1.203,.009,.632,.011,bronze)
    cam((2.16,-5.35,11.7),(.017,.025,.183),6.192,-9.48)
    studio(.82)

def horn():
    # The station's old speaking pipe, a flared brass bell on a pair of cast saddles.
    masonry()
    for col in range(-4,5):slab(col*2.61,-4.64,-.21,2.58,1.13,.412,slate,.055)
    ox=material("Marine copper",(.165,.089,.044),.83,.51,.014,(2,.26,1),5,.91)
    deep=material("Interior of the speaking bell",(.106,.048,.015),.79,.38,.006,(1,1,1),3,.76)
    thread=material("Aether",(.87,.004,.001),0,.31,0)
    node=thread.node_tree.nodes.get("Principled BSDF")
    node.inputs["Emission Color"].default_value=(1,.003,.0007,1)
    node.inputs["Emission Strength"].default_value=5.2
    def glow(x,y,z,power,r):
        d=b.data.lights.new("Scatter","POINT")
        d.energy=power
        d.color=(1,.006,.001)
        d.shadow_soft_size=r
        o=b.data.objects.new("Scatter",d)
        o.location=(x,y,z)
        sc.collection.objects.link(o)
    for x in (-2.06,2.06):
        for y in (-1.21,1.21):disk(x,y,.148,.159,.29,iron)
    for hz,depth,w,h,r,m in [(.265,.28,4.75,3.11,.363,matt),(.386,.094,4.617,2.99,.337,ox),
                              (.447,.082,4.54,2.926,.293,green),(.483,.031,4.094,2.459,.426,edge),
                              (.502,.037,4.042,2.404,.408,green)]:
        block(0,0,hz,w,h,depth,r,m,.018,True)
    for s in (-1,1):
        for f in (-1,1):bolt(2.046*s,1.206*f,.495,.103,brass,False)
    x,y=-.465,.065
    rod((x,-6,.759),(x,.06,.759),.232,ox,.026,56)
    for u in (-1.843,-1.683,-1.191,-.868):
        rod((x,u-.061,.759),(x,u+.061,.759),.302,brass,.012,56)
        ring(x,u+.033,.759,.302,.008,edge,(pi/2,0,0))
    disk(x,y,.58,.856,.133,matt)
    ring(x,y,.652,.828,.021,bronze)
    for i in range(8):
        t=tau*(i+.5)/8
        bolt(x+.712*cos(t),y+.712*sin(t),.649,.079,silver,False)
    lathe(x,y,0,[(.594,.628),(.616,.739),(.601,.796),(.477,.881),(.461,.971),(.413,1.003),(.381,1.325)],ox)
    for z,r,m in [(.694,.618,brass),(.802,.601,edge),(.938,.481,brass),(1.122,.451,edge),(1.313,.432,brass)]:
        ring(x,y,z,r,.026,m)
    disk(x,y,1.183,.449,.158,iron)
    # A cast reflector and a narrow throat with five bronze ribs inside the mouth.
    out=[(.384,1.19),(.393,1.323),(.413,1.436),(.44,1.541),(.495,1.683),(.566,1.812),
         (.653,1.926),(.742,2.016),(.859,2.107),(.986,2.178),(1.119,2.232),(1.243,2.262),
         (1.298,2.293),(1.294,2.327),(1.271,2.346)]
    lathe(x,y,0,out,brass,160)
    lathe(x,y,0,[out[-1]]+[(a-.041,z+.029) for a,z in reversed(out[:-2])],deep,160)
    ring(x,y,2.318,1.28,.045,edge)
    ring(x,y,2.232,1.126,.013,bronze)
    ring(x,y,2.149,.918,.014,ox)
    for i in range(18):
        t=tau*i/18
        tube([(x+r*cos(t),y+r*sin(t),z) for r,z in out[1:-2]],.011,edge,True)
        ball(x+1.123*cos(t),y+1.123*sin(t),2.231,.031,bronze)
    disk(x,y,1.302,.355,.046,black)
    ring(x,y,1.367,.333,.026,bronze)
    for j in range(-2,3):
        k=.113*j
        h=sqrt(.329**2-k*k)
        rod((x+k,y-h,1.376),(x+k,y+h,1.376),.018,bronze)
    for w,h,d,mat in [(2.063,.796,.578,iron),(1.998,.752,.633,brass),(1.865,.627,.656,edge)]:
        block(1.113,-.166,d,w,h,.059,.111,mat,.009,True)
    label("LOWER LANDING",1.115,-.153,.689,.269,black,'c')
    for a in (.264,1.963):bolt(a,-.166,.684,.049,iron)
    label("W E I G H    H O U S E",1.191,.399,.525,.12,bone,"s")
    label("S P E A K I N G      T U B E",1.174,-.753,.525,.098,bone,"s")
    # Bare post where the cord for the stopper broke.
    disk(1.154,.794,.556,.169,.099,brass)
    ring(1.154,.794,.645,.145,.033,bronze)
    disk(1.154,.794,.663,.105,.079,iron)
    bolt(1.154,.794,.715,.064,edge)
    path=[(x+.054,.075,1.351),(x-.039,.278,1.88),(x+.112,.556,2.369),
          (x+.44,.519,2.581),(.612,-.007,2.758),
          (1.445,.474,2.91),(2.519,1.824,2.742),(3.578,2.562,2.612)]
    # The strand drifts out on the draft, then lifts toward the listener.
    def drift(a,b,c,d):
        return [V(a)*(1-t)**3+V(b)*(3*t*(1-t)**2)+V(c)*(3*t*t*(1-t))+V(d)*t**3 for t in (i/56 for i in range(57))]
    tip=(x+.124,.53,2.35)
    run=drift(path[0],(x-.04,.41,1.76),(x-.17,.604,2.026),tip)
    run+=drift(tip,(x+.418,.456,2.674),(.111,-.632,2.707),(1.355,.221,2.875))[1:]
    run+=drift(run[-1],(2.599,1.074,3.043),(2.68,2.24,2.78),path[-1])[1:]
    tube(run,.008,thread)
    glow(x+.054,.055,1.531,1.97,.3)
    glow(x+.133,.139,1.931,4.2,.058)
    glow(.697,-.008,2.68,2.13,.065)
    sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.035,.06,.087,1)
    light((-3,3.72,3.2),187,(.82,.77,.57),2.87,.96)
    light((4.2,2.1,1.3),193,(.17,.52,.91),1.5,3.8)
    light((.82,-3.5,4.9),112,(.69,.55,.39),3.9,2.6)
    light((-3.5,-1.33,1.28),81,(1,.41,.14),.6,2.9)
    cam((6.33,2.431,9.1),(-.019,.056,1.012),5.86,5)

if __name__=="__main__":
    for key in assets:
        b.ops.object.select_all(action='SELECT')
        b.ops.object.delete(use_global=False)
        random.seed(122+int(key))
        globals()[['alarm','ticket','petition','spoon','horn'][int(key)-1]]()
        sc.render.filepath=str(D/(('b' if publish else 'proof_b')+key.zfill(2)+'.jpg'))
        b.ops.render.render(write_still=True)
        print('Finished',key,sc.render.filepath)

"""Build and photograph Crick, a pressure inspector in Vey.

Blender 5.3 -b -t 6 --factory-startup --python-exit-code 1 -P Tools/crick.py
Append -- --preview to test a quick render or -- --movie for the six-second loop.
All dimensions below are in centimetres. No online services or external images.
"""
import bpy, sys, subprocess, tempfile
from pathlib import Path
from math import sin, cos, pi, radians, sqrt, tau
from mathutils import Vector, Quaternion
from random import Random

root=Path(__file__).resolve().parents[1]
random=Random(1782)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01
scene.unit_settings.length_unit='CENTIMETERS'
scene.render.engine='CYCLES'
scene.render.resolution_x=1920
scene.render.resolution_y=1200
scene.render.resolution_percentage=100
scene.render.fps=24
scene.frame_start,scene.frame_end=1,144
scene.cycles.samples=44
scene.cycles.use_denoising=True
scene.cycles.use_adaptive_sampling=True
scene.cycles.adaptive_threshold=.06
scene.cycles.max_bounces=6
scene.cycles.diffuse_bounces=2
scene.cycles.glossy_bounces=3
scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=97
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
bpy.context.preferences.filepaths.save_version=0
cuda=False
try:
    cp=bpy.context.preferences.addons['cycles'].preferences
    cp.compute_device_type='OPTIX'
    cp.refresh_devices()
    for dev in cp.devices:
        dev.use=dev.type=='OPTIX'
        if dev.use:cuda=True
    if cuda:
        scene.cycles.device='GPU'
        scene.cycles.denoiser='OPTIX'
except Exception as error:print('Device fallback',error)

def color(rgb):
    return tuple((i/255)**2.2 for i in bytes.fromhex(rgb))+(1.,)

def mat(name,base,rough,metal,other=None,scale=.6,grain=.018,lit=None):
    m=bpy.data.materials.new(name)
    m.diffuse_color=color(base)
    m.use_nodes=True
    m.metallic=metal
    m.roughness=rough
    T=m.node_tree
    N=T.nodes.new
    link=T.links.new
    s=T.nodes.get('Principled BSDF')
    s.inputs['Base Color'].default_value=m.diffuse_color
    s.inputs['Roughness'].default_value=rough
    s.inputs['Metallic'].default_value=metal
    if other:
        uv=N('ShaderNodeTexCoord')
        uv.location=(-1150,180)
        def noise(x,y,sz):
            n=N('ShaderNodeTexNoise')
            n.location=(x,y)
            n.inputs['Scale'].default_value=sz
            n.inputs['Detail'].default_value=4.
            n.inputs['Roughness'].default_value=.69
            link(uv.outputs['Object'],n.inputs['Vector'])
            return n
        bloom=noise(-930,310,scale)
        patina=N('ShaderNodeValToRGB')
        patina.location=(-660,380)
        patina.color_ramp.elements[0].position=.345
        patina.color_ramp.elements[0].color=color(other)
        patina.color_ramp.elements[1].position=.577
        patina.color_ramp.elements[1].color=color(base)
        link(bloom.outputs['Fac'],patina.inputs[0])
        link(patina.outputs[0],s.inputs['Base Color'])
        fine=noise(-930,-50,5.8)
        relief=N('ShaderNodeBump')
        relief.location=(-310,-70)
        relief.inputs['Distance'].default_value=grain
        relief.inputs['Strength'].default_value=.37
        link(fine.outputs['Fac'],relief.inputs['Height'])
        link(relief.outputs[0],s.inputs['Normal'])
        shine=N('ShaderNodeMapRange')
        shine.location=(-565,85)
        shine.inputs['From Min'].default_value=.28
        shine.inputs['From Max'].default_value=.72
        shine.inputs['To Min'].default_value=max(.08,rough-.08)
        shine.inputs['To Max'].default_value=min(.98,rough+.16)
        link(bloom.outputs['Fac'],shine.inputs[0])
        link(shine.outputs[0],s.inputs['Roughness'])
    if lit:
        s.inputs['Emission Color'].default_value=color(base)
        s.inputs['Emission Strength'].default_value=lit
    return m

iron=mat('Japanned iron','28363b',.35,.71,'111a22')
tin=mat('Warm tin','b69772',.41,.71,'514034')
smoke=mat('Graphite','14191c',.48,.35,'291f1c')
teal=mat('Peacock fired enamel','1b5855',.26,.39,'123737',.19)
turq=mat('Verdigris','47847a',.52,.42,'194449',.81)
salt=mat('Dairy enamel','fff0cc',.25,.18,'d8c29c',.23,.011)
gold=mat('Brass high points','f5c66a',.24,.86,'c68039',1.1)
brass=mat('Brass in daily use','d59847',.31,.79,'815336',.66)
bronze=mat('Weathered bronze','925731',.37,.72,'3c3130',.65,.027)
copper=mat('Riveted copper','d17c48',.31,.8,'773629',.4)
blue=mat('Kiln blue','203747',.36,.63,'13242b')
red=mat('Cochineal','c43820',.34,.21,'85271f',.89)
paper=mat('Ticket','e8c58a',.61,.04,'b59160')
ash=mat('Felt','534b47',.8,.07,'241e21',3.1,.063)
wood=mat('Pearwood','b96c34',.43,.18,'5b301c',.24,.022)
indigo=mat('Slate','213337',.51,.28,'0c151d',.12,.038)
floor=mat('Blue burnished stone','3a4548',.51,.18,'22282b',.13,.087)
wisp=mat('Salt flakes','ede0b7',.54,.19,'996b43')
light=mat('Pilot wick','ffbd57',.25,.23,lit=3.7)
glint=mat('Ground sea glass','8fe1d2',.16,.38,lit=.42)
lightblue=mat('Turquoise lens','39a69a',.17,.51,'133739',.41,.003,lit=.16)

def group(name):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

C=group('01  /  Service chassis')
def place(o,parent,p,rot=None):
    C.objects.link(o)
    if parent:o.parent=parent
    o.location=p
    if isinstance(rot,Quaternion):
        o.rotation_mode='QUATERNION'
        o.rotation_quaternion=rot
    elif rot:
        o.rotation_euler=rot
    return o

def joint(name,parent=None,p=(0,0,0),rot=None):
    o=place(bpy.data.objects.new(name,None),parent,p,rot)
    o.empty_display_type='PLAIN_AXES'
    o.empty_display_size=1.4
    return o

def geo(name,parent,pts,faces,m,p=(0,0,0),rot=None,soft=False,edge=0):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(pts,[],faces)
    mesh.materials.append(m)
    mesh.update()
    if soft:
        for f in mesh.polygons:f.use_smooth=True
    o=place(bpy.data.objects.new(name,mesh),parent,p,rot)
    if edge>0:
        b=o.modifiers.new('Rolled edges','BEVEL')
        b.width=edge
        b.segments=3 if edge<.17 else 5
        b.harden_normals=True
        o.modifiers.new('Catch lights','WEIGHTED_NORMAL')
    return o

def box(parent,p,size,m,edge=.08,rot=None,name='Fabrication'):
    x,y,z=(d*.5 for d in size)
    pts=[(x*a,y*b,z*c) for c in [-1,1] for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    faces=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,i+4) for i in range(4)]
    return geo(name,parent,pts,faces,m,p,rot,False,edge)

def aim(axis):
    return Vector((0,0,1)).rotation_difference(Vector(axis).normalized())

def turn(parent,p,profile,m,axis=(0,0,1),n=64,closed=False,cap=True,shape=None,name='Turned'):
    pts=[]
    for i,(r,h) in enumerate(profile):
        for j in range(n):
            t=tau*j/n
            pts.append(shape(t,r,h) if shape else (r*cos(t),r*sin(t),h))
    faces=[]
    for i in range(len(profile) if closed else len(profile)-1):
        a=i*n
        b=((i+1)%len(profile))*n
        for j in range(n):
            k=(j+1)%n
            faces.append((a+j,a+k,b+k,b+j))
    if cap and not closed:
        faces.extend([tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))])
    o=geo(name,parent,pts,faces,m,p,aim(axis),True)
    if cap and not closed:
        o.data.polygons[-1].use_smooth=o.data.polygons[-2].use_smooth=False
    return o

def disk(parent,p,r,h,m,axis=(0,0,1),bevel=.06,n=48,name='Spindle'):
    b=min(bevel,h*.42,r*.36)
    return turn(parent,p,[(r-b,-h*.5),(r-.2*b,-h*.5+.26*b),(r,-h*.5+b),(r,h*.5-b),(r-.2*b,h*.5-.26*b),(r-b,h*.5)],m,axis,n,name=name)

def bead(parent,p,r,m,axis=(0,0,1),stretch=(1,1,1),n=20):
    prof=[(r*cos(-1.546+3.092*k/10),r*sin(-1.546+3.092*k/10)) for k in range(11)]
    o=turn(parent,p,prof,m,axis,n,name='Cabochon')
    o.scale=stretch
    return o

def ring(parent,p,r,d,m,axis=(0,0,1),n=64):
    return turn(parent,p,[(r+d*cos(tau*j/10),d*sin(tau*j/10)) for j in range(10)],m,axis,n,True,name='Rolled bead')

def rod(parent,a,b,r,m,n=24):
    A,B=Vector(a),Vector(b)
    return disk(parent,(A+B)*.5,r,(B-A).length,m,B-A,min(.06,.21*r),n)

def line(parent,pts,width,m,smooth=True,name='Conduit'):
    c=bpy.data.curves.new(name,'CURVE')
    c.dimensions='3D'
    c.resolution_u=12
    c.bevel_depth=width
    c.bevel_resolution=3
    c.use_fill_caps=True
    c.materials.append(m)
    s=c.splines.new('BEZIER' if smooth else 'POLY')
    if smooth:
        s.bezier_points.add(len(pts)-1)
        for v,p in zip(s.bezier_points,pts):
            v.co=p
            v.handle_left_type=v.handle_right_type='AUTO'
    else:
        s.points.add(len(pts)-1)
        for v,p in zip(s.points,pts):v.co=(*p,1)
    return place(bpy.data.objects.new(name,c),parent,(0,0,0))

def circle(parent,p,r,path,m):
    x,y,z=p
    line(parent,[(x+r*cos(t),y+r*sin(t),z) for t in path],.066,m,False)

def rivet(parent,p,r=.37,m=gold,axis=(0,0,1)):
    bead(parent,p,r,m,axis,(1,1,.57),14)

def key(o,k,t,value):
    setattr(o,k,value)
    o.keyframe_insert(data_path=k,frame=t)

X=(1,0,0)
Y=(0,1,0)
D=(0,-1,0)
R=joint('Crick  /  wheel plane')
R['scale']='1 Blender unit = 1 cm'
R['purpose']='Crick prototype. Inspect rigid animation at 24 fps. No live runtime dependencies.'
base=joint('AM_Base',R,(0,0,18))
box(base,(0,0,0),(42,29,3.65),teal,1.36,name='CLK_TRAY')
box(base,(0,0,-1.9),(39,27.4,1.2),iron,.57)
box(base,(0,0,.83),(42.15,29.14,.35),brass,.159)
box(base,(0,0,1.73),(39.5,27.8,.71),bronze,.27)
for i in range(9):
    for s in [-1,1]:
        rivet(base,(-17+4.25*i,14.44*s,-.41),.285,brass,(0,s,0))
for s in [-1,1]:
    box(base,(9,s*12,-5.81),(4,2.1,8.52),iron,.6)
    w=joint('AM_Axle_'+('R' if s<0 else 'L'),R,(9,s*15,9))
    for rr,h,m in [(8.44,.56,ash),(7.72,.23,brass),(7.09,.21,teal)]:
        for k in [-1,1]:ring(w,(0,k*.81,0),rr,h,m,Y)
    turn(w,(0,0,0),[(7.31,-1.19),(8.1,-1.19),(8.85,-.98),(9.,-.45),(9.,.5),(8.81,.91),(8.2,1.21),(7.31,1.21)],ash,Y,80,True,name='CLK_TYRE')
    for j in range(6):
        t=tau*j/6+.19
        box(w,(4.39*cos(t),0,4.39*sin(t)),(6.11,1.74,1.4),teal,.35,(0,-t,0))
        box(w,(4.56*cos(t),s*.901,4.56*sin(t)),(5.09,.08,.17),gold,.029,(0,-t,0))
        rivet(w,(7.43*cos(t),s*1.15,7.43*sin(t)),.22,brass,(0,s,0))
    for j in range(6):
        t=-.74+.048*j
        A=lambda a,u,y:(u*cos(a),s*y,u*sin(a))
        line(w,[A(t,8.03,1.33),A(t+.09,8.73,1.19),A(t+.11,9.035,.52),A(t+.14,9.025,-.61)],.091,red)
    for dy,r,h,m in [(0,2.63,3,bronze),(1.46,2.4,.39,brass),(1.75,1.86,.4,teal),(2.07,1.11,.59,brass)]:
        disk(w,(0,s*dy,0),r,h,m,Y)
    disk(w,(0,s*2.62,0),.68,.67,gold,Y,n=6)
tail=joint('AM_Tail',R,(-15,0,15.5),(0,0,-.52))
for s in [-1,1]:
    box(tail,(-1.63,s*2.39,-5.18),(2.95,.78,11.8),copper,.34,(0,.301,0))
    disk(tail,(-3.15,s*2.78,-9.5),1.13,.71,brass,Y)
disk(tail,(-3.15,0,-9.5),6,3.81,ash,Y,.71,name='CLK_CASTER')
for s in [-1,1]:
    disk(tail,(-3.15,1.89*s,-9.5),4.42,.32,tin,Y,.16)
    ring(tail,(-3.15,2.02*s,-9.5),3.69,.21,bronze,Y)
disk(tail,(0,0,-.5),3.53,1.31,iron)
rod(R,(-16,0,15.55),(-7,0,8.51),.92,bronze)
rod(R,(-7,0,8.51),(8,0,8.51),.98,iron)
for i in range(4):
    rod(R,(-14+3*i,0,16),(-7+2*i,0,8.51),.39,brass)

C=group('02  /  Riveted kettle')
body=joint('AM_Crown',R,(-2,0,20))
disk(body,(0,0,.313),13.54,1.26,iron,bevel=.23,n=80)
ring(body,(0,0,.481),13.3,.33,brass)
profile=[(13.2,0),(14.4,.17),(15,.53),(15.3,1.16),(15.6,3.35),(15.84,8.4),(15.88,10),(15.7,13.4),(15.45,15.6),(15.03,17.35),(14.31,19.16),(13.25,21.11),(12.12,22.67),(10.68,24.07),(9.44,24.86),(8.72,25.49),(8.41,26.54),(8.41,27.1)]
def shell(t,r,z):
    dent=max(0.,cos(t+1.78))**26*max(0.,1-((z-16.34)/4.64)**2)
    h=r-.61*dent
    return (h*cos(t)+.076*z,h*sin(t)*.845,z+.074*h*cos(t)-.034*h*sin(t))
turn(body,(0,0,0),profile,salt,n=112,shape=shell,name='CLK_SHELL  /  crooked shoulder')
def radius(z):
    for (a,p),(b,q) in zip(profile,profile[1:]):
        if p<=z<=q:return a+(b-a)*(z-p)/(q-p)
    return profile[-1][0]
def stripe(height,width,m,extrude=.125):
    zz=[height-width*.5+i*width/4 for i in range(5)]
    turn(body,(0,0,0),[(radius(z)+extrude,z) for z in zz],m,n=100,shape=shell,cap=False,name='Hand lining')
for h,w,m in [(3.09,5.63,teal),(5.718,.24,gold),(6.4,.19,teal),(15.47,.315,teal),(16.26,.195,gold),(24.13,1.6,teal),(25.04,.235,brass)]:
    stripe(h,w,m)
for n in range(25):
    t=tau*n/25
    rivet(body,shell(t,15.88,3.702),.29,brass,(cos(t),sin(t),0))
# An iron scar through two coats of enamel, bound with brass thread.
pts=[(-1.78,23.51),(-1.84,21.7),(-1.746,20.89),(-1.754,19.71),(-1.9,18.6),(-1.864,17.46),(-2.04,16.06),(-2.027,15.38),(-1.986,13.18)]
def surface(t,z,e=.11):return shell(t,radius(z)+e,z)
line(body,[surface(t,z,.13) for t,z in pts],.102,bronze,False,'Cracked glaze')
for t,z in pts[1:-1]:
    line(body,[surface(t-.074,z-.29,.13),surface(t-.032,z+.07,.36),surface(t+.071,z+.2,.14)],.089,brass)
    for d in [-1,1]:rivet(body,surface(t+.074*d,z+.22*d,.19),.167,gold,(cos(t),sin(t),0))
for i in range(95):
    t=random.uniform(-pi,.97)
    z=random.choice([3.8,5.77,15.41,16.3,22.,24.82])+random.gauss(0,.39)
    if z>26:continue
    w=random.uniform(.006,.036)
    h=random.uniform(.04,.27)
    outline=[surface(t+cos(j*tau/8)*w*random.uniform(.52,1.37),z+sin(j*tau/8)*h*random.uniform(.4,1.43),.149) for j in range(8)]
    geo('Chip',body,outline,[tuple(range(8))],random.choice([bronze,tin,teal]))
# Lifting loop follows the uneven collar. Its cord has a bare patch from years of hands.
collar=joint('Pressure lid',body,(2.0,0,26.4),(-.028,-.076,0))
for r,h,z,m in [(8.7,1.,0,bronze),(9.24,.46,.66,gold),(8.65,.54,1.08,teal)]:
    disk(collar,(0,0,z),r,h,m,bevel=.16,n=80)
turn(collar,(0,0,0),[(8.48,1.23),(8.28,1.71),(7.74,2.1),(6.1,2.75),(4.7,3.02),(3.2,3.24),(1.4,3.29)],teal,n=80)
ring(collar,(0,0,2.01),7.84,.096,gold)
ring(collar,(0,0,2.83),5.64,.11,brass)
for s in [-1,1]:
    disk(collar,(s*6.25,0,3.),1.,1.,brass)
line(collar,[(-6.25,0,3.1),(-6.5,0,6.3),(-5.16,0,7.75),(4.73,0,7.75),(6.41,0,6.6),(6.25,0,3.)],.46,gold)
rod(collar,(-4.86,0,7.75),(4.86,0,7.75),.875,wood)
for i in range(18):
    ring(collar,(-4.71+i*.54,0,7.75),.855,.092,red if i in [3,4,5,11,12] else bronze,X,n=22)
# One swept ear pipe from the back of the kettle.
line(body,[(-12,1,7),(-18,1,7.6),(-21,1,12),(-20,1,19),(-23.3,1,24.8)],1.77,copper)
for pt,axis in [((-19.86,1,17.3),(.12,0,1)),((-21.9,1,22.6),(-.57,0,1))]:
    disk(body,pt,2.21,.76,brass,axis,.15)
funnel=joint('Cold return horn',body,(-23.02,1,24.33),(0,-.52,0))
turn(funnel,(0,0,0),[(1.8,0),(1.83,1.13),(2.01,1.96),(2.42,2.73),(3.13,3.52),(4.04,4.26),(4.33,4.47),(4.25,4.79),(3.77,4.53),(2.98,3.98),(2.05,2.98),(1.53,2.02),(1.34,.14)],brass,closed=True)
disk(funnel,(0,0,.63),1.52,.21,smoke)
ring(funnel,(0,0,4.63),4.18,.315,gold)
for i in range(4):
    y=(i-1.5)*1.41
    r=sqrt(13.29-y*y)
    rod(funnel,(-r,y,4.36),(r,y,4.36),.109,iron)
# Braided return line, seal and working power drum.
line(body,[(-9,-6,20.9),(-13,-7,21.9),(-18.1,-6.2,18.2),(-19.5,-5,9),(-12.7,-5,3.3)],.465,brass)
heart=joint('AM_Heart',R,(-16.5,-10.5,27.68),(pi/2,0,-.29))
box(heart,(0,0,0),(7.2,12.81,6.7),teal,.91,name='CLK_HEART')
box(heart,(0,0,3.14),(6.54,11.81,1.12),brass,.46)
box(heart,(0,0,3.68),(5.28,10.63,.46),iron,.25)
for i in range(8):
    box(heart,(0,-4.37+1.26*i,3.92),(4.37,.58,.17),light if i<5 else tin,.072)
for i in [-1,1]:
    rod(heart,(i*2.94,-4.67,3.91),(i*2.94,4.67,3.91),.14,gold)
line(heart,[(0,5,0),(0,8.17,0),(2,8.87,0),(6,8.33,-2.2)],.479,bronze)
# Single balanced lens under a projecting sunshade. Knurled aperture turns separately.
C=group('03  /  Eye and register')
eyeMount=joint('Head tilt',body,(11.37,-5.76,18.58),(0,-.105,-.495))
for r,h,x,m in [(7.62,3.6,-1.76,bronze),(7.87,.71,.07,brass),(7.11,2.28,1.26,teal),(7.5,.47,2.53,gold),(6.9,.71,2.92,iron)]:
    disk(eyeMount,(x,0,0),r,h,m,X,.189,n=80)
for j in range(22):
    t=tau*j/22
    rivet(eyeMount,(.43,7.416*cos(t),7.416*sin(t)),.235,gold,X)
iris=joint('Lens / aperture',eyeMount,(3.19,0,0))
for rr,s,d,m in [(6.27,.127,.31,brass),(5.47,.395,.18,gold),(4.8,.6,.31,bronze),(4.314,.8,.139,glint)]:
    ring(iris,(s,0,0),rr,d,m,X)
for i in range(36):
    t=tau*(i+.19)/36
    box(iris,(.33,5.83*cos(t),5.83*sin(t)),(.479,.44,.129),gold if i%6==0 else brass,.048,(t,0,0))
bead(iris,(.56,0,0),4.38,lightblue,X,(1,1,.379),64)
bead(iris,(1.51,0,0),3.16,smoke,X,(1,1,.261),60)
ring(iris,(2.21,0,0),2.31,.14,gold,X)
ring(iris,(2.29,0,0),1.74,.078,light,X)
bead(iris,(2.285,0,0),1.29,light,X,(1,1,.43),48)
bead(iris,(2.012,-1.785,2.01),.51,glint,X,(1,.71,.43))
bead(iris,(1.877,-2.353,2.589),.18,glint,X,(1,1,.43))
# Shallow visor, rolled edge and a dim exterior shape visible even with the wick dimmed.
visor=joint('Visor',eyeMount)
hood=[]
for j in range(41):
    t=.031+j*(pi-.062)/40
    h=sin(t)**1.3
    hood.extend([(.32,7.62*cos(t),7.62*sin(t)),(3.68+3.42*h,7.71*cos(t),7.71*sin(t))])
shade=geo('Eye shade',visor,hood,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(40)],teal,soft=True)
shade.modifiers.new('Cast edge','SOLIDIFY').thickness=.173
line(visor,hood[1::2],.204,gold,False)
# Fan intake below the eye.
grille=joint('Mouth grille',body,(15.41,-4.261,7.24),(0,.067,-.329))
box(grille,(0,0,0),(1.63,10.7,4.21),brass,.674)
box(grille,(.86,0,0),(.35,9.74,3.51),smoke,.137)
for i in range(-5,6):box(grille,(1.141,.818*i,0),(.39,.368,3.5),copper,.138,(.012*i,.054,0))
# A mechanical eighteen-position register. No raster lettering.
dial=joint('AM_Record',R,(-6.78,-13.23,30.93),(pi*.5,0,.033))
for r,z,h,m in [(7.52,-.51,3.44,bronze),(7.69,1.29,.33,gold),(7.24,1.75,.78,teal),(6.81,2.268,.47,iron),(6.32,2.531,.18,blue)]:
    disk(dial,(0,0,z),r,h,m,bevel=.143,n=80,name='CLK_DRUM')
for rr,z,s,m in [(7.25,2.12,.231,brass),(6.4,2.61,.128,gold),(4.31,2.675,.109,brass),(3.88,2.71,.064,turq)]:
    ring(dial,(0,0,z),rr,s,m)
for i in range(18):
    t=tau*i/18
    a,b=sin(t),cos(t)
    tab=joint('Bypass tab' if i==0 else 'Counter tab',dial,(5.28*a,5.28*b,2.75),(0,0,-t))
    box(tab,(0,0,0),(1.14,1.63,.249),red if i==0 else salt,.12)
    if i==0:bypass=tab
    if i%6==0:
        rivet(tab,(0,0,.13),.274,gold if i==0 else bronze)
        box(tab,(0,1.34,.08),(.228,.53,.212),gold,.079)
    else:
        rivet(tab,(0,.378,.13),.122,bronze)
for i in range(18*2):
    t=tau*i/36
    box(dial,(3.372*cos(t),3.372*sin(t),2.71),(.467 if i%2==0 else .209,.094,.122),tin,.029,(0,0,t))
pointer=joint('Ratchet needle',dial,(0,0,3.12))
box(pointer,(0,1.821,0),(.392,7.134,.262),red,.127)
box(pointer,(0,2.349,.141),(.082,5.816,.053),gold,.013)
disk(pointer,(0,-1.58,0),.59,.387,gold)
disk(pointer,(0,0,.14),1.04,.54,brass)
disk(pointer,(0,0,.52),.606,.46,red)
box(pointer,(0,0,.754),(.71,.157,.067),gold,.031)
# Maker's tag below the counter.
badge=joint('AM_Badge',R,(-6.8,-14.84,20.41),(pi*.5,0,0))
box(badge,(0,0,0),(10.47,4.16,.47),brass,.231)
box(badge,(0,0,.287),(9.71,3.58,.26),teal,.121)
for i in [-1,1]:rivet(badge,(i*4.31,0,.46),.248,gold)
def letters(parent,s,p,size,m,stretch=1.):
    t=bpy.data.curves.new('Stamp','FONT')
    t.body=s
    t.size=size
    t.align_x=t.align_y='CENTER'
    t.space_character=1.12
    t.extrude=.037
    t.bevel_depth=.014
    t.materials.append(m)
    obj=place(bpy.data.objects.new(s,t),parent,p)
    obj.scale.x=stretch
    return obj
letters(badge,'XVIII',(0,0,.451),2.67,salt,1.14)

C=group('04  /  Listening spoon')
arm=joint('AM_Tool_R',R,(11,-15.62,25.5))
rod(R,(11,-7,25.5),(11,-15.62,25.5),2.47,iron)
elbow=joint('Elbow',arm,(15,0,0))
wrist=joint('AM_End',elbow,(12,0,0))
for bone,length,i in [(arm,15,0),(elbow,12,1)]:
    y=-.93 if i else .46
    for z in [-1,1]:
        rod(bone,(0,y,z*1.13),(length,y,z*.832),.357,brass if i else tin)
    box(bone,(length*.5,y,0),(length-2.3,1.562,1.88),teal if i==0 else copper,.44,name='CLK_CRANK')
    box(bone,(length*.5,y-.821,0),(length-4,.133,.47),gold if i==1 else red,.053)
    for x in [3.33,length-3.33]:
        box(bone,(x,y,0),(.47,1.97,2.97),brass,.17)
    for rr,z,h,m in [(2.591,-.27,3.59,bronze),(2.366,-2.048,.473,gold),(1.991,-2.351,.413,teal),(1.601,-2.637,.284,brass),(.931,-2.93,.722,iron)]:
        disk(bone,(0,z,0),rr*(1-.138*i),h,m,Y,.153)
    disk(bone,(0,-3.446,0),.731,.379,gold,Y,n=6)
    box(bone,(0,-3.65,0),(.86,.071,.169),smoke,.026,(0,.6,0))
    for j in range(8):
        t=tau*j/8
        q=(1-.138*i)*2.152
        rivet(bone,(q*cos(t),-2.263,q*sin(t)),.135,gold,D)
rod(elbow,(12,0,0),(12,-2.11,0),1.57,brass)
disk(wrist,(0,-2.12,0),1.32,.682,teal,Y)
disk(wrist,(0,-2.67,0),.68,.61,gold,Y,n=6)
rod(wrist,(0,0,0),(2.3,0,0),.918,brass)
ear=joint('AM_Ear',wrist,(2.23,0,0))
disk(ear,(0,0,0),3.5,.8,wood,X,.07,name='CLK_WAFER')
for i in range(6):
    r=.495+i*.541
    ring(ear,(-.401,.357-.059*i,.299-.047*i),r,.032,bronze,X,n=46)
line(ear,[(-.442,-.4,0),(-.449,-1.33,-.601),(-.447,-2.71,-.361),(-.444,-3.49,-.33)],.062,smoke,False)
# Fluted, oval spoon. Local +X is its contact face.
spoon=joint('CLK_SPOON',ear,(0,0,0))
def bowl(t,r,x):return (x,3*r*cos(t),5.5*r*sin(t))
turn(spoon,(0,0,0),[(.16,.48),(.49,.94),(.69,1.469),(.87,2.121),(.968,2.7),(1,3.076),(.963,3.151),(.912,2.99),(.823,2.487),(.61,1.793),(.32,1.12),(.07,.805)],brass,n=80,shape=bowl,name='Contact bell')
for j in range(14):
    t=tau*j/14
    line(spoon,[bowl(t,r,x) for r,x in [(.26,.556),(.57,1.053),(.82,1.862),(.951,2.598),(.987,3.02)]],.064,gold)
line(spoon,[bowl(j*tau/80,.977,3.108) for j in range(81)],.102,gold,False)
saltgrains=[]
for j in range(21):
    t=random.uniform(1.68,3.3)
    grain=bead(ear,(-.448,3.49*cos(t),3.49*sin(t)),random.uniform(.033,.106),wisp,stretch=(.74,1.23,1.04),n=8)
    saltgrains.append(grain)
# Marked phase ranges. The early pulse and the real touch are separate beats.
for frame,label in [(1,'Observe'),(14,'Lift spoon'),(30,'Pearwood answers'),(36,'Physical contact'),(40,'Start count'),(108,'Bypass'),(116,'Release'),(134,'Fold')]:
    scene.timeline_markers.new(label,frame=frame)
for frame,a,b in [(1,-.319,1.701),(8,-.338,1.711),(14,-.401,1.64),(22,-.744,1.533),(30,-.731,1.278),(36,-.60,.607),(114,-.60,.607),(121,-.733,1.257),(134,-.362,1.689),(145,-.319,1.701)]:
    key(arm,'rotation_euler',frame,(0,a,0))
    key(elbow,'rotation_euler',frame,(0,b,0))
    key(wrist,'rotation_euler',frame,(0,-a-b,0))
for j,g in enumerate(saltgrains):
    start=g.location.copy()
    lift=Vector((.27,-.265,.455+random.random()*.377))
    for frame,k in [(1,0),(28,0),(30+j%2,1),(34,0),(36,.31),(39,0),(145,0)]:
        key(g,'location',frame,start+k*lift)
for f,t in [(1,0),(16,.177),(26,.27),(30,.591),(38,.487),(56,.423),(81,.251),(91,.3),(108,.736),(124,.05),(145,0)]:
    key(iris,'rotation_euler',f,(t,0,0))
for f,t in [(1,0),(12,.056),(25,-.018),(30,-.11),(36,-.017),(68,0),(103,.051),(111,-.128),(129,.041),(145,0)]:
    key(visor,'rotation_euler',f,(0,t,0))
def needle(t,n):key(pointer,'rotation_euler',t,(0,0,-tau*n/18))
needle(1,0)
for j in range(18):
    f=40+j*4
    needle(f-2,j)
    needle(f,j+1.033)
    needle(f+1,j+1)
needle(145,18)
for f,v in [(1,0),(107,0),(111,1),(118,1),(127,0),(145,0)]:
    key(bypass,'rotation_euler',f,(-1.072*v,0,0))
    key(bypass,'location',f,(.311*v,5.28+.722*v,2.75+.72*v))
# The laboratory receiver is isolated from the vehicle for future replacement.
C=group('05  /  Street receiver and studio')
contactX=11+15*cos(.60)+12*cos(.007)+2.23+3.21
contactZ=25.5+15*sin(.60)-12*sin(.007)
rig=joint('AM_Tap',None,(contactX,-15.62,contactZ))
disk(rig,(.42,0,0),5.772,.84,bronze,X,.21,n=72)
disk(rig,(1.14,0,0),6.274,.71,brass,X,.14,n=72)
disk(rig,(2.76,0,0),3.882,3.1,copper,X,.39)
for i in range(8):
    t=tau*i/8+pi/8
    disk(rig,(.58,5.814*cos(t),5.814*sin(t)),.377,.28,gold,X,n=6)
pedestal=joint('Meter riser',None,(contactX+6,-15.62,0))
disk(pedestal,(0,0,18.21),3.551,36.42,teal,bevel=.29)
for z,r,h,m in [(.61,6.3,1.22,iron),(1.63,5.41,.91,brass),(3.44,4.43,3.06,bronze),(5.13,4.67,.51,brass),(19.27,4.03,1.63,bronze),(20.29,4.14,.59,gold),(26.63,4.02,1.87,bronze),(28.,4.47,.86,gold),(33.29,4.51,9.71,teal),(38.51,4.84,.91,brass),(39.19,4.064,.47,gold)]:
    disk(pedestal,(0,0,z),r,h,m,bevel=.18)
turn(pedestal,(0,0,39.41),[(3.89,0),(3.81,.82),(3.33,1.37),(2.68,1.83),(1.71,2.08),(.72,2.21)],copper)
for i in range(12):
    t=tau*i/12
    rod(pedestal,(3.56*cos(t),3.56*sin(t),5.43),(3.56*cos(t),3.56*sin(t),18.44),.153,brass)
    disk(pedestal,(5.625*cos(t),5.625*sin(t),1.412),.43,.47,brass,n=6)
for i in range(4):
    ring(pedestal,(0,0,21.44+1.24*i),3.59,.172,copper)
disk(pedestal,(0,-4.34,33.53),2.46,.83,bronze,Y)
disk(pedestal,(0,-4.81,33.53),2.17,.25,teal,Y)
ring(pedestal,(0,-4.97,33.53),1.99,.126,gold,Y)
for i in range(3):
    box(pedestal,(.947*(i-1),-5.044,33.53),(.483,.309,1.58 if i==1 else .97),light,.144)
# Ground and horizon. A bank of cool tiles, an inlaid service line and a few flakes of salt.
ground=joint('Slate and brass')
for j in range(-4,8):
    for i in range(-6,6):
        x=32*i+16*(j%2)
        y=26*j-3
        box(ground,(x,y,-1.21),(31.845,25.82,2.392),floor if (i+j)%3 else indigo,.18)
for y in [-29.18,-28.63,10.71,11.46]:
    box(ground,(0,y,0),(312,.171,.058),brass if y>0 else bronze,.022)
for j in range(114):
    x=random.uniform(-40,50)
    y=random.choice([random.uniform(-33,-19),random.uniform(9,29)])
    a=.028+.171*random.random()**4
    bead(ground,(x,y,.014),a,random.choice([wisp,smoke,bronze]),stretch=(.79,1.24,.482),n=6)
# Recessed lower wall with vertical pipework in deep shade.
wall=joint('Wall',None,(-17,59,0),(0,0,.38))
box(wall,(0,0,51),(430,8,118),indigo,.62)
for i in range(-5,6):
    box(wall,(i*27,-5,23),(26.74,3,45),teal,.43)
    box(wall,(i*27,-6.58,23),(23.5,.37,39),indigo,.13)
    box(wall,(i*27,-7,23),(21.52,.56,37.2),iron,.19)
    for k in [-1,1]:
        rod(wall,(27*i+10*k,-8,1),(27*i+10*k,-8,63),.47,bronze)
for z in [5,9,43,48]:
    rod(wall,(-180,-12,z),(180,-12,z),1.34,bronze if z==9 else iron)
for i in [-3,-2,1,2,5]:
    disk(wall,(i*31,-14,38),1.48,76,copper)
    for z in [3.,13.,40.,50.]:disk(wall,(i*31,-14,z),2.02,1.16,brass)
for i in [-2,1]:
    box(wall,(i*31-6,-10,34),(3.1,4.6,11.6),light,.61)
    for z in [28,34,40]:box(wall,(i*31-6,-10,z),(4.11,5.32,.46),brass,.17)
C=group('06  /  Photography')
scene.world=bpy.data.worlds.new('Dusk')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.19,.244,.291,1.)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.39
def photo(name,p,target,w,size,rgb,depth=None):
    lightdata=bpy.data.lights.new(name,'AREA')
    lightdata.energy=w
    lightdata.shape='DISK' if depth is None else 'RECTANGLE'
    lightdata.size=size
    if depth is not None:lightdata.size_y=depth
    lightdata.color=color(rgb)[:3]
    place(bpy.data.objects.new(name,lightdata),None,p,(Vector(target)-Vector(p)).to_track_quat('-Z','Y'))
photo('Warm skylight',(-38,-42,88),(0,0,21),123000,54,'ffdbad',41)
photo('Blue arcade',(54,-23,67),(0,0,24),67000,33,'b0deea',65)
photo('Low sun',(-47,22,57),(-5,0,30),158000,31,'ffbc75',20)
photo('Tin bounce',(-12,-84,28),(0,-6,28),32700,41,'dae7fc',17)
photo('Copper edge',(20,22,64),(12,0,31),86300,9,'ffdfab',42)
data=bpy.data.cameras.new('Inspection at Ash Stairs')
cam=place(bpy.data.objects.new(data.name,data),None,(88,-176,75))
target=Vector((9,-3.25,22.63))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
data.lens=59
data.clip_start=.1
data.clip_end=1000
data.dof.use_dof=True
data.dof.focus_distance=(Vector((4,-13,32))-cam.location).length
data.dof.aperture_fstop=3.8
data.dof.aperture_blades=9
scene.camera=cam
scene.frame_set(68)
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type=='VIEW_3D':
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.color_type='MATERIAL'
        area.spaces.active.shading.light='STUDIO'
print('Crick',len(scene.objects),'objects',sum(len(o.data.polygons) for o in scene.objects if o.type=='MESH'),'base faces. Inspector contacts',contactX, contactZ)
def record_mechanism(path):
    """Damped resonances and small, off-centre room returns. No sample packs."""
    from array import array
    from math import exp
    import wave
    rng=Random(12473)
    hz=48000
    buf=[0.]*(hz*6)
    def hit(frame,modes,amount,tail,noise=.17):
        start=round((frame-1)*hz/24)
        for j in range(round(tail*hz)):
            t=j/hz
            s=sum(amp*sin(tau*pitch*t+.214)*exp(-t*rate/tail) for pitch,amp,rate in modes)
            s+=noise*rng.uniform(-1.,1.)*exp(-t*220)
            buf[(start+j)%len(buf)]+=s*amount*min(1.,t*3500)*(1.-t/tail)
    def sweep(a,b,lift):
        length=round((b-a)*hz/24)
        pressure=0.
        for j in range(length):
            u=j/length
            if not lift:u=1-u
            t=j/hz
            phase=t*(183.+106.*u)
            pressure=.87*pressure+.13*rng.uniform(-1,1)
            grain=.55+.45*sin(tau*phase/9.)
            s=.27*sin(tau*phase)+.19*sin(tau*phase*2.012)+.089*sin(tau*phase*4.81)+pressure
            buf[round((a-1)*hz/24)+j]+=.118*grain*sin(pi*u)**.68*s
    wood=[(355.,.74,12.),(837.,.35,18.),(1529.,.13,21.),(214.,.41,14.)]
    cup=[(515.,.38,6.),(1367.,.58,6.8),(2179.,.29,7.1),(3438.,.16,10.),(4795.,.055,12.)]
    tooth=[(915.,.57,12.),(1674.,.33,9.),(3257.,.31,14.),(413.,.77,8.)]
    for beat in range(12):
        hit(1+12*beat,tooth,.038 if beat%2==0 else .027,.15,.57)
    sweep(9,36,True)
    sweep(114,137,False)
    hit(14,wood,.22,.32)
    hit(30,wood,.68,.72)
    hit(36,cup,.46,1.12,.29)
    hit(36.45,wood,.28,.29)
    for j in range(18):
        f=40+4*j
        rate=1.+rng.uniform(-.041,.041)
        hit(f,[(p*rate,a,r) for p,a,r in tooth],.25 if j%6==0 else .179,.24,.64)
        hit(f+.73,wood,.125,.118)
        if j in [5,11]:hit(f+.82,cup,.087,.391)
    hit(110.8,[(p*.719,a,r) for p,a,r in cup],.354,1.1)
    hit(113.,wood,.25,.45)
    hit(117.,tooth,.205,.34)
    hit(133.,wood,.31,.38)
    hit(135.,cup,.098,.61)
    result=array('h')
    mix=22500./max(abs(v) for v in buf)
    for j,v in enumerate(buf):
        room=v*.89+.121*buf[j-1133]+.079*buf[j-2929]+.034*buf[j-5527]
        for s in (room+.107*buf[j-517],room+.103*buf[j-794]):
            result.append(int(mix*s))
    with wave.open(str(path),'wb') as f:
        f.setparams((2,2,hz,0,'NONE','not compressed'))
        f.writeframes(result.tobytes())

def surface_family(name):
    if name in ['Felt','Ticket']:return 'Felt'
    if name=='Pearwood':return 'Pearwood'
    if name in ['Peacock fired enamel','Dairy enamel','Cochineal','Kiln blue','Turquoise lens','Pilot wick','Ground sea glass','Salt flakes']:return 'Glaze'
    return 'Forged'

def project_uv(nodes):
    """Face projections in object space lock the painted grain to each moving part."""
    import numpy as np
    rng=Random(7342)
    for o in nodes:
        if o.type in ('MESH','CURVE','FONT'):o.select_set(True)
    bpy.context.view_layer.objects.active=next(o for o in nodes if o.type=='MESH')
    bpy.ops.object.convert(target='MESH')
    for o in R.children_recursive:
        if o.type!='MESH':continue
        mesh=o.data
        if any(len(p.vertices)>4 for p in mesh.polygons):
            import bmesh
            bm=bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4],ngon_method='BEAUTY')
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()
        mat=mesh.materials[0].name
        sz={'Felt':6.5,'Pearwood':10.,'Glaze':26.,'Forged':18.}[surface_family(mat)]
        while mesh.uv_layers:mesh.uv_layers.remove(mesh.uv_layers[0])
        uvs=mesh.uv_layers.new(name='Loose grain')
        pos=np.empty(len(mesh.vertices)*3,'f')
        normal=np.empty(len(mesh.polygons)*3,'f')
        counts=np.empty(len(mesh.polygons),'i')
        indices=np.empty(len(mesh.loops),'i')
        mesh.vertices.foreach_get('co',pos)
        mesh.polygons.foreach_get('normal',normal)
        mesh.polygons.foreach_get('loop_total',counts)
        mesh.loops.foreach_get('vertex_index',indices)
        pts=pos.reshape(-1,3)[indices]/sz
        axis=np.repeat(np.abs(normal.reshape(-1,3)).argmax(axis=1),counts)
        i=np.arange(len(indices))
        uv=np.column_stack((pts[i,(axis+1)%3]+rng.random(),pts[i,(axis+2)%3]+rng.random()))
        uvs.data.foreach_set('uv',np.ascontiguousarray(uv,dtype='f').reshape(-1))
        mesh.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in [R,*R.children_recursive]:o.select_set(True)
    bpy.context.view_layer.objects.active=R
    bpy.context.view_layer.update()

def paint_glb(target):
    """Author seamless UV tiles at native resolution and embed in the review model.
    Base grain multiplies each object colour. Normal is +Y, roughness is in green.
    """
    import json, struct, zlib
    import numpy as np
    pack=struct.pack
    N=1024
    raw=target.read_bytes()
    end=20+struct.unpack_from('<I',raw,12)[0]
    obj=json.loads(raw[20:end])
    data=bytearray(raw[end+8:end+8+obj['buffers'][0]['byteLength']])
    obj['images']=[]
    obj['textures']=[]
    obj['samplers']=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)]
    obj['animations'][0]['name']='Borrowed Knock'
    def chunk(typ,payload):
        return pack('>I',len(payload))+typ+payload+pack('>I',zlib.crc32(typ+payload))
    def png(img):
        mode=0 if img.ndim==2 else 2
        raw=np.ascontiguousarray(img.clip(0,255),dtype='u1').reshape(N,-1)
        # PNG's Sub filter keeps the repeated packed-map channels inexpensive.
        raw=(raw-np.pad(raw[:,:-(1 if mode==0 else 3)],((0,0),(1 if mode==0 else 3,0)))).astype('u1')
        stream=np.column_stack((np.ones(N,'u1'),raw)).tobytes()
        hdr=chunk(b'IHDR',pack('>IIBBBBB',N,N,8,mode,0,0,0))
        return b'\x89PNG\r\n\x1a\n'+hdr+chunk(b'IDAT',zlib.compress(stream,6))+chunk(b'IEND',b'')
    def add(name,pixels):
        payload=png(pixels)
        data.extend(bytes(-len(data)%4))
        v=len(obj['bufferViews'])
        obj['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=len(payload)))
        data.extend(payload)
        idx=len(obj['textures'])
        obj['images'].append(dict(name=name,bufferView=v,mimeType='image/png'))
        obj['textures'].append(dict(source=idx,sampler=0))
        return idx
    rng=np.random.default_rng(18849)
    def tile(cols,rows):
        uv=np.arange(N,dtype='f')/N
        field=rng.normal(size=(rows,cols)).astype('f')
        def smooth(n):
            a=uv*n
            i=np.floor(a).astype('i')
            v=a-i
            return i,(i+1)%n,(v*v*(3-2*v)).astype('f')
        a,b,p=smooth(cols)
        c,d,q=smooth(rows)
        col=field[:,a]+p*(field[:,b]-field[:,a])
        return col[c]+q[:,None]*(col[d]-col[c])
    def gray(t):return np.clip(t,0.,1.)
    y,x=np.mgrid[0:N,0:N].astype('f')/N
    for family in ('Forged','Glaze','Pearwood','Felt'):
        fleck=tile(279,279)
        body=.77*tile(7,7)+.51*tile(29,29)+.26*tile(67,67)
        if family=='Forged':
            wear=gray(1.61*fleck+.81*body-2.41)
            stroke=tile(13,333)
            value=229+11*body+5*stroke-49*wear
            bump=.29*fleck+.51*stroke-2.13*wear
            rough=193-27*body+18*stroke+37*wear
        elif family=='Glaze':
            patch=gray(1.34*body+.18*fleck-1.73)
            long=tile(59,10)
            value=245+4*body+4*long-47*patch
            bump=.189*fleck+.42*long-1.89*patch
            rough=194-12*long+38*patch+7*fleck
        elif family=='Pearwood':
            run=x+.014*tile(5,3)+.004*tile(17,7)
            rings=np.sin(tau*(run*42.+.11*tile(59,3)))
            grain=tile(207,19)
            value=219+13*rings+9*grain+7*body-32*gray(fleck-1.39)
            bump=.31*rings+.86*grain+.29*fleck
            rough=190-31*grain+12*rings+11*body
        else:
            weave=np.sin(tau*(x*111+.16*tile(66,14)))*np.cos(tau*(y*134+.18*tile(13,78)))
            value=208+16*body+23*weave+13*fleck
            bump=1.14*weave+.43*fleck
            rough=219+17*weave+16*fleck
        u=-(np.roll(bump,-1,1)-np.roll(bump,1,1))*.144
        v=(np.roll(bump,-1,0)-np.roll(bump,1,0))*.144
        inv=127.5/np.sqrt(1.+u*u+v*v)
        normal=np.stack((127.5+u*inv,127.5+v*inv,127.5+inv),axis=-1)
        packed=np.empty((N,N,3),'f')
        packed[:]=255
        packed[:,:,1]=rough
        base=add(family+' grain',np.round(value*.5)*2)
        norm=add(family+' relief',np.round(normal*.25)*4)
        rm=add(family+' roughness',np.round(packed*.25)*4)
        for m in obj['materials']:
            if surface_family(m['name'])!=family:continue
            pbr=m.setdefault('pbrMetallicRoughness',{})
            pbr['baseColorTexture']=dict(index=base)
            pbr['metallicRoughnessTexture']=dict(index=rm)
            pbr['roughnessFactor']=min(1.,pbr.get('roughnessFactor',1.)*1.31)
            m['normalTexture']=dict(index=norm,scale=.39 if family=='Glaze' else .66)
    data.extend(bytes(-len(data)%4))
    obj['buffers'][0]['byteLength']=len(data)
    js=json.dumps(obj,separators=(',',':'),ensure_ascii=False).encode('utf8')
    js+=b' '*(-len(js)%4)
    out=pack('<4sIII4s',b'glTF',2,28+len(js)+len(data),len(js),b'JSON')+js+pack('<I4s',len(data),b'BIN\0')+data
    print('Painted GLB',len(out),'bytes')
    target.write_bytes(out)

def review_model(target):
    """Transfer the animated machine alone. Rig poses are sampled into one glTF clip.
    The review mesh has independent tile grain and sampled rigid motion.
    """
    import json, struct
    target=Path(target)
    stage=target.with_name('Crick.review.glb')
    selected=[R,*R.children_recursive]
    bpy.ops.object.select_all(action='DESELECT')
    for o in selected:o.select_set(True)
    bpy.context.view_layer.objects.active=R
    for m in bpy.data.materials:
        if m.node_tree is None:continue
        shader=m.node_tree.nodes.get('Principled BSDF')
        if shader is None:continue
        for key in ('Base Color','Roughness','Normal'):
            for link in list(shader.inputs[key].links):m.node_tree.links.remove(link)
        shader.inputs['Base Color'].default_value=m.diffuse_color
        shader.inputs['Roughness'].default_value=m.roughness
    project_uv(selected)
    scene.frame_end=145
    scene.frame_set(1)
    scene.unit_settings.scale_length=1.
    R.scale=(.01,.01,.01)
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=str(stage),export_format='GLB',use_selection=True,
        export_apply=True,export_cameras=False,export_lights=False,export_texcoords=True,export_tangents=True,
        export_animations=True,export_animation_mode='SCENE',export_anim_scene_split_object=False,
        export_anim_slide_to_zero=True,export_force_sampling=True,export_frame_range=True,
        export_frame_step=1,export_optimize_animation_size=True)
    paint_glb(stage)
    raw=stage.read_bytes()
    magic,version,size,jslen,signature=struct.unpack_from('<4sIII4s',raw)
    assert magic==b'glTF' and version==2 and size==len(raw)<20000000 and signature==b'JSON'
    info=json.loads(raw[20:20+jslen])
    names={n['name'] for n in info['nodes']}
    assert 'AM_Tap' not in names and 'Wall' not in names and 'Slate and brass' not in names
    assert not info.get('cameras') and len(info.get('images',[]))==12
    assert all({'TEXCOORD_0','TANGENT'}<=p['attributes'].keys() for mesh in info['meshes'] for p in mesh['primitives'])
    for img in info['images']:
        view=info['bufferViews'][img['bufferView']]
        assert struct.unpack_from('>II',raw,28+jslen+view['byteOffset']+16)==(1024,1024)
    assert len(info['scenes'][0]['nodes'])==1 and len(info['animations'])==1
    base=info['nodes'][info['scenes'][0]['nodes'][0]]
    assert base['name']==R.name and abs(base['scale'][0]-.01)<.00001
    animation=info['animations'][0]
    moving=set()
    for ch in animation['channels']:
        sampler=animation['samplers'][ch['sampler']]
        timeline=info['accessors'][sampler['input']]
        if timeline['count']>=24:
            assert abs(timeline['min'][0])<.001 and abs(timeline['max'][0]-6)<.001
            moving.add(info['nodes'][ch['target']['node']]['name'])
    assert {'AM_Tool_R','Elbow','AM_End','Ratchet needle','Bypass tab','Visor','Lens / aperture'}<=moving,moving
    tris=sum(info['accessors'][p['indices']]['count']//3 for mesh in info['meshes'] for p in mesh['primitives'])
    stage.replace(target)
    print('Crick GLB checks passed',size,'bytes',len(info['nodes']),'nodes',len(moving),'moving nodes',tris,'mesh triangles, one 6 second clip')

out=root/'Previews'/'Crick.jpg'
if '--glb' in sys.argv:
    review_model(out.with_suffix('.glb'))
elif '--movie' in sys.argv:
    # Pipe short in-memory JPEG sequence to the already-installed local encoder.
    enc=next((root/'.deps/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))
    scene.cycles.samples=6
    scene.cycles.adaptive_threshold=.14
    scene.render.resolution_x=1024
    scene.render.resolution_y=640
    scene.render.use_persistent_data=True
    scene.render.image_settings.quality=94
    scene.render.use_motion_blur=False
    cmd=[str(enc),'-loglevel','error','-f','image2pipe','-c:v','mjpeg','-framerate','24','-i','pipe:0','-c:v','libx264','-crf','16','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart','-y',str(out.with_suffix('.mp4'))]
    with tempfile.TemporaryDirectory(dir=root/'Saved',prefix='Crick-') as d:
        spool=Path(d)/'shot.jpg'
        scene.render.filepath=str(spool)
        audio=Path(d)/'Crick.wav'
        record_mechanism(audio)
        cmd[cmd.index('-c:v',7):cmd.index('-c:v',7)] = ['-i',str(audio),'-c:a','aac','-b:a','192k']
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for frame in range(1,145):
                scene.frame_set(frame)
                bpy.ops.render.render(write_still=True)
                proc.stdin.write(spool.read_bytes())
            proc.stdin.close()
            if proc.wait():raise RuntimeError('Crick film encoder failed')
else:
    scene.render.filepath='//../Previews/Crick.jpg'
    if '--preview' in sys.argv:
        scene.render.resolution_percentage=60
        scene.cycles.samples=10
    else:
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'Art'/'Crick.blend'),compress=True)
    scene.render.filepath=str(out)
    bpy.ops.render.render(write_still=True)


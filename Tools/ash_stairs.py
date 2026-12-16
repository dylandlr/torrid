"""Ash Stairs | modular shopfront study. Blender 5.3, metres, front normal -Y.
Run blender -b --factory-startup --python-exit-code 1 -P Tools/ash_stairs.py
Use -- --draft for a quick unsaved 960px check. All maps linked within the repo.
"""
import bpy, sys, random
from math import sin, cos, pi, tau, radians
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
art=root/'Art'
draft='--draft' in sys.argv
rng=random.Random(829)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1.0
scene.render.engine='CYCLES'
scene.cycles.samples=4 if draft else 32
scene.cycles.max_bounces=5
scene.cycles.use_denoising=True
scene.cycles.use_adaptive_sampling=True
scene.cycles.adaptive_threshold=.024
scene.render.resolution_x=1920
scene.render.resolution_y=1080
scene.render.resolution_percentage=50 if draft else 100
scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=96
scene.render.filepath=str(root/'Previews'/('AshStairsDraft.jpg' if draft else 'AshStairs.jpg'))
scene.render.use_persistent_data=False
bpy.context.preferences.filepaths.save_version=0
if 'cycles' in bpy.context.preferences.addons:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    for typ in ('OPTIX','CUDA','HIP','METAL'):
        try:
            prefs.compute_device_type=typ
            prefs.refresh_devices()
            if not any(d.type==typ for d in prefs.devices):continue
            for d in prefs.devices:d.use=(d.type==typ)
            scene.cycles.device='GPU'
            print('Device',typ,flush=True)
            break
        except Exception:pass
try:scene.view_settings.look='AgX - Medium High Contrast'
except Exception:pass
def color(s):
    def lin(x):
        f=int(x,16)/255.
        return f/12.92 if f<=.04045 else ((f+.055)/1.055)**2.4
    return (*[lin(s[i:i+2]) for i in (0,2,4)],1.)
textures={'iron':('metal_plate',.135,1.4),'wood':('lacquered_cherry_wood',.075,1.4),
          'lime':('worn_cracked_plaster',.46,2.25),'stone':('granite_tile_02',.30,1.9),
          'rock':('rock_face_03',.48,1.1),'cloth':('quatrefoil_jacquard_fabric',.13,1.3),
          'glaze':('marble_01',.68,1.1)}
materials={}
def mat(key,tone,family='iron',metal=.0,rough=.49,glow=0):
    m=bpy.data.materials.new(key)
    materials[key]=m
    m.use_nodes=True
    col=color(tone)
    m.diffuse_color=col
    nt=m.node_tree
    p=nt.nodes.get('Principled BSDF')
    p.location=(500,40)
    nt.nodes.get('Material Output').location=(880,40)
    p.inputs['Metallic'].default_value=metal
    def node(k,x,y):
        n=nt.nodes.new(k)
        n.location=(x,y)
        return n
    def link(a,i,b,j):nt.links.new(a.outputs[i],b.inputs[j])
    base,hi,repeat=textures[family]
    m['uv_m']=repeat
    uv=node('ShaderNodeTexCoord',-1180,90)
    def image(s,yy):
        t=node('ShaderNodeTexImage',-926,yy)
        t.image=bpy.data.images.load(str(art/(base+'_'+s+'_2k.jpg')),check_existing=True)
        if s!='diff': t.image.colorspace_settings.name='Non-Color'
        link(uv,'UV',t,'Vector')
        return t
    alb=image('diff',650)
    val=node('ShaderNodeRGBToBW',-570,670)
    link(alb,0,val,0)
    def remap(n,r,a,b,x,y):
        u=node('ShaderNodeMapRange',x,y)
        u.inputs[2].default_value=r
        u.inputs[3].default_value=a
        u.inputs[4].default_value=b
        link(n,0,u,0)
        return u
    factor=remap(val,hi,.30,1.73,-350,670)
    mix=node('ShaderNodeMixRGB',-30,670);mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=1
    mix.inputs[1].default_value=col
    link(factor,0,mix,2);link(mix,0,p,'Base Color')
    ro=remap(image('rough',230),1,max(.04,rough-.20),min(.99,rough+.17),-360,213)
    link(ro,0,p,'Roughness')
    fix=node('ShaderNodeVectorMath',-430,-195)
    fix.operation='MULTIPLY_ADD'
    fix.inputs[1].default_value=(1,-1,1)
    fix.inputs[2].default_value=(0,1,0)
    link(image('nor_dx',-210),0,fix,0)
    nor=node('ShaderNodeNormalMap',-40,-195)
    nor.inputs['Strength'].default_value=.49 if family in ('iron','wood','glaze') else .77
    link(fix,0,nor,'Color');link(nor,0,p,'Normal')
    if glow:
        p.inputs['Emission Color'].default_value=col
        p.inputs['Emission Strength'].default_value=glow
    return key
G=mat('01 • rubbed brass','EBAC55','glaze',.79,.31)
B=mat('02 • red brass','AA5C35','iron',.71,.38)
D=mat('03 • foundry iron','272B31','iron',.58,.47)
V=mat('04 • lichen enamel','215958','wood',.32,.32)
T=mat('05 • lamp-black teal','143436','wood',.08,.46)
W=mat('06 • smoked timber','52302B','wood',0,.54)
R=mat('07 • dried madder','862D25','wood',0,.40)
L=mat('08 • pale ochre','D69C6C','lime',0,.79)
C=mat('09 • chalk bone','E0D6B4','glaze',.08,.48)
E=mat('10 • letter ivory','F7D696','glaze',.12,.31,.22)
F=mat('11 • lower lantern','FFD189','glaze',0,.24,4.8)
H=mat('12 • trapped verdigris','458C83','glaze',.26,.15,.08)
I=mat('13 • oblique panes','28474C','glaze',.46,.11)
K=mat('14 • street basal','756254','stone',0,.8)
S=mat('15 • curb lime','AC8C71','rock',0,.78)
A=mat('16 • canopy wine','912F22','cloth',0,.65)
U=mat('17 • canopy linen','ECD5A4','cloth',0,.65)
Q=mat('18 • desert shale','633F32','rock',0,.86)
M=mat('19 • unlit void','100F16','wood',0,.85)
Y=mat('20 • pale distillate','EB9B46','glaze',.14,.21,.53)
O=mat('21 • biscuit stone','897664','stone',0,.79)
P=mat('22 • charcoal paving','5C5654','stone',0,.82)
N=mat('23 • weathered bronze','467369','iron',.55,.59)
J=mat('24 • terracotta crock','A56446','rock',0,.637)
for im in bpy.data.images:
    if im.source=='FILE':assert min(im.size)>=1024,im.name
fonts={name:bpy.data.fonts.load(str(root/'Content/Story'/(name+'.ttf'))) for name in ('cinzel','crimsonpro','ExchangeSans')}
lib={}
def group(name):
    global current,pts,fs,ts
    current=bpy.data.collections.new(name)
    lib[name]=current
    current.use_fake_user=True
    current.asset_mark()
    current.asset_data.description='Ash Stairs. Metres, +Y into building, origin at joint. '+name
    pts=[];fs=[];ts=[]
    return current
def put(m,verts,faces):
    off=len(pts);pts.extend(verts)
    fs.extend(tuple(off+j for j in face) for face in faces)
    ts.extend([m]*len(faces))
def block(m,x,y,z,w,d,h,rot=0):
    dx=w*.5;dy=d*.5;dz=h*.5
    pts0=[(x+i*dx*cos(rot)-j*dy*sin(rot),y+i*dx*sin(rot)+j*dy*cos(rot),z+k*dz)
           for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    put(m,pts0,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def rod(m,a,b,r,n=12,r2=None):
    aa=Vector(a);bb=Vector(b);axis=(bb-aa).normalized()
    u=axis.cross(Vector((1,0,0)) if abs(axis.x)<.8 else Vector((0,1,0))).normalized()
    v=axis.cross(u)
    circle=[u*cos(tau*i/n)+v*sin(tau*i/n) for i in range(n)]
    put(m,[p+d*k for p,k in ((aa,r),(bb,r if r2 is None else r2)) for d in circle],
        [tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])
def pole(m,x,y,z,r,h,n=16,r2=None):rod(m,(x,y,z),(x,y,z+h),r,n,r2)
def disk(m,x,y,z,r,d,n=28):rod(m,(x,y,z),(x,y-d,z),r,n)
def wire(m,coords,r,n=8):
    for a,b in zip(coords,coords[1:]):rod(m,a,b,r,n)
def arc(m,x,y,z,r,q,lo=0,hi=tau,n=32):
    wire(m,[(x+r*cos(lo+(hi-lo)*k/n),y,z+r*sin(lo+(hi-lo)*k/n)) for k in range(n+1)],q)
def frame(m,x,y,z,w,h,b,d):
    for a in (-1,1):
        block(m,x+(w-b)*.5*a,y,z,b,d,h)
        block(m,x,y,z+(h-b)*.5*a,w-2*b,d,b)
def textline(word,x,y,z,w,h,face='cinzel',m=E,depth=.009,turn=0):
    c=bpy.data.curves.new(word,'FONT');c.body=word;c.font=fonts[face]
    c.align_x='CENTER';c.align_y='CENTER';c.size=1
    c.extrude=depth;c.bevel_depth=.0025;c.bevel_resolution=1;c.resolution_u=6
    c.materials.append(materials[m])
    obj=bpy.data.objects.new(word,c)
    current.objects.link(obj)
    obj.location=(x,y,z);obj.rotation_euler=(pi*.5,0,turn)
    # Optical centre follows actual glyph bounds, including descenders.
    scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    box=[Vector(p) for p in obj.bound_box]
    x0,x1=min(v.x for v in box),max(v.x for v in box)
    z0,z1=min(v.y for v in box),max(v.y for v in box)
    s=min(w/max(.001,x1-x0),h/max(.001,z1-z0))
    obj.scale=(s,s,1.0)
    obj.location.x-=s*(x0+x1)*.5*cos(turn);obj.location.z-=s*(z0+z1)*.5
    scene.collection.objects.unlink(obj)
    obj['fit_width']=w;obj['fit_height']=h
    return obj
def flush(bevel=.006):
    if not pts:return
    geo=bpy.data.meshes.new(current.name)
    geo.from_pydata(pts,[],fs);geo.update()
    keys=list(dict.fromkeys(ts))
    for k in keys:geo.materials.append(materials[k])
    for face,t in zip(geo.polygons,ts):face.material_index=keys.index(t)
    # Dominant plane in module space keeps metres per texel stable across repeats.
    uv=geo.uv_layers.new(name='UV0_metres')
    for f in geo.polygons:
        n=f.normal
        a=max(range(3),key=lambda j:abs(n[j]))
        u,v=(a+1)%3,(a+2)%3
        scale=geo.materials[f.material_index]['uv_m']
        sign=1 if n[a]>=0 else -1
        for i in f.loop_indices:
            p=geo.vertices[geo.loops[i].vertex_index].co
            uv.data[i].uv=(p[u]*sign/scale,p[v]/scale)
    obj=bpy.data.objects.new(current.name,geo)
    current.objects.link(obj)
    if bevel:
        mod=obj.modifiers.new('Rolled edges','BEVEL')
        mod.width=bevel;mod.segments=2
        mod.limit_method='ANGLE';mod.angle_limit=radians(36)
        mod.harden_normals=True
        normal=obj.modifiers.new('Stable panels','WEIGHTED_NORMAL')
        normal.keep_sharp=True
    return obj
def place(libitem,x=0,y=0,z=0,rot=0,parent=None):
    ob=bpy.data.objects.new(libitem.name,None)
    ob.instance_type='COLLECTION'
    ob.instance_collection=libitem
    ob.empty_display_type='PLAIN_AXES';ob.empty_display_size=.09
    ob.location=x,y,z;ob.rotation_euler.z=rot
    (parent or scene.collection).objects.link(ob)
    return ob
def marker(name,x,y,z,parent):
    o=bpy.data.objects.new(name,None);o.location=(x,y,z)
    o.empty_display_type='CIRCLE';o.empty_display_size=.08
    parent.objects.link(o)
def mould(x,y,z,w):
    for a,b,c,t in [(-.073,.061,.176,W),(-.024,.038,.238,G),(.026,.06,.177,V),(.083,.055,.266,B),(.115,.025,.288,G)]:
        block(t,x,y,z+a,w,c,b)

# The stall frontage occupies exactly three 360 cm bays. Keep ornaments
# independent, especially anything with a lit surface or a clock spindle.
post=group('FC_01 • Water office pilaster')
block(T,0,.04,1.77,.31,.37,3.54)
for side in (-1,1):
    pole(V,side*.124,-.15,.26,.064,2.38)
    for z in (.24,.33,1.83,2.44,2.61):pole(G,side*.124,-.15,z,.077,.047)
for z,w,h,t in [(.095,.43,.19,D),(.223,.38,.09,B),(.274,.37,.035,G),(2.49,.42,.09,B),(2.573,.45,.065,G),(2.68,.49,.15,T),(2.764,.52,.04,G)]:
    block(t,0,-.07,z,w,.356,h)
block(B,0,-.158,1.33,.125,.067,1.76)
for z in (.53,1.36,2.11):disk(G,0,-.177,z,.061,.077,8)
flush(.012)
door=group('FC_02 • Paired queue door 240')
block(W,0,.389,1.382,2.73,.21,2.764)
block(T,0,.112,2.665,2.898,.322,.188)
block(G,0,-.094,2.639,2.85,.059,.032)
for s in (-1,1):
    x=s*.533
    frame(T,x,.225,1.32,1.054,2.637,.103,.176)
    block(I,x,.215,1.62,.875,.108,1.65)
    frame(G,x,.152,1.63,.846,1.58,.023,.03)
    for j in (-1,0,1):
        block(B,x+.214*j,.135,1.606,.031,.047,1.49)
    for z in (1.04,2.086):
        block(G,x,.133,z,.814,.035,.03)
    for j in (-1,1):
        wire(B,[(x+.396*j,.117,2.131),(x+.24*j,.117,2.23),(x,.117,2.382)],.015)
    frame(B,x,.151,.47,.826,.537,.04,.086)
    frame(G,x,.119,.47,.71,.425,.015,.03)
    block(V,x,.168,.47,.757,.075,.49)
    block(B,x,.12,.145,.941,.026,.114)
    for z in (1.006,1.367):
        disk(G,s*.131,.097,z,.08,.056,12)
        disk(B,s*.131,.051,z,.035,.082,12)
    pole(G,s*.131,-.03,.954,.029,.475)
for j in (-1,1):block(T,j*1.183,.105,1.312,.23,.31,2.624)
block(K,0,.014,.049,2.45,.74,.098)
block(B,0,-.329,.062,2.325,.061,.031)
marker('USE_Pull',.131,-.03,1.164,door)
flush(.008)
bell=group('FC_05 • Numbered ticket bell')
block(D,0,-.025,0,.391,.074,.608)
frame(G,0,-.076,0,.352,.551,.025,.054)
block(B,0,-.081,0,.304,.066,.51)
block(U,0,-.119,.147,.25,.021,.112)
textline('RING',0,-.136,.151,.214,.057,'ExchangeSans',T,.002)
for j in range(3):
    disk(G,.081,-.117,-.182+j*.097,.039,.035,12)
    disk(H if j else Y,.081,-.151,-.182+j*.097,.024,.012,12)
    block(M,-.049,-.115,-.182+j*.097,.135,.015,.037)
marker('USE_Bell',.081,-.17,-.182,bell)
flush(.005)
def profile(x,y,z,stops,mat):
    for (a,r),(b,q) in zip(stops,stops[1:]):
        pole(mat,x,y,z+a,r,b-a,20,q)
def flask(x,y,z,h,t):
    profile(x,y,z,[(a*h,b*h) for a,b in ((0,.191),(.073,.19),(.47,.184),(.587,.178),(.647,.162),(.732,.092),(.781,.066),(.87,.065),(.91,.091),(.954,.085))],t)
    pole(G,x,y,z+h*.946,h*.071,.06*h,10)
    pole(U,x,y,z+h*.26,h*.194,.196*h)
    for a in (.273,.436):pole(B,x,y,z+h*a,h*.195,.024*h)
    pole(G,x,y,z+h*.075,h*.193,.045*h)
    disk(R,x,y-h*.191,z+h*.358,.059*h,.011,12)
    pole(G,x,y,z+h*.73,h*.104,.031*h,12)
    pole(D,x,y,z+h*.894,h*.093,.022*h,12)
def gear(x,y,z,r,c=G):
    disk(D,x,y,z,r*.97,.035,30)
    arc(c,x,y-.056,z,r*.88,r*.084)
    disk(B,x,y-.055,z,r*.27,.055,18)
    disk(c,x,y-.113,z,r*.114,.026,10)
    for i in range(18):
        a=i*tau/18
        if i%3==0:
            rod(c,(x,y-.064,z),(x+r*.89*cos(a),y-.064,z+r*.89*sin(a)),r*.053,8)
        rod(c,(x+r*.86*cos(a),y-.057,z+r*.86*sin(a)),(x+r*1.09*cos(a),y-.057,z+r*1.09*sin(a)),r*.067,6)
window=group('FC_07 • Display bay 360')
block(T,0,.431,1.337,3.60,.144,2.68)
block(W,0,.309,1.55,3.294,.15,1.82)
for i in range(-2,3):
    x=i*.618
    block(I if i%2==0 else V,x,.218,1.57,.573,.049,1.78)
    block(G,x,.152,2.421,.582,.064,.048)
    for j in range(3):block(Y,x+.141*(j-1),.133,2.251,.089,.04,.211)
block(T,0,.26,2.623,3.596,.376,.346)
for s in (-1,1):
    block(T,s*1.59,.104,1.482,.223,.55,2.313)
    block(B,s*1.452,-.155,1.489,.059,.101,2.081)
block(T,0,.098,.379,3.58,.526,.717)
for i in range(-2,3):
    frame(B,i*.627,-.187,.393,.583,.473,.029,.063)
    block(V,i*.627,-.199,.393,.51,.068,.392)
    frame(G,i*.627,-.237,.393,.448,.325,.01,.018)
mould(0,-.13,.713,3.392)
block(W,0,.016,.798,3.22,.565,.074)
block(B,0,-.258,.816,3.145,.047,.052)
for s in (-1,1):
    block(T,s*1.221,.083,1.342,.432,.381,.071)
    block(B,s*1.221,.083,1.391,.419,.391,.02)
    arc(B,s*.79,-.16,1.799,.657,.032,0,pi)
    arc(G,s*.79,-.143,1.798,.565,.011,0,pi)
    for i in (-1,1):
        pole(T,s*.79+i*.651,-.151,.82,.034,1.013)
block(T,0,.012,2.524,3.266,.474,.123)
block(G,0,-.197,2.49,3.154,.091,.033)
marker('STOCK_Center',0,0,.84,window)
flush(.007)
goods=group('NM_04 • Distillate display')
for j in range(-4,5):
    flask(j*.282,-.072,.84,.415+((j*11)%7)*.044,[Y,H,C,H][j%4])
for s in (-1,1):
    flask(1.212*s,.023,1.399,.417,H)
    disk(G,.651*s,.146,1.801,.252,.05)
    disk(C,.651*s,.086,1.801,.205,.056)
    rod(D,(.651*s,.024,1.801),(.651*s-.103*s,.024,1.937),.011)
    for j in range(13):
        a=j*pi/12
        disk(B,.651*s+.168*cos(a),.03,1.801+.168*sin(a),.009 if j%3 else .015,.017,8)
    pole(B,.65*s,.086,1.055,.031,.593)
    for z in (1.282,1.519):pole(G,.65*s,.086,z,.059,.039,16)
    wire(B,[(.907*s,.046,1.811),(1.075*s,.046,1.811),(1.075*s,.046,2.076),(.171*s,.046,2.076),(.171*s,.046,1.501)],.019)
    pole(G,.171*s,.046,1.483,.041,.155,16)
    pole(T,.171*s,.046,1.435,.059,.048,16,.038)
    disk(H,.651*s,.031,1.801,.039,.021,12)
block(W,0,-.251,1.004,.83,.074,.245)
frame(G,0,-.294,1.004,.845,.249,.021,.037)
textline('DISTILLED',0,-.31,1.004,.756,.107,'ExchangeSans')
flush(.004)
pump=group('ST_10 • Recirculating brass pump')
for s in (-1,1):
    x=.556*s
    profile(x,.012,.84,[(0,.28),(.11,.28),(.22,.19),(.654,.19),(.788,.125),(.875,.194),(.957,.195),(.973,.143)],B)
    for z in (.94,1.425,1.565,1.746):
        pole(G,x,.012,z,.221,.036,24)
    pole(G,x,.012,1.811,.059,.329)
    block(H,x,-.161,1.241,.122,.081,.297)
    frame(G,x,-.211,1.255,.144,.347,.015,.029)
    gear(x,-.234,1.796,.242)
    block(D,x,.012,.864,.611,.586,.048)
    for j in (-1,1):
        pole(G,x+.239*j,-.233,.889,.03,.031,6)
for j in range(7):
    block(G,-.341,-.124,1.31+j*.042,.083,.067,.012)
    block(G,.341,-.124,1.31+j*.042,.083,.067,.012)
rod(G,(-.73,.014,2.121),(.73,.014,2.121),.042)
rod(B,(-.85,.036,.984),(.85,.036,.984),.037)
block(B,0,.012,.876,1.763,.521,.071)
for x in (-.284,.284):
    pole(B,x,-.141,.901,.017,.701)
flush(.004)
accessories=group('TR_02 • Display bottles and price card')
for s in (-1,1):
    for j in range(2):flask(s*(.909+.32*j),.014,.84,.493,H if j else Y)
    flask(1.212*s,.023,1.399,.417,Y)
block(T,0,-.224,1.004,.863,.068,.24)
frame(G,0,-.271,1.004,.888,.256,.019,.042)
textline('MEASURES',0,-.305,1.004,.799,.107,'ExchangeSans')
flush(.004)
lantern=group('FC_09 • Queue lantern')
disk(G,0,0,.212,.107,.061)
rod(D,(0,-.04,.218),(0,-.396,.218),.028)
rod(B,(0,-.064,.02),(0,-.303,.204),.022)
pole(G,0,-.361,.139,.054,.157)
pole(D,0,-.361,.086,.186,.089,8,.056)
pole(G,0,-.361,.064,.191,.034,8)
pole(F,0,-.361,-.262,.141,.328,8,.164)
pole(G,0,-.361,-.295,.158,.041,8)
pole(D,0,-.361,-.352,.046,.065,8,.142)
pole(G,0,-.361,-.387,.022,.049,8,.053)
for i in range(8):
    u,v=cos(i*pi/4),sin(i*pi/4)
    rod(D,(.149*u,-.361+.149*v,-.269),(.166*u,-.361+.166*v,.069),.011)
flush(.004)
main=group('LT_01 • Rail 920')
block(T,0,-.25,3.208,9.202,.323,.721)
frame(G,0,-.422,3.208,9.176,.674,.047,.075)
frame(B,0,-.433,3.208,8.991,.581,.021,.064)
for i in (-1,1):
    block(G,i*2.994,-.441,3.208,.039,.06,.518)
    for j in range(4):disk(G,i*(3.096+.447*j),-.421,3.482,.026,.063,8)
mould(0,-.114,2.718,10.756)
mould(0,-.24,3.682,10.781)
flush(.009)
def lettering(key,name,small,face):
    g=group(key)
    textline(name,0,-.464,3.208,5.53,.421,face)
    for i,t in [(-1,small[0]),(1,small[1])]:
        textline(t,i*3.75,-.461,3.208,1.24,.193,'ExchangeSans',E)
        for h in (-1,1):
            block(G,i*3.75,-.46,3.208+h*.167,1.14,.014,.011)
    flush(.002)
    return g
name1=lettering('LT_02 • Mira Lockley','MIRA LOCKLEY',('WATER','WEIGHTS'),'cinzel')

awning=group('FC_08 • Laminated deep eave 124')
block(T,0,-.61,3.236,10.673,1.276,.847)
block(B,0,-.72,2.786,10.788,1.419,.103)
block(G,0,-1.421,2.819,10.802,.033,.048)
block(V,0,-.683,2.777,10.616,1.267,.072)
for i in range(-14,15):
    block(T,i*.369,-.64,2.735,.066,1.293,.09)
for i in (-1,1):
    for j in (1.437,5.169):
        wire(G,[(i*j,-.18,2.213),(i*j,-.33,2.213),(i*j,-.966,2.697)],.046)
        rod(D,(i*j,-.175,2.382),(i*j,-.7,2.69),.047)
    block(T,i*4.963,-1.256,3.186,.693,.317,.785)
    frame(G,i*4.963,-1.425,3.184,.607,.641,.022,.021)
    for j in range(-1,2):
        block(B,i*4.963+.13*j,-1.438,3.195,.056,.035,.278+.101*(j==0))
flush(.006)
shade=group('FC_08 • Sun valance')
for j in range(13):
    x=(j-6)*.269
    col=A if j%3!=1 else U
    # A faceted sail hem and controlled folds between battens.
    ps=[]
    for k in range(6):
        w=.132
        y=-1.353-.681*k/5
        z=2.838-.403*(k/5)**1.65
        ps.extend([(x-w,y,z),(x+w,y,z)])
    put(col,ps,[(j*2,j*2+2,j*2+3,j*2+1) for j in range(5)])
    block(col,x,-2.026,2.371,.264,.027,.147)
    disk(col,x,-2.015,2.305,.132,.037,18)
    disk(G,x,-2.047,2.247,.018,.01,9)
rod(B,(-1.82,-2.001,2.407),(1.82,-2.001,2.407),.032)
for s in (-1,1):
    rod(B,(s*1.716,-1.34,2.722),(s*1.716,-2.001,2.399),.026)
flush(.003)
dial=group('PT_04 • Nine-cup crest')
disk(D,0,.221,0,.872,.232,52)
disk(B,0,.031,0,.835,.092,52)
disk(C,0,-.057,0,.781,.044,52)
arc(G,0,-.123,0,.81,.043,0,tau,48)
arc(T,0,-.113,0,.613,.013,0,tau,40)
disk(T,0,-.094,0,.578,.031,48)
for i in range(36):
    a=tau*i/36
    r=.656 if i%4==0 else .717
    rod(D,(r*cos(a),-.125,r*sin(a)),(.762*cos(a),-.125,.762*sin(a)),.021 if i%4==0 else .009)
# Clock hands are set by water allocation, never time of day.
for j in range(9):
    a=tau*j/9+pi*.5
    disk(G,.486*cos(a),-.137,.486*sin(a),.041,.025,10)
for a,b in [(.86,.593),(2.66,.417)]:
    rod(G,(-.136*cos(a),-.18,-.136*sin(a)),(b*cos(a),-.18,b*sin(a)),.041,8,.016)
disk(B,0,-.162,0,.114,.061,16)
disk(H,0,-.222,0,.075,.059,16)
for s in (-1,1):
    for i in range(3):
        wire(G,[(s*.075,.049,-.447+.127*i),(s*.961,.049,-.464+.127*i),
                (s*(1.38+.306*i),.049,-.207+.194*i)],.046)
    gear(s*1.019,.116,.068,.273)
    block(V,s*.638,.108,-.586,.175,.277,.413)
marker('SPINDLE',0,-.273,0,dial)
flush(.006)
blade=group('FC_10 • Numbered pressure blade')
block(T,0,0,0,.73,.151,2.123)
for s in (-1,1):
    ny=s*.081
    frame(G,0,ny,0,.718,2.097,.039,.029)
    frame(B,0,ny,.001,.588,1.974,.017,.026)
    block(R,0,ny,.022,.552,.026,1.882)
    textline('829',0,ny*1.294,-.692,.513,.194,'ExchangeSans',E,.006,pi if s==1 else 0)
    for j in range(3):
        block(G,(j-1)*.128,ny*1.27,-.312,.04,.029,.312+.082*(1-j%2))
    arc(E,0,ny*1.323,.332,.184,.022,.865*pi,2.135*pi)
    for j in (-1,1):
        rod(E,(j*.178,ny*1.302,.407),(0,ny*1.302,.762),.021)
for i in (-1,1):
    pole(D,i*.21,.003,1.043,.023,.313)
    disk(B,i*.21,.04,.965,.037,.18,10)
block(B,.561,0,1.306,2.854,.092,.095)
rod(D,(1.982,.018,2.037),(-.67,0,1.331),.031)
rod(B,(1.988,0,1.188),(1.988,0,2.143),.061)
block(G,0,0,1.367,1.79,.069,.026)
pole(G,-.859,0,1.215,.071,.216,12,.035)
flush(.006)
riser=group('PT_01 • Twin branch')
for j,(x,r) in enumerate([(-.098,.082),(.088,.052)]):
    pole(B,x,0,0,r,3.6,20)
    for z in (.152,1.781,2.916):
        pole(G,x,0,z,r*1.291,.093,20)
        pole(D,x,0,z+.032,r*1.351,.019,20)
        block(D,x,.098,z+.033,.097,.145,.05)
disk(D,-.104,-.046,1.322,.162,.169,22)
disk(G,-.104,-.214,1.322,.152,.031,22)
disk(C,-.104,-.243,1.322,.116,.022,22)
rod(D,(-.104,-.274,1.322),(-.133,-.274,1.417),.016)
flush(.004)
upper=group('FC_06 • Paired recessed gallery 360')
block(L,0,.26,1.8,3.60,.39,3.6)
for s in (-1,1):
    x=s*.717
    block(T,x,.039,1.483,1.231,.191,1.962)
    disk(T,x,.108,2.431,.614,.158,36)
    block(I,x,-.065,1.509,1.029,.039,1.783)
    disk(I,x,-.051,2.366,.515,.042,36)
    frame(B,x,-.076,1.489,1.09,1.928,.044,.078)
    for z in (1.025,1.972,2.371):
        block(T,x,-.107,z,1.045,.073,.057)
    for i in (-1,1):
        block(T,x+i*.169,-.109,1.487,.052,.079,1.793)
        wire(B,[(x+.506*i,-.122,2.356),(x,-.122,2.847)],.018)
    arc(B,x,-.089,2.419,.585,.051,0,pi,20)
    arc(S,x,-.024,2.419,.675,.078,0,pi,20)
    for i in range(6 if s<0 else 4):
        block(N,x,-.115,2.23-.114*i,.953,.129,.067)
    block(S,x,-.087,.539,1.378,.207,.105)
    block(B,x,-.091,.613,1.38,.223,.027)
    block(S,s*1.694,-.005,1.842,.204,.258,3.55)
    block(B,s*1.644,-.132,1.742,.052,.128,3.456)
    for z in (.348,2.372,3.201):
        block(K,s*1.668,-.071,z,.247,.29,.139)
    block(S,x,-.075,3.07,.186,.202,.282)
mould(0,-.011,3.411,3.601)
flush(.008)
rail=group('FC_11 • Shaded gallery rail')
block(T,0,-.29,.214,3.17,.807,.193)
block(B,0,-.684,.144,3.222,.085,.127)
for i in range(-8,9):
    x=i*.186
    pole(D,x,-.657,.301,.024,.892,8)
    if i%2==0:
        pole(G,x,-.657,1.104,.038,.08)
        arc(B,x,-.693,.832,.139,.016,0,tau,12)
for z in (.436,1.032,1.212):
    rod(G if z>1.2 else D,(-1.495,-.651,z),(1.495,-.651,z),.037)
    for s in (-1,1):rod(D,(s*1.489,0,z),(s*1.489,-.667,z),.033)
flush(.0048)

# Three independent inserts. Neighbour addresses never inherit number 829.
address=group('LT_03 • Ash Stairs 829')
block(T,0,.105,2.603,.83,.166,.244)
frame(G,0,.017,2.603,.817,.24,.014,.024)
textline('No. 829',0,-.002,2.603,.615,.151,'crimsonpro')
flush(.002)
ledger=group('TR_01 • Clipped repairs and tariffs')
block(T,0,0,.603,.68,.188,1.113)
frame(B,0,-.109,.607,.678,1.067,.031,.077)
frame(G,0,-.149,.626,.562,.954,.013,.019)
for s in (-1,1):
    block(W,s*.264,0,.589,.084,.264,1.178)
    block(B,s*.264,0,.097,.092,.278,.165)
    disk(G,s*.264,-.167,.981,.037,.041,8)
block(U,0,-.169,.634,.463,.018,.706)
block(B,0,-.193,.996,.492,.046,.077)
textline('ASH STAIRS',0,-.214,1.078,.447,.057,'ExchangeSans')
textline('TODAY',0,-.201,.86,.355,.077,'cinzel',R)
for j in range(3):
    block(B,0,-.191,.725-.146*j,.404,.023,.011)
for j,word in enumerate(('CUP     1','JAR     3','CASK  12')):
    textline(word,0,-.213,.665-.146*j,.322,.06,'ExchangeSans',T,.004)
disk(R,0,-.188,.269,.068,.033,16)
disk(G,0,-.222,.269,.033,.011,8)
flush(.005)
# A surviving terracotta pot catches dust below a replaced pipe joint.
pot=group('VG_03 • Desiccated gathering pot')
profile(0,0,0,[(0,.165),(.034,.195),(.29,.283),(.361,.274),(.394,.229),(.427,.24),(.48,.239)],J)
for h,r,c in [(.067,.216,W),(.287,.289,T),(.316,.287,S),(.339,.281,B),(.454,.261,S)]:pole(c,0,0,h,r,.023,24)
pole(Q,0,0,.469,.213,.016,20)
for i in range(31):
    t=i*2.431
    ext=rng.uniform(.146,.417)
    h=rng.uniform(.103,.516)
    base=(.067*cos(t),.067*sin(t),.476)
    bend=(ext*.54*cos(t+.28),ext*.54*sin(t+.28),.48+h*.872)
    top=(ext*cos(t+.302),ext*sin(t+.302),.48+h)
    rod(W,base,bend,.009,6,.004)
    rod(Q,bend,top,.004,6,.002)
    rod(rng.choice((S,K,O)),top,(top[0]+.053*cos(t),top[1]+.053*sin(t),top[2]+.093),.018,5,.002)
flush(0)
channel=group('PT_06 • Replacement capillary and folded notices')
pole(N,0,0,0,.103,2.721,22)
for z in (.15,.273,1.257,1.934,2.475):
    pole(B,0,0,z,.135,.081,20)
    pole(G,0,0,z+.032,.141,.023,20)
    block(D,0,.118,z+.034,.12,.31,.058)
wire(B,[(0,.022,2.512),(.362,.022,2.512),(.362,.022,2.865),(.362,.583,2.865)],.061)
gear(0,-.147,1.447,.236)
for i in range(3):
    block(U if i!=1 else E,-.058*(i%2),-.115,.51+.169*i,.197,.016,.23,.09*i)
    for j in range(3):block(Q,-.061*(i%2),-.136,.545+.169*i-.029*j,.118,.011,.012)
    disk(B,-.058*(i%2),-.13,.581+.169*i,.018,.021,8)
flush(.003)
delivery=group('KB_08 • Slat trays with empty returns')
for s in (-1,1):
    for q in (-1,1):block(W,s*.501,q*.22,.223,.071,.069,.446)
    for j in range(3):
        block(W,0,s*.252,.087+j*.134,1.112,.037,.102)
        block(O,s*.537,0,.087+j*.134,.046,.511,.103)
        for q in (-1,1):disk(B,.508*q,-.279,.087+j*.134,.015,.01,8)
block(T,0,0,.038,1.044,.431,.055)
for i in range(-1,2):
    profile(.313*i,0,.055,[(0,.121),(.304,.133),(.411,.084),(.449,.046),(.5,.046)],N)
    pole(G,.313*i,0,.542,.061,.031)
    arc(D,.313*i,.011,.493,.112,.009,0,pi,13)
textline('RETURN EMPTY',0,-.279,.223,.726,.067,'ExchangeSans',U,.004)
flush(.005)
# Keep street context separate from the three exchangeable assemblies.
street=group('RD_03 • Kettle Mile paving')
block(Q,0,-6,-.224,41,14,.31)
for j in range(6):
    pitch=.638 if j%3 else .697
    for i in range(-24,25):
        x=(i+.5*(j%2))*pitch
        block(rng.choice((K,K,K,O,P)),x,-.217-.473*j,-.066+rng.uniform(-.004,.002),pitch-.009,.465,.127)
for i in range(-22,23):
    block(S,i*.73,-2.941,-.096,.721,.196,.202)
# Broken chips accumulate by the curb instead of filling the entire walkway.
for i in range(791):
    x=rng.uniform(-10,11)
    y=-3.069-rng.expovariate(3.6)
    r=rng.uniform(.008,.047)
    pole(rng.choice((K,Q,S)),x,y,-.072,r,r*.581,5,r*.46)
for i in range(17):
    x=-10+i*1.43
    block(D,x,-3.186,-.068,.376,.217,.022)
    for j in range(7):block(K,x-.153+j*.049,-3.191,-.05,.022,.192,.024)
flush(.005)
feed=group('PT_03 • Shaded tram cable')
for i in range(3):
    wire(D,[(-16.55+33.1*k/30,-2.83-.19*i,7.52+.17*i-(1.05+.23*i)*sin(k*pi/30)) for k in range(31)],.018)
for j in (-1,1):
    x=5.19*j
    rod(D,(x,0,7.27),(x,-3.44,7.27),.05)
    rod(B,(x,0,6.03),(x,-2.84,7.27),.043)
    for i in range(3):pole(C,x,-2.83-.19*i,7.23,.053,.244)
flush(.005)
def shop(title,sign,left,right,hang,crest,canvas):
    kit=group(title)
    for sub in (door,awning):place(sub,parent=kit)
    for side in (-1,1):
        for xx in (1.437,5.169):
            place(post,side*xx,parent=kit)
            place(lantern,side*xx,-.331,1.942,parent=kit)
        for item in (window,left if side<0 else right):
            place(item,side*3.271,parent=kit)
        if (left if side<0 else right)==pump:place(accessories,side*3.271,parent=kit)
        if canvas==2 or canvas==side:place(shade,side*3.271,parent=kit)
    for piece in (main,sign):
        place(piece,0,-.922,0,parent=kit)
    place(bell,-1.436,-.244,1.375,parent=kit)
    if crest:place(dial,0,-.884,4.332,parent=kit)
    if hang:
        place(blade,5.004,-1.997,4.211,pi/2,parent=kit)
        place(address,0,-.136,-.254,parent=kit)
        place(ledger,-2.008,-.649,.006,-.163,parent=kit)
        place(channel,-5.258,-.564,0,parent=kit)
        place(pot,-4.768,-.691,-.004,parent=kit)
        place(delivery,4.237,-.603,.004,.078,parent=kit)
    for j in range(3):
        for i in (-1,0,1):
            place(upper,i*3.6,0,(j+1)*3.6,parent=kit)
            if (i!=0 and j==0 and crest) or (j==1 and i==0) or (not crest and i<0):
                place(rail,i*3.6,-.044,(j+1)*3.6,parent=kit)
        place(riser,5.129,-.396,3.6*j,parent=kit)
    marker('ORIGIN_Front',0,0,0,kit)
    return kit
a=shop('ASH 01 • Water measures',name1,goods,pump,True,True,-1)
# Clock repairs. Four tall narrow inspection cases and an elevated oriel.
clockcase=group('PT_04 • Tall pendulum bay 160')
block(W,0,.13,1.412,1.583,.341,2.819)
block(T,0,-.026,1.544,1.34,.207,2.412)
frame(G,0,-.151,1.408,1.454,2.656,.037,.038)
frame(B,0,-.176,1.389,1.359,2.517,.026,.044)
for x in (-.596,.596):pole(B,x,-.148,.28,.049,2.381)
disk(B,0,-.148,1.942,.526,.061,36)
disk(C,0,-.194,1.942,.462,.031,36)
arc(G,0,-.213,1.942,.484,.038,0,tau,36)
for i in range(12):
    angle=i*pi/6
    r,s=cos(angle),sin(angle)
    rod(T,(r*.339,-.232,1.942+s*.339),(r*.431,-.232,1.942+s*.431),.015)
for x,z in [(-.236,.151),(.22,.299)]:rod(D,(0,-.243,1.942),(x,-.243,1.942+z),.022)
disk(G,0,-.254,1.942,.057,.056,12)
for x in (-.296,.296):
    rod(G,(x,-.189,1.479),(x,-.189,.671),.012)
    pole(B,x,-.19,.617,.073,.321)
    pole(G,x,-.19,.604,.089,.032)
pole(G,0,-.214,.716,.023,.781)
disk(G,0,-.217,.713,.177,.031)
disk(B,0,-.246,.713,.118,.046)
for s in (-1,1):
    gear(.424*s,-.223,1.197,.153)
    disk(B,.466*s,-.216,2.487,.066,.036,10)
frame(G,0,-.212,.363,.998,.166,.016,.051)
block(R,0,-.229,.363,.954,.065,.127)
marker('PIVOT_pendulum',0,-.223,1.497,clockcase)
flush(.005)
repaircase=group('OC_05 • Clockmaker bench bay 160')
block(R,0,.134,1.405,1.583,.438,2.81)
block(I,0,-.135,1.669,1.42,.143,1.978)
frame(B,0,-.225,1.664,1.481,2.021,.074,.06)
block(T,0,-.157,.379,1.486,.389,.733)
for i in (-1,0,1):
    block(B,i*.422,-.232,1.689,.029,.048,1.879)
    frame(G,i*.429,-.361,.375,.384,.524,.018,.025)
    rod(G,(i*.424,-.272,2.435),(i*.424,-.272,2.046),.012)
    disk(B,i*.424,-.261,1.926,.146,.041,20)
    disk(C,i*.424,-.308,1.926,.117,.019,20)
    rod(D,(i*.424,-.33,1.926),(i*.424+.059,-.33,1.996),.013)
for j in (.827,1.566,2.329):block(G,0,-.239,j,1.396,.04,.029)
gear(-.25,-.238,1.218,.293)
gear(.217,-.238,1.34,.165)
gear(.157,-.238,1.014,.157,B)
block(W,0,-.302,.792,1.55,.21,.096)
flush(.005)
oriel=group('FC_06 • Sawtooth inspector window')
block(R,0,.071,1.78,3.59,.389,3.611)
block(W,0,-.191,1.859,2.986,.496,3.349)
for i in range(-2,3):
    x=i*.543
    block(Y if i%3==1 else I,x,-.457,1.887,.511,.133,2.633)
    frame(B,x,-.523,1.887,.532,2.627,.036,.071)
    for j in (.903,1.716,2.571,2.83):
        block(T,x,-.573,j,.512,.067,.047)
    wire(G,[(x-.239,-.569,2.023),(x,-.569,2.491),(x+.239,-.569,2.023)],.012)
    for h in (.419,3.332):disk(G,x,-.496,h,.059,.081,8)
for s in (-1,1):
    block(B,1.483*s,-.476,1.801,.132,.079,3.473)
    block(D,s*1.618,-.219,1.786,.204,.627,3.523)
    block(G,s*1.612,-.545,1.99,.071,.043,2.88)
    for z in (.133,.442,3.001,3.278):block(B,1.611*s,-.511,z,.213,.274,.114)
mould(0,-.496,.22,3.566)
mould(0,-.511,3.498,3.586)
flush(.009)
dormer=group('FC_15 • Stepped clock gable')
for k in range(5):
    w=3.694-.597*k
    block(R,0,-.244,k*.341+.161,w,.672,.353)
    block(B,0,-.277,k*.341+.331,w+.062,.794,.087)
    block(G,0,-.596,k*.341+.381,w+.096,.168,.027)
for s in (-1,1):
    for j in range(3):gear(s*(.582+.287*j),-.663,.291,.116)
gear(0,-.749,.743,.486)
pole(G,0,-.258,1.65,.049,.941,12,.006)
for x in (-1.625,1.625):
    pole(B,x,-.29,.351,.173,.359,12,.064)
    pole(G,x,-.29,.689,.069,.502,8,.005)
flush(.005)
clockbase=group('FC_01 • Maker frontage')
block(R,0,.483,1.762,10.797,.459,3.547)
for i in (-1,1):
    for x in (1.618,3.522,5.278):
        block(W,x*i,-.102,1.391,.204,.608,2.782)
        block(G,x*i,-.435,1.339,.061,.034,2.364)
        for z in (.157,.351,2.432,2.605):
            block(B,x*i,-.263,z,.288,.402,.081)
    block(D,i*3.514,-.22,3.122,3.568,.734,.679)
    for j in range(6):
        xx=i*(2.039+.584*j)
        block(B,xx,-.592,3.107,.046,.058,.606)
        if j<5:
            for h in (2.976,3.173):block(I,xx+.287,-.593,h,.471,.107,.147)
    block(B,i*3.451,-.658,3.444,3.61,.211,.068)
    for j in (1.781,5.116):
        pole(G,j*i,-.416,2.746,.063,.793)
mould(0,-.248,2.783,10.761)
mould(0,-.496,3.585,10.783)
block(R,0,-.508,3.203,5.031,.559,1.112)
frame(G,0,-.818,3.203,4.989,1.036,.065,.081)
frame(B,0,-.851,3.203,4.761,.867,.019,.041)
textline('E. Linn & Sons',0,-.889,3.341,4.216,.401,'crimsonpro')
textline('WATCHES    •    REPAIRS',0,-.898,2.964,3.31,.129,'ExchangeSans')
for s in (-1,1):
    gear(2.612*s,-.792,3.148,.293)
    block(R,s*4.152,-.667,3.139,1.837,.134,.388)
    frame(B,s*4.152,-.768,3.139,1.798,.364,.028,.058)
    textline('BELLS' if s==-1 else 'CLOCKS',s*4.152,-.81,3.139,1.392,.199,'cinzel')
flush(.006)
clockshop=group('ASH 02 • Clock repair')
for item in (door,clockbase):place(item,parent=clockshop)
for s in (-1,1):
    place(clockcase if s<0 else repaircase,s*2.588,parent=clockshop)
    place(clockcase if s>0 else repaircase,s*4.393,parent=clockshop)
    place(post,s*1.397,-.227,parent=clockshop)
    place(lantern,s*1.397,-.612,2.067,parent=clockshop)
    place(lantern,s*5.179,-.456,2.067,parent=clockshop)
    place(oriel,s*3.6,0,3.6,parent=clockshop)
    place(dormer,s*3.6,0,7.2,parent=clockshop)
for j in range(2):place(oriel,0,-.064,j*3.6+3.6,parent=clockshop)
place(dormer,0,-.064,10.8,parent=clockshop)
place(pot,3.434,-.769,parent=clockshop)
marker('ORIGIN_Front',0,0,0,clockshop)
# Low salt hall. Half-shutters, hanging scales and a roll of rough cloth.
saltbay=group('TR_07 • Salt trestle 320')
block(W,0,.24,.421,3.133,.74,.865)
block(B,0,-.145,.429,3.164,.153,.669)
for j in range(15):
    x=(j-7)*.21
    block(J if j%3==2 else O,x,-.237,.441,.194,.042,.571)
    for z in (.23,.638):disk(D,x,-.26,z,.019,.016,8)
for z in (.096,.779):block(W,0,-.247,z,3.191,.057,.088)
block(S,0,-.019,.887,3.24,.783,.092)
for j in range(3):
    x=(j-1)*.97
    block(W,x,-.113,1.03,.941,.497,.212)
    block(O,x,-.142,1.149,.849,.413,.079)
    for k in range(45):
        pos=x+rng.uniform(-.348,.348)
        h=.123+.111*(1-abs(x-pos)/.348)+rng.uniform(-.073,.055)
        pole(rng.choice((U,C,E)),pos,rng.uniform(-.27,-.011),1.156,.093,h,6,.024)
    block(T,x,-.368,1.048,.391,.052,.156)
    textline(('FLAKE','ROCK','FINE')[j],x,-.402,1.051,.297,.087,'ExchangeSans')
rod(B,(-1.332,.181,2.131),(1.332,.181,2.131),.036)
for j in (-1,0,1):
    x=j*.967
    for s in (-1,1):rod(D,(x+s*.254,.113,1.616),(x,.186,2.144),.013)
    pole(G,x,.109,1.527,.167,.086,20,.294)
    pole(C,x,.109,1.614,.292,.021,20)
flush(.005)
shutter=group('FC_03 • Recessed sale shutter')
block(J,0,.896,1.721,3.598,.591,3.515)
for i in range(24):
    block(W if i%3==0 else Q,(i-11.5)*.144,.219,1.314,.129,.141,2.615)
for z in (.231,.421,2.076,2.377):block(B,0,.104,z,3.467,.121,.094)
for s in (-1,1):
    block(O,s*1.691,.075,1.248,.206,.516,2.496)
    block(T,s*1.677,-.197,1.318,.066,.097,1.967)
    for z in (.184,2.359):block(K,s*1.697,.033,z,.297,.637,.143)
    disk(G,.161*s,.052,1.358,.089,.156)
    arc(B,.162*s,-.127,1.256,.103,.019,0,tau,15)
flush(.008)
cloth=group('FC_08 • Segmented salt sail')
for i in range(14):
    x=(i-6.5)*.254
    col=N if i%5==1 else U
    pts0=[]
    for j in range(9):
        t=j/8;z=2.992-.421*t-.121*sin(t*pi)
        pts0.extend([(x-.126,-.105-1.307*t,z),(x+.126,-.105-1.307*t,z)])
    put(col,pts0,[(j*2,j*2+2,j*2+3,j*2+1) for j in range(8)])
    block(col,x,-1.408,2.449,.248,.031,.239)
    block(T,x,-1.424,2.377,.248,.017,.046)
rod(B,(-1.814,-1.36,2.523),(1.814,-1.36,2.523),.037)
for s in (-1,1):rod(D,(1.608*s,-.221,2.06),(1.608*s,-1.377,2.466),.031)
flush(.003)
roof=group('FC_14 • Racked salt screens')
block(J,0,.537,3.646,10.795,1.361,2.812)
for i in range(-7,8):
    x=.689*i
    block(W,x,-.167,4.36,.629,.206,1.689)
    for j in range(9):
        block(V if i%4==1 else N,x,-.319,3.731+.154*j,.602,.247,.088)
    block(B,x-.321,-.371,4.366,.056,.129,1.714)
for z in (2.938,3.542,5.222):
    mould(0,-.309,z,10.81)
block(T,0,-.387,3.222,10.69,.374,.711)
block(U,0,-.594,3.237,10.59,.078,.583)
textline('THE  SALT  HALL',0,-.653,3.232,5.944,.412,'ExchangeSans',T)
for x,word in ((-4.103,'No. 830'),(4.103,'TRADERS')):
    block(R,x,-.634,3.237,1.804,.061,.53)
    textline(word,x,-.684,3.232,1.506,.239,'ExchangeSans',E)
for x in (-3.46,0,3.46):
    block(W,x,.869,5.692,2.988,1.163,.828)
    for i in range(6):block(B,x,.217,5.382+i*.126,3.071,.092,.037)
    block(N,x,.821,6.169,3.214,1.679,.101)
for x in (-4.762,-4.414,3.316):
    pole(B,x,1.233,5.293,.153,1.759)
    pole(N,x,1.233,6.865,.164,.481,18,.27)
    pole(D,x,1.233,7.343,.317,.079)
flush(.009)
salt=group('ASH 03 • Salt exchange')
for i in (-1,0,1):
    place(shutter,3.6*i,parent=salt)
    if i!=0:
        place(saltbay,3.6*i,parent=salt)
        place(cloth,3.6*i,parent=salt)
        place(lantern,1.768*i,-.233,1.91,parent=salt)
    else:
        place(pot,-1.184,-.54,parent=salt)
place(roof,parent=salt)
place(riser,-5.151,-.326,parent=salt)
# The salt hall issues dry rations in sealed pots.
marker('ORIGIN_Front',0,0,0,salt)
bins=group('ST_17 • Sealed dry measure')
profile(0,0,0,[(0,.201),(.123,.232),(.401,.221),(.465,.195),(.531,.19)],J)
for z in (.061,.263,.397):pole(B,0,0,z,.236,.033)
pole(U,0,0,.448,.238,.086,17,.209)
pole(B,0,0,.527,.217,.014)
pole(T,0,0,.537,.202,.018)
disk(R,0,-.212,.189,.061,.042,10)
textline('SALT',0,-.267,.19,.112,.037,'ExchangeSans',U,.002)
flush(.003)
for x,y in ((2.474,-.643),(3.519,-.689),(4.534,-.631),(4.998,-.854)):place(bins,x,y,0,.02,parent=salt)
# Adjacent party walls close the narrow gaps between the timber faces.
back=group('FC_01 • Infill and distant sawtooth')
block(W,0,1.12,6.909,10.799,1.003,13.829)
for x in (-5.313,5.313):block(T,x,.197,1.409,.171,.487,2.841)
block(W,-10.8,.961,4.733,10.819,1.15,1.176)
for s in (-1,1):
    x=16.752*s
    block(Q,x,.683,6.12,1.103,2.361,12.329)
    block(B,x,-.562,5.849,.487,.363,11.701)
    for z in (.141,1.575,2.732,4.01,6.643,8.171,10.034,11.44):block(G,x,-.616,z,.824,.374,.239)
    rod(D,(x,-.563,7.291),(x,-3.621,7.291),.067)
    rod(B,(x,-.841,5.391),(x,-2.661,7.291),.071)
    for j in range(3):
        pole(C,x,-2.83-.19*j,7.229,.071,.709)
    block(D,16.413*s,-3.061,7.67,.844,.891,.769)
for x in (-13.64,-8.982,6.725,13.885):
    h=10.842+.23*x
    block(K,x,6.91,h*.5,5.616,6.131,h)
    for j in range(6):block(Q,x+((j-2.5)*.879),3.721,h-.85,.416,.286,1.386)
    block(D,x,3.772,h+.029,5.664,.432,.161)
    block(T,x+.634,5.11,h+.746,2.968,2.718,1.667)
    for k in range(-5,6):block(N,x+.634+k*.247,3.727,h+.787,.126,.126,1.456)
    for z in (.068,1.403,1.627):block(B,x+.634,3.751,h+z,3.073,.183,.093)
    block(B,x+.634,5.044,h+1.621,3.184,2.988,.139)
    for j in range(4):
        q=x-1.83+j*.339
        pole(B,q,4.36,h,.131,1.196+j*.388)
        pole(D,q,4.36,h+1.196+j*.388,.163,.094)
        pole(N,q,4.36,h+.954+j*.388,.149,.061)
flush(.009)
place(a);place(clockshop,10.8,.041);place(salt,-10.8,.094)
place(back)
place(street);place(feed)
# A cast shadow from an overhead service gantry, outside the camera frustum.
screen=group('AS_02 • Opposite meter bridge shadow')
for x0 in (-10,-9.475):
    block(D,x0,-5.688,6.377,.241,.341,12.94)
for h in (5.9,6.373):
    block(Q,-9.844,-5.677,h,8.22,.271,.169)
for i in range(9):
    xx=-13.994+i*.896
    rod(D,(xx,-5.678,5.861),(xx+.863,-5.678,6.398),.06)
flush(0)
shadow=place(screen)
shadow.visible_camera=False
def point(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(title,kind,loc,power,tint,size=1,aim=(0,0,0)):
    data=bpy.data.lights.new(title,kind);data.energy=power;data.color=tint
    ob=bpy.data.objects.new(title,data);ob.location=loc
    scene.collection.objects.link(ob)
    if kind=='AREA':data.shape='DISK';data.size=size
    if kind=='SUN':data.angle=radians(5.8)
    if kind=='POINT':data.shadow_soft_size=size
    point(ob,aim)
    return ob
world=scene.world=bpy.data.worlds.new('Salt sky');world.use_nodes=True
bg=world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.37,.56,1,1);bg.inputs[1].default_value=.55
lamp('Alley sun','SUN',(-7,-6,8),8.51,(1,.801,.583))
lamp('Opposite pale court','AREA',(3,-7,4),318,(1,.794,.69),6,(0,-.3,2.1))
for x in (-5.169,-1.437,1.437,5.169):
    lamp('Window flame','POINT',(x,-.903,1.824),19,(1,.557,.213),.203)
for x in (-3.271,3.271):
    lamp('Window bounce','AREA',(x,-.604,2.388),43,(1,.632,.346),1.97,(x,0,1.056))
camera=bpy.data.cameras.new('Kettle Mile lens')
scene.camera=ob=bpy.data.objects.new('Ash Stairs • front three-quarter',camera)
scene.collection.objects.link(ob)
ob.location=(-5.21,-10.806,1.662)
point(ob,(.12,-.342,2.613))
camera.lens=31.4
camera.clip_end=80
camera.clip_start=.029
wide=bpy.data.cameras.new('Street survey')
rowcam=bpy.data.objects.new('Ash Stairs • three tenancies',wide)
scene.collection.objects.link(rowcam)
rowcam.location=(-.662,-28.14,3.695)
point(rowcam,(0,-.144,4.755))
wide.lens=30.02
scene['kit_units']='metres, +X along curb, +Y inward, +Z upright'
scene['city_reference']='Kettle Mile / Ash Stairs; mock tenancies for art direction'
scene['catalogue']='Art/CityKits.csv'
# Validate the kit library independently from the number of linked occurrences.
geo=[x for x in bpy.data.meshes if x.users]
used_maps=[im for im in bpy.data.images if im.source=='FILE']
assert len(used_maps)==21
assert all(g.uv_layers.active and len(g.uv_layers.active.data)==len(g.loops) for g in geo)
assert all(f.area>.00000001 for g in geo for f in g.polygons)
print('ASH_STUDY',len(lib),'collections',len(geo),'meshes',sum(len(g.loop_triangles) for g in geo),
      'base triangles',len(used_maps),'maps',min(min(i.size) for i in used_maps),'minimum axis',flush=True)

def exchange():
    """Bake the pressure instrument only. Pivot on the display shelf at 84 cm."""
    import bmesh, struct, json
    dest=art/'ST_10_Pump.glb'
    source=[ob for ob in pump.objects if ob.type=='MESH'][0]
    # Keep the rate card editable in the look study. Only the apparatus crosses.
    scene.collection.objects.link(source)
    bpy.context.view_layer.update()
    mesh=bpy.data.meshes.new_from_object(source.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    scene.collection.objects.unlink(source)
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free()
    for vert in mesh.vertices:vert.co.z-=.84
    mesh.update()
    item=bpy.data.objects.new('ST_10_Pump',mesh)
    scene.collection.objects.link(item)
    item['slot']='STOCK_Center'
    item['base_m']=0.84
    item['kit']='ST_10'
    item['facing']='Local -Y in Blender and +Z in glTF'
    # A few bevel faces collapse to lines in the transferred UV layer.
    # Reproject these triangles only before exporting tangent frames.
    count=0
    uv=mesh.uv_layers.active.data
    for p in mesh.polygons:
        a,b,c=[uv[i].uv for i in p.loop_indices]
        if abs((b-a).cross(c-a))>1e-10:continue
        count+=1
        j=max(range(3),key=lambda i:abs(p.normal[i]))
        scale=mesh.materials[p.material_index]['uv_m']
        for i in p.loop_indices:
            point=mesh.vertices[mesh.loops[i].vertex_index].co
            uv[i].uv=(point[(j+1)%3]/scale,point[(j+2)%3]/scale)
    for i,material in enumerate(mesh.materials):
        surrogate=bpy.data.materials.new('ST10_'+material.name.split(' • ')[-1].replace(' ','_'))
        surrogate.diffuse_color=material.diffuse_color
        bsdf=material.node_tree.nodes.get('Principled BSDF')
        surrogate.metallic=bsdf.inputs['Metallic'].default_value
        surrogate.roughness=.38 if surrogate.metallic>.25 else .52
        surrogate.use_nodes=True
        tint=surrogate.node_tree.nodes.get('Principled BSDF')
        tint.inputs['Base Color'].default_value=tuple(material.diffuse_color)
        tint.inputs['Metallic'].default_value=surrogate.metallic
        tint.inputs['Roughness'].default_value=surrogate.roughness
        surrogate['blender_material']=material.name
        surrogate['uv_m']=material['uv_m']
        linked=[Path(bpy.path.abspath(n.image.filepath)).name for n in material.node_tree.nodes if n.type=='TEX_IMAGE']
        surrogate['map_source']=next(name.split('_diff_2k')[0] for name in linked if '_diff_2k' in name)
        mesh.materials[i]=surrogate
    bpy.ops.object.select_all(action='DESELECT')
    item.select_set(True)
    bpy.context.view_layer.objects.active=item
    bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',use_selection=True,
        export_materials='EXPORT',export_texcoords=True,export_normals=True,
        export_tangents=True,export_extras=True,export_animations=False,export_yup=True)
    bpy.data.objects.remove(item,do_unlink=True)
    bpy.data.meshes.remove(mesh)
    raw=dest.read_bytes()
    assert len(raw)<10_000_000 and raw[:4]==b'glTF'
    length=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+length])
    assert len(doc['meshes'])==1 and not doc.get('images')
    chunks=doc['meshes'][0]['primitives']
    tri=0
    for chunk in chunks:
        assert set(chunk['attributes'])>={'POSITION','TEXCOORD_0','NORMAL','TANGENT'}
        tri+=doc['accessors'][chunk['indices']]['count']//3
        assert doc['materials'][chunk['material']]['name'].startswith('ST10_')
    assert any(m['pbrMetallicRoughness'].get('metallicFactor',1)>.5 for m in doc['materials'])
    print('EXCHANGE',len(raw),'bytes',tri,'triangles',len(chunks),'slots',count,'projected bevels',flush=True)

if '--exchange' in sys.argv:
    exchange()
    raise SystemExit(0)
elif not draft:
    bpy.ops.wm.save_as_mainfile(filepath=str(art/'AshStairs.blend'),compress=True,relative_remap=True)
    exchange()
bpy.ops.render.render(write_still=True)
scene.camera=rowcam
shadow.hide_render=True
scene.render.resolution_x=2688
scene.render.resolution_y=1024
scene.render.filepath=str(root/'Previews'/('AshStairsRowDraft.jpg' if draft else 'AshStairsRow.jpg'))
bpy.ops.render.render(write_still=True)

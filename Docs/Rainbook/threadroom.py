"""Interpreting page 551 in Cycles. See Aether.md for the painting and influences.
From the repository root: blender -b -t 4 --factory-startup -P Docs/Rainbook/threadroom.py
    -- room,lives,pour,canary 2160 56 publish optix
Drop optix for CPU. Use proof instead of publish for local proofs.
"""
from pathlib import Path
from math import exp, sqrt, radians, atan2, asin, tan
from mathutils import Matrix
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import (b, sc, V, pi, tau, sin, cos, random, mesh, slab, block, solid,
                      tube, lathe, light, material, bronze, brass, edge, iron, silver,
                      matt, black, ink, red, copper, green, bone, wood, wood2, here,
                      W, samples, assets, publish, args, D)

assert b.app.background, 'Use --background --factory-startup in a fresh process.'
b.ops.object.select_all(action='SELECT')
b.ops.object.delete(use_global=False)
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=.1
sc.render.use_persistent_data=True
sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.07,.11,.16,1)
sc.cycles.max_bounces=10
sc.cycles.diffuse_bounces=4
sc.cycles.transmission_bounces=8
sc.cycles.volume_bounces=1
sc.cycles.sample_clamp_indirect=14
if 'optix' in args:
    prefs=b.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use=dev.type=='OPTIX'
    assert any(d.use for d in prefs.devices), 'No OptiX device available. Omit optix to use CPU.'
    sc.cycles.device='GPU'
if publish:
    D=here/'threads'
    D.mkdir(exist_ok=True)
random.seed(551)
flat='plain' in args


def bind(name):
    coll=b.data.collections.new(name)
    sc.collection.children.link(coll)
    for o in list(sc.collection.objects):
        sc.collection.objects.unlink(o)
        coll.objects.link(o)
    return coll


def cyl(x,y,z,r,h,m,bv=.004,n=32):
    o=solid([(r*cos(j*tau/n),r*sin(j*tau/n)) for j in range(n)],0,h,m,min(.42*h,r*.36,bv))
    o.location=x,y,z
    return o


def axle(a,d,r,m,bv=.004,n=24):
    v=V(d)-V(a)
    o=cyl(*((V(a)+V(d))*.5),r,v.length,m,bv,n)
    o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    return o


def ellipse(p,r,m,rot=(0,0,0),n=32,squash=0):
    vv=[]
    f=[]
    for i in range(n//2+1):
        t=pi*i/(n//2)-pi/2
        rad=max(.001,cos(t))*(1-squash*sin(t))
        for j in range(n):
            vv.append((r[0]*rad*cos(tau*j/n),r[1]*rad*sin(tau*j/n),r[2]*sin(t)))
            if i:
                a=(i-1)*n+j
                c=(i-1)*n+(j+1)%n
                f.append((a,c,c+n,a+n))
    o=mesh(m.name,vv,f,m,0,True)
    o.location=p
    o.rotation_euler=rot
    return o


def leg(x,y,z,w,h,d,dx,dy,m,dw=0,bv=.028):
    v=[(i*(w+dw*k)/2+dx*k,j*(h+dw*k)/2+dy*k,k*d) for k in (0,1)
       for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
    o=mesh(m.name,v,f,m,bv)
    o.location=x,y,z
    return o


def lightmat(name,col,power,scatter=False):
    m=b.data.materials.new(name)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    em=nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value=(*col,1)
    em.inputs[1].default_value=power
    m.node_tree.links.new(em.outputs[0],nodes.get('Material Output').inputs[0])
    if not scatter:
        m.cycles.emission_sampling='NONE'
    return m


def crust(name,col,under,scale,rough=.81):
    m=material(name,col,0,rough,.025,(1.1,1,.6),scale*2,.57)
    mp=next(nd for nd in m.node_tree.nodes if nd.type=='VECT_MATH')
    if name in ('Salt bloom through limewash','Water line'):
        m.node_tree.links.new(m.node_tree.nodes.new('ShaderNodeNewGeometry').outputs['Position'],mp.inputs[0])
    if flat:
        return m
    nodes=m.node_tree.nodes
    con=m.node_tree.links.new
    surf=nodes.get("Principled BSDF")
    org=surf.inputs['Base Color'].links[0].from_socket
    bnorm=surf.inputs['Normal'].links[0].from_socket
    p=nodes.new('ShaderNodeNewGeometry').outputs['Position']
    n=nodes.new('ShaderNodeTexNoise')
    con(p,n.inputs[0])
    for k,v in [('Scale',scale),('Detail',9),('Roughness',.68),('Distortion',.38)]:
        n.inputs[k].default_value=v
    tone=nodes.new('ShaderNodeValToRGB')
    r=tone.color_ramp
    r.elements[0].position=.56
    r.elements[0].color=(0,0,0,1)
    r.elements[1].position=.611
    r.elements[1].color=(1,1,1,1)
    con(n.outputs[0],tone.inputs[0])
    mix=nodes.new('ShaderNodeMixRGB')
    con(tone.outputs[0],mix.inputs[0])
    con(org,mix.inputs[1])
    mix.inputs[2].default_value=(*under,1)
    con(mix.outputs[0],surf.inputs['Base Color'])
    b1=nodes.new("ShaderNodeBump")
    b1.inputs['Strength'].default_value=.74
    b1.inputs['Distance'].default_value=.063
    b1.invert=True
    con(tone.outputs[0],b1.inputs['Height'])
    con(bnorm,b1.inputs['Normal'])
    con(b1.outputs['Normal'],surf.inputs['Normal'])
    return m


lime=crust("Salt bloom through limewash",(.217,.195,.124),(.096,.093,.062),.205)
tide=crust("Water line",(.041,.087,.072),(.212,.18,.11),.28)
frame=crust("Scuffed sill",(.041,.047,.037),(.152,.105,.064),1.2,.53)
stone=[crust("Fired clay",(.215+.024*i,.169+.02*i,.113+.014*i),(.124,.093,.069),1.1,.56)
       for i in range(5)]
gesso=crust("Jointing",(.075,.059,.042),(.028,.021,.018),1.1)
oak=material("Oak upright",(.154,.061,.023),.03,.44,.016,(3.6,3.6,.19),3,.86)
oak2=material("Oak face",(.102,.037,.017),.03,.52,.016,(3.6,3.6,.19),3,.92)
heart=material("Stained inset",(.063,.03,.019),.03,.47,.01,(4,5,.2),3,.84)
reed=material("Rush",(.443,.242,.101),.025,.63,.016,(1,11,2),3,.60)
ivory=material("Vellum",(.73,.54,.31),.04,.65,.012,(.8,2,3),4,.23)
strand=lightmat("Aether • cinnabar",(.92,.053,.012),4.6)
spark=lightmat("Aether • throbbing gold",(.95,.32,.035),8.0)
sky=lightmat("Sun on the harbour wall",(1,.83,.541),2.35)


def liquid(name,ior,col):
    m=b.data.materials.new(name)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    node=nodes.get('Principled BSDF')
    node.inputs['Transmission Weight'].default_value=1
    node.inputs['Base Color'].default_value=(*col,1)
    node.inputs['Roughness'].default_value=.075
    node.inputs['IOR'].default_value=ior
    return m


glass=liquid("Thick hotel glass",1.512,(.82,.976,.977))
water=liquid("Drinking water",1.333,(.96,.99,1))


def stage():
    # An old lime wall with a painted tide line. The mass of the upper wall
    # ends in a real aperture so the bars cut a shadow across the chair.
    slab(-6,-7,-.175,42,28,.20,gesso)
    for i in range(-8,6):
        for j in range(-9,2):
            slab(2.55*i,2.55*j,-.055,2.519,2.519,.112,random.choice(stone),
                 .025,random.uniform(-.005,.005))
    slab(-6,5.2,16.5,40,.5,18,lime)
    slab(-6,5.2,3.75,40,.5,7.5,tide)
    for h,w,d in [(.38,.83,.66),(.91,.72,.4),(1.16,.66,.13),(7.4,.61,.46),(7.68,.73,.11)]:
        slab(-6,5.05,h,40,w,d,frame,.035)
        slab(13.03,-7.5,h,w,25,d,frame,.035)
    slab(13.23,-30,12.4,.5,20.2,24.9,lime)
    slab(13.23,-7.5,3.75,.5,25,7.5,tide)
    slab(13.23,-7.5,8.61,.5,25,2.22,lime)
    slab(13.23,.24,15.65,.5,9.52,11.9,lime)
    slab(13.23,-16.84,15.65,.5,6.32,11.9,lime)
    slab(13.23,-7.5,23.52,.5,25,4.04,lime)
    slab(-6,-7.5,25.63,40,25,.4,tide)
    for y in (-13.59,-4.63):
        slab(13.0,y,15.6,1.48,.36,12.18,frame,.044)
    for h in (9.74,21.42):
        slab(13.0,-9.11,h,1.51,9.5,.36,frame,.045)
    slab(12.51,-9.11,9.53,1.84,10.3,.38,stone[1],.075)
    for y in (-12.99,-9.1,-5.22):
        slab(13.03,y,15.55,.29,.21,11.6,frame,.026)
    for z in (13.6,17.57):
        slab(13.03,-9.1,z,.29,8.98,.22,frame,.021)
    slab(13.76,-9.1,15.55,.05,10.1,11.86,sky,0).visible_shadow=False
    for x in (-18.1,10.9):
        for z in (.6,7.3,7.76,22):
            axle((x,4.4,z),(x,4.86,z),.19,iron)
            cyl(x,4.33,z,.224,.172,brass)
        cyl(x,4.33,12.5,.164,25,copper)
        cyl(x,4.33,5,.265,1.27,bronze)
    bind("01 • East wall and service pipes")


def cupboard(x,s):
    for a in (-1,1):
        for q in (.31,4.05):
            leg(x+2.75*a,q,.01,.42,.44,1.85,-.12*a,.01,oak,.22,.048)
            slab(x+2.735*a,q,.19,.48,.51,.19,bronze,.026)
            slab(x+2.635*a,q,8.82,.63,.59,15.34,oak,.048)
        slab(x+2.73*a,2.18,8.97,.31,3.27,15.02,heart,.017)
        for z in (1.55,8.1,16.04):
            slab(x+2.79*a,2.18,z,.34,3.39,.55,oak2,.03)
        for y in (.77,3.61):
            slab(x+2.857*a,y,8.83,.17,.19,14.64,oak2,.03)
    slab(x,4.24,8.75,5.32,.26,15.16,heart)
    for z in (1.36,16.23):
        slab(x,2.1,z,5.65,4.06,.46,wood2,.046)
    for z,w,d in [(1.24,5.97,.13),(16.47,6.07,.18),(16.68,6.19,.3),(16.93,6.37,.24)]:
        slab(x,2.1,z,w,4.55+w-6,d,wood2 if w>6.1 else wood,.037)
    for z in (6.24,12.39):
        slab(x,2.12,z,5.27,3.95,.17,wood2,.023)
        slab(x,.155,z,5.2,.09,.13,bronze,.012)
    bind("02 • Cabinet "+str(x))
    # Flush door. Hinge axis on the outer stile, facing its own clear space.
    for a in (-1,1):
        slab(x+a*2.046,-.088,8.78,.48,.41,14.37,oak2,.031)
        slab(x+a*1.755,-.233,8.78,.146,.15,13.46,oak,.026)
        slab(x+a*1.609,-.161,8.78,.19,.16,13.21,wood,.02)
    for z in (1.988,15.535):
        slab(x,-.084,z,3.62,.36,.767,wood2,.03)
    for z in (2.427,15.093):
        slab(x,-.238,z,3.5,.154,.15,oak,.027)
    slab(x,-.072,8.75,3.16,.223,7.76,oak2,.022)
    for z in (3.696,13.8):
        for a in (-1,1):
            slab(x+a*1.33,-.073,z,.45,.22,2.41,oak2,.018)
            slab(x,-.073,z+a*.907,2.26,.223,.52,oak2,.018)
            slab(x,-.219,z+a*.664,2.31,.11,.096,wood,.017)
        for i in (-1,0,1):
            slat=slab(x,-.15,z+i*.395,2.225,.39,.147,wood2,.02)
            slat.rotation_euler.x=radians(30)
    for z in (2.96,8.777,14.722):
        cyl(x+s*2.32,-.279,z,.089,.758,bronze,.013)
        for a in (-1,1):
            cyl(x+s*2.32,-.279,z+a*.307,.11,.107,brass,.008)
    k=x-s*2.03
    ellipse((k,-.313,8.56),(.216,.081,.67),bronze)
    ellipse((k,-.359,8.56),(.173,.061,.56),brass)
    axle((k,-.365,8.628),(k,-.49,8.628),.093,black)
    leg(k,-.439,8.361,.147,.032,.268,0,0,black,-.02)
    for z in (8.129,9.016):
        axle((k,-.367,z),(k,-.437,z),.037,edge)
    for z in (2.,15.565):
        for q in (-1,1):
            axle((x+q*2.037,-.346,z),(x+q*2.037,-.265,z),.078,bronze)
    return bind("03 • Hinged door "+str(x))

def furniture():
    # The stretchers leave cane and feet clear. The chair faces across the room.
    for s in (-1,1):
        leg(-1.874,1.842*s,.013,.268,.269,4.434,.081,0,oak,.049)
        leg(1.874,1.842*s,.013,.306,.303,4.441,-.064,0,oak,.036)
        leg(1.81,1.842*s,4.424,.344,.34,5.33,.545,0,oak2,-.038)
        slab(0,1.842*s,4.09,3.42,.21,.573,wood2,.037)
        slab(0,1.842*s,1.65,3.54,.181,.246,wood,.022)
        slab(1.805*s,0,4.09,.21,3.4,.573,wood,.037)
        slab(1.85*s,0,1.77,.181,3.42,.245,wood2,.023)
        for z in (4,7.155,9.17):
            x=(z-4.4)*.104+1.82
            axle((x,s*1.93,z),(x,s*2.027,z),.067,brass)
    for z,h in [(7.18,.46),(9.09,1.055)]:
        leg(1.8+(z-.5*h-4.4)*.104,0,z-.5*h,.257,3.42,h,.104*h,0,oak2,0,.053)
    slab(0,0,4.42,4.028,4.0,.212,wood2,.084)
    for i in range(32):
        slab(0,(i-15.5)*.111,4.55,3.62,.11,.099,reed,.043)
    seats=bind("04 • Bess’s chair")
    tm=Matrix.Translation((1.29,-10.26,0)) @ Matrix.Rotation(radians(-66),4,"Z")
    for o in seats.objects:
        o.matrix_world=tm @ o.matrix_basis
    # Minister’s writing table
    for x in (6.4,12.25):
        for y in (-14.8,-10.1):
            leg(x,y,.008,.34,.33,6.9,0,0,oak,.174,.037)
            slab(x,y,.33,.359,.36,.28,bronze,.023)
            slab(x,y,5.76,.559,.554,.232,wood,.026)
    slab(9.32,-12.43,6.5,6.2,5.09,1.01,wood,.058)
    slab(9.32,-12.43,7.117,6.76,5.518,.31,wood2,.085)
    slab(9.32,-12.43,6.872,6.52,5.23,.19,heart,.028)
    slab(6.2,-12.43,6.363,.13,4.19,.544,wood2,.021)
    for y in (-13.942,-10.92):
        axle((6.,y,6.39),(6.176,y,6.39),.09,brass)
        ellipse((6.014,y,6.39),(.086,.124,.128),bronze)
    bind("05 • The minister’s table")
    block(9.42,-13.446,7.352,3.526,2.139,.146,.08,green,.013)
    block(9.421,-13.44,7.462,3.427,2.053,.075,.044,ivory,.008)
    for i in range(12):
        y=-12.615-i*.143
        for j in range(2):
            slab(8.55+j*1.72,y,7.504,1.305,.009,.006,bronze,0)
    axle((8.061,-14.673,7.348),(11.207,-13.071,7.587),.052,iron)
    axle((7.91,-14.75,7.34),(8.063,-14.671,7.348),.037,edge)
    bind("06 • Testimony")
    # Hotel silver with a wide rim. The glass has its own water level.
    x,y,z=8.962,-11.12,7.27
    lathe(x,y,z,[(.001,.08),(.526,.013),(.64,.036),(.634,.121),(.48,.194),
                 (.52,.267),(.646,.359),(.694,.58),(.697,.94),(.64,1.311),
                 (.44,1.72),(.416,1.92),(.464,2.133),(.535,2.289),(.515,2.31),
                 (.451,2.222),(.406,2.097),(.371,1.955),(.426,1.72),(.585,1.3),
                 (.655,.96),(.65,.61),(.584,.42),(.511,.31),(.001,.26)],silver)
    for h,r in ((.107,.641),(.363,.651),(1.26,.667),(1.342,.633),(1.902,.432),(2.273,.526)):
        cyl(x,y,z+h,r,.031,brass,.006,80) if h<1.8 else tube(
            [(x+r*cos(i*tau/64),y+r*sin(i*tau/64),z+h) for i in range(64)],
            .024,brass,False,True)
    tube([(x+.452,y,z+1.86),(x+1.009,y,z+2),(x+1.158,y,z+1.58),
          (x+.944,y,z+1.003),(x+.645,y,z+.747)],.086,brass,True)
    for s in (-1,1):
        ellipse((x+.679,y,z+.92+s*.154),(.068,.123,.187),bronze)
    bind("06 • Water jug")
    x,y=7.128,-10.71
    lathe(x,y,z,[(.001,.007),(.304,.008),(.339,.12),(.38,.939),(.399,1.062),
                 (.402,1.082),(.381,1.09),(.363,1.061),(.31,.191),(.001,.166)],glass)
    for h,r in ((.04,.319),(.167,.35),(.879,.391),(.942,.401)):
        tube([(x+r*cos(i*tau/64),y+r*sin(i*tau/64),z+h) for i in range(64)],
             .018,brass,False,True)
    bind("06 • Breakfast glass")
    lathe(x,y,z,[(.001,.166),(.309,.192),(.346,.725),(.34,.733),(.29,.718),(.001,.718)],water)
    pts=[]
    for j in range(45):
        v=j/44
        pts.append((x+.203*(1-v)**1.84+.007*cos(v*7),y+.015*sin(13*v),
                    10.345-2.4*v))
    tube(pts,.069,water,True)
    for j in range(32):
        v=random.random()
        th=random.uniform(0,tau)
        r=random.uniform(.061,.231)
        a=random.uniform(.009,.033)
        ellipse((x+r*cos(th),y+r*sin(th),z+.724+.22*v*v),(a,a,1.38*a),water,n=14)
    for r in (.124,.217,.307):
        tube([(x+r*cos(i*tau/70),y+r*sin(i*tau/70),z+.718+.024*sin(3*i*tau/70))
              for i in range(70)],.014,water,False,True)
    bind("06 • Pour")
    for key in ('05 • The minister’s table','06 • Testimony','06 • Breakfast glass','06 • Water jug','06 • Pour'):
        for obj in sc.collection.children[key].objects:
            obj.location.y-=3.56


def aether():
    p=(.482,-12.679,7.249)
    for i in range(2):
        k=(-8+2.03,-.49,8.628) if not i else (-1-2.03,-.49,8.628)
        d=V(p)-V(k)
        def pos(t):
            h=V(k)+d*t
            h.z+=(-.482+.286*i)*sin(t*pi)+.039*sin(t*tau*2)*sin(t*pi)
            h.x+=(-.22+.33*i)*sin(t*pi)
            return h
        tube([pos(j/200.) for j in range(201)],.023,strand)
        for j in range(7):
            t=.018+i*.136+.11*j
            tube([pos(t),pos(t+.0045)],.027,spark)
    bind("09 • The threads of life")


def camera(eye,look,width):
    c=b.data.cameras.new("Test")
    c.lens=36*(V(eye)-V(look)).length/width
    c.clip_start=.03
    obj=b.data.objects.new("Test",c)
    sc.collection.objects.link(obj)
    obj.location=eye
    obj.rotation_euler=(V(look)-V(eye)).to_track_quat('-Z','Y').to_euler()
    sc.camera=obj
    return obj


def rig():
    light((34,-21.2,30.5),196000,(1,.751,.418),.56,.545,(-5,0,4.275))
    light((12.22,-9.1,15.31),2250,(.62,.78,1),7.88,10.86,(-5,0,5.75))
    light((-9,-16,11),971,(.94,.768,.602),11,9,(-4,0,8))
    light((8.2,-11.97,10.012),112,(1,.85,.624),.53,2.25,(7.13,-14.27,8.53))
    light((5.76,-15.91,11.22),47,(.67,.91,1),1.01,.84,(7.13,-14.27,7.53))
    light((-16,-2,19),546,(.516,.62,.71),7,7,(5,-9,7))
    if 'noair' not in args:
        dust=b.data.materials.new("Atmosphere")
        dust.use_nodes=True
        nodes=dust.node_tree.nodes
        nodes.remove(nodes.get('Principled BSDF'))
        vol=nodes.new('ShaderNodeVolumeScatter')
        vol.inputs['Color'].default_value=(.94,.86,.715,1)
        vol.inputs['Density'].default_value=.0024
        vol.inputs['Anisotropy'].default_value=.38
        dust.node_tree.links.new(vol.outputs[0],nodes.get('Material Output').inputs['Volume'])
        slab(-3.5,-8,12.5,33,25,25,dust,0)
    bind("07 • Light through bars")



def bird(x,sign,singing):
    # Tangent to both feet of the scaled Net Wharf study. The glTF importer
    # honours the scene's unit scale. Check the actual span before placement.
    name='Canary' if singing else 'Sparrow'
    source=here.parents[1]/'Saved'/'Rainproof'/'abyss'/'display'/(name+'.glb')
    b.ops.import_scene.gltf(filepath=str(source),merge_vertices=False)
    ob=next(o for o in b.context.selected_objects if o.type=='MESH')
    b.context.view_layer.update()
    width=1.22 if singing else 1.39
    scale=width/ob.dimensions.x
    assert abs(scale-1)<.001 or abs(scale-10)<.01
    ob.scale*=scale
    ob.name=name
    xx,zz=(.205,.099) if singing else (.257,.058)
    ob.location=(x+(.062-xx)*sign,2.19,8.52-zz)
    group=b.data.collections.new('10 • '+name)
    sc.collection.children.link(group)
    for old in list(ob.users_collection):
        old.objects.unlink(ob)
    group.objects.link(ob)
    m=ob.active_material
    m.name=name+' • pennaceous feathers'
    shader=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Sheen Weight'].default_value=.09
    shader.inputs['Sheen Roughness'].default_value=.72


def cage(x,side):
    y=2.19
    for h,w,d,m in [(6.389,1.418,.088,bronze),(6.485,1.607,.125,brass),
                    (6.669,1.537,.318,green),(6.839,1.55,.067,brass),
                    (6.881,1.485,.03,reed)]:
        cyl(x,y,h,w,d,m,.029,96)
    for z,r,h,m in [(6.937,1.53,.053,edge),(7.292,1.514,.048,brass),
                    (9.858,1.515,.051,brass),(9.966,1.51,.071,bronze),
                    (10.607,1.332,.042,edge),(11.101,.796,.061,brass)]:
        lathe(x,y,z,[(r-.09,0),(r,0),(r,h),(r-.09,h)],m,96,True)
    for i in range(64):
        t=tau*(i+.5)/64
        pts=[(x+1.46*cos(t),y+1.46*sin(t),6.799),(x+1.46*cos(t),y+1.46*sin(t),9.962)]
        for j in range(1,17):
            h=j*pi/32
            pts.append((x+1.46*cos(h)*cos(t),y+1.46*cos(h)*sin(t),9.962+1.319*sin(h)))
        tube(pts,.021 if i%8 in (3,4) else .012,bronze if i%8 not in (3,4) else brass)
    cyl(x,y,11.253,.296,.123,brass,.03)
    cyl(x,y,11.368,.191,.144,bronze,.023)
    tube([(x+.243*cos(tau*i/48),y,11.655+.243*sin(tau*i/48)) for i in range(48)],.033,brass,False,True)
    axle((x+.062*side,y-1.486,8.52),(x+.062*side,y+1.486,8.52),.073 if side==1 else .09,oak,.008)
    for a in (-1,1):
        axle((x+.062*side,y+a*1.397,8.52),(x+.062*side,y+a*1.536,8.52),.114,bronze)
        cyl(x+1.168*a,y,7.163,.27,.32,green,.041)
        cyl(x+1.168*a,y,7.331,.288,.036,edge,.011)
        cyl(x+1.168*a,y,7.346,.243,.018,black,.005)
    bind('08 • Perch '+str(x))
    bird(x,side,side==1)


def set_up():
    stage()
    doors=[cupboard(-8,-1),cupboard(-1,1)]
    furniture()
    rig()
    aether()
    cage(-8,1)
    cage(-1,-1)
    return doors


def render(views):
    doors=set_up()
    full=camera((-22,-31.3,12.23),(-1,-5.67,8.22),37.95)
    pour=camera((.85,-20.365,10.162),(7.11,-14.27,8.888),5.504)
    pour.data.dof.use_dof=True
    pour.data.dof.focus_distance=8.84
    pour.data.dof.aperture_fstop=1.33
    open_view=camera((-4.65,-18.51,9.78),(-4.5,2.19,8.995),13.41)
    close=[]
    for x,side in ((-8,1),(-1,-1)):
        look=(x-.144*side,2.19,9.012)
        eye=(x+.193*side,.982,9.341)
        obj=camera(eye,look,2.301)
        obj.data.dof.use_dof=True
        obj.data.dof.focus_distance=(V(eye)-V((x+.286*side,2.08,9.413))).length
        obj.data.dof.aperture_fstop=2
        close.append(obj)
    bind('11 • Views')
    for x,s in ((-8,1),(-1,-1)):
        light((x-1.17*s,-1.135,10.76),138,(1,.68,.391),1.47,1.82,(x,2.19,8.933))
        light((x+.92*s,2.91,10.317),53,(.83,.95,1),.93,.66,(x,2.19,8.933))
        light((x+.61*s,.992,9.934),5.2 if s==1 else 9.1,(.76,.898,1),.23,.36,(x+.3*s,2.18,9.423))
    fill=bind("12 • Light inside the cupboards")
    states=dict(room=full,lives=full,pour=pour,open=open_view,canary=close[0],sparrow=close[1])
    rotations=[]
    for x,s,door in zip((-8,-1),(-1,1),doors):
        pt=V((x+s*2.32,-.279,0))
        spin=Matrix.Translation(pt) @ Matrix.Rotation(s*radians(106),4,'Z') @ Matrix.Translation(-pt)
        for obj in door.objects:
            rotations.append((obj,obj.matrix_basis.copy(),spin @ obj.matrix_basis))
    jug=list(sc.collection.children['06 • Water jug'].objects)
    home=[o.matrix_basis.copy() for o in jug]
    m=(Matrix.Translation((9.682,-14.27,10.488)) @ Matrix.Rotation(radians(-81.1),4,"Y")
       @ Matrix.Translation((-8.962,14.68,-7.27)))
    for view in views:
        sc.camera=states[view]
        opened=view in ('open','canary','sparrow')
        for o,shut,swung in rotations:
            o.matrix_world=swung if opened else shut
        fill.hide_render=not opened
        for o,m0 in zip(jug,home):
            o.matrix_world=m @ m0 if view=='pour' else m0
        sc.collection.children['06 • Pour'].hide_render=view!='pour'
        sc.collection.children['09 • The threads of life'].hide_render=view!='lives'
        sc.render.filepath=str(D/((view if not flat else 'plain_'+view)+'.jpg'))
        b.ops.render.render(write_still=True)
        print("Rendered",sc.render.filepath,flush=True)


if __name__=='__main__':
    render(assets)

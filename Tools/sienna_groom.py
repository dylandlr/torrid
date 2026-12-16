"""Sienna hair. Reuse the Patina ribbon topology, UVs and existing deformation.
Blender 5.3 -b --factory-startup -P Tools/sienna_groom.py -- [Brine Marl] [--proof]
"""
import bpy,sys
import numpy as np
from mathutils import Vector as V
from pathlib import Path
R=Path(__file__).resolve().parents[1]
OUT=R/'Saved/Sienna/Groom'

def read(source,name='co',n=3,dtype='f'):
    values=np.empty((len(source),n),dtype)
    source.foreach_get(name,values.ravel())
    return values

def batches(mesh,slot):
    # A new hair starts whenever the longitudinal UV resets to 0. Separate
    # the short undercoat and the long Patina guides by their row counts.
    tri=read(mesh.polygons,'vertices',3,'i')
    materials=read(mesh.polygons,'material_index',1,'i').ravel()
    ids=np.unique(tri[materials==mesh.materials.find(slot)])
    u=np.empty((len(mesh.vertices),2),'f')
    u[tri.ravel()]=read(mesh.uv_layers.active.data,'uv',2)
    assert np.all(u[ids[::2],0]<.5) and np.all(u[ids[1::2],0]>.5)
    starts=np.where(u[ids[::2],1]<.0001)[0]*2
    sizes=np.diff(np.r_[starts,len(ids)])
    assert starts[0]==0 and set(sizes)<={10,12,14,16,22,30}
    for stride in sorted(set(sizes)):
        ix=ids[starts[sizes==stride,None]+np.arange(stride)]
        ix=ix.reshape(len(ix),-1,2)
        t=u[ix[:,:,0],1]
        assert (np.diff(t,axis=1)>0).all() and np.allclose(t[:,-1],1)
        yield ix,t.astype('d')

def smooth(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)

def lock_pigment(co,c,ix,t,man,rng):
    n,rows=t.shape
    path=co[ix].mean(2)
    x,y,z=path[:,0].T
    ax=np.abs(x)
    # Long hair was fitted in bundles on the scalp. A small family of
    # adjacent hairs shares dye and tip wear. The loose stubble is quieter.
    group=None
    if rows==15:
        split=1426 if man else 1242
        group=np.r_[np.arange(split)//(31 if man else 27),46+np.arange(n-split)//28]
    elif rows==11:
        group=np.r_[np.arange(608)//19,32+np.arange(n-608)//15]
    rand=lambda a,b:rng.uniform(a,b,n)
    drift=.32*np.sin(x*1.77+.31*z)+.17*np.cos(.53*x-.94*y+.43*z)
    tint=rand(-.15,.15)
    if group is not None:
        shared=rng.normal(0.,.47,group.max()+1)
        tint+=shared[group]
        drift*=.6
    field=smooth(.42+drift+tint)
    travel=path[:,-1]-path[:,0]
    if man:
        # Feather the silver over the ear and up into the swept temple,
        # leaving the widow's peak and the back substantially dark.
        temple=smooth((ax-5.25)/1.34)*smooth((171.5-z)/4.3)*smooth((2.6-y)/3.)
        temple*=np.where(travel[:,1]>0,1.,.52)
        if rows==11:temple=np.maximum(temple,smooth((173.-z)/5.5)*.87)
        broad=rows>=11
        strength=(.018+.30*field**2 if broad else .012+.048*field)
        gray=rand(0,1)<np.minimum(.85,strength+temple*(.36+.33*field))
        value=np.where(gray,(.106+.21*field+.237*temple)*rand(.69,1.29),
                       (.011+.050*field**1.64)*rand(.73,1.28))
        amber=rand(0,1)
        rgb=np.column_stack((np.ones(n),np.where(gray,.94+.064*amber,.80+.11*amber),
                             np.where(gray,.88+.12*amber,.71+.135*amber)))
    else:
        # Chestnut roots, copper guard hairs and deep claret under the braid.
        braid=(ax>6.4)|(z>174.8)
        gray=rand(0,1)<(.016+.11*field+.072*braid)
        value=(.032+.142*field**1.35)*rand(.8,1.28)
        value=np.where(gray,rand(.206,.33),value)
        hue=rand(-.04,.04)
        rgb=np.column_stack((np.ones(n),.184+.087*field+hue+.087*gray,.138+.055*field+hue+.061*gray))
    # No repeating specular band. Shade the first millimeters at the root,
    # then slowly warm the ends exposed to sun and dust.
    profile=.33+.67*smooth(t/.34)
    profile*=1.-.26*smooth((t-.76)/.24)
    profile*=1.+.13*np.sin(rand(0.,6.28)[:,None]+t*3.1)
    dye=rgb[:,None,:]*value[:,None,None]*profile[:,:,None]
    c[ix,:3]=dye[:,:,None,:]
    return int(gray.sum()),int(np.count_nonzero(gray&(temple>.33))) if man else 0

def beard(co,c,ix,t,rng):
    # Paint selected tufts using their roots in bind centimeters. Each entry
    # gives a center, preferred lateral sweep and curl phase. Falloff softens
    # the transition from silver to the dark whiskers behind it.
    n,rows=t.shape
    rand=lambda a,b:rng.uniform(a,b,n)
    points=co[ix].astype('d')
    path=points.mean(2)
    x,y,z=path[:,0].T
    ax=np.abs(x)
    targets=[
        (-2.90,156.63,.35,2.8),(-2.61,156.40,.36,1.31),(-2.28,156.29,.17,1.64),
        (-2.01,156.36,.26,.39),(-1.73,156.51,.12,.56),(-1.45,156.42,-.06,1.16),
        (-1.18,156.64,-.22,1.82),(-.95,156.30,-.31,1.51),(-.69,156.52,-.25,1.37),
        (-.32,156.68,-.12,2.81),(-.12,156.51,.04,2.21),(.19,156.49,.09,3.84),
        (.49,156.58,.26,4.24),(.73,156.48,.29,4.8),(1.09,156.49,.28,4.22),
        (1.41,156.51,.21,4.19),(1.69,156.44,.06,4.84),(2.06,156.27,-.08,4.42),
        (2.38,156.27,-.22,3.83),(2.71,156.69,-.24,4.86),(3.04,156.83,-.39,5.75)]
    for s in (-1,1):
        targets.extend([(s*3.47,157.12,-s*.39,2.6*s),(s*4.22,157.25,-s*.47,3.16*s),
                        (s*4.48,157.7,-s*.42,2.6*s),(s*5.13,158.66,-s*.44,1.87*s)])
    # Shorter accents tucked below the topmost layer, visible in the gaps.
    for i,at in enumerate((-2.63,-2.05,-1.61,-1.08,-.46,.08,.47,1.13,1.77,2.18,2.67)):
        targets.append((at,155.53+.13*np.sin(i*2.31),-.093*at,i*1.88))
    roots=np.array(targets)
    distance=((x[:,None]-roots[:,0])/.131)**2+((z[:,None]-roots[:,1])/.34)**2
    pick=distance.argmin(axis=1)
    coverage=np.exp(-distance.min(axis=1)*.78)
    chin=z<157.23
    soul=(z>=157.25)&(z<157.9)&(ax<1.16)
    moustache=(z>158.35)&(ax<3.2)
    depth=path[:,0,1]-path[:,-1,1]
    # Favor exposed ribbons for the highlighted part of each curl.
    front=smooth((depth+.08)/.59)
    amount=coverage*(.19+.24*front)*(.86+.31*np.sin(2.53*x+.468*z))
    accent=rand(0,1)<amount
    accent&=~(soul|moustache)
    salt=smooth((2.65-ax)/1.8)*chin
    gray=accent|(rand(0,1)<(.027+.135*salt+.35*soul+.038*moustache))
    strength=np.where(accent,.59+.41*coverage,0.)
    phase=roots[pick,3]+rand(-.36,.36)
    curl=(np.sin(phase[:,None]+t*5.31)-np.sin(phase[:,None]))*rand(.061,.111)[:,None]
    drift=roots[pick,2]+rand(-.06,.06)
    shift=(x-roots[pick,0])*(-.48)
    # Keep every follicle on the underlying skin. Fan the outer fibers
    # forward in depth, gathering loose tips around each curl's direction.
    target=x[:,None]+drift[:,None]*t+curl+shift[:,None]*np.sin(t*1.87)
    path[:,:,0]+=strength[:,None]*(target-path[:,:,0])
    path[:,:,1]-=strength[:,None]*(rand(.131,.244)[:,None]*np.sin(t*2.46)+t*.081)
    path[:,:,2]-=strength[:,None]*t*rand(.032,.164)[:,None]
    # Cross sections twist around the comb direction as they narrow.
    offset=points[:,:,1]-points[:,:,0]
    widths=np.linalg.norm(offset,axis=2)
    tangent=np.gradient(path,axis=1)
    turn=np.stack((-tangent[:,:,2],np.sin(phase[:,None]+t*3.68)*.055,tangent[:,:,0]),axis=2)
    turn/=np.maximum(1e-8,np.linalg.norm(turn,axis=2,keepdims=True))
    raised=rand(.022,.042)[:,None]*(1.-.86*t**1.64)*(.79+.21*np.sin(t*3.1))
    raised=np.maximum(widths,raised)
    rim=turn*raised[:,:,None]
    mix=strength[:,None]*smooth(t/.19)
    offset+=(rim-offset)*mix[:,:,None]
    adjusted=path[:,:,None,:]+offset[:,:,None,:]*np.array([-.5,.5])[None,None,:,None]
    co[ix[accent]]=adjusted[accent]
    # Flax material applies 5.4*d/(1+4.7*d) to pow(sRGB,2.2). Work in
    # desired diffuse reflectance and undo the curve before FBX encoding.
    value=rand(.029,.114)
    value=np.where(gray,rand(.143,.364),value)
    value=np.where(accent,rand(.224,.591)*(.66+.34*strength),value)
    value=np.where(soul&gray,rand(.21,.46),value)
    value=np.where(moustache,value*.81,value)
    warm=rand(0.,1.)
    color=np.column_stack((np.ones(n),np.where(gray,.93+.086*warm,.76+.131*warm),
                           np.where(gray,.86+.143*warm,.72+.131*warm)))
    shade=(.15+.85*smooth(t/.42))*(1.-.65*smooth((t-.63)/.37))
    goal=color[:,None,:]*shade[:,:,None]*value[:,None,None]
    d=(goal/(5.4-4.7*goal))**(1/2.2)
    lin=np.where(d<=.04045,d/12.92,((d+.055)/1.055)**2.4)
    c[ix,:3]=lin[:,:,None,:]
    return int(gray.sum()),int(accent.sum())

def install(face,rig,ed):
    mesh=face.data
    keys=mesh.shape_keys.key_blocks
    assert face.parent==rig and len(keys)==39 and face.active_shape_key_index==0
    assert mesh.has_custom_normals
    rng=np.random.default_rng(962109 if ed=='Brine' else 52563)
    co=read(keys[0].data)
    c=read(mesh.color_attributes['Base'].data,'color',4)
    result=dict(scalp=0,light=0,temple_silver=0)
    for ix,t in batches(mesh,'Silk'):
        count,temple=lock_pigment(co,c,ix,t,ed=='Brine',rng)
        result['scalp']+=len(ix)
        result['light']+=count
        result['temple_silver']+=temple
    if ed=='Brine':
        old=co.copy()
        result.update(beard=0,gray=0,curls=0)
        for ix,t in batches(mesh,'Whisker'):
            gray,accent=beard(co,c,ix,t,rng)
            result['beard']+=len(ix)
            result['gray']+=gray
            result['curls']+=accent
        # One bind-space displacement shared by every expression, with no
        # change to the relative jaw motion or to the topology.
        delta=co-old
        moved=np.any(delta!=0,axis=1)
        for k in keys:
            xyz=read(k.data)
            xyz[moved]+=delta[moved]
            k.data.foreach_set('co',xyz.ravel())
        mesh.vertices.foreach_set('co',read(keys[0].data).ravel())
    mesh.color_attributes['Base'].data.foreach_set('color',c.ravel())
    mesh.update()
    return result

def test(ed,proof):
    bpy.ops.wm.open_mainfile(filepath=str(R/'Art/Player/Patina'/ed/'Sculpt.blend'),load_ui=False)
    face=bpy.data.objects['SK_Rigger_Patina'];rig=face.parent
    rig.data.pose_position='REST'
    m=face.data;keys=m.shape_keys.key_blocks
    for key in keys:key.value=0.
    sc=bpy.context.scene
    for ob in list(sc.objects):
        if ob.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(ob,do_unlink=True)
        elif ob.type=='MESH':ob.hide_render=ob!=face
    face.hide_set(False);face.hide_render=False
    target=V((0,-6,165))
    def aim(ob):ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(0,-82,169))
    cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO'
    for off,power,size,tint in [((-35,-61,35),61300,31,(1,.92,.81)),((31,-52,2),24100,45,(.74,.86,1)),((14,32,31),24400,27,(1,.91,.81))]:
        bpy.ops.object.light_add(type='AREA',location=target+V(off))
        light=bpy.context.object;light.data.energy=power;light.data.size=size;light.data.color=tint;aim(light)
    sc.world=bpy.data.worlds.new('SiennaGroomLab');sc.world.color=(.19,.19,.19)
    sc.render.engine='CYCLES';sc.cycles.samples=4;sc.cycles.use_denoising=True;sc.cycles.device='CPU'
    sc.cycles.max_bounces=3;sc.render.resolution_x=980;sc.render.resolution_y=536;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    tri=read(m.polygons,'vertices',3,'i')
    slots=read(m.polygons,'material_index',1,'i').ravel()
    whip=tri[slots==m.materials.find('Whisker')]
    scalp=tri[slots==m.materials.find('Silk')]
    chin=np.unique(whip)
    roots=np.concatenate([ix[:,0].ravel() for ix,t in batches(m,'Whisker')]) if len(whip) else []
    def render(tag):
        # Recreate the FBX sRGB transfer and Flax diffuse compression in
        # this temporary Cycles scene. These changes are never exported.
        values=m.color_attributes['Base'].data
        colors=read(values,'color',4)
        vis=colors.copy()
        for ids in (chin,np.unique(scalp)):
            linear=colors[ids,:3].astype(float)
            srgb=np.where(linear<=.0031308,linear*12.92,1.055*linear**(1/2.4)-.055)
            dye=(np.round(srgb*255.)/255.)**2.2
            vis[ids,:3]=5.4*dye/(1.+4.7*dye) if ids is chin else dye
        values.foreach_set('color',vis.ravel());m.update()
        nonlocal target
        for view in (['Beard','Scalp','Speech'] if ed=='Brine' else ['Scalp','Braid']):
            if view=='Speech' and tag=='Before':continue
            if view in ('Beard','Speech'):
                target=V((0,-9,156.9));cam.location=(0,-85,158) if view=='Beard' else (38,-78,156)
                cam.data.ortho_scale=13.3
                keys['Jaw'].value=.74 if view=='Speech' else 0.
            else:
                target=V((0,-3,171.8));cam.location=(0,-85,178) if view=='Scalp' else (45,-57,202)
                cam.data.ortho_scale=22.7 if view=='Scalp' else 23.7
            aim(cam);bpy.context.view_layer.update()
            sc.render.filepath=str(OUT/(ed+view+tag+'.png'))
            bpy.ops.render.render(write_still=True)
        values.foreach_set('color',colors.ravel());keys['Jaw'].value=0.;m.update()
    if proof:render('Before')
    preserve=np.ones(len(m.vertices),bool);preserve[chin]=False
    original=read(keys[0].data)
    ref={k.name:read(k.data) for k in keys}
    colors=read(m.color_attributes['Base'].data,'color',4)
    slots_before=list(m.materials.keys())
    info=install(face,rig,ed)
    now=read(keys[0].data)
    assert np.array_equal(original[roots],now[roots])
    assert np.allclose(now,read(m.vertices),atol=.00001,rtol=0)
    assert list(m.materials.keys())==slots_before and m.has_custom_normals
    assert np.array_equal(tri,read(m.polygons,'vertices',3,'i'))
    assert np.array_equal(slots,read(m.polygons,'material_index',1,'i').ravel())
    off=now-original
    peak=0.
    for k in keys:
        xyz=read(k.data)
        assert np.array_equal(xyz[preserve],ref[k.name][preserve])
        peak=max(peak,float(np.max(np.abs((xyz-ref[k.name])-off))))
    assert peak<.00003,peak
    new_color=read(m.color_attributes['Base'].data,'color',4)
    preserve[scalp]=False
    assert np.array_equal(colors[preserve],new_color[preserve]) and np.isfinite(new_color).all()
    area=1.
    if len(whip):
        jaw=read(keys['Jaw'].data)-now
        for v in np.linspace(0,1,7):
            a,b,c=(now+v*jaw)[whip].transpose(1,0,2)
            area=min(area,float(np.linalg.norm(np.cross(b-a,c-a),axis=1).min())*.5)
        assert area>1e-8,area
    print('SIENNA GROOM PASS',ed,info,'max morph delta',peak,'min beard area',area,flush=True)
    render('After')

if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    for ed in [e for e in sys.argv if e in ('Brine','Marl')] or ['Brine','Marl']:
        test(ed,'--proof' in sys.argv)


"""Reshape Brine's Silk whisker ribbons in bind centimetres.
Run in Blender with -- --proof for the old/new comparison. Leaves the input file untouched.
"""
import bpy,bmesh,sys
from pathlib import Path
from math import pi,cos,sin
from mathutils import Vector as V
import numpy as np
ROOT=Path(__file__).resolve().parents[1]

def read(source,name='co',n=3):
    values=np.empty((len(source),n),'f')
    source.foreach_get(name,values.ravel())
    return values

def whiskers(mesh):
    mat=np.empty(len(mesh.polygons),'i');mesh.polygons.foreach_get('material_index',mat)
    tri=np.empty((len(mesh.polygons),3),'i');mesh.polygons.foreach_get('vertices',tri.ravel())
    idx=np.unique(tri[mat==mesh.materials.find('Whisker')])
    assert len(idx)==64030
    return idx.reshape(-1,5,2)

def install(face,rig,ed):
    if ed!='Brine':return {}
    mesh=face.data
    slot=mesh.materials.find('Whisker')
    assert slot>=0 and mesh.has_custom_normals
    before=len(mesh.vertices);prior=len(mesh.polygons)
    ids=whiskers(mesh);n=len(ids)
    rng=np.random.default_rng(238919)
    def rand(a,b):return rng.uniform(a,b,n)
    keys=mesh.shape_keys.key_blocks
    assert len(keys)==39 and face.active_shape_key_index==0
    basis=read(keys[0].data)[ids].astype('d')
    col=read(mesh.color_attributes['Base'].data,'color',4)[ids]
    centers=basis.mean(2)
    x,y,z=centers[:,0,:].T
    old_width=np.linalg.norm(basis[:,0,1]-basis[:,0,0],axis=1)
    grey=col[:,:,:,0].max((1,2))>.061
    assert grey.sum()==1785
    chin=z<157.93
    middle=np.exp(-(x/2.08)**2)*chin
    # Compress only the over-bright silver highlights. Pigment runs darker at
    # follicles and tapered extremities. Silver varies from pewter to warm grey.
    intensity=col[:,:,:,0].max((1,2))
    value=np.where(grey,np.clip(.035+.285*intensity,.053,.235)*rand(.77,1.1),
                   intensity*rand(.95,1.16))
    tone=np.stack([np.ones(n),np.where(grey,rand(.924,1.),rand(.785,.914)),
                   np.where(grey,rand(.83,.985),rand(.71,.862))],axis=1)
    base=tone*value[:,None]
    width=np.where(grey,np.minimum(old_width*.77,rand(.0093,.0165)),old_width*rand(.88,1.01))
    # Each clump has a smooth flowing direction. Shorter soul-patch and
    # moustache strands keep the lip boundary clear.
    phase=.98*np.sin(x*3.61+z*.78)+.59*np.sin(x*1.96-z*1.71)+rand(-.68,.68)
    amp=np.where(chin,rand(.043,.101),rand(.015,.042))
    drift=np.where(chin,.128*np.sin(2.65*x+.35*z)+.116*np.tanh(2.*x)*middle,.012*np.sin(3.11*x))
    t=np.array([0.,.22,.49,.764,1.])
    pt=centers.copy()
    def axis(path):
        d=np.gradient(path,axis=1)
        v=np.stack([-d[:,:,2],np.zeros(d.shape[:2]),d[:,:,0]],axis=2)
        return v/np.maximum(1e-6,np.linalg.norm(v,axis=2,keepdims=True))
    cross=axis(centers)
    def wave(t):
        k=np.sin(phase[:,None]+t[None,:]*4.62)-np.sin(phase[:,None])
        return drift[:,None]*t[None,:]+amp[:,None]*k
    # Wiggle in depth along with the curl, avoiding a flat bank of cards.
    pt+=wave(t)[:,:,None]*cross
    pt[:,:,1]+=amp[:,None]*(np.cos(phase[:,None]+4.27*t)-np.cos(phase[:,None]))*.47
    pt[:,:,1]+=grey[:,None]*t*.031
    # Blend new lateral tangent with original in-depth tilt.
    side=basis[:,:,1]-basis[:,:,0]
    side/=np.maximum(1e-6,np.linalg.norm(side,axis=2,keepdims=True))
    side=axis(pt)*.66+.34*side
    side[:,:,1]+=.277*np.sin(phase[:,None]*2.+t*4.)
    side/=np.maximum(1e-6,np.linalg.norm(side,axis=2,keepdims=True))
    new=pt[:,:,None,:]+(side*width[:,None,None]*(1.-.906*t[None,:,None]**1.59))[:,:,None,:]*np.array([-.5,.5])[None,None,:,None]
    # Apply one offset to all expressions, preserving their relative deltas.
    bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
    layers=list(bm.verts.layers.shape.values())
    uv=bm.loops.layers.uv.active;colors=bm.verts.layers.float_color['Base']
    bone=bm.verts.layers.deform.active;head=face.vertex_groups['head'].index
    pigment=np.where(grey[:,None],np.array([.17,.57,.936,1.,.47]),np.array([.51,.82,.96,1.,.63]))
    offset=(new-basis).reshape(-1,3)
    existing=list(bm.verts)
    for j,idx in enumerate(ids.ravel()):
        v=existing[int(idx)];delta=V(offset[j])
        v.co+=delta
        for layer in layers:v[layer]=v[layer]+delta
        v[colors]=(*(base[j//10]*pigment[j//10,j%10//2]),1.)
    # Layer finer, loosely curling undergrowth where the old thick silver
    # strands protected the opening below the soul patch. Midpoint anchors
    # retain the complete skinned source animation at each sampled position.
    w=np.where(grey,1.0,.26)*(.16+middle*1.88+chin*.48)
    selection=rng.choice(n,size=2160,replace=False,p=w/w.sum())
    u=np.linspace(0.,1.,6)
    knot=np.clip(np.searchsorted(t,u)-1,0,3);blend=(u-t[knot])/(t[knot+1]-t[knot])
    light_count=0
    for i in selection:
        strip=[[existing[int(id0)],existing[int(id1)]] for id0,id1 in ids[i]]
        pigment_grey=rng.random()<.134
        light_count+=int(pigment_grey)
        rand=rng.uniform
        rgb=V((1.,.93,.854) if pigment_grey else (1.,.887,.797))*(
            rand(.057,.166) if pigment_grey else rand(.013,.045))
        length=rand(.78,1.14)
        bend=rand(-.57,.57)
        rad=rand(.008,.014) if pigment_grey else rand(.013,.023)
        displace=rand(-.12,.085)
        phi=rand(-pi,pi)
        strength=rand(.047,.111) if chin[i] else rand(.019,.042)
        sweep=rand(-.16,.16)
        path=pt[i,knot]*(1.-blend[:,None])+pt[i,knot+1]*blend[:,None]
        path=path[0]+(path-path[0])*length
        path+=side[i,knot]*(strength*(np.sin(u*4.99+phi)-sin(phi))+sweep*u)[:,None]
        path[:,1]+=displace*np.sin(2.18*u)
        tangent=axis(path[None,:,:])[0]
        prev=None
        for j,f in enumerate(u):
            lo,hi=strip[knot[j]][0],strip[knot[j]+1][0]
            delta=[(lo[k]-lo.co).lerp(hi[k]-hi.co,float(blend[j])) for k in layers]
            span=V(tangent[j])+V((0,bend+.182*sin(4*f+phi),0))
            span.normalize()
            row=[]
            for sign in (-1,1):
                p=V(path[j])+span*(sign*.5*rad*(.96-.87*f**1.7))
                v=bm.verts.new(p)
                v[colors]=(*(rgb*(.28+.695*sin(f*2.52))),1.)
                v[bone][head]=1.
                for k,d in zip(layers,delta):v[k]=p+d
                row.append((v,(.5+.49*sign,f)))
            if prev:
                for tri in ((prev[0],row[0],row[1]),(prev[0],row[1],prev[1])):
                    face0=bm.faces.new([a for a,_ in tri]);face0.material_index=slot;face0.smooth=True
                    for loop,v in zip(face0.loops,tri):loop[uv].uv=v[1]
            prev=row
    bm.normal_update();bm.to_mesh(mesh);bm.free();mesh.update()
    mesh.color_attributes.active_color=mesh.color_attributes['Base']
    assert len(mesh.vertices)-before<=27000 and len(mesh.shape_keys.key_blocks)==39 and mesh.has_custom_normals
    return dict(recombed=n,grey=int(grey.sum()),secondary=len(selection),secondary_grey=light_count,
                grey_width_mm=[round(float(np.median(d[grey]))*10,4) for d in (old_width,width)],
                grey_luminance=[round(float(np.median(d[grey])),4) for d in (intensity,value)],
                vertices=len(mesh.vertices)-before,triangles=len(mesh.polygons)-prior)

def test():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Silk/Brine/Sculpt.blend'),load_ui=False)
    sc=bpy.context.scene;obj=sc.objects['SK_Rigger_Silk'];rig=obj.parent;mesh=obj.data
    rig.data.pose_position='REST'
    keys=mesh.shape_keys.key_blocks
    for ob in list(sc.objects):
        if ob.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(ob,do_unlink=True)
        elif ob.type=='MESH':ob.hide_set(False);ob.hide_render=ob!=obj
    target=V((0,-9,156.1))
    def aim(ob):ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(2,-60,159.0))
    cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=13.;aim(cam)
    for off,power,size,tint in [((-23,-51,22),38000,24,(1,.9,.8)),((46,-42,-8),17200,50,(.66,.86,1)),((15,-27,6),4050,7,(1,.96,.87))]:
        bpy.ops.object.light_add(type='AREA',location=target+V(off))
        light=bpy.context.object;light.data.energy=power;light.data.size=size;light.data.color=tint;aim(light)
    sc.world=bpy.data.worlds.new('FlaxLab');sc.world.color=(.22,.22,.22)
    sc.render.engine='CYCLES';sc.cycles.samples=7;sc.cycles.use_denoising=True;sc.cycles.device='CPU'
    sc.render.resolution_x=940;sc.render.resolution_y=464;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    for k in keys:k.value=0.
    def render(tag,jaw):
        mesh.shape_keys.key_blocks['Jaw'].value=jaw
        sc.render.filepath=str(ROOT/'Saved/Flax'/('Beard'+tag+'.png'))
        bpy.ops.render.render(write_still=True)
    if '--proof' in sys.argv:render('Before',0.)
    nv=len(mesh.vertices);nf=len(mesh.polygons)
    mask=np.ones(nv,bool)
    old=whiskers(mesh);mask[old]=False
    rest=read(keys[0].data)
    slots=[m.name for m in mesh.materials]
    refs=[hash(read(k.data)[mask].tobytes()) for k in keys]
    jaw=read(keys['Jaw'].data)-rest
    info=install(obj,rig,'Brine')
    print('FLAX',info,flush=True)
    assert slots==[m.name for m in mesh.materials]
    assert refs==[hash(read(k.data)[:nv][mask].tobytes()) for k in keys]
    move=read(keys['Jaw'].data)-read(keys[0].data)
    peak_delta=np.abs(jaw-move[:nv]).max()
    assert peak_delta<.00003,peak_delta
    tri=np.empty((len(mesh.polygons),3),'i');mesh.polygons.foreach_get('vertices',tri.ravel())
    idx=np.empty(len(mesh.polygons),'i');mesh.polygons.foreach_get('material_index',idx)
    tri=tri[idx==mesh.materials.find('Whisker')]
    for amt in (0.,.4,.75,1.):
        pose=read(keys[0].data)+move*amt
        a,b,c=pose[tri].transpose(1,0,2)
        area=.5*np.linalg.norm(np.cross(b-a,c-a),axis=1)
        assert np.min(area)>1e-8,area.min()
    assert all(len(v.groups)==1 and v.groups[0].weight==1 and v.groups[0].group==obj.vertex_groups['head'].index for v in list(mesh.vertices)[nv:])
    print('FLAX PASS max jaw motion deviation',peak_delta,'posed min area',area.min(),flush=True)
    render('After',0.);render('Speech',.76)
if __name__=='__main__':test()


"""Measure the Ash Stairs props and export a UE triangle stream per item.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/exhibit_exchange.py -- --probe
Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/exhibit_exchange.py
Append -- S01 or -- S02 S03 for individual study exports. Use -- --render-only
for the comparison after all inputs arrive. python -B Tools/exhibit_exchange.py
verifies the three original studies offline. No network or changes to source GLBs.
Use -- --landmarks for all nine additional items, or -- S08 S09 S11 for a subset.
--probe shows six raw source views. --inspect shows the six fitted orientations.
The three-item plinth photograph is generated only for S01, S02 and S03.
"""
from pathlib import Path
from math import radians, pi, cos, sin
from hashlib import sha256
import json, struct, sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'Art'/'Commissions'
LOGS=ROOT/'Saved'/'Logs'
MAGIC=8723101
TRI_LIMIT=50000
# Source, dimension in cm, local XYZ Euler rotation in Blender, default PBR.
ITEMS={
    'S01': ('G_AS_05.glb',45.,(0,0,0),(.73,.41)),
    'S02': ('G_ST_23.glb',48.,(0,0,-90),(.05,.62)),
    'S03': ('G_NM_06.glb',40.,(0,0,-65),(.06,.31)),
}
EXHIBITS=tuple(ITEMS)
# New props, in integration order. Each uniform scale respects the tightest
# dimension of the UE envelope (depth, width, height). None leaves an axis free.
LANDMARKS={
    'S08': ('G_SP_07.glb', (190.,175.,185.), (0,0,0), (.04,.74)),
    'S09': ('G_HQ_05.glb', (68.,68.,65.),    (0,0,0), (.73,.39)),
    'S11': ('G_CLK_MOULD.glb',(150.,280.,380.),(0,0,0),(.62,.51)),
    'S04': ('G_SA_02.glb', (None,120.,None), (0,0,0), (.01,.83)),
    'S06': ('G_PC_04.glb', (None,None,135.), (0,0,0), (.03,.67)),
    'S05': ('G_VG_01.glb', (None,None,45.),  (0,0,0), (.01,.74)),
    'S07': ('G_CLK_CHIME.glb',(None,None,36.),(0,0,0),(.69,.45)),
    'S10': ('G_HK_05.glb', (None,None,16.),  (0,0,0), (.13,.42)),
    'A08': ('G_CLK_BLISTER.glb',(None,None,12.),(0,0,90),(.03,.48)),
}
for code,(source,limits,angles,surface) in LANDMARKS.items():
    ITEMS[code]=(source,limits[2] or limits[1],angles,surface)

def fit_fraction(code,span):
    if code in LANDMARKS:
        return max(s/b for s,b in zip(span,LANDMARKS[code][1]) if b is not None)
    return (span[2] if code=='S03' else max(span))/ITEMS[code][1]

# -Y in Blender faces the preview camera. It becomes -X in Vey.
UE=np.array(((0.,1.,0.),(1.,0.,0.),(0.,0.,1.)))
VIEW=[(0,0,0),(0,0,90),(0,0,180),(0,0,-90),(90,0,0),(-90,0,0)]
CACHE={}

def orientation(arr):
    a=arr.reshape(-1,3,11)
    return np.einsum('ij,ij->i',np.cross(a[:,1,:3]-a[:,0,:3],a[:,2,:3]-a[:,0,:3]),a[:,:,3:6].sum(1))

def verify(code,path):
    with path.open('rb') as f:
        magic,n=struct.unpack('<ii',f.read(8))
        assert magic==MAGIC and n%3==0 and 0<n<=TRI_LIMIT*3
        assert path.stat().st_size==8+44*n
        a=np.fromfile(f,'<f4',11*n).reshape(n,11)
    assert np.isfinite(a).all() and (orientation(a)<0).all()
    assert np.allclose(np.linalg.norm(a[:,3:6],axis=1),1.,atol=2e-5)
    assert (a[:,6:]>=0).all() and (a[:,6:]<=1).all()
    lo=a[:,:3].min(0)
    hi=a[:,:3].max(0)
    span=hi-lo
    assert abs(lo[2])<.005 and np.allclose((lo+hi)[:2],0,atol=.005)
    assert abs(fit_fraction(code,span)-1.)<1.e-5
    assert np.ptp(a[:,6:9],axis=0).max()>.02
    print('PASS',code,n//3,'triangles',path.stat().st_size,'bytes. UE cm D W H',
          np.round(span,3),'linear RGB mean',a[:,6:9].mean(0).round(4),
          'metal rough mean',a[:,9:].mean(0).round(3))

def raw_info(path):
    with path.open('rb') as f:
        magic,v,size,n,kind=struct.unpack('<4sIII4s',f.read(20))
        assert magic==b'glTF' and v==2 and size==path.stat().st_size and kind==b'JSON'
        meta=json.loads(f.read(n))
    print(path.name,'materials',len(meta.get('materials',[])),'textures',len(meta.get('textures',[])))
    return meta

def upstream(socket,seen=None):
    if seen is None:seen=set()
    for link in socket.links:
        node=link.from_node
        if node in seen:continue
        seen.add(node)
        if node.type=='TEX_IMAGE' and node.image:
            return node.image
        for inp in node.inputs:
            image=upstream(inp,seen)
            if image:return image
    return None

def pixels(image):
    if image.name not in CACHE:
        w,h=map(int,image.size)
        channels=image.channels
        assert min(w,h)>0 and channels>=3
        data=np.empty(w*h*channels,'f')
        # Blender gives scene-linear RGB for sRGB images. Metallic/roughness
        # images import as Non-Color, in which case the values are untouched.
        image.pixels.foreach_get(data)
        CACHE[image.name]=data.reshape(h,w,channels)
        print('  sampled',image.name,w,'x',h,image.colorspace_settings.name)
    return CACHE[image.name]

def sample(image,uv,mode):
    data=pixels(image)
    h,w,c=data.shape
    # Blender's UVs and image rows both start at bottom left.
    q=uv*np.array((w,h),dtype='f')-.5
    i=np.floor(q).astype('i')
    f=q-i
    def at(a,n,wrap):
        if wrap==33071:return np.clip(a,0,n-1)
        if wrap==33648:return n-1-abs((a%(2*n))-(n-.5)).astype('i')
        return a%n
    x0=at(i[:,0],w,mode[0]);x1=at(i[:,0]+1,w,mode[0])
    y0=at(i[:,1],h,mode[1]);y1=at(i[:,1]+1,h,mode[1])
    u=f[:,0:1];v=f[:,1:2]
    bottom=data[y0,x0,:3]*(1-u)+data[y0,x1,:3]*u
    top=data[y1,x0,:3]*(1-u)+data[y1,x1,:3]*u
    return bottom*(1-v)+top*v

def material_values(mesh,mat,meta,info,loops,slot):
    pbr=info.get('pbrMetallicRoughness',{})
    shader=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if shader is None:raise ValueError('Expected imported glTF Principled shader')
    def texture(name,tname):
        ref=pbr.get(tname)
        if ref is None:return None
        image=upstream(shader.inputs[name])
        if image is None:raise ValueError('Missing image data for '+tname)
        tex=meta['textures'][ref['index']]
        sm=meta.get('samplers',[])[tex['sampler']] if 'sampler' in tex else {}
        uvx=ref.get('extensions',{}).get('KHR_texture_transform',{})
        idx=uvx.get('texCoord',ref.get('texCoord',0))
        uv=np.empty(len(mesh.loops)*2,'f')
        mesh.uv_layers[idx].data.foreach_get('uv',uv)
        uv=uv.reshape(-1,2)[loops]
        if uvx:
            uv[:,1]=1-uv[:,1]
            angle=uvx.get('rotation',0.)
            uv*=np.array(uvx.get('scale',[1,1]))
            uv=uv@np.array([[cos(angle),sin(angle)],[-sin(angle),cos(angle)]])
            uv+=np.array(uvx.get('offset',[0,0]))
            uv[:,1]=1-uv[:,1]
        return sample(image,uv,(sm.get('wrapS',10497),sm.get('wrapT',10497)))
    result=np.ones((len(loops),5),'f')
    result[:,:3]*=np.asarray(pbr.get('baseColorFactor',[1.,1.,1.,1.])[:3])
    base=texture('Base Color','baseColorTexture')
    if base is not None:result[:,:3]*=base
    if mesh.color_attributes:
        attr=mesh.color_attributes[0]
        rgba=np.empty(len(attr.data)*4,'f')
        attr.data.foreach_get('color',rgba)
        inds=loops
        if attr.domain=='POINT':
            verts=np.empty(len(mesh.loops),'i')
            mesh.loops.foreach_get('vertex_index',verts)
            inds=verts[loops]
        result[:,:3]*=rgba.reshape(-1,4)[inds,:3]
    if base is None and not mesh.color_attributes:
        print('  flat material',mat.name)
    default_metal,default_rough=ITEMS[slot][3]
    packed=texture('Roughness','metallicRoughnessTexture')
    if packed is not None:
        result[:,3]=packed[:,2]*float(pbr.get('metallicFactor',1.))
        result[:,4]=packed[:,1]*float(pbr.get('roughnessFactor',1.))
    else:
        result[:,3]=pbr.get('metallicFactor',default_metal)
        result[:,4]=pbr.get('roughnessFactor',default_rough)
    return np.clip(result,0.,1.)

def load_item(code):
    import bpy
    path=ART/ITEMS[code][0]
    meta=raw_info(path)
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path),import_pack_images=True)
    pieces=[o for o in bpy.data.objects if o not in before and o.type=='MESH']
    assert pieces
    mats=meta.get('materials',[])
    mapping={}
    for o in pieces:
        for mat in o.data.materials:
            if mat is None:raise ValueError('Empty material on '+o.name)
            found=next((m for m in mats if mat.name==m.get('name') or mat.name.rsplit('.',1)[0]==m.get('name')),None)
            if found is None:
                if len(mats)!=1:raise ValueError('Ambiguous material '+mat.name)
                found=mats[0]
            mapping[mat.name]=found
    bpy.context.view_layer.update()
    count=0
    for o in pieces:
        o.data.calc_loop_triangles()
        count+=len(o.data.loop_triangles)
    print('Input',code,'triangles',count,'parts',len(pieces))
    return pieces,meta,mapping,count

def matrix(angles):
    from mathutils import Euler
    return np.asarray(Euler(tuple(radians(a) for a in angles),'XYZ').to_matrix(),dtype=np.float64)

def coords(mesh):
    pos=np.empty(len(mesh.vertices)*3,'f')
    mesh.vertices.foreach_get('co',pos)
    return pos.reshape(-1,3)

def read(o,meta,mapping,slot,ratio):
    import bpy
    if ratio<1:
        mod=o.modifiers.new('Study budget','DECIMATE')
        mod.ratio=ratio
        mod.use_collapse_triangulate=True
        bpy.context.view_layer.update()
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=e.to_mesh()
    try:
        mesh.calc_loop_triangles()
        n=len(mesh.loop_triangles)
        assert n
        vertex=np.empty(n*3,'i')
        loops=np.empty(n*3,'i')
        material=np.empty(n,'i')
        normals=np.empty(len(mesh.loops)*3,'f')
        mesh.loop_triangles.foreach_get('vertices',vertex)
        mesh.loop_triangles.foreach_get('loops',loops)
        mesh.loop_triangles.foreach_get('material_index',material)
        mesh.corner_normals.foreach_get('vector',normals)
        transform=UE@matrix(ITEMS[slot][2])@np.asarray(e.matrix_world,dtype=np.float64)[:3,:]
        pos=coords(mesh)[vertex]@transform[:,:3].T+transform[:,3]
        norm=normals.reshape(-1,3)[loops]@np.linalg.inv(transform[:,:3])
        norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1.e-18)
        values=np.empty((n*3,11),'<f4')
        values[:,:3]=pos
        values[:,3:6]=norm
        selections=material.repeat(3)
        for j in np.unique(material):
            subset=selections==j
            mat=mesh.materials[j]
            values[subset,6:]=material_values(mesh,mat,meta,mapping[mat.name],loops[subset],slot)
        return values
    finally:
        e.to_mesh_clear()
        if ratio<1:o.modifiers.remove(mod)

def rooted(a):
    """Retain only the saltbush geometry connected to its lowest root.
    The input has disconnected floating planes in front and behind. Work in
    position space so UV seams never split a continuous branch.
    """
    xyz=a[:,:3]
    extent=np.ptp(xyz,axis=0).max()
    coords=np.rint((xyz-xyz.min(axis=0))*(1.e6/extent)).astype('i')
    points,idx=np.unique(coords,axis=0,return_inverse=True)
    triangles=idx.reshape(-1,3)
    parents=np.arange(len(points))
    def root(k):
        while parents[k]!=k:
            parents[k]=parents[parents[k]]
            k=parents[k]
        return k
    for i,j,k in triangles:
        r=root(i)
        parents[root(j)]=r
        parents[root(k)]=r
    labels=np.array([root(k) for k in range(len(points))])
    keep=labels[triangles[:,0]]==labels[points[:,2].argmin()]
    print('Rooted study',keep.sum(),'of',len(keep),'triangles')
    assert keep.sum()>len(keep)*.35
    return np.ascontiguousarray(a.reshape(-1,3,11)[keep].reshape(-1,11))

def export(code,source):
    pieces,meta,mapping,count=source
    ratio=1. if count<=TRI_LIMIT else TRI_LIMIT*.989/count
    a=np.concatenate([read(o,meta,mapping,code,ratio) for o in pieces])
    CACHE.clear()
    if code=='S05':a=rooted(a)
    lo=a[:,:3].min(0)
    hi=a[:,:3].max(0)
    a[:,:3]-=[(lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5,lo[2]]
    span=hi-lo
    if code in LANDMARKS:
        a[:,:3]/=fit_fraction(code,span)
    else:
        a[:,:3]*=ITEMS[code][1]/(span[2] if code=='S03' else span.max())
    facing=orientation(a)
    t=a.reshape(-1,3,11)
    flip=facing>0
    t[flip]=t[flip][:,[0,2,1]]
    keep=(np.abs(facing)>1.e-10) & (np.linalg.norm(t[:,:,3:6],axis=2).min(1)>.5)
    a=np.ascontiguousarray(t[keep].reshape(-1,11))
    stage=LOGS/('Exhibit'+code+'.tmp')
    with stage.open('wb') as f:
        f.write(struct.pack('<ii',MAGIC,len(a)))
        a.tofile(f)
    verify(code,stage)
    stage.replace(ART/(code+'.study'))

def display(sources,probe=False,posed=False):
    import bpy
    from mathutils import Matrix,Vector
    scene=bpy.context.scene
    scene.world=bpy.data.worlds.new('East windows')
    scene.world.use_nodes=True
    sky=scene.world.node_tree.nodes.get('Background')
    sky.inputs['Color'].default_value=(.172,.206,.248,1.)
    sky.inputs['Strength'].default_value=.62 if probe else .44
    scene.render.engine='CYCLES'
    scene.cycles.samples=5 if probe else 42
    scene.cycles.max_bounces=6
    scene.cycles.use_denoising=True
    try:
        cp=bpy.context.preferences.addons['cycles'].preferences
        cp.compute_device_type='OPTIX'
        cp.refresh_devices()
        for dev in cp.devices:dev.use=dev.type=='OPTIX'
        if any(dev.use for dev in cp.devices):
            scene.cycles.device='GPU'
            scene.cycles.denoiser='OPTIX'
    except Exception as exc:print('CPU fallback',exc)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.quality=96
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    def place(obj,pos):
        scene.collection.objects.link(obj)
        obj.location=pos
        return obj
    def camera(p,q,width):
        data=bpy.data.cameras.new('Catalog')
        data.type='ORTHO'
        data.ortho_scale=width
        obj=place(bpy.data.objects.new('Catalog',data),p)
        obj.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
        scene.camera=obj
    def area(p,target,size,energy,rgb,ratio=.8):
        light=bpy.data.lights.new('Window','AREA')
        light.energy=energy
        light.shape='RECTANGLE'
        light.size=size
        light.size_y=size*ratio
        light.color=rgb
        obj=place(bpy.data.objects.new('Window',light),p)
        obj.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    def finish(name,rgb,metal=0.,rough=.55):
        m=bpy.data.materials.new(name)
        m.use_nodes=True
        bs=m.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value=(*rgb,1)
        bs.inputs['Roughness'].default_value=rough
        bs.inputs['Metallic'].default_value=metal
        return m
    def cylinder(pos,r,h,mat,bevel):
        bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=r,depth=h,location=pos)
        ob=bpy.context.object
        ob.data.materials.append(mat)
        edge=ob.modifiers.new('Lip','BEVEL')
        edge.width=bevel
        edge.segments=3
        ob.modifiers.new('Surface','WEIGHTED_NORMAL')
    def planes(m):
        pts=[(-3.,-.06),(.52,-.06)]
        for i in range(1,24):
            a=pi*.5*i/23
            pts.append((.52+.43*sin(a),.37-.43*cos(a)))
        pts.append((.95,2.))
        mesh=bpy.data.meshes.new('Wall')
        mesh.from_pydata([(x,y,z) for y,z in pts for x in (-3.,3.)],[],
              [(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(pts)-1)])
        mesh.update()
        for f in mesh.polygons:f.use_smooth=True
        mesh.materials.append(m)
        place(bpy.data.objects.new('Wall',mesh),(0,0,0))

    # Instance the untouched GLB meshes. Local measurements do not change the originals.
    for row,(code,(parts,meta,mapping,count)) in enumerate(sources.items()):
        source=[(o,np.asarray(o.matrix_world,dtype=np.float64)) for o in parts]
        full=np.concatenate([coords(o.data)@tm[:3,:3].T+tm[:3,3] for o,tm in source])
        for o in parts:o.hide_render=True
        for k,angles in enumerate(VIEW if probe else [ITEMS[code][2]]):
            rot=matrix(angles)
            if posed:rot=rot@matrix(ITEMS[code][2])
            xyz=full@rot.T
            lo=xyz.min(0)
            hi=xyz.max(0)
            center=(lo+hi)*.5
            span=hi-lo
            if probe:
                measure=.89/max(span)
                target=np.array([k-2.5,0,(len(sources)-1)*.5-row])
            else:
                idx=int(code[-1])-1
                measure=.01*ITEMS[code][1]/(span[2] if code=='S03' else max(span))
                center[2]=lo[2]
                target=np.array([.622*(idx-1),0.,[.071,.078,.069][idx]])
                if code=='S02':target[2]+=.072
            xform=np.eye(4)
            xform[:3,:3]=rot*measure
            xform[:3,3]=target-center*measure
            for o,tm in source:
                obj=place(bpy.data.objects.new('View of '+code,o.data),(0,0,0))
                obj.matrix_world=Matrix((xform@tm).tolist())
    if probe:
        scene.render.resolution_x=1800
        scene.render.resolution_y=300*len(sources)
        camera((0,-11,.18),(0,0,0),6.)
        area((-2.5,-3,4),(0,0,0),5.,460,(1.,.92,.82))
        area((3,-2,1),(0,0,0),3.,218,(.77,.87,1.))
        area((.5,2,4),(0,0,0),5.,350,(1.,.8,.5))
        scene.render.filepath=str(LOGS/('Exhibit'+('Fit' if posed else '')+''.join(sources)+'.jpg'))
    else:
        scene.render.resolution_x=2100
        scene.render.resolution_y=930
        camera((0,-5,1.737),(0,0,.234),1.91)
        planes(finish('Ink ground',(.009,.019,.024),.11,.55))
        brass=finish('Brass',(.46,.245,.063),.79,.29)
        linen=finish('Inlaid peacock',(.016,.036,.036),.31,.54)
        slate=finish('Blue stone',(.017,.026,.035),.28,.38)
        for i in range(3):
            x=.622*(i-1)
            h=[.071,.078,.069][i]
            r=[.286,.28,.26][i]
            for base,height,rad,m in [(-.06,.023,r-.018,slate),(-.037,.004,r-.014,brass),
                (-.033,h+.009,r,slate),(h-.024,.003,r+.0003,brass),(h-.021,.021,r,linen)]:
                cylinder((x,0,base+.5*height),rad,height,m,min(.003,height*.35))
            bpy.ops.mesh.primitive_torus_add(major_radius=r-.012,minor_radius=.00072,
                    major_segments=120,minor_segments=8,location=(x,0,h+.00025))
            bpy.context.object.data.materials.append(brass)
        # Pair of fine brass ribs support the vertical split fish.
        for x in [-.132,.124]:
            cylinder((x,.019,.171),.0048,.191,brass,.00093)
            cylinder((x,.019,.085),.022,.014,brass,.002)
            cylinder((x,.019,.099),.009,.017,brass,.002)
        area((-.84,-.83,1.26),(-.21,.01,.15),1.19,38.,(1.,.836,.633))
        area((.98,-.31,.77),(.5,0,.27),.48,10.,(.67,.85,1.),1.67)
        area((0,.71,1.03),(.04,0,.16),1.93,48.,(1.,.729,.42),.16)
        area((.18,-1.56,.39),(0,0,.25),1.24,8.,(.704,.823,.95),.38)
        area((-.79,.43,.59),(-.65,0,.25),.54,6.,(.49,.86,1.),.42)
        scene.render.filepath=str(ROOT/'Previews'/'Objects.jpg')
    bpy.ops.render.render(write_still=True)

def main(args):
    chosen=[a for a in args if a in ITEMS] or list(LANDMARKS if '--landmarks' in args else EXHIBITS)
    try:
        import bpy
    except ImportError:
        for code in chosen:verify(code,ART/(code+'.study'))
        return
    assert not bpy.data.filepath,'Start Blender with factory defaults'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    posed='--inspect' in args
    probe='--probe' in args or posed
    render_only='--render-only' in args
    if render_only and tuple(chosen)!=EXHIBITS:raise ValueError('Use --inspect for landmark views')
    LOGS.mkdir(parents=True,exist_ok=True)
    for code in chosen:
        if not (ART/ITEMS[code][0]).is_file():raise FileNotFoundError(ITEMS[code][0])
    files=[ART/ITEMS[code][0] for code in chosen]
    original={p:sha256(p.read_bytes()).hexdigest() for p in files}
    sources={code:load_item(code) for code in chosen}
    if not (probe or render_only):
        for code,src in sources.items():export(code,src)
    if probe or render_only or (tuple(chosen)==EXHIBITS and '--no-render' not in args):
        display(sources,probe,posed)
    for p in files:
        assert sha256(p.read_bytes()).hexdigest()==original[p]
        print('Source preserved',p.name,original[p])
if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])


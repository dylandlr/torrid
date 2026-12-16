"""Blender 5.3 | service machine assembly and cross-engine rigid group bake."""
import bpy,sys,json,struct,hashlib,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
ROOT=Path(__file__).resolve().parents[1]
A=ROOT/'Art/Service'
ARGS=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
scratch=ROOT/'Saved'/'FoundryStudies' if ('--raw' in ARGS or '--trial' in ARGS) else None
OUT=scratch/'Rigged' if scratch else A/'Rigged'
SHOTS=scratch/'Previews' if scratch else ROOT/'Previews/Foundry'
DATA=scratch/'Data' if scratch else ROOT/'Content/Models/Works'
for folder in (OUT,SHOTS,DATA):folder.mkdir(exist_ok=True,parents=True)
ROWS={r['code']:r for r in json.loads((A/'Native/Index.json').read_text())}
# Circular cartridge axis, centre and available radius in shell coordinates.
MOUNTS={'Dew':((0,.26,.849),.260),'Sweep':((0,.032,.212),.162),
        'Porter':((0,-.018,.666),.154),'Mole':((0,.065,.317),.251)}
PALETTE={'brass':((.836,.46,.132),.87,.235),'iron':((.049,.061,.066),.79,.32),
         'steel':((.61,.62,.59),.865,.2),'copper':((.602,.182,.063),.80,.25),
         'jade':((.024,.31,.266),.45,.2),'ruby':((.50,.023,.009),.42,.17)}
F=240
SWAP=np.array([[0.,1.,0.],[1.,0.,0.],[0.,0.,1.]])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def empty(name):
    node=bpy.data.objects.new(name,None)
    bpy.context.scene.collection.objects.link(node)
    node.empty_display_size=.036
    return node
def metal(name):
    rgb,m,r=PALETTE[name]
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    for key,val in [('Base Color',(*rgb,1.)),('Metallic',m),('Roughness',r)]:
        shader.inputs[key].default_value=val
    mat.diffuse_color=(*rgb,1.)
    return mat
def drive(obj,key,index,expression):
    c=obj.driver_add(key,index) if index is not None else obj.driver_add(key)
    d=c.driver;d.type='SCRIPTED'
    v=d.variables.new();v.name='t';v.type='SINGLE_PROP'
    v.targets[0].id=MASTER;v.targets[0].data_path='["Phase"]'
    d.expression=expression
    return c
def collections(parent,name):
    bucket=bpy.data.collections.new(name)
    scene.collection.children.link(bucket)
    for node in [parent,*parent.children_recursive]:
        for c in list(node.users_collection):c.objects.unlink(node)
        bucket.objects.link(node)
    return bucket
def source(code):
    bpy.ops.import_scene.gltf(filepath=str(A/(code+'.glb')),import_pack_images=True)
    body,=[o for o in scene.objects if o.type=='MESH']
    bpy.context.view_layer.update()
    body.data.transform(body.matrix_world);body.matrix_world=Matrix.Identity(4)
    p=np.empty(3*len(body.data.vertices),'f')
    body.data.vertices.foreach_get('co',p)
    p=p.reshape(-1,3)
    span=ROWS[code]['cm']
    scale=span[2]*.01/np.ptp(p[:,2])
    assert np.allclose(np.ptp(p,axis=0)*scale*100,[span[1],span[0],span[2]],atol=.001)
    off=(p.min(0)+p.max(0))*.5;off[2]=p[:,2].min()
    body.data.transform(Matrix.Scale(float(scale),4)@Matrix.Translation(-Vector(off)))
    body.data.update()
    mat=body.data.materials[0]
    mat.name='Enamel / '+code
    color=A/'Alloy'/(code+'_Enamel.png')
    channel=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color']
    tex=channel.links[0].from_node
    assert tex.type=='TEX_IMAGE'
    done=set()
    for node in mat.node_tree.nodes:
        if node.type!='TEX_IMAGE':continue
        if node==tex:key='Enamel'
        elif any(link.to_node.type=='NORMAL_MAP' for link in node.outputs[0].links):key='Normal'
        else:key='MR'
        img=bpy.data.images.load(str(A/'Alloy'/(code+'_'+key+'.png')))
        if key!='Enamel':img.colorspace_settings.name='Non-Color'
        img.pack();node.image=img;done.add(key)
    assert done=={'Enamel','MR','Normal'},done
    body.name=code+' / shell'
    return body,mat,color
def arr(seq,key,n,typ='f'):
    data=np.empty(len(seq)*n,dtype=typ)
    seq.foreach_get(key,data)
    return data.reshape(-1,n)
def triangles(node):
    ev=node.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        if not len(mesh.loop_triangles):return
        matrix=np.asarray(ev.matrix_world)
        linear=matrix[:3,:3]
        corners=arr(mesh.loop_triangles,'loops',3,'i').ravel()
        ids=arr(mesh.loops,'vertex_index',1,'i').ravel()[corners]
        points=arr(mesh.vertices,'co',3)[ids]@linear.T+matrix[:3,3]
        normals=arr(mesh.corner_normals,'vector',3)[corners]@np.linalg.inv(linear)
        normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-10)
        p=points.reshape(-1,3,3)
        face=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        flip=(face*normals.reshape(-1,3,3).mean(1)).sum(1)<0
        # Interleaved vertex layout, in metres before serialization.
        rows=np.zeros((len(corners),17),'f')
        rows[:,:3]=points;rows[:,3:6]=normals
        rowmat=arr(mesh.loop_triangles,'material_index',1,'i').ravel()
        for slot in np.unique(rowmat):
            material=mesh.materials[slot] if len(mesh.materials) else metals['iron']
            use=rowmat==slot
            if material.name==finish.name:
                assert mesh.uv_layers.active
                mesh.calc_tangents()
                uv=arr(mesh.uv_layers.active.data,'uv',2)[corners]
                rows[:,6:8]=uv;rows[:,7]=1.-uv[:,1]
                tang=arr(mesh.loops,'tangent',3)[corners]@linear.T
                signs=arr(mesh.loops,'bitangent_sign',1)[corners,0]
                rows[:,12:15]=1.;rows[:,15:]=[.4,.5]
            else:
                rgb,m,r=PALETTE[material.name]
                rows[:,12:15]=rgb;rows[:,15:]=[r,m]
                tang=np.cross(np.where((abs(normals[:,2])<.91)[:,None],[0.,0.,1.],[1.,0.,0.]),normals)
                rows[:,6:8]=points[:,[0,2]]*4.
                signs=np.ones(len(corners))
            tang-=normals*(normals*tang).sum(1)[:,None]
            lengths=np.linalg.norm(tang,axis=1)
            bad=lengths<1.e-6
            if np.any(bad):
                nn=normals[bad]
                tang[bad]=np.cross(np.where((abs(nn[:,2])<.91)[:,None],[0.,0.,1.],[1.,0.,0.]),nn)
            rows[:,8:11]=tang/np.maximum(1e-10,np.linalg.norm(tang,axis=1,keepdims=True))
            rows[:,11]=np.where(signs<0.,-1.,1.)
            tri=rows.reshape(-1,3,17).copy()
            tri[flip]=tri[flip][:,[0,2,1],:]
            assert np.isfinite(tri).all()
            yield (0 if material.name==finish.name else 1),tri[use].reshape(-1,17).copy()
    finally:ev.to_mesh_clear()
def sample():
    objects=[o for o in scene.objects if o.type=='MESH']
    assert objects
    frames=[]
    for i in range(F+1):
        scene.frame_set(i)
        frames.append([np.array(o.matrix_world,dtype=float) for o in objects])
    scene.frame_set(0)
    delta=np.array(frames)@np.linalg.inv(frames[0])
    print('MOTION',len(objects),'loop error',abs(delta[-1]-delta[0]).max(),flush=True)
    for obj in scene.objects:
        if obj.animation_data:
            for c in obj.animation_data.drivers: assert c.driver.is_valid,(obj.name,c.driver.expression)
    if np.max(abs(delta[-1]-delta[0]))>.001:
        for i,o in enumerate(objects):
            if np.max(abs(delta[-1,i]-delta[0,i]))>.001:print('BAD LOOP',o.name)
        raise ValueError('nonperiodic rig')
    gears=set(clock.children_recursive)
    groups=[]
    for i,obj in enumerate(objects):
        for surface,p in triangles(obj):
            kind=2 if obj in gears else surface
            g=next((g for g in groups if g['kind']==kind and np.max(abs(g['poses']-delta[:,i]))<2.e-5),None)
            if g is None:
                g={'kind':kind,'poses':delta[:,i],'geometry':[],'names':[]}
                groups.append(g)
            g['geometry'].append(p);g['names'].append(obj.name)
    for g in groups:
        data=np.concatenate(g.pop('geometry'))
        g['verts'],ix=np.unique(data,axis=0,return_inverse=True)
        g['indices']=ix.astype('<u4').ravel()
        g['move']=np.max(abs(g['poses']-np.eye(4)))>1.e-5
    return groups
def trs(poses,convert,units):
    q=Matrix(np.eye(4));q3=Matrix(convert.tolist()).to_4x4()
    prev=None;track=[]
    for a in poses:
        world=q3@Matrix(a.tolist())@q3.transposed()
        p,r,s=world.decompose()
        if prev is not None and r.dot(prev)<0:r.negate()
        prev=r
        track.append([*(p*units),r.x,r.y,r.z,r.w,*s])
        assert max(abs(np.array(Matrix.LocRotScale(p,r,s))-np.array(world)).ravel())<.00015,'shear'
    return np.array(track,'<f4')
def binary(groups,code):
    dst=DATA/(code+'.train')
    c,r=MOUNTS[code]
    summary=[]
    with dst.open('wb') as f:
        f.write(struct.pack('<4sII4f',b'WK03',F,len(groups),*(SWAP@c*100),r*100))
        for g in groups:
            v=g['verts'].copy()
            v[:,:3]=v[:,:3]@SWAP*100;v[:,3:6]=v[:,3:6]@SWAP;v[:,8:11]=v[:,8:11]@SWAP
            f.write(struct.pack('<4i',g['kind'],len(v),len(g['indices']),int(g['move'])))
            f.write(v.astype('<f4').tobytes());f.write(g['indices'].tobytes())
            if g['move']:f.write(trs(g['poses'],SWAP,100.).tobytes())
            summary.append(dict(role=g['kind'],vertices=len(v),triangles=len(g['indices'])//3,animated=bool(g['move']),parts=g['names']))
    print('BAKED',code,'groups',len(groups),'tris',sum(g['triangles'] for g in summary),flush=True)
    return dict(groups=summary,sha=sha(dst),bytes=dst.stat().st_size)
def glb(groups,code,color):
    # Bake the same shaft-indexed motion into standard glTF node channels.
    # No runtime drivers or Blender extensions are needed to view the GLB.
    buf=bytearray()
    G={'asset':{'version':'2.0','generator':'Vey Foundry'},'scene':0,'scenes':[{'nodes':[0]}],
       'nodes':[{'name':code,'children':[1,2]},{'name':'Casing','children':[]},{'name':'Clockwork','children':[]}],
       'meshes':[],'materials':[],'images':[],'textures':[],'accessors':[],'bufferViews':[]}
    def view(data):
        while len(buf)%4:buf.append(0)
        G['bufferViews'].append({'buffer':0,'byteOffset':len(buf),'byteLength':len(data)})
        buf.extend(data);return len(G['bufferViews'])-1
    def acc(data,n,index=False):
        a=np.array(data,dtype='<u4' if index else '<f4').reshape(-1,n)
        info=dict(bufferView=view(a.tobytes()),type=['','SCALAR','VEC2','VEC3','VEC4'][n],
            count=len(a),componentType=5125 if index else 5126,min=a.min(0).tolist(),max=a.max(0).tolist())
        G['accessors'].append(info);return len(G['accessors'])-1
    for i,f in enumerate([color,*[A/'Alloy'/(code+'_'+k+'.png') for k in ['MR','Normal']]]):
        G['images'].append(dict(name=f.stem,bufferView=view(f.read_bytes()),mimeType='image/png'))
        G['textures'].append({'source':i})
    G['materials']=[dict(name='Painted shell',normalTexture={'index':2},pbrMetallicRoughness=dict(
        baseColorTexture={'index':0},metallicRoughnessTexture={'index':1}))]
    for name,(rgb,m,r) in PALETTE.items():
        G['materials'].append(dict(name=name,pbrMetallicRoughness=dict(baseColorFactor=[*rgb,1],metallicFactor=m,roughnessFactor=r)))
    anim={'name':'Wind and release','samplers':[],'channels':[]}
    times=acc(np.arange(F+1)/60.,1)
    cs=np.array([[1.,0.,0.],[0.,0.,1.],[0.,-1.,0.]])
    for j,g in enumerate(groups):
        v=g['verts'];ix=g['indices'].reshape(-1,3)
        attributes=dict(POSITION=acc(v[:,:3]@cs.T,3),NORMAL=acc(v[:,3:6]@cs.T,3))
        parts=[]
        if g['kind']==0:
            attributes.update(TEXCOORD_0=acc(v[:,6:8],2),TANGENT=acc(np.column_stack((v[:,8:11]@cs.T,-v[:,11])),4))
            parts.append(dict(attributes=attributes,indices=acc(ix,1,True),material=0))
        else:
            for k,(rgb,m,r) in enumerate(PALETTE.values(),1):
                use=np.max(abs(v[ix[:,0],12:15]-rgb),axis=1)<1.e-5
                if use.any():parts.append(dict(attributes=attributes,indices=acc(ix[use],1,True),material=k))
        assert sum(G['accessors'][p['indices']]['count'] for p in parts)==ix.size
        G['meshes'].append(dict(primitives=parts))
        idx=len(G['nodes'])
        G['nodes'].append(dict(name=g['names'][0],mesh=j))
        G['nodes'][2 if g['kind']==2 else 1]['children'].append(idx)
        if g['move']:
            track=trs(g['poses'],cs,1.)
            for path,s,e in [('translation',0,3),('rotation',3,7),('scale',7,10)]:
                x=track[:,s:e]
                if np.ptp(x,axis=0).max()<1.e-6:continue
                anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=idx,path=path)))
                anim['samplers'].append(dict(input=times,output=acc(x,e-s),interpolation='LINEAR'))
    if anim['channels']:G['animations']=[anim]
    while len(buf)%4:buf.append(0)
    G['buffers']=[{'byteLength':len(buf)}]
    js=json.dumps(G,separators=(',',':')).encode();js+=b' '*((-len(js))%4)
    fn=OUT/(code+'.glb')
    with fn.open('wb') as f:
        f.write(struct.pack('<4sIII4s',b'glTF',2,len(js)+len(buf)+28,len(js),b'JSON'))
        f.write(js);f.write(struct.pack('<I4s',len(buf),b'BIN\0'));f.write(buf)
    return dict(sha=sha(fn),channels=len(anim['channels']))
def studio(code):
    from math import radians
    from mathutils import Vector
    d,w,h=[v*.01 for v in ROWS[code]['cm']]
    c,r=MOUNTS[code]
    extent=max(d,w,h)
    scene.render.engine='CYCLES'
    scene.cycles.samples=12;scene.cycles.use_denoising=True
    scene.render.resolution_x=scene.render.resolution_y=1536
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.film_transparent=False
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.world=bpy.data.worlds.new('North light')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.46,.54,.67,1.)
    scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.168
    try:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='OPTIX';prefs.refresh_devices()
        for dev in prefs.devices:dev.use=dev.type=='OPTIX'
        if any(dev.use for dev in prefs.devices):scene.cycles.device='GPU'
    except Exception:pass
    deck=bpy.data.collections.new('03 / North light studio')
    scene.collection.children.link(deck)
    aim=Vector((0.,0.,h*.5))
    def look(o,at):o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
    def lamp(key,at,size,power,color):
        lamp=bpy.data.lights.new(key,'AREA')
        lamp.energy=power*extent**2;lamp.color=color;lamp.shape='DISK';lamp.size=size*extent
        o=bpy.data.objects.new(key,lamp);deck.objects.link(o)
        o.location=aim+Vector(at)*extent;look(o,aim)
    lamp('Silk',(-1.18,-1.55,1.95),1.07,{'Sweep':23,'Mole':38,'Porter':50,'Dew':52}[code],(1.,.96,.92))
    lamp('Bounce',(1.65,-1.32,.96),1.04,{'Sweep':8,'Mole':12,'Porter':15,'Dew':17}[code],(.78,.88,1.))
    lamp('Rim',(.75,1.08,1.58),1.02,47,(1.,.919,.79))
    lamp('Eye light',(-.45,-1.82,.18),.49,{'Sweep':7.5,'Mole':11,'Porter':15,'Dew':13}[code],(1.,.97,.94))
    mat=bpy.data.materials.new('Limewash');mat.use_nodes=True
    # The stock is matte limewash but the keylight falls away on a
    # long orthographic floor. Put the seamless tone on camera rays
    # only, leaving glossy bounce and contact light independent.
    tree=mat.node_tree
    node=tree.nodes.new
    wire=tree.links.new
    sh=tree.nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value=(.19,.18,.17,1.)
    occ=node('ShaderNodeAmbientOcclusion')
    occ.inputs['Distance'].default_value=extent*.36
    occ.samples=16
    power=node('ShaderNodeMath')
    power.operation='POWER'
    power.inputs[1].default_value=1.72
    wire(occ.outputs['AO'],power.inputs[0])
    paper=node('ShaderNodeEmission')
    tone={'Dew':1.79,'Sweep':1.12,'Porter':1.18,'Mole':1.14}[code]
    paper.inputs['Color'].default_value=(tone,tone*.99,tone*.975,1.)
    wire(power.outputs[0],paper.inputs['Strength'])
    soft=node('ShaderNodeAddShader')
    wire(paper.outputs[0],soft.inputs[0])
    wire(sh.outputs[0],soft.inputs[1])
    mix=node('ShaderNodeMixShader')
    path=node('ShaderNodeLightPath')
    wire(path.outputs['Is Camera Ray'],mix.inputs[0])
    wire(sh.outputs[0],mix.inputs[1])
    wire(soft.outputs[0],mix.inputs[2])
    wire(mix.outputs[0],tree.nodes.get('Material Output').inputs['Surface'])
    me=bpy.data.meshes.new('Ground')
    me.from_pydata([(x*extent,y*extent,-.0008) for x,y in [(-200,-200),(200,-200),(200,200),(-200,200)]],[],[(0,1,2,3)])
    floor=bpy.data.objects.new('Limewash',me);deck.objects.link(floor);me.materials.append(mat)
    camera=bpy.data.cameras.new('Portrait');camera.type='ORTHO'
    o=bpy.data.objects.new('Portrait',camera);deck.objects.link(o)
    scene.camera=o
    def frame(az,el,centre,span):
        th,ph=radians(az),radians(el)
        o.location=Vector(centre)+Vector((math.sin(th)*math.cos(ph),-math.cos(th)*math.cos(ph),math.sin(ph)))*extent*5.
        look(o,centre);camera.ortho_scale=span
    def pose():
        az,el={'Dew':(7,6),'Porter':(0,6.75),'Mole':(0,3),'Sweep':(31,14)}[code]
        vertices=[ob.matrix_world@v.co for ob in skin.children_recursive if ob.type=='MESH' for v in ob.data.vertices]
        frame(az,el,aim,extent)
        rot=o.rotation_euler.to_matrix()
        u=np.array([tuple(v) for v in vertices])@np.array(rot)
        m=Vector((u.min(0)+u.max(0))*.5)
        frame(az,el,rot@m,max(np.ptp(u,axis=0)[:2])*{'Dew':1.12,'Sweep':1.42,'Porter':1.11,'Mole':1.225}[code])
    pose()
    def photo(mode):
        scene.render.filepath=str(SHOTS/(code+mode+'.png'))
        bpy.ops.render.render(write_still=True)
    for screen in bpy.data.screens:
        for ar in screen.areas:
            if ar.type=='VIEW_3D':
                ar.spaces.active.region_3d.view_perspective='CAMERA'
                ar.spaces.active.overlay.show_overlays=False
                ar.spaces.active.shading.color_type='TEXTURE'
    for ob in scene.objects:ob.select_set(False)
    MASTER.select_set(True);bpy.context.view_layer.objects.active=MASTER
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(code+'.blend')),compress=True)
    if '--render' in ARGS:
        photo('')
        casing.hide_render=True;floor.hide_render=True
        scene.frame_set(33);frame(9,7,c,r*2.53)
        photo('Drive')
for code in ROWS:
    if set(ARGS)&set(ROWS) and code not in ARGS:continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.frame_start=0;scene.frame_end=F-1
    scene.render.fps=60
    MASTER=empty('01 / '+code+'   •   Winding shaft')
    MASTER['Phase']=0.
    MASTER.id_properties_ui('Phase').update(min=0.,max=math.tau*2,description='Winding angle, in radians')
    c=MASTER.driver_add('["Phase"]');c.driver.type='SCRIPTED';c.driver.expression='frame*pi/60'
    skin=empty('Casing');skin.parent=MASTER
    clock=empty('Gear cassette');clock.parent=MASTER
    metals={name:metal(name) for name in PALETTE}
    body,finish,color=source(code)
    if '--raw' in ARGS:body.parent=skin
    else:
        import works_clock
        if '--trial' not in ARGS:import works_shell
        works_shell.build(code,body,skin,metals,drive) if '--trial' not in ARGS else setattr(body,'parent',skin)
        works_clock.build(code,clock,*MOUNTS[code],metals,drive)
    casing=collections(skin,'01 / Casing   •   hide for mechanism')
    collections(clock,'02 / Gear cassette')
    scene.frame_set(0)
    if '--raw' not in ARGS:
        groups=sample()
        report=binary(groups,code)
        report['glb']=glb(groups,code,color)
        report['base']=sha(color);report['original']=sha(A/(code+'.glb'))
        (OUT/(code+'.json')).write_text(json.dumps(report,indent=2))
    studio(code)
    print('FOUNDRY OK',code,flush=True)

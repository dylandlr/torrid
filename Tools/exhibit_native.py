"""Build UE static mesh sources for the Ash Stairs props. Blender 5.3, factory startup.
Only the validated single-surface glTF profile is accepted. No baked vertex colour.
"""
import sys,struct,json,hashlib
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exhibit_exchange as ex
if '--cicada' in sys.argv:
    ex.ART=ex.ROOT/'Art'/'Sirocco'
    ex.ITEMS={'Cicada':('Cicada.glb',400.,(0,0,0),(.54,.4))}
flight='--flight' in sys.argv
if flight:
    ex.ART=ex.ROOT/'Art'/'Flight'
    ex.ITEMS={'Roost':('Roost.glb',157.,(0,0,0),(.54,.4))}
    for name in ('Carapace','WingL','WingR'):
        ex.ITEMS[name]=('../Sirocco/Cicada.glb',400.,(0,0,0),(.54,.4))
if '--service' in sys.argv:
    ex.ART=ex.ROOT/'Art'/'Service'
    limits={'Dew':(175,175,220),'Sweep':(71,77,60),'Porter':(88,85,160),'Mole':(82,94,72)}
    ex.ITEMS={k:(k+'.glb',box,(0,0,0),(.54,.4)) for k,box in limits.items()}
    ex.LANDMARKS.update(ex.ITEMS)
out=ex.ART/'Native'
out.mkdir(exist_ok=True)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def maps(code,path,m):
    buf=path.read_bytes()
    start=28+struct.unpack_from('<I',buf,12)[0]
    mat=m['materials'][0]
    p=mat['pbrMetallicRoughness']
    assert p.get('baseColorFactor',[1]*4)==[1]*4 and p.get('metallicFactor',1)==p.get('roughnessFactor',1)==1
    assert mat.get('alphaMode','OPAQUE')=='OPAQUE' and 'occlusionTexture' not in mat and 'emissiveTexture' not in mat
    assert mat['normalTexture'].get('scale',1)==1
    files={}
    for role,t in [('Base',p['baseColorTexture']),('Normal',mat['normalTexture']),('MR',p['metallicRoughnessTexture'])]:
        assert t.get('texCoord',0)==0 and not t.get('extensions')
        tex=m['textures'][t['index']]
        sm=m['samplers'][tex['sampler']] if 'sampler' in tex else {}
        assert sm.get('wrapS',10497)==sm.get('wrapT',10497)==10497
        view=m['bufferViews'][m['images'][tex['source']]['bufferView']]
        offset=start+view.get('byteOffset',0)
        data=buf[offset:offset+view['byteLength']]
        assert data[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack_from('>II',data,16)==(2048,2048)
        dst=out/f'T_Vey_{code}_{role}.png'
        dst.write_bytes(data)
        files[dst.name]=sha(dst)
    return files

def build(code):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path=ex.ART/ex.ITEMS[code][0]
    before=sha(path)
    objs,m,_,count=ex.load_item(code)
    assert len(m['materials'])==len(objs)==1 and count>0 and len(m['meshes'][0]['primitives'])==1
    split=flight and code!='Roost'
    files={} if split else maps(code,path,m)
    o=objs[0];me=o.data
    assert len(me.uv_layers)==1 and not me.color_attributes and len(me.polygons)==count
    loop=np.empty(count*3,'i');idx=np.empty_like(loop)
    me.loop_triangles.foreach_get('loops',loop);me.loop_triangles.foreach_get('vertices',idx)
    n=np.empty(len(me.loops)*3,'f');me.corner_normals.foreach_get('vector',n)
    uv=np.empty(len(me.loops)*2,'f');me.uv_layers[0].data.foreach_get('uv',uv)
    transform=ex.UE@ex.matrix(ex.ITEMS[code][2])@np.asarray(o.matrix_world)[:3,:]
    a=np.zeros((count*3,11),'f')
    a[:,:3]=ex.coords(me)[idx]@transform[:,:3].T+transform[:,3]
    a[:,3:6]=n.reshape(-1,3)[loop]@np.linalg.inv(transform[:,:3])
    a[:,3:6]/=np.maximum(1e-14,np.linalg.norm(a[:,3:6],axis=1)[:,None])
    a[:,6:8]=uv.reshape(-1,2)[loop]
    assert np.isfinite(a).all() and np.ptp(a[:,6:8],axis=0).min()>.25
    if code=='S05':a=ex.rooted(a)
    lo=a[:,:3].min(0);hi=a[:,:3].max(0)
    a[:,:3]-=[(lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5,lo[2]]
    a[:,:3]/=ex.fit_fraction(code,hi-lo)
    facing=ex.orientation(a)
    tri=a.reshape(-1,3,11)
    tri[facing>0]=tri[facing>0][:,[0,2,1]]
    valid=(np.abs(facing)>1.e-10)&(np.linalg.norm(tri[:,:,3:6],axis=2).min(1)>.5)
    a=np.ascontiguousarray(tri[valid].reshape(-1,11))
    assert len(a)>0 and (ex.orientation(a)<0).all()
    # Keep all original triangles and per-loop attributes. The brass shoulder
    # overlaps each wing root by one strip, like a shingled hinge.
    if split:
        t=a.reshape(-1,3,11)
        y=t[:,:,1]
        use={'Carapace':abs(y.mean(1))<=44.,'WingL':y.mean(1)<-42.,'WingR':y.mean(1)>42.}
        assert np.logical_or.reduce(list(use.values())).all()
        a=np.ascontiguousarray(t[use[code]].reshape(-1,11))
    # A migration check ties each existing placement to its old physical footprint.
    old=ex.ART/(code+'.study')
    if old.exists():
        v=np.fromfile(old,'<f4',offset=8).reshape(-1,11)
        assert len(a)==len(v) and np.allclose(a[:,:3],v[:,:3],atol=.001),code
    span=np.ptp(a[:,:3],axis=0)
    samples=a[np.linspace(0,len(a)-1,80).astype('i'),:8].copy()
    samples[:,7]=1-samples[:,7]
    # FBX uses cm here. Undo Unreal's right to left handed conversion before export.
    a[:,1]*=-1;a[:,4]*=-1
    pos,inds=np.unique(a[:,:3],axis=0,return_inverse=True)
    name='SM_Vey_'+code
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(pos.tolist(),[],inds.reshape(-1,3).tolist())
    mesh.update()
    layer=mesh.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv',np.ascontiguousarray(a[:,6:8]).ravel())
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    mesh.normals_split_custom_set(a[:,3:6].tolist())
    mesh.materials.append(bpy.data.materials.new('Vey_'+code))
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.context.scene.unit_settings.system='METRIC'
    bpy.context.scene.unit_settings.scale_length=.01
    target=out/(name+'.fbx')
    result=bpy.ops.export_scene.fbx(filepath=str(target),check_existing=False,use_selection=True,
        global_scale=1.,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'MESH'},use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,
        use_tspace=True,use_custom_props=False,embed_textures=False,path_mode='STRIP',bake_anim=False)
    assert 'FINISHED' in result and before==sha(path)
    files[target.name]=sha(target)
    print('VEY_NATIVE',code,count,len(a)//3,span,flush=True)
    return dict(code=code,source=ex.ITEMS[code][0],original=before,files=files,cm=span.tolist(),triangles=len(a)//3,
        probes=samples.tolist(),input=count)

assert not bpy.data.filepath
rows=[build(code) for code in ex.ITEMS]
(out/'Index.json').write_text(json.dumps(rows,indent=1),encoding='utf-8')
print('ALL NATIVE SOURCES',len(rows),sum(r['triangles'] for r in rows))

"""Build an additive first person skin in UE using the existing immutable bind."""
import unreal as ue
from pathlib import Path
import sys,os,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,save
base=Path(__file__).resolve().parents[1]/'Art'
variant=os.environ['TORRID_PALM']
assert variant in ('Reed','Shade','Trace','Spring','Ember')
mat.ART=base/'References/HandR/Maps'
mat.DEST=dest='/Game/Workshop/Rill/'+variant
src=base/'Rill'/variant
name='SK_'+variant
path=src/(name+'.fbx')
report=json.loads((src/'Fit.json').read_text())
assert hashlib.sha256(path.read_bytes()).hexdigest()==report['fbx']
assert not any(item['pairs'] for item in report['motion'].values())
if variant in ('Trace','Spring','Ember'):
    sweep=json.loads((base.parent/'Saved/Studio/Rill'/(variant+'Sweep.json')).read_text())
    assert sum(len(x) for x in sweep.values())==112 and not any(y for x in sweep.values() for y in x.values())
verify='-checkpalm' in ue.SystemLibrary.get_command_line().lower()
if not verify and not ED.does_directory_exist(dest):ED.make_directory(dest)
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj

def fbx(name,path,bind=None):
    target=dest+'/'+name
    kind=ue.SkeletalMesh if name.startswith('SK_') else ue.AnimSequence
    if ED.does_asset_exist(target) or verify:return read(target,kind)
    opt=ue.FbxImportUI()
    skin=kind==ue.SkeletalMesh
    props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,
        import_mesh=skin,import_animations=not skin,create_physics_asset=False,
        import_materials=False,import_textures=False,override_full_name=True,
        mesh_type_to_import=(ue.FBXImportType.FBXIT_SKELETAL_MESH if skin else ue.FBXImportType.FBXIT_ANIMATION))
    if skin:
        if bind:props(opt,skeleton=bind)
        obj=opt.get_editor_property('skeletal_mesh_import_data')
        props(obj,vertex_color_import_option=ue.VertexColorImportOption.REPLACE,import_morph_targets=False,
              normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,
              convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
    else:
        props(opt,skeleton=bind)
        obj=opt.get_editor_property('anim_sequence_import_data')
        props(obj,use_default_sample_rate=False,custom_sample_rate=60,remove_redundant_keys=False,
              import_bone_tracks=True,convert_scene=True,convert_scene_unit=True)
    job=props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=dest,destination_name=name,
              factory=ue.FbxFactory(),automated=True,replace_existing=False,save=True,options=opt)
    TOOLS.import_asset_tasks([job])
    ue.log('TORRID_ARMS_LOAD '+name+' '+str([i.get_name() for i in job.get_objects()]))
    return read(target,kind)



skeleton=read('/Game/Workshop/FirstPerson/SK_Hands',ue.SkeletalMesh).get_editor_property('skeleton')
tex={}
for tag,comp in [('Albedo',TC.TC_BC7),('Normal',TC.TC_NORMALMAP),('Roughness',TC.TC_MASKS)]:
    if verify:t=read(dest+'/'+tag,ue.Texture2D)
    else:
        t=mat.texture(tag+'.png',comp)
        props(t,srgb=tag=='Albedo',max_texture_size=4096,lod_bias=0)
        if tag=='Normal':props(t,flip_green_channel=True)
        save(t)
    assert t.blueprint_get_size_x()==t.blueprint_get_size_y()==4096
    assert t.get_editor_property('srgb')==(tag=='Albedo')
    if tag=='Normal':assert t.get_editor_property('flip_green_channel')
    tex[tag]=t
usage=ue.MaterialUsage.MATUSAGE_SKELETAL_MESH
if not verify:
    m=mat.Material('M_Palm')
    mode=ue.MaterialSamplerType
    m.outputs[MP.MP_BASE_COLOR]=m.node('TextureSample',-780,-360,texture=tex['Albedo'])
    if variant in ('Spring','Ember'):
        dust=m.node('VertexColor',-790,-670)
        m.outputs[MP.MP_BASE_COLOR]=m.binary('Multiply',-360,-410,m.outputs[MP.MP_BASE_COLOR],dust)
    m.outputs[MP.MP_NORMAL]=m.node('TextureSample',-780,360,texture=tex['Normal'],sampler_type=mode.SAMPLERTYPE_NORMAL)
    r=m.node('TextureSample',-780,0,texture=tex['Roughness'],sampler_type=mode.SAMPLERTYPE_MASKS)
    m.outputs[MP.MP_ROUGHNESS]=m.channel(r,-380,10,'r')
    m.outputs[MP.MP_SPECULAR]=m.node('Constant',-380,-150,r=.32)
    m.commit()
    GRAPH.set_base_material_usage(m.asset,usage,True)
    props(m.asset,two_sided=False)
    save(m.asset)
surface=read(dest+'/M_Palm',ue.Material)
assert GRAPH.has_material_usage(surface,usage)
if verify:
    assert not GRAPH.recompile_material(surface)
    assert set(GRAPH.get_material_used_textures(surface))==set(tex.values())
mesh=fbx(name,path,skeleton)
assert mesh.get_editor_property('skeleton')==skeleton
c=ue.SkeletalMeshComponent()
c.set_skinned_asset_and_update(mesh)
assert c.get_num_bones()==51,c.get_num_bones()
slots=mesh.get_editor_property('materials')
assert len(slots)==1
if verify:assert slots[0].get_editor_property('material_interface')==surface
else:
    slots[0]=props(slots[0].copy(),material_interface=surface)
    props(mesh,materials=slots)
    save(mesh)
ue.log('RILL OK '+variant+' 51 bones, three 4K maps')

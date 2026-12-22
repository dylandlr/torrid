"""Import the rebuilt golden heron: SK_Heron, its clips and 4K surface into /Game/Workshop/Heron.

Run through Tools/ImportHeron.ps1. -VerifyHeron re-reads saved assets and recompiles the materials.
The import is receipt-guarded like the player editions: Art/Heron/Verified.json must match the files.
"""
import unreal as ue
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,wire,save
dest=mat.DEST='/Game/Workshop/Heron'
base=mat.ART/'Heron'
man=json.loads((base/'Heron.json').read_text())
cmd=ue.SystemLibrary.get_command_line().lower()
verify='-verifyheron' in cmd
if not verify and not ED.does_directory_exist(dest):ED.make_directory(dest)
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj
signature={k:hashlib.sha256((base/(k+'.fbx')).read_bytes()).hexdigest() for k in man['assets']}
for k,v in man['assets'].items():assert signature[k]==v['sha'],k
for k in ('T_Heron_Base.png','T_Heron_Normal.png','T_Heron_MR.png','Heron.json'):
    signature[k]=hashlib.sha256((base/k).read_bytes()).hexdigest()
receipt=base/'Verified.json';pending=base/'Pending.json'
if receipt.exists() or pending.exists():
    assert signature==json.loads((receipt if receipt.exists() else pending).read_text()),'Changed heron sources need a fresh namespace'
elif not verify:pending.write_text(json.dumps(signature))
else:raise RuntimeError('No import receipt')

def fbx(name,bind=None):
    target=dest+'/'+name
    kind=ue.SkeletalMesh if name.startswith('SK_') else ue.AnimSequence
    if ED.does_asset_exist(target) or verify:return read(target,kind)
    opt=ue.FbxImportUI();skin=kind==ue.SkeletalMesh
    props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,import_mesh=skin,import_animations=not skin,
          create_physics_asset=False,import_materials=False,import_textures=False,override_full_name=True,
          mesh_type_to_import=(ue.FBXImportType.FBXIT_SKELETAL_MESH if skin else ue.FBXImportType.FBXIT_ANIMATION))
    if skin:
        obj=opt.get_editor_property('skeletal_mesh_import_data')
        props(obj,vertex_color_import_option=ue.VertexColorImportOption.REPLACE,import_morph_targets=False,
              normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
    else:
        props(opt,skeleton=bind)
        obj=opt.get_editor_property('anim_sequence_import_data')
        props(obj,use_default_sample_rate=False,custom_sample_rate=man['fps'],remove_redundant_keys=False,import_bone_tracks=True,convert_scene=True,convert_scene_unit=True)
    job=props(ue.AssetImportTask(),filename=(base/(name+'.fbx')).as_posix(),destination_path=dest,destination_name=name,
              factory=ue.FbxFactory(),automated=True,replace_existing=False,save=True,options=opt)
    TOOLS.import_asset_tasks([job])
    return read(target,kind)

USAGE=(ue.MaterialUsage.MATUSAGE_SKELETAL_MESH,)
maps={}
for role,kind in (('Base',TC.TC_BC7),('MR',TC.TC_MASKS),('Normal',TC.TC_NORMALMAP)):
    name='T_Heron_'+role
    if verify or ED.does_asset_exist(dest+'/'+name):t=read(dest+'/'+name,ue.Texture2D)
    else:
        t=mat.texture('Heron/'+name+'.png',kind)
        props(t,srgb=role=='Base',max_texture_size=4096,lod_bias=0,never_stream=True,
              lod_group=ue.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if kind==TC.TC_NORMALMAP else ue.TextureGroup.TEXTUREGROUP_CHARACTER)
        if role=='Normal':props(t,flip_green_channel=False)
        save(t)
    assert t.blueprint_get_size_x()==4096==t.blueprint_get_size_y(),name
    assert t.get_editor_property('srgb')==(role=='Base')
    maps[role]=t
def surface(tag,fn):
    name='M_Heron_'+tag
    if not verify:
        m=mat.Material(name)
        for y,role in enumerate(('Base','MR','Normal')):
            m.outputs.setdefault('_samples',{})[role]=m.node('TextureSample',-1020,-300+y*370,texture=maps[role])
        samples=m.outputs.pop('_samples')
        fn(m,samples)
        for usage in USAGE:GRAPH.set_base_material_usage(m.asset,usage,True)
        m.commit()
    s=read(dest+'/'+name,ue.Material)
    assert all(GRAPH.has_material_usage(s,u) for u in USAGE)
    if verify:assert not GRAPH.recompile_material(s)
    return s
def metal(m,t):
    m.outputs[MP.MP_BASE_COLOR]=t['Base'];m.outputs[MP.MP_NORMAL]=t['Normal']
    m.outputs[MP.MP_AMBIENT_OCCLUSION]=m.channel(t['MR'],-560,-40,'r')
    m.outputs[MP.MP_ROUGHNESS]=m.channel(t['MR'],-560,140,'g')
    m.outputs[MP.MP_METALLIC]=m.channel(t['MR'],-560,320,'b')
    m.outputs[MP.MP_SPECULAR]=m.node('Constant',-320,500,r=.5)
def glass(m,t):
    props(m.asset,blend_mode=ue.BlendMode.BLEND_TRANSLUCENT,translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    m.outputs[MP.MP_BASE_COLOR]=m.binary('Multiply',-560,-300,t['Base'],.7)
    m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-320,-80,r=.05)
    m.outputs[MP.MP_SPECULAR]=m.node('Constant',-320,80,r=.6)
    coat=m.node('Fresnel',-760,260,exponent=5.,base_reflect_fraction=.04)
    m.outputs[MP.MP_OPACITY]=m.binary('Add',-320,260,m.binary('Multiply',-540,260,coat,.5),.7)
    # The eye fills as the market alert rises: Alert 0..1 drives a cerulean core.
    alert=m.node('ScalarParameter',-900,560,parameter_name='Alert',default_value=0.)
    glow=m.binary('Multiply',-560,560,alert,m.rgb(-800,700,(.9,2.4,6.)))
    m.outputs[MP.MP_EMISSIVE_COLOR]=glow
def core(m,t):
    m.outputs[MP.MP_BASE_COLOR]=m.rgb(-560,-300,(.05,.12,.3))
    m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-320,-80,r=.3)
    alert=m.node('ScalarParameter',-900,560,parameter_name='Alert',default_value=0.)
    lit=m.binary('Add',-700,560,m.binary('Multiply',-880,460,alert,14.),.35)
    m.outputs[MP.MP_EMISSIVE_COLOR]=m.binary('Multiply',-420,560,lit,m.rgb(-700,720,(.3,.65,1.)))
palette={'Gold':surface('Gold',metal),'Iron':surface('Iron',metal),'Verdigris':surface('Verdigris',metal),
         'Sapphire':surface('Sapphire',glass),'Glow':surface('Glow',core)}
mesh=fbx('SK_Heron')
skeleton=mesh.get_editor_property('skeleton')
component=ue.SkeletalMeshComponent();component.set_skinned_asset_and_update(mesh)
assert component.get_num_bones()==len(man['bones']),component.get_num_bones()
assert {str(component.get_bone_name(j)) for j in range(component.get_num_bones())}==set(man['bones'])
slots=mesh.get_editor_property('materials')
assert len(slots)==len(man['slots']),len(slots)
for j,slot in enumerate(slots):
    tag=str(slot.get_editor_property('material_slot_name')).split('.')[0]
    assert tag in palette,tag
    if verify:assert slot.get_editor_property('material_interface')==palette[tag],tag
    else:
        val=slot.copy();props(val,material_interface=palette[tag]);slots[j]=val
if not verify:props(mesh,materials=slots);save(mesh);save(skeleton)
for k,v in man['assets'].items():
    if not k.startswith('A_'):continue
    anim=fbx(k,skeleton)
    assert anim.get_editor_property('skeleton')==skeleton,k
    if not verify and k.removeprefix('A_Heron_') in ('Takeoff','Flap','Glide','Land'):
        # Flight clips carry authored root travel. Lock the root for direct playback and keep the travel extractable.
        props(anim,enable_root_motion=True,root_motion_root_lock=ue.RootMotionRootLock.ANIM_FIRST_FRAME)
    assert abs(anim.get_play_length()-(v['frames']-1)/man['fps'])<.002,(k,anim.get_play_length())
    if not verify:save(anim)
    ue.log('HERON_CLIP '+k+' '+str(anim.get_play_length()))
if verify:
    receipt.write_text(json.dumps(signature,indent=2))
    if pending.exists():pending.unlink()
ue.log('HERON_OK '+str(len(man['assets'])))

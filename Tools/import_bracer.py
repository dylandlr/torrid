"""Bring the first-person sleeve with Oakum's strapped leather bracer into the ThenarHands plugin as SK_CuffsBracer.

The bracer, lining and trim wear his own materials, which it only reads. The cloth gets its own material: the same maps
with two painted-in marks taken out. It saves nothing in /Game, and refuses to stand in for an asset made from other
files. -CheckBracer opens the finished assets and checks them without saving.
"""
import unreal as ue
from pathlib import Path
import sys,json,hashlib,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,save as keep
src=Path(__file__).resolve().parents[1]/'Art/Cuffs/Bracer'
out='/ThenarHands/Bracer';name='SK_CuffsBracer';target=out+'/'+name;cloth='M_Bracer_Cloth'
CLOCK='/Game/Workshop/Player/OakumClock/M_';COAT='/Game/Workshop/Player/OakumLeather/M_'
worn={'OC_Citizen':out+'/'+cloth,'OC_Edge':CLOCK+'OC_Edge','OC_Soot':CLOCK+'OC_Soot','OL_Buff':COAT+'OL_Buff',
    'OL_Espresso':COAT+'OL_Espresso','OL_Ecru':COAT+'OL_Ecru','OL_Brightbrass':COAT+'OL_Brightbrass'}
maps={'T_Bracer_Pigment':(TC.TC_BC7,ue.MaterialSamplerType.SAMPLERTYPE_COLOR),'T_Bracer_Grain':(TC.TC_NORMALMAP,ue.MaterialSamplerType.SAMPLERTYPE_NORMAL),
    'T_Bracer_ORM':(TC.TC_MASKS,ue.MaterialSamplerType.SAMPLERTYPE_MASKS)}
verify='-checkbracer' in ue.SystemLibrary.get_command_line().lower()
ue.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/ThenarHands','/Game/Workshop/Player'],True)
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,obj))
    return obj
def save(asset):
    if not asset.get_path_name().startswith('/ThenarHands/'):raise RuntimeError('Refused to save '+asset.get_path_name())
    keep(asset)
mat.DEST=out;mat.save=save
def same(asset,digest):
    if ED.get_metadata_tag(asset,'TorridSource')!=digest:
        raise RuntimeError(asset.get_path_name()+' was made from a different file. Delete that asset and import again.')
# Everything that could stop the run is checked before anything is made.
missing=[p for p in worn.values() if p.startswith('/Game/') and not ED.does_asset_exist(p)]
if missing:raise RuntimeError('Missing '+', '.join(missing))
skeleton=read('/Game/Workshop/FirstPerson/SK_Hands',ue.SkeletalMesh).get_editor_property('skeleton')
files={name:name+'.fbx',**{n:n+'.png' for n in maps}}
# The check can run where the files are gone. Where they are there, the assets have to be made from them.
if not verify or (src/'Bracer.json').exists():
    want=json.loads((src/'Bracer.json').read_text())['files']
    digests={n:hashlib.sha256((src/f).read_bytes()).hexdigest() for n,f in files.items()}
    assert digests=={n:want[f] for n,f in files.items()},'The files are not the ones the fit reported'
    for n,d in digests.items():
        if ED.does_asset_exist(out+'/'+n):same(ED.load_asset(out+'/'+n),d)
editor=ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
keys=dict(use_full_precision_u_vs=True,use_high_precision_tangent_basis=True,recompute_normals=False,recompute_tangents=False)
if not verify:
    if not ED.does_directory_exist(out) and not ED.make_directory(out):raise RuntimeError('The ThenarHands plugin is not mounted')
    for n,(kind,_) in maps.items():
        if ED.does_asset_exist(out+'/'+n):continue
        TOOLS.import_asset_tasks([props(ue.AssetImportTask(),filename=(src/files[n]).as_posix(),destination_path=out,destination_name=n,
            factory=ue.TextureFactory(),automated=True,replace_existing=False,save=False)])
        t=props(read(out+'/'+n,ue.Texture2D),compression_settings=kind,srgb=n=='T_Bracer_Pigment',flip_green_channel=n=='T_Bracer_Grain',
            lod_group=ue.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if n=='T_Bracer_Grain' else ue.TextureGroup.TEXTUREGROUP_CHARACTER)
        ED.set_metadata_tag(t,'TorridSource',digests[n]);save(t)
    if not ED.does_asset_exist(out+'/'+cloth):
        # The values of the coat's own cloth: specular .33, normal strength .68, G roughness, B metallic.
        m=mat.Material(cloth)
        rgb,n,orm=[m.node('TextureSample',-1200,y,texture=read(out+'/'+t,ue.Texture2D),sampler_type=mode) for (t,(_,mode)),y in zip(maps.items(),(-600,300,-100))]
        bend=m.node('LinearInterpolate',-600,300,const_alpha=.68)
        mat.wire(m.rgb(-1200,560,(0,0,1)),bend,'A');mat.wire(n,bend,'B')
        m.outputs={MP.MP_BASE_COLOR:rgb,MP.MP_NORMAL:bend,MP.MP_ROUGHNESS:m.channel(orm,-700,-100,'g'),MP.MP_METALLIC:m.channel(orm,-700,60,'b'),
            MP.MP_SPECULAR:m.node('Constant',-400,-250,r=.33)}
        GRAPH.set_base_material_usage(m.asset,ue.MaterialUsage.MATUSAGE_SKELETAL_MESH,True)
        m.commit()
        save(props(m.asset,two_sided=False))
    if not ED.does_asset_exist(target):
        opt=ue.FbxImportUI()
        props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,import_mesh=True,import_animations=False,
            create_physics_asset=False,import_materials=False,import_textures=False,override_full_name=True,
            mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH,skeleton=skeleton)
        props(opt.get_editor_property('skeletal_mesh_import_data'),import_morph_targets=False,
            normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,
            convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
        TOOLS.import_asset_tasks([props(ue.AssetImportTask(),filename=(src/files[name]).as_posix(),destination_path=out,destination_name=name,
            factory=ue.FbxFactory(),automated=True,replace_existing=False,save=False,options=opt)])
        mesh=read(target,ue.SkeletalMesh)
        cfg=editor.get_lod_build_settings(mesh,0);props(cfg,**keys);editor.set_lod_build_settings(mesh,0,cfg)
        slots=mesh.get_editor_property('materials')
        for i,s in enumerate(slots):
            # Blender numbers a name it already has: OC_Citizen.001 arrives as OC_Citizen_001.
            tag=re.sub(r'_\d{3}$','',str(s.get_editor_property('material_slot_name')))
            slots[i]=props(s.copy(),material_slot_name=tag,material_interface=read(worn[tag],ue.Material))
        props(mesh,materials=slots)
        ED.set_metadata_tag(mesh,'TorridSource',digests[name]);save(mesh)
mesh=read(target,ue.SkeletalMesh)
assert mesh.get_editor_property('skeleton')==skeleton
cfg=editor.get_lod_build_settings(mesh,0)
for k,v in keys.items():assert cfg.get_editor_property(k)==v,k
have={str(s.get_editor_property('material_slot_name')):s.get_editor_property('material_interface').get_path_name().split('.')[0] for s in mesh.get_editor_property('materials')}
assert have==worn,(have,worn)
for n,(kind,_) in maps.items():
    t=read(out+'/'+n,ue.Texture2D)
    assert t.blueprint_get_size_x()==t.blueprint_get_size_y()==4096 and t.get_editor_property('compression_settings')==kind,n
    assert t.get_editor_property('srgb')==(n=='T_Bracer_Pigment') and t.get_editor_property('flip_green_channel')==(n=='T_Bracer_Grain'),n
surface=read(out+'/'+cloth,ue.Material)
assert GRAPH.has_material_usage(surface,ue.MaterialUsage.MATUSAGE_SKELETAL_MESH)
if verify:
    assert {t.get_name() for t in GRAPH.get_material_used_textures(surface)}==set(maps)
    assert not GRAPH.recompile_material(surface)
part=ue.SkeletalMeshComponent();part.set_skinned_asset_and_update(mesh)
assert part.get_num_bones()==51
ue.log('BRACER_OK '+target)

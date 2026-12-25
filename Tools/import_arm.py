"""Bring the arm with the following sleeve into the ThenarHands plugin as SK_CuffsArm.

The mesh gets a skeleton of its own: its 552 cloth bones have no business on the hands' shared one. It wears the materials of
SK_CuffsBracer and SK_Thenar, which it only reads. It saves nothing in /Game, and refuses to stand in for an asset made from
another FBX. -CheckArm opens the finished asset and checks it without saving.
"""
import unreal as ue
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from materials import ED,TOOLS,props,save as keep
src=Path(__file__).resolve().parents[1]/'Art/Cuffs/Arm'
out='/ThenarHands/Arm';name='SK_CuffsArm';target=out+'/'+name;BONES=603
bracer,hand='/ThenarHands/Bracer/SK_CuffsBracer','/ThenarHands/Hand/SK_Thenar'
leather=['OC_Citizen','OC_Edge','OC_Soot','OL_Brightbrass','OL_Buff','OL_Ecru','OL_Espresso']
verify='-checkarm' in ue.SystemLibrary.get_command_line().lower()
ue.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/ThenarHands','/Game/Workshop/Player'],True)
def read(path):
    mesh=ED.load_asset(path)
    if not isinstance(mesh,ue.SkeletalMesh):raise ValueError((path,mesh))
    return mesh
def save(asset):
    if not asset.get_path_name().startswith('/ThenarHands/'):raise RuntimeError('Refused to save '+asset.get_path_name())
    keep(asset)
def worn(mesh):
    return {str(s.get_editor_property('material_slot_name')):s.get_editor_property('material_interface') for s in mesh.get_editor_property('materials')}
missing=[p for p in(bracer,hand) if not ED.does_asset_exist(p)]
if missing:raise RuntimeError('Import these first: '+', '.join(missing))
want=worn(read(bracer))
if sorted(want)!=leather or not all(want.values()):raise RuntimeError((bracer,'does not wear',leather,want))
palm=list(worn(read(hand)).values())
if len(palm)!=1 or not palm[0]:raise RuntimeError((hand,'should wear one material',palm))
want['M_Palm']=palm[0]
for s in('OC_Edge','OC_Soot'):del want[s]   # nothing on the new cuff wears them, and the importer drops empty slots
shared=read(hand).get_editor_property('skeleton')
editor=ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
keys=dict(use_full_precision_u_vs=True,use_high_precision_tangent_basis=True,recompute_normals=False,recompute_tangents=False)
path=src/(name+'.fbx')
# The check can run where the FBX is gone. Where it is there, the asset has to be made from it.
if verify and path.exists() and ED.get_metadata_tag(read(target),'TorridFbx')!=hashlib.sha256(path.read_bytes()).hexdigest():
    raise RuntimeError(target+' was made from a different FBX.')
if not verify:
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest==json.loads((src/'Arm.json').read_text())['fbx'],'The FBX is not the one the fit reported'
    if not ED.does_directory_exist(out) and not ED.make_directory(out):raise RuntimeError('The ThenarHands plugin is not mounted')
    if ED.does_asset_exist(target):
        if ED.get_metadata_tag(read(target),'TorridFbx')!=digest:
            raise RuntimeError(target+' was made from a different FBX. Delete that asset and its skeleton and import again.')
    else:
        opt=ue.FbxImportUI()
        # No skeleton given: the importer makes SK_CuffsArm_Skeleton beside the mesh.
        props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,import_mesh=True,import_animations=False,
            create_physics_asset=False,import_materials=False,import_textures=False,override_full_name=True,
            mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH)
        props(opt.get_editor_property('skeletal_mesh_import_data'),import_morph_targets=False,
            normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,
            convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
        TOOLS.import_asset_tasks([props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=out,destination_name=name,
            factory=ue.FbxFactory(),automated=True,replace_existing=False,save=False,options=opt)])
        mesh=read(target)
        cfg=editor.get_lod_build_settings(mesh,0);props(cfg,**keys);editor.set_lod_build_settings(mesh,0,cfg)
        made=mesh.get_editor_property('materials')
        for i,s in enumerate(made):made[i]=props(s.copy(),material_interface=want[str(s.get_editor_property('material_slot_name'))])
        props(mesh,materials=made)
        ED.set_metadata_tag(mesh,'TorridFbx',digest)
        save(mesh.get_editor_property('skeleton'));save(mesh)
mesh=read(target);skeleton=mesh.get_editor_property('skeleton')
assert skeleton and skeleton!=shared,'The cloth bones must stay off the shared skeleton'
assert skeleton.get_path_name().startswith('/ThenarHands/Arm/'),skeleton.get_path_name()
cfg=editor.get_lod_build_settings(mesh,0)
for k,v in keys.items():assert cfg.get_editor_property(k)==v,k
assert worn(mesh)==want,(worn(mesh),want)
part=ue.SkeletalMeshComponent();part.set_skinned_asset_and_update(mesh)
assert part.get_num_bones()==BONES,part.get_num_bones()
ue.log('ARM_OK '+target)

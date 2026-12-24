"""Bring the corduroy sleeve refitted to the Thenar hand into the ThenarHands plugin as SK_CuffsThenar.

It wears the materials of the edition's own sleeve, which it only reads. It saves nothing in /Game, and refuses to
stand in for an asset made from another FBX. -CheckCuffs opens the finished asset and checks it without saving.
"""
import unreal as ue
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from materials import ED,TOOLS,props,save
src=Path(__file__).resolve().parents[1]/'Art/Cuffs/Thenar'
out='/ThenarHands/Sleeve';name='SK_CuffsThenar';target=out+'/'+name
donors=['/Game/Workshop/Player/OakumLeather/SK_Rigger_Cuffs','/Game/Workshop/Player/OakumClock/SK_Rigger_Cuffs']
slots=['OC_Citizen','OC_Edge','OC_Soot']
verify='-checkcuffs' in ue.SystemLibrary.get_command_line().lower()
# A commandlet's asset registry may not have looked in the plugin yet, and then an asset that is there seems missing.
ue.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/ThenarHands','/Game/Workshop/Player'],True)
def read(path):
    mesh=ED.load_asset(path)
    if not isinstance(mesh,ue.SkeletalMesh):raise ValueError((path,mesh))
    return mesh
def worn(mesh):
    return {str(s.get_editor_property('material_slot_name')):s.get_editor_property('material_interface') for s in mesh.get_editor_property('materials')}
donor=next((p for p in donors if ED.does_asset_exist(p)),None)
if not donor:raise RuntimeError('The edition sleeve is missing: '+', '.join(donors))
cloth=worn(read(donor))
if sorted(cloth)!=slots or not all(cloth.values()):raise RuntimeError((donor,'does not wear',slots,cloth))
skeleton=read('/Game/Workshop/FirstPerson/SK_Hands').get_editor_property('skeleton')
editor=ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
keys=dict(use_full_precision_u_vs=True,use_high_precision_tangent_basis=True,recompute_normals=False,recompute_tangents=False)
path=src/(name+'.fbx')
# The check can run where the FBX is gone. Where it is there, the asset has to be made from it.
if verify and path.exists() and ED.get_metadata_tag(read(target),'TorridFbx')!=hashlib.sha256(path.read_bytes()).hexdigest():
    raise RuntimeError(target+' was made from a different FBX.')
if not verify:
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest==json.loads((src/'Cuffs.json').read_text())['fbx']
    if not ED.does_directory_exist(out) and not ED.make_directory(out):raise RuntimeError('The ThenarHands plugin is not mounted')
    if ED.does_asset_exist(target):
        if ED.get_metadata_tag(read(target),'TorridFbx')!=digest:
            raise RuntimeError(target+' was made from a different FBX. Delete that asset and import again.')
    else:
        opt=ue.FbxImportUI()
        props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,import_mesh=True,import_animations=False,
            create_physics_asset=False,import_materials=False,import_textures=False,override_full_name=True,
            mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH,skeleton=skeleton)
        props(opt.get_editor_property('skeletal_mesh_import_data'),import_morph_targets=False,
            normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,
            convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
        TOOLS.import_asset_tasks([props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=out,destination_name=name,
            factory=ue.FbxFactory(),automated=True,replace_existing=False,save=False,options=opt)])
        mesh=read(target)
        cfg=editor.get_lod_build_settings(mesh,0);props(cfg,**keys);editor.set_lod_build_settings(mesh,0,cfg)
        made=mesh.get_editor_property('materials')
        for i,s in enumerate(made):made[i]=props(s.copy(),material_interface=cloth[str(s.get_editor_property('material_slot_name'))])
        props(mesh,materials=made)
        ED.set_metadata_tag(mesh,'TorridFbx',digest)
        if not mesh.get_path_name().startswith('/ThenarHands/'):raise RuntimeError('Refused to save '+mesh.get_path_name())
        save(mesh)
mesh=read(target)
assert mesh.get_editor_property('skeleton')==skeleton
cfg=editor.get_lod_build_settings(mesh,0)
for k,v in keys.items():assert cfg.get_editor_property(k)==v,k
assert worn(mesh)==cloth,(worn(mesh),cloth)
part=ue.SkeletalMeshComponent();part.set_skinned_asset_and_update(mesh)
assert part.get_num_bones()==51
ue.log('CUFFS_OK '+target+' wearing '+donor)

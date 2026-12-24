"""Bring the hands with joints that keep their shape into the ThenarHands plugin as SK_ThenarFlex.

The mesh gets a skeleton of its own: it may carry 28 helper bones, which have no business on the hands' shared one. It wears the material of
SK_Thenar, which stays as the leader. The material may get the usage flag for morph targets, or the corrective shapes would not
be drawn; nothing else of the plain hand changes. It saves nothing in /Game, and refuses to stand in for an asset
made from another FBX. -CheckFlex opens the finished asset and checks it without saving.
"""
import unreal as ue
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from materials import ED,GRAPH,TOOLS,props,save as keep
src=Path(__file__).resolve().parents[1]/'Art/Rill/ThenarFlex'
SHAPES={f'{n}_{s}' for s in 'RL' for n in ['fist']+[f'roll_{d}_0{j}' for d in('thumb','index','middle','ring','pinky') for j in(2,3)]}
# Shapes that move nothing in the hand without helpers, which keeps the plain thumb. Unreal drops them. flex_fit.py lists them as
# 'empty' in Fit.json; a Fit.json from before that has these four.
THUMB={f'roll_thumb_0{j}_{s}' for s in 'RL' for j in(2,3)}
out='/ThenarHands/Flex';name='SK_ThenarFlex';target=out+'/'+name;BONES=(51,79)   # without and with the helpers
hand='/ThenarHands/Hand/SK_Thenar'
verify='-checkflex' in ue.SystemLibrary.get_command_line().lower()
ue.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/ThenarHands'],True)
def read(path):
    mesh=ED.load_asset(path)
    if not isinstance(mesh,ue.SkeletalMesh):raise ValueError((path,mesh))
    return mesh
def save(asset):
    if not asset.get_path_name().startswith('/ThenarHands/'):raise RuntimeError('Refused to save '+asset.get_path_name())
    keep(asset)
def worn(mesh):
    return {str(s.get_editor_property('material_slot_name')):s.get_editor_property('material_interface') for s in mesh.get_editor_property('materials')}
if not ED.does_asset_exist(hand):raise RuntimeError('Import this first: '+hand)
palm=list(worn(read(hand)).values())
if len(palm)!=1 or not palm[0]:raise RuntimeError((hand,'should wear one material',palm))
shared=read(hand).get_editor_property('skeleton');morph=ue.MaterialUsage.MATUSAGE_MORPH_TARGETS
editor=ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
keys=dict(use_full_precision_u_vs=True,use_high_precision_tangent_basis=True,recompute_normals=False,recompute_tangents=False)
path=src/(name+'.fbx')
# The check can run where the FBX is gone. Where it is there, the asset has to be made from it.
if verify and path.exists() and ED.get_metadata_tag(read(target),'TorridFbx')!=hashlib.sha256(path.read_bytes()).hexdigest():
    raise RuntimeError(target+' was made from a different FBX.')
if not verify:
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest==json.loads((src/'Fit.json').read_text())['fbx'],'The FBX is not the one the fit reported'
    if not GRAPH.has_material_usage(palm[0],morph):GRAPH.set_base_material_usage(palm[0],morph,True);save(palm[0])
    if not ED.does_directory_exist(out) and not ED.make_directory(out):raise RuntimeError('The ThenarHands plugin is not mounted')
    if ED.does_asset_exist(target):
        if ED.get_metadata_tag(read(target),'TorridFbx')!=digest:
            raise RuntimeError(target+' was made from a different FBX. Delete that asset and its skeleton and import again.')
    else:
        opt=ue.FbxImportUI()
        # No skeleton given: the importer makes SK_ThenarFlex_Skeleton beside the mesh.
        props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,import_mesh=True,import_animations=False,
            create_physics_asset=False,import_materials=False,import_textures=False,override_full_name=True,
            mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH)
        props(opt.get_editor_property('skeletal_mesh_import_data'),import_morph_targets=True,
            normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,
            convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
        TOOLS.import_asset_tasks([props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=out,destination_name=name,
            factory=ue.FbxFactory(),automated=True,replace_existing=False,save=False,options=opt)])
        mesh=read(target)
        cfg=editor.get_lod_build_settings(mesh,0);props(cfg,**keys);editor.set_lod_build_settings(mesh,0,cfg)
        made=mesh.get_editor_property('materials')
        for i,s in enumerate(made):made[i]=props(s.copy(),material_interface=palm[0])
        props(mesh,materials=made)
        ED.set_metadata_tag(mesh,'TorridFbx',digest)
        save(mesh.get_editor_property('skeleton'));save(mesh)
mesh=read(target);skeleton=mesh.get_editor_property('skeleton')
assert skeleton and skeleton!=shared,'This mesh must stay off the shared skeleton'
assert skeleton.get_path_name().startswith('/ThenarHands/Flex/'),skeleton.get_path_name()
cfg=editor.get_lod_build_settings(mesh,0)
for k,v in keys.items():assert cfg.get_editor_property(k)==v,k
assert list(worn(mesh).values())==palm,worn(mesh)
assert GRAPH.has_material_usage(palm[0],morph),'The skin must be allowed morph targets'
part=ue.SkeletalMeshComponent();part.set_skinned_asset_and_update(mesh)
fit=src/'Fit.json';fit=json.loads(fit.read_text()) if fit.exists() else {};bones=(fit['bones'],) if fit else BONES
assert set(bones)<=set(BONES) and part.get_num_bones() in bones,(part.get_num_bones(),bones)
have=[str(n) for n in mesh.get_all_morph_target_names()]
empty=set(fit.get('empty',THUMB if part.get_num_bones()==51 else ()))
assert empty<=THUMB,('Only the thumb may go without its shapes: the game needs the rest',sorted(empty))
missing=sorted(q for q in SHAPES-empty if not any(n.endswith(q) for n in have))
assert not missing,('Corrective shapes did not arrive',missing)
ue.log('FLEX_OK %s, %d corrective shapes'%(target,len(have)))

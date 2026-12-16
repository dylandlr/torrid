"""Import the crossing bird and apply the shared metal finish."""
import unreal as ue
from pathlib import Path
import sys,os,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,save
base=Path(__file__).resolve().parents[1]/'Art'
variant='Carillon'
mat.DEST=dest='/Game/Workshop/Carillon'
src=base/'Carillon'
name='SK_Carillon'
path=src/(name+'.fbx')
verify='-checkcarillon' in ue.SystemLibrary.get_command_line().lower()
if not verify:
    if not ED.does_directory_exist(dest):ED.make_directory(dest)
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



mesh=fbx(name,path)
skeleton=mesh.get_editor_property('skeleton')
assert skeleton
if not verify:save(skeleton)
anim=fbx('A_Carillon',src/'A_Carillon.fbx',skeleton)
assert anim.get_editor_property('skeleton')==skeleton and abs(anim.get_play_length()-3)<.001
sub=ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
cfg=sub.get_lod_build_settings(mesh,0)
keys=dict(use_full_precision_u_vs=True,use_high_precision_tangent_basis=True,recompute_normals=False,recompute_tangents=False)
if not verify:
    props(cfg,**keys)
    sub.set_lod_build_settings(mesh,0,cfg)
else:
    for k,v in keys.items():assert cfg.get_editor_property(k)==v
slots=mesh.get_editor_property('materials')
assert len(slots)==2
for i,s in enumerate(slots):
    label=str(s.get_editor_property('material_slot_name'))
    assert label in ('M_Tessera_Brass','M_Tessera_Pointer'),label
    surface=read('/Game/Workshop/Tessera/'+label,ue.Material)
    assert GRAPH.has_material_usage(surface,ue.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    if not verify:slots[i]=props(s.copy(),material_interface=surface)
    else:
        assert s.get_editor_property('material_interface')==surface
        assert not GRAPH.recompile_material(surface)
        assert {t.get_name() for t in GRAPH.get_material_used_textures(surface)}=={'AlloyBase','AlloyNormal','AlloyMasks'}
if not verify:
    props(mesh,materials=slots)
    save(mesh)
c=ue.SkeletalMeshComponent();c.set_skinned_asset_and_update(mesh)
assert c.get_num_bones()==17
assert {str(c.get_bone_name(i)) for i in range(17)}==set(json.loads((src/'Measure.json').read_text())['joints'])
ue.log('CARILLON_OK '+str(sub.get_num_verts(mesh,0))+' vertices, 17 bones, 60Hz animation and 2 surfaces')

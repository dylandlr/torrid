"""Import a separate player edition. Share the camera hand skeleton and check all body followers."""
import unreal as ue
from pathlib import Path
import sys,json,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,wire,save
import os,re
verify=False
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
        props(obj,vertex_color_import_option=ue.VertexColorImportOption.REPLACE,import_morph_targets=True,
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



import hashlib,player_dermis
for edition in ['Brine','Marl']:
    mat.DEST=dest='/Game/Workshop/Player/'+edition
    base=mat.ART/'Player'/edition
    owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
    info=json.loads((base/'Blend.json').read_text())
    receipt=base/'BlendImport.json'
    path=base/'SK_Rigger_Blend.fbx'
    assert info['sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
    if ED.does_asset_exist(dest+'/SK_Rigger_Blend') and receipt.exists():
        assert json.loads(receipt.read_text())['sha256']==info['sha256'],'Use a new version for an edited mesh'
    player_dermis.create('VeyFace','M_Orbit_VeyFace',edition)
    palette=player_dermis.build(edition,dest)
    asset=fbx('SK_Rigger_Blend',path,owner)
    assert asset.get_editor_property('skeleton')==owner
    slots=asset.get_editor_property('materials')
    tags=[]
    for i,slot in enumerate(slots):
        tag=str(slot.get_editor_property('material_slot_name')).split('.')[0]
        tags.append(tag)
        val=slot.copy()
        props(val,material_interface=palette[tag])
        slots[i]=val
    assert set(tags)==set(palette),tags
    props(asset,materials=slots)
    save(asset)
    names=set(i.get_name() for i in asset.get_editor_property('morph_targets'))
    assert names==set(info['shapes']) and len(names)==38,names.symmetric_difference(info['shapes'])
    ue.log('RIGGER_MORPHS '+edition+' '+str(sorted(names)))
    receipt.write_text(json.dumps(dict(sha256=info['sha256'],shapes=sorted(names),slots=tags),indent=2))
ue.log('RIGGER_OK')

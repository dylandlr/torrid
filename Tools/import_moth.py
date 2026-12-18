"""Import Orso on the Brine skeleton. Share the already compiled skin and clothing materials."""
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
        # The reel carries SK_Orso with its blend-shape channels; keep them as morph curves.
        props(opt.get_editor_property('skeletal_mesh_import_data'),import_morph_targets=True)
        obj=opt.get_editor_property('anim_sequence_import_data')
        props(obj,use_default_sample_rate=False,custom_sample_rate=30,remove_redundant_keys=False,
              import_bone_tracks=True,convert_scene=True,convert_scene_unit=True)
    job=props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=dest,destination_name=name,
              factory=ue.FbxFactory(),automated=True,replace_existing=False,save=True,options=opt)
    TOOLS.import_asset_tasks([job])
    ue.log('TORRID_ARMS_LOAD '+name+' '+str([i.get_name() for i in job.get_objects()]))
    return read(target,kind)



import hashlib
D=mat.ART/'Moth'
dest='/Game/Workshop/Moth'
tow='/Game/Workshop/Player/Brine/SK_Rigger_'
bind=read(tow+'Legs_Skeleton',ue.Skeleton)
palette={}
for tag in ['Legs','Flax']:
    for slot in read(tow+tag,ue.SkeletalMesh).get_editor_property('materials'):
        key=str(slot.get_editor_property('material_slot_name')).split('.')[0]
        palette[key]=slot.get_editor_property('material_interface')
        assert palette[key]
jobs=json.loads((D/'cuts.json').read_text())
receipt=D/'imported.json'
done=json.loads(receipt.read_text()) if receipt.exists() else {}
for name,digest in jobs.items():
    path=D/(name+'.fbx')
    assert digest==hashlib.sha256(path.read_bytes()).hexdigest()
    if ED.does_asset_exist(dest+'/'+name) and name in done:assert done[name]==digest
    asset=fbx(name,path,bind)
    assert asset.get_editor_property('skeleton')==bind
    if name.startswith('SK'):
        slots=asset.get_editor_property('materials')
        for i,s in enumerate(slots):
            tag=str(s.get_editor_property('material_slot_name')).split('.')[0]
            v=s.copy()
            props(v,material_interface=palette[tag])
            slots[i]=v
        props(asset,materials=slots)
        save(asset)
        if name=='SK_Orso':assert len(asset.get_editor_property('morph_targets'))==38
    else:
        assert abs(asset.get_play_length()-15)<.01
        # The face must move in the greeting, 9 to 12 s: dump each morph curve's peak there.
        peaks={}
        for curve in ue.AnimationLibrary.get_animation_curve_names(asset,ue.RawCurveTrackTypes.RCT_FLOAT):
            times,values=ue.AnimationLibrary.get_float_keys(asset,curve)
            peaks[str(curve)]=max([abs(v) for when,v in zip(times,values) if 9<=when<12] or [0.])
        ue.log('MOTH_CURVES '+name+' '+json.dumps(peaks,sort_keys=True))
        assert any(v>.01 for v in peaks.values()),peaks
    done[name]=digest
    receipt.write_text(json.dumps(done,indent=2))
    ue.log('MOTH_LOADED '+name)
ue.log('MOTH_OK')

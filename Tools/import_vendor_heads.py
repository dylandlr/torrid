"""Import the derived vendor heads onto the cast skeletons with the cast materials, beside the street rigs."""
import unreal as ue
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,TOOLS,props,save
GAIT='/Game/Workshop/Motion/Editions/Gait'
D=mat.ART/'Vendors'
cuts=json.loads((D/'cuts.json').read_text())
chosen=json.loads((D/'chosen.json').read_text()) if (D/'chosen.json').exists() else sorted(cuts)
receipt=D/'imported.json'
done=json.loads(receipt.read_text()) if receipt.exists() else {}
def read(path,kind):
    obj=ED.load_asset(path);assert isinstance(obj,kind),(path,obj);return obj
for key in chosen:
    entry=cuts[key];actor=entry['actor']
    path=D/(key+'.fbx')
    assert hashlib.sha256(path.read_bytes()).hexdigest()==entry['sha256'],key
    original=read('/Game/Workshop/Cast/SK_'+actor,ue.SkeletalMesh)
    street=read(GAIT+'/SK_EX_'+actor,ue.SkeletalMesh)
    # The street rig's skeleton, so the vendors' idle clips bind; Sef's carries the silk bones the cast rig lacks.
    skeleton=street.get_editor_property('skeleton')
    target=GAIT+'/'+key
    if ED.does_asset_exist(target) and done.get(key)==entry['sha256']:
        ue.log('VENDOR_HEAD kept '+key);continue
    opt=ue.FbxImportUI()
    props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,import_mesh=True,import_animations=False,create_physics_asset=False,
        import_materials=False,import_textures=False,override_full_name=True,skeleton=skeleton,mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH)
    data=opt.get_editor_property('skeletal_mesh_import_data')
    props(data,vertex_color_import_option=ue.VertexColorImportOption.REPLACE,import_morph_targets=False,
        normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
    job=props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=GAIT,destination_name=key,factory=ue.FbxFactory(),automated=True,replace_existing=True,save=True,options=opt)
    TOOLS.import_asset_tasks([job])
    mesh=read(target,ue.SkeletalMesh)
    assert mesh.get_editor_property('skeleton')==skeleton,key
    expected={str(a.get_editor_property('material_slot_name')).split('.')[0]:a.get_editor_property('material_interface') for a in original.get_editor_property('materials')}
    expected.update({str(a.get_editor_property('material_slot_name')).split('.')[0]:a.get_editor_property('material_interface') for a in street.get_editor_property('materials')})
    slots=mesh.get_editor_property('materials')
    for j,slot in enumerate(slots):
        tag=str(slot.get_editor_property('material_slot_name')).split('.')[0]
        val=slot.copy();props(val,material_interface=expected[tag]);slots[j]=val
    props(mesh,materials=slots);save(mesh)
    done[key]=entry['sha256'];receipt.write_text(json.dumps(done,indent=1))
    ue.log('VENDOR_HEAD imported '+key)
ue.log('VENDOR_HEADS_OK')

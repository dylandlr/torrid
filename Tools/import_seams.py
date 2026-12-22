"""Import a player edition's sewn seam layer onto its body skeleton (Tools/player_seams.py output).

TORRID_PLAYER names the edition. Seams.json carries the sha; a Seams.import.json receipt guards reuse.
"""
import unreal as ue
from pathlib import Path
import sys,json,hashlib,os,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,wire,save
edition=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
dest=mat.DEST='/Game/Workshop/Player/'+edition
base=mat.ART/'Player'/edition
meta=json.loads((base/'Seams.json').read_text())
src=base/'SK_Rigger_Seams.fbx'
sha=hashlib.sha256(src.read_bytes()).hexdigest();assert sha==meta['sha']
receipt=base/'Seams.import.json'
if receipt.exists():assert json.loads(receipt.read_text())['sha']==sha,'Changed seam layer needs a fresh edition'
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj
owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
usage=ue.MaterialUsage.MATUSAGE_SKELETAL_MESH
if not ED.does_asset_exist(dest+'/M_Rigger_Thread'):
    m=mat.Material('M_Rigger_Thread')
    src_c=m.node('VertexColor',-900,-172);col=m.node('Power',-650,-174,const_exponent=2.2);wire(src_c,col,'Base')
    m.outputs[MP.MP_BASE_COLOR]=col
    m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-368,200,r=.71)
    m.outputs[MP.MP_SPECULAR]=m.node('Constant',-368,360,r=.37)
    GRAPH.set_base_material_usage(m.asset,usage,True);m.commit()
thread=read(dest+'/M_Rigger_Thread',ue.Material)
target=dest+'/SK_Rigger_Seams'
if not ED.does_asset_exist(target):
    opt=ue.FbxImportUI()
    props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,import_mesh=True,import_animations=False,
          create_physics_asset=False,import_materials=False,import_textures=False,override_full_name=True,skeleton=owner,
          mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH)
    props(opt.get_editor_property('skeletal_mesh_import_data'),vertex_color_import_option=ue.VertexColorImportOption.REPLACE,import_morph_targets=False,
          normal_import_method=ue.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS,convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
    job=props(ue.AssetImportTask(),filename=src.as_posix(),destination_path=dest,destination_name='SK_Rigger_Seams',factory=ue.FbxFactory(),automated=True,replace_existing=False,save=True,options=opt)
    TOOLS.import_asset_tasks([job])
mesh=read(target,ue.SkeletalMesh)
assert mesh.get_editor_property('skeleton')==owner
slots=mesh.get_editor_property('materials');assert len(slots)==1
val=slots[0].copy();props(val,material_interface=thread);slots[0]=val
props(mesh,materials=slots);save(mesh)
component=ue.SkeletalMeshComponent();component.set_skinned_asset_and_update(mesh)
assert component.get_num_bones()==len(meta['bones'])
receipt.write_text(json.dumps(dict(sha=sha,vertices=meta['vertices'],triangles=meta['triangles']),indent=2))
ue.log('SEAMS_OK '+edition+' '+str(meta['triangles']))

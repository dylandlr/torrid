"""Import a hair-pipeline Groom.abc as a Groom asset bound to a head, with strand simulation.

TORRID_GROOM_EDITION (default Brine) and TORRID_GROOM_HEAD (default SK_Rigger_Bistre) select the
Art/Player/Bistre/<Ed>/Groom.abc source and the skeletal mesh in /Game/Workshop/Player/<Ed>.
Needs the HairStrands and AlembicHairImporter plugins. Writes G_<Head>, GB_<Head> (binding) and a
Groom.import.json receipt. Simulation is enabled on every hair group with the crown settings.
"""
import unreal as ue
from pathlib import Path
import sys,os,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,TOOLS,props,save
ed=os.getenv('TORRID_GROOM_EDITION','Brine');head=os.getenv('TORRID_GROOM_HEAD','SK_Rigger_Bistre')
dest='/Game/Workshop/Player/'+ed
src=mat.ART/'Player/Bistre'/ed/'Groom.abc'
sha=hashlib.sha256(src.read_bytes()).hexdigest()
receipt=src.with_name('Groom.import.json')
if receipt.exists():assert json.loads(receipt.read_text())['sha']==sha,'changed groom needs a fresh namespace'
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj
mesh=read(dest+'/'+head,ue.SkeletalMesh)
gname='G_'+head.removeprefix('SK_Rigger_');bname='GB_'+head.removeprefix('SK_Rigger_')
if not ED.does_asset_exist(dest+'/'+gname):
    opt=ue.GroomImportOptions()
    conv=opt.get_editor_property('conversion_settings')
    props(conv,scale=ue.Vector(1,1,1),rotation=ue.Rotator(0,0,0))
    task=props(ue.AssetImportTask(),filename=src.as_posix(),destination_path=dest,destination_name=gname,automated=True,replace_existing=False,save=True,options=opt)
    TOOLS.import_asset_tasks([task])
    ue.log('GROOM import objects '+str([o.get_name() for o in task.get_objects()]))
groom=read(dest+'/'+gname,ue.GroomAsset)
groups=groom.get_editor_property('hair_groups_physics')
for g in groups:
    solver=g.get_editor_property('solver_settings');props(solver,enable_simulation=True,sub_steps=4,iteration_count=8)
    external=g.get_editor_property('external_forces');props(external,gravity_vector=ue.Vector(0,0,-981))
    material=g.get_editor_property('material_constraints');props(material,bend_stiffness=.03,stretch_stiffness=1.,collision_stiffness=.9)
groom.set_editor_property('hair_groups_physics',groups)
save(groom)
if not ED.does_asset_exist(dest+'/'+bname):
    binding=ue.GroomBlueprintLibrary.create_new_groom_binding_asset_with_path(dest+'/'+bname,groom,mesh,0,0,5)
    assert binding is not None,'binding failed'
    save(binding)
binding=read(dest+'/'+bname,ue.GroomBindingAsset)
info=dict(sha=sha,groom=dest+'/'+gname,binding=dest+'/'+bname,groups=len(groups),strands=[int(g.get_editor_property('num_curves')) if hasattr(g,'get_editor_property') else None for g in groom.get_editor_property('hair_groups_info')] if hasattr(groom,'get_editor_property') else None)
receipt.write_text(json.dumps(info,indent=2,default=str))
ue.log('GROOM_OK '+json.dumps(info,default=str))

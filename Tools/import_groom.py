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
if os.getenv('TORRID_GROOM_REIMPORT')=='1':
    for n in (bname,gname):
        if ED.does_asset_exist(dest+'/'+n):ED.delete_asset(dest+'/'+n)
    if receipt.exists():receipt.unlink()
if not ED.does_asset_exist(dest+'/'+gname):
    opt=ue.GroomImportOptions()
    conv=opt.get_editor_property('conversion_settings')
    # hair.py writes metres (Blender cm x .01) as Y-up Alembic; keep the importer's axis conversion, scale to cm.
    # Blender's Alembic export is Y-up: rotate X by 90 so the crown stands up in Unreal's Z-up space.
    d=conv.get_editor_property('scale');props(conv,scale=ue.Vector(d.x*100.,d.y*100.,d.z*100.),rotation=ue.Vector(90.,0.,0.))
    ue.log('GROOM conversion scale %s rotation %s'%(conv.get_editor_property('scale'),conv.get_editor_property('rotation')))
    task=props(ue.AssetImportTask(),filename=src.as_posix(),destination_path=dest,destination_name=gname,automated=True,replace_existing=False,save=True,options=opt)
    TOOLS.import_asset_tasks([task])
    ue.log('GROOM import objects '+str([o.get_name() for o in task.get_objects()]))
groom=read(dest+'/'+gname,ue.GroomAsset)
groups=groom.get_editor_property('hair_groups_physics')
for g in groups:
    solver=g.get_editor_property('solver_settings');props(solver,enable_simulation=True,sub_steps=4,iteration_count=8);g.set_editor_property('solver_settings',solver)
    external=g.get_editor_property('external_forces');props(external,gravity_vector=ue.Vector(0,0,-981));g.set_editor_property('external_forces',external)
    material=g.get_editor_property('material_constraints')
    for part,key,value in (('bend_constraint','bend_stiffness',.03),('stretch_constraint','stretch_stiffness',1.),('collision_constraint','static_friction',.1)):
        sub=material.get_editor_property(part);sub.set_editor_property(key,value);material.set_editor_property(part,sub)
    g.set_editor_property('material_constraints',material)
groom.set_editor_property('hair_groups_physics',groups)
save(groom)
if not ED.does_asset_exist(dest+'/'+bname):
    binding=ue.GroomLibrary.create_new_groom_binding_asset_with_path(dest+'/'+bname,groom,mesh,100,None,0)
    assert binding is not None,'binding failed'
    save(binding)
binding=read(dest+'/'+bname,ue.GroomBindingAsset)
def curves(g):
    try:return int(g.get_editor_property('num_curves'))
    except Exception:return None
info=dict(sha=sha,groom=dest+'/'+gname,binding=dest+'/'+bname,groups=len(groups),strands=[curves(g) for g in groom.get_editor_property('hair_groups_info')])
receipt.write_text(json.dumps(info,indent=2,default=str))
ue.log('GROOM_OK '+json.dumps(info,default=str))

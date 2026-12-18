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
if receipt.exists() and os.getenv('TORRID_GROOM_REIMPORT')!='1':assert json.loads(receipt.read_text())['sha']==sha,'changed groom needs a fresh namespace (or TORRID_GROOM_REIMPORT=1)'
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
    # Blender's Alembic export is Y-up: X -90 stands the crown up in Unreal (+90 put it 171 cm below the floor, measured).
    d=conv.get_editor_property('scale');props(conv,scale=ue.Vector(d.x*100.,d.y*100.,-d.z*100.),rotation=ue.Vector(-90.,0.,0.))   # z mirror: Blender is right-handed, Unreal left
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
# Strand material: Hair shading model, flagged for hair strands, albedo = median linear Base of the strand slot in Hair.blend.
ALBEDO={'Brine':(.0188,.0161,.0146),'Marl':(.0622,.0141,.0101)}
mname='M_Groom_'+head.removeprefix('SK_Rigger_');mpath=dest+'/'+mname
if os.getenv('TORRID_GROOM_REIMPORT')=='1' and ED.does_asset_exist(mpath):ED.delete_asset(mpath)
if not ED.does_asset_exist(mpath):
    M=ue.AssetToolsHelpers.get_asset_tools().create_asset(mname,dest,ue.Material,ue.MaterialFactoryNew())
    M.set_editor_property('shading_model',ue.MaterialShadingModel.MSM_HAIR)
    M.set_editor_property('used_with_hair_strands',True)
    MEL=ue.MaterialEditingLibrary
    c=MEL.create_material_expression(M,ue.MaterialExpressionConstant3Vector,-400,0)
    c.set_editor_property('constant',ue.LinearColor(*ALBEDO.get(ed,(.03,.02,.015)),1.))
    MEL.connect_material_property(c,'',ue.MaterialProperty.MP_BASE_COLOR)
    for prop,val,y in ((ue.MaterialProperty.MP_ROUGHNESS,.38,150),(ue.MaterialProperty.MP_SPECULAR,.5,300)):
        k=MEL.create_material_expression(M,ue.MaterialExpressionConstant,-400,y);k.set_editor_property('r',val)
        MEL.connect_material_property(k,'',prop)
    save(M)   # compiles on first load; the commandlet has no renderer
ue.log('GROOM material '+mpath)
def curves(g):
    try:return int(g.get_editor_property('num_curves'))
    except Exception:return None
info=dict(sha=sha,groom=dest+'/'+gname,binding=dest+'/'+bname,groups=len(groups),strands=[curves(g) for g in groom.get_editor_property('hair_groups_info')])
receipt.write_text(json.dumps(info,indent=2,default=str))
ue.log('GROOM_OK '+json.dumps(info,default=str))

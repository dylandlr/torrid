"""Export the 51 fitted pieces as 11 interchangeable Warden equipment groups.

In Blender 5.3 background mode run -P Modules.py -- or
-P Modules.py -- --source MyWardrobe.blend --out MyModules
The source needs the master Armature and the component names in Warden06.parts.json.
The module directory must be new or empty. No source .blend is saved.
"""
from pathlib import Path
import argparse, hashlib, json, sys
import bpy
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from Precision import resolve_bind, portable_fbx
from tempfile import TemporaryDirectory
cli=argparse.ArgumentParser()
cli.add_argument('--source',type=Path,default=base/'Warden06.blend')
cli.add_argument('--out',type=Path,default=base/'Modules')
a=cli.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
target=a.out.resolve()
if target.exists() and any(target.iterdir()): raise FileExistsError('Choose an empty module directory.')
manifest=json.loads((base/'Warden06.parts.json').read_text(encoding='utf8'))
bpy.ops.wm.open_mainfile(filepath=str(a.source.resolve(strict=True)),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Armature']
indices=[b.name for b in rig.data.bones]
if sorted(indices)!=sorted(manifest['mechanics']): raise ValueError('Expected the 61-joint export armature.')
for b in rig.data.bones:
    ref=manifest['mechanics'][b.name]
    assert (b.parent.name if b.parent else None)==ref['parent']
    assert max(abs(x-y) for x,y in zip(b.head_local,ref['pivot']))<.0002
rig.data.pose_position='REST'
rig.animation_data_clear()
bpy.context.view_layer.update()
groups={
 'Helmet':['Sallet','Face baffles','Ignition glass'],
 'Upper':['Cuirass','Gorget','Regulator','Needle','Turbine case','Centrifugal rotor','Exhaust socket_l','Exhaust socket_r','Pop valve_l','Pop valve_r'],
 'Waist':['Pelvic harness','Diaphragm','Hip bellows_l','Hip bellows_r'],
}
for s in ['L','R']:
    for group,items in [
      ('Shoulder',['Pauldron']),
      ('Arm',['Bicep','Shoulder race','Trunnion','Bracer']),
      ('Glove',['Gauntlet','Palm liners','Manipulator']),
      ('Leg',['Thigh','Greave','Sabaton','Hinge','Ankle collar','Clevis0','Clevis1','Ram0','Ram1'])]:
        groups[group+'_'+s]=[p+'_'+s.lower() for p in items]
keys=[x for v in groups.values() for x in v]
assert len(keys)==len(set(keys))==51 and set(keys)=={p['name'] for p in manifest['parts']}
assert set(keys)=={o.name for o in bpy.context.scene.objects if o.type=='MESH'}
def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects: ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
data={'skeleton':'SK_Warden_Skeleton','parts':len(keys),'export_joints':len(indices),
      'facing':'Blender -Y, +Z up. Use the same mesh transform as SK_Warden.',
      'labels':'L and R are wearer left and right. Install one of every type for the closed silhouette.',
      'groups':{}}
target.mkdir(parents=True,exist_ok=True)
for key,names in groups.items():
    group='SK_W06_'+key
    items=[]
    for name in names:
        source=bpy.data.objects[name]
        assert source.find_armature()==rig
        ob=source.copy()
        ob.data=source.data.copy()
        bpy.context.scene.collection.objects.link(ob)
        items.append(ob)
    select(items)
    if len(items)>1: bpy.ops.object.join()
    mesh=items[0]
    mesh.name=mesh.data.name=group
    assert mesh.name==group and len(mesh.data.uv_layers)==1
    mesh.data.calc_loop_triangles()
    mats=[m.name for m in mesh.data.materials]
    assert set(mats)<={'Enamel','Works','PilotGlass'}
    influences=set()
    # A plate is rigid. Reject soft or unbound vertices early.
    for v in mesh.data.vertices:
        links=[x for x in v.groups if x.weight>0]
        assert len(links)==1 and abs(links[0].weight-1)<1e-5
        influences.add(mesh.vertex_groups[links[0].group].name)
    assert influences.issubset(indices)
    select([rig,mesh])
    dest=target/(group+'.fbx')
    with TemporaryDirectory(dir=target) as scratch:
        raw=Path(scratch)/dest.name
        bpy.ops.export_scene.fbx(filepath=str(raw),check_existing=False,use_selection=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
        add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
        prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
        fixed=Path(scratch)/'Precise.fbx'
        resolve_bind(raw,fixed)
        folder='../Edition/4K' if target.parent==base.parent and base.name=='Edition' else '../4K'
        body,table=portable_fbx(fixed.read_bytes(),folder)
        assert table['maps']
        with dest.open('xb') as out:out.write(body)
    data['groups'][group]=dict(source=names,materials=mats,bones=sorted(influences),triangles=len(mesh.data.loop_triangles),vertices=len(mesh.data.vertices),sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
    bpy.data.objects.remove(mesh,do_unlink=True)
    print('BK06_GROUP',group,data['groups'][group]['triangles'],mats,flush=True)
data['triangles']=sum(i['triangles'] for i in data['groups'].values())
(target/'Mounts.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
print('BK06_PARTS_OK',data['triangles'],flush=True)

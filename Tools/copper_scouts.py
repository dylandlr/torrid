"""Reduce the three native body-space cicada sections without moving either hinge."""
import bpy, json, hashlib
from pathlib import Path
from mathutils import Matrix
root=Path(__file__).resolve().parents[1]
src=root/'Art/Flight/Native'
out=root/'Art/Copper/Native'
out.mkdir(parents=True,exist_ok=True)
rows=[]
for row in json.loads((src/'Index.json').read_text()):
    part=row['code']
    if part not in ('Carapace','WingL','WingR'):continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    units=bpy.context.scene.unit_settings
    units.system='METRIC'
    units.scale_length=.01
    fbx=src/('SM_Vey_'+part+'.fbx')
    assert hashlib.sha256(fbx.read_bytes()).hexdigest()==row['files'][fbx.name]
    bpy.ops.import_scene.fbx(filepath=str(fbx),use_manual_orientation=True,axis_forward='Y',axis_up='Z')
    obj,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    assert len(obj.data.polygons)==row['triangles']
    obj.data.transform(obj.matrix_world)
    obj.matrix_world=Matrix.Identity(4)
    obj.name='SM_Vey_Scout'+part
    obj.data.name=obj.name
    mod=obj.modifiers.new('Scout silhouette','DECIMATE')
    mod.ratio=.16
    mod.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.context.view_layer.update()
    assert len(obj.data.uv_layers)==1
    print('Scout',part,list(obj.dimensions),row['cm'],flush=True)
    assert max(abs(x-y) for x,y in zip(obj.dimensions,row['cm']))<4.
    target=out/(obj.name+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(target),check_existing=False,use_selection=True,
        global_scale=1.,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'MESH'},use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,
        use_tspace=True,use_custom_props=False,embed_textures=False,path_mode='STRIP',bake_anim=False)
    rows.append(dict(code=part,triangles=len(obj.data.loop_triangles),full=row['triangles'],sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
assert len(rows)==3
print(rows)
(out/'ScoutSources.json').write_text(json.dumps(rows,indent=2))


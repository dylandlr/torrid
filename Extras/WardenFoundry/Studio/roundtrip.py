"""Check the actual interchange geometry and armature after an FBX round trip."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

name=sys.argv[sys.argv.index('--')+1]
root=Path(__file__).resolve().parents[1]
folder=root/'Edition'/name
record=json.loads((folder/'mesh.json').read_text())
mesh=bpy.data.objects[name]
rig=mesh.find_armature()
material=mesh.data.materials[0]
scene=bpy.context.scene
file=folder/(('SK_' if rig else 'SM_')+name+'.fbx')
if name=='Warden06':
    bpy.ops.object.select_all(action='DESELECT')
    mesh.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.export_scene.fbx(filepath=str(file), use_selection=True,apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',object_types={'MESH','ARMATURE'},
        use_triangles=True,use_mesh_modifiers=False,add_leaf_bones=False,armature_nodetype='NULL',
        use_armature_deform_only=True,primary_bone_axis='Y',secondary_bone_axis='X',use_tspace=True,
        mesh_smooth_type='FACE',bake_anim=False,path_mode='STRIP')
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj,do_unlink=True)
bpy.ops.import_scene.fbx(filepath=str(file),use_image_search=False)
loaded=next(o for o in bpy.context.selected_objects if o.type=='MESH')
loaded.data.calc_loop_triangles()
a=loaded.find_armature()
corners=np.array([tuple(loaded.matrix_world@Vector(v)) for v in loaded.bound_box])
extent=corners.max(axis=0)-corners.min(axis=0)
wanted=np.ptp(record['bounds_cm'],axis=0)
result=dict(triangles=len(loaded.data.loop_triangles),bones=len(a.data.bones) if a else 0,
            uv_layers=len(loaded.data.uv_layers),size_cm=(extent*scene.unit_settings.scale_length*100).tolist(),
            original_cm=wanted.tolist(),material=loaded.data.materials[0].name)
assert result['triangles']==record['triangles'] and result['bones']==record['bones'] and result['uv_layers']==1,result
assert np.allclose(result['size_cm'],wanted,rtol=0.003,atol=.1),result
(root/'Review'/(name+'_FBX.json')).write_text(json.dumps(result,indent=2))
print('WARDEN_ROUNDTRIP',result)

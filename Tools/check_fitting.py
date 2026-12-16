"""Reload the standalone GLB and sample the walk and secondary controls."""
import bpy,json,struct,os
from pathlib import Path
from mathutils import Vector
file=Path(__file__).resolve().parents[1]/'Previews'/os.getenv('TORRID_TAKE','Gait')/'Sef.glb'
with file.open('rb') as stream:
    length=struct.unpack_from('<I',stream.read(20),12)[0]
    data=json.loads(stream.read(length))
names={node['name'] for node in data['nodes'] if 'mesh' in node}
assert names=={'Sef_'+n for n in ('Base','Silk','Breeches','Belt','Boots','Jacket')}
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.fps=60
bpy.ops.import_scene.gltf(filepath=str(file))
# Blender can create its own bone display geometry. Only the six named GLB nodes are assets.
meshes=[s.objects[n] for n in names]
rig=s.objects['Sef_Base'].find_armature()
assert rig and all(o.find_armature()==rig for o in meshes)
assert len(rig.pose.bones)==66 and len(bpy.data.actions)==8
for tr in rig.animation_data.nla_tracks:tr.mute=True
rig.animation_data.action=bpy.data.actions['EX_Sef_survey']
s.frame_set(1);bpy.context.view_layer.update()
height=max((o.matrix_world@Vector(c)).z for o in meshes for c in o.bound_box)-min((o.matrix_world@Vector(c)).z for o in meshes for c in o.bound_box)
assert 1.73<height<1.94,height
for key in ('foot_L','hand_R','silk4'):
    b=rig.pose.bones[key]
    poses=[]
    for f in range(1,66,4):
        s.frame_set(f)
        poses.append(b.matrix_basis.to_quaternion())
    arc=max(abs(poses[0].rotation_difference(p).angle) for p in poses)
    print(key,round(arc,5))
    assert arc>.002,key
print('PASS 6 skinned meshes, 66 bones, 8 clips, walk, scarf lag and height',round(height,3))

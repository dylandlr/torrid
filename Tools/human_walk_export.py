"""Write A_Rigger_Walk_Human.fbx (or another clip of Oakum's) from the animator's .blend, with the settings Oakum's other clips were exported with.

python Tools/human_walk_export.py OakumHuman.blend out_folder [A_Rigger_Stand_Shift or A_Rigger_Run_Human]      (needs Blender's bpy module)
The clip is not in git: it is built on a rig that comes from art we don't publish.
"""
import hashlib, sys
from pathlib import Path
import bpy
from mathutils import Matrix

NAME = (sys.argv[3:] or ['A_Rigger_Walk_Human'])[0]
FRAMES = {'A_Rigger_Walk_Human': 65, 'A_Rigger_Stand_Shift': 841, 'A_Rigger_Run_Human': 65}[NAME]
source, out = sys.argv[1], Path(sys.argv[2])
bpy.ops.wm.open_mainfile(filepath=source)
rig, = [o for o in bpy.data.objects if o.type == 'ARMATURE']
clip = bpy.data.actions[NAME]
assert rig.name == 'Armature' and len(rig.data.bones) == 64, (rig.name, len(rig.data.bones))
assert rig.matrix_world == Matrix() and tuple(clip.frame_range) == (1, FRAMES), tuple(clip.frame_range)
scene = bpy.context.scene
scene.render.fps, scene.render.fps_base = 60, 1.
scene.frame_start, scene.frame_end = 1, FRAMES
rig.animation_data_create().action = clip
if clip.slots: rig.animation_data.action_slot = clip.slots[0]
rig.data.pose_position = 'POSE'
rig.hide_set(False)
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
out.mkdir(parents=True, exist_ok=True)
path = out / (NAME + '.fbx')
print('unit', scene.unit_settings.scale_length)
bpy.ops.export_scene.fbx(filepath=str(path), check_existing=False, use_selection=True, apply_unit_scale=True,
    apply_scale_options='FBX_SCALE_UNITS', axis_forward='Y', axis_up='Z', object_types={'ARMATURE'}, primary_bone_axis='Y',
    secondary_bone_axis='X', add_leaf_bones=False, use_armature_deform_only=True, armature_nodetype='NULL', bake_anim=True,
    bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
    bake_anim_force_startend_keying=True, bake_anim_step=1., bake_anim_simplify_factor=0.)
print(path, path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest())

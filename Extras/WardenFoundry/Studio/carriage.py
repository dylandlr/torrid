"""Separate the moving helmet along its collar. Preserve the donor's UVs and material."""
from pathlib import Path

import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
mesh = bpy.data.objects['Warden06']
rig = mesh.find_armature()
head = mesh.vertex_groups['head']
parent = mesh.vertex_groups[rig.data.bones['head'].parent.name]
assert mesh.mode == 'OBJECT'
if mesh.get('carriage_seam', 0) >= 2:
    raise RuntimeError('This suit already has the carriage seam')
centers = np.empty((len(mesh.data.polygons), 3), dtype=np.float32)
mesh.data.polygons.foreach_get('center', centers.ravel())
x, y, z = centers.T
# Trace the actual mandible, brow and rear rim in the model's top projection.
rim_y = [-30, -28, -25, -20, -13, -6, 1, 8, 13, 16, 17]
rim_width = [1, 4.1, 7.4, 11.3, 14.3, 15.9, 15.5, 14.3, 10.4, 5.5, 1]
width = np.interp(y, rim_y, rim_width, left=0, right=0)
# The rolled lip overhangs the crown. The lower mandible projects to
# either side of the tip in plan view, tapering into the collar.
mandible = (z > 200) & (z < 216) & (y > -29.5) & (y < 0)
width += 2.6 * mandible
cut = (np.abs(x) < width) & (z > 195.5)
assert 1000 < cut.sum() < len(cut) // 4
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True)
bpy.context.view_layer.objects.active = mesh
bpy.context.tool_settings.mesh_select_mode = (False, False, True)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.object.mode_set(mode='OBJECT')
mesh.data.polygons.foreach_set('select', cut)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.separate(type='SELECTED')
bpy.ops.object.mode_set(mode='OBJECT')
shell = next(o for o in bpy.context.selected_objects if o != mesh)
assert len(shell.data.polygons) == int(cut.sum())
for v in mesh.data.vertices:
    previous = next((g.weight for g in v.groups if g.group == head.index), 0)
    if previous > 0:
        parent.add([v.index], previous, 'ADD')
        head.remove([v.index])
shell.vertex_groups.clear()
shell.vertex_groups.new(name='head').add(list(range(len(shell.data.vertices))), 1.0, 'REPLACE')
bpy.context.view_layer.objects.active = mesh
bpy.ops.object.join()
mesh['carriage_seam'] = 2
assert len(mesh.data.polygons) == len(cut)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Edition/Warden06/Warden06.blend'), compress=True)
print('WARDEN_CARRIAGE', int(cut.sum()), 'rigid helmet triangles', flush=True)

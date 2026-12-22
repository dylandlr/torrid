"""Blender background: fit a fal mesh in centimetres and retain original surface data."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

root = Path(__file__).resolve().parents[1]
previous = root.parent / 'Bellkeeper06' / 'Edition'
parser = argparse.ArgumentParser()
parser.add_argument('name', choices=('Warden06', 'WardenHero', 'WatchHelm'))
parser.add_argument('--yaw', type=float, default=0)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
name = args.name
folder = root / 'Edition' / name
folder.mkdir(exist_ok=True, parents=True)


def positions(obj):
    xyz = np.empty((len(obj.data.vertices), 3), np.float32)
    obj.data.vertices.foreach_get('co', xyz.ravel())
    return xyz


def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def read_drivers():
    bpy.ops.wm.open_mainfile(filepath=str(previous / 'Warden06.blend'), load_ui=False, use_scripts=False)
    rig = bpy.data.objects['Armature']
    rig.data.pose_position = 'REST'
    rig.animation_data_clear()
    parts = json.loads((previous / 'Warden06.parts.json').read_text())['parts']
    # Fixed ports and instrument needles are separate hardware on the old suit.
    # Their motion must never pull the new shell along with them.
    omit = ('Needle', 'Pop valve', 'Ram0', 'Ram1', 'Centrifugal rotor')
    points, labels = [], []
    for part in parts:
        if part['name'].startswith(omit):
            continue
        obj = bpy.data.objects[part['name']]
        for i in range(0, len(obj.data.vertices), 3):
            v = obj.data.vertices[i]
            if not v.groups:
                continue
            group = max(v.groups, key=lambda g:g.weight)
            points.append(obj.matrix_world @ v.co)
            labels.append(obj.vertex_groups[group.group].name)
    tree = KDTree(len(points))
    for i, co in enumerate(points):
        tree.insert(co, i)
    tree.balance()
    extent = np.array(points)
    for obj in list(bpy.data.objects):
        if obj != rig:
            bpy.data.objects.remove(obj, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    return rig, tree, labels, extent.min(axis=0), extent.max(axis=0)


if name != 'WatchHelm':
    rig, tree, labels, old_min, old_max = read_drivers()
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rig = None
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 0.01
bpy.ops.import_scene.gltf(filepath=str(root / 'Source' / (name + '.glb')))
objects = [o for o in bpy.context.selected_objects if o.type == 'MESH']
assert objects
for o in objects:
    world = o.matrix_world.copy()
    o.parent = None
    o.data = o.data.copy()
    o.data.transform(world)
    o.matrix_world = Matrix.Identity(4)
select(objects)
bpy.ops.object.join()
model = bpy.context.object
model.name = name
model.data.transform(Matrix.Rotation(math.radians(args.yaw), 4, 'Z'))
v = positions(model)
low, high = v.min(axis=0), v.max(axis=0)
center = (low + high) / 2
height = 228 if rig else 39
factor = height / (high[2] - low[2])
v = (v - [center[0], center[1], low[2]]) * factor
if rig:
    v[:, 1] += (old_min[1] + old_max[1]) / 2
model.data.vertices.foreach_set('co', np.ascontiguousarray(v, dtype=np.float32).ravel())
model.data.update()
maps = json.loads((folder / 'material.json').read_text())
for slot in model.material_slots:
    matching = next((i for i, m in enumerate(maps['materials']) if m['name'] == slot.name), None)
    if matching is None and len(maps['materials']) == 1:
        matching = 0
    assert matching is not None, slot.name
    slot.material.name = f'M_{name}_{matching}'
if rig:
    groups = {b.name: model.vertex_groups.new(name=b.name) for b in rig.data.bones}
    # Neighbour voting preserves rigid plating. Blend only where surfaces bridge joints.
    for i, co in enumerate(v):
        weights = {}
        for _, j, distance in tree.find_n(co, 8):
            key = labels[j]
            weights[key] = weights.get(key, 0) + 1 / (0.5 + distance)**3
        leaders = sorted(weights, key=weights.get, reverse=True)[:3]
        total = sum(weights[k] for k in leaders)
        for key in leaders:
            groups[key].add([i], weights[key] / total, 'REPLACE')
    model.parent = rig
    modifier = model.modifiers.new('Warden equipment skeleton', 'ARMATURE')
    modifier.object = rig
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    rig.data.pose_position = 'POSE'
for o in list(bpy.data.objects):
    if o not in (model, rig):
        bpy.data.objects.remove(o, do_unlink=True)
for block in (bpy.data.images, bpy.data.meshes):
    for item in list(block):
        if not item.users:
            block.remove(item)
select([model] + ([rig] if rig else []))
scene.render.fps = 60
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(folder / (name + '.blend')), compress=True)
fbx = ('SK_' if rig else 'SM_') + name
bpy.ops.export_scene.fbx(filepath=str(folder / (fbx + '.fbx')), use_selection=True,
    apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='Y', axis_up='Z',
    object_types={'MESH','ARMATURE'} if rig else {'MESH'}, use_triangles=True,
    use_mesh_modifiers=False, add_leaf_bones=False, armature_nodetype='NULL',
    use_armature_deform_only=True, primary_bone_axis='Y', secondary_bone_axis='X',
    use_tspace=True, mesh_smooth_type='FACE', bake_anim=False, path_mode='STRIP')
model.data.calc_loop_triangles()
proof = {'model': name, 'height_cm': height, 'yaw': args.yaw,
         'triangles': len(model.data.loop_triangles), 'vertices': len(v),
         'bones': len(rig.data.bones) if rig else 0,
         'unweighted': sum(not vert.groups for vert in model.data.vertices) if rig else None,
         'uvs': list(model.data.uv_layers.keys()), 'bounds_cm': [v.min(axis=0).tolist(),v.max(axis=0).tolist()]}
(folder / 'mesh.json').write_text(json.dumps(proof,indent=2))
print('WARDEN_PREPARED', proof)

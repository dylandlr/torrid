"""Render several models in one frame, equal height, same neutral lighting as score_glb.py.

blender -b --factory-startup -t 4 -P side_by_side.py -- <out.png> <label=path> [<label=path> ...]
"""
import bpy, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out = os.path.abspath(argv[0]); items = [a.split("=", 1) for a in argv[1:]]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
x = 0.0
for label, path in items:
    rot = 0.0
    if "@" in path: path, rot = path.rsplit("@", 1); rot = float(rot)
    before = set(bpy.data.objects)
    (bpy.ops.import_scene.fbx if path.lower().endswith(".fbx") else bpy.ops.import_scene.gltf)(filepath=os.path.abspath(path))
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(label, None); sc.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.rotation_euler = (0, 0, math.radians(rot))
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    s = 1.0 / (mx.z - mn.z)                      # equal height: 1 unit
    root.scale = (s, s, s)
    w = (mx.x - mn.x) * s
    root.location = (x + w / 2 - (mn.x + mx.x) / 2 * s, -(mn.y + mx.y) / 2 * s, -mn.z * s)
    x += w + 0.35
total = x - 0.35
engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
sc.render.engine = next(e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES") if e in engines)
sc.render.resolution_x, sc.render.resolution_y = 2048, 1024
w = bpy.data.worlds.new("Neutral"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.42, 0.42, 0.42, 1); bg.inputs[1].default_value = 0.8
for name, rot, e in (("Key", (50, 0, 35), 3.5), ("Fill", (60, 0, -120), 1.2), ("Rim", (20, 0, 180), 2.0)):
    L = bpy.data.lights.new(name, "SUN"); L.energy = e
    ob = bpy.data.objects.new(name, L); sc.collection.objects.link(ob); ob.rotation_euler = [math.radians(a) for a in rot]
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = max(total, 2.0) * 1.08
target = Vector((total / 2, 0, 0.5))
el, az = math.radians(12), math.radians(20)
cam.location = target + Vector((8 * math.sin(az), -8 * math.cos(el) * math.cos(az), 8 * math.sin(el)))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RENDERED", out)

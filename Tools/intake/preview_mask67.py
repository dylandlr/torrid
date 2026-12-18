"""Render Mask67 (+HoodNeck) beside the existing Oakum hood, front / 3/4 / side. Usage: -- MASK_BLEND RIGGER_BLEND PNG"""
import bpy, sys, os, mathutils
argv = sys.argv[sys.argv.index('--') + 1:]; MB, RB, PNG = argv
bpy.ops.wm.open_mainfile(filepath=MB)
sc = bpy.context.scene
with bpy.data.libraries.load(RB, link=False) as (src, dst): dst.objects = ['SK_Rigger_Hood']
hood = dst.objects[0]; sc.collection.objects.link(hood)
hood.parent = None; hood.modifiers.clear()
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith('SK_Rigger_Mask67') or o.name.startswith('SK_Rigger_HoodNeck'):
        o.matrix_world = o.matrix_world.copy()
hood.location.x += 40
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 32
sc.render.resolution_x = 1100; sc.render.resolution_y = 700
w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.2, 0.2, 0.22, 1); sc.world = w
for name, loc, e in [('K', (-80, -150, 230), 4e5), ('R', (120, 80, 200), 2e5), ('F', (20, -200, 160), 1.5e5)]:
    L = bpy.data.lights.new(name, 'POINT'); L.energy = e; o = bpy.data.objects.new(name, L); o.location = loc; sc.collection.objects.link(o)
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 85; cam.data.clip_end = 1e4
from PIL import Image
tiles = []
for i, d in enumerate([(0, -1, 0.05), (0.7, -0.7, 0.1), (1, 0, 0.05)]):
    dv = mathutils.Vector(d).normalized(); c = mathutils.Vector((20, -2, 163))
    cam.location = c + dv * 300; cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
    p = os.path.join(os.path.dirname(os.path.abspath(PNG)), f'_m{i}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True); tiles.append(p)
W = Image.new('RGB', (1100, 2100))
for i, p in enumerate(tiles): W.paste(Image.open(p).convert('RGB'), (0, i * 700))
W.save(PNG)

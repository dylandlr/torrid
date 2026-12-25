"""Make the game's three lighter Vespers from the original GLB. Runs without Unreal (pip install bpy).

python3 build_vesper.py <Vesper-Gilded-Scar-HD-v4.glb> <out folder> <triangles, body> [name]

The body is one welded sculpt of 1.73 million triangles. The claws, eyes and scar are separate and small.
Weld first: the file splits vertices at every UV seam, and a collapse over split seams opens cracks.
Joints, weights and the stalk are kept as they are.
"""
import sys, time, bpy, bmesh
src, out, budget = sys.argv[1], sys.argv[2], int(sys.argv[3])
name = sys.argv[4] if len(sys.argv) > 4 else f'Vesper_{budget//1000}k'
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 30                      # 2.8 s is 84 whole frames at 30, and 67.2 at 24
bpy.ops.import_scene.gltf(filepath=src)
body = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.polygons))
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
for o in [o for o in bpy.data.objects if o not in (body, rig)]: bpy.data.objects.remove(o)
me = body.data
# The normal map was painted against the file's own normals, so keep a copy to give them back to the light version.
true = bpy.data.objects.new('true', me.copy()); true.matrix_world = body.matrix_world
bpy.context.scene.collection.objects.link(true)
if me.has_custom_normals:
    bpy.context.view_layer.objects.active = body; bpy.ops.mesh.customdata_custom_splitnormals_clear()
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7); bmesh.ops.triangulate(bm, faces=bm.faces)
for f in bm.faces: f.smooth = True
bm.to_mesh(me); bm.free()
total = len(me.polygons); small = {i for i, m in enumerate(me.materials) if 'Walnut' not in m.name}
fixed = sum(p.material_index in small for p in me.polygons)
print('welded', total, 'claws, eyes and scar', fixed, round(time.time()-t0, 1), 's')
if budget:
    # Eyes and scar never shrink (758 triangles). Claws take the same share as the body, but at least a tenth.
    parts = {'body': (lambda i: 'Walnut' in me.materials[i].name, budget), 'claw': (lambda i: 'Luna' in me.materials[i].name, max(2400, int(budget*.12)))}
    for part, (take, want) in parts.items():
        group = body.vertex_groups.new(name='_'+part); ids = set()
        for p in me.polygons:
            if take(p.material_index): ids.update(p.vertices)
        for p in me.polygons:
            if not take(p.material_index): ids.difference_update(p.vertices)
        have = sum(take(p.material_index) for p in me.polygons); now = len(me.polygons)
        if want >= have: body.vertex_groups.remove(group); continue
        group.add(sorted(ids), 1., 'REPLACE')
        d = body.modifiers.new('d', 'DECIMATE'); d.ratio = (now-have+want)/now; d.vertex_group = group.name; d.vertex_group_factor = 1000
        body.modifiers.move(len(body.modifiers)-1, 0)
        with bpy.context.temp_override(object=body, active_object=body): bpy.ops.object.modifier_apply(modifier='d')
        me = body.data; body.vertex_groups.remove(body.vertex_groups['_'+part])
d = body.modifiers.new('n', 'DATA_TRANSFER'); d.object = true; d.use_loop_data = True
d.data_types_loops = {'CUSTOM_NORMAL'}; d.loop_mapping = 'POLYINTERP_NEAREST'
body.modifiers.move(len(body.modifiers)-1, 0)
with bpy.context.temp_override(object=body, active_object=body): bpy.ops.object.modifier_apply(modifier='n')
me = body.data; bpy.data.objects.remove(true)
count = {m.name: 0 for m in me.materials}
for p in me.polygons: count[me.materials[p.material_index].name] += 1
print(name, len(me.polygons), count)
body.name = me.name = name
bpy.ops.export_scene.gltf(filepath=f'{out}/{name}.glb', export_format='GLB', export_animations=True, export_frame_range=False,
    export_force_sampling=True, export_optimize_animation_size=False, export_image_format='AUTO', export_yup=True, export_tangents=False)
print('done', round(time.time()-t0, 1), 's')

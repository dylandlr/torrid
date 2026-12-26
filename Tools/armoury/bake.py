"""Bake one item to game maps and export it, rigged, for Unreal.

python Tools/armoury/bake.py --item starling --out DIR [--size 4096] [--export-only]
Writes T_<Name>_{D,N,ORM,E}.png, SK_<Name>.fbx and SK_<Name>.glb.
"""
import hashlib, os, sys, argparse, json, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import pi
from mathutils import Matrix

ITEM = sys.argv.pop(sys.argv.index('--item') + 1) if '--item' in sys.argv else 'starling'
if '--item' in sys.argv: sys.argv.remove('--item')
T = importlib.import_module(ITEM); N = T.NAME
SKIP = ('Glass',)          # stays its own translucent slot in the engine


def emit_from(m, kind):
    """Route one channel of a Principled surface to emission, and return an undo."""
    nt = m.node_tree; out = nt.nodes['Material Output']; b = nt.nodes['Principled BSDF']; was = out.inputs[0].links[0].from_socket
    e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(e.outputs[0], out.inputs[0])
    s = b.inputs[kind]
    if s.links: nt.links.new(s.links[0].from_socket, e.inputs[0])
    else:
        v = s.default_value; e.inputs[0].default_value = tuple(v) if hasattr(v, '__len__') else (v, v, v, 1)
    if kind == 'Emission Color': e.inputs[1].default_value = min(1.0, b.inputs['Emission Strength'].default_value)
    def undo(): nt.nodes.remove(e); nt.links.new(was, out.inputs[0])
    return undo


def main():
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--size', type=int, default=4096); a = p.parse_args()
    os.makedirs(a.out, exist_ok=True); path = lambda n: os.path.join(a.out, n)
    parts, names = T.build(); r = T.rig(); body = T.bind(r, parts); info = T.clips(r)
    bpy.context.view_layer.objects.active = body; body.select_set(True)
    m = body.modifiers.new('Tri', 'TRIANGULATE'); m.min_vertices = 5
    if ITEM == 'capstan': bpy.ops.object.modifier_apply(modifier='Tri'); body.data.validate()
    # A dense shell falls into thousands of small islands. A margin that grows with them wastes two thirds of the map, so count it in pixels.
    angle, gap, method = (80, .0004, 'FRACTION') if ITEM == 'capstan' else (66, .0006, 'SCALED')
    # Blender stretches the unwrap to the shape of the first material's picture, and Mended's seam mask is 3800 x 280. A square one stands in.
    square = bpy.data.images.new('Square', 8, 8); stand = []
    for q in body.data.materials: n = q.node_tree.nodes.new('ShaderNodeTexImage'); n.image = square; q.node_tree.nodes.active = n; stand.append((q, n))
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=angle * pi / 180, island_margin=gap, area_weight=.3, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin=gap, margin_method=method, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    for q, n in stand: q.node_tree.nodes.remove(n)
    bpy.data.images.remove(square)
    me = body.data; uv = np.empty(len(me.loops) * 2, 'f'); me.uv_layers.active.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2); area = 0.0; real = 0.0
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        q = uv[list(t.loops)]; area += abs((q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * (q[1][1] - q[0][1])) / 2; real += t.area
    density = a.size * (area / real) ** .5 / 100
    print(f'UV use {area:.0%}, {density:.0f} px/cm, {len(me.loop_triangles)} triangles', flush=True)

    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.use_denoising = False
    sc.render.bake.margin = 6 if ITEM != 'capstan' else 2; sc.render.bake.margin_type = 'EXTEND'
    w = bpy.data.worlds.new('W'); sc.world = w
    mats = [m for m in me.materials]
    def bake(name, kind, passes='EMIT', data=True, samples=4):
        im = bpy.data.images.new(name, a.size, a.size, alpha=False, float_buffer=False); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        nodes = []
        for m in mats:
            n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n; nodes.append((m, n))
        undo = [emit_from(m, kind) for m in mats] if passes == 'EMIT' else []
        sc.cycles.samples = samples
        bpy.ops.object.bake(type=passes, use_clear=True)
        for u in undo: u()
        for m, n in nodes: m.node_tree.nodes.remove(n)
        print('baked', name, flush=True); return im
    def save(im, name): im.filepath_raw = path(name); im.file_format = 'PNG'; im.save()
    d = bake('D', 'Base Color', data=False); save(d, f'T_{N}_D.png')
    e = bake('E', 'Emission Color', data=False); save(e, f'T_{N}_E.png')
    n = bake('N', None, 'NORMAL', samples=6); save(n, f'T_{N}_N.png')      # OpenGL, +Y up
    ro, me_, ao = bake('R', 'Roughness'), bake('M', 'Metallic'), bake('AO', None, 'AO', samples=12)
    px = lambda im: np.array(im.pixels[:], 'f').reshape(-1, 4)
    q = px(ro); q[:, 1] = q[:, 0]; q[:, 0] = px(ao)[:, 0]; q[:, 2] = px(me_)[:, 0]; q[:, 3] = 1
    orm = bpy.data.images.new('ORM', a.size, a.size, alpha=False); orm.colorspace_settings.name = 'Non-Color'; orm.pixels.foreach_set(q.ravel()); save(orm, f'T_{N}_ORM.png')

    # Two slots only: one baked opaque, one glass.
    M = bpy.data.materials.new(f'M_{N}'); M.use_nodes = True; nt = M.node_tree; b = nt.nodes['Principled BSDF']
    def tex(im): t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; return t
    nt.links.new(tex(d).outputs[0], b.inputs['Base Color']); sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex(orm).outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[1], b.inputs['Roughness']); nt.links.new(sep.outputs[2], b.inputs['Metallic'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex(n).outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    nt.links.new(tex(e).outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.5
    slot = np.empty(len(me.polygons), 'i'); me.polygons.foreach_get('material_index', slot)
    glass = [i for i, m in enumerate(mats) if m.name in SKIP]; new = np.isin(slot, glass).astype('i')
    G = bpy.data.materials['Glass']; G.name = 'M_ArmouryGlass'; me.materials.clear(); me.materials.append(M); me.materials.append(G)
    me.polygons.foreach_set('material_index', new); me.update()
    bpy.ops.wm.save_as_mainfile(filepath=path(f'{N}_Baked.blend'))
    json.dump({'triangles': len(me.loop_triangles), 'px_per_cm': round(float(density)), 'uv_use': round(float(area), 3)}, open(path(f'{N}.json'), 'w'), indent=1)


def export(out):
    """Rebuild the clips on the baked model and write both files. Cheap, so clip edits need no new bake."""
    path = lambda n: os.path.join(out, n)
    bpy.ops.wm.open_mainfile(filepath=path(f'{N}_Baked.blend'))
    r, body = bpy.data.objects[f'SK_{N}'], bpy.data.objects[f'SM_{N}']
    r.animation_data_clear()
    for x in list(bpy.data.actions): bpy.data.actions.remove(x)
    info = T.clips(r); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()
    for o in bpy.context.selected_objects: o.select_set(False)
    r.select_set(True); body.select_set(True); bpy.context.view_layer.objects.active = r
    bpy.context.scene.render.fps = T.FPS
    def fbx(name, mesh, clip=None):
        """Same axes and units as Torrid's other rigs. One file per clip, because the game's importer takes one take per file."""
        body.select_set(mesh); r.animation_data.action = clip
        if clip: bpy.context.scene.frame_start, bpy.context.scene.frame_end = map(int, clip.frame_range)
        else:
            for b in r.pose.bones: b.matrix_basis.identity()
        bpy.ops.export_scene.fbx(filepath=path(name + '.fbx'), use_selection=True, object_types={'ARMATURE', 'MESH'} if mesh else {'ARMATURE'}, add_leaf_bones=False, armature_nodetype='NULL',
                                 axis_forward='Y', axis_up='Z', apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', primary_bone_axis='Y', secondary_bone_axis='X', mesh_smooth_type='FACE', use_triangles=True, use_tspace=True,
                                 bake_anim=clip is not None, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0, path_mode='STRIP')
        return hashlib.sha256(open(path(name + '.fbx'), 'rb').read()).hexdigest()
    body.select_set(True); r.animation_data.action = None
    bpy.ops.export_scene.gltf(filepath=path(f'SK_{N}.glb'), use_selection=True, export_animation_mode='ACTIONS', export_image_format='JPEG', export_jpeg_quality=92)
    # Unreal skips a top object called Armature; any other name arrives as an extra root bone. It then folds the object's scale
    # into the mesh's root but not into the clips, so hand over centimetres, like Torrid's other rigs, and there is no scale.
    r.name = 'Armature'; bpy.context.scene.unit_settings.scale_length = .01; big = Matrix.Scale(100, 4)
    r.data.transform(big); body.data.transform(big); body.data.update()
    for x in bpy.data.actions:
        for bag in (g for l in x.layers for s in l.strips for g in s.channelbags):
            for c in bag.fcurves:
                if c.data_path.endswith('location'):
                    for k in c.keyframe_points: k.co[1] *= 100; k.handle_left[1] *= 100; k.handle_right[1] *= 100
                    c.update()
    files = {f'SK_{N}': {'sha': fbx(f'SK_{N}', True)}}
    for n, last in info['clips'].items(): files[f'A_{N}_{n}'] = {'sha': fbx(f'A_{N}_{n}', False, bpy.data.actions[n]), 'frames': last + 1}
    data = json.load(open(path(f'{N}.json'))); data.update({'fps': T.FPS, 'bones': [b.name for b in r.data.bones], 'slots': [m.name for m in body.data.materials], 'assets': files, 'clips': info['clips'], 'note_hz': info['note_hz'], 'recoil_mm': info['recoil_mm']})
    json.dump(data, open(path(f'{N}.json'), 'w'), indent=1)


if '--export-only' in sys.argv:
    sys.argv.remove('--export-only'); export(sys.argv[sys.argv.index('--out') + 1])
else:
    main(); export(sys.argv[sys.argv.index('--out') + 1])

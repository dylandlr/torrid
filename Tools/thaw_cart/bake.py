"""Bake the cart for the game: python bake.py OUTDIR SET [--px 4096] [--samples 2] [--threads 2]     SET: body, metal or ice
First run `python bake.py OUTDIR lay`: it builds, joins and unwraps the cart once and writes OUTDIR/cart.blend, which every bake reads.
Afterwards `python bake.py OUTDIR join` gives the cart its five game materials and writes ThawCart.blend, ThawCart.fbx and the textures' list."""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import looks, rig
METAL = {k for k, v in looks.LOOK.items() if v[0] == 'metal'}
CLEAR = {'glass': 'Glass', 'pane': 'Glass', 'water': 'Glass', 'flame': 'Flame'}


def group(m):
    return CLEAR.get(m) or ('Ice' if m == 'ice' else 'Metal' if m in METAL else 'Body')


def lay(out):
    bpy.ops.wm.read_factory_settings(use_empty=True); mesh, A = rig.build(); me = mesh.data
    me.uv_layers.new(name='UVMap') if not me.uv_layers else None
    bpy.context.view_layer.objects.active = mesh; mesh.select_set(True); names = [s.material.name for s in mesh.material_slots]
    for g in ('Body', 'Metal', 'Ice', 'Glass', 'Flame'):
        bpy.ops.object.mode_set(mode='OBJECT'); idx = np.zeros(len(me.polygons), int); me.polygons.foreach_get('material_index', idx); me.polygons.foreach_set('select', [group(names[i]) == g for i in idx])
        bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True)
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0008 if g in ('Body', 'Metal') else .003, area_weight=.2, correct_aspect=True)
        if g in ('Body', 'Metal', 'Ice'):
            bpy.ops.mesh.hide(unselected=True); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', shape_method='CONCAVE' if g != 'Metal' else 'CONVEX', margin_method='FRACTION', margin=.0006); bpy.ops.mesh.reveal(select=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.zeros(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    for g in ('Body', 'Metal', 'Ice'):                              # how sharp each set will be
        a3 = a2 = 0
        for p in me.polygons:
            if group(names[p.material_index]) == g:
                q = uv[list(p.loop_indices)]; x, y = q[:, 0], q[:, 1]; a2 += abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2; a3 += p.area
        print('UV %s: %.2f m2, %.0f%% of the sheet used, %.1f pixels a cm at 4096' % (g, a3, a2 * 100, (a2 / a3) ** .5 * 40.96))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'cart.blend'))


def bake(out, which, px, samples, threads):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(out, 'cart.blend')); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = False; s.render.threads_mode = 'FIXED'; s.render.threads = threads
    mesh = bpy.data.objects['ThawCart']; g = which.capitalize(); names = [m.material.name for m in mesh.material_slots]
    # the other sets' faces go away: they'd paint over this one. The mesh stays whole for the shade between parts
    ghost = mesh.copy(); ghost.data = mesh.data.copy(); bpy.context.scene.collection.objects.link(ghost); bpy.context.view_layer.objects.active = ghost
    for o in bpy.data.objects:
        o.select_set(o == ghost)
    ghost.shape_key_clear()
    bpy.ops.object.mode_set(mode='OBJECT'); idx = np.zeros(len(ghost.data.polygons), int); ghost.data.polygons.foreach_get('material_index', idx)
    def cut(o, keep):
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if (group(names[f.material_index]) == g) != keep], context='FACES'); bm.to_mesh(o.data); bm.free()
    cut(ghost, True); mesh.shape_key_clear(); cut(mesh, False)
    img = {k: bpy.data.images.new('%s_%s' % (g, k), px, px, alpha=False, is_data=k != 'C') for k in 'CRMN'}
    for m in {x.material for x in ghost.material_slots if x.material}:
        N, L = m.node_tree.nodes, m.node_tree.links; t = N.new('ShaderNodeTexImage'); t.name = 'bake'; N.active = t
    def run(k):
        for m in {x.material for x in ghost.material_slots if x.material}:
            N, L = m.node_tree.nodes, m.node_tree.links; N['bake'].image = img[k]; N.active = N['bake']; p = N['Principled BSDF']; o = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
            if k == 'N':
                L.new(p.outputs[0], o.inputs[0]); continue
            e = N.get('flat') or N.new('ShaderNodeEmission'); e.name = 'flat'; q = p.inputs[{'C': 'Base Color', 'R': 'Roughness', 'M': 'Metallic'}[k]]
            for l in list(e.inputs[0].links):
                L.remove(l)
            if q.links:
                L.new(q.links[0].from_socket, e.inputs[0])
            else:
                v = q.default_value; e.inputs[0].default_value = tuple(v) if k == 'C' else (v, v, v, 1)
            L.new(e.outputs[0], o.inputs[0])
        bpy.ops.object.bake(type='NORMAL' if k == 'N' else 'EMIT', margin=8, use_clear=True); print('BAKED', g, k, flush=True)
    for k in ('C', 'R', 'M', 'N'):
        run(k)
    def px_(k):
        a = np.empty(px * px * 4, np.float32); img[k].pixels.foreach_get(a); return a.reshape(px, px, 4)
    # one sheet for the plain numbers: red free for shade (white), green roughness, blue metal, as Unreal's packed maps
    r, m = px_('R'), px_('M'); orm = np.ones((px, px, 4), np.float32); orm[..., 1] = r[..., 0]; orm[..., 2] = m[..., 0]; o = bpy.data.images.new('orm', px, px, alpha=False, is_data=True); o.pixels.foreach_set(orm.ravel())
    for k, im in (('C', img['C']), ('ORM', o), ('N', img['N'])):
        im.file_format = 'PNG'; im.filepath_raw = os.path.join(out, 'T_ThawCart_%s_%s.png' % (g, k)); im.save()


def join(out):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(out, 'cart.blend')); mesh, A = bpy.data.objects['ThawCart'], bpy.data.objects['ThawCartRig']; me = mesh.data; names = [m.material.name for m in mesh.material_slots]; order = ('Body', 'Metal', 'Ice', 'Glass', 'Flame')
    idx = np.zeros(len(me.polygons), int); me.polygons.foreach_get('material_index', idx); new = np.array([order.index(group(names[i])) for i in idx])
    glass, flame = bpy.data.materials['pane'], bpy.data.materials['flame']; me.materials.clear()
    for g in order:
        m = {'Glass': glass, 'Flame': flame}.get(g)
        if not m:
            m = bpy.data.materials.new('x'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; p = N['Principled BSDF']; t = {}
            for k in ('C', 'ORM', 'N'):
                t[k] = N.new('ShaderNodeTexImage'); t[k].image = bpy.data.images.load(os.path.join(out, 'T_ThawCart_%s_%s.png' % (g, k)))
                if k != 'C':
                    t[k].image.colorspace_settings.name = 'Non-Color'
            L.new(t['C'].outputs[0], p.inputs['Base Color']); sp = N.new('ShaderNodeSeparateColor'); L.new(t['ORM'].outputs[0], sp.inputs[0]); L.new(sp.outputs[1], p.inputs['Roughness']); L.new(sp.outputs[2], p.inputs['Metallic']); n = N.new('ShaderNodeNormalMap'); L.new(t['N'].outputs[0], n.inputs['Color']); L.new(n.outputs[0], p.inputs['Normal'])
            if g == 'Ice':
                p.inputs['Transmission Weight'].default_value = .45; p.inputs['IOR'].default_value = 1.31
        m.name = 'M_ThawCart_' + g; me.materials.append(m)
    me.polygons.foreach_set('material_index', new.tolist()); me.update(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'ThawCart.blend'))
    for o in bpy.data.objects:
        o.select_set(o in (mesh, A))
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, 'SK_ThawCart.fbx'), check_existing=False, use_selection=True, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='Y', axis_up='Z',
                             object_types={'ARMATURE', 'MESH'}, primary_bone_axis='Y', secondary_bone_axis='X', add_leaf_bones=False, armature_nodetype='NULL', use_mesh_modifiers=False,
                             mesh_smooth_type='FACE', use_triangles=True, use_tspace=True, path_mode='STRIP', bake_anim=False)
    me.calc_loop_triangles(); print('CART', len(me.vertices), 'points', len(me.loop_triangles), 'triangles', len(A.data.bones), 'bones')


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('out'); a.add_argument('set'); a.add_argument('--px', type=int, default=4096); a.add_argument('--samples', type=int, default=2); a.add_argument('--threads', type=int, default=2); a = a.parse_args(); os.makedirs(a.out, exist_ok=True); a.out = os.path.abspath(a.out)
    lay(a.out) if a.set == 'lay' else join(a.out) if a.set == 'join' else bake(a.out, a.set, a.px, a.samples, a.threads)

"""Pictures of the cart: python film.py OUT.png [--view three|front|side|engine|under|tail|top] [--size 1600x1000] [--samples 48] [--mara ...]"""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import looks, model
VIEWS = {'three': ((-2.55, -2.35, 1.65), (0, -.30, .60), 45), 'rear': ((2.1, 2.5, 1.5), (0, -.05, .60), 45), 'side': ((3.9, -.35, .85), (0, -.36, .60), 50), 'front': ((.55, -2.9, 1.45), (0, -.3, .68), 45),
         'engine': ((-.95, -1.45, 1.33), (.03, -.50, .85), 60), 'gear': ((1.15, -1.25, .95), (.12, -.35, .72), 60), 'under': ((1.05, -.95, .18), (.05, -.05, .46), 45), 'tail': ((.75, 1.95, 1.1), (0, .6, .80), 60), 'top': ((-1.0, .55, 2.0), (0, .02, .72), 50)}


def scene(size, samples, sky=1.):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 8; s.cycles.transmission_bounces = 8
    s.render.resolution_x, s.render.resolution_y = size; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .68, .74, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8 * sky
    for loc, e, sz, col in (((-3.5, -2.5, 4.2), 330, 1.6, (1, .87, .70)), ((3.6, -1.5, 2.6), 90, 2.5, (.70, .82, 1)), ((1.5, 3.8, 3.2), 170, 2, (1, .92, .8))):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = sz; l.color = col; o = bpy.data.objects.new('l', l); o.location = loc; o.rotation_euler = (Vector((0, -.2, .5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o)
    me = bpy.data.meshes.new('g'); me.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new('g', me); s.collection.objects.link(g)
    m = bpy.data.materials.new('ground'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; p = N['Principled BSDF']; b = N.new('ShaderNodeTexBrick'); b.inputs['Scale'].default_value = 1; b.inputs['Brick Width'].default_value = .30; b.inputs['Row Height'].default_value = .17; b.inputs['Mortar Size'].default_value = .008
    b.inputs['Color1'].default_value = (.115, .105, .098, 1); b.inputs['Color2'].default_value = (.075, .072, .072, 1); b.inputs['Mortar'].default_value = (.028, .025, .022, 1); co = N.new('ShaderNodeTexCoord'); L.new(co.outputs['Object'], b.inputs['Vector']); L.new(b.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .62
    u = N.new('ShaderNodeBump'); u.invert = True; u.inputs['Distance'].default_value = .012; L.new(b.outputs[1], u.inputs['Height']); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 14; n.inputs['Detail'].default_value = 8; L.new(co.outputs['Object'], n.inputs['Vector']); u2 = N.new('ShaderNodeBump'); u2.inputs['Distance'].default_value = .012; u2.inputs['Strength'].default_value = .5; L.new(n.outputs[0], u2.inputs['Height']); L.new(u.outputs[0], u2.inputs['Normal']); L.new(u2.outputs[0], p.inputs['Normal'])
    me.materials.append(m); return s


def look(view):
    eye, at, lens = VIEWS[view]; c = bpy.data.objects.get('cam')
    if not c:
        c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(c); bpy.context.scene.camera = c
    c.data.lens = lens; c.data.clip_start = .02; c.location = eye; c.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); c.data.dof.use_dof = True; c.data.dof.focus_distance = (Vector(at) - Vector(eye)).length; c.data.dof.aperture_fstop = 8


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('out'); a.add_argument('--view', default='three'); a.add_argument('--size', default='1600x1000'); a.add_argument('--samples', type=int, default=48); a = a.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True); s = scene([int(k) for k in a.size.split('x')], a.samples); parts = model.build()
    for o in parts:
        looks.grain(o)
    dg = bpy.context.evaluated_depsgraph_get(); lo, hi = [9] * 3, [-9] * 3; tris = 0; by = {}
    for o in parts:
        e = o.evaluated_get(dg); me = e.to_mesh(); t = sum(len(p.vertices) - 2 for p in me.polygons); tris += t; k = o.name.split('.')[0]; by[k] = by.get(k, 0) + t
        for v in me.vertices:
            for i in range(3):
                lo[i] = min(lo[i], v.co[i]); hi[i] = max(hi[i], v.co[i])
        e.to_mesh_clear()
    print('BOUNDS', [round(v, 4) for v in lo], [round(v, 4) for v in hi], 'TRIS', tris, 'PARTS', len(parts), sorted(by.items(), key=lambda q: -q[1])[:14])
    for v in a.view.split(','):
        look(v); s.render.filepath = os.path.abspath(a.out.replace('%', v)); bpy.ops.render.render(write_still=True)

"""Render the finished Dryhand in the street people's own walk, key and all.

  python Tools/dryhand_view.py BAKE_FOLDER WINDERS.tide OUT.png [--yaw=180,150,90,0] [--phase .1,.35] [--size 1600x1000] [--samples 32]
  --film FROM:TO:FPS writes numbered frames into OUT

Poses come from winder_view.pose, a copy of PoseCitizens. The skirt rule here is the one the game needs.
"""
import argparse, math, sys
from pathlib import Path
import bpy, numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import winder_view as W
from dryhand import KEY_UP

ease = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))


def skirt(v, n, right, left):
    """Swing the coat below the waist. Angles are the thighs' against the trunk, forward positive, in radians.
    Cloth ahead of a thigh is pushed by it, cloth behind mostly hangs."""
    fore, side, down = ease(-11, 3, v[:, 0]), ease(-6, 6, v[:, 1]), ease(5, -16, v[:, 2])
    def push(a): return fore*(max(a, 0)+.3*min(a, 0))+(1-fore)*(min(a, 0)+.3*max(a, 0))
    a = down*(side*push(right)+(1-side)*push(left))
    c, s = np.cos(a), np.sin(a); v, n = v.copy(), n.copy()
    for q in (v, n): q[:, 0], q[:, 2] = q[:, 0]*c-q[:, 2]*s, q[:, 0]*s+q[:, 2]*c
    return v, n


def textured(folder):
    m = bpy.data.materials.new('Dryhand'); m.use_nodes = True; t = m.node_tree; s = t.nodes['Principled BSDF']
    pic = {}
    for k in ('colour', 'orm', 'normal'):
        q = pic[k] = t.nodes.new('ShaderNodeTexImage'); q.image = bpy.data.images.load(str(Path(folder, f'Dryhand_{k}.png').resolve()))
        if k != 'colour': q.image.colorspace_settings.name = 'Non-Color'
    sep = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(pic['orm'].outputs[0], sep.inputs[0])
    t.links.new(pic['colour'].outputs[0], s.inputs['Base Color'])
    t.links.new(sep.outputs[1], s.inputs['Roughness']); t.links.new(sep.outputs[2], s.inputs['Metallic'])
    warm = t.nodes.new('ShaderNodeMix'); warm.data_type = 'RGBA'; warm.blend_type = 'MULTIPLY'; warm.inputs['Factor'].default_value = 1
    warm.inputs['B'].default_value = (1, .6, .27, 1); t.links.new(pic['colour'].outputs[0], warm.inputs['A']); t.links.new(warm.outputs['Result'], s.inputs['Emission Color']); power = t.nodes.new('ShaderNodeMath'); power.operation = 'MULTIPLY'
    power.inputs[1].default_value = 1.6; t.links.new(sep.outputs[0], power.inputs[0]); t.links.new(power.outputs[0], s.inputs['Emission Strength'])
    nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(pic['normal'].outputs[0], nm.inputs['Color']); t.links.new(nm.outputs[0], s.inputs['Normal'])
    return m


def stand(low, extra, mat, mats, i, at, yaw, phase, turns, now=3.):
    p = W.pose(i, phase, now, turns); m, v = p['Key']; p['Key'] = m, v+p['T'][0]@np.array([0, 0, KEY_UP-35.]); world = W.rot(0, yaw); made = []
    T = p['T'][0]; T = T/np.linalg.norm(T, axis=0)
    lean = []
    for s in 'RL': d = T.T@(p[s+'U'][0]@np.array([0, 0, -1.])); lean.append(math.atan2(d[0], -d[2]))
    def add(name, m, o, P, N, uv=None, rows=None, style=None):
        P = (P@m.T+o)@world.T; N = (N@np.linalg.inv(m))@world.T; N /= np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]
        me = bpy.data.meshes.new(name); me.from_pydata((P@W.SWAP*.01+np.array([*at, 0])).tolist(), [], np.arange(len(P)).reshape(-1, 3).tolist())
        me.polygons.foreach_set('use_smooth', np.ones(len(P)//3, bool))
        if uv is not None:
            q = me.uv_layers.new(name='UV'); q.data.foreach_set('uv', np.c_[uv[:, 0], 1-uv[:, 1]].astype('f').ravel()); me.materials.append(mat)
        else:
            for k, r in (('Tint', rows[:, 14:17]), ('Surface', rows[:, 11:14])):
                a = me.attributes.new(k, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[r, np.ones(len(r))].astype('f').ravel())
            a = me.attributes.new('Rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', rows[:, :3].astype('f').ravel())
            if style not in mats: mats[style] = W.surface(style)
            me.materials.append(mats[style])
        me.normals_split_custom_set_from_vertices((N@W.SWAP).tolist())
        ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); made.append(ob)
    for k, v in low.items():
        m, o = p[k]; P, N = v[:, :3].astype(float), v[:, 3:6].astype(float)
        if k == 'T': P, N = skirt(P, N, *lean)
        add(k, m, o, P, N, v[:, 9:11])
    for k, style, v in extra:
        m, o = p[k]; P = v[:, :3].astype(float)
        add('x'+k, m, o, P, v[:, 3:6].astype(float), rows=v, style=style)
    return made


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('folder'); a.add_argument('packet'); a.add_argument('out')
    a.add_argument('--yaw', default='180,150,90,0'); a.add_argument('--phase', default='.1'); a.add_argument('--size', default='1600x1000')
    a.add_argument('--samples', type=int, default=32); a.add_argument('--who', type=int, default=3); a.add_argument('--gap', type=float, default=.95)
    a.add_argument('--look', type=float, default=.92); a.add_argument('--span', type=float, default=2.05); a.add_argument('--turns', type=float, default=0.)
    a.add_argument('--job', action='store_true', help='with the thing this resident carries')
    a.add_argument('--film', default='')
    o = a.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d = np.load(Path(o.folder, 'low.npz')); low = {k: d[k] for k in d.files}; extra = [(q, st, v) for _, q, st, v in W.read(o.packet, 'Win', [o.who]) if q == 'Job'] if o.job else []; mat = textured(o.folder); mats = {}
    yaws, phases = [float(v) for v in o.yaw.split(',')], [float(v) for v in o.phase.split(',')]
    n = max(len(yaws), len(phases)); size = [int(v) for v in o.size.split('x')]
    def cast(t=0., now=3.):
        made = []
        for k in range(n):
            steps = 2*t; teeth = int(steps)+W.smooth(0, .12, steps % 1)
            made += stand(low, extra, mat, mats, o.who, ((k-(n-1)/2)*o.gap, 0), yaws[k % len(yaws)], (phases[k % len(phases)]+t) % 1,
                          o.turns-teeth/W.STEPS_PER_TURN, now)
        return made
    dist = o.span*70/36*max(size)/size[1]
    W.studio(size, o.samples, (0, 0, o.look), (0, -dist, o.look+.04*dist), 70.)
    r = bpy.context.scene.render
    if o.film:
        f0, f1, fps = (int(v) for v in o.film.split(':'))
        for f in range(f0, f1):
            made = cast(f/fps*118/113, 3+f/fps); r.filepath = str(Path(o.out).resolve()/f'{f:04}.png'); bpy.ops.render.render(write_still=True)
            for ob in made: bpy.data.meshes.remove(ob.data)
    else: cast(); r.filepath = str(Path(o.out).resolve()); bpy.ops.render.render(write_still=True)

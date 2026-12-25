"""Render the finished Dryhand in the street people's own walk, key and all.

  python Tools/dryhand_view.py BAKE_FOLDER WINDERS.tide OUT.png [--yaw=180,150,90,0] [--phase .1,.35] [--size 1600x1000] [--samples 32]
  --film FROM:TO:FPS writes numbered frames into OUT
  --spring STATE:SECONDS shows the mainspring's life as the game plays it (Source/Torrid/WinderSpring.h, built with g++)
  --jaw 0..1, --lid 0..1, --glow 0..2 set the face by hand

Poses come from winder_view.pose, the walk of the people in PoseCitizens; the Dryhands' own geared walk is in WinderGait.h.
The skirt rule here is the one the game needs.
"""
import argparse, math, re, sys
from pathlib import Path
import bpy, numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import winder_view as W
from winder_spring import spring
from dryhand import BALL, HINGE, KEY_UP, SHEETS, STYLE

ease = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))


GAIT = (Path(__file__).resolve().parent.parent/'Source/Torrid/WinderGait.h').read_text()
BODY, SKULL, SHOE = (float(re.search(rf'\b{k}=([\d.]+)', GAIT)[1]) for k in ('Body', 'Skull', 'Shoe'))   # the game's own


def skirt(v, n, right, left):
    """Swing the coat below the waist. Angles are the thighs' against the trunk, forward positive, in radians.
    Cloth ahead of a thigh is pushed by it, cloth behind mostly hangs."""
    fore, side, down = ease(-11, 3, v[:, 0]), ease(-9, 9, v[:, 1]), ease(5, -16, v[:, 2])
    def ahead(a): return max(a, 0)+.3*min(a, 0)
    def behind(a): return min(a, 0)+min(.3*max(a, 0), .12)
    front = side*ahead(right)+(1-side)*ahead(left)
    front = np.where(front > 0, front*(1-.12*ease(13, 20, abs(v[:, 1]))*ease(-2, -30, v[:, 2])), front)
    a = down*(fore*front+(1-fore)*(side*behind(right)+(1-side)*behind(left)))
    c, s = np.cos(a), np.sin(a); v, n = v.copy(), n.copy()
    for q in (v, n): q[:, 0], q[:, 2] = q[:, 0]*c-q[:, 2]*s, q[:, 0]*s+q[:, 2]*c
    return v, n


LIFE = spring(); JAW_OPEN, LID_SHUT = LIFE.const['JawOpen'], LIFE.const['LidShut']


def about(axis_x, axis_z, pitch):
    """A turn about the head's side axis through (x, z), nose down for positive."""
    m = W.rot(-pitch, 0); c = np.array([axis_x, 0, axis_z]); return m, c-m@c


def dyes():
    """The coat colours, read from Court.cpp."""
    import re
    row = re.search(r'Dyes\[\]=\{(.*)\};', (Path(__file__).parents[1]/'Source/Torrid/Court.cpp').read_text())[1]
    return [[float(v.rstrip('f')) for v in q.split(',')] for q in re.findall(r'\{([^{}]+)\}', row)]


def packed(packet):
    """The body exactly as the game reads it: positions to uv, then how much dye a corner takes."""
    import struct, zlib
    low = {}
    with open(packet, 'rb') as f:
        for _ in range(struct.unpack('<4si', f.read(8))[1]):
            name, style, *_, raw, size = struct.unpack('<16si3fii', f.read(40)); body = f.read(size); name = name.rstrip(b'\0').decode()
            if name.startswith('Dry'): v = np.frombuffer(zlib.decompress(body), '<f4').reshape(-1, 18); low[name[3:]] = np.c_[v[:, :11], v[:, 17], v[:, 11:13], np.full(len(v), style)]
    return low


def textured(folder, sheet, art, glow=1.):
    """The same graph as Tools/import_dryhand.py builds, for one of the three sheets."""
    m = bpy.data.materials.new('Dryhand'+sheet); m.use_nodes = True; t = m.node_tree; s = t.nodes['Principled BSDF']; new, link = t.nodes.new, t.links.new
    def pic(path, data=True):
        q = new('ShaderNodeTexImage'); q.image = bpy.data.images.load(str(Path(path).resolve()), check_existing=True)
        if data: q.image.colorspace_settings.name = 'Non-Color'
        return q
    def sums(op, a, b):
        q = new('ShaderNodeMath'); q.operation = op
        for k, v in enumerate((a, b)):
            if isinstance(v, (int, float)): q.inputs[k].default_value = v
            else: link(v, q.inputs[k])
        return q.outputs[0]
    colour, orm, nor = pic(Path(folder, f'{sheet}_colour.png'), False), pic(Path(folder, f'{sheet}_orm.png')), pic(Path(folder, f'{sheet}_normal.png'))
    sep = new('ShaderNodeSeparateColor'); link(orm.outputs[0], sep.inputs[0])
    fine = new('ShaderNodeUVMap'); fine.uv_map = 'Fine'; twill, grain = pic(Path(art, 'T_DryhandTwill_N.jpg')), pic(Path(art, 'T_DryhandGrain_N.jpg'))
    for q in (twill, grain): link(fine.outputs[0], q.inputs[0])
    cloth = 0. if sheet == 'Head' else sums('MULTIPLY', sep.outputs[0], sums('MAXIMUM', 0., sums('SUBTRACT', 1., sums('MULTIPLY', sep.outputs[2], 4.))))   # metal is never woven
    which = new('ShaderNodeMix'); which.data_type = 'RGBA'; link(grain.outputs[0], which.inputs['A']); link(twill.outputs[0], which.inputs['B'])
    if sheet == 'Head': which.inputs['Factor'].default_value = 0
    else: link(cloth, which.inputs['Factor'])
    d = new('ShaderNodeSeparateColor'); link(which.outputs['Result'], d.inputs[0])
    power = .12 if sheet == 'Head' else sums('ADD', sums('MULTIPLY', cloth, .6), .3)
    # detail normal: add the slopes, green turned back from Unreal's direction
    n = new('ShaderNodeSeparateColor'); link(nor.outputs[0], n.inputs[0]); out = new('ShaderNodeCombineColor')
    link(sums('ADD', n.outputs[0], sums('MULTIPLY', sums('SUBTRACT', d.outputs[0], .5), power)), out.inputs[0])
    link(sums('SUBTRACT', n.outputs[1], sums('MULTIPLY', sums('SUBTRACT', d.outputs[1], .5), power)), out.inputs[1]); link(n.outputs[2], out.inputs[2])
    nm = new('ShaderNodeNormalMap'); nm.uv_map = 'UV'; link(out.outputs[0], nm.inputs['Color']); link(nm.outputs[0], s.inputs['Normal'])
    dye = new('ShaderNodeAttribute'); dye.attribute_name = 'Dye'; dyed = new('ShaderNodeMix'); dyed.data_type = 'RGBA'
    dyed.blend_type = 'MULTIPLY'; dyed.clamp_result = True; dyed.inputs['Factor'].default_value = 1
    link(colour.outputs[0], dyed.inputs['A']); link(dye.outputs['Color'], dyed.inputs['B'])
    low = 1. if sheet == 'Head' else sums('ADD', sums('MULTIPLY', sums('MULTIPLY', sums('SUBTRACT', d.outputs[2], .55), .7), cloth), 1.)   # the valleys of the weave are darker
    shade = new('ShaderNodeVectorMath'); shade.operation = 'SCALE'; link(dyed.outputs['Result'], shade.inputs[0])
    if isinstance(low, float): shade.inputs['Scale'].default_value = low
    else: link(low, shade.inputs['Scale'])
    link(shade.outputs[0], s.inputs['Base Color']); link(sep.outputs[1], s.inputs['Roughness']); link(sep.outputs[2], s.inputs['Metallic'])
    if sheet == 'Head':
        warm = new('ShaderNodeMix'); warm.data_type = 'RGBA'; warm.blend_type = 'MULTIPLY'; warm.inputs['Factor'].default_value = 1; warm.inputs['B'].default_value = (1, .6, .27, 1)
        link(colour.outputs[0], warm.inputs['A']); link(warm.outputs['Result'], s.inputs['Emission Color'])
        q = sums('MULTIPLY', sep.outputs[0], 1.6*glow); link(q, s.inputs['Emission Strength']); m['glow'] = q.node.name
        dark = new('ShaderNodeMix'); dark.data_type = 'RGBA'; link(sums('MULTIPLY', sep.outputs[0], .75*max(0., 1-glow)), dark.inputs['Factor'])
        dark.inputs['B'].default_value = (.02, .014, .008, 1); link(shade.outputs[0], dark.inputs['A']); link(dark.outputs['Result'], s.inputs['Base Color'])
    return m


def stand(low, extra, mat, mats, i, at, yaw, phase, turns, now=3., tint=(1, 1, 1), look=None, still=False):
    p = W.pose(i, phase, now, turns); m, v = p['Key']; p['Key'] = m, v+p['T'][0]@np.array([0, 0, KEY_UP-35.]); p['Skirt'] = p['T']; world = W.rot(0, yaw); made = []
    face = look or dict(nod=0, tilt=0, slump=0, jaw=0, lid=0, key=0, hum=0)
    bend = W.rot(-face['slump'], face['hum']); hip = p['T'][1].copy()      # everything above the hips leans together
    for k in p:
        if k in ('T', 'Skirt', 'Key', 'H', 'Job') or k[1:] in ('B', 'F', 'W'): p[k] = bend@p[k][0], hip+bend@(p[k][1]-hip)
    m, v = p['Key']; p['Key'] = m@W.rot(0, 0, face['key']), v
    m, v = p['H']; m = SKULL*m@W.rot(-face['nod'], 0, face['tilt']); p['H'] = m, v
    for s in 'RL':
        m, v = p[s+'A']; q = np.diag((SHOE, SHOE, 1.)); p[s+'A'] = m@q, v; p[s+'Toe'] = p[s+'Toe'][0]@q, v+m@np.array([12*SHOE, 0, -7.7])
    m, v = p['H']
    q, o = about(*HINGE, JAW_OPEN*face['jaw']); p['Jaw'] = m@q@np.diag((1, .988, 1)), v+m@o
    q, o = about(BALL[0], BALL[2], LID_SHUT*face['lid']); p['Lid'] = m@q, v+m@o
    T = p['T'][0]; T = T/np.linalg.norm(T, axis=0)
    lean = []
    for s in 'RL': d = T.T@(p[s+'U'][0]@np.array([0, 0, -1.])); lean.append(math.atan2(d[0], -d[2]))
    def add(name, m, o, P, N, uv=None, rows=None, style=None, dye=None, fine=None):
        P = BODY*(P@m.T+o)@world.T; N = (N@np.linalg.inv(m))@world.T; N /= np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]
        me = bpy.data.meshes.new(name); me.from_pydata((P@W.SWAP*.01+np.array([*at, 0])).tolist(), [], np.arange(len(P)).reshape(-1, 3).tolist())
        me.polygons.foreach_set('use_smooth', np.ones(len(P)//3, bool))
        if uv is not None:
            q = me.uv_layers.new(name='UV'); q.data.foreach_set('uv', np.c_[uv[:, 0], 1-uv[:, 1]].astype('f').ravel()); me.materials.append(mat[style])
            q = me.uv_layers.new(name='Fine'); q.data.foreach_set('uv', fine.astype('f').ravel())
            c = np.ones((len(P), 4), 'f')
            if dye is not None: c[:, :3] += dye[:, None]*(np.array(tint)-1)
            a = me.attributes.new('Dye', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', c.ravel())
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
        if k in ('T', 'Skirt'): P, N = skirt(P, N, *lean)
        add(k, m, o, P, N, v[:, 9:11], dye=v[:, 11], fine=v[:, 12:14], style=int(v[0, 14]))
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
    a.add_argument('--dye', default='0', help='coat colours by number, from Court.cpp')
    a.add_argument('--film', default=''); a.add_argument('--art', default='', help='folder with the two fine tiles')
    a.add_argument('--spring', default=''); a.add_argument('--jaw', type=float, default=0.); a.add_argument('--lid', type=float, default=0.); a.add_argument('--glow', type=float, default=1.)
    a.add_argument('--rise', type=float, default=.04); a.add_argument('--side', type=float, default=0.); a.add_argument('--lens', type=float, default=70.)
    o = a.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    low = packed(o.packet); dye, tints = dyes(), [int(v) for v in o.dye.split(',')]; extra = [(q, st, v) for _, q, st, v in W.read(o.packet, 'Win', [o.who]) if q == 'Job'] if o.job else []; mats = {}
    look = dict(nod=0, tilt=0, slump=0, jaw=o.jaw, lid=o.lid, key=0, hum=0, glow=o.glow)
    if o.spring: q = o.spring.split(':'); look = LIFE(q[0], float(q[1]))
    mat = {STYLE[k]: textured(o.folder, k, o.art or Path(o.folder, 'art'), look['glow']) for k in SHEETS}
    yaws, phases = [float(v) for v in o.yaw.split(',')], [float(v) for v in o.phase.split(',')]
    n = max(len(yaws), len(phases)); size = [int(v) for v in o.size.split('x')]
    def cast(t=0., now=3.):
        made = []
        for k in range(n):
            steps = 2*t; teeth = int(steps)+W.smooth(0, .12, steps % 1)
            made += stand(low, extra, mat, mats, o.who, ((k-(n-1)/2)*o.gap, 0), yaws[k % len(yaws)], (phases[k % len(phases)]+t) % 1,
                          o.turns-teeth/W.STEPS_PER_TURN, now, dye[tints[k % len(tints)]], look)
        return made
    dist = o.span*70/36*max(size)/size[1]
    W.studio(size, o.samples, (o.side, 0, o.look), (o.side, -dist*o.lens/70, o.look+o.rise*dist*o.lens/70), o.lens)
    r = bpy.context.scene.render
    if o.film:
        f0, f1, fps = (int(v) for v in o.film.split(':'))
        for f in range(f0, f1):
            made = cast(f/fps*118/113, 3+f/fps); r.filepath = str(Path(o.out).resolve()/f'{f:04}.png'); bpy.ops.render.render(write_still=True)
            for ob in made: bpy.data.meshes.remove(ob.data)
    else: cast(); r.filepath = str(Path(o.out).resolve()); bpy.ops.render.render(write_still=True)

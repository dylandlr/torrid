"""What Heron, Two Reeds, Crescent and Tide Knife share: lacquer handle with gold seams, ampoule window, rig, views, films.

Millimetres. X from the front of the guard (0) to the tip, Z to the back of the blade, Y to the left. In the reversed hold the player
sees the left side (+Y) and the pommel. The fist covers x -13 to -91, and there the handle has Mended's thickness, which the hold was fitted to.

A blade is a module with NAME, DOC and a Design; see heron.py. For each of them:
    python Tools/armoury/heron.py --masks                                     draws the seam mask (needs OpenCV)
    python Tools/armoury/heron.py --out DIR [--views open,eye] [--samples 24] [--scale .7]
    python Tools/armoury/heron.py --out DIR --film [first last]               frames from the baked model in DIR
    python Tools/armoury/bake.py --item heron --out DIR
"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from math import pi, sin, cos, tau, radians, atan2, acos

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Docs', 'Armoury', 'Source')
SQ = 2.35                                                      # squareness of the handle's section
BEFORE, LENGTH, WIDE, ROUND, PX = 170.0, 200.0, 2000, 1000, 10 # the mask: mm before zero, mm long, pixels along, pixels round, pixels to the mm
# Mended's palm, x, centre z, half height, half thickness. A design gives the rest of the handle on either side.
PALM = [(-90, 0, 15.3, 13.4), (-80, 0, 16.0, 13.8), (-70, -.1, 16.7, 14.0), (-60, -.2, 16.9, 14.2), (-50, -.1, 16.4, 14.0), (-40, .1, 15.8, 13.7), (-32, .1, 15.3, 13.4), (-25, .1, 15.1, 13.3), (-19, 0, 15.2, 13.3)]


class Design:
    def __init__(s, name, out, bend=(-200, 0), pic=None):
        """out: the handle's outline. bend: (x, k): behind x the seams are measured round a line that sinks by k (x - x0)^2. pic: concept pixels to (x, z)."""
        from scipy.interpolate import PchipInterpolator
        s.name, s.out, s.bend, s.pic = name, out, bend, pic; o = np.array(out, float); s.f = PchipInterpolator(o[:, 0], o[:, 1:]); s.lo, s.hi = o[0, 0], o[-1, 0]
        s.mask = os.path.join(SOURCE, f'{name.lower()}_grip.png')
    def shape(s, x): return s.f(np.clip(x, s.lo, s.hi))
    def skin(s, x, a):
        """A point on the handle. a in radians: 0 is the back, a quarter turn the left side."""
        z, h, t = s.shape(x); e = 2 / SQ; f = lambda v: abs(v) ** e * (1 if v >= 0 else -1); return t * f(sin(a)), z + h * f(cos(a))
    def side(s, x, z, lift=0.0):
        """How far left the handle reaches at this place."""
        c, h, t = s.shape(x); return t * max(0.0, 1 - min(.995, abs((z - c) / h)) ** SQ) ** (1 / SQ) + lift
    def axis(s, x): return -s.bend[1] * max(0.0, s.bend[0] - x) ** 2
    def turned(s, x, z):
        """The angle on the left side at this height."""
        c, h, _ = s.shape(x); r = float(np.clip((z - c) / h, -.995, .995)); return acos(abs(r) ** (SQ / 2) * (1 if r >= 0 else -1))
    def spot(s, x, a): y, z = s.skin(x, a); return (x + BEFORE) * PX, (atan2(y, z - s.axis(x)) / tau) % 1 * ROUND
    def left(s, x, z): return s.spot(x, s.turned(x, z))
    def right(s, x, deg): return s.spot(x, radians(deg))


def masks(d, near, far, teal, thin=()):
    """Three channels as in lacquer_body.py: blue a stain of light, green distance into the brine, red distance into the gold.
    near: strokes on the left side, ([picture points], (first mm, last mm)). far: the same as (x, degrees round), 0 the back, 270 the right side.
    teal: ('near' or 'far', point, radius mm). thin: hairlines on the left side."""
    import cv2
    from scipy.ndimage import distance_transform_edt as edt
    rng = np.random.default_rng(5); SS = 2; H, W, pad = ROUND, WIDE, 60; gold, fine = np.zeros((H * SS * 3, W * SS), 'uint8'), np.zeros((H * SS * 3, W * SS), 'uint8')
    sdf = lambda m, r=8.: (cv2.GaussianBlur((edt(m) - edt(~m)).clip(-3 * r, 3 * r).astype('f'), (0, 0), 1.5) / r * .5 + .5).clip(0, 1)
    def stroke(im, P, w0, w1, rough):
        P = np.array(P, float); q = []
        for i in range(1, len(P)): P[i, 1] += H * round((P[i - 1, 1] - P[i, 1]) / H)      # the short way round
        for a, b in zip(P, P[1:]): n = max(2, int(np.linalg.norm(b - a) / 16)); q += [a + (b - a) * i / n + (rng.normal(0, rough * PX, 2) if i else 0) for i in range(n)]
        q.append(P[-1]); q = np.array(q); w = np.linspace(w0, w1, len(q)) * (1 + .35 * np.sin(np.arange(len(q)) * 1.7 + rng.uniform(0, 6)) * rng.uniform(.4, 1, len(q))); q[:, 1] += H
        for a, b, k in zip(q, q[1:], w): cv2.line(im, tuple(int(v) for v in np.round(a * SS)), tuple(int(v) for v in np.round(b * SS)), 1, max(1, int(round(k * PX * SS))), cv2.LINE_8)
    def left(p): return d.left(*d.pic(*p))
    def right(p): return d.right(*p)
    for p, w in near: stroke(gold, [left(q) for q in p], *w, .35)
    for p, w in far: stroke(gold, [right(q) for q in p], *w, .35)
    for p in thin: stroke(fine, [left(q) for q in p], .5, .25, .2)
    fold = lambda im: np.maximum.reduce(np.split(im, 3)); small = lambda im, k: np.pad(cv2.resize(fold(im).astype('f'), (W, H), interpolation=cv2.INTER_AREA) > k, ((pad, pad), (0, 0)), 'wrap')
    g, t = small(gold, .5), small(fine, .4); Y, X = np.mgrid[-pad:H + pad, :W]; wet = np.zeros(g.shape, bool)
    for how, p, r in teal: u, v = (left if how == 'near' else right)(p); wet |= (X - u) ** 2 + ((Y - v + H / 2) % H - H / 2) ** 2 < (r * PX) ** 2
    web = cv2.morphologyEx(g.astype('uint8'), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (29, 29))); g = (cv2.GaussianBlur(web.astype('f'), (0, 0), 2.2) > .5) | t      # metal pools where cracks meet
    wet &= g; halo = cv2.GaussianBlur(wet.astype('f'), (0, 0), 20); wet = cv2.GaussianBlur(wet.astype('f'), (0, 0), 1.5) > .5
    o = np.stack([halo * 1.5, sdf(wet), sdf(g & ~wet)], 2).clip(0, 1)[pad:-pad]; cv2.imwrite(d.mask, (o * 65535).round().astype('uint16')); print(d.mask, o.shape, 'gold', round(float(g.mean()), 4))


if '--masks' not in sys.argv:
    import bpy, bmesh
    from mathutils import Vector
    import starling as T, lacquer as Q, surfaces
    import kit
    from kit import material, finish, lathe, tube, plate, loft, smoothline
    FPS = T.FPS


def nodes(nt):
    """Shorthand for shader sums."""
    N, L = nt.nodes.new, nt.links.new
    def math(op, a, b=None, c=None, clamp=False):
        q = N('ShaderNodeMath'); q.operation = op; q.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if hasattr(v, 'links'): L(v, q.inputs[i])
            else: q.inputs[i].default_value = v
        return q.outputs[0]
    def step(v, lo, hi): q = N('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; q.inputs[1].default_value = lo; q.inputs[2].default_value = hi; L(v, q.inputs[0]); return q.outputs[0]
    def place(): s = N('ShaderNodeSeparateXYZ'); L(N('ShaderNodeTexCoord').outputs['Object'], s.inputs[0]); return [math('MULTIPLY', v, 1000) for v in s.outputs]
    return N, L, math, step, place


def look_up(d):
    def f(nt):
        N, L, math, step, place = nodes(nt); x, y, z = place(); x0, k = d.bend; back = math('MAXIMUM', math('SUBTRACT', x0, x), 0)
        z = math('MULTIPLY_ADD', math('MULTIPLY', back, back), k, z); u = math('MULTIPLY_ADD', x, 1 / LENGTH, BEFORE / LENGTH); v = math('SUBTRACT', 1, math('FRACT', math('MULTIPLY_ADD', math('ARCTAN2', y, z), 1 / tau, 1.0)))
        t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(d.mask, check_existing=True); t.image.colorspace_settings.name = 'Non-Color'; t.interpolation = 'Cubic'; t.extension = 'REPEAT'
        q = N('ShaderNodeCombineXYZ'); L(u, q.inputs[0]); L(v, q.inputs[1]); L(q.outputs[0], t.inputs[0]); return t.outputs[0]
    return f


def steel(tone=lambda n, c: c, rough=(.50, .36)):
    """Dark satin steel, brushed along the blade, bright where the edges are worn. tone(nodes, colour) changes the colour before the wear."""
    def f(nt, b):
        N, L, math, step, place = nodes(nt); g, ramp, noise, mix = surfaces.g, surfaces.ramp, surfaces.noise, surfaces.mix; b.inputs['Metallic'].default_value = 1
        brush = noise(nt, 420, 5, .7, (.035, 1, 1)); cloud = noise(nt, 38, 6, .65, (.5, 1, 1)); pits = noise(nt, 330, 3, .6)
        c = ramp(nt, brush, [(.30, (.26, .262, .27)), (.55, (.37, .371, .38)), (.75, (.47, .47, .472))]); c = mix(nt, .55, c, ramp(nt, cloud, [(.30, g(.48)), (.62, g(1))]), 'MULTIPLY')
        c = tone((nt, N, L, math, step, place), c); c = mix(nt, surfaces.edges(nt, .8, .0005), c, (.62, .62, .61)); L(c.outputs[2], b.inputs['Base Color'])
        r = ramp(nt, brush, [(.3, g(rough[0])), (.7, g(rough[1]))]); L(math('MULTIPLY_ADD', ramp(nt, pits, [(.62, g(0)), (.72, g(1))]).outputs[0], .05, r.outputs[0]), b.inputs['Roughness'])
        surfaces.bump(nt, b, brush, .10, .00003); surfaces.bump(nt, b, pits, .10, .00006)
    return f


def feather(nt, b):
    """Black lacquer cut into barbs that run out and back from the quill. The colour attribute 'vane' holds the place along and across."""
    N, L, math, step, place = nodes(nt); a = N('ShaderNodeAttribute'); a.attribute_name = 'vane'; s = N('ShaderNodeSeparateColor'); L(a.outputs['Color'], s.inputs[0]); u, v, long = s.outputs
    off = math('ABSOLUTE', math('MULTIPLY_ADD', v, 2, -1)); wave = math('SINE', math('MULTIPLY', math('MULTIPLY_ADD', off, -.16, u), math('MULTIPLY', long, 520))); barb = math('MULTIPLY_ADD', wave, .5, .5)
    base = surfaces.ramp(nt, surfaces.noise(nt, 60, 4), [(.3, (.0050, .0046, .0046)), (.7, (.0130, .0112, .0104))]); c = surfaces.mix(nt, math('MULTIPLY', step(barb, .5, 1), .45).node, base, (.034, .029, .026)); c = surfaces.mix(nt, surfaces.edges(nt, .7, .0004), c, (.130, .086, .050)); L(c.outputs[2], b.inputs['Base Color'])
    L(math('MULTIPLY_ADD', barb, -.12, .42), b.inputs['Roughness']); h = N('ShaderNodeBump'); h.inputs['Strength'].default_value = .8; h.inputs['Distance'].default_value = .00018; L(barb, h.inputs['Height']); L(h.outputs[0], b.inputs['Normal'])


def finishes(d, **extra):
    surfaces.build(); m = surfaces.metal; material('Lacquer', lambda nt, b: Q.lacquer(nt, b, look_up(d))); material('Blade', extra.pop('Blade', None) or steel())
    material('Leaf', m((.80, .50, .165), (.42, .215, .060), (.97, .74, .36), (.24, .40), .8)); material('Gunsteel', m((.235, .230, .222), (.075, .071, .068), (.50, .49, .47), (.24, .46))); material('Hollow', surfaces.paint((.006, .006, .007), .75))
    for k, f in extra.items(): material(k, f)


def rings(name, sets, mat, caps=True, **k):
    """A skin through rings of points, all with the same number."""
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in s] for s in sets]; n = len(R[0])
    for p, q in zip(R, R[1:]):
        for i in range(n): bm.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
    if caps: bm.faces.new(R[0]); bm.faces.new(R[-1])
    return finish(name, bm, mat, **k)


def ease(v, a, b): q = min(1.0, max(0.0, (v - a) / (b - a))); return q * q * (3 - 2 * q)


def mirrored(x, half):
    """A ring of a blade from half its section: (height, half thickness) from the back to the edge."""
    return [(x, y, z) for z, y in half] + [(x, -y, z) for z, y in half[::-1]]


def boolean(o, c, how='DIFFERENCE'):
    d = o.modifiers.new('B', 'BOOLEAN'); d.object = c; d.operation = how; d.solver = 'EXACT'; d.material_mode = 'TRANSFER'
    for q in bpy.context.selected_objects: q.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='B'); bpy.data.objects.remove(c); return o


def grip(d, shear=None, n=112, dense=()):
    """The lacquer. shear(s) gives (share, slope): the ring at s leans by share x slope x z, so that the mouth can be cut on the slant."""
    X = np.unique(np.r_[d.lo + (np.linspace(0, 1, 22) ** 2) * 8.4, np.arange(d.lo + 8.4, d.hi, 1.2), d.hi, dense]); out = []
    for x in X:
        ring = []; k, m = shear(x) if shear else (0, 0)
        for i in range(n):
            a = tau * i / n; q = x
            for _ in range(6 if k else 0): q = x + k * m * d.skin(q, a)[1]
            y, z = d.skin(q, a); ring.append((q, y, z))
        out.append(ring)
    o = rings('Grip', out, 'Lacquer', smooth=50); return o, out


def ampoule(o, d, at, tilt=0.0, k=1.0, half=4.3):
    """A window on the left side with a sealed glass of brine lying in it. at: its middle (x, z). tilt in degrees, up towards the blade. k scales its length."""
    c, s_ = cos(radians(tilt)), sin(radians(tilt)); L = 16.0 * k - half; turn = lambda u, v: (at[0] + u * c - v * s_, at[1] + u * s_ + v * c)
    ring = lambda r: [turn(L + r * sin(t), r * cos(t)) for t in [pi * i / 20 for i in range(21)]] + [turn(-L - r * sin(t), -r * cos(t)) for t in [pi * i / 20 for i in range(21)]]
    deep = d.side(*at); y = deep - 4.6; boolean(o, plate('Pocket', ring(half), 15, 'Hollow', at=(0, deep - 1.2, 0), smooth=40)); o['bone'] = 'frame'
    tube('Rim', [(x, d.side(x, z, -.12), z) for x, z in ring(half - .05)], .42, 'Gunsteel', n=10, closed=True)
    ax = (c, 0, s_); org = (at[0], y, at[1]); f = lambda pts: [((u + 106) * k + (.3 if u > -106 else -.3), r) for u, r in pts]
    lathe('Cap', f([(-119.4, 0), (-119.4, 1.6), (-118.6, 2.6), (-117.2, 3.3), (-112.6, 3.45), (-112.4, 3.2), (-111.8, 3.2), (-111.6, 3.45), (-110.6, 3.45), (-110.2, 3.1), (-110.2, 0)]), 'Gunsteel', at=org, axis=ax, n=40)
    lathe('Glass', f([(-110.6, 0), (-110.6, 3.05), (-95.6, 3.05), (-93.8, 2.7), (-92.6, 1.7), (-92.1, 0), (-92.5, 0), (-93.0, 1.5), (-94.0, 2.35), (-95.7, 2.65), (-110.4, 2.65), (-110.4, 0)]), 'Glass', at=org, axis=ax, n=40, cap=False)
    lathe('Brine', f([(-110.0, 0), (-110.0, 2.5), (-95.8, 2.5), (-94.1, 2.2), (-93.2, 1.4), (-92.8, 0)]), 'Brine', at=org, axis=ax, n=32, bone='brine')


def bones(at, d, tilt=0.0, k=1.0):
    c, s = cos(radians(tilt)), sin(radians(tilt)); y = d.side(*at) - 4.6; p = lambda u: (at[0] + u * k * c, y, at[1] + u * k * s)
    return {'root': ((0, 0, 0), (40, 0, 0), None), 'frame': ((-70, 0, 0), (-30, 0, 0), 'root'), 'brine': (p(13.2), p(-4), 'frame')}


def clips(o):
    """Idle only. Drawing the blade is the hand's job. The scale of the bone brine empties the ampoule."""
    P = o.pose.bones
    for b in P: b.rotation_mode = 'QUATERNION'; b.location = (0, 0, 0); b.scale = (1, 1, 1); b.rotation_quaternion = (1, 0, 0, 0)
    o.animation_data_create(); a = bpy.data.actions.new('Idle'); o.animation_data.action = a; n = round(FPS)
    for f in range(n + 1): P['brine'].keyframe_insert('scale', frame=f)
    a.use_fake_user = True; a.use_frame_range = True; a.frame_start, a.frame_end = 0, n; a.use_cyclic = True
    t = o.animation_data.nla_tracks.new(); t.name = 'Idle'; t.strips.new('Idle', 0, a); t.mute = True; o.animation_data.action = None
    return {'note_hz': 0, 'recoil_mm': 0, 'clips': {'Idle': n}}


VIEWS = {'open': ((.107, 1.9, 0), (.107, 0, 0), .56), 'other': ((.107, -1.9, 0), (.107, 0, 0), .56), 'grip': ((-.055, 1.5, 0), (-.055, 0, 0), .26), 'back': ((.107, .55, 1.8), (.107, 0, 0), .56), 'root': ((.16, .30, .13), (.01, 0, 0), None),
         'tip': ((.42, .30, .12), (.29, 0, 0), None), 'eye': ((-.30, .16, .17), (0, 0, 0), None), 'slot': ((-.13, .19, .06), (-.115, .01, 0), None), 'end': ((-.30, .13, .05), (-.13, 0, -.003), None), 'fork': ((.09, .16, .06), (.015, 0, 0), None), 'under': ((-.04, .22, -.24), (-.02, 0, 0), None)}


def attach(env, name, finish_, model, bone_map):
    """Gives a blade's module what bake.py and starling.py ask of it."""
    def build():
        was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), finish_()); return T.build(model)
    env.update(NAME=name, FPS=FPS, BONES=bone_map, build=build, rig=lambda: T.rig(name, bone_map), bind=lambda r, parts: T.bind(r, parts, name), clips=clips)


def spin(name, folder, lo, hi, frames=150):
    """The blade turns once about its length: the player's side, the back, the other side, the edge. 30 frames a second."""
    bpy.ops.wm.open_mainfile(filepath=os.path.join(folder, f'{name}_Baked.blend')); o = bpy.data.objects['SK_' + name]; T.studio(20, (1280, 480)); bpy.context.scene.render.use_persistent_data = True
    for f in range(lo, min(hi, frames)): o.rotation_euler.x = tau * f / frames; T.shoot(os.path.join(folder, 'f', f'{f:04d}.png'), (.22, .74, .20), (.10, 0, 0), lens=46)


def main(env):
    name = env['NAME']
    if '--film' in sys.argv: i = sys.argv.index('--film'); n = [int(v) for v in sys.argv[i + 1:i + 3]] or [0, 150]; spin(name, sys.argv[sys.argv.index('--out') + 1], *n); return
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--samples', type=int, default=24); p.add_argument('--scale', type=float, default=.7); p.add_argument('--views', default='open,eye'); p.add_argument('--baked', action='store_true'); a = p.parse_args(); os.makedirs(a.out, exist_ok=True)
    if a.baked: bpy.ops.wm.open_mainfile(filepath=os.path.join(a.out, f'{name}_Baked.blend'))
    else: parts, _ = env['build'](); print(len(parts), 'parts', sum(sum(len(f.vertices) - 2 for f in o.data.polygons) for o in parts), 'triangles'); r = env['rig'](); env['bind'](r, parts); clips(r)
    T.studio(a.samples, (int(1800 * a.scale), int(1200 * a.scale)))
    for v in a.views.split(','): eye, to, wide = VIEWS[v]; T.shoot(os.path.join(a.out, f'{name}_{v}.png'), eye, to, lens=60, ortho=wide)

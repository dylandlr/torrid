"""Mended, Oakum's blade. Same interface as lacquer.py, so bake.py --item mended bakes and exports it.

A steel blade broke and was joined with gold. It is one solid piece, fixed in its guard. The first version folded: each join was a
hinge, the shards folded flat on each other to alternate sides, like a carpenter's rule, and slid into the handle. dyl took the
folding out on 24 December 2026. --folding still builds that one, as MendedFolding.
Shape and seams follow Docs/Armoury/Concepts/Blade/mended_master.jpg. The picture's blade is 311 mm for this handle; this one is 360.
Millimetres. X from the front of the guard (0) to the tip, Z to the back of the blade, Y to the left. The rest pose is open.

    python Tools/armoury/mended.py --masks               draws the seam masks (needs OpenCV)
    python Tools/armoury/mended.py --out DIR [--views open,fold,...] [--samples 64] [--scale 1] [--check]
    python Tools/armoury/mended.py --out DIR --film [first last]      frames from the baked model in DIR
--folding goes with any of these, and with bake.py. --check is for the folding one.
"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from math import pi, sin, cos, tau, radians, atan2, acos

FOLDS = '--folding' in sys.argv
if FOLDS: sys.argv.remove('--folding')
NAME = 'MendedFolding' if FOLDS else 'Mended'
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Docs', 'Armoury', 'Source')
SHARDS, STEP, LONG = 5, 72.0, 360.0
TOP = 11.7                                                     # the back of the blade; the edge runs from -11.9 up to -10.5
edge = lambda x: -11.9 + 1.4 * x / LONG
thick = lambda x: 3.6 - 1.2 * x / LONG if FOLDS else 5.0 - 1.5 * x / LONG      # folded, five of them had to fit in the handle
CUT = [STEP * i for i in range(1, SHARDS)]                     # hinge lines
SIDE = [1, -1, 1, -1]                                          # the face each hinge pin lies in
PIN = [s * (thick(x) / 2 + .15) for s, x in zip(SIDE, CUT)]
REAR = -(STEP + 2 * 5.0 + 5.0)                                 # how far behind the guard the folded stack reaches
OVER = 12.0                                                    # the blade runs this far past its seat while it folds, or the shards would strike the guard
GROW = 9.0                                                     # the handle is this much longer behind the fist than the picture's, so that the window shows
SLOT = (-122.0 - GROW, -90.0 - GROW, .3, 4.3)                                # the ampoule's window: x from, x to, centre z, half height
JAW, REACH = 9.0, 8.4                                          # jaw hinge from the middle, jaw length
LEAN = acos((JAW - 1.95) / REACH)                              # the jaws lean forward until they touch the blade

# The breaks, as (share of the width from the back, distance from the hinge line). They stay within 5 mm of it, or the folded stack
# would not fit between the guard and the ampoule.
BREAKS = [[(0, -4.6), (.16, -2.0), (.33, 1.6), (.45, 4.4), (.62, 1.2), (.80, -1.4), (1, -3.6)],
          [(0, 4.8), (.20, 2.2), (.36, -1.2), (.52, -4.4), (.70, -1.0), (.86, 2.2), (1, 3.8)],
          [(0, 3.2), (.15, 4.6), (.38, .8), (.55, -2.6), (.74, -4.6), (1, -2.2)],
          [(0, 2.6), (.28, 1.2), (.46, -1.8), (.68, .6), (.85, 3.4), (1, 4.4)]]
# Handle outline from the picture: x, centre z, half height. Half thickness is the picture's, a fifth thicker for the hand.
OUT = [(-146.4, -2.0, 3.2, 3.0), (-145, -2.0, 7.2, 6.4), (-142, -2.1, 12.2, 9.8), (-138, -2.2, 15.7, 11.9), (-134, -2.2, 17.4, 12.8), (-129, -2.3, 18.4, 13.1), (-125, -2.2, 18.5, 13.0),
       (-120, -1.7, 17.5, 12.8), (-115, -1.1, 16.1, 12.6), (-110, -.5, 15.0, 12.5), (-105, -.1, 14.7, 12.7), (-98, 0, 14.8, 13.0), (-90, 0, 15.3, 13.4), (-80, 0, 16.0, 13.8), (-70, -.1, 16.7, 14.0),
       (-60, -.2, 16.9, 14.2), (-50, -.1, 16.4, 14.0), (-40, .1, 15.8, 13.7), (-32, .1, 15.3, 13.4), (-25, .1, 15.1, 13.3), (-19, 0, 15.2, 13.3), (-14, -.4, 15.8, 13.3), (-10, -1.1, 17.1, 13.4), (-7, -2.0, 18.9, 13.6), (-3.8, -2.9, 21.2, 14.1)]
OUT = [(x - GROW if x < -100 else x, *r) for x, *r in OUT]
SQ = 2.35


def shape(x):
    from scipy.interpolate import PchipInterpolator
    if not hasattr(shape, 'f'): o = np.array(OUT); shape.f = PchipInterpolator(o[:, 0], o[:, 1:])
    return shape.f(np.clip(x, OUT[0][0], OUT[-1][0]))


def skin(x, a):
    """A point on the handle. a in radians: 0 is the back, a quarter turn is the left side (+Y), the one the player sees in the reversed hold."""
    z, h, t = shape(x); e = 2 / SQ; f = lambda v: abs(v) ** e * (1 if v >= 0 else -1); return t * f(sin(a)), z + h * f(cos(a))


def breakline(i):
    """Hinge line i as a jagged line of (x, z), back to edge."""
    rng = np.random.default_rng(40 + i); v = np.linspace(0, 1, 29); p = np.array(BREAKS[i]); d = np.interp(v, p[:, 0], p[:, 1]); j = rng.normal(0, .28, 29); j[[0, -1]] = 0; x = CUT[i] + np.clip(d + j, -5, 5)
    return np.c_[x, TOP + .4 + (edge(CUT[i]) - .8 - TOP) * v]


# ---------------------------------------------------------------- masks
MASK = {'grip': (160.0, 160.0, 1600, 1000), 'blade': (10.0, 380.0, 3800, 280), 'solid': (10.0, 380.0, 3800, 280)}      # millimetres before zero, length, pixels along, pixels across


def masks():
    """Three channels as in lacquer_body.py: blue a stain of light, green distance into the brine, red distance into the gold."""
    import cv2
    from scipy.ndimage import distance_transform_edt as edt
    px = 10; rng = np.random.default_rng(3); SS = 2
    disc = lambda d: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))
    sdf = lambda m, r=8.: (cv2.GaussianBlur((edt(m) - edt(~m)).clip(-3 * r, 3 * r).astype('f'), (0, 0), 1.5) / r * .5 + .5).clip(0, 1)
    def stroke(im, P, w0, w1, rough=.35):
        """A cracked line through pixel points: jagged, of uneven width, w0 to w1 mm wide."""
        P = np.array(P, float); q = []
        for a, b in zip(P, P[1:]):
            n = max(2, int(np.linalg.norm(b - a) / (1.6 * px))); q += [a + (b - a) * i / n + (rng.normal(0, rough * px, 2) if i else 0) for i in range(n)]
        q.append(P[-1]); q = np.array(q); w = np.linspace(w0, w1, len(q)) * (1 + .35 * np.sin(np.arange(len(q)) * 1.7 + rng.uniform(0, 6)) * rng.uniform(.4, 1, len(q)))
        for a, b, k in zip(q, q[1:], w): cv2.line(im, tuple(int(v) for v in np.round(a * SS)), tuple(int(v) for v in np.round(b * SS)), 1, max(1, int(round(k * px * SS))), cv2.LINE_8)
    def write(name, gold, thin, teal, wrap):
        H, W = gold.shape[0] // SS, gold.shape[1] // SS; pad = 60 if wrap else 0
        g = cv2.resize(gold.astype('f'), (W, H), interpolation=cv2.INTER_AREA) > .5; t = cv2.resize(thin.astype('f'), (W, H), interpolation=cv2.INTER_AREA) > .4
        if pad: g, t, teal = [np.pad(q, ((pad, pad), (0, 0)), 'wrap') for q in (g, t, teal)]
        web = cv2.morphologyEx(g.astype('uint8'), cv2.MORPH_CLOSE, disc(29)); g = (cv2.GaussianBlur(web.astype('f'), (0, 0), 2.2) > .5) | t      # metal pools where cracks meet
        wet = g & teal; halo = cv2.GaussianBlur(wet.astype('f'), (0, 0), 20 if wrap else 9); wet = cv2.GaussianBlur(wet.astype('f'), (0, 0), 1.5) > .5
        o = np.stack([halo * 1.5, sdf(wet), sdf(g & ~wet)], 2).clip(0, 1); o = o[pad:len(o) - pad] if pad else o
        cv2.imwrite(os.path.join(HERE, f'mended_{name}.png'), (o * 65535).round().astype('uint16')); print(name, o.shape, 'gold', round(float(g.mean()), 4))
    # Handle: x along, angle round. The left side is traced from the picture, mirrored; its crop has 9.54 pixels to the millimetre.
    B0, _, W, H = MASK['grip']; gold, thin = np.zeros((H * SS, W * SS), 'uint8'), np.zeros((H * SS, W * SS), 'uint8')
    def round_(x, a): y, z = skin(x, a); return (atan2(y, z) / tau) % 1 * H
    def pic(cx, cy):
        x, z = (cx - 1430) * .1048 - (GROW if cx < 400 else 0), (228 - cy) * .1048; c, h, _ = shape(x); r = np.clip((z - c) / h, -1, 1); r = r if abs(r) < .93 else np.sign(r); a = acos(abs(r) ** (SQ / 2) * (1 if r >= 0 else -1)); return (x + B0) * px, round_(x, a)
    def far(x, deg): x -= GROW if x < -110 else 0; v = round_(x, radians(deg)); return (x + B0) * px, v + (H if deg >= 359.9 and v < H / 2 else 0)
    for q, w in (([(85, 150), (130, 180), (165, 215), (210, 240), (225, 245)], (1.7, 1.2)), ([(225, 245), (250, 215), (285, 165), (295, 120), (325, 88)], (1.5, 1.2)), ([(225, 245), (222, 290), (205, 345), (185, 400), (182, 419)], (1.5, 1.2)),
                 ([(865, 72), (920, 88), (960, 118), (1020, 125), (1050, 165), (1080, 200), (1095, 235)], (.8, 1.7)), ([(1025, 82), (1020, 125)], (1.0, 1.3)), ([(1095, 235), (1140, 225), (1180, 235), (1235, 270), (1250, 310), (1280, 365)], (1.5, .9)),
                 ([(1180, 235), (1250, 215), (1300, 205), (1350, 165), (1420, 135)], (.9, 1.7)), ([(1250, 215), (1240, 270)], (.8, .9)), ([(1095, 235), (1050, 270), (1025, 310), (990, 345), (940, 380)], (1.4, 1.0))): stroke(gold, [pic(*p) for p in q], *w)
    for q in ([(255, 228), (310, 233)], [(1050, 275), (920, 295), (780, 345)]): stroke(thin, [pic(*p) for p in q], .5, .25, .2)
    for q, w in (([(-130.8, 180), (-126, 215), (-128, 250)], (1.2, 1.5)), ([(-128, 250), (-118, 290), (-121, 325), (-115.8, 360)], (1.5, 1.2)), ([(-128, 250), (-136, 262), (-141, 285)], (1.3, 1.6)),
                 ([(-59, 360), (-64, 335), (-58, 310), (-66, 285)], (.9, 1.6)), ([(-66, 285), (-60, 250), (-64, 215), (-51.4, 180)], (1.6, 1.0)), ([(-66, 285), (-78, 270), (-86, 276)], (1.3, .5)),
                 ([(-42.4, 360), (-36, 330), (-38, 300), (-28, 275)], (1.0, 1.4)), ([(-28, 275), (-20, 262), (-12, 268), (-1, 258)], (1.4, 1.6)), ([(-28, 275), (-24, 240), (-20, 210), (-15.7, 180)], (1.4, .9))): stroke(gold, [far(*p) for p in q], *w)
    stroke(thin, [far(-86, 276), far(-98, 262), far(-104, 270)], .5, .2, .2)
    Y, X = np.mgrid[:H, :W]; near = lambda p, r, s=1: ((X - p[0]) / s) ** 2 + (Y - p[1]) ** 2 < (r * px) ** 2
    teal = near(pic(228, 248), 4.2) | near(pic(1105, 233), 4.6, 1.3) | near(far(-128, 250), 3.6) | near(far(-66, 285), 4.4)
    write('grip', gold, thin, teal, True)
    # Blade: the breaks go right through, so both sides share one picture.
    B0, _, W, H = MASK['blade']; gold, thin = np.zeros((H * SS, W * SS), 'uint8'), np.zeros((H * SS, W * SS), 'uint8'); at = lambda x, z: ((x + B0) * px, (14 - z) * px)
    line = [breakline(i) for i in range(4)]
    for i, p in enumerate(line): stroke(gold, [at(*q) for q in p], 1.3 + .2 * (i % 2), 1.5, .0)
    def off(i, v): return tuple(line[i][int(round(v * 28))])
    arms = [(off(0, .45), (84, -1.5), (93, .8), (104, 4.8), (112, 5.6), (122, TOP + 1), 1.4, 1.3), (off(0, .30), (62, 6.8), (50, 5), (39, 9.4), (33, TOP + 1), 1.2, 1.5), (off(0, .8), (60, -5.2), (47, -8), (41, edge(40) - 1), 1.0, 1.0),
            (off(1, .52), (128, .8), (114, 5.2), 1.4, .9), (off(1, .70), (157, -6), (168, -8.6), (175, edge(175) - 1), 1.1, .9), (off(2, .38), (229, 5.2), (241, 1.6), (250, 1.0), (263, -4.4), (270, edge(270) - 1), 1.4, 1.0),
            (off(2, .55), (203, .4), (190, 4.2), (181, 3.4), 1.3, .6), (off(3, .46), (300, 1.2), (309, -3.4), (316, edge(316) - 1), 1.3, 1.0)]
    for *p, a, b in arms: stroke(gold, [at(*q) for q in p], a, b)
    for p in ([(181, 3.4), (169, 6.2), (160, 5.6)], [(241, 1.6), (252, 6.6), (257, 9.8)], [(93, .8), (99, -4.6), (103, -6)]): stroke(thin, [at(*q) for q in p], .45, .2, .25)
    Y, X = np.mgrid[:H, :W]; teal = np.zeros((H, W), bool)
    for p, r, s in ((at(77, -.6), 3.4, 1.7), (at(137, -.4), 3.0, 1.6), (at(222, 3.2), 3.2, 1.8), (at(287, .2), 3.0, 1.2)): teal |= near(p, r, s)
    write('blade', gold, thin, teal, False)
    # The solid blade has no hinges to keep clear of, so its breaks are traced from the picture: 1183 pixels from guard to tip, 100 across.
    rng = np.random.default_rng(11); gold, thin = np.zeros((H * SS, W * SS), 'uint8'), np.zeros((H * SS, W * SS), 'uint8')
    def pic(cx, cy): x = (cx - 693) * LONG / 1183; k = (cy - 180) / 100; return at(x, TOP + .6 + (edge(x) - TOP - 1.2) * k)
    for q, w in (([(772, 178), (795, 195), (822, 216)], (2.6, 1.5)), ([(822, 216), (802, 248), (782, 282)], (1.4, 1.3)), ([(822, 216), (858, 215), (885, 235), (925, 250), (945, 282)], (1.4, 1.6)),
                 ([(925, 250), (960, 235), (990, 225), (1022, 205), (1028, 178)], (1.5, 1.0)), ([(1022, 205), (1060, 203), (1085, 195), (1100, 178)], (1.0, 1.7)), ([(1060, 203), (1095, 215), (1120, 228), (1185, 243)], (1.1, 1.3)),
                 ([(1145, 282), (1165, 255), (1185, 243), (1240, 235), (1285, 215), (1318, 200), (1340, 178)], (1.6, 1.7)), ([(1285, 215), (1320, 230), (1370, 240), (1400, 255), (1415, 282)], (1.2, 1.0)),
                 ([(1580, 178), (1575, 208)], (1.7, 1.3)), ([(1575, 208), (1550, 240), (1528, 282)], (1.4, 1.4)), ([(1575, 208), (1605, 235), (1632, 250), (1645, 282)], (1.2, 1.3))): stroke(gold, [pic(*p) for p in q], *w)
    for q in ([(858, 215), (885, 205), (892, 178)], [(960, 235), (1000, 252), (1030, 256)], [(1400, 255), (1440, 262), (1462, 258)]): stroke(thin, [pic(*p) for p in q], .5, .3, .25)
    teal = np.zeros((H, W), bool)
    for p, r, s in (((868, 222), 3.4, 2.4), ((1235, 235), 2.9, 3.6), ((1562, 224), 4.0, 1.1)): teal |= near(pic(*p), r, s)
    write('solid', gold, thin, teal, False)


if '--masks' in sys.argv: masks(); sys.exit()

import bpy
from mathutils import Vector, Matrix
import starling as T, lacquer as Q, surfaces
from kit import *

FPS = T.FPS
BONES = {'root': ((0, 0, 0), (40, 0, 0), None), 'frame': ((-70, 0, 0), (-30, 0, 0), 'root'), 'jaw_l': ((-.4, JAW, 0), (-.4, JAW, 12), 'frame'), 'jaw_r': ((-.4, -JAW, 0), (-.4, -JAW, 12), 'frame'), 'brine': ((-92.5 - GROW, 8.6, SLOT[2]), (-112 - GROW, 8.6, SLOT[2]), 'frame'),
         'shard_0': ((0, 0, 0), (30, 0, 0), 'frame')}
if not FOLDS: BONES = {k: BONES[k] for k in ('root', 'frame', 'brine')}
for i, (x, y) in enumerate(zip(CUT, PIN) if FOLDS else ()): BONES[f'shard_{i + 1}'] = ((x, y, 0), (x + 30, y, 0), f'shard_{i}')


def look_up(name, polar):
    def f(nt):
        N, L = nt.nodes.new, nt.links.new; before, length, _, across = MASK[name]
        def math(op, a, b=None, c=None):
            q = N('ShaderNodeMath'); q.operation = op
            for i, v in enumerate((a, b, c)):
                if v is None: continue
                if hasattr(v, 'links'): L(v, q.inputs[i])
                else: q.inputs[i].default_value = v
            return q.outputs[0]
        s = N('ShaderNodeSeparateXYZ'); L(N('ShaderNodeTexCoord').outputs['Object'], s.inputs[0]); x, y, z = s.outputs
        u = math('MULTIPLY_ADD', x, 1000 / length, before / length)
        v = math('SUBTRACT', 1, math('FRACT', math('MULTIPLY_ADD', math('ARCTAN2', y, z), 1 / tau, 1.0))) if polar else math('SUBTRACT', 1, math('MULTIPLY_ADD', z, -10000 / across, 140 / across))
        t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(HERE, f'mended_{name}.png'), check_existing=True); t.image.colorspace_settings.name = 'Non-Color'; t.interpolation = 'Cubic'; t.extension = 'REPEAT' if polar else 'EXTEND'
        q = N('ShaderNodeCombineXYZ'); L(u, q.inputs[0]); L(v, q.inputs[1]); L(q.outputs[0], t.inputs[0]); return t.outputs[0]
    return f


def steel(nt, b):
    """Dark satin steel, brushed along the blade and brighter where it was ground, joined with gold."""
    N, L = nt.nodes.new, nt.links.new; g, ramp, noise, mix = surfaces.g, surfaces.ramp, surfaces.noise, surfaces.mix
    def math(op, a, b_=None, c=None, clamp=False):
        q = N('ShaderNodeMath'); q.operation = op; q.use_clamp = clamp
        for i, v in enumerate((a, b_, c)):
            if v is None: continue
            if hasattr(v, 'links'): L(v, q.inputs[i])
            else: q.inputs[i].default_value = v
        return q.outputs[0]
    def step(v, lo, hi): q = N('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; q.inputs[1].default_value = lo; q.inputs[2].default_value = hi; L(v, q.inputs[0]); return q.outputs[0]
    def blend(f, a, c): q = N('ShaderNodeMix'); q.data_type = 'RGBA'; L(f, q.inputs[0]); L(a, q.inputs[6]); L(c, q.inputs[7]); return q.outputs[2]
    q = N('ShaderNodeSeparateColor'); L(look_up('blade' if FOLDS else 'solid', False)(nt), q.inputs[0]); gold_d, teal_d, halo = q.outputs; gold, teal = step(gold_d, .52, .60), step(teal_d, .44, .60)
    brush = noise(nt, 420, 5, .7, (.035, 1, 1)); cloud = noise(nt, 38, 6, .65, (.5, 1, 1)); pits = noise(nt, 330, 3, .6)
    c = ramp(nt, brush, [(.30, (.150, .152, .158)), (.55, (.225, .226, .232)), (.75, (.300, .300, .302))]); c = mix(nt, .55, c, ramp(nt, cloud, [(.30, g(.42)), (.62, g(1))]), 'MULTIPLY'); c = mix(nt, surfaces.edges(nt, .8, .0005), c, (.62, .62, .61))
    if not FOLDS:      # the ground face is polished: brighter than the flat above it, which keeps its scale
        o = N('ShaderNodeSeparateXYZ'); L(N('ShaderNodeTexCoord').outputs['Object'], o.inputs[0]); mm = lambda k: math('MULTIPLY', o.outputs[k], 1000)
        low, out = math('SUBTRACT', -1.0, mm(2)), math('SUBTRACT', mm(0), 14.5); point = math('MULTIPLY_ADD', mm(0), .665, math('MULTIPLY_ADD', mm(2), -.747, -.665 * (LONG - 27) + .747 * edge(LONG - 27) + 6.4)); ground = math('MAXIMUM', math('MULTIPLY', step(low, -.15, .15), step(out, -.3, .3)), step(point, -.15, .15))
        c = mix(nt, math('MULTIPLY', ground, .5).node, c, (.50, .50, .51))
    # Soot-dark beside the joins, where the steel was heated.
    c = mix(nt, math('MULTIPLY', step(gold_d, .10, .52), .55).node, c, (.040, .034, .034))
    leaf = ramp(nt, noise(nt, 260, 4), [(.30, (.42, .215, .060)), (.55, (.80, .50, .165)), (.8, (.95, .70, .32))]); water = N('ShaderNodeRGB'); water.outputs[0].default_value = (.004, .085, .080, 1)
    L(blend(teal, blend(gold, c.outputs[2], leaf.outputs[0]), water.outputs[0]), b.inputs['Base Color']); L(math('SUBTRACT', 1, teal), b.inputs['Metallic'])
    r = ramp(nt, brush, [(.3, g(.56)), (.7, g(.42))]); r2 = math('MULTIPLY_ADD', ramp(nt, pits, [(.62, g(0)), (.72, g(1))]).outputs[0], .14 if FOLDS else .05, r.outputs[0])
    if not FOLDS: r2 = math('MULTIPLY_ADD', ground, -.12, r2)
    L(math('MULTIPLY_ADD', gold, math('SUBTRACT', .30, r2), r2), b.inputs['Roughness'])
    pool = ramp(nt, noise(nt, 170, 4), [(.3, g(.45)), (.7, g(1))]); core = math('MULTIPLY', math('MULTIPLY', step(teal_d, .46, 1.0), math('MULTIPLY_ADD', halo, .9, .30)), pool.outputs[0]); power = math('ADD', core, math('MULTIPLY', halo, .03), clamp=True)
    e = N('ShaderNodeMix'); e.data_type = 'RGBA'; e.inputs[6].default_value = (0, 0, 0, 1); e.inputs[7].default_value = (.13, .90, .78, 1); L(power, e.inputs[0]); L(e.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0
    h = N('ShaderNodeBump'); h.inputs['Strength'].default_value = .85; h.inputs['Distance'].default_value = .00025; L(math('MULTIPLY', step(gold_d, .42, .85), math('MULTIPLY_ADD', noise(nt, 300, 3).outputs[0], .5, .75)), h.inputs['Height']); L(h.outputs[0], b.inputs['Normal'])
    surfaces.bump(nt, b, brush, .10, .00003); surfaces.bump(nt, b, pits, .10, .00006)


def finishes():
    surfaces.build(); m = surfaces.metal; material('Lacquer', lambda nt, b: Q.lacquer(nt, b, look_up('grip', True))); material('Shard', steel)
    material('Leaf', m((.80, .50, .165), (.42, .215, .060), (.97, .74, .36), (.24, .40), .8)); material('Gunsteel', m((.235, .230, .222), (.075, .071, .068), (.50, .49, .47), (.24, .46)))
    material('Hollow', surfaces.paint((.006, .006, .007), .75))


def boolean(o, c, how='DIFFERENCE', keep=False):
    d = o.modifiers.new('B', 'BOOLEAN'); d.object = c; d.operation = how; d.solver = 'EXACT'; d.material_mode = 'TRANSFER'
    for q in bpy.context.selected_objects: q.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='B')
    if not keep: bpy.data.objects.remove(c)
    return o


def copy(o, name): c = o.copy(); c.data = o.data.copy(); c.name = name; bpy.context.collection.objects.link(c); return c


def wedge(name, sections, mat='Shard'):
    """A prism between two outlines with the same number of points."""
    bm = bmesh.new(); A, B = [[bm.verts.new(p) for p in s] for s in sections]; n = len(A)
    for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(A); bm.faces.new(B); return finish(name, bm, mat, smooth=1)


def blade():
    """One ground blade; the folding one is then cut along the breaks. Flat faces and crisp lines, like the picture's."""
    tip, heel = (LONG, TOP), (LONG - 27, edge(LONG - 27)); root = 13.0
    o = plate('Blade', [(-5, TOP), tip, heel, (root, edge(root)), (root - 1.5, edge(root) + 1.0), (-5, edge(0) + 1.0)], 2, 'Shard', smooth=1)
    for v in o.data.vertices: v.co.y *= thick(v.co.x * 1000) / 2
    CREASE = -1.0; fine = .07                                  # height of the grind line, half thickness left at the edge
    for s in (1, -1):
        def ring(x, x2, low, high): return [(x, s * fine, low), (x2, s * thick(x) / 2, high), (x2, s * 9, high), (x, s * 9, low - 6), (x, s * fine, low - 6)]
        a = ring(root - .2, root + 3.4, edge(root) - .02, CREASE); b = ring(LONG + 10, LONG + 10, edge(LONG + 10) - .02, CREASE + .7); boolean(o, wedge('Grind', (a, b)))
        d = Vector((tip[0] - heel[0], tip[1] - heel[1])).normalized(); n = Vector((-d.y, d.x)); w = 6.4      # n points into the blade
        def face(p): t = thick(LONG - 15) / 2; f = lambda k: (p.x + n.x * k, p.y + n.y * k); q = lambda k, y: (f(k)[0], s * y, f(k)[1]); return [q(-.02, fine), q(w, t), q(w, 9), q(-8, 9), q(-8, fine)]
        boolean(o, wedge('Point', (face(Vector(heel) - d * 14), face(Vector(tip) + d * 12))))
    if not FOLDS:      # ground faces are flat, and the cuts lose the sharp marks of their edges
        o['bone'] = 'frame'; o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons)); return
    lines = [breakline(i) for i in range(4)]; far = [np.array([(-30, 30), (-30, -30)])] + [np.r_[[(p[0, 0], 30)], p, [(p[-1, 0], -30)]] for p in lines] + [np.array([(LONG + 30, 30), (LONG + 30, -30)])]
    for i in range(SHARDS):
        a, b = far[i].copy(), far[i + 1].copy(); a[:, 0] += .06 if i else 0; b[:, 0] -= .06
        cell = plate('Cell', [tuple(p) for p in a] + [tuple(p) for p in b[::-1]], 30, 'Shard', smooth=1); s = boolean(copy(o, f'Shard{i}'), cell, 'INTERSECT'); s['bone'] = f'shard_{i}'
    bpy.data.objects.remove(o)
    plate('Tongue', [(-19, -3), (-4, -3), (-4, 3), (-19, 3)], 2.0, 'Gunsteel', bone='shard_0', bevel=.3)      # keeps the blade in the handle while it runs forward


def hinges():
    for i, (x, y) in enumerate(zip(CUT, PIN)):
        s = SIDE[i]; p = breakline(i)
        for k, (z, b) in enumerate(((8.4, i), (4.9, i + 1), (-2.4, i), (-6.0, i + 1))): lathe(f'Knuckle{i}{k}', [(-1.6, 0), (-1.6, .42), (-1.4, .62), (1.4, .62), (1.6, .42), (1.6, 0)], 'Leaf', at=(x, y - s * .30, z), axis=(0, 0, 1), n=20, bone=f'shard_{b}')


def handle():
    X = np.unique(np.r_[np.linspace(-146.4 - GROW, -138 - GROW, 22), np.arange(-138 - GROW, -3.8, 1.2), -3.8]); S = [((x, 0, shape(x)[0]), (0, 0, 1), shape(x)[1], (0, 1, 0), shape(x)[2], SQ) for x in X]
    o = loft('Grip', S, 'Lacquer', n=112, smooth=50)
    lx, z0, z1 = REAR - .5, edge(0) - .5, TOP + .6
    hole = lambda n: plate(n, [(lx, z0), (6, z0), (6, z1), (lx, z1)], 2 * (JAW - .35), 'Hollow', smooth=20)
    if FOLDS: boolean(o, hole('Room'))
    r = SLOT[3]; a, b, c = SLOT[0] + r, SLOT[1] - r, SLOT[2]
    ring = lambda k: [(b + k * sin(t), c + k * cos(t)) for t in [pi * i / 20 for i in range(21)]] + [(a - k * sin(t), c - k * cos(t)) for t in [pi * i / 20 for i in range(21)]]
    boolean(o, plate('Pocket', ring(r), 9, 'Hollow', at=(0, 9.0, 0), smooth=40)); o['bone'] = 'frame'
    # A thin dark rim lines the window. It follows the lacquer's curve.
    q = []
    for x, z in ring(r - .05): cz, h, t = shape(x); q.append((x, t * max(0, 1 - abs((z - cz) / h) ** SQ) ** (1 / SQ) - .12, z))
    tube('Rim', q, .42, 'Gunsteel', n=10, closed=True)
    y = 8.6; ax = (1, 0, 0); lathe('Cap', [(-119.4, 0), (-119.4, 1.6), (-118.6, 2.6), (-117.2, 3.3), (-112.6, 3.45), (-112.4, 3.2), (-111.8, 3.2), (-111.6, 3.45), (-110.6, 3.45), (-110.2, 3.1), (-110.2, 0)], 'Gunsteel', at=(-GROW, y, c), axis=ax, n=40)
    glass = [(-110.6, 0), (-110.6, 3.05), (-95.6, 3.05), (-93.8, 2.7), (-92.6, 1.7), (-92.1, 0), (-92.5, 0), (-93.0, 1.5), (-94.0, 2.35), (-95.7, 2.65), (-110.4, 2.65), (-110.4, 0)]
    lathe('Glass', glass, 'Glass', at=(-GROW, y, c), axis=ax, n=40, cap=False); lathe('Brine', [(-110.0, 0), (-110.0, 2.5), (-95.8, 2.5), (-94.1, 2.2), (-93.2, 1.4), (-92.8, 0)], 'Brine', at=(-GROW, y, c), axis=ax, n=32, bone='brine')
    # Guard: a flat gold disc, taller below than above, with a gate for the folded stack.
    W, H, cz = 16.0, 22.2, -2.9; prof = [(-3.9, .93), (-3.6, .985), (-3.0, 1), (-.9, 1), (-.3, .985), (0, .95)]
    g = loft('Guard', [((x, 0, cz), (0, 0, 1), H * k, (0, 1, 0), W * k, 2.15) for x, k in prof], 'Leaf', n=112, smooth=35); g['bone'] = 'frame'
    if not FOLDS: return
    boolean(g, hole('Gate')); g['bone'] = 'frame'
    # The jaws: two gold lips that part for the stack and close on the blade.
    for s, nm in ((1, 'jaw_l'), (-1, 'jaw_r')):
        tx = REACH * sin(LEAN) - .4; o_ = [(-.4, s * JAW), (tx, s * 1.95), (tx - .9, s * 1.95), (-1.0, s * 2.6), (-1.6, s * (JAW - .5))]
        plate(nm.title(), o_, z1 - z0 - .5, 'Leaf', at=(0, 0, (z0 + z1) / 2), u=(1, 0, 0), v=(0, 1, 0), bone=nm, bevel=.18, seg=2, smooth=35)


def model(): handle(); blade(); hinges() if FOLDS else None


STACK = 2 * sum(map(abs, PIN)) + (thick(LONG - 36) - thick(36)) / 2      # twice the way from the first shard to the middle of the folded stack


def clips(o):
    P = o.pose.bones; turn, shift = T.turn, T.shift
    for b in P: b.rotation_mode = 'QUATERNION'
    ease = lambda t, a, b: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, (t - a) / (b - a))))
    def still(f=None, fill=1.0):
        P['brine'].scale = (1, max(.02, fill), 1)
        if f is not None: P['brine'].keyframe_insert('scale', frame=f)
    def pose(f=None, fold=(0,) * 4, back=0, jaw=0, fill=1.0, over=0.0, side=None):
        """fold: 0 open, 1 flat on its neighbour, for each hinge. back: 0 out, 1 inside the handle. jaw: 0 on the blade, 1 clear, -1 shut. over: mm past the seat. side: 1 with the folded stack in the middle, 0 with the first shard there."""
        P['shard_0'].location = shift(P['shard_0'], (-(STEP + 10) * back + over, -STACK / 2 * (back if side is None else side), 0))
        for i, k in enumerate(fold): P[f'shard_{i + 1}'].rotation_quaternion = turn(P[f'shard_{i + 1}'], 'Z', SIDE[i] * pi * k)
        a = radians(115) * jaw if jaw > 0 else LEAN * .93 * jaw; P['jaw_l'].rotation_quaternion = turn(P['jaw_l'], 'Z', a); P['jaw_r'].rotation_quaternion = turn(P['jaw_r'], 'Z', -a); P['brine'].scale = (1, max(.02, fill), 1)
        if f is not None:
            for n, ch in [('shard_0', 'location'), ('jaw_l', 'rotation_quaternion'), ('jaw_r', 'rotation_quaternion'), ('brine', 'scale')] + [(f'shard_{i + 1}', 'rotation_quaternion') for i in range(4)]: P[n].keyframe_insert(ch, frame=f)
    def draw(t):
        """Steam throws the stack out, then the shards swing out one after another and stop dead against the gold."""
        snap = lambda i: (lambda q: 1 - q ** 1.7)(min(1, max(0, (t - .095 - .025 * i) / .115)))      # speeds up all the way, no easing at the stop
        ring = lambda i: 0 if (u := t - .21 - .025 * i) <= 0 else .010 * np.exp(-u / .035) * abs(sin(tau * 14 * u))
        return dict(back=1 - ease(t, .03, .10), over=OVER * (ease(t, .05, .11) - ease(t, .285, .33)), side=1 - ease(t, .108, .17), fold=[min(1, snap(i) + ring(i)) for i in range(4)], jaw=(-1 + 2 * ease(t, 0, .035)) if t < .15 else 1 - ease(t, .31, .36), fill=1 - .35 * ease(t, .03, .30))
    def stow(t): return dict(back=ease(t, .39, .52), over=OVER * (ease(t, 0, .06) - ease(t, .39, .48)), side=ease(t, .30, .385), fold=[ease(t, .05 + .035 * (3 - i), .25 + .035 * (3 - i)) for i in range(4)], jaw=ease(t, 0, .05) if t < .3 else 1 - 2 * ease(t, .51, .58), fill=.65 + .35 * ease(t, .2, .55))
    out = {}
    def clip(name, seconds, fn, loop=False):
        o.animation_data_create(); a = bpy.data.actions.new(name); o.animation_data.action = a; n = round(seconds * FPS)
        for f in range(n + 1): (pose if FOLDS else still)(f, **fn(f / FPS))
        a.use_fake_user = True; a.use_frame_range = True; a.frame_start, a.frame_end = 0, n; a.use_cyclic = loop
        t = o.animation_data.nla_tracks.new(); t.name = name; t.strips.new(name, 0, a); t.mute = True; o.animation_data.action = None; out[name] = n
    clip('Idle', 1.0, lambda t: dict(), True)
    if FOLDS: clip('Folded', 1.0, lambda t: dict(fold=(1,) * 4, back=1, jaw=-1), True); clip('Unfold', .5, draw); clip('Fold', .6, stow)
    for b in P: b.location = (0, 0, 0); b.scale = (1, 1, 1); b.rotation_quaternion = (1, 0, 0, 0)
    return {'note_hz': 0, 'recoil_mm': 0, 'clips': out, 'pose': pose if FOLDS else still, 'draw': draw, 'stow': stow}


def build():
    was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), finishes())
    return T.build(model)
def rig(): return T.rig(NAME, BONES)
def bind(r, parts): return T.bind(r, parts, NAME)


def check(r, info):
    """The steel must stay inside its room and gate while any of it is still behind the front of the open jaws."""
    body = next(o for o in bpy.data.objects if o.parent == r); names = {g.index: g.name for g in body.vertex_groups}; own = {}
    for v in body.data.vertices: own.setdefault(names[v.groups[0].group], []).append((*(v.co * 1000), 1))
    own = {k: np.array(v) for k, v in own.items()}; bad = []; wide = JAW - .35; rest = {b.name: np.array(b.matrix_local) for b in r.data.bones}; K = np.diag([1000, 1000, 1000, 1]); J = np.linalg.inv(K); worst = {}
    for name, fn, T_ in (('Unfold', info['draw'], .5), ('Fold', info['stow'], .6)):
        for t in np.linspace(0, T_, 181):
            info['pose'](**fn(t)); bpy.context.view_layer.update()
            for i in range(SHARDS):
                k = f'shard_{i}'; m = K @ np.array(r.pose.bones[k].matrix) @ np.linalg.inv(rest[k]) @ J; q = own[k] @ m.T; q = q[(q[:, 0] < 6.5) & (abs(q[:, 2]) > 3.1)]
                if not len(q): continue
                out = max(abs(q[:, 1]).max() - wide, REAR - .5 - q[:, 0].min())
                if out > worst.get(name, (-9,))[0]: worst[name] = (round(float(out), 2), k, round(float(t), 3))
    info['pose'](); print('furthest past the wall, mm (negative is clear):', worst); return worst


CLOSED = dict(fold=(1,) * 4, back=1, jaw=-1)
VIEWS = {'open': ((.107, 1.9, 0), (.107, 0, 0), .56, {}), 'other': ((.107, -1.9, 0), (.107, 0, 0), .56, {}), 'fold': ((-.077, 1.5, 0), (-.077, 0, 0), .20, CLOSED), 'grip': ((-.05, 1.5, .0), (-.05, 0, 0), .24, {}), 'gripother': ((-.05, -1.5, 0), (-.05, 0, 0), .24, {}), 'root': ((.16, .30, .13), (.01, 0, 0), None, {}),
         'half': ((.30, .42, .30), (.03, 0, 0), None, dict(fold=(.42, .5, .58, .66), jaw=1, over=OVER)), 'gate': ((.20, .16, .10), (-.012, 0, -.002), None, CLOSED), 'slot': ((-.11, .16, .05), (-.113, .01, 0), None, {}), 'eye': ((-.30, .16, .17), (.0, 0, 0), None, {})}

if not FOLDS: VIEWS = {**{k: (*v[:3], {}) for k, v in VIEWS.items() if k not in ('fold', 'half', 'gate')}, 'tip': ((.42, .30, .12), (.29, 0, 0), None, {}), 'back': ((.107, .55, 1.8), (.107, 0, 0), .56, {})}
FILM_FRAMES = 210 if FOLDS else 150


def spin(folder, lo, hi):
    """The blade turns once about its length: the player's side, the back, the other side, the edge. 30 frames a second."""
    bpy.ops.wm.open_mainfile(filepath=os.path.join(folder, f'{NAME}_Baked.blend')); o = bpy.data.objects['SK_' + NAME]; clips(o); sc = bpy.context.scene; T.studio(20, (1280, 480)); sc.render.use_persistent_data = True
    for f in range(lo, min(hi, FILM_FRAMES)): o.rotation_euler.x = tau * f / FILM_FRAMES; T.shoot(os.path.join(folder, 'f', f'{f:04d}.png'), (.22, .74, .20), (.10, 0, 0), lens=46)


def film(folder, lo, hi):
    """Folded, opened five times slowed, then folded and opened at true speed. 30 frames a second."""
    bpy.ops.wm.open_mainfile(filepath=os.path.join(folder, f'{NAME}_Baked.blend')); info = clips(bpy.data.objects['SK_' + NAME]); sc = bpy.context.scene; T.studio(20, (1280, 720)); sc.render.use_persistent_data = True
    beats = [(.6, lambda t: CLOSED), (2.5, lambda t: info['draw'](t / 5)), (1.3, lambda t: {}), (.65, lambda t: info['stow'](t)), (.5, lambda t: CLOSED), (.5, lambda t: info['draw'](t)), (.95, lambda t: {})]
    for f in range(lo, min(hi, FILM_FRAMES)):
        t = f / 30; q = t
        for long, fn in beats:
            if q < long: break
            q -= long
        k = t / 7; k = k * k * (3 - 2 * k); a = radians(118 - 26 * k); info['pose'](**fn(q)); bpy.context.view_layer.update()
        T.shoot(os.path.join(folder, 'f', f'{f:04d}.png'), (.10 + .72 * cos(a), .72 * sin(a), .30 - .06 * k), (.095, 0, -.004), lens=46)


if __name__ == '__main__':
    if '--film' in sys.argv: i = sys.argv.index('--film'); n = [int(v) for v in sys.argv[i + 1:i + 3]] or [0, FILM_FRAMES]; (film if FOLDS else spin)(sys.argv[sys.argv.index('--out') + 1], *n); sys.exit()
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--samples', type=int, default=24); p.add_argument('--scale', type=float, default=.7); p.add_argument('--views', default='open,root'); p.add_argument('--check', action='store_true'); a = p.parse_args()
    os.makedirs(a.out, exist_ok=True); parts, _ = build(); print(len(parts), 'parts', sum(len(o.data.polygons) for o in parts), 'faces', 'stack', round(STACK, 2)); r = rig(); bind(r, parts); info = clips(r); print(info['clips'])
    if a.check: check(r, info)
    if not a.views: sys.exit()
    T.studio(a.samples, (int(1800 * a.scale), int(1200 * a.scale)))
    for v in a.views.split(','): eye, to, wide, how = VIEWS[v]; info['pose'](**how); bpy.context.view_layer.update(); T.shoot(os.path.join(a.out, f'{NAME}_{v}.png'), eye, to, lens=60, ortho=wide)

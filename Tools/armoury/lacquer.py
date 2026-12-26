"""Black Lacquer, the player's steam pistol. Same interface as starling.py.

The lacquer body is a mesh made from the generated views (Docs/Armoury/Source).
The working parts are built here to the solved sizes, placed from the master view.
Origin: bore axis at the chamber face. X down the barrel, Y to the shooter's left, Z up.
"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from dataclasses import replace
from math import pi, sin, cos, tau, radians, exp
from mathutils import Vector
import steam as S, starling as T, surfaces
from roster import GUNS
from kit import *

FPS = T.FPS
NAME = 'BlackLacquer'
GUN = replace(GUNS['Starling'], name=NAME, boiler=40e-6)        # 11 cm3 in the drum, 29 cm3 in the grip
BORE = GUN.bore * 500; TRAVEL = GUN.barrel * 1000
REED = (66.0, .95)                                             # free length, thickness, mm: 180 Hz
SHOTS = 6; PITCH = 8.5; VX = 74.5; VY = 9.4                    # ampoule row: first centre, spacing, distance from the axis
FOOT, TALL = -6.7, .87                                         # ampoule foot height and scale: the whole clip clears the 16.4 mm slot
VIAL = [VX - PITCH * i for i in range(SHOTS)]
MX, MZ, PX = 1135.0, 510.0, 288 / 1614                         # chamber and bore in the 1872 px master, mm per pixel
at = lambda px, py: ((MX - px) * PX, (MZ - py) * PX)           # master view pixel to model x, z
PIVOT = (-18.0, 0, -28.5)
BONES = {
    'root': ((0, 0, 0), (40, 0, 0), None), 'frame': ((0, 0, -20), (40, 0, -20), 'root'),
    'slide': ((20, 0, 0), (60, 0, 0), 'frame'), 'muzzle': ((TRAVEL, 0, 0), (TRAVEL + 20, 0, 0), 'slide'),
    'spring': ((3.6, 0, 0), (24.6, 0, 0), 'frame'), 'clip': ((VX + 6, VY, -7.3), (VX - 48, VY, -7.3), 'slide'),
    'reed_top': ((80, 0, 7.35), (14, 0, 7.35), 'slide'), 'reed_low': ((80, 0, -7.35), (14, 0, -7.35), 'slide'),
    'striker': ((-45.5, 0, 0), (-41, 0, 0), 'frame'), 'trigger': (PIVOT, (PIVOT[0] + 6, 0, PIVOT[2] - 16), 'frame'),
}
for i, x in enumerate(VIAL): BONES[f'fill_{i}'] = ((x, VY, FOOT + .9 * TALL), (x, VY, FOOT + 10.3 * TALL), 'clip')


SOURCE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'Docs', 'Armoury', 'Source')


def lacquer(nt, b, seams=None):
    """Black urushi, mended with gold. Seams come from the masks lacquer_body.py wrote, seen from the side, the top and below.
    seams(nt) gives another item's own mask colour, in the same three channels."""
    N, L = nt.nodes.new, nt.links.new; g, ramp, noise, mix = surfaces.g, surfaces.ramp, surfaces.noise, surfaces.mix
    def math(op, a, b=None, c=None, clamp=False):
        q = N('ShaderNodeMath'); q.operation = op; q.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if hasattr(v, 'links'): L(v, q.inputs[i])
            else: q.inputs[i].default_value = v
        return q.outputs[0]
    def step(v, lo, hi): q = N('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; q.inputs[1].default_value = lo; q.inputs[2].default_value = hi; L(v, q.inputs[0]); return q.outputs[0]
    def split(v): q = N('ShaderNodeSeparateXYZ'); L(v, q.inputs[0]); return q.outputs
    def pictures():
        x, y, z = split(N('ShaderNodeTexCoord').outputs['Object']); _, ny, _ = split(N('ShaderNodeNewGeometry').outputs['Normal'])
        W, H, k = 2496, 1664, 1000 / (PX * .75)                    # pictures are 4/3 the size of the master view
        u = math('MULTIPLY_ADD', x, -k / W, MX / .75 / W); v = math('MULTIPLY_ADD', z, k / H, 1 - MZ / .75 / H); w = math('MULTIPLY_ADD', y, k / 320, .5)
        def look(name, a, c):
            t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(SOURCE, f'seams_{name}.png'), check_existing=True); t.image.colorspace_settings.name = 'Non-Color'; t.interpolation = 'Cubic'; t.extension = 'CLIP'
            q = N('ShaderNodeCombineXYZ'); L(a, q.inputs[0]); L(c, q.inputs[1]); L(q.outputs[0], t.inputs[0]); return t.outputs[0]
        side = blend(step(ny, -.01, .01), look('right', u, v), look('left', u, v)); cap = blend(step(z, -.001, .001), look('bottom', u, w), look('top', u, w))
        return blend(step(math('ABSOLUTE', ny), .22, .42), cap, side)
    def blend(f, a, c): q = N('ShaderNodeMix'); q.data_type = 'RGBA'; L(f, q.inputs[0]); L(a, q.inputs[6]); L(c, q.inputs[7]); return q.outputs[2]
    seam = seams(nt) if seams else pictures(); q = N('ShaderNodeSeparateColor'); L(seam, q.inputs[0]); gold_d, teal_d, halo = q.outputs
    gold, teal = step(gold_d, .55, .62), step(teal_d, .44, .60)
    base = ramp(nt, noise(nt, 22, 4), [(.3, (.0030, .0030, .0034)), (.7, (.0075, .0068, .0070))])
    # Wear: chips along the edges down to the brown ground coat, and hairline scratches in a few directions.
    worn = mix(nt, surfaces.edges(nt, .85, .0009), base, (.120, .078, .046)); scratch = None
    for i, (turn, scale, limit) in enumerate(((.35, 42, .035), (-.6, 30, .030), (1.25, 24, .028))):
        o = N('ShaderNodeTexCoord'); q = N('ShaderNodeMapping'); q.inputs['Rotation'].default_value = (0, turn, 0); q.inputs['Location'].default_value = (i * 3.1, i, 0); q.inputs['Scale'].default_value = (.045, .5, 1); L(o.outputs['Object'], q.inputs[0])
        t = N('ShaderNodeTexVoronoi'); t.feature = 'DISTANCE_TO_EDGE'; t.inputs['Scale'].default_value = scale * 9; L(q.outputs[0], t.inputs['Vector'])
        line = math('MULTIPLY', math('SUBTRACT', 1, step(t.outputs[0], .002, limit)), ramp(nt, noise(nt, 26 + 7 * i, 3), [(.60, g(0)), (.72, g(1))]).outputs[0]); scratch = line if scratch is None else math('MAXIMUM', scratch, line)
    worn = mix(nt, math('MULTIPLY', scratch, .16).node, worn, (.060, .054, .050))
    leaf = ramp(nt, noise(nt, 260, 4), [(.30, (.42, .215, .060)), (.55, (.80, .50, .165)), (.8, (.95, .70, .32))])
    c = blend(gold, worn.outputs[2], leaf.outputs[0]); water = N('ShaderNodeRGB'); water.outputs[0].default_value = (.004, .085, .080, 1); c = blend(teal, c, water.outputs[0]); L(c, b.inputs['Base Color'])
    L(math('MULTIPLY', gold, math('SUBTRACT', 1, teal)), b.inputs['Metallic'])
    rub = ramp(nt, noise(nt, 60, 6, .65), [(.35, g(.13)), (.62, g(.20)), (.80, g(.34))]); rough = math('MULTIPLY_ADD', gold, math('SUBTRACT', .30, rub.outputs[0]), rub.outputs[0]); L(math('MULTIPLY_ADD', scratch, .16, rough), b.inputs['Roughness'])
    # Light: the brine itself, brightest at its core, and a stain of it under the lacquer round about.
    cloud = ramp(nt, noise(nt, 170, 4), [(.3, g(.45)), (.7, g(1))]); core = math('MULTIPLY', math('MULTIPLY', step(teal_d, .46, 1.0), math('MULTIPLY_ADD', math('POWER', halo, 2.0), 1.15, .22)), cloud.outputs[0]); power = math('ADD', core, math('MULTIPLY', halo, .050), clamp=True)
    e = N('ShaderNodeMix'); e.data_type = 'RGBA'; e.inputs[6].default_value = (0, 0, 0, 1); e.inputs[7].default_value = (.13, .90, .78, 1); L(power, e.inputs[0]); L(e.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0
    def raise_(height, strength, dist):
        q = N('ShaderNodeBump'); q.inputs['Strength'].default_value = strength; q.inputs['Distance'].default_value = dist; L(height, q.inputs['Height'])
        if b.inputs['Normal'].links: L(b.inputs['Normal'].links[0].from_socket, q.inputs['Normal'])
        L(q.outputs[0], b.inputs['Normal'])
    raise_(math('MULTIPLY', step(gold_d, .44, .80), math('MULTIPLY_ADD', noise(nt, 300, 3).outputs[0], .5, .75)), .9, .00035)
    surfaces.bump(nt, b, noise(nt, 14, 2), .10, .0004); surfaces.bump(nt, b, noise(nt, 700, 3, .7, (1, 5, 5)), .025, .00004)


def finishes():
    surfaces.build(); m = surfaces.metal; material('Lacquer', lacquer)
    material('Gunsteel', m((.235, .230, .222), (.075, .071, .068), (.50, .49, .47), (.24, .46)))
    material('Polished', m((.46, .46, .46), (.25, .245, .24), (.74, .74, .73), (.13, .28), .6))


def slot_screw(name, p, axis, r=2.0, bone='frame', turn=.5):
    a, u, w = basis(axis); lathe(name, [(-1, r), (.5, r), (.8, r * .85), (.8, 0)], 'Polished', at=p, axis=axis, n=24, bone=bone)
    plate(name + 'Slot', [(-r * .8, -.22), (r * .8, -.22), (r * .8, .22), (-r * .8, .22)], .15, 'Ink', at=Vector(p) + a * .82, u=(u * cos(turn) + w * sin(turn)), v=(w * cos(turn) - u * sin(turn)), bone=bone)


def works():
    s = dict(bone='slide')
    # Barrel: one tube from the chamber to the muzzle
    lathe('Barrel', [(-2, 6.0), (24, 6.0), (24.4, 5.95), (TRAVEL - 9, 5.8), (TRAVEL - 1.0, 5.8), (TRAVEL, 5.2), (TRAVEL, BORE), (-1, BORE)], 'Polished', n=64, cap=False, smooth=35, **s)
    lathe('Bore', [(0, 0), (0, BORE - .04), (TRAVEL - .4, BORE - .04)], 'Bore', n=40, cap=False, **s)
    for k in range(3): lathe(f'BarrelLine{k}', [(-.35, 5.7), (-.35, 6.15), (.35, 6.15), (.35, 5.7)], 'Gunsteel', at=(TRAVEL - 14 - 2 * k, 0, 0), n=56, cap=False, **s)
    # Clamps carry the reeds and the ampoule rail
    for nm, x, w in (('Front', 83.0, 6.0), ('Rear', 24.6, 3.4)):
        lathe(f'Clamp{nm}', [(-w / 2, 6.0), (-w / 2, 7.4), (-w / 2 + .5, 7.9), (w / 2 - .5, 7.9), (w / 2, 7.4), (w / 2, 6.0)], 'Gunsteel', at=(x, 0, 0), n=56, cap=False, bevel=.12, **s)
        plate(f'Lug{nm}', smoothloop([(-3.4, -7.6), (3.4, -7.6), (3.9, -6), (3.7, 0), (3.9, 6), (3.4, 7.6), (-3.4, 7.6), (-3.9, 6), (-3.7, 0), (-3.9, -6)], 4), w, 'Gunsteel', at=(x, 0, 0), u=(0, 1, 0), bevel=.45, seg=3, **s)
        plate(f'Arm{nm}', [(4, -7.9), (VY + 2.6, -7.9), (VY + 2.6, -6.6), (6, -4.8), (4, -4.8)], w * .8, 'Gunsteel', at=(x, 0, 0), u=(0, 1, 0), bevel=.4, **s)
        plate(f'ArmTop{nm}', [(4, 4.4), (6, 4.4), (VY + 2.0, 6.5), (VY + 2.0, 7.9), (4, 7.9)], w * .8, 'Gunsteel', at=(x, 0, 0), u=(0, 1, 0), bevel=.4, **s)
    for z in (4.6, -4.6): slot_screw(f'ReedScrew{z}', (86.1, 0, z), (1, 0, 0), 1.7, 'slide')
    slot_screw('ArmScrew', (83, 11.6, 7.0), (0, 1, 0), .85, 'slide', 1.1); slot_screw('ArmScrewB', (24.6, 11.6, 7.0), (0, 1, 0), .8, 'slide', .2)
    for nm, z in (('top', 7.35), ('low', -7.35)):
        plate(f'Reed_{nm}', [(80.5, -2.4), (22, -1.9), (15, -1.5), (14, 0), (15, 1.5), (22, 1.9), (80.5, 2.4)], REED[1], 'Polished', at=(0, 0, z), v=(0, 1, 0), bone=f'reed_{nm}', bevel=.2)
    # The clip: a rail with six ampoules, lifts out to the left
    c = dict(bone='clip')
    plate('Rail', smoothloop([(VX + 4.6, -7.95), (VX + 4.6, FOOT), (VX - 47.1, FOOT), (VX - 47.1, -7.95)], 3), 5.0, 'Gunsteel', at=(0, VY, 0), bevel=.4, **c)
    plate('RailTop', [(VX + 4.2, 7.0), (VX + 4.2, 7.8), (VX - 46.7, 7.8), (VX - 46.7, 7.0)], 1.0, 'Gunsteel', at=(0, VY + 2.6, 0), bevel=.25, **c)
    plate('ClipTab', smoothloop([(-6, -7.9), (6, -7.9), (4.8, -5.4), (-4.8, -5.4)], 4), 1.4, 'Gunsteel', at=(VX - 21.25, VY + 3.3, 0), bevel=.4, **c)
    for i, x in enumerate(VIAL):
        o = (x, VY, FOOT); tall = lambda q: [(d * TALL, r) for d, r in q]; up = (0, 0, 1)
        lathe(f'Cup{i}', tall([(0, 3.1), (1.4, 3.1), (1.7, 2.9), (1.7, 2.6)]), 'Polished', at=o, axis=up, n=32, cap=False, **c)
        lathe(f'Glass{i}', tall([(.4, 0), (.5, 2.2), (1.0, 2.75), (10.6, 2.75), (12.4, 2.3), (13.3, 1.45), (15.0, 1.35), (15.7, .9), (15.9, 0), (15.5, 0), (15.3, .6), (14.7, 1.0), (13.2, 1.1), (12.0, 1.9), (10.4, 2.4), (1.3, 2.4), (.9, 1.9), (.8, 0)]), 'Glass', at=o, axis=up, n=32, cap=False, **c)
        lathe(f'Fill{i}', tall([(.9, 0), (1.0, 1.8), (1.4, 2.32), (10.3, 2.32), (10.2, 1.9), (10.0, 0)]), 'Brine', at=o, axis=up, n=28, bone=f'fill_{i}')
    # Recoil spring, cross post and valve block stay with the frame
    n = 6 * 20; tube('Spring', [(4.2 + 20 * i / n, 7.1 * cos(tau * i / 20), 7.1 * sin(tau * i / 20)) for i in range(n + 1)], .62, 'Polished', n=10, bone='spring')
    lathe('Block', [(-7, 9.2), (-4.2, 9.2), (-3.4, 8.6), (2.8, 8.6), (3.6, 7.8), (3.6, 6.1), (-1, 6.1)], 'Gunsteel', n=56, cap=False, bevel=.15)
    for q in (1, -1):
        lathe(f'Post{q}', [(6, 3.4), (8.8, 3.4), (9.2, 2.6), (11.2, 2.6), (11.6, 3.3), (14.4, 3.3)], 'Gunsteel', at=(0, 0, 0), axis=(0, 0, q), n=36, bevel=.12)
        lathe(f'PostRing{q}', [(9.6, 2.6), (9.6, 2.95), (10.6, 2.95), (10.6, 2.6)], 'Brass', axis=(0, 0, q), n=36, cap=False)
    # Steam drum
    lathe('Drum', smoothline([(-5.5, 6.6), (-7.4, 8.8), (-9.0, 10.3)], 4) + [(-9.4, 11.0), (-11.6, 11.0), (-11.9, 10.75), (-28.4, 10.75), (-28.7, 11.05), (-30.2, 11.05), (-30.5, 10.7), (-31.2, 10.7), (-31.5, 11.0), (-32.6, 11.0)] + smoothline([(-33.0, 10.7), (-36.2, 9.7), (-38.6, 7.2), (-39.8, 4.4)], 5) + [(-41.6, 4.4), (-41.6, 0)], 'Gunsteel', n=80, smooth=35)
    for sd in (1, -1):
        for z in (7.0, -7.0):
            y = sd * (10.75 ** 2 - z ** 2) ** .5; d = Vector((0, y, z)).normalized(); p = Vector((-14.4, 0, 0)) + d * 10.9
            a, u, w = basis(d); plate(f'Pad{sd}{z}', smoothloop([(-2.7, -2.3), (2.7, -2.3), (2.7, 2.3), (-2.7, 2.3)], 5), 1.1, 'Gunsteel', at=p, u=(1, 0, 0), v=d.cross(Vector((1, 0, 0))), bevel=.3); slot_screw(f'PadScrew{sd}{z}', p + d * .6, d, 1.7, turn=.6 + z)
        lathe(f'Plug{sd}', [(-.6, 1.3), (.5, 1.3), (.8, .9), (.8, 0)], 'Brass', at=(-34.6, sd * 9.8, 2.2), axis=(-.35, sd, .1), n=6, bevel=.12, smooth=20)
    # Striker and trigger
    lathe('StrikerPin', [(-47.5, 0), (-47.2, 3.2), (-45.4, 3.4), (-45.0, 1.7), (-42.4, 1.7), (-42.0, 1.1), (-41.5, 0)], 'Polished', n=32, bone='striker')
    pts = [(1240, 642), (1262, 655), (1262, 672), (1246, 690), (1236, 716), (1222, 745), (1203, 770), (1198, 777), (1192, 773), (1196, 764), (1210, 742), (1217, 716), (1217, 694), (1208, 672), (1196, 660), (1206, 646)]
    plate('Trigger', smoothloop([at(*p) for p in pts], 5), 5.2, 'Gunsteel', bone='trigger', bevel=1.1, seg=4, smooth=50)
    lathe('TriggerPin', [(-6, 0), (-6, 1.5), (6, 1.5), (6, 0)], 'Polished', at=PIVOT, axis=(0, 1, 0), n=24)


def model():
    works(); d = np.load(os.path.join(SOURCE, 'lacquer_body.npz')); me = bpy.data.meshes.new('Body'); me.from_pydata(d['v'].astype(float) * 200 / 32767 * MM, [], d['f'].tolist())
    o = bpy.data.objects.new('Body', me); bpy.context.collection.objects.link(o); me.materials.append(bpy.data.materials['Lacquer']); me.shade_smooth(); o['bone'] = 'frame'


POP = 14.0                                                     # mm the ampoule clip springs out before the hand takes it
def clips(o):
    shot = S.fire(GUN); kick, path = S.recoil(GUN, shot['impulse'], seconds=.8); FPS = T.FPS
    P = o.pose.bones; turn, shift = T.turn, T.shift; COCK = -4.0
    for b in P: b.rotation_mode = 'QUATERNION'
    step = path[1][0] - path[0][0]
    def slid(t): return 0.0 if t <= 0 else path[min(len(path) - 1, int(t / step))][1] * 1000
    def seen(t): return min((slid(t + k / (FPS * 8)) for k in range(-4, 5) if t + k / (FPS * 8) >= 0), default=0.0) if t >= 0 else 0.0
    ease = lambda t, a, b: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, (t - a) / (b - a))))
    # 180 Hz cannot be shown at 60 frames a second. The clip keeps the true decay with a 15 Hz beat.
    ringing = lambda t: 0 if t <= 0 else radians(.75) * exp(-t / .22) * cos(tau * 15 * t)
    def pose(f, slide=0, trig=0, strike=COCK, ring=0, clip=(0, 0, 0), roll=0, fill=(1,) * SHOTS):
        P['slide'].location = shift(P['slide'], (slide, 0, 0)); P['spring'].scale = (1, 1 + slide / 21, 1)
        P['trigger'].rotation_quaternion = turn(P['trigger'], 'Y', trig); P['striker'].location = shift(P['striker'], (strike, 0, 0))
        P['reed_top'].rotation_quaternion = turn(P['reed_top'], 'Y', ring); P['reed_low'].rotation_quaternion = turn(P['reed_low'], 'Y', -ring)
        P['clip'].location = shift(P['clip'], clip); P['clip'].rotation_quaternion = turn(P['clip'], 'X', roll)
        for i, q in enumerate(fill): P[f'fill_{i}'].scale = (1, max(.02, q), 1)
        for n, ch in [('slide', 'location'), ('spring', 'scale'), ('trigger', 'rotation_quaternion'), ('striker', 'location'), ('reed_top', 'rotation_quaternion'), ('reed_low', 'rotation_quaternion'),
                      ('clip', 'location'), ('clip', 'rotation_quaternion')] + [(f'fill_{i}', 'scale') for i in range(SHOTS)]: P[n].keyframe_insert(ch, frame=f)
    def fire(t, slide=slid, n=0):
        """Shot n of six. The brine falls as its heat goes into the refill."""
        s = t - .05; used = 0 if s <= 0 else min(1, s / (shot['ready'] + .06))
        return dict(slide=slide(s), trig=radians(12) * (ease(t, 0, .035) - ease(t, .16, .24)), strike=COCK * (1 - ease(t, .036, .050) + ease(t, .20, .30)), ring=ringing(s), fill=[0 if i < n else 1 - used if i == n else 1 for i in range(SHOTS)])
    def reload(t, used=SHOTS):
        # Unlatched, the clip springs out until its rails stand clear of the shell, or no finger could reach them. The new one
        # is set down at the same place and the latch pulls it home as the hand lets go.
        out_, in_ = ease(t, .15, .45), ease(t, 1.10, 1.44); gone = t > .95; k = (1 - in_) if gone else out_; free = 1 - ease(t, 1.47, 1.55) if gone else ease(t, .04, .10); d = ease(t, .4, .9) if not gone else 1 - ease(t, 1.0, 1.35)
        return dict(clip=(-6 * k, POP * free + (34 - POP) * k, -150 * d), roll=radians(-24) * k, fill=(1,) * SHOTS if gone else (0,) * used + (1,) * (SHOTS - used), ring=ringing(t - 1.55) * .7)
    def equip(t, n=0):
        """Coming up: the striker is drawn back just before the gun is ready, and the reeds wake and settle."""
        return dict(strike=COCK * ease(t, .22, .30), ring=radians(.5) * sin(tau * 15 * t) * ease(t, .30, .42) * (1 - ease(t, .45, .75)), fill=[0 if i < n else 1 for i in range(SHOTS)])
    out = {}
    def clip(name, seconds, fn, loop=False):
        o.animation_data_create(); a = bpy.data.actions.new(name); o.animation_data.action = a; n = round(seconds * FPS)
        for f in range(n + 1): pose(f, **fn(f / FPS))
        a.use_fake_user = True; a.use_frame_range = True; a.frame_start, a.frame_end = 0, n; a.use_cyclic = loop
        t = o.animation_data.nla_tracks.new(); t.name = name; t.strips.new(name, 0, a); t.mute = True; o.animation_data.action = None; out[name] = n
    clip('Idle', 2.0, lambda t: dict(ring=radians(.04) * sin(tau * 3 * t)), True)
    for n in range(SHOTS): clip(f'Fire_{n + 1}', .5, lambda t, n=n: fire(t, seen, n))
    clip('Dry', .3, lambda t: dict(trig=radians(12) * (ease(t, 0, .035) - ease(t, .12, .2)), strike=COCK * (1 - ease(t, .036, .05) + ease(t, .16, .26)), fill=(0,) * SHOTS))
    for n in range(1, SHOTS + 1): clip(f'Reload_{n}', 1.9, lambda t, n=n: reload(t, n))      # n ampoules already spent
    for n in range(SHOTS + 1): clip(f'Equip_{n}', .75, lambda t, n=n: equip(t, n))
    for b in P: b.location = (0, 0, 0); b.scale = (1, 1, 1); b.rotation_quaternion = (1, 0, 0, 0)
    return {'note_hz': S.tine(REED[0] / 1000, REED[1] / 1000), 'recoil_mm': kick['travel'] * 1000, 'home_s': kick['home'], 'clips': out, 'shot': shot, 'fire': fire, 'pose': pose, 'cock': COCK, 'reload': reload, 'equip': equip}


def build():
    was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), finishes())
    return T.build(model)
def rig(): return T.rig(NAME, BONES)
def bind(r, parts): return T.bind(r, parts, NAME)


VIEWS = {'left': ((.045, .62, .06), (.036, 0, -.022)), 'right': ((.045, -.62, .06), (.036, 0, -.022)), 'three': ((.40, .46, .17), (.052, 0, -.020)), 'heart': ((.075, .26, .07), (.028, 0, 0))}
FILM = ((.25, .50, .10), (.140, 0, -.006), 41)                  # eye, target and lens of the slow-motion shot
CLOCK = (40, 30, .040, 108)                                    # how many times slowed, frames a second, first moment, frames

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--samples', type=int, default=24); p.add_argument('--scale', type=float, default=.7); p.add_argument('--views', default='left,heart'); a = p.parse_args()
    os.makedirs(a.out, exist_ok=True); parts, _ = build(); print(len(parts), 'parts', sum(len(o.data.polygons) for o in parts), 'faces'); r = rig(); bind(r, parts); info = clips(r); print({k: info[k] for k in ('note_hz', 'recoil_mm', 'home_s', 'clips')})
    T.studio(a.samples, (int(1800 * a.scale), int(1200 * a.scale))); info['pose'](0)
    for v in a.views.split(','): T.shoot(os.path.join(a.out, f'{NAME}_{v}.png'), *VIEWS[v], lens=70 if v != 'heart' else 55)

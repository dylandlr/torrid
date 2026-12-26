"""Sevenpenny, Oakum's first gun: a seven-shot steam revolver. Same interface as lacquer.py, so bake.py --item sevenpenny works on it.

It began as a boilermaker's rivet gun. The boiler under the barrel feeds a struck valve behind the cylinder, and each brass shell
holds a .45 rivet over a thimble of charged water. The spent shells are thrown out by hand, like any revolver's.
Millimetres. Origin: bore axis at the front face of the cylinder. X down the barrel, Y to the shooter's left, Z up.

    python Tools/armoury/sevenpenny.py --out DIR [--views left,right,eye,open] [--samples 32] [--scale .7] [--check]
"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import pi, sin, cos, tau, radians, exp, atan2
from mathutils import Vector, Matrix
import steam as S, starling as T, surfaces
from steam import Gun
from kit import *

FPS, NAME, SHOTS = T.FPS, 'Sevenpenny', 7
GUN = Gun(NAME, bore=.0114, barrel=.127, shot=.0125, boiler=45e-6, port=.0085, chamber=2.5e-6, ampoule=900.0, slide=.10, frame=1.0, hold=900.0)
BORE, TRAVEL = GUN.bore * 500, GUN.barrel * 1000
REED = (72.0, 1.13)                                            # free length and thickness, mm: 180 Hz, the note of the Black Lacquer's
AX, RING, CR, CL = -15.5, 15.5, 23.6, 40.0                     # cylinder: axis height, chamber circle, radius, length
GAP = .3                                                       # between cylinder and barrel
CHAMBER = 6.05
CRANE = (5.0, -43.0)                                           # crane hinge, y and z
SWING = radians(-93)                                           # about X: out to the left
BOIL = (-25.4, 12.4, 41.0, 115.0)                              # boiler: axis height, radius, back end, front end
HAMMER, TRIGGER = (-68.0, 0, -27.0), (-47.0, 0, -45.0)
COCK, PULL = radians(-44), radians(18)
DIAL, FACE = Vector((-60.0, 13.4, -7.0)), Vector((-1, .42, .30)).normalized()
THROW = 21.0                                                   # ejector stroke
SEAT = [tau * i / SHOTS for i in range(SHOTS)]                 # chamber i, clockwise from the top seen by the shooter
seat = lambda i, r=RING: (0, -r * sin(tau * i / SHOTS), AX + r * cos(tau * i / SHOTS))
BACK = -GAP - CL
BONES = {
    'root': ((0, 0, 0), (40, 0, 0), None), 'frame': ((0, 0, -20), (40, 0, -20), 'root'), 'grip': ((-78, 0, -50), (-98, 0, -90), 'frame'),
    'muzzle': ((TRAVEL, 0, 0), (TRAVEL + 20, 0, 0), 'frame'), 'sight_front': ((TRAVEL - 12, 0, 12), (TRAVEL - 12, 0, 20), 'frame'), 'sight_rear': ((-50, 0, 13), (-50, 0, 20), 'frame'),
    'crane': ((0, *CRANE), (12, *CRANE), 'frame'), 'cylinder': ((BACK, 0, AX), (0, 0, AX), 'crane'), 'star': ((BACK, 0, AX), (BACK + 10, 0, AX), 'cylinder'), 'loader': ((BACK, 0, AX), (BACK - 10, 0, AX), 'cylinder'),
    'hammer': (HAMMER, (HAMMER[0], 0, 0), 'frame'), 'trigger': (TRIGGER, (TRIGGER[0] + 4, 0, TRIGGER[2] - 18), 'frame'), 'tappet': ((-57, 0, 0), (-50, 0, 0), 'frame'),
    'needle': (tuple(DIAL), tuple(DIAL + Vector((0, 0, 8))), 'frame'), 'reed': ((TRAVEL - 24, 0, 13.4), (TRAVEL - 24 - REED[0], 0, 13.4), 'frame'),
    'relief': ((52, 0, -39), (66, 0, -39), 'frame'), 'latch': ((-57, 9, -29), (-65, 9, -29), 'frame'), 'port': ((BACK - 2, 0, 0), (BACK - 2, 0, 8), 'frame'),
}
for i in range(SHOTS):
    x, y, z = seat(i); BONES[f'shell_{i}'] = ((BACK, y, z), (BACK + 12, y, z), 'cylinder'); BONES[f'rivet_{i}'] = ((BACK + 20, y, z), (BACK + 30, y, z), f'shell_{i}')


def cut(o, cutters, bevel=0, seg=2, smooth=40, mode='DIFFERENCE'):
    for c in cutters:
        m = o.modifiers.new('Cut', 'BOOLEAN'); m.object = c; m.operation = mode; m.solver = 'EXACT'
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='Cut'); bpy.data.objects.remove(c)
    if bevel:
        d = o.modifiers.new('Bevel', 'BEVEL'); d.width = bevel * MM; d.segments = seg; d.limit_method = 'ANGLE'; d.angle_limit = .7; bpy.ops.object.modifier_apply(modifier='Bevel')
    for q in bpy.context.selected_objects: q.select_set(False)
    o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=smooth * pi / 180); return o


def box(x0, x1, y0, y1, z0, z1): return plate('Cutter', [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], abs(y1 - y0), 'Ink', at=(0, (y0 + y1) / 2, 0))
def rod(p, axis, r, a, b, n=48): return lathe('Cutter', [(a, 0), (a, r), (b, r), (b, 0)], 'Ink', at=p, axis=axis, n=n)


def screw(name, p, axis, r=2.4, bone='frame', turn=.5, mat='Polished'):
    a, u, w = basis(axis); lathe(name, [(-1.2, r), (.35, r), (.75, r * .86), (.9, r * .5), (.92, 0)], mat, at=p, axis=axis, n=28, bone=bone)
    plate(name + 'Slot', [(-r * .82, -.28), (r * .82, -.28), (r * .82, .28), (-r * .82, .28)], .3, 'Ink', at=Vector(p) + a * .82, u=(u * cos(turn) + w * sin(turn)), v=(w * cos(turn) - u * sin(turn)), bone=bone)


def rivets(name, spots, r=1.25, mat='Copper', bone='frame'):
    for k, (p, a) in enumerate(spots): lathe(f'{name}{k}', [(-.4, r), (.25, r * .95), (.7, r * .62), (.92, 0)], mat, at=p, axis=a, n=14, bone=bone, smooth=60)


def frame():
    out = smoothloop([(17.5, 12.0), (0, 13.4), (-30, 14.0), (-46, 14.2), (-54, 13.4), (-57.6, 9.5), (-62, 1.0), (-70, -8.0), (-78, -15.5), (-81, -21.0), (-77.5, -27.0), (-76, -36), (-77, -46), (-73, -53), (-66, -53.5), (-60, -51.5), (-40, -50.0), (-10, -50.0), (9, -49.5), (11.5, -45), (11.5, -14), (17.5, -10.8)], 6)
    f = plate('Frame', out, 17.0, 'FrameBrass', bevel=2.1, seg=4, smooth=40)
    w = [box(BACK - .7, .55, -20, 20, -40.4, 9.0), box(.5, 12.5, -2.9, 20, -46.9, -9.6), box(.5, 12.5, -20, 20, -39, -12) if False else rod((0, 0, AX), (1, 0, 0), 3.0, 0, 14), box(-90, -56.4, -3.9, 3.9, -42, 30), box(-60, -36.5, -3.5, 3.5, -56, -40.9)]
    cut(f, w + [rod((0, 0, 0), (1, 0, 0), 8.0, -.2, 30)], .45)
    # Recoil shield: a turned disc that closes the back of the cylinder and carries the steam port
    s = lathe('Shield', [(BACK - .7, 23.4), (BACK - 3.0, 24.3), (BACK - 5.5, 24.3)] + smoothline([(BACK - 6.3, 23.7), (BACK - 10.5, 20.6), (BACK - 15, 14.0), (BACK - 16.8, 8)], 5) + [(BACK - 16.8, 0), (BACK - .7, 0)], 'FrameBrass', at=(0, 0, AX), n=96, smooth=50)
    cut(s, [box(-90, -56.4, -3.9, 3.9, -45, 30), box(-80, -30, -40, 40, 8.6, 30), rod((0, 0, 0), (1, 0, 0), 4.6, BACK - 3, BACK + 3)], .35)
    lathe('PortRing', [(BACK - 2.4, 4.6), (BACK - .75, 4.6), (BACK - .75, 3.2), (BACK - 2.4, 3.2)], 'Polished', n=40, cap=False); lathe('PortHole', [(BACK - 2.2, 3.3), (BACK - 2.2, 0)], 'Bore', n=32, cap=False)
    # Side plate on the right, held by three screws, and the engraved panel on the left
    side = smoothloop([(-50, -30), (-58, -20), (-67, -17), (-74.5, -22), (-72, -33), (-71, -46), (-62, -47.5), (-52, -45.5)], 6)
    for q, nm in ((1, 'L'), (-1, 'R')): plate(f'SidePlate{nm}', side, 1.4, 'Steel', at=(0, q * 8.75, 0), bevel=.35)
    for k, (x, z) in enumerate(((-70.5, -22.5), (-67.5, -43.5), (-54.5, -42.5))): screw(f'PlateScrew{k}', (x, -9.4, z), (0, -1, 0), turn=.4 + k)
    screw('PlateScrewL', (-67.5, 9.4, -43.5), (0, 1, 0), turn=1.2); screw('PlateScrewL2', (-54.5, 9.4, -42.5), (0, 1, 0), turn=.3)
    # Trigger guard: a flat brass loop
    g = smoothline([(6, -48.6), (0, -51.5), (-7, -60), (-14, -69.5), (-26, -75.8), (-40, -76.6), (-53, -72.5), (-61, -63.5), (-66, -54)], 7)
    guard = bpy.data.objects.new
    P = [Vector((x, 0, z)) for x, z in g]; secs = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); nrm = Vector((t.z, 0, -t.x)); k = sin(pi * i / (len(P) - 1)); secs.append((p, nrm, 1.75 - .25 * k, (0, 1, 0), 6.6 - 2.0 * k, 3.6))
    loft('Guard', secs, 'FrameBrass', n=28, smooth=50)
    # Rear sight, a notch in a low steel leaf
    plate('RearSight', [(-5.2, 0), (5.2, 0), (4.8, 3.6), (1.2, 3.6), (1.2, 1.5), (-1.2, 1.5), (-1.2, 3.6), (-4.8, 3.6)], 6.0, 'Blackened', at=(-50.5, 0, 13.7), u=(0, 1, 0), bevel=.25, bone='sight_rear')


def grip():
    # The strap is the frame's own metal; the bone fills it on both sides
    front = [(-64, -52), (-68, -62), (-76.5, -76), (-85, -92), (-93, -108), (-98.5, -119)]; back = [(-79, -20), (-84.5, -30), (-91.5, -44), (-101, -62), (-111, -80), (-120.5, -98), (-126.5, -110), (-126, -118)]
    loop = smoothline(front, 5) + smoothline([(-104, -124.5), (-114, -125.5), (-123, -122.5)], 5) + smoothline(back[::-1], 5) + [(-74, -20), (-70, -40)]
    plate('GripStrap', loop, 8.0, 'FrameBrass', bevel=1.2, seg=3)
    st = []; A, B = Vector((-76.5, 0, -41)), Vector((-110.5, 0, -119)); d = (B - A).normalized(); u = Vector((-d.z, 0, d.x))
    w = [(-.02, 13.4, 9.6, 0), (.03, 14.4, 11.4, 0), (.12, 15.2, 13.2, .1), (.25, 15.4, 14.6, .2), (.42, 15.0, 15.3, -.1), (.60, 15.1, 15.5, -.4), (.76, 15.9, 15.6, -.6), (.90, 16.9, 15.8, -.8), (.985, 17.0, 15.0, -.8), (1.015, 16.0, 13.2, -.8), (1.03, 13.8, 10.5, -.8)]
    for t, a, b, o in w: st.append((A + (B - A) * t + u * o, u, a, (0, 1, 0), b, 2.5))
    # finer rings along the grip, so that it curves
    from scipy.interpolate import PchipInterpolator
    ts = np.array([x[0] for x in w]); f = PchipInterpolator(ts, np.array([x[1:] for x in w])); st = []
    for t in np.r_[np.linspace(-.02, .9, 44), np.linspace(.91, 1.03, 14)]: a, b, o = f(t); st.append((A + (B - A) * float(t) + u * float(o), u, float(a), (0, 1, 0), float(b), 2.5))
    bone = loft('GripBone', st, 'Bone', n=72, smooth=60, bone='grip')
    for q in (1, -1):
        p = A + (B - A) * .30 + Vector((0, q * 14.75, 0)); lathe(f'Medal{q}', [(-1.6, 7.4), (.25, 7.4), (.7, 7.0), (.7, 6.4), (.2, 6.1), (.2, 0)], 'Brass', at=p, axis=(0, q, 0), n=56, bone='grip')
        # A ball governor seen from above: three arms, three weights. The one trace left of the prompt's emblem.
        for k in range(3):
            t = tau * k / 3 + pi / 2; e = Vector((cos(t), 0, sin(t))); tube(f'MedalArm{q}{k}', [p + Vector((0, q * .45, 0)), p + e * 3.9 + Vector((0, q * .45, 0))], .42, 'Steel', n=8, bone='grip'); lathe(f'MedalBall{q}{k}', [(-.2, 1.25), (.5, 1.0), (.9, 0)], 'Steel', at=p + e * 4.2 + Vector((0, q * .2, 0)), axis=(0, q, 0), n=20, bone='grip')
        lathe(f'MedalHub{q}', [(-.2, 1.5), (.7, 1.3), (1.0, 0)], 'Copper', at=p + Vector((0, q * .2, 0)), axis=(0, q, 0), n=24, bone='grip')
        p = A + (B - A) * .84 + Vector((0, q * 15.3, 0)); screw(f'GripScrew{q}', p, (0, q, 0), 2.6, 'grip', .9)
    e = A + (B - A) * 1.055; lathe('Lanyard', [(0, 3.6), (1.6, 3.6), (2.4, 2.8), (3.6, 2.4), (3.6, 0)], 'Steel', at=e, axis=d, n=32, bone='grip')
    c = e + d * 8.2; ring = [c + (u * cos(tau * k / 40) + d * sin(tau * k / 40)) * 5.2 for k in range(40)]; tube('LanyardRing', ring, .95, 'Steel', n=12, closed=True, bone='grip')


def barrel():
    octo = lambda d, t: (cos(pi / 8) / cos(((t + pi / 8) % (pi / 4)) - pi / 8)) if 19 < d < 107 else 1
    lathe('Barrel', [(-GAP + .3, 7.9), (17, 7.9), (17.6, 10.2), (19.0, 10.4), (19.01, 10.4), (106.9, 9.7), (107.0, 9.1), (118, 9.1), (118, BORE + .3), (0, BORE)], 'Chrome', n=96, flute=octo, cap=False, smooth=24)
    lathe('BoreLiner', [(0, 0), (0, BORE - .04), (TRAVEL - 1, BORE - .04)], 'Bore', n=40, cap=False)
    m = lathe('MuzzleRing', [(108.5, 9.0), (108.5, 11.0), (109.4, 11.8), (112.2, 11.8), (113, 11.0), (113.8, 11.0), (114.6, 11.8), (TRAVEL - 1.6, 12.4), (TRAVEL, 11.6), (TRAVEL, 9.2), (TRAVEL - 2.6, BORE + .5), (TRAVEL - 6, BORE), (108.5, BORE)], 'Brass', n=96, cap=False, smooth=35)
    cut(m, [plate('Cutter', smoothloop([(116.6, -.9), (123.2, -.9), (124, 0), (123.2, .9), (116.6, .9), (115.8, 0)], 3), 9, 'Ink', at=(0, 11 * sin(a), 11 * cos(a)), u=(1, 0, 0), v=(0, cos(a), -sin(a))) for a in (radians(k) for k in (-64, -32, 32, 64))], .15)
    # The singing rib: a tuned reed clamped at the front, free over the frame
    x1 = TRAVEL - 24; plate('RibFoot', [(x1 - 1, 8.4), (x1 + 11, 8.4), (x1 + 10, 15.2), (x1 + 8, 16.0), (x1 + 1, 16.0), (x1 - 1, 14.6)], 6.4, 'Steel', bevel=.5, seg=3)
    for k, x in enumerate((x1 + 2.8, x1 + 7.4)): screw(f'RibScrew{k}', (x, 0, 15.6), (0, 0, 1), 1.6, turn=.4 + k)
    plate('Reed', [(x1 + 1, -2.6), (x1 - 40, -2.2), (x1 - 66, -2.0), (x1 - 70, -2.9), (x1 - 72, -2.2), (x1 - 72, 2.2), (x1 - 70, 2.9), (x1 - 66, 2.0), (x1 - 40, 2.2), (x1 + 1, 2.6)], REED[1], 'Polished', at=(0, 0, 13.4), v=(0, 1, 0), bone='reed', bevel=.25)
    plate('RibTail', [(17.5, 9.0), (29, 9.0), (28, 11.9), (17.5, 13.2)], 6.4, 'Steel', bevel=.4)
    plate('FrontSight', smoothloop([(TRAVEL - 15.5, 11.2), (TRAVEL - 5, 11.2), (TRAVEL - 6, 15), (TRAVEL - 7, 21.0), (TRAVEL - 9, 21.6), (TRAVEL - 13, 15)], 5), 2.5, 'Steel', bone='sight_front', bevel=.4)
    lathe('SightBead', [(-1.2, 1.15), (.1, 1.15), (.4, 0)], 'Brass', at=(TRAVEL - 9.6, 0, 19.4), axis=(-1, 0, .25), n=20, bone='sight_front')


def boiler():
    z, r, a, b = BOIL; o = dict(at=(0, 0, z))
    lathe('Boiler', smoothline([(a, 5.6), (a + .8, 8.6), (a + 3.2, 11.2), (a + 7, r)], 5) + smoothline([(b - 8, r), (b - 4, 11.3), (b - 1.2, 8.8), (b, 6.2)], 5) + [(b, 0)], 'Copper', n=96, smooth=60, **o)
    for i, x in enumerate((a + 9.5, 78.0, b - 11.5)):
        w = 3.6 if i != 1 else 2.6; lathe(f'Hoop{i}', [(-w, r - .4), (-w, r + .7), (-w + .5, r + 1.15), (w - .5, r + 1.15), (w, r + .7), (w, r - .4)], 'Brass', at=(x, 0, z), n=96, cap=False)
        rivets(f'HoopRivet{i}_', [((x, (r + 1.1) * sin(t), z + (r + 1.1) * cos(t)), (0, sin(t), cos(t))) for t in (tau * (k + .5) / 18 for k in range(18)) if abs(cos(t)) < .93 or cos(t) < 0], 1.1)
    # Hangers: the outer hoops go up round the barrel
    for i, x in enumerate((a + 9.5, b - 11.5)):
        h = plate(f'Hanger{i}', smoothloop([(-11.6, 3), (-8, 9.4), (0, 12.0), (8, 9.4), (11.6, 3), (10.8, -8), (9.0, -13), (5, -14.4), (-5, -14.4), (-9.0, -13), (-10.8, -8)], 6), 5.4, 'Brass', at=(x, 0, 0), u=(0, 1, 0), bevel=.7, seg=3); cut(h, [rod((x, 0, 0), (1, 0, 0), 9.6, -5, 5)], .2)
        for q in (1, -1): screw(f'HangerScrew{i}{q}', (x, q * 10.6, -4), (0, q, 0), 1.7, turn=i + q)
    lathe('Plug', [(b - .6, 6.6), (b + 2.6, 6.6), (b + 3.2, 6.0), (b + 3.2, 0)], 'Brass', n=6, bevel=.4, smooth=20, **o); lathe('PlugBoss', [(b + 3, 3.4), (b + 4.6, 3.0), (b + 5, 0)], 'Steel', n=32, **o)
    # Sight glass on the left: how much water is left
    gy, gz = r + 2.7, z + 1.5; gx = (a + 17.5, 74.0 + 24.5)
    for i, x in enumerate(gx):
        lathe(f'GlassFoot{i}', [(-6, 2.6), (0, 2.6), (.6, 3.4), (3, 3.4), (3.4, 2.9), (3.4, 0)], 'Brass', at=(x, r - .6, gz), axis=(0, 1, 0), n=6, bevel=.25, smooth=20)
        s = 1 if i == 0 else -1; lathe(f'GlassNut{i}', [(-2.6, 2.9), (2.2, 2.9), (2.8, 2.5), (3.2, 2.3)], 'Brass', at=(x + s * 1.2, gy, gz), axis=(s, 0, 0), n=6, bevel=.2, smooth=20)
    lathe('Glass0', [(gx[0] + 3, 2.1), (gx[1] - 3, 2.1), (gx[1] - 3, 1.7), (gx[0] + 3, 1.7), (gx[0] + 3, 2.1)], 'Glass', at=(0, gy, gz), n=28, cap=False); lathe('Water', [(gx[0] + 2, 0), (gx[0] + 2, 1.62), (gx[1] - 12, 1.62), (gx[1] - 11, 1.3), (gx[1] - 10.6, 0)], 'Brine', at=(0, gy, gz), n=24)
    # Relief valve below, on a weighted arm
    lathe('ReliefBase', [(-1, 3.4), (1.8, 3.4), (2.4, 2.6), (3.6, 2.6)], 'Brass', at=(52, 0, z - r), axis=(0, 0, -1), n=6, bevel=.3, smooth=20)
    plate('ReliefArm', smoothloop([(50, -41.6), (50, -40.0), (70, -39.2), (71.5, -40.2), (70, -41.2)], 4), 2.2, 'Steel', bone='relief', bevel=.3); lathe('ReliefWeight', [(-2.6, 0), (-2.4, 2.4), (-1.8, 2.7), (1.8, 2.7), (2.4, 2.4), (2.6, 0)], 'Brass', at=(67, 0, -40.2), axis=(1, 0, 0), n=28, bone='relief')
    # Main steam pipe: out of the back of the boiler, below the cylinder on the right, up to the valve chest
    p = smoothline([(a + 1, -4.5, z - 1), (34, -5.0, z - 3), (24, -9.5, -34), (12, -12.2, -43.0), (-6, -12.6, -45.2), (-36, -12.6, -45.0), (-47, -13.0, -40.5), (-53.5, -14.4, -31), (-55, -14.0, -20), (-55, -11.5, -12)], 9)
    tube('Pipe', p, 2.5, 'Copper', n=20, smooth=60)
    for k, i in enumerate((4, 34, 50, len(p) - 6)):
        q, t = Vector(p[i]), Vector(p[i + 1]) - Vector(p[i - 1]); lathe(f'Union{k}', [(-3, 2.5), (-3, 3.9), (-2.5, 4.3), (2.5, 4.3), (3, 3.9), (3, 2.5)], 'Brass', at=q, axis=t, n=6, cap=False, bevel=.3, smooth=20)
    plate('PipeClip', smoothloop([(-18, -49.4), (-10, -49.4), (-10, -41.6), (-18, -41.6)], 4), 1.6, 'Steel', at=(0, -15.4, 0), bevel=.4); screw('PipeClipScrew', (-14, -16.2, -45.4), (0, -1, 0), 1.9)
    lathe('Chest', [(-6, 0), (-6, 6.4), (-5.4, 7.0), (4.4, 7.0), (5.2, 6.2), (6.2, 3.6), (6.4, 0)], 'Brass', at=(-55, -11.0, -7), axis=(0, -.62, .78), n=40, bevel=.2)


def gauge():
    q = dict(at=tuple(DIAL), axis=tuple(FACE)); lathe('GaugeCase', [(-9, 4.6), (-7, 7.6), (-5, 9.0), (.6, 9.4), (1.1, 9.9), (2.8, 9.9), (3.4, 9.3), (3.2, 8.4), (1.0, 8.2)], 'Brass', n=64, cap=False, smooth=40, **q)
    lathe('GaugeFace', [(1.0, 0), (1.0, 8.4)], 'Dial', n=48, cap=False, **q); lathe('GaugeGlass', [(3.0, 0), (2.9, 5), (2.5, 8.6), (2.2, 8.6), (2.6, 5), (2.7, 0)], 'Glass', n=48, **q); lathe('GaugeNeck', [(-15, 4.0), (-8, 4.0)], 'Brass', n=32, cap=False, **q)
    up = Vector((0, 0, 1)); up = (up - FACE * up.dot(FACE)).normalized(); right = up.cross(FACE).normalized()
    p = lambda t, r, h: DIAL + FACE * h + (up * cos(t) + right * sin(t)) * r
    for k in range(21):
        t = radians(-120 + 12 * k); tube(f'Tick{k}', [p(t, 5.9 if k % 5 == 0 else 6.7, 1.15), p(t, 7.8, 1.15)], .23 if k % 5 == 0 else .13, 'Red' if k >= 17 else 'Ink', n=6)
    plate('Needle', [(-.45, -2.4), (.45, -2.4), (.14, 7.0), (-.14, 7.0)], .3, 'Ink', at=DIAL + FACE * 1.7, u=right, v=up, bone='needle'); lathe('NeedleHub', [(1.4, .9), (2.1, .8), (2.2, 0)], 'Brass', n=20, bone='needle', **q)


def cylinder():
    c = dict(at=(0, 0, AX), bone='cylinder')
    def flute(d, t):
        if d < BACK + 13: return 1
        # seven scallops between the chambers, run out towards the back
        k = (t / tau * SHOTS + .5 + PHASE) % 1 - .5; e = min(1, (d - BACK - 13) / 6); w = .23; return 1 - .125 * e * max(0, 1 - (k / w) ** 2) ** .75
    a, u, w = basis((1, 0, 0)); PHASE = -(atan2(Vector(seat(0)).z - AX, 0) * 0)  # solved below
    s0 = Vector((0, seat(0)[1], seat(0)[2] - AX)); t0 = atan2(s0.dot(w), s0.dot(u)); PHASE = -(t0 / tau * SHOTS) + .5
    prof = [(BACK, CR - 1.2), (BACK + .9, CR), (BACK + 4.6, CR), (BACK + 4.9, CR - .5), (BACK + 5.7, CR - .5), (BACK + 6.0, CR)] + [(BACK + 6 + i * (CL - 8) / 26, CR) for i in range(1, 27)] + [(-GAP - .5, CR - .9), (-GAP, CR - 2.2)]
    o = lathe('Cylinder', prof, 'Chrome', n=7 * 36, flute=flute, smooth=30, **c)
    holes = [rod(seat(i), (1, 0, 0), CHAMBER, BACK - 2, 2) for i in range(SHOTS)] + [rod((0, 0, AX), (1, 0, 0), 9.2, BACK - 1, BACK + 1.6)]
    # locking notches, one for each chamber
    for i in range(SHOTS): t = SEAT[i] + pi / 7; holes.append(plate('Cutter', [(BACK + 7.6, -1.7), (BACK + 12, -1.7), (BACK + 12, 1.7), (BACK + 7.6, 1.7)], 2.6, 'Ink', at=(0, -(CR) * sin(t), AX + CR * cos(t)), v=(0, cos(t), sin(t))))
    cut(o, holes, .3)
    # Extractor star with its ratchet, the rod and the crane
    s = dict(bone='star'); star = []
    for k in range(7 * 12): t = tau * k / 84; m = abs(((k / 12) % 1) - .5) * 2; star.append((-sin(t) * (8.9 if m > .55 else 7.6), cos(t) * (8.9 if m > .55 else 7.6)))
    plate('Star', star, 1.5, 'Steel', at=(BACK + .75, 0, AX), u=(0, 1, 0), bevel=.2, **s); plate('Ratchet', [(-(4.6 if k % 2 else 3.3) * sin(tau * k / 14), (4.6 if k % 2 else 3.3) * cos(tau * k / 14)) for k in range(14)], 1.6, 'Steel', at=(BACK + .15, 0, AX), u=(0, 1, 0), bevel=.15, **s)
    lathe('EjectorRod', [(BACK, 2.0), (28, 2.0), (28.3, 3.0), (36.4, 3.0), (37.2, 2.2), (37.2, 0)], 'Steel', at=(0, 0, AX), n=28, flute=lambda d, t: 1 + (.05 * cos(20 * t) if 28.2 < d < 36.6 else 0), **s)
    y, z = CRANE; yoke = plate('Crane', smoothloop([(-2.6, -45.7), (8.0, -45.9), (8.2, -40), (8.0, -28), (7.0, -15), (4.4, -10.9), (0, -10.0), (-2.7, -11.5), (-2.7, -30)], 6), 9.6, 'FrameBrass', at=(5.9, 0, 0), u=(0, 1, 0), bevel=.8, seg=3, bone='crane'); cut(yoke, [rod((0, 0, AX), (1, 0, 0), 2.6, -2, 14)], .15)
    screw('CraneScrew', (10.8, y, z + .4), (1, 0, 0), 2.0, 'crane'); lathe('CraneArbor', [(-14, 2.9), (1.4, 2.9)], 'Steel', at=(0, 0, AX), n=28, cap=False, bone='crane')
    for i in range(SHOTS):
        p = seat(i); q = dict(at=p, bone=f'shell_{i}')
        lathe(f'Shell{i}', [(BACK - .45, 0), (BACK - .45, 1.6), (BACK - .15, 2.0), (BACK - .15, 3.1), (BACK - .55, 3.4), (BACK - .55, 6.1), (BACK - .3, 6.45), (BACK + .7, 6.45), (BACK + .9, 5.4), (BACK + 1.6, 5.4), (BACK + 2.0, 5.95), (BACK + 27, 5.95), (BACK + 28.4, 5.7), (BACK + 28.4, 5.2), (BACK + 4, 5.2), (BACK + 4, 0)], 'ShellBrass', n=40, cap=False, smooth=35, **q)
        lathe(f'Rivet{i}', [(BACK + 18, 0), (BACK + 18, 5.15), (BACK + 28.6, 5.15), (BACK + 28.7, 5.7), (BACK + 30.5, 5.6), (BACK + 33, 4.3), (BACK + 34.4, 2.2), (BACK + 34.8, 0)], 'Blackened', at=p, bone=f'rivet_{i}', n=32, smooth=45)


def loader():
    # A turned brass key that carries seven fresh shells by their rims. Out of sight except in the reload.
    s = dict(at=(0, 0, AX), bone='loader'); disc = lathe('LoaderDisc', [(BACK - 7.6, 0), (BACK - 7.6, 17.5), (BACK - 6.8, 20.8), (BACK - 1.6, 20.8), (BACK - 1.0, 20.2), (BACK - 1.0, 0)], 'Brass', n=84, **s)
    cut(disc, [rod(seat(i), (1, 0, 0), 6.8, BACK - 3.4, BACK) for i in range(SHOTS)] + [rod(seat(i + .5, 22.5), (1, 0, 0), 4.2, BACK - 9, BACK) for i in range(SHOTS)], .3)
    lathe('LoaderKnob', [(BACK - 7.4, 5), (BACK - 11, 4.2), (BACK - 13, 7.4), (BACK - 14, 8.2), (BACK - 21, 8.2), (BACK - 22, 7.4), (BACK - 22, 0)], 'Steel', n=60, flute=lambda d, t: 1 + (.03 * cos(20 * t) if BACK - 21.2 < d < BACK - 13.8 else 0), **s)


def lockwork():
    hx, _, hz = HAMMER
    h = smoothloop([(-57.2, 3.0), (-57.2, -3.6), (-61.5, -5.5), (-62.8, -14), (-62, -27), (-68, -33), (-74, -28), (-72.5, -14), (-71.5, -5), (-74.5, 2.0), (-81, 6.0), (-86.5, 6.2), (-87.4, 8.6), (-82, 11.6), (-74, 10.4), (-66.5, 6.6), (-61, 5.0)], 6)
    plate('Hammer', h, 6.6, 'Steel', bone='hammer', bevel=.9, seg=3)
    for k in range(6): p = Vector((-86.4 + 1.9 * k, 0, 9.4 + .52 * k - .04 * k * k)); tube(f'Spur{k}', [p + Vector((0, -2.7, 0)), p + Vector((0, 2.7, 0))], .5, 'Steel', n=8, bone='hammer')
    lathe('Tappet', [(-57.0, 0), (-57.0, 2.6), (-55.4, 2.8), (-55.2, 1.9), (-50, 1.9), (-50, 0)], 'Polished', n=28, bone='tappet')
    x, _, z = TRIGGER; t = smoothloop([(x - 4, z + 3), (x + 3, z + 3.4), (x + 5.4, z - 3), (x + 4.6, z - 11), (x + 7.0, z - 19), (x + 11.0, z - 25.5), (x + 9.0, z - 26.6), (x + 3.4, z - 21), (x - .8, z - 12), (x - 3.4, z - 4)], 6); plate('Trigger', t, 6.2, 'Steel', bone='trigger', bevel=1.3, seg=4, smooth=50)
    for q in (1, -1): screw(f'TriggerPin{q}', (x, q * 8.4, z + 1.2), (0, q, 0), 1.9, turn=q)
    plate('Latch', smoothloop([(-55.5, -25.4), (-55.0, -32.6), (-63, -33.6), (-68, -30), (-63.5, -25.6)], 5), 3.4, 'Blackened', at=(0, 11.0, 0), bone='latch', bevel=.8, seg=3)
    for k in range(5): tube(f'LatchRib{k}', [(-57.2 - 1.9 * k, 12.7, -27.2), (-57.2 - 1.9 * k, 12.7, -31.6)], .42, 'Blackened', n=8, bone='latch')


def boneskin(nt, b):
    """Boiled bone: warm, faintly streaked along the grain, dark in the pores and yellow where the hand sits."""
    n = surfaces.noise(nt, 60, 6, .6, (1.6, 1.6, .22)); c = surfaces.ramp(nt, n, [(.25, (.46, .34, .19)), (.5, (.66, .55, .37)), (.75, (.76, .67, .50))]); p = surfaces.ramp(nt, surfaces.noise(nt, 700, 3, .6, (1, 1, .16)), [(.60, surfaces.g(0)), (.72, surfaces.g(1))])
    a = surfaces.mix(nt, p, c, (.20, .12, .06)); nt.links.new(a.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .36; b.inputs['Subsurface Weight'].default_value = .12; b.inputs['Subsurface Radius'].default_value = (.002, .0012, .0006); b.inputs['Subsurface Scale'].default_value = 1.0
    surfaces.bump(nt, b, n, .15, .0001); surfaces.bump(nt, b, p, .3, -.00006)


def finishes():
    surfaces.build(); m = surfaces.metal
    material('FrameBrass', m((.46, .30, .105), (.13, .075, .032), (.88, .66, .32), (.24, .5))); material('Chrome', m((.50, .50, .49), (.27, .26, .25), (.78, .77, .74), (.14, .34), .8)); material('ShellBrass', m((.70, .45, .15), (.36, .20, .07), (.9, .7, .35), (.18, .36)))
    material('Polished', m((.46, .46, .46), (.25, .245, .24), (.74, .74, .73), (.13, .28), .6)); material('Bone', boneskin)


def model(): frame(); grip(); barrel(); boiler(); gauge(); cylinder(); loader(); lockwork()
def clips(o):
    """Fire_n is a double action pull on chamber n. Cock_n and Snap_n are the same shot with the hammer thumbed back first.
    Reload_n starts with n shells spent; all seven are thrown out and a loader brings seven more."""
    shot = S.fire(GUN); P = o.pose.bones; turn, shift, full = T.turn, T.shift, GUN.pressure
    for b in P: b.rotation_mode = 'QUATERNION'
    ease = lambda t, a, b: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, (t - a) / (b - a))))
    ringing = lambda t: 0 if t <= 0 else radians(.75) * exp(-t / .22) * cos(tau * 15 * t)      # true decay, slowed beat, as in lacquer.py
    dial = lambda p: radians(-120 + 240 * min(1.0, p / 70e5)); TOP = [n - 1 for n in range(SHOTS + 1)]
    KEYS = [('crane', 'rotation_quaternion'), ('cylinder', 'rotation_quaternion'), ('star', 'location'), ('hammer', 'rotation_quaternion'), ('trigger', 'rotation_quaternion'), ('tappet', 'location'), ('needle', 'rotation_quaternion'),
            ('reed', 'rotation_quaternion'), ('relief', 'rotation_quaternion'), ('latch', 'location'), ('loader', 'location'), ('loader', 'scale')] + [(f'shell_{i}', c) for i in range(SHOTS) for c in ('location', 'rotation_quaternion', 'scale')] + [(f'rivet_{i}', 'scale') for i in range(SHOTS)]
    def pose(f, turned=-1, swing=0, star=0, hammer=0, trig=0, tappet=0, press=full, ring=0, relief=0, latch=0, live=(1,) * SHOTS, shells=None, load=None, key=True, **_):
        """turned: which chamber is under the hammer. shells: for each, (offset, spin) or None when it is gone."""
        P['crane'].rotation_quaternion = turn(P['crane'], 'X', SWING * swing); P['cylinder'].rotation_quaternion = turn(P['cylinder'], 'X', -tau * (turned % SHOTS) / SHOTS)
        P['star'].location = shift(P['star'], (-star, 0, 0)); P['hammer'].rotation_quaternion = turn(P['hammer'], 'Y', hammer); P['trigger'].rotation_quaternion = turn(P['trigger'], 'Y', trig)
        P['tappet'].location = shift(P['tappet'], (tappet, 0, 0)); P['needle'].rotation_quaternion = Matrix.Identity(3).to_quaternion() if 0 else spin(P['needle'], FACE, dial(press))
        P['reed'].rotation_quaternion = turn(P['reed'], 'Y', ring); P['relief'].rotation_quaternion = turn(P['relief'], 'Y', relief); P['latch'].location = shift(P['latch'], (latch, 0, 0))
        P['loader'].scale = (1,) * 3 if load is not None else (.002,) * 3; P['loader'].location = shift(P['loader'], load or (12, 0, 0))
        for i in range(SHOTS):
            b, q = P[f'shell_{i}'], ((-star, 0, 0), 0) if shells is None else shells[i]
            b.scale = (1,) * 3 if q else (.002,) * 3; b.location = shift(b, q[0]) if q else (0, 0, 0); b.rotation_quaternion = turn(b, 'Y', q[1]) if q else (1, 0, 0, 0); P[f'rivet_{i}'].scale = (1,) * 3 if live[i] else (.002,) * 3
        if key:
            for n, ch in KEYS: P[n].keyframe_insert(ch, frame=f)
    def spin(b, axis, a): m = b.bone.matrix_local.to_3x3(); return (m.inverted() @ Matrix.Rotation(a, 3, axis) @ m).to_quaternion()
    left = lambda n: tuple(0 if i < n else 1 for i in range(SHOTS))
    def blow(s): return dict(press=full if s <= 0 else shot['boiler_after'] + (full - shot['boiler_after']) * min(1, max(0, s - .012) / (shot['ready'] + .10)), ring=ringing(s), tappet=3.2 * (ease(s, -.004, .004) - ease(s, .012, .05)))
    def fire(t, n=0, hit=.066):
        """The pull lifts the hammer and turns the next chamber up, then lets the hammer go."""
        s = t - hit; up = ease(t, 0, .048); return dict(turned=n - 1 + up, hammer=COCK * .82 * up * (1 - ease(t, .050, hit)), trig=PULL * (up - ease(t, .16, .27)), live=left(n + (s >= 0)), **blow(s))
    def cock(t, n=0): return dict(turned=n - 1 + ease(t, .03, .17), hammer=COCK * (1.06 * ease(t, 0, .19) - .06 * ease(t, .19, .25)), trig=PULL * .45 * ease(t, .06, .19), live=left(n))
    def snap(t, n=0): s = t - .033; return dict(turned=n, hammer=COCK * (1 - ease(t, .016, .033)), trig=PULL * (.45 + .55 * ease(t, 0, .016) - ease(t, .13, .24)), live=left(n + (s >= 0)), **blow(s))
    def reload(t, n=SHOTS):
        out_, in_ = ease(t, .10, .32), ease(t, 1.86, 2.06); sw = out_ - in_; push = ease(t, .44, .53) - ease(t, .66, .78); fresh = t >= 1.05; f = t - .515; shells = []
        near = 1 - ease(t, 1.10, 1.50); gone = ease(t, 1.60, 1.82); load = None if t < 1.05 or gone >= 1 else (-62 * near - 60 * gone, 26 * near + 20 * gone, -70 * near - 80 * gone)
        for i in range(SHOTS):
            if fresh: shells.append(((-62 * near, 26 * near, -70 * near), 0))
            elif f <= 0: shells.append(((-THROW * push, 0, 0), 0))
            else:                                              # thrown clear, each a little differently, muzzle held high
                v, w = 520 + 45 * ((i * 3) % 7), radians(500 + 160 * ((i * 5) % 7)); side = (((i * 4) % 7) - 3) * 22; shells.append(None if f > .42 else ((-THROW - v * f - 3300 * f * f, side * f, -3600 * f * f), -w * max(0, f - .03)))
        return dict(turned=(n - 1) + (SHOTS - n) * ease(t, .85, 1.02), swing=sw, star=THROW * push, latch=3.2 * (ease(t, .02, .08) - ease(t, .20, .30)), live=(1,) * SHOTS if fresh else left(n), shells=shells, load=load, relief=radians(-14) * (ease(t, .12, .2) - ease(t, .5, .7)), press=full * (1 - .35 * ease(t, .12, .6) + .35 * ease(t, 2.02, 2.25)), ring=ringing(t - 2.05) * .6)
    out = {}
    def clip(name, seconds, fn, loop=False):
        o.animation_data_create(); a = bpy.data.actions.new(name); o.animation_data.action = a; n = round(seconds * FPS)
        for f in range(n + 1): pose(f, **fn(f / FPS))
        a.use_fake_user = True; a.use_frame_range = True; a.frame_start, a.frame_end = 0, n; a.use_cyclic = loop
        t = o.animation_data.nla_tracks.new(); t.name = name; t.strips.new(name, 0, a); t.mute = True; o.animation_data.action = None; out[name] = n
    if not o.get('quick'):
        clip('Idle', 2.0, lambda t: dict(press=full * (1 + .012 * sin(tau * t / 2)), ring=radians(.04) * sin(tau * 3 * t), relief=radians(-1.5) * max(0, sin(tau * t / 2)) ** 6), True)
        for n in range(SHOTS): clip(f'Fire_{n + 1}', .5, lambda t, n=n: fire(t, n)); clip(f'Cock_{n + 1}', .3, lambda t, n=n: cock(t, n)); clip(f'Snap_{n + 1}', .45, lambda t, n=n: snap(t, n))
        clip('Dry', .35, lambda t: {**fire(t, SHOTS), 'live': left(SHOTS), 'press': full, 'ring': 0})
        for n in range(1, SHOTS + 1): clip(f'Reload_{n}', 2.3, lambda t, n=n: reload(t, n))
    for b in P: b.location = (0, 0, 0); b.scale = (1, 1, 1); b.rotation_quaternion = (1, 0, 0, 0)
    return {'note_hz': S.tine(REED[0] / 1000, REED[1] / 1000), 'recoil_mm': 0.0, 'home_s': 0.0, 'clips': out, 'shot': shot, 'fire': fire, 'pose': pose, 'cock': None, 'reload': reload, 'cocking': cock, 'snap': snap}


def check(o, body, info):
    """Every part that moves, against every part it must miss, through each motion. Prints crossing faces that are not there at rest."""
    from mathutils.bvhtree import BVHTree
    me = body.data; names = [g.name for g in body.vertex_groups]; own = [names[v.groups[0].group] for v in me.vertices]; me.calc_loop_triangles(); tris = {}
    for t in me.loop_triangles: tris.setdefault(own[t.vertices[0]], []).append(tuple(t.vertices))
    still = ['frame', 'grip', 'tappet', 'latch', 'needle', 'relief', 'trigger', 'hammer']; wheel = ['crane', 'cylinder', 'star'] + [f'shell_{i}' for i in range(SHOTS)] + [f'rivet_{i}' for i in range(SHOTS)]
    pairs = {'wheel': (wheel, still), 'hammer': (['hammer'], ['frame', 'grip', 'sight_rear', 'needle']), 'trigger': (['trigger'], ['frame', 'grip'])}; bad = 0; rest = {}
    def cross(ga, gb):
        ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); co = [v.co.copy() * 1000 for v in ev.vertices]
        A, B = [t for g in ga for t in tris.get(g, [])], [t for g in gb for t in tris.get(g, [])]; hit = BVHTree.FromPolygons(co, A).overlap(BVHTree.FromPolygons(co, B)); return hit, co, B
    runs = [('fire', info['fire'], .5), ('cock', info['cocking'], .3), ('reload', info['reload'], 2.3)]
    info['pose'](0, key=False); bpy.context.view_layer.update()
    for k, (a, b) in pairs.items(): rest[k] = len(cross(a, b)[0])
    print('touching at rest', rest)
    for nm, fn, secs in runs:
        worst = {}
        for f in range(round(secs * FPS) + 1):
            t = f / FPS
            if nm == 'reload' and .52 < t < 1.80: continue     # shells in flight, and the open wheel does not move
            info['pose'](0, key=False, **fn(t)); bpy.context.view_layer.update()
            for k, (a, b) in pairs.items():
                if nm == 'reload' and k != 'wheel': continue
                hit, co, B = cross(a, b)
                if len(hit) > max(rest[k], worst.get(k, (0,))[0]): p = sum((co[B[j][0]] for _, j in hit), Vector()) / len(hit); worst[k] = (len(hit), round(t, 3), tuple(round(x, 1) for x in p))
        print(nm, worst or 'clear'); bad += len(worst)
    return bad


def build():
    was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), finishes()); return T.build(model)
def rig(): return T.rig(NAME, BONES)
def bind(r, parts): return T.bind(r, parts, NAME)


VIEWS = {'left': ((-.005, .9, -.02), (-.002, 0, -.052)), 'right': ((-.005, -.9, -.02), (-.002, 0, -.052)), 'three': ((.36, .56, .12), (.0, 0, -.045)), 'eye': ((-.33, .10, .12), (.02, 0, -.030)), 'open': ((-.16, .52, .16), (-.012, .01, -.045)), 'back': ((-.36, -.40, .16), (-.01, 0, -.045))}

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--samples', type=int, default=24); p.add_argument('--scale', type=float, default=.6); p.add_argument('--views', default='left,right,eye,open'); p.add_argument('--check', action='store_true'); a = p.parse_args()
    os.makedirs(a.out, exist_ok=True); parts, _ = build(); tri = sum(len(q.vertices) - 2 for o in parts for q in o.data.polygons); print(len(parts), 'parts', tri, 'triangles', flush=True)
    r = rig(); body = bind(r, parts); r['quick'] = 1; info = clips(r); print({k: round(info['shot'][k], 4) for k in ('speed', 'energy', 'water', 'ready')}, round(info['note_hz']), 'Hz')
    if a.check: sys.exit(check(r, body, info))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, NAME + '.blend'))
    T.studio(a.samples, (int(1800 * a.scale), int(1200 * a.scale)))
    for v in a.views.split(','):
        info['pose'](0, key=False, **(info['reload'](.52, 3) if v == 'open' else {})); bpy.context.view_layer.update()
        T.shoot(os.path.join(a.out, f'{NAME}_{v}.png'), *VIEWS[v], lens=100 if v in ('left', 'right') else 60)

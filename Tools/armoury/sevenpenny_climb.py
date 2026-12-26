"""Hill climb on Sevenpenny's look. Each concept is a small set of choices (a genome) built on the working lock, cylinder and rig of
sevenpenny.py. No concept has a second tube: the steam lives inside one revolver outline.

    python Tools/armoury/sevenpenny_climb.py --out DIR --round 1 [--only A,B] [--samples 16] [--scale .6]
Rounds and their judging are in Docs/Armoury/Concepts/Sevenpenny/climb.json.
"""
import os, sys, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import pi, sin, cos, tau, radians
from mathutils import Vector
import starling as T, surfaces, sevenpenny as M
from sevenpenny import *

G = {}
GRIPS = {   # front and back edges from the frame down to the butt, and half thickness along the way
    'bird': ([(-63, -49), (-69, -61), (-77, -74), (-86, -86), (-95, -96), (-103, -102)], [(-79, -17), (-87, -28), (-98, -44), (-109, -61), (-117, -78), (-118, -93), (-112, -101)], [9.0, 11.5, 13.6, 14.8, 15.0, 13.6, 9.5]),
    'plow': ([(-63, -49), (-70, -64), (-77, -81), (-82, -97), (-83, -111)], [(-79, -17), (-89, -31), (-101, -52), (-112, -75), (-121, -98), (-126, -113)], [9.0, 11.6, 13.4, 14.4, 15.6, 16.4]),
    'saw': ([(-63, -49), (-72, -58), (-80, -72), (-88, -90), (-93, -106), (-92, -116)], [(-84, -9), (-93, -17), (-93, -30), (-101, -48), (-112, -72), (-122, -96), (-125, -112)], [9.0, 11.4, 13.6, 14.8, 15.2, 15.4]),
    'palm': ([(-63, -49), (-72, -62), (-81, -77), (-86, -92), (-91, -108)], [(-79, -17), (-93, -28), (-104, -47), (-110, -68), (-117, -89), (-127, -108)], [9.0, 12.6, 15.8, 15.4, 13.8, 14.8]),
}


def curve(pts, t):
    from scipy.interpolate import PchipInterpolator
    p = np.array(pts, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; s /= s[-1]; return np.stack([PchipInterpolator(s, p[:, k])(t) for k in (0, 1)], -1)


def grip():
    f, b, w = GRIPS[G['grip']]; ts = np.linspace(0, 1, 48); F, B = curve(f, ts), curve(b, ts); W = np.interp(ts, np.linspace(0, 1, len(w)), w); mat = G.get('grip_mat', 'Bone')
    end = (F[-1] + B[-1]) / 2; go = end - (F[-3] + B[-3]) / 2; go /= np.linalg.norm(go)
    def rings(out, t0, t1):
        r = []
        for i, t in enumerate(ts):
            if t0 <= t <= t1: a = F[i] - B[i]; n = np.linalg.norm(a); a /= n; c = (F[i] + B[i]) / 2; r.append((Vector((c[0], 0, c[1])), Vector((a[0], 0, a[1])), n / 2 + out, (0, 1, 0), W[i] + out * .6, 2.6))
        return r
    cap = G.get('butt', .86); body = rings(0, 0, cap); loft('GripBone', body, mat, n=72, smooth=60, bone='grip')
    metal = 'Copper' if 'grip' in G['steam'] and not G.get('quiet') else 'FrameBrass'; foot = rings(.7, cap - .025, 1); c, a, h, v, y, q = foot[-1]
    for k in (.35, .7, 1): foot.append((c + Vector((go[0], 0, go[1])) * 5 * sin(k * pi / 2), a, h * (1 - .32 * k * k), v, y * (1 - .42 * k * k), 2.3))
    loft('ButtCap', foot, metal, n=72, smooth=50, bone='grip'); loft('ButtBand', rings(1.5, cap - .03, cap + .03), 'Brass', n=72, smooth=40, bone='grip')
    # metal straps down the front and the back edges
    loop = [tuple(x) for x in F[2:]] + [tuple(x) for x in B[::-1]]; ctr = np.mean(loop, 0); G['loop'] = loop
    for nm, line in (('Front', F), ('Back', B)):
        P = [Vector((x, 0, z)) for x, z in line[:int(48 * cap)]]; o = []
        for i, p in enumerate(P): t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); n = Vector((t.z, 0, -t.x)); o.append((p - n * (.6 if nm == 'Front' else -.6), n, 2.0, (0, 1, 0), 4.6, 4))
        loft(f'Strap{nm}', o, metal if 'grip' in G['steam'] and nm == 'Back' else 'FrameBrass', n=20, smooth=50)
    i = 20; m = Vector(((F[i] + B[i])[0] / 2, 0, (F[i] + B[i])[1] / 2))
    for q in (1, -1): screw(f'GripScrew{q}', m + Vector((0, q * (W[i] - .2), 0)), (0, q, 0), 3.2, 'grip', .9, 'Brass')
    if G.get('lanyard'):
        d = Vector((go[0], 0, go[1])); e = Vector((end[0], 0, end[1])) + d * 4; lathe('Swivel', [(0, 4.2), (2.0, 4.2), (2.6, 3.2), (4.4, 2.6), (4.4, 0)], 'Polished', at=e, axis=d, n=40, bone='grip')
        lathe('LanyardRing', [(1.1 * sin(t), 5.4 + 1.1 * cos(t)) for t in np.linspace(0, tau, 17)], 'Polished', at=e + d * 9.2, axis=(0, 1, 0), n=56, cap=False, smooth=60, bone='grip')
    elif 'grip' in G['steam']:
        # a flask in the grip: filler and relief in the butt, and a feed up the backstrap
        d = Vector((go[0], 0, go[1])); e = Vector((end[0], 0, end[1])) + d * 4; lathe('Filler', [(0, 6.5), (3, 6.5), (3.6, 5.6), (3.6, 0)], 'Brass', at=e, axis=d, n=6, bevel=.4, smooth=20, bone='grip'); lathe('FillerPin', [(3, 2.6), (6.4, 2.6), (7.2, 1.6), (7.2, 0)], 'Steel', at=e, axis=d, n=24, bone='grip')


def body_loft(name, prof, mat, **k):
    """prof: (x, top z, bottom z, half width, squareness), smoothed along the barrel."""
    from scipy.interpolate import PchipInterpolator
    p = np.array(prof, float); xs = np.linspace(p[0, 0], p[-1, 0], 46); f = PchipInterpolator(p[:, 0], p[:, 1:])
    return loft(name, [((x, 0, (a + b) / 2), (0, 1, 0), w, (0, 0, 1), (a - b) / 2, q) for x, (a, b, w, q) in zip(xs, f(xs))], mat, n=64, smooth=45, **k)


def fin():
    """A stepped sight rib with the reed inside its slot, so that nothing floats above the barrel."""
    f = plate('Fin', [(20, 8), (106, 8), (106, 14.4), (80, 14.4), (80, 15.6), (53, 15.6), (53, 16.8), (20, 16.8)], 6.4, G['barrel_mat'], bevel=.35, seg=2)
    if G.get('spine'): plate('Spine', [(20.4, 11), (20.4, 16.8), (-43, 16.8), (-44.5, 15.4), (-44.5, 11)], 6.4, G['frame_mat'], bevel=.35, seg=2)
    cut(f, [plate('Cutter', smoothloop([(31, 12.3), (100, 12.3), (101, 13.0), (100, 13.7), (31, 13.7), (30, 13.0)], 3), 20, 'Ink')], .2)
    plate('Reed', [(100.5, -2.4), (31, -1.9), (31, 1.9), (100.5, 2.4)], REED[1], 'Polished', at=(0, 0, 13), v=(0, 1, 0), bone='reed', bevel=.2)
    for k, x in enumerate((106, 80, 53)): plate(f'FinEdge{k}', [(x - 1.6, 14.3 + 1.2 * k), (x - .2, 14.3 + 1.2 * k), (x - .2, 14.7 + 1.2 * k), (x - 1.6, 14.7 + 1.2 * k)], 5.2, 'Brass', bevel=.1)
    plate('FrontSight', smoothloop([(TRAVEL - 20, 9), (TRAVEL - 5, 9), (TRAVEL - 6, 21.6), (TRAVEL - 7.4, 23.2), (TRAVEL - 10.6, 21.6)], 5), 2.5, 'Steel', bone='sight_front', bevel=.4); lathe('SightBead', [(-1.2, 1.2), (.1, 1.2), (.4, 0)], 'Brass', at=(TRAVEL - 9.4, 0, 20.6), axis=(-1, 0, .1), n=20, bone='sight_front')
    for n in ('RearSight',): bpy.data.objects[n].location.z += 3.0 * MM
    plate('RearBase', [(-56, 11.5), (-43.5, 11.5), (-44.4, 17.0), (-54.6, 17.0)], 8.6, 'Blackened', bevel=.5, bone='sight_rear')


def sunburst():
    """Engraving: short stepped rays round the trigger pin and three speed lines, clear of the latch."""
    for y in (1, -1):
        c = Vector((-47, y * W2, -45)); at = lambda a, q: c + Vector((q * cos(a), 0, q * sin(a)))
        for k in range(7):
            a = radians(137 + 13 * k); L = (10, 12.5, 15, 17.5, 15, 12.5, 10)[k]; d = .8
            plate(f'Ray{y}{k}', [(6.3 * cos(a) - .3 * sin(a), 6.3 * sin(a) + .3 * cos(a)), (L * cos(a) - d * sin(a), L * sin(a) + d * cos(a)), (L * cos(a) + d * sin(a), L * sin(a) - d * cos(a)), (6.3 * cos(a) + .3 * sin(a), 6.3 * sin(a) - .3 * cos(a))], .8, 'Brass', at=c, bevel=.1)
        tube(f'PlumeRing{y}', [at(tau * i / 48, 5.0) for i in range(48)], .42, 'Brass', n=8, closed=True)
        for j in range(3): tube(f'Line{y}{j}', [(-37 + 4 * j, y * W2, -43.6 - 1.7 * j), (2 - 5 * j, y * W2, -43.6 - 1.7 * j)], .32, 'Brass', n=8)


def ringspur():
    """The hammer's thumb piece is a ring, like a valve pull. It is the one shape nobody else's revolver has."""
    for k in range(6): bpy.data.objects.remove(bpy.data.objects[f'Spur{k}'])
    bpy.data.objects.remove(bpy.data.objects['Hammer'])
    h = smoothloop([(-57.2, 3.0), (-57.2, -3.6), (-61.5, -5.5), (-62.8, -14), (-62, -27), (-68, -33), (-74, -28), (-72.5, -14), (-71.5, -5), (-73.5, 0.0), (-76.5, 2.5), (-77.0, 6.0), (-73.0, 7.4), (-68, 6.4), (-61, 5.0)], 6)
    plate('Hammer', h, 6.6, 'Steel', bone='hammer', bevel=.9, seg=3)
    lathe('HammerRing', [(8.0 + 2.1 * cos(t), 0) and (2.7 * sin(t), 7.2 + 2.1 * cos(t)) for t in np.linspace(0, tau, 21)], G['barrel_mat'], at=(-82.6, 0, 4.6), axis=(0, 1, 0), n=72, cap=False, smooth=60, bone='hammer')


def rib(z=13.4, x1=TRAVEL - 24):
    if G.get('fin'): return fin()
    plate('RibFoot', [(x1 - 1, 8), (x1 + 11, 8), (x1 + 10, 15.2), (x1 + 8, 15.6), (x1 + 1, 15.6), (x1 - 1, 14.6)], 6, 'Steel', bevel=.5, seg=3); screw('RibScrew', (x1 + 5, 0, 15.2), (0, 0, 1), 1.7)
    plate('Reed', [(x1 + 1, -2.6), (x1 - 40, -2.2), (x1 - 66, -2.0), (x1 - 70, -2.9), (x1 - 72, -2.2), (x1 - 72, 2.2), (x1 - 70, 2.9), (x1 - 66, 2.0), (x1 - 40, 2.2), (x1 + 1, 2.6)], REED[1], 'Polished', at=(0, 0, z), v=(0, 1, 0), bone='reed', bevel=.25)
    plate('FrontSight', smoothloop([(TRAVEL - 19, 11), (TRAVEL - 4, 11), (TRAVEL - 4.6, 19), (TRAVEL - 6, 20.4), (TRAVEL - 9, 19.4)], 5), 2.5, 'Steel', bone='sight_front', bevel=.4); lathe('SightBead', [(-1.2, 1.1), (.1, 1.1), (.4, 0)], 'Brass', at=(TRAVEL - 5.2, 0, 17.6), axis=(-1, 0, .1), n=20, bone='sight_front')


def barrel():
    lathe('BoreLiner', [(0, 0), (0, BORE - .04), (TRAVEL - 1, BORE - .04)], 'Bore', n=40, cap=False); st = G['barrel']; mat = G.get('barrel_mat', 'Chrome')
    if st in ('octagon', 'finned'):
        octo = lambda d, t: (cos(pi / 8) / cos(((t + pi / 8) % (pi / 4)) - pi / 8)) if 19 < d < 124 and st == 'octagon' else 1
        o = [(0, 7.9), (17, 7.9), (17.6, 11.2), (19, 11.4), (19.01, 11.6), (123.9, 9.8), (125.6, 9.2), (TRAVEL, 7.6), (TRAVEL - 1.5, BORE), (0, BORE)]
        if st == 'finned': o = [(0, 7.9), (17, 7.9), (17.6, 11.4)] + [q for k in range(13) for x in (20 + k * 4.2,) for q in ((x, 9.2), (x + .1, 12.6 - .13 * k), (x + 1.7, 12.6 - .13 * k), (x + 1.8, 9.2))] + [(78, 9.4), (112, 8.8), (113, 10.6), (TRAVEL - 1, 11.2), (TRAVEL, 10.4), (TRAVEL, 7.8), (TRAVEL - 1.5, BORE), (0, BORE)]
        lathe('Barrel', o, mat, n=96, flute=octo, cap=False, smooth=24)
        if st == 'finned' and G.get('sculpt'): return rib()
        if G.get('root'): lathe('BarrelRoot', [(19.2, 10), (19.2, 12.5), (21.4, 12.5), (21.6, 12.0), (23.4, 12.0), (23.6, 11.6), (25.4, 11.5), (25.6, 10)], 'Brass', n=96, cap=False, smooth=30)
        if G.get('brake') == 2:                                  # the small collar: three Deco steps, four steam slots
            m = lathe('MuzzleRing', [(113.6, 9), (113.6, 10.7), (115.2, 10.7), (115.4, 11.1), (116.8, 11.1), (117, 11.5), (TRAVEL - .8, 11.5), (TRAVEL, 10.8), (TRAVEL, 7.9), (TRAVEL - 2, 7.6), (113.6, 7.6)], 'Brass', n=96, cap=False, smooth=30)
            cut(m, [plate('Cutter', smoothloop([(119, -.8), (123.4, -.8), (124.2, 0), (123.4, .8), (119, .8), (118.2, 0)], 3), 8, 'Ink', at=(0, 10.6 * sin(t), 10.6 * cos(t)), u=(1, 0, 0), v=(0, cos(t), -sin(t))) for t in (radians(k) for k in (-105, -75, 75, 105))], .15)
        elif G.get('brake'):                                       # steam leaves sideways through a brass collar and holds the muzzle down
            m = lathe('MuzzleRing', [(106.5, 9.6), (106.5, 11.6), (107.3, 12.3), (109.4, 12.3), (110, 11.7), (111, 11.7), (112, 12.5), (124.5, 12.9), (TRAVEL - .6, 12.3), (TRAVEL, 11.4), (TRAVEL, 7.9), (TRAVEL - 2, 7.6), (106.5, 7.6)], 'Brass', n=96, cap=False, smooth=35)
            cut(m, [plate('Cutter', smoothloop([(114.4, -1), (121.6, -1), (122.6, 0), (121.6, 1), (114.4, 1), (113.4, 0)], 3), 8, 'Ink', at=(0, 11.6 * sin(t), 11.6 * cos(t)), u=(1, 0, 0), v=(0, cos(t), -sin(t))) for t in (radians(k) for k in (-118, -90, -62, 62, 90, 118))], .2)
        if G.get('under') == 'rod':                              # open rod: a short lug on the frame, and the knurled tip in plain sight
            body_loft('Shroud', [(13, -6, -20.4, 7.4, 3.0), (20, -6, -20.2, 7.0, 2.8), (26.5, -6, -19.4, 6.0, 2.5)], mat); return rib()
        if G.get('under') == 'keel':                             # closed: one slim keel from the frame to a point under the barrel
            body_loft('Shroud', [(13, -6, -20.6, 7.6, 2.8), (38, -6, -19.9, 6.4, 2.5), (60, -6, -17.0, 5.0, 2.3), (84, -6, -13.4, 3.4, 2.1), (108, -6, -10.2, 1.6, 2)], mat); return rib()
        s = body_loft('Shroud', [(13, -6, -20.6, 7.8, 3.0), (30, -6, -20.2, 7.0, 3), (41, -6, -19.2, 6.2, 2.6), (54, -6, -14.6, 4.8, 2.3), (70, -6, -11.0, 3.2, 2), (84, -6, -9.0, 1.2, 2)] if G.get('sculpt') else [(9, -7, -20.6, 7.6, 3.2), (30, -7, -20.4, 7.0, 3), (40, -7, -19.6, 6.2, 2.6), (50, -7, -14, 4.2, 2.2), (56, -7, -9.4, 1.6, 2)], mat if st == 'octagon' else 'FrameBrass'); cut(s, [box(4, 38.5, -3.1, 20, -18.9, -12.1)], .35)
    if st in ('jacket', 'slab'):
        tall = G.get('tall', 21.5); m = G.get('jacket_mat', 'Copper'); q = 2.35 if st == 'jacket' else 4.5; w = 10.4 if st == 'jacket' else 9.6
        prof = [(11.6, 12.4, -tall, w - 1, q), (18, 13.0, -tall - .6, w, q), (50, 12.8, -tall + .8, w + .3, q), (85, 12.2, -tall * .78, w, q), (104, 11.6, -tall * .60, w - .4, q), (112, 11.2, -tall * .54, w - .8, q)]
        s = body_loft('Jacket', prof, m); cut(s, [box(4, 38.5, -3.1, 20, -18.9, -12.1), rod((0, 0, 0), (1, 0, 0), 8.6, 105, 125)], .4)
        lathe('Barrel', [(90, 8.5), (118, 8.5), (118.4, 10.4), (TRAVEL - 1.2, 10.9), (TRAVEL, 10.2), (TRAVEL, 7.8), (TRAVEL - 1.5, BORE), (90, BORE)], mat, n=80, cap=False, smooth=30)
        for i, (x, z, y) in enumerate(((14.5, tall + .5, w - .3), (109, tall * .56, w - .55))): loft(f'Band{i}', [((x + d, 0, (12.6 - z) / 2), (0, 1, 0), y + e, (0, 0, 1), (12.6 + z) / 2 + e, q) for d, e in ((-3, -.6), (-3, .8), (-2.4, 1.3), (2.4, 1.3), (3, .8), (3, -.6))], 'Brass', n=64, smooth=35)
        if st == 'jacket': rivets('Seam', [((x, y * 9.9, -5 + 0 * x), (0, y, 0)) for x in np.arange(46, 104, 6.2) for y in (1, -1)], 1.15, 'Brass')
        else:
            for k in range(4):                                # stepped set-backs, a pumping station lying down
                for y in (1, -1): plate(f'Step{k}{y}', [(46 + 3 * k, -14 + 5.2 * k), (100 - 6 * k * 0 - 2 * k, -7 + 3.6 * k), (100 - 2 * k, -5.6 + 3.6 * k), (46 + 3 * k, -12.4 + 5.2 * k)], 1.2, 'Brass', at=(0, y * (w + .15), 0), bevel=.2)
    rib(14.4 if st in ('jacket', 'slab') else 13.4)


def dome():
    """The steam chest: a round copper pressure dome set in the frame behind the cylinder."""
    r = G['dome']; lathe('Dome', [(BACK - 4, 23)] + smoothline([(BACK - 5, 24.2 * r), (BACK - 9, 24.4 * r), (BACK - 15, 22.0 * r), (BACK - 21, 16.4 * r), (BACK - 24.5, 8), (BACK - 25.2, 2)], 6) + [(BACK - 25.2, 0)], 'Copper', at=(0, 0, AX), n=96, smooth=60); o = bpy.data.objects['Dome']; cut(o, [box(-95, -56.4, -4.1, 4.1, -60, 40), box(-90, -30, -40, 40, 9.6, 40), box(-90, -30, -40, 40, -80, -44)], .3)
    lathe('DomeRing', [(BACK - 7.4, 24.0 * r), (BACK - 7.4, 25.3 * r), (BACK - 4.0, 25.3 * r), (BACK - 4.0, 23)], 'Brass', at=(0, 0, AX), n=96, cap=False, smooth=35); cut(bpy.data.objects['DomeRing'], [box(-95, -30, -8.4, 8.4, -60, 40)])
    rivets('DomeRivet', [((BACK - 9.4, -24.2 * r * sin(t), AX + 24.2 * r * cos(t)), (-.25, -sin(t), cos(t))) for t in (tau * k / 22 for k in range(22)) if abs(24.2 * sin(t)) > 9.5], 1.05, 'Brass')


def drum():
    """The cylinder is the boiler: a banded drum with a gauge glass over each charge. A spent chamber's glass is empty."""
    o = bpy.data.objects['Cylinder']; o.data.materials.clear(); o.data.materials.append(bpy.data.materials[G.get('drum_mat', 'Copper')])
    for i, x in enumerate((BACK + 5.4, -4.6)): lathe(f'DrumBand{i}', [(-2.4, CR - .8), (-2.4, CR + .25), (-1.9, CR + .7), (1.9, CR + .7), (2.4, CR + .25), (2.4, CR - .8)], 'Brass', at=(x, 0, AX), n=112, cap=False, bone='cylinder')
    holes = []
    for i in range(SHOTS):
        t = tau * i / SHOTS; out = Vector((0, -sin(t), cos(t))); side = Vector((0, cos(t), sin(t))); c = Vector((0, 0, AX))
        slot = lambda a, b, h: smoothloop([(BACK + 12 + a, -h), (-10.4 - a, -h), (-8.8 - a, 0), (-10.4 - a, h), (BACK + 12 + a, h), (BACK + 10.4 + a, 0)], 4)
        holes.append(plate('Cutter', slot(0, 0, 2.5), 4.2, 'Ink', at=c + out * CR, v=side))
        if G.get('water'):                                       # a sight glass: brass bezel, still water, and the steam space above it
            z = plate(f'Bezel{i}', slot(-1.1, 0, 3.7), 1.5, 'Brass', at=c + out * (CR - .1), v=side, bone='cylinder', bevel=.3); cut(z, [plate('Cutter', slot(.1, 0, 2.3), 6, 'Ink', at=c + out * CR, v=side)])
            plate(f'Back{i}', slot(.2, 0, 2.3), .5, 'Porcelain', at=c + out * (CR - 2.0), v=side, bone='cylinder'); plate(f'Charge{i}', [(BACK + 11.2, -2.1), (-15.5, -2.1), (-15.1, 0), (-15.5, 2.1), (BACK + 11.2, 2.1)], 1.0, 'Water', at=c + out * (CR - 1.4), v=side, bone=f'rivet_{i}', bevel=.2)
            plate(f'Pane{i}', slot(.2, 0, 2.3), .5, 'Glass', at=c + out * (CR - .35), v=side, bone='cylinder', bevel=.15); continue
        plate(f'Charge{i}', slot(.7, 0, 1.75), 1.6, 'Brine', at=c + out * (CR - 1.7), v=side, bone=f'rivet_{i}', bevel=.4); plate(f'Pane{i}', slot(.2, 0, 2.3), .7, 'Glass', at=c + out * (CR - .45), v=side, bone='cylinder', bevel=.2)
    cut(o, holes, .3)


def swap(n, m):
    if n in bpy.data.objects: o = bpy.data.objects[n]; o.data.materials.clear(); o.data.materials.append(bpy.data.materials[m])


def plumes(mat='Brass'):
    # Deco inlay: steam rising from the trigger pin, in stepped curls. Wire hammered into the frame, a third of it proud.
    for y in (1, -1):
        for k in range(6):
            a = radians(100 + 13.5 * k); L = (23.5, 27, 29, 28, 24.5, 19)[k]; c = Vector((-51, y * W2, -47.5)); u, n = Vector((cos(a), 0, sin(a))), Vector((-sin(a), 0, cos(a)))
            pts = [c + u * r + n * b for r, b in ((6 + k % 2 * 2, 0), (L * .5, .5), (L * .8, .4), (L, -1.0), (L + 1.6, -3.0), (L + .4, -4.6), (L - 1.6, -4.0))]
            tube(f'Plume{y}{k}', smoothline(pts, 5), [.42] * 30 + [.42], mat, n=8) if False else tube(f'Plume{y}{k}', smoothline(pts, 5), .42, mat, n=8)
        for r in (3.6, 5.0): tube(f'PlumeRing{y}{r}', [Vector((-47 + r * cos(tau * i / 40), y * W2, -45 + r * sin(tau * i / 40))) for i in range(40)], .38, mat, n=8, closed=True)
        for j in range(3): tube(f'Line{y}{j}', [(-44 + 3 * j, y * W2, -43.6 - 1.7 * j), (2 - 5 * j, y * W2, -43.6 - 1.7 * j)], .32, mat, n=8)


W2 = 9.35
FRONT = [(11.2, 14), (11.2, -20), (10.4, -29), (7.4, -38.5), (1, -46), (-8, -51.5), (-40, -52)]      # the frame's leading edge
def frame2():
    out = [(19, 12.2), (19, -7)] + smoothline([(19, -7), (14, -10.5), (11.2, -20), (10.4, -29), (7.4, -38.5), (1, -46), (-9, -50.6)], 6)[1:] + smoothline([(-9, -50.6), (-30, -51.2), (-46, -51.6), (-58, -53.5), (-65, -56), (-71, -56), (-76, -46), (-79.5, -34), (-83, -24), (-82.4, -17.5), (-77, -11.5), (-69, -6.5), (-62.5, .5), (-58.5, 8.6), (-54, 13.0), (-45, 14.4), (-20, 13.9), (0, 13.2), (12, 13.2)], 6)
    out = [p for i, p in enumerate(out) if (Vector(p) - Vector(out[i - 1])).length > .3]
    f = plate('Frame', out, 2 * W2, 'FrameBrass', bevel=3.0, seg=5, smooth=45); cut(f, [box(BACK - .7, .55, -20, 20, -40.4, 9.0), box(.5, 14, -2.9, 20, -60, -9.6), rod((0, 0, AX), (1, 0, 0), 3.0, 0, 14), box(-90, -56.4, -3.9, 3.9, -42, 30), box(-60, -36.5, -3.5, 3.5, -60, -40.9), rod((0, 0, 0), (1, 0, 0), 8.0, -.2, 30)], .5)
    s = lathe('Shield', [(BACK - .7, 23.0), (BACK - 1.4, 23.9), (BACK - 5.0, 23.9)] + smoothline([(BACK - 6.0, 23.2), (BACK - 11, 20.4), (BACK - 16, 14.6), (BACK - 19, 8)], 5) + [(BACK - 19, 0), (BACK - .7, 0)], 'FrameBrass', at=(0, 0, AX), n=96, smooth=50); cut(s, [box(-90, -56.4, -3.9, 3.9, -45, 30), box(-80, -30, -40, 40, 9.0, 30), rod((0, 0, 0), (1, 0, 0), 4.6, BACK - 3, BACK + 3)], .35)
    lathe('PortRing', [(BACK - 2.4, 4.6), (BACK - .75, 4.6), (BACK - .75, 3.2), (BACK - 2.4, 3.2)], 'Polished', n=40, cap=False); lathe('PortHole', [(BACK - 2.2, 3.3), (BACK - 2.2, 0)], 'Bore', n=32, cap=False)
    g = smoothline([(-2, -47.5), (-7, -52), (-11.5, -60), (-17, -69), (-27, -75.4), (-40, -76.8), (-53, -73.0), (-61.5, -65), (-67, -53)], 7); P = [Vector((x, 0, z)) for x, z in g]; secs = []
    for i, p in enumerate(P): t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); k = sin(pi * i / (len(P) - 1)) ** .6; secs.append((p, Vector((t.z, 0, -t.x)), 3.0 - .9 * k, (0, 1, 0), 7.4 - 2.2 * k, 2.8))
    loft('Guard', secs, 'FrameBrass', n=28, smooth=50)
    plate('RearSight', [(-5.2, 0), (5.2, 0), (4.8, 3.2), (1.2, 3.2), (1.2, 1.3), (-1.2, 1.3), (-1.2, 3.2), (-4.8, 3.2)], 9, 'Blackened', at=(-49.5, 0, 13.6), u=(0, 1, 0), bevel=.3, bone='sight_rear')
    sunburst() if G.get('burst') else plumes()
    if G.get('strap'):                                           # the top strap: bevelled to a ridge, with three brass lines let in
        cut(f, [plate('Cutter', [(q * 5.6, 17), (q * 12, 17), (q * 12, 8.2)][::q], 90, 'Ink', at=(-12, 0, 0), u=(0, 1, 0)) for q in (1, -1)], .4)
        top = lambda x: float(np.interp(x, [-45, -20, 0, 12], [14.4, 13.9, 13.2, 13.2]))
        for y, a, b in ((4.2, -40, 10), (-4.2, -40, 10)) if G.get('spine') else ((0, -43, 13), (1.7, -40, 8), (-1.7, -40, 8), (3.4, -37, 3), (-3.4, -37, 3)): tube(f'StrapLine{y}', [(x, y, top(x)) for x in np.linspace(a, b, 24)], .34, 'Brass', n=8)


def crane2():
    bpy.data.objects.remove(bpy.data.objects['Crane']); bpy.data.objects.remove(bpy.data.objects['CraneScrew']); bpy.data.objects.remove(bpy.data.objects['CraneScrewSlot'])
    y = plate('Crane', smoothloop([(-2.6, -60), (W2, -60), (W2, -40), (W2 - .2, -28), (8.0, -15), (5.0, -10.4), (0, -9.9), (-2.7, -11.5), (-2.7, -30)], 6), 30, 'FrameBrass', at=(10, 0, 0), u=(0, 1, 0), bone='crane')
    prof = [(.9, -9.6), (13.2, -10.8)] + smoothline([(13.2, -10.8), (11.2, -20), (10.4, -29), (7.4, -38.5), (1.2, -45.8)], 6)[1:] + [(.9, -46)]; cut(y, [plate('Cutter', prof, 60, 'Ink')], 0, mode='INTERSECT'); cut(y, [rod((0, 0, AX), (1, 0, 0), 2.6, -2, 16)], .7, 3)


def frame():
    if G.get('sculpt'): return frame2()
    M.frame(); s = G.get('frame_mat')
    if s:
        for n in ('Frame', 'Shield', 'Guard'): o = bpy.data.objects[n]; o.data.materials.clear(); o.data.materials.append(bpy.data.materials[s])


def finishes():
    M.finishes(); m = surfaces.metal
    material('Nickel', m((.60, .575, .53), (.40, .37, .33), (.90, .88, .83), (.16, .36), .6))
    def flat(col, rough): return lambda nt, b: (b.inputs['Base Color'].__setattr__('default_value', (*col, 1)), b.inputs['Roughness'].__setattr__('default_value', rough))
    material('Water', flat((.055, .115, .105), .08)); material('Porcelain', flat((.62, .60, .53), .35))
    material('Iron', m((.090, .086, .080), (.030, .027, .025), (.46, .43, .38), (.34, .62), 2.0)); material('OldBrass', m((.34, .215, .075), (.085, .050, .024), (.84, .62, .30), (.28, .55), 1.4)); material('Gunblue', m((.060, .072, .095), (.020, .022, .030), (.50, .50, .50), (.18, .40)))
    def old(nt, b):
        M.boneskin(nt, b); src = b.inputs['Base Color'].links[0].from_socket; h = surfaces.ramp(nt, surfaces.noise(nt, 24, 4), [(.35, (.62, .43, .23)), (.65, (.95, .84, .66))]); q = surfaces.mix(nt, 1.0, (1, 1, 1), h, 'MULTIPLY'); nt.links.new(src, q.inputs[6]); nt.links.new(q.outputs[2], b.inputs['Base Color'])
    material('OldBone', old); material('Ebony', lambda nt, b: surfaces.walnut(nt, b))


def model():
    M.DIAL = Vector((-59.5, 15.2, 5.5)) if G.get('high') else Vector((-60.5, 15.6, -5.5)) if G.get('sculpt') else Vector((-60.0, 13.4, -7.0))
    frame(); grip(); barrel(); M.gauge(); M.cylinder(); M.lockwork()
    if G.get('sculpt'):
        crane2()
        for n in ('Frame', 'Shield', 'Guard', 'Crane', 'StrapFront', 'StrapBack'):
            if G.get('quiet') or not (n == 'StrapBack' and 'grip' in G['steam']): swap(n, G['frame_mat'])
        for q in (1, -1):
            for n in (f'TriggerPin{q}', f'TriggerPin{q}Slot'): bpy.data.objects[n].location.y += q * (W2 - 8.5) * MM
    if 'drum' in G['steam']: drum()
    if G.get('dome'): dome()
    if G.get('ring'): ringspur()
    if G.get('longrod'):
        bpy.data.objects.remove(bpy.data.objects['EjectorRod']); lathe('EjectorRod', [(BACK, 2.0), (45, 2.0), (45.2, 3.0), (46.4, 3.5), (52.4, 3.5), (53.2, 2.9), (54.6, 1.6), (54.8, 0)], 'Steel', at=(0, 0, AX), n=28, flute=lambda d, t: 1 + (.05 * cos(20 * t) if 46.6 < d < 52.2 else 0), bone='star')
    for n in ('SidePlateL', 'SidePlateR', 'PlateScrewL', 'PlateScrewL2'):
        if G.get('clean') and n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])


ROUNDS = {1: {
    'A_jacket': dict(steam='jacket', barrel='jacket', grip='bird', frame_mat='OldBrass'),
    'B_flask': dict(steam='grip', barrel='octagon', grip='plow', frame_mat='OldBrass', butt=.80),
    'C_drum': dict(steam='drum', barrel='octagon', grip='bird', frame_mat='Iron', barrel_mat='Gunblue'),
    'D_dome': dict(steam='dome', barrel='finned', grip='saw', frame_mat='Iron', dome=1.02),
    'E_station': dict(steam='jacket', barrel='slab', grip='plow', jacket_mat='Chrome', frame_mat='FrameBrass', tall=20),
}, 2: {
    'C_drum': dict(steam='drum', barrel='octagon', grip='bird', frame_mat='Iron', barrel_mat='Gunblue'),
    'F_sculpted': dict(steam='drum', barrel='octagon', grip='bird', frame_mat='Iron', barrel_mat='Chrome', sculpt=1),
    'G_flask': dict(steam='drum grip', barrel='octagon', grip='plow', frame_mat='OldBrass', barrel_mat='Chrome', sculpt=1, butt=.80),
    'H_dome': dict(steam='drum', barrel='octagon', grip='saw', frame_mat='Iron', barrel_mat='Chrome', dome=1.0, sculpt=1),
    'I_jacket': dict(steam='drum', barrel='jacket', jacket_mat='Iron', tall=20.5, grip='bird', frame_mat='OldBrass', barrel_mat='Chrome', sculpt=1),
}, 3: {
    'J_iron_dome': dict(steam='drum', barrel='octagon', grip='bird', frame_mat='Iron', barrel_mat='Chrome', dome=1.0, sculpt=1, brake=1, grip_mat='OldBone'),
    'K_water_line': dict(steam='drum grip', barrel='octagon', grip='plow', frame_mat='Iron', barrel_mat='Chrome', dome=1.0, sculpt=1, butt=.80, brake=1, grip_mat='OldBone'),
    'L_brass_dome': dict(steam='drum grip', barrel='octagon', grip='plow', frame_mat='OldBrass', barrel_mat='Gunblue', dome=1.0, sculpt=1, butt=.80, brake=1, grip_mat='OldBone'),
    'M_blued': dict(steam='drum grip', barrel='octagon', grip='bird', frame_mat='Gunblue', barrel_mat='Chrome', dome=1.0, sculpt=1, butt=.80, grip_mat='OldBone'),
}, 4: {
    'N_stepped': dict(steam='drum grip', barrel='octagon', frame_mat='Iron', barrel_mat='Chrome', dome=1.0, sculpt=1, grip_mat='OldBone', strap=1, quiet=1, grip='plow', butt=.80, brake=2, root=1),
    'O_bird': dict(steam='drum grip', barrel='octagon', frame_mat='Iron', barrel_mat='Chrome', dome=1.0, sculpt=1, grip_mat='OldBone', strap=1, quiet=1, grip='bird', butt=.80, brake=2, root=1),
    'P_saw': dict(steam='drum grip', barrel='octagon', frame_mat='Iron', barrel_mat='Chrome', dome=1.0, sculpt=1, grip_mat='OldBone', strap=1, quiet=1, grip='saw', butt=.84, brake=2, root=1),
    'Q_plain': dict(steam='drum grip', barrel='octagon', frame_mat='Iron', barrel_mat='Chrome', dome=1.0, sculpt=1, grip_mat='OldBone', strap=1, quiet=1, grip='plow', butt=.80, root=1),
}, 5: {
    'R_nickel': dict(steam='drum grip', barrel='octagon', grip='plow', butt=.80, brake=2, root=1, barrel_mat='Nickel', sculpt=1, grip_mat='OldBone', strap=1, quiet=1, fin=1, burst=1, water=1, ring=1, frame_mat='Nickel', dome=1.1, under='rod'),
    'S_iron': dict(steam='drum grip', barrel='octagon', grip='plow', butt=.80, brake=2, root=1, barrel_mat='Nickel', sculpt=1, grip_mat='OldBone', strap=1, quiet=1, fin=1, burst=1, water=1, ring=1, frame_mat='Iron', dome=1.1, under='keel'),
    'T_brass': dict(steam='drum grip', barrel='octagon', grip='plow', butt=.80, brake=2, root=1, barrel_mat='Nickel', sculpt=1, grip_mat='OldBone', strap=1, quiet=1, fin=1, burst=1, water=1, ring=1, frame_mat='OldBrass', dome=1.1, under='rod'),
    'U_drum': dict(steam='drum grip', barrel='octagon', grip='plow', butt=.80, brake=2, root=1, barrel_mat='Nickel', sculpt=1, grip_mat='OldBone', strap=1, quiet=1, fin=1, burst=1, water=1, ring=1, frame_mat='Nickel', dome=1.1, under='keel', drum_mat='Nickel'),
}, 6: {
    'V_palm': dict(steam='drum grip', barrel='octagon', brake=2, root=1, barrel_mat='Nickel', sculpt=1, grip_mat='OldBone', strap=1, quiet=1, fin=1, burst=1, water=1, ring=1, dome=1.1, under='rod', longrod=1, spine=1, lanyard=1, frame_mat='Nickel', grip='palm', butt=.90),
    'W_high': dict(steam='drum grip', barrel='octagon', brake=2, root=1, barrel_mat='Nickel', sculpt=1, grip_mat='OldBone', strap=1, quiet=1, fin=1, burst=1, water=1, ring=1, dome=1.1, under='rod', longrod=1, spine=1, lanyard=1, frame_mat='Nickel', grip='palm', butt=.90, high=1),
    'X_brass': dict(steam='drum grip', barrel='octagon', brake=2, root=1, barrel_mat='Nickel', sculpt=1, grip_mat='OldBone', strap=1, quiet=1, fin=1, burst=1, water=1, ring=1, dome=1.1, under='rod', longrod=1, spine=1, lanyard=1, frame_mat='OldBrass', grip='palm', butt=.90, high=1),
    'Y_plow': dict(steam='drum grip', barrel='octagon', brake=2, root=1, barrel_mat='Nickel', sculpt=1, grip_mat='OldBone', strap=1, quiet=1, fin=1, burst=1, water=1, ring=1, dome=1.1, under='rod', longrod=1, spine=1, lanyard=1, frame_mat='Nickel', grip='plow', butt=.88, high=1),
}}
VIEWS = {'side': ((-.004, 1.0, -.045), (-.004, 0, -.045), 118), 'three': ((.30, .60, .13), (-.004, 0, -.042), 80), 'eye': ((-.34, .11, .13), (.01, 0, -.030), 62)}

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--round', type=int, default=1); p.add_argument('--only', default=''); p.add_argument('--samples', type=int, default=12); p.add_argument('--scale', type=float, default=.5); a = p.parse_args(); os.makedirs(a.out, exist_ok=True)
    for name, g in ROUNDS[a.round].items():
        if a.only and name[0] not in a.only.split(','): continue
        G.clear(); G.update(g); was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), finishes()); parts, _ = T.build(model); T.studio(a.samples, (int(1800 * a.scale), int(1200 * a.scale)))
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, name + '.blend'))
        for v, (e, t, l) in VIEWS.items(): T.shoot(os.path.join(a.out, f'{name}_{v}.png'), e, t, lens=l)
        print('done', name, len(parts), flush=True)

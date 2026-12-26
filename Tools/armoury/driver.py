"""The Driver, Oakum's revolver: seven chambers stand as spokes in an upright wheel, and the steam left in the barrel turns it.
Working parts sit on named bones and move by driver_steam.py. Millimetres. Origin on the bore axis, X down the barrel, Y to the
shooter's left, Z up. A positive turn carries the fired spoke up from the barrel to the loading mouth.

    python Tools/armoury/driver.py --out DIR [--shots ready,fire,turn,load,back,eye,aim,side,right] [--samples 16] [--scale .5] [--grey] [--check turn|return|trigger|load]
"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import pi, sin, cos, tau, radians, sqrt
from mathutils import Vector, Matrix
import driver_finish as F, starling as T, surfaces, sevenpenny_climb as K, sevenpenny_bold as B, driver_steam as D, sevenpenny as M
from sevenpenny_bold import *

HUB, R, STEP = V((-23, 0, 0)), 33, tau / 7
C = (HUB.x, 0)
ROCK, ARM, ROD, HEAD = radians(D.START), D.CRANK, 42.0, 4.5      # rocker at rest, its length, the rod's length, height of the crosshead
MOUTH = 360 / 7                                                 # degrees above the barrel where a charge goes in
PIVOT, NUT = V((-49, 0, -46)), V((20.5, 0, 10.2))
DIAL, FACE = V((-85.0, 0, 24)), V((-.94, 0, .34))
PAWL, TIP = HUB + V((cos(.907), 0, sin(.907))) * 11.3, HUB + V((cos(1.27), 0, sin(1.27))) * 7.9
G = dict(grey=False)
e_ = lambda t: V((cos(t), 0, sin(t)))


def of(bone, before):
    for o in bpy.data.objects:
        if o.name not in before: o['bone'] = bone


def made(): return {o.name for o in bpy.data.objects}


def pin(a): return HUB + e_(ROCK + a) * ARM
def crosshead(a): p = pin(a); return V((p.x - sqrt(ROD ** 2 - (p.z - HEAD) ** 2), 0, HEAD))


def wheel():
    c = HUB; was = made()
    for i in range(7):
        a = STEP * i; d = e_(a); m = V((-sin(a), 0, cos(a)))
        lathe(f'Spoke{i}', [(5, 4.6), (8, 5.6), (9.5, 7.2), (11, 7.4), (12, 6.8), (26, 6.8), (26.6, 7.6), (28.4, 7.6), (29, 6.0)], 'HotCopper', at=c, axis=d, n=40, smooth=35)
        lathe(f'Mouth{i}', [(R + 1.2, 5.7), (R - 12, 5.7), (R - 12, 0)], 'Bore', at=c, axis=d, n=32, cap=False)
        lathe(f'Collar{i}', [(28, 6), (28, 8.2), (R + 1.4, 8.2), (R + 1.4, 5.7), (28, 5.7)], 'Brass', at=c, axis=d, n=40, cap=False, smooth=30)
        lathe(f'Rivet{i}', [(R - 12, 0), (R - 12, 5.5), (R - 3, 5.5), (R - 1.4, 4.4), (R - .4, 2.4), (R, 0)], 'Copper', at=c, axis=d, n=28)
        slot = lambda h, q: smoothloop([(14 - q, -h), (23.4 + q, -h), (24.8 + q, 0), (23.4 + q, h), (14 - q, h), (12.6 - q, 0)], 4)
        for y in (1, -1):
            f = V((0, y, 0)); plate(f'Bezel{i}{y}', slot(3.4, .8), 2.0, 'Brass', at=c + f * 6.5, u=d, v=m, bevel=.3); cut(bpy.data.objects[f'Bezel{i}{y}'], [plate('Cutter', slot(2.3, 0), 4, 'Ink', at=c + f * 7.5, u=d, v=m)]); plate(f'Face{i}{y}', slot(2.4, .05), .3, 'Well', at=c + f * 6.85, u=d, v=m); plate(f'Glass{i}{y}', slot(2.4, .05), .3, 'Glass', at=c + f * 7.3, u=d, v=m)
            plate(f'Water{i}{y}', smoothloop([(14, -2.2), (20.4, -2.2), (20.4, 2.2), (14, 2.2), (12.9, 0)], 3), .3, 'Water', at=c + f * 7.03, u=d, v=m)
    for y in (1, -1): ring(f'Rim{y}', R - 3.0, 1.5, 'Nickel', c + V((0, y * 8.0, 0)), sq=1.2, seg=120)
    lathe('HubL', [(0, 8.6), (7.6, 8.6), (8.0, 8.0), (8.0, 0)], 'Nickel', at=c, axis=(0, 1, 0), n=64, smooth=35); lathe('HubR', [(0, 8.6), (7.6, 8.6), (8.6, 7.6), (9, 5.6), (10.4, 5.2), (11, 4.4), (11, 0)], 'Brass', at=c, axis=(0, -1, 0), n=64, smooth=35)
    teeth = []                                                   # one tooth to a spoke, steep on its lower side: the pawl can only push the wheel upward
    for i in range(7): a = STEP * (i + .5); teeth += [tuple(r * x for x in (cos(a - f), sin(a - f))) for f, r in ((.80, 9.5), (.58, 8.4), (.32, 7.2), (.06, 6.6), (0, 9.8))]
    plate('Ratchet', teeth, 2.0, 'Polished', at=c + V((0, 9.2, 0)), bevel=.2)
    of('wheel', was)


def drive():
    """Cylinder, crosshead, rod, rocker, pawl: the barrel's leftover steam turns the wheel."""
    lathe('Cylinder', [(-91.4, 0), (-91.4, 6.6), (-91.0, 7.6), (-88.6, 7.6), (-88.2, 6.6), (-81.6, 6.6), (-81, 7.4), (-78.4, 7.4), (-77.8, 6.8), (-77.8, 2.0)], 'Brass', at=(0, 11.4, HEAD), n=56, smooth=32)
    for k in range(4): t = pi / 4 + k * pi / 2; flush(f'CapScrew{k}', (-91.3, 11.4 + 4.9 * cos(t), HEAD + 4.9 * sin(t)), (-1, 0, 0), 1.0, turn=.4 + k)
    lathe('Exhaust', [(0, 2.8), (3.6, 2.4), (4.4, 3.2), (5.2, 3.3), (5.2, 2.2), (3, 1.8)], 'Copper', at=(-84.5, 14, HEAD + 5.6), axis=(-.4, .4, 1), n=32, cap=False)
    for z in (HEAD + 5.7, HEAD - 5.7): plate(f'Slide{z}', [(-79, z - 1.1), (-50.6, z - 1.1), (-50.6, z + 1.1), (-79, z + 1.1)], 2.8, 'Nickel', at=(0, 11.4, 0), bevel=.4)
    plate('SlideFoot', [(-53.0, HEAD - 7), (-50.4, HEAD - 7), (-50.4, HEAD + 7), (-53.0, HEAD + 7)], 2.8, 'Brass', at=(0, 11.4, 0), bevel=.4)
    was = made(); h = crosshead(0); plate('Crosshead', [(h.x - 4.6, HEAD - 4.3), (h.x + 4.6, HEAD - 4.3), (h.x + 4.6, HEAD + 4.3), (h.x - 4.6, HEAD + 4.3)], 4.2, 'Brass', at=(0, 11.4, 0), bevel=.6)
    lathe('HeadPin', [(11, 2.3), (18.4, 2.3), (18.6, 0)], 'Polished', at=h, axis=(0, 1, 0), n=28); M.screw('HeadScrew', h + V((0, 18.6, 0)), (0, 1, 0), 3.1, turn=.4); bar('PistonRod', (h.x - 4, 11.4, HEAD), (h.x - 22, 11.4, HEAD), 1.7, 'Polished'); of('piston', was)
    was = made(); cr = ROCK; plate('Rocker', smoothloop([(-5, -4), (4, -4.4), (12, -3.6), (14.6, 0), (12, 3.6), (4, 4.4), (-5, 4), (-6.6, 0)], 5), 2.4, 'Nickel', at=HUB + V((0, 12.4, 0)), u=e_(cr), v=V((-sin(cr), 0, cos(cr))), bevel=.5)
    lathe('RockerBoss', [(10.6, 5.4), (14.4, 5.4), (15.4, 4.4), (15.4, 0)], 'Brass', at=HUB, axis=(0, 1, 0), n=48, smooth=35); lathe('CrankPin', [(12, 2.5), (18.4, 2.5), (18.6, 0)], 'Polished', at=pin(0), axis=(0, 1, 0), n=32); M.screw('CrankScrew', pin(0) + V((0, 18.6, 0)), (0, 1, 0), 3.3, turn=1.1)
    d = TIP - PAWL; L = d.length; d /= L; plate('Pawl', [(-1.7, 0), (-1.1, -1.4), (1, -1.5), (L * .6, -1.1), (L, -.8), (L, .7), (L * .6, 1.0), (1, 1.5), (-1.1, 1.4)], 2.4, 'Steel', at=PAWL + V((0, 9.6, 0)), u=d, v=V((-d.z, 0, d.x)), bevel=.2); lathe('PawlPin', [(8.2, 0), (8.2, 1.2), (11.4, 1.2), (11.4, 0)], 'Brass', at=PAWL, axis=(0, 1, 0), n=20); of('pawl', {o for o in made() if o != 'Pawl'}); of('rocker', was | {'Pawl'})
    was = made(); d = (h - pin(0)).normalized(); n = V((-d.z, 0, d.x)); L = ROD; a = pin(0); plate('Rod', [(0, -2.2), (L * .5, -2.9), (L, -2.0), (L, 2.0), (L * .5, 2.9), (0, 2.2)], 2.4, 'Nickel', at=a + V((0, 16.4, 0)), u=d, v=n, bevel=.4)
    plate('RodFlute', [(6.5, -.9), (L * .5, -1.5), (L - 6.5, -.9), (L - 6.5, .9), (L * .5, 1.5), (6.5, .9)], .5, 'Red', at=a + V((0, 17.6, 0)), u=d, v=n)
    for nm, x in (('A', a), ('B', h)): lathe(f'RodEye{nm}', [(14.9, 2.4), (14.9, 4.5), (18.0, 4.5), (18.0, 2.4)], 'Brass', at=x, axis=(0, 1, 0), n=48, cap=False, bevel=.4)
    of('rod', was)


def flush(name, p, axis, r=2.5, turn=.5):
    """A slotted screw let into its countersink, so that nothing stands proud."""
    a, u, w = M.basis(axis); q = dict(at=p, axis=axis, n=36); lathe(name + 'Sink', [(-.9, r + .5), (.12, r + .5), (.12, r + .1)], 'Blackened', cap=False, **q); lathe(name, [(-1, r), (.1, r), (.34, r - .28), (.38, 0)], 'Polished', smooth=30, **q)
    plate(name + 'Slot', [(-r * .97, -.36), (r * .97, -.36), (r * .97, .36), (-r * .97, .36)], .3, 'Ink', at=V(p) + a * .3, u=u * cos(turn) + w * sin(turn), v=w * cos(turn) - u * sin(turn))


def strap(name, pts, mat, wide=9.6, thin=1.8, root=3.8):
    """A flat strap bent on edge, thicker where it grows out of the frame."""
    P = np.array(smoothline(pts, 9), float); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[-t[:, 1], t[:, 0]]; s = np.linspace(0, 1, len(P)); h = (thin + root * np.maximum(0, 1 - np.minimum(s, 1 - s) / .2) ** 2)[:, None]
    plate(name, [tuple(q) for q in np.r_[P + n * h, (P - n * h)[::-1]]], wide, mat, bevel=.6, seg=3, smooth=45)


def rounded(pts, seg=7):
    """A machined outline: straight runs joined by true arcs. Each point is (x, z, corner radius)."""
    out = []; n = len(pts)
    for i, (x, z, r) in enumerate(pts):
        p = np.array((x, z), float); u = np.array(pts[i - 1][:2]) - p; v = np.array(pts[(i + 1) % n][:2]) - p; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u /= lu; v /= lv; half = np.arccos(np.clip(u @ v, -1, 1)) / 2
        if r <= 0 or half > 1.55: out.append((x, z)); continue
        d = min(r / np.tan(half), .49 * lu, .49 * lv); r = d * np.tan(half); m = u + v; m /= np.linalg.norm(m); c = p + m * r / sin(half); a0, a1 = (np.arctan2(*(q - c)[::-1]) for q in (p + u * d, p + v * d)); k = (a1 - a0 + pi) % tau - pi
        out += [tuple(c + r * np.array((cos(a0 + k * j / seg), sin(a0 + k * j / seg)))) for j in range(seg + 1)]
    return out


# One forging, laid out as a solid-frame service revolver's: flat top strap, sloped front with the loading port square to it, straight belly,
# hump above the hand. Only the window differs: it is round, because a wheel stands in it. Compare with driver_compare.py.
OUTLINE = [(-67, 44, 14), (-7, 44, 5), (27, 16, 24), (36, 13.6, 1), (36, -12, 2), (32, -19.6, 3), (13, -21, 24), (1, -46.5, 12), (-27, -46.5, 30), (-66, -56.5, 2), (-84, -54, 1), (-98, -36, 1), (-92.6, -27, 3), (-88, -15, 9), (-98, -5, 4), (-90, 12, 24), (-82, 34, 16)]
WIDE, TOP = 16.0, 44.0


def frame():
    f = plate('Frame', rounded(OUTLINE), WIDE, 'Iron', bevel=1.5, seg=4, smooth=40); d = e_(radians(MOUTH))
    cut(f, [rod(tuple(HUB), (0, 1, 0), R + 3, -12, 12, 160), rod((0, 0, 0), (1, 0, 0), 9.2, 2, 40), rod(tuple(HUB), d, 6.6, R, R + 20), box(-63, -28, -3.8, 3.8, -72, -40)], .6, 3, 40)
    # Thickest at the wheel. Two more profiles, one seen from above and one from the front, take the forging down to a rounded back and a crowned strap
    back = [(-73 - 25 * sin(q), 4.6 + 3.4 * cos(q)) for q in np.linspace(0, pi / 2, 40)]; crown = [(5.0 + 3.0 * sin(q), 32 + 12.2 * cos(q)) for q in np.linspace(0, pi / 2, 30)]
    cut(f, [plate('Cutter', [(60, 8.0)] + back + [(-99, 0)] + [(x, -y) for x, y in back[::-1]] + [(60, -8.0)], 300, 'Ink', u=(1, 0, 0), v=(0, 1, 0))], 0, mode='INTERSECT')
    cut(f, [plate('Cutter', crown + [(8, -46), (7.2, -70), (-7.2, -70), (-8, -46)] + [(-y, z) for y, z in crown[::-1]], 400, 'Ink', u=(0, 1, 0), v=(0, 0, 1))], .5, 3, 30, mode='INTERSECT')
    iron = f.data.materials[0]; f.data.materials.clear(); f.data.materials.append(iron); f.data.polygons.foreach_set('material_index', [0] * len(f.data.polygons))      # cut faces come out in the cutter's material
    w = f.modifiers.new('Even', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 100; bpy.context.view_layer.objects.active = f; bpy.ops.object.modifier_apply(modifier='Even')      # large faces keep their own normal, so the light runs straight across them
    for y in (1, -1): lathe(f'WindowRim{y}', [(6.5, R + 3), (8.4, R + 3), (8.9, R + 3.5), (8.9, R + 5.6), (8.4, R + 6.2), (6.5, R + 6.2)], 'Iron', at=HUB, axis=(0, y, 0), n=160, cap=False, smooth=35)       # the wheel's window is the thickest part of the forging
    octo = lambda q, t: cos(pi / 8) / cos(((t + pi / 8) % (pi / 4)) - pi / 8) if q > 15 else 1
    lathe('Root', [(13.6, 9.2), (13.6, 10.6), (15, 11.0), (15.01, 12.4), (17.4, 14.2), (31, 14.2), (45.2, 12.3), (46.2, 11.7), (46.2, 9.2)], 'Iron', n=96, cap=False, flute=octo, smooth=24)          # one octagon from the wheel's window to the barrel, whose flats it shares
    lathe('LoadingMouth', [(R + 3.4, 6.2), (R + 3.4, 6.7), (R + 11, 6.7), (R + 11, 9.4), (R + 12.6, 9.4), (R + 13.2, 8.8), (R + 13.2, 8.2), (R + 9.6, 6.2)], 'Brass', at=HUB, axis=d, n=64, cap=False, smooth=35)
    # The barrel screws into the root: octagon, flat rib on top, and the vent's housing below, where a service revolver keeps its ejector rod
    octbarrel(46.6, 139, 11.0, 9.9, 'BarrelSteel'); plate('Rib', [(47, 9), (137, 8.4), (137, 11.6), (135.6, 12.2), (49, 12.8), (47, 12.8)], 6.4, 'BarrelSteel', bevel=.5); lathe('Muzzle', [(131.6, 9), (131.6, 10.6), (132.2, 11.2), (138.4, 11.2), (139.6, 10.2), (139.6, 6.4), (131.6, 6.4)], 'Brass', n=80, cap=False, smooth=30)
    q = dict(at=(0, 0, -14.8), axis=(1, 0, 0), n=48, smooth=35); lathe('Pipe', [(28, 2.8), (82, 2.8)], 'Copper', **q); lathe('PipeUnion', [(29.6, 2.8), (29.6, 4.5), (35, 4.5), (35.6, 3.9), (35.6, 2.8)], 'Brass', bevel=.3, **{**q, 'n': 6, 'smooth': 20})
    lathe('VentHousing', [(79, 2.8), (79, 3.8), (80, 4.7), (94, 4.7), (95.4, 4.2), (96, 3.2), (96, 0)], 'BarrelSteel', **q); plate('VentLug', [(79.6, -15), (95, -15), (99, -8.4), (76, -8.4)], 6.2, 'BarrelSteel', bevel=.6)
    # Sights: both on the top strap, notch at the back, blade at the front
    plate('RearSight', [(-6.4, -1), (6.4, -1), (6.0, 4.6), (5.2, 5.2), (1.3, 5.2), (1.3, 2.4), (-1.3, 2.4), (-1.3, 5.2), (-5.2, 5.2), (-6.0, 4.6)], 5, 'Blackened', at=(-61, 0, TOP), u=(0, 1, 0), bevel=.3)
    plate('FrontSight', [(-19, TOP - .5), (-8, TOP - .5), (-8.6, TOP + 3.6), (-9.6, TOP + 5.0), (-10.8, TOP + 5.0), (-13, TOP + 3.8), (-18, TOP + .6)], 2.4, 'Blackened', bevel=.3); lathe('AimBead', [(-.6, 0), (-.3, .8), (.3, .8)], 'Porcelain', at=(-11.6, 0, TOP + 4.1), axis=(1, 0, 0), n=20)
    # Right side: the lock's side plate, and the cock that carries the wheel's axle, as a watch carries its balance
    plate('SidePlate', rounded([(-64, 31, 3), (-72, 31, 4), (-76, 8, 12), (-76, -14, 12), (-73, -36, 8), (-67, -49, 4), (-56, -46, 3), (-54, -34, 4), (-64, -12, 8), (-64.5, 10, 8)]), .9, 'Iron', at=(0, -8.1, 0), bevel=.35)
    for k, (x, z) in enumerate(((-68.6, 26), (-70.5, -9), (-60, -42))): flush(f'PlateScrew{k}', (x, -8.55, z), (0, -1, 0), 2.4, turn=.5 + 1.1 * k)
    pol = lambda r, t, w=0: tuple(r * np.array((cos(radians(t)), sin(radians(t)))) + w * np.array((-sin(radians(t)), cos(radians(t)))))
    plate('Bridge', rounded([(*pol(43.6, 180, -5.4), 4), (*pol(43.6, 180, 5.4), 4), (*pol(34, 180, 3.6), 12), (*pol(11.5, 238), 13), (*pol(34, 296, -3.6), 12), (*pol(43.6, 296, -5.4), 4), (*pol(43.6, 296, 5.4), 4), (*pol(34, 296, 3.6), 12), (*pol(11, 330), 8), (*pol(11.6, 28), 9), (*pol(11.6, 88), 9), (*pol(11, 146), 8), (*pol(34, 180, -3.6), 12)]), 2.8, 'Nickel', at=HUB + V((0, -13.2, 0)), bevel=.7, seg=3)
    for k, t in enumerate((180, 296)): u = e_(radians(t)); lathe(f'BridgeFoot{k}', [(7, 0), (7, 5.2), (12.4, 4.6), (12.4, 0)], 'Nickel', at=HUB + u * 40.0, axis=(0, -1, 0), n=48); flush(f'BridgeScrew{k}', HUB + u * 40.0 + V((0, -14.6, 0)), (0, -1, 0), 2.5, turn=.3 + k)
    lathe('AxleBoss', [(11.6, 0), (11.6, 7.6), (14.8, 7.6), (15.6, 6.8), (15.6, 4.4), (14.9, 4.0), (14.9, 0)], 'Brass', at=HUB, axis=(0, -1, 0), n=56, smooth=30); flush('AxleScrew', HUB + V((0, -14.95, 0)), (0, -1, 0), 3.4, turn=1.0)
    # Left side: the drive cylinder's saddle. Its steam comes through the forging, from the pipe under the barrel
    plate('Saddle', rounded([(-63, 14, 3), (-82, 14, 4), (-89, 4, 5), (-86, -5.5, 4), (-63, -5.5, 3)]), 3.4, 'Brass', at=(0, 7.3, 0), bevel=.3)
    for k, (x, z) in enumerate(((-66, 11.4), (-80.5, 12.0 + 1.0 * 0), (-66, -3))): flush(f'SaddleScrew{k}', (x, 9.0, z - .4), (0, 1, 0), 1.6, turn=.2 + k)
    was = made(); gauge(DIAL, FACE, .84, 0); of('needle', {o for o in made() if o != 'Needle'}); bar('GaugeStem', tuple(DIAL), tuple(DIAL - FACE.normalized() * 9), 4.6, 'Brass')
    flush('LockPin', (-49, 8.0, -46), (0, 1, 0), 2.6, turn=.9); flush('TangScrew', (-74, 7.95, -13), (0, 1, 0), 2.4, turn=.2)
    strap('Guard', [(-19, -43), (-20.5, -54), (-26, -68.8), (-39, -76.8), (-53, -74), (-61.4, -64.5), (-66, -53)], 'Iron')
    K.GRIPS['palm'] = ([(-61.5, -49), (-69, -62), (-77, -77), (-82.5, -92), (-87, -108)], [(-79, -17), (-93, -28), (-104, -47), (-110.5, -68), (-118, -89), (-128, -108)], [8.2, 9.6, 14.2, 15.6, 14.2, 15.2])          # flush with the frame where they meet, full in the palm
    grip('palm', strap='Iron')
    cut(bpy.data.objects['GripBone'], [rod((-64, 0, -17), (0, 1, 0), 38, -20, 20, 160)], .4, 2, 60)          # the bone meets the frame along one arc, as a Webley's does


def lock():
    """A crossbow's nut in the barrel's root holds the rivet against the steam. The trigger only has to let the nut roll; the bar between them lies inside the frame."""
    was = made(); lathe('Nut', [(-7, 0), (-7, 4.2), (7, 4.2), (7, 0)], 'Polished', at=NUT, axis=(0, 1, 0), n=48, bevel=.5); of('nut', was)
    was = made(); plate('Trigger', smoothloop([(-52, -47), (-45, -46.6), (-42.8, -53), (-44.0, -59), (-41.6, -65), (-37.6, -70.2), (-39.6, -71.4), (-45.2, -67.6), (-48.8, -60.6), (-51.4, -54)], 6), 6.4, 'Steel', bevel=1.4, seg=4, smooth=50); of('trigger', was)


def model(): frame(); wheel(); drive(); lock()


def spare():
    """One charge as the hand holds it: a brass cup of water under a copper rivet."""
    d = e_(radians(MOUTH)); was = made(); lathe('ChargeRivet', [(0, 0), (0, 5.4), (9, 5.4), (10.6, 4.4), (11.6, 2.4), (12, 0)], 'Copper', at=HUB, axis=d, n=40); lathe('ChargeCup', [(-9, 0), (-9, 3.8), (-8, 5.2), (0, 5.4), (2.6, 5.7), (2.6, 5.4)], 'Brass', at=HUB, axis=d, n=40, smooth=40); of('charge', was)


def pose(step=0.0, rock=0.0, pull=0.0, spent=(), charge=None, rivet=None, needle=-115.0, lift=None, kick=(0.0, 0.0), at=0):
    """step: spokes turned, may be a fraction. rock: 0 to 1, the piston's stroke. pull: 0 to 1. charge: mm outside its seat. rivet: mm down the barrel, for
    spoke number at. needle: degrees on the gauge. lift: 1 holds the pawl clear of the ratchet, as it is whenever the piston is home. kick: mm back, degrees up."""
    lift = (1.0 if rock < .02 else 0.0) if lift is None else lift
    def about(p, a): return Matrix.Translation(p * .001) @ Matrix.Rotation(-a, 4, 'Y') @ Matrix.Translation(-p * .001)
    a = rock * STEP; dh = crosshead(a) - crosshead(0); r0, r1 = crosshead(0) - pin(0), crosshead(a) - pin(a); sw = np.arctan2(r1.z, -r1.x) - np.arctan2(r0.z, -r0.x)
    M_ = {'wheel': about(HUB, step * STEP), 'rocker': about(HUB, a), 'pawl': about(HUB, a) @ about(PAWL, -radians(52) * lift), 'needle': Matrix.Translation(DIAL * .001) @ Matrix.Rotation(-radians(needle), 4, FACE.normalized()) @ Matrix.Translation(-DIAL * .001), 'piston': Matrix.Translation(dh * .001), 'rod': Matrix.Translation((pin(a) - pin(0)) * .001) @ about(pin(0), -sw),
          'trigger': about(PIVOT, -radians(15) * pull), 'bar': Matrix.Translation(V((3.2 * pull * .001, 0, 0))), 'nut': about(NUT, radians(24) * pull), 'charge': Matrix.Translation(e_(radians(MOUTH)) * ((charge if charge is not None else 0) + 21) * .001)}
    J = Matrix.Translation(V((-kick[0], 0, 0)) * .001) @ about(V((-100, 0, -90)), radians(kick[1]))
    for o in bpy.data.objects:
        if o.type != 'MESH' or 'bone' not in o: continue
        o.matrix_world = J @ M_.get(o['bone'], Matrix())
        i = int(o.name[5]) if o.name[:5] in ('Rivet', 'Water') and o.name[5:6].isdigit() else None
        o.hide_render = (i in spent) or (o['bone'] == 'charge' and charge is None)
        if o.name == f'Rivet{at}' and rivet is not None: o.hide_render = False; o.matrix_world = J @ Matrix.Translation(V((rivet, 0, 0)) * .001) @ about(HUB, -at * STEP)


def grey():
    b = bpy.data.materials.new('Grey'); b.use_nodes = True; n = b.node_tree.nodes['Principled BSDF']; n.inputs['Base Color'].default_value = (.33, .33, .33, 1); n.inputs['Roughness'].default_value = .6
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.materials and o.data.materials[0].name not in ('Water', 'Bore', 'Glass'): o.data.materials[0] = b


def crossings(only=''):
    """Faces of each moving group that pass through other parts at any point of its motion and do not already touch at rest."""
    from mathutils.bvhtree import BVHTree
    def tree(os_):
        co, tr = [], []
        for o in os_:
            o.data.calc_loop_triangles(); k = len(co); co += [o.matrix_world @ v.co * 1000 for v in o.data.vertices]; tr += [tuple(k + i for i in t.vertices) for t in o.data.loop_triangles]
        lo, hi = [min(c[k] for c in co) for k in range(3)], [max(c[k] for c in co) for k in range(3)]; return BVHTree.FromPolygons(co, tr), lo, hi
    M_ = [o for o in bpy.data.objects if o.type == 'MESH']; by = lambda *b: [o for o in M_ if o['bone'] in b]; still = by('frame', 'grip'); bad = {}
    pairs = [('wheel', ['frame', 'grip', 'rocker', 'pawl', 'rod', 'piston', 'bar']), ('rocker', ['frame', 'piston']), ('pawl', ['frame', 'rod', 'piston']), ('rod', ['frame', 'grip', 'wheel']), ('piston', ['frame', 'grip', 'wheel']), ('trigger', ['frame', 'grip']), ('nut', ['wheel']), ('charge', ['frame', 'rod', 'rocker'])]
    fine = {('PawlPin', 'Pawl'), ('PistonRod', 'Cylinder'), ('CrankPin', 'RodEyeA'), ('HeadPin', 'RodEyeB')}
    runs = [('turn', [dict(step=s, rock=s, lift=0) for s in np.linspace(0, 1, 22)]), ('return', [dict(step=1, rock=s, lift=1) for s in np.linspace(1, 0, 8)]), ('trigger', [dict(pull=s) for s in np.linspace(0, 1, 6)]), ('load', [dict(step=1, spent=(0,), charge=c) for c in np.linspace(40, 0, 12)])]
    pose(); bpy.context.view_layer.update(); fixed = {o.name: tree([o]) for o in still}
    for run, states in runs:
        if only and run != only: continue
        for k, st in enumerate(states):
            pose(**st); bpy.context.view_layer.update(); T_ = {n: t for n, t in fixed.items()}
            for a, bs in pairs:
                if (a == 'charge') != (run == 'load') and not (a != 'charge' and run != 'load'): continue
                for oa in by(a):
                    ta = T_.get(oa.name) or T_.setdefault(oa.name, tree([oa]))
                    for ob in by(*bs):
                        if (oa.name, ob.name) in fine or (ob.name, oa.name) in fine: continue
                        tb = T_.get(ob.name) or T_.setdefault(ob.name, tree([ob])); n = 0 if any(ta[1][q] > tb[2][q] or tb[1][q] > ta[2][q] for q in range(3)) else len(ta[0].overlap(tb[0]))
                        if n: q = bad.setdefault((oa.name.rstrip('-0123456789'), ob.name), [0, 0, run]); q[0] = max(q[0], n); q[1] += 1
    return bad


STATES = {'ready': {}, 'fire': dict(pull=1, rivet=118, spent=(0,)), 'turn': dict(step=.5, rock=.5, pull=1, spent=(0,)), 'load': dict(step=1, spent=(0,), charge=17), 'back': dict(step=.35)}
CAM = {'side': ((-.002, 1.0, -.030), (-.002, 0, -.030), 104), 'right': ((-.002, -1.0, -.030), (-.002, 0, -.030), 104), 'three': ((.34, .60, .16), (-.002, 0, -.028), 78), 'eye': ((-.34, .11, .15), (.01, 0, -.022), 58), 'aim': ((-.34, .0, .0494), (.1, 0, .0494), 70), 'film': ((.18, .66, .15), (.021, 0, -.044), 78), 'gear': ((-.02, .3, .02), (-.02, 0, .002), 200), 'cycle': ((.16, .62, .15), (-.004, 0, -.012), 92)}
SHOTS = {**{k: (v, 'cycle') for k, v in STATES.items()}, **{k: ({}, k) for k in ('gear', 'side', 'right', 'three', 'eye', 'aim')}}

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--shots', default='ready,side,eye'); p.add_argument('--samples', type=int, default=12); p.add_argument('--scale', type=float, default=.5); p.add_argument('--grey', action='store_true'); p.add_argument('--check', default='', help='turn, return, trigger or load'); a = p.parse_args(); os.makedirs(a.out, exist_ok=True)
    was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), F.finishes()); parts, _ = T.build(lambda: (model(), spare()))
    tri = sum(len(q.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for q in o.data.polygons); print(len(parts), 'parts', tri, 'triangles', flush=True)
    if a.check:
        for k, q in sorted(crossings(a.check).items(), key=lambda x: -x[1][0]): print(k, q, flush=True)
    if a.grey: grey()
    T.studio(a.samples, (int(1800 * a.scale), int(1200 * a.scale)))
    for s in [x for x in a.shots.split(',') if x]: st, cam = SHOTS[s]; pose(**st); e, t, l = CAM[cam]; T.shoot(os.path.join(a.out, s + ('_grey' if a.grey else '') + '.png'), e, t, lens=l); print(s, flush=True)

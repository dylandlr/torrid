"""Starling, Torrid's steam pistol. Builds the model, rig and clips in Blender.

python Tools/armoury/starling.py --out DIR [--render] [--samples N]
Every moving distance and time comes from steam.py.
"""
import os, sys, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from math import pi, sin, cos, tau, radians, exp
from mathutils import Vector, Matrix
import steam as S
from roster import GUNS
from kit import *
import surfaces

NAME = 'Starling'
GUN = GUNS[NAME]
BORE = GUN.bore * 500; TRAVEL = GUN.barrel * 1000            # radius and length, mm
TINE = (120.0, 3.0)                                          # free length, thickness, mm
STEP = 24.0                                                  # degrees between feathers
HUB = (-16.0, 33.0, 0.0)                                     # wing pivot
FPS = 60
BONES = {  # name: (head, tail, parent)
    'root': ((0, 0, 0), (30, 0, 0), None), 'frame': ((0, 0, -20), (30, 0, -20), 'root'),
    'slide': ((0, 0, 0), (60, 0, 0), 'frame'), 'tine_L': ((0, 8, 21), (120, 8, 21), 'frame'), 'tine_R': ((0, -8, 21), (120, -8, 21), 'frame'),
    'wing': (HUB, (HUB[0], HUB[1] + 14, HUB[2]), 'frame'), 'striker': ((-22, -31, -2), (-22, -31, 18), 'frame'),
    'valve': ((4, -20, 14), (4, -20, 26), 'frame'), 'trigger': ((-13, 0, -23), (-13, 0, -43), 'frame'),
    'needle': ((-91, 0, 2), (-91, 0, 13), 'frame'), 'relief': ((-34, -13, 27.6), (-58, -13, 27.6), 'frame'), 'spring': ((18, 0, -17.5), (58, 0, -17.5), 'frame'),
    'muzzle': ((TRAVEL, 0, 0), (TRAVEL + 20, 0, 0), 'slide'),
}


def feather(k):
    """Angle of ampoule k about the wing pivot. Number 0 lies in the loading port."""
    return radians(-4 + STEP * k)


def model():
    L = TRAVEL; add = []
    # --- Barrel group: slides back in the frame ------------------------------------------
    octo = lambda d, t: (cos(pi / 8) / cos(((t + pi / 8) % (pi / 4)) - pi / 8)) if d < 71 else 1
    lathe('Barrel', [(-6, 9.6), (-5, 10.6), (3, 10.6), (3, 12.4), (70.9, 12.0), (71.2, 11.2), (73, 9.7), (76, 9.3), (150, 8.2), (L - 13, 8.0),
                     (L - 11, 9.4), (L - 9, 9.4), (L - 7.5, 8.4), (L - 4, 9.2), (L - 1, 11.6), (L, 12.4), (L + .8, 12.2), (L, 10.4), (L - 4, 6.6), (L - 6, BORE), (-6, BORE), (-6, 9.6)],
          'Plumage', n=64, flute=octo, cap=False, bone='slide', smooth=28)
    lathe('BoreLiner', [(0, BORE - .05), (L - 6, BORE - .05)], 'Bore', n=32, cap=False, bone='slide')
    for i, x in enumerate((74, 137, L - 13.5)):
        lathe(f'BarrelBand{i}', [(-1.6, 9.0), (-1.6, 10.3 - .5 * i), (-.8, 10.9 - .5 * i), (.8, 10.9 - .5 * i), (1.6, 10.3 - .5 * i), (1.6, 8.2)], 'Brass', at=(x, 0, 0), bone='slide', cap=False)
    # Beak front sight, with a bead of glass brine
    plate('Beak', smoothloop([(L - 34, 7), (L - 14, 7.5), (L - 9, 15), (L - 12, 24), (L - 5, 28.5), (L - 12, 32), (L - 19, 28), (L - 21, 18)], 6), 2.6, 'Brass', bone='slide', bevel=.5)
    lathe('Bead', [(-1.5, 0), (-1.1, 1.1), (0, 1.5), (1.1, 1.1), (1.5, 0)], 'Brine', at=(L - 13.5, 0, 28.6), n=16, bone='slide')
    # Recoil lug under the barrel, carrying the spring
    plate('Lug', [(56, -9), (68, -9), (67, -22), (58, -22)], 7, 'Steel', bone='slide', bevel=.7, holes=())
    # Six flute stops cut as raised ribs near the muzzle
    for i in range(6):
        a = tau * i / 6 + pi / 6
        tube(f'Rib{i}', [(82, 9.2 * cos(a), 9.2 * sin(a)), (131, 8.5 * cos(a), 8.5 * sin(a))], [1.0, .7], 'Brass', n=8, bone='slide')
    # --- Boiler: a glazed copper egg ---------------------------------------------------
    c = -44.0
    prof = [(-39, 9), (-38, 13.5), (-35, 17.3), (-30, 20.7), (-22, 23.6), (-13, 25.0), (-3, 25.0), (7, 23.6), (16, 21.0), (24, 17.4), (30, 13.8), (34, 11.5)]
    lathe('Boiler', smoothline(prof, 4), 'Egg', at=(c, 0, 0), n=72, bone='frame', smooth=60)
    for i, (d, r) in enumerate(((-31, 20.3), (-8, 25.1), (17, 20.7))):
        lathe(f'Hoop{i}', [(-2.4, r - 1.5), (-2.4, r + .9), (-1.7, r + 1.5), (1.7, r + 1.5), (2.4, r + .9), (2.4, r - 1.5)], 'Brass', at=(c + d, 0, 0), n=72, cap=False)
        for k in range(12):
            t = tau * (k + .5) / 12
            lathe(f'Rivet{i}_{k}', [(0, 1.15), (.5, 1.0), (.9, .5), (1.0, 0)], 'Copper', at=(c + d, (r + 1.4) * cos(t), (r + 1.4) * sin(t)), axis=(0, cos(t), sin(t)), n=10)
    lathe('Gland', [(-11, 12.2), (-9, 14.2), (-3.2, 14.2), (-3.2, 13.2), (-2.2, 13.2), (-2.2, 14.2), (.8, 14.2), (1.6, 13.4), (1.6, 10.9)], 'Bronze', n=6, cap=False, bevel=.4, smooth=20)
    # --- Pressure dial, facing the eye -------------------------------------------------
    lathe('Bezel', [(-9.5, 11), (-9.5, 15.2), (-8.6, 16.0), (-6, 16.0), (-1, 13.0), (3, 11.5), (3, 9)], 'Brass', at=(-83, 0, 2), n=56, cap=False, flute=lambda d, t: 1 + .018 * cos(28 * t) if -9 < d < -5 else 1)
    lathe('DialFace', [(-6.4, 0), (-6.4, 14.2)], 'Dial', at=(-83, 0, 2), n=56, cap=False)
    for k in range(25):
        a = radians(-120 + 10 * k); big = k % 4 == 0; r0 = 9.6 if big else 10.9
        p = lambda r: (-89.55, -r * sin(a), 2 + r * cos(a))
        tube(f'Tick{k}', [p(r0), p(12.7)], .30 if big else .17, 'Red' if k >= 21 else 'Ink', n=6)
    lathe('DialGlass', [(-9.2, 0), (-9.1, 6), (-8.6, 11), (-8.0, 14.9), (-7.6, 14.9), (-8.2, 11), (-8.6, 6), (-8.7, 0)], 'Glass', at=(-83, 0, 2), n=48)
    plate('Needle', [(-.75, -4), (.75, -4), (.22, 11.6), (-.22, 11.6)], .4, 'Ink', at=(-91, 0, 2), u=(0, 1, 0), v=(0, 0, 1), bone='needle')
    lathe('NeedleCap', [(-.9, 0), (-.7, 1.3), (0, 1.7), (.6, 1.7)], 'Brass', at=(-91, 0, 2), n=20, bone='needle')
    # --- Frame casting -------------------------------------------------------------------
    under = smoothloop([(-66, -21), (-40, -25), (-12, -21), (20, -13.5), (60, -13.5), (84, -13), (89, -17), (84, -23), (58, -24.5), (20, -25), (6, -27), (-4, -32), (-24, -35), (-34, -40), (-54, -41), (-66, -32)], 6)
    plate('Frame', under, 15, 'Bronze', bevel=1.6, seg=3, smooth=35)
    for x in (9, 79):
        lathe(f'Cradle{x}', [(-4, 12.9), (-4, 15.6), (-3, 16.6), (3, 16.6), (4, 15.6), (4, 12.9), (-4, 12.9)], 'Bronze', at=(x, 0, 0), n=56, cap=False, bevel=.3)
        lathe(f'CradleFelt{x}', [(-3.4, 12.95), (-3.4, 12.5), (3.4, 12.5), (3.4, 12.95)], 'Felt', at=(x, 0, 0), n=40, cap=False)
    # Inlaid line of brass on both cheeks, and frame screws
    for s in (1, -1):
        y = s * 7.6
        tube(f'Inlay{s}', smoothline([(-58, y, -34), (-34, y, -33), (-8, y, -27), (18, y, -19.5), (52, y, -19), (82, y, -18)], 8), .55, 'Brass', n=8)
        tube(f'InlayCurl{s}', smoothline([(-34, y, -33), (-27, y, -27.5), (-33, y, -24.5), (-37, y, -28), (-33, y, -29.5), (-30.5, y, -27.8)], 14), .45, 'Brass', n=8)
        for i, (x, z) in enumerate(((-52, -28), (-2, -26), (70, -18.8))):
            lathe(f'Screw{s}{i}', [(-1, 3.1), (.5, 3.1), (.95, 2.6), (.95, 0)], 'Steel', at=(x, s * 7.5, z), axis=(0, s, 0), n=24)
            plate(f'Slot{s}{i}', [(-2.5, -.32), (2.5, -.32), (2.5, .32), (-2.5, .32)], .2, 'Ink', at=(x, s * 8.42, z), u=(cos(i + .6), 0, sin(i + .6)), v=(-sin(i + .6), 0, cos(i + .6)))
    # --- Recoil spring round its guide rod ----------------------------------------------
    tube('GuideRod', [(12, 0, -17.5), (84, 0, -17.5)], 1.5, 'Steel', n=16)
    # sits in the open slot between cradles, flanking both sides so it is seen
    turns = 9
    for s in (1, -1):
        tube(f'Spring{s}', [(18 + 40 * i / (turns * 16), s * 11.2 + 2.6 * cos(tau * i / 16), -17.5 + 2.6 * sin(tau * i / 16)) for i in range(turns * 16 + 1)], .62, 'Steel', n=8, bone='spring')
        tube(f'SpringRod{s}', [(13, s * 11.2, -17.5), (75, s * 11.2, -17.5)], 1.2, 'Brass', n=12)
        lathe(f'SpringSeat{s}', [(0, 3.9), (4, 3.9), (5, 3.0), (5, 0)], 'Bronze', at=(13, s * 11.2, -17.5), n=24)
        tube(f'SeatWeb{s}', [(15, s * 6.5, -17.5), (15, s * 10, -17.5)], 2.0, 'Bronze', n=12)
        lathe(f'SpringEnd{s}', [(0, 0), (0, 3.7), (3, 3.7), (3, 0)], 'Steel', at=(58, s * 11.2, -17.5), n=24, bone='slide')
    tube('SpringBar', [(60, -11.2, -17.5), (60, 11.2, -17.5)], 1.6, 'Steel', n=12, bone='slide')
    # --- Tuning fork over the barrel -----------------------------------------------------
    plate('ForkYoke', smoothloop([(-16, 20), (-12, 25), (0, 25), (3, 20.5), (0, 15.5), (-12, 15)], 5), 21, 'Bronze', bevel=1.2, seg=3)
    # Rear sight: aim between the tines, over the boiler, to the bead in the beak
    for s in (1, -1): plate(f'RearSight{s}', smoothloop([(1.6, 23), (9, 23), (8.5, 29), (4.2, 32.6), (1.8, 31)], 5), 4, 'Brass', at=(-6, 0, 0), u=(0, s, 0), bevel=.5)
    for s, n in ((1, 'tine_L'), (-1, 'tine_R')):
        plate(f'Tine{s}', [(0, -2.6), (TINE[0] - 6, -2.0), (TINE[0], 0), (TINE[0] - 6, 2.0), (0, 2.6)], TINE[1], 'Steel', at=(0, s * 8, 21), bone=n, bevel=.45)
        lathe(f'TineCollar{s}', [(-1, 3.4), (0, 4.3), (3, 4.3), (4, 3.4)], 'Brass', at=(0, s * 8, 21), n=6, bevel=.3, smooth=20)
        lathe(f'TineBob{s}', [(-3, 0), (-2.7, 1.7), (0, 2.7), (2.7, 1.7), (3, 0)], 'Copper', at=(TINE[0] - 11, s * 11.6, 21), n=24, bone=n)
    # --- Sight glass on the right: the fishbone shows here --------------------------------
    y = -17.5
    lathe('SightGlass', [(0, 3.1), (46, 3.1), (46, 2.4), (0, 2.4), (0, 3.1)], 'Glass', at=(18, y, -3), n=28, cap=False)
    tube('Fishbone', [(19 + .5 * i, y + .55 * sin(i * .55), -3 + .55 * cos(i * .4)) for i in range(89)], .42, 'Fishbone', n=6)
    for i in range(11):
        x = 22 + 3.9 * i; q = 1.9 * (1 - abs(i - 5) / 9)
        for s in (1, -1): tube(f'Bone{i}{s}', [(x, y, -3), (x - 1.7, y, -3 + s * q)], [.22, .08], 'Fishbone', n=5)
    for x in (13.5, 64): lathe(f'GlassCap{int(x)}', [(0, 3.4), (.7, 4.4), (4, 4.4), (4.7, 3.4)], 'Brass', at=(x, y, -3), n=6, bevel=.35, smooth=20)
    tube('GlassPipe', smoothline([(14, y, -3), (6, y - 1, -3), (-3, y - 3, 0), (-12, -20, 3), (-21, -14, 4)], 8), 1.9, 'Copper', n=14)
    tube('GlassReturn', smoothline([(68, y, -3), (74, y, -4), (76, y + 3, -8), (76, -8, -14)], 8), 1.6, 'Copper', n=14)
    # --- Valve chest, stem and striker, right side -----------------------------------------
    lathe('ValveChest', [(0, 5.4), (1, 6.4), (11, 6.4), (12, 5.2), (14.5, 4.2), (14.5, 0)], 'Bronze', at=(4, -20, 0), axis=(0, 0, 1), n=32)
    tube('ChestPipe', smoothline([(4, -18, 5), (3, -14, 4), (2, -9.5, 2)], 6), 3.6, 'Copper', n=16)
    lathe('ValveStem', [(0, 1.5), (7.5, 1.5), (7.5, 3.0), (9.4, 3.0), (10, 2.3), (10, 0)], 'Steel', at=(4, -20, 13.5), axis=(0, 0, 1), n=24, bone='valve')
    arm = smoothloop([(-25, -5), (-19, -5), (-17, 2), (-15, 14), (-7, 23), (3, 26.5), (8, 26), (7, 29.5), (-2, 31), (-14, 28), (-22, 17), (-25, 4)], 6)
    plate('Striker', arm, 5, 'Steel', at=(0, -21, 0), bone='striker', bevel=.9, seg=3)
    plate('StrikerSpur', smoothloop([(-14, 27), (-9, 30), (-15, 37), (-24, 40), (-25, 37.5), (-18, 33)], 5), 4, 'Brass', at=(0, -21, 0), bone='striker', bevel=.8)
    lathe('StrikerPin', [(0, 0), (0, 3.7), (6.4, 3.7), (7.4, 2.8), (7.4, 0)], 'Brass', at=(-22, -17.8, -2), axis=(0, -1, 0), n=28)
    # --- Relief valve on the crown --------------------------------------------------------
    ry, rz = -13.0, -5.0                 # to the right, clear of the sight line
    lathe('ReliefSeat', [(0, 5.6), (2, 5.6), (3, 4.0), (6.5, 4.0), (6.5, 3.0)], 'Brass', at=(-46, ry, 25 + rz), axis=(0, -.28, 1), n=8, bevel=.3, smooth=20)
    plate('ReliefPost', [(-37, 21 + rz), (-32, 21 + rz), (-32.5, 34 + rz), (-36, 34 + rz)], 4, 'Brass', at=(0, ry, 0), bevel=.6)
    tube('ReliefArm', [(-34, ry, 32.6 + rz), (-60, ry, 32.6 + rz)], 1.15, 'Steel', n=12, bone='relief')
    lathe('ReliefWeight', [(-3.2, 0), (-3, 2.6), (-1, 3.6), (1, 3.6), (3, 2.6), (3.2, 0)], 'Copper', at=(-57, ry, 32.6 + rz), n=28, bone='relief')
    # Name inlaid in the left barrel flat, set as type so the letters stay true
    cu = bpy.data.curves.new('Name', 'FONT'); cu.body = 'STARLING'; cu.size = 6.4 * MM; cu.extrude = .12 * MM; cu.align_x = 'CENTER'; cu.space_character = 1.12
    t = bpy.data.objects.new('Name', cu); bpy.context.collection.objects.link(t)
    t.matrix_world = Matrix(((-1, 0, 0, 40 * MM), (0, 0, 1, 11.32 * MM), (0, 1, 0, -2.2 * MM), (0, 0, 0, 1)))
    for q in bpy.context.selected_objects: q.select_set(False)
    bpy.context.view_layer.objects.active = t; t.select_set(True); bpy.ops.object.convert(target='MESH'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    t = bpy.context.view_layer.objects.active; t.data.materials.clear(); t.data.materials.append(bpy.data.materials['Brass']); t['bone'] = 'slide'
    # --- Wing: five ampoules and their feathers ---------------------------------------------
    hx, hy, hz = HUB
    lathe('WingHub', [(-6, 0), (-6, 7.5), (-4, 9), (2.5, 9), (4.5, 7), (5.5, 4), (5.5, 0)], 'Brass', at=HUB, axis=(0, 1, 0), n=90, bone='wing', smooth=25, flute=lambda d, t: 1.12 + .10 * ((t * 15 / tau) % 1) if d < -4.5 else 1)
    plate('Pawl', smoothloop([(-9, 14), (-5, 15), (-6.5, 9.5), (-11, 6.5), (-12.5, 7.5), (-10, 10)], 5), 2, 'Steel', at=(0, 28, 0), bevel=.4)
    tube('PawlPin', [(-7, 7, 19), (-7, 18, 15), (-7, 30, 13)], 1.6, 'Brass', n=12)
    lathe('WingPost', [(0, 5.2), (10, 4.6)], 'Bronze', at=(hx, 20, hz), axis=(0, 1, 0), n=24)
    lathe('WingJewel', [(0, 2.8), (.9, 2.4), (1.7, 1.3), (2, 0)], 'Brine', at=(hx, hy + 5.4, hz), axis=(0, 1, 0), n=20, bone='wing')
    for k in range(5):
        a = feather(k); d = Vector((-cos(a), 0, sin(a))); q = Vector((sin(a), 0, cos(a))); o = Vector(HUB)
        at = o + d * 11
        lathe(f'AmpouleCap{k}', [(-3.5, 0), (-3.5, 3.2), (-2.5, 4.9), (3, 4.9), (4, 4.4), (4, 0)], 'Copper', at=at, axis=d, n=28, bone='wing')
        lathe(f'Ampoule{k}', [(3.4, 4.1), (30, 4.1), (34, 3.3), (37, 1.7), (40.5, 1.1), (41.5, 0), (41, 0), (40, .5), (36.7, .9), (33.6, 2.5), (29.6, 3.3), (4.2, 3.3), (4.2, 0)], 'Glass', at=at, axis=d, n=28, bone='wing', cap=False)
        lathe(f'BrineFill{k}', [(4.5, 0), (4.5, 3.1), (29.4, 3.1), (32.6, 2.3), (33.4, 0)], 'Brine', at=at, axis=d, n=24, bone='wing')
        # Feather vane lies behind each glass, longer toward the top of the wing
        F = 52 + 4.5 * k
        f = [(9, -6.5), (22, -7.4), (F * .75, -7.0), (F - 5, -4.2), (F, 0), (F - 3, 3.2), (F * .75, 5.4), (22, 5.2), (9, 4.2)]
        plate(f'Feather{k}', smoothloop(f, 5), 1.3, 'Plumage', at=o - Vector((0, 5.6, 0)), u=d, v=q, bone='wing', bevel=.3)
        tube(f'Quill{k}', [tuple(o + d * 8 + Vector((0, -4.7, 0))), tuple(o + d * (F - 3) + Vector((0, -4.7, 0)))], [1.1, .35], 'Brass', n=8, bone='wing')
        for i in range(9):
            x = 16 + i * (F - 24) / 9
            for s in (1, -1):
                tube(f'Barb{k}_{i}{s}', [tuple(o + d * x + Vector((0, -4.85, 0))), tuple(o + d * (x + 4) + q * s * (4.6 if s < 0 else 3.4) + Vector((0, -4.85, 0)))], [.32, .14], 'Brass', n=5, bone='wing')
    # --- Grip, butt cap, guard, trigger -------------------------------------------------------
    path = [((-50, 0, -31), 17, 10.5), ((-57, 0, -46), 15.5, 12.0), ((-65, 0, -64), 14.6, 12.6), ((-73, 0, -83), 15.0, 12.8), ((-82, 0, -101), 17.0, 13.6), ((-90, 0, -112), 18.0, 13.6)]
    secs = []
    P = smoothline([p[0] for p in path], 10)
    for i, p in enumerate(P):
        t = i / 10; j = min(int(t), len(path) - 2); f = t - j; f = f * f * (3 - 2 * f)
        a = path[j][1] + (path[j + 1][1] - path[j][1]) * f; b = path[j][2] + (path[j + 1][2] - path[j][2]) * f
        q = Vector(P[min(i + 1, len(P) - 1)]) - Vector(P[max(i - 1, 0)]); q.normalize()
        secs.append((p, (-q.z, 0, q.x), a, (0, 1, 0), b, 2.5))
    loft('Grip', secs, 'Walnut', n=48, smooth=60)
    e = secs[-1]; d = (Vector(P[-1]) - Vector(P[-2])).normalized(); cap = []
    for t, r in ((-1.5, 1.045), (2.5, 1.06), (5.5, .98), (8, .78), (9.5, .45)):
        cap.append((Vector(e[0]) + d * t, e[1], e[2] * r, e[3], e[4] * r, 2.5))
    loft('ButtCap', cap, 'Brass', n=48, bevel=.3)
    lathe('WaterPlug', [(0, 5.5), (2.6, 5.5), (3.4, 4.6), (3.4, 0)], 'Copper', at=Vector(e[0]) + d * 9, axis=d, n=24, flute=lambda x, t: 1 + .04 * cos(12 * t))
    e = secs[2]; dd = (Vector(P[3]) - Vector(P[2])).normalized()
    loft('GripCollar', [(Vector(e[0]) + dd * t, e[1], e[2] * r, e[3], e[4] * r, 2.5) for t, r in ((-2, 1.03), (-1, 1.08), (3, 1.08), (4, 1.03))], 'Brass', n=48)
    for s in (1, -1):   # diamond checkering studs
        for i in range(6):
            for j in range(5):
                if (i + j) % 2: continue
                k = 16 + i * 4; p = Vector(secs[min(k, len(secs) - 1)][0]); u = Vector(secs[min(k, len(secs) - 1)][1]).normalized(); off = (j - 2) * 3.4
                b = secs[min(k, len(secs) - 1)]; h = b[4] * (1 - abs(off / b[2]) ** 2.5) ** .4
                lathe(f'Stud{s}{i}{j}', [(-.6, 1.25), (.35, 1.05), (.8, 0)], 'Brass', at=p + u * off + Vector((0, s * h, 0)), axis=(0, s, 0), n=12)
    tube('Guard', smoothline([(12, 0, -25), (13, 0, -36), (4, 0, -52), (-14, 0, -57), (-34, 0, -54), (-48, 0, -50)], 9), 2.0, 'Brass', n=14)
    tube('GuardSpur', smoothline([(2, 0, -53), (11, 0, -56.5), (18, 0, -54), (20.5, 0, -48.5)], 8), [2.0 - 1.0 * i / 24 for i in range(25)], 'Brass', n=12)
    plate('Trigger', smoothloop([(-17, -24), (-9, -24), (-9, -32), (-13, -40), (-11, -47), (-14, -48), (-18, -41), (-17, -32)], 6), 5.5, 'Steel', bone='trigger', bevel=1.1, seg=3)


def rig(name=NAME, bones=BONES):
    arm = bpy.data.armatures.new(name); o = bpy.data.objects.new('SK_' + name, arm); bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT')
    for n, (h, t, p) in bones.items():
        b = arm.edit_bones.new(n); b.head = Vector(h) * MM; b.tail = Vector(t) * MM; b.roll = 0
        if p: b.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    return o


def bind(rigged, meshes, name=NAME):
    """Each part follows exactly one bone. Join them into one skinned mesh."""
    for m in meshes:
        g = m.vertex_groups.new(name=m['bone']); g.add(range(len(m.data.vertices)), 1, 'REPLACE')
    for q in bpy.context.selected_objects: q.select_set(False)
    for m in meshes: m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]; bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active; body.name = body.data.name = 'SM_' + name
    body.parent = rigged; body.modifiers.new('Rig', 'ARMATURE').object = rigged
    return body


def turn(bone, axis, angle):
    """Rotation in the bone's own frame for a turn about a model axis."""
    m = bone.bone.matrix_local.to_3x3()
    return (m.inverted() @ Matrix.Rotation(angle, 3, axis) @ m).to_quaternion()


def shift(bone, delta):
    return bone.bone.matrix_local.to_3x3().inverted() @ (Vector(delta) * MM)


def clips(o):
    shot = S.fire(GUN); kick, path = S.recoil(GUN, shot['impulse'], seconds=.6)
    note = S.tine(TINE[0] * MM, TINE[1] * MM); full = GUN.pressure
    P = o.pose.bones
    for b in P: b.rotation_mode = 'QUATERNION'
    def at(t):
        if t <= 0: return 0.0
        return path[min(len(path) - 1, int(t / (path[1][0] - path[0][0])))][1] * 1000
    def seen(t):                         # one frame shows the furthest point the slide reached in it
        return min((at(t + k / (FPS * 8)) for k in range(-4, 5) if t + k / (FPS * 8) >= 0), default=0.0) if t >= 0 else 0.0
    def dial(p): return radians(-120 + 240 * min(1.0, p / 70e5))
    def pose(f, slide=0, trig=0, strike=0, valve=0, press=full, ring=0, wing=0, relief=0):
        P['slide'].location = shift(P['slide'], (slide, 0, 0))
        P['spring'].scale = (1, 1 + slide / 40, 1)
        P['trigger'].rotation_quaternion = turn(P['trigger'], 'Y', trig)
        P['striker'].rotation_quaternion = turn(P['striker'], 'Y', strike)
        P['valve'].location = shift(P['valve'], (0, 0, valve))
        P['needle'].rotation_quaternion = turn(P['needle'], 'X', dial(press))
        P['wing'].rotation_quaternion = turn(P['wing'], 'Y', wing)
        P['relief'].rotation_quaternion = turn(P['relief'], 'Y', relief)
        # 172 Hz cannot be shown at 60 frames a second. The clip carries the true decay
        # with a 15 Hz beat, which is what the eye sees of a struck fork.
        for n, s in (('tine_L', 1), ('tine_R', -1)): P[n].rotation_quaternion = turn(P[n], 'Z', s * ring)
        for n, ch in (('slide', 'location'), ('spring', 'scale'), ('trigger', 'rotation_quaternion'), ('striker', 'rotation_quaternion'), ('valve', 'location'),
                      ('needle', 'rotation_quaternion'), ('wing', 'rotation_quaternion'), ('relief', 'rotation_quaternion'), ('tine_L', 'rotation_quaternion'), ('tine_R', 'rotation_quaternion')):
            P[n].keyframe_insert(ch, frame=f)
    def ease(t, a, b): t = min(1, max(0, (t - a) / (b - a))); return t * t * (3 - 2 * t)
    ringing = lambda t: 0 if t <= 0 else radians(1.15) * exp(-t / .22) * cos(tau * 15 * t)
    LIFT, COCK = -3.2, radians(-34)
    def fire(t, slide=at):
        hit = .05; s = t - hit; low = shot['boiler_after']
        strike = COCK * (1 - ease(t, .034, .050)) if t < .05 else COCK * ease(t, .12, .20)
        press = full if s <= 0 else low + (full - low) * min(1, max(0, s - .012) / shot['ready'])
        return dict(slide=slide(s), trig=radians(15) * (ease(t, 0, .035) - ease(t, .13, .2)), strike=strike,
                    valve=LIFT * (sin(pi * min(1, max(0, (s + .017) / .05)))), press=press, ring=ringing(s))
    def step(t, base=0):
        return dict(strike=COCK, wing=-radians(STEP) * (1.12 * ease(t, .03, .15) - .12 * ease(t, .15, .22)))
    out = {}
    def clip(name, seconds, fn, loop=False):
        o.animation_data_create(); a = bpy.data.actions.new(name); o.animation_data.action = a
        n = round(seconds * FPS)
        for f in range(n + 1): pose(f, **fn(f / FPS))
        a.use_fake_user = True; a.use_frame_range = True; a.frame_start, a.frame_end = 0, n; a.use_cyclic = loop
        t = o.animation_data.nla_tracks.new(); t.name = name; s = t.strips.new(name, 0, a); t.mute = True
        o.animation_data.action = None; out[name] = n
    clip('Idle', 2.0, lambda t: dict(strike=COCK, press=full * (1 + .012 * sin(tau * t / 2)), ring=radians(.05) * sin(tau * 3 * t), relief=radians(1.5) * max(0, sin(tau * t / 2)) ** 6), True)
    clip('Fire', .60, lambda t: fire(t, seen))
    clip('Step', .25, step)
    def reload(t):                       # wing swings down, five new glasses, swings home
        w = -radians(118) * ease(t, .10, .50) + radians(118) * ease(t, 1.35, 1.75)
        return dict(strike=COCK * (1 - ease(t, 0, .1) + ease(t, 1.8, 1.95)), wing=w, press=full * (1 - .55 * ease(t, .1, .6) + .55 * ease(t, 1.8, 2.1)),
                    relief=radians(16) * (ease(t, .1, .2) - ease(t, .55, .7)), ring=ringing(t - 1.76) * .6)
    clip('Reload', 2.1, reload)
    for b in P: b.location = (0, 0, 0); b.scale = (1, 1, 1); b.rotation_quaternion = (1, 0, 0, 0)
    return {'note_hz': note, 'recoil_mm': kick['travel'] * 1000, 'home_s': kick['home'], 'clips': out, 'shot': shot, 'fire': fire, 'pose': pose, 'cock': COCK}


def build(shape=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = FPS; sc.unit_settings.system = 'METRIC'
    surfaces.build(); (shape or model)()
    parts = [o for o in bpy.data.objects if o.type == 'MESH']
    names = {o.name: o['bone'] for o in parts}
    return parts, names


def studio(samples, size=(1800, 1200)):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.render.image_settings.color_mode = 'RGB'
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03; sc.cycles.max_bounces = 10; sc.cycles.caustics_refractive = False; sc.cycles.caustics_reflective = False
    sc.render.resolution_x, sc.render.resolution_y = size; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.045, .050, .058, 1)
    def area(loc, to, power, sx, sy, col):
        l = bpy.data.lights.new('A', 'AREA'); l.energy = power; l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.color = col
        o = bpy.data.objects.new('A', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area((.15, .55, .55), (.03, 0, 0), 9, .5, .25, (1, .90, .76)); area((-.45, .35, .25), (0, 0, 0), 4, .12, .6, (.72, .86, 1))
    area((.45, -.35, .35), (.05, 0, 0), 7, .1, .6, (1, .78, .55)); area((0, -.6, .3), (0, 0, 0), 5, .6, .2, (.75, .88, 1)); area((0, .2, .8), (0, 0, 0), 4, .8, .08, (1, 1, 1))


def shoot(path, eye, to, lens=85, ortho=None):
    sc = bpy.context.scene
    if not sc.camera:
        c = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(c); sc.camera = c
    c = sc.camera; c.location = Vector(eye); c.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    c.data.lens = lens; c.data.clip_start = .005; c.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho: c.data.ortho_scale = ortho
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)


VIEWS = {'left': ((.10, .62, .16), (.028, 0, -.020)), 'right': ((.16, -.60, .15), (.028, 0, -.020)), 'eye': ((-.30, -.055, .125), (.06, .0, .004))}
FILM, CLOCK = ((.20, .56, .13), (.105, 0, -.012), 48), (12, 30, .018, 84)

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--samples', type=int, default=48)
    p.add_argument('--views', default='left,right,eye'); p.add_argument('--scale', type=float, default=1); a = p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None)
    os.makedirs(a.out, exist_ok=True)
    parts, names = build(); print(len(parts), 'parts', sum(len(o.data.polygons) for o in parts), 'faces')
    r = rig(); body = bind(r, parts); info = clips(r)
    print({k: info[k] for k in ('note_hz', 'recoil_mm', 'home_s', 'clips')})
    json.dump(names, open(os.path.join(a.out, 'parts.json'), 'w'))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, 'Starling.blend'))
    if a.views:
        info['pose'](0, strike=info['cock'])
        studio(a.samples, (int(1800 * a.scale), int(1200 * a.scale)))
        for v in a.views.split(','): shoot(os.path.join(a.out, f'{v}.png'), *VIEWS[v], lens=70 if v != 'eye' else 50)

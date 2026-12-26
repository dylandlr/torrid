"""Two ways to put the Driver's wheel inside a real revolver's outline. The outline is traced from the Webley in US patent 688,217 (1901),
at the scale driver_compare.py uses. dyl, 26 Dec, on the first rebuild: "doesnt look enough like the revolver."

    side   a normal seven-shot cylinder in the Webley's window; the seven-spoked wheel, its rod and its piston work on the frame's left side
    under  the wheel itself stands in the window, below the barrel, with its seven chambers laid along the rim, so the top one lines up with the bore

    python Tools/armoury/driver_form.py --form side|under --out DIR [--shots side,three,right,eye] [--samples 12] [--scale .5]
"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import pi, sin, cos, tau, radians, sqrt
import driver as D, driver_finish as F, starling as T, surfaces, sevenpenny_climb as K, sevenpenny as M
from driver import *

S = dict(dx=0.0, dz=0.0)
def W(x, y, dx=0, dz=0): return (-55 - (x - 965) * .165 + dx, -(y - 97) * .165 + dz)      # the drawing's pixels to millimetres on our bore


def own(name):
    """Give every face of a cut part its own metal back."""
    q = bpy.data.objects[name].data; m = q.materials[0]; q.materials.clear(); q.materials.append(m); q.polygons.foreach_set('material_index', [0] * len(q.polygons))


def mat_(name): return bpy.data.materials[name]


def polish(name):
    f = bpy.data.objects[name]; w = f.modifiers.new('Even', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 100; bpy.context.view_layer.objects.active = f; bpy.ops.object.modifier_apply(modifier='Even')


def barrel(x0, front=127.0, x1=None):
    """Webley barrel: a tall flat-sided octagon under a full-length rib, blade at the muzzle."""
    x1 = x1 or x0 + front
    octbarrel(x0, x1, 11.4, 10.2, 'BarrelSteel'); plate('Rib', [(x0, 6), (x1 - 1, 6), (x1 - 1, 11.6), (x1 - 2.4, 12.4), (x0, 12.4)], 7.0, 'BarrelSteel', bevel=.6)
    lathe('Muzzle', [(x1 - 7, 9), (x1 - 7, 10.8), (x1 - 6.4, 11.4), (x1 - .8, 11.4), (x1 + .4, 10.4), (x1 + .4, 6.4), (x1 - 7, 6.4)], 'Brass', n=80, cap=False, smooth=30)
    q = [(x1 - 24, 11.8), (x1 - 10, 11.8), (x1 - 10, 18.4), (x1 - 11.4, 20), (x1 - 13.4, 20)] + [(x1 - 13.4 - 10 * sin(t), 11.8 + 8.2 * cos(t)) for t in np.linspace(.3, 1.5, 8)]
    plate('FrontSight', q, 2.6, 'Blackened', bevel=.3); flush('SightPin', (x1 - 14, 1.2, 14.4), (0, 1, 0), 1.0, turn=.3)


def hammer(dx, dz):
    p = [(1028, 70), (1034, 34), (1046, 24), (1056, 34), (1064, 66), (1082, 94), (1110, 110), (1146, 114), (1178, 104), (1204, 104), (1214, 114), (1200, 124), (1168, 136), (1130, 144), (1100, 156), (1084, 182), (1082, 220), (1092, 262), (1052, 262), (1042, 200), (1032, 130)]
    was = made(); plate('Hammer', smoothloop([W(x, y, dx, dz) for x, y in p], 4), 7.0, 'Steel', bevel=1.3, seg=4, smooth=50)
    for k in range(5): a, b = V((*W(1164 + 8 * k, (109, 106, 104.4, 103.4, 103)[k], dx, dz), 0)), 0; bar(f'Chequer{k}', (a.x, -3.2, a.y + .1), (a.x, 3.2, a.y + .1), .55, 'Steel')
    of('hammer', was); c = W(1072, 236, dx, dz); return c


def stock(dx, dz):
    """Grip, guard and trigger straight from the drawing."""
    w = lambda *q: [W(x, y, dx, dz) for x, y in q]
    K.GRIPS['webley'] = (w((1026, 468), (1070, 520), (1100, 585), (1122, 680), (1136, 790), (1143, 880)), w((1300, 335), (1262, 380), (1254, 425), (1272, 500), (1318, 595), (1356, 685), (1382, 785), (1389, 880)), [8.2, 10.6, 14.6, 15.8, 15.4, 16.4])
    K.G.clear(); K.G.update(steam='', grip='webley', butt=.93, grip_mat='OldBone', lanyard=1); K.grip()
    for n in ('StrapFront', 'StrapBack'): K.swap(n, 'Iron')
    c = V((*W(1192, 606, dx, dz), 0)); r = 170 * .165; top = [(c.x + r * cos(t), c.y + r * sin(t)) for t in np.linspace(radians(200), radians(-20), 40)]
    cut(bpy.data.objects['GripBone'], [plate('Cutter', top + [(c.x + 60, top[-1][1]), (c.x + 60, 60), (c.x - 60, 60), (c.x - 60, top[0][1])], 60, 'Ink')], .4, 2, 60); own('GripBone')
    strap('Guard', w((756, 380), (752, 430), (758, 490), (790, 540), (850, 562), (912, 548), (950, 500), (985, 462)), 'Iron')
    was = made(); t = w((840, 385), (905, 392), (930, 430), (932, 470), (912, 515), (880, 545), (850, 552), (846, 547), (872, 528), (888, 498), (890, 468), (876, 436), (848, 412)); plate('Trigger', smoothloop(t, 5), 6.4, 'Steel', bevel=1.3, seg=4, smooth=50); of('trigger', was)


def engine(hub, head_x, head_z, r, crank, y, arms='Copper'):
    """The Driver's wheel, small, on the frame's side: seven copper spokes, nickel tyre, red rod, brass cylinder."""
    h = V((hub[0], 0, hub[1])); q = dict(at=h, axis=(0, 1, 0)); was = made()
    lathe('Tyre', [(y - 1.9, r - 1.6), (y - 1.9, r), (y + 1.6, r), (y + 1.9, r + .7), (y + 2.2, r), (y + 2.2, r - 1.6)], 'Nickel', n=96, cap=False, smooth=35, **q); lathe('WheelHub', [(y - 2.4, 0), (y - 2.4, 4.2), (y + 2.6, 4.2), (y + 3.0, 3.6), (y + 3.0, 0)], 'Brass', n=48, smooth=35, **q)
    for i in range(7): e = e_(STEP * i + .2); bar(f'Arm{i}', h + e * 3.4 + V((0, y, 0)), h + e * (r - 1) + V((0, y, 0)), 1.45, arms)
    a = radians(crank); pinp = h + e_(a) * r * .52; w_ = e_(a + pi); plate('Weight', crescent((hub[0], hub[1]), r * .62, r - 1.2, degrees_(a + pi) - 38, degrees_(a + pi) + 38, 20), 3.4, 'Brass', at=(0, y, 0), bevel=.4)
    lathe('CrankPin', [(y, 2.1), (y + 6.6, 2.1), (y + 6.8, 0)], 'Polished', at=pinp, axis=(0, 1, 0), n=28); of('wheel', was)
    flush('AxleScrew', h + V((0, y + 2.9, 0)), (0, 1, 0), 2.2, turn=.8); hd = V((head_x, 0, head_z)); d = (hd - pinp).normalized(); n = V((-d.z, 0, d.x)); L = (hd - pinp).length
    was = made(); plate('Rod', [(0, -2), (L * .5, -2.5), (L, -1.8), (L, 1.8), (L * .5, 2.5), (0, 2)], 2.2, 'Nickel', at=pinp + V((0, y + 4.8, 0)), u=d, v=n, bevel=.4); plate('RodFlute', [(5.6, -.8), (L * .5, -1.3), (L - 5.6, -.8), (L - 5.6, .8), (L * .5, 1.3), (5.6, .8)], .5, 'Red', at=pinp + V((0, y + 5.9, 0)), u=d, v=n)
    for k, x in (('A', pinp), ('B', hd)): lathe(f'RodEye{k}', [(y + 3.4, 2), (y + 3.4, 3.9), (y + 6.3, 3.9), (y + 6.3, 2)], 'Brass', at=x, axis=(0, 1, 0), n=40, cap=False, bevel=.4); M.screw(f'RodScrew{k}', x + V((0, y + 6.7, 0)), (0, 1, 0), 2.7, turn=.5)
    of('rod', was); return hd


def degrees_(a): return a * 180 / pi


def side():
    dx = dz = 0; ax, R, x0, x1 = -16.2, 21.4, -53.0, -18.2; w = lambda *q: [(*W(x, y), r) for x, y, r in q]
    # Lower frame: belly, recoil shield and tang are one forging; the barrel group closes the window above it, as on the Webley
    out = w((962, 58, 0), (1030, 58, 3), (1046, 150, 30), (1110, 262, 30), (1196, 312, 20), (1312, 322, 2), (1262, 384, 14), (1256, 440, 10), (1300, 545, 2), (1120, 600, 2), (1028, 470, 10), (985, 462, 14), (880, 405, 40), (750, 392, 6), (690, 386, 5), (640, 372, 12), (606, 312, 10), (612, 262, 12), (700, 250, 6), (736, 262, 2), (736, 330, 3), (962, 330, 3))
    f = plate('Frame', rounded(out), WIDE, 'Iron', bevel=1.4, seg=4, smooth=40); cut(f, [box(*sorted((W(1034, 0)[0], W(1120, 0)[0])), -3.9, 3.9, -30, 30), box(*sorted((W(836, 0)[0], W(950, 0)[0])), -3.8, 3.8, -80, W(0, 366)[1])], .4, 3, 40); own('Frame'); polish('Frame')
    lathe('Shield', [(-54.0, 0), (-54.0, R - .6), (-54.8, R + .4), (-57, R + .4), (-61, R - 2.6), (-65.5, R - 10), (-66.5, 8), (-66.5, 0)], 'Iron', at=(0, 0, ax), n=120, smooth=50); cut(bpy.data.objects['Shield'], [box(-90, -40, -40, 40, 7.0, 60), box(-90, -40, -40, 40, -80, W(0, 334)[1]), box(-90, W(1034, 0)[0], -3.9, 3.9, -40, 40)], .5, 3, 45); own('Shield')
    up = w((1026, 23, 2), (1026, 60, 1), (736, 60, 2), (730, 66, 1), (730, 252, 2), (640, 262, 10), (590, 236, 30), (520, 162, 40), (440, 150, 0), (440, 97, 0), (690, 97, 0), (690, 23, 6)); plate('BarrelLug', rounded(up), 14.0, 'BarrelSteel', bevel=1.2, seg=3, smooth=40)
    x_ = W(730, 0)[0]; barrel(x_ + 1.4, x1=x_ + 128)
    c = W(676, 297); lathe('Hinge', [(-9.2, 0), (-9.2, 6.4), (9.2, 6.4), (9.2, 0)], 'Iron', at=(c[0], 0, c[1]), axis=(0, 1, 0), n=64, bevel=.6)
    for y in (1, -1): flush(f'HingeScrew{y}', (c[0], y * 9.2, c[1]), (0, y, 0), 3.6, turn=.4)
    was = made(); drum(x0, x1, ax, R, 'HotCopper'); of('cylinder', was)
    for o in bpy.data.objects:
        if o.name.startswith('Face'): o.data.materials[0] = mat_('Well')                                # dark glass; the water stands in front of it
    # latch over the strap's end carries the rear notch
    z = W(0, 26)[1]; plate('Latch', rounded([(-68.4, z - 7, 1), (-59.6, z - 7, 1), (-59.6, z + 1.4, 2), (-68.4, z + 1.4, 2)]), 18.4, 'Iron', bevel=.7); plate('RearSight', [(-6.0, 0), (6.0, 0), (5.4, 6.0), (4.6, 6.6), (1.3, 6.6), (1.3, 3.8), (-1.3, 3.8), (-1.3, 6.6), (-4.6, 6.6), (-5.4, 6.0)], 4, 'Blackened', at=(-63, 0, z + 1), u=(0, 1, 0), bevel=.3)
    plate('LatchLever', smoothloop([(-61, z - 4), (-67, z - 4), (-69.5, z - 14), (-72, z - 25), (-69, z - 27), (-65.6, z - 17), (-61, z - 9)], 5), 2.6, 'Nickel', at=(0, 10.4, 0), bevel=.6); flush('LatchScrew', (-64, 11.7, z - 7), (0, 1, 0), 2.1, turn=1)
    hammer(0, 0); stock(0, 0)
    # the engine: wheel over the lock, cylinder along the lower frame
    hub = W(1066, 334); hd = engine(hub, -37.5, W(0, 358)[1], 15.0, 236, 10.6); z = hd.z
    lathe('Cylinder', [(-16, 0), (-16, 5.6), (-16.4, 6.4), (-19, 6.4), (-19.4, 5.6), (-26.6, 5.6), (-27, 6.4), (-29, 6.4), (-29.4, 5.6), (-29.4, 0)][::-1], 'Brass', at=(0, 13.4, z), n=56, smooth=32); bar('PistonRod', (-29, 13.4, z), (-38, 13.4, z), 1.5, 'Polished')
    for e in (4.7, -4.7): bar(f'Slide{e}', (-29, 13.4, z + e), (-43.6, 13.4, z + e), .9, 'Nickel')
    plate('Crosshead', [(-39.4, z - 3.9), (-33.6, z - 3.9), (-33.6, z + 3.9), (-39.4, z + 3.9)], 3.6, 'Brass', at=(0, 13.0, 0), bevel=.6); plate('SlideFoot', [(-44.6, z - 6), (-42.8, z - 6), (-42.8, z + 6), (-44.6, z + 6)], 5.4, 'Brass', at=(0, 11.4, 0), bevel=.4); plate('Saddle', rounded([(-15, z - 5, 2), (-31, z - 5, 2), (-31, z + 5, 2), (-15, z + 5, 2)]), 2.2, 'Brass', at=(0, 8.6, 0), bevel=.3)
    lathe('Exhaust', [(0, 2.2), (2.6, 1.9), (3.4, 2.6), (4.0, 2.6), (4.0, 1.7)], 'Copper', at=(-22.8, 14, z - 5.4), axis=(.2, .3, -1), n=28, cap=False)
    plate('SidePlate', rounded([(-58, -37.6, 3), (-73, -30, 4), (-88, -39, 5), (-92, -50, 5), (-80, -57, 6), (-62, -52, 4)]), .9, 'Iron', at=(0, -8.1, 0), bevel=.35)
    for k, (x, y) in enumerate(((-63, -41), (-87, -45), (-66, -50.4))): flush(f'PlateScrew{k}', (x, -8.55, y), (0, -1, 0), 2.2, turn=.4 + k)


def under():
    dx, dz = -13, -6; hx, hz, r, L, R0 = -20.0, -23.6, 23.6, 14.6, 33.4; hub = V((hx, 0, hz)); w = lambda *q: [(*W(x, y, dx, dz), k) for x, y, k in q]
    b = lambda *q: [(x, z, k) for x, z, k in q]; zt = 12.6
    out = b((22, zt, 0), (-73.5, zt, 2), (-74, 2, 4)) + w((1046, 120, 20), (1110, 250, 30), (1196, 306, 20), (1312, 322, 2), (1262, 384, 14), (1256, 440, 10), (1300, 545, 2), (1120, 600, 2), (1028, 470, 10), (985, 462, 14)) + b((-52, -61, 24), (-34, -63.5, 12), (-8, -63.5, 26), (14, -44, 26), (24, -18, 24), (50, -10.6, 6), (50, 6, 0), (22, 8, 0))
    f = plate('Frame', rounded(out), WIDE, 'Iron', bevel=1.4, seg=4, smooth=40)
    cut(f, [rod(tuple(hub), (0, 1, 0), R0, -12, 12, 160), rod((0, 0, 0), (1, 0, 0), 6.4, -1, 60), box(W(1130, 0, dx)[0], W(1034, 0, dx)[0], -3.9, 3.9, -36, 30), box(W(950, 0, dx)[0], W(836, 0, dx)[0], -3.8, 3.8, -90, -58)], .5, 3, 40); own('Frame'); polish('Frame')
    for y in (1, -1): lathe(f'WindowRim{y}', [(6.5, R0), (8.4, R0), (8.9, R0 + .5), (8.9, R0 + 2.2), (8.4, R0 + 2.8), (6.5, R0 + 2.8)], 'Iron', at=hub, axis=(0, y, 0), n=160, cap=False, smooth=35)
    barrel(20, x1=117); lathe('Collar', [(4.0, 5.8), (4.0, 8.4), (5, 9.2), (14, 9.2), (14, 5.8)], 'Brass', n=56, cap=False, bevel=.4)
    was = made()
    for i in range(7):
        a = pi / 2 + STEP * i; d = e_(a); m = V((sin(a), 0, -cos(a))); c = hub + d * r                               # each chamber lies along the rim; the top one points down the barrel
        lathe(f'Chamber{i}', [(-L / 2, 0), (-L / 2, 6.0), (-L / 2 + 1, 7.0), (L / 2 - 4, 7.0), (L / 2 - 4, 7.9), (L / 2 - .6, 7.9), (L / 2, 7.2), (L / 2, 5.7), (L / 2 - 5, 5.7), (L / 2 - 5, 0)], 'HotCopper', at=c, axis=m, n=40, smooth=35); lathe(f'Nose{i}', [(L / 2 - 5, 5.4), (L / 2 - 4, 5.2), (L / 2 - 1.6, 3.4), (L / 2 - 1, 0)], 'Copper', at=c, axis=m, n=28)
        tube(f'Feed{i}', [tuple(hub + d * 7), tuple(hub + d * (r - 6))], [3.4, 2.7], 'HotCopper', n=24); lathe(f'FeedNut{i}', [(r - 9.6, 2.4), (r - 9.6, 4.2), (r - 6.6, 4.2), (r - 6.6, 2.4)], 'Brass', at=hub, axis=d, n=6, bevel=.3, smooth=20)
        for y in (1, -1): slot = lambda h, q: smoothloop([(-4 - q, -h), (1 + q, -h), (2.2 + q, 0), (1 + q, h), (-4 - q, h), (-5.2 - q, 0)], 4); at = c + V((0, y * 6.8, 0)); plate(f'Bezel{i}{y}', slot(3.0, .8), 1.6, 'Brass', at=at, u=m, v=d, bevel=.3); plate(f'Glass{i}{y}', slot(1.9, 0), .3, 'Water', at=at + V((0, y * .8, 0)), u=m, v=d)
    for y in (1, -1): ring(f'Rim{y}', 28.2, 1.3, 'Nickel', hub + V((0, y * 8.3, 0)), seg=120)
    lathe('HubL', [(0, 7.6), (7.6, 7.6), (8, 7.0), (8, 0)], 'Nickel', at=hub, axis=(0, 1, 0), n=56, smooth=35); lathe('HubR', [(0, 7.6), (8, 7.6), (9.4, 6.4), (10, 0)], 'Brass', at=hub, axis=(0, -1, 0), n=56, smooth=35); of('wheel', was)
    x, z = -40, zt; plate('RearSight', [(-6.0, 0), (6.0, 0), (5.4, 6.6), (4.6, 7.2), (1.3, 7.2), (1.3, 4.4), (-1.3, 4.4), (-1.3, 7.2), (-4.6, 7.2), (-5.4, 6.6)], 4.4, 'Blackened', at=(-66, 0, z - .4), u=(0, 1, 0), bevel=.3)
    hammer(dx + 2, dz + 8); stock(dx, dz)
    # rod drive on the left, as before, lower
    y = 11.4; h = V((-59, 0, hz + 4)); a = radians(64); p_ = hub + e_(a) * 11; d = (h - p_).normalized(); n = V((-d.z, 0, d.x)); LL = (h - p_).length
    plate('Rocker', smoothloop([(-5, -4), (4, -4.4), (11, -3.6), (13.6, 0), (11, 3.6), (4, 4.4), (-5, 4), (-6.6, 0)], 5), 2.4, 'Nickel', at=hub + V((0, 10.4, 0)), u=e_(a), v=V((-sin(a), 0, cos(a))), bevel=.5); lathe('RockerBoss', [(9, 5), (12.4, 5), (13.4, 4), (13.4, 0)], 'Brass', at=hub, axis=(0, 1, 0), n=48, smooth=35); lathe('CrankPin', [(10, 2.3), (16.4, 2.3), (16.6, 0)], 'Polished', at=p_, axis=(0, 1, 0), n=28)
    plate('Rod', [(0, -2.2), (LL * .5, -2.8), (LL, -2), (LL, 2), (LL * .5, 2.8), (0, 2.2)], 2.4, 'Nickel', at=p_ + V((0, 14.4, 0)), u=d, v=n, bevel=.4); plate('RodFlute', [(6, -.9), (LL * .5, -1.5), (LL - 6, -.9), (LL - 6, .9), (LL * .5, 1.5), (6, .9)], .5, 'Red', at=p_ + V((0, 15.6, 0)), u=d, v=n)
    for k, q in (('A', p_), ('B', h)): lathe(f'RodEye{k}', [(13, 2.2), (13, 4.3), (16, 4.3), (16, 2.2)], 'Brass', at=q, axis=(0, 1, 0), n=40, cap=False, bevel=.4); M.screw(f'RodScrew{k}', q + V((0, 16.4, 0)), (0, 1, 0), 3, turn=.6)
    z = h.z; plate('Crosshead', [(h.x - 4, z - 4), (h.x + 4, z - 4), (h.x + 4, z + 4), (h.x - 4, z + 4)], 4, 'Brass', at=(0, 11, 0), bevel=.6); bar('PistonRod', (h.x, 11, z), (h.x - 14, 11, z), 1.6, 'Polished')
    for e in (5.4, -5.4): bar(f'Slide{e}', (h.x + 7, 11, z + e), (h.x - 11, 11, z + e), 1.0, 'Nickel')
    lathe('Cylinder', [(-82.6, 0), (-82.6, 6), (-82.2, 6.9), (-80, 6.9), (-79.6, 6), (-71.4, 6), (-71, 6.9), (-69, 6.9), (-68.6, 0)], 'Brass', at=(0, 11, z), n=56, smooth=32)
    lathe('AxleBoss', [(8, 0), (8, 6), (12, 6), (13, 5), (13, 0)], 'Brass', at=hub, axis=(0, -1, 0), n=48, smooth=30); plate('Bridge', rounded([(-hx * 0 - 35.4, -4.6, 4), (-35.4, 4.6, 4), (-24, 3.4, 10), (0, 9.4, 8), (9, 0, 8), (0, -9.4, 8), (-24, -3.4, 10)]), 2.6, 'Nickel', at=hub + V((0, -11.4, 0)), bevel=.6); flush('BridgeScrew', hub + V((-31, -12.7, 0)), (0, -1, 0), 2.3); flush('AxleScrewR', hub + V((0, -13, 0)), (0, -1, 0), 3)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--form', required=True); p.add_argument('--out', required=True); p.add_argument('--shots', default='side,three,right,eye'); p.add_argument('--samples', type=int, default=12); p.add_argument('--scale', type=float, default=.5); a = p.parse_args(); F.FORM = a.form; F.WEEPS = [(-37, 8, -43), (-20, 8, -46), (2, 8, -36)] if a.form == 'side' else [(20, 8, -8), (-68, 8, -25)]; os.makedirs(a.out, exist_ok=True)
    was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), F.finishes()); parts, _ = T.build(globals()[a.form]); print(len(parts), 'parts'); T.studio(a.samples, (int(1800 * a.scale), int(1200 * a.scale)))
    cam = {'side': ((-.004, 1.0, -.050), (-.004, 0, -.050), 104), 'right': ((-.004, -1.0, -.050), (-.004, 0, -.050), 104), 'three': ((.34, .60, .12), (-.004, 0, -.046), 80), 'close': ((.10, .42, .06), (-.050, 0, -.022), 90), 'closer': ((.10, -.42, .06), (-.050, 0, -.022), 90), 'eye': ((-.34, .11, .13), (.01, 0, -.035), 58)}
    for s in a.shots.split(','): e, t, l = cam[s]; T.shoot(os.path.join(a.out, f'{a.form}_{s}.png'), e, t, lens=l)

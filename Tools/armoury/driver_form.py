"""Two ways to put the Driver's wheel inside a real revolver's outline. The outline is traced from the Webley in US patent 688,217 (1901),
at the scale driver_compare.py uses. dyl, 26 Dec, on the first rebuild: "doesnt look enough like the revolver."

    side   a normal seven-shot cylinder in the Webley's window; the seven-spoked wheel, its rod and its piston work on the frame's left side
    under  the wheel itself stands in the window, below the barrel, with its seven chambers laid along the rim, so the top one lines up with the bore

    python Tools/armoury/driver_form.py --form side|under --out DIR [--shots side,three,right,eye] [--samples 12] [--scale .5]
"""
import os, sys, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import pi, sin, cos, tau, radians, sqrt
import driver as D, driver_finish as F, starling as T, surfaces, sevenpenny_climb as K, sevenpenny as M
from driver import *

# What the hill climb may change (driver_climb.py). Fixed: 127 mm of barrel, seven shots, bone grip, steam wheel, a cylinder for .45.
P = dict(gauge=0, bore='oct', r0=11.4, r1=10.2, muzzle='cap', rib=1.0, lug='short', forge=0, belly=0, wheel=15.0, hub=(1066, 334), grip='webley', rake=0.0, length=1.0, bone='arc', guard='webley', hammer=1.0, sight='blade', back='web', sunk=0, blend=0, butt=.93, bed=0, aft=0.0, nose=0, edge=2.7, bow=0, flush=0)
def W(x, y, dx=0, dz=0): return (-55 - (x - 965) * .165 + dx, -(y - 97) * .165 + dz)      # the drawing's pixels to millimetres on our bore


def own(name):
    """Give every face of a cut part its own metal back."""
    q = bpy.data.objects[name].data; m = q.materials[0]; q.materials.clear(); q.materials.append(m); q.polygons.foreach_set('material_index', [0] * len(q.polygons))


def mat_(name): return bpy.data.materials[name]


def polish(name):
    f = bpy.data.objects[name]; w = f.modifiers.new('Even', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 100; bpy.context.view_layer.objects.active = f; bpy.ops.object.modifier_apply(modifier='Even')


def barrel(x0, front=127.0, x1=None):
    """Five inches of barrel under a full-length rib. oct: eight flats all the way. round: tapered and round. half: eight flats at the breech, round in front."""
    x1 = x1 or x0 + front; r0, r1, xm = P['r0'], P['r1'], x0 + front * .42; kind = P['bore']; at = lambda x: r0 + (r1 - r0) * (x - x0) / (x1 - x0)
    octo = lambda d, t: cos(pi / 8) / cos(((t + pi / 8) % (pi / 4)) - pi / 8)
    if kind == 'oct': octbarrel(x0, x1, r0, r1, 'BarrelSteel')
    else:
        q = [(x0, r0 - 1), (x0 + 1, r0)] + ([(xm - 5, at(xm) + .4), (xm - 4.99, at(xm) + .4), (xm - 1.6, at(xm) + .4), (xm, at(xm) - 1.2)] if kind == 'half' else []) + [(x, at(x) - (1.2 if kind == 'half' else 0)) for x in np.linspace(xm + 2, x1 - 1.2, 12)] + [(x1, at(x1) - (2.4 if kind == 'half' else 1.2)), (x1, 6.4), (x1 - 1.5, BORE), (x0, BORE)]
        lathe('Barrel', q, 'BarrelSteel', n=96, flute=(lambda d, t: octo(d, t) if kind == 'half' and d < xm - 4.995 else 1), cap=False, smooth=30); lathe('BoreLiner', [(x0, 0), (x0, BORE - .04), (x1 - 1, BORE - .04)], 'Bore', n=40, cap=False)
    top = lambda x: max(at(x), 0) + P['rib'] + (0 if kind != 'half' or x < xm else -.6); h0, h1 = max(12.4, top(x0)), top(x1)
    plate('Rib', [(x0, 6), (x1 - 1, 6), (x1 - 1, h1 - .8), (x1 - 2.4, h1), (x0, h0)], 7.0 if kind == 'oct' else 6.0, 'BarrelSteel', bevel=.6)
    m = at(x1) - (1.2 if kind == 'half' else 0)
    if P['muzzle'] == 'cap': lathe('Muzzle', [(x1 - 7, m - 1.2), (x1 - 7, m + .6), (x1 - 6.4, m + 1.2), (x1 - .8, m + 1.2), (x1 + .4, m + .2), (x1 + .4, 6.4), (x1 - 7, 6.4)], 'Brass', n=80, cap=False, smooth=30)
    elif P['muzzle'] == 'ring': lathe('Muzzle', [(x1 - 3.4, m - 1), (x1 - 3.4, m + .3), (x1 - 3, m + .7), (x1 - .6, m + .7), (x1 + .2, m), (x1 + .2, 6.6), (x1 - 3, 6.4)], 'Brass', n=80, cap=False, smooth=30)
    h = h1 - .6; q = [(x1 - 24, h), (x1 - 10, h), (x1 - 10, h + 6.6), (x1 - 11.4, h + 8.2), (x1 - 13.4, h + 8.2)] + [(x1 - 13.4 - 10 * sin(t), h + 8.2 * cos(t)) for t in np.linspace(.3, 1.5, 8)]
    if P['sight'] == 'ramp': q = [(x1 - 30, h), (x1 - 7, h), (x1 - 7, h + 1.6), (x1 - 9.4, h + 6.8), (x1 - 11, h + 7.4), (x1 - 13, h + 6.8), (x1 - 20, h + 2.8)]
    plate('FrontSight', q, 2.6, 'Blackened', bevel=.3); flush('SightPin', (x1 - 14, 1.2, h + 2.6), (0, 1, 0), 1.0, turn=.3)


def hammer(dx, dz):
    p = [(1028, 70), (1034, 34), (1046, 24), (1056, 34), (1064, 66), (1082, 94), (1110, 110), (1146, 114), (1178, 104), (1204, 104), (1214, 114), (1200, 124), (1168, 136), (1130, 144), (1100, 156), (1084, 182), (1082, 220), (1092, 262), (1052, 262), (1042, 200), (1032, 130)]
    if P['hammer'] == 'webley': p = [(1028, 70), (1034, 34), (1046, 24), (1058, 36), (1070, 68), (1092, 98), (1124, 116), (1160, 110), (1192, 98), (1216, 105), (1225, 120), (1206, 121), (1178, 130), (1148, 146), (1122, 168), (1106, 200), (1104, 232), (1108, 262), (1052, 262), (1042, 200), (1032, 130)]
    if P['hammer'] == 'deep': p = [(1028, 70), (1034, 34), (1046, 24), (1058, 34), (1072, 62), (1098, 88), (1136, 98), (1176, 88), (1212, 78), (1240, 84), (1256, 100), (1248, 110), (1222, 108), (1190, 122), (1160, 144), (1136, 172), (1122, 206), (1116, 240), (1108, 262), (1052, 262), (1042, 200), (1032, 130)]
    if P['hammer'] == 'flick': p = [(1028, 70), (1034, 34), (1046, 24), (1058, 34), (1070, 64), (1090, 98), (1122, 122), (1160, 128), (1196, 114), (1224, 94), (1244, 92), (1254, 104), (1242, 118), (1212, 134), (1176, 152), (1138, 160), (1110, 176), (1096, 204), (1098, 236), (1104, 262), (1052, 262), (1042, 200), (1032, 130)]
    if P['hammer'] == 'breast': p = [(1028, 70), (1034, 34), (1046, 24), (1060, 32), (1076, 58), (1098, 90), (1130, 112), (1164, 118), (1198, 106), (1226, 88), (1246, 87), (1256, 100), (1244, 117), (1214, 138), (1180, 162), (1148, 178), (1126, 202), (1118, 236), (1112, 262), (1052, 262), (1042, 200), (1032, 130)]
    if P['hammer'] == 'crescent': p = [(1028, 70), (1034, 34), (1046, 24), (1060, 32), (1074, 60), (1090, 92), (1116, 116), (1150, 122), (1182, 110), (1208, 92), (1230, 86), (1246, 96), (1250, 110), (1236, 111), (1216, 118), (1188, 136), (1152, 150), (1118, 156), (1096, 172), (1086, 200), (1088, 236), (1096, 262), (1052, 262), (1042, 200), (1032, 130)]
    k_ = 1 if isinstance(P['hammer'], str) else P['hammer']; was = made(); plate('Hammer', smoothloop([W(1050 + (x - 1050) * (k_ if x > 1050 else 1), 262 + (y - 262) * (1 + (k_ - 1) * .35), dx, dz) for x, y in p], 4), 7.0, 'Steel', bevel=1.3, seg=4, smooth=50)
    for k in range(5): a, b = V((*W(1050 + (114 + 8 * k) * k_, 262 - (153, 156, 157.6, 158.6, 159)[k] * (1 + (k_ - 1) * .35), dx, dz), 0)), 0; isinstance(P['hammer'], str) or bar(f'Chequer{k}', (a.x, -3.2, a.y + .1), (a.x, 3.2, a.y + .1), .55, 'Steel')
    of('hammer', was); c = W(1072, 236, dx, dz); return c


def grip_lines(dx=0, dz=0):
    """Front and back edges of the grip, for the bone and for the frame that has to meet it."""
    w = lambda *q: [W(x, y, dx, dz) for x, y in q]
    K.GRIPS['webley'] = (w((1026, 468), (1070, 520), (1100, 585), (1122, 680), (1136, 790), (1143, 880)), w((1300, 335), (1262, 380), (1254, 425), (1272, 500), (1318, 595), (1356, 685), (1382, 785), (1389, 880)), [8.2, 10.6, 14.6, 15.8, 15.4, 16.4])
    if P['grip'] != 'webley':                                   # flare: narrow waist under the bone, swelling to a wide heel, front edge with a finger hollow; plow: the big army butt
        K.GRIPS['webley'] = {'slim': (w((1026, 468), (1070, 520), (1102, 585), (1126, 680), (1144, 790), (1156, 880)), w((1300, 335), (1262, 380), (1254, 425), (1276, 500), (1325, 595), (1357, 685), (1367, 785), (1360, 880)), [8.2, 10.6, 14.6, 15.8, 15.2, 15.4]),
                             'mid': (w((1026, 468), (1070, 520), (1101, 585), (1124, 680), (1140, 790), (1149, 880)), w((1300, 335), (1262, 380), (1254, 425), (1276, 500), (1323, 595), (1359, 685), (1377, 785), (1377, 880)), [8.2, 10.6, 14.6, 15.8, 15.3, 15.9]),
                             'flare': (w((1026, 468), (1072, 516), (1118, 580), (1146, 660), (1150, 760), (1130, 862)), w((1300, 335), (1258, 384), (1256, 432), (1286, 510), (1338, 600), (1380, 690), (1408, 780), (1424, 866)), [8.2, 10.4, 13.6, 15.4, 15.8, 17.4]),
                             'bird': (w((1026, 468), (1072, 514), (1114, 580), (1146, 655), (1186, 725), (1236, 772)), w((1300, 335), (1262, 382), (1256, 430), (1284, 508), (1338, 592), (1378, 672), (1386, 744), (1352, 806)), [8.2, 10.6, 14.4, 16.0, 15.6, 13.0]),
                             'plow': (w((1026, 468), (1078, 512), (1126, 580), (1164, 668), (1192, 770), (1206, 850)), w((1300, 335), (1262, 382), (1262, 430), (1300, 508), (1356, 596), (1402, 684), (1438, 776), (1456, 850)), [8.2, 10.6, 14.0, 15.6, 15.8, 16.8])}[P['grip']]
    if P['bone'] != 'arc': q = K.GRIPS['webley']; K.GRIPS['webley'] = (q[0], q[1], [9.6, 11.4] + q[2][2:])
    if P['back'] != 'web': f_, b_, t_ = K.GRIPS['webley']; K.GRIPS['webley'] = (f_, [W(*((1262, 372) if P['flush'] else (1268, 368)), dx, dz)] + b_[1:], t_)      # no horn: the backstrap starts inside the forging
    if P['rake'] or P['length'] != 1: o = W(1160, 400, dx, dz); K.GRIPS['webley'] = tuple([(x + (z - o[1]) * P['rake'] * min(1, max(0, (o[1] - z) / 20)), o[1] + (z - o[1]) * (P['length'] if z < o[1] else 1)) for x, z in e] for e in K.GRIPS['webley'][:2]) + (K.GRIPS['webley'][2],)
    f, b, _ = K.GRIPS['webley']; return K.curve(f, np.linspace(0, 1, 60)), K.curve(b, np.linspace(0, 1, 60))


def follow(line, side, y0, y1, n=6):
    """Points along the outside of a strap between two heights of the drawing, in its pixels, so that frame and strap share one edge."""
    P_ = np.array(line); t = np.gradient(P_, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; o = P_ + np.c_[t[:, 1], -t[:, 0]] * P['edge'] * side; q = [(965 - (x + 55) / .165, 97 - z / .165) for x, z in o]
    y = [k[1] for k in q]; return [(float(np.interp(v, y, [k[0] for k in q])), v, 0) for v in np.linspace(y0, y1, n)]


def stock(dx, dz):
    """Grip, guard and trigger straight from the drawing."""
    w = lambda *q: [W(x, y, dx, dz) for x, y in q]
    grip_lines(dx, dz)
    K.G.clear(); K.G.update(steam='', grip='webley', butt=P['butt'], grip_mat='OldBone', lanyard=1); K.grip()
    for n in ('StrapFront', 'StrapBack'): K.swap(n, 'Iron')
    if P['bone'] == 'inlet':                                    # the frame's metal runs round the bone down to the cap, so the cap is as wide as the frame
        f, b, _ = K.GRIPS['webley']; u = V((b[-1][0] - f[-1][0], 0, b[-1][1] - f[-1][1])).normalized()
        for n in ('ButtCap', 'ButtBand'):
            vs = bpy.data.objects[n].data.vertices; d = [v.co.dot(u) for v in vs]; c = (max(d) + min(d)) / 2; h = (max(d) - min(d)) / 2
            for v, q in zip(vs, d): v.co += u * (q - c) * (P['edge'] - .6) * .001 / h
        [bpy.data.objects.remove(bpy.data.objects[n]) for n in ('StrapFront', 'StrapBack')]
    if P['bone'] == 'ring': cut(bpy.data.objects['GripBone'], [rod(tuple(WHEEL), (0, 1, 0), P['wheel'] + 7.4, -30, 30, 160), box(-160, 0, -30, 30, W(0, 402)[1], 60)], .4, 2, 60)       # the bone's top edge is an arc round the wheel's ring
    elif P['bone'] in ('dome', 'inlet'): cut(bpy.data.objects['GripBone'], [plate('Cutter', [W(x, (482 if P['edge'] > 1.8 else 468) + .0026 * (x - (1150 if P['edge'] > 1.8 else 1162)) ** 2, dx, dz) for x in np.linspace(1010, 1290, 60)] + [W(1290, 300, dx, dz), W(1010, 300, dx, dz)], 60, 'Ink')], .4, 2, 60)
    elif P['bone'] == 'crown': cut(bpy.data.objects['GripBone'], [rod((W(1120, 0)[0], 0, W(0, 250)[1]), (0, 1, 0), 245 * .165, -30, 30, 200)], .4, 2, 60)      # one long arc from strap to strap
    else: c = V((*W(1192, 606, dx, dz), 0)); r = 170 * .165; top = [(c.x + r * cos(t), c.y + r * sin(t)) for t in np.linspace(radians(200), radians(-20), 40)]; cut(bpy.data.objects['GripBone'], [plate('Cutter', top + [(c.x + 60, top[-1][1]), (c.x + 60, 60), (c.x - 60, 60), (c.x - 60, top[0][1])], 60, 'Ink')], .4, 2, 60)
    own('GripBone')
    if P['guard'] == 'oval': strap('Guard', w((742, 380), (736, 430), (744, 500), (784, 562), (850, 586), (922, 566), (968, 510), *(((1004, 484), (1054, 484)) if P['blend'] else ((1000, 468),))), 'Iron')
    else: strap('Guard', w((756, 380), (752, 430), (758, 490), (790, 540), (850, 562), (912, 548), (950, 500), *(((984, 476), (1018, 462), (1050, 440)) if P['bow'] else ((990, 474), (1046, 474)) if P['blend'] else ((985, 462),))), 'Iron')
    was = made(); t = w((840, 385), (905, 392), (930, 430), (932, 470), (912, 515), (882, 522), (861, 527), (858, 522), (872, 511), (888, 498), (890, 468), (876, 436), (848, 412)); t = w((840, 385), (908, 392), (932, 428), (934, 466), (918, 500), (892, 519), (866, 527), (857, 521), (861, 512), (880, 500), (892, 478), (892, 450), (878, 424), (848, 404)) if P['bow'] == 1 else w((832, 385), (908, 392), (934, 428), (936, 466), (920, 500), (896, 520), (872, 529), (859, 527), (857, 515), (872, 502), (884, 480), (884, 452), (868, 424), (838, 402)) if P['bow'] else t; plate('Trigger', smoothloop(t, 5), 6.4, 'Steel', bevel=1.3, seg=4, smooth=50); of('trigger', was)


DIAL_, FACE_ = V((-61.5, 19.6, -19.5)), V((-.42, .88, .22)).normalized()      # the pressure gauge
AX, ORBIT = -15.0, 15.0                                          # the cylinder's axis, and its chambers' circle: the top chamber is on the bore
WHEEL, CRANK, ROD_, HEAD_Z, REST = V((*W(*P['hub']), 0)).xzy, 5.0, 37.0, W(0, 358)[1], radians(-20)      # the crank rests just past its front end, so the steam has almost the whole stroke to push
HINGE, HAM, TRIG = V((*W(676, 297), 0)).xzy, V((*W(1072, 236), 0)).xzy, V((*W(872, 402), 0)).xzy
def pin_(t): return WHEEL + e_(REST - tau * t) * CRANK
def head_(t): q = pin_(t); return V((q.x + sqrt(ROD_ ** 2 - (q.z - HEAD_Z) ** 2), 0, HEAD_Z))


def engine(r=None):
    """The Driver's wheel, small, on the frame's side: seven copper spokes, nickel tyre, red rod, brass cylinder. One stroke and its return turn it once."""
    r = r or P['wheel']; y = 10.6 - 2.2 * P['sunk']; h = WHEEL; q = dict(at=h, axis=(0, 1, 0)); was = made()
    lathe('Tyre', [(y - 1.9, r - 1.6), (y - 1.9, r), (y + 1.6, r), (y + 1.9, r + .7), (y + 2.2, r), (y + 2.2, r - 1.6)], 'Nickel', n=96, cap=False, smooth=35, **q); lathe('WheelHub', [(y - 2.4, 0), (y - 2.4, 4.2), (y + 2.0, 4.2), (y + 2.4, 3.6), (y + 2.4, 0)], 'Brass', n=48, smooth=35, **q)
    for i in range(7): e = e_(STEP * i + .2); bar(f'Arm{i}', h + e * 3.4 + V((0, y, 0)), h + e * (r - 1) + V((0, y, 0)), 1.45, 'Copper')
    a = REST; p_ = pin_(0); plate('Weight', crescent((h.x, h.z), r * .62, r - 1.2, degrees_(a + pi) - 38, degrees_(a + pi) + 38, 20), 3.4, 'Brass', at=(0, y, 0), bevel=.4); plate('CrankWeb', [(-3, -2.4), (CRANK, -2.4), (CRANK + 1.6, 0), (CRANK, 2.4), (-3, 2.4)], 1.4, 'Nickel', at=h + V((0, y + 2.2, 0)), u=e_(a), v=V((-sin(a), 0, cos(a))), bevel=.3)
    lathe('CrankPin', [(y, 2.0), (y + 6.6, 2.0), (y + 6.8, 0)], 'Polished', at=p_, axis=(0, 1, 0), n=28); of('wheel', was)
    hd = head_(0); d = (hd - p_).normalized(); n = V((-d.z, 0, d.x)); L = ROD_; y_ = y + 1.7
    was = made(); plate('Rod', [(3, -2), (L * .5, -2.5), (L - 3, -1.8), (L - 3, 1.8), (L * .5, 2.5), (3, 2)], 2.2, 'Nickel', at=p_ + V((0, y + 4.9, 0)), u=d, v=n, bevel=.4); plate('RodFlute', [(5.6, -.8), (L * .5, -1.3), (L - 5.6, -.8), (L - 5.6, .8), (L * .5, 1.3), (5.6, .8)], .5, 'Red', at=p_ + V((0, y + 6.0, 0)), u=d, v=n)
    for k, x in (('A', p_), ('B', hd)): lathe(f'RodEye{k}', [(y + 3.6, 2.1), (y + 3.6, 3.7), (y + 6.3, 3.7), (y + 6.3, 2.1)], 'Brass', at=x, axis=(0, 1, 0), n=40, cap=False, bevel=.3); M.screw(f'RodScrew{k}', x + V((0, y + 6.9, 0)), (0, 1, 0), 2.7, turn=.5)
    of('rod', was); was = made(); z = HEAD_Z; c_ = 2.9 if P['bed'] > 1 else 3.5
    plate('Crosshead', [(hd.x - 3, z - c_), (hd.x + 3, z - c_), (hd.x + 3, z + c_), (hd.x - 3, z + c_)], 3.0, 'Brass', at=(0, y_, 0), bevel=.5); bar('HeadPin', hd + V((0, y_, 0)), hd + V((0, y + 6.4, 0)), 2.0, 'Polished'); bar('PistonRod', (hd.x + 2, y_, z), (hd.x + 13, y_, z), 1.5, 'Polished'); of('piston', was)
    sh = P['aft']; e_s = 4.0 if P['bed'] > 1 else 4.7; lathe('EngineCylinder', [(-26, 0), (-26, 5.6), (-25.6, 6.4), (-23.6, 6.4), (-23.2, 5.6), (-13.4, 5.6), (-13, 6.4), (-11.2, 6.4), (-10.8, 5.6), (-10.8, 0)], 'Brass', at=(-sh, y_, z), n=56, smooth=32)
    for e in (e_s, -e_s): bar(f'Slide{e}', (-26 - sh, y_, z + e), (-44.6 - sh, y_, z + e), .9, 'Nickel')
    plate('SlideFoot', [(-45.6, z - 5.4), (-43.9, z - 5.4), (-43.9, z + 5), (-45.6, z + 5)], 5.6, 'Brass', at=(-sh, y, 0), bevel=.4); P['sunk'] or plate('Saddle', rounded([(-14.6, z - 5, 2), (-25.4, z - 5, 2), (-25.4, z + 5, 2), (-14.6, z + 5, 2)]), 2.2, 'Brass', at=(0, 8.6, 0), bevel=.3)
    lathe('Exhaust', [(0, 2.2), (2.6, 1.9), (3.4, 2.6), (4.0, 2.6), (4.0, 1.7)], 'Copper', at=(-19.8 - sh, y + 2.4, z - 5.2), axis=(.2, .3, -1), n=28, cap=False)


def degrees_(a): return a * 180 / pi


def side():
    dx = dz = 0; ax, R, x0, x1 = AX, 21.9, -53.0, -18.0; w = lambda *q: [(*W(x, y), r) for x, y, r in q]
    # Lower frame: belly, recoil shield and tang are one forging; the barrel group closes the window above it, as on the Webley
    GF, GB = grip_lines(); foot = 400 + 390 * P['length'] / .88                       # the frame runs down to the cap, however long the grip is
    out = w((962, 58, 0), (1030, 58, 3), *{'web': ((1046, 150, 30), (1110, 262, 30), (1196, 312, 20), (1312, 322, 2), (1262, 384, 14), (1256, 440, 10)), 'swept': ((1056, 128, 24), (1150, 236, 60), (1236, 296, 40), (1290, 322, 5), (1268, 366, 16), (1256, 440, 14)), 'sweep': ((1050, 108, 20), (1162, 238, 130), (1290, 327, 4), (1270, 366, 14), (1246, 440, 8)), 'hug': ((1048, 104, 20), (1088, 186, 40), (1150, 206, 30), (1204, 254, 40), (1236, 304, 34), (1292, 326, 4), (1274, 366, 18), (1246, 440, 8)), 'soft': ((1048, 104, 20), (1088, 186, 40), (1150, 206, 30), (1206, 254, 44), (1238, 306, 36), (1286, 334, 9), (1246, 440, 8)), 'crest': ((1048, 104, 20), (1092, 190, 40), (1160, 211, 40), (1218, 262, 46), (1242, 314, 24), (1303, 330, 4), (1262, 388, 50), (1246, 440, 8)), 'calm': ((1048, 104, 20), (1100, 194, 50), (1174, 210, 56), (1244, 262, 60), (1276, 338, 26), (1246, 440, 8)), 'saddle': ((1048, 104, 20), (1100, 194, 50), (1174, 210, 56), (1240, 260, 56), (1268, 334, 30), (1238, 404, 60), (1246, 440, 8)), 'seat': ((1048, 104, 20), (1100, 192, 50), (1166, 204, 60), (1228, 262, 60), (1238, 350, 40), (1266, 396, 5), (1242, 436, 34), (1246, 440, 8)), 'long': ((1048, 104, 20), (1100, 190, 50), (1178, 206, 66), (1246, 272, 70), (1243, 420, 130), (1246, 440, 8)), 'trim': ((1048, 104, 20), (1094, 186, 50), (1160, 206, 58), (1226, 276, 66), (1234, 418, 130), (1246, 440, 8)), 'arc': ((1048, 90, 8), (1122, 168, 100), (1206, 252, 70), (1244, 314, 26), (1298, 332, 4), (1272, 376, 26), (1246, 440, 8)), 'horn': ((1048, 104, 20), (1090, 180, 50), (1168, 222, 60), (1222, 292, 50), (1306, 322, 3), (1268, 372, 22), (1246, 440, 8)), 'scurve': ((1052, 116, 20), (1112, 232, 70), (1206, 306, 60), (1280, 338, 14), (1270, 388, 18), (1256, 440, 14)), 'hump': ((1056, 128, 24), (1136, 226, 40), (1214, 268, 30), (1284, 300, 9), (1282, 344, 9), (1256, 440, 20))}[P['back']][:-1 if P['flush'] else None], *((*((*follow(GB, 1, 400, 529, 9), (1236, 560, 0), (1110, 530, 0), *follow(GF, -1, 508, 494, 3)) if P['bone'] == 'dome' else (*follow(GB, 1, 500 if P['back'] in ('trim', 'saddle', 'seat', 'long') else 446 if P['back'] in ('crest', 'calm') else 400, foot, 26), *follow(GF, -1, foot, 494, 20)) if P['bone'] == 'inlet' else (*follow(GB, 1, 400, 452), (1236, 462, 0), (1100, 494, 0), *follow(GF, -1, 487, 478, 2))),) if P['flush'] else ((1300, 545, 2), (1120, 600, 2)) if P['bone'] == 'arc' else ((1272, 505, 2), (1092, 545, 2)) if P['bone'] == 'ring' else ((1244, 500, 2), (1100, 505, 2))), (1020, 474, 30 if P['bow'] else 16) if P['bone'] in ('dome', 'inlet') else (1028, 470, 10), (985, 462, 14), *(((900, 430, 30), (752, 434, 26), (686, 414, 34)) if P['nose'] == 4 else ((900, 430, 30), (752, 424, 30), (690, 407, 28)) if P['nose'] == 3 else ((900, 430, 30), (752, 424, 24), (668, 404, 40), (626, 344, 12)) if P['nose'] == 2 else ((900, 430, 30), (752, 420, 30), (690, 408, 12)) if P['nose'] else ((900, 428, 30), (740, 412, 8), (686, 402, 5)) if P['bed'] else ((880, 405, 40), (750, 392, 6), (700, 390, 3)))) + [(x, z, 0) for x, z in arc((HINGE.x, HINGE.z), 9.8, -8 if P['nose'] == 2 else -34 if P['nose'] else -80, 128, 36)] + w((737, 330, 3), (962, 330, 3))
    f = plate('Frame', rounded(out), WIDE, 'Iron', bevel=1.4, seg=4, smooth=40); cut(f, [rod(tuple(HINGE), (0, 1, 0), 12.6, -3.8, 3.8, 90), box(*sorted((W(1022, 0)[0], W(1190, 0)[0])), -3.9, 3.9, -33, 30), box(*sorted((W(824, 0)[0], W(952, 0)[0])), -3.8, 3.8, -80, W(0, 366)[1])], .4, 3, 40); own('Frame')
    y = 10.6 - 2.2 * P['sunk']; rr = P['wheel'] + 1.3; lip = min(10.9, y + 3.0); sh = P['aft']
    if P['sunk']:                                               # the wheel runs in a round well with a raised lip, the steam cylinder in a boss of the same forging
        cut(f, [rod(tuple(WHEEL), (0, 1, 0), rr, y - 2.7, 40, 90)], .3); own('Frame'); lathe('Well', [(y - 3.4, rr), (lip - .5, rr), (lip, rr + .5), (lip, rr + 1.7), (lip - .7, rr + 2.5), (6.5, rr + 3.1), (y - 3.4, rr + 3.1)], 'Iron', at=WHEEL, axis=(0, 1, 0), n=120, cap=False, smooth=40)
        if P['bed'] < 3: lathe('Boss', [(-29, 0), (-28, 5.4), (-26.4, 7.4), (-15.4, 7.6), (-13.2, 6.4), (-12.4, 0)] if not P['bed'] else [(-23.4, 5.4), (-23.4, 6.9), (-22.8, 7.5), (-17.2, 7.5), (-16.6, 6.9), (-16.6, 5.4)], 'Iron', at=(0, 7.6 if P['bed'] else 6.2, HEAD_Z), n=64, smooth=60)
        if P['bed']: cut(f, [box(-46.4 - sh, -26 if P['bed'] < 3 else -14 - sh, y - .6 if P['bed'] > 1 else 6.6, 20, HEAD_Z - 6.4, HEAD_Z + 6.4)], .3); own('Frame')
        if P['bed'] > 1: z = HEAD_Z; far = min(-50 - sh, WHEEL.x + rr); q = plate('Rail', rounded([(-12.2 - sh, z - 8.0, 3), (far, z - 8.0, 3), (far, z + 6.0, 3), (-12.2 - sh, z + 6.0, 3)]), 3.1, 'Iron', at=(0, 8.45, 0)); cut(q, [box(-47 - sh, -14 - sh, 0, 20, z - 6.4, z + 5.1), rod(tuple(WHEEL), (0, 1, 0), rr + 1.6, 0, 20, 90)], .5, 3); own('Rail')       # a raised border round the piston's trough, running into the wheel's ring
    if P['forge']:                                              # seen from above the forging is widest at the shield and thins to the tang, with its long edges broken wide
        q = [(12, 7.2), (-14, 8), (-60, 8), (-74, 7.4), (-92, 6.0), (-125, 5.2)]; tl = plate('Cutter', [(x, -y) for x, y in q[::-1]] + [(x, y) for x, y in q], 200, 'Ink', at=(0, 0, -40), u=(1, 0, 0), v=(0, 1, 0)); cut(f, [tl], 1.0, 4, 45, 'INTERSECT'); own('Frame')
    polish('Frame')
    lathe('Shield', [(-54.5, 0), (-54.5, R - .6), (-55.2, R + .4), (-57, R + .4), (-61, R - 2.6), (-65.5, R - 10), (-66.5, 8), (-66.5, 0)], 'Iron', at=(0, 0, ax), n=120, smooth=50); cut(bpy.data.objects['Shield'], [box(-90, -40, -40, 40, 7.0, 60), box(-90, -40, -40, 40, -80, W(0, 334)[1]), box(-90, W(1022, 0)[0], -3.9, 3.9, -40, 40), rod(tuple(WHEEL), (0, 1, 0), rr + (1.2 if P['sunk'] else .9), y - 3.4 if P['sunk'] else 8.0, 40, 90)], .5, 3, 45); own('Shield')
    was = made(); up = w((988, 23, 1), (988, 46, 1), (736, 46, 2), (730, 52, 1), (730, 252, 2), *(((617, 297, 0), (612, 236, 60), (490, 180, 120), (300, 164, 60), (170, 156, 10), (160, 97, 0)) if P['nose'] >= 3 else ((614, 280, 0), (604, 222, 44), (500, 184, 110), (300, 164, 60), (170, 156, 10), (160, 97, 0)) if P['nose'] == 2 else ((612, 268, 0), (590, 234, 36), (470, 178, 110), (300, 163, 60), (170, 156, 10), (160, 97, 0)) if P['nose'] else ((640, 262, 10), *{'short': ((590, 236, 30), (520, 162, 40), (440, 150, 0), (440, 97, 0)), 'long': ((600, 240, 26), (500, 186, 70), (300, 163, 90), (170, 156, 10), (160, 97, 0)), 'full': ((612, 244, 2), (548, 184, 12), (110, 172, 4), (78, 120, 2), (78, 97, 0))}[P['lug']])), (690, 97, 0), (690, 23, 6)); lug = plate('BarrelLug', rounded(up), 14.0 if P['lug'] == 'short' else 12.0, 'BarrelSteel', bevel=1.0, seg=3, smooth=40); cut(lug, [rod(tuple(HINGE), (0, 1, 0), 10.3, -9, 9, 120)], .3); own('BarrelLug')
    plate('Knuckle', [(HINGE.x - 7.4, -22), (HINGE.x - 8.6, HINGE.z + 3)] + arc((HINGE.x, HINGE.z), 9.2, 190, 350, 24) + [(HINGE.x + 8.6, HINGE.z + 3), (HINGE.x + 7.4, -22)], 7.0, 'BarrelSteel', bevel=.5)
    barrel(-17.6); of('top', was)
    c = W(676, 297); lathe('Hinge', [(-9.2, 0), (-9.2, 5.6), (9.2, 5.6), (9.2, 0)], 'Iron', at=(c[0], 0, c[1]), axis=(0, 1, 0), n=64, bevel=.6)
    for y in (1, -1): flush(f'HingeScrew{y}', (c[0], y * 9.2, c[1]), (0, y, 0), 3.6, turn=.4)
    was = made(); drum(x0, x1, ax, R, 'HotCopper', orbit=ORBIT, r=5.9)
    lathe('Ratchet', [(x0 - .7, 0), (x0 - .7, 7.6), (x0 + .5, 7.6), (x0 + .5, 0)], 'Steel', at=(0, 0, ax), n=126, flute=lambda d, t: 1 - .16 * ((t / tau * 7) % 1), smooth=20); of('cylinder', was); was = made()
    for i in range(7): a = STEP * i; at = (0, ORBIT * sin(a), ax + ORBIT * cos(a)); lathe(f'Charge{i}', [(x0 - .8, 0), (x0 - .8, 3.2), (x0 - .5, 3.4), (x0 - .8, 3.6), (x0 - .8, 5.8), (x0 - .4, 6.2), (x0 - .05, 6.2), (x0 - .05, 5.6), (x0 + 20, 5.5), (x0 + 20, 0)], 'Brass', at=at, n=40, smooth=30)
    of('charges', was)
    for o in bpy.data.objects:
        if o.name.startswith('Face'): o.data.materials[0] = mat_('Well')                                # dark glass; the water stands in front of it
    # latch over the strap's end carries the rear notch
    z = W(0, 26)[1]; plate('Latch', rounded([(-68.4, z - 7, 1), (-59.4, z - 7, 1), (-59.4, z + 1.4, 2), (-68.4, z + 1.4, 2)]), 18.4, 'Iron', bevel=.7); cut(bpy.data.objects['Latch'], [box(-80, -64.4, -3.9, 3.9, -10, 40)], .3); own('Latch'); plate('RearSight', [(-6.0, 0), (6.0, 0), (5.4, 6.0), (4.6, 6.6), (1.3, 6.6), (1.3, 3.8), (-1.3, 3.8), (-1.3, 6.6), (-4.6, 6.6), (-5.4, 6.0)], 4, 'Blackened', at=(-63, 0, z + 1), u=(0, 1, 0), bevel=.3)
    plate('LatchLever', smoothloop([(-61, z - 4), (-67, z - 4), (-69.5, z - 14), (-72, z - 25), (-69, z - 27), (-65.6, z - 17), (-61, z - 9)], 5), 2.6, 'Nickel', at=(0, 10.4, 0), bevel=.6); flush('LatchScrew', (-64, 11.7, z - 7), (0, 1, 0), 2.1, turn=1)
    hammer(0, 0); stock(0, 0)
    engine()
    if P['gauge']:                                              # reads the top chamber; its face leans back and up towards the shooter. 240 degrees for 200 bar, red from 170
        was = made(); s = .66; gauge(DIAL_, FACE_, s, -120); f = FACE_; lathe('GaugeNeck', [(-9, 3.4), (-3, 3.4)], 'Brass', at=DIAL_, axis=f, n=40)
        t = radians(-120 + 1.2 * 58); up_ = (V((0, 0, 1)) - f * f.z).normalized(); rt = up_.cross(f).normalized(); d = up_ * cos(t) + rt * sin(t); q = lambda k: DIAL_ + f * 1.22 * s + d * k * s; tube('GaugeMark', [q(7.25), q(8.3)], .5 * s, 'Red', n=6)      # 58 bar: from here the shot turns its own cylinder
        of('frame', was)
        for n in ('Needle', 'GaugeHub'): bpy.data.objects[n]['bone'] = 'needle'
    plate('SidePlate', rounded([(-58, -37.6, 3), (-73, -30, 4), (-88, -39, 5), (-92, -50, 5), (-80, -57, 6), (-62, -52, 4)]), .9, 'Iron', at=(0, -8.1, 0), bevel=.35)
    for k, (x, y) in enumerate(((-63, -41), (-87, -45), (-66, -50.4))): flush(f'PlateScrew{k}', (x, -8.55, y), (0, -1, 0), 2.2, turn=.4 + k)


def pose_side(turn=0.0, step=0.0, pull=0.0, cock=0.0, open_=0.0, eject=0.0, bar=0.0):
    """turn: 0 to 1, one stroke of the piston and its return, one turn of the wheel. step: chambers moved on. pull, cock: 0 to 1, trigger and hammer.
    open_: 0 to 1, barrel and cylinder tipped down on the hinge. eject: mm the seven charges stand out of the cylinder. bar: what the gauge shows."""
    T_ = lambda v: Matrix.Translation(v * .001); about = lambda p, a, ax=(0, 1, 0): T_(p) @ Matrix.Rotation(a, 4, V(ax)) @ T_(-p)
    ang = lambda t: (lambda d: np.arctan2(d.z, d.x))(head_(t) - pin_(t)); top = about(HINGE, radians(72) * open_); cyl = top @ about(V((0, 0, AX)), -step * STEP, (1, 0, 0))
    M_ = {'wheel': about(WHEEL, tau * turn), 'rod': T_(pin_(turn) - pin_(0)) @ about(pin_(0), -(ang(turn) - ang(0))), 'piston': T_(head_(turn) - head_(0)), 'top': top, 'cylinder': cyl, 'charges': cyl @ T_(V((-eject, 0, 0))),
          'hammer': about(HAM, -radians(33) * cock), 'trigger': about(TRIG, radians(9.5) * pull), 'needle': about(DIAL_, -radians(1.2 * bar), FACE_)}
    for o in bpy.data.objects:
        if o.type == 'MESH': o.matrix_world = M_.get(o.get('bone', 'frame'), Matrix())
    bpy.context.view_layer.update()


def stepped(t): x = min(1.0, t * 360 / 160); return x - sin(tau * x) / tau                 # how far the cylinder has moved when the wheel has made t of a turn: driver_form_steam.shares
CHAMBER = -1                                                    # +1 or -1: the way round the cylinder the shots go, as a window's angle from the top counts
RUNS = {'gauge': [dict(bar=t, cock=t / 200, pull=t / 200) for t in np.linspace(0, 200, 11)], 'turn': [dict(turn=t, step=stepped(t)) for t in np.linspace(0, 1, 25)], 'shot': [dict(pull=t, cock=t) for t in np.linspace(0, 1, 9)], 'open': [dict(open_=t) for t in np.r_[np.linspace(0, .15, 9), np.linspace(.2, 1, 12)]], 'eject': [dict(open_=1, eject=t) for t in np.linspace(0, 24, 7)]}
JOINED = [{'Rod', 'CrankPin'}, {'CrankPin', 'RodEyeA'}, {'CrankPin', 'RodScrewA'}, {'HeadPin', 'RodEyeB'}, {'HeadPin', 'RodScrewB'}, {'PistonRod', 'EngineCylinder'}, {'Knuckle', 'Hinge'}]      # parts that run inside each other by design


def crossings_side(run):
    """Parts of different moving groups that pass through each other anywhere in a movement."""
    from mathutils.bvhtree import BVHTree
    O = [o for o in bpy.data.objects if o.type == 'MESH']; local = {}; bad = {}
    for o in O: o.data.calc_loop_triangles(); local[o.name] = (np.array([v.co for v in o.data.vertices]) * 1000, [tuple(t.vertices) for t in o.data.loop_triangles])
    cache = {}
    for st in RUNS[run]:
        pose_side(**st); T_ = {}
        for o in O:
            m = np.array(o.matrix_world); key = (o.name, m.round(7).tobytes())
            if key not in cache: c = local[o.name][0] @ m[:3, :3].T + m[:3, 3] * 1000; cache[key] = (BVHTree.FromPolygons(c.tolist(), local[o.name][1]), c.min(0), c.max(0))
            T_[o.name] = cache[key]
        for i, a in enumerate(O):
            for b in O[i + 1:]:
                if a.get('bone', 'frame') == b.get('bone', 'frame') or {a.get('bone', 'frame'), b.get('bone', 'frame')} == {'grip', 'frame'} or {a.name, b.name} in JOINED or {a.get('bone'), b.get('bone')} == {'cylinder', 'charges'}: continue
                A, B = T_[a.name], T_[b.name]
                if (A[1] > B[2]).any() or (B[1] > A[2]).any(): continue
                n = len(A[0].overlap(B[0]))
                if n: q = bad.setdefault((a.name, b.name), [0, 0]); q[0] = max(q[0], n); q[1] += 1
    return bad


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


def genes(d):
    """Take a variant's choices. The wheel's hub moves the engine with it."""
    global WHEEL
    P.update(d); WHEEL = V((*W(*P['hub']), 0)).xzy


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--form', required=True); p.add_argument('--out', required=True); p.add_argument('--genes', default='{}'); p.add_argument('--name', default=''); p.add_argument('--check', default=''); p.add_argument('--state', default=''); p.add_argument('--shots', default='side,three,right,eye'); p.add_argument('--samples', type=int, default=12); p.add_argument('--scale', type=float, default=.5); a = p.parse_args(); F.FORM = a.form; F.WEEPS = [(-37, 8, -43), (-20, 8, -46)] if a.form == 'side' else [(20, 8, -8), (-68, 8, -25)]; os.makedirs(a.out, exist_ok=True); genes(json.loads(a.genes))
    was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), F.finishes()); parts, _ = T.build(globals()[a.form]); print(len(parts), 'parts')
    if a.check: [print(run, crossings_side(run)) for run in a.check.split(',')]; sys.exit()
    if a.state: pose_side(**json.loads(a.state))
    T.studio(a.samples, (int(1800 * a.scale), int(1200 * a.scale)))
    cam = {'side': ((-.004, 1.0, -.050), (-.004, 0, -.050), 104), 'right': ((-.004, -1.0, -.050), (-.004, 0, -.050), 104), 'three': ((.34, .60, .12), (-.004, 0, -.046), 80), 'close': ((.10, .42, .06), (-.050, 0, -.022), 90), 'closer': ((.10, -.42, .06), (-.050, 0, -.022), 90), 'eye': ((-.34, .11, .13), (.01, 0, -.035), 58)}
    for s in a.shots.split(','): e, t, l = cam[s]; T.shoot(os.path.join(a.out, f'{a.name or a.form}_{s}.png'), e, t, lens=l)

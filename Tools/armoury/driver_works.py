"""The Driver's insides as solid parts: what driver_schematic.py draws, cut into the frame and built in place.

add() goes on a finished gun, after the surfaces are baked, and changes nothing that shows from outside. Hollows get the finish 'Hollow'.
use() makes the new parts move with the old ones. saw() takes the left half off, for a cutaway like the ones in gunmakers' windows.
Two things on the first drawing could not work and are different here:
- Ejector. A lever that swings with the barrel cannot push the star far enough. Now a fixed arm on the hinge pin pushes the ejector rod while
  the barrel tips past it, 16 mm of a 21 mm charge, and then slips under the rod's tab so that the star springs home.
- Safety bar. Hung near the trigger's pivot it rose only 2.7 mm and would have covered the striker at rest. It now rides on a pin further out.
"""
import bpy
import numpy as np
from math import pi, sin, cos, tau, radians, degrees, hypot, atan2, acos
from mathutils import Matrix
from driver_form import *
import driver_form as R, driver_schematic as D

HALF = D.HALF                                                    # half the lock pocket's width
ARMR, ARM0, TRIP = 18.6, 46.6, (66.0, 117.0)                     # the ejector's arm: length, angle when shut, and the angles between which it pushes
STROKE = ARMR * (cos(radians(TRIP[0])) - cos(radians(TRIP[1])))
TAB = D.HINGE[0] + ARMR * cos(radians(TRIP[0])) - 1.45           # front face of the ejector rod's tab, star home
TAIL = 9.2 + 28.6 * (D.GRIP / .88 - 1)                # how far the mainspring's strut reaches past its seat: to the reed's top, wherever the grip's length puts it
CLICK = [(-43.7, -45.4), (-43.7, -37.6), (-44.5, -36.1), (-45.3, -36.1), (-46.1, -37.6), (-46.1, -45.4)]
POSE = None


def P3(p, y=0): return V((p[0], y, p[1]))
def rot2(c, p, a): s, k = sin(radians(a)), cos(radians(a)); x, z = p[0] - c[0], p[1] - c[1]; return c[0] + x * k - z * s, c[1] + x * s + z * k      # counterclockwise in the drawing, seen from the left


def ccw(p): p = [tuple(q) for q in p]; return p if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) > 0 else p[::-1]
def slab(name, pts, y0, y1, mat='WSteel', bone='frame', **k): return plate(name, ccw(pts), abs(y1 - y0), mat, at=(0, (y0 + y1) / 2, 0), bone=bone, **k)
def pin3(name, p, y0, y1, r, mat='WSteel', bone='frame', n=32): return lathe(name, [(y0, 0), (y0, r - .15), (y0 + .15, r), (y1 - .15, r), (y1, r - .15), (y1, 0)], mat, at=P3(p), axis=(0, 1, 0), n=n, bone=bone, smooth=40)


def clip(pts, lo=-1e9, hi=1e9):
    """The part of an outline between two heights."""
    for lim, s in ((lo, 1), (hi, -1)):
        out = []
        for a, b in zip(pts, list(pts[1:]) + [pts[0]]):
            ia, ib = (a[1] - lim) * s >= 0, (b[1] - lim) * s >= 0
            if ia: out.append(tuple(a))
            if ia != ib: k = (lim - a[1]) / (b[1] - a[1]); out.append((a[0] + (b[0] - a[0]) * k, lim))
        pts = out
    return pts


def fat(pts, d):
    """An outline grown by d all round."""
    P_ = np.array(pts, float); a = (P_[:, 0] * np.roll(P_[:, 1], -1) - np.roll(P_[:, 0], -1) * P_[:, 1]).sum(); P_ = P_ if a > 0 else P_[::-1]
    e = np.roll(P_, -1, 0) - P_; e /= np.linalg.norm(e, axis=1)[:, None]; n = np.c_[e[:, 1], -e[:, 0]]; q = np.roll(n, 1, 0); m = n + q; return [tuple(p) for p in P_ + d * m / np.maximum((m * n).sum(1), .5)[:, None]]


def coil(name, a, b, r, wire, turns, bone='frame', mat='WSpring', y=0):
    a, b = P3(a, y), P3(b, y); d, u, w = R.B.basis(b - a) if hasattr(R.B, 'basis') else __import__('kit').basis(b - a); L = (b - a).length; m = int(turns * 14); return tube(name, [a + d * (L * i / m) + (u * cos(tau * i / 14) + w * sin(tau * i / 14)) * r for i in range(m + 1)], wire, mat, n=8, bone=bone)


def hole(path, r, n=20): return tube('Cutter', [tuple(q) for q in path], r, 'Hollow', n=n)
def block(pts, y0, y1): return slab('Cutter', pts, y0, y1, 'Hollow')
def drill(p, y0, y1, r): return pin3('Cutter', p, y0, y1, r, 'Hollow', n=48)
def along(x0, x1, r, z=D.AX, y=0): return lathe('Cutter', [(x0, 0), (x0, r), (x1, r), (x1, 0)], 'Hollow', at=(0, y, z), n=48)


def heat_path():
    """The heat bar in three dimensions: deep in the right wall beside the wheel, further out behind the cylinder, in again at the charge."""
    zs, ys = (-90, -38, -30, -14, -4.8), (-5.2, -5.2, -10.2, -12.8, -8.0); q = []
    for a, b in zip(D.HEAT, D.HEAT[1:-1]): q += [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, 9)[:-1]]
    q.append(D.HEAT[-2]); return [V((x, float(np.interp(z, zs, ys)), z)) for x, z in q] + [V((-58.2, -6.8, -4.6)), V((-57.2, -4.2, -2.6))]


def materials():
    """Plain metals for parts nobody sees in the game."""
    for n, c, m, r in (('WSteel', (.30, .31, .33), 1, .30), ('WSpring', (.10, .13, .22), 1, .28), ('WBrass', (.62, .42, .17), 1, .30), ('WCopper', (.66, .29, .15), 1, .30), ('WBrine', (.05, .22, .22), 0, .06), ('Hollow', (.16, .16, .17), 1, .55), ('Sawn', (.17, .010, .008), 0, .5)):
        if n not in bpy.data.materials:
            q = bpy.data.materials.new(n); q.use_nodes = q.use_fake_user = True; b = q.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Metallic'].default_value = m; b.inputs['Roughness'].default_value = r


def cut(o, cutters, bevel=0):
    """Blender's boolean, checked: a cut may only take metal away. If one goes wrong it is undone and tried another way."""
    import bmesh
    def size(me): b = bmesh.new(); b.from_mesh(me); v = b.calc_volume(signed=True) * 1e9; size.open = any(len(e.link_faces) != 2 for e in b.edges); b.free(); c = np.array([q.co for q in me.vertices]) * 1000 if len(me.vertices) else np.zeros((1, 3)); return v, c.min(0), c.max(0)
    for i, c in enumerate(cutters):
        v0, lo, hi = size(o.data); loose = size.open; keep = o.data.copy(); want = c.name
        for solver, own_ in (('EXACT', False), ('EXACT', True), ('MANIFOLD', False), ('FLOAT', False)):
            m = o.modifiers.new('Cut', 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = solver
            if solver == 'EXACT': m.use_self = own_; m.material_mode = 'TRANSFER'
            bpy.context.view_layer.objects.active = o
            try: bpy.ops.object.modifier_apply(modifier='Cut')
            except RuntimeError: o.modifiers.clear(); continue
            v, a, b = size(o.data)
            if (loose or v <= v0 + .01 and (v > .02 * v0 or v0 < 5)) and (a >= lo - .01).all() and (b <= hi + .01).all(): break
            o.data = keep.copy()
        else: print('CUT FAILED', o.name, i, round(v0), round(v))
        bpy.data.objects.remove(c)
    if bevel: bpy.context.view_layer.objects.active = o; d = o.modifiers.new('Bevel', 'BEVEL'); d.width = bevel * R.MM; d.segments = 2; d.limit_method = 'ANGLE'; d.angle_limit = .7; bpy.ops.object.modifier_apply(modifier='Bevel')
    for q in bpy.context.selected_objects: q.select_set(False)
    o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=40 * pi / 180); return o


def paths(bone, runs=('turn', 'shot')):
    """Where a moving group goes: one (2x2, shift) in the side view for every pose of these runs."""
    out = {}
    for run in runs:
        for st in R.RUNS[run]:
            R.pose_side(**st); o = next(o for o in bpy.data.objects if o.get('bone') == bone); m = np.array(o.matrix_world); q = (m[np.ix_([0, 2], [0, 2])], m[[0, 2], 3] * 1000); out[tuple(np.r_[q[0].ravel(), q[1]].round(3))] = q
    R.pose_side(); return list(out.values())


def swept(pts, bone, y0, y1, gap=.35, whole=False, **k):
    """Room for an outline wherever its group goes, as one cutter; whole: one convex hollow round all of it."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    P_ = [Polygon(np.array(ccw(pts)) @ m.T + s).buffer(0) for m, s in paths(bone, **k)]; u = unary_union(P_ + [a.union(b).convex_hull for a, b in zip(P_, P_[1:]) if a.hausdorff_distance(b) < 2.2]); u = (u.convex_hull if whole else u).buffer(gap, join_style=2).simplify(.03)
    swept.n = getattr(swept, 'n', 0) + 1; e = .0037 * (swept.n % 9); return [block(list(g.exterior.coords)[:-1], y0 - e, y1 + e) for g in getattr(u, 'geoms', [u])]      # no two cutters end on the same plane, which the boolean solver can't stand


def hollows():
    """Every pocket, slot and way. A pocket belongs to the frame and to the shield where it reaches that far."""
    O = bpy.data.objects; ham, trig, hinge, wh = D.HAM, D.TRIG, D.HINGE, D.WHEEL; hz = R.HEAD_Z; a, b = map(np.array, D.STRUT); d = (b - a) / hypot(*(b - a)); L = hypot(*(b - a)); n = np.array([-d[1], d[0]]); q = lambda t, s: tuple(a + d * t + n * s)
    disc = lambda c, r: [D.pol(c, r, k) for k in np.linspace(0, 360, 24, endpoint=False)]; foot, step, tip = clip(D.HAND, hi=-26.2) , clip(D.HAND, -28.6, -26.0), clip(D.HAND, lo=-28.4); toe = toe_pts()
    reedblock = D.low((-112.2, -110.4), (-118, -108.2), (-119, -112), (-112.8, -114.4)); strut = [q(-2.4, 3.1), q(8, 3.1), q(8, -3.1), q(-2.4, -3.1)]
    slot = lambda: [block([q(L - 3, 1.7), q(L + 9, 1.7), q(L + 9, -1.7), q(L - 3, -1.7)], -1.3, 1.3), block([q(L + 6, 1.7), q(L + TAIL + 1, 1.7), q(L + TAIL + 1, -2.7), q(L + 6, -2.7)], -1.3, 1.3)]
    tail = lambda: swept([q(L - 4, 1.1), q(L + TAIL, 1.1), q(L + TAIL, -2.2), q(L - 4, -1.1)], 'strut', -1.25, 1.25)
    moving = lambda: swept(D.ARM, 'trigger', .8, HALF) + swept(disc(D.LIFT, 1.1), 'trigger', -1.2, 1.7) + swept(toe, 'hammer', .8, HALF) + swept(disc(D.TOE, 1.1), 'hammer', .75, HALF - .05) + swept(D.BAR, 'bar', -1.15, 1.15, .25) + swept(foot, 'hand', -2.6, -.85) + swept(disc(D.CAM, 2.5), 'hand', -HALF, -.85) + swept(step, 'hand', -6.75, -.85, whole=True) + swept(tip, 'hand', -6.75, -4.65, whole=True)
    cut(O['Frame'], [block(D.POCKETS['lock'], -HALF, HALF), block(D.POCKETS['grip'], -6.2, 6.2), block(fat(D.SEAT, .05), -3.15, 3.15), block(fat(reedblock, .05), -5.05, 5.05)] + slot() + tail() + moving()
        + [drill(wh, -6, 6, 2.6), drill(ham, -4.3, 4.3, 2.25), drill(trig, -5.8, 5.8, 1.85), drill(hinge, -8.4, 8.4, 1.6)]
        + [along(-28.9, -13.5, 5.62, hz, s * 8.8) for s in (1, -1)] + [drill((-23.2, hz - 2.1), -4, 4, .9), hole([(-23.2, 0, hz - 2.1), (-23.2, 0, -56)], 1.1)]
        + [block([(-43.2, -46), (-43.2, -36.5), (-46.6, -36.5), (-46.6, -46)], -1.8, 1.0)])
    cut(O['GripBone'], [block(D.POCKETS['lock'], -HALF, HALF), block(D.POCKETS['grip'], -6.2, 6.2), block(fat(D.SEAT, .05), -3.15, 3.15), block(fat(reedblock, .05), -5.05, 5.05)] + slot() + tail())
    for o in list(O):
        if o.name.startswith('LockRib'): O.remove(o)              # the strut's slot takes the ribs' middles, and all that is left is slivers
        elif o.name == 'LockCover': cut(o, swept(strut, 'strut', -HALF, HALF, .2, whole=True))
    cut(O['Shield'], moving())
    for part in ('Frame', 'Shield'): cut(O[part], [hole(heat_path(), .86), along(-57.6, -53, 5.3, 0), along(-60.4, -57.5, 2.2, 0), along(-66, -60.3, 1.1, 0)])
    for part in ('GripBone', 'Guard', 'Well_R'): cut(O[part], [hole(heat_path(), .86)])
    for k, s in (('', 1), ('_R', -1)):
        if 'Rail' + k in O: cut(O['Rail' + k], [along(-27.9, -14.6, D.BORE / 2, hz, s * 8.8)])
    way = [V((70, 0, -4.8)), V((70, 0, -8.7)), V((9, 0, -8.7)), V((5, -1.6, -9.4)), V((hinge[0] + .4, -1.6, hinge[1] + 1.0))]
    sweep = lambda r: [(hinge[0] + r * cos(radians(t)), hinge[1] + r * sin(radians(t))) for t in np.linspace(ARM0 - 11, ARM0 + 82, 30)] + [(hinge[0] - 4, hinge[1] + 1), (hinge[0] - 2.8, hinge[1] - 3.2), (hinge[0] + 2.8, hinge[1] - 3.4), (hinge[0] + 5.6, hinge[1] - 1.4)]
    for part in ('Barrel', 'BoreLiner', 'BarrelLug', 'Knuckle'): cut(O[part], [hole(way, .95)] + ([along(-19, -.9, 3.6), block([(TAB - 18, -15.4), (TAB + .4, -15.4), (TAB + .4, -11.9), (TAB - 18, -11.9)], .1, 2.3)] if part in ('BarrelLug', 'Knuckle') else []) + ([block(sweep(ARMR + 1.7), .8, 3.15)] if part in ('BarrelLug', 'Knuckle') else []))
    cut(O['Hinge'], [drill(hinge, -8.8, 8.8, 1.6), hole([(hinge[0], -1.6, hinge[1]), (hinge[0] + 3.0, -1.6, hinge[1] + 6)], .95)])
    cut(O['Drum'], [along(-54, -17, 3.62)] + [box_at(i) for i in range(7)]); cut(O['Hammer'], [drill(ham, -5, 5, 2.3)]); cut(O['Trigger'], [drill(trig, -5, 5, 1.9)]); cut(O['Ratchet'], [along(-55, -51, .95)])
    for s, k in ((1, ''), (-1, '_R')): cut(O['EngineCylinder' + k], [drill((-23.2, hz - 2.1), *sorted((s * 1.5, s * 6.9)), .9), along(-27.9, -14.6, D.BORE / 2, hz, s * 8.8), along(-29.5, -27.8, 1.6, hz, s * 8.8), along(-15, -13, .8, hz, s * 8.8)])
    cut(O['ButtCap'], [block(D.low((-91, -112.5), (-117.6, -112.5), (-117.6, -120), (-91, -120)), -6.2, 6.2)]); cut(O['ButtBand'], [block(D.low((-91, -112.5), (-117.6, -112.5), (-117.6, -120), (-91, -120)), -6.2, 6.2)])


def box_at(i):
    """A notch for the click under each land between two chambers."""
    a = tau * i / 7 + pi; u, v = V((0, cos(a), -sin(a))), V((0, sin(a), cos(a))); return plate('Cutter', [(-43.37, 25), (-46.43, 25), (-46.43, 20.87), (-43.37, 20.87)], 3.53, 'Hollow', at=(0, 0, D.AX), u=(1, 0, 0), v=v)


def toe_pts(): ham = D.HAM; return [(ham[0] - 1, ham[1] - 2.4), (ham[0] + 5.6, ham[1] - 1.6), (D.TOE[0] + 1.0, D.TOE[1] + .8), (D.TOE[0] - .4, D.TOE[1] - .6), (ham[0] + 2, ham[1] - 4.6)]


def lock():
    ham, trig, wh = D.HAM, D.TRIG, D.WHEEL; a, b = map(np.array, D.STRUT); L = hypot(*(b - a)); d = (b - a) / L; n = np.array([-d[1], d[0]]); q = lambda t, s: tuple(a + d * t + n * s)
    pin3('W_HammerPin', ham, -4.2, 4.2, 2.2); pin3('W_TriggerPin', trig, -5.7, 5.7, 1.8)
    slab('W_Toe', toe_pts(), 1.2, 2.8, bone='hammer', bevel=.2); pin3('W_ToePin', D.TOE, 1.1, 2.9, 1.1, bone='hammer')
    slab('W_Arm', D.ARM, 1.1, 2.9, bone='trigger', bevel=.25); pin3('W_LiftPin', D.LIFT, -.9, 1.6, 1.1, bone='trigger'); slab('W_Bar', D.BAR, -.9, .9, bone='bar', bevel=.12)
    slab('W_Strut', [q(0, 1.1), q(L + TAIL, 1.1), q(L + TAIL, -2.2), q(L + TAIL - 1.6, -2.2), q(L + TAIL - 1.6, -1.1), q(0, -1.1)], -.9, .9, bone='strut', bevel=.15); pin3('W_StrutEye', D.STRUT[0], -1.2, 1.2, 1.7, bone='strut'); lathe('W_Collar', [(4, 1.3), (4, 2.9), (5.4, 2.9), (5.4, 1.3)], 'WBrass', at=P3(a), axis=(d[0], 0, d[1]), n=32, cap=False, bone='strut')
    coil('W_Mainspring', q(5.8, 0), q(L - 1.5, 0), 2.35, .42, 15, 'spring').data.transform((Matrix.Translation(P3(q(L - 1.5, 0)) * .001) @ Matrix.Rotation(-atan2(d[1], d[0]), 4, V((0, 1, 0)))).inverted()); s = slab('W_Seat', D.SEAT, -3.1, 3.1, 'WBrass', bevel=.3); cut(s, [block([q(L - 6, 1.6), q(L + 8, 1.6), q(L + 8, -1.6), q(L - 6, -1.6)], -1.2, 1.2)], 0)
    coil('W_TriggerSpring', (-36.8, -46.0), (-33.2, -45.4), .9, .22, 5)
    slab('W_Click', CLICK, -1.5, .7, bone='click', bevel=.15)
    # striker and its bushing, which the hot charge leans on
    lathe('W_Striker', [(-64.55, 0), (-64.55, .8), (-64.3, .98), (-59.9, .98), (-59.9, 2.0), (-58.4, 2.0), (-58.4, .98), (-54.7, .98), (-54.35, .5), (-54.35, 0)], 'WSteel', n=32); lathe('W_Breech', [(-57.5, 1.1), (-57.5, 5.25), (-54.55, 5.25), (-54.55, 1.1)], 'WCopper', n=48, cap=False, bevel=.12)
    # the shaft through both wheels, its crank and pin, and the hand that turns the cylinder
    c = D.CAM; web = [D.pol(wh, 3.0, t) for t in np.linspace(0, 180, 20)] + [D.pol(c, 1.75, t) for t in np.linspace(195, 345, 14)]; pin3('W_Shaft', wh, -.9, 9.9, 2.5, bone='wheel'); pin3('W_ShaftR', wh, -9.9, -2.5, 2.5, bone='wheel')      # a crankshaft in two halves, joined by the pin that lifts the hand
    slab('W_CamWeb', web, -.8, .6, bone='wheel', bevel=.12); slab('W_CamWebR', web, -3.15, -2.5, bone='wheel', bevel=.1); pin3('W_CamPin', c, -3.1, -.4, 1.3, 'WBrass', bone='wheel')
    H = D.HAND; hand = [slab('W_HandFoot', clip(H, hi=-26.2), -2.35, -1.05, bone='hand', bevel=.1), slab('W_HandStep', clip(H, -28.6, -26.0), -6.4, -1.05, bone='hand', bevel=.1), slab('W_Hand', clip(H, lo=-28.4), -6.4, -5.0, bone='hand', bevel=.1)]
    cut(hand[0], [drill(c, -4, 0, 1.42)]); lathe('W_HandEye', [(-2.35, 1.42), (-2.35, 2.4), (-1.05, 2.4), (-1.05, 1.42)], 'WSteel', at=P3(c), axis=(0, 1, 0), n=36, cap=False, bone='hand')


def steam():
    hz, hinge = R.HEAD_Z, D.HINGE; b = D.BORE / 2 - .1
    for s, k in ((1, ''), (-1, '_R')):
        lathe('W_Piston' + k, [(-17.5, 0), (-17.5, b), (-16.9, b), (-16.9, b - .3), (-16.6, b - .3), (-16.6, b), (-16.1, b), (-16.1, b - .3), (-15.8, b - .3), (-15.8, b), (-15.1, b), (-15.1, 0)], 'WSteel', at=(0, s * 8.8, hz), n=40, bone='piston' + k); lathe('W_PistonNeck' + k, [(-21, 0), (-21, 1.5), (-17.4, 1.5), (-17.4, 0)], 'WSteel', at=(0, s * 8.8, hz), n=28, bone='piston' + k)
    tube('W_HeatBar', [tuple(p) for p in heat_path()], .8, 'WCopper', n=16)
    a, e = map(np.array, D.AMP); d = (e - a) / hypot(*(e - a)); L = hypot(*(e - a)); r = D.AMP_R; q = dict(at=P3(a), axis=(d[0], 0, d[1]), n=48)
    lathe('W_AmpouleCap', [(-4, 0), (-4, r - .6), (-2.6, r + .7), (4, r + .7), (4, r + .1), (.4, r - 1.6), (.4, 0)], 'WCopper', **q); lathe('W_Ampoule', [(.6, 0), (.6, r - 1.6), (3, r), (L - 1, r), (L, r - 1), (L, 0)], 'WBrine', **q)
    slab('W_Reed', D.REED, -3.5, 3.5, 'WSpring', bevel=.1); slab('W_ReedBlock', D.low((-112.2, -110.4), (-118, -108.2), (-119, -112), (-112.8, -114.4)), -5, 5, 'WBrass', bevel=.3)
    z = D.low((0, -116.6))[0][1]; coil('W_CapSpring', (-94, z), (-109, z), 1.4, .3, 10); slab('W_CapPlate', [(-91.4, z - 2.4), (-117.2, z - 2.4), (-117.2, z - 3.6), (-91.4, z - 3.6)], -6.0, 6.0, 'WCopper', bevel=.2)


def ejector():
    """The star's rod inside the arbor, its spring, and the fixed arm on the hinge pin that pushes it while the barrel opens."""
    h = D.HINGE; arbor = lathe('W_Arbor', [(-49.4, 1.75), (-49.4, 3.5), (-8.2, 3.5), (-8.2, 1.75)], 'WSteel', at=(0, 0, D.AX), n=48, cap=False, bone='top', smooth=30); cut(arbor, [block([(-6, -11.2), (-19.2, -11.2), (-19.2, -19), (-6, -19)], -.6, 3.8)])
    lathe('W_EjectorRod', [(-53.6, 0), (-53.6, .9), (TAB - 1.6, .9), (TAB - 1.6, 0)], 'WSteel', at=(0, 0, D.AX), n=24, bone='ejector'); lathe('W_EjectorCollar', [(-21.4, .8), (-21.4, 1.65), (-20.2, 1.65), (-20.2, .8)], 'WBrass', at=(0, 0, D.AX), n=24, cap=False, bone='ejector')
    slab('W_EjectorTab', [(TAB, -15.3), (TAB - 1.5, -15.3), (TAB - 1.5, -12.4), (TAB, -12.4)], -.3, 2.0, bone='ejslide', bevel=.12)      # does not turn with the cylinder: the arbor's slot holds it, and the rod turns against it
    coil('W_EjectorSpring', (-21.7, D.AX), (-48.6, D.AX), 1.3, .17, 17, 'ejspring')
    t = D.pol(h, ARMR, ARM0); u = V((cos(radians(ARM0)), 0, sin(radians(ARM0)))); w = V((-u.z, 0, u.x)); s = slab('W_EjectorArm', [(h[0] + u.x * a + w.x * k, h[1] + u.z * a + w.z * k) for a, k in ((2, -3.0), (10, -2.0), (ARMR - .8, -1.1), (ARMR - .8, 1.1), (10, 1.8), (2, 3.0))], .95, 3.0, bevel=.2); pin3('W_EjectorTip', t, .95, 3.0, 1.4)


def add():
    materials(); lock(); steam(); ejector(); bpy.data.objects['Ratchet']['bone'] = 'ejector'; use(); hollows()
    for o in [o for o in bpy.data.objects if o.name.startswith('Face') and o.type == 'MESH']: bpy.data.objects.remove(o)      # the bare gun's stand-ins for its water windows
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and not len(o.data.vertices)]: print('cut away whole:', o.name); bpy.data.objects.remove(o)


def lifted(turn): return D.ECC * (1 - cos(tau * turn))          # mm the hand has risen


def pose(turn=0.0, step=0.0, pull=0.0, cock=0.0, open_=0.0, eject=0.0, bar=0.0, tie=True):
    """As before, and the hidden parts follow. tie: the star's stroke follows the opening barrel; otherwise it is `eject` mm."""
    T_ = lambda x, z: Matrix.Translation((x * .001, 0, z * .001)); spin = lambda c, a: T_(*c) @ Matrix.Rotation(-a, 4, V((0, 1, 0))) @ T_(-c[0], -c[1])      # a: counterclockwise as drawn from the left with the muzzle at +x
    at = ARM0 + 72 * open_; push = ARMR * (cos(radians(TRIP[0])) - cos(radians(at))) if TRIP[0] < at < TRIP[1] else 0.0; e = push if tie else eject
    POSE(turn=turn, step=step, pull=pull, cock=cock, open_=open_, eject=max(e, eject), bar=bar); M_ = {}
    top, ham = (next(o.matrix_world.copy() for o in bpy.data.objects if o.get('bone') == b) for b in ('top', 'hammer'))
    cyl = next(o.matrix_world.copy() for o in bpy.data.objects if o.get('bone') == 'cylinder'); M_['ejslide'] = top @ Matrix.Translation((-e * .001, 0, 0)); M_['ejector'] = cyl @ Matrix.Translation((-e * .001, 0, 0)); k = (26.9 - e) / 26.9; M_['ejspring'] = top @ Matrix.Translation((-.0486, 0, 0)) @ Matrix.Diagonal((k, 1, 1, 1)) @ Matrix.Translation((.0486, 0, 0))
    a, b = map(np.array, D.STRUT); p = ham @ (P3(a) * .001) * 1000; p = np.array((p.x, p.z)); turn2 = atan2(*(b - p)[::-1]) - atan2(*(b - a)[::-1]); M_['strut'] = T_(*p) @ Matrix.Rotation(-turn2, 4, V((0, 1, 0))) @ T_(*-a)
    L0, L1 = hypot(*(b - a)), hypot(*(b - p)); d = (b - p) / L1; g = atan2(d[1], d[0]); F0, F1 = L0 - 1.5 - 5.8, L1 - 1.5 - 5.8; s1 = p + d * (L1 - 1.5)
    M_['spring'] = T_(*s1) @ Matrix.Rotation(-g, 4, V((0, 1, 0))) @ Matrix.Diagonal((F1 / F0, 1, 1, 1))      # kept in its own axes, or Blender drops the squash
    l0, l1 = (V((*rot2(D.TRIG, D.LIFT, -9.5 * t), 0)) for t in (0, pull)); M_['bar'] = T_(0, l1.y - l0.y)
    c0, c1 = np.array(D.CAM), np.array(rot2(D.WHEEL, D.CAM, -360 * turn)); h0 = np.array((-55.6, -21.6)); back = 1.5 * min(1, max(0, (turn - .46) / .06)) * min(1, max(0, (1 - turn) / .04)); r = hypot(*(h0 - c0)); x = h0[0] - back; h1 = np.array((x, c1[1] + (r * r - (x - c1[0]) ** 2) ** .5)); g = atan2(*(h1 - c1)[::-1]) - atan2(*(h0 - c0)[::-1]); M_['hand'] = T_(*c1) @ Matrix.Rotation(-g, 4, V((0, 1, 0))) @ T_(*-c0)
    f = step % 1; M_['click'] = T_(0, -1.35 * min(1, f / .015, (1 - f) / .015) if 1e-6 < f < 1 - 1e-6 else 0)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.get('bone') in M_: o.matrix_world = M_[o['bone']]
    bpy.context.view_layer.update()


def star(turn):
    """Chambers the star has gone when the hand pushes a tooth: the tooth's tip rises with the hand."""
    if turn >= .5: return 1.0
    z = max(p[1] for p in D.HAND) - 1.4 - D.AX; a = lambda z: degrees(atan2(z, 6.0)); full = 360 / 7; slack = a(z + lifted(.5)) - a(z) - full; return float(np.clip((a(z + lifted(turn)) - a(z) - slack) / full, 0, 1))


def use():
    global POSE
    if POSE: return
    import driver_armor; R.pose_side is driver_armor.pose or driver_armor.use(); POSE = R.pose_side; R.pose_side = pose; J = lambda *q: R.JOINED.append(set(q))
    R.RUNS['turn'] = [dict(turn=t, step=star(t)) for t in np.linspace(0, 1, 25)]; R.RUNS['open'] = [dict(open_=t) for t in np.r_[np.linspace(0, .15, 9), np.linspace(.2, 1, 25)]]; R.RUNS['eject'] = [dict(open_=1, eject=t, tie=False) for t in np.linspace(0, STROKE, 7)]
    J('CrankWeb_R', 'W_ShaftR'); J('W_ShaftR', 'WheelHub_R'); J('Ratchet', 'W_Hand'); J('Ratchet', 'Drum'); J('W_EjectorTab', 'W_EjectorRod'); J('W_Mainspring', 'W_Seat'); J('W_Mainspring', 'W_Collar'); J('W_Mainspring', 'W_Strut'); J('W_StrutEye', 'Hammer'); J('W_Strut', 'Hammer'); J('W_TriggerSpring', 'Trigger'); J('W_EjectorSpring', 'W_Arbor'); J('W_EjectorSpring', 'W_EjectorCollar'); J('W_EjectorSpring', 'W_EjectorRod')


def touching():
    """Hidden parts that run into each other or into the gun at rest and are not meant to, whatever group they move with."""
    from mathutils.bvhtree import BVHTree
    R.pose_side(); T = {}
    for o in bpy.data.objects:
        if o.type == 'MESH': o.data.calc_loop_triangles(); T[o.name] = BVHTree.FromPolygons([o.matrix_world @ q.co for q in o.data.vertices], [tuple(t.vertices) for t in o.data.loop_triangles])
    n = sorted(T); return {(a, b): len(T[a].overlap(T[b])) for i, a in enumerate(n) for b in n[i + 1:] if (a.startswith('W_') or b.startswith('W_')) and {a, b} not in R.JOINED and T[a].overlap(T[b])}


def buried():
    """Hidden parts that lie inside solid metal instead of in a hollow: share of each part's points inside the closed mesh round it."""
    from mathutils.bvhtree import BVHTree
    out = {}
    for host in ('Frame', 'Shield', 'Barrel', 'BarrelLug', 'Knuckle', 'Drum', 'EngineCylinder', 'EngineCylinder_R', 'ButtCap'):
        h = bpy.data.objects.get(host)
        if not h: continue
        h.data.calc_loop_triangles(); m = h.matrix_world; v = [m @ q.co for q in h.data.vertices]; T = BVHTree.FromPolygons(v, [tuple(t.vertices) for t in h.data.loop_triangles])
        def inside(p):
            votes = 0
            for d in (V((.31, .87, .38)), V((-.52, .23, .82)), V((.77, -.41, .49))):
                o, k = p, 0
                for _ in range(60):
                    c = T.ray_cast(o, d.normalized())
                    if c[0] is None: break
                    k += 1; o = c[0] + d.normalized() * 1e-7
                votes += k % 2
            return votes >= 2
        for o in bpy.data.objects:
            if o.name.startswith('W_') and o.name != h.name:
                vs = o.data.vertices; idx = range(0, len(vs), max(1, len(vs) // 60)); n = np.mean([inside(o.matrix_world @ vs[i].co) for i in idx])
                if n > .02: out[o.name, host] = round(float(n), 2)
    return out


WHOLE = ('Hammer', 'Thumb', 'Trigger', 'Ratchet', 'Lanyard', 'Whip', 'Cord', 'FrontSight', 'Bead', 'SightPin', 'RearSight')      # what works, and what is too small to saw, stays whole
SAWN = ('W_Arbor', 'W_AmpouleCap', 'W_Breech')


def closed(o):
    """Weld the seams and stop the open ends, or the saw leaves a shell instead of a solid."""
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-6); e = [q for q in b.edges if len(q.link_faces) == 1]; e and bmesh.ops.holes_fill(b, edges=e, sides=0); bmesh.ops.recalc_face_normals(b, faces=b.faces); n = sum(len(q.link_faces) != 2 for q in b.edges); b.to_mesh(o.data); b.free(); return n


ENGINE = ('Tyre', 'WheelHub', 'Arm', 'Weight', 'Crank', 'Rod', 'HeadPin', 'Crosshead', 'PistonRod', 'Slide')


def saw(y=0.0, side=1):
    """Take off everything beyond y on one side (1 left, -1 right) and paint the sawn faces red. What works inside stays whole, and so does an engine sawn through its own middle."""
    O = bpy.data.objects; k = 0; mine = lambda n: n.endswith('_R') == (side < 0)
    for o in list(O):
        if o.type != 'MESH' or side > 0 and o.name.endswith('_R'): continue
        v = np.array([o.matrix_world @ q.co for q in o.data.vertices])[:, 1] * 1000 * side; n = o.name; whole = n.startswith(WHOLE) or n.startswith('W_') and n not in SAWN or y > 5 and n.startswith(ENGINE) and mine(n)
        if n.startswith(ENGINE + ('W_Piston', 'EngineCylinder', 'Rail', 'Well', 'Cover', 'SteamPipe')) and mine(n) and y < 5: O.remove(o); continue
        if not whole and v.min() < y - .1 and v.max() > y + .1:
            k += 1; at = y - .012 * (k % 12); o.data.transform(o.matrix_world); o.matrix_world = Matrix(); left = closed(o) if n != 'BoreLiner' else 0; left and print('still open:', n, left); cut(o, [plate('Cutter', [(-200, -200), (200, -200), (200, 100), (-200, 100)], 60, 'Sawn', at=(0, side * (at + 30), 0))])      # each a hair deeper than the last, so that two sawn faces never share a plane
        elif v.min() > y - .1 and not whole: O.remove(o)

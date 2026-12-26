"""Pistons and wheels on both sides, and armor. dyl, 26 Dec: "needs pistions and wheels on both sides and armor but still sleek".

One shaft runs through the frame with a wheel on each end. The right crank stands a quarter turn ahead of the left, as on a locomotive, so one piston always pushes when
the other is at the end of its stroke. The armor is three overlapping lames that follow the wheel's circle down to the grip, a tail that runs forward under the piston to the
hinge, and three shingled cheeks under the barrel. Sleek means: everything follows two curves, nothing stands further out than the cylinder, and bright metal is kept for what moves.
"""
import bpy
import numpy as np
from math import pi, sin, cos, tau, radians, sqrt
from mathutils import Matrix
from driver_form import *
import driver_form as R

QUARTER = .25
GRIP = .97                                                      # the grip's length against the Webley's. The version dyl saw on 26 Dec had .88 (6.5 mm shorter): --set '{"armor":1,"engrave":"","grip":0.88}'
ENGINE = ('Tyre', 'WheelHub', 'Arm', 'Weight', 'CrankWeb', 'CrankPin', 'Rod', 'RodFlute', 'RodEyeA', 'RodEyeB', 'RodScrewA', 'RodScrewASlot', 'RodScrewB', 'RodScrewBSlot', 'Crosshead', 'HeadPin', 'PistonRod', 'EngineCylinder', 'Slide', 'Slide-', 'SlideFoot',
          'Rail', 'Well', 'Cover', 'CoverBolt', 'CylBand', 'Banjo', 'HollowBolt', 'SteamPipe', 'PipeNut', 'PipeRing')
POSE = R.pose_side


def pose(turn=0.0, **k):
    """The right engine is the left one mirrored, a quarter turn ahead."""
    POSE(turn=turn + QUARTER, **k); ahead = {b: next(o.matrix_world.copy() for o in bpy.data.objects if o.get('bone') == b) for b in ('wheel', 'rod', 'piston')}; POSE(turn=turn, **k)
    for o in bpy.data.objects:
        if str(o.get('bone', '')).endswith('_R'): o.matrix_world = ahead[o['bone'][:-2]]
    bpy.context.view_layer.update()


def use():
    R.pose_side = pose; R.JOINED += [{a + '_R', b + '_R'} for a, b in (tuple(j) for j in list(R.JOINED)) if a.rstrip('0123456789') in ENGINE and b.rstrip('0123456789') in ENGINE]


def mirrored(o):
    q = o.copy(); q.data = o.data.copy(); q.name = o.name + '_R'; bpy.context.scene.collection.objects.link(q); q.data.transform(Matrix.Scale(-1, 4, (0, 1, 0))); q.data.flip_normals(); b = o.get('bone', 'frame'); q['bone'] = b + '_R' if b in ('wheel', 'rod', 'piston') else b; return q


def sweep(name, pts, mat='Armour', n=40, sq=5.0, **k):
    """An armor strip. Each point: centre (x, y, z), across, half width, out, half thickness."""
    return R.B.loft(name, [(V(c), V(u), w, V(o), t, sq) for c, u, w, o, t in pts], mat, n=n, smooth=38, **k)


def blade(s, a, b): return max(.05, min(1, (s / a) ** .6 if s < a else 1, ((1 - s) / b) ** .6 if 1 - s < b else 1))      # width of a strip that runs to a point at both ends


def lames():
    """Three plates round the wheel, each lower than the last, like the shoulder of a suit of armor."""
    h = R.WHEEL; base = 6.8
    def ring(name, r0, r1, top, a0, a1, tail=None):
        P_ = []; N = 64
        for i in range(N + 1):
            s = i / N; a = radians(a0 + (a1 - a0) * s); k = blade(s, .20, .22) if not tail else blade(min(s, .5), .20, .22); out = V((cos(a), 0, sin(a))); hw = (r1 - r0) / 2 * k; c = h + out * (r0 + (r1 - r0) / 2 * k); t = (top - base) / 2 * (.55 + .45 * k); tilt = radians(13); P_.append((V((c.x, base + t, c.z)), out * cos(tilt) - V((0, sin(tilt), 0)), hw, V((0, 1, 0)) * cos(tilt) + out * sin(tilt), t))
        if tail:
            from mathutils.geometry import interpolate_bezier
            e = P_.pop(); c = e[0]; q = interpolate_bezier(V((c.x, 0, c.z)), V((c.x + 8.5, 0, c.z + 2.7)), V((-34, 0, -53.2)), V((tail[0], 0, tail[1])), 40)
            for i, p in enumerate(q): s = i / 39; d = (q[min(i + 1, 39)] - q[max(i - 1, 0)]).normalized(); out = V((d.z, 0, -d.x)); m = 1 - s ** 1.6; hw = max(.12, e[2] * (1 - s) ** .55 * .92); t = max(.5, e[4] * (.45 + .55 * m)); tilt = radians(13); P_.append((V((p.x, base + t, p.z)), out * cos(tilt) - V((0, sin(tilt), 0)), hw, V((0, 1, 0)) * cos(tilt) + out * sin(tilt), t))
        return sweep(name, P_)
    return [ring('Lame0', 14.0, 18.9, 14.8, 66, 288, (-13.0, -47.2)), ring('Lame1', 17.9, 22.6, 12.7, 82, 250), ring('Lame2', 21.6, 25.6, 10.7, 96, 226)]


def cheeks():
    """Three shingled plates under the barrel's flat. One straight line on top, the lug's own line below, raked ends, and each plate thinner than the one behind it."""
    out = []; top = -5.4; low = lambda x: float(np.interp(x, [-13.6, -4, 8, 20, 34, 58], [-21.8, -21.8, -20.2, -15.6, -13.2, -9.0]))
    for i, (x0, x1, th) in enumerate(((-9.0, 13.5, 2.3), (10, 31, 1.6), (27.5, 60, 1.0))):
        P_ = []
        for s in np.linspace(0, 1, 30):
            x = x0 + (x1 - x0) * s; hw = (top - low(x)) / 2 * (1 if i < 2 else max(.10, 1 - s) ** .8); e = min(s, 1 - s) * (x1 - x0); k = min(1, .35 + .65 * sqrt(max(0, 1 - (1 - min(1, e / 1.1)) ** 2))); y = 9.9 - .28 * (hw - 2)
            u = V((-.42, .36, 1)).normalized(); P_.append((V((x, y, top - hw)), u, hw * 1.12, V((0, 1, -.36)).normalized(), th * k))
        out.append(sweep(f'Cheek{i}', P_, sq=7.0))
    for o in out: o['bone'] = 'top'
    return out


def shield():
    """The recoil shield in the same three steps, seen by the player."""
    D = bpy.data.objects; D.remove(D['Shield']); r = 21.9; y = 10.6 - 2.2 * P['sunk']; rr = P['wheel'] + 1.3
    lathe('Shield', [(-54.5, 0), (-54.5, r - .6), (-55.2, r + .4), (-57.0, r + .4), (-59.4, r - 1.5), (-59.8, r - 2.2), (-59.3, r - 2.9), (-62.2, r - 5.2), (-62.7, r - 6.0), (-62.2, r - 6.8), (-65.2, 11.2), (-66.3, 8.6), (-66.5, 0)], 'Iron', at=(0, 0, R.AX), n=120, smooth=28)
    cut(D['Shield'], [box(-90, -40, -40, 40, 7.0, 60), box(-90, -40, -40, 40, -80, W(0, 334)[1]), box(-90, W(1022, 0)[0], -3.9, 3.9, -40, 40)] + [rod(tuple(R.WHEEL), (0, 1, 0), rr + 1.2, *q, 90) for q in ((y - 3.4, 40), (-40, 3.4 - y))], .35, 3, 45); R.own('Shield')


def add():
    D = bpy.data.objects; drop = lambda *n: [D.remove(o) for o in list(D) if o.name.rstrip('0123456789') in n or o.name in n]
    drop('Serial', 'SidePlate', 'PlateScrew', 'Exhaust', 'HingeScrew-1', 'HingeScrew-1Sink', 'HingeScrew-1Slot', 'FrameScrew', 'FrameScrewSink', 'FrameScrewSlot', 'LugScrew', 'LugScrewSink', 'LugScrewSlot'); [D.remove(o) for o in list(D) if o.name.startswith('PlateScrew')]
    y = 10.6 - 2.2 * P['sunk']; rr = P['wheel'] + 1.3; sh = P['aft']; z = R.HEAD_Z
    cut(D['Frame'], [rod(tuple(R.WHEEL), (0, 1, 0), rr, -40, -(y - 2.7), 90), box(-46.4 - sh, -14 - sh, -20, -(y - .6), z - 6.4, z + 6.4)], .3); R.own('Frame'); shield()
    cut(D['BarrelLug'], [rod((0, 0, 0), (1, 0, 0), 5.95, -17.4, 80, 64)]); R.own('BarrelLug')                  # the lug stood in the lower half of the bore
    [mirrored(o) for o in list(D) if o.type == 'MESH' and (o.name in ENGINE or o.name.rstrip('0123456789.') in ENGINE or o.name.rstrip('0123456789.').rstrip('-') in ENGINE)]
    [mirrored(o) for o in lames() + cheeks()]
    m = bpy.data.materials
    for o in D:                                                  # bright metal only where something moves or shows the water
        if o.type == 'MESH' and o.name.startswith(('DrumBand', 'Muzzle', 'ButtCap', 'CylBand', 'Milled')) and not o.name.startswith('MuzzleLine'): o.data.materials[0] = m['Armour']

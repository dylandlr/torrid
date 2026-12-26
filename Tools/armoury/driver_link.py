"""The open link: how the Driver's wheel turns the cylinder, where it can be seen. A second version of the gun; the first is untouched.

A return crank, as on a locomotive, stands on the end of the crank pin. It works a steel pawl with a roller at its tip. The back of the cylinder carries
seven steel pins between the chambers; the roller lifts the pin next to it, on the gun's left side, by one seventh of a turn, drops back behind the next pin
and springs in under it. The recoil shield is cut open there, and the gauge stands a few millimetres up and back to make room.

Lengths found by search (rest pin 38.6 degrees below level, end 12.9 above): the lift takes .424 of the wheel's turn, close to the .444 of the hidden cam.
The cylinder turns the other way from the first version, because the pawl pushes up on the left. The barrel can still tip: the pins rise off the roller.
"""
import bpy
import numpy as np
from math import pi, sin, cos, tau, radians, degrees, asin, sqrt
from driver_form import *
import driver_form as R

THROW, LONG, START, TIP, PIN_R, OFF = 5.8, 27.75, radians(207), -55.4, 19.8, 2.75
SHIFT = V((-5.5, 0, 10.0)); FIRST = 38.57
PLATE, PAWL = 13.9, 16.2                                         # how far out the return crank and the pawl start


def drive(t): return R.WHEEL + e_(START - tau * t) * THROW


def tip(t):
    """The roller. On the way back it rides 3.2 mm behind the pins."""
    d = drive(t); u = (t - LIFT) / (1 - LIFT); x = TIP - (3.2 * min(1, max(0, u - .06) / .34, (1 - u) / .02) if 0 < u < 1 else 0); return V((x, 0, d.z + sqrt(LONG ** 2 - (x - d.x) ** 2)))
LIFT = .424


def stepped(t):
    """Share of one chamber that the roller has lifted the cylinder; after the top the lock holds it."""
    f = lambda t: (FIRST - degrees(asin(max(-1, min(1, (R.AX - tip(t).z - OFF) / PIN_R))))) / 51.4286
    if t <= LIFT: return max(0.0, f(t))
    return 1 + max(0, f(LIFT) - 1) * max(0, 1 - (t - LIFT) / .10)


POSE = R.pose_side
def pose(turn=0.0, step=None, **k):
    POSE(turn=turn, step=-(stepped(turn) if step is None else step), **k); a, b, a0, b0 = drive(turn), tip(turn), drive(0), tip(0); T_ = lambda v: Matrix.Translation(v * .001); g = np.arctan2(b.z - a.z, b.x - a.x) - np.arctan2(b0.z - a0.z, b0.x - a0.x); m = T_(a) @ Matrix.Rotation(-g, 4, 'Y') @ T_(-a0)
    for o in bpy.data.objects:
        if o.get('bone') == 'pawl': o.matrix_world = m
    bpy.context.view_layer.update()


def use():
    """Make every tool that moves the gun move this version."""
    R.pose_side = pose; R.CHAMBER = 1; R.RUNS['turn'] = [dict(turn=t) for t in np.linspace(0, 1, 41)]; [s.setdefault('step', 0) for r in ('gauge', 'shot', 'open', 'eject') for s in R.RUNS[r]]; R.DIAL_ = V((-61.5, 19.6, -19.5)) + SHIFT
    R.JOINED += [{'CrankPin', 'ReturnCrank'}, {'DrivePin', 'Pawl'}, {'DrivePin', 'PawlEye'}]


def add():
    D = bpy.data.objects; drop = lambda *n: [D.remove(D[q]) for q in n if q in D]
    drop('Ratchet', 'RodScrewA', 'RodScrewASlot', 'Shield', 'LatchLever'); y = 10.6 - 2.2 * P['sunk']; rr = P['wheel'] + 1.3; r = 21.9
    for o in D:                                                  # the gauge, up and back
        if o.type == 'MESH' and o.name.rstrip('0123456789') in ('GaugeCase', 'GaugeFace', 'GaugeGlass', 'GaugeHub', 'GaugeMark', 'GaugeNeck', 'Tick', 'Figure', 'Needle'): o.data.transform(Matrix.Translation(SHIFT * .001))
    drop('GaugeNeck'); lathe('GaugeNeck', [(-9, 2.6), (-3, 2.6)], 'Brass', at=R.DIAL_, axis=FACE_, n=40)
    # the shield stands 3 mm back so that the pins can turn and swing out in front of it; only the pad behind the top chamber stays forward to take the recoil. A window low on the left
    lathe('Shield', [(-57.4, 0), (-57.4, r - .2), (-58.0, r + .3), (-59.4, r - .5), (-61.6, r - 2.9), (-65.5, r - 10), (-66.5, 8), (-66.5, 0)], 'Iron', at=(0, 0, R.AX), n=120, smooth=50)
    win = [(-50, -9.0), (-58.4, -9.0), (-61.4, -12.6), (-64.6, -17.8), (-73, -29), (-72, -44), (-50, -44)]; q = plate('Cutter', win, 30, 'Ink', at=(0, 10.6 + 15, 0))
    lathe('Pad', [(-60, 0), (-60, 6.4), (-54.9, 6.4), (-54.5, 6.0), (-54.5, 0)], 'Iron', at=(0, 0, 0), n=48, smooth=35); cut(D['Pad'], [box(-90, -40, -40, 40, 2.0, 60), box(-90, -40, -3.9, 3.9, -40, 40)], .3); R.own('Pad')
    cut(D['Frame'], [box(-57.4, -50, -40, 40, -38.2, -7.2), lathe('Cutter', [(-57.4, 17.6), (-57.4, 22.4), (-50, 22.4), (-50, 17.6), (-57.4, 17.6)], 'Ink', at=(0, 0, R.AX), n=120, cap=False), box(-57.4, -50, 5.6, 30, 1, 8), box(-57.4, -50, -30, -5.6, 1, 8)], .3); R.own('Frame')
    cut(D['Shield'], [box(-90, -40, -40, 40, 7.0, 60), box(-90, -40, -40, 40, -80, W(0, 334)[1]), box(-90, W(1022, 0)[0], -3.9, 3.9, -40, 40), rod(tuple(R.WHEEL), (0, 1, 0), rr + 1.2, y - 3.4, 40, 90), q], .5, 3, 45); R.own('Shield')
    plate('LatchLever', smoothloop([(-60.8, -.5), (-65, 1.2), (-70.5, -1.6), (-77, -6.4), (-79.4, -10.4), (-76.4, -11.0), (-71, -7.6), (-65, -4.6)], 5), 2.6, 'Nickel', at=(0, 10.4, 0), bevel=.6)      # the thumb now finds it behind the shield, beside the hammer
    was = made()
    for i in range(7): t = tau * (i + .5) / 7; at = (0, PIN_R * sin(t), R.AX + PIN_R * cos(t)); lathe(f'DrumPin{i}', [(-56.4, 0), (-56.4, 1.1), (-56.05, 1.45), (-53.7, 1.45), (-53.5, 2.1), (-52.8, 2.1), (-52.8, 0)], 'Polished', at=at, n=28, smooth=35)
    of('cylinder', was); was = made(); a = R.pin_(0); b = drive(0); d = (b - a).normalized(); n = V((-d.z, 0, d.x)); L = (b - a).length
    out = [(-3.3 * cos(k), -3.3 * sin(k)) for k in np.linspace(-pi / 2, pi / 2, 14)][::-1] + [(L + 2.9 * sin(k), -2.9 * cos(k)) for k in np.linspace(0, pi, 14)]; plate('ReturnCrank', out, 1.7, 'Steel', at=a + V((0, PLATE + .85, 0)), u=d, v=n, bevel=.35); R.flush('ReturnBolt', a + V((0, PLATE + 1.7, 0)), (0, 1, 0), 1.9, turn=.5)
    lathe('DrivePin', [(PLATE + .4, 1.9), (PAWL + 2.5, 1.9), (PAWL + 2.5, 2.7), (PAWL + 3.1, 2.7), (PAWL + 3.4, 2.3), (PAWL + 3.4, 0)], 'Polished', at=b, axis=(0, 1, 0), n=36, smooth=35); of('wheel', was)
    was = made(); f = tip(0); d = (f - b).normalized(); n = V((-d.z, 0, d.x)); at = b + V((0, PAWL + 1.1, 0)); m = LONG
    plate('Pawl', smoothloop([(2.6, -2.0), (m * .3, -1.6), (m * .62, -1.5), (m - 4, -2.0), (m - .6, -2.0), (m + 1.0, -1.0), (m + .9, .4), (m - .2, .9), (m - 4, .8), (m * .62, 1.3), (m * .3, 1.6), (2.6, 2.0)], 4), 2.2, 'Nickel', at=at, u=d, v=n, bevel=.4)
    lathe('PawlEye', [(PAWL - .2, 2.0), (PAWL - .2, 3.5), (PAWL + 2.4, 3.5), (PAWL + 2.4, 2.0)], 'Brass', at=b, axis=(0, 1, 0), n=40, cap=False, bevel=.3)
    lathe('Roller', [(11.4, 0), (11.4, .9), (11.7, 1.22), (PAWL - .2, 1.22), (PAWL + 2.4, 1.22), (20.9, 1.22), (21.2, .9), (21.2, 0)], 'Polished', at=f, axis=(0, 1, 0), n=28, smooth=35); of('pawl', was)

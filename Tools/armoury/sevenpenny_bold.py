"""Bold concepts for Oakum's steam revolver. Each one starts from a different steam idea, not from a different trim.
All keep one barrel, seven shots in something that turns, dry steam and no atomic look.

    python Tools/armoury/sevenpenny_bold.py --out DIR [--only wheel,horn,jaw,beam,globe,lung] [--samples 16] [--scale .5]
"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import pi, sin, cos, tau, radians
from mathutils import Vector
import starling as T, surfaces, sevenpenny as M, sevenpenny_climb as K
from sevenpenny import *

V = Vector
def ring(n, R, r, mat, at, axis=(0, 1, 0), seg=72, sq=1): lathe(n, [(sq * r * sin(t), R + r * cos(t)) for t in np.linspace(0, tau, 21)], mat, at=at, axis=axis, n=seg, cap=False, smooth=60)
def band(n, x, r, w, h, mat='Brass', at=(0, 0, 0), axis=(1, 0, 0)): lathe(n, [(x - w, r - 1), (x - w, r + h * .6), (x - w * .7, r + h), (x + w * .7, r + h), (x + w, r + h * .6), (x + w, r - 1)], mat, at=at, axis=axis, n=96, cap=False, smooth=30)
def arc(c, r, a, b, n=40): return [(c[0] + r * cos(radians(t)), c[1] + r * sin(radians(t))) for t in np.linspace(a, b, n)]
def crescent(c, r0, r1, a, b, n=48): return arc(c, r1, a, b, n) + arc(c, r0, b, a, n)
def bar(n, a, b, r, mat='Steel', **k): tube(n, [a, b], r, mat, n=20, **k)


def drum(x0, x1, z, R, mat='Copper', shots=7, r=6.0, orbit=None, glass=True, flutes=.12):
    """A turning cylinder with its axis along the barrel. The top chamber is in line with the bore."""
    o = orbit or R * .66; c = (0, 0, z)
    fl = lambda d, t: 1 - flutes * max(0, 1 - ((((t / tau * shots + .25 * shots + .5) % 1) - .5) / .2) ** 2) ** .75 if x0 + 7 < d < x1 - .5 else 1
    lathe('Drum', [(x0, 0), (x0, R - 1), (x0 + 1, R)] + [(x, R) for x in np.linspace(x0 + 6.8, x1 - 1, 30)] + [(x1, R - 1.6), (x1, 0)], mat, at=c, n=shots * 36, flute=fl, smooth=32)
    P = [(o * sin(tau * i / shots), z + o * cos(tau * i / shots)) for i in range(shots)]
    cut(bpy.data.objects['Drum'], [rod((0, y, h), (1, 0, 0), r, x0 - 2, x1 + 2) for y, h in P], .3)
    for i, (y, h) in enumerate(P): lathe(f'Nose{i}', [(x1 - 13, 5.7), (x1 - 9, 5.7), (x1 - 5, 4.6), (x1 - 3, 2.6), (x1 - 2.4, 0)], 'Copper', at=(0, y, h), n=28)
    for i, x in enumerate((x0 + 4, x1 - 4.5)): band(f'DrumBand{i}', x, R, 2.1, .9, at=c)
    if glass:
        for i in range(shots):
            t = tau * i / shots; out = V((0, sin(t), cos(t))); side = V((0, cos(t), -sin(t))); a, b = x0 + 11, x1 - 10
            slot = lambda e, h: smoothloop([(a - e, -h), (b + e, -h), (b + e + h * .7, 0), (b + e, h), (a - e, h), (a - e - h * .7, 0)], 4)
            plate(f'Bezel{i}', slot(.8, 3.4), 1.8, 'Brass', at=V(c) + out * (R - .2), v=side, bevel=.3); plate(f'Face{i}', slot(0, 2.3), .5, 'Porcelain', at=V(c) + out * (R + .7), v=side); plate(f'Water{i}', [(a - 1, -2.1), ((a + b) / 2 + 2, -2.1), ((a + b) / 2 + 2, 2.1), (a - 1, 2.1)], .5, 'Water', at=V(c) + out * (R + .85), v=side)


def octbarrel(x0, x1, r0, r1, mat='Nickel', z=0):
    octo = lambda d, t: (cos(pi / 8) / cos(((t + pi / 8) % (pi / 4)) - pi / 8)) if x0 + 2 < d < x1 - 1 else 1
    lathe('Barrel', [(x0, r0 - 1), (x0 + 2, r0), (x0 + 2.01, r0 + .2), (x1 - 1.01, r1), (x1, r1 - 1), (x1, 6.4), (x1 - 1.5, BORE), (x0, BORE)], mat, at=(0, 0, z), n=96, flute=octo, cap=False, smooth=24)
    lathe('BoreLiner', [(x0, 0), (x0, BORE - .04), (x1 - 1, BORE - .04)], 'Bore', at=(0, 0, z), n=40, cap=False)


def trigger(x=-47, z=-45, s=1.0):
    t = smoothloop([(x - 4, z + 3), (x + 3, z + 3.4), (x + 5.4, z - 3), (x + 4.6, z - 11), (x + 7.0, z - 19), (x + 11.0, z - 25.5), (x + 9.0, z - 26.6), (x + 3.4, z - 21), (x - .8, z - 12), (x - 3.4, z - 4)], 6); plate('Trigger', t, 6.2, 'Steel', bevel=1.3, seg=4, smooth=50)


def guard(pts, mat='FrameBrass', r=3.2, w=6.2):
    P = [V((x, 0, z)) for x, z in smoothline(pts, 8)]; s = []
    for i, p in enumerate(P): t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); k = sin(pi * i / (len(P) - 1)) ** .6; s.append((p, V((t.z, 0, -t.x)), r - .9 * k, (0, 1, 0), w - 1.6 * k, 2.8))
    loft('Guard', s, mat, n=28, smooth=50)


def grip(kind='palm', butt=.9, mat='OldBone', strap='Nickel', lanyard=True):
    K.G.clear(); K.G.update(steam='', grip=kind, butt=butt, grip_mat=mat); K.G.update(lanyard=1 if lanyard else 0); K.grip()
    for n in ('StrapFront', 'StrapBack'): K.swap(n, strap)


def sights(rear, front, h=5, w=7):
    x, z = rear; plate('RearSight', [(-5.2, 0), (5.2, 0), (4.8, h), (1.3, h), (1.3, h - 2.4), (-1.3, h - 2.4), (-1.3, h), (-4.8, h)], 5, 'Blackened', at=(x, 0, z), u=(0, 1, 0), bevel=.3)
    x, z, t = front; plate('FrontSight', smoothloop([(x - w, z), (x + w, z), (x + min(3, w), t - 1), (x + 1, t), (x - 1.5, t - 2)], 5), 2.4, 'Steel', bevel=.4); lathe('SightBead', [(-1.2, 1.3), (.1, 1.3), (.4, 0)], 'Brass', at=(x - .6, 0, t - 1.6), axis=(-1, 0, .1), n=20)


def gauge(at, face, s=1.0, needle=-20):
    q = dict(at=at, axis=face, n=64); lathe('GaugeCase', [(d * s, r * s) for d, r in ((-7, 4.6), (-5, 8), (-3, 9.2), (.6, 9.4), (1.1, 9.9), (2.8, 9.9), (3.4, 9.3), (3.2, 8.4), (1, 8.2))], 'Brass', cap=False, smooth=40, **q); lathe('GaugeFace', [(1.0 * s, 0), (1.0 * s, 8.4 * s)], 'Dial', cap=False, **q)
    F = V(face).normalized(); up = V((0, 0, 1)); up = (up - F * up.dot(F)).normalized(); rt = up.cross(F).normalized(); p = lambda t, r, h: V(at) + F * h * s + (up * cos(t) + rt * sin(t)) * r * s
    for k in range(21): t = radians(-120 + 12 * k); tube(f'Tick{k}', [p(t, 5.9 if k % 5 == 0 else 6.7, 1.15), p(t, 7.8, 1.15)], .22 * s, 'Red' if k >= 17 else 'Ink', n=6)
    t = radians(needle); tube('Needle', [p(t + pi, 2.4, 1.7), p(t, 7, 1.7)], [.5 * s, .15 * s], 'Ink', n=6); lathe('GaugeHub', [(1.4 * s, .9 * s), (2.2 * s, 0)], 'Brass', **{**q, 'n': 20})


# ---------------------------------------------------------------- the six

def wheel():
    """THE DRIVER. No cylinder: a locomotive's driving wheel stands on edge, and its seven copper spokes are the seven chambers.
    The trigger throws a connecting rod that hauls the next spoke round to the barrel. Spent steam leaves by the chimney, which carries the front sight."""
    c = V((-18, 0, 0)); R = 28; C = (c.x, 0)
    for i in range(7):
        a = tau * i / 7; d = V((cos(a), 0, sin(a))); lathe(f'Spoke{i}', [(6, 5.2), (9, 6.6), (10, 7.4), (12, 7.4), (12.5, 6.8), (21.5, 6.8), (22, 7.6), (24.2, 7.6), (24.6, 6.0)], 'Copper', at=c, axis=d, n=40, smooth=35)
        lathe(f'Mouth{i}', [(R + .8, 5.7), (R - 4, 5.7), (R - 4, 0)], 'Bore', at=c, axis=d, n=32, cap=False); lathe(f'Collar{i}', [(24, 6), (24, 8.0), (R + 1.2, 8.0), (R + 1.2, 5.7), (24, 5.7)], 'Brass', at=c, axis=d, n=40, cap=False, smooth=30); lathe(f'Rivet{i}', [(R - 6, 5.4), (R - 3, 4.4), (R - 1, 2.6), (R - .4, 0)], 'Copper', at=c, axis=d, n=28)
    for y in (1, -1):
        ring(f'Rim{y}', R - 1.6, 1.9, 'Nickel', c + V((0, y * 7.6, 0)), sq=1.1); lathe(f'Hub{y}', [(0, 12), (8.6, 12), (9.4, 11), (9.6, 8.5), (12.2, 8), (13, 6.6), (13, 0)], 'Nickel' if y > 0 else 'Brass', at=c, axis=(0, y, 0), n=64, smooth=35)
    plate('Counterweight', crescent(C, 15.5, 25.2, 196, 292), 3.4, 'Nickel', at=(0, 8.8, 0), bevel=.6)
    f = plate('Frame', crescent(C, R + 3, R + 9.5, 38, 322, 90), 15, 'Iron', bevel=1.4, seg=4, smooth=45)
    plate('Throat', [(9, 13), (4, 23), (7, 27), (22, 14.5), (24, 11), (24, -11), (20, -15), (7, -27), (4, -23), (9, -13)], 14, 'Iron', bevel=1.6, seg=4); lathe('Breech', [(12, 10), (12, 12.4), (27, 12.4), (28, 11.6), (30, 11.6), (30, 9)], 'Brass', n=64, cap=False, smooth=30)
    plate('Tang', smoothloop([(-49, 14), (-58, 11), (-72, 0), (-83, -12), (-85, -24), (-78, -44), (-68, -56), (-58, -54), (-36, -50), (-24, -38), (-40, -31), (-50, -15)], 6), 17, 'Iron', bevel=2.4, seg=4, smooth=50)
    plate('Splasher', crescent(C, R + 9.2, R + 11, 52, 150, 60), 19, 'Brass', bevel=.5)
    for y in (1, -1): plate(f'SplasherLip{y}', crescent(C, R + 4.5, R + 9.4, 52, 150, 60), 1.4, 'Brass', at=(0, y * 8.6, 0), bevel=.3); rivets(f'SplR{y}', [((C[0] + (R + 7) * cos(radians(t)), y * 9.2, (R + 7) * sin(radians(t))), (0, y, 0)) for t in range(58, 150, 11)], 1.0, 'Copper')
    pin = c + V((17 * cos(radians(48)), 0, 17 * sin(radians(48)))); hd = V((-72, 0, 7))
    lathe('CrankPin', [(6, 3.4), (18, 3.4), (18.6, 2.8), (18.6, 0)], 'Polished', at=pin, axis=(0, 1, 0), n=32)
    d = (hd - pin).normalized(); n = V((-d.z, 0, d.x)); L = (hd - pin).length
    plate('Rod', [(0, -2.6), (L * .5, -3.6), (L, -2.4), (L, 2.4), (L * .5, 3.6), (0, 2.6)], 3.0, 'Nickel', at=pin + V((0, 14.5, 0)), u=d, v=n, bevel=.5); plate('RodFlute', [(9, -1.0), (L * .5, -1.9), (L - 9, -1.0), (L - 9, 1.0), (L * .5, 1.9), (9, 1.0)], .5, 'Red', at=pin + V((0, 16.0, 0)), u=d, v=n)
    for q, p in (('A', pin), ('B', hd)): lathe(f'RodEye{q}', [(12.2, 3), (12.2, 6), (17, 6), (17, 3)], 'Brass', at=p, axis=(0, 1, 0), n=48, cap=False, bevel=.4)
    for z in (13.2, .8): plate(f'Slide{z}', [(-94, z - 1.4), (-55, z - 1.4), (-55, z + 1.4), (-94, z + 1.4)], 5, 'Nickel', at=(0, 13.5, 0), bevel=.4)
    plate('SlideEnd', [(-96, -1.5), (-92, -1.5), (-92, 15.5), (-96, 15.5)], 7, 'Brass', at=(0, 13.0, 0), bevel=.6); plate('SlideFoot', [(-62, -3), (-54, -3), (-54, 15), (-62, 15)], 11, 'Iron', at=(0, 9.6, 0), bevel=.8); plate('Crosshead', [(-79, 2.4), (-65, 2.4), (-65, 11.6), (-79, 11.6)], 6.4, 'Brass', at=(0, 13.5, 0), bevel=.8)
    lathe('HeadPin', [(10, 2.9), (18.4, 2.9), (18.9, 0)], 'Polished', at=hd, axis=(0, 1, 0), n=28)
    octbarrel(27, 118, 10.6, 9.6); band('BarrelBand', 74, 10, 2.4, 1.6)
    lathe('ChimneyFoot', [(7, 9.6), (10.2, 9.0), (12, 7.4), (14, 6.2)], 'Brass', at=(101, 0, 0), axis=(0, 0, 1), n=56, smooth=60); lathe('Chimney', [(13, 5.8), (27, 5.2), (28, 6.4), (33, 9.0), (34.6, 9.2), (35.4, 8.6), (35.2, 7.4), (28, 4.4), (20, 4)], 'Iron', at=(101, 0, 0), axis=(0, 0, 1), n=56, cap=False, smooth=50); band('ChimneyBand', 29.6, 7, 1.2, 1.0, at=(101, 0, 0), axis=(0, 0, 1))
    sights((-18, 38), (101, 34, 43.5), 5, 2); gauge((-57, 5, 24), (-.9, .25, .38), .82); bar('GaugePipe', (-54, 4, 21), (-49, 2, 13), 2.4, 'Brass')
    trigger(-48, -47); guard([(-22, -36), (-24, -52), (-31, -68), (-44, -76), (-57, -71), (-66, -55)], 'Iron'); grip('palm', strap='Iron')


def horn():
    """THE HORN. An instrument maker built it: one brass pipe carries the steam from the butt, round the knuckles, round the cylinder and out of the bell.
    Three valves stop the pipe. The gun plays a note when it fires, and a tuner could tell whose gun it was."""
    drum(-41, -.6, -15.5, 23.6, 'Nickel', glass=True)
    plate('Frame', smoothloop([(16, 11), (2, 13.4), (-20, 14), (-44, 13), (-56, 11), (-62, 2), (-72, -8), (-82, -19), (-80, -34), (-68, -56), (-56, -52), (-30, -47), (0, -45), (13, -36), (17, -20)], 6), 13, 'Iron', bevel=2, seg=4); cut(bpy.data.objects['Frame'], [box(-41.8, .4, -20, 20, -41, 9.0)], .6)
    lathe('Shield', [(-42, 23)] + smoothline([(-46, 23.6), (-52, 19), (-57, 9)], 6) + [(-57, 0), (-42, 0)], 'Brass', at=(0, 0, -15.5), n=80, smooth=55)
    prof = [(12, 9), (13, 11.6), (16, 11.6), (17, 9.4), (60, 9.0), (80, 9.6), (95, 11.4), (106, 14.6), (114, 19.4), (119, 25.0), (121, 28.6), (122.2, 29.4), (122.6, 28.6), (120, 23.6), (114, 17.4), (104, 12), (90, 8), (70, 6.2), (12, 6.2)]
    lathe('Bell', prof, 'Brass', n=120, cap=False, smooth=60); ring('BellWire', 28.7, 1.0, 'Nickel', (121.6, 0, 0), (1, 0, 0), 120); lathe('BoreLiner', [(100, 0), (100, 11)], 'Bore', n=40, cap=False)
    for k, x in enumerate((74, 78.4, 82.8)): band(f'BellBand{k}', x, 9.3 + .35 * k, .9, .9, 'Nickel')
    for k in range(9):                                       # engraved plumes round the bell
        t = tau * k / 9; o = V((0, cos(t), sin(t))); tube(f'Engrave{k}', [V((x, 0, 0)) + o * (r + .15) for x, r in ((92, 10.9), (100, 12.7), (106, 14.6), (111, 17.3), (115, 20.4))], [.2, .5, .6, .5, .2], 'Ink', n=6)
    for k, x in enumerate((26, 42, 58)):                     # the valves
        lathe(f'Valve{k}', [(-22, 0), (-22, 4.5), (-20.6, 6.4), (-19, 6.6), (-18, 7.6), (-15.6, 7.6), (-15, 6.8), (11, 6.8), (11.6, 7.6), (14, 7.6), (15, 6.4), (15.4, 2.2)], 'Nickel', at=(x, 0, -1), axis=(0, 0, 1), n=56, smooth=32); h = (22.5, 18.6, 22.5)[k]
        bar(f'ValveStem{k}', (x, 0, 12), (x, 0, h), 1.7, 'Polished'); lathe(f'ValveCap{k}', [(0, 2), (.4, 5.4), (1.6, 6.0), (2.6, 5.8), (2.8, 4.6)], 'Brass', at=(x, 0, h - 1), axis=(0, 0, 1), n=40, smooth=40); lathe(f'Pearl{k}', [(2.2, 4.7), (3.0, 3.6), (3.3, 0)], 'Porcelain', at=(x, 0, h - 1), axis=(0, 0, 1), n=40, smooth=60)
    path = smoothline([(-107, 0, -103), (-103, 0, -114), (-90, 0, -117), (-75, 0, -105), (-62, 0, -90), (-46, 0, -82), (-29, 0, -78), (-13, 4, -67), (1, 12, -52), (12, 19, -36), (18, 20, -19), (21, 13, -5), (23, 5, 0)], 9)
    tube('Pipe', path, 4.3, 'Brass', n=24)
    for i in (4, 30, 47, 64, 80, 96): p, q = V(path[i]), V(path[i + 1]); band(f'Ferrule{i}', 0, 4.3, 2.2, 1.3, 'Nickel', at=p, axis=q - p)
    sights((-46, 13.6), (119, 25, 36), 9, 2.4)
    h = smoothloop([(-58, 4), (-60, -8), (-68, -6), (-74, 5), (-84, 13), (-92, 13), (-93, 16), (-84, 19), (-73, 14), (-64, 9)], 6); plate('Hammer', h, 6.4, 'Steel', bevel=.9, seg=3)
    gauge((-52, 14, 4), (-.86, .30, .41), .9); trigger(); grip('bird', .86, 'Ebony', 'Brass', False)


def jaw():
    """THE BITE. The frame is one long jawbone from something that died in the dry sea. It holds the barrel in its teeth.
    Iron staples and copper wire keep it together: every owner mended it, and none of them is alive."""
    drum(-41, -.6, -15.5, 23.8, 'Copper')
    spine = smoothline([(-121, 0, -117), (-119, 0, -100), (-108, 0, -78), (-97, 0, -54), (-86, 0, -30), (-73, 0, -7), (-55, 0, 13), (-32, 0, 20), (-6, 0, 19.5), (20, 0, 16.5), (52, 0, 15.5), (84, 0, 13.5), (108, 0, 9), (121, 0, 1)], 7); N = len(spine); s = []
    U = np.linspace(0, 1, N); up = np.interp(U, [0, .08, .3, .42, .5, .62, .8, .93, 1], [19, 16.5, 15.5, 15, 8.0, 8.4, 7.4, 5.5, 2.0]); wd = np.interp(U, [0, .08, .3, .42, .55, .7, .9, 1], [13.5, 11.5, 12.5, 10.5, 10, 11, 8.4, 2.4])
    for i, p in enumerate(spine):
        p = V(p); t = (V(spine[min(i + 1, N - 1)]) - V(spine[max(i - 1, 0)])).normalized(); k = 1 + .035 * sin(i * 1.7) + .03 * sin(i * .63 + 1); s.append((p, V((-t.z, 0, t.x)), up[i] * k, (0, 1, 0), wd[i] * (2 - k), 2.25))
    loft('Jaw', s, 'OldBone', n=64, smooth=70)
    w = [(c, a, h + 1.0 + .75 * abs(sin(i * pi / 2)), b, d + 1.0 + .75 * abs(sin(i * pi / 2)), q) for i, (c, a, h, b, d, q) in enumerate([tuple(x if j not in (2, 4) else x for j, x in enumerate(s[k])) for k in range(8, 24)])]
    fine = []                                                # cord wound on the hand: one ridge for each turn
    for i in range(len(w) - 1):
        for f in np.linspace(0, 1, 8, endpoint=False):
            (c0, a0, h0, b0, d0, q0), (c1, a1, h1, b1, d1, q1) = s[8 + i], s[9 + i]; e = .5 + 1.2 * abs(sin(f * tau)); fine.append((c0.lerp(c1, f), a0.lerp(a1, f), h0 * (1 - f) + h1 * f + e, b0, d0 * (1 - f) + d1 * f + e, q0))
    loft('Wrap', fine, 'Leather', n=48, smooth=60)
    plate('Horn', smoothloop([(-52, 22), (-62, 18), (-74, 8), (-84, -6), (-93, -7), (-99, 1), (-96, 3), (-88, 5), (-80, 16), (-70, 26), (-60, 30)], 7), 9, 'OldBone', bevel=3.2, seg=5, smooth=70)
    for y in (1, -1):                                        # the cheek runs down behind the cylinder to the trigger
        S = smoothline([(-60, y * 7, 6), (-62, y * 10, -14), (-58, y * 10, -34), (-46, y * 8, -47), (-28, y * 6, -51), (-8, y * 5, -48), (6, y * 5, -38), (14, y * 5, -22), (17, y * 6, -4), (20, y * 7, 10)], 6); s = []; n = len(S)
        for i, p in enumerate(S): p = V(p); t = (V(S[min(i + 1, n - 1)]) - V(S[max(i - 1, 0)])).normalized(); s.append((p, t.cross(V((0, 1, 0))).normalized(), 8.2 - 4.0 * sin(pi * i / (n - 1)), (0, 1, 0), 4.6, 2.2))
        loft(f'Cheek{y}', s, 'OldBone', n=36, smooth=70)
    octbarrel(1, 128, 10.6, 9.4, 'Iron', 0); ring('Crown', 8.4, 1.9, 'Brass', (127.4, 0, 0), (1, 0, 0))
    for y in (1, -1):
        for k, x in enumerate((27, 38, 49.5, 61, 72.5, 84, 95, 105)):
            L = (15, 17, 20, 17, 16, 21, 15, 12)[k]; a = V((x, y * 8.6, 11 - .03 * (x - 27))); m = a + V((-1, y * 3.8, -L * .5)); e = a + V((-4.6, y * .2, -L)); P = smoothline([a, a + V((0, y * 2.6, -L * .25)), m, e], 6); tube(f'Tooth{y}{k}', P, list(np.interp(np.linspace(0, 1, len(P)), [0, .35, .8, 1], [4.4, 3.9, 2.0, .3])), 'Porcelain', n=18, smooth=70); ring(f'Gum{y}{k}', 3.9, .8, 'Copper', a + V((0, y * 1.4, -1.6)), (0, y * .4, -1), 24)
    for k, x in enumerate((112, 114.6, 117.2)): ring(f'Lash{k}', 10.6 - .3 * k, 1.1, 'Copper', (x, 0, .6), (1, 0, .05), 64)
    for y in (1, -1):
        for k, (x, z, a) in enumerate(((-66, -8, .9), (-76, -20, .5), (-84, -34, .4), (-20, 21.5, 0), (8, 17, 0))):
            w = 12 if k < 3 else 11; u = V((cos(a), 0, sin(a))); p = V((x, y * (w + .5), z)); tube(f'Staple{y}{k}', [p - u * 6 - V((0, y * 3, 0)), p - u * 6, p + u * 6, p + u * 6 - V((0, y * 3, 0))], 1.1, 'Iron', n=10)
        tube(f'Crack{y}', [(-74, y * 12.8, -13), (-79, y * 13.2, -22), (-78, y * 13.2, -30), (-85, y * 12.6, -38)], [.2, .5, .5, .1], 'Ink', n=6)
    lathe('EyeBoss', [(-3, 9), (2, 8.4), (3, 7.4), (3, 5.6)], 'Brass', at=(-58, 11, -8), axis=(0, 1, 0), n=48, smooth=40); gauge((-60, 13.4, 9), (-.86, .30, .41), .85)
    lathe('ButtCap', [(0, 14), (2, 15), (4, 14), (6, 9), (7, 0)], 'Iron', at=(-121.5, 0, -115), axis=(-.1, 0, -.99), n=48, smooth=50)
    h = smoothloop([(-50, 24), (-56, 27), (-64, 33), (-72, 42), (-70, 45), (-62, 40), (-54, 36), (-46, 33), (-44, 26)], 6); plate('Hammer', h, 6, 'Steel', bevel=.9, seg=3)
    trigger(-50, -47); guard([(-16, -49), (-21, -62), (-31, -73), (-45, -77), (-62, -73), (-78, -64), (-88, -54)], 'Iron', 2.8, 5.4); sights((-28, 26), (108, 14, 33.5), 6)


def beam():
    """THE BEAM ENGINE. A walking beam rides on the gun and rocks once for every shot: down at the back it cocks the lock, down at the front it pumps the
    next charge. The flywheel turns the cylinder. The player aims under the beam, through the engine."""
    drum(-41, -.6, -15.5, 23.8, 'Copper')
    plate('Frame', smoothloop([(24, 11.4), (8, 13.4), (-20, 14), (-46, 13), (-57, 9), (-64, 0), (-72, -8), (-82, -19), (-80, -34), (-68, -56), (-56, -52), (-30, -50), (-2, -48), (12, -38), (18, -24), (24, -12)], 6), 15, 'Nickel', bevel=2, seg=4); cut(bpy.data.objects['Frame'], [box(-41.8, .4, -20, 20, -41.5, 9.0)], .6)
    octbarrel(20, 124, 11.2, 9.8); band('Root', 24, 11.2, 2.6, 1.4); lathe('Muzzle', [(112, 9), (112, 11.4), (115, 11.4), (116, 12.2), (124, 12.2), (125, 11), (125, 6.4), (112, 6.4)], 'Brass', n=80, cap=False, smooth=30)
    P = V((-16, 0, 42))
    for y in (1, -1):                                        # the A frame
        for q, x in ((0, -34), (1, 4)): tube(f'Leg{y}{q}', [(x, y * 8.6, 11), (P.x + (1.6 if q else -1.6), y * 8.6, 40)], [2.5, 1.9], 'Iron', n=20); lathe(f'Foot{y}{q}', [(0, 4.4), (1.6, 4.4), (2.6, 3.2)], 'Brass', at=(x, y * 8.6, 9.5), axis=(0, 0, 1), n=28)
        lathe(f'Trunnion{y}', [(-2.6, 5.6), (2.6, 5.6), (3.4, 4.6), (3.6, 0)], 'Brass', at=(P.x, y * 8.6, 42), axis=(0, y, 0), n=40, smooth=35); bar(f'Tie{y}', (-25.5, y * 8.6, 25), (-6, y * 8.6, 25), 1.2, 'Brass')
    bar('BeamPin', P + V((0, -9, 0)), P + V((0, 9, 0)), 2.6, 'Polished')
    a = radians(-7); u = V((cos(a), 0, sin(a))); v = V((-sin(a), 0, cos(a)))
    b = plate('Beam', [(-52, -2.6), (-30, -5.4), (0, -7.4), (30, -5.4), (56, -2.6), (56, 2.6), (30, 5.4), (0, 7.4), (-30, 5.4), (-52, 2.6)], 7, 'Red', at=P, u=u, v=v, bevel=.6)
    cut(b, [plate('Cutter', q, 20, 'Ink', at=P, u=u, v=v) for q in ([(8, -3.6), (24, -2.6), (24, 2.6), (8, 3.6)], [(-24, -2.6), (-8, -3.6), (-8, 3.6), (-24, 2.6)], [(29, -2.2), (44, -1.2), (44, 1.2), (29, 2.2)], [(-42, -1.2), (-29, -2.2), (-29, 2.2), (-42, 1.2)])], .4)
    for n, sgn in (('T', 1), ('B', -1)): plate(f'BeamEdge{n}', [(x, sgn * (z + e)) for e, xs in ((0, 1), (1.1, -1)) for x, z in ((-52, 2.6), (-30, 5.4), (0, 7.4), (30, 5.4), (56, 2.6))[::xs]], 9, 'Brass', at=P, u=u, v=v, bevel=.25)
    lathe('BeamBoss', [(-4.6, 6.4), (4.6, 6.4), (5, 5.6), (5, 0)], 'Brass', at=P, axis=(0, 1, 0), n=40)
    f, r = P + u * 56, P - u * 52
    for n, e in (('F', f), ('R', r)): lathe(f'End{n}', [(-5.4, 0), (-5.4, 4.6), (5.4, 4.6), (5.4, 0)], 'Brass', at=e, axis=(0, 1, 0), n=36, bevel=.5)
    lathe('Pump', [(8, 9.4), (10, 9.6), (11, 8.2), (11.6, 7.2), (22, 7.2), (22.6, 8.2), (24.4, 8.2), (25, 6.6), (26.4, 3.4), (26.4, 0)], 'Copper', at=(f.x, 0, 0), axis=(0, 0, 1), n=56, smooth=35); bar('PumpRod', (f.x, 0, 24), f, 1.9, 'Polished'); band('PumpBand', 17, 7.2, 1.3, .8, at=(f.x, 0, 0), axis=(0, 0, 1))
    for y in (1, -1): plate(f'Link{y}', [(-1.8, 0), (1.8, 0), (1.8, 30), (-1.8, 30)], 1.8, 'Nickel', at=r + V((0, y * 5.6, 0)), u=(1, 0, 0), v=V((0, 0, -1)), bevel=.3)
    h = smoothloop([(-58, 8), (-61, -4), (-70, -5), (-76, 4), (-86, 12), (-94, 13), (-94, 16.6), (-84, 18.6), (-72, 19.4), (-63, 17)], 6); plate('Hammer', h, 6.4, 'Steel', bevel=.9, seg=3); bar('LinkPin', r + V((0, -7, -29)), r + V((0, 7, -29)), 2.2, 'Brass')
    w = V((26, 15.5, -10)); ring('Fly', 17.5, 2.6, 'Iron', w, seg=96); ring('FlyLip', 19.0, 1.3, 'Brass', w + V((0, 1.7, 0)), seg=96); lathe('FlyHub', [(-9, 3.4), (-3, 3.4), (-3, 5), (3.2, 5), (4, 4), (4.2, 0)], 'Brass', at=w, axis=(0, 1, 0), n=36)
    for k in range(6): t = tau * k / 6 + .3; d = V((cos(t), 0, sin(t))); m = V((-sin(t), 0, cos(t))); tube(f'FlySpoke{k}', smoothline([w + d * 4, w + d * 9 + m * 1.6, w + d * 13 + m * 1.6, w + d * 16.4], 5), 1.3, 'Iron', n=12)
    lathe('Shield', [(-42, 23.4)] + smoothline([(-46, 24), (-53, 19), (-58, 9)], 6) + [(-58, 0), (-42, 0)], 'Copper', at=(0, 0, -15.5), n=80, smooth=55); gauge((-55, 15, 2), (-.86, .30, .41), .95)
    trigger(); guard([(-10, -49), (-14, -62), (-24, -74), (-40, -77), (-56, -71), (-66, -55)], 'Nickel'); grip('plow', .88); sights((-50, 12), (118, 11, 21.5), 6)


def globe():
    """THE GLOBE. A copper pressure sphere turns inside a brass meridian ring, seven portholes round its waist. The barrel is a spyglass: three brass-bound
    draws that sit short in the holster. The first breath of steam drives it out to its full length with a snap."""
    c = V((-22, 0, -13)); R = 31; tilt = V((1, 0, 0))
    lathe('Ball', [(R * -cos(t), R * sin(t)) for t in np.linspace(0, pi, 61)], 'Copper', at=c, n=7 * 24, smooth=70)
    o = 15.5 if False else 13.0; P = [(o * sin(tau * i / 7), c.z + o * cos(tau * i / 7)) for i in range(7)]; cut(bpy.data.objects['Ball'], [rod((0, y, z), (1, 0, 0), 5.6, 0, 40) for y, z in P] + [rod(c + V((-4, sin(t) * 0, 0)), (0, sin(t), cos(t)), 5.4, R - 3.2, R + 4) for t in (tau * (i + .5) / 7 for i in range(7))], .35)
    for i in range(7):
        t = tau * (i + .5) / 7; d = V((0, sin(t), cos(t))); at = c + V((-4, 0, 0)); q = dict(at=at, axis=d)
        lathe(f'Port{i}', [(R - 3, 5.3), (R - 2.8, 7.6), (R + .4, 7.6), (R + 1.2, 6.8), (R + 1.2, 5.3), (R - 3, 5.3)], 'Brass', n=48, cap=False, smooth=35, **q); lathe(f'PortFace{i}', [(R - 1.2, 0), (R - 1.2, 5.4)], 'Porcelain', n=40, cap=False, **q); lathe(f'PortGlass{i}', [(R + 1.6, 0), (R + 1.2, 3), (R + .5, 5.2)], 'Glass', n=40, cap=False, **q)
        plate(f'PortWater{i}', arc((0, 0), 5.0, 200, 340, 24), .5, 'Water', at=at + d * (R - .7), u=(1, 0, 0), v=d.cross(V((1, 0, 0))))
        for k in range(6): a = tau * k / 6; rivets(f'PortBolt{i}{k}', [(at + d * (R + .2) + V((1, 0, 0)) * 6.4 * cos(a) + d.cross(V((1, 0, 0))) * 6.4 * sin(a) + d * .7, d)], .7, 'Nickel')
    for x in (13, -17): rr = (R * R - x * x) ** .5; ring(f'Seam{x}', rr + .1, 1.4, 'Brass', c + V((x, 0, 0)), (1, 0, 0), 120); rivets(f'Seam{x}R', [(c + V((x + (4 if x > 0 else -4), rr * .915 * sin(t), rr * .915 * cos(t))), V((x + (4 if x > 0 else -4), rr * .9 * sin(t), rr * .9 * cos(t)))) for t in np.linspace(0, tau, 22)[:-1]], 1.0, 'Brass')
    C = (c.x, c.z); m = plate('Meridian', crescent(C, R + 2.4, R + 8, -360 + 14, -14 - 0, 120), 11, 'Brass', bevel=1.2, seg=4, smooth=50)
    for k in range(28):
        t = radians(20 + k * 5.5); a, b = R + 6.6, R + 8.15; tube(f'Degree{k}', [(C[0] + r * cos(t), 0 + y, C[1] + r * sin(t)) for r, y in ((R + 8.1, -3.4 if k % 4 else -5), (R + 8.1, 3.4 if k % 4 else 5))], .3, 'Ink', n=6)
    lathe('Pivot', [(-R - 9, 0), (-R - 9, 6), (-R - 2, 6), (-R - .5, 9), (-R + 2, 10)], 'Nickel', at=c, n=40, smooth=35)
    plate('Tang', smoothloop([(-54, 13), (-66, 7), (-77, -5), (-84, -20), (-80, -36), (-68, -57), (-56, -55), (-38, -51), (-34, -46), (-46, -38), (-56, -22), (-58, -4)], 6), 16, 'Nickel', bevel=2.4, seg=4, smooth=50)
    plate('Neck', smoothloop([(4, 11), (14, 14.5), (26, 13.5), (28, 0), (26, -13), (18, -20), (10, -26), (6, -22), (11, -12), (11, 0)], 6), 15, 'Nickel', bevel=2, seg=4)
    X = [(18, 52, 13.0), (50, 88, 11.0), (86, 122, 9.0)]
    for k, (a, b, r) in enumerate(X):
        lathe(f'Draw{k}', [(a, r - 1.2), (a, r), (b - 5, r - .1), (b - 5, r + 1.4), (b - 4, r + 1.9), (b - 3, r + 1.4), (b - 2.6, r + 1.4), (b - 1.6, r + 1.9), (b - .6, r + 1.4), (b, r + .4), (b, r - 2.2 if k < 2 else 6.4), (b - 3, r - 2.4 if k < 2 else 5.8)], 'Nickel' if k % 2 else ('Leather' if k == 0 else 'Nickel'), n=80, cap=False, smooth=30); band(f'DrawBand{k}', b - 2.8, r + .6, 2.6, 1.6)
    lathe('BoreLiner', [(110, 0), (110, 6.3)], 'Bore', n=40, cap=False); lathe('Lip', [(120, 9), (121, 11.6), (124, 12), (125, 11), (125, 7), (122, 6)], 'Brass', n=80, cap=False, smooth=40)
    h = smoothloop([(-60, 12), (-60, 2), (-68, -2), (-75, 5), (-84, 13), (-93, 14), (-93, 17.6), (-84, 20), (-73, 18), (-65, 18)], 6); plate('Hammer', h, 6.4, 'Steel', bevel=.9, seg=3)
    gauge((-58, 14, -4), (-.86, .30, .41), .9); trigger(-49, -48); guard([(-24, -51), (-25, -62), (-32, -74), (-45, -79), (-58, -72), (-67, -57)], 'Brass'); grip('palm'); sights((-24, 25), (119, 11, 31), 5)


def lung():
    """THE LUNG. A leather bellows stands open between the cylinder and the hand, and the gun breathes. Every squeeze of the trigger folds it and drives one
    breath of steam through one chamber; it fills again by itself with a sigh. The player reads the pressure by how far the gun has breathed in."""
    drum(-34, 5, -15.5, 23.4, 'Copper')
    piv = V((-50, 0, -47)); n = 9; A0, A1 = 74, 128
    for k in range(n):                                       # pleats: fans round one hinge at the trigger
        t = radians(A0 + (A1 - A0) * (k + .5) / n); d = V((cos(t), 0, sin(t))); w = V((-sin(t), 0, cos(t))); q = (A1 - A0) / n; L = 60 - 1.0 * abs(k - 4)
        S = [(piv + d * r, w, max(.7, r * radians(q) * .54), (0, 1, 0), hw, 2.0) for r, hw in ((13, 9), (24, 14.5), (40, 19), (48, 21.5), (55, 20.0), (L, 15.5), (L + 2.0, 9))]; loft(f'Pleat{k}', S, 'Leather', n=40, smooth=60)
        if k: t2 = radians(A0 + (A1 - A0) * k / n); d2 = V((cos(t2), 0, sin(t2))); tube(f'Rib{k}', smoothline([piv + d2 * 14 + V((0, 9.6, 0)), piv + d2 * 40 + V((0, 19.0, 0)), piv + d2 * 50 + V((0, 21.0, 0)), piv + d2 * 57 + V((0, 16, 0)), piv + d2 * 60.5, piv + d2 * 57 + V((0, -16, 0)), piv + d2 * 50 + V((0, -21.0, 0)), piv + d2 * 40 + V((0, -19.0, 0)), piv + d2 * 14 + V((0, -9.6, 0))], 5), .75, 'Brass', n=8)
    for nm, t, dx in (('Front', A0 - 1.5, 1), ('Back', A1 + 1.5, -1)):
        t = radians(t); d = V((cos(t), 0, sin(t))); w = V((-sin(t), 0, cos(t))); plate(f'Board{nm}', smoothloop([(-10, 8), (-19, 32), (-22.5, 48), (-17, 61), (0, 66), (17, 61), (22.5, 48), (19, 32), (10, 8)], 6), 3.6, 'Walnut', at=piv, u=(0, 1, 0), v=d, bevel=.9, seg=3)
        rivets(f'Tack{nm}', [(piv + d * z + V((0, y, 0)) - w * dx * 1.7, -w * dx) for y, z in ((-17, 31), (-20, 48), (-15, 59), (0, 63.6), (15, 59), (20, 48), (17, 31))], 1.4, 'Brass')
    lathe('Hinge', [(-11.5, 0), (-11.5, 6), (11.5, 6), (11.5, 0)], 'Brass', at=piv, axis=(0, 1, 0), n=48, bevel=.8)
    plate('Frame', smoothloop([(30, 11.4), (20, 13.4), (0, 14), (-20, 15), (-34, 16), (-38, 10), (-40, -20), (-44, -40), (-46, -54), (-30, -51), (0, -49), (17, -40), (24, -24), (30, -11)], 6), 14, 'Nickel', bevel=2, seg=4); cut(bpy.data.objects['Frame'], [box(-34.6, 5.8, -20, 20, -41.5, 9.0)], .6)
    plate('Tang', smoothloop([(-54, -40), (-66, -28), (-79, -14), (-88, -14), (-88, -26), (-80, -42), (-70, -58), (-56, -55), (-46, -54)], 6), 16, 'Nickel', bevel=2.4, seg=4)
    octbarrel(27, 124, 11.0, 9.8); band('Root', 31, 11, 2.6, 1.6); lathe('Nozzle', [(98, 9.4), (98, 12), (101, 12.6), (104, 11.6), (112, 11.2), (124, 13.6), (127, 13.8), (127.6, 12.6), (126, 9), (118, 6.4)], 'Brass', n=80, cap=False, smooth=45)
    for y in (1, -1): tube(f'Spring{y}', smoothline([(-31, y * 21, 2), (-44, y * 25, 12), (-62, y * 26, 14), (-80, y * 25, 6), (-89, y * 21, -8)], 8), [1.3 + 1.5 * sin(pi * i / 32) for i in range(33)], 'Nickel', n=14)
    gauge((-88.5, 0, -1), (-.93, 0, .36), 1.0)
    trigger(-46, -56); guard([(-14, -50), (-16, -64), (-24, -78), (-40, -84), (-56, -78), (-67, -59)], 'Nickel'); grip('palm'); sights((-24, 14.5), (117, 11, 25), 8)


def driver():
    """THE DRIVER, second pass: a larger open wheel, a water glass on every spoke, the slide backed by the frame, a folding mast for a sight."""
    c = V((-23, 0, 0)); R = 33; C = (c.x, 0)
    for i in range(7):
        a = tau * i / 7; d = V((cos(a), 0, sin(a))); m = V((-sin(a), 0, cos(a)))
        o = lathe(f'Spoke{i}', [(5, 4.6), (8, 5.6), (9.5, 7.2), (11, 7.4), (12, 6.8), (26, 6.8), (26.6, 7.6), (28.4, 7.6), (29, 6.0)], 'Copper', at=c, axis=d, n=40, smooth=35)
        lathe(f'Mouth{i}', [(R + 1.2, 5.7), (R - 5, 5.7), (R - 5, 0)], 'Bore', at=c, axis=d, n=32, cap=False); lathe(f'Collar{i}', [(28, 6), (28, 8.2), (R + 1.4, 8.2), (R + 1.4, 5.7), (28, 5.7)], 'Brass', at=c, axis=d, n=40, cap=False, smooth=30); lathe(f'Rivet{i}', [(R - 6, 5.5), (R - 3, 4.6), (R - .8, 2.8), (R, 0)], 'Copper', at=c, axis=d, n=28)
        slot = lambda h, e: smoothloop([(14 - e, -h), (23.4 + e, -h), (24.8 + e, 0), (23.4 + e, h), (14 - e, h), (12.6 - e, 0)], 4)
        for y in (1, -1):
            f = V((0, y, 0)); plate(f'Bezel{i}{y}', slot(3.4, .8), 2.0, 'Brass', at=c + f * 6.5, u=d, v=m, bevel=.3); plate(f'Face{i}{y}', slot(2.3, 0), .5, 'Porcelain', at=c + f * 7.5, u=d, v=m)
            n = .72 if i else .0
            if i: plate(f'Water{i}{y}', [(13.2, -2.1), (13.2 + 10.6 * n, -2.1), (13.2 + 10.6 * n, 2.1), (13.2, 2.1)], .5, 'Water', at=c + f * 7.65, u=d, v=m)
    for y in (1, -1): ring(f'Rim{y}', R - 3.0, 1.5, 'Nickel', c + V((0, y * 8.0, 0)), sq=1.2, seg=120); lathe(f'Hub{y}', [(0, 8.6), (7.6, 8.6), (8.6, 7.6), (9.0, 5.6), (10.4, 5.2), (11, 4.4), (11, 0)], 'Nickel' if y > 0 else 'Brass', at=c, axis=(0, y, 0), n=64, smooth=35)
    plate('Cradle', crescent(C, R + 3, R + 8.5, 158, 322, 80), 15, 'Iron', bevel=1.4, seg=4, smooth=45)
    for y in (1, -1):
        plate(f'Rail{y}', crescent(C, R + 3.6, R + 8.0, 30, 164, 80), 2.2, 'Brass', at=(0, y * 8.0, 0), bevel=.5, seg=3); rivets(f'RailR{y}', [((C[0] + (R + 5.8) * cos(radians(t)), y * 9.1, (R + 5.8) * sin(radians(t))), (0, y, 0)) for t in range(42, 160, 13)], .95, 'Copper')
    for k, t in enumerate((44, 70, 96, 122, 148)): e = V((cos(radians(t)), 0, sin(radians(t)))); bar(f'Rung{k}', c + e * (R + 6.2) + V((0, -8, 0)), c + e * (R + 6.2) + V((0, 8, 0)), 1.5, 'Nickel')
    plate('Throat', [(13, 16), (7, 26), (11, 30), (25, 15), (28, 11), (28, -11), (24, -15), (11, -30), (7, -26), (13, -16)], 14, 'Iron', bevel=1.6, seg=4); lathe('Breech', [(15, 10), (15, 12.6), (24, 12.6), (24.4, 12), (28, 12), (28.4, 12.8), (32, 12.8), (33, 12), (35, 11.8), (35, 9)], 'Brass', n=64, cap=False, smooth=30)
    plate('Tang', smoothloop([(-58, 20), (-66, 19), (-78, 15), (-88, 5), (-91, -6), (-85, -14), (-83, -24), (-78, -42), (-68, -56), (-58, -55), (-42, -51), (-32, -44), (-48, -36), (-60, -18), (-63, 0)], 6), 16, 'Iron', bevel=2.4, seg=4, smooth=50)
    cr = radians(154.3); pin = c + V((11 * cos(cr), 0, 11 * sin(cr))); hd = V((-73, 0, 4.5)); d = (hd - pin).normalized(); n = V((-d.z, 0, d.x)); L = (hd - pin).length
    plate('Crank', smoothloop([(-5, -4), (4, -4.4), (13, -3.4), (15, 0), (13, 3.4), (4, 4.4), (-5, 4), (-6.6, 0)], 5), 2.6, 'Nickel', at=c + V((0, 11.6, 0)), u=V((cos(cr), 0, sin(cr))), v=V((-sin(cr), 0, cos(cr))), bevel=.6)
    lathe('CrankPin', [(10, 2.9), (17, 2.9), (17.5, 0)], 'Polished', at=pin, axis=(0, 1, 0), n=32); plate('Rod', [(0, -2.2), (L * .5, -2.9), (L, -2.0), (L, 2.0), (L * .5, 2.9), (0, 2.2)], 2.6, 'Nickel', at=pin + V((0, 14.6, 0)), u=d, v=n, bevel=.4); plate('RodFlute', [(6.5, -.9), (L * .5, -1.5), (L - 6.5, -.9), (L - 6.5, .9), (L * .5, 1.5), (6.5, .9)], .5, 'Red', at=pin + V((0, 15.8, 0)), u=d, v=n)
    for q, p in (('A', pin), ('B', hd)): lathe(f'RodEye{q}', [(12.8, 2.6), (12.8, 4.7), (16.6, 4.7), (16.6, 2.6)], 'Brass', at=p, axis=(0, 1, 0), n=48, cap=False, bevel=.4)
    for z in (10.2, -1.2): plate(f'Slide{z}', [(-86, z - 1.1), (-63, z - 1.1), (-63, z + 1.1), (-86, z + 1.1)], 4.4, 'Nickel', at=(0, 9.8, 0), bevel=.4)
    plate('Crosshead', [(-78, .2), (-68, .2), (-68, 8.8), (-78, 8.8)], 4.4, 'Brass', at=(0, 10.6, 0), bevel=.6); lathe('HeadPin', [(10, 2.5), (17.4, 2.5), (17.9, 0)], 'Polished', at=hd, axis=(0, 1, 0), n=28)
    octbarrel(34, 122, 10.9, 9.7); lathe('Muzzle', [(111, 9), (111, 11.3), (114, 11.3), (115, 12), (121, 12), (122.4, 11), (122.4, 6.4), (111, 6.4)], 'Brass', n=80, cap=False, smooth=30)
    for y in (1, -1): tube(f'Vent{y}', smoothline([(52, y * 7, 5), (52, y * 13, 9), (49, y * 15.5, 15), (45, y * 16.5, 19)], 6), list(np.linspace(3.4, 4.6, 19)), 'Copper', n=24); lathe(f'VentLip{y}', [(-1.4, 4.2), (-1.2, 5.4), (.6, 5.6), (.8, 4.4), (.6, 3.4), (-1.4, 3.4)], 'Brass', at=(45, y * 16.5, 19), axis=(-4, y, 4), n=40, cap=False); lathe(f'VentHole{y}', [(.2, 3.6), (.2, 0)], 'Bore', at=(45, y * 16.5, 19), axis=(-4, y, 4), n=32, cap=False)
    band('VentBand', 52, 10.6, 5, 1.6)
    top = V((108, 0, 46)); lathe('MastFoot', [(-7, 0), (-7, 4.2), (7, 4.2), (7, 0)], 'Brass', at=(104, 0, 12), axis=(0, 1, 0), n=32, bevel=.6)
    for y in (1, -1): tube(f'Mast{y}', [(104, y * 5, 12), (107.6, y * 1.6, 43)], [1.35, .9], 'Nickel', n=14)
    for k, f in enumerate((.3, .52, .72)): bar(f'MastTie{k}', V((104, 5, 12)).lerp(V((107.6, 1.6, 43)), f), V((104, -5, 12)).lerp(V((107.6, -1.6, 43)), f), .7, 'Brass')
    ring('Aim', 3.0, .55, 'Brass', (107.8, 0, 46), (1, 0, 0), 40); lathe('AimBead', [(-1.1, 0), (-.8, .8), (0, 1.1), (.8, .8), (1.1, 0)], 'Porcelain', at=(107.8, 0, 46), n=20); bar('AimPost', (107.8, 0, 43), (107.8, 0, 45.2), .4, 'Nickel')
    plate('RearSight', [(-9, 0), (9, 0), (7, 2), (4.8, 6.4), (1.4, 6.4), (1.4, 3.4), (-1.4, 3.4), (-1.4, 6.4), (-4.8, 6.4), (-7, 2)], 4, 'Blackened', at=(-27, 0, 41.6), u=(0, 1, 0), bevel=.3)
    gauge((-64, 6, 24), (-.9, .25, .38), .85); bar('GaugePipe', (-62, 5, 20), (-59, 3, 12), 2.6, 'Brass')
    trigger(-48, -50); guard([(-28, -41), (-28, -56), (-34, -72), (-46, -80), (-58, -74), (-67, -56)], 'Iron'); grip('palm', strap='Iron')


GUNS = dict(wheel=wheel, horn=horn, jaw=jaw, beam=beam, globe=globe, lung=lung, driver=driver)
VIEWS = {'side': ((-.002, 1.0, -.030), (-.002, 0, -.030), 104), 'three': ((.34, .60, .16), (-.002, 0, -.028), 78), 'eye': ((-.34, .11, .15), (.01, 0, -.022), 58)}


def finishes():
    K.finishes(); material('Leather', lambda nt, b: leather(nt, b))


def leather(nt, b):
    n = surfaces.noise(nt, 130, 6, .6); c = surfaces.ramp(nt, n, [(.3, (.050, .018, .010)), (.55, (.115, .040, .020)), (.8, (.19, .078, .036))]); nt.links.new(c.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .52; surfaces.bump(nt, b, surfaces.noise(nt, 700, 4), .35, .0002)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--only', default=''); p.add_argument('--samples', type=int, default=12); p.add_argument('--scale', type=float, default=.5); a = p.parse_args(); os.makedirs(a.out, exist_ok=True)
    for name, fn in GUNS.items():
        if a.only and name not in a.only.split(','): continue
        was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), finishes()); parts, _ = T.build(fn); T.studio(a.samples, (int(1800 * a.scale), int(1200 * a.scale)))
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, name + '.blend'))
        for v, (e, t, l) in VIEWS.items(): T.shoot(os.path.join(a.out, f'{name}_{v}.png'), e, t, lens=l)
        print('done', name, len(parts), flush=True)

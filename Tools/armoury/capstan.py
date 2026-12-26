"""The Capstan: dyl's five-barrel gun (#312), with every part that works. Same interface as starling.py.

The frame, boiler, band, pipes, grip, trigger and relief valve are the model's own parts (#317, capstan_body.py). Everything that moves is built here to
the sizes measured from it. Origin: the barrels' spindle, at the big gear. X down the barrels, Y to the shooter's left, Z up.
"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import pi, sin, cos, tau, radians, exp, atan2, hypot
from mathutils import Vector, Matrix
import capstan_mech as M, steam as S, starling as T, surfaces
from kit import *

FPS, NAME, GUN = T.FPS, 'Capstan', M.GUN
SHOTS, N = M.SHOTS, M.BARRELS
RHO, TUBE, BORE, BREECH, MUZZLE = M.RING * 1000, M.TUBE * 1000, M.BORE * 500, -28.0, 77.0
STEP = tau / N
FEED, FZ = -91.5, 35.4                                         # feed gear, and the axis of the green tube
HX, NECK = -114.6, 46.4                                        # hopper axis and the socket it stands in
HUB, WEB = (-58.5, 0, -63.0), (-146.0, 0, -27.0)               # wheel, safety
TRIG = (-117.0, 0, -45.0)
LUG, TAIL = Vector((-91.2, 0, -90.2)), Vector((-160.0, 0, -132.0))       # ends of the strut between the guard and the lever
PIN = 33.6                                                     # pinions roll on the ring gear at this radius
PINS = {'a': radians(-8), 'b': radians(50)}
BUF = Vector((-162.0, 0, -67.2)), Vector((-184.6, 0, -109.0))
DIALS = {'needle_a': ((-170.8, 10.0, 33.0), (-.42, .86, .28)), 'needle_b': ((-191.7, 10.0, 22.0), (-.42, .86, .28))}
SOURCE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'Docs', 'Armoury', 'Source')
on = lambda a, r, x=0.0: Vector((x, r * cos(a), r * sin(a)))
BONES = {
    'root': ((0, 0, 0), (40, 0, 0), None), 'frame': ((0, 0, -20), (40, 0, -20), 'root'),
    'barrels': ((0, 0, 0), (40, 0, 0), 'frame'), 'muzzle': ((MUZZLE, 0, -RHO), (MUZZLE + 20, 0, -RHO), 'frame'),
    'counter': ((-70, 0, 0), (-60, 0, 0), 'frame'), 'feed': ((FEED, 0, FZ), (FEED + 15, 0, FZ), 'frame'), 'pump': ((0, 0, 34.4), (30, 0, 34.4), 'frame'), 'ram': ((-20, 0, -33.6), (10, 0, -33.6), 'frame'),
    'wheel': (HUB, (HUB[0] + 15, 0, HUB[2]), 'frame'), 'lever': (HUB, (HUB[0] - 20, 0, HUB[2] - 20), 'frame'), 'strut_top': (LUG, LUG + (TAIL - LUG).normalized() * 20, 'frame'), 'strut_low': (TAIL, TAIL + (LUG - TAIL).normalized() * 20, 'lever'), 'strut_coil': (LUG + (TAIL - LUG).normalized() * 34, LUG + (TAIL - LUG).normalized() * 54, 'strut_top'),
    'trigger': (TRIG, (TRIG[0], 0, TRIG[2] - 16), 'frame'), 'safety': (WEB, (WEB[0] + 20, 0, WEB[2]), 'frame'), 'relief': ((-200, 0, -20.6), (-215, 0, -20.6), 'frame'),
    'medium': ((-94, 0, -13), (-94, 0, 5), 'frame'), 'charge': ((-86, 0, FZ), (-56, 0, FZ), 'frame'), 'buffer': (BUF[1], BUF[0], 'frame'),
    'hopper': ((HX, 0, NECK), (HX, 0, NECK + 30), 'frame'),
}
for sd, s in (('L', 1), ('R', -1)):
    for k, a in PINS.items(): p = on(a, PIN); BONES[f'pin_{k}{sd}'] = ((-18, s * p.y, p.z), (-8, s * p.y, p.z), 'frame')
    BONES[f'rod_{sd}'] = ((-13, s * on(PINS['a'], PIN).y, on(PINS['a'], PIN).z), (-3, s * on(PINS['a'], PIN).y, on(PINS['a'], PIN).z), 'frame')
for n, (p, d) in DIALS.items(): BONES[n] = (p, Vector(p) + Vector(d).normalized() * 10, 'frame')
PILE = os.path.join(SOURCE, 'capstan_pile.npz')                # capsules settled by capstan_pile.py: [shots gone][capsule] position and turn
pile = np.load(PILE) if os.path.exists(PILE) else None
for i in range(SHOTS):
    p = Vector(pile['at'][0, i].tolist()) if pile is not None else Vector((HX + 9 * cos(i * 2.4), 9 * sin(i * 2.4), 64 + i))
    BONES[f'cap_{i:02}'] = (p, p + Vector((0, 0, 8)), 'hopper')


# Surfaces ---------------------------------------------------------------------------------------------------------------
def grime(nt, b, much=.75, reach=.0022):
    """Old oil in the corners: darker and duller where little light gets in."""
    a = nt.nodes.new('ShaderNodeAmbientOcclusion'); a.samples = 8; a.inputs['Distance'].default_value = reach; r = surfaces.ramp(nt, a, [(.25, surfaces.g(much)), (.85, surfaces.g(0))], 'AO')
    s = b.inputs['Base Color']; m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; nt.links.new(r.outputs[0], m.inputs[0]); nt.links.new(s.links[0].from_socket, m.inputs[6]); m.inputs[7].default_value = (.010, .008, .006, 1); nt.links.new(m.outputs[2], s)
    s = b.inputs['Roughness']; q = nt.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; q.use_clamp = True; nt.links.new(r.outputs[0], q.inputs[0]); q.inputs[1].default_value = .30
    if s.links: nt.links.new(s.links[0].from_socket, q.inputs[2])
    else: q.inputs[2].default_value = s.default_value
    nt.links.new(q.outputs[0], s)


def dirty(f, **k): return lambda nt, b: (f(nt, b), grime(nt, b, **k))


steel = surfaces.metal((.40, .405, .41), (.17, .165, .16), (.74, .74, .73), (.19, .40), .8)
bronze = surfaces.metal((.185, .135, .066), (.062, .046, .024), (.60, .44, .20), (.27, .50), .9)


def shell(nt, b):
    """Three finishes on one skin, shared out by the masks from capstan_body.py. Each keeps its own grain, wear and shine."""
    got = []
    for f in (steel, bronze, surfaces.walnut):
        f(nt, b); got.append([(b.inputs[k].links[0].from_socket if b.inputs[k].links else b.inputs[k].default_value) for k in ('Base Color', 'Roughness', 'Normal')])
        for k in ('Base Color', 'Roughness', 'Normal'):
            for l in list(b.inputs[k].links): nt.links.remove(l)
    def mask(n): a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = n; r = nt.nodes.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs[1].default_value = .42; r.inputs[2].default_value = .58; nt.links.new(a.outputs['Fac'], r.inputs[0]); return r.outputs[0]
    br, wo = mask('bronze'), mask('wood')
    def blend(f, a, c, kind):
        m = nt.nodes.new('ShaderNodeMix'); m.data_type = kind; i = {'RGBA': (6, 7, 2), 'VECTOR': (4, 5, 1), 'FLOAT': (2, 3, 0)}[kind]; nt.links.new(f, m.inputs[0])
        for s, v in ((i[0], a), (i[1], c)):
            if hasattr(v, 'links'): nt.links.new(v, m.inputs[s])
            else: m.inputs[s].default_value = v
        return m.outputs[i[2]]
    for q, (k, kind) in enumerate((('Base Color', 'RGBA'), ('Roughness', 'FLOAT'), ('Normal', 'VECTOR'))): nt.links.new(blend(wo, blend(br, got[0][q], got[1][q], kind), got[2][q], kind), b.inputs[k])
    nt.links.new(blend(wo, 1.0, 0.0, 'FLOAT'), b.inputs['Metallic']); grime(nt, b)


def medium(nt, b):
    """The green medium, lit from inside, with darker clots drifting in it."""
    n = surfaces.noise(nt, 150, 4, .55); c = surfaces.ramp(nt, n, [(.36, (.006, .16, .012)), (.50, (.030, .62, .050)), (.70, (.16, 1.0, .14))]); nt.links.new(c.outputs[0], b.inputs['Base Color']); nt.links.new(c.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.0; b.inputs['Roughness'].default_value = .12


def finishes():
    surfaces.build(); material('Shell', shell); material('Polish', dirty(steel)); material('Antique', dirty(bronze)); material('Medium', medium)
    material('Rim', dirty(surfaces.metal((.62, .43, .16), (.24, .15, .055), (.90, .70, .34), (.20, .42)))); material('Husk', surfaces.paint((.030, .16, .035), .18)); material('Dark', dirty(surfaces.metal((.055, .052, .050), (.020, .019, .018), (.35, .34, .32), (.30, .55))))


# Shapes -----------------------------------------------------------------------------------------------------------------
def gear(name, n, tip, root, width, mat, at, bone, axis=(1, 0, 0), holes=5, hole=None, off=0.0, bore=0.0, **k):
    """Spur gear with n teeth. Windows are round, `hole` is (circle radius, window radius)."""
    a, u, w = basis(axis); pts = []
    for i in range(n):
        for t, r in ((-.30, root), (-.16, tip), (.16, tip), (.30, root)): q = tau * (i + t + off) / n; pts.append((r * cos(q), r * sin(q)))
    return plate(name, pts, width, mat, at=at, u=u, v=w, holes=[(hole[0] * cos(tau * (i + .5) / holes), hole[0] * sin(tau * (i + .5) / holes), hole[1]) for i in range(holes)] if hole else (), bone=bone, bevel=k.pop('bevel', .22), smooth=30, **k)


def screw(name, p, axis, r, bone='frame', turn=.5, mat='Polish'):
    a, u, w = basis(axis); lathe(name, [(-1, r), (.55, r), (.95, r * .82), (.95, 0)], mat, at=p, axis=axis, n=28, bone=bone)
    plate(name + 'Slot', [(-r * .8, -.12 * r), (r * .8, -.12 * r), (r * .8, .12 * r), (-r * .8, .12 * r)], .12, 'Ink', at=Vector(p) + a * .93, u=(u * cos(turn) + w * sin(turn)), v=(w * cos(turn) - u * sin(turn)), bone=bone)


def lobes(r, waist, n=200):
    """Outline round five barrels: circles on the barrel ring, joined by a waist."""
    out = []
    for i in range(n):
        t = tau * i / n; best = waist
        for k in range(N):
            d = (t - (-pi / 2 + k * STEP) + pi) % tau - pi; q = r * r - (RHO * sin(d)) ** 2
            if q > 0 and cos(d) > 0: best = max(best, RHO * cos(d) + q ** .5)
        out.append(best)
    s = [sum(out[(i + j) % n] for j in (-2, -1, 0, 1, 2)) / 5 for i in range(n)]; return [(q * cos(tau * i / n), q * sin(tau * i / n)) for i, q in enumerate(s)]


def coil(name, a, b, r, wire, turns, bone, mat='Polish'):
    a, b = Vector(a), Vector(b); d, u, w = basis(b - a); L = (b - a).length; m = int(turns * 18); tube(name, [a + d * (L * i / m) + (u * cos(tau * i / 18) + w * sin(tau * i / 18)) * r for i in range(m + 1)], wire, mat, n=8, bone=bone)


def rotor():
    s = dict(bone='barrels'); Y, Z = (0, 1, 0), (0, 0, 1); ring = [on(-pi / 2 + k * STEP, RHO) for k in range(N)]
    for k, p in enumerate(ring):
        lathe(f'Barrel{k}', [(BREECH, TUBE - .2), (BREECH + .6, TUBE), (-6, TUBE), (-5.6, TUBE + .7), (-1, TUBE + .7), (-.6, TUBE), (62.6, TUBE), (62.6, TUBE - 1)], 'Polish', at=p, n=48, cap=False, **s)
        lathe(f'Crown{k}', [(74, TUBE + .1), (MUZZLE - .4, TUBE + .1), (MUZZLE, TUBE - .3), (MUZZLE, BORE + .5), (MUZZLE - .5, BORE), (40, BORE)], 'Polish', at=p, n=48, cap=False, **s)
        lathe(f'Bore{k}', [(BREECH + 8, 0), (BREECH + 8, BORE - .03), (MUZZLE - 1.2, BORE - .03)], 'Bore', at=p, n=40, cap=False, **s)
        lathe(f'Cuff{k}', [(18, TUBE), (18, TUBE + .9), (20.2, TUBE + .9), (20.6, TUBE + .5), (20.6, TUBE)], 'Polish', at=p, n=48, cap=False, **s)
    holes = [(p.y, p.z, TUBE - .6) for p in ring]
    plate('MuzzleBlock', lobes(9.7, 15.0), 13.5, 'Polish', at=(68.3, 0, 0), u=Y, v=Z, holes=holes, bevel=.5, smooth=50, **s); plate('MuzzleBand', lobes(9.95, 15.4), 2.2, 'Antique', at=(63.4, 0, 0), u=Y, v=Z, holes=holes, bevel=.4, smooth=50, **s)
    plate('RearBlock', lobes(9.6, 16.5), 8.5, 'Polish', at=(13.4, 0, 0), u=Y, v=Z, holes=holes, bevel=.6, smooth=50, **s)
    lathe('Spindle', [(-74.8, 0), (-74.8, 5.0), (-52, 5.0), (-50.6, 6.4), (-50.6, 5.4), (BREECH - .2, 5.4), (BREECH, 6.9), (76, 6.9), (77.2, 5.6), (79.0, 5.2), (79.4, 3.6), (81.6, 3.2), (82.2, 2.2), (82.2, 0)], 'Polish', n=48, **s)
    gear('BigGear', 60, 30.5, 28.4, 6.2, 'Polish', (4.7, 0, 0), 'barrels'); lathe('BigGearLip', [(-3.9, 24.2), (-3.9, 26.4), (3.9, 26.4), (3.9, 24.2)], 'Antique', at=(4.7, 0, 0), n=80, cap=False, bevel=.3, **s)
    # The ring gear that turns the two pinions on each side. Five spokes carry it, between the barrels.
    n = 55; pts = [(r * cos(tau * (i + t) / n), r * sin(tau * (i + t) / n)) for i in range(n) for t, r in ((-.30, 27.6), (-.16, 29.4), (.16, 29.4), (.30, 27.6))]; plate('RingGear', pts, 5.0, 'Polish', at=(-19.5, 0, 0), u=Y, v=Z, bevel=.2, smooth=30, holes=holes, **s)
    lathe('RingLip', [(-3.2, 23.6), (-3.2, 25.9), (3.2, 25.9), (3.2, 23.6)], 'Dark', at=(-19.5, 0, 0), n=80, cap=False, bevel=.25, **s)
    for k in range(N): screw(f'BlockScrew{k}', on(-pi / 2 + (k + .5) * STEP, 12.6, 75.05), (1, 0, 0), 1.7, 'barrels', .4 + k); screw(f'RingScrew{k}', on(-pi / 2 + (k + .5) * STEP, 20.5, -16.9), (1, 0, 0), 1.6, 'barrels', k)
    # Behind the band, on the same spindle
    gear('ShaftGear', 30, 23.8, 21.2, 6.0, 'Polish', (-60.5, 0, 0), 'barrels', hole=(14.0, 4.3)); lathe('ShaftHub', [(-4.6, 5), (-4.6, 7.8), (4.6, 7.8), (4.6, 5)], 'Rim', at=(-60.5, 0, 0), n=40, cap=False, bevel=.3, **s)
    gear('CounterGear', 25, 17.6, 15.3, 4.6, 'Dark', (-70.4, 0, 0), 'counter', hole=(10.8, 2.7)); lathe('CounterHub', [(-3.4, 5.2), (-3.4, 7.2), (3.4, 7.2), (3.4, 5.2)], 'Rim', at=(-70.4, 0, 0), n=40, cap=False, bone='counter', bevel=.25)


def rams():
    # Breech plate, glands
    lathe('Breech', [(-31, 27.0), (-28.6, 27.0), (-28.15, 26.4), (-28.15, 0)], 'Polish', n=80); lathe('BreechRing', [(-29.4, 27.0), (-27.4, 27.0), (-27.0, 27.6), (-27.4, 28.6), (-29.6, 28.8)], 'Antique', n=80, cap=False)
    lathe('PumpGland', [(-30, 5.4), (-26.6, 5.4), (-26.2, 4.9), (-22.6, 4.9), (-22.2, 4.4), (-22.2, 2.4)], 'Polish', at=(0, 0, 34.4), n=40, cap=False)
    for k in range(2): lathe(f'PumpNut{k}', [(-1.2, 5.6), (1.2, 5.6)], 'Rim', at=(-25.6 + 3.0 * k, 0, 34.4), n=6, bevel=.3, smooth=20)
    s = dict(bone='pump'); lathe('PumpRod', [(-34, 2.6), (-6, 2.6), (-5, 2.6)], 'Polish', at=(0, 0, 34.4), n=28, **s); lathe('PumpEye', [(-2.6, 0), (-2.6, 4.1), (2.6, 4.1), (2.6, 0)], 'Polish', at=(-1.8, 0, 34.4), axis=(0, 1, 0), n=36, bevel=.35, **s)
    for q in (1, -1): plate(f'Clevis{q}', smoothloop([(-6.0, 31.6), (-6.2, 36.6), (-2.6, 38.6), (3, 37.2), (12, 34.4), (12, 31.2), (0, 31.2)], 5), 1.8, 'Antique', at=(0, q * 3.7, 0), bevel=.4, **s); screw(f'ClevisPin{q}', (-1.8, q * 4.5, 34.4), (0, q, 0), 1.9, 'pump', .8)
    plate('SightBar', [(8, 31.4), (8, 34.7), (12, 34.6), (59, 33.4), (62, 34.4), (65.5, 38.0), (71.5, 38.0), (73.5, 34.0), (76, 33.2), (76, 28.2), (61.5, 28.2), (59, 30.6), (54, 31.4)], 8.6, 'Antique', bevel=.55, seg=3, **s)
    plate('SightBlade', [(66.0, 37.5), (66.6, 40.0), (70.6, 40.0), (71.2, 37.5)], 1.7, 'Polish', bevel=.25, **s); plate('SightInlay', [(16, 34.2), (16, 34.75), (56, 33.75), (56, 33.2)], 3.0, 'Polish', bevel=.15, **s)
    s = dict(bone='ram'); lathe('RamRod', [(-26, 3.2), (-3.4, 3.2), (-3.0, 2.2), (12.0, 2.2), (12.0, 0)], 'Polish', at=(0, 0, -33.6), n=28, **s); lathe('RamHead', [(-1.8, 2), (-1.8, 4.2), (1.8, 4.2), (1.8, 2)], 'Rim', at=(-3.6, 0, -33.6), n=6, bevel=.35, cap=False, smooth=20, **s); lathe('RamNut', [(-1.7, 2), (-1.7, 3.9), (1.7, 3.9), (1.7, 2)], 'Polish', at=(11.0, 0, -33.6), n=6, bevel=.35, cap=False, smooth=20, **s)
    plate('Pawl', [(-3.4, -2.6), (3.4, -2.6), (3.2, 1.0), (1.1, 1.6), (.5, 3.7), (-.7, 3.7), (-1.1, 1.5), (-3.2, 1.0)], 4.0, 'Polish', at=(4.7, 0, -32.9), u=(0, 1, 0), v=(0, 0, 1), bevel=.25, **s)
    # Two pinions a side, joined by a coupling rod
    c = 3.0
    for sd, q in (('L', 1), ('R', -1)):
        ends = {}
        for k, a in PINS.items():
            p = on(a, PIN); at = Vector((-19.5, q * p.y, p.z)); ends[k] = at; bone = f'pin_{k}{sd}'
            lathe(f'Boss{k}{sd}', [(-41, 5.0), (-26.4, 5.0), (-25.6, 4.4), (-22.6, 4.4), (-22.6, 0)], 'Antique', at=(0, at.y, at.z), n=36, bevel=.25)
            gear(f'Pinion{k}{sd}', 11, 6.0, 4.0, 4.8, 'Polish', at, bone, holes=0, off=.5 if k == 'a' else 0.0); lathe(f'PinionHub{k}{sd}', [(-3, 2.4), (3.2, 2.4), (3.4, 3.9), (4.8, 3.9), (4.8, 0)], 'Rim', at=at, n=28, bone=bone, bevel=.15)
            lathe(f'Crank{k}{sd}', [(4.6, 1.15), (8.6, 1.15), (8.6, 0)], 'Polish', at=at + Vector((0, 0, c)), n=20, bone=bone)
        a, b = (e + Vector((6.3, 0, c)) for e in (ends['a'], ends['b'])); mid = (a + b) / 2; d = (b - a).normalized(); L = (b - a).length / 2; side = Vector((1, 0, 0)).cross(d)
        plate(f'Coupling{sd}', smoothloop([(-L - 3.2, 0), (-L - 1.8, 2.9), (-L + 2.6, 2.4), (-L + 6, 1.35), (L - 6, 1.35), (L - 2.6, 2.4), (L + 1.8, 2.9), (L + 3.2, 0), (L + 1.8, -2.9), (L - 2.6, -2.4), (L - 6, -1.35), (-L + 6, -1.35), (-L + 2.6, -2.4), (-L - 1.8, -2.9)], 4), 1.9, 'Antique', at=mid, u=d, v=side, bone=f'rod_{sd}', bevel=.35)
        for i, e in enumerate((a, b)): lathe(f'CouplingCap{sd}{i}', [(.6, 1.9), (1.7, 1.9), (2.0, 1.5), (2.0, 0)], 'Polish', at=e, n=24, bone=f'rod_{sd}')


def feed():
    f = dict(bone='feed'); gear('FeedGear', 40, 17.7, 15.7, 7.0, 'Polish', (FEED, 0, FZ), 'feed', hole=(11.9, 2.7)); lathe('FeedHub', [(-5, 0), (-5, 7.4), (5.2, 7.4), (5.2, 0)], 'Rim', at=(FEED, 0, FZ), n=48, bevel=.4, **f)
    lathe('TubeCollarA', [(-87.0, 0), (-87.0, 9.6), (-83.4, 9.6), (-83.0, 9.1), (-83.0, 7.4)], 'Polish', at=(0, 0, FZ), n=56, cap=False, bevel=.2); lathe('TubeCollarB', [(-58.2, 7.4), (-58.2, 9.1), (-57.8, 9.6), (-54.0, 9.6), (-54.0, 0)], 'Polish', at=(0, 0, FZ), n=56, cap=False, bevel=.2)
    lathe('Tube', [(-83.6, 8.6), (-57.6, 8.6), (-57.6, 7.8), (-83.6, 7.8)], 'Glass', at=(0, 0, FZ), n=56, cap=False)
    lathe('Charge', [(-82.6, 0), (-82.6, 6.9), (-82, 7.3), (-59, 7.3), (-58.4, 6.9), (-58.4, 0)], 'Medium', at=(0, 0, FZ), n=44, bone='charge')
    for k in range(3): a = tau * k / 3 + .5; tube(f'TubeStay{k}', [(-84, 9.0 * cos(a), FZ + 9.0 * sin(a)), (-57, 9.0 * cos(a), FZ + 9.0 * sin(a))], .55, 'Rim', n=8)
    # The converter's two windows
    X0, X1, Z0, Z1 = -104.0, -83.4, -13.0, 5.4; mx, mz, w, h = (X0 + X1) / 2, (Z0 + Z1) / 2, (X1 - X0) / 2, (Z1 - Z0) / 2
    def rr(w, h, r, n=6): return [(sx * (w - r) + r * cos(a), sz * (h - r) + r * sin(a)) for sx, sz, s in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for a in [pi / 2 * (s + i / n) for i in range(n + 1)]]
    for q in (1, -1):
        plate(f'WindowBack{q}', rr(w, h, 2.4), 1.0, 'Dark', at=(mx, q * 18.1, mz)); plate(f'Pool{q}', rr(w - .6, h - .6, 2.0), .8, 'Medium', at=(mx, q * 19.0, mz), bone='medium', bevel=.2); plate(f'Pane{q}', rr(w - .4, h - .4, 2.2), .8, 'Glass', at=(mx, q * 20.1, mz), bevel=.2)
        a, b = rr(w + 1.7, h + 1.7, 3.4), rr(w - .7, h - .7, 2.0); bm = bmesh.new(); L = [[bm.verts.new((mx + x, q * y, mz + z)) for x, z in o] for o, y in ((a, 18.0), (a, 20.4), (b, 20.9), (b, 18.6))]
        for A, B in zip(L, L[1:]):
            for i in range(len(A)): j = (i + 1) % len(A); bm.faces.new((A[i], A[j], B[j], B[i]))
        finish(f'Bezel{q}', bm, 'Polish', bevel=.35, smooth=40)


def hopper():
    h = dict(bone='hopper', axis=(0, 0, 1), at=(HX, 0, 0)); wall = [(58.4, 7.7), (59.6, 9.2), (69.4, 20.2)] + smoothline([(70.4, 21.4), (73.4, 23.3), (77.5, 24.2)], 4) + [(93.4, 24.6)]
    lathe('Funnel', wall + [(93.4, 23.6)] + [(z + .55, r - 1.05) for z, r in wall[::-1][1:]], 'Glass', n=72, cap=False, smooth=60, **h)
    lathe('Neck', [(47.2, 5.2), (47.2, 8.4), (49.8, 8.4), (50.4, 7.3), (57.0, 7.3), (57.8, 8.8), (59.6, 9.6), (60.0, 9.3), (58.9, 7.9), (55, 6.0)], 'Polish', n=48, cap=False, bevel=.2, **h); lathe('NeckRing', [(51.6, 7.2), (51.6, 8.2), (54.4, 8.2), (54.4, 7.2)], 'Rim', n=48, cap=False, bevel=.3, **h)
    lathe('Socket', [(44.6, 9.2), (46.6, 9.2), (47.1, 8.7), (47.1, 4.8), (45, 4.8)], 'Polish', n=48, cap=False, axis=(0, 0, 1), at=(HX, 0, 0)); screw('NeckScrew', (HX, 8.0, 53), (0, 1, 0), 1.6, 'hopper')
    lathe('Lid', [(92.2, 23.4), (92.2, 25.9), (92.9, 26.3), (98.9, 26.3), (99.8, 25.6)] + smoothline([(100.0, 25.0), (101.9, 17), (103.2, 8), (103.5, 0.0)], 4)[:-1] + [(103.5, 0)], 'Polish', n=80, smooth=30, **h); lathe('LidBand', [(94.4, 26.2), (94.4, 26.8), (96.8, 26.8), (96.8, 26.2)], 'Antique', n=80, cap=False, bevel=.2, **h); lathe('LidKnob', [(103.2, 2.4), (104.6, 2.2), (105.2, 3.6), (107.6, 3.8), (108.4, 3.0), (108.6, 0)], 'Rim', n=32, bevel=.2, **h)
    for i in range(SHOTS):
        p = Vector(BONES[f'cap_{i:02}'][0]); d = Vector(pile['axis'][0, i].tolist()) if pile is not None else Vector((cos(i), sin(i), .3)); r, L = CAP; end = [(r * sin(pi / 2 * k / 5), r * cos(pi / 2 * k / 5)) for k in range(6)]
        lathe(f'Cap{i}', [(.0, r)] + [(L + a, q) for a, q in end], 'Medium', at=p, axis=d, n=18, bone=f'cap_{i:02}', cap=False); lathe(f'Husk{i}', [(-L - a, q) for a, q in end[::-1]] + [(.6, r), (.6, r + .22), (-.7, r + .22), (-.7, r)], 'Husk', at=p, axis=d, n=18, bone=f'cap_{i:02}', cap=False)


CAP = (3.0, 3.4)                                               # capsule radius and half length of its straight part


def underside():
    w = dict(bone='wheel', at=HUB, axis=(0, 1, 0)); o, i, t = (q * 1000 for q in M.WHEEL)
    lathe('WheelRim', [(-t / 2, i), (-t / 2, o - 1.6), (-t / 2 + 1.6, o), (-3, o), (-2.2, o - 1.4), (2.2, o - 1.4), (3, o), (t / 2 - 1.6, o), (t / 2, o - 1.6), (t / 2, i), (-t / 2, i)], 'Rim', n=96, cap=False, **w)
    plate('WheelDisc', [(i * 1.03 * cos(tau * k / 72), i * 1.03 * sin(tau * k / 72)) for k in range(72)], 7, 'Polish', at=HUB, holes=[(13.6 * cos(tau * k / 5), 13.6 * sin(tau * k / 5), 4.6) for k in range(5)], bone='wheel', bevel=.4)
    for k in range(30): a = tau * k / 30; screw(f'WheelStud{k}', Vector(HUB) + Vector((25.4 * cos(a), t / 2, 25.4 * sin(a))), (0, 1, 0), 1.05, 'wheel', a) if k % 3 == 0 else None; screw(f'WheelStudB{k}', Vector(HUB) + Vector((25.4 * cos(a), -t / 2, 25.4 * sin(a))), (0, -1, 0), 1.05, 'wheel', a) if k % 3 == 0 else None
    lathe('WheelHub', [(-9.8, 7.2), (9.8, 7.2)], 'Dark', n=48, bevel=.4, **w)
    x, z = HUB[0], HUB[2]; hang = smoothloop([(x - 20, z + 22), (x - 8, z + 22.6), (x + 8, z + 22.6), (x + 19, z + 22), (x + 17, z + 15), (x + 9.5, z + 5), (x + 7.5, z - 4.5), (x, z - 8.8), (x - 7.5, z - 4.5), (x - 9.5, z + 5), (x - 18, z + 15)], 5)
    for q in (1, -1):
        plate(f'Hanger{q}', hang, 2.6, 'Polish', at=(0, q * 11.6, 0), holes=[(x - 6.5, z + 15.5, 3.0), (x + 6.5, z + 15.5, 3.0)], bevel=.5); lathe(f'Axle{q}', [(9, 5.2), (18.6, 5.2), (19.2, 4.6), (19.2, 0)], 'Polish', at=HUB, axis=(0, q, 0), n=40, bevel=.2); screw(f'AxleScrew{q}', Vector(HUB) + Vector((0, q * 19.0, 0)), (0, q, 0), 3.8, turn=.9)
        lathe(f'LeverEye{q}', [(13.4, 5.3), (13.4, 9.4), (13.9, 9.9), (17.4, 9.9), (17.9, 9.4), (17.9, 5.3)], 'Antique', at=HUB, axis=(0, q, 0), n=48, cap=False, bevel=.25, bone='lever')
        a = [(x - 4.5, z - 7.6), (x + 5.0, z - 7.2), (x - 4.6, z - 19), (x - 10.5, z - 28), (x - 17.5, z - 34.5), (x - 23.5, z - 36.6), (x - 25.0, z - 31.8), (x - 18.8, z - 27.4), (x - 13.4, z - 19.5)]; plate(f'LeverArm{q}', smoothloop(a, 5), 3.4, 'Antique', at=(0, q * 15.4, 0), bevel=.7, seg=3, bone='lever')
    lathe('LeverCross', [(-17.0, 3.4), (17.0, 3.4)], 'Polish', at=(x - 21.3, 0, z - 33.2), axis=(0, 1, 0), n=32, bevel=.5, bone='lever')
    top = [(x - 19, -92.2), (-90, -98.6), (-104, -101.6), (-119, -107.6), (-134, -117.0), (-147, -127.8), (-157, -134.6), (-168, -138.6), (-181, -138.9)]; low = [(-184, -142.6), (-170, -144.6), (-157, -141.8), (-144, -133.6), (-131, -122.8), (-117, -113.8), (-103, -108.0), (-89, -105.2), (x - 20, -99.6)]
    plate('Lever', smoothline(top, 5) + smoothline(low, 5), 9.0, 'Polish', bone='lever', bevel=1.3, seg=4, smooth=50); lathe('LeverPin', [(-6.6, 2.4), (6.6, 2.4)], 'Rim', at=TAIL, axis=(0, 1, 0), n=28, bevel=.3, bone='lever')
    for q in (1, -1): plate(f'LeverLug{q}', smoothloop([(-155.5, -136), (-156.5, -130), (-160, -127.8), (-163.8, -130), (-165.5, -138)], 5), 1.8, 'Polish', at=(0, q * 4.6, 0), bevel=.35, bone='lever')
    # Strut: rod in a sleeve, with a spring that takes the lever back up
    d = (TAIL - LUG).normalized(); L = (TAIL - LUG).length; s = dict(at=LUG, axis=d)
    lathe('StrutEye', [(-2.6, 0), (-2.6, 3.0), (2.6, 3.0), (2.6, 0)], 'Polish', at=LUG, axis=(0, 1, 0), n=28, bevel=.3, bone='strut_top'); lathe('StrutSleeve', [(1.5, 2.6), (9, 2.6), (9.6, 4.6), (12, 4.6), (12.4, 4.1), (30, 4.1), (30.4, 4.8), (33.6, 4.8), (33.6, 2)], 'Polish', n=36, bevel=.2, bone='strut_top', **s)
    lathe('StrutRod', [(L - 58, 2.1), (L - 6, 2.1), (L - 5.4, 4.8), (L - 3.2, 4.8), (L - 2.8, 2.6), (L, 2.6)], 'Polish', n=28, bone='strut_low', **s); coil('StrutSpring', LUG + d * 34, LUG + d * (L - 5.6), 3.9, .75, 9, 'strut_coil')
    # Springs in the grip, seen through both sides
    d = (BUF[1] - BUF[0]).normalized(); L = (BUF[1] - BUF[0]).length; lathe('BufferRod', [(-6, 2.6), (L + 6, 2.6)], 'Dark', at=BUF[0], axis=d, n=28); lathe('BufferHead', [(-5, 6.2), (3.0, 6.2), (3.4, 5.4), (9, 5.4), (9.4, 6.4), (11.6, 6.4), (11.6, 3)], 'Polish', at=BUF[0], axis=d, n=40, bevel=.25)
    lathe('BufferSeat', [(L - 1.5, 3), (L - 1.5, 6.4), (L + 6, 6.4), (L + 6, 3)], 'Polish', at=BUF[0], axis=d, n=40, bevel=.25); coil('BufferSpring', BUF[0] + d * 12.4, BUF[0] + d * (L - 1.8), 5.2, 1.05, 8.5, 'buffer')


def fittings():
    for q in (1, -1): lathe(f'SafetyPlate{q}', [(16, 11.4), (18.9, 11.4), (19.5, 10.8), (19.5, 0)], 'Rim', at=WEB, axis=(0, q, 0), n=64, bevel=.3); lathe(f'SafetyHub{q}', [(19, 6.8), (22.8, 6.8), (23.4, 6.2), (23.4, 3.4), (22.4, 3.0), (22.4, 0)], 'Polish', at=WEB, axis=(0, q, 0), n=48, bevel=.25, bone='safety')
    plate('SafetyBlade', smoothloop([(-142, -30.2), (-137, -29.0), (-124, -30.4), (-121, -28.6), (-121, -25.0), (-124, -23.2), (-137, -24.8), (-142, -23.8)], 5), 2.6, 'Polish', at=(0, 21.2, 0), bevel=.7, seg=3, bone='safety'); lathe('SafetyDot', [(0, 1.3), (.2, 1.3), (.2, 0)], 'Red', at=(-127, 18.0, -35.4), axis=(0, 1, 0), n=20)
    for (n, (p, d)), foot in zip(DIALS.items(), ((-168.4, 5.6, 17.8), (-186.6, 4.6, 12.4))):
        p, d = Vector(p), Vector(d).normalized(); _, u, w = basis(d); u, w = -u, w
        tube('Stem' + n, [Vector(foot), Vector(foot).lerp(p, .5) + Vector((0, 0, .6)), p - Vector((0, 0, 7.0)) - d * 1.5], 1.7, 'Polish', n=16); lathe('Nut' + n, [(-1.4, 3.0), (1.4, 3.0)], 'Rim', at=Vector(foot).lerp(p - Vector((0, 0, 7.0)), .35), axis=p - Vector((0, 0, 7)) - Vector(foot), n=6, bevel=.3, smooth=20)
        lathe('Case' + n, [(-4.6, 0), (-4.6, 7.0), (-3.6, 8.4), (1.0, 8.4), (1.2, 8.9), (2.4, 8.9), (2.7, 8.4), (2.7, 7.6), (.6, 7.4)], 'Polish', at=p, axis=d, n=56, bevel=.15); lathe('Dial' + n, [(0, 7.5), (.7, 7.5), (.7, 0)], 'Dial', at=p, axis=d, n=48); lathe('Lens' + n, [(2.0, 7.7), (2.5, 7.0), (2.8, 0)], 'Glass', at=p, axis=d, n=48, cap=False)
        for k in range(21): a = radians(-130 + 260 * k / 20); e = w * cos(a) + u * sin(a); L = 1.7 if k % 5 == 0 else 1.0; plate(f'Tick{n}{k}', [(-L / 2, -.14), (L / 2, -.14), (L / 2, .14), (-L / 2, .14)], .08, 'Red' if k > 17 else 'Ink', at=p + d * .74 + e * (6.7 - L / 2), u=e, v=d.cross(e))
        plate('Hand' + n, [(-1.7, -.34), (5.6, -.10), (5.6, .10), (-1.7, .34)], .16, 'Ink', at=p + d * 1.25, u=w, v=d.cross(w), bone=n); lathe('HandCap' + n, [(.7, .75), (1.5, .75), (1.7, .4), (1.7, 0)], 'Rim', at=p, axis=d, n=20, bone=n)


def skin():
    d = np.load(os.path.join(SOURCE, 'capstan_shell.npz')); v = d['v'].astype(float) * 230 / 32767 * MM; f = d['f']; names = [str(n) for n in d['names']]; own = d['part'][f[:, 0]]
    for bone in ('frame', 'trigger', 'relief'):
        g = f[np.isin(own, [i for i, n in enumerate(names) if (n if n in ('trigger', 'relief') else 'frame') == bone])]; used, g = np.unique(g, return_inverse=True); me = bpy.data.meshes.new('Shell_' + bone); me.from_pydata(v[used], [], g.reshape(-1, 3).tolist())
        for k in ('bronze', 'wood'): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', d[k][used].astype('f4') / 255)
        o = bpy.data.objects.new(me.name, me); bpy.context.collection.objects.link(o); me.materials.append(bpy.data.materials['Shell']); bpy.context.view_layer.objects.active = o
        for q in bpy.context.selected_objects: q.select_set(False)
        o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=radians(38)); o['bone'] = bone


def model(): rotor(); rams(); feed(); hopper(); underside(); fittings(); skin()


def clips(o):
    shot = S.fire(GUN); turning = M.index(); path = M.kick(shot['impulse']); P = o.pose.bones; turn, shift = T.turn, T.shift; full = GUN.pressure
    for b in P: b.rotation_mode = 'QUATERNION'
    at, axis, order = (pile[k] for k in ('at', 'axis', 'order')); used = [n for n in P.keys() if n not in ('root', 'frame', 'muzzle')]
    ease = lambda t, a, b: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, (t - a) / (b - a)))); span = lambda t, a, b: min(1, max(0, (t - a) / (b - a)))
    lie = lambda n, i: (Vector(at[n, i].tolist()), Vector(axis[n, i].tolist()))
    quats = {}
    def between(i, n, k):
        """Capsule i on its way from its place after n shots to its place after n + 1."""
        a, d = lie(n, i); b, e = lie(min(SHOTS, n + 1), i); base = Vector(axis[0, i].tolist()); f = d.lerp(e, k).normalized(); return a.lerp(b, k) - Vector(at[0, i].tolist()), base.rotation_difference(f)
    LEVER = radians(-24)
    def strut(q):
        """The strut's two halves stay in line while the lever swings by q, and the spring between them stretches."""
        h = Vector(HUB); v = TAIL - h; tail = h + Vector((v.x * cos(q) + v.z * sin(q), 0, -v.x * sin(q) + v.z * cos(q))); was, now = TAIL - LUG, tail - LUG; ang = atan2(now.x, now.z) - atan2(was.x, was.z); return ang, now.length - was.length
    def pose(f, spin=0, idle=0, pump=0, ram=0, wheel=0, lever=0, trig=0, safety=0, relief=0, press=full, glow=1, buffer=0, gone=0, fall=0, hop=(0, 0, 0), twist=0, tilt=0):
        P['barrels'].rotation_quaternion = turn(P['barrels'], 'X', spin); P['counter'].rotation_quaternion = turn(P['counter'], 'X', -spin); P['feed'].rotation_quaternion = turn(P['feed'], 'X', -spin)
        for sd, q in (('L', 1), ('R', -1)):
            for k in PINS: P[f'pin_{k}{sd}'].rotation_quaternion = turn(P[f'pin_{k}{sd}'], 'X', -5 * spin)
            a = -5 * spin; P[f'rod_{sd}'].location = shift(P[f'rod_{sd}'], (0, -3.0 * sin(a), 3.0 * (cos(a) - 1)))
        P['pump'].location = shift(P['pump'], (-pump, 0, 0)); P['ram'].location = shift(P['ram'], (0, 0, -ram)); P['wheel'].rotation_quaternion = turn(P['wheel'], 'Y', wheel)
        P['lever'].rotation_quaternion = turn(P['lever'], 'Y', lever); a, more = strut(lever); L = (TAIL - LUG).length; P['strut_top'].rotation_quaternion = turn(P['strut_top'], 'Y', a); P['strut_low'].rotation_quaternion = turn(P['strut_low'], 'Y', a - lever); P['strut_coil'].scale = (1, 1 + more / (L - 39.6), 1)
        P['trigger'].rotation_quaternion = turn(P['trigger'], 'Y', trig); P['safety'].rotation_quaternion = turn(P['safety'], 'Y', safety); P['relief'].rotation_quaternion = turn(P['relief'], 'X', relief); P['relief'].location = shift(P['relief'], (-relief / tau * 1.25, 0, 0))
        P['medium'].scale = (1, glow, 1); P['charge'].scale = (1, glow, 1); P['buffer'].scale = (1, 1 - buffer / 37, 1)
        for n, top in (('needle_a', 70e5), ('needle_b', 90e5)): P[n].rotation_quaternion = turn(P[n], Vector(DIALS[n][1]).normalized(), -radians(-130 + 260 * min(1, press / top)))
        P['hopper'].location = shift(P['hopper'], hop); m = P['hopper'].bone.matrix_local.to_3x3(); P['hopper'].rotation_quaternion = (m.inverted() @ (Matrix.Rotation(tilt, 3, 'X') @ Matrix.Rotation(twist, 3, 'Z')) @ m).to_quaternion()
        for j, i in enumerate(order):
            b = P[f'cap_{i:02}']; m = b.bone.matrix_local.to_3x3()
            if j < gone: b.scale = (.001,) * 3; b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0); continue
            if j == gone and fall > 0:                         # this one drops through the neck and is taken by the feed gear
                p, d = lie(gone, i); goal = Vector((HX, 0, 50.0)); w = min(1, fall * 1.0); move = p.lerp(goal, w * w) - Vector(at[0, i].tolist()); r = Vector(axis[0, i].tolist()).rotation_difference(d.lerp(Vector((0, 0, 1 if d.z >= 0 else -1)), w).normalized()); b.scale = (.001,) * 3 if w >= 1 else (1, 1, 1)
            else: b.scale = (1, 1, 1); move, r = between(i, gone, fall ** 1.5) if fall > 0 else between(i, gone, 0)
            b.location = shift(b, move); q = (m.inverted() @ r.to_matrix() @ m).to_quaternion(); w = quats.get(i); q = -q if w is not None and w.dot(q) < 0 else q; quats[i] = q.copy(); b.rotation_quaternion = q
        for n in used:
            for ch in ('location', 'rotation_quaternion', 'scale'): P[n].keyframe_insert(ch, frame=f)
    def indexed(t):
        """Even push, even stop: the escapement's half."""
        k = span(t, M.INDEX, M.INDEX + turning['seconds']); return STEP * (2 * k * k if k < .5 else 1 - 2 * (1 - k) ** 2)
    def fire(t, n=0):
        s = t - M.HIT; k = span(s, 0, M.SPIN); low = shot['boiler_after']; back = path[min(len(path) - 1, max(0, int(s / (path[1][0] - path[0][0]))))][1] * 1000 if s > 0 else 0
        return dict(trig=radians(13) * (ease(t, 0, .03) - ease(t, .09, .15)), pump=4.0 * (ease(s, 0, .012) - ease(s, .03, .11)), spin=n * STEP + indexed(t), ram=1.4 * (ease(t, .10, .12) - ease(t, .13, .16)), wheel=-tau * (1 - (1 - k) ** 2), press=full if s <= 0 else low + (full - low) * span(s, .008, .008 + shot['ready']),
                    glow=1 - .22 * (ease(s, 0, .02) - ease(s, .04, .125)), buffer=min(6, -back * 1.5), gone=n, fall=span(t, .06, .14))
    def reload(t, n=SHOTS):
        """The hopper unlocks a sixth of a turn and springs up. The hand carries it off and sets a full one down. The lever swings out and winds the clockwork on its way home."""
        new = t > 1.0; free = 1 - ease(t, 1.70, 1.84) if new else ease(t, .05, .16); k = (1 - ease(t, 1.12, 1.52)) if new else ease(t, .34, .66); d = 1 - ease(t, 1.02, 1.36) if new else ease(t, .56, .96); wind = ease(t, 1.86, 2.12)
        home = tau * (n // 5 + 1)                              # one barrel is marked, so they turn on to where a full gun starts, never back
        return dict(spin=n * STEP + (home - n * STEP) * wind, hop=(-8 * k, 78 * k * (.5 + .5 * k), HOP * free + 30 * k - 230 * d * d), twist=-radians(60) * (free if not new else ease(1 - t, -1.84, -1.70)), tilt=radians(-30) * k, gone=0 if new else n, lever=LEVER * (ease(t, .12, .42) - wind), wheel=-tau * wind, press=full * (1 - .5 * ease(t, .06, .30) + .5 * ease(t, 1.9, 2.2)), relief=-tau * 1.5 * (ease(t, .08, .34) - ease(t, 1.72, 2.0)), glow=1 - .55 * ease(t, .06, .4) + .55 * ease(t, 1.84, 2.2))
    def equip(t, n=0):
        """Coming up: the barrels run one free turn, slower and slower, until the lock takes them."""
        return dict(spin=n * STEP - tau * (1 - span(t, .16, .55)) ** 3, gone=n, press=full * (.9 + .1 * ease(t, .1, .5)), glow=.8 + .2 * ease(t, .2, .7))
    def film(t):
        """One shot after another, as fast as the gun goes."""
        k = int(t / M.GAP); return fire(t - k * M.GAP, k)
    out = {}
    def clip(name, seconds, fn, loop=False):
        quats.clear(); o.animation_data_create(); a = bpy.data.actions.new(name); o.animation_data.action = a; n = round(seconds * FPS)
        for f in range(n + 1): pose(f, **fn(f / FPS))
        a.use_fake_user = True; a.use_frame_range = True; a.frame_start, a.frame_end = 0, n; a.use_cyclic = loop
        t = o.animation_data.nla_tracks.new(); t.name = name; t.strips.new(name, 0, a); t.mute = True; o.animation_data.action = None; out[name] = n
    clip('Idle', 2.0, lambda t: dict(press=full * (1 + .012 * sin(tau * t)), glow=1 + .015 * sin(tau * t / 2), wheel=0), True)
    for n in range(SHOTS): clip(f'Fire_{n + 1}', .3, lambda t, n=n: fire(t, n))
    clip('Dry', .3, lambda t: dict(trig=radians(13) * (ease(t, 0, .03) - ease(t, .12, .2)), pump=1.0 * (ease(t, .034, .05) - ease(t, .07, .13)), gone=SHOTS))
    for n in range(1, SHOTS + 1): clip(f'Reload_{n}', RELOAD, lambda t, n=n: reload(t, n))      # n capsules already spent
    for n in range(SHOTS + 1): clip(f'Equip_{n}', .75, lambda t, n=n: equip(t, n))
    for b in P: b.location = (0, 0, 0); b.scale = (1, 1, 1); b.rotation_quaternion = (1, 0, 0, 0)
    return {'note_hz': 0.0, 'recoil_mm': 4.0, 'home_s': M.INDEX + turning['seconds'], 'clips': out, 'shot': shot, 'fire': fire, 'pose': pose, 'cock': 0, 'reload': reload, 'equip': equip, 'film': film}


TRAVEL, HIT = MUZZLE, M.HIT                                    # muzzle, mm, and the moment of the shot, for plume.py and film.py
FILM, CLOCK = ((.27, .60, .13), (.010, 0, .008), 46), (12, 30, .015, 128)      # two shots at a twelfth of their speed
HOP, RELOAD = 12.0, 2.3                                        # mm the hopper springs up when it unlocks, s for the whole change


def build():
    was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), finishes()); return T.build(model)
def rig(): return T.rig(NAME, BONES)
def bind(r, parts): return T.bind(r, parts, NAME)
VIEWS = {'left': ((-.03, .85, .10), (-.070, 0, -.018)), 'right': ((-.10, -.85, .10), (-.070, 0, -.018)), 'three': ((.42, .60, .22), (-.055, 0, -.015)), 'heart': ((.13, .27, .11), (-.035, 0, .012)), 'rear': ((-.46, .30, .22), (-.120, 0, -.005)), 'low': ((.10, .42, -.20), (-.085, 0, -.065))}

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--samples', type=int, default=24); p.add_argument('--scale', type=float, default=.7); p.add_argument('--views', default='left,heart'); p.add_argument('--at', default='', help='clip:seconds, e.g. fire:.06 or reload:.5'); a = p.parse_args()
    os.makedirs(a.out, exist_ok=True); parts, _ = build(); print(len(parts), 'parts', sum(len(o.data.polygons) for o in parts), 'faces')
    if pile is not None:
        r = rig(); bind(r, parts); info = clips(r); k, _, t = a.at.partition(':'); info['pose'](0, **(info[k](float(t)) if k else {})); bpy.context.scene.frame_set(0)
    T.studio(a.samples, (int(1800 * a.scale), int(1200 * a.scale)))
    for v in a.views.split(','): T.shoot(os.path.join(a.out, f'{NAME}_{v}{a.at.replace(":", "_")}.png'), *VIEWS[v], lens=70 if v != 'heart' else 50)

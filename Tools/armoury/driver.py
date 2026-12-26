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
MOUTH, SHIELD = 360 / 7, (138, 322)                              # where a charge goes in, and the solid iron round the back and the bottom
PIVOT, NUT = V((-49, 0, -46)), V((20.5, 0, 10.2))
DIAL, FACE = V((-66, 6, 25)), V((-.9, .25, .38))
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
    """Vent, pipe, cylinder, crosshead, rod, rocker, pawl: the barrel's leftover steam turns the wheel."""
    band('VentBand', 52, 10.6, 5, 1.6); q = [(52, 9, -3), (47, 13, -9), (36, 13.4, -17), (20, 12, -27), (6, 11.0, -34)] + [(HUB.x + 41.5 * cos(radians(t)), 10.6, 41.5 * sin(radians(t))) for t in range(300, 209, -15)] + [(-67, 11, -15), (-76, 11.6, -8.5), (-79.5, 11.4, -2)]
    tube('Pipe', smoothline(q, 7), 2.7, 'Copper', n=22); lathe('PipeNut', [(-3, 3.2), (-3, 4.6), (3, 4.6), (3, 3.2)], 'Brass', at=(50, 11, -6), axis=(-5, 4, -6), n=6, smooth=20, bevel=.4)
    for t in (292, 236): lathe(f'Clip{t}', [(-2, 2.6), (-2, 3.9), (2, 3.9), (2, 2.6)], 'Brass', at=(HUB.x + 41.5 * cos(radians(t)), 10.6, 41.5 * sin(radians(t))), axis=(-sin(radians(t)), 0, cos(radians(t))), n=32, cap=False, bevel=.3)
    lathe('Cylinder', [(-95.5, 0), (-95.5, 3), (-94.5, 5.2), (-92.6, 6.8), (-91, 7.4), (-90, 7.4), (-89.4, 6.6), (-81.6, 6.6), (-81, 7.4), (-78.4, 7.4), (-77.8, 6.8), (-77.8, 2.0)], 'Brass', at=(0, 11.4, HEAD), n=56, smooth=32)
    lathe('Exhaust', [(0, 2.8), (3.6, 2.4), (4.4, 3.2), (5.2, 3.3), (5.2, 2.2), (3, 1.8)], 'Copper', at=(-88, 14, HEAD + 5.6), axis=(-.4, .4, 1), n=32, cap=False)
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


def frame():
    plate('Cradle', crescent(C, R + 3, R + 8.5, *SHIELD, 90), 15, 'Iron', bevel=1.4, seg=4, smooth=45)
    plate('ShieldRib', crescent(C, R + 8, R + 10.2, 134, 172, 30), 9, 'Brass', bevel=.7); rivets('ShieldRivets', [(tuple(HUB + e_(radians(t)) * (R + 5.8) + V((0, y * 7.4, 0))), (0, y, 0)) for t in (142, 152, 162) for y in (1, -1)], 1.2, 'Copper')
    for y in (1, -1):
        plate(f'Rail{y}', crescent(C, R + 3.6, R + 8.0, 29, 146, 80), 2.2, 'Brass', at=(0, y * 8.6, 0), bevel=.5, seg=3); rivets(f'RailR{y}', [((C[0] + (R + 5.8) * cos(radians(t)), y * 9.7, (R + 5.8) * sin(radians(t))), (0, y, 0)) for t in range(76, 146, 12)], .95, 'Copper')
    for k, t in enumerate((78, 104, 126)): q = HUB + e_(radians(t)) * (R + 6.2); bar(f'Rung{k}', q - V((0, 8.6, 0)), q + V((0, 8.6, 0)), 1.5, 'Nickel')
    d = e_(radians(MOUTH)); lathe('LoadingMouth', [(R + 2.6, 6.3), (R + 2.6, 8.4), (R + 7.6, 9.0), (R + 9.2, 10.2), (R + 10.0, 10.0), (R + 10.0, 9.2), (R + 6.4, 6.6), (R + 4, 6.3)], 'Brass', at=HUB, axis=d, n=64, cap=False, smooth=40)
    plate('Throat', [(13, 16), (9, 22), (12, 26), (25, 15), (28, 11), (28, -11), (24, -15), (11, -30), (7, -26), (13, -16)], 14, 'Iron', bevel=1.6, seg=4); lathe('Breech', [(15, 10), (15, 12.6), (24, 12.6), (24.4, 12), (28, 12), (28.4, 12.8), (32, 12.8), (33, 12), (35, 11.8), (35, 9)], 'Brass', n=64, cap=False, smooth=30)
    cut(bpy.data.objects['Throat'], [rod((0, 0, 0), (1, 0, 0), 9.2, 0, 40)], 0)
    plate('Tang', smoothloop([(-58, 20), (-66, 19), (-78, 15), (-88, 5), (-91, -6), (-85, -14), (-83, -24), (-78, -42), (-68, -56), (-58, -55), (-42, -51), (-32, -44), (-48, -36), (-60, -18), (-63, 0)], 6), 14, 'Iron', bevel=2.4, seg=4, smooth=50); cut(bpy.data.objects['Tang'], [box(-63, -28, -3.8, 3.8, -72, -40)], .3, 2, 50)      # the slot the trigger swings in
    octbarrel(34, 122, 10.9, 9.7, 'BarrelSteel'); lathe('Muzzle', [(111, 9), (111, 11.3), (114, 11.3), (115, 12), (121, 12), (122.4, 11), (122.4, 6.4), (111, 6.4)], 'Brass', n=80, cap=False, smooth=30)
    lathe('MastFoot', [(-7, 0), (-7, 4.2), (7, 4.2), (7, 0)], 'Brass', at=(104, 0, 12), axis=(0, 1, 0), n=32, bevel=.6)
    for y in (1, -1): tube(f'Mast{y}', [(104, y * 5, 12), (107.6, y * 1.6, 43)], [1.35, .9], 'Nickel', n=14)
    for k, f in enumerate((.3, .52, .72)): bar(f'MastTie{k}', V((104, 5, 12)).lerp(V((107.6, 1.6, 43)), f), V((104, -5, 12)).lerp(V((107.6, -1.6, 43)), f), .7, 'Brass')
    ring('Aim', 3.0, .55, 'Brass', (107.8, 0, 46), (1, 0, 0), 40); lathe('AimBead', [(-1.1, 0), (-.8, .8), (0, 1.1), (.8, .8), (1.1, 0)], 'Porcelain', at=(107.8, 0, 46), n=20); bar('AimPost', (107.8, 0, 43), (107.8, 0, 45.2), .4, 'Nickel')
    plate('RearSight', [(-9, 0), (9, 0), (7, 2), (4.8, 6.4), (1.4, 6.4), (1.4, 3.4), (-1.4, 3.4), (-1.4, 6.4), (-4.8, 6.4), (-7, 2)], 4, 'Blackened', at=(-31, 0, 40.6), u=(0, 1, 0), bevel=.3)
    was = made(); gauge(DIAL, FACE, .85, 0); of('needle', {o for o in made() if o != 'Needle'}); bar('GaugePipe', (-64, 5, 21), (-61, 3, 12), 2.6, 'Brass')
    for k, (x, z) in enumerate(((-55, -47), (-72, 10))):
        for y in (1, -1): M.screw(f'TangScrew{k}{y}', (x, y * 7.0, z), (0, y, 0), 2.4, turn=.7 + k)
    guard([(-27, -41), (-25.5, -56), (-31, -75), (-45, -85.5), (-60, -79), (-68, -56)], 'Iron'); grip('palm', strap='Iron')


def lock():
    """A crossbow's nut in the throat holds the rivet against the steam. The trigger only has to let the nut roll."""
    was = made(); lathe('Nut', [(-8.4, 0), (-8.4, 5), (8.4, 5), (8.4, 0)], 'Polished', at=NUT, axis=(0, 1, 0), n=48, bevel=.5); lathe('NutArm', [(-12.4, 0), (-12.4, 3.2), (-8, 3.2), (-8, 0)], 'Steel', at=NUT, axis=(0, 1, 0), n=32); bar('NutHorn', NUT + V((0, -11.2, 0)), NUT + V((-1, -11.2, -9.5)), 1.5, 'Steel'); of('nut', was)
    was = made(); q = [tuple(NUT + V((-1, -11.2, -9.5))), (15, -11.0, -12), (6, -10.6, -31)] + [(HUB.x + 41.5 * cos(radians(t)), -10.4, 41.5 * sin(radians(t))) for t in (300, 280, 262, 246)] + [(-45.5, -8.6, -43)]
    tube('LockBar', smoothline(q, 6), 1.5, 'Steel', n=14); of('bar', was)
    was = made(); trigger(-48, -50); of('trigger', was)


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
CAM = {'side': ((-.002, 1.0, -.030), (-.002, 0, -.030), 104), 'right': ((-.002, -1.0, -.030), (-.002, 0, -.030), 104), 'three': ((.34, .60, .16), (-.002, 0, -.028), 78), 'eye': ((-.34, .11, .15), (.01, 0, -.022), 58), 'aim': ((-.34, .0, .0460), (.1078, 0, .0460), 70), 'film': ((.18, .66, .15), (.018, 0, -.020), 66), 'gear': ((-.02, .3, .02), (-.02, 0, .002), 200), 'cycle': ((.16, .62, .15), (-.004, 0, -.012), 92)}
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

"""Rough models of five folding blades, to compare shapes before one is chosen.

python Tools/armoury/blades.py OUT [name ...] [--quick]
Millimetres. X from the guard (0) to the tip, Z to the back of the blade, the handle lies at negative X.
"""
import bpy, os, sys, random
from math import sin, cos, pi, tau, radians
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import surfaces
from surfaces import ramp, noise, bump, mix, edges, g, metal, glow
from kit import *

flat = lambda x, z: (x, z)


def urushi(nt, b):
    c = ramp(nt, noise(nt, 22, 4), [(.3, (.0030, .0030, .0034)), (.7, (.0080, .0072, .0074))])
    a = mix(nt, edges(nt, .6, .0008), c, (.110, .070, .040)); nt.links.new(a.outputs[2], b.inputs['Base Color'])
    r = ramp(nt, noise(nt, 60, 6, .65), [(.35, g(.12)), (.62, g(.19)), (.8, g(.32))]); nt.links.new(r.outputs[0], b.inputs['Roughness'])
    b.inputs['Coat Weight'].default_value = .5; b.inputs['Coat Roughness'].default_value = .05
    bump(nt, b, noise(nt, 14, 2), .10, .0004)


def tide(nt, b):
    """Pattern-welded steel, its layers like tide lines on wet sand."""
    b.inputs['Metallic'].default_value = 1
    w = nt.nodes.new('ShaderNodeTexWave'); w.bands_direction = 'Z'; w.inputs['Scale'].default_value = 95; w.inputs['Distortion'].default_value = 9
    w.inputs['Detail'].default_value = 3; w.inputs['Detail Scale'].default_value = .35
    c = nt.nodes.new('ShaderNodeTexCoord'); m = nt.nodes.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = (.35, 1, 1)
    nt.links.new(c.outputs['Object'], m.inputs[0]); nt.links.new(m.outputs[0], w.inputs['Vector'])
    k = ramp(nt, w, [(.25, (.055, .058, .062)), (.55, (.17, .175, .18)), (.8, (.36, .365, .37))]); nt.links.new(k.outputs[0], b.inputs['Base Color'])
    r = ramp(nt, w, [(.2, g(.42)), (.8, g(.24))]); nt.links.new(r.outputs[0], b.inputs['Roughness'])


def finishes():
    surfaces.build(); material('Lacquer', urushi); material('Tide', tide)
    material('Gold', metal((.83, .52, .17), (.50, .27, .08), (.97, .74, .36), (.20, .36)))
    material('Bright', metal((.46, .465, .47), (.42, .425, .43), (.80, .80, .79), (.17, .24), .5))
    material('Dark', metal((.13, .135, .145), (.05, .05, .055), (.40, .40, .40), (.20, .38), .7))
    material('Teal', glow((.010, .50, .42), 1.5)); material('Hollow', surfaces.paint((.004, .004, .005), .8))


PROFILE = [(0, .55), (.06, .92), (.14, 1), (.42, 1), (.58, .86), (.80, .45), (.94, .16), (1, .03)]     # share of the half thickness, back to edge
GROOVED = [(0, .50), (.06, .95), (.14, 1), (.22, .95), (.28, .40), (.40, .40), (.46, .95), (.60, .85), (.80, .45), (.94, .16), (1, .03)]


def steel(name, spine, edge, thick, left, right, mat, warp=flat, y=0., profile=PROFILE, n=26):
    """A piece of blade between two lines across it. spine, edge, thick take x; left and right take v, 0 at the back and 1 at the edge."""
    bm = bmesh.new(); V = [p[0] for p in profile]
    fine = sorted(set(V + [i / 14 for i in range(15)])); grid = {}
    def half(v):
        for (a, p), (b, q) in zip(profile, profile[1:]):
            if v <= b + 1e-9: return p + (q - p) * (v - a) / (b - a)
    for s in (1, -1):
        for i in range(n + 1):
            for j, v in enumerate(fine):
                x = left(v) + (right(v) - left(v)) * i / n; z = spine(x) + (edge(x) - spine(x)) * v; X, Z = warp(x, z)
                grid[s, i, j] = bm.verts.new((X, y + s * thick(x) / 2 * half(v), Z))
    m = len(fine) - 1
    for s in (1, -1):
        for i in range(n):
            for j in range(m): bm.faces.new((grid[s, i, j], grid[s, i + 1, j], grid[s, i + 1, j + 1], grid[s, i, j + 1]))
    for i in range(n):
        for j in (0, m): bm.faces.new((grid[1, i, j], grid[1, i + 1, j], grid[-1, i + 1, j], grid[-1, i, j]))
    for j in range(m):
        for i in (0, n): bm.faces.new((grid[1, i, j], grid[1, i, j + 1], grid[-1, i, j + 1], grid[-1, i, j]))
    return finish(name, bm, mat, smooth=22)


class Grip:
    """A lofted handle whose surface can be asked for points, so that seams lie on it. Rows: x, centre z, half height, half thickness."""
    def __init__(self, rows, warp=flat, square=2.35, mat='Lacquer', name='Grip'):
        self.rows = smoothline(rows_(rows), 8); self.sq = square; self.warp = warp; S = []
        for x, z, h, t in self.rows:
            a, b = Vector(warp(x, z)), Vector(warp(x, z + 1)); up = (b - a).normalized()
            S.append(((a.x, 0, a.y), (up.x, 0, up.y), max(h, .4), (0, 1, 0), max(t, .4), square))
        self.o = loft(name, S, mat, n=56)
        s = self.o.modifiers.new('S', 'SUBSURF'); s.levels = s.render_levels = 1
    def at(self, x, a, lift=0.):
        R = self.rows
        for p, q in zip(R, R[1:]):
            if p[0] <= x <= q[0] or q is R[-1]:
                k = min(max((x - p[0]) / max(q[0] - p[0], 1e-6), 0), 1); _, z, h, t = [u + (w - u) * k for u, w in zip(p, q)]; break
        e = 2 / self.sq; f = lambda v: abs(v) ** e * (1 if v >= 0 else -1)
        X, Z = self.warp(x, z + (h + lift) * f(cos(a))); return Vector((X, (t + lift) * f(sin(a)), Z))
    def seam(self, pts, r=.75, mat='Gold', seed=1, rough=1.):
        """Jagged gold line through (x, degrees) points. 0 is the back, -90 the side the pictures show."""
        rnd = random.Random(seed); P = []
        for (x, a), (u, b) in zip(pts, pts[1:]):
            for i in range(7):
                k = i / 7; j = 0 if i == 0 else rough
                P.append(self.at(x + (u - x) * k + rnd.uniform(-1, 1) * j, radians(a + (b - a) * k + rnd.uniform(-4, 4) * j), -.25))
        P.append(self.at(*[pts[-1][0], radians(pts[-1][1])], -.25))
        tube('Seam', P, [r * rnd.uniform(.7, 1.35) for _ in P], mat, n=8)
    def window(self, x0, x1, z0, z1, r=4.):
        """A slot right through, lined in black, with room for the ampoule."""
        cx, cz, w, h = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2; r = min(r, w - .1, h - .1)
        o = [(cx + sx * (w - r) + r * cos(a), cz + sz * (h - r) + r * sin(a)) for sx, sz, q in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for a in [pi / 2 * (q + i / 6) for i in range(7)]]
        c = plate('Cutter', [self.warp(*p) for p in o], 80, 'Hollow'); d = self.o.modifiers.new('Cut', 'BOOLEAN'); d.object = c; d.solver = 'EXACT'; c.hide_render = True; c.hide_viewport = True
        X = [self.warp(*p) for p in o]
        for s in (-1, 1):
            y = s * (self.at(cx, pi / 2).y - .6)
            tube('Rim', [(p[0], y, p[1]) for p in X], .55, 'Gold', n=8, closed=True)


def rows_(R): return [Vector(r) if len(r) == 4 else r for r in R]


def smoothline(P, n):
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for s in range(n):
            t = s / n; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-2]]


def ampoule(x0, x1, z, r, warp=flat):
    """Glass of glowing brine between two steel caps, lying along the grip."""
    A, B = Vector(warp(x0, z)), Vector(warp(x1, z)); d = B - A; L = d.length; ax = (d.x, 0, d.y); at = (A.x, 0, A.y)
    lathe('Brine', [(3, 0), (3, r * .72), (L - 3, r * .72), (L - 3, 0)], 'Teal', at=at, axis=ax, n=28)
    lathe('Glass', [(1.5, r), (L - 1.5, r)], 'Glass', at=at, axis=ax, n=36)
    for q, s in ((0, 1), (L, -1)): lathe('Cap', [(q, 0), (q, r * 1.05), (q + s * 3, r * 1.05), (q + s * 3, 0)], 'Bright', at=at, axis=ax, n=28)


line = lambda a, b, x0, x1: (lambda x: a + (b - a) * min(max((x - x0) / (x1 - x0), 0), 1))
const = lambda c: (lambda *_: c)


def mended(fold):
    G = Grip([(-146, 1, 4, 3), (-143, 1, 12, 10), (-134, 1, 17.5, 14.5), (-118, 0, 17.5, 14.5), (-92, -1, 15.2, 13.2), (-60, -1, 17.2, 14.2), (-28, 0, 16.6, 13.8), (-8, 0, 17.6, 13.6), (-1, 0, 18.4, 13.4)], name='Stone')
    G.seam([(-143, -30), (-128, -70), (-116, -100), (-104, -60), (-90, -20)], 1.0, seed=3); G.seam([(-128, -70), (-122, -40), (-126, 0), (-134, 40)], .8, seed=4)
    G.seam([(-116, -100), (-112, -140), (-118, 180)], .8, seed=5); G.seam([(-2, -40), (-16, -75), (-30, -110), (-26, -150)], .9, seed=6); G.seam([(-16, -75), (-34, -60), (-44, -30)], .7, seed=8)
    G.seam([(-130, -68), (-117, -98)], 1.5, 'Teal', 9, .5)
    G.window(-88, -46, -5.5, 5.5); ampoule(-84, -50, 0, 4.2)
    lathe('Lip', [(0, 0), (0, 17.5), (1.2, 19), (3, 18.5), (3.6, 16), (3.6, 0)], 'Gold', n=56).scale = (1, .74, 1)
    rnd = random.Random(11); L = 430; top = line(14, 9, 0, L); T = line(5.2, 2.4, 0, L)
    edge = lambda x: -15 + 5 * x / L if x < 372 else -11 + (20) * ((x - 372) / 58) ** 1.25
    def crack(x):
        P = [(i / 7, x + (v := (i / 7 - .5)) * 26 + rnd.uniform(-5, 5)) for i in range(8)]
        def f(v):
            for (a, p), (b, q) in zip(P, P[1:]):
                if v <= b + 1e-9: return p + (q - p) * (v - a) / (b - a)
        return f
    C = [const(3)] + [crack(x) for x in (88, 172, 258, 340)] + [const(L)]
    if fold:
        for i in range(5): steel('Shard', const(12.5 - .4 * i), const(-12.5 + .4 * i), const(2.6), const(-2), const(9 - .8 * i), 'Bright', y=(i - 2) * 3.5, profile=[(0, .8), (.1, 1), (.9, 1), (1, .8)], n=4)
        for i in range(4): steel('Hinge', const(12), const(-12), const(1.0), const(2), const(9.6 - .8 * i), 'Gold', y=(i - 1.5) * 3.5, profile=[(0, 1), (1, 1)], n=3)
        return
    for a, b in zip(C, C[1:]): steel('Shard', top, edge, T, lambda v, a=a: a(v) + (1.0 if a(v) > 5 else 0), lambda v, b=b: b(v) - (1.0 if b(v) < L - 5 else 0), 'Bright')
    for c in C[1:-1]:
        steel('Seam', lambda x: top(x) + .25, lambda x: edge(x) - .1, lambda x: T(x) * 1.14, lambda v: c(v) - 1.5, lambda v: c(v) + 1.5, 'Gold', n=2)
        steel('Heat', lambda x: top(x) + .1, edge, lambda x: T(x) * 1.18, lambda v: c(v) - .22, lambda v: c(v) + .22, 'Teal', n=1)


def reeds(fold):
    rows = [(-143, 0, 9, 7.5), (-138, 0, 13, 11), (-120, 0, 16, 13.4), (-80, 0, 16.8, 14), (-35, 0, 15.6, 13.4), (-8, 0, 15.2, 12.6), (-1, 0, 14, 11.8)]
    G = Grip(rows, name='Shells', square=2.6)
    c = plate('Split', [(-160, -.8), (20, -.8), (20, .8), (-160, .8)], 60, 'Hollow'); c.hide_render = True; d = G.o.modifiers.new('Split', 'BOOLEAN'); d.object = c; d.solver = 'EXACT'
    loft('Spine', [((x, 0, z), (0, 0, 1), max(h - 1.2, 1), (0, 1, 0), max(t - 1.2, 1), 2.6) for x, z, h, t in rows if x > -80], 'Dark', n=40)
    G.window(-116, -74, -5, 5); ampoule(-112, -78, 0, 4.1)
    lathe('Ball', [(9.5 * -cos(a), 9.5 * sin(a)) for a in [pi * i / 24 for i in range(25)]], 'Bright', at=(-147, 0, 0), n=48)
    tube('Collar', [(-141.6, 8.6 * cos(a), 9.6 * sin(a)) for a in [tau * i / 40 for i in range(40)]], 1.1, 'Gold', closed=True)
    G.seam([(-68, -30), (-54, -60), (-44, -86)], .8, seed=2); G.seam([(-54, -60), (-40, -50), (-26, -20)], .7, seed=5); G.seam([(-40, -94), (-24, -120), (-14, -150)], .8, seed=7); G.seam([(-134, -40), (-122, -60)], .7, seed=9)
    lathe('Stem', [(-2, 0), (-2, 13), (2, 12.4), (9, 10.5), (9, 0)], 'Bright', n=40).scale = (1, .5, 1)
    lathe('Ring', [(-1.5, 0), (-1.5, 15.2), (.6, 15.8), (2, 14.4), (2, 0)], 'Gold', n=48).scale = (1, .82, 1)
    N = 3; Lx = [(6, 152), (148, 292), (288, 430)] if not fold else [(4, 16), (5, 18), (6, 20)]
    for i, (a, b) in enumerate(Lx):
        w = 11.6 - 1.7 * i; t = 4.8 - 1.0 * i
        for s in (1, -1):
            tip = i == N - 1 and not fold
            sp = (lambda x, w=w, s=s: s * 1.0); ed = (lambda x, w=w, s=s, tip=tip: s * (1.0 + (w if not tip or x < 392 else max(w * (1 - ((x - 392) / 38) ** 1.6), .3))))
            steel('Tine', sp, ed, const(t), const(a), const(b), 'Bright', profile=[(0, .9), (.1, 1), (.5, 1), (.85, .4), (1, .04)] if s < 0 else [(0, .9), (.1, 1), (.75, 1), (1, .55)])
            if i < N - 1: steel('Band', lambda x, s=s: s * .9, lambda x, s=s, w=w: s * (w + .8), const(t + .9), const(b - 3.2), const(b), 'Gold', profile=[(0, 1), (.85, 1), (1, .5)], n=2)
    if not fold: tube('Thread', [(8 + i * 6, 0, .25 * sin(i * .9)) for i in range(68)], .34, 'Fishbone', n=6)


def heron(fold):
    G = Grip([(-150, 9, 5, 4), (-147, 9, 11, 9), (-139, 8.5, 15, 12.5), (-127, 6, 15, 13), (-112, 1, 13.8, 12.6), (-88, -4, 14.8, 13.4), (-58, -4, 16.2, 14), (-28, 0, 15.6, 13.2), (-6, 2.5, 15, 12), (0, 3, 14, 11)], name='Neck', square=2.15)
    for s in (-1, 1):
        y = s * (G.at(-138, pi / 2).y - 1.2); a = (0, s, 0)
        lathe('Eye', [(0, 0), (0, 5.2), (1.4, 4.9), (2.8, 3.4), (3.4, 0)], 'Teal', at=(-138, y, 9), axis=a, n=32); lathe('Lid', [(-1, 5.0), (.6, 6.6), (1.6, 6.1), (1.9, 5.0)], 'Gold', at=(-138, y, 9), axis=a, n=36, cap=False)
    G.seam([(-128, -100), (-116, -70), (-102, -92), (-88, -60), (-76, -80)], .8, seed=3); G.seam([(-102, -92), (-94, -128), (-86, -150)], .7, seed=6); G.seam([(-52, -40), (-40, -70), (-28, -60)], .7, seed=8); G.seam([(-40, -70), (-36, -110)], .6, seed=12)
    curve = lambda x, z: (x, z - 4 * (max(x, 0) / 300) ** 2 * 3.2)
    for s in (-1, 1):                                        # feathers, low and flat, tips towards the blade
        for row, (n, L, x0) in enumerate(((4, 50, -10), (5, 38, -16), (4, 26, -20))):
            for i in range(n):
                k = (i + .5) / n - .5; z0 = 3 - k * 23; wide = 5.6 - row * .5; end = L * (1 - .8 * k * k); y = s * (7.6 + row * 1.5 + .35 * (i % 2) + 1.4 * (1 - 4 * k * k))
                o = [(0, -wide * .6), (end * .55, -wide), (end * .85, -wide * .7), (end, 0), (end * .85, wide * .7), (end * .55, wide), (0, wide * .6)]; o = [(p[0], p[1]) for p in smoothloop([(a, b, 0) for a, b in o], 6)]
                t = -k * .30; u = (cos(t), -s * .07, sin(t)); v = (-sin(t), 0, cos(t)); p = Vector((x0, y, z0))
                plate('Feather', o, .9, 'Lacquer', at=p, u=u, v=v, bevel=.25)
                tube('Quill', [p + Vector(u) * a + Vector(v) * b + Vector((0, s * .5, 0)) for a, b in o], .32, 'Gold', n=6, closed=True)
    Lx = [(2, 128), (122, 238), (232, 340), (334, 432)] if not fold else [(2, 24), (3, 27), (4, 30), (5, 33)]
    for i, (a, b) in enumerate(Lx):
        w = 13.2 - 1.9 * i; t = 6.0 - 1.15 * i; last = i == 3 and not fold
        top = (lambda x, w=w, last=last: 3 + w * (1 if not last else max(1 - ((x - 334) / 98) ** 2.2, 0)) * .95); bot = (lambda x, w=w, last=last: 3 - w * (1 if not last else max(1 - ((x - 334) / 98) ** 1.7, 0)) - .1)
        steel('Bill', top, bot, line(t, t * (.35 if last else .97), a, b), const(a), const(b), ('Dark', 'Dark', 'Steel', 'Bright')[i], warp=curve, profile=GROOVED)
        if not fold and i < 3: steel('Collar', lambda x, f=top: f(x) + .5, lambda x, f=bot: f(x) - .3, const(t + .8), const(b - 2.6), const(b), 'Gold', warp=curve, n=2)


def crescent(fold):
    R = 430.; arc = lambda x, z: ((R - z) * sin(x / R), R - (R - z) * cos(x / R))
    G = Grip([(-150, 0, 2.2, 2.2), (-143, 0, 6.5, 6), (-130, 0, 11, 10), (-108, 0, 14.6, 13), (-74, 0, 16.6, 14), (-36, 0, 16.4, 13.8), (-10, 0, 16.6, 13), (2, 0, 14, 11)], warp=arc, name='Moon')
    A = Vector(arc(-150, 0)); d = (Vector(arc(-160, 0)) - A).normalized(); lathe('Point', [(-7, 5.6), (-3, 4.0), (2, 2.6), (9, .8), (11, 0)], 'Gold', at=(A.x, 0, A.y), axis=(d.x, 0, d.y), n=36)
    G.window(-128, -92, -4.8, 4.8); ampoule(-124, -96, 0, 3.9, arc)
    G.seam([(-84, -30), (-72, -66), (-58, -96), (-50, -140)], .8, seed=3); G.seam([(-72, -66), (-54, -56), (-38, -24)], .7, seed=4)
    for s in (-1, 1):
        lathe('Hub', [(0, 0), (0, 17.2), (2.4, 16.6), (4.2, 13), (5, 0)], 'Lacquer', at=(0, s * 10.4, 0), axis=(0, s, 0), n=64); lathe('Bezel', [(0, 16.8), (1.0, 18), (1.8, 17.6), (2.2, 16.6)], 'Gold', at=(0, s * 10.4, 0), axis=(0, s, 0), n=64, cap=False)
        rnd = random.Random(4)
        for q in (20, 135, 245):
            P = [(r * cos(radians(q) + rnd.uniform(-.16, .16)), s * (10.4 + 5.1 - .012 * r * r), r * sin(radians(q) + rnd.uniform(-.16, .16))) for r in (0, 4, 8, 12, 16)]; tube('Crack', P, .6, 'Gold', n=8)
        lathe('Pin', [(0, 0), (0, 3), (1.4, 2.4), (1.6, 0)], 'Bright', at=(0, s * 15.2, 0), axis=(0, s, 0), n=24)
    if fold:
        for i in range(3): steel('Leaf', const(-10), const(-21.5 + 1.7 * i), const(2.2), const(-122 + 6 * i), const(4), 'Bright', warp=arc, y=(i - 1) * 3.2, profile=[(0, 1), (.6, 1), (1, .05)])
        return
    for i, (a, b) in enumerate(((0, 160), (136, 300), (276, 432))):
        def wide(x): return 15.5 * max(1 - (max(x, 0) / 436) ** 2.6, 0.012)
        top = lambda x: wide(x) * .72; bot = lambda x: -wide(x) * 1.18
        steel('Leaf', top, bot, line(3.4, 2.4 - .4 * i, a, b), lambda v, a=a: a + 16 * v * (a > 0), lambda v, b=b: b + (12 * v if b < 400 else 0), ('Steel', 'Steel', 'Bright')[i], warp=arc, y=(1 - i) * 1.7)
    tube('Slot', [(p[0], -3.55 + 3.4 * (x / 436), p[1]) for x in range(18, 400, 6) for p in [arc(x, 6.4 * max(1 - (x / 436) ** 2.6, .02))]], .55, 'Teal', n=6)


def tidal(fold):
    G = Grip([(-146, -3, 15, 11), (-140, -3, 16.6, 12.6), (-122, -4, 16.4, 13.2), (-96, -5, 17.4, 14.4), (-66, -3, 18.2, 15), (-34, 2, 15.4, 13), (-10, 3, 14.6, 12.4), (0, 3, 15.4, 12.2)], name='Wave', square=2.2)
    c = plate('Slant', [(-170, -40), (-139, -40), (-152, 40), (-170, 40)], 80, 'Hollow'); c.hide_render = True; d = G.o.modifiers.new('Slant', 'BOOLEAN'); d.object = c; d.solver = 'EXACT'
    n = Vector((-80, 0, -13)).normalized(); f = Vector((-145.0, 0, -3)); u = Vector((-13, 0, 80)).normalized(); v = Vector((0, 1, 0))
    tube('Spiral', [f + n * .25 + (u * cos(a) * 1.25 + v * sin(a)) * (.8 + 9.0 * a / (5.5 * pi)) for a in [5.5 * pi * i / 120 for i in range(121)]], .75, 'Gold', n=8)
    G.window(-116, -58, -9, 1.5); ampoule(-113, -84, -3.8, 4.0); lathe('Ram', [(0, 0), (0, 2.1), (24, 2.1), (24, 3.6), (27, 3.6), (27, 0)], 'Bright', at=(-84, 0, -3.8), n=28)
    G.seam([(-138, -58), (-118, -52), (-92, -44), (-66, -46), (-40, -58), (-14, -64), (-2, -60)], 1.0, seed=3, rough=.6); G.seam([(-134, -118), (-104, -128), (-72, -130), (-44, -118), (-20, -104)], .8, seed=5, rough=.6); G.seam([(-40, -58), (-28, -82), (-20, -104)], .7, seed=8)
    o = [(p[0], p[1]) for p in smoothloop([(-30, -8, 0), (-6, -7, 0), (3, -11, 0), (8, -18, 0), (9.5, -27, 0), (4, -27.5, 0), (-4, -20, 0), (-18, -14, 0)], 8)]; plate('Crest', o, 15, 'Lacquer', bevel=3.2, seg=5)
    tube('Foam', [(p[0], 0, p[1]) for p in smoothline([Vector(q) for q in ((3.4, -11, 0), (8.4, -18, 0), (9.9, -27, 0), (6.8, -28.4, 0), (3.8, -27.4, 0))], 6)], .8, 'Gold', n=8)
    lathe('Mouth', [(-1, 0), (-1, 15.8), (1.4, 16.4), (3, 15), (3, 0)], 'Gold', at=(0, 0, 3), n=48).scale = (1, .76, 1)
    Lx = [(2, 136), (128, 256), (248, 372)] if not fold else [(2, 12), (3, 15), (4, 18)]
    for i, (a, b) in enumerate(Lx):
        w = 34 - 4 * i; t = 7 - 1.6 * i; top = 3 + w * .46; last = i == 2 and not fold
        sp = lambda x, top=top, last=last: top - (0 if not last or x < 338 else 5 * ((x - 338) / 34) ** 1.5); ed = lambda x, top=top, w=w, last=last: top - w * 1.0 + (0 if not last or x < 318 else (w - 5.4) * ((x - 318) / 54) ** 1.7)
        steel('Length', sp, ed, const(t), const(a), const(b), 'Tide', profile=[(0, .8), (.05, 1), (.60, 1), (.78, .62)] + [(.80, .56), (1, .03)]); steel('Edge', lambda x, s=sp, e=ed: e(x) + (s(x) - e(x)) * .17, lambda x, e=ed: e(x) - .15, const(t * .50), const(a), const(b), 'Bright', profile=[(0, 1), (1, .05)])
        if i < 2 and not fold: steel('Band', lambda x, t=top: t + .7, lambda x, t=top, w=w: t - w - .3, const(t + 1.1), const(b - 4), const(b), 'Gold', profile=[(0, 1), (.62, 1), (1, .1)], n=2)


ALL = {'1_mended': mended, '2_two_reeds': reeds, '3_heron': heron, '4_crescent': crescent, '5_tide_knife': tidal}


def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)


def light(at, aim, size, power, col=(1, 1, 1)):
    q = bpy.data.lights.new('L', 'AREA'); q.size = size; q.energy = power; q.color = col; o = bpy.data.objects.new('L', q); bpy.context.collection.objects.link(o)
    o.location = at; o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()


def shoot(path, at, aim, size, ortho=None, lens=70, samples=96):
    sc = bpy.context.scene; c = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(c); sc.camera = c; c.data.clip_start = .005
    c.location = at; c.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    if ortho: c.data.type = 'ORTHO'; c.data.ortho_scale = ortho
    else: c.data.lens = lens
    r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = size; r.resolution_percentage = 100; r.filepath = path; r.image_settings.file_format = 'PNG'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25
    bpy.ops.render.render(write_still=True)


def world():
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True; n = w.node_tree; b = n.nodes['Background']; N, L = n.nodes.new, n.links.new
    # Dark metal needs something to mirror: a bright sky over a darker floor. The camera sees plain grey.
    t = N('ShaderNodeTexCoord'); s = N('ShaderNodeSeparateXYZ'); L(t.outputs['Generated'], s.inputs[0]); r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements
    e[0].position = .30; e[0].color = (.03, .034, .04, 1); e[1].position = .75; e[1].color = (.62, .65, .70, 1); a = N('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = .5; a.inputs[2].default_value = .5; L(s.outputs[2], a.inputs[0]); L(a.outputs[0], r.inputs[0])
    p = N('ShaderNodeLightPath'); m = N('ShaderNodeMix'); m.data_type = 'RGBA'; m.inputs[7].default_value = (.60, .60, .59, 1); L(p.outputs['Is Camera Ray'], m.inputs[0]); L(r.outputs[0], m.inputs[6]); L(m.outputs[2], b.inputs[0]); b.inputs[1].default_value = .8


def main():
    a = sys.argv[1:]; out = a[0]; quick = '--quick' in a; pick = [x for x in a[1:] if x in ALL] or list(ALL); os.makedirs(out, exist_ok=True); q = .5 if quick else 1; n = 24 if quick else 96
    bpy.ops.wm.read_factory_settings(use_empty=True); finishes(); world()
    for name in pick:
        for fold in (False, True):
            clear(); ALL[name](fold)
            light((.1, -.9, .8), (.1, 0, 0), .7, 14); light((-.6, .5, .5), (0, 0, 0), .4, 9, (.75, .9, 1)); light((.7, -.4, -.3), (.2, 0, 0), .5, 4, (1, .9, .78))
            if fold: shoot(f'{out}/{name}_fold.png', (-.0675, -2, .0), (-.0675, 0, .0), (int(840 * q), int(560 * q)), ortho=.21, samples=n)
            else:
                z = .078 if name == '4_crescent' else 0
                shoot(f'{out}/{name}_open.png', (.140, -2, z), (.140, 0, z), (int(2560 * q), int((1100 if z else 560) * q)), ortho=.64, samples=n)
                shoot(f'{out}/{name}_close.png', (-.34, -.33, .17), (-.035, 0, -.004 if not z else .01), (int(1600 * q), int(1100 * q)), lens=78, samples=n)
        print('done', name, flush=True)


if __name__ == '__main__': main()

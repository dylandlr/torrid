"""The ice porter's thaw cart, modelled part by part. Metres, the cart's own frame as in Porter.inl: X right, Y towards the
tailboard (she pulls towards -Y), Z up, origin on the ground. Every part belongs to one bone (BONES), rigidly.

It keeps the old cart's footprint: X within .44, Y from -1.515 to .775, the bar at Y -1.5, Z .98.
"""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
import looks

TAU = math.tau
AXLE = Vector((0, .03, .42)); CRANK = Vector((0, -.52, 1.0)); LAY = Vector((.235, -.52, .535))
CRANK_R = .019; ROD = .13; HANG = .737; PIN = 1.0 - math.sqrt(ROD ** 2 - CRANK_R ** 2)
BLOCK = (.26, .338, .26); FLOOR = .652
CHEST = dict(x=.29, y0=-.235, y1=.475)
ICE = [(sx * .137, (CHEST['y0'] + .338 / 2 + .006) if k == 0 else (CHEST['y1'] - .338 / 2 - .006), FLOOR) for sx in (1, -1) for k in (0, 1)]
# bone: (parent, head, tail)
BONES = {
    'root': (None, (0, 0, 0), (0, .2, 0)), 'body': ('root', (0, .03, .6), (0, .23, .6)),
    'axle': ('root', tuple(AXLE), (.2, .03, .42)), 'wheel_r': ('root', (.405, .03, .42), (.55, .03, .42)), 'wheel_l': ('root', (-.405, .03, .42), (-.55, .03, .42)),
    'drum': ('root', (0, .03, .42), (0, .13, .42)), 'arbor': ('root', (.24, .03, .42), (.34, .03, .42)),
    'crank': ('body', tuple(CRANK), (.1, -.52, 1.0)), 'displacer': ('body', (0, -.52, .74), (0, -.52, .84)), 'piston': ('body', (-.105, -.52, .80), (-.105, -.52, .90)),
    'rod_d': ('displacer', (0, -.52, 1.0 - CRANK_R - ROD), (0, -.52, 1.0 - CRANK_R)), 'rod_p': ('piston', (-.105, -.52, PIN), (-.105, -.52 + CRANK_R, 1.0)),
    'lay': ('body', tuple(LAY), (.335, -.52, .535)), 'needle': ('body', (.27, -.742, .74), (.27, -.742, .79)),
    'legs': ('body', (0, -.60, .575), (0, -.60, .375)), 'brake': ('body', (.335, -.80, .665), (.335, -.80, .785)),
    'lantern': ('body', (-.272, HANG, .985), (-.272, HANG, .885)), 'tongs': ('body', (.195, HANG, .975), (.195, HANG, .875)), 'flask': ('body', (-.165, HANG, .945), (-.165, HANG, .845)),
    **{'ice_%d' % i: ('body', p, (p[0], p[1], p[2] + .1)) for i, p in enumerate(ICE)}}
PARTS = []


def add(name, bm, mat, bone, smooth=40, bevel=0, seg=2, at=None):
    """Turn bm into an object. smooth: the edge angle that stays sharp. bevel: width in metres."""
    if at is not None:
        bm.transform(at)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    me.materials.append(looks.get(mat)); o['bone'] = bone; PARTS.append(o)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if bevel:
        m = o.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(35); m.harden_normals = False
    n = o.modifiers.new('n', 'WEIGHTED_NORMAL'); n.keep_sharp = True
    me.set_sharp_from_angle(angle=math.radians(smooth))
    return o


def frame(z, x=None):
    z = Vector(z).normalized(); x = Vector(x) if x else (Vector((1, 0, 0)) if abs(z.x) < .9 else Vector((0, 1, 0)))
    y = z.cross(x).normalized(); x = y.cross(z)
    return Matrix((x, y, z)).transposed().to_4x4()


def place(c, z=(0, 0, 1), x=None):
    return Matrix.Translation(Vector(c)) @ frame(z, x)


def box(name, c, s, mat, bone='body', bevel=.004, at=None, seg=2):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.transform(Matrix.Diagonal((*s, 1)))
    return add(name, bm, mat, bone, bevel=bevel, seg=seg, at=(at or Matrix()) @ Matrix.Translation(c) if at else Matrix.Translation(c))


def lathe(name, prof, mat, bone='body', at=None, n=48, closed=False, smooth=35):
    """prof: (radius, height) pairs turned about Z"""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((0, 0, z))] if r < 1e-6 else [bm.verts.new((r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), z)) for i in range(n)])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for a, b in pairs:
        for i in range(n):
            j = (i + 1) % n
            q = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            q = [v for k, v in enumerate(q) if v not in q[:k]]
            if len(q) > 2:
                bm.faces.new(q)
    return add(name, bm, mat, bone, smooth=smooth, at=at)


def rod(name, a, b, r, mat, bone='body', n=16, r2=None, ends=.0015):
    a, b = Vector(a), Vector(b); L = (b - a).length; r2 = r if r2 is None else r2
    return lathe(name, [(0, 0), (r - ends, 0), (r, ends), (r2, L - ends), (r2 - ends, L), (0, L)], mat, bone, place(a, b - a), n)


def spline(pts, n):
    """Catmull-Rom through pts"""
    P = [Vector(p) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        for k in range(n):
            t = k / n; a, b, c, d = P[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-2]]


def sweep(name, path, sect, mat, bone='body', up=(0, 0, 1), scale=None, loop=False, smooth=40, bevel=0):
    """A closed 2D section (list of (u, v)) carried along path; u goes sideways, v goes up"""
    bm = bmesh.new(); rings = []; P = [Vector(p) for p in path]; N = len(P)
    for i, p in enumerate(P):
        t = (P[(i + 1) % N] - P[i - 1]) if loop else (P[min(i + 1, N - 1)] - P[max(i - 1, 0)]); t.normalize()
        s = t.cross(Vector(up)); s = s.normalized() if s.length > 1e-5 else Vector((1, 0, 0)); u = s.cross(t); k = scale(i / (N - 1)) if scale else 1
        rings.append([bm.verts.new(p + s * a * k + u * b * k) for a, b in sect])
    for a, b in list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if loop else []):
        for i in range(len(sect)):
            j = (i + 1) % len(sect); bm.faces.new((a[i], a[j], b[j], b[i]))
    if not loop:
        bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    return add(name, bm, mat, bone, smooth=smooth, bevel=bevel)


def circle(r, n=12, squash=1):
    return [(r * math.cos(TAU * i / n), r * squash * math.sin(TAU * i / n)) for i in range(n)]


def rect(w, h, c=.004):
    w, h = w / 2, h / 2
    return [(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c)]


def bolt(p, d, r=.007, mat='iron', bone='body'):
    h = r * .75
    lathe('bolt', [(r * 1.55, 0), (r * 1.55, h * .25), (r * 1.4, h * .32)], mat, bone, place(p, d), 14)
    lathe('nut', [(r, h * .25), (r, h * .9), (r * .85, h * 1.15), (0, h * 1.15)], mat, bone, place(p, d), 6, smooth=20)


def rivet(p, d, r=.0045, mat='brass', bone='body'):
    lathe('rivet', [(r * math.cos(a), r * .7 * math.sin(a)) for a in (0, .5, 1.0, math.pi / 2)], mat, bone, place(p, d), 8, smooth=80)


def gear(name, c, axis, teeth, r, w, mat, bone, hole=.3, spokes=5, tooth=.007):
    """A spur wheel with real teeth and, when it is big enough, cut-out spokes"""
    bm = bmesh.new(); prof = []
    for i in range(teeth):
        for f, d in ((-.30, -tooth), (-.16, tooth), (.16, tooth), (.30, -tooth)):
            a = TAU * (i + f) / teeth; prof.append(((r + d) * math.cos(a), (r + d) * math.sin(a)))
    inner = r - tooth * 2.6; n = len(prof); at = place(c, axis)
    def ring(R, z, m):
        return [bm.verts.new((R * math.cos(TAU * i / m), R * math.sin(TAU * i / m), z)) for i in range(m)]
    lay = []
    for z in (-w / 2, w / 2):
        o = [bm.verts.new((x, y, z)) for x, y in prof]; lay.append((o, ring(inner, z, n)))
    for (o, i_), flip in zip(lay, (0, 1)):
        for k in range(n):
            j = (k + 1) % n; bm.faces.new((o[k], o[j], i_[j], i_[k]))
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((lay[0][0][k], lay[0][0][j], lay[1][0][j], lay[1][0][k])); bm.faces.new((lay[0][1][k], lay[0][1][j], lay[1][1][j], lay[1][1][k]))
    add(name, bm, mat, bone, smooth=30, at=at)
    h = r * hole
    lathe(name + '_hub', [(h * .55, -w * .8), (h, -w * .8), (h, w * .8), (h * .55, w * .8)], mat, bone, at, 24, closed=True)
    for k in range(spokes):
        a = TAU * k / spokes; d = Vector((math.cos(a), math.sin(a), 0)); b = bmesh.new(); bmesh.ops.create_cube(b, size=1)
        for v in b.verts:
            q = v.co.copy(); wide = r * (.17 if q.x < 0 else .1); v.co = Vector(((h * .9 if q.x < 0 else inner + .001), q.y * wide, q.z * w * .62))
        add(name + '_spoke', b, mat, bone, bevel=.0012, at=at @ Matrix.Rotation(a, 4, 'Z'))


def chain(name, path, mat, bone, pitch=.0125, r=.0034):
    """Links along a closed path: plates in pairs with a roller between. The shape key `run` moves every link on by two, so
    playing it from 0 to 1 over and over makes the chain run."""
    P = [Vector(p) for p in path]; L = [0]
    for a, b in zip(P, P[1:] + P[:1]):
        L.append(L[-1] + (b - a).length)
    n = round(L[-1] / pitch / 2) * 2; X = Vector((1, 0, 0))

    def at(i):
        s = L[-1] * (i % n) / n; k = max(j for j in range(len(P)) if L[j] <= s); a, b = P[k], P[(k + 1) % len(P)]
        return a + (b - a) * ((s - L[k]) / max(1e-9, L[k + 1] - L[k]))

    def draw(step):
        V, F = [], []
        for i in range(n):
            a, b = at(i + step), at(i + 1 + step); d = (b - a).normalized(); u = d.cross(X); w = r * (1.35 if i % 2 else 1.85)
            for s in (-1, 1):
                o = len(V); V += [(a if e < 0 else b) + X * (s * w + t * .0005) + u * h * r * .9 + d * e * r * .8 for t in (-1, 1) for e, h in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                F += [[o + k for k in q] for q in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]
            o = len(V); V += [a + X * q * r * 1.5 + (d * math.cos(TAU * k / 8) + u * math.sin(TAU * k / 8)) * r * .7 for q in (-1, 1) for k in range(8)]
            F += [[o + k, o + (k + 1) % 8, o + 8 + (k + 1) % 8, o + 8 + k] for k in range(8)]
        return V, F
    V, F = draw(0); bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for f in F:
        bm.faces.new([vs[k] for k in f])
    o = add(name, bm, mat, bone, smooth=30); o.modifiers.clear(); o.shape_key_add(name='Basis'); k = o.shape_key_add(name='run_' + name[-1])
    for q, v in zip(k.data, draw(2)[0]):
        q.co = v
    return o


def loop_round(c0, r0, c1, r1, x):
    """A belt's path round two wheels in the YZ plane at x"""
    a, b = Vector((x, c0[1], c0[2])), Vector((x, c1[1], c1[2])); d = b - a; L = d.length; d /= L; u = Vector((1, 0, 0)).cross(d); t = math.asin((r0 - r1) / L); out = []
    for c, r, s0 in ((a, r0, 1), (b, r1, -1)):
        lo, hi = (math.pi / 2 - t, math.pi * 1.5 + t) if s0 > 0 else (-math.pi / 2 - (-t) * -1, math.pi / 2 - t)
        if s0 < 0:
            lo, hi = -math.pi / 2 + t, math.pi / 2 - t
        out += [c + (d * math.cos(lo + (hi - lo) * k / 14) + u * math.sin(lo + (hi - lo) * k / 14)) * r for k in range(15)]
    return out


# ------------------------------------------------------------------ the parts

def wheels():
    R = .42
    for s, b in ((1, 'wheel_r'), (-1, 'wheel_l')):
        at = place((s * .405, .03, .42), (s, 0, 0), (0, 1, 0))
        # rubber tyre let into an iron channel, ash felloes, twelve tapered spokes, a turned hub with a brass cap
        tread = [(R - .020 + .020 * math.cos(a), .0155 * math.sin(a)) for a in [math.pi * k / 10 - math.pi / 2 for k in range(11)]]
        lathe('tyre', [(R - .024, -.0155)] + tread + [(R - .024, .0155)], 'rubber', b, at, 96, closed=True, smooth=60)
        lathe('channel', [(R - .027, -.0185), (R - .013, -.0185), (R - .013, -.0158), (R - .0235, -.0158), (R - .0235, .0158), (R - .013, .0158), (R - .013, .0185), (R - .027, .0185)], 'iron', b, at, 96, closed=True)
        f = lathe('felloe', [(R - .062, -.0145), (R - .058, -.0175), (R - .0275, -.0175), (R - .0275, .0175), (R - .058, .0175), (R - .062, .0145)], 'ash', b, at, 96, closed=True)
        for k in range(12):
            a = TAU * (k + .5) / 12; d = Vector((math.cos(a), math.sin(a), 0))
            path = [d * r + Vector((0, 0, z)) for r, z in ((.045, -.001), (.09, -.001), (.2, 0), (.30, 0), (R - .058, 0))]
            sweep('spoke', [at @ p for p in path], circle(.0125, 10, .78), 'ash', b, up=at.to_3x3() @ Vector((0, 0, 1)), scale=lambda t: 1.12 - .42 * math.sin(min(1, t * 1.15) * math.pi / 2) + (.16 * max(0, t - .85) / .15))
            lathe('ferrule', [(.0105, 0), (.0125, 0), (.0125, .016), (.0105, .016)], 'brass', b, at @ Matrix.Translation(d * (R - .078)) @ frame(d), 14, closed=True)
        for k in range(6):                                                  # the joints of the felloes are strapped
            a = TAU * k / 6; m = at @ Matrix.Rotation(a, 4, 'Z')
            for z in (-1, 1):
                box('strap', (R - .045, 0, z * .0186), (.026, .06, .0024), 'iron', b, .0008, m)
                for y in (-.021, .021):
                    rivet(m @ Vector((R - .045, y, z * .0198)), m.to_3x3() @ Vector((0, 0, z)), .0036, 'iron', b)
        lathe('hub', [(.018, -.035), (.036, -.035), (.040, -.030), (.040, -.020), (.050, -.016), (.052, 0), (.050, .016), (.036, .020), (.034, .022), (.018, .022)], 'ash', b, at, 40, closed=True)
        for z, r in ((-.027, .0418), (-.017, .0508), (.0165, .0503)):
            lathe('hoop', [(r - .004, z - .003), (r, z - .003), (r + .0012, z), (r, z + .003), (r - .004, z + .003)], 'iron', b, at, 40, closed=True)
        lathe('cap', [(.030, .019), (.031, .022), (.031, .026), (.026, .030), (.016, .033), (.012, .0345), (0, .0345)], 'brass', b, at, 32)
        for k in range(6):
            a = TAU * k / 6; rivet(at @ Vector((.0265 * math.cos(a), .0265 * math.sin(a), .0285)), at.to_3x3() @ Vector((0, 0, 1)), .0028, 'iron', b)


def running():
    """Axle, leaf springs and the spring drum round the axle"""
    rod('axle', (-.375, .03, .42), (.375, .03, .42), .0135, 'steel', 'axle', 24)
    for s in (-1, 1):
        x = s * .30
        lathe('box', [(.0137, -.028), (.026, -.028), (.029, -.024), (.029, .024), (.026, .028), (.0137, .028)], 'brass', 'root', place((x, .03, .42), (1, 0, 0)), 28, closed=True)
        rod('oiler', (x, .03, .448), (x, .03, .466), .006, 'brass', 'root', 12); lathe('oilcap', [(.0085, 0), (.0085, .005), (.004, .008), (0, .008)], 'brass', 'root', place((x, .03, .466)), 16)
        for k, L in enumerate((.36, .29, .22, .15)):                         # four leaves, the long one on top with rolled eyes
            z0 = .487 - k * .0068
            path = [Vector((x, .03 + L * t, z0 + .068 * (L * t / .36) ** 2)) for t in [i / 14 - 1 for i in range(29)]]
            sweep('leaf', path, rect(.034, .0062, .001), 'spring', 'root', smooth=30)
        for e in (-1, 1):
            lathe('eye', [(.006, -.018), (.0125, -.018), (.0125, .018), (.006, .018)], 'spring', 'root', place((x, .03 + e * .366, .562), (1, 0, 0)), 20, closed=True)
            rod('pin', (x - .026, .03 + e * .366, .562), (x + .026, .03 + e * .366, .562), .0058, 'steel', 'body', 14)
            for q in (-1, 1):
                box('shackle', (x + q * .0215, .03 + e * .366, .572), (.005, .026, .046), 'iron', 'body', .0015)
        for y in (-.022, .022):                                             # U-bolts hold the leaves to the axle box
            path = [(x - .021, .03 + y, .508)] + [(x + .021 * math.cos(a), .03 + y, .432 + -.024 * math.sin(a)) for a in [math.pi - math.pi * k / 10 for k in range(11)]] + [(x + .021, .03 + y, .508)]
            sweep('ubolt', path, circle(.0036, 8), 'steel', 'root', up=(0, 1, 0))
        box('saddle', (x, .03, .497), (.052, .062, .006), 'iron', 'root', .0015)
        for q in (-1, 1):
            for y in (-.022, .022):
                bolt((x + q * .021, .03 + y, .500), (0, 0, 1), .0055, 'steel', 'root')
    # the drum: two brass cheeks on pillars, so the blue spring shows
    at = place((0, .03, .42), (1, 0, 0), (0, 1, 0)); rim = .118
    for z in (-.10, .10):
        lathe('cheek', [(.030, z - .004), (.052, z - .004), (.054, z - .002), (.054, z + .002), (.052, z + .004), (.030, z + .004)], 'brass', 'drum', at, 48, closed=True)
        lathe('ring', [(rim - .018, z - .004), (rim, z - .004), (rim + .002, z), (rim, z + .004), (rim - .018, z + .004)], 'brass', 'drum', at, 72, closed=True)
        for k in range(6):
            box('arm', (.078, 0, z), (.054, .016, .0062), 'brass', 'drum', .0015, at @ Matrix.Rotation(TAU * k / 6, 4, 'Z'))
    for k in range(12):
        a = TAU * (k + .5) / 12; p = Vector((math.cos(a), math.sin(a), 0)) * (rim - .009)
        rod('pillar', at @ (p + Vector((0, 0, -.098))), at @ (p + Vector((0, 0, .098))), .0045, 'brass', 'drum', 12)
        for z in (-1, 1):
            rivet(at @ (p + Vector((0, 0, z * .104))), (z, 0, 0), .0055, 'steel', 'drum')
    for z in (-.05, .05):                                                  # two mainsprings side by side
        path = []
        for i in range(18 * 9 + 1):
            t = i / 18; r = .036 + .0076 * t; path.append(at @ Vector((r * math.cos(t * TAU), r * math.sin(t * TAU), z)))
        ribbon('mainspring', path, .078, .0022, 'blued', 'drum')
    gear('ratchet', at @ Vector((0, 0, .118)), (1, 0, 0), 36, .098, .010, 'steel', 'drum', .36, 6, .0055)
    gear('sprocket', at @ Vector((0, 0, .255)), (1, 0, 0), 30, .066, .006, 'steel', 'arbor', .36, 5, .004)
    lathe('sleeve', [(.0137, .124), (.022, .124), (.022, .268), (.0137, .268)], 'brass', 'arbor', at, 28, closed=True)
    sweep('pawl', [(.118, .17, .548), (.118, .150, .500), (.118, .125, .468)], rect(.010, .014, .002), 'steel', 'body', up=(1, 0, 0)); rod('pawlpin', (.10, .17, .548), (.14, .17, .548), .006, 'brass', 'body', 14)
    box('pawlblock', (.118, .17, .565), (.05, .03, .026), 'iron', 'body', .003)


def ribbon(name, path, w, t, mat, bone):
    """A strip lying along X, w wide and t thick, wound along path in the YZ plane"""
    bm = bmesh.new(); rings = []; P = [Vector(p) for p in path]; c = AXLE
    for p in P:
        o = Vector((0, p.y - c.y, p.z - c.z)).normalized() * t / 2; x = Vector((w / 2, 0, 0)); rings.append([bm.verts.new(q) for q in (p - x - o, p + x - o, p + x + o, p - x + o)])
    for a, b in zip(rings, rings[1:]):
        for i in range(4):
            bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    return add(name, bm, mat, bone, smooth=50)


def bed():
    # two bent ash shafts, from the tailboard to the bar
    for s in (-1, 1):
        pts = spline([(s * .30, .705, .598), (s * .30, .3, .598), (s * .30, -.3, .598), (s * .30, -.62, .603), (s * .318, -.82, .652), (s * .362, -1.1, .80), (s * .398, -1.34, .925), (s * .405, -1.505, .98)], 10)
        sweep('shaft', pts, rect(.042, .05, .007), 'oak', 'body', scale=lambda t: 1 if t < .5 else 1 - .36 * (t - .5) / .5, smooth=30)
        for y in (.655, -.60):
            box('band', (s * .30, y, .598), (.048, .034, .056), 'iron', 'body', .002)
        lathe('ferrule', [(.017, 0), (.0215, 0), (.0225, .004), (.0225, .040), (.0215, .044), (.017, .044)], 'brass', 'body', place((s * .3985, -1.36, .932), Vector((s * .007, -.165, .055))), 24, closed=True)
        lathe('knuckle', [(0, -.022), (.018, -.022), (.022, -.018), (.022, .018), (.018, .022), (0, .022)], 'brass', 'body', place((s * .405, -1.4925, .98), (1, 0, 0)), 24)
        lathe('knob', [(.018, .0), (.0205, .004), (.0195, .009), (.012, .0125), (0, .0135)], 'brass', 'body', place((s * .4265, -1.4925, .98), (s, 0, 0)), 24)
    rod('bar', (-.39, -1.4925, .98), (.39, -1.4925, .98), .0155, 'ash', 'body', 24)
    for s in (-1, 1):                                                      # leather where her hands go
        helix = [Vector((s * (.195 + .165 * t), -1.4925 + .0168 * math.cos(TAU * 15 * t), .98 + .0168 * math.sin(TAU * 15 * t))) for t in [i / 150 for i in range(151)]]
        sweep('grip', helix, rect(.0125, .0032, .001), 'leather', 'body', up=(1, 0, 0), smooth=60)
        for x in (.19, .365):
            lathe('griptie', [(.0155, -.003), (.0195, -.003), (.0203, 0), (.0195, .003), (.0155, .003)], 'brass', 'body', place((s * x, -1.4925, .98), (1, 0, 0)), 24, closed=True)
    for y in (-.66, -.36, .09, .40, .675):
        box('cross', (0, y, .598), (.558, .046, .036), 'oak', 'body', .004)
    random.seed(4); y = -.715                                             # the deck: boards with gaps
    while y < .67:
        w = min(random.choice((.088, .094, .101)), (.705 - y) if y > .56 else 1); c = y + w / 2
        if not (-.60 < c < -.44):
            box('board', (random.uniform(-.0015, .0015), c, .6335 + random.uniform(-.0006, .0006)), (.655, w - .0035, .019), 'oak', 'body', .0025)
            for s in (-1, 1):
                for q in (-1, 1):
                    lathe('nail', [(.0045, 0), (.004, .0012), (0, .0016)], 'iron', 'body', place((s * .30, c + q * w * .28, .6431)), 8)
        else:                                                              # slots for the chain
            box('board', (-.05, c, .6335), (.51, w - .0035, .019), 'oak', 'body', .0025); box('board', (.30, c, .6335), (.055, w - .0035, .019), 'oak', 'body', .0025)
        y += w
    # tailboard: a frame, two panels and the porters' plate
    for s in (-1, 1):
        box('stile', (s * .312, .685, .765), (.036, .030, .285), 'oak', 'body', .004)
    box('rail', (0, .685, .660), (.59, .028, .040), 'oak', 'body', .004); box('rail', (0, .685, .900), (.66, .034, .034), 'oak', 'body', .006)
    box('panel', (0, .681, .775), (.59, .014, .215), 'paint', 'body', .002)
    for s in (-1, 1):
        for z in (.665, .76, .87):
            rivet((s * .312, .7002, z), (0, 1, 0), .0055, 'iron')
    plate = box('plate', (.012, .6905, .775), (.205, .005, .092), 'brass', 'body', .0015)
    for s in (-1, 1):
        for z in (-1, 1):
            rivet((.012 + s * .093, .693, .775 + z * .036), (0, 1, 0), .004, 'steel')
    word('THAW CART', (.012, .6938, .787), .029); word('ICE PORTERS OF VEY   No 4', (.012, .6938, .750), .0118)
    # props, on a hinge
    rod('legpin', (-.350, -.60, .573), (.350, -.60, .573), .009, 'steel', 'legs', 18)
    for s in (-1, 1):
        x = s * .336
        sweep('leg', spline([(x, -.60, .573), (x, -.612, .40), (x, -.640, .20), (x, -.655, .032)], 8), rect(.020, .026, .003), 'iron', 'legs', up=(0, 1, 0), scale=lambda t: 1.1 - .3 * t)
        lathe('foot', [(0, 0), (.030, 0), (.034, .004), (.033, .009), (.018, .018), (.013, .036), (0, .036)], 'iron', 'legs', place((x, -.655, .0)), 28)
        lathe('legeye', [(.0092, -.013), (.021, -.013), (.021, .013), (.0092, .013)], 'iron', 'legs', place((x, -.60, .573), (1, 0, 0)), 24, closed=True)
    rod('stretcher', (-.336, -.634, .245), (.336, -.634, .245), .007, 'iron', 'legs', 14)
    # brake: a lever by her right hand, a wire to the band on the drum
    box('brakefoot', (.335, -.80, .652), (.022, .05, .03), 'brass', 'body', .003); rod('brakepin', (.318, -.80, .665), (.356, -.80, .665), .0055, 'steel', 'body', 14)
    sweep('lever', spline([(.348, -.80, .665), (.352, -.83, .73), (.362, -.90, .80), (.372, -.955, .84)], 8), rect(.007, .016, .0015), 'steel', 'brake', up=(1, 0, 0))
    lathe('leverknob', [(0, -.002), (.007, 0), (.0135, .010), (.0135, .018), (.007, .027), (0, .028)], 'ebony', 'brake', place((.372, -.955, .84), (.03, -.17, .13)), 20)
    sweep('wire', spline([(.348, -.79, .680), (.338, -.70, .600), (.262, -.45, .565), (.13, -.10, .545), (.10, .0, .541)], 10), circle(.0021, 6), 'steel', 'body')


def word(text, p, size):
    cu = bpy.data.curves.new('word', 'FONT'); cu.body = text; cu.size = size; cu.extrude = .0009; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 3; cu.space_character = 1.12
    cu.font = bpy.data.fonts.load('/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf', check_existing=True)
    o = bpy.data.objects.new('t', cu); me = bpy.data.meshes.new_from_object(o); bm = bmesh.new(); bm.from_mesh(me)
    add('word', bm, 'black', 'body', at=place(p, (0, 1, 0), (-1, 0, 0)))


def chest():
    x, y0, y1 = CHEST['x'], CHEST['y0'], CHEST['y1']; t = .040; h = .205; zb = .643; m = (y0 + y1) / 2; L = y1 - y0
    for s in (-1, 1):
        for k in range(3):                                                # three painted planks a side
            box('side', (s * (x + t / 2 - .0005), m, zb + .034 + k * .0685), (t - .008, L + 2 * t - .004, .0665), 'paint', 'body', .003)
        for k, y in enumerate((y0 - t / 2, y1 + t / 2)):
            for j in range(3):
                box('end', (0, y, zb + .034 + j * .0685), (2 * x, t - .008, .0665), 'paint', 'body', .003) if s > 0 else None
        for y in (y0 - t / 2, y1 + t / 2):                                 # iron corners
            sy = -1 if y < m else 1
            box('corner', (s * (x + t - .0035), y - sy * .012, zb + h / 2), (.0035, .055, h + .004), 'iron', 'body', .001); box('corner', (s * (x + t / 2 - .012), y + sy * (t / 2 - .0035), zb + h / 2), (.060, .0035, h + .004), 'iron', 'body', .001)
            for z in (.03, .10, .17):
                rivet((s * (x + t - .0015), y - sy * .012, zb + z), (s, 0, 0), .0045, 'iron'); rivet((s * (x + t / 2 - .018), y + sy * (t / 2 - .0015), zb + z), (0, sy, 0), .0045, 'iron')
        # copper lining with a rolled lip
        box('lining', (s * (x - .0008), m, zb + h / 2 + .004), (.0016, L, h - .004), 'copper', 'body', 0)
        rod('lip', (s * (x + .010), y0 - .012, zb + h + .001), (s * (x + .010), y1 + .012, zb + h + .001), .0085, 'copper', 'body', 14)
    for y, s in ((y0, -1), (y1, 1)):
        box('lining', (0, y, zb + h / 2 + .004), (2 * x, .0016, h - .004), 'copper', 'body', 0); rod('lip', (-x - .010, y + s * .010, zb + h + .001), (x + .010, y + s * .010, zb + h + .001), .0085, 'copper', 'body', 14)
    for sx in (-1, 1):
        for y, s in ((y0, -1), (y1, 1)):
            lathe('lipball', [(.0086 * math.sin(a), -.0086 * math.cos(a)) for a in [math.pi * k / 8 for k in range(9)]], 'copper', 'body', place((sx * (x + .010), y + s * .010, zb + h + .001)), 14, smooth=80)
    box('coldplate', (0, m, zb + .003), (2 * x - .004, L - .004, .004), 'copper', 'body', 0)
    for k in range(13):                                                   # ribs that carry the ice and drain the melt
        box('rib', (-.27 + .045 * k, m, .6495), (.008, L - .03, .005), 'copper', 'body', .0012)
    # two thick copper bars take the cold forward to the engine's lower plate
    for s in (-1, 1):
        sweep('coldbar', spline([(s * .075, y0 + .02, .6475), (s * .075, y0 - .06, .6475), (s * .075, -.325, .6475), (s * .075, -.37, .6475)], 6), rect(.052, .009, .002), 'copper', 'body')
    # the drip: a pipe from the floor to the tail, over the flask
    sweep('drip', spline([(-.20, y1 - .03, .640), (-.20, y1 + .03, .612), (-.19, .58, .606), (-.14, .690, .606)], 8), circle(.0065, 10), 'copper', 'body')
    # sacking folded on the wall
    cloth()


def cloth():
    bm = bmesh.new(); nx, ny = 40, 22; V = {}; random.seed(9); ph = [random.uniform(0, TAU) for _ in range(6)]
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = i / nx, j / ny; y = .522 + .135 * v; x = -.27 + .45 * u; hump = .036 * math.sin(math.pi * v) ** .6
            fold = .0045 * math.sin(u * 19 + 3 * v + ph[0]) + .003 * math.sin(u * 37 - 6 * v + ph[1]) + .004 * math.sin(v * 21 + 2 * math.sin(5 * u + ph[2]))
            V[i, j] = bm.verts.new((x + .006 * math.sin(v * 9 + ph[3]) + .010 * math.sin(u * 3 + v * 4), y + .004 * math.sin(u * 14 + ph[4]), .6448 + max(0, hump + fold * min(1, 4 * v * (1 - v) + .25)) + .0018))
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]))
    o = add('sacking', bm, 'sack', 'body', smooth=80)
    s = o.modifiers.new('t', 'SOLIDIFY'); s.thickness = .0025; s.offset = -1


def engine():
    c = Vector((0, -.52, 0)); at = place((0, -.52, .645)); R = .168
    # cold plate, glass-and-cork wall, hot plate with fins to take the street's heat
    lathe('cold', [(0, 0), (R + .014, 0), (R + .016, .002), (R + .016, .010), (R + .014, .012), (0, .012)], 'copper', 'body', at, 64)
    lathe('wall', [(R - .003, .012), (R, .012), (R, .078), (R - .003, .078)], 'glass', 'body', at, 64, closed=True)
    lathe('hot', [(0, .078), (R + .014, .078), (R + .016, .080), (R + .016, .088), (R + .014, .090), (.03, .090), (.026, .094), (0, .094)], 'soot', 'body', at, 64)
    for k in range(9):
        a = TAU * (k + .5) / 9; p = Vector((math.cos(a), math.sin(a), 0)) * (R + .006)
        rod('tie', at @ (p + Vector((0, 0, .010))), at @ (p + Vector((0, 0, .082))), .0032, 'brass', 'body', 10); bolt(at @ (p + Vector((0, 0, .090))), (0, 0, 1), .0048, 'brass')
    for k in range(40):
        a = TAU * k / 40; d = Vector((math.cos(a), math.sin(a), 0))
        if min((d * q - Vector((-.105, 0, 0))).length for q in (.085, .1, .118, .135, .151)) > .046:
            b = bmesh.new(); bmesh.ops.create_cube(b, size=1); b.transform(Matrix.Diagonal((.066, .0022, .020, 1)))
            add('fin', b, 'soot', 'body', bevel=.0006, seg=1, at=at @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((.118, 0, .099)))
    lathe('displacer', [(0, -.012), (R - .012, -.012), (R - .010, -.010), (R - .010, .010), (R - .012, .012), (0, .012)], 'cork', 'displacer', place((0, -.52, .6715)), 64)          # at rest its crank points down, so it lies low
    rod('drod', (0, -.52, .680), (0, -.52, 1.0 - CRANK_R - ROD + .001), .0038, 'steel', 'displacer', 12)
    lathe('gland', [(.0042, 0), (.017, 0), (.017, .006), (.011, .009), (.011, .022), (.0095, .026), (.0042, .026)], 'brass', 'body', place((0, -.52, .738)), 28, closed=True)
    # power cylinder
    p = Vector((-.105, -.52, .735))
    lathe('cylinder', [(.0262, 0), (.040, 0), (.040, .006), (.031, .008), (.031, .070), (.036, .072), (.036, .078), (.0262, .078)], 'brass', 'body', place(p), 40, closed=True)
    for k in range(6):
        lathe('cooling', [(.0305, .014 + k * .009), (.037, .0145 + k * .009), (.037, .0165 + k * .009), (.0305, .017 + k * .009)], 'brass', 'body', place(p), 36, closed=True)
    lathe('piston', [(0, .030), (.0258, .030), (.0258, .060), (.022, .063), (.007, .063), (.007, .118), (0, .118)], 'steel', 'piston', place((p.x, p.y, .735)), 32)
    # crank and the two rods: the piston's crank stands a quarter turn ahead of the displacer's
    y, z = CRANK.y, CRANK.z
    for a, b in ((-.150, -.118), (-.092, -.012), (.012, .245)):
        rod('shaft', (a, y, z), (b, y, z), .0062, 'steel', 'crank', 16)
    for x0, off in ((-.105, (1, 0)), (0, (0, -1))):
        dy, dz = off[0] * CRANK_R, off[1] * CRANK_R
        rod('crankpin', (x0 - .0165, y + dy, z + dz), (x0 + .0165, y + dy, z + dz), .0048, 'steel', 'crank', 14)
        for q in (-1, 1):
            d = Vector((0, dy, dz)); w = place(Vector((x0 + q * .0140, y, z)), (1, 0, 0), d)
            box('web', (.002, 0, 0), (.058, .017, .0048), 'steel', 'crank', .002, w); lathe('weight', [(0, -.0026), (.0175, -.0026), (.0175, .0026), (0, .0026)], 'steel', 'crank', w @ Matrix.Translation((-.024, 0, 0)), 28)
    for bone, x0, lo in (('rod_d', 0, (0, y, z - CRANK_R - ROD)), ('rod_p', -.105, (-.105, y, PIN))):
        lo = Vector(lo); hi = Vector((-.105, y + CRANK_R, z)) if bone == 'rod_p' else Vector((0, y, z - CRANK_R))
        sweep('conrod', [lo, lo + (hi - lo) * .5, hi], rect(.006, .0095, .0015), 'brass', bone, up=(0, 1, 0))
        for q, r in ((lo, .0085), (hi, .0105)):
            lathe('end', [(.0046, -.0055), (r, -.0055), (r, .0055), (.0046, .0055)], 'brass', bone, place(q, (1, 0, 0)), 22, closed=True)
        rod('gudgeon', lo - Vector((.011, 0, 0)), lo + Vector((.011, 0, 0)), .0044, 'steel', 'displacer' if bone == 'rod_d' else 'piston', 12)
        for q in (-1, 1):
            box('fork', lo + Vector((q * .0088, 0, -.007)), (.0035, .013, .028), 'steel', 'displacer' if bone == 'rod_d' else 'piston', .001)
        box('forkfoot', lo + Vector((0, 0, -.0215)), (.021, .013, .005), 'steel', 'displacer' if bone == 'rod_d' else 'piston', .001)
    # A frames
    for x in (-.150, .058, .205):
        for s in (-1, 1):
            sweep('aframe', spline([(x, y + s * .115, .757), (x, y + s * .078, .80), (x, y + s * .030, .92), (x, y + s * .0135, .985)], 6), rect(.009, .013, .002), 'enamel', 'body', up=(1, 0, 0)) if x < .2 else None
        if x < .2:
            box('foot', (x, y, .7585), (.018, .262, .008), 'enamel', 'body', .002); sweep('tiebar', [(x, y - .052, .855), (x, y, .855), (x, y + .052, .855)], rect(.006, .010, .001), 'enamel', 'body', up=(1, 0, 0))
        else:
            sweep('aframe', spline([(.205, y - .03, .646), (.200, y - .02, .80), (.198, y - .004, .92), (.198, y, .985)], 8), rect(.009, .016, .002), 'enamel', 'body', up=(1, 0, 0))
        X = x if x < .2 else .198
        lathe('bearing', [(.0065, -.009), (.0135, -.009), (.0155, -.007), (.0155, .007), (.0135, .009), (.0065, .009)], 'brass', 'body', place((X, y, z), (1, 0, 0)), 26, closed=True)
        lathe('oil', [(.003, 0), (.006, .002), (.0065, .009), (.004, .012), (0, .012)], 'brass', 'body', place((X, y, z + .0145)), 14)
    # flywheel
    f = place((.130, y, z), (1, 0, 0), (0, 1, 0)); Rf = .138
    lathe('flyrim', [(Rf - .020, -.0095), (Rf - .003, -.0115), (Rf, -.008), (Rf, .008), (Rf - .003, .0115), (Rf - .020, .0095)], 'enamelred', 'crank', f, 80, closed=True)
    lathe('flyband', [(Rf - .001, -.0068), (Rf + .0012, -.0062), (Rf + .0012, .0062), (Rf - .001, .0068)], 'brass', 'crank', f, 80, closed=True)
    lathe('flyhub', [(.0062, -.016), (.019, -.016), (.022, -.012), (.022, .012), (.019, .016), (.0062, .016)], 'enamelred', 'crank', f, 32, closed=True)
    for k in range(6):
        a = TAU * k / 6; t = lambda r, w: f @ (Matrix.Rotation(a, 3, 'Z') @ Vector((r, w, 0)))
        sweep('flyspoke', [t(.019, 0), t(.05, .010), t(.085, .010), t(Rf - .017, 0)], circle(.0058, 10, .8), 'enamelred', 'crank', up=(1, 0, 0), scale=lambda q: 1.15 - .3 * q)
    # down to the drum: crank pinion, first chain, layshaft, second chain
    gear('pinion', (.235, y, z), (1, 0, 0), 12, .020, .006, 'steel', 'crank', .55, 0, .0035)
    gear('laywheel', (.235, y, LAY.z), (1, 0, 0), 26, .046, .006, 'brass', 'lay', .34, 5, .0035)
    rod('layshaft', (.19, y, LAY.z), (.300, y, LAY.z), .0065, 'steel', 'lay', 14)
    for x in (.200, .285):
        box('hanger', (x, y, .558), (.010, .034, .072), 'iron', 'body', .002)
    gear('laypinion', (.255, y, LAY.z), (1, 0, 0), 14, .024, .006, 'steel', 'lay', .5, 0, .0035)
    chain('chain_a', loop_round((0, y, z), .0205, (0, y, LAY.z), .0465, .235), 'steel', 'body', .0118, .0030)
    chain('chain_b', loop_round((0, y, LAY.z), .0245, (0, AXLE.y, AXLE.z), .0665, .255), 'steel', 'body', .0125, .0032)
    # Pressure and spring gauges, on a brass board that faces her
    box('board', (.27, -.722, .735), (.105, .012, .125), 'ebony', 'body', .006); box('boardfoot', (.27, -.715, .660), (.05, .03, .03), 'brass', 'body', .003)
    g = place((.27, -.728, .74), (0, -1, 0), (1, 0, 0))
    lathe('bezel', [(.034, 0), (.043, 0), (.045, .004), (.043, .015), (.038, .017), (.036, .013)], 'brass', 'body', g, 48, closed=True); lathe('dial', [(0, .003), (.0365, .003)], 'dial', 'body', g, 48)
    for k in range(13):
        a = math.radians(225 - 270 * k / 12); L = .008 if k % 3 == 0 else .005
        box('mark', (.031 - L / 2, 0, .0036), (L, .0016 if k % 3 == 0 else .0009, .0008), 'red' if k < 2 else 'black', 'body', 0, g @ Matrix.Rotation(a, 4, 'Z'))
    n = bmesh.new()
    for q in ((-.0016, -.008), (.0016, -.008), (.0005, .027), (-.0005, .027)):
        n.verts.new((q[0], q[1], 0))
    n.verts.ensure_lookup_table(); fa = n.faces.new(n.verts[:]); ex = bmesh.ops.extrude_face_region(n, geom=[fa]); bmesh.ops.translate(n, verts=[v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, .0009))
    add('needle', n, 'black', 'needle', at=g @ Matrix.Translation((0, 0, .008))); lathe('needlehub', [(0, .0075), (.0042, .0075), (.0042, .0105), (0, .0112)], 'brass', 'needle', g, 16)
    lathe('crystal', [(.0365, .0135), (.02, .0155), (0, .0162)], 'pane', 'body', g, 40, smooth=80)


def loads():
    for i, (x, y, z) in enumerate(ICE):                                   # sawn ice, each block with its own chips
        random.seed(20 + i); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=7, use_grid_fill=True)
        for v in bm.verts:
            c = v.co.copy(); edge = sum(abs(abs(k) - .5) < 1e-4 for k in c); v.co = Vector((c.x * BLOCK[0], c.y * BLOCK[1], c.z * BLOCK[2]))
            if edge >= 2:
                v.co *= 1 - random.uniform(.004, .018) * (1.4 if edge == 3 else 1)
            elif edge == 1:
                k = max(range(3), key=lambda a: abs(c[a])); v.co[k] *= 1 - random.uniform(0, .008)
        o = add('ice_%d' % i, bm, 'ice', 'ice_%d' % i, smooth=60, at=Matrix.Translation((x, y, z + BLOCK[2] / 2)))
        o.modifiers.clear(); m = o.modifiers.new('b', 'BEVEL'); m.width = .004; m.segments = 2; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(50)
        # the strap she lifts it by
        w, d, h = BLOCK[0] / 2 + .0035, .024, BLOCK[2] / 2 + .0035; zc = z + BLOCK[2] / 2
        loop = [(-w + .012, -h), (w - .012, -h), (w, -h + .012), (w, h - .012), (w - .012, h), (-w + .012, h), (-w, h - .012), (-w, -h + .012)]
        sweep('strap_%d' % i, [(x + a, y + .02, zc + b) for a, b in loop], [(-.0015, -.015), (.0015, -.015), (.0015, .015), (-.0015, .015)], 'leather', 'ice_%d' % i, up=(0, 1, 0), loop=True)
        lathe('buckle', [(.009, -.0025), (.013, -.0025), (.013, .0025), (.009, .0025)], 'brass', 'ice_%d' % i, place((x + (.03 if i % 2 else -.02), y + .02, zc + h + .0035)), 20, closed=True)
    # three hooks on the tail rail, and what swings from them: lantern, tongs, and the flask that takes the melt
    for x, z in ((-.272, .985), (.195, .975), (-.165, .945)):
        sweep('hook', spline([(x, .700, .900), (x, .703, z - .010), (x, .715, z + .010), (x, .730, z + .006), (x, HANG, z - .0035)], 6), circle(.0034, 8), 'iron', 'body', up=(1, 0, 0))

    def ring(x, z, r, mat, bone):
        lathe('ring', [(r + .0021 * math.cos(a), .0021 * math.sin(a)) for a in [TAU * k / 8 for k in range(8)]], mat, bone, place((x, HANG, z - r), (1, 0, 0)), 20, closed=True)
    X, Y, Z = .195, HANG, .975; ring(X, Z, .013, 'iron', 'tongs')
    for s in (-1, 1):
        sweep('tong', spline([(X, Y + s * .003, Z - .026), (X + s * .036, Y + s * .003, Z - .055), (X + s * .012, Y + s * .003, Z - .105), (X - s * .058, Y + s * .003, Z - .165), (X - s * .068, Y, Z - .235), (X - s * .036, Y, Z - .275)], 8), circle(.0052, 10), 'iron', 'tongs', up=(0, 1, 0), scale=lambda t: 1 if t < .85 else 1 - (t - .85) * 4.5)
    lathe('tongpin', [(0, -.0095), (.009, -.0095), (.009, .0095), (0, .0095)], 'brass', 'tongs', place((X, Y, Z - .112), (0, 1, 0)), 18)
    # flask
    X, Z = -.165, .945; ring(X, Z, .010, 'brass', 'flask'); f = place((X, Y, Z - .185)) @ Matrix.Diagonal((1, .52, 1, 1))
    lathe('flask', [(0, 0), (.044, 0), (.049, .004), (.051, .03), (.051, .085), (.047, .110), (.030, .130), (.015, .138), (.013, .142), (.013, .150), (0, .150)], 'copper', 'flask', f, 48, smooth=50)
    for z in (.018, .098):
        lathe('hoop', [(.0505, z - .004), (.0525, z - .003), (.0525, z + .003), (.0505, z + .004)], 'brass', 'flask', f, 48, closed=True)
    lathe('stopper', [(0, .150), (.0125, .150), (.0125, .158), (.008, .164), (0, .164)], 'brass', 'flask', place((X, Y, Z - .185)), 20)
    lathe('tube', [(.0022, .018), (.0038, .018), (.0038, .098), (.0022, .098)], 'pane', 'flask', place((X, Y + .0305, Z - .185)), 14, closed=True); rod('level', (X, Y + .0305, Z - .166), (X, Y + .0305, Z - .128), .0021, 'water', 'flask', 10)
    for k in range(9):
        box('mark', (X + .010, Y + .0266, Z - .164 + k * .0085), (.010 if k % 4 == 0 else .006, .0006, .0008), 'black', 'flask', 0)
    # lantern
    X, Z = -.272, .985; ring(X, Z, .011, 'brass', 'lantern'); L = place((X, Y, Z - .172)) @ Matrix.Scale(1.5, 4)
    lathe('lampbase', [(0, 0), (.020, 0), (.0225, .003), (.0225, .010), (.019, .014), (0, .014)], 'brass', 'lantern', L, 32)
    lathe('lampglass', [(.0165, .014), (.0205, .026), (.0195, .044), (.014, .052)], 'pane', 'lantern', L, 28, smooth=80)
    lathe('flame', [(0, .016), (.0045, .020), (.0055, .026), (.003, .036), (0, .043)], 'flame', 'lantern', L, 12, smooth=80)
    lathe('lamptop', [(.015, .052), (.0205, .053), (.018, .060), (.009, .068), (.006, .074), (.003, .080), (.003, .098), (0, .099)], 'brass', 'lantern', L, 28)
    for k in range(4):
        a = TAU * (k + .5) / 4; rod('cage', L @ Vector((.0215 * math.cos(a), .0215 * math.sin(a), .010)), L @ Vector((.0195 * math.cos(a), .0195 * math.sin(a), .056)), .0018, 'brass', 'lantern', 6)
    # the docket satchel lies on the deck beside the engine
    q = Matrix.Translation((-.258, -.655, .667)) @ Matrix.Rotation(.12, 4, 'Z')
    box('satchel', (0, 0, 0), (.110, .080, .046), 'leather', 'body', .012, q, 3); box('flap', (0, -.012, .006), (.116, .066, .046), 'leather', 'body', .011, q, 3)
    box('satchelstrap', (0, -.004, .003), (.018, .088, .054), 'leather', 'body', .003, q); lathe('satchelbuckle', [(.0085, 0), (.013, 0), (.013, .002), (.0085, .002)], 'brass', 'body', q @ Matrix.Translation((0, -.020, .0300)), 4, closed=True)


def build():
    PARTS.clear(); wheels(); running(); bed(); chest(); engine(); loads()
    return PARTS

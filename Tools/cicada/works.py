"""The cicada's exact parts: steam muscles, valve, pipes, glass, water, iris and vocal folds.

Everything is a named object with a pivot, so build.py can rig it. Same units as build.py.
"""
import math
import bmesh, bpy
from mathutils import Matrix, Vector as V

COLOURS = {      # base colour, metallic, roughness, see-through
    "Brass": ((.42, .27, .10), 1, .34, 0), "Copper": ((.62, .27, .15), 1, .30, 0), "Steel": ((.42, .43, .45), 1, .28, 0),
    "Braid": ((.30, .30, .31), 1, .42, 0), "Silver": ((.80, .79, .75), 1, .18, 0), "Fold": ((.80, .62, .46), 0, .45, 0),
    "Leather": ((.16, .07, .035), 0, .6, 0), "AmberGlass": ((1, .80, .48), 0, .04, .85), "ClearGlass": ((.86, .97, .93), 0, .03, .92),
    "Water": ((.95, .50, .12), 0, .02, .6), "Honey": ((1, .52, .10), 0, .06, .35), "Mica": ((.90, .82, .66), 0, .12, .6)}
TAU = 2 * math.pi


def paint(name):
    m = bpy.data.materials.get("M_Cicada_" + name)
    if m:
        return m
    m = bpy.data.materials.new("M_Cicada_" + name)
    m.use_nodes = True
    colour, metal, rough, clear = COLOURS[name]
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    if name == "Honey":      # a warm glow behind the lens
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (1, .42, .06, 1), .9
    if clear:
        b.inputs["Transmission Weight"].default_value = 1
        b.inputs["IOR"].default_value = 1.33 if name == "Water" else 1.12      # thin glass bends light less than a solid block
    return m


def mesh(name, verts, faces, colour, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(paint(colour))
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    if smooth:
        me.set_sharp_from_angle(angle=math.radians(38))
    return me


def basis(axis, up=V((0, 0, 1))):
    a = V(axis).normalized()
    if abs(a.dot(up)) > .95:
        up = V((1, 0, 0))
    u = (up - a * a.dot(up)).normalized()
    return u, a.cross(u), a


def lathe(name, origin, axis, profile, colour, around=32, relief=None):
    """Spin (distance along the axis, radius) points; relief(t, angle) adds height."""
    u, w, a = basis(axis)
    verts, faces = [], []
    for i, (s, r) in enumerate(profile):
        for k in range(around):
            t = TAU * k / around
            q = r + (relief(i / (len(profile) - 1), t) if relief else 0)
            verts.append(V(origin) + a * s + (u * math.cos(t) + w * math.sin(t)) * q)
    for i in range(len(profile) - 1):
        for k in range(around):
            j = (k + 1) % around
            faces.append((i * around + k, i * around + j, (i + 1) * around + j, (i + 1) * around + k))
    for i in (0, len(profile) - 1):
        if profile[i][1] > 1e-4:
            faces.append(tuple(i * around + k for k in range(around)))
    return mesh(name, verts, faces, colour)


def pipe(name, points, radius, colour, around=10, smooth=6):
    p = [V(q) for q in points]
    if smooth and len(p) > 2:
        line = []
        for i in range(len(p) - 1):
            a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
            for k in range(smooth):
                t = k / smooth
                line.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        p = line + [p[-1]]
    verts, faces, up = [], [], None
    for i, q in enumerate(p):
        way = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
        up = (up - way * way.dot(up)).normalized() if up else basis(way)[0]
        side = way.cross(up)
        verts += [q + (up * math.cos(TAU * k / around) + side * math.sin(TAU * k / around)) * radius for k in range(around)]
    for i in range(len(p) - 1):
        faces += [(i * around + k, i * around + (k + 1) % around, (i + 1) * around + (k + 1) % around, (i + 1) * around + k) for k in range(around)]
    faces += [tuple(range(around)), tuple((len(p) - 1) * around + k for k in range(around))]
    return mesh(name, verts, faces, colour)


def join(name, parts):
    bm = bmesh.new()
    mats = []
    for me in parts:
        slot = me.materials[0]
        if slot not in mats:
            mats.append(slot)
        start = len(bm.faces)
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[start:]:
            f.material_index = mats.index(slot)
        bpy.data.meshes.remove(me)
    out = bpy.data.meshes.new(name)
    bm.to_mesh(out); bm.free()
    for m in mats:
        out.materials.append(m)
    return out


def ball(name, at, r, colour, squash=1, axis=(0, 0, 1)):
    n = 10
    return lathe(name, at, axis, [(-math.cos(math.pi * i / n) * r * squash, max(math.sin(math.pi * i / n) * r, 0)) for i in range(n + 1)], colour, 20)


def muscle(name, a, b, fat, cap=.75):
    """A braided sleeve between two brass ends. Drawn half full; the rig stretches it."""
    a, b = V(a), V(b)
    long = (b - a).length
    inner = long - 2 * cap
    n, around = 44, 48

    def weave(t, angle):
        s = math.sin(t * math.pi)
        turns = 5.5
        return .055 * fat * s * (abs(math.sin(8 * angle + turns * TAU * t)) + abs(math.sin(8 * angle - turns * TAU * t)))
    body = [(cap + inner * i / n, fat * (.55 + .45 * math.sin(math.pi * i / n) ** .8)) for i in range(n + 1)]
    r = fat * .62
    ends = [(0, r * .6), (.08, r), (cap * .75, r * 1.04), (cap * .8, r * 1.16), (cap * 1.1, r * 1.16), (cap * 1.15, r * .9)]
    return join(name, [lathe("s", a, b - a, body, "Braid", around, weave),
                       lathe("c", a, b - a, ends, "Brass", 24), lathe("d", b, a - b, ends, "Brass", 24)])


def eye(label, add, at, gaze, r=2.25):
    """Stepped lighthouse glass, eight iris blades, a honey lens and a little water."""
    u, w, g = basis(gaze)

    def put(x, y, z):
        return V(at) + u * y + w * x + g * z
    rings = 5
    steps = []
    for i in range(rings):      # each prism ring leans the same way and drops back, as in a lighthouse lens
        out, inn = r * (1 - i / (rings + 1)), r * (1 - (i + 1) / (rings + 1))
        base = .12 + .10 * i
        steps += [(base, out), (base + .20, out - .01), (base + .30, inn + .05)]
    steps += [(.78, r / (rings + 1)), (.88, r / (rings + 1) * .6), (.92, 0)]
    out = [add("eye_glass_" + label, lathe("g", at, g, [(-.05, r)] + steps, "ClearGlass", 40), at)]
    out.append(add("eye_lens_" + label, ball("h", V(at) - g * 1.25, 1.15, "Honey", .55, g), at))
    blades = 8
    ring, wide, reach = r * .74, .42, 2.1
    for k in range(blades):
        turn = TAU * k / blades
        verts, faces, n = [], [], 14
        for i in range(n + 1):
            t = turn + reach * i / n
            lean = .52 * (i / n) ** 1.3      # half closed at rest
            half = wide * (1 - .9 * (i / n) ** 2.2)
            for rad in (ring + half - lean, ring - half - lean):
                for deep in (0, .035):
                    verts.append(put(math.cos(t) * rad, math.sin(t) * rad, -.42 - .045 * k / blades - deep - .10 * i / n))
        for i in range(n):
            q = i * 4
            faces += [(q, q + 2, q + 6, q + 4), (q + 1, q + 5, q + 7, q + 3), (q, q + 4, q + 5, q + 1), (q + 2, q + 3, q + 7, q + 6)]
        faces += [(0, 1, 3, 2), (n * 4, n * 4 + 2, n * 4 + 3, n * 4 + 1)]
        out.append(add(f"iris_{label}_{k}", mesh("b", verts, faces, "Steel"), put(math.cos(turn) * ring, math.sin(turn) * ring, -.42), g))
    level, n = -.6 * r, 20
    a0 = math.asin(-level / r)
    arc = [(math.cos(math.pi + a0 + (math.pi - 2 * a0) * i / n) * r * .97, math.sin(math.pi + a0 + (math.pi - 2 * a0) * i / n) * r * .97) for i in range(n + 1)]
    verts = [put(x, y, z) for z in (-.22, .10) for x, y in arc]
    m = n + 1
    faces = [tuple(range(m)), tuple(range(m, 2 * m))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)]
    out.append(add("eye_water_" + label, mesh("w", verts, faces, "Water"), at))
    return out


def folds(add, at, normal, r=1.38):
    """Two pale sheets sealed to the ring all the way round, meeting at a narrow slit."""
    u, w, g = basis(normal)
    for label, side in (("L", 1), ("R", -1)):
        verts, faces, rows, cols = [], [], 14, 8
        for i in range(rows + 1):
            y = math.cos(math.pi * i / rows) * r
            edge = math.sqrt(max(r * r - y * y, 0))
            slit = .05 * (1 - (y / r) ** 2)
            for back in (0, 1):
                for k in range(cols + 1):
                    x = slit + (edge - slit) * k / cols if edge > slit else edge
                    lip = (1 - k / cols) ** 2 * .30 * (1 - (y / r) ** 2)      # thick rounded edge at the slit
                    deep = lip if not back else -.10 - lip * .5
                    verts.append(V(at) + w * side * x + u * y + g * deep)
        c = cols + 1
        for i in range(rows):
            for k in range(cols):
                for back in (0, 1):
                    q = (i * 2 + back) * c + k
                    faces.append((q, q + 1, q + 1 + 2 * c, q + 2 * c))
            q = i * 2 * c
            faces.append((q, q + 2 * c, q + 3 * c, q + c))
        add("fold_" + label, mesh("f", verts, faces, "Fold"), V(at) + w * side * r, u)
    # Horn rockers that swing the folds open and shut
    for label, side in (("L", 1), ("R", -1)):
        p = V(at) - g * .25 - u * r * .95 + w * side * .35
        add("rocker_" + label, join("k", [ball("k", p, .24, "Honey"), pipe("k", [p, p - g * .5 + w * side * .35], .07, "Steel", 8, 0)]), p, g)


def profile(ob, start, stop, count, keep=.97):
    """Outer radius of a round piece along X, as (x, radius)."""
    step = (stop - start) / count
    high = [0.] * (count + 1)
    for v in ob.data.vertices:
        i = round((v.co.x - start) / step)
        if 0 <= i <= count:
            high[i] = max(high[i], math.hypot(v.co.y, v.co.z))
    return [(start + i * step, r * keep) for i, r in enumerate(high)]


def cut(me, point, normal):
    bm = bmesh.new(); bm.from_mesh(me)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    done = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=point, plane_no=normal, clear_outer=True)
    edges = [e for e in done["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    bmesh.ops.holes_fill(bm, edges=edges)
    bm.to_mesh(me); bm.free()
    return me

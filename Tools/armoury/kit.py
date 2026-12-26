"""Small modelling kit for the armoury. Units in are millimetres, meshes are metres.
Axes: X down the barrel, Y to the shooter's left, Z up."""
import bpy, bmesh
from math import pi, sin, cos, tau
from mathutils import Vector, Matrix

MM = 0.001


def material(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    build(nt, b)
    return m


def finish(name, bm, mat, bone='frame', smooth=40, bevel=0.0, seg=2, mats=None):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for v in bm.verts: v.co *= MM
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    for x in ([mat] if mats is None else mats): me.materials.append(bpy.data.materials[x])
    if bevel:
        d = o.modifiers.new('Bevel', 'BEVEL'); d.width = bevel * MM; d.segments = seg
        d.limit_method = 'ANGLE'; d.angle_limit = 0.6; d.harden_normals = False
    bpy.context.view_layer.objects.active = o
    for q in bpy.context.selected_objects: q.select_set(False)
    o.select_set(True)
    if bevel: bpy.ops.object.modifier_apply(modifier='Bevel')
    bpy.ops.object.shade_smooth_by_angle(angle=smooth * pi / 180)
    o['bone'] = bone
    return o


def basis(axis):
    a = Vector(axis).normalized()
    u = a.cross(Vector((0, 0, 1)) if abs(a.z) < .9 else Vector((0, 1, 0))).normalized()
    return a, u, a.cross(u)


def lathe(name, pts, mat, at=(0, 0, 0), axis=(1, 0, 0), n=48, flute=None, **k):
    """Turn (distance along axis, radius) pairs. A radius of 0 closes to a point."""
    a, u, w = basis(axis); c = Vector(at); bm = bmesh.new(); rings = []
    for d, r in pts:
        if r <= 1e-6: rings.append([bm.verts.new(c + a * d)]); continue
        ring = []
        for i in range(n):
            t = tau * i / n
            rr = r * (flute(d, t) if flute else 1)
            ring.append(bm.verts.new(c + a * d + (u * cos(t) + w * sin(t)) * rr))
        rings.append(ring)
    for p, q in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            f = [p[i % len(p)], p[j % len(p)], q[j % len(q)], q[i % len(q)]]
            f = list(dict.fromkeys(f))
            if len(f) > 2:
                try: bm.faces.new(f)
                except ValueError: pass
    for ring in (rings[0], rings[-1]):
        if len(ring) > 1 and k.get('cap', True):
            try: bm.faces.new(ring)
            except ValueError: pass
    k.pop('cap', None)
    return finish(name, bm, mat, **k)


def tube(name, path, r, mat, n=12, closed=False, **k):
    """Sweep a circle. r may be a number or one radius per point."""
    P = [Vector(p) for p in path]; bm = bmesh.new(); rings = []; up = None
    for i, p in enumerate(P):
        a = P[(i + 1) % len(P)] if (closed or i + 1 < len(P)) else P[i]
        b = P[i - 1] if (closed or i) else P[0]
        t = (a - b).normalized()
        if up is None: up = basis(t)[1]
        up = (up - t * up.dot(t)).normalized(); w = t.cross(up)
        rr = r[i] if isinstance(r, (list, tuple)) else r
        rings.append([bm.verts.new(p + (up * cos(tau * j / n) + w * sin(tau * j / n)) * rr) for j in range(n)])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for p, q in pairs:
        for i in range(n): bm.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
    if not closed: bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    return finish(name, bm, mat, **k)


def plate(name, outline, thick, mat, at=(0, 0, 0), u=(1, 0, 0), v=(0, 0, 1), holes=(), swell=None, **k):
    """Extrude an outline given in the u, v plane, centred on its thickness.
    swell(x, y) scales the half thickness, for rounded grips."""
    U, V = Vector(u), Vector(v); W = U.cross(V).normalized(); c = Vector(at); bm = bmesh.new()
    def face(s):
        vs = [bm.verts.new(c + U * x + V * y + W * s * thick / 2) for x, y in outline]
        es = [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
        rims = []
        for hx, hy, hr in holes:
            h = [bm.verts.new(c + U * (hx + hr * cos(tau * i / 20)) + V * (hy + hr * sin(tau * i / 20)) + W * s * thick / 2) for i in range(20)]
            es += [bm.edges.new((h[i], h[(i + 1) % 20])) for i in range(20)]; rims.append(h)
        bmesh.ops.triangle_fill(bm, edges=es, use_beauty=True)
        return [vs] + rims
    for A, B in zip(face(1), face(-1)):
        for i in range(len(A)):
            j = (i + 1) % len(A); bm.faces.new((A[i], A[j], B[j], B[i]))
    return finish(name, bm, mat, **k)


def smoothloop(pts, n=8):
    """Closed Catmull-Rom through the points."""
    out = []
    for i in range(len(pts)):
        a, b, c, d = (Vector(pts[(i + j) % len(pts)]) for j in (-1, 0, 1, 2))
        for s in range(n):
            t = s / n
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


def smoothline(pts, n=8):
    P = [Vector(p) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for s in range(n):
            t = s / n
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(P[-2])]


def loft(name, sections, mat, n=32, **k):
    """Sections: (centre, u axis, u half, v axis, v half, squareness)."""
    bm = bmesh.new(); rings = []
    for c, u, a, v, b, sq in sections:
        c, u, v = Vector(c), Vector(u).normalized(), Vector(v).normalized(); ring = []
        for i in range(n):
            t = tau * i / n; e = 2 / sq
            x = abs(cos(t)) ** e * (1 if cos(t) >= 0 else -1); y = abs(sin(t)) ** e * (1 if sin(t) >= 0 else -1)
            ring.append(bm.verts.new(c + u * a * x + v * b * y))
        rings.append(ring)
    for p, q in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    return finish(name, bm, mat, **k)

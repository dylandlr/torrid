"""Non-overlapping 'Bake' UV for SK_Rigger_Hood.

The hood is a split triangle soup (1,916 loose parts, every edge a boundary), so seam-based unwraps
fail and Smart UV Project shatters it into per-triangle islands. Instead each triangle goes to one of
six box charts by its dominant normal axis (+-X, +-Y, +-Z) and is projected orthographically onto that
plane. All charts share one scale (uniform texel density) and are laid out in a 3 x 2 grid:

    row 0: -Y front (x,z) | +X right (y,z) | +Z top (x,y)
    row 1: +Y back  (x,z) | -X left  (y,z) | -Z under (x,y)

Overlap can only happen inside one chart, where two triangles with the same dominant axis stack along
it (folds); `overlap_fraction` measures that. The original mesh is not changed apart from the new
UV layer, and loops keep their order, so the per-loop array can be written into Rigger.blend later.
"""
import numpy as np

def box_uv(co, tri_loops_vert, normals, pad_cm=1.0, inward=None):
    """co (V,3) vertex positions in cm; tri_loops_vert (F,3) vertex index per corner; normals (F,3).
    Returns (F*3, 2) UVs in loop order and the layout dict."""
    ax = np.abs(normals).argmax(1)
    sgn = np.sign(normals[np.arange(len(normals)), ax]); sgn[sgn == 0] = 1
    # chart id: 0 front(-Y) 1 right(+X) 2 top(+Z) 3 back(+Y) 4 left(-X) 5 under(-Z)
    chart = np.select([(ax == 1) & (sgn < 0), (ax == 0) & (sgn > 0), (ax == 2) & (sgn > 0),
                       (ax == 1) & (sgn > 0), (ax == 0) & (sgn < 0)], [0, 1, 2, 3, 4], 5)
    plane = {0: (0, 2, 1, 1), 3: (0, 2, -1, 1), 1: (1, 2, 1, 1), 4: (1, 2, -1, 1), 2: (0, 1, 1, 1), 5: (0, 1, 1, -1)}
    pts = co[tri_loops_vert]                      # (F,3,3)
    # The hood is a thick shell (~0.5 cm): its lining would project onto the same charts as the outer
    # surface and overlap it, so lining triangles (`inward`, see lining_faces) are collapsed into one
    # texel in the bottom-right padding and bake flat.
    if inward is None: inward = np.zeros(len(chart), bool)
    chart[inward] = 6
    uv = np.zeros((len(chart), 3, 2))
    ext = {}
    for c, (a, b, fa, fb) in plane.items():
        m = chart == c
        if not m.any():
            ext[c] = (np.zeros(2), np.zeros(2)); continue
        p = np.stack([pts[m][..., a] * fa, pts[m][..., b] * fb], -1)
        lo = p.reshape(-1, 2).min(0); hi = p.reshape(-1, 2).max(0)
        uv[m] = p - lo; ext[c] = (lo, hi - lo)
    cw = [max(ext[c][1][0], ext[c + 3][1][0]) + pad_cm for c in (0, 1, 2)]
    rh = [max(ext[c][1][1] for c in (0, 1, 2)) + pad_cm, max(ext[c][1][1] for c in (3, 4, 5)) + pad_cm]
    scale = 1.0 / max(sum(cw), sum(rh))
    x0 = [0, cw[0], cw[0] + cw[1]]
    for c in range(6):
        col, row = c % 3, c // 3
        off = np.array([x0[col] + pad_cm / 2, (rh[0] if row == 1 else 0) + pad_cm / 2])
        m = chart == c
        uv[m] = (uv[m] + off) * scale
    uv[..., 1] = 1 - uv[..., 1]
    uv[chart == 6] = (0.9995, 0.0005)
    layout = dict(px_per_cm_at_2048=float(2048 * scale), charts=np.bincount(chart, minlength=7).tolist(), inward_collapsed=int(inward.sum()))
    return uv.reshape(-1, 2).astype(np.float32), layout

def overlap_fraction(uv, res=1024):
    """(share of covered texel centres inside more than one triangle, share of the square covered).
    Degenerate (collapsed) triangles are skipped. Texel centres on a shared edge count once."""
    acc = np.zeros((res, res), np.uint16)
    for t in uv.reshape(-1, 3, 2) * res:
        (x0, y0), (x1, y1), (x2, y2) = t
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9: continue
        lo = np.floor(t.min(0)).astype(int); hi = np.ceil(t.max(0)).astype(int)
        lo = np.clip(lo, 0, res - 1); hi = np.clip(hi, 0, res)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5)
        a = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / den
        b = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / den
        inside = (a > 0) & (b > 0) & (1 - a - b > 0)
        acc[lo[1]:hi[1], lo[0]:hi[0]] += inside
    cov = (acc > 0).sum()
    return float((acc > 1).sum() / max(cov, 1)), float(cov / res / res)

def lining_faces(me, rays=48, far_cm=80.0):
    """Visibility from outside, independent of the triangle's winding (the hood's normals are not
    consistent): from each triangle centre, cast `rays` directions over the whole sphere; the triangle is
    hidden (lining, or under a strap) if none escapes within far_cm. Returns (hidden, outward) where
    outward is the mean escaping direction, used to pick the box chart for visible triangles."""
    import mathutils, math
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    i = np.arange(rays) + 0.5; phi = np.arccos(1 - 2 * i / rays); th = math.pi * (1 + 5 ** 0.5) * i
    dirs = [mathutils.Vector(v) for v in np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)]
    hidden = np.zeros(len(me.polygons), bool); outward = np.zeros((len(me.polygons), 3), np.float32)
    for p in me.polygons:
        n = p.normal; acc = mathutils.Vector(); k = 0
        for d in dirs:
            o = p.center + d * 2e-3
            if bvh.ray_cast(o, d, far_cm)[0] is None:
                acc += d; k += 1
        if k == 0: hidden[p.index] = True
        else: outward[p.index] = acc.normalized()
    return hidden, outward

def make_bake_uv(hood, name='Bake'):
    me = hood.data
    nV = len(me.vertices); nF = len(me.polygons)
    co = np.zeros(nV * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    tot = np.zeros(nF, np.int32); me.polygons.foreach_get('loop_total', tot); assert (tot == 3).all()
    st = np.zeros(nF, np.int32); me.polygons.foreach_get('loop_start', st)
    vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi)
    tv = vi[st[:, None] + np.arange(3)]
    nrm = np.zeros(nF * 3, np.float32); me.polygons.foreach_get('normal', nrm); nrm = nrm.reshape(-1, 3)
    hidden, outward = lining_faces(me)
    # orient each visible triangle's chart normal toward the outside
    flip = (nrm * outward).sum(1) < 0
    nrm = np.where(flip[:, None], -nrm, nrm)
    uv, layout = box_uv(co, tv, nrm, inward=hidden)
    layout['flipped_winding'] = int(flip[~hidden].sum())
    dst = np.zeros((len(me.loops), 2), np.float32)
    dst[(st[:, None] + np.arange(3)).ravel()] = uv
    if name not in me.uv_layers: me.uv_layers.new(name=name)
    me.uv_layers[name].data.foreach_set('uv', dst.ravel())
    return dst, layout

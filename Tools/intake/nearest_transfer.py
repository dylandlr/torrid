"""Texel-space colour transfer by nearest surface point (no rays).

For every texel the low mesh covers in its UV, take the texel's 3D point, find the nearest point on the
source mesh's visible faces, and sample the source's texture at that point's UV. Ray bakes from the Oakum hood
hit its lining and unused atlas space (black, roughness 0) wherever #67 stands off the hood; nearest-point
never leaves the visible surface."""
import numpy as np, mathutils
from mathutils.bvhtree import BVHTree

def raster(low, uvname, res):
    """(texel y, x, triangle index, barycentrics) for texel centres inside each UV triangle."""
    me = low.data; me.calc_loop_triangles()
    uvl = me.uv_layers[uvname].data
    ys, xs, ts, bs = [], [], [], []
    for t in me.loop_triangles:
        uv = np.array([uvl[l].uv[:] for l in t.loops]) * res
        (x0, y0), (x1, y1), (x2, y2) = uv
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12: continue
        lo = np.clip(np.floor(uv.min(0)).astype(int), 0, res - 1); hi = np.clip(np.ceil(uv.max(0)).astype(int), 0, res)
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5)
        a = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den
        b = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den
        c = 1 - a - b; m = (a >= 0) & (b >= 0) & (c >= 0)
        if not m.any(): continue
        ys.append((gy[m] - 0.5).astype(int)); xs.append((gx[m] - 0.5).astype(int))
        ts.append(np.full(m.sum(), t.index)); bs.append(np.stack([a[m], b[m], c[m]], 1))
    return np.concatenate(ys), np.concatenate(xs), np.concatenate(ts), np.concatenate(bs)

def image_array(im):
    w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)

def transfer(low, uvname, src, keep_faces, src_uv, images, res, dilate=16):
    """Returns one (res, res, 4) array per image in `images` (the source's textures, read on src_uv)."""
    me = low.data; mw = low.matrix_world
    ys, xs, ts, bs = raster(low, uvname, res)
    V = np.array([mw @ v.co for v in me.vertices])
    tri = np.array([t.vertices[:] for t in me.loop_triangles])
    P = np.einsum('nk,nkd->nd', bs, V[tri[ts]])
    sm = src.data; sw = src.matrix_world
    SV = [sw @ v.co for v in sm.vertices]
    faces = [i for i in range(len(sm.polygons)) if keep_faces[i]]
    bvh = BVHTree.FromPolygons(SV, [tuple(sm.polygons[i].vertices) for i in faces])
    suv = sm.uv_layers[src_uv].data
    UV = np.zeros((len(P), 2), np.float32); ok = np.zeros(len(P), bool)
    for k, p in enumerate(P):
        loc, nrm, fi, d = bvh.find_nearest(mathutils.Vector(p))
        if fi is None: continue
        poly = sm.polygons[faces[fi]]
        vs = [SV[v] for v in poly.vertices[:3]]; uvs = [suv[l].uv for l in poly.loop_indices[:3]]
        w = mathutils.geometry.barycentric_transform(loc, vs[0], vs[1], vs[2],
                                                     mathutils.Vector((1, 0, 0)), mathutils.Vector((0, 1, 0)), mathutils.Vector((0, 0, 1)))
        UV[k] = w.x * uvs[0] + w.y * uvs[1] + w.z * uvs[2]; ok[k] = True
    outs = []
    for im in images:
        A = image_array(im); h, w = A.shape[:2]
        u = np.clip(UV[:, 0] % 1.0 * w, 0, w - 1.001); v = np.clip(UV[:, 1] % 1.0 * h, 0, h - 1.001)
        x0 = u.astype(int); y0 = v.astype(int); fx = (u - x0)[:, None]; fy = (v - y0)[:, None]
        s = (A[y0, x0] * (1 - fx) * (1 - fy) + A[y0, x0 + 1] * fx * (1 - fy) + A[y0 + 1, x0] * (1 - fx) * fy + A[y0 + 1, x0 + 1] * fx * fy)
        O = np.zeros((res, res, 4), np.float32); M = np.zeros((res, res), bool)
        O[ys[ok], xs[ok]] = s[ok]; M[ys[ok], xs[ok]] = True
        for _ in range(dilate):          # pad islands so mips and bilinear never read the empty space
            grow = ~M; acc = np.zeros_like(O); n = np.zeros((res, res), np.float32)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                Ms = np.roll(M, (dy, dx), (0, 1)); Os = np.roll(O, (dy, dx), (0, 1))
                acc += Os * Ms[..., None]; n += Ms
            add = grow & (n > 0); O[add] = acc[add] / n[add][:, None]; M |= add
        O[..., 3] = 1; outs.append(O)
    return outs, float(ok.mean())

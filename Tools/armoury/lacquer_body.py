"""Turn the generated body mesh into the pistol's lacquer body and its seam masks.

python Tools/armoury/lacquer_body.py [--faces 80000]       needs numpy, scipy, opencv, DracoPy, trimesh, bpy
Reads  Docs/Armoury/Source/lacquer_body_draco.glb and the approved side views.
Writes Docs/Armoury/Source/lacquer_body.npz (millimetres, model axes) and seams_{left,right,top,bottom}.png.

1. Fit the mesh to the outline of the left view, first by shear and scale, then by a smooth warp.
2. Fill the grooves and the rear dimple with a smooth patch. The seams come back as gold in the material.
3. Seam masks hold distance to the edge, so they stay sharp at any size: R gold, G glowing brine, B light under the lacquer.
"""
import os, sys, json, struct, argparse
import numpy as np, cv2
import scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import map_coordinates, distance_transform_edt as edt

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC, VIEW = os.path.join(ROOT, 'Docs/Armoury/Source'), os.path.join(ROOT, 'Docs/Armoury/Concepts')
W, H = 2496, 1664; K = W / 1872; PX = 288 / 1614 / K          # picture size, scale from the master, mm per pixel
CX, CZ = 1135 * K, 510 * K                                    # chamber and bore in the picture


def load():
    import DracoPy, trimesh
    b = open(os.path.join(SRC, 'lacquer_body_draco.glb'), 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); o = 28 + n
    q = j['bufferViews'][j['meshes'][0]['primitives'][0]['extensions']['KHR_draco_mesh_compression']['bufferView']]; o += q.get('byteOffset', 0)
    m = DracoPy.decode(b[o:o + q['byteLength']]); t = trimesh.Trimesh(np.array(m.points), np.array(m.faces).reshape(-1, 3), process=False)
    t.merge_vertices(merge_tex=True, merge_norm=True, digits_vertex=5); assert t.is_watertight
    return np.array(t.vertices), np.array(t.faces)


def outline():
    im = cv2.imread(os.path.join(VIEW, 'shell_left.jpg')).astype(int); m = (~((im.min(2) > 150) & (im.max(2) - im.min(2) < 14))).astype('uint8')
    _, l, st, _ = cv2.connectedComponentsWithStats(m); m = (l == 1 + st[1:, 4].argmax()).astype('uint8')
    n, l, st, _ = cv2.connectedComponentsWithStats(1 - m)
    for i in range(1, n):
        if st[i, 4] < 20000: m[l == i] = 1
    return m


def fit(v, m):
    def sil(q):
        a = np.zeros((H, W), 'uint8'); p = np.round(q).astype(int); a[p[:, 1].clip(0, H - 1), p[:, 0].clip(0, W - 1)] = 1; return cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((7, 7), 'uint8'))
    def contour(a):
        P, N = [], []
        for c in cv2.findContours(a, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
            if len(c) < 300: continue
            c = c[:, 0].astype(float); t = np.roll(c, -9, 0) - np.roll(c, 9, 0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
            P.append(cv2.GaussianBlur(np.concatenate([c[-20:], c, c[:20]]), (1, 9), 2)[20:-20][::5]); N.append(np.stack([t[:, 1], -t[:, 0]], 1)[::5])
        return np.concatenate(P), np.concatenate(N)
    ys, xs = np.nonzero(m); X = -v[:, 0]
    q = np.stack([(X - X.min()) * np.ptp(xs) / np.ptp(X) + xs.min(), (v[:, 1].max() - v[:, 1]) * np.ptp(ys) / np.ptp(v[:, 1]) + ys.min()], 1)
    T, TN = contour(m); tree = cKDTree(np.c_[T, TN * 40]); gx, gy = np.meshgrid(np.arange(0, W + 1, 16), np.arange(0, H + 1, 16))
    for it in range(10):
        P, N = contour(sil(q)); d, i = tree.query(np.c_[P, N * 40]); ok = d < 45; D = T[i] - P
        if it < 9: D = N * (D * N).sum(1)[:, None]
        P, D = P[ok], D[ok]
        if it < 4: q = q + np.c_[q, np.ones(len(q))] @ np.linalg.lstsq(np.c_[P, np.ones(len(P))], D, rcond=None)[0]; continue
        G = RBFInterpolator(P[::3], D[::3], smoothing=300., neighbors=60)(np.c_[gx.ravel(), gy.ravel()].astype(float)).reshape(*gx.shape, 2).astype('f'); G = cv2.GaussianBlur(G, (0, 0), 2)
        q = q + np.stack([map_coordinates(G[..., k], [q[:, 1] / 16, q[:, 0] / 16], order=1) for k in (0, 1)], 1)
    a = sil(q); print('outline overlap', round((a & m).sum() / (a | m).sum(), 4), flush=True)
    return np.stack([(CX - q[:, 0]) * PX, -v[:, 2] * 2136 * PX, (CZ - q[:, 1]) * PX], 1)


def heal(v, f):
    n = len(v); e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr(); A = ((A + A.T) > 0).astype(float)
    M = sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A; L = M - sp.identity(n); B = (L @ L).tocsr()
    def normals(v):
        c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); N = sum(np.stack([np.bincount(f[:, k], c[:, j], n) for j in range(3)], 1) for k in range(3)); return N / np.linalg.norm(N, axis=1)[:, None]
    def smooth(u, k):
        for _ in range(k): u = M @ u
        return u
    def grow(g, k):
        g = g.astype(float)
        for _ in range(k): g = (A @ g > 0).astype(float)
        return g > 0
    def big(g, least):
        G = sp.diags(g.astype(float)); _, l = connected_components(G @ A @ G, directed=False); return g & (np.bincount(l, g.astype(float))[l] > least)
    def patch(v, g):
        i, o = np.nonzero(g)[0], np.nonzero(~g)[0]; lu = sl.splu(B[i][:, i].tocsc()); r = -(B[i][:, o] @ v[o]); v = v.copy(); v[i] = np.stack([lu.solve(r[:, k]) for k in range(3)], 1); return v
    x, y, z = v.T; keep = ((x > 156) & (np.abs(y) < 5) & (z > 17)) | (x > 170.2 + (z < -8) * (z + 8) * .33)       # front sight and muzzle rim
    N = normals(v); h = ((smooth(v, 150) - v) * N).sum(1); g = grow(big((h - smooth(h, 400) > .045) & (h > .03) & ~keep, 60), 7)
    g |= (((x + 51) / 14) ** 2 + (y / 8.5) ** 2 < 1) & (N[:, 2] > .15) & (z > 5)
    t = (((x + 53) * 15 + (z - 7.5) * 12) / 369).clip(0, 1); g |= (np.hypot(x + 53 - 15 * t, z - 7.5 - 12 * t) < 2.4) & (y < -2)      # a shallow scratch at the right rear
    v = patch(v, g)
    N = normals(v); h = ((smooth(v, 60) - v) * N).sum(1); c = big((np.abs(h - smooth(h, 200)) > .03) & (h > .02) & grow(g, 14) & ~keep, 12); v = patch(v, grow(c, 9))
    N = normals(v); p = smooth(v, 6); s = np.abs(((p - v) * N).sum(1)) < .02; v[s] = p[s]; print('healed', int(g.sum()), 'then', int(c.sum()), 'points', flush=True); return v


def seat(v):
    """Cut room for the barrel through the muzzle block and for the steam drum behind the lips of the slot."""
    x, r = v[:, 0], np.hypot(v[:, 1], v[:, 2]); need = np.where(x > 136, 6.7, np.interp(-x, [6, 7.4, 9, 32.6, 36.2, 38.6, 39.8, 41.6, 50, 50.1], [0, 9.2, 11.4, 11.4, 10.1, 7.6, 4.9, 4.9, 4.9, 0])); cut = r < need
    v = v.copy(); v[cut, 1:] *= (need[cut] / np.maximum(r[cut], 1e-6))[:, None]; print('seated', int(cut.sum()), 'points'); return v


def reduce(v, f, faces):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('b'); me.from_pydata(v, [], f.tolist()); o = bpy.data.objects.new('b', me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = faces / len(f); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d'); me = o.data
    a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a); b = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', b); return a.reshape(-1, 3), b.reshape(-1, 3)


# Seams that cross the top and the underside: picture x at the left edge, picture x at the right edge.
# Left view: gold joining the pools of brine, and gold filling three chips. Picture x, y, x, y, width.
MEND = [(1370, 867, 1355, 895, 6), (1485, 803, 1506, 826, 6), (1873, 829, 1897, 869, 5), (1909, 882, 1938, 864, 5), (655, 606, 740, 612, 14), (204, 741, 240, 738, 12), (400, 672, 432, 692, 13)]
TOP = [(597, 443), (1133, 996), (1272, None), (None, 282)]; LOW = [(688, 663), (960, 970), (1070, 1068), (1530, 1540), (1640, 1640)]


def seams():
    sdf = lambda m, r=8.: (cv2.GaussianBlur((edt(m) - edt(~m)).clip(-3 * r, 3 * r).astype('f'), (0, 0), 1.7) / r * .5 + .5).clip(0, 1); Y, X = np.mgrid[:H, :W]
    for name, pic, flip in (('left', 'shell_left', 0), ('right', 'shell_right_final', 1)):
        im = cv2.imread(os.path.join(VIEW, pic + '.jpg')); hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); b, g, r = [im[..., k].astype(int) for k in range(3)]; hue = hsv[..., 0]; val = hsv[..., 2]
        warm = (hue > 6) & (hue < 30); core = warm & (r - b > 38) & (val > 85); weak = (warm & (r - b > 16) & (val > 34)).astype('uint8')
        weak = cv2.morphologyEx(weak, cv2.MORPH_CLOSE, np.ones((5, 5), 'uint8')); _, l = cv2.connectedComponents(weak); hit = np.unique(l[core]); gold = np.isin(l, hit[hit > 0])
        gold = gold.astype('uint8')
        for x0, y0, x1, y1, w in (() if flip else MEND): cv2.line(gold, (x0, y0), (x1, y1), 1, w)
        gold = gold > 0
        disc = lambda d: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d)); teal = (g - r > 28) & (val > 70) & (hue > 75) & (hue < 100)
        if flip:                                              # the brine shows through where the right-hand cracks meet
            deep = edt(cv2.morphologyEx(gold.astype('uint8'), cv2.MORPH_CLOSE, disc(7))) > 4.2
            for cx, cy, rad in ((590, 884, 62), (1140, 850, 46), (1035, 720, 40)): teal |= deep & ((X - cx) ** 2 + (Y - cy) ** 2 < rad ** 2)
        both = cv2.morphologyEx((cv2.dilate(gold.astype('uint8'), disc(3)) | teal), cv2.MORPH_CLOSE, disc(23 if not flip else 7)); both = cv2.GaussianBlur(both.astype('f'), (0, 0), 1.6) > .5
        _, l, st, _ = cv2.connectedComponentsWithStats(both.astype('uint8')); gold = both & (st[l, 4] > 150)
        _, l, st, _ = cv2.connectedComponentsWithStats((~gold).astype('uint8')); gold |= st[l, 4] < 120                  # no pinholes
        teal = cv2.GaussianBlur(teal.astype('f'), (0, 0), 2) > .45; glow = cv2.GaussianBlur(teal.astype('f'), (0, 0), 16)
        out = np.stack([glow * 1.4, sdf(teal), sdf(gold & ~teal)], 2).clip(0, 1); out = out[:, ::-1] if flip else out
        cv2.imwrite(os.path.join(SRC, f'seams_{name}.png'), (out * 65535).round().astype('uint16'))
    rng = np.random.default_rng(6); h = 320                   # 320 rows cover 42.8 mm of width
    for name, pairs in (('top', TOP), ('bottom', LOW)):
        m = np.zeros((h * 4, W * 4), 'uint8')
        for a, b in pairs:
            one = a is None or b is None; a_, b_ = (a if a is not None else b + 30) * W / 2000, (b if b is not None else a - 40) * W / 2000; k = 26; t = np.linspace(0, 1, k); j = np.cumsum(rng.normal(0, 5.5, k)); u = ((t - .24) / .52).clip(0, 1); j = (j - j.mean()) * np.sin(np.pi * u)      # meets the side seams at the shoulders
            x = a_ + (b_ - a_) * (u * u * (3 - 2 * u)) + j; y = h * (.0 + 1.0 * t); w = 2.0 + 1.7 * np.abs(np.sin(9 * t + a_))
            for q in range(k - 1):
                if one and ((t[q] > .55) if b is None else (t[q] < .45)): continue
                s = max(.3, 1 - t[q] / .58) if one and b is None else max(.3, 1 - (1 - t[q]) / .58) if one else 1
                cv2.line(m, (int(x[q] * 4), int(y[q] * 4)), (int(x[q + 1] * 4), int(y[q + 1] * 4)), 1, max(1, int(w[q] * s * 4)), cv2.LINE_8)
        m = cv2.resize(m.astype('f'), (W, h), interpolation=cv2.INTER_AREA) > .5; o = np.zeros((h, W, 3)); o[..., 2] = sdf(m); cv2.imwrite(os.path.join(SRC, f'seams_{name}.png'), (o * 65535).round().astype('uint16'))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--faces', type=int, default=80000); p.add_argument('--seams', action='store_true', help='only rebuild the masks'); a = p.parse_args(); seams()
    if not a.seams:
        v, f = load(); v = seat(heal(fit(v, outline()), f)); v, f = reduce(v, f, a.faces); print(len(f), 'triangles', v.min(0).round(2), v.max(0).round(2))
        np.savez_compressed(os.path.join(SRC, 'lacquer_body.npz'), v=np.round(v / 200 * 32767).astype('<i2'), f=f.astype('<i4'))      # 0.006 mm steps

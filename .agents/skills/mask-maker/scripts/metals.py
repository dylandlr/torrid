#!/usr/bin/env python3
"""Free repair after a texture service: puts the metal back where the blueprint has it. For models that keep the blockout's shape (fal-paint).

  python metals.py blockout.glb painted.glb fixed.glb [--metal 158,120,68] [--all]

Services read a small brass plate on black rubber as more rubber. The blockout knows which point is brass, so every texel that lies on a warm
bright blueprint colour but was painted dull becomes aged brass: worn bright on edges, dark in hollows, with metal and roughness set.
--all repaints all metal, also the parts that came back right, so everything matches. The service's other texels and its normal map stay."""
import argparse, os, sys, numpy as np, trimesh
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import maskgeo as g
def metal(c): return (c.max(1) - c.min(1) > 45) & (c.mean(1) > 85) & (c[:, 0] > c[:, 2] * 1.4)      # brass, bronze, copper; not leather, glass or steel
def facecol(m): v = m['VC'][m['F']].mean(1); return np.where((v < 254).any(1)[:, None], v, np.array([c for _, c in m['mats']])[m['M']])
def texels(F, UV, n):
    """for every texel a triangle covers: which one, and where in it"""
    T = np.full((n, n), -1); B = np.zeros((n, n, 3), np.float32); P = np.c_[UV[:, 0], 1 - UV[:, 1]][F] * n; e = np.ceil(np.abs(P - np.roll(P, 1, 1)).max((1, 2)) * 1.5).astype(int) + 2
    for k in np.unique(np.minimum(2 ** np.ceil(np.log2(e)), 1024)).astype(int):
        i = np.where(np.minimum(2 ** np.ceil(np.log2(e)), 1024) == k)[0]; a, b = np.meshgrid(np.arange(k + 1) / k, np.arange(k + 1) / k); o = a + b <= 1 + 1e-9; w = np.stack([a[o], b[o], np.maximum(0, 1 - a[o] - b[o])], 1)
        for q in np.array_split(i, max(1, len(i) * len(w) // 4000000 + 1)): p = np.floor(np.einsum('kj,tjc->tkc', w, P[q])).astype(int).clip(0, n - 1); T[p[..., 1], p[..., 0]] = q[:, None]; B[p[..., 1], p[..., 0]] = w[None]
    return T, B
def noise(P, cell, rng):
    q = P / cell; q = q - q.min(0) + 1; return nd.map_coordinates(rng.standard_normal(np.ceil(q.max(0) + 2).astype(int)), q.T, order=1)
def main(a):
    ref = g.pose(g.load(a.blockout), 0, False); s = trimesh.load(a.painted, process=False); mesh = [x for x in s.geometry.values()]
    if len(mesh) != 1 or mesh[0].visual.kind != 'texture': sys.exit('expected one mesh with one texture')
    v = mesh[0].visual; mat = v.material; m = g.autopose(g.load(a.painted), ref); C = np.asarray(mat.baseColorTexture.convert('RGB'), np.float32); n = len(C); R = np.asarray(mat.metallicRoughnessTexture.convert('RGB').resize((n, n)), np.float32).copy()
    T, B = texels(m['F'], m['UV'], n); on = T >= 0; X = np.einsum('kj,kjc->kc', B[on], m['V'][m['F'][T[on]]])
    q = trimesh.Trimesh(ref['V'], ref['F'], process=False); pts, fi = trimesh.sample.sample_surface(q, 1500000, seed=1); d, j = cKDTree(pts).query(X, distance_upper_bound=.02, workers=-1); hit = np.isfinite(d)
    if np.median(d[hit]) > .003 or hit.mean() < .97: sys.exit('the model does not lie on the blockout: this repair is only for fal-paint results')
    fc = facecol(ref); want = np.zeros(len(X), bool); want[hit] = metal(fc)[fi[j[hit]]]; cur = C[on]; hsv_ok = (cur[:, 0] - cur[:, 2] > 28) & (R[on][:, 2] > 110); print(f'metal in the blueprint: {want.mean():.1%} of the texture; painted as metal by the service: {(want & hsv_ok).sum() / max(want.sum(), 1):.0%} of that')
    W = np.zeros((n, n), np.float32); W[on] = want & (True if a.all else ~hsv_ok)
    if not a.all: W = np.where(nd.uniform_filter(W, 25) > .25 * nd.uniform_filter(on.astype(np.float32), 25), np.isin(np.arange(n * n).reshape(n, n), np.flatnonzero(on)[want]), 0).astype(np.float32)      # whole patches, not crumbs
    # hollow or edge: how far the neighbours at two distances lie above the surface
    tm = trimesh.Trimesh(m['V'], m['F'], process=False); t2 = trimesh.Trimesh(m['V'], m['F']); t2.merge_vertices(merge_tex=True, merge_norm=True); L = trimesh.graph.edges_to_coo(t2.edges_unique, len(t2.vertices)).tocsr(); L = L + L.T; dg = np.maximum(np.asarray(L.sum(1)).ravel(), 1)[:, None]; S = t2.vertices.copy()
    for _ in range(12): S = (L @ S) / dg
    h = ((S - t2.vertices) * t2.vertex_normals).sum(1); h = h / (np.percentile(np.abs(h), 97) + 1e-9); h = h.clip(-1, 1)[cKDTree(t2.vertices).query(m['V'])[1]]; H = (B[on] * h[m['F'][T[on]]]).sum(1)
    rng = np.random.default_rng(3); big, mid, fine = (noise(X, c, rng) for c in (.09, .025, .006)); dirt = np.clip(.30 + .55 * H.clip(0) + .16 * big + .12 * mid, 0, 1)[:, None]; wear = np.clip(-H - .15 + .15 * mid, 0, 1)[:, None]
    base = np.array([float(x) for x in a.metal.split(',')]); col = base * (1 + .06 * fine + .05 * mid)[:, None]; col = col * (1 - dirt * .62) + np.array([46, 36, 24]) * dirt * .5; col = col + (np.array([232, 196, 128]) - col) * wear * .7; green = np.clip((H - .35) * 1.2 + .3 * big, 0, .35)[:, None] * (H > .2)[:, None]; col = col + (np.array([84, 112, 92]) - col) * green
    rough = np.clip(.36 + .34 * dirt[:, 0] - .12 * wear[:, 0] + .05 * fine + green[:, 0] * .5, .2, .95)
    k = W[on][:, None]; C2 = C.copy(); C2[on] = cur * (1 - k) + col.clip(0, 255) * k; r = R[on]; r[:, 1] = r[:, 1] * (1 - k[:, 0]) + rough * 255 * k[:, 0]; r[:, 2] = r[:, 2] * (1 - k[:, 0]) + (1 - green[:, 0]) * 250 * k[:, 0]; R[on] = r
    near = nd.distance_transform_edt(~on, return_distances=True, return_indices=True); pad = (near[0] > 0) & (near[0] < 6); iy, ix = near[1][:, pad]; C2[pad] = C2[iy, ix]; R[pad] = R[iy, ix]
    mat.baseColorTexture = Image.fromarray(C2.clip(0, 255).astype(np.uint8)); mat.metallicRoughnessTexture = Image.fromarray(R.clip(0, 255).astype(np.uint8)); mat.metallicFactor = mat.roughnessFactor = 1.; s.export(a.out); print(f'repainted {W[on].mean():.1%} of the texture, wrote {a.out}. Look at it from all sides')
if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(x) for x in ('blockout', 'painted', 'out')]; p.add_argument('--metal', default='158,120,68'); p.add_argument('--all', action='store_true'); main(p.parse_args())

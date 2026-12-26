"""Put an average head inside a mask and see how much room there is. Used by blockout.py (straps), sheet.py and check.py.

  python headfit.py spec.json      prints where the head and shoulders are, in the millimetres that path_mm uses

The head in assets/head.npz was modelled for this skill from typical adult sizes (152 mm wide, 184 mm long, pupils 64 mm apart).
It is not a scan. Its origin is midway between the pupils, in mm, front +Z."""
import os, numpy as np, trimesh
from scipy.interpolate import RegularGridInterpolator as I
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../assets/head.npz')
def head(scale=1.):
    d = np.load(A); return trimesh.Trimesh(d['V'].astype(float) * scale, d['F'].astype(int), process=False)
def field(M, v=4.):
    """distance (mm, negative inside) to the smooth outer skin, on a grid with room for a head"""
    tt = np.linspace(0, 1, 200); zf, zb = float(M.zf(tt).max()), float(M.zb(tt).min())
    ax = [np.arange(-M.W / 2 - 20, M.W / 2 + 20 + v, v), np.arange(-M.H / 2 - 20, M.H / 2 + 20 + v, v), np.arange(zb - 40, zf + 40 + v, v)]; G = [k.astype(np.float32) for k in np.meshgrid(*ax, indexing='ij')]
    return I(ax, M.solid(G, v, smooth=True), bounds_error=False, fill_value=60.)
def fit(M):
    """slide the head until its closest point has the wanted padding. Returns the head in mask coordinates and the numbers"""
    sp = M.sp; pad = sp.get('padding_mm', 6); h = head(sp.get('head_scale', 1.)); e = sp.get('eyes') or {}; yc = e.get('yc', .45) if e.get('style', 'none') != 'none' and e.get('human', True) else sp.get('head_eye_yc', .45)
    h.apply_translation([0, M.H / 2 - yc * M.H, 0]); V = h.vertices.copy(); f = field(M); t = np.clip((M.H / 2 - V[:, 1]) / M.H, 0, 1); zb = M.zb(t); r_ = V - [0, M.H / 2 - yc * M.H, 0]; k_ = sp.get('head_scale', 1.); inside = (V[:, 1] > -M.H / 2 + 1) & (r_[:, 1] > -124 * k_) & ~((r_[:, 1] < -55 * k_) & (r_[:, 2] < 20 * k_))      # the head without the neck, which leaves through the opening
    top = V[:, 1] > M.H / 2 - M.shell      # a face mask ends below the crown of the head: only what lies under its top edge can touch it
    def room(dz, full=False):
        P = V + [0, 0, dz]; k = inside & (~top if M.open else True)
        if M.open: k = k & (P[:, 2] > zb)
        g = -f(P[k]) - M.shell; return (P[k], g) if full else (g.min() if len(g) else 1e3)
    Z = np.arange(-160, 121, 2.); R = np.array([room(z) for z in Z])
    k = np.where(R >= pad)[0]; dz = Z[k[-1]] if len(k) else Z[0] if M.open else Z[np.argmax(R)]       # as far forward as the padding allows
    P, g = room(dz, True); h.apply_translation([0, 0, dz]); o = dict(dz=float(dz), room=float(g.min()) if len(g) else None)
    if len(g): i = np.argmin(g); o['at'] = P[i]; o['where'] = place(P[i] - [0, M.H / 2 - yc * M.H, dz])
    if M.open:       # how far the rim stands off the head, at the sides
        r = trimesh.ray.ray_pyembree.RayMeshIntersector(h); q = []
        for t in np.linspace(.2, .85, 12):
            y = M.H / 2 - t * M.H; z = float(M.zb(np.array(t))) + 2; loc, _, _ = r.intersects_location([[M.W, y, z]], [[-1, 0, 0]], multiple_hits=False); q.append((float(M.w(np.array(t))) - M.shell - loc[0, 0]) if len(loc) else np.nan)
        o['rim_gap'] = float(np.nanmedian(q)) if np.isfinite(q).any() else None; o['rim_on_head'] = float(np.isfinite(q).mean())
    if not M.open:
        w = 2 * float(M.w(np.array(1.))) - 2 * M.shell; l = float(M.zf(np.array(1.)) - M.zb(np.array(1.))) - 2 * M.shell; o['neck'] = None if sp.get('closed_base') else (round(w), round(l))
    if e.get('style', 'none') != 'none':
        x, y = 32 * sp.get('head_scale', 1.), M.H / 2 - yc * M.H; zz = np.arange(-150, 200, 1.); s = f(np.c_[np.full(len(zz), x), np.full(len(zz), y), zz]); k = np.where(s < 0)[0]; o['eye_to_lens'] = float(zz[k[-1]] - (dz + 79 * sp.get('head_scale', 1.))) if len(k) else None
    return h, o
def place(p):
    x, y, z = p; s = '' if abs(x) < 20 else ' side'
    return ('chest or shoulder' if y < -190 else 'neck' if y < -118 and z < 45 else ('chin' if y < -90 else 'mouth' if y < -58 else 'nose' if y < -15 else 'eyes and brow' if y < 25 else 'forehead') if z > 55 and abs(x) < 45 else 'jaw' if y < -50 else 'back of the head' if z < -40 else 'top of the head' if y > 80 else 'cheek or temple' if z > 20 else 'ear') + s * 0
def hits(h, parts, skip=('shell', 'lens')):
    """how deep each part goes into the head or shoulders, mm"""
    r = trimesh.ray.ray_pyembree.RayMeshIntersector(h); T = trimesh.proximity.ProximityQuery(h); o = {}
    for k, m in parts.items():
        if k in skip: continue
        V = m.vertices[::max(1, len(m.vertices) // 1500)]; q = r.contains_points(V)
        if q.any(): o[k] = float(np.abs(T.signed_distance(V[q][:400])).max())
    return o
def strap(M, h, p):
    """a flat band round the head: leaves both sides of the mask at height y, passes the back of the head at height back_y"""
    y0, z0 = M.H / 2 - p['y'] * M.H, float(M.zb(np.array(p['y']))) + p.get('in_mm', 6); y1 = M.H / 2 - p.get('back_y', p['y']) * M.H; w, t = p.get('width_mm', 20) / 2, p.get('thick_mm', 2.5)
    zb = float(h.vertices[np.abs(h.vertices[:, 1] - y1) < 12][:, 2].min()); n = np.cross([1, 0, 0], np.array([0, y1 - y0, zb - z0])); n /= np.linalg.norm(n); n *= np.sign(n[1]) or 1
    if p.get('over'): n = np.array([1., 0, 0]); s = h.section(n, [0, 0, 0])
    else: s = h.section(n, [0, y0, z0])
    if s is None: print('strap misses the head:', p); return None
    C = max(s.discrete, key=len)[:-1]; c = C.mean(0); u = C - c
    # walk round by angle, start at the front so that the cut lies there
    if p.get('over'): a = np.arctan2(u[:, 1], u[:, 2]); top = M.H / 2; Z = float(M.zb(np.array(.02))); k = (C[:, 1] > min(y1, top)) & (C[:, 2] < Z + 25); q = C[k][np.argsort(a[k])]; first = np.array([[0, top - 6, Z + 1.]]); q = np.vstack([first, q[(q[:, 2] < Z - 4)]]) if len(q) else q
    else: a = np.arctan2(u[:, 0], -u[:, 2]); k = C[:, 2] < z0 - 12; q = C[k][np.argsort(a[k])]; x = float(M.w(np.array(p['y']))); q = np.vstack([[[-x, y0, z0]], q, [[x, y0, z0]]])
    if len(q) < 4: print('strap too short:', p); return None
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; U = np.linspace(0, L[-1], max(24, int(L[-1] / 6))); q = np.c_[[np.interp(U, L, q[:, i]) for i in range(3)]].T
    for _ in range(3): q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    T = np.gradient(q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.cross(T, n); N /= np.linalg.norm(N, axis=1, keepdims=True); N *= np.sign((N * (q - c)).sum(1, keepdims=True)); B = np.cross(T, N); q = q + N * 1.5
    R = np.stack([q - B * w, q + B * w, q + B * w + N * t, q - B * w + N * t], 1); m = len(q); I_ = np.arange(m * 4).reshape(m, 4); J = np.roll(I_, -1, 1)
    F = np.vstack([np.c_[I_[:-1].ravel(), J[:-1].ravel(), J[1:].ravel()], np.c_[I_[:-1].ravel(), J[1:].ravel(), I_[1:].ravel()], [[0, 2, 1], [0, 3, 2]], np.array([[0, 1, 2], [0, 2, 3]]) + (m - 1) * 4]); o = trimesh.Trimesh(R.reshape(-1, 3), F, process=False); o.fix_normals()
    if o.volume < 0: o.invert()
    return o
if __name__ == '__main__':
    import sys, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import blockout as b
    M = b.Mask(json.load(open(sys.argv[1]))); h, o = fit(M); k = M.sp.get('head_scale', 1.); O = h.vertices.mean(0) - head(k).vertices.mean(0); y0, z0 = O[1], O[2]
    print('x wearer\'s left +, y up, z front, mm from the middle of the mask; the head as fitted in this mask')
    for n, x, y, z in (('pupil', 32, 0, 79), ('tip of the nose', 0, -33, 108), ('chin', 0, -105, 66), ('front of the neck', 0, -130, 24), ('back of the neck', 0, -130, -89), ('ear', 80, -10, 0), ('crown', 0, 112, 0), ('back of the head', 0, 20, -100)): print(f'  {n:18s} x {x * k:4.0f}  y {y0 + y * k:5.0f}  z {z0 + z * k:5.0f}')
    V = h.vertices - O; print('  top of the shoulder, and the chest and back below it (keep a hose outside these, plus its own radius):')
    for x in (80, 100, 120, 140, 160, 180): q = V[(np.abs(V[:, 0] - x * k) < 7 * k) & (V[:, 1] < -140 * k)]; print(f'    x {x * k:4.0f}  top y {y0 + q[:, 1].max():5.0f}   chest z {z0 + q[:, 2].max():5.0f}   back z {z0 + q[:, 2].min():5.0f}')

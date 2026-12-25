#!/usr/bin/env python3
"""Blueprint spec (JSON, see references/spec.md) -> watertight blockout mask as a GLB with named parts, in metres.

  python blockout.py spec.json out.glb [--voxel 1.6] [--faces 40000]

The shell is one formula. At height t (0 top, 1 bottom) the outer section is
    |x / w(t)|^n + |(z - c(t)) / d(t)|^n = 1
w = half width at t. A closed helmet uses the full section: c = (front + back) / 2, d = (front - back) / 2.
An open mask uses the half section: c = back rim, d = front - back, so it is widest at the rim, like a real face mask.
n = 2 is an ellipse, higher is boxier, lower is more pointed.
"""
import json, os, sys, argparse, numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter1d
from skimage.measure import marching_cubes

def curve(pts, H):
    p = np.array(sorted(pts), float); T = np.linspace(p[0, 0], p[-1, 0], 601); y = PchipInterpolator(p[:, 0], p[:, 1] * H)(T)
    k = np.clip(np.minimum(T, 1 - T) / .1, 0, 1); y = y * (1 - k) + gaussian_filter1d(y, 9, mode='nearest') * k      # smooth curvature, so that light does not show bands
    f = PchipInterpolator(T, y, extrapolate=False)
    lo, hi = p[0, 1] * H, p[-1, 1] * H
    return lambda t: np.where(t <= p[0, 0], lo, np.where(t >= p[-1, 0], hi, np.nan_to_num(f(np.clip(t, p[0, 0], p[-1, 0])))))

def region(style, e, X, Y, W, H):
    """signed distance (mm, negative inside) to the eye openings in the front picture"""
    if X.ndim == 3 and X.shape[2] > 1: return np.broadcast_to(region(style, e, X[:, :, :1], Y[:, :, :1], W, H), X.shape)      # the same at every depth
    yc = H / 2 - e['yc'] * H; w, h = e.get('w', 0) * W / 2, e.get('h', 0) * H / 2
    def box(x, y, a, b, r):
        qx, qy = np.abs(x) - a + r, np.abs(y) - b + r
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    if style == 'poly': return np.min([poly(np.abs(X) if e.get('mirror', True) and min(a for a, _ in e['poly']) > -1e-6 else k * X, H / 2 - Y, [(a * W, b * H) for a, b in e['poly']], e.get('mirror', True)) for k in ((1, -1) if e.get('mirror', True) and min(a for a, _ in e['poly']) <= -1e-6 else (1,))], axis=0)
    if style == 'none': return np.full(X.shape, 1e3)
    if style in ('pair', 'round'):
        a = np.radians(e.get('tilt', 0)); x = np.abs(X) - e['xo'] * W; y = Y - yc
        u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a)
        return box(u, v, w, h, min(w, h) * (1. if style == 'round' else e.get('round', .7)))
    r = min(w, h) * e.get('round', .5); a = np.radians(e.get('tilt', 0)); d = box(X, Y - yc - np.abs(X) * np.tan(a), w, h, r)
    if style == 'T':
        sw = e.get('stem_w', .12) * W / 2; bot = H / 2 - e.get('stem_to', .85) * H; mid = (yc + bot) / 2
        d = np.minimum(d, box(X, Y - mid, sw, (yc - bot) / 2, sw * .3))
    if style == 'slits':
        n = e.get('count', 3); gap = e.get('gap', .11) * H
        d = np.min([box(X, Y - (yc + ((n - 1) / 2 - k) * gap) - np.abs(X) * np.tan(a), w, h, r) for k in range(n)], axis=0)
    return d

def seg(px, py, a, b):
    a, b = np.array(a, float), np.array(b, float); v = b - a; s = np.clip(((px - a[0]) * v[0] + (py - a[1]) * v[1]) / max(v @ v, 1e-9), 0, 1)
    return np.hypot(px - a[0] - s * v[0], py - a[1] - s * v[1])

def poly(px, py, P, sym=False):
    """signed distance to a closed polygon, negative inside. sym: half of a mirrored shape, so an edge on the midline is no edge"""
    P = np.array(P, float); d = np.full(px.shape, 1e9); odd = np.zeros(px.shape, bool)
    for a, b in zip(P, np.roll(P, -1, 0)):
        if not (sym and abs(a[0]) < 1e-3 and abs(b[0]) < 1e-3): d = np.minimum(d, seg(px, py, a, b))
        k = (a[1] > py) != (b[1] > py); odd ^= k & (px < (b[0] - a[0]) * (py - a[1]) / ((b[1] - a[1]) or 1e-9) + a[0])
    return np.where(odd, -d, d)

class Mask:
    def __init__(s, spec):
        s.sp = spec; s.H = float(spec['height_mm']); s.w = curve(spec['width'], s.H); s.zf = curve(spec['front'], s.H); s.zb = curve(spec['back'], s.H)
        tt = np.linspace(0, 1, 400); s.W = float(2 * s.w(tt).max()); s.D = float(s.zf(tt).max() - s.zb(tt).min())
        s.shell = float(spec.get('shell_mm', 5)); n = spec.get('section_n', 2.3); s.n = curve([[a, b / s.H] for a, b in n], s.H) if isinstance(n, list) else (lambda t: np.full(np.shape(t), float(n)))
        s.half = spec.get('section', 'half' if spec.get('open_back', spec.get('family') in ('FM', 'HM', 'GM')) else 'full') == 'half'
        s.open = spec.get('open_back', spec.get('family') in ('FM', 'HM', 'GM'))
    def body(s, X, Y, Z):
        """outer solid without plates and grooves, roughly a signed distance in mm"""
        t = np.clip((s.H / 2 - Y) / s.H, 0, 1); w, zf, zb, n = np.maximum(s.w(t), 1.), s.zf(t), s.zb(t), s.n(t)
        c, d = (zb, np.maximum(zf - zb, 1.)) if s.half else ((zf + zb) / 2, np.maximum((zf - zb) / 2, 1.))
        rho = ((np.abs(X) / w) ** n + (np.abs(Z - c) / d) ** n + 1e-12) ** (1 / n); f = (rho - 1) * np.minimum(w, d)
        if s.sp.get('bumps') or s.sp.get('eyes'):
            for b in s.sp.get('bumps', []):
                x = np.abs(X) if b.get('mirror', True) else X; a = np.radians(b.get('tilt', 0)); dx, dy = x - b['x'] * s.W, Y - (s.H / 2 - b['y'] * s.H)
                u, v = (dx * np.cos(a) + dy * np.sin(a)) / (b['rx'] * s.W), (-dx * np.sin(a) + dy * np.cos(a)) / (b['ry'] * s.H)
                q = np.exp(-(np.abs(u) ** b.get('p', 2) + np.abs(v) ** b.get('p', 2))); f = f - b['mm'] * q * (Z > c if b.get('front', True) else 1)
            e = s.sp.get('eyes'); 
            if e and e['style'] != 'none':
                r = region(e['style'], e, X, Y, s.W, s.H); front = Z > c; m = e.get('socket_margin_mm', 7)
                f = f + e.get('socket_mm', 0) * np.clip(1 - r / m, 0, 1) ** 1.5 * front
                if e.get('rim_mm'): f = f - e['rim_mm'] * np.exp(-((r - 3) / 2.6) ** 2) * front
        return f
    def flat(s, q, X, Y, Z):
        """across coordinate (mm) of a drawing on the surface, and where it applies. "map": front (straight projection),
        side (z from the centre), wrap (distance along the skin from the front midline, so nothing stretches at the sides)"""
        how = q.get('map', 'front'); t = np.clip((s.H / 2 - Y) / s.H, 0, 1); zf, zb = s.zf(t), s.zb(t); c, d = (zb, np.maximum(zf - zb, 1.)) if s.half else ((zf + zb) / 2, np.maximum((zf - zb) / 2, 1.)); x = np.abs(X) if q.get('mirror', True) else X
        if how == 'side': return Z, np.ones(X.shape)
        if how == 'front': return x, (Z > c) * 1.
        w = np.maximum(s.w(t), 1.); per = np.pi / 2 * (w + d) / 2 * (1 + ((w - d) / (w + d)) ** 2 / 4); return np.arctan2(x / w, (Z - c) / d) / (np.pi / 2) * per, np.ones(X.shape)
    def relief(s, f, X, Y, Z):
        t = (s.H / 2 - Y) / s.H; fade = np.clip(np.minimum(t, 1 - t) / .06, 0, 1)      # nothing sticks out where the shell closes at top and chin
        for q in s.sp.get('plates', []):       # raised or sunk panels, later ones lie on top; "mesh_mm" weaves the panel
            px, on = s.flat(q, X, Y, Z); r = poly(px, (s.H / 2 - Y), [(a * s.W, b * s.H) for a, b in q['poly']], q.get('mirror', True) and q.get('map') != 'side') - q.get('round_mm', 0)
            k = np.clip(.5 - r / q.get('edge_mm', 1.6), 0, 1); h = q['mm'] * k * k * (3 - 2 * k)
            if q.get('mesh_mm'): u = np.pi / q['mesh_mm']; h = h + q.get('wire_mm', .9) * k * np.maximum(np.abs(np.cos(u * (px + Y) / 1.414)) ** 6, np.abs(np.cos(u * (px - Y) / 1.414)) ** 6)
            f = f - h * on * fade
        for g in s.sp.get('grooves', []):
            k, on = s.gdist(g, X, Y, Z)
            f = f + g.get('mm', 1.5) * np.exp(-(k / g.get('width_mm', 2.)) ** 2) * on * fade
        return f
    def gdist(s, g, X, Y, Z):
        """distance (mm) to the middle of a groove, and where it applies"""
        pts = np.array(g['pts'], float)
        if g.get('smooth') and len(pts) > 2: u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; pts = PchipInterpolator(u, pts)(np.linspace(0, u[-1], 6 * len(pts)))
        px, on = s.flat(g, X, Y, Z)
        if X.ndim == 3 and g.get('map', 'front') == 'front': px, Y, full = px[:, :, :1], Y[:, :, :1], X.shape
        else: full = X.shape
        return np.broadcast_to(np.min([seg(px, s.H / 2 - Y, (a[0] * s.W, a[1] * s.H), (b[0] * s.W, b[1] * s.H)) for a, b in zip(pts[:-1], pts[1:])], axis=0), full), on
    def norm(s, f, v):
        g = np.gradient(f, v); m = np.sqrt(sum(q * q for q in g)); return f / np.clip(m, .35, 3)
    def cut(s, X, Y, Z):
        """what is open: the neck, the back of a shell mask, the eye holes, the mouth holes"""
        t = np.clip((s.H / 2 - Y) / s.H, 0, 1); c = np.full(X.shape, -1e3); sp = s.sp
        if not sp.get('closed_base'): c = np.maximum(c, -(Y + s.H / 2))
        if s.open: c = np.maximum(c, (s.zb(t) + sp.get('rim_mm', 0 if s.half else 8)) - Z)
        for q in sp.get('trim', []):       # {"axis":"y","below":0.8,"behind":0.3}: scoop out under/behind, e.g. a helmet's nape or a cheek cut
            y0 = s.H / 2 - q['below'] * s.H; z0 = s.zf(np.array(.5)) - q['behind'] * s.D
            k = q.get('slope', 0); c = np.maximum(c, np.minimum(y0 + k * (z0 - Z) - Y, z0 - Z))
        zc = s.zb(t) + (s.zf(t) - s.zb(t)) * .5; e = sp.get('eyes')
        if e and e['style'] != 'none' and e.get('open', True): c = np.maximum(c, np.minimum(-region(e['style'], e, X, Y, s.W, s.H), Z - zc))
        for h in sp.get('holes', []): c = np.maximum(c, np.minimum(-region(h.get('style', 'pair'), h, X, Y, s.W, s.H), Z - zc))
        return c
    def grid(s, v):
        p = 14.; tt = np.linspace(0, 1, 200); zf, zb = s.zf(tt).max(), s.zb(tt).min()
        ax = [np.arange(-s.W / 2 - p, s.W / 2 + p + v, v), np.arange(-s.H / 2 - p, s.H / 2 + p + v, v), np.arange(zb - p, zf + p + 12 + v, v)]
        return ax, np.meshgrid(*ax, indexing='ij')
    def solid(s, G, v, offset=0., smooth=False):
        X, Y, Z = G; f = s.norm(s.body(X, Y, Z), v); top = Y - s.H / 2
        if not smooth: k = np.abs(f) < 14; f = f.copy(); f[k] = s.relief(f[k], X[k], Y[k], Z[k])
        k = s.sp.get('crown_round_mm', 6.); h = np.clip(.5 + .5 * (f - top) / k, 0, 1); f = top * (1 - h) + f * h + k * h * (1 - h)   # smooth max with the crown plane
        if s.sp.get('closed_base'): bot = -Y - s.H / 2; h = np.clip(.5 + .5 * (f - bot) / k, 0, 1); f = bot * (1 - h) + f * h + k * h * (1 - h)
        return f + offset
    def meshes(s, v=1.6, faces=40000):
        ax, G = s.grid(v); G = [g.astype(np.float32) for g in G]; out = s.solid(G, v); inn = s.solid(G, v, s.shell, smooth=True); C = s.cut(*G)
        F = np.maximum(out, -inn); k = 1.2 * v; h = np.clip(.5 + .5 * (F - C) / k, 0, 1); F = C * (1 - h) + F * h + k * h * (1 - h)      # softened by about a grid step, or the edge of an opening comes out as a saw
        parts = {'shell': tomesh(F, ax, v, faces)}
        e = s.sp.get('eyes')
        if e and e['style'] != 'none' and e.get('lens'):
            r = region(e['style'], e, G[0], G[1], s.W, s.H); t = np.clip((s.H / 2 - G[1]) / s.H, 0, 1); zc = (s.zf(t) + s.zb(t)) / 2
            b = s.solid(G, v, e.get('lens_depth_mm', 2.), smooth=True); L = np.maximum(np.maximum(b, -(b + 2.4)), np.maximum(r - 1.2, zc - G[2])); parts['lens'] = tomesh(L, ax, v, 6000)
        # attached parts sit on the outer surface found by a ray from the front or the side
        R = None; s.tips = {}
        if s.sp.get('parts'): bx, g = s.grid(3.); q = tomesh(s.solid([k.astype(np.float32) for k in g], 3., smooth=True), bx, 3., 0); R = trimesh.ray.ray_pyembree.RayMeshIntersector(q)
        back = None
        for i, p in enumerate(s.sp.get('parts', [])):
            if p['type'] == 'strap':
                if p.get('over') and 'back_y' not in p and back is not None: p = dict(p, back_y=back)      # ends on the strap that goes round
                back = p.get('back_y', p['y']) if not p.get('over') else back
                import headfit as hf; s.hd = getattr(s, 'hd', None) or hf.fit(s)[0]; m = hf.strap(s, s.hd, p)
                if m is not None: parts[p.get('name', 'strap' + str(i))] = m
                continue
            for sg in ((1, -1) if p.get('mirror', True) and (abs(p.get('x', 0)) > 1e-6 or 'path_mm' in p or (p.get('on'), -1) in s.tips) else (1,)):
                m = s.part(p, sg, R); 
                if m is not None: parts[p.get('name', p['type'] + str(i)) + ('' if sg == 1 and not p.get('mirror', True) else '_L' if sg == 1 else '_R')] = m
        return parts
    def anchor(s, x, y, R, side=False, z=.5, how='front'):
        if how == 'wrap':     # x is measured along the skin from the front midline
            Y = s.H / 2 - y * s.H; t = np.array(y); w, zf, zb = max(float(s.w(t)), 1.), float(s.zf(t)), float(s.zb(t)); c, d = (zb, zf - zb) if s.half else ((zf + zb) / 2, (zf - zb) / 2); per = np.pi / 2 * (w + d) / 2 * (1 + ((w - d) / (w + d)) ** 2 / 4); th = x * s.W / per * np.pi / 2
            v = np.array([np.sin(th) * w, 0, np.cos(th) * d]); o, d_ = np.array([0, Y, c]) + v * 4, -v / np.linalg.norm(v); loc, _, tri = R.intersects_location([o], [d_], multiple_hits=False)
            if not len(loc): return None, None
            n = R.mesh.face_normals[tri[0]]; return loc[0], n if n @ d_ < 0 else -n
        P = np.array([x * s.W, s.H / 2 - y * s.H, 0.])
        if side: o, d = np.array([np.sign(x) * s.W * 2, P[1], float(s.zb(np.array(y)) + z * (s.zf(np.array(y)) - s.zb(np.array(y))))]), np.array([-np.sign(x), 0, 0.])
        else: o, d = np.array([P[0], P[1], s.D * 4]), np.array([0, 0, -1.])
        loc, _, tri = R.intersects_location([o], [d], multiple_hits=False)
        if not len(loc): return None, None
        n = R.mesh.face_normals[tri[0]]; return loc[0], n if n @ d < 0 else -n
    def part(s, p, sg, R):
        T = p['type']; onto = s.tips.get((p.get('on'), sg), s.tips.get((p.get('on'), 1)))
        if 'on' in p and onto is None: raise SystemExit(f"part {p.get('name', T)}: \"on\" must name a part listed before it, not {p['on']}")
        if onto: a, n = onto
        elif T == 'tube' and 'path_mm' in p: a, n = np.array(p['path_mm'][0], float) * [sg, 1, 1], np.array([0, 0, 1.])
        else: a, n = s.anchor(p['x'] * sg, p['y'], R, p.get('side', False), p.get('z', .5), p.get('map', 'front'))
        if a is None: print('part misses the surface:', p); return None
        if 'dir' in p: n = np.array(p['dir'], float) * [sg, 1, 1]; n /= np.linalg.norm(n)
        lift = p.get('lift_mm', max(0., -float(s.relief(np.zeros(1), *(np.array([q]) for q in a))[0])) if T in ('rivet', 'box') and not onto else 0)      # small parts stand on a plate, not in it
        M = trimesh.geometry.align_vectors([0, 0, 1], n); 
        if T in ('can', 'ring'):
            r, L = p['r_mm'], p.get('len_mm', 10); sink = p.get('sink_mm', 2.5); 
            if T == 'can':
                st = p.get('steps', [[0, 1], [.12, 1.08], [.2, 1.08], [.26, 1], [.8, 1], [.86, 1.06], [1, 1.06]]); prof = [[0, -sink], [r, -sink]] + [[r * b, a_ * L] for a_, b in st] + [[r * .8, L], [r * .74, L * .93], [0, L * .93]]
            else: r2 = p.get('r_in_mm', r * .75); prof = [[r2, -sink], [r, -sink], [r, L * .7], [r - L * .3, L], [r2 + L * .2, L], [r2, L * .7], [r2, -sink]]
            m = trimesh.creation.revolve(np.array(prof, float), sections=p.get('sections', 40))
            if not onto and p.get('seat', True):      # let the foot follow the curved skin, so that no edge floats and none pokes through
                k = np.where(np.isclose(m.vertices[:, 2], -sink))[0]; Q = m.vertices[k].copy(); Q[:, 2] = 40; o = Q @ M[:3, :3].T + a; loc, ray, _ = R.intersects_location(o, np.tile(-n, (len(o), 1)), multiple_hits=False); z = ((loc - a) @ n); ok = z > -45; m.vertices[k[ray[ok]], 2] = np.minimum(z[ok] - sink, L * .6); m = trimesh.Trimesh(m.vertices, m.faces, process=False)
        elif T == 'rivet': m = trimesh.creation.icosphere(2, p['r_mm']); m.vertices *= [1, 1, .6]
        elif T == 'box': m = trimesh.creation.box(p['size_mm'])
        elif T == 'tube':
            pts = [a - n * 3, a + n * p['r_mm']] if onto else [a] if 'path_mm' in p else [a + n * p['r_mm'] * .5]
            pts += [np.array(q, float) * [sg, 1, 1] for q in p.get('path_mm', [])[0 if onto else 1:]]
            for q in p.get('pts', []):
                b, _ = s.anchor(q[0] * sg, q[1], R, q[3] if len(q) > 3 else False); b = np.array([q[0] * sg * s.W, s.H / 2 - q[1] * s.H, 0.]) if b is None else b; pts.append(b + np.array([0, 0, q[2]]))
            pts = np.array(pts); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; U = np.linspace(0, u[-1], max(24, int(u[-1] / 4))); C = PchipInterpolator(u, pts)(U)
            e = C[-1] - C[-2]; s.tips[p.get('name'), sg] = C[-1], e / np.linalg.norm(e); return tube(C, p['r_mm'], p.get('ribs_mm'))
        else: raise SystemExit('unknown part type ' + T)
        s.tips[p.get('name'), sg] = a + n * (lift + (p.get('len_mm', 10) if T in ('can', 'ring') else p['size_mm'][2] / 2 if T == 'box' else p['r_mm'] * .6)), n
        q = p.get('bolts')
        if q and T in ('can', 'ring'):      # a circle of bolt heads on the outer face
            rr = q.get('at_mm', (p['r_mm'] + p.get('r_in_mm', p['r_mm'] * .75)) / 2 if T == 'ring' else p['r_mm'] * .87); B = []
            for a_ in np.arange(q['count']) / q['count'] * 2 * np.pi + np.radians(q.get('turn', 0)): o = trimesh.creation.icosphere(2, q.get('r_mm', 2.5)); o.vertices *= [1, 1, .6]; o.apply_translation([rr * np.cos(a_), rr * np.sin(a_), p.get('len_mm', 10)]); B.append(o)
            m = trimesh.util.concatenate([m] + B)
        m.vertices[:, 2] += lift; m.apply_transform(M); m.apply_translation(a); 
        if m.volume < 0: m.invert()
        return m

def paint(M, V, base):
    """colour per shell vertex: base, then every plate that names a color"""
    X, Y, Z = V.T; C = np.tile(np.array(base, float), (len(V), 1)); f = M.body(X, Y, Z)
    for q in M.sp.get('plates', []):
        if 'color' in q: px, on = M.flat(q, X, Y, Z); r = poly(px, M.H / 2 - Y, [(a * M.W, b * M.H) for a, b in q['poly']], q.get('mirror', True) and q.get('map') != 'side') - q.get('round_mm', 0); C[(r < 0) & (on > 0) & (f > -.6 * M.shell)] = q['color']
    return C.clip(0, 255).astype(np.uint8)

def tube(C, r, ribs=None, k=16):
    if ribs: 
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; U = np.arange(0, L[-1], ribs / 5); C = np.c_[[np.interp(U, L, C[:, i]) for i in range(3)]].T; rr = r * (1 + .13 * np.sin(2 * np.pi * U / ribs))
    else: rr = np.full(len(C), float(r))
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.cross(T[0], [0, 1, 0]); N = N if np.linalg.norm(N) > .1 else np.cross(T[0], [1, 0, 0]); N /= np.linalg.norm(N); V = []
    for c, t, q in zip(C, T, rr):
        N = N - t * (N @ t); N /= np.linalg.norm(N); B = np.cross(t, N); a = np.arange(k) / k * 2 * np.pi; V.append(c + q * (np.outer(np.cos(a), N) + np.outer(np.sin(a), B)))
    n = len(C); I = np.arange(n * k).reshape(n, k); J = np.roll(I, -1, 1); F = np.vstack([np.c_[I[:-1].ravel(), J[:-1].ravel(), J[1:].ravel()], np.c_[I[:-1].ravel(), J[1:].ravel(), I[1:].ravel()]])
    V = np.vstack(V + [C[:1], C[-1:]]); F = np.vstack([F, np.c_[J[0], I[0], np.full(k, n * k)], np.c_[I[-1], J[-1], np.full(k, n * k + 1)]]); m = trimesh.Trimesh(V, F, process=False); 
    if m.volume < 0: m.invert()
    return m

def tomesh(F, ax, v, faces):
    F = np.where(np.abs(F) < .02 * v, np.where(F < 0, -.02 * v, .02 * v), F)      # a surface through grid points gives squashed triangles and tears
    F = np.pad(F, 1, constant_values=20.); V, T, _, _ = marching_cubes(F.astype(np.float32), 0.); V = (V - 1) * v + [a[0] for a in ax]
    m = trimesh.Trimesh(V, T[:, ::-1], process=True)
    if m.volume < 0: m.invert()
    c = m.split(only_watertight=False)
    if len(c) > 1: m = trimesh.util.concatenate([q for q in c if len(q.faces) > .01 * len(m.faces)])
    trimesh.smoothing.filter_taubin(m, .5, .53, 6)
    if faces and len(m.faces) > faces:
        import fast_simplification as fs
        for agg in (3, 5, 7, 1):      # thinning can tear a closed mesh: try again more gently, then patch, and keep the full mesh if nothing works
            a, b = fs.simplify(m.vertices.astype(np.float32), m.faces, target_count=int(faces), agg=agg); q = trimesh.Trimesh(a, b, process=True)
            if not q.is_watertight: trimesh.repair.fill_holes(q); q.fix_normals()
            if q.is_watertight or not m.is_watertight: return q
        print(f'kept {len(m.faces)} triangles: thinning to {faces} would have left holes')
    return m

def pokes(spec, parts):
    """how many mm each part sticks out of the inner wall, towards the wearer's face"""
    from scipy.interpolate import RegularGridInterpolator as I
    M = Mask(spec); ax, G = M.grid(2.); f = I(ax, -2. * distance_transform_edt(M.solid([k.astype(np.float32) for k in G], 2., smooth=True) < 0), bounds_error=False, fill_value=0.); o = {}
    for k, m in parts.items():
        if k in ('shell', 'lens') or k in [p.get('name') for p in spec.get('parts', []) if p['type'] == 'strap']: continue
        V = m.vertices; t = np.clip((M.H / 2 - V[:, 1]) / M.H, 0, 1); q = V[V[:, 2] > M.zb(t)]; o[k] = max(0., float(-f(q).min() - M.shell)) if len(q) else 0.
    return o

COL = dict(shell=(150, 146, 138), lens=(196, 120, 40), ring=(176, 134, 72), can=(120, 96, 66), tube=(74, 64, 58), strap=(60, 50, 44), rivet=(186, 146, 84), box=(120, 116, 110))
def build(spec, out, voxel=1.6, faces=40000):
    M = Mask(spec); parts = M.meshes(voxel, spec.get('faces', faces)); sc = trimesh.Scene()
    types = {p.get('name', p['type'] + str(i)): p['type'] for i, p in enumerate(spec.get('parts', []))}
    for k, m in parts.items():
        ty = 'shell' if k == 'shell' else 'lens' if k == 'lens' else types.get(k[:-2], types.get(k, 'can')); col = spec.get('colors', {}).get(k, spec.get('colors', {}).get(ty, COL[ty]))
        q = m.copy(); q.vertices = q.vertices / 1000
        if k == 'shell' and any('color' in p for p in spec.get('plates', [])): q.visual = trimesh.visual.ColorVisuals(q, vertex_colors=np.c_[paint(M, m.vertices, col), np.full(len(m.vertices), 255)]); sc.add_geometry(q, node_name=k, geom_name=k); continue
        q.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(name=k, baseColorFactor=[*(int(c) for c in col), 255], metallicFactor=.2 if ty in ('shell', 'lens') else .8, roughnessFactor=.6)); sc.add_geometry(q, node_name=k, geom_name=k)
    sc.export(out); return parts

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('spec'); a.add_argument('out'); a.add_argument('--voxel', type=float, default=1.6); a.add_argument('--faces', type=int, default=40000); a = a.parse_args()
    for k, m in build(json.load(open(a.spec)), a.out, a.voxel, a.faces).items(): print(f'{k:16s} {len(m.faces):7d} triangles  watertight {m.is_watertight}  size mm {np.round(m.extents, 1)}')

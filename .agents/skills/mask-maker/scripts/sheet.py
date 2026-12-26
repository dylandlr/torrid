#!/usr/bin/env python3
"""Blueprint sheet and the four clean view pictures for an image-to-3D service.

  python sheet.py spec.json blockout.glb outdir [--size 1536] [--quick]

Writes front.png, left.png, back.png, right.png (orthographic, same scale, plain white; left = the wearer's own left side,
nose to the left edge, no shine), guide.png (the four as one 2x2 picture for an image model to paint over) and blueprint.png."""
import argparse, json, os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import maskgeo as g, blockout as b, headfit as hf, trimesh, textwrap
INK, DIM, PAPER = (28, 40, 60), (40, 90, 150), (250, 250, 247)
def font(s):
    try: return ImageFont.truetype('DejaVuSans.ttf', s)
    except OSError: return ImageFont.load_default(s)
def views(glb, size, clay=False, ao=24):
    m = g.load(glb); V = m['V']; c = (V.min(0) + V.max(0)) / 2; c[0] = 0; h = np.abs(V - c).max() * 1.08; r = g.Ray(m); o = {}
    for k in ('front', 'left', 'back', 'right'):
        im, d, f, _ = r.view(*g.DIRS[k], n=size, half=h, clay=clay, ao=ao, centre=c, shine=0); a = np.asarray(im).copy(); a[np.isnan(d)] = 255; o[k] = (Image.fromarray(a), d, f)
    return o, h, c, m, r
def lines(d, f, r, half, M=None, k='front', c=None):
    """ink the outline, depth steps and creases"""
    e = np.zeros(d.shape, bool); z = np.nan_to_num(d, nan=-9); s = half * .012; n = np.where((f >= 0)[..., None], r.fn[np.maximum(f, 0)], 0)
    for ax in (0, 1): e |= np.abs(z - np.roll(z, 1, ax)) > s; e |= ((n * np.roll(n, 1, ax)).sum(2) < .75) & (f >= 0) & (np.roll(f, 1, ax) >= 0)
    if M is not None and M.sp.get('grooves'):      # thin grooves are shallower than a depth step, so draw them from the blueprint
        n = len(d); q = (np.arange(n) + .5) / n * 2 - 1; X, Y = np.meshgrid(q * half, -q * half); ok = ~np.isnan(d); P = (np.stack([X[ok], Y[ok], d[ok]], -1) @ g.rot(*g.DIRS[k]).T + c) * 1000
        near = np.abs(M.body(*P.T)) < 7; hit = np.zeros(len(P), bool)
        for q in M.sp['grooves']: u, on = M.gdist(q, *P.T); hit |= (u < max(.6, half * 1000 / n * 1.6)) & (on > 0) & near
        e[ok] |= hit
    l, n = nd.label(e, np.ones((3, 3))); return np.r_[0, nd.sum(e, l, range(1, n + 1))][l] > 26 if n else e      # drop the crumbs a woven panel leaves
def cut(meshes, axis, at):
    """where a plane x = at (axis 0) or y = at (axis 1) cuts the parts: line pieces in mm"""
    n = np.eye(3)[axis]; return [trimesh.intersections.mesh_plane(m, n, n * at) for m in meshes]
def main(a):
    os.makedirs(a.out, exist_ok=True); sp = json.load(open(a.spec)); M = b.Mask(sp); n = a.size; o, h, c, m, r = views(a.glb, n, ao=4 if a.quick else 24); shade = 3 if a.quick else 16
    for k in o: o[k][0].save(f'{a.out}/{k}.png')
    G = Image.new('RGB', (2 * n, 2 * n), 'white'); [G.paste(o[k][0], ((i % 2) * n, (i // 2) * n)) for i, k in enumerate(o)]; G.save(f'{a.out}/guide.png')
    H, fit = hf.fit(M); Hm = trimesh.Trimesh(H.vertices / 1000, H.faces, process=False); hr = g.Ray(dict(V=Hm.vertices, F=Hm.faces))
    s, pad, B, HB = 560, 70, 200, (120, 150, 190); P = Image.new('RGB', (4 * s + 5 * pad, 120 + 2 * (s + 70) + 640), PAPER); D = ImageDraw.Draw(P); tx = lambda x, y, t, z=17, col=DIM, an='la': D.text((x, y), t, fill=col, font=font(z), anchor=an)
    tx(pad, 24, sp.get('name', 'mask').upper(), 34, INK); tx(pad, 68, f"family {sp['family']}   wall {M.shell:.1f} mm   grid 20 mm   sizes are design values   pale blue: an average head, for scale", 18)
    def frame(i, row, half, name, y=0., x=0.):
        """one panel with a mm grid; returns functions from mm to pixels"""
        x0, y0 = pad + i * (s + pad), 120 + row * (s + 70); X, Y = (lambda v: x0 + s / 2 + (v - x) / (2 * half) * s), (lambda v: y0 + s / 2 - (v - y) / (2 * half) * s)
        for t in np.arange(-3000, 3001, 20):
            if x0 <= X(t) <= x0 + s: D.line((X(t), y0, X(t), y0 + s), fill=(226, 232, 238))
            if y0 <= Y(t) <= y0 + s: D.line((x0, Y(t), x0 + s, Y(t)), fill=(226, 232, 238))
        tx(x0 + 4, y0 + s + 6, name, 20, INK); return x0, y0, X, Y
    def draw(i, row, half, k, name, ghost=True):
        cc = c if row == 0 else np.array([0, c[1], c[2]]); f0 = frame(i, row, half * 1000, name, *( (c[1] * 1000, 0) if k != 'top' else (-c[2] * 1000, 0))); x0, y0 = f0[:2]; q = r.view(*g.DIRS[k], n=2 * s, half=half, clay=True, ao=0, centre=cc); d, f = q[1], q[2]; e = lines(d, f, r, half, M, k, cc); A = np.asarray(P.crop((x0, y0, x0 + s, y0 + s)).resize((2 * s, 2 * s))).copy()
        if ghost: u = hr.view(*g.DIRS[k], n=2 * s, half=half, clay=True, ao=0, centre=cc)[1]; v = ~np.isnan(u); ed = v & ~nd.binary_erosion(v, iterations=2); A[v] = (A[v] * .75 + np.array([214, 228, 244]) * .25).astype(np.uint8); A[ed] = HB
        A[~np.isnan(d)] = (A[~np.isnan(d)] * .15 + np.array([225, 232, 240]) * .85).astype(np.uint8); A[e] = INK; P.paste(Image.fromarray(A).resize((s, s), Image.LANCZOS), (x0, y0)); return f0
    def hd(x1, x2, y, t): D.line((x1, y, x2, y), fill=DIM, width=2); [D.line((x, y - 6, x, y + 6), fill=DIM, width=2) for x in (x1, x2)]; tx((x1 + x2) / 2, y - 24, t, an='ma')
    def vd(x, y1, y2, t): D.line((x, y1, x, y2), fill=DIM, width=2); [D.line((x - 6, y, x + 6, y), fill=DIM, width=2) for y in (y1, y2)]; tx(x - 8, (y1 + y2) / 2, t, an='rm')
    # row 1: four sides
    x0, y0, X, Y = draw(0, 0, h, 'front', 'FRONT'); draw(1, 0, h, 'left', "LEFT (wearer's)"); draw(2, 0, h, 'back', 'BACK', False); draw(3, 0, h, 'right', "RIGHT (wearer's)")
    hd(X(-M.W / 2), X(M.W / 2), max(y0 + 26, Y(M.H / 2) - 14), f'{M.W:.0f}'); vd(pad - 6, Y(M.H / 2), Y(-M.H / 2), f'{M.H:.0f}'); e = sp.get('eyes')
    if e and e['style'] != 'none':
        ye = Y(M.H / 2 - e['yc'] * M.H); D.line((pad, ye, pad + s, ye), fill=(190, 70, 50)); tx(pad + s - 4, ye - 20, f"eye line {e['yc']:.2f}", 16, (190, 70, 50), 'ra')
        if e.get('xo'): hd(X(-e['xo'] * M.W), X(e['xo'] * M.W), ye + 46, f"{2 * e['xo'] * M.W:.0f} centre to centre")
    E = np.ptp(m['V'], 0) * 1000; tx(pad + 2 * s + pad - 4, y0 + 4, f'shell depth {M.D:.0f}', an='ra'); tx(pad + 2 * s + pad - 4, y0 + s - 24, f'with all parts: {E[0]:.0f} wide, {E[1]:.0f} high, {E[2]:.0f} deep', 16, an='ra')
    # row 2: from above, two real cuts with the head inside, and worn
    draw(0, 1, h, 'top', 'TOP (front down)'); sc = trimesh.load(a.glb, force='scene'); parts = [(str(k), trimesh.Trimesh(trimesh.transform_points(sc.geometry[sc.graph[k][1]].vertices, sc.graph[k][0]) * 1000, sc.geometry[sc.graph[k][1]].faces, process=False)) for k in sc.graph.nodes_geometry]; col = lambda k: INK if k == 'shell' else (40, 150, 170) if k == 'lens' else (176, 120, 40)
    k_ = H.vertices[H.vertices[:, 1] > -M.H / 2]; za, zz = max(float(M.zf(np.linspace(0, 1, 50)).max()) + 15, k_[:, 2].max()), min(float(M.zb(np.linspace(0, 1, 50)).min()), k_[:, 2].min()); zm = (za + zz) / 2; hs = max(M.H, M.W, za - zz) * .58
    def section(i, name, axis, at, cx, cy, u):
        _, y0, X, Y = frame(i, 1, hs, name, cy, cx); x0 = pad + i * (s + pad); box = (x0, y0, x0 + s, y0 + s); I = Image.new('RGBA', P.size); d = ImageDraw.Draw(I)
        for k, q in [('head', H), *parts]:
            for v in cut([q], axis, at)[0]: v = u(v); d.line([(X(v[0][0]), Y(v[0][1])), (X(v[1][0]), Y(v[1][1]))], fill=HB if k == 'head' else col(k), width=2 if k == 'head' else 3)
        P.paste(I.crop(box), (x0, y0), I.crop(box))
    ey = M.H / 2 - (e['yc'] if e and e['style'] != 'none' else .45) * M.H
    section(1, 'CUT THROUGH THE MIDDLE (nose left)', 0, 1., -zm, 0, lambda v: np.c_[-v[:, 2], v[:, 1]]); section(2, 'CUT AT THE EYE LINE (from above)', 1, ey, 0, -zm, lambda v: np.c_[v[:, 0], -v[:, 2]])
    L = [f"closest point {fit['room']:.0f} mm, at the {fit['where']}" if fit.get('room') is not None else ''] + ([f"eye to lens {fit['eye_to_lens']:.0f} mm"] if fit.get('eye_to_lens') is not None else []) + ([f"sides of the rim {fit['rim_gap']:.0f} mm off the head"] if fit.get('rim_gap') is not None else []); tx(pad + s + pad + 4, 120 + 2 * s + 70 + 32, ',  '.join(t for t in L if t), 16)
    V, F, UV, VC, MI = m['V'], m['F'], m['UV'], m['VC'], m['M']; w = dict(V=np.vstack([V, Hm.vertices]), F=np.vstack([F, Hm.faces + len(V)]), UV=np.vstack([UV, np.zeros((len(Hm.vertices), 2))]), VC=np.vstack([VC, np.full((len(Hm.vertices), 3), 255.)]), M=np.r_[MI, np.full(len(Hm.faces), len(m['mats']))], mats=m['mats'] + [(None, np.array([214, 208, 200.]))])
    im, d, _, _ = g.Ray(w).view(38, 8, n=2 * s, half=max(h * .95, .17), ao=shade, centre=np.array([0, c[1] * .6, c[2] * .6])); q = np.asarray(im).copy(); q[np.isnan(d)] = PAPER; x0 = pad + 3 * (s + pad); y0 = 120 + s + 70; P.paste(Image.fromarray(q).resize((s, s), Image.LANCZOS), (x0, y0)); tx(x0 + 4, y0 + s + 6, 'WORN', 20, INK); Image.fromarray(q).save(f'{a.out}/worn.png')
    # row 3: formula sections, table, parts, notes
    y1 = 120 + 2 * (s + 70) + 20; tx(pad, y1, 'SECTION FORMULA  |x / w|^n + |z / d|^n = 1  (from above, front down)', 20, INK)
    for i, t in enumerate([.1, .25, .4, .55, .7, .85]):
        cx = pad + 100 + i * 200; cy = y1 + 140; k = 180 / max(M.W, M.D); w_, zf, zb, nn = (float(q(np.array(t))) for q in (M.w, M.zf, M.zb, M.n)); a_ = np.linspace(0, 2 * np.pi, 121); C, S_ = np.cos(a_), np.sin(a_); dz = (zf - zb) if M.half else (zf - zb) / 2; px = np.sign(C) * np.abs(C) ** (2 / nn) * w_; pz = np.maximum(np.sign(S_), 0 if M.half else -1) * np.abs(S_) ** (2 / nn) * dz - (dz / 2 if M.half else 0)
        D.line([(cx + u * k, cy + v * k) for u, v in zip(px, pz)], fill=INK, width=3); D.text((cx, cy + 104), f't {t:.2f}   n {nn:.1f}\n{2 * w_:.0f} x {zf - zb:.0f}', fill=DIM, font=font(16), anchor='ma', align='center')
    y2 = y1 + 320; tx(pad, y2 - 4, 'PROFILE TABLE (mm, t = 0 at the top)', 20, INK); cols = [('t', 'half width', 'front', 'back')] + [(f'{t:.2f}', *(f'{float(q(np.array(t))):.0f}' for q in (M.w, M.zf, M.zb))) for t in np.linspace(0, 1, 11)]
    for i, row in enumerate(cols): [tx(pad + (0 if i == 0 else 60) + i * 100, y2 + 34 + j * 30, v, col=INK if i == 0 or j == 0 else DIM) for j, v in enumerate(row)]
    xr = pad + 1340; tx(xr, y1, 'PARTS', 20, INK); L = [f"{p.get('name', p['type'])}: {p['type']}" + (f", {2 * p['r_mm']:.0f} mm across" if 'r_mm' in p else '') + (f", {p['len_mm']} mm long" if 'len_mm' in p else '') + (f", {p.get('width_mm', 20)} mm wide" if p['type'] == 'strap' else '') + (', pair' if p.get('mirror', True) and p.get('x') else '') for p in sp.get('parts', [])] or ['none']
    import re; o_ = {}      # repeats like "bolt 1", "bolt 2" become one line, big parts first
    for p, t in zip(sp.get('parts', []), L): n_ = re.sub(r'[ _-]*\d+$', '', p.get('name', p['type'])); q = o_.setdefault(n_, [0, 0, t.split(':', 1)[-1]]); q[0] += 1; q[1] = max(q[1], p.get('r_mm', 0) * 2, *p.get('size_mm', [0]), p.get('width_mm', 20) if p['type'] == 'strap' else 0) if p['type'] != 'tube' else 1e3
    L = [f"{n_}{f' x{q[0]}' if q[0] > 1 else ''}:{q[2]}" for n_, q in sorted(o_.items(), key=lambda u: -u[1][1])] or ['none']
    L = L if len(L) < 21 else L[:19] + [f'and {len(L) - 19} more, see the spec']; [tx(xr, y1 + 34 + i * 26, t) for i, t in enumerate(L)]; xm = xr + 520; tx(xm, y1, 'NOTES', 20, INK); y = y1 + 34
    for t in sp.get('notes', []):
        for l in textwrap.wrap('- ' + t, 60): tx(xm, y, l); y += 25
    P.save(f'{a.out}/blueprint.png'); print('wrote', a.out)
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('spec'); p.add_argument('glb'); p.add_argument('out'); p.add_argument('--size', type=int, default=1536); p.add_argument('--quick', action='store_true', help='small and rough, for a look between rounds'); a = p.parse_args(); a.size = 640 if a.quick else a.size; main(a)

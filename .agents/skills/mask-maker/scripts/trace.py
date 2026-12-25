#!/usr/bin/env python3
"""Sketch -> first blueprint spec. Traces the outline of a front sketch and a side sketch.

  python trace.py --front front.png --side side.png --height-mm 240 --family FM --out spec.json [--side-faces left|right]

The sketches need a plain light background; the side sketch shows the mask from one side, facing left or right
(right = its nose points to the right edge of the picture). --inner also reads the closed
shapes inside the front outline (visor, panels). Place open lines yourself: find the pixels in the picture and convert them with
  python trace.py --front front.png --side side.png ... --pix front:512,300 front:610,300 side:220,310
which prints x, y for a "front" drawing and x, y with "map": "side" for a side one. Without a side sketch the family's median profile is used."""
import argparse, json, os, numpy as np
from PIL import Image
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__))
T = np.r_[0, .02, .04, .07, np.linspace(.1, .9, 17), .93, .96, .98, 1]
def outline(path, thr=None):
    im = Image.open(path); im = Image.alpha_composite(Image.new('RGBA', im.size, 'white'), im.convert('RGBA')).convert('RGB'); a = np.asarray(im, float)
    k = 900 / max(a.shape[:2]); 
    if k < 1: a = np.asarray(im.resize([int(s * k) for s in im.size], Image.LANCZOS), float)
    e = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)]); bg = np.median(e, 0)
    d = np.abs(a - bg).max(2); m = d > (thr or max(10, 4 * np.median(np.abs(e - bg)) + 8)); m = np.pad(m, 6); m = nd.binary_closing(m, iterations=3); m = nd.binary_fill_holes(m); m = nd.binary_opening(m, iterations=1)
    global BOX; l, n = nd.label(m)
    if not n: raise SystemExit('no outline found in ' + path)
    m = l == 1 + np.argmax(nd.sum(m, l, range(1, n + 1))); ys, xs = np.where(m); BOX = (xs.min() - 6, ys.min() - 6, min(k, 1.), ys.max() + 1 - ys.min()); return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
def rows(m, H):
    out = []
    for t in T:
        i = int(np.clip(round(t * (H - 1)), 1, H - 2)); q = np.where(m[max(0, i - 1):i + 2].any(0))[0]; out.append((q.min(), q.max() + 1) if len(q) else (np.nan, np.nan))
    return np.array(out, float)
def smooth(x):
    """take the pixel steps out of a curve without moving its ends"""
    x = np.array(x, float); g = np.isfinite(x); x = np.interp(T, T[g], x[g]); from scipy.interpolate import make_smoothing_spline as S; y = S(T, x, w=np.r_[30, np.ones(len(T) - 2), 30], lam=2e-7)(T); return y
def inner(a, F, B, H, mid, W, sp):
    """closed shapes drawn inside the front outline: a visor, a panel, an eye. Prints each one in spec coordinates"""
    from skimage.measure import approximate_polygon, find_contours; from PIL import ImageDraw
    W *= H; im = Image.open(a.front); im = Image.alpha_composite(Image.new('RGBA', im.size, 'white'), im.convert('RGBA')).convert('RGB'); k = B[2]; im = im.resize([int(s * k) for s in im.size], Image.LANCZOS) if k < 1 else im; A = np.pad(np.asarray(im, float), ((6, 6), (6, 6), (0, 0)), mode='edge')
    x0, y0 = B[0] + 6, B[1] + 6; A = A[y0:y0 + F.shape[0], x0:x0 + F.shape[1]]; G = np.max([nd.gaussian_gradient_magnitude(A[..., i], 1.) for i in range(3)], 0); l, n = nd.label((G < 9) & nd.binary_erosion(F, iterations=3)); size = nd.sum(l > 0, l, range(1, n + 1)); R = im.convert('RGB'); D = ImageDraw.Draw(R); out = []
    for i in np.argsort(-size)[:24]:
        if size[i] < .003 * F.sum(): break
        if size[i] > .6 * F.sum(): continue      # the face around everything else
        m = nd.binary_dilation(nd.binary_fill_holes(l == i + 1), iterations=2); q = max(find_contours(np.pad(m, 1).astype(float), .5), key=len) - 1; q = approximate_polygon(q, .004 * H)[:-1]; P = [[round(float((x - mid) / W), 3), round(float(y / H), 3)] for y, x in q]
        c = q.mean(0); D.text((c[1] + x0 - 6, c[0] + y0 - 6), str(len(out)), fill=(200, 30, 30), font_size=26); out.append(P); print(f'inner shape {len(out) - 1}: {100 * size[i] / F.sum():.1f}% of the front, x {min(p[0] for p in P):+.2f} to {max(p[0] for p in P):+.2f}, y {min(p[1] for p in P):.2f} to {max(p[1] for p in P):.2f}, {len(P)} points')
    base = os.path.splitext(a.out)[0]; R.save(base + '_inner.png'); json.dump(out, open(base + '_inner.json', 'w')); print(f'wrote {base}_inner.json (the outlines, use as "poly" with "mirror": false) and {base}_inner.png (which number is which)')
def main(a):
    F = outline(a.front); FB = BOX; H = F.shape[0]; r = rows(F, H); mid = np.median((r[:, 0] + r[:, 1]) / 2); w = np.maximum(r[:, 1] - mid, mid - r[:, 0]) if a.widest else (r[:, 1] - r[:, 0]) / 2
    skew = float(np.abs((r[:, 0] + r[:, 1]) / 2 - mid).max() / H); sp = dict(name=a.name, family=a.family, height_mm=a.height_mm)
    sp['width'] = [[float(t), round(float(x / H), 4)] for t, x in zip(T, smooth(w))]
    G = json.load(open(os.path.join(HERE, '../references/ranges.json')))[a.family]
    if a.side:
        S = outline(a.side); SB = BOX; h = S.shape[0]; q = rows(S, h) / h; 
        if a.side_faces == 'left': q = 1 * S.shape[1] / h - q[:, ::-1]
        c = (np.nanmax(q[:, 1]) + np.nanmin(q[:, 0])) / 2; sp['front'] = [[float(t), round(float(x - c), 4)] for t, x in zip(T, smooth(q[:, 1]))]; sp['back'] = [[float(t), round(float(x - c), 4)] for t, x in zip(T, smooth(q[:, 0]))]
        if abs(h / S.shape[1] - 0) and a.verbose: print('side picture depth / height', round(S.shape[1] / h, 3))
    else: sp['front'], sp['back'] = G['profile_front'], G['profile_back']
    sp['section_n'] = round(G['section_n']['median'], 2); sp['shell_mm'] = 5; sp['open_back'] = a.family in ('FM', 'HM', 'GM')
    if a.family in ('HC', 'HO', 'DH') and min(w[-1] / H, w[-3] / H) < .2: print('NOTE the drawing closes at the bottom: no way in for a head. Ask for a neck opening (cut the lower part with "trim", or widen the last profile points), or set "closed_base": true to keep it as drawn')
    W = 2 * float(np.nanmax(w)) / H
    for t in a.pix or []:
        k, v = t.split(':'); u, v = map(float, v.split(',')); B = FB if k == 'front' else SB; y = (v * B[2] - B[1]) / B[3]; x = (u * B[2] - B[0]) / B[3]
        if k == 'front': print(f'{t}: x {(x - mid / H) / W:+.3f}  y {y:.3f}')
        else: z = (S.shape[1] / h - x if a.side_faces == 'left' else x) - c; print(f'{t}: x {z / W:+.3f}  y {y:.3f}  with "map": "side"')
    if a.inner: inner(a, F, FB, H, mid, W, sp)
    json.dump(sp, open(a.out, 'w'), indent=1); print(f"{a.out}: width/height {2 * np.nanmax(w) / H:.3f} (typical {G['W_H']['p10']:.2f} to {G['W_H']['p90']:.2f}), left-right lean {100 * skew:.1f}% of height" + (' - the sketch is lopsided, check it is a true front view' if skew > .03 else ''))
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--front', required=True); p.add_argument('--side'); p.add_argument('--side-faces', default='right', choices=['left', 'right']); p.add_argument('--height-mm', type=float, required=True)
    p.add_argument('--family', default='FM', choices=['FM', 'HM', 'GM', 'HC', 'HO', 'DH']); p.add_argument('--name', default='mask'); p.add_argument('--out', required=True); p.add_argument('--widest', action='store_true', help='use the wider half of a lopsided sketch'); p.add_argument('--pix', nargs='*', help='front:u,v or side:u,v pixels to convert'); p.add_argument('--inner', action='store_true', help='also list the closed shapes drawn inside the front outline'); p.add_argument('--verbose', action='store_true'); main(p.parse_args())

#!/usr/bin/env python3
"""New mask shapes from a small trained model. Free, no extra packages, about ten seconds a shape.

  python suggest.py --kind open --n 8 --seed 1 --out ideas/        open = face masks, closed = helmets

The model draws the curves of the formula in references/spec.md, so every shape is smooth and every idea is a blueprint
file that can be edited. Shapes that an average head cannot wear, or that lie too near a known design, are thrown away.
Writes ideas/sheet.png and ideas/idea0.json, idea1.json, ... Pick one, then design on top of it. The eyes are not drawn by
the model: they are placed by the measured rules. references/generator.md says how it was trained and how good it is."""
import argparse, json, math, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); HERE = os.path.dirname(os.path.abspath(__file__)); T = np.linspace(.04, .96, 24)
def draw(kind, n, r, steps=100):
    """diffusion sampler: noise -> 16 numbers -> 24 half widths, 24 fronts, 24 backs (all / height) and the exponent"""
    d = np.load(f'{HERE}/../assets/generator.npz'); w = {k.split('_', 1)[1]: d[k].astype(float) for k in d.files if k.startswith(kind + '_')}; x = r.normal(size=(n, len(w['sd']))); f = np.array([1, 3, 9, 27.]); act = lambda q: q / (1 + np.exp(-q)); ts = np.linspace(.999, 0, steps + 1)
    for a_, b_ in zip(ts[:-1], ts[1:]):
        h = np.c_[x, np.tile(np.r_[np.sin(a_ * f), np.cos(a_ * f)], (n, 1))]; h = act(h @ w['p0'].T + w['p1']); h = act(h @ w['p2'].T + w['p3']); v = h @ w['p4'].T + w['p5']
        a, s = np.cos(a_ * np.pi / 2), np.sin(a_ * np.pi / 2); x0 = a * x - s * v; e = s * x + a * v; x = np.cos(b_ * np.pi / 2) * x0 + np.sin(b_ * np.pi / 2) * e
    return w['mu'] + (x * w['sd']) @ w['V']
def spec(x, kind, r, R, i, height):
    """curves -> blueprint, with the ends closed off and plain eyes in a usual place"""
    w, f, b, n = np.maximum(x[:24], .03), x[24:48].copy(), x[48:72].copy(), float(np.clip(x[72] * 10, 1.5, 3.5)); op = kind == 'open'; f = np.maximum(f, b + .04); fam = 'FM' if op else 'HC'
    if op: k = np.interp(T, [0, .12, .3], [1, 1, 0]); b = np.maximum(b, k * np.minimum(-.02 - .8 * T, f - .05) + (1 - k) * -9); f = np.maximum(f, b + .04)       # the rim runs over the forehead, not over the crown
    U = np.r_[0, .012, .03, .055, .085, T[T > .1]]; cap = np.sqrt(1 - (1 - np.clip(U / .115, 0, 1)) ** 2) * .92 + .08; at = lambda c: np.interp(U, T, c); w_ = at(w); w_[:5] = np.maximum(w_[:5], .8 * np.interp(.12, T, w)); w_ = w_ * cap      # round the crown off
    mid = (at(f)[5] + at(b)[5]) / 2; f_, b_ = at(f), at(b); f_, b_ = (np.maximum(b_ + (f_ - b_) * np.maximum(cap, .3), b_ + .03), b_) if op else (mid + (np.maximum(f_, .8 * (f_[5] - mid) + mid) - mid) * cap, mid + (np.minimum(b_, .8 * (b_[5] - mid) + mid) - mid) * cap)
    row = lambda c, z: [[round(float(t), 3), round(float(v), 4)] for t, v in zip(U, c)] + [[1, round(float(z), 4)]]
    q = R[fam]; W = 2 * w.max(); yc = float(np.clip(r.normal(q['eye_yc']['median'], .025), .36, .54)); H = height or float(np.clip(max((153 + 12 + 10 if op else 154 + 12 + 14) / (2 * np.interp(yc, T, w)), 0 if op else 240 / (f.max() - b.min()), 225 if op else 270), 0, 330 if op else 360))
    s = dict(name=f'idea {i}', family=fam, height_mm=round(H), width=row(w_, .6 * w[-1] if op else w[-1]), front=row(f_, b[-1] + .75 * (f[-1] - b[-1]) if op else f[-1]), back=row(b_, b[-1]), section_n=round(n, 2), shell_mm=5, open_back=op, padding_mm=6)
    if op or r.random() < .35: s['eyes'] = dict(style='pair', yc=round(yc, 3), xo=round(float(np.clip(35 / (W * H), .14, .25)), 3), w=round(float(np.clip(r.uniform(46, 66) / (W * H), .15, .36)), 3), h=round(float(r.uniform(.07, .14)), 3), tilt=round(float(r.choice([0, 0, 6, 12, -8]))), round=.8, socket_mm=3, socket_margin_mm=12, rim_mm=1.5)
    else: s['eyes'] = dict(style='visor', yc=round(yc, 3), w=round(float(r.uniform(.6, .85)), 3), h=round(float(r.uniform(.08, .2)), 3), tilt=0, round=.7, socket_mm=3, socket_margin_mm=10, rim_mm=1.5, lens=True)
    return s
def reject(s, F):
    """why this shape is no use, or None"""
    import blockout as b, headfit as hf, check as c
    M = b.Mask(s); bad = [k for k, ok, _ in c.wear(s) if not ok]
    if bad: return bad[0]
    f = c.finger(dict(_w=M.w(T) / M.H, _zmid=M.zf(T) / M.H, _zback=M.zb(T) / M.H)); f[24:72] -= f[24:48].max(); g = np.array([np.r_[q['f'][:24], np.array(q['f'][24:72]) - max(q['f'][24:48])] for q in F['masks']]); d = min(c.dist(f, q) for q in g)
    if d < F['too_close']: return 'too near a known design'
    h, o = hf.fit(M)
    if o['room'] is None or o['room'] < 1: return 'head does not fit'
    if o.get('eye_to_lens') is None or not 8 <= o['eye_to_lens'] <= (45 if s['open_back'] else 70): return 'lens too far or too near'
    if o.get('neck') and (o['neck'][0] < 125 or o['neck'][1] < 150): return 'neck too narrow'
    if s['open_back'] and (o.get('rim_gap') or 0) > 45: return 'rim stands off the head'
def main(a):
    import maskgeo as g, blockout as b; from PIL import Image, ImageDraw; from collections import Counter
    os.makedirs(a.out, exist_ok=True); r = np.random.default_rng(a.seed); R = json.load(open(f'{HERE}/../references/ranges.json')); F = json.load(open(f'{HERE}/../references/fingerprints.json')); out, why = [], Counter()
    for _ in range(12):
        for x in draw(a.kind, 24, r):
            if len(out) == a.n: break
            s = spec(x, a.kind, r, R, len(out), a.height_mm); k = reject(s, F)
            while k in ('head does not fit', 'neck too narrow') and not a.height_mm and s['height_mm'] < 320: s['height_mm'] = round(s['height_mm'] * 1.08); k = reject(s, F)      # a bit larger may do
            why[k or 'kept'] += 1
            if not k: out.append(s)
        if len(out) == a.n: break
    print(dict(why)); S = 300; W = Image.new('RGB', (S * 3 * 2, S * math.ceil(len(out) / 2)), 'white'); D = ImageDraw.Draw(W)
    for i, s in enumerate(out):
        json.dump(s, open(f'{a.out}/idea{i}.json', 'w'), indent=1); b.build(s, f'{a.out}/idea{i}.glb', 2.2, 40000); q = g.Ray(g.pose(g.load(f'{a.out}/idea{i}.glb'), 0, False)); x, y = (i % 2) * S * 3, (i // 2) * S
        for j, k in enumerate(('front', 'tq', 'left')): im, d, *_ = q.view(*g.DIRS[k], n=S * 2, half=.85, clay=True, ao=8, centre=np.zeros(3)); p = np.asarray(im).copy(); p[np.isnan(d)] = 255; W.paste(Image.fromarray(p).resize((S, S), Image.LANCZOS), (x + j * S, y))
        D.text((x + 8, y + 6), f"{i}   {s['height_mm']} mm", fill=(180, 60, 40), font_size=22)
    W.save(f'{a.out}/sheet.png'); print(f'wrote {len(out)} ideas to {a.out}')
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--kind', choices=['open', 'closed'], default='open'); p.add_argument('--n', type=int, default=8); p.add_argument('--seed', type=int, default=0); p.add_argument('--out', required=True); p.add_argument('--height-mm', type=float, help='default: whatever fits an average head'); main(p.parse_args())

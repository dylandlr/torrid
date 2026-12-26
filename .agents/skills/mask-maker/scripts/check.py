#!/usr/bin/env python3
"""Check a mask against its blueprint, the family ranges, a human head, and the known designs in the dataset.

  python check.py spec.json model.glb [--blockout blockout.glb] [--json out.json]

model.glb may come from blockout.py or from an image-to-3D service (any size, turned by any multiple of 90 degrees).
With --blockout the model is turned to match it and compared with it. With --front (and --side, --side-faces) the outline is compared with the sketches."""
import argparse, json, os, sys, numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import maskgeo as g, blockout as b, headfit as hf
from scipy import ndimage as nd
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../references')
HEAD = dict(face_width=(133, 143, 153), head_breadth=(None, 154, None), head_length=(None, 200, None), pupils=64)   # mm: 5th, middle, 95th percentile, ANSUR II men
def finger(o): return np.r_[o['_w'], np.array(o['_zmid']), np.clip(o['_zback'], -1.6, 0)]
def dist(a, b): return float(np.sqrt(np.mean((a[:24] - b[:24]) ** 2) + np.mean((a[24:48] - b[24:48]) ** 2) + .25 * np.mean((a[48:] - b[48:]) ** 2)))
def wear(sp):
    """does the design leave room for a head and let the wearer see? sizes come from the spec, in mm"""
    M = b.Mask(sp); out = []; e = sp.get('eyes'); t = np.array(e['yc'] if e and e['style'] != 'none' else .45); inner = 2 * float(M.w(t)) - 2 * M.shell; need = HEAD['face_width'][2] + 2 * sp.get('padding_mm', 6); 
    if M.sp['family'] in ('HC', 'HO', 'DH'): need = HEAD['head_breadth'][1] + 2 * sp.get('padding_mm', 6); L = M.D - 2 * M.shell; out.append(('inside length', L >= HEAD['head_length'][1] + 10, f'{L:.0f} mm, wants {HEAD["head_length"][1] + 10} or more'))
    out.append(('inside width at the eye line', inner >= need, f'{inner:.0f} mm, wants {need:.0f} or more'))
    if e and e['style'] != 'none' and e.get('human', True):
        x = np.array([HEAD['pupils'] / 2]); y = np.array([M.H / 2 - e['yc'] * M.H]); d = float(b.region(e['style'], e, x, y, M.W, M.H)[0]); out.append(('pupil lies inside the eye opening', d < -2, f'{-d:.1f} mm from the edge (pupils {HEAD["pupils"]} mm apart)'))
    return out
def sketch(a, m):
    """overlap of the model's outline with the sketches"""
    import trace as tr; from PIL import Image; r = g.Ray(m); o = []
    for k, p, v in (('front', a.front, 'front'), ('side', a.side, a.side_faces if a.side_faces == 'left' else 'right')):
        if not p: continue
        A = tr.outline(p); d = r.view(*g.DIRS[v], n=900, half=.95, ao=0, clay=True, centre=np.zeros(3))[1]; B = nd.binary_fill_holes(~np.isnan(d)); ys, xs = np.where(B); B = B[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        f = lambda q: np.asarray(Image.fromarray(q).resize((max(1, round(q.shape[1] * 400 / q.shape[0])), 400))); A, B = f(A), f(B); w = max(A.shape[1], B.shape[1]); f = lambda q: np.pad(q, ((0, 0), ((w - q.shape[1]) // 2, w - q.shape[1] - (w - q.shape[1]) // 2))); A, B = f(A), f(B); o.append((k, float((A & B).sum() / (A | B).sum())))
    return o
def main(a):
    sp = json.load(open(a.spec)); ref = g.pose(g.load(a.blockout), 0, False) if a.blockout else None; raw = g.load(a.model); m = g.autopose(raw, ref); T = g.topo(m)
    named = 'shell' in raw['names']; body = g.pose(g.load(a.model, only=('shell', 'lens')), 0, False) if named else m      # hoses and canisters would spoil the proportions
    e = sp.get('eyes') or {}; whole = body
    if named and e.get('style') in ('visor', 'T', 'slit', 'slits', 'poly') and not e.get('lens') and e.get('open', True):      # known helmets have their visor in, so measure this one with it in
        import tempfile; q = tempfile.mkdtemp() + '/m.glb'; b.build(dict(sp, parts=[], eyes=dict(e, lens=True)), q, 2.5); whole = g.pose(g.load(q), 0, False)
    o = g.measure(whole)
    R = json.load(open(f'{REF}/ranges.json'))[sp['family']]; bad = 0; J = dict(turn=m.get('turn', 0))
    def say(ok, k, t): nonlocal bad; bad += not ok; print(f"  {'ok  ' if ok else 'LOOK'} {k}: {t}")
    print('WEARABILITY (design sizes)'); [say(q, k, t) for k, q, t in wear(sp)]
    M = b.Mask(sp); H, F = hf.fit(M); J['fit'] = {k: v for k, v in F.items() if k != 'at'}
    if F['room'] is not None: say(F['room'] > 1, 'an average head fits', f"closest point {F['room']:.0f} mm, at the {F['where']}")
    if F.get('eye_to_lens') is not None: say(8 <= F['eye_to_lens'] <= 45, 'distance from eye to lens', f"{F['eye_to_lens']:.0f} mm (8 to 45 wanted" + (f"; the {F['where']} keeps the head back" if F['eye_to_lens'] > 45 else '') + ')')
    if F.get('rim_gap') is not None: print(f"       the sides of the rim stand {F['rim_gap']:.0f} mm off the head")
    if 'neck' in F: say(bool(F['neck']) and F['neck'][0] >= 150 and F['neck'][1] >= 190, 'a head can get in', 'the base is closed' if not F['neck'] else f"neck opening {F['neck'][0]} x {F['neck'][1]} mm (150 x 190 lets a head through; smaller needs a hinge or a split shell)")
    if a.front or a.side: print('AGAINST THE SKETCHES (shell only)' if named else 'AGAINST THE SKETCHES'); [say(v > .95, k + ' outline overlap', f'{v:.3f} (want above 0.95)') for k, v in sketch(a, whole)]
    if named:
        sc = trimesh.load(a.model, force='scene'); P = {str(k): trimesh.Trimesh(sc.geometry[sc.graph[k][1]].vertices * 1000, sc.geometry[sc.graph[k][1]].faces, process=False) for k in sc.graph.nodes_geometry}
        q = {k: v for k, v in b.pokes(sp, P).items() if v > 2}; say(not q, 'nothing pokes through to the face', ', '.join(f'{k} {v:.0f} mm' for k, v in q.items()) + (': lower sink_mm, or turn the part with dir' if q else 'all parts stop inside the wall')); q = {k: v for k, v in hf.hits(H, P).items() if v > 3 and k not in [p.get('name') for p in sp.get('parts', []) if p['type'] == 'strap']}; say(not q, 'no part runs into the head or shoulders', ', '.join(f'{k} {v:.0f} mm' for k, v in q.items()) or 'clear')
    if ref:
        print('AGAINST THE BLUEPRINT'); h = .9; r1, r2 = g.Ray(ref), g.Ray(m); io = []
        for k in ('front', 'left', 'back'): p, q = (r.view(*g.DIRS[k], n=256, half=h, ao=0, clay=True, centre=np.zeros(3))[1] for r in (r1, r2)); u, v = (nd.binary_fill_holes(~np.isnan(x)) for x in (p, q)); io.append((u & v).sum() / (u | v).sum()); e = (p - q)[~np.isnan(p) & ~np.isnan(q)]; J['iou_' + k] = float(io[-1]); J['depth_' + k] = 100 * float(np.median(np.abs(e - np.median(e))))
        say(J['iou_front'] > .94, 'front outline overlap', f"{J['iou_front']:.3f} (want above 0.94)"); say(J['iou_left'] > .92, 'side outline overlap', f"{J['iou_left']:.3f} (want above 0.92)"); say(J['depth_front'] < 2, 'front surface difference', f"{J['depth_front']:.1f}% of height (want under 2)"); say(J['depth_back'] < 6, 'back surface difference', f"{J['depth_back']:.1f}% (a high value means the inside was filled in)")
        if m.get('turn'): print(f"       the model came turned by {m['turn']} degrees")
    print(f"AGAINST {R['n']} REAL {sp['family']} MASKS (10th to 90th percentile; outside is a choice to make on purpose, not an error)" + ('' if named or not sp.get('parts') else '\n  measured with everything attached, so a hose or canister outside the shell shifts these'))
    for k in ('W_H', 'D_H', 'widest_t', 'w_top_ratio', 'w_jaw_ratio', 'w_chin_ratio', 'muzzle_proj', 'chin_setback', 'forehead_slope', 'relief_1pct', 'relief_3pct', 'relief_8pct', 'section_n'):
        q = R.get(k); v = o[k]; J[k] = v; s = 'inside' if q['p10'] <= v <= q['p90'] else 'BELOW' if v < q['p10'] else 'ABOVE'; print(f"  {s:6s} {k}: {v:.2f}  ({q['p10']:.2f} | {q['median']:.2f} | {q['p90']:.2f})")
    e = sp.get('eyes') or {}
    for k, n in (('eye_yc', 'yc'), ('eye_xo', 'xo'), ('eye_w', 'w'), ('eye_h', 'h')):
        if k in R and e.get(n): q = R[k]; print(f"  {'inside' if q['p10'] <= e[n] <= q['p90'] else 'BELOW ' if e[n] < q['p10'] else 'ABOVE '} {k}: {e[n]:.2f}  ({q['p10']:.2f} | {q['median']:.2f} | {q['p90']:.2f})")
    print('MESH'); open_ = [str(k) for k in P if not trimesh.Trimesh(P[k].vertices, P[k].faces, process=True).is_watertight] if named else []; named and say(not open_, 'every part is closed', ', '.join(open_) + ' has holes: use a finer --voxel' if open_ else f'{len(P)} parts'); say(o['front_sym_iou'] > .97 or not sp.get('symmetric', True), 'mirror match', f"{o['front_sym_iou']:.3f}"); print(f"       {T['triangles']} triangles, {T['components']} pieces, {T['boundary_edge_pct']:.2f}% open edges, {T['nonmanifold_edge_pct']:.2f}% broken edges, watertight {T['watertight']}")
    J.update({k: T[k] for k in ('triangles', 'components', 'boundary_edge_pct', 'nonmanifold_edge_pct', 'watertight')}, front_sym_iou=o['front_sym_iou'])
    F = json.load(open(f'{REF}/fingerprints.json')); f = finger(o); N = sorted((dist(f, np.array(x['f'])), x['name'], x['franchise'], x['url']) for x in F['masks']); print(f"CLOSEST KNOWN SHAPES (typical distance between different designs {F['typical_nearest']:.3f})")
    for d, n, fr, u in N[:3]: print(f'       {d:.3f}  {n} [{fr}] {u}')
    say(N[0][0] > F['too_close'], 'far enough from every known shape', f"{N[0][0]:.3f}, limit {F['too_close']:.3f}. Passing is not a clearance: only 1 in 8 copies by another artist falls under the limit, so LOOK at the closest three") ; J['nearest'] = N[:3]; J['flags'] = bad
    if a.json: json.dump(J, open(a.json, 'w'), indent=1, default=float)
    print(f'{bad} point(s) to look at')
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('spec'); p.add_argument('model'); p.add_argument('--blockout'); p.add_argument('--front'); p.add_argument('--side'); p.add_argument('--side-faces', default='right', choices=['left', 'right']); p.add_argument('--json'); main(p.parse_args())

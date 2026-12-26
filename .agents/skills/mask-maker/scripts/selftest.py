#!/usr/bin/env python3
"""Quick test that the scripts work here: builds a mask with known sizes, measures it, and checks the answer. About 20 seconds."""
import json, os, subprocess, sys, tempfile, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import blockout as b, maskgeo as g
def run(*a): r = subprocess.run([sys.executable, *a], capture_output=True, text=True); assert r.returncode == 0, r.stderr[-800:]; return r.stdout
def near(n, v, w, tol): ok = abs(v - w) <= tol; print('ok  ' if ok else 'FAIL', f'{n}: {v:.3f}, expected {w:.3f}'); return ok
with tempfile.TemporaryDirectory() as d:
    ok = True; W = [[0, .12], [.1, .27], [.35, .36], [.8, .27], [1, .1]]
    for fam, zf, zb, n in (('FM', [[0, .1], [.3, .24], [.6, .3], [1, .2]], [[0, -.2], [1, -.2]], 2.), ('HC', [[0, .1], [.2, .38], [.7, .48], [1, .4]], [[0, -.1], [.2, -.4], [.7, -.48], [1, -.3]], 1.8)):
        s = dict(family=fam, height_mm=250, width=W, front=zf, back=zb, section_n=n, crown_round_mm=2); M = b.Mask(s); P = b.build(s, f'{d}/{fam}.glb', 2.5, 60000); ok &= all(m.is_watertight for m in P.values()); m = g.pose(g.load(f'{d}/{fam}.glb'), 0, False); o = g.measure(m)
        ok &= near(fam + ' width / height', o['W_H'], M.W / M.H, .015); ok &= near(fam + ' depth / height', o['D_H'], M.D / M.H, .02); ok &= near(fam + ' section exponent', o['section_n'], n, .15); ok &= near(fam + ' mirror match', o['front_sym_iou'], 1, .01)
        q = dict(m, V=m['V'] @ g.rotY(90).T * 3.7); a = g.autopose(q, m); ok &= near(fam + ' turn found', (a['turn'] + a['yawfix'] + 180) % 360 - 180, 90, 2)
    json.dump(dict(s, name='t', eyes=dict(style='slit', yc=.45, w=.7, h=.05)), open(f'{d}/s.json', 'w')); run(f'{H}/blockout.py', f'{d}/s.json', f'{d}/s.glb', '--voxel', '3'); run(f'{H}/sheet.py', f'{d}/s.json', f'{d}/s.glb', f'{d}/v', '--size', '400'); run(f'{H}/trace.py', '--front', f'{d}/v/front.png', '--side', f'{d}/v/left.png', '--side-faces', 'left', '--height-mm', '250', '--family', 'HC', '--out', f'{d}/t.json'); T = b.Mask(json.load(open(f'{d}/t.json'))); ok &= near('traced width', T.W, M.W, 6); ok &= near('traced depth', T.D, M.D, 8); run(f'{H}/check.py', f'{d}/s.json', f'{d}/s.glb', '--blockout', f'{d}/s.glb')
    assert 'nothing spent' in run(f'{H}/generate.py', f'{d}/v', f'{d}/x.glb')
    run(f'{H}/suggest.py', '--n', '2', '--out', f'{d}/i'); ok &= os.path.exists(f'{d}/i/idea1.json'); print('ok   two suggested shapes')
print('ALL GOOD' if ok else 'SOMETHING IS OFF'); sys.exit(not ok)

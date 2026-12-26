"""Check Winders.tide (dryhand.py pack) against the residents it dresses and the numbers the game shares with it.

  python -B Tools/test_winders.py [CONTENT_FOLDER]
"""
import re, struct, sys, zlib
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'Tools'))
SHEET = {'H': 9, 'Jaw': 9, 'Lid': 9, 'T': 10, 'Skirt': 10, 'Key': 10}      # everything else is on the limbs' sheet, 11
BODY = {'H', 'Jaw', 'Lid', 'T', 'Skirt', 'Key'} | {s+k for s in 'LR' for k in ('U', 'L', 'A', 'Toe', 'B', 'F', 'W')}


def packet(path):
    parts = {}
    with path.open('rb') as f:
        sig, n = struct.unpack('<4si', f.read(8))
        assert sig == b'VEY1' and 0 < n <= 1200, 'Court::Load refuses this packet'
        for _ in range(n):
            name, style, x, y, z, raw, packed = struct.unpack('<16si3fii', f.read(40))
            v = np.frombuffer(zlib.decompress(f.read(packed)), '<f4').reshape(-1, 18)
            assert raw == v.nbytes and raw % 216 == 0 and 0 <= style <= 11 and np.isfinite(v).all(), name
            parts.setdefault(name.rstrip(b'\0').decode(), []).append((style, (x, y, z), v))
        assert not f.read(1)
    return parts


def check(content):
    cpp, tool = (ROOT/'Source/Torrid/Citizens.cpp').read_text(), (ROOT/'Tools/dryhand.py').read_text()
    up = float(re.search(r'^KEY_UP = ([\d.]+)', tool, re.M)[1])
    game = float(re.search(r'Put\(TEXT\("Key"\),Root\+Torso\.RotateVector\(FVector\(0,0,([\d.]+)\)\)', cpp)[1])
    assert up == game, f'the key turns at {up} on the model and {game} in the game'
    pins = {k: [float(q) for q in re.search(rf'^{k} = \(([^)]*)\)', tool, re.M)[1].split(',')] for k in ('HINGE', 'BALL')}
    used = {k: [float(q) for q in re.search(rf'Hinge\(TEXT\("{k}"\),FVector\(([^)]*)\)', cpp)[1].split(',')] for k in ('Jaw', 'Lid')}
    assert used == {'Jaw': [pins['HINGE'][0], 0, pins['HINGE'][1]], 'Lid': [pins['BALL'][0], 0, pins['BALL'][2]]}, used
    w, people = packet(content/'Models/Winders.tide'), packet(content/'Models/Citizens.tide')
    assert set(w) == {'Dry'+k for k in BODY} | {f'Win{i}Job' for i in range(22)}, set(w) ^ {'Dry'+k for k in BODY}
    total = 0
    for k in BODY:
        assert len(w['Dry'+k]) == 1 and w['Dry'+k][0][:2] == (SHEET.get(k, 11), (0, 0, 0)), k
        v = w['Dry'+k][0][2]; total += len(v)//3; t = v.reshape(-1, 3, 18)
        assert abs(np.linalg.norm(v[:, 3:6], axis=1)-1).max() < .01 and v[:, 9:11].min() >= 0 and v[:, 9:11].max() <= 1, k
        c = np.cross(t[:, 1, :3]-t[:, 0, :3], t[:, 2, :3]-t[:, 0, :3]); d = (c*t[:, :, 3:6].sum(1)).sum(1)
        assert (d < 0).mean() > .97, (k, 'wound the wrong way', (d < 0).mean())
        assert 0 <= v[:, 17].min() and v[:, 17].max() <= 1 and (k in ('T', 'Skirt') or not v[:, 17].any()), (k, 'dye')
    assert not w['DryKey'][0][2][:, 11:13].any() and np.ptp(w['DryT'][0][2][:, 11], axis=0) > 1, 'the weave'
    # The coat may only part where it does not swing yet: every rim corner of the skirt is at rest height or above.
    rim = {tuple(p) for p in w['DryT'][0][2][:, :3].round(3)} & {tuple(p) for p in w['DrySkirt'][0][2][:, :3].round(3)}
    assert rim and min(p[2] for p in rim) >= 5., 'the coat would tear at the waist'
    reach = np.hypot(*w['DryKey'][0][2][:, 1:3].T).max()
    assert 12 < reach < 16, ('key', reach)
    for i in range(22):
        a, b = w[f'Win{i}Job'], people[f'Pil{i}Job']
        assert len(a) == len(b) and all(p[:2] == q[:2] and np.array_equal(p[2], q[2]) for p, q in zip(a, b)), (i, 'carries something else')
    print('PASS one Dryhand of', total, 'triangles for 22 walkers, each with their own work')


def life():
    """The mainspring's five states join without a jump, and what must stand still does."""
    from winder_spring import spring
    look = spring(); C = look.const; key = C['Strokes']*C['StrokeTurn']
    ends = [('running', 0, 'stopping', 0), ('stopping', C['StopTime'], 'off', 0), ('off', 9, 'winding', 0), ('winding', C['WindTime'], 'waking', 0), ('waking', C['WakeTime'], 'running', 0)]
    slack = dict(rate=.001, nod=.05, tilt=.05, slump=.05, jaw=.01, lid=.01, glow=.02, key=.2, hum=.01)
    for a, t, b, u in ends:
        p, q = look(a, t), look(b, u); p['key'] %= 360.; p['key'] = min(p['key'], 360-p['key'])
        assert all(abs(p[k]-q[k]) <= slack[k] for k in slack), (a, b, {k: (p[k], q[k]) for k in slack if abs(p[k]-q[k]) > slack[k]})
    assert abs(key-360) < 1e-9 and look('off', 5) == look('off', 50) and look('off', 5)['glow'] == 0 and look('off', 5)['rate'] == 0
    for s, n in (('stopping', C['StopTime']), ('winding', C['WindTime']), ('waking', C['WakeTime'])):
        for t in np.arange(0, n, 1/60): q = look(s, t); assert -.05 <= q['jaw'] <= 1.05 and -.1 <= q['lid'] <= 1.1 and 0 <= q['glow'] <= 2 and 0 <= q['rate'] <= 1, (s, t, q)
    assert max(C['stop']) < C['StopTime'] and max(C['wake']) < C['WakeTime']
    print('PASS the spring runs down, is wound one whole turn and wakes without a jump')


if __name__ == '__main__': 
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/'Content')
    # The PC that imports has no g++. The header is the same file, so checking it once here is enough.
    import shutil
    if shutil.which('g++'): life()
    else: print('SKIP the spring: no g++ on this machine')

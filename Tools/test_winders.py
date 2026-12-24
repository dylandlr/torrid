"""Check Winders.tide against the people it replaces, and the numbers Citizens.cpp shares with it.

  python -B Tools/test_winders.py [CONTENT_FOLDER]
"""
import re, struct, sys, zlib
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FACE = {'M', 'U', 'J', 'Teeth'}                 # lips and jaw; a winder has a louvre instead


def packet(path):
    parts = {}
    with path.open('rb') as f:
        sig, n = struct.unpack('<4si', f.read(8))
        assert sig == b'VEY1' and 0 < n <= 1200, 'Court::Load refuses this packet'
        for _ in range(n):
            name, style, x, y, z, raw, packed = struct.unpack('<16si3fii', f.read(40))
            v = np.frombuffer(zlib.decompress(f.read(packed)), '<f4').reshape(-1, 18)
            assert raw == v.nbytes and raw % 216 == 0 and 0 <= style < 9 and np.isfinite(v).all(), name
            parts.setdefault(name.rstrip(b'\0').decode(), []).append((style, (x, y, z), v))
        assert not f.read(1)
    return parts


def check(content):
    cpp = (ROOT/'Source/Torrid/Citizens.cpp').read_text()
    parts = (ROOT/'Tools/winder_parts.py').read_text()
    height = float(re.search(r'^KEY_Z = ([\d.]+)', parts, re.M)[1])
    game = float(re.search(r'Put\(TEXT\("Key"\),Root\+Torso\.RotateVector\(FVector\(0,0,([\d.]+)\)\)', cpp)[1])
    assert height == game, f'the key pivots at {height} in the model and {game} in the game'
    winders, people = packet(content/'Models/Winders.tide'), packet(content/'Models/Citizens.tide')
    for i in range(22):
        old = {k[len(f'Pil{i}'):]: v for k, v in people.items() if re.fullmatch(rf'Pil{i}\D+', k)}
        new = {k[len(f'Win{i}'):]: v for k, v in winders.items() if re.fullmatch(rf'Win{i}\D+', k)}
        assert set(new) == set(old)-FACE | {'Key'}, (i, set(new) ^ set(old))
        for k in set(new)-{'Key'}:
            assert np.allclose(new[k][0][1], old[k][0][1], atol=1e-3), (i, k, 'joint moved')
        for hand in ('LD', 'RD'):
            assert len(new[hand]) == 1, (i, hand, 'PoseHand bends one section')
            v = new[hand][0][2]
            four = v[(v[:, 2] <= -7.) & (v[:, 0] <= 3.81) & (abs(v[:, 1]) <= 1.05)]
            assert len({int(k) for k in np.clip(np.round((2.85-four[:, 0])/1.9), 0, 3)}) == 4, (i, hand, 'finger lanes')
        reach = max(np.hypot(v[:, 1], v[:, 2]).max() for _, _, v in new['Key'])
        assert 12 < reach < 16, (i, 'key', reach)
    total = sum(len(v) for p in winders.values() for _, _, v in p)//3
    print('PASS 22 winders on the residents\' joints, with a key each,', total, 'triangles')


if __name__ == '__main__': check(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/'Content')

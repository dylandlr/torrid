"""Check the sound bank. Without arguments, only what is in the repository; with the folder of built WAVs, the sound itself too.

python Tools/soundbank/check.py [BANK]
"""
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402
import recipe as K  # noqa: E402

SRC = HERE.parents[1] / 'Source/Torrid'


def repo(B):
    bad = []
    if (SRC / 'SoundBankTable.inl').read_text(encoding='utf-8') != build.table(B):
        bad.append('SoundBankTable.inl is out of date: run build.py --table')
    named = set()
    for f in SRC.glob('*.*'):
        if f.name != 'SoundBankTable.inl':
            named |= set(re.findall(r'TEXT\("((?:FT|FO|BL|DH|CI|VS|AR|MC|OB|UI|PW|SP|AM|WX|DR|LP)_[A-Za-z]+)"\)', f.read_text(encoding='utf-8', errors='replace')))
    old = {'DH_Hello', 'DH_Stop', 'DH_Wake', 'DH_Wind', 'DH_Tick', 'DH_Lid'}       # DryhandSounds.zip, Docs/Winders/Voice.md
    bad += [f'the game plays {n}, which the bank does not have' for n in sorted(named - set(B) - old)]
    for n, s in B.items():
        clips = {c['id']: c['seconds'] for c in s['clips']}
        if not s['takes'] or any(t[0] not in clips or not 0 <= t[1] < t[2] <= clips[t[0]] + .2 for t in s['takes']):
            bad.append(f'{n}: a take is outside its recording')
        if any(not c['prompt'] for c in s['clips']):
            bad.append(f'{n}: a prompt is missing')
    print(len(named & set(B)), 'of', len(B), 'sounds are named in the game code')
    return bad


def one(job):
    path, name, loop = job
    import numpy as np
    from scipy.signal import butter, sosfilt
    raw, bad = Path(path).read_bytes(), []
    head = struct.unpack('<4sI4s4sIHHIIHH4sI', raw[:44])
    if head != (b'RIFF', len(raw) - 8, b'WAVE', b'fmt ', 16, 1, 2, 44100, 176400, 4, 16, b'data', len(raw) - 44):
        return [f'{path.name}: the game cannot read this header'], None
    x = np.frombuffer(raw[44:], '<i2').reshape(-1, 2) / 32768
    p = (sosfilt(butter(2, 90, 'hp', fs=44100, output='sos'), x, axis=0) ** 2).mean(1)
    w = min(len(p), 4410)
    c = np.r_[0, np.cumsum(p)]
    loud = 10 * np.log10(((c[w:] - c[:-w]) / w).max() + 1e-12)
    if np.abs(x).max() > .9:
        bad.append(f'peak {np.abs(x).max():.2f}')
    if abs(x.mean()) > .003:
        bad.append('off centre')
    if not name.startswith(K.STEREO) and (x[:, 0] != x[:, 1]).any():
        bad.append('a point in the world must be the same in both ears')
    if loop:
        loud = 10 * np.log10(p.mean() + 1e-12)
        seam = np.abs(x[0] - x[-1]).max()
        if seam > 1.5 * np.abs(np.diff(x[:44100], axis=0)).max():
            bad.append(f'click at the seam, {seam:.3f}')
        e = [10 * np.log10(p[a:a + 4410].mean() + 1e-12) for a in range(0, len(p) - 4410, 4410)]
        if abs(e[0] - e[-1]) > max(6., 1.5 * np.abs(np.diff(e)).max()):
            bad.append(f'jump at the seam, {e[0] - e[-1]:.1f} dB')
        if not K.BED - 9 < loud < K.BED + 1:
            bad.append(f'level {loud:.1f}')
    else:
        if np.abs(x[0]).max() > .02 or np.abs(x[-1]).max() > .02:
            bad.append('starts or ends with a click')
        if not K.SHOT - 7 < loud < K.SHOT + 1:
            bad.append(f'level {loud:.1f}')
        if name.startswith(K.SNAP) and name != 'FT_Scuff':
            m = np.abs(x).max(1)
            t = np.flatnonzero(m > m.max() * .16)[0] / 44.1
            if t > 35:
                bad.append(f'the hit comes {t:.0f} ms late')
    return [f'{path.name}: {b}' for b in bad], loud


if __name__ == '__main__':
    B = build.bank()
    bad = repo(B)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        jobs = [(out / f'{n}{"" if n.startswith(K.LOOP) else k + 1}.wav', n, n.startswith(K.LOOP)) for n, s in B.items() for k in range(len(s['takes']))]
        lost = [j[0].name for j in jobs if not j[0].exists()]
        bad += [f'{n} is missing' for n in lost]
        with ProcessPoolExecutor(4) as pool:
            got = list(pool.map(one, [j for j in jobs if j[0].name not in lost], chunksize=16))
        bad += sum((g[0] for g in got), [])
        same = len({j[0].read_bytes() for j in jobs if j[0].exists()})
        if same != len(jobs):
            bad.append(f'{len(jobs) - same} takes are copies of another')
        print(len(jobs), 'files read')
    print('\n'.join(bad) or 'all good')
    sys.exit(bool(bad))

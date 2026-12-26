"""Build the city sound bank from the recordings listed in bank.json.

python Tools/soundbank/build.py RAW OUT          # RAW holds <generation id>.mp3, OUT gets the WAVs and SoundBank.zip
python Tools/soundbank/build.py --table          # only rewrite Source/Torrid/SoundBankTable.inl from bank.json

The recordings are not in this repository (it is public, and ElevenLabs does not allow its effects to be handed out as loose files).
They are in the project's shared folder, sound-bank/raw.zip. bank.json holds every prompt, setting and generation id, and which stretch of
which recording each take is. The same recordings always give the same bank.
"""
import json
import sys
import wave
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import recipe as K  # noqa: E402

TABLE = HERE.parents[1] / 'Source/Torrid/SoundBankTable.inl'


def bank():
    return json.loads((HERE / 'bank.json').read_text(encoding='utf-8'))


def table(B):
    rows = ['// Written by Tools/soundbank/build.py from bank.json. Name, takes, level, rank, stereo, loop.']
    for n, s in sorted(B.items()):
        loop = n.startswith(K.LOOP)
        rows.append('        {TEXT("%s"), %d, %sf, ERank::%s, %s, %s},' % (n, len(s['takes']), K.gain(n), K.get('RANK', n),
                    *('true' if v else 'false' for v in (n.startswith(K.STEREO), loop))))
    return '\n'.join(rows) + '\n'


def one(job):
    name, s, raw, out = job
    import numpy as np
    from scipy.signal import resample_poly
    import dsp
    done, cache = [], {}
    for k, (clip, a, b) in enumerate(s['takes']):
        if clip not in cache:
            x = dsp.load(Path(raw) / f'{clip}.mp3')
            if not name.startswith(K.LOOP) and name not in K.RAW:
                _, floor, top = dsp.events(x, K.get('GAP', name))
                x = dsp.clean(x, floor, top)
            cache[clip] = x
        x = cache[clip]
        if name.startswith(K.LOOP):
            K.PART[name] = (a, b)
            y, file = dsp.loop(x, name, K.BED), name
            # Resample the wrapped signal, so the seam stays seamless.
            p = 160 * 20
            y = resample_poly(np.concatenate([y[-p:], y[:len(y) // 160 * 160], y[:p]]), 147, 160, axis=0)[147 * 20:-147 * 20]
        else:
            y, file = resample_poly(dsp.shot(x, int(a * dsp.R), int(b * dsp.R), name, K.SHOT), 147, 160, axis=0), f'{name}{k + 1}'
        rng = np.random.default_rng(len(y))
        pcm = np.clip(np.round(y * 32767 + rng.random(y.shape) - rng.random(y.shape)), -32768, 32767).astype('<i2')
        if not name.startswith(K.STEREO):
            pcm[:, 1] = pcm[:, 0]
        with wave.open(str(Path(out) / f'{file}.wav'), 'wb') as w:
            w.setnchannels(2), w.setsampwidth(2), w.setframerate(44100), w.writeframes(pcm.tobytes())
        done.append(file)
    return done


def main(raw, out):
    B = bank()
    Path(out).mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        names = sum(pool.map(one, [(n, s, raw, out) for n, s in sorted(B.items())]), [])
    with zipfile.ZipFile(Path(out) / 'SoundBank.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names):
            z.write(Path(out) / f'{n}.wav', f'{n}.wav')
    TABLE.write_text(table(B), encoding='utf-8')
    print(len(B), 'sounds,', len(names), 'files')


if __name__ == '__main__':
    if sys.argv[1:] == ['--table']:
        TABLE.write_text(table(bank()), encoding='utf-8')
    else:
        main(*sys.argv[1:])

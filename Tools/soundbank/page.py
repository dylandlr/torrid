"""Make the listening page: one MP3 per family with every take one after another, and index.html.

python Tools/soundbank/page.py BANK scene.wav OUT
"""
import json
import re
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402
import recipe as K  # noqa: E402

GROUPS = [
    ('FT', 'Footsteps', 'One set for each floor, with separate runs, stairs and sneaking. Sneaking has no low end.'),
    ('FO', "The player's coat and gear", 'Close and dry, as if recorded against the body. The game lays these over each step.'),
    ('BL', 'Blade', "Oakum's folding sword: drawing, swinging and what it strikes."),
    ('DH', 'Dryhands', 'A padded iron shoe with one gear tooth in it, so nobody takes them for a person.'),
    ('CI', 'Cicadas', 'Wings, song, drinking and breaking.'), ('VS', 'Vesper', 'The walnut and brass machine.'), ('AR', 'Power armour', 'Heavy, sealed and steam-driven.'),
    ('PW', 'Powers and health', 'Each power is made of a material: breath, leaves, ice, brine.'),
    ('MC', 'Machines and trams', 'Weight and precision, never squeaks.'), ('OB', 'Doors and objects', 'What hands touch in the city.'),
    ('UI', 'Menus and signals', 'Clockwork, paper and glass.'),
    ('SP', 'Far sounds', 'Single sounds from somewhere out of sight. None could be mistaken for somebody close by.'),
    ('AM', 'Places', 'The air of each place. These loop.'), ('WX', 'Weather', 'These loop.'),
    ('DR', 'Unease', 'Low layers laid under a place. These loop.'), ('LP', 'Machines and body, running', 'Loops that belong to one thing or to the player.')]
CUES = [(0, 'Wide street'), (6.5, 'Dryhand passes'), (17.4, 'Water tap'), (23, 'Back street'), (33, 'Cicada passes'), (37, 'Running'), (40.5, 'Sword fight'),
        (49, 'Undercroft'), (59.8, 'Listening power'), (65, 'Tea shop')]


def wired():
    src = HERE.parents[1] / 'Source/Torrid'
    named = set(re.findall(r'"([A-Z]{2}_[A-Za-z]+)"', ''.join(f.read_text(encoding='utf-8', errors='replace') for f in src.glob('*.*') if f.name != 'SoundBankTable.inl')))
    return named | {n + 'Run' for n in named if n.startswith('FT_')}             # the game adds Run to a surface by itself


def read(p):
    with wave.open(str(p)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2)


def mp3(x, out, rate='128k'):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', '44100', '-ac', '2', '-i', '-', '-b:a', rate, '-map_metadata', '-1', out], input=x.tobytes(), check=True)


if __name__ == '__main__':
    bank, scene, out = map(Path, sys.argv[1:4])                              # and, if given, tapes.json: {play: [[name, mp3]], heard: [lines]}
    (out / 'a').mkdir(parents=True, exist_ok=True)
    B, now = build.bank(), wired()

    def family(p):
        parts, S, t = [], [], 0.
        for n in (n for n in B if n.startswith(p + '_')):
            loop, takes = n.startswith(K.LOOP), []
            for k in range(1 if loop else len(B[n]['takes'])):
                x = read(bank / f'{n}{"" if loop else k + 1}.wav')
                takes.append([round(t, 3), round(t + len(x) / 44100 - (.03 if loop else 0), 3)])
                parts += [x, np.zeros((22050, 2), '<i2')]
                t += len(x) / 44100 + .5
            S.append(dict(id=n, what=B[n]['what'], loop=loop, takes=takes, now=n in now, vol=round(min(1, 10 ** ((K.get('HEARD', n) + 17) / 20)), 3)))
        mp3(np.concatenate(parts), out / 'a' / f'{p}.mp3')
        return p, S
    with ThreadPoolExecutor(4) as pool:
        S = dict(pool.map(family, [g[0] for g in GROUPS]))
    x = read(scene)
    mp3(x, out / 'a/scene.mp3', '192k')
    e = np.array([np.sqrt((p.astype(float) ** 2).mean()) for p in np.array_split(x, 240)]) / 32768
    wave_ = [round(float(v)) for v in np.clip((20 * np.log10(e + 1e-6) + 48) / 38 * 100, 2, 100)]
    data = dict(length=len(x) / 44100, wave=wave_, cues=CUES, groups=[dict(name=g, about=a, items=S[p]) for p, g, a in GROUPS])
    if len(sys.argv) > 4:
        data['tapes'] = json.loads(Path(sys.argv[4]).read_text(encoding='utf-8'))
    assert sum(len(g['items']) for g in data['groups']) == len(B)
    (out / 'index.html').write_text((HERE / 'page.html').read_text(encoding='utf-8').replace('/*DATA*/null', json.dumps(data).replace('<', '\\u003c')), encoding='utf-8')

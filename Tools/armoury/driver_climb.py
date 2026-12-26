"""Hill climb on the shape of the Driver, revolver form (driver_form.py --form side).

Each round changes one part of the gun three or four ways, shuffles them with the shape that leads, and lays all on one sheet under the Webley drawing.
Judges who don't know which is which score every shape; a new shape leads only if it scores higher. Rounds and scores: Docs/Armoury/Concepts/Sevenpenny/driver_climb.json

    python Tools/armoury/driver_climb.py --round 1 --out DIR [--webley picture of the drawing]
"""
import os, sys, json, argparse, random, subprocess, glob
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, '../../Docs/Armoury/Concepts/Sevenpenny/driver_climb.json')

if __name__ == '__main__':
    from PIL import Image, ImageDraw, ImageFont
    p = argparse.ArgumentParser(); p.add_argument('--round', type=int, required=True); p.add_argument('--out', required=True); p.add_argument('--webley'); p.add_argument('--samples', default='7'); a = p.parse_args(); os.makedirs(a.out, exist_ok=True)
    rd = json.load(open(LOG))['rounds'][a.round - 1]; lead = rd['lead']; shapes = {'lead': lead, **{k: {**lead, **v} for k, v in rd['tries'].items()}}
    names = list(shapes); random.Random(rd['seed']).shuffle(names); todo = list(names); live = []
    while todo or live:                                        # four at a time, one core each
        live = [q for q in live if q.poll() is None]
        while todo and len(live) < 4:
            n = todo.pop(); live.append(subprocess.Popen([sys.executable, os.path.join(HERE, 'driver_form.py'), '--form', 'side', '--genes', json.dumps(shapes[n]), '--name', n, '--out', a.out, '--shots', 'side,three', '--samples', a.samples, '--scale', '.5'], stdout=open(os.path.join(a.out, n + '.log'), 'w'), stderr=subprocess.STDOUT, env={**os.environ, 'OMP_NUM_THREADS': '1'}))
        try: live and live[0].wait(1)
        except subprocess.TimeoutExpired: pass
    F = ImageFont.truetype(glob.glob('/usr/share/fonts/truetype/*/*Sans-Bold.ttf')[0], 34); w, h = 760, 590; k = len(names); B = Image.new('RGB', (w * k, 2 * h), (45, 49, 54)); d = ImageDraw.Draw(B)
    for i, n in enumerate(names):
        for j, s in enumerate(('side', 'three')): im = Image.open(os.path.join(a.out, f'{n}_{s}.png')).convert('RGB'); B.paste(im.crop((110, 10, 110 + w, 10 + h) if j == 0 else (70, 0, 70 + w, h)), (i * w, j * h))
        d.text((i * w + 20, 14), chr(65 + i), (240,) * 3, font=F)
    B.save(os.path.join(a.out, f'round{a.round}.jpg'), quality=92); print({chr(65 + i): n for i, n in enumerate(names)})

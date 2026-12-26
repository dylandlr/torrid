"""Film of the Driver working: two shots at real speed, one slowed 40 times, then three charges dropped in. No hands are shown.
    for k in 0 1 2 3; do python Tools/armoury/driver_film.py render DIR $k 4 & done; wait; python Tools/armoury/driver_film.py join DIR out.mp4
"""
import os, sys, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
FPS, SIZE = 30, (1080, 720)
smooth = lambda x: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, x)))


def story():
    """One dict a frame: the pose, the words at the bottom, and any steam let out (where, how much)."""
    F = []; spent = []; step = 0
    def add(text, steam=(), **k): F.append(dict(pose=dict(dict(step=step, spent=list(spent)), **k), text=text, steam=list(steam)))
    def heat(text, n=18):
        for i in range(n): x = (i + 1) / n; add(text, pull=.55 * smooth(x * 2.2), needle=-115 + 190 * x ** 2.1, lift=1)
    for _ in range(12): add('Ready: seven charges')
    for _ in range(2):
        heat('Real speed'); i = -step % 7; spent.append(i); add('Real speed', [('muzzle', 1.0)], pull=1, rivet=150, at=i, kick=(3, 2.5), needle=0)
        step += 1; add('Real speed', [('muzzle', .8), ('exhaust', .5)], pull=1, rock=1, lift=0, kick=(7, 7), needle=-60)
        for k in range(16): x = (k + 1) / 16; add('Real speed', [('exhaust', .35 * (1 - x))] if k < 5 else (), pull=max(0, 1 - 2.5 * x), rock=max(0, 1 - 2 * x), lift=1, kick=(7 * (1 - smooth(1.6 * x)), 7 * (1 - smooth(1.2 * x))), needle=-115)
    heat('The water in the front spoke heats'); i = -step % 7; T = '40 times slower: the steam left in the barrel turns the wheel'
    for k in range(4): x = (k + 1) / 4; add(T, pull=.55 + .45 * x, rivet=130 * x ** 1.7, at=i, needle=75 - 60 * x, kick=(.6 * x, .2 * x))      # 2.2 ms in the barrel
    spent.append(i)
    for k in range(32): x = (k + 1) / 32; add(T, [('muzzle', .75 * (1 - x) ** .7)] + ([('exhaust', .3)] if x > .55 else []), pull=1, step=step + x ** 1.5, rock=x ** 1.5, lift=0, needle=15 - 130 * x, kick=(.6 + 5 * x, .2 + 3.3 * x))
    step += 1
    for k in range(14): x = (k + 1) / 14; add('The piston goes home; the pawl lifts', pull=1 - smooth(2 * x), rock=1 - smooth(1.4 * x), lift=1, kick=(5.6 * (1 - smooth(x)), 3.5 * (1 - smooth(x))))
    for n in range(3):
        T = 'Loading: drop a charge in, roll the wheel back'
        for k in range(12): add(T, charge=44 * (1 - smooth((k + 1) / 12)))
        spent.pop(); add(T)
        if n < 3:
            for k in range(8): add(T, step=step - smooth((k + 1) / 8))
            step -= 1
    for _ in range(18): add('Seven again')
    return F


def render(out, k, n, samples=10):
    import bpy, starling as T, surfaces, driver as R, sevenpenny_bold as B
    from bpy_extras.object_utils import world_to_camera_view as seen
    from mathutils import Vector
    was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), B.finishes()); T.build(lambda: (R.model(), R.spare())); T.studio(samples, SIZE); bpy.context.scene.render.use_persistent_data = True
    e, t, l = R.CAM['film']; os.makedirs(out, exist_ok=True); F = story(); seen_at = {}
    for i in range(k, len(F), n):
        p = os.path.join(out, f'{i:04d}.png'); q = F[i]['pose']; R.pose(**{**q, 'spent': tuple(q['spent'])})
        if not os.path.exists(p): T.shoot(p, e, t, lens=l)
        bpy.context.view_layer.update(); cam = bpy.context.scene.camera
        if k == 0 and not seen_at:
            for nm, x, d in (('muzzle', (122, 0, 0), (1, 0, .05)), ('exhaust', (-90, 16, 15), (-.4, .4, 1))):
                a, b = [seen(bpy.context.scene, cam, Vector(v) * .001) for v in (x, tuple(m + 10 * o for m, o in zip(x, d)))]; seen_at[nm] = [a.x * SIZE[0], (1 - a.y) * SIZE[1], (b.x - a.x) * SIZE[0] / 10, (a.y - b.y) * SIZE[1] / 10]
            json.dump(seen_at, open(os.path.join(out, 'steam.json'), 'w'))


def join(out, film):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from scipy.ndimage import gaussian_filter, zoom
    F = story(); at = json.load(open(os.path.join(out, 'steam.json'))); r = np.random.default_rng(3); W, H = SIZE; puffs = []; os.makedirs(os.path.join(out, 'done'), exist_ok=True)
    def cloud(s):
        n = sum(gaussian_filter(r.standard_normal((96, 96)), g) * g for g in (3, 6, 12)); n = (n - n.min()) / np.ptp(n); y, x = np.mgrid[-1:1:96j, -1:1:96j]; return np.clip((1 - np.hypot(x, y)) * 1.5, 0, 1) ** 1.3 * np.clip(n * 2 - .45, 0, 1)
    kinds = [cloud(k) for k in range(10)]; font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 24)
    for i, f in enumerate(F):
        slow = .22 if '40 times' in f['text'] else 1.0
        for nm, s in f['steam']:
            x, y, dx, dy = at[nm]; big = 1 if nm == 'muzzle' else .4
            for _ in range(5 if slow == 1 else 2): v = r.uniform(5, 26) * s * big; puffs.append([x + r.normal(0, 3), y + r.normal(0, 3), dx * v + r.normal(0, 1.6 * big), dy * v + r.normal(0, 1.6 * big), r.uniform(12, 22) * big, .75 * s ** .5, int(r.integers(10))])
        im = np.asarray(Image.open(os.path.join(out, f'{i:04d}.png')).convert('RGB')).astype(float); A = np.zeros((H, W))
        for q in puffs:
            d = 2 * int(q[4]); sp = zoom(kinds[q[6]], d / 96, order=1); d = sp.shape[0]; x0, y0 = int(q[0] - d / 2), int(q[1] - d / 2); a, b, c, e = max(0, x0), max(0, y0), min(W, x0 + d), min(H, y0 + d)
            if c > a and e > b: s = sp[b - y0:e - y0, a - x0:c - x0] * q[5]; A[b:e, a:c] = 1 - (1 - A[b:e, a:c]) * (1 - np.clip(s, 0, 1))
            q[0] += q[2] * slow; q[1] += q[3] * slow - .7 * slow; q[2] *= .84 ** slow; q[3] *= .84 ** slow; q[4] += 4.2 * slow * (.5 + q[4] / 60); q[5] *= .90 ** slow
        puffs = [q for q in puffs if q[5] > .02 and q[4] < 260]; im = im * (1 - A[..., None]) + np.array((226, 230, 232)) * A[..., None]
        im = Image.fromarray(im.clip(0, 255).astype('uint8')); d = ImageDraw.Draw(im); d.text((36, H - 54), f['text'], font=font, fill=(225, 220, 208)); im.save(os.path.join(out, 'done', f'{i:04d}.png'))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(out, 'done', '%04d.png'), '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', film], check=True); print(len(F), 'frames', film)


if __name__ == '__main__':
    if sys.argv[1] == 'render': render(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    else: join(sys.argv[2], sys.argv[3])

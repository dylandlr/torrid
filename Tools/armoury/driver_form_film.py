"""Film of the Driver's revolver form: two shots at real speed, one slowed 40 times, then seven fresh charges. No hands are shown.
    for k in 0 1 2 3; do python Tools/armoury/driver_form_film.py render DIR $k 4 & done; wait; python Tools/armoury/driver_form_film.py join DIR out.mp4
The wheel's movement in the slow shot is driver_form_steam's own curve for a full charge. DRIVER_SKINS: folder with the photographed metals.
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from math import pi, sin, cos, tau, radians, atan2
import driver_film as DF, driver_steam as DS, driver_form_steam as FS
FPS, SIZE, smooth = DF.FPS, DF.SIZE, DF.smooth
CAM = ((.17, .62, .055), (-.012, 0, -.066), 67)
WIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../Docs/Armoury/Concepts/Sevenpenny/driver_climb.json')


def story():
    """One dict a frame: the pose, how many chambers are spent, the words at the bottom, and any steam let out."""
    F = []; n = 0; spent = 0; curve = []; FS.cycle(DS.shot(.6)['exit'], path=curve); end = curve[-1][0]
    def add(text, steam=(), kick=(0, 0), away=0, **k): F.append(dict(pose=dict(dict(step=n), **k), spent=spent, kick=kick, away=away, text=text, steam=list(steam)))
    def heat(text):
        for i in range(18): x = (i + 1) / 18; add(text, bar=DS.shot(.6 * x)['bar'], pull=.85 * smooth(1.5 * x), cock=smooth(1.5 * x))
    for _ in range(12): add('Seven charges, ready')
    for _ in range(2):
        T = 'Real speed'; heat(T); spent += 1
        add(T, [('muzzle', 1.0)], kick=(3, 2.5), pull=1); add(T, [('muzzle', .8), ('exhaust', .6)], kick=(7, 7), pull=1, turn=.42, step=n + .97); n += 1
        for k in range(16): x = (k + 1) / 16; add(T, [('exhaust', .35 * (1 - x))] if k < 4 else (), kick=(7 * (1 - smooth(1.6 * x)), 7 * (1 - smooth(1.2 * x))), pull=max(0, 1 - 2.5 * x))
    heat('The water in the top chamber heats while the hammer is held back'); T = '40 times slower: steam left in the barrel pushes the piston'
    for k in range(4): x = (k + 1) / 4; add(T, bar=165, cock=1 - x, pull=.85 + .15 * x)
    spent += 1
    for k in range(3): x = (k + 1) / 3; add(T, [('muzzle', .5 * x)], kick=(.6 * x, .2 * x), pull=1)
    N = max(8, round(end * 40 * FPS))
    for k in range(N):
        x = (k + 1) / N; a = next(q[1] for q in curve if q[0] >= x * end - 1e-9) / 360; add(T, [('muzzle', .75 * (1 - x) ** .7)] + ([('exhaust', .3)] if x > .5 else []), kick=(.6 + 5 * x, .2 + 3.3 * x), pull=1, turn=min(1, a), step=n + FS.shares(a * 360)[0])
    n += 1
    for k in range(14): x = (k + 1) / 14; add('The wheel has carried the piston home; the next chamber is up', kick=(5.6 * (1 - smooth(x)), 3.5 * (1 - smooth(x))), pull=1 - smooth(2 * x))
    T = 'Loading: tip the barrel down, seven out, seven in'
    for k in range(20): add(T, open_=smooth((k + 1) / 20))
    for k in range(8): add(T, open_=1, eject=20 * smooth((k + 1) / 8))
    for k in range(8): add(T, open_=1, eject=20 + 60 * ((k + 1) / 8) ** 1.6)
    spent = 0
    for k in range(4): add(T, open_=1, eject=80, away=1)
    for k in range(14): add(T, open_=1, eject=80 * (1 - smooth((k + 1) / 14)))
    for k in range(16): add(T, open_=1 - smooth((k + 1) / 16))
    for _ in range(16): add('Seven again')
    return F


def render(out, k, n, samples=8, only=None):
    import bpy, numpy as np, starling as T, surfaces, driver_form as R, driver_finish as F
    from bpy_extras.object_utils import world_to_camera_view as seen
    from mathutils import Vector, Matrix
    F.FORM = 'side'; F.WEEPS = [(-37, 8, -43), (-20, 8, -46)]; R.genes(json.load(open(WIN))['shape'])
    was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), F.finishes()); T.build(R.side); T.studio(samples, SIZE); bpy.context.scene.render.use_persistent_data = True
    e, t, l = CAM; os.makedirs(out, exist_ok=True); S = story(); V = Vector
    R.pose_side(); water = {}; dry = bpy.data.materials.get('Well')
    for o in bpy.data.objects:                                  # which chamber each window belongs to, counted from the top in the order the shots go
        if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name == 'Water': c = sum((v.co for v in o.data.vertices), V()) / len(o.data.vertices) * 1000; water[o.name] = (atan2(c.y, c.z - R.AX) / tau * 7, o.data.materials[0])
    for i in only if only is not None else range(k, len(S), n):
        p = os.path.join(out, f'{i:04d}.png'); q = S[i]
        if os.path.exists(p): continue
        R.pose_side(**q['pose']); J = Matrix.Translation(V((-q['kick'][0], 0, 0)) * .001) @ Matrix.Translation(V((-100, 0, -90)) * .001) @ Matrix.Rotation(-radians(q['kick'][1]), 4, 'Y') @ Matrix.Translation(V((100, 0, 90)) * .001)
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.get('bone'): o.matrix_world = J @ o.matrix_world; o.hide_render = bool(q['away'] and o['bone'] == 'charges')
            elif o.type == 'MESH' and o.name not in ('Floor', 'Ground', 'Backdrop'): o.matrix_world = J @ o.matrix_world
        for nm, (c, m) in water.items(): bpy.data.objects[nm].data.materials[0] = dry if round(R.CHAMBER * c) % 7 < q['spent'] else m
        T.shoot(p, e, t, lens=l)
        if i == 0:
            at = {}; cam = bpy.context.scene.camera; bpy.context.view_layer.update()
            for nm, x, d in (('muzzle', (112, 0, 0), (1, 0, .05)), ('exhaust', (-23.6, 13, -52), (.2, .3, -1))):
                a, b = [seen(bpy.context.scene, cam, V(v) * .001) for v in (x, tuple(m + 10 * o for m, o in zip(x, d)))]; at[nm] = [a.x * SIZE[0], (1 - a.y) * SIZE[1], (b.x - a.x) * SIZE[0] / 10, (a.y - b.y) * SIZE[1] / 10]
            json.dump(at, open(os.path.join(out, 'steam.json'), 'w'))


if __name__ == '__main__':
    if sys.argv[1] == 'render': render(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif sys.argv[1] == 'stills': render(sys.argv[2], 0, 1, only=[int(x) for x in sys.argv[3].split(',')])
    else: DF.story = story; DF.join(sys.argv[2], sys.argv[3])

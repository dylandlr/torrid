"""Does Oakum's hand fit the armored Driver? Fits the game's right hand to the grip with grip.py, then measures skin to moving metal through a turn.

    python Tools/armoury/driver_hand.py gun|hand|fit|near DIR [Hands.blend, or for fit an older hold to start from]      (each about a minute; hand needs the blend, which is not in this repo)
"""
import inspect, os, sys, textwrap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import grip as G

WEB = (0, -10.3, -6.1)                                           # cm, in grip.py's axes: right, muzzle, up
G.GUNS['driver'] = dict(trigger=(0, -4.17, -6.0), web=WEB, thumb=(-1.45, -7.6, -8.0), wrap=((.5, -7.0, -7.6), (.5, -7.4, -9.1), (.5, -7.8, -10.5)), hinge=(0, -3.97, -5.03), pull=9.5,
                        shift=(0, WEB[1] + 7.0, WEB[2] + 1.2), box=((-4.5, -17, -15), (4.5, -1, -.5)), start='lacquer_grip.json')

SIZE = float(os.environ.get('DRIVER_SIZE', 1.1))                   # the whole gun larger or smaller, in the same hand
if SIZE != 1:
    q = G.GUNS['driver']; grow = lambda v: tuple(grow(a) if isinstance(a, tuple) else a * SIZE for a in v); q.update({k: grow(q[k]) for k in ('trigger', 'web', 'thumb', 'wrap', 'hinge', 'box')}); q['shift'] = (0, q['web'][1] + 7.0, q['web'][2] + 1.2)


def points(o, scale):
    """Points all over a part's faces, not only its corners."""
    me = o.data; me.calc_loop_triangles(); v = np.array([o.matrix_world @ p.co for p in me.vertices]) * scale; f = np.array([t.vertices[:] for t in me.loop_triangles]); return v, f


def gun(out):
    import bpy, driver_schematic as D
    D.gun(out); V, F, T, n = [], [], [], 0
    for o in bpy.data.objects:
        if o.type == 'MESH': v, f = points(o, 100 * SIZE); V.append(np.c_[-v[:, 1], v[:, 0], v[:, 2]]); F.append(f + n); n += len(v); T += ['trigger' if o.name == 'Trigger' else o.name] * len(v)
    np.savez(os.path.join(out, 'gun.npz'), v=np.concatenate(V), f=np.concatenate(F), bone=np.array(T))


def hand(out, blend):
    import bpy
    body = inspect.getsource(G.pull).split("'gun.npz')")[1].split('\n', 1)[1]; exec(textwrap.dedent(body), dict(np=np, os=os, bpy=bpy, out=out, hands=blend))      # pull()'s second half: the hand alone


def fit(out, warm=None):
    """This grip slopes more than the Black Lacquer's, so the wrist may tip further."""
    s = inspect.getsource(G.fit)
    for a, b in (('hi = np.array([10,', 'hi = np.array([50,'), ('(x[0] + 18) / 57.3 * .9', '(x[0] - 12) / 57.3 * .3'), ('((0, 0, 0), (0, .4, -.4), (-10, .2, 0))', '((0, 0, 0), (22, .2, -.4))'), ('max_nfev=90', 'max_nfev=60')): assert a in s, a; s = s.replace(a, b)
    exec(s, G.__dict__); G.fit(out, 'driver', warm=warm)


def near(out):
    import bpy, driver_schematic as D, driver_form as R
    from scipy.spatial import cKDTree
    D.gun(out); h = G.Hand(np.load(os.path.join(out, 'hand.npz')), '.R', 1); q = h.pose(np.load(os.path.join(out, 'fit.npz'))['x']) * 10 / SIZE; tree = cKDTree(np.c_[q[:, 1], -q[:, 0], q[:, 2]]); best = {}
    def look(what, objects):
        for o in objects:
            v, f = points(o, 1000); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; d, i = tree.query(np.concatenate([a * s + b * t + c * (1 - s - t) for s in np.linspace(0, 1, 7) for t in np.linspace(0, 1 - s, 7)])); k = d.argmin(); n = (what, 'right' if o.name.endswith('_R') else 'left')
            if d[k] * SIZE < best.get(n, (99,))[0]: best[n] = round(float(d[k]) * SIZE, 1), o.name, str(h.lead[i[k]])
    for t in np.linspace(0, 1, 13)[:-1]:
        R.pose_side(turn=t)
        for b in ('wheel', 'rod', 'piston'): look(b, [o for o in bpy.data.objects if str(o.get('bone', '')).split('_')[0] == b])
    for c in (0, .5, 1): R.pose_side(cock=c); look('hammer', [bpy.data.objects['Hammer']])
    for n, v in best.items(): print('NEAR', *n, *v)


if __name__ == '__main__': {'gun': gun, 'hand': hand, 'fit': fit, 'near': near}[sys.argv[1]](*sys.argv[2:])

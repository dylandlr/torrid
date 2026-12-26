"""Fit the player's right hand to a gun grip.

The hand is the 51 bone first-person rig from Torrid-Hand-Workshop.zip. Its bind is the same as SK_Nacre and
SK_Thenar, and the grips in Docs/Armoury/Source are fitted to Thenar (kept as SK_Ember in hand.npz). The fit moves the wrist and the finger joints, inside their natural ranges, until the pads touch the
gun and no skin sinks further than flesh gives. Everything is in centimetres with +Y down the barrel, +X right, +Z up.

    python Tools/armoury/grip.py pull --gun OUT/BlackLacquer_Baked.blend --hands Art/Rill/Ember/Hands.blend --dir OUT/grip
    python Tools/armoury/grip.py fit --dir OUT/grip [--warm OLD]
"""
import argparse, json, os
import numpy as np

FINGERS = ('index', 'middle', 'ring', 'pinky')
# name, bone, rest axis (None: across the finger), low, high, preferred, stiffness. Degrees.
JOINTS = []
for f, first in zip(FINGERS, (35, 62, 66, 68)):
    JOINTS += [(f + '_flex', f + '_01', None, -5, 92, first, .10), (f + '_mid', f + '_02', None, 0, 100 if f != 'index' else 86, 60 if f != 'index' else 45, .06), (f + '_tip', f + '_03', None, 0, 62 if f != 'index' else 45, 35 if f != 'index' else 18, .08)]
    JOINTS += [(f + '_splay', f + '_01', (0, 0, 1), -14, 14, 0, .30)]
JOINTS += [('ring_cup', 'meta_ring', None, 0, 8, 3, .6), ('pinky_cup', 'meta_pinky', None, 0, 14, 6, .5)]
JOINTS += [('thumb_a', 'thumb_01', (.55, .12, .83), -25, 50, 18, .10), ('thumb_b', 'thumb_01', (.70, -.71, 0), -35, 35, 0, .12), ('thumb_c', 'thumb_01', (.70, .71, 0), -25, 25, 0, .25),
           ('thumb_mid', 'thumb_02', (.30, -.10, .95), -10, 45, 12, .10), ('thumb_tip', 'thumb_03', (.60, -.20, .77), -15, 60, 14, .10)]
PADS = [f'{f}_0{k}' for f in FINGERS[1:] for k in (2, 3)] + ['index_03', 'thumb_03', 'middle_01', 'ring_01', 'pinky_01']
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); TRIGGER, HOPPER = (0, -11.7, -4.5), -11.46                # capstan.TRIG and HX, cm
# Where each gun wants the hand, cm in the gun frame. shift: from the Black Lacquer's hold, for the start and the limits.
GUNS = {
    'lacquer': dict(trigger=(.15, -1.45, -3.85), web=(.1, -7.0, -1.2), thumb=(-1.55, -3.6, -2.3), wrap=((.5, -4.55, -5.2), (.5, -5.45, -6.7), (.5, -6.0, -8.1)), hinge=(0, -1.8, -2.85), pull=12.0, shift=(0, 0, 0), box=((-4.5, -14, -13), (4.5, 5, 5)), start=None),
    'capstan': dict(trigger=(0, -11.35, -6.3), web=(.1, -18.2, -4.7), thumb=(-1.9, -14.3, -5.4), wrap=((.5, -14.9, -9.1), (.5, -15.6, -10.7), (.5, -15.9, -12.2)), hinge=TRIGGER, pull=13.0, shift=(0, -11.2, -3.5), box=((-5, -27, -18), (5, -7, .5)), start='lacquer_grip.json')}
SIZE = dict(lacquer=1.10, capstan=1.10)                        # how many times as large as it was modelled each gun is held, SteamGun::FGun::Size. The marks above are on the model
for k, g in GUNS.items(): g.update({n: tuple(np.array(g[n], float) * SIZE[k]) for n in ('trigger', 'web', 'thumb', 'hinge', 'shift')}, wrap=tuple(np.array(g['wrap']) * SIZE[k]), box=tuple(tuple(np.array(q) * SIZE[k]) for q in g['box']))
GIVE = .12                                                     # cm the flesh yields before it counts as a clash
EASY = 25.                                                     # degrees the left wrist may bend for free


def pull(gun, hands, out, item='lacquer'):
    import bpy
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=gun, use_scripts=False, load_ui=False); V, F, tag, n = [], [], [], 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('SM_'): continue
        me = o.data; me.calc_loop_triangles(); v = np.array([o.matrix_world @ q.co for q in me.vertices]) * 100; names = [g.name for g in o.vertex_groups]
        V.append(np.c_[-v[:, 1], v[:, 0], v[:, 2]]); F.append(np.array([t.vertices[:] for t in me.loop_triangles]) + n); n += len(v); tag += [names[max(q.groups, key=lambda g: g.weight).group] for q in me.vertices]
    np.savez(os.path.join(out, 'gun.npz'), v=np.concatenate(V) * SIZE[item], f=np.concatenate(F), bone=np.array(tag))
    bpy.ops.wm.open_mainfile(filepath=hands, use_scripts=False, load_ui=False); rig = bpy.data.objects['Armature']; d = {}
    for name in ('SK_Ember', 'SK_Rigger_Cuffs'):
        o = bpy.data.objects.get(name) or bpy.data.objects.get('SK_ThenarFlex') or bpy.data.objects['SK_Thenar']; me = o.data; me.calc_loop_triangles(); m = rig.matrix_world.inverted() @ o.matrix_world; W = np.zeros((len(me.vertices), len(o.vertex_groups)), 'f4')
        for q in me.vertices:
            for g in q.groups: W[q.index, g.group] = g.weight
        if me.shape_keys and name == 'SK_Ember':                       # the rebuilt hand's joints and fist, see Hand.shares
            keys = me.shape_keys.key_blocks; base = np.array([q.co for q in keys[0].data]); d.update({'shape_' + k.name: (np.array([q.co for q in k.data]) - base) @ np.array(m)[:3, :3].T for k in keys[1:] if k.name.startswith(('roll_', 'fist'))})
        d.update({name + '_v': np.array([m @ q.co for q in me.vertices]), name + '_f': np.array([t.vertices[:] for t in me.loop_triangles]), name + '_w': W, name + '_g': np.array([g.name for g in o.vertex_groups])})
    b = rig.data.bones; d.update(bones=np.array([x.name for x in b]), parent=np.array([x.parent.name if x.parent else '' for x in b]), rest=np.array([np.array(x.matrix_local) for x in b]))
    np.savez(os.path.join(out, 'hand.npz'), **d)


class Field:
    """Signed distance to the gun, in cm, on a grid."""
    def __init__(self, v, f, lo=(-4.5, -14, -13), hi=(4.5, 5, 5), h=.06, through=False):
        from scipy import ndimage as nd
        self.lo, self.h = np.array(lo), h; size = np.ceil((np.array(hi) - lo) / h).astype(int) + 1; solid = np.zeros(size, bool)
        a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; keep = ((np.minimum(np.minimum(a, b), c) < hi) & (np.maximum(np.maximum(a, b), c) > lo)).all(1); a, b, c = a[keep], b[keep], c[keep]
        steps = np.ceil(np.maximum(np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1)) / (h * .6)).astype(int) + 1
        for n in np.unique(steps):
            s = steps == n; i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); k = i + j <= n; u, w = (i[k] / n)[:, None, None], (j[k] / n)[:, None, None]
            p = np.round((a[s] + u * (b[s] - a[s]) + w * (c[s] - a[s]) - self.lo) / h).astype(int).reshape(-1, 3); p = p[((p >= 0) & (p < size)).all(1)]; solid[tuple(p.T)] = True
        # Close pinholes, then fill. The ampoule slot opens the shell to the air, so a 3D fill alone leaves it hollow and lets
        # fingers through its walls. Each slice across the barrel, and across the grip, is a closed outline.
        shut = nd.binary_closing(solid, iterations=2); air = nd.binary_fill_holes(shut)
        for axis in (1, 2): air |= np.stack([nd.binary_fill_holes(q) for q in np.moveaxis(shut, axis, 0)], axis)
        if through: air |= np.logical_or.accumulate(shut, 0) & np.logical_or.accumulate(shut[::-1], 0)[::-1]      # the grip has a window right through it
        self.solid = air
        self.d = (nd.distance_transform_edt(~air) - nd.distance_transform_edt(air)).astype('f4') * h + h * .5
        self.nd = nd
    def __call__(self, p): return self.nd.map_coordinates(self.d, ((p - self.lo) / self.h).T, order=1, mode='nearest')


def turn(axis, deg):
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis); a = np.radians(deg); c, s = np.cos(a), np.sin(a); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + s * K + (1 - c) * K @ K


class Hand:
    def __init__(self, d, side='.R', step=5):
        self.side = side; self.bones = [str(x) for x in d['bones']]; at = {n: i for i, n in enumerate(self.bones)}; self.rest = d['rest']; self.parent = [at.get(str(p), -1) for p in d['parent']]; self.at = at
        g = [str(x) for x in d['SK_Ember_g']]; self.names = ['hand' + side] + [b for b in self.bones if b.endswith(side) and b.split('_')[0] in ('meta', 'index', 'middle', 'ring', 'pinky', 'thumb')]
        W = d['SK_Ember_w']; cols = [g.index(n) for n in self.names if n in g]; self.used = [n for n in self.names if n in g]
        own = W[:, cols].sum(1) > .97; self.flip = np.array((1, 1, 1)) if side == '.R' else np.array((1, -1, -1)); self.idx = np.where(own)[0][::step]; self.v = d['SK_Ember_v'][self.idx]; self.w = W[self.idx][:, cols] / W[self.idx][:, cols].sum(1, keepdims=True)
        self.lead = np.array([self.used[i][:-2] for i in self.w.argmax(1)]); self.pivot = d['rest'][at['hand' + side]][:3, 3]
        # Palm side of each segment: the third of its skin furthest toward the palm. The thumb's pad faces the fingers.
        self.pads = {}
        for name in PADS + ['hand']:
            s = np.where(self.lead == name)[0]; face = np.array((-.45 * self.flip[1], .25, .85) if name.startswith('thumb') else (0, 0, 1)); q = self.v[s] @ face; self.pads[name] = s[q > np.quantile(q, .72)]
        t = side.replace('.', '_'); self.base = self.v; self.shapes = {k[6:-2]: d[k][self.idx] for k in getattr(d, 'files', d) if k.startswith('shape_') and k.endswith(t)}
        if self.shapes:
            at3 = lambda n: self.rest[at[n + side]][:3, 3]; mid = np.mean([at3(f + '_01') for f in FINGERS], 0); out = np.cross(at3('index_01') - at3('pinky_01'), at3('middle_02') - at3('middle_01')); out /= np.linalg.norm(out); out = out if (at3('thumb_03') - mid) @ out > 0 else -out; self.ways = {}
            for f in ('thumb',) + FINGERS:
                for j in (2, 3) if f == 'thumb' else (1, 2, 3):
                    n = f'{f}_0{j}'; a = at3(f'{f}_0{j + 1}') - at3(n) if j < 3 else at3(n) - at3(f'{f}_0{j - 1}'); a /= np.linalg.norm(a); p = out - a * (out @ a); self.ways[n] = a, p / np.linalg.norm(p)
    def shares(self, D):
        """How much of each joint's shape and of the fist's the rebuilt hand shows in this pose. FlexHand.inl does the same in the game."""
        bend = {}
        for n, (a, p) in self.ways.items(): now = D[self.bones[self.parent[self.at[n + self.side]]]][:3, :3].T @ D[n + self.side][:3, :3] @ a; bend[n] = np.degrees(np.arctan2(now @ p, now @ a))
        shut = np.clip((min(bend[f + '_02'] for f in FINGERS) - 45) / 45, 0, 1)                         # a grip bends the knuckles too: only four closed fingers make a fist
        return {**{'roll_' + n: max(v, 0) / 105 for n, v in bend.items() if n[-1] != '1'}, 'fist': float(np.clip((np.mean([bend[f + '_01'] for f in FINGERS]) - 45) / 45, 0, 1.15) * shut)}
    def across(self, bone):
        m = self.rest[self.at[bone + self.side]]; a = np.cross(m[:3, 1], (0, 0, 1)); return a / np.linalg.norm(a)
    def deltas(self, joints):
        """Rest frame transform of every right hand bone with the wrist held still."""
        local = {}
        for (name, bone, axis, *_), deg in zip(JOINTS, joints):
            key = bone + self.side; local[key] = local.get(key, np.eye(3)) @ turn(self.across(bone) if axis is None else np.array(axis) * self.flip, deg)
        out = {'hand' + self.side: np.eye(4)}
        for n in self.names[1:]:
            up = out[self.bones[self.parent[self.at[n]]]]; m = np.eye(4); r = local.get(n)
            if r is not None: p = self.rest[self.at[n]][:3, 3]; m[:3, :3] = r; m[:3, 3] = p - r @ p
            out[n] = up @ m
        return out
    def pose(self, x):
        """x: turn (3, degrees, applied about the wrist after the starting attitude), wrist place (3), joints."""
        D = self.deltas(x[6:]); self.v = self.base + sum(w * self.shapes[k] for k, w in self.shares(D).items() if k in self.shapes) if self.shapes else self.base; M = np.array([D[n] for n in self.used]); q = np.einsum('vb,bij,vj->vi', self.w, M[:, :3, :3], self.v) + self.w @ M[:, :3, 3]
        return (q - self.pivot) @ self.wrist(x).T + x[3:6]
    @staticmethod
    def wrist(x): return turn((1, 0, 0), x[0]) @ turn((0, 1, 0), x[1]) @ turn((0, 0, 1), x[2])


def nudged(warm, name):
    """Starts for a new hand: the old hold, and the same hold moved a few millimetres and degrees."""
    was = np.load(os.path.join(warm, name))['x']; return [was + np.r_[a, 0, 0, s, y, z, np.zeros(len(was) - 6)] for a, s, y, z in ((0, 0, 0, 0), (0, .25, -.2, -.2), (-5, -.2, 0, .2))]


def fit(folder, item='lacquer', warm=None):
    from scipy.optimize import least_squares
    G = GUNS[item]; g = np.load(os.path.join(folder, 'gun.npz')); hand = Hand(np.load(os.path.join(folder, 'hand.npz'))); field = Field(g['v'], g['f'], *G['box'], through=item == 'capstan'); trigger = np.array(G['trigger'])
    lo = np.array([-50, -118, -28, -4, -20, -13] + [j[3] for j in JOINTS], float); hi = np.array([10, -62, 28, 8, -6, -.6] + [j[4] for j in JOINTS], float); want = np.array([j[5] for j in JOINTS], float); stiff = np.array([j[6] for j in JOINTS]); lo[3:6] += G['shift']; hi[3:6] += G['shift']
    tip, thumb = hand.pads['index_03'], hand.pads['thumb_03']
    # The web of the thumb: the skin nearest the point halfway between the two knuckles beside it.
    mid = (hand.rest[hand.at['thumb_02.R']][:3, 3] + hand.rest[hand.at['index_01.R']][:3, 3]) / 2; web = np.argsort(np.linalg.norm(hand.v - mid, axis=1))[:6]; print('web', hand.v[web].mean(0).round(2), hand.lead[web])
    def cost(x):
        q = hand.pose(x); d = field(q); r = [np.minimum(0, d + GIVE) * 3.2]
        for name in PADS:
            s = hand.pads[name]; e = d[s]; near = -np.log(np.mean(np.exp(-e / .25))) * .25; k = {'index_03': 1.5, 'thumb_03': 1.6}.get(name, 1.0); r.append([k * (near + .02), k * .45 * np.mean(np.clip(e, -.1, 1.5))])
        s = hand.pads['hand']; e = d[s]; r.append([1.2 * (-np.log(np.mean(np.exp(-e / .3))) * .3), 1.6 * np.mean(np.clip(e, -.1, 2.5))])
        r.append(1.6 * (q[web].mean(0) - np.array(G['web']))); r.append(1.1 * (q[thumb].mean(0) - np.array(G['thumb'])))
        r.append(2.2 * (q[tip].mean(0) - trigger - np.array((-.35, .35, 0))) * (.35, 1, .8))
        # Three fingers stacked down the front strap, close together and curled alike.
        for name, to in zip(('middle_02', 'ring_02', 'pinky_02'), G['wrap']): r.append(.75 * (q[hand.pads[name]].mean(0) - to) * (.5, 1, 1))
        bend = x[6:].reshape(-1)[4:16].reshape(3, 4)[:, :3]; r.append(((bend[1:] - bend[:-1]) / 57.3 * 1.1).ravel())
        r.append((x[6:] - want) / 57.3 * stiff * 6); r.append([(x[0] + 18) / 57.3 * .9, (x[1] + 90) / 57.3 * .8, x[2] / 57.3 * .9])
        return np.concatenate([np.atleast_1d(np.asarray(a, float)) for a in r])
    # A new gun starts from the hold that was already looked at. A blind start can end with the thumb on the wrong side.
    starts = [np.r_[pitch, -90, 0, side, y, -3.2, want * .55] for pitch, y in ((-20, -12), (-36, -11.5)) for side in (1.2, 2.6)]
    if G['start']: was = np.array(json.load(open(os.path.join(ROOT, 'Docs/Armoury/Source', G['start'])))['fit']); starts = [was + np.r_[t, 0, 0, s, np.array(G['shift'][1:]) + (0, z), 0 * want] for t, s, z in ((0, 0, 0), (0, .4, -.4), (-10, .2, 0))]
    if warm: starts = nudged(warm, 'fit.npz')
    best = None
    for x in starts:
        sol = least_squares(cost, np.clip(x, lo + 1e-3, hi - 1e-3), bounds=(lo, hi), diff_step=2e-3, max_nfev=90, x_scale=np.r_[[20] * 3, [1.5] * 3, [25] * len(JOINTS)])
        print(x[:4].round(1), 'cost', round(sol.cost, 4), flush=True); best = sol if best is None or sol.cost < best.cost else best
    x = best.x; q = hand.pose(x); d = field(q); info = {'wrist_turn': x[:3].round(2).tolist(), 'wrist_at': x[3:6].round(3).tolist(), 'joints': {j[0]: round(float(v), 1) for j, v in zip(JOINTS, x[6:])}, 'deepest_mm': round(float(-d.min() * 10), 2), 'deep_share': round(float((d < -.2).mean()), 4), 'gap_mm': {n: round(float(d[hand.pads[n]].min() * 10), 2) for n in PADS + ['hand']}}
    print(json.dumps(info, indent=1)); np.savez(os.path.join(folder, 'fit.npz'), x=x); json.dump(info, open(os.path.join(folder, 'fit.json'), 'w'), indent=1)


def press(folder, item='lacquer'):
    """The same grip with the trigger home: only the index finger moves."""
    from scipy.optimize import least_squares
    hand = Hand(np.load(os.path.join(folder, 'hand.npz'))); x = np.load(os.path.join(folder, 'fit.npz'))['x']; pad = hand.pads['index_03']; at = hand.pose(x)[pad].mean(0); hinge = np.array(GUNS[item]['hinge']); to = turn((1, 0, 0), -GUNS[item]['pull']) @ (at - hinge) + hinge
    def cost(q): y = x.copy(); y[6:10] = q; return np.r_[(hand.pose(y)[pad].mean(0) - to) * 4, (q - x[6:10]) / 57.3]
    y = x.copy(); y[6:10] = least_squares(cost, x[6:10]).x; print('press', x[6:10].round(1), y[6:10].round(1), 'pad moves', (to - at).round(3)); np.savez(os.path.join(folder, 'press.npz'), x=y)


# The left hand takes the ampoule clip by its rails once it has sprung out: thumb below, two fingers over the top.
# The index finger is the one nearer the eye. The other way round the hand has to stand straight up and fold over, which looks like a broken wrist.
PINCH = {'thumb_03': (-1.1, 4.7, -.95), 'index_03': (-1.1, 4.3, .95), 'middle_03': (-1.1, 6.0, .95)}; PINCH = {k: tuple(np.array(v) * SIZE['lacquer']) for k, v in PINCH.items()}; COMES = np.array((.808, .505, .303))      # the way the hand should point, in the eye's frame: in from the lower left
POP = np.array((-1.4, 0, 0)) * SIZE['lacquer']       # lacquer.POP, cm


# The Capstan's hopper is held like a jar: palm on the glass, fingers round the far side, thumb over the lid. The glass is too
# short for a fourth finger, so the little one curls in under the ring finger.
HOPPER *= SIZE['capstan']
def ring(deg, r, z): a = np.radians(deg); r, z = r * SIZE['capstan'], z * SIZE['capstan']; return r * np.sin(a), HOPPER + r * np.cos(a), z                # round the hopper: 0 ahead, 90 right, 180 toward the eye
JAR = {'thumb_03': ring(175, 2.5, 8.6), 'index_03': ring(75, 2.6, 9.6), 'middle_03': ring(85, 2.45, 8.0), 'ring_03': ring(80, 1.7, 6.7)}      # capstan.HOP, cm


def jar(folder, warm=None):
    from scipy.optimize import least_squares
    g = np.load(os.path.join(folder, 'gun.npz')); hand = Hand(np.load(os.path.join(folder, 'hand.npz')), '.L'); box = dict(lo=(-10, HOPPER - 12, -1), hi=(6, HOPPER + 9, 14), h=.07)
    field = Field(g['v'], g['f'], **box)                           # the hopper as it sits, so the hand is clear of the gears before it lifts
    want = np.array([50, 55, 35, 0, 58, 58, 35, 0, 64, 60, 36, 0, 75, 75, 45, 0, 3, 8, 24, 0, 0, 25, 25], float); lo = np.array([-90, 10, -140, -13, HOPPER - 14, 0] + [j[3] for j in JOINTS], float); hi = np.array([95, 170, 80, -1, HOPPER + 4, 12] + [j[4] for j in JOINTS], float)
    hold = np.array([j[6] for j in JOINTS]) * 9; hold[12:15] *= 2                    # nothing else places the little finger
    # The forearm comes in from the left. Straight up, it hides the gun just as the hand takes hold.
    import view
    rest = {n: m for n, m in zip(hand.bones, hand.rest)}; along = rest['hand.L'][:3, 3] - rest['lowerarm.L'][:3, 3]; along /= np.linalg.norm(along); lean = view.place(view.ROTARY[1])[:3, :3]; comes = np.array((.609, .508, .609))
    was = nudged(warm, 'pinch.npz')[0] if warm else None             # a refit stays near the hold that was looked at: a few degrees more and the arm swings right over on its way in
    def cost(x):
        q = hand.pose(x); d = field(q); r = [np.minimum(0, d + .03) * 5]      # glass does not hide a pad that sinks in
        if warm: r.append(6 * (hand.wrist(x) - hand.wrist(was)).ravel()); r.append(4 * (x[3:6] - was[3:6]))
        for name, to in JAR.items(): e = hand.pads[name]; r.append(2.2 * (q[e].mean(0) - to)); r.append([1.2 * np.mean(np.clip(d[e], -.1, 1.5))])      # the whole pad lies on the glass
        for name, w in (('middle_02', .9), ('ring_02', .7), ('hand', 1.3)): e = d[hand.pads[name]]; r.append([w * np.clip(-np.log(np.mean(np.exp(-e / .3))) * .3, -1, 2)])
        r.append((x[6:] - want) / 57.3 * hold); r.append(3 * (lean @ hand.wrist(x) @ along - comes)); return np.concatenate([np.ravel(a) for a in r])
    best = None
    for x in nudged(warm, 'pinch.npz') if warm else [np.r_[a, b, c, -5.5, HOPPER - 6, 8, want] for a, b, c in ((25, 100, -50), (20, 110, -10), (30, 70, -30))]:
        s = least_squares(cost, np.clip(x, lo + 1e-3, hi - 1e-3), bounds=(lo, hi), diff_step=2e-3, max_nfev=70, x_scale=np.r_[[20] * 3, [1.5] * 3, [25] * len(JOINTS)]); print('jar', x[:3].round(), round(s.cost, 3), flush=True); best = s if best is None or s.cost < best.cost else best
    q = hand.pose(best.x); print(best.x[:6].round(1), dict(zip([j[0] for j in JOINTS], best.x[6:].round(0))), 'deepest', round(float(-field(q).min() * 10), 2), {n: (q[hand.pads[n]].mean(0) - t).round(2).tolist() for n, t in JAR.items()}); np.savez(os.path.join(folder, 'pinch.npz'), x=best.x)


def reach(hand, item):
    """How far the wrist bends, in degrees, when the arm hangs as it wants to: shoulder at rest, elbow lifted a little to the side, gun turned
    in for the reload. A hold that ignores this fits the gun and still looks broken from the player's eye."""
    import view
    lean = view.place(view.LEAN if item == 'lacquer' else view.ROTARY[1]); lean = lean @ view.mat(t=POP) if item == 'lacquer' else lean; rest = {n: m for n, m in zip(hand.bones, hand.rest)}; E, W = (rest[b + hand.side][:3, 3] for b in ('lowerarm', 'hand')); along = (W - E) / np.linalg.norm(W - E)
    def bend(x):
        R = hand.wrist(x); wrist = lean @ view.mat(R, x[3:6] - R @ hand.pivot); fore = view.arm(rest, wrist, hand.side, view.ELBOW_LEFT, False)['lowerarm'][:3, :3] @ along; return float(np.degrees(np.arccos(np.clip(fore @ wrist[:3, :3] @ along, -1, 1))))
    return bend


def opened(x, much):
    """The same hold with the fingers let go by 0 to 1, for the way in and out."""
    loose = np.array([0 if 'thumb' in j[0] else 8 if j[0].endswith(('_flex', '_tip')) else 14 if j[0].endswith('_mid') else 0 for j in JOINTS], float); y = x.copy(); y[6:] = x[6:] * (1 - much) + loose * much; return y


def pinch(folder, item='lacquer', warm=None):
    if item == 'capstan': return jar(folder, warm)
    from scipy.optimize import least_squares
    g = np.load(os.path.join(folder, 'gun.npz')); hand = Hand(np.load(os.path.join(folder, 'hand.npz')), '.L'); box = dict(lo=(-8, -6, -8), hi=(3, 14, 6), h=.07)
    own = (np.char.startswith(g['bone'], 'fill') | (g['bone'] == 'clip'))[g['f'][:, 0]]; clip, shell = Field(g['v'], g['f'][own], **box), Field(g['v'], g['f'][~own], **box); field = lambda q: np.minimum(clip(q), shell(q + POP) - .05)      # the hand sits in the clip's frame
    want = np.array([38, 38, 22, 0, 40, 40, 24, 0, 50, 48, 28, 0, 58, 50, 30, 0, 2, 4, 14, 0, 0, 16, 18], float); lo = np.array([-100, 20, -120, -16, -14, -16] + [j[3] for j in JOINTS], float); hi = np.array([100, 190, 120, -1, 12, 3] + [j[4] for j in JOINTS], float)
    import view
    bend = reach(hand, item); rest = {n: m for n, m in zip(hand.bones, hand.rest)}; along = rest['hand.L'][:3, 3] - rest['lowerarm.L'][:3, 3]; along /= np.linalg.norm(along); lean = view.place(view.LEAN)[:3, :3]; points = lambda x: lean @ hand.wrist(x) @ along
    def cost(x):
        q = hand.pose(x); r = [np.minimum(0, field(q) + GIVE) * 3]
        for name, to in PINCH.items(): r.append(3 * (q[hand.pads[name]].mean(0) - to) * (.8, .7, 1))
        r.append((x[6:] - want) / 57.3 * np.array([j[6] for j in JOINTS]) * 14); r.append(2.5 * (points(x) - COMES)); r.append([max(0, bend(x) - EASY) / 57.3 * 4]); return np.concatenate([np.ravel(a) for a in r])
    best = None
    for x in nudged(warm, 'pinch.npz') if warm else [np.r_[a, b, c, -7, -2, -4, want] for a, b, c in ((20, 100, -90), (40, 90, -40), (45, 110, 20))]:
        s = least_squares(cost, np.clip(x, lo + 1e-3, hi - 1e-3), bounds=(lo, hi), diff_step=2e-3, max_nfev=90, x_scale=np.r_[[20] * 3, [1.5] * 3, [25] * len(JOINTS)]); print('pinch', x[:3].round(), round(s.cost, 3), flush=True); best = s if best is None or s.cost < best.cost else best
    q = hand.pose(best.x); print(best.x[:6].round(1), 'wrist bends', round(bend(best.x)), dict(zip([j[0] for j in JOINTS], best.x[6:].round(0))), 'deepest', round(float(-field(q).min() * 10), 2), {n: (q[hand.pads[n]].mean(0) - t).round(2).tolist() for n, t in PINCH.items()}); np.savez(os.path.join(folder, 'pinch.npz'), x=best.x)


def show(folder, samples=24, views='right,left,under,front', size=900, item='lacquer'):
    import bpy
    from mathutils import Vector
    g, d = np.load(os.path.join(folder, 'gun.npz')), np.load(os.path.join(folder, 'hand.npz'))
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    def mesh(name, v, f, rgb, rough):
        me = bpy.data.meshes.new(name); me.from_pydata((np.asarray(v, float) / 10).tolist(), [], np.asarray(f).tolist()); me.shade_smooth(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); m = bpy.data.materials.new(name); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; me.materials.append(m)
    trig = g['bone'][g['f'][:, 0]] == 'trigger'; mesh('gun', g['v'], g['f'][~trig], (.07, .075, .085), .35); mesh('trigger', g['v'], g['f'][trig], (.7, .35, .05), .35)
    for side, name, tone in (('.R', 'fit', (.55, .30, .20)), ('.L', 'pinch', (.50, .28, .19))):
        if not os.path.exists(os.path.join(folder, name + '.npz')): continue
        h = Hand(d, side, 1); y = np.load(os.path.join(folder, name + '.npz'))['x']; back = -np.ones(len(d['SK_Ember_v']), int); back[h.idx] = np.arange(len(h.idx)); f = back[d['SK_Ember_f']]; mesh('hand' + side, h.pose(y), f[(f >= 0).all(1)], tone, .55)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.render.resolution_x = size; sc.render.resolution_y = int(size * .8); w = bpy.data.worlds.new('w'); sc.world = w; w.color = (.4, .4, .4); w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .37, .4, 1)
    for at, power in (((1.5, -1, 2.5), 60), ((-2, 1, 1.5), 35), ((0, -2.5, .5), 25)):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = power; l.size = 1.2; o = bpy.data.objects.new('l', l); o.location = at; o.rotation_euler = (-Vector(at)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
    c = bpy.data.cameras.new('c'); c.lens = 60; cam = bpy.data.objects.new('c', c); sc.collection.objects.link(cam); sc.camera = cam; mid = Vector((0, -.45, -.35)) if item == 'lacquer' else Vector((0, -1.0, -.25))
    for v in views.split(','):
        at = Vector({'right': (4, 0, .2), 'left': (-4, 0, .2), 'under': (1.2, 2.2, -3), 'front': (.9, 3.8, .3), 'back': (.6, -3.8, 1.2), 'top': (.3, -.8, 4), 'jar': (-2.0, -1.7, 1.1), 'over': (-1.2, .4, 3)}[v]); mid = Vector((-.1, -1.2, .6)) if v in ('jar', 'over') else mid; cam.location = mid + at; cam.rotation_euler = (-at).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = os.path.join(folder, f'grip_{v}.png'); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('what', choices=('pull', 'fit', 'press', 'pinch', 'show')); p.add_argument('--dir', required=True); p.add_argument('--views', default='right,left,under,front'); p.add_argument('--item', default='lacquer', choices=tuple(GUNS)); p.add_argument('--gun'); p.add_argument('--warm', help='folder with fit.npz and pinch.npz of an earlier hand'); p.add_argument('--hands'); a = p.parse_args()
    {'pull': lambda: pull(a.gun, a.hands, a.dir, a.item), 'fit': lambda: fit(a.dir, a.item, a.warm), 'press': lambda: press(a.dir, a.item), 'pinch': lambda: pinch(a.dir, a.item, a.warm), 'show': lambda: show(a.dir, views=a.views, item=a.item)}[a.what]()

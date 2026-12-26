"""Scripts the fluid and pulse previews: python Tools/armoury/fx/scene.py {lacquer,capstan} {close,side,muzzle,hand,near,hit} OUT.json [--at SECONDS ...]

The gun's kick, the liquids and the pulse are computed with the game's own numbers (SteamPistol.h, GunFluid.h).
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_fluid as F
HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS = '/mnt/project-files/armoury/events/GunEvents.json'
GREEN = dict(deep=[.0010, .018, .0030], mid=[.010, .33, .030], hot=[.30, 1.05, .16], thick=1)
TEAL = dict(deep=[.0006, .020, .024], mid=[.004, .27, .24], hot=[.18, .95, .85], thick=0)
ease = lambda t, a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((np.asarray(t, float) - a) / (b - a), 0, 1))
WALL = 3.0
TURN = 7       # degrees, GunFX.cpp, Hang
VIALS = [74.5 - 8.5 * i for i in range(6)]


def rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); x, y, z = np.array(axis, float) / np.linalg.norm(axis); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def kick(shots, t, back, rise, Wr, Zr, W=19, Z=.7, G=.437):
    """SteamGun::FKick, sampled at the frame times."""
    q = np.sqrt(1 - Zr * Zr); peak = np.exp(-Zr / q * np.arctan2(q, Zr))      # of a spring let go at speed Wr
    b = br = r = rr = 0.0; out = []; k = 0; last = t[0]
    for now in t:
        while k < len(shots) and shots[k] <= now + 1e-6: br += back * W / G; rr += rise * Wr / peak; k += 1
        left = now - last; last = now
        while left > 1e-9:
            h = min(left, 1 / 480); left -= h; br += (-W * W * b - 2 * Z * W * br) * h; b += br * h; rr += (-Wr * Wr * r - 2 * Zr * Wr * rr) * h; r += rr * h
        out.append((b, r))
    return np.array(out)


def splash(serial):
    """The drops SteamShot::Splash gives for a hit on a flat wall: position, velocity, radius, with Z out of the wall."""
    exe = os.path.join(tempfile.mkdtemp(), 'splash')
    subprocess.run([next(c for c in ('g++', 'clang++') if shutil.which(c)), '-std=c++17', '-O2', '-I', os.path.join(HERE, '../../../Source/Torrid'), os.path.join(HERE, 'splash.cpp'), '-o', exe], check=True)
    return np.array([[float(x) for x in l.split()] for l in subprocess.run([exe, str(serial)], capture_output=True, text=True, check=True).stdout.splitlines()])


def drops(d, normal, age, h=1 / 480):
    """Where they are after age seconds: drag, weight, and a stop at the wall they came from."""
    a = np.cross([0, 0, 1.0], normal); a /= np.linalg.norm(a); B = np.stack([a, np.cross(normal, a), normal]); p, v, r = d[:, :3] @ B, d[:, 3:6] @ B, d[:, 6]
    for _ in range(int(age / h)):
        s = np.linalg.norm(v, axis=1); re = 1.204 * s * 2 * r / 1.81e-5 + 1e-6; cd = 24 / re * (1 + .15 * re ** .687) + .42 / (1 + 42500 * re ** -1.16)
        v = v - v * (.375 * cd * 1.204 / 1180 * s / r)[:, None] * h; v[:, 2] -= 9.81 * h; p = p + v * h
    return np.concatenate([p, v, r[:, None]], 1)


def main():
    p = argparse.ArgumentParser(); p.add_argument('gun'); p.add_argument('view'); p.add_argument('out'); p.add_argument('--at', type=float, nargs='*'); p.add_argument('--cover', action='store_true', help='draw only how much the steam hides, white for all'); p.add_argument('--sky', type=float, default=.24, help='light from all round; the street is near 1'); p.add_argument('--back', type=float, nargs=3); p.add_argument('--fps', type=int, default=60); p.add_argument('--size', type=int, nargs=2, default=(1280, 720)); p.add_argument('--seconds', type=float, default=4.0); a = p.parse_args()
    ev = {g['name']: g for g in json.load(open(EVENTS))['guns']}['Black Lacquer' if a.gun == 'lacquer' else 'Capstan']; cap = a.gun == 'capstan'
    t = np.arange(int(a.seconds * a.fps)) / a.fps; gap, lead = ev['interval'], ev['lead']
    shots = [.8 + gap * i for i in range(5)] + [2.6] if cap else [.8] + [1.6 + gap * i for i in range(5)]
    K = kick(shots, t, *((.39, 3.2, 9, .85) if cap else (1.27, 15.0, 11, .72)))
    # Idle sway of the hand, then a quick turn to one side and back, to see the liquid answer.
    swing = 16 * (ease(t, 3.0, 3.25) - ease(t, 3.55, 3.85)); roll = 9 * (ease(t, 3.0, 3.25) - ease(t, 3.55, 3.85))
    base = np.eye(3) if a.view not in ('hand', 'near') else rot([0, 0, 1], 8 if cap else 2.2) @ rot([0, 1, 0], -2.5 if cap else -1) @ rot([1, 0, 0], 3 if cap else 5)
    axes, origin = [], []
    for i, now in enumerate(t):
        R = rot([0, 0, 1], swing[i] + .5 * np.sin(1.7 * now)) @ rot([0, 1, 0], -K[i, 1] - .4 * np.sin(2.3 * now)) @ rot([1, 0, 0], roll[i]) @ base; axes.append(R.T.ravel())      # rows: the gun's X, Y, Z in the world
        origin.append(np.array([-K[i, 0] / 100, 0, .003 * K[i, 0]]) + R @ np.array([0, 0, 0]) + np.array([.0, .10 * np.sin(np.radians(swing[i])), 0]))
    axes, origin = np.array(axes), np.array(origin)
    since = np.array([min([now - s for s in shots if s <= now + 1e-6], default=9) for now in t]); count = np.array([sum(s <= now + 1e-6 for s in shots) for now in t])
    exe = F.tool(); tanks, tracks = [], []
    def add(at, half, kind, bone, what, state, back=0, colour=GREEN):
        at = np.array(at, float); place = origin + np.einsum('ij,ijk->ik', np.tile(at / 1000, (len(t), 1)), axes.reshape(-1, 3, 3)); stir = np.where(since < .06, 6.0 if colour is GREEN else 14.0, 0.0) if state['stir'] else np.zeros(len(t))
        s = F.run(exe, what, place, a.fps, axes, stir); tanks.append(dict(at=list(at), half=half, kind=kind, bone=bone, back=back, **colour)); tracks.append((s, state))
    surge = ease(since, 0, .018) * (1 - ease(since, .035, .125)); heat = np.exp(-since / .06)
    if cap:
        left = 1 - .012 * count; drop = np.where(count > 0, np.where(since < .026, 0, np.where(since < .106, (since - .026) / .08, np.clip(1 + (since - .106) / .55, 1, 2))), 0)
        add((-70.5, 0, 35.4), [12.6, 7.7, 7.7], 0, 'frame', 'tube', dict(stir=1, Level=2.6 - 3.4 * surge, Glow=left - .30 * surge, Heat=heat, Drop=drop))
        for q in (1, -1): add((-93.7, q * 12.0, -3.8), [9.6, 7.4, 8.5], 1, 'frame', 'window', dict(stir=1, Level=3.2 - 4.6 * surge, Glow=left - .35 * surge, Heat=heat, Drop=0 * t), back=1)
    else:
        for i, x in enumerate(VIALS):
            mine = shots[i] if i < len(shots) else 99; u = np.clip((t - mine) / .145, 0, 1); left = np.where(t < mine, 1, (1 - u) ** 2)
            # Foot at z -6.7, brine from .9 to 10.3 of the glass's own height, scaled .87.
            add((x, 9.4, -1.85), [2.0, 2.02, 4.1], 2, 'clip', 'vial', dict(stir=1, Level=3.9 - 7.3 * (1 - left), Glow=left, Heat=np.where(t < mine, 0, 1.3 * np.exp(-np.maximum(t - mine, 0) / .05)), Drop=0 * t, off=(t > mine + .5)), colour=TEAL)
    def gl(R, o):      # gun frame (X, Y left, Z up) to glTF (X, Y up, Z right), column order
        C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); M = np.eye(4); M[:3, :3] = C @ R @ C.T; M[:3, 3] = C @ o; return M.T.ravel().tolist()
    views = {'lacquer': dict(close=((.045, .035, -.175), (.030, -.004, .0)), side=((.02, .02, -.50), (.02, -.01, 0)), muzzle=((.30, .16, -1.25), (.50, .02, 0)), hit=((WALL - .85, .10, -.55), (WALL, .0, 0)), hand=((-.305, .086, -.082), (.70, .086, -.082)), near=((-.305, .086, -.082), (.02, -.02, .0))),
             'capstan': dict(close=((-.060, .050, -.125), (-.080, .017, 0)), side=((-.05, .05, -.40), (-.06, 0, 0)), muzzle=((.30, .16, -1.25), (.45, .0, 0)), hit=((WALL - .85, .10, -.55), (WALL, .0, 0)), left=((-.05, .06, -.17), (-.075, .015, 0)), hand=((-.465, .072, -.10), (.6, .072, -.10)))}
    eye, look = views[a.gun][a.view]; eye = np.array(eye)
    C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); mouth = np.array([.077, 0, -.0174] if cap else [.18, 0, 0]); speed = 168.5 if cap else 166.0
    def put(R, o): M = np.eye(4); M[:3, :3] = C @ R; M[:3, 3] = C @ o; return M.T.ravel().tolist()
    fired = []
    for n, s0 in enumerate(shots):
        i = min(int(np.ceil(s0 * a.fps - 1e-6)), len(t) - 1); R = axes[max(i - 1, 0)].reshape(3, 3).T; o = origin[max(i - 1, 0)] + R @ mouth
        if a.view in ('hand', 'near'):                                      # the shot goes where the eye looks, however the gun is held
            x = C.T @ (eye + [15, 0, 0]) - o; x /= np.linalg.norm(x); y = np.cross([0, 0, 1.0], x); y /= np.linalg.norm(y); R = np.stack([x, y, np.cross(x, y)], 1)
        fired.append((s0, R, o, splash(n + 1) if cap else None))
    def around(now):
        out = []
        for n, (s0, R, o, d) in enumerate(fired):
            age = now - s0
            if age < 0: continue
            age += 1 / a.fps / 2                                  # the middle of the frame's exposure
            if age < .70:
                late = 1 - np.exp(-age / .45); m = R
                if a.view in ('hand', 'near'):                              # it swings away from the line of sight
                    side = o - C.T @ eye; side -= R[:, 0] * (side @ R[:, 0]); side /= np.linalg.norm(side); m = rot(np.cross(R[:, 0], side), TURN * (1 - np.exp(-age / .08))) @ R
                m = np.array(put(m * (1 + .35 * late), o + np.array([0, 0, .03 * late ** 2]))); out.append(dict(kind='muzzle', m=m.tolist(), age=age, seed=n * 3.7, spent=max(now - shots[n + 1], 0) + .5 / a.fps if n + 1 < len(shots) and now >= shots[n + 1] else 0))   # GunFX.cpp, Hang
            way = R[:, 0]; far = (WALL - o[0]) / way[0]; flown = min(speed * age, far)
            if age < far / speed + .3: out.append(dict(kind='wake', m=put(R, o), age=age, long=flown, speed=speed))
            hit = age - far / speed
            if a.view == 'hit' and hit > 0:
                at = o + way * far; N = np.array([-1.0, 0, 0]); F = np.stack([[0, 1.0, 0], [0, 0, 1.0], N], 1); F[:, 0] = np.cross(F[:, 1], N)
                if hit < .7: out.append(dict(kind='burst', m=put(F, at), age=hit, seed=n * 5.1, green=int(cap)))
                if cap: out.append(dict(kind='splat', m=put(F, at + N * .002), age=hit, seed=n * 2.3))
                if cap and hit < .8: q = drops(d, N, hit); q[:, :3] += at; q[:, :3] = q[:, :3] @ C.T; q[:, 3:6] = q[:, 3:6] @ C.T; out.append(dict(kind='drops', d=q.round(5).tolist(), age=hit))
        return out
    frames = []; pick = range(len(t)) if not a.at else [int(round(x * a.fps)) for x in a.at]
    for i in pick:
        n = max(count[i], 1); clip = ['Idle', float(t[i] % 2)] if since[i] > .29 else [f'Fire_{n}', float(lead + since[i])]
        if clip[0] == 'Idle' and count[i]: clip = [f'Fire_{n}', .29]
        f = dict(t=float(t[i]), gun=gl(axes[i].reshape(3, 3).T, origin[i]), eye=list(map(float, eye)), look=look, clip=clip, tanks=[])
        for s, st in tracks:
            q = {k: float(np.broadcast_to(st[k], t.shape)[i]) for k in ('Level', 'Glow', 'Heat', 'Drop')}; f['tanks'].append(dict(up=s[i, :3].tolist(), Hump=s[i, 3] * 1000, Froth=s[i, 4], Rise=s[i, 5] * 1000, Drift=s[i, 6] * 1000, Film=s[i, 7] * 1000, off=bool(np.broadcast_to(st.get('off', False), t.shape)[i]), **q))
        if not cap:
            spent = int(count[i]); live = min(spent, 5); used = max(spent - 1, 0); sh = since[i]
            f['pulse'] = dict(**{'from': [VIALS[used] if sh < .5 else VIALS[live], 9.4, -2]}, Front=float(np.clip(sh / .145, 0, 1.6)) if sh < .5 else -1, Power=float(1.5 * np.exp(-max(0, sh - .12) / .10)) if sh < .5 else 0,
                              Rest=float((t[i] % 1.8) / 1.8 * 1.5 - .1), RestPower=float(.45 * (1 - spent / 6) * ease(sh, .45, .8)), Swell=float(np.exp(-sh / .22) * (.5 + .5 * np.cos(2 * np.pi * 9 * sh))), Charge=1 - spent / 6, Clock=float(t[i]),
                              bolt=[float(sh), spent, 1.0] if sh < .5 else [float(t[i] % 1.8), float(t[i] // 1.8 + 11), float(.4 * (1 - spent / 6) * ease(sh, .45, .8))])
        f['fx'] = around(float(t[i]) + 1e-6)
        if count[i] and since[i] < .15:                           # GunFX.cpp, Shine
            _, R, o, _ = fired[count[i] - 1]; h = 1 / a.fps; f['glow'] = dict(at=(C @ (o + R[:, 0] * .25)).tolist(), lux=float((2.6 if cap else 6.) * np.exp(-since[i] / .03) * (1 - np.exp(-h / .03)) * .03 / h))
        frames.append(f)
    hide = ['charge', 'medium'] if cap else [f'fill_{i}' for i in range(6)]
    json.dump(dict(size=a.size, fov=dict(hand=58, near=36).get(a.view, 32), sky=a.sky, back=a.back, tanks=tanks, frames=frames, hide=hide, pulse=not cap, bloom=0 if a.cover else .22, cover=a.cover, wall=WALL if a.view == 'hit' else 0), open(a.out, 'w'))


if __name__ == '__main__': main()

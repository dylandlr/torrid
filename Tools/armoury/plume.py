"""The steam that follows the shot, solved as a flow and drawn frame by frame.

python Tools/armoury/plume.py --item lacquer --out DIR [--cell 1.7] [--frames N]       needs numpy, scipy, opencv
Writes DIR/0000.png ... for film.py, which stands them up in the barrel's plane.

steam.py says what is left in the barrel when the shot leaves. It blows down through the muzzle at the speed of sound,
swells to street pressure and drives a three-dimensional incompressible air flow. The code tracks the steam fraction.
Fog appears only where the mixture is colder than its dew point, so the jet is clear at the muzzle, turns white as
air mixes in and dries out at the edges. Left out: the pressure wave, and steam being lighter than air except as lift.
"""
import os, sys, argparse, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import scipy.fft as F
from scipy.ndimage import map_coordinates
from concurrent.futures import ThreadPoolExecutor
from math import pi, sqrt
import steam as S

AIR, DAMP, VAPOUR, HAZE = 12.0, .85, .60, 300.0               # C, relative humidity, kg/m3 of steam at 100 C, m2 of shadow per kg of fog
psat = lambda t: 610.94 * np.exp(17.625 * t / (t + 243.04))
ROOM = DAMP * psat(AIR) / S.PA


def blowdown(g, dt=2e-6):
    """What leaves the muzzle after the shot: rows of time, mass flow, speed and temperature at street pressure."""
    o, rows = S.fire(g, trace=True); A = pi * g.bore ** 2 / 4; V = g.chamber + A * g.barrel; t, _, _, pc, pb, Tc, _ = rows[-1]; T0 = g.heat + S.TC
    m = pc * V / (S.R * Tc); u = m * S.CV * Tc; mb = pb * g.boiler / (S.R * T0); ub = mb * S.CV * T0; s = 0.0; out = []
    while pc > S.PA * 1.02 and s < .02:
        lift = np.sin(pi * (t + s) / g.dwell) if t + s < g.dwell else 0; Tb = ub / (mb * S.CV); a = S.flow(pb, Tb, pc, pi * g.port ** 2 / 4 * lift); b = S.flow(pc, Tc, S.PA, A, .95)
        mb -= a * dt; ub -= a * S.CP * Tb * dt; m += (a - b) * dt; u += (a * S.CP * Tb - b * S.CP * Tc) * dt; Tc = u / (m * S.CV); pc = u * (S.G - 1) / V; pb = ub * (S.G - 1) / g.boiler
        T1 = Tc * (S.PA / max(pc, S.PA)) ** ((S.G - 1) / S.G); out.append((s, b, sqrt(max(0, 2 * S.CP * (Tc - T1))), T1)); s += dt
    return np.array(out), o


def main():
    p = argparse.ArgumentParser(); p.add_argument('--item', default='lacquer'); p.add_argument('--out', required=True); p.add_argument('--cell', type=float, default=1.7); p.add_argument('--frames', type=int, default=0); a = p.parse_args()
    T = importlib.import_module(a.item); film = T.FILM; h = a.cell / 1000; os.makedirs(a.out, exist_ok=True)
    jet, shot = blowdown(T.GUN); total = np.trapezoid(jet[:, 1], jet[:, 0]); print(f'after the shot: {total * 1e3:.3f} g over {jet[-1, 0] * 1e3:.2f} ms, first {jet[0, 2]:.0f} m/s', flush=True)
    N = tuple(F.next_fast_len(int(round(q / h)), real=True) for q in (.66, .21, .21)); print('cells', N, flush=True)
    x0 = -.030                                                 # box start relative to the muzzle
    X, Y, Z = np.meshgrid(*(np.arange(n, dtype='f') for n in N), indexing='ij'); ry, rz = (Y - N[1] / 2 + .5) * h, (Z - N[2] / 2 + .5) * h; rad = np.hypot(ry, rz); far = X * h + x0
    k = [F.fftfreq(n) * n * 2 * pi / (n * h) for n in N[:2]] + [F.rfftfreq(N[2]) * 2 * pi / h]; K = np.meshgrid(*[q.astype('f') for q in k], indexing='ij'); K2 = sum(q * q for q in K); K2[0, 0, 0] = 1
    edge = np.ones(N, 'f')                                     # calm the rim, so nothing comes round the back
    for i, C in enumerate((X, Y, Z)): d = np.minimum(C, N[i] - 1 - C); edge *= np.clip(d / 8, 0, 1) ** .25
    pool = ThreadPoolExecutor(4); u = [np.zeros(N, 'f') for _ in range(3)]; c = np.zeros(N, 'f'); rng = np.random.default_rng(3)
    wob = [F.irfftn(F.rfftn(rng.normal(size=N).astype('f'), workers=4) * np.exp(-K2 * (.004 ** 2)), N, workers=4).astype('f') for _ in range(3)]; wob = [w / w.std() for w in wob]; mouth = (rad < .006) & (far >= 0) & (far < .006); wob = [w - w[mouth].mean() for w in wob]      # swirl only: a net push would bend the jet off the bore
    def project(u):
        H = [F.rfftn(q, workers=4) for q in u]; D = sum(k_ * q for k_, q in zip(K, H)) / K2; return [F.irfftn(q - k_ * D, N, workers=4).astype('f') for k_, q in zip(K, H)]
    def carry(q, P): return map_coordinates(q, P, order=1, mode='nearest', prefilter=False)
    def curl(u):
        g = lambda q, ax: (np.roll(q, -1, ax) - np.roll(q, 1, ax)) / (2 * h); return [g(u[2], 1) - g(u[1], 2), g(u[0], 2) - g(u[2], 0), g(u[1], 0) - g(u[0], 1)]
    # Camera rays through a sheet in the barrel's plane, seen from the film's eye.
    eye, L = np.array(film[0]) + (0, 0, getattr(T, 'RHO', 0) / 1000), T.TRAVEL / 1000; pw, ph = int(.38 / .0005), int(.16 / .0005); sx = L - .002 + (np.arange(pw) + .5) * .0005; sz = .08 - (np.arange(ph) + .5) * .0005
    PX, PZ = np.meshgrid(sx, sz); ray = np.stack([PX - eye[0], np.full_like(PX, -eye[1]), PZ - eye[2]], -1); ray /= -ray[..., 1:2]; ys = np.arange(-N[1] * h / 2 + h, N[1] * h / 2, h * .8)[::-1]; ds = np.linalg.norm(ray, axis=-1) * h * .8
    def draw(name):
        t = AIR + c * (110 - AIR); fog = np.maximum(0, c + (1 - c) * ROOM - psat(t) / S.PA) * VAPOUR; fog[t >= 100] = 0; sig = (fog * HAZE).astype('f')
        up = np.exp(-(np.cumsum(sig[:, :, ::-1], 2)[:, :, ::-1]) * h * .8); near = np.exp(-(np.cumsum(sig[:, ::-1], 1)[:, ::-1]) * h * .6); lit = .20 + .62 * up + .30 * near
        def sample(y): q = [(PX - y * ray[..., 0] - L - x0) / h, np.full_like(PX, y / h + N[1] / 2 - .5), (PZ - y * ray[..., 2]) / h + N[2] / 2 - .5]; return map_coordinates(sig, q, order=1), map_coordinates(lit, q, order=1)
        through = np.ones_like(PX); col = np.zeros_like(PX)
        for s, l in pool.map(sample, ys): step = 1 - np.exp(-s * ds); col += through * step * l; through *= 1 - step
        al = 1 - through; b = np.where(al > 1e-4, col / np.maximum(al, 1e-4), .6).clip(0, 1); fade = np.clip((PX - L + .002) / .004, 0, 1) * np.clip((.08 - np.abs(PZ)) / .03, 0, 1) ** 1.5; im = np.stack([b, b * .985, b * .955, al * fade], -1); cv2.imwrite(os.path.join(a.out, name), (im.clip(0, 1) * 65535).round().astype('uint16'))
        return al.max()
    # film.py's clock: frame f shows START + f / RATE / SLOW, and the shot leaves at .05 + its time in the barrel.
    SLOW, RATE, START, FRAMES = T.CLOCK; FRAMES = a.frames or FRAMES; leave = getattr(T, 'HIT', .05) + shot['time']; now = 0.0; n = 0
    for f in range(FRAMES):
        goal = START + f / RATE / SLOW - leave
        while now < goal:
            top = max(float(np.abs(q).max()) for q in u); live = now < jet[-1, 0]; sp = float(np.interp(now, jet[:, 0], jet[:, 2])) if live else 0
            dt = min(goal - now, 5 * h / max(top, sp, 1e-3), 6e-4, 2.5e-5 if live else 1)
            back = [X - u[0] * dt / h, Y - u[1] * dt / h, Z - u[2] * dt / h]; r = list(pool.map(lambda q: carry(q, back), u + [c])); u, c = r[:3], r[3]
            if live:                                           # the swollen jet: same mass and momentum, at street pressure
                md, T1 = float(np.interp(now, jet[:, 0], jet[:, 1])), float(np.interp(now, jet[:, 0], jet[:, 3])); area = md * S.R * T1 / S.PA / max(sp, 1); R = max(sqrt(area / pi), 2.2 * h); disc = np.clip((R - rad) / h + .5, 0, 1) * ((far >= 0) & (far < .006))
                u[0] += disc * (sp * min(1, area / (pi * R * R)) - u[0]); c += disc * (1 - c)
                for q, w in zip(u, wob): q += disc * w * sp * .06
            w = curl(u); m = np.sqrt(sum(q * q for q in w)); g = np.stack([(np.roll(m, -1, i) - np.roll(m, 1, i)) for i in range(3)]); g /= np.sqrt((g * g).sum(0)) + 1e-6 + m.mean() * 1e-3; e = .18 * h
            u[0] += dt * e * (g[1] * w[2] - g[2] * w[1]); u[1] += dt * e * (g[2] * w[0] - g[0] * w[2]); u[2] += dt * (e * (g[0] * w[1] - g[1] * w[0]) + 9.81 * .5 * c)
            u = [q * edge for q in project(u)]; c = c.clip(0, 1) * edge; now += dt; n += 1
        print(f, f'{goal * 1e3:.1f} ms', n, 'steps', f'top {max(float(np.abs(q).max()) for q in u):.1f} m/s, cover {draw(f"{f:04d}.png"):.2f}', flush=True)


if __name__ == '__main__': main()

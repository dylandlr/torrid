"""The steam that leaves a gun's muzzle, solved in three dimensions and stored as a small volume for each moment.

python Tools/armoury/fx/cloud.py {lacquer,capstan} OUT.npz [--cell 3.2] [--frames 48] [--life .9]     needs numpy, scipy, numba
Same physics as ../plume.py, which films it from one side. The game can look from anywhere, so this keeps the volume.
Channels: fog (the part you see), light left after the fog above and around it, and steam that is still hot and clear.
Time is squared: frame i shows life*(i/(frames-1))^2, because nearly everything happens in the first tenth of a second.
"""
import os, sys, argparse, importlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np, scipy.fft as F
from scipy.ndimage import map_coordinates, gaussian_filter
from math import pi, sqrt
import numba as nb
import steam as S, plume as P

BOX, BACK, SIZE = (1.12, .36, .36), .04, (128, 32, 32)            # metres, metres behind the muzzle, texels


@nb.njit(parallel=True, fastmath=True, cache=True)
def move(u, v, w, c, s):
    """Carry the flow and the steam along the flow for s cells per unit speed."""
    nx, ny, nz = c.shape; o = np.empty((4, nx, ny, nz), np.float32)
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                x = min(max(i - u[i, j, k] * s, 0), nx - 1.001); y = min(max(j - v[i, j, k] * s, 0), ny - 1.001); z = min(max(k - w[i, j, k] * s, 0), nz - 1.001)
                a, b, d = int(x), int(y), int(z); x -= a; y -= b; z -= d
                for n, q in enumerate((u, v, w, c)):
                    o[n, i, j, k] = ((q[a, b, d] * (1 - z) + q[a, b, d + 1] * z) * (1 - y) + (q[a, b + 1, d] * (1 - z) + q[a, b + 1, d + 1] * z) * y) * (1 - x) + ((q[a + 1, b, d] * (1 - z) + q[a + 1, b, d + 1] * z) * (1 - y) + (q[a + 1, b + 1, d] * (1 - z) + q[a + 1, b + 1, d + 1] * z) * y) * x
    return o


@nb.njit(parallel=True, fastmath=True, cache=True)
def whirl(u, v, w, c, h, e, dt):
    """Put back the small eddies the grid smears away, and lift the light steam."""
    nx, ny, nz = c.shape; W = np.zeros((4, nx, ny, nz), np.float32); r = 1 / (2 * h)
    for i in nb.prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                a = (w[i, j + 1, k] - w[i, j - 1, k] - v[i, j, k + 1] + v[i, j, k - 1]) * r; b = (u[i, j, k + 1] - u[i, j, k - 1] - w[i + 1, j, k] + w[i - 1, j, k]) * r; d = (v[i + 1, j, k] - v[i - 1, j, k] - u[i, j + 1, k] + u[i, j - 1, k]) * r
                W[0, i, j, k] = a; W[1, i, j, k] = b; W[2, i, j, k] = d; W[3, i, j, k] = (a * a + b * b + d * d) ** .5
    for i in nb.prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                x = W[3, i + 1, j, k] - W[3, i - 1, j, k]; y = W[3, i, j + 1, k] - W[3, i, j - 1, k]; z = W[3, i, j, k + 1] - W[3, i, j, k - 1]; l = dt * e / ((x * x + y * y + z * z) ** .5 + .5)
                u[i, j, k] += l * (y * W[2, i, j, k] - z * W[1, i, j, k]); v[i, j, k] += l * (z * W[0, i, j, k] - x * W[2, i, j, k]); w[i, j, k] += l * (x * W[1, i, j, k] - y * W[0, i, j, k]) + dt * 4.9 * c[i, j, k]


def main():
    p = argparse.ArgumentParser(); p.add_argument('gun'); p.add_argument('out'); p.add_argument('--cell', type=float, default=5.0); p.add_argument('--frames', type=int, default=48); p.add_argument('--life', type=float, default=.6); p.add_argument('--air', type=float, default=10.); p.add_argument('--damp', type=float, default=.95); p.add_argument('--threads', type=int, default=2); a = p.parse_args()
    G = importlib.import_module({'capstan': 'capstan_mech'}.get(a.gun, a.gun)).GUN; h = a.cell / 1000
    P.AIR = a.air; room = a.damp * P.psat(a.air) / S.PA       # a wet night street; plume.py's drier air clears in half the time
    jet, shot = P.blowdown(G); print(f'{np.trapezoid(jet[:, 1], jet[:, 0]) * 1e3:.3f} g in {jet[-1, 0] * 1e3:.2f} ms, {jet[0, 2]:.0f} m/s at first', flush=True)
    N = tuple(F.next_fast_len(int(round(q / h)), real=True) for q in BOX); W = a.threads
    X, Y, Z = np.meshgrid(*(np.arange(n, dtype='f') for n in N), indexing='ij'); rad = np.hypot((Y - N[1] / 2 + .5) * h, (Z - N[2] / 2 + .5) * h); far = X * h - BACK
    k = [F.fftfreq(n) * n * 2 * pi / (n * h) for n in N[:2]] + [F.rfftfreq(N[2]) * 2 * pi / h]; K = np.meshgrid(*[q.astype('f') for q in k], indexing='ij'); K2 = sum(q * q for q in K); K2[0, 0, 0] = 1
    edge = np.ones(N, 'f')
    for i, C in enumerate((X, Y, Z)): edge *= np.clip(np.minimum(C, N[i] - 1 - C) / 7, 0, 1) ** .25
    nb.set_num_threads(W); u = [np.zeros(N, 'f') for _ in range(3)]; c = np.zeros(N, 'f'); rng = np.random.default_rng(3)
    wob = [F.irfftn(F.rfftn(rng.normal(size=N).astype('f'), workers=W) * np.exp(-K2 * .005 ** 2), N, workers=W).astype('f') for _ in range(3)]; mouth = (rad < 2.2 * h) & (far >= 0) & (far < 2.2 * h); wob = [w / w.std() for w in wob]; wob = [w - w[mouth].mean() for w in wob]
    def project(u):
        H = [F.rfftn(q, workers=W) for q in u]; D = sum(k_ * q for k_, q in zip(K, H)) / K2; return [F.irfftn(q - k_ * D, N, workers=W).astype('f') for k_, q in zip(K, H)]
    psat = P.psat; out = np.zeros((a.frames, *SIZE, 3), 'f'); at = [(np.arange(s) + .5) * n / s - .5 for s, n in zip(SIZE, N)]
    def keep(i):
        t = P.AIR + c * (110 - P.AIR); fog = np.maximum(0, c + (1 - c) * room - psat(t) / S.PA) * P.VAPOUR; fog[t >= 100] = 0; sig = (fog * P.HAZE).astype('f')
        cut = lambda s, ax, back: np.exp(-(np.flip(np.cumsum(np.flip(s, ax), ax), ax) if back else np.cumsum(s, ax)) * h * .7)
        light = .40 * cut(sig, 2, True) + sum(.12 * cut(sig, ax, b) for ax, b in ((0, False), (0, True), (1, False), (1, True), (2, False)))
        M = np.meshgrid(*at, indexing='ij'); blur = [.45 * n / s for s, n in zip(SIZE, N)]
        for j, q in enumerate((sig, light, np.maximum(c - .25, 0) / .75)): out[i, ..., j] = map_coordinates(gaussian_filter(q.astype('f'), blur), M, order=1, mode='nearest')
    now = 0.0; n = 0
    for f in range(a.frames):
        goal = a.life * (f / (a.frames - 1)) ** 2
        while now < goal - 1e-9:
            top = max(float(np.abs(q).max()) for q in u); live = now < jet[-1, 0]; sp = float(np.interp(now, jet[:, 0], jet[:, 2])) if live else 0
            dt = min(goal - now, 4 * h / max(top, sp, 1e-3), 4e-3, 5e-5 if live else 1)
            r = move(*u, c, np.float32(dt / h)); u, c = [r[0], r[1], r[2]], r[3]
            if live:
                md, T1 = float(np.interp(now, jet[:, 0], jet[:, 1])), float(np.interp(now, jet[:, 0], jet[:, 3])); area = md * S.R * T1 / S.PA / max(sp, 1); R = max(sqrt(area / pi), 2.0 * h); disc = np.clip((R - rad) / h + .5, 0, 1) * ((far >= 0) & (far < 2.2 * h))
                part = min(1, area / (pi * R * R)); u[0] += disc * (sp * sqrt(part) - u[0]); c += disc * (max(part, .2) - c)       # spread over the cells it covers with the same push
                for q, w in zip(u, wob): q += disc * w * sp * .07
            whirl(*u, c, np.float32(h), np.float32(.22 * h), np.float32(dt))
            u = [q * edge for q in project(u)]; c = c.clip(0, 1) * edge; now += dt; n += 1
        keep(f); s = out[f, ..., 0]; seen = np.argwhere(s > .3); print(f, f'{goal * 1e3:.1f} ms, {n} steps, thickest {s.max():.1f} /m, reach {((seen[:, 0].max() + .5) * BOX[0] / SIZE[0] - BACK) * 100 if len(seen) else 0:.0f} cm, fastest {max(float(np.abs(q).max()) for q in u):.1f} m/s', flush=True)
    np.savez_compressed(a.out, v=out.astype('f2'), life=a.life, box=BOX, back=BACK, jet=jet[::max(1, len(jet) // 200)])


if __name__ == '__main__': main()

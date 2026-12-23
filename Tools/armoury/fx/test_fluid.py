"""Checks Source/Torrid/GunFluid.h: python Tools/armoury/fx/test_fluid.py. Needs numpy and a C++ compiler."""
import os, shutil, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))


def tool():
    out = os.path.join(tempfile.mkdtemp(), 'track'); cc = next(c for c in ('g++', 'clang++') if shutil.which(c))
    subprocess.run([cc, '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror', '-Wshadow', os.path.join(HERE, 'track.cpp'), '-o', out], check=True); return out


def run(exe, tank, at, fps=60, axes=None, stir=None):
    n = len(at); axes = np.tile(np.eye(3).ravel(), (n, 1)) if axes is None else axes; stir = np.zeros(n) if stir is None else stir
    text = f'{fps}\n' + '\n'.join(' '.join(f'{x:.9g}' for x in (*p, *a, s)) for p, a, s in zip(at, axes, stir))
    return np.array([[float(x) for x in l.split()] for l in subprocess.run([exe, tank], input=text, capture_output=True, text=True, check=True).stdout.splitlines()])


def main():
    exe = tool(); modes = {l.split()[0]: list(map(float, l.split()[1:])) for l in subprocess.run([exe, 'modes'], capture_output=True, text=True).stdout.splitlines()}
    for k, m in modes.items(): print(f'{k:7} along {m[0] / 2 / np.pi:5.1f} Hz, across {m[1] / 2 / np.pi:5.1f} Hz, damping {m[2]:.3f}, bubbles climb {m[4] * 1000:.1f} mm/s')
    bad = []
    def check(name, ok, note=''): print('ok  ' if ok else 'FAIL', name, note); ok or bad.append(name)
    # A push of 5 cm/s, watched finely: the wave must ring at the rate and die at the ratio the sources give.
    fps = 960; t = np.arange(fps) / fps; at = np.zeros((fps, 3)); at[:, 0] = np.where(t > .05, .05 * (t - .05), 0)
    s = run(exe, 'tube', at, fps); tilt = np.degrees(np.arctan2(s[:, 0], s[:, 2])); w, z = modes['tube'][0], modes['tube'][2]
    up = [i for i in range(60, fps - 1) if tilt[i - 1] * tilt[i] < 0]; half = np.diff(up[:4]).mean() / fps; want = np.pi / (w * np.sqrt(1 - z * z))
    check('wave rate', abs(half / want - 1) < .04, f'{half * 1000:.1f} ms a half swing, theory {want * 1000:.1f}')
    peaks = [abs(tilt[a:b]).max() for a, b in zip([up[0], up[1]], [up[1], up[2]])]; d = np.log(peaks[0] / peaks[1]); got = d / np.hypot(np.pi, d)
    check('damping', abs(got / z - 1) < .08, f'{got:.3f}, theory {z:.3f}')
    check('settles level', abs(tilt[-1]) < .05, f'{tilt[-1]:.4f} deg')
    # Same second at 30, 60 and 144 frames a second. The swing must be alike.
    tops = []
    for f in (30, 60, 144):
        u = np.arange(f) / f; p = np.zeros((f, 3)); p[:, 0] = -.0039 * np.sin(np.clip(u, 0, .165) / .165 * np.pi); q = run(exe, 'tube', p, f); tops.append(np.degrees(np.arctan2(abs(q[:, 0]), q[:, 2])).max())
    check('frame rate', max(tops) / min(tops) < 1.35, ' '.join(f'{x:.1f}' for x in tops) + ' deg')
    # Tip the gun up and hold it: the surface must end level with the world, not with the gun.
    a = np.radians(np.minimum(np.arange(180) * 1.0, 40)); ax = np.stack([np.cos(a), 0 * a, np.sin(a), 0 * a, 1 + 0 * a, 0 * a, -np.sin(a), 0 * a, np.cos(a)], 1); s = run(exe, 'tube', np.zeros((180, 3)), 60, ax)
    check('stays level when tipped', abs(np.degrees(np.arctan2(s[-1, 0], s[-1, 2])) - 40) < .3)
    # Upside down and thrown about: nothing may blow up.
    r = np.random.default_rng(1); p = np.cumsum(r.normal(size=(1200, 3)) * .03, 0); g = np.cumsum(r.normal(size=1200) * .3); ax = np.stack([np.cos(g), 0 * g, np.sin(g), 0 * g, 1 + 0 * g, 0 * g, -np.sin(g), 0 * g, np.cos(g)], 1)
    for k in modes:
        s = run(exe, k, p, 60, ax); check(f'{k} survives shaking', np.isfinite(s).all() and abs(np.linalg.norm(s[:, :3], axis=1) - 1).max() < 1e-4 and s[:, 4].max() <= 1, f'froth up to {s[:, 4].max():.2f}')
    # The ooze must roll and the brine shiver.
    check('character', modes['vial'][0] > 4 * modes['tube'][0] and modes['tube'][2] > 3 * modes['vial'][2])
    print('FAILED ' + ', '.join(bad) if bad else 'all pass'); return bool(bad)


if __name__ == '__main__': sys.exit(main())

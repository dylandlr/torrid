"""Sounds of the Black Lacquer pistol, built from the same numbers that size and animate it.

    python Tools/armoury/sound.py --out OUT/audio [--sheet]

The report starts as the steam left in the barrel when the shot leaves: the blowdown is integrated, its change of flow
gives the pressure pulse, and its flow gives the roar. On top sit the open barrel's resonance, the slide coming home,
the striker and the two reeds. The mix between those layers is chosen by eye on the spectrum and by level, not measured
from a real gun. Files are 44.1 kHz stereo, 16 bit, the format TideAudio loads from Content/AudioSource.
"""
import argparse, json, os, sys
from dataclasses import replace
from math import pi, sqrt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, resample_poly
import steam as S
from roster import GUNS

RATE = 44100; OVER = 8; tau = 2 * pi
GUN = replace(GUNS['Starling'], name='BlackLacquer', boiler=40e-6); REED = (66e-3, .95e-3)       # as in lacquer.py, which needs Blender to import
PEAK = {'Shot': .89, 'Dry': .34, 'Reload': .46, 'Draw': .36}


def blowdown(g, shot, seconds=.02):
    """Steam leaving the open muzzle, kg/s at RATE * OVER."""
    dt = 1 / (RATE * OVER); A = pi * g.bore ** 2 / 4; V = g.chamber + A * g.barrel; T = shot['exit_temp'] + S.TC; m = shot['exit'] * V / (S.R * T); u = m * S.CV * T; out = []
    for _ in range(int(seconds / dt)):
        p = u * (S.G - 1) / V; T = u / (m * S.CV); f = S.flow(p, T, S.PA, A); out.append(f); m -= f * dt; u -= f * dt * S.CP * T
    return np.array(out)


def band(x, lo, hi, order=2):
    if lo: x = sosfilt(butter(order, lo, 'high', fs=RATE, output='sos'), x)
    return sosfilt(butter(order, hi, fs=RATE, output='sos'), x) if hi else x


def ring(t, modes, at=0):
    """Struck metal or glass: (Hz, level, seconds to fall to 1/e) for each mode."""
    u = np.maximum(t - at, 0); return sum(a * np.sin(tau * f * u) * np.exp(-u / d) for f, a, d in modes) * (t >= at)


def hiss(rng, t, at, rise, fall, lo, hi):
    u = t - at; return band(rng.standard_normal(len(t)), lo, hi) * np.where(u < 0, 0, np.minimum(1, u / rise) * np.exp(-np.maximum(u - rise, 0) / fall))


def norm(x): return x / np.abs(x).max()


def shot(g, one, home, note, n):
    rng = np.random.default_rng(100 + n); t = np.arange(int(RATE * .85)) / RATE; lead = .0006
    flow = blowdown(g, one); pulse = np.gradient(flow, 1 / (RATE * OVER)); pulse[0] = flow[0] * RATE * OVER / 4
    pulse = norm(resample_poly(np.r_[np.zeros(OVER * 26), pulse], 1, OVER)); crack = np.zeros_like(t); k = min(len(t), len(pulse)); crack[:k] = pulse[:k]
    push = np.zeros_like(t); q = flow[::OVER] / flow.max(); push[26:26 + len(q)] = q
    roar = band(rng.standard_normal(len(t)), 700, 15000) * np.sqrt(np.convolve(push, np.exp(-t[:9000] / .011) / 60)[:len(t)])      # the cloud keeps roaring after the barrel is empty
    # Steam in a tube shut at the breech: odd quarter waves, blurred because the gas cools as it goes.
    c = sqrt(S.G * S.R * (one['exit_temp'] * .8 + S.TC)); f0 = c / 4 / (g.barrel + .3 * g.bore); pipe = ring(t, [(f0 * (2 * i + 1) * (1 + .006 * rng.standard_normal()), .9 / (i + 1), .0085 / (i + 1) ** .5) for i in range(5)], lead)
    thump = np.sin(tau * (62 * t + 5.2 * (1 - np.exp(-t / .012)))) * np.exp(-t / .042) * (1 - np.exp(-t / .0008))
    d = 1 + .012 * (n - 2.5); clank = ring(t, [(1730 * d, .5, .020), (2960 * d, 1, .016), (4410 * d, .7, .011), (7150 * d, .45, .007)], home) + .35 * hiss(rng, t, home, .0005, .004, 2500, 12000)
    strike = ring(t, [(3900, 1, .003), (6800, .6, .002)], 0)
    reed = ring(t, [(note * k, a, d) for k, a, d in ((1, 1, .22), (1.006, .8, .20), (6.27, .30, .060), (17.55, .10, .018))], lead) * (1 - np.exp(-t / .004))
    glass = ring(t, [((5200 + 260 * n), 1, .05), ((8300 + 300 * n), .5, .03)], lead + .002); feed = hiss(rng, t, .012, .010, one['ready'] * .55, 3000, 11000)
    x = 1.0 * crack + .80 * norm(roar) + .42 * norm(pipe) + .40 * norm(thump) + .16 * norm(clank) + .08 * strike + .11 * norm(reed) + .018 * norm(glass) + .040 * norm(feed)
    return np.tanh(1.7 * x)


def dry(note):
    rng = np.random.default_rng(7); t = np.arange(int(RATE * .32)) / RATE
    return ring(t, [(2100, .5, .004), (4300, .4, .003)], .004) * .4 + ring(t, [(3150, 1, .011), (5230, .7, .008), (8100, .35, .005)], .040) + .25 * hiss(rng, t, .040, .0004, .003, 3000, 13000) + .10 * ring(t, [(note, 1, .09), (note * 6.27, .3, .03)], .040)


def reload(note):
    """Follows the Reload clip: springs out .08 s, clear of the gun .45, down .90, new clip up 1.0 to 1.35, home 1.55."""
    rng = np.random.default_rng(11); t = np.arange(int(RATE * 1.95)) / RATE; x = np.zeros_like(t)
    def tap(at, level, d=1.0): return level * (ring(t, [(1890 * d, .6, .014), (3240 * d, 1, .012), (5570 * d, .5, .007)], at) + .3 * hiss(rng, t, at, .0004, .004, 2200, 11000))
    def glasses(at, level): return sum(level * rng.uniform(.4, 1) * ring(t, [(f, 1, .055), (f * 1.61, .45, .03), (f * 2.4, .2, .015)], at + rng.uniform(0, .05)) for f in rng.uniform(3300, 5200, 4))
    def rub(a, b, level): e = np.clip((t - a) / (b - a), 0, 1); return level * band(rng.standard_normal(len(t)), 1500, 7000) * np.sin(pi * e) ** 1.5 * (1 + .5 * np.sign(np.sin(tau * 70 * t)))
    x += tap(.080, .8) + rub(.16, .42, .16) + glasses(.40, .10) + glasses(.88, .06) + glasses(1.02, .10) + glasses(1.16, .12) + rub(1.20, 1.53, .17) + tap(1.545, 1.0, .82) + tap(1.572, .5, 1.2)
    return x + .30 * ring(t, [(note, 1, .16), (note * 6.27, .35, .05)], 1.55) + .05 * norm(hiss(rng, t, 1.56, .012, .07, 3000, 11000))


def draw(note):
    rng = np.random.default_rng(23); t = np.arange(int(RATE * .42)) / RATE; e = np.clip(t / .24, 0, 1)
    return .55 * band(rng.standard_normal(len(t)), 500, 4200) * np.sin(pi * e) ** 2 + .5 * ring(t, [(2300, 1, .012), (3900, .6, .008)], .19) + .22 * ring(t, [(note, 1, .10), (note * 6.27, .3, .03)], .19)


def write(path, x, peak, width):
    """A close gun is almost mono. A few short reflections off the hands and wall give it width; the game adds the room."""
    x = band(np.asarray(x, float), 28, None); y = np.stack([x, x], 1)
    for delay, level, ch in ((.0031, .13, 0), (.0047, .11, 1), (.0113, .07, 0), (.0139, .07, 1)): k = int(delay * RATE); y[k:, ch] += width * level * band(x, None, 6500, 1)[:-k]
    y *= peak / np.abs(y).max(); f = int(.02 * RATE); y[-f:] *= np.linspace(1, 0, f)[:, None] ** 2; wavfile.write(path, RATE, np.round(y * 32767).astype('<i2')); return y


def report(y):
    x = y.mean(1); e = x ** 2; w = int(.05 * RATE); loud = max(np.convolve(e, np.ones(w) / w, 'valid')[::50]) if len(e) > w else e.mean(); s = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / RATE); c = np.cumsum(e) / e.sum()
    return dict(seconds=round(len(x) / RATE, 2), peak=round(float(np.abs(y).max()), 3), loud_db=round(float(10 * np.log10(loud)), 1), centre_hz=int((s * f).sum() / s.sum()), low=round(float(s[f < 200].sum() / s.sum()), 2), t90_ms=int(np.searchsorted(c, .9) * 1000 / RATE))


def main(out, sheet=False):
    os.makedirs(out, exist_ok=True); g = GUN; one = S.fire(g); home = S.recoil(g, one['impulse'], seconds=.8)[0]['home']; note = S.tine(*REED); made = {}
    jobs = [(f'LacquerShot{n + 1}', shot(g, one, home, note, n), 'Shot', 1.0) for n in range(6)] + [('LacquerDry', dry(note), 'Dry', .8), ('LacquerReload', reload(note), 'Reload', 1.2), ('LacquerDraw', draw(note), 'Draw', 1.0)]
    for name, x, kind, width in jobs: made[name] = write(os.path.join(out, name + '.wav'), x, PEAK[kind], width); print(name, json.dumps(report(made[name])))
    if sheet:
        from PIL import Image
        rows = []
        for name in ('LacquerShot1', 'LacquerDry', 'LacquerReload'):
            x = made[name].mean(1); n = 1024; hop = max(1, len(x) // 900); w = np.hanning(n); X = np.pad(x, (n // 2, n)); q = np.array([np.abs(np.fft.rfft(X[i:i + n] * w)) for i in range(0, len(x), hop)][:900]).T[::-1]; db = np.clip((20 * np.log10(q + 1e-6) + 60) / 90, 0, 1); rows.append(np.asarray(Image.fromarray((db * 255).astype('u1')).resize((900, 300))))
        Image.fromarray(np.vstack(rows)).save(os.path.join(out, 'spectra.png'))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--sheet', action='store_true'); a = p.parse_args(); main(a.out, a.sheet)

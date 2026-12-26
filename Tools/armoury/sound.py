"""Sounds of the Black Lacquer pistol and the Capstan, built from the same numbers that size and animate them.

    python Tools/armoury/sound.py [--item lacquer|capstan] --out OUT/audio [--sheet]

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
import steam as S, capstan_mech as M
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


def capstan_shot(n):
    """One of five barrels. The report, then the pawl drives eleven ring teeth past a pinion, the escapement stops them, the wheel runs down and a capsule drops into the neck."""
    g = M.GUN; one = S.fire(g); turn = M.index()['seconds']; rng = np.random.default_rng(300 + n); t = np.arange(int(RATE * .62)) / RATE; lead = .0006; go = M.INDEX - M.HIT; stop = go + turn; d = 1 + .010 * (n - 2)
    flow = blowdown(g, one); pulse = np.gradient(flow, 1 / (RATE * OVER)); pulse[0] = flow[0] * RATE * OVER / 4; pulse = norm(resample_poly(np.r_[np.zeros(OVER * 26), pulse], 1, OVER)); crack = np.zeros_like(t); k = min(len(t), len(pulse)); crack[:k] = pulse[:k]
    push = np.zeros_like(t); q = flow[::OVER] / flow.max(); push[26:26 + len(q)] = q; roar = band(rng.standard_normal(len(t)), 900, 15000) * np.sqrt(np.convolve(push, np.exp(-t[:6000] / .0075) / 60)[:len(t)])
    c = sqrt(S.G * S.R * (one['exit_temp'] * .8 + S.TC)); f0 = c / 4 / (g.barrel + .3 * g.bore); pipe = ring(t, [(f0 * (2 * i + 1) * (1 + .008 * rng.standard_normal()), .9 / (i + 1), .0065 / (i + 1) ** .5) for i in range(5)], lead)
    thump = np.sin(tau * (70 * t + 4.2 * (1 - np.exp(-t / .010)))) * np.exp(-t / .030) * (1 - np.exp(-t / .0008))
    teeth = np.zeros_like(t); e = (np.arange(11) + .5) / 11; when = np.where(e < .5, np.sqrt(e / 2), 1 - np.sqrt((1 - e) / 2))      # even push, even stop, as the clip turns
    for a in when: teeth += (.5 + .5 * np.sin(pi * a)) * ring(t, [(3400 * d * (1 + .02 * rng.standard_normal()), 1, .0035), (6100 * d, .6, .0025)], go + a * turn)
    halt = ring(t, [(980 * d, .7, .020), (2210 * d, 1, .016), (3870 * d, .6, .010), (6650 * d, .3, .006)], stop) + .3 * hiss(rng, t, stop, .0004, .003, 2500, 12000)
    wheel = band(rng.standard_normal(len(t)), 300, 1500) * np.clip(1 - t / M.SPIN, 0, 1) * (1 + .6 * np.sin(tau * (15 * t - 57 * t * t * .5)))
    drop = ring(t, [(4650 * (1 + .05 * rng.standard_normal()), 1, .016), (7900, .4, .009)], .14 - M.HIT + .004); feed = hiss(rng, t, .010, .008, one['ready'] * .6, 3200, 11000)
    return np.tanh(1.7 * (crack + .72 * norm(roar) + .38 * norm(pipe) + .36 * norm(thump) + .13 * norm(teeth) + .20 * norm(halt) + .035 * norm(wheel) + .035 * norm(drop) + .040 * norm(feed)))


def capstan_reload():
    """Follows the Reload clip: hopper unlocked .05 to .16 s, lever out .42, full hopper down 1.52, locked 1.84, lever wound home 1.86 to 2.12."""
    rng = np.random.default_rng(31); t = np.arange(int(RATE * 2.36)) / RATE; x = np.zeros_like(t)
    def tap(at, level, d=1.0): return level * (ring(t, [(1240 * d, .7, .022), (2380 * d, 1, .016), (4170 * d, .5, .009)], at) + .3 * hiss(rng, t, at, .0004, .004, 2000, 11000))
    def rattle(a, b, n, level): return sum(level * rng.uniform(.3, 1) * ring(t, [(f, 1, .014), (f * 1.7, .4, .008)], at) for f, at in zip(rng.uniform(3600, 5600, n), np.sort(rng.uniform(a, b, n))))
    def rub(a, b, level, lo=900, hi=5000): e = np.clip((t - a) / (b - a), 0, 1); return level * band(rng.standard_normal(len(t)), lo, hi) * np.sin(pi * e) ** 1.5
    bowl = lambda at, level: level * ring(t, [(1870, 1, .09), (3010, .6, .06), (4720, .3, .035)], at)
    x += rub(.05, .16, .22) + tap(.16, .75) + bowl(.165, .10) + .30 * norm(hiss(rng, t, .09, .03, .09, 2600, 10000)) + rub(.12, .42, .10, 400, 2200) + tap(.42, .35, .8)
    x += rattle(1.02, 1.50, 26, .07) + tap(1.52, .85, .9) + bowl(1.522, .14) + rattle(1.52, 1.66, 12, .09) + rub(1.70, 1.84, .22) + tap(1.84, .8, 1.1)
    for i in range(14): x += .26 * ring(t, [(2700 * (1 + .012 * i), 1, .006), (5200, .5, .004)], 1.87 + .25 * (i / 14) ** .9)      # the pawl over the clockwork's ratchet
    return x + tap(2.12, 1.0, .75) + .22 * norm(hiss(rng, t, 1.95, .06, .12, 2600, 10000))


def capstan_dry():
    rng = np.random.default_rng(37); t = np.arange(int(RATE * .32)) / RATE
    return .4 * ring(t, [(1900, .5, .004), (4100, .4, .003)], .004) + ring(t, [(1420, .8, .016), (2870, 1, .011), (5010, .5, .007)], .038) + .2 * hiss(rng, t, .038, .0004, .010, 2500, 9000) + .25 * ring(t, [(2300, 1, .010)], .11)


def capstan_draw():
    rng = np.random.default_rng(41); t = np.arange(int(RATE * .46)) / RATE; e = np.clip(t / .26, 0, 1)
    return .5 * band(rng.standard_normal(len(t)), 450, 3800) * np.sin(pi * e) ** 2 + sum(.16 * rng.uniform(.4, 1) * ring(t, [(f, 1, .013), (f * 1.7, .4, .007)], a) for f, a in zip(rng.uniform(3600, 5600, 12), rng.uniform(.05, .30, 12))) + .5 * ring(t, [(1350, 1, .018), (2700, .6, .012)], .20)


def write(path, x, peak, width):
    """A close gun is almost mono. A few short reflections off the hands and wall give it width; the game adds the room."""
    x = band(np.asarray(x, float), 28, None); y = np.stack([x, x], 1)
    for delay, level, ch in ((.0031, .13, 0), (.0047, .11, 1), (.0113, .07, 0), (.0139, .07, 1)): k = int(delay * RATE); y[k:, ch] += width * level * band(x, None, 6500, 1)[:-k]
    y *= peak / np.abs(y).max(); f = int(.02 * RATE); y[-f:] *= np.linspace(1, 0, f)[:, None] ** 2; wavfile.write(path, RATE, np.round(y * 32767).astype('<i2')); return y


def report(y):
    x = y.mean(1); e = x ** 2; w = int(.05 * RATE); loud = max(np.convolve(e, np.ones(w) / w, 'valid')[::50]) if len(e) > w else e.mean(); s = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / RATE); c = np.cumsum(e) / e.sum()
    return dict(seconds=round(len(x) / RATE, 2), peak=round(float(np.abs(y).max()), 3), loud_db=round(float(10 * np.log10(loud)), 1), centre_hz=int((s * f).sum() / s.sum()), low=round(float(s[f < 200].sum() / s.sum()), 2), t90_ms=int(np.searchsorted(c, .9) * 1000 / RATE))


def main(out, sheet=False, item='lacquer'):
    os.makedirs(out, exist_ok=True); g = GUN; one = S.fire(g); home = S.recoil(g, one['impulse'], seconds=.8)[0]['home']; note = S.tine(*REED); made = {}
    jobs = [(f'LacquerShot{n + 1}', shot(g, one, home, note, n), 'Shot', 1.0) for n in range(6)] + [('LacquerDry', dry(note), 'Dry', .8), ('LacquerReload', reload(note), 'Reload', 1.2), ('LacquerDraw', draw(note), 'Draw', 1.0)]
    if item == 'capstan': jobs = [(f'CapstanShot{n + 1}', capstan_shot(n), 'Shot', 1.0) for n in range(M.BARRELS)] + [('CapstanDry', capstan_dry(), 'Dry', .8), ('CapstanReload', capstan_reload(), 'Reload', 1.2), ('CapstanDraw', capstan_draw(), 'Draw', 1.0)]
    for name, x, kind, width in jobs: made[name] = write(os.path.join(out, name + '.wav'), x, PEAK[kind], width); print(name, json.dumps(report(made[name])))
    if sheet:
        from PIL import Image
        rows = []
        for name in [q for q in made if q.endswith(('Shot1', 'Dry', 'Reload'))]:
            x = made[name].mean(1); n = 1024; hop = max(1, len(x) // 900); w = np.hanning(n); X = np.pad(x, (n // 2, n)); q = np.array([np.abs(np.fft.rfft(X[i:i + n] * w)) for i in range(0, len(x), hop)][:900]).T[::-1]; db = np.clip((20 * np.log10(q + 1e-6) + 60) / 90, 0, 1); rows.append(np.asarray(Image.fromarray((db * 255).astype('u1')).resize((900, 300))))
        Image.fromarray(np.vstack(rows)).save(os.path.join(out, 'spectra.png'))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--sheet', action='store_true'); p.add_argument('--item', default='lacquer', choices=('lacquer', 'capstan')); a = p.parse_args(); main(a.out, a.sheet, a.item)

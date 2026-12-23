"""Turns physics.py into sound: the shot, the shot in the air, and the knocks of the parts. 48 kHz."""
import os, sys
from math import pi, sqrt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.signal import butter, sosfiltfilt, resample_poly
import physics as F, capstan_mech as M
R = 48000; OVER = 4; tau = 2 * pi
norm = lambda x: x / (np.abs(x).max() + 1e-12); db = lambda x: 10 ** (x / 20)


def band(x, lo, hi, order=2, fs=R):
    if lo: x = sosfiltfilt(butter(order, lo, 'high', fs=fs, output='sos'), x)
    return sosfiltfilt(butter(order, hi, fs=fs, output='sos'), x) if hi else x


def ring(t, modes, at=0):
    """Struck metal or glass: (Hz, level, seconds to fall to 1/e). Notes above hearing make no sound."""
    u = np.maximum(t - at, 0); return sum(a * np.sin(tau * f * u) * np.exp(-u / d) for f, a, d in modes if f < 20000) * (t >= at)


def click(t, at, width):
    """The air a small hard thing shoves as it is stopped: the change of a half-sine push that lasts width seconds."""
    w = max(width, 1.2 / R); u = (t - at) / w; return np.where((u >= 0) & (u <= 1), np.cos(pi * np.clip(u, 0, 1)), 0)


def moving(rng, n, centre, level, wide=1., fs=R):
    """Noise whose hump follows centre (Hz) and level through time. wide: octaves to half power."""
    white = rng.standard_normal(n); out = np.zeros(n); edges = 400 * 2 ** (np.arange(12) / 2)
    for a, b in zip(edges, edges[1:]):
        if a > 20000: break
        r = sqrt(a * b) / np.maximum(centre, 50); out += band(white, a, b, 2, fs) * level / np.sqrt(1 + (np.log2(r) / wide) ** 4)
    return out


def squeeze(x, power=.5, fs=R):
    """Fit a sound with a huge range into a small one, as the ear does: its level follows a power of the true level, over about a
    millisecond. What was 25 dB down ends up 12 dB down, and the order never changes."""
    n = int(.0008 * fs) | 1; e = np.sqrt(np.convolve(np.abs(x) ** 2, np.hanning(n) / np.hanning(n).sum(), 'same')) + 1e-9; return x * (e / e.max()) ** (power - 1)


def report(name, seconds, seed, tone=-15.):
    """One shot at the shooter's ear, in Pa before the ear's own limits: the uncorking, the jet's roar and shock tone, then the
    empty barrel. Every level is worked out except the shock tone's: how loud it gets in a jet this brief is not known. """
    rng = np.random.default_rng(seed); b = F.barrel(name); j = F.jet(b); fs = R * OVER; n = int(seconds * fs); t = np.arange(n) / fs; at = lambda v: np.interp(t, b['t'], v, right=0); far = 4 * pi * F.EAR
    # steam pushed into the air each second, once it has swelled to the air's pressure. A blast this small is
    # stretched by its own strength to about .13 ms by the time it reaches the ear.
    hot = np.maximum(b['T'] * (F.PA / b['p']) ** .23, 373.); push = b['flow'] * np.where(b['Y'] > .5, F.S.R * hot, F.RAIR * F.T0) / F.PA; w = np.hanning(int(1.3e-4 * fs) + 3); q = np.convolve(np.r_[np.zeros(len(w)), at(push)], w / w.sum())[len(w):len(w) + n]
    cork = F.RHO0 / far * np.gradient(q, 1 / fs); jet = moving(rng, n, at(j['roar']), 1., 1.1, fs); jet *= np.sqrt(at(j['watts']) / (4 * pi * F.EAR ** 2) * F.RHO0 * F.C0) / jet[:int(.002 * fs)].std()
    over = b['t'][np.nonzero(b['u'] < 0)[0][0]]; empty = np.gradient(at(np.where(b['t'] > over, b['u'], 0)), 1 / fs)      # from the moment the air turns back into the barrel
    s = at(j['screech']); s = np.sin(tau * np.cumsum(s) / fs) * (s > 0) * np.sqrt(at(j['watts']) / j['watts'][0])
    snap = cork + jet; k = np.abs(snap).max(); x = snap + s * k * db(tone) + F.RHO0 / far * b['area'] * empty
    x = squeeze(x, fs=fs) * np.clip((.044 - t) / .012, 0, 1); hit = int(.0076 * fs); floor = np.zeros(n); floor[hit:] = band(x, None, 5000, 1, fs)[:-hit] * .20; x = x + floor        # and once more off the paving, 7.6 ms later
    return resample_poly(x, 1, OVER), dict(cork=float(np.abs(cork).max()), jet=float(jet[:int(.0005 * fs)].std()), hollow=float(F.RHO0 / far * b['area'] * np.abs(empty).max()))


def shove(name, seconds):
    """The push of the shot on the hand, which reaches the ear through the arm: the steam's force along the barrel, then the end of it."""
    b = F.barrel(name); q = b['trace']; t = np.arange(int(seconds * R)) / R; f = np.interp(t, np.r_[q[:, 0], q[-1, 0] + b['t']], np.r_[(q[:, 3] - F.PA) * b['area'], np.maximum(b['p'] - F.PA, 0) * b['area'] + b['flow'] * b['u']], right=0)
    pad = np.zeros(4800); return norm(band(np.r_[pad, f, pad], 90, 420, 1)[4800:-4800])


def street(seconds, rng):
    """Echo from a street ten metres wide between tall stone houses: mirror images of the walls, then the scattered rest. Stereo."""
    n = int(seconds * R); y = np.zeros((n, 2)); t = np.arange(n) / R
    for i in range(1, 9):
        for side, d in ((-1, 2 * (4 if i % 2 else 6) + 10 * (i - 1)), (1, 2 * (6 if i % 2 else 4) + 10 * (i - 1))):
            for along in (0, 9, 21):
                r = sqrt(d * d + along * along); k = int(r / F.C0 * R); w = np.hanning(9 + 6 * i); g = w * rng.standard_normal(len(w))
                if k + len(g) < n: y[k:k + len(g)] += (.72 ** i / r * g)[:, None] * [1 - .55 * side, 1 + .55 * side]
    late = np.stack([band(rng.standard_normal(n), 180, 3800, 1) for _ in (0, 1)], 1) * (np.exp(-t / .19) * np.clip((t - .03) / .06, 0, 1))[:, None]
    return y / np.abs(y).max() + .16 * late


def flight(name, seconds, seed):
    """The shot going away, as the shooter hears it: a breathy whirr at the shedding note, a third lower because it is leaving.
    The level is steady, since the engine fades it with distance. The engine must not lower the pitch again."""
    g = F.GUNS[name]; rng = np.random.default_rng(seed); f = F.flight(g.shot, g.bore, F.barrel(name)['shot']['speed'], seconds + .01); n = int(seconds * R); t = np.arange(n) / R; note = np.interp(t, f['t'], f['heard']); v = np.interp(t, f['t'], f['v']) / f['v'][0]
    slow = lambda hz: (lambda q: q / q.std())(band(rng.standard_normal(n), None, hz)); hum = lambda c, w: (lambda q: q / q.std())(moving(rng, n, c, 1., w))
    x = np.sin(tau * np.cumsum(note * (1 + .035 * slow(90))) / R) * np.clip(1 + .45 * slow(60), 0, None)                  # shedding is never quite steady
    x = x + .55 * hum(note, .4) + .30 * hum(note * 4.5, 1.2)                                                                # the hump round it, and the fine hiss of the wake
    if name == 'Capstan': x *= 1 + .55 * np.sin(tau * np.cumsum(38 * v) / R + rng.uniform(0, 6))                         # a seamed shell with loose brine in it wobbles as it turns. 38 turns a second is a guess
    return norm(x * v ** 3 * np.clip(t / .004, 0, 1))


P = F.parts()


def part(kind, t, rng):
    """The knock of a named part, struck at 0."""
    d = 1 + .006 * rng.standard_normal(); j = lambda: rng.uniform(.75, 1.25)
    if kind == 'barrel': a, b, c = P['barrel']; return ring(t, [(a * d, j(), .030), (b * d, .8 * j(), .018), (c * d, .45 * j(), .010), (115, .5, .016)]) + .5 * click(t, 0, 9e-5)
    if kind == 'spring': return ring(t, [(P['spring'] * m * d, j() / m, .05 / m ** .5) for m in (1, 2, 3, 4)]) * (1 - np.exp(-t / .003))
    if kind == 'rail': a, b, c = P['rail']; return ring(t, [(a * d, j(), .022), (b * d, .7 * j(), .012), (c * d, .3 * j(), .008)]) + .6 * click(t, 0, 6e-5)
    if kind == 'lock': return ring(t, [(P['shaft'] * d, 1.1, .022), (P['shaft'] * 2.76 * d, .8 * j(), .016), (1830 * d, .7 * j(), .014), (3120 * d, .8 * j(), .012), (P['gear'] * d, .55 * j(), .016), (P['tubes'] * d, .5 * j(), .020)]) + .9 * click(t, 0, 7e-5)
    if kind == 'tooth': return ring(t, [(P['gear'] * d, .6 * j(), .0020), (3900 * d, 1, .0016), (2100 * d, .6 * j(), .0018)]) + .7 * click(t, 0, 5e-5)
    if kind == 'hopper': a = P['hopper'] * d; return ring(t, [(a, 1, .030), (a * 2.83, .5 * j(), .016), (a * 5.42, .25 * j(), .009)])
    if kind == 'capsule': a = P['hopper'] * d; return ring(t, [(a, .55 * j(), .011), (2.83 * a, .5 * j(), .007), (5.42 * a, .3, .005)]) + .9 * click(t, 0, F.touch(.0026, .00525, .4, E2=6.4e10))
    if kind == 'seat': return ring(t, [(P['feed'] * .55 * d, .5, .006), (1450 * d, .5, .007)]) + .9 * click(t, 0, F.touch(.0026, .00525, .78))
    if kind == 'vials': return sum(rng.uniform(.4, 1) * click(t, a, 5e-5) for a in np.sort(rng.uniform(0, .05, 7))) + .35 * part('rail', t, rng)
    if kind == 'wheel': u = np.clip(1 - t / M.SPIN, 0, 1); return norm(band(rng.standard_normal(len(t)), 300, 2600)) * u * (1 + .6 * np.sin(tau * 2 * 8 * (t - t * t / 2 / M.SPIN))) + .10 * np.sin(tau * P['wheel'] * t) * u ** 2
    raise KeyError(kind)

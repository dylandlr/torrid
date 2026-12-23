"""A whole shot built the way game weapons are: crack, body, weight, gas, machine and street, each from its own recording.

The guns' physics sets the times and the pitches (the empty barrel's note, when the slide or the barrel train stops,
the reeds). The recordings give the grain, which calculated sound did not have.
"""
import os, sys
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build as B
R = B.R; db = B.db
NOTE = dict(Lacquer=420., Capstan=710.)
# layer: takes, where to cut (s), length (s), start (ms), level (dB), low cut, high cut, pitch, decay (s) or None, stereo width, role
SHOT = {
 'Lacquer': [
  ('pistol_report_b', None, .10, 0, 0, 900, None, 1.0, .03, 0, 'crack'),
  ('aircannon_a', None, .55, 0, 0, 45, 5000, 1.12, .16, 0, 'body'),
  ('pistol_report_c', None, .50, 1, -3, 110, 9000, .84, .16, .3, 'body'),
  ('zap_a', None, .80, 1, -2, 150, 13000, 1.0, .22, .35, 'energy'),
  ('zap_b', None, .90, 6, -6, 150, 13000, .9, .28, .6, 'energy'),
  ('steam_blast_a', None, .90, 8, -9, 700, 14000, .84, .24, .8, 'gas'),
  ('slide_home', .29, .22, 92, -10, 300, None, .92, None, .1, 'machine')],
 'Capstan': [
  ('capstan_report_a', None, .10, 0, 0, 900, None, .94, .03, 0, 'crack'),
  ('aircannon_a', None, .45, 0, -1, 45, 5000, 1.34, .11, 0, 'body'),
  ('steam_cannon_a', None, .50, 0, 0, 60, 9000, 1.15, .13, .3, 'body'),
  ('capstan_reports', .44, .50, 1, -4, 70, 9000, 1.12, .12, .3, 'body'),
  ('steam_blast_a', None, .60, 6, -7, 700, 14000, 1.05, .12, .8, 'gas'),
  ('clunk_a', None, .40, 36, -4, 120, None, 1.0, .16, .15, 'machine')]}

MIX = {      # two characters for each gun; balance from a search scored by CLAP, then punch and grit set by hand
 'Lacquer_steam': {'trim': {'crack': -1.3, 'body': -2.0, 'weight': 0.5, 'gas': 3.2, 'machine': 1.6, 'energy': -9.0, 'barrel': 1.6}, 'tail': -14.2, 'punch': 1.3, 'grit': 1.3},
 'Lacquer_energy': {'trim': {'crack': 1.4, 'body': -2.0, 'weight': 1.3, 'gas': -1.0, 'machine': -0.4, 'energy': 3.3, 'barrel': 1.7}, 'tail': -15, 'punch': 1.3, 'grit': 1.3},
 'Capstan_steam': {'trim': {'crack': 0.4, 'body': -1.4, 'weight': 0.0, 'gas': 3.2, 'machine': -0.5, 'energy': -8.0, 'barrel': -1.7}, 'tail': -12, 'punch': 1.3, 'grit': 1.3},
 'Capstan_heavy': {'trim': {'crack': -0.3, 'body': -2.0, 'weight': 0.0, 'gas': 0.2, 'machine': 4.3, 'energy': -5.1, 'barrel': -1.2}, 'tail': -12, 'punch': 1.3, 'grit': 1.3}}


def clip(x, k): return np.tanh(k * x) / np.tanh(k)


def weight(f0, f1, seconds):
    """The shove on the hand: a falling low note, clipped so that its overtones reach small speakers."""
    t = np.arange(int(seconds * R)) / R; f = f1 + (f0 - f1) * np.exp(-t / .028); return clip(np.sin(2 * np.pi * np.cumsum(f) / R) * np.exp(-t / .075) * (1 - np.exp(-t / .0008)), 2.2)


def fade(x): n = len(x) // 2; x[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2; return x


def widen(x, w, rng):
    """Mono to stereo by a short scattered copy in the side, silent when folded back."""
    if w <= 0: return np.repeat(x[:, None], 2, 1)
    h = rng.standard_normal(500) * np.exp(-np.arange(500) / 120); h /= np.sqrt((h ** 2).sum()); s = np.convolve(x, h)[:len(x)] * w * .7; return np.stack([x + s, x - s], 1)


def level(x):
    n = int(.03 * R); return np.sqrt(np.convolve((x ** 2).mean(1), np.ones(n) / n, 'same').max())


def shot(gun, raw, k=0, trim=None, tail=-15., punch=1., grit=1.3):
    """One shot, stereo, -1 dB true peak. `trim` moves whole roles up or down in dB."""
    rng = np.random.default_rng(k + 7); out = np.zeros((int(2.6 * R), 2)); trim = trim or {}
    def add(x, ms, lev, role):
        i = int(ms * R / 1000); x = x * db(lev + trim.get(role, 0)); out[i:i + len(x)] += x
    for src, at, sec, ms, lev, lo, hi, p, fall, w, role in SHOT[gun]:
        names = [n for n in src.split('|') if n in raw]
        if not names: continue
        x = raw[names[k % len(names)]].mean(1, keepdims=True)
        if at is None: at = max(0, B.onset(x) / R - .005)
        x = B.cut(x, at, sec * p, 0); x = B.pitch(x, p * (1 + .012 * rng.standard_normal() * bool(k))); x = B.filt(np.pad(x, ((0, 480), (0, 0))), lo, hi)[:, 0]
        if fall: x = x * np.exp(-np.maximum(np.arange(len(x)) / R - .012, 0) / fall)
        x = widen(x, w, rng); add(x / level(x) * .25, ms, lev, role)
    w = np.repeat(fade(weight(*((150, 52) if gun == 'Lacquer' else (175, 62)), .4))[:, None], 2, 1); add(w / level(w) * .25, 1, 1, 'weight')
    t = np.arange(int(.12 * R)) / R; f = NOTE[gun]; x = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / (.03 / m)) for m, a in ((1, 1), (3, .4), (5, .2))); x = np.repeat((x * (1 - np.exp(-t / .002)))[:, None], 2, 1); add(x / level(x) * .25, 3, -11, 'barrel')
    dry = out.copy()
    s = raw['street_tail']; s = B.filt(s[:int(2.4 * R)].copy(), 120, 7000); a = int(.05 * R); s[:a] *= (np.linspace(0, 1, a) ** 2)[:, None]; e = np.exp(-np.arange(len(s)) / R / .55)[:, None]; add(s * e / level(s) * .25, 24, tail, 'street')
    out *= (1 + punch * np.exp(-np.arange(len(out)) / R / .010))[:, None]      # the first hundredth of a second stands out
    out = clip(out / level(dry) * .3, grit); out = B.filt(out, 35, None)
    n = int(2.0 * R); out = out[:n]; out[-R // 4:] *= np.cos(np.linspace(0, np.pi / 2, R // 4))[:, None] ** 2
    return out * db(-1) / B.true_peak(out)


def takes(folder):
    return {f[:-4]: B.read(os.path.join(folder, f), 2) for f in os.listdir(folder) if f.endswith('.mp3')}


if __name__ == '__main__':      # shots.py RAW OUT: two versions of each gun's shot
    raw = takes(sys.argv[1]); os.makedirs(sys.argv[2], exist_ok=True)
    for n, m in MIX.items(): B.save(f'{sys.argv[2]}/{n}.wav', shot(n.split('_')[0], raw, 0, **m), 24)

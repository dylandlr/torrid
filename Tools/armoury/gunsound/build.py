"""Granular sounds for the two steam guns: one file per thing that moves, worked out in physics.py, with ElevenLabs takes for texture.

    python Tools/armoury/gunsound/build.py bank  --raw RAW --out OUT      # masters (48 kHz 24 bit) and game files (16 bit)
    python Tools/armoury/gunsound/build.py table --events GunEvents.json  # writes Source/Torrid/SteamSoundTable.inl
    python Tools/armoury/gunsound/build.py noises --out OUT --gun Capstan --film MIXED.mp4 --to OUT.mp4   # each noise alone, then the film
    python Tools/armoury/gunsound/build.py mix   --out OUT --events GunEvents.json --gun Capstan --film IN.mp4 --to OUT.mp4

RAW holds the takes listed in takes.json, which has every prompt and setting, so the set can be generated again. The takes
arrive as 128 kbit MP3 and stop near 16 kHz. Shots, flights and the notes of the parts come from synth.py, which has no takes in it. Point sounds are mono, because Unreal places them on a bone. Only the street echo is stereo. Audio stays out of git.
"""
import argparse, json, os, subprocess, sys, zlib
from math import pi
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
from scipy.signal import butter, sosfiltfilt, resample_poly, fftconvolve
import sound as P, steam as S, capstan_mech as M, synth as Y
R = P.RATE = 48000; tau = 2 * pi

# ---- what each sound is made of -------------------------------------------------------------------------------------
# cue: (anchor, group, true-peak dB, takes, layers). anchor 'from' starts the file when the event starts, 'to' when it ends,
# for movements that finish in a knock. Groups: shot (never cut), mech (a new shot cuts it), work (cancelled with a reload), tail.
# layer: (source, cuts, seconds, level dB, low cut, high cut, rise). cuts are start times in the take; one is used per variation.
SLIDE = [('@barrel', None, .16, 0, None, None, 0), ('slide_home|slide_clacks', [.29, 1.13], .10, -9, 900, None, 0)]
CLANK = [('@lock', None, .16, 0, None, None, 0), ('barrels_index', [1.13, 2.25, .905, 1.96], .10, -5, 180, None, 0), ('hopper_set', [.947], .10, -13, 200, None, 0)]
TICK = [.848, 1.161, 2.189, 2.932]; WIND = [.355, .42, .49, .695, .76, .835, 1.00, 1.055, 1.125, 1.305, 1.365, 1.445, 1.585, 1.645, 1.715, 1.86, 1.925, 2.01]; DOUBLE = [3.38, 3.475, 3.57, 2.189]
CUES = {
 'LacquerFire': {
  'muzzle_blast':   ('from', 'shot', -1.0, 6, [('@report Lacquer', None, .12, 0, None, None, 0), ('@shove Lacquer', None, .04, -5, None, None, 0), ('steam_snaps', [.19, .24, .29, .34, .39, .44], .045, -17, 1500, None, .001)]),
  'muzzle_tail':    ('from', 'tail', -13.0, 3, [('@street Lacquer', None, 1.5, 0, 60, None, .002)]),
  'ampoule_spends': ('from', 'mech', -14.5, 4, [('@vials', None, .10, 0, 3000, None, 0), ('medium', [.45, .8, 1.35, 1.9], .20, -6, 1500, None, .02)]),
  'pulse':          ('from', 'mech', -24.0, 3, [('energy', [.50, .87, 1.42], .30, 0, 120, 6000, .012)]),
  'reeds_ring':     ('from', 'tail', -17.0, 3, [('@reeds', None, .75, 0, None, None, 0), ('energy', [.60, .95, 1.5], .55, -12, 200, 3000, .02)]),
  'slide_back':     ('from', 'mech', -15.0, 4, [('rail', [1.08, 1.26, 1.4, 1.6], .035, 0, 400, None, .001), ('@spring', None, .12, -5, None, None, 0)]),
  'slide_home':     ('from', 'mech', -11.0, 4, SLIDE),
  'drum_refills':   ('from', 'mech', -21.0, 3, [('steam_snaps', [1.1, 1.6, 2.1], .09, 0, 4000, None, .012)]),
  'striker_cocks':  ('to', 'mech', -19.0, 4, [('ticks', DOUBLE, .06, 0, 500, None, 0)]),
  'trigger_resets': ('to', 'mech', -24.0, 4, [('ticks', TICK, .03, 0, 700, None, 0)]),
 },
 'LacquerDry': {
  'trigger_pulled': ('from', 'mech', -23.0, 2, [('ticks', [2.037, .984], .03, 0, 400, None, 0), ('gloves', [1.18, 2.02], .12, -8, 300, None, .02)]),
  'striker_falls':  ('from', 'mech', -12.0, 3, [('ticks', [2.189, 3.57, 1.161], .05, 0, 250, None, 0), ('latch_sheet', [2.508, 1.971, 1.193], .12, -5, 200, None, 0)]),
  'striker_cocks':  ('to', 'mech', -18.0, 3, [('ticks', DOUBLE, .06, 0, 500, None, 0)]),
 },
 'LacquerReload': {
  'hand_sets_off':   ('from', 'work', -20.0, 2, [('gloves', [.85, 1.87], .45, 0, 120, None, .06)]),
  'latch_opens':     ('from', 'work', -11.0, 3, [('latch_sheet', [1.193, 2.508, 1.971], .14, 0, 200, None, 0)]),
  'hand_takes_rail': ('from', 'work', -19.0, 2, [('gloves', [2.64, 1.18], .20, 0, 200, None, .01), ('ticks', [.984, 2.037], .03, -4, 600, None, 0)]),
  'rail_draws_clear':('from', 'work', -14.0, 2, [('rail', [.60, .75], .30, 0, 300, None, .04), ('@vials', None, .30, -4, 2000, None, 0), ('@rail', None, .12, -8, None, None, 0)]),
  'old_rail_away':   ('from', 'work', -20.0, 2, [('gloves', [1.87, .85], .50, 0, 120, None, .10), ('@vials', None, .40, -6, 2000, None, 0)]),
  'new_rail_up':     ('from', 'work', -15.0, 2, [('@vials', None, .40, 0, 2000, None, 0), ('vials', [1.39, .47], .60, -5, 3500, None, .01), ('medium', [1.9, .6], .45, -12, 250, None, .08)]),
  'rail_slides_in':  ('from', 'work', -14.0, 2, [('rail', [1.40, 1.30], .34, 0, 300, None, .08)]),
  'latch_shuts':     ('to', 'work', -8.0, 3, [('latch_shut', [1.436], .16, 0, 120, None, 0), ('@rail', None, .12, -4, None, None, 0), ('latch_sheet', [1.193, 2.508, 1.971], .12, -10, 400, None, 0), ('@vials', None, .10, -14, 2500, None, 0)]),
  'reeds_wake':      ('from', 'work', -17.0, 2, [('@reeds', None, .8, 0, None, None, 0), ('energy', [.25, .87], .60, -9, 150, 4000, .10)]),
  'seams_light':     ('from', 'work', -21.0, 2, [('energy', [1.42, .87], .55, 0, 900, None, .15)]),
  'hand_lets_go':    ('from', 'work', -23.0, 2, [('gloves', [2.64, 2.25], .35, 0, 150, None, .05)]),
  'gun_returns':     ('from', 'work', -22.0, 2, [('gloves', [2.02, 1.18], .32, 0, 100, None, .08)]),
 },
 'LacquerEquip': {
  'gun_rises':     ('from', 'work', -16.0, 2, [('gloves', [1.87, .85], .42, 0, 100, None, .05)]),
  'striker_cocks': ('to', 'work', -14.0, 2, [('ticks', DOUBLE[:2], .06, 0, 400, None, 0), ('latch_sheet', [2.508, 1.971], .10, -6, 300, None, 0)]),
  'reeds_wake':    ('from', 'work', -17.0, 2, [('@reeds', None, .8, 0, None, None, 0), ('energy', [.25, .87], .60, -8, 150, 4000, .12)]),
  'seams_light':   ('from', 'work', -21.0, 2, [('energy', [1.42, .87], .55, 0, 900, None, .15)]),
 },
 'LacquerHolster': {'gun_drops': ('from', 'work', -19.0, 2, [('gloves', [.85, 2.64], .30, 0, 100, None, .03)])},
 'CapstanFire': {
  'muzzle_blast':   ('from', 'shot', -1.0, 5, [('@report Capstan', None, .08, 0, None, None, 0), ('@shove Capstan', None, .03, -7, None, None, 0), ('steam_snaps', [.21, .26, .31, .36, .41], .030, -17, 2000, None, .001)]),
  'muzzle_tail':    ('from', 'tail', -16.0, 3, [('@street Capstan', None, 1.2, 0, 90, None, .002)]),
  'ram_back':       ('from', 'mech', -10.0, 4, [('hopper_set', [.947], .05, 0, 250, None, 0), ('rail', [1.08, 1.26, 1.4, 1.6], .04, -4, 500, None, 0)]),
  'ram_home':       ('to', 'mech', -18.0, 4, [('latch_sheet', [1.971, 2.508, 1.193], .06, 0, 300, None, 0)]),
  'medium_surges':  ('from', 'mech', -19.0, 5, [('medium', [.40, .72, 1.30, 1.84, 2.05], .24, 0, 160, 7000, .008)]),
  'barrels_turn':   ('from', 'mech', -10.0, 5, [('@teeth', None, .06, 0, None, None, 0)]),
  'barrels_lock':   ('from', 'mech', -7.0, 5, CLANK),
  'wheel_spins':    ('from', 'mech', -14.0, 3, [('@wheel', None, .14, 0, None, None, 0), ('rail', [.6, .8, 1.0], .13, -10, 300, 4000, .01)]),
  'capsule_drops':  ('from', 'mech', -14.0, 5, [('@settle', None, .09, 0, None, None, 0)]),
  'capsule_seats':  ('from', 'mech', -17.0, 5, [('@seat', None, .05, 0, None, None, 0)]),
  'pawl_resets':    ('to', 'mech', -16.0, 4, [('ticks', TICK, .03, 0, 600, None, 0)]),
  'boiler_refills': ('from', 'mech', -21.0, 3, [('steam_snaps', [1.3, 1.8, 2.3], .08, 0, 3500, None, .008)]),
  'trigger_resets': ('to', 'mech', -17.0, 4, [('ticks', TICK[::-1], .03, 0, 700, None, 0)]),
 },
 'CapstanDry': {
  'trigger_pulled': ('from', 'mech', -23.0, 2, [('ticks', [2.037, .984], .03, 0, 400, None, 0)]),
  'ram_knocks':     ('from', 'mech', -10.0, 3, [('hopper_set', [.947], .14, 0, 90, 5000, 0), ('relief', [.027, .5, .9], .16, -14, 1500, None, .004)]),
  'ram_home':       ('to', 'mech', -17.0, 3, [('latch_sheet', [1.971, 2.508, 1.193], .06, 0, 300, None, 0)]),
  'trigger_resets': ('to', 'mech', -22.0, 3, [('ticks', TICK, .03, 0, 700, None, 0)]),
 },
 'CapstanReload': {
  'hand_sets_off':     ('from', 'work', -20.0, 2, [('gloves', [1.87, .85], .32, 0, 120, None, .05)]),
  'hand_takes_hopper': ('from', 'work', -18.0, 2, [('gloves', [2.64, 1.18], .22, 0, 200, None, .008), ('@hopper', None, .10, -6, None, None, 0)]),
  'hopper_unlocks':    ('to', 'work', -10.0, 2, [('latch_sheet', [1.193, 2.508], .14, 0, 150, None, 0), ('hopper_set', [1.13], .12, -3, 120, None, 0)]),
  'relief_opens':      ('from', 'work', -11.0, 2, [('relief', [.027, .06], .60, 0, 500, None, .015), ('steam_snaps', [.18, .22], .60, -3, 700, None, .02)]),
  'lever_out':         ('from', 'work', -17.0, 2, [('rail', [.70, .90], .30, 0, 250, None, .05)]),
  'lever_stops':       ('to', 'work', -13.0, 2, [('latch_sheet', [2.508, 1.971], .12, 0, 180, None, 0)]),
  'hopper_lifts':      ('from', 'work', -13.0, 2, [('@rattle', None, .50, 0, None, None, 0), ('steel_jar', [1.27, 1.09], .58, -4, 300, None, .06), ('gloves', [1.87, .85], .55, -7, 120, None, .08)]),
  'new_hopper_up':     ('from', 'work', -12.0, 2, [('@rattle', None, .42, 0, None, None, 0), ('steel_jar', [1.09, 1.64], .46, -3, 250, None, .03)]),
  'hopper_sets_down':  ('to', 'work', -9.0, 2, [('hopper_set', [.947], .32, 0, 60, None, 0), ('@hopper', None, .16, -4, None, None, 0), ('@settle', None, .20, -8, None, None, 0)]),
  'hopper_locks':      ('to', 'work', -6.5, 2, [('latch_shut', [1.436], .16, 0, 100, None, 0), ('barrels_index', [2.25, 1.13], .10, -8, 300, None, 0)]),
  'hopper_twists':     ('from', 'work', -18.0, 2, [('rail', [1.30, .60], .13, 0, 300, None, .02)]),
  'relief_shuts':      ('from', 'work', -20.0, 2, [('relief', [2.05, 1.9], .40, 0, 900, None, .02)]),
  'medium_fills':      ('from', 'work', -15.0, 2, [('medium', [1.80, .30], .60, 0, 120, 7000, .06)]),
  'lever_winds':       ('from', 'work', -11.0, 2, [('@winding', None, .30, 0, None, None, 0)]),
  'lever_home':        ('to', 'work', -7.0, 2, [('barrels_index', [2.25, 1.13], .10, 0, 150, None, 0), ('slide_home', [.29], .15, -8, 90, 3000, 0)]),
  'hand_lets_go':      ('from', 'work', -23.0, 2, [('gloves', [2.25, 2.64], .30, 0, 150, None, .05)]),
  'pressure_up':       ('from', 'work', -20.0, 2, [('relief', [1.2, .8], .40, 0, 2500, None, .22)]),
  'gun_returns':       ('from', 'work', -21.0, 2, [('gloves', [2.02, 1.18], .35, 0, 100, None, .08), ('@settle', None, .16, -8, None, None, 0)]),
 },
 'CapstanEquip': {
  'gun_rises':        ('from', 'work', -15.0, 2, [('gloves', [.85, 1.87], .50, 0, 80, None, .06), ('@rattle', None, .30, -2, None, None, 0)]),
  'barrels_spin_up':  ('from', 'work', -13.0, 2, [('@spinup', None, .39, 0, None, None, 0)]),
  'barrels_lock':     ('from', 'work', -7.0, 2, CLANK),
 },
 'CapstanHolster': {'gun_drops': ('from', 'work', -18.0, 2, [('gloves', [2.64, .85], .32, 0, 90, None, .03), ('@settle', None, .16, -6, None, None, 0)])},
 # The shot after it leaves: carried by the shot in flight and put where it lands. Not on a clip, so not in the table.
 'LacquerShot': {
  'flight': ('from', 'air', -3.0, 4, [('@flight Lacquer', None, .90, 0, 300, None, .003)]),
  'wall':   ('from', 'hit', -1.5, 4, [('@stone', None, .08, -2, None, None, 0), ('ball_stone', [.395], .10, 0, 60, None, 0), ('ball_stone', [.50, .94, 1.28, 1.55], .80, -9, 200, None, .025), ('@bounces', None, 1.9, -17, None, None, 0)]),
  'cicada': ('from', 'hit', -1.5, 4, [('cicada_hit', [.125], .15, 0, 90, None, 0), ('cicada_hit', [.30, .55, .85, 1.18], .90, -12, 300, None, .03), ('@stone', None, .03, -8, 900, None, 0)]),
 },
 'CapstanShot': {
  'flight': ('from', 'air', -3.0, 4, [('@flight Capstan', None, .90, 0, 300, None, .003)]),
  'wall':   ('from', 'hit', -1.5, 4, [('capsule_splat', [.165, 2.845, 1.555, .41], .34, 0, 50, None, 0), ('@shell', None, .05, -5, None, None, 0), ('@drops', None, .9, -15, None, None, 0), ('@halves', None, 1.2, -20, None, None, 0)]),
  'cicada': ('from', 'hit', -1.5, 4, [('cicada_hit', [.125], .15, 0, 90, None, 0), ('cicada_hit', [.42, .70, 1.05, 1.40], .80, -13, 300, None, .03), ('capsule_splat', [2.845, .165, .41, 1.555], .34, -4, 50, None, 0), ('@drops', None, .8, -14, None, None, 0)]),
 },
}
# Sounds that share an event with another one: the blast's echo, and the knock that ends a movement already sounding.
SPLIT = {'muzzle_tail': 'muzzle_blast', 'lever_stops': 'lever_out', 'lever_home': 'lever_winds', 'hopper_twists': 'hopper_locks'}
SILENT = {('LacquerFire', 'striker_falls'): 'under the blast', ('CapstanFire', 'striker_falls'): 'under the blast', ('LacquerEquip', 'ready'): 'a state', ('CapstanEquip', 'ready'): 'a state'}
MOVED = {'hand_L': 'clip'}      # the hands belong to the player's mesh; the left one is on the clip or the hopper when it makes a noise
db = lambda x: 10 ** (x / 20)


def read(path, ch=1):
    q = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', str(ch), '-f', 'f32le', '-ar', str(R), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(q, '<f4').astype(float).reshape(-1, ch).copy()


def filt(x, lo, hi):
    if lo: x = sosfiltfilt(butter(2, lo, 'high', fs=R, output='sos'), x, axis=0)
    return sosfiltfilt(butter(2, hi, fs=R, output='sos'), x, axis=0) if hi else x


def onset(x):
    """First sample of the knock: where the level first comes within 26 dB of the loudest 2 ms."""
    e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(96) / 96, 'same')); return max(0, int(np.argmax(e > e.max() * .05)) - 24)


def shape(x, seconds, rise):
    n = int(seconds * R); x = x[:n]; n = len(x); a = max(int(rise * R), 12); b = max(int(min(.45 * n, .35 * R)), 48)
    x[:a] *= np.sin(np.linspace(0, pi / 2, a))[:, None] ** 2; x[-b:] *= np.cos(np.linspace(0, pi / 2, b))[:, None] ** 2; return x


def cut(raw, at, seconds, rise):
    a = int(at * R)
    if rise: return shape(raw[a:a + int(seconds * R)].copy(), seconds, rise)
    w = raw[a:a + int((seconds + .06) * R)]; return shape(w[onset(w[:int(.09 * R)]):].copy(), seconds, 0)


def pitch(x, k):
    """Play k times as fast, by sample rate."""
    n = int(round(1000 / k)); return resample_poly(x, n, 1000, axis=0)


def made(name, seconds, k, raw):
    """Layers that are calculated rather than recorded, or laid out on the solver's timing from recorded clicks."""
    t = np.arange(int(R * seconds)) / R; rng = np.random.default_rng(zlib.crc32(f'{name}{k}'.encode())); click = lambda i: cut(raw['winding'], WIND[(5 * i) % len(WIND)] - .02, .035, 0)[:, 0]
    def lay(when, level, src=click, speed=.05):
        x = np.zeros(len(t) + R)
        for i, (a, g) in enumerate(zip(when, level)): c = pitch(P.norm(src(i + k))[:, None], 1 + speed * rng.standard_normal())[:, 0]; j = int(a * R); x[j:j + len(c)] += g * c
        return x[:len(t)]
    name, gun = (name + ' ').split(' ')[:2]; knock = lambda kind, scale=.05: lambda i: Y.part(kind, np.arange(int(.06 * R)) / R, rng)
    if name == '@report': x = Y.report(gun, seconds, 100 + k)[0]
    elif name == '@shove': x = Y.shove(gun, seconds)
    elif name == '@street': x = Y.report(gun, .06, 100 + k)[0]; x = fftconvolve(Y.norm(x)[:, None], Y.street(seconds, rng), axes=0)[:len(t)]
    elif name == '@flight': x = Y.flight(gun, seconds, 200 + k)
    elif name == '@stone': x = Y.click(t, 0, Y.F.touch(.0042, .005, 166, E2=5e10)) + Y.norm(Y.band(rng.standard_normal(len(t)), 250, 5000)) * np.exp(-t / .006) + .8 * Y.ring(t, [(210 * rng.uniform(.9, 1.1), 1, .012)])       # stone is too heavy to ring: a sharp click and a dull knock
    elif name == '@shell': x = Y.click(t, 0, 3e-5) + Y.norm(Y.band(rng.standard_normal(len(t)), 700, 9000)) * np.exp(-t / .003)
    elif name == '@bounces':                                                       # the ball falls 1.5 m to the paving and hops, losing nearly half its speed each time
        v, a, w, g = 5.4, .55 * rng.uniform(.9, 1.1), [], []
        while a < seconds - .06 and v > .12: w.append(a); g.append((v / 5.4) ** 1.2); v *= rng.uniform(.48, .62); a += 2 * v / 9.81
        x = lay(w, g, lambda i: Y.click(np.arange(1800) / R, 0, 4e-5) + .5 * Y.ring(np.arange(1800) / R, [(1900 * rng.uniform(.8, 1.2), 1, .004), (4300 * rng.uniform(.8, 1.2), .6, .002)]), .05)
    elif name == '@halves': u = np.arange(1800) / R; w = np.sort(np.r_[rng.uniform(.30, .55, 2), rng.uniform(.6, 1.0, 5)]); x = lay(w, np.linspace(1, .2, 7), lambda i: Y.click(u, 0, 4e-5) + .8 * Y.ring(u, [(Y.P['half'] * rng.uniform(.6, .8), 1, .012), (6100 * rng.uniform(.9, 1.1), .4, .005)]))
    elif name == '@drops':                                                         # drops land and trap a bubble, which rings at 3.26 / its radius. Thick brine stills it at once
        u = np.arange(1200) / R; w = .02 + rng.exponential(.16, 46); w = w[w < seconds - .03]; x = lay(w, rng.uniform(.15, 1, len(w)) * np.exp(-w / .5), lambda i: Y.ring(u, [(3.26 / rng.uniform(.0005, .0016), 1, .0022)]) + .5 * Y.click(u, 0, 1e-4))
    elif name[1:] in ('barrel', 'lock', 'spring', 'rail', 'vials', 'seat', 'hopper', 'wheel'): x = Y.part(name[1:], t, rng)
    elif name == '@settle': w = np.sort(rng.uniform(0, seconds * .6, 5)); x = lay(w, rng.uniform(.3, 1, 5), knock('capsule'))
    elif name == '@reeds':                                             # 180 and 189 Hz: they beat nine times a second, in step with the light in the seams
        f = S.tine(*P.REED); x = P.ring(t, [(f * m, a, d) for m, a, d in ((1, 1, .22), (1.05, .8, .20), (2, .22, .14), (6.27, .16, .06), (17.55, .05, .018))]) * (1 - np.exp(-t / .004))
    elif name == '@teeth': turn = M.index()['seconds']; w = Y.F.teeth(); x = lay(w, .5 + .5 * np.sin(pi * w / turn), knock('tooth')) + .35 * lay(w, .5 + .5 * np.sin(pi * w / turn))
    elif name == '@winding': e = np.arange(14) / 14; x = lay(.262 * e ** .9, .7 + .3 * e, speed=.02)
    elif name == '@spinup': w = .39 * (1 - np.sqrt(1 - (np.arange(28) + .5) / 28.5)); x = lay(w, np.linspace(.6, 1, 28), speed=.03) + .25 * P.norm(P.band(rng.standard_normal(len(t)), 250, 1800)) * np.exp(-t / .2)
    elif name == '@rattle': w = np.sort(rng.uniform(0, seconds * .75, int(48 * seconds))); x = lay(w, rng.uniform(.25, 1, len(w)), knock('capsule'))       # twenty steel shells in a glass jar
    x = x if x.ndim == 2 else x[:, None]; return shape(x.copy(), seconds, 1e-9)


def true_peak(x): return float(np.abs(resample_poly(x, 4, 1, axis=0)).max())


def loud(x, seconds=.05):
    n = int(seconds * R); e = (filt(x, 80, None) ** 2).mean(1); return 10 * np.log10(max(np.convolve(e, np.ones(n) / n, 'same')) + 1e-12)


def drive(x, k): return np.tanh(k * x) / np.tanh(k)


def one(cue, spec, k, raw):
    """Variation k of a cue: other cuts, and a few cents, tenths of a dB and a tilt of difference, so that a burst never repeats."""
    anchor, group, peak, takes, layers = spec; rng = np.random.default_rng(zlib.crc32(f'{cue}{k}'.encode())); stereo = cue.endswith('muzzle_tail'); out = np.zeros((int(3.5 * R), 2 if stereo else 1))
    for src, cuts, seconds, level, lo, hi, rise in layers:
        if src[0] == '@': x = made(src, seconds, k, raw)
        else:
            names = [q for q in src.split('|') if q in raw]
            if not names: continue
            take = raw[names[k % len(names)]]; take = take if stereo else take.mean(1, keepdims=True); x = cut(take, cuts[k % len(cuts)], seconds, rise); x = pitch(x, 1 + (.035 * (k - (takes - 1) / 2) / max(takes - 1, 1) * 2) + .006 * rng.standard_normal())
        x = filt(np.pad(x, ((0, 480), (0, 0))), lo, hi); x *= db(level + (.6 * rng.standard_normal() if k else 0)) / (np.abs(x).max() + 1e-9); out[:len(x)] += x
    out = out / np.abs(out).max()
    if group in ('shot', 'hit'): out = drive(out, 3.5 if group == 'shot' else 1.4)
    e = np.abs(out).max(1); last = int(np.nonzero(e > db(-62))[0][-1]) + 1; out = out[:last]; f = min(240, last); out[-f:] *= np.linspace(1, 0, f)[:, None]; out -= 0
    return out * db(peak) / true_peak(out)


def save(path, x, bits):
    q = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(R), '-ac', str(x.shape[1]), '-i', '-', '-c:a', f'pcm_s{bits}le', '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact', path], input=(x + (np.random.default_rng(1).triangular(-1, 0, 1, x.shape) / 32768 if bits == 16 else 0)).astype('<f8').tobytes(), capture_output=True); assert q.returncode == 0, q.stderr


def bank(raw_dir, out):
    names = sorted({n for g in CUES.values() for c in g.values() for l in c[4] if l[0][0] != '@' for n in l[0].split('|')} | {'winding'}); gone = [n for n in names if not os.path.exists(os.path.join(raw_dir, n + '.mp3'))]; print('missing takes:', gone) if gone else None; names = [n for n in names if n not in gone]; raw = {n: read(os.path.join(raw_dir, n + '.mp3'), 2) for n in names}; mono = {n: v.mean(1, keepdims=True) for n, v in raw.items()}
    rows = {}; quiet = {}
    for d in ('master', 'game'): os.makedirs(os.path.join(out, d), exist_ok=True)
    for act, cues in CUES.items():
        for name, spec in cues.items():
            set_ = [one(f'{act}_{name}', spec, k, raw if name == 'muzzle_tail' else mono) for k in range(spec[3])]
            if spec[1] == 'shot': low = min(map(loud, set_)); quiet[act[:7]] = low; set_ = [x * db(low - loud(x)) for x in set_]      # every shot as loud as the next
            if spec[1] in ('mech', 'work', 'tail'): set_ = [x * db(min(0, quiet[act[:7]] - 2 - loud(x))) for x in set_]                             # and no moving part louder than the shot
            for k, x in enumerate(set_):
                file = f'{act}_{name}_{k + 1:02}'; save(f'{out}/master/{file}.wav', x, 24); save(f'{out}/game/{file}.wav', x, 16)
                rows[file] = dict(seconds=round(len(x) / R, 3), channels=x.shape[1], true_peak_db=round(20 * np.log10(true_peak(x)), 1), loud_db=round(loud(x), 1), onset_ms=round(onset(x) / 48, 1), group=spec[1])
    json.dump(rows, open(os.path.join(out, 'bank.json'), 'w'), indent=1); print(len(rows), 'files'); return rows


ACTS = ('fire', 'dry', 'reload', 'equip', 'holster')


def schedule(events):
    """(gun, act) -> [(seconds, cue, bone, group, takes)] in time order. Every event has a cue or a stated reason for silence."""
    out = {}
    for g in json.load(open(events))['guns']:
        gun = 'Lacquer' if g['slot'] == 0 else 'Capstan'
        for act in ACTS:
            key = gun + act.capitalize(); have = {e['event']: e for e in g.get(act) or g['planned'][act]}; rows = []; used = set()
            for name, (anchor, group, _, takes, _) in CUES[key].items():
                e = have[SPLIT.get(name, name)]; used.add(e['event']); rows.append((round(e.get('to', e['t']) if anchor == 'to' else e['t'], 4), f'{key}_{name}', MOVED.get(e['at'], e['at']) if not (gun == 'Capstan' and e['at'] == 'hand_L') else 'hopper', group, takes))
            left = [n for n in have if n not in used and (key, n) not in SILENT]
            if left: raise SystemExit(f'{key}: no sound for {left}')
            out[gun, act] = sorted(rows)
    return out


def table(events):
    s = schedule(events); lines = ['// Written by Tools/armoury/gunsound/build.py table from GunEvents.json. Do not edit: retime a clip there and run it again.']
    for (gun, act), rows in s.items():
        lines.append(f'static const FCue {gun}{act.capitalize()}[]={{')
        for t, cue, bone, group, takes in rows: lines.append(f'    {{{t:.4f},"{cue}","{bone}",EGroup::{group.capitalize()},{takes}}},')
        lines.append('};')
    open(os.path.join(ROOT, 'Source/Torrid/SteamSoundTable.inl'), 'w').write('\n'.join(lines) + '\n'); print(sum(map(len, s.values())), 'cues')


def mix(out, events, gun, plan, seconds, seed=0, voice=(), hits=(), only=None):
    """What the player hears, laid out as the game would: a dictionary of stems. plan: [(seconds, act, cut at or None)], voice: [(seconds, file)],
    hits: [(seconds of the shot, 'wall', 'cicada' or 'open', metres)]: the shot flies there, and its sound comes back.
    A sketch of the game's mixer: level pan, and a plain decaying-noise room where Unreal has its reverb for the street."""
    s = schedule(events); rng = np.random.default_rng(seed); n = int(seconds * R); stems = {}; last = {}; blasts = [a for a, act, _ in plan if act == 'fire']
    def put(name, x, a): y = stems.setdefault(name, np.zeros((n, 2))); i = int(round(a * R)); m = min(len(x), n - i); y[i:i + m] += x[:m]
    for at, act, stop in plan:
        for t, cue, bone, group, takes in s[gun, act]:
            if only and group not in only: continue
            k = int(rng.integers(takes)); k = (k + 1) % takes if last.get(cue) == k else k; last[cue] = k; x = read(f'{out}/master/{cue}_{k + 1:02}.wav', 2) * .88; a = at + t
            nxt = min([b for b in blasts if b > at + 1e-6], default=1e9) if act == 'fire' and group in ('mech', 'tail') else stop or 1e9
            if a >= nxt: continue
            m = int((nxt - a) * R); fade = .02 if group == 'mech' else .35
            if m < len(x): f = min(int(fade * R), len(x) - m); x = x[:m + f]; x[m:] *= np.linspace(1, 0, f)[:, None]
            if not cue.endswith('tail'): side = SIDE.get(bone, .12); x = x * [np.cos((side + 1) * pi / 4), np.sin((side + 1) * pi / 4)]
            put(cue, x, a)
    for i, (a, what, far) in enumerate(hits):
        shot = Y.F.flight(Y.F.GUNS[gun].shot, Y.F.GUNS[gun].bore, Y.F.barrel(gun)['shot']['speed'], 2.); there = float(np.interp(far, shot['x'], shot['t'])); back = far / Y.F.C0
        x = read(f'{out}/master/{gun}Shot_flight_{i % 4 + 1:02}.wav', 2); q = np.arange(len(x)) / R; gone = np.interp(q, shot['t'] + shot['x'] / Y.F.C0, shot['x']); x = x * np.minimum(1, 1.2 / (1.2 + gone))[:, None] * np.clip((there + back + .03 - q) / .03, 0, 1)[:, None]; put('flight', .9 * x, a)
        if what != 'open': put('hit', read(f'{out}/master/{gun}Shot_{what}_{i % 4 + 1:02}.wav', 2) * min(1, 3.2 / far) * .9, a + there + back)
    dry = sum(stems.values()); t = np.arange(int(.9 * R)) / R; room = filt(rng.standard_normal((len(t), 2)), 200, 5000) * np.exp(-t / .11)[:, None]; room[:int(.016 * R)] = 0; room /= np.sqrt((room ** 2).sum(0)); wet = np.stack([fftconvolve(dry[:, c], room[:, c])[:n] for c in (0, 1)], 1); stems['room'] = .09 * wet
    for a, f in voice: put('voice', read(f, 2) * .94, a)
    return stems


SIDE = {'muzzle': .1, 'clip': -.05, 'hopper': -.03, 'lever': -.1, 'relief': .15, 'trigger': .2}      # -1 left, 1 right: the bearing of each part from the eye
EDGES = [300, 600, 1200, 2400, 4800, 9600, 19000]


def heard(stems):
    """For each part, how far it stands above everything else, in dB, in the octave and the 10 ms where it stands out most. Under about -4 the ear loses it."""
    n = 480; win = np.hanning(2 * n)[:, None]
    def cells(x): x = x.mean(1); f = np.lib.stride_tricks.sliding_window_view(np.pad(x, n), 2 * n)[::n].T * win; q = np.abs(np.fft.rfft(f, axis=0)) ** 2; hz = np.fft.rfftfreq(2 * n, 1 / R); return np.stack([q[(hz >= a) & (hz < b)].sum(0) for a, b in zip(EDGES, EDGES[1:])]) + 1e-7
    c = {k: cells(v) for k, v in stems.items()}; whole = sum(c.values()); return {k: float((10 * np.log10(v / (whole - v + 1e-6))).max()) for k, v in c.items() if k not in ('room', 'voice')}


NOISES = {
 'Lacquer': [('1  Firing', 'Steam at 35 bar leaves a 10 mm mouth in under 2 ms: a hard snap, a push on the hand,\nthen the empty 18 cm barrel sounding near 420 Hz. No powder, so no boom.'),
             ('2  Mechanism', 'A spring ringing, a light 0.42 kg slide coming home softly, steam refilling the drum,\ntwo reeds at 180 and 189 Hz. Raised here so that it can be heard alone.'),
             ('3  Projectile', 'A 10 mm steel ball at 166 m/s: a whirr near 2 kHz, falling. Once into the open, twice at stone, then two cicadas.\nSlower than sound, so no crack. The ball itself rings above hearing.'),
             ('4  Reload', 'Spring latch, steel rail in its lugs, six tiny ampoules that tick rather than chime, latch home.')],
 'Capstan': [('1  Firing', 'The same pressure in a barrel 10.5 cm long: shorter, and higher at about 710 Hz.'),
             ('2  Mechanism', 'Eleven gear teeth in 36 ms, then 0.8 kg of barrels stopped dead: over a hundred times\nthe energy of the pistol\'s slide. Brass wheel, capsule dropping. Raised here to be heard alone.'),
             ('3  Projectile', 'A thin steel capsule of green brine at 168 m/s. It wobbles as it flies. Once into the open, twice at stone,\nwhere it splits, slaps and drips, then two cicadas.'),
             ('4  Reload', 'Steel capsules knocking in thick glass that rings near 1.1 kHz, a relief valve letting the steam go,\nfourteen clicks of the winding lever.')]}


def noises(out, events, gun, film, to):
    """Each kind of noise on its own under a card that says why it sounds so, then the film with all of them."""
    from PIL import Image, ImageDraw, ImageFont
    w, h = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', film], capture_output=True, text=True).stdout.split(',')[:2]); tmp = to + '.d'; os.makedirs(tmp, exist_ok=True); font = lambda z: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', int(z * h / 1080)); parts = []
    three = [(.25 + .95 * i, 'fire', None) for i in range(3)]; far = [(.2, 'open', 95.), (1.2, 'wall', 14.), (3.1, 'wall', 8.), (4.9, 'cicada', 14.), (6.1, 'cicada', 7.)]
    sets = [dict(plan=three, seconds=3.6, only=('shot',) + (('tail',) if gun == 'Capstan' else ())), dict(plan=three, seconds=3.4, only=('mech', 'tail') if gun == 'Lacquer' else ('mech',)), dict(plan=(), seconds=7.2, hits=far), dict(plan=[(.45, 'reload', None)], seconds=3.1)]
    for i, ((title, why), q) in enumerate(zip(NOISES[gun], sets)):
        stems = mix(out, events, gun, q['plan'], q['seconds'], i, hits=q.get('hits', ()), only=q.get('only')); stems = {k: v for k, v in stems.items() if not (i == 1 and k.endswith('muzzle_tail'))}; y = sum(stems.values()); y *= db(-2) / true_peak(y); f = f'{tmp}/{i}'; save(f + '.wav', y, 24)
        im = Image.new('RGB', (w, h), (14, 16, 17)); d = ImageDraw.Draw(im); x = int(.08 * w); d.text((x, .10 * h), 'Black Lacquer' if gun == 'Lacquer' else 'Capstan', (150, 160, 158), font(34)); d.text((x, .16 * h), title, (235, 230, 215), font(76)); d.multiline_text((x, .29 * h), why, (190, 195, 190), font(32), spacing=int(14 * h / 1080))
        n = 1024; z = np.pad(y.mean(1), n // 2); cols = int(.84 * w); at = np.linspace(0, len(z) - n, cols).astype(int); S_ = np.abs(np.fft.rfft(z[at[:, None] + np.arange(n)] * np.hanning(n), axis=1)); hz = np.fft.rfftfreq(n, 1 / R); rows = np.geomspace(120, 18000, int(.42 * h))[::-1]; g = np.clip((20 * np.log10(np.stack([S_[:, np.argmin(np.abs(hz - a))] for a in rows]) + 1e-6) + 45) / 75, 0, 1)[..., None]
        im.paste(Image.fromarray((np.array([20, 24, 25]) + g ** 1.3 * (np.array([244, 203, 120]) - [20, 24, 25])).astype('u1')), (x, int(.48 * h))); im.save(f + '.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', '60', '-i', f + '.png', '-i', f + '.wav', '-filter_complex', f"color=c=white@0.8:s=3x{int(.42 * h)}:r=60[b];[0:v][b]overlay=x='{x}+{cols}*t/{q['seconds']}':y={int(.48 * h)}:shortest=1,format=yuv420p[v]", '-map', '[v]', '-map', '1:a', '-t', str(q['seconds']), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', f + '.mp4'], check=True); parts.append(f + '.mp4')
    parts.append(film); n = len(parts); subprocess.run(['ffmpeg', '-v', 'error', '-y'] + [v for q in parts for v in ('-i', q)] + ['-filter_complex', ''.join(f'[{i}:v]fps=60,setsar=1,format=yuv420p[v{i}];' for i in range(n)) + ''.join(f'[v{i}][{i}:a]' for i in range(n)) + f'concat=n={n}:v=1:a=1[v][a]', '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', to], check=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('what', choices=('bank', 'table', 'mix', 'noises')); p.add_argument('--raw'); p.add_argument('--out'); p.add_argument('--events', default='/mnt/project-files/armoury/events/GunEvents.json'); p.add_argument('--gun', default='Lacquer'); p.add_argument('--film'); p.add_argument('--voice', nargs=2, metavar=('SECONDS', 'WAV')); p.add_argument('--to'); a = p.parse_args()
    if a.what == 'bank': bank(a.raw, a.out)
    if a.what == 'table': table(a.events)
    if a.what == 'noises': noises(a.out, a.events, a.gun, a.film, a.to)       # --film is what mix wrote
    if a.what == 'mix':
        # -LacquerShots in NinthBell.cpp: frames at 60 a second.
        plan = [(40 / 60 + .25 * i, 'fire', None) for i in range(4)] + [(110 / 60 + .25, 'reload', None)] if a.gun == 'Lacquer' else [(40 / 60, 'fire', None)] + [(63 / 60 + .17 * i, 'fire', None) for i in range(6)] + [(128 / 60 + .25, 'reload', None)]
        stems = mix(a.out, a.events, a.gun, plan, 4.95, voice=[(float(a.voice[0]), a.voice[1])] if a.voice else (), hits=[(t, 'cicada', 7.) for t, act, _ in plan if act == 'fire']); y = sum(stems.values()); peak = true_peak(y); y *= db(-1) / peak
        for k, v in sorted(heard(stems).items(), key=lambda q: q[1]): print(f'{v:6.1f}  {k}')
        print('true peak in the game', round(20 * np.log10(peak), 1), 'dB; the film is raised to -1'); w = a.to + '.wav'; save(w, y, 24); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.film, '-i', w, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', a.to], check=True); os.remove(w)

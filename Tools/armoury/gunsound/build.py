"""The two steam guns' sounds: one file for each part that moves, cut from the ElevenLabs recordings dyl approved.

    python Tools/armoury/gunsound/build.py bank  --raw RAW --out OUT      # masters (48 kHz 24 bit) and game files (16 bit)
    python Tools/armoury/gunsound/build.py table --events GunEvents.json  # writes Source/Torrid/SteamSoundTable.inl
    python Tools/armoury/gunsound/build.py mix   --out OUT --events GunEvents.json --gun Capstan --film IN.mp4 --to OUT.mp4

RAW holds the takes listed in takes.json, which has every prompt and setting, so the set can be generated again. The takes
arrive as 128 kbit MP3 and stop near 16 kHz. Point sounds are mono, because Unreal places them on a bone. Only the shot's
echo is stereo. Audio stays out of git.
"""
import argparse, json, os, subprocess, sys, zlib
from math import pi
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
from scipy.signal import butter, sosfiltfilt, resample_poly, fftconvolve
import physics as F
R = 48000

# ---- what each sound is made of -------------------------------------------------------------------------------------
# dyl approved one recording for each gun's shot, mechanism, hit and reload (23 December). PIECES are cut from those at the
# clip's own times, so files played by the game add up to the approved recording again. A few faint clicks are lifted. GRAINS are short cuts of single takes,
# kept quiet, for small movements the approved recordings leave out: cloth, needles, a sip of steam.
# cue: (anchor, group, takes, layers). anchor 'from' starts the file when the event starts, 'to' when it ends.
# Groups: shot (never cut), mech (a new shot cuts it), work (cancelled with a reload), tail.
p = lambda name, a, b, level: ('piece', name, a, b, level)                                 # seconds in the recording; level is its peak
g = lambda name, cuts, seconds, level, lo=None, rise=0: ('grain', name, cuts, seconds, level, lo, rise)
BLAST = (.15, .35)      # the shot hands over to its echo between these times. The two add up to the whole recording
LF, LM, LH, LR = 'v3_Lacquer_fire', 'v3b_Lacquer_mechanism', 'v3b_Lacquer_projectile', 'v3_Lacquer_reload'
CF, CM, CH, CR = 'v3_Capstan_fire', 'v3c_Capstan_mechanism', 'v3_Capstan_projectile', 'v3_Capstan_reload'
TICK = [.848, 1.161, 2.189, 2.932]; DOUBLE = [3.38, 3.475, 3.57, 2.189]
cloth = lambda cuts, seconds, level, rise=.05: g('gloves', cuts, seconds, level, 120, rise)
CUES = {
 'LacquerFire': {
  'muzzle_blast':   ('from', 'shot', 6, [p(LF, 0, 0, 0)]),
  'muzzle_tail':    ('from', 'tail', 3, [p(LF, 0, 0, 0)]),
  'ampoule_spends': ('from', 'mech', 4, [g('medium', [.45, .8, 1.35, 1.9], .20, -24, 1500, .02)]),
  'pulse':          ('from', 'mech', 3, [g('energy', [.50, .87, 1.42], .30, -26, 120, .012)]),
  'reeds_ring':     ('from', 'tail', 3, [g('energy', [.60, .95, 1.5], .55, -24, 200, .02)]),
  'slide_back':     ('from', 'mech', 4, [p(LM, .315, .40, 6)]),
  'slide_home':     ('from', 'mech', 4, [p(LM, .535, .90, -8)]),
  'drum_refills':   ('from', 'mech', 3, [g('steam_snaps', [1.1, 1.6, 2.1], .09, -20, 4000, .012)]),
  'striker_cocks':  ('to', 'mech', 4, [p(LM, .315, .40, 5)]),
  'trigger_resets': ('to', 'mech', 4, [g('ticks', TICK, .03, -22, 700)]),
 },
 'LacquerDry': {
  'trigger_pulled': ('from', 'mech', 2, [g('ticks', [2.037, .984], .03, -21, 400)]),
  'striker_falls':  ('from', 'mech', 3, [p(LR, .095, .25, -12)]),
  'striker_cocks':  ('to', 'mech', 3, [p(LM, .315, .40, 5)]),
 },
 'LacquerReload': {      # the recording runs .055 s behind the clip all the way
  'hand_sets_off':   ('from', 'work', 2, [cloth([.85, 1.87], .45, -24)]),
  'latch_opens':     ('from', 'work', 3, [p(LR, .095, .205, -5)]),
  'hand_takes_rail': ('from', 'work', 2, [cloth([2.64, 1.18], .20, -24, .01)]),
  'rail_draws_clear':('from', 'work', 2, [p(LR, .205, .455, 5)]),
  'old_rail_away':   ('from', 'work', 2, [p(LR, .455, 1.055, -5), cloth([1.87, .85], .50, -25, .10)]),
  'new_rail_up':     ('from', 'work', 2, [p(LR, 1.055, 1.155, -5), g('vials', [1.39, .47], .45, -22, 3500, .01)]),
  'rail_slides_in':  ('from', 'work', 2, [p(LR, 1.155, 1.605, -5)]),
  'latch_shuts':     ('to', 'work', 3, [p(LR, 1.605, 2.2, -5)]),
  'reeds_wake':      ('from', 'work', 2, [g('energy', [.25, .87], .60, -22, 150, .10)]),
  'seams_light':     ('from', 'work', 2, [g('energy', [1.42, .87], .55, -28, 900, .15)]),
  'hand_lets_go':    ('from', 'work', 2, [cloth([2.64, 2.25], .35, -27)]),
  'gun_returns':     ('from', 'work', 2, [cloth([2.02, 1.18], .32, -26, .08)]),
 },
 'LacquerEquip': {       # the whole mechanism recording plays as the gun comes up: its snap falls on the striker
  'gun_rises':     ('from', 'work', 2, [p(LM, .235, .535, -8), cloth([1.87, .85], .42, -22)]),
  'striker_cocks': ('to', 'work', 2, [p(LM, .535, 1.36, -8)]),
  'reeds_wake':    ('from', 'work', 2, [g('energy', [.25, .87], .60, -22, 150, .12)]),
  'seams_light':   ('from', 'work', 2, [g('energy', [1.42, .87], .55, -28, 900, .15)]),
 },
 'LacquerHolster': {'gun_drops': ('from', 'work', 2, [cloth([.85, 2.64], .30, -21, .03)])},
 'CapstanFire': {
  'muzzle_blast':   ('from', 'shot', 5, [p(CF, 0, 0, 0)]),
  'muzzle_tail':    ('from', 'tail', 3, [p(CF, 0, 0, 0)]),
  'ram_back':       ('from', 'mech', 4, [p(CM, .135, .20, -15)]),
  'ram_home':       ('to', 'mech', 4, [p(CM, .205, .27, -17)]),
  'medium_surges':  ('from', 'mech', 5, [g('medium', [.40, .72, 1.30, 1.84, 2.05], .24, -23, 160, .008)]),
  'barrels_turn':   ('from', 'mech', 5, [p(CM, .355, .43, -11)]),
  'barrels_lock':   ('from', 'mech', 5, [p(CM, .447, 1.1, -7)]),
  'wheel_spins':    ('from', 'mech', 3, [g('rail', [.6, .8, 1.0], .13, -24, 300, .01)]),
  'capsule_drops':  ('from', 'mech', 5, [g('steel_jar', [1.27, 1.09, 1.64, 1.4, 1.52], .09, -19, 300)]),
  'capsule_seats':  ('from', 'mech', 5, [g('ticks', TICK + [1.5], .04, -20, 500)]),
  'pawl_resets':    ('to', 'mech', 4, [p(CM, .285, .35, -17)]),
  'boiler_refills': ('from', 'mech', 3, [g('steam_snaps', [1.3, 1.8, 2.3], .08, -22, 3500, .008)]),
  'trigger_resets': ('to', 'mech', 4, [g('ticks', TICK[::-1], .03, -22, 700)]),
 },
 'CapstanDry': {
  'trigger_pulled': ('from', 'mech', 2, [g('ticks', [2.037, .984], .03, -21, 400)]),
  'ram_knocks':     ('from', 'mech', 3, [p(CM, .447, .75, -11)]),
  'ram_home':       ('to', 'mech', 3, [p(CM, .135, .20, -15)]),
  'trigger_resets': ('to', 'mech', 3, [g('ticks', TICK, .03, -22, 700)]),
 },
 'CapstanReload': {      # the recording is quicker than the clip, so it is laid down in four runs, each in its own order
  'hand_sets_off':     ('from', 'work', 2, [cloth([1.87, .85], .32, -24)]),
  'hand_takes_hopper': ('from', 'work', 2, [p(CR, .03, .15, -4)]),
  'hopper_unlocks':    ('to', 'work', 2, [p(CR, .15, .29, -4)]),
  'relief_opens':      ('from', 'work', 2, [g('relief', [.027, .06], .60, -18, 500, .015)]),
  'lever_out':         ('from', 'work', 2, [g('rail', [.70, .90], .30, -23, 250, .05)]),
  'lever_stops':       ('to', 'work', 2, [p(CM, .205, .27, -17)]),
  'hopper_lifts':      ('from', 'work', 2, [p(CR, .29, .60, -4)]),
  'new_hopper_up':     ('from', 'work', 2, [p(CR, .60, .875, -4)]),
  'hopper_sets_down':  ('to', 'work', 2, [p(CR, .875, .985, -4)]),
  'hopper_twists':     ('from', 'work', 2, [g('rail', [1.30, .60], .13, -21, 300, .02)]),
  'hopper_locks':      ('to', 'work', 2, [p(CR, .995, 1.015, -4)]),
  'lever_winds':       ('from', 'work', 2, [p(CR, 1.015, 1.275, -4)]),
  'lever_home':        ('to', 'work', 2, [p(CR, 1.275, 2.4, -4)]),
  'relief_shuts':      ('from', 'work', 2, [g('relief', [2.05, 1.9], .40, -25, 900, .02)]),
  'medium_fills':      ('from', 'work', 2, [g('medium', [1.80, .30], .60, -20, 120, .06)]),
  'hand_lets_go':      ('from', 'work', 2, [cloth([2.25, 2.64], .30, -27)]),
  'pressure_up':       ('from', 'work', 2, [g('relief', [1.2, .8], .40, -25, 2500, .22)]),
  'gun_returns':       ('from', 'work', 2, [cloth([2.02, 1.18], .35, -26, .08)]),
 },
 'CapstanEquip': {       # the whole mechanism recording: five ratchet clicks while the barrels spin up, then the clunk as they lock
  'gun_rises':        ('from', 'work', 2, [cloth([.85, 1.87], .50, -21, .06)]),
  'barrels_spin_up':  ('from', 'work', 2, [p(CM, .057, .447, -7)]),
  'barrels_lock':     ('from', 'work', 2, [p(CM, .447, 1.6, -7)]),
 },
 'CapstanHolster': {'gun_drops': ('from', 'work', 2, [cloth([2.64, .85], .32, -20, .03)])},
 # The shot after it leaves: carried by the shot in flight and put where it lands. Not on a clip, so not in the table.
 'LacquerShot': {
  'flight': ('from', 'air', 4, [p('v3_Lacquer_flight', .36, .95, -4)]),
  'wall':   ('from', 'hit', 4, [p(LH, 0, 1.76, -1.5)]),
  'cicada': ('from', 'hit', 4, [g('cicada_hit', [.125], .95, -1.5, 90), p(LH, 0, .30, -8)]),
 },
 'CapstanShot': {
  'flight': ('from', 'air', 4, [p('v3_Capstan_flight', .265, .95, -4)]),
  'wall':   ('from', 'hit', 4, [p(CH, 0, 1.76, -1.5)]),
  'cicada': ('from', 'hit', 4, [g('cicada_hit', [.125], .95, -3, 90), p(CH, 0, .9, -5)]),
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


def piece(x, a, b, level):
    """A stretch of an approved recording. Neighbours cross over in 4 ms, so played in order they are the recording again."""
    f = 192; x = x / np.abs(x).max(); i = int(a * R); j = min(int(b * R) if b else len(x), len(x)); i = max(i, 0)
    y = np.pad(x, ((0, f), (0, 0)))[i:j + f].copy()
    if i: y[:f] *= np.linspace(0, 1, f)[:, None]
    y[-f:] *= np.linspace(1, 0, f)[:, None]; return y * db(level)


def pitch(x, k):
    """Play k times as fast, by sample rate."""
    n = int(round(1000 / k)); return x if n == 1000 else resample_poly(x, n, 1000, axis=0)


def true_peak(x): return float(np.abs(resample_poly(x, 4, 1, axis=0)).max())


def loud(x, seconds=.05):
    n = int(seconds * R); e = (filt(x, 80, None) ** 2).mean(1); return 10 * np.log10(max(np.convolve(e, np.ones(n) / n, 'same')) + 1e-12)


def one(cue, spec, k, raw):
    """Variation k of a cue. The first is the recording as approved; the rest shift by a few cents and tenths of a dB, so a burst never repeats."""
    _, group, takes, layers = spec; rng = np.random.default_rng(zlib.crc32(f'{cue}{k}'.encode())); tail = cue.endswith('muzzle_tail'); out = np.zeros((int(3.5 * R), 2 if tail else 1))
    step = (k + 1) // 2 * (-1) ** k                                                       # 0, -1, 1, -2, 2, ...
    for kind, name, *a in layers:
        take = raw[name] if tail else raw[name].mean(1, keepdims=True)
        if kind == 'piece':
            if group in ('shot', 'hit') or tail: take = take[onset(raw[name].mean(1, keepdims=True)):]          # the bang starts with the file
            x = piece(take, *a); x = pitch(x, 1 + step * (.006 if group == 'work' else .012))
        else: cuts, seconds, level, lo, rise = a; x = filt(np.pad(pitch(cut(take, cuts[k % len(cuts)], seconds, rise), 1 + step * .012), ((0, 480), (0, 0))), lo, None); x *= db(level) / (np.abs(x).max() + 1e-9)
        x = x * db(.4 * rng.standard_normal() if k else 0); out[:min(len(x), len(out))] += x[:len(out)]
    if 'muzzle' in cue: fall = np.interp(np.arange(len(out)) / R, BLAST, (1, 0))[:, None]; out *= 1 - fall if tail else fall
    e = np.abs(out).max(1); last = int(np.nonzero(e > db(-66))[0][-1]) + 1; out = out[:last]; f = min(240, last); out[-f:] *= np.linspace(1, 0, f)[:, None]
    over = true_peak(out) / db(-1); return out / max(over, 1)


def save(path, x, bits):
    q = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(R), '-ac', str(x.shape[1]), '-i', '-', '-c:a', f'pcm_s{bits}le', '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact', path], input=(x + (np.random.default_rng(1).triangular(-1, 0, 1, x.shape) / 32768 if bits == 16 else 0)).astype('<f8').tobytes(), capture_output=True); assert q.returncode == 0, q.stderr


def bank(raw_dir, out):
    names = sorted({l[1] for g in CUES.values() for c in g.values() for l in c[3]}); raw = {n: read(os.path.join(raw_dir, n + '.mp3'), 2) for n in names}; rows = {}
    for d in ('master', 'game'): os.makedirs(os.path.join(out, d), exist_ok=True)
    for act, cues in CUES.items():
        for name, spec in cues.items():
            for k in range(spec[2]):
                x = one(f'{act}_{name}', spec, k, raw); file = f'{act}_{name}_{k + 1:02}'; save(f'{out}/master/{file}.wav', x, 24); save(f'{out}/game/{file}.wav', x, 16)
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
            for name, (anchor, group, takes, _) in CUES[key].items():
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


POINT, ECHO, VOICE = 1.245, .6225, .94      # as in UTideAudio::GunCue and PlayCue. The engine then takes 3 dB off everything


def point(path, side=0):
    """A mono file as the engine places it: split between two speakers so that the gains add up to 1."""
    return read(path, 1) * POINT * np.array([1 - side, 1 + side]) / 2


def left(path):
    """The first channel as it is. ffmpeg changes the level by 3 dB when it folds two channels into one or spreads one over two."""
    q = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-af', 'pan=mono|c0=c0', '-f', 'f32le', '-ar', str(R), '-'], capture_output=True, check=True).stdout; return np.frombuffer(q, '<f4').astype(float).reshape(-1, 1).copy()


def mix(out, events, gun, plan, seconds, seed=0, voice=(), hits=(), only=None):
    """What the player hears, laid out as the game would: a dictionary of stems. plan: [(seconds, act, cut at or None)], voice: [(seconds, file)],
    hits: [(seconds of the shot, 'wall', 'cicada' or 'open', metres)]: the shot flies there, and its sound comes back.
    A sketch of the game's mixer: level pan, and a plain decaying-noise room where Unreal has its reverb for the street."""
    s = schedule(events); rng = np.random.default_rng(seed); n = int(seconds * R); stems = {}; last = {}; blasts = [a for a, act, _ in plan if act == 'fire']
    def put(name, x, a): y = stems.setdefault(name, np.zeros((n, 2))); i = int(round(a * R)); m = min(len(x), n - i); y[i:i + m] += x[:m]
    for at, act, stop in plan:
        for t, cue, bone, group, takes in s[gun, act]:
            if only and group not in only: continue
            k = int(rng.integers(takes)); k = (k + 1) % takes if last.get(cue) == k else k; last[cue] = k; f = f'{out}/master/{cue}_{k + 1:02}.wav'; x = read(f, 2) * ECHO if cue.endswith('tail') else point(f, SIDE.get(bone, .12)); a = at + t
            nxt = min([b for b in blasts if b > at + 1e-6], default=1e9) if act == 'fire' and group in ('mech', 'tail') else stop or 1e9
            if a >= nxt: continue
            m = int((nxt - a) * R); fade = .02 if group == 'mech' else .35
            if m < len(x): f = min(int(fade * R), len(x) - m); x = x[:m + f]; x[m:] *= np.linspace(1, 0, f)[:, None]
            put(cue, x, a)
    for i, (a, what, far) in enumerate(hits):
        shot = F.flight(F.GUNS[gun].shot, F.GUNS[gun].bore, F.barrel(gun)['shot']['speed'], 2.); there = float(np.interp(far, shot['x'], shot['t'])); back = far / F.C0
        x = point(f'{out}/master/{gun}Shot_flight_{i % 4 + 1:02}.wav'); q = np.arange(len(x)) / R; gone = np.interp(q, shot['t'] + shot['x'] / F.C0, shot['x']); x = x * np.minimum(1, 1.2 / (1.2 + gone))[:, None] * np.clip((there + back + .03 - q) / .03, 0, 1)[:, None]; put('flight', x, a)
        if what != 'open': put('hit', point(f'{out}/master/{gun}Shot_{what}_{i % 4 + 1:02}.wav') * min(1, 3.2 / far), a + there + back)
    dry = sum(stems.values()); t = np.arange(int(.9 * R)) / R; room = filt(rng.standard_normal((len(t), 2)), 200, 5000) * np.exp(-t / .11)[:, None]; room[:int(.016 * R)] = 0; room /= np.sqrt((room ** 2).sum(0)); wet = np.stack([fftconvolve(dry[:, c], room[:, c])[:n] for c in (0, 1)], 1); stems['room'] = .09 * wet
    for a, f in voice: put('voice', left(f).repeat(2, 1) * VOICE, a)
    return stems


SIDE = {'muzzle': .1, 'clip': -.05, 'hopper': -.03, 'lever': -.1, 'relief': .15, 'trigger': .2}      # -1 left, 1 right: the bearing of each part from the eye
EDGES = [300, 600, 1200, 2400, 4800, 9600, 19000]


def heard(stems):
    """For each part, how far it stands above everything else, in dB, in the octave and the 10 ms where it stands out most. Under about -4 the ear loses it."""
    n = 480; win = np.hanning(2 * n)[:, None]
    def cells(x): x = x.mean(1); f = np.lib.stride_tricks.sliding_window_view(np.pad(x, n), 2 * n)[::n].T * win; q = np.abs(np.fft.rfft(f, axis=0)) ** 2; hz = np.fft.rfftfreq(2 * n, 1 / R); return np.stack([q[(hz >= a) & (hz < b)].sum(0) for a, b in zip(EDGES, EDGES[1:])]) + 1e-7
    c = {k: cells(v) for k, v in stems.items()}; whole = sum(c.values()); return {k: float((10 * np.log10(v / (whole - v + 1e-6))).max()) for k, v in c.items() if k not in ('room', 'voice')}


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('what', choices=('bank', 'table', 'mix')); p.add_argument('--raw'); p.add_argument('--out'); p.add_argument('--events', default='/mnt/project-files/armoury/events/GunEvents.json'); p.add_argument('--gun', default='Lacquer'); p.add_argument('--film'); p.add_argument('--voice', nargs=2, metavar=('SECONDS', 'WAV')); p.add_argument('--to'); a = p.parse_args()
    if a.what == 'bank': bank(a.raw, a.out)
    if a.what == 'table': table(a.events)
    if a.what == 'mix':
        # -LacquerShots in NinthBell.cpp: frames at 60 a second. Two shots of the four, or seven, bring a cicada down; which two is a guess.
        plan = [(40 / 60 + .25 * i, 'fire', None) for i in range(4)] + [(110 / 60 + .25, 'reload', None)] if a.gun == 'Lacquer' else [(40 / 60, 'fire', None)] + [(63 / 60 + .17 * i, 'fire', None) for i in range(6)] + [(128 / 60 + .25, 'reload', None)]
        stems = mix(a.out, a.events, a.gun, plan, 4.95, voice=[(float(a.voice[0]), a.voice[1])] if a.voice else (), hits=[(t, 'cicada' if i in ((1, 3) if a.gun == 'Lacquer' else (3, 6)) else 'open', 7. if i in ((1, 3) if a.gun == 'Lacquer' else (3, 6)) else 95.) for i, (t, act, _) in enumerate(plan) if act == 'fire']); y = sum(stems.values()); peak = true_peak(y); y *= db(-1) / peak
        for k, v in sorted(heard(stems).items(), key=lambda q: q[1]): print(f'{v:6.1f}  {k}')
        print('true peak in the game', round(20 * np.log10(peak), 1), 'dB; the film is raised to -1'); w = a.to + '.wav'; save(w, y, 24); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.film, '-i', w, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', a.to], check=True); os.remove(w)

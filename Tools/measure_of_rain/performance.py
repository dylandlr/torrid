"""Conduct a notated part against a variable tempo and perform it with the sample bank."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
import sys

import numpy as np
from scipy import integrate, signal

from .library import CACHE, PERCUSSION, ensure_samples, get_bank, select

try:
    import soundfile as sf
except ModuleNotFoundError:
    sys.path.append(str(CACHE.parent / "voice-env/Lib/site-packages"))
    import soundfile as sf

SR = 44100

# Seat, hall send, low cut, upper limit on attack compensation in seconds.
SEATS = {
    "bass": (.19, .29, 32, .23), "cello": (.28, .36, 55, .29),
    "viola": (-.06, .38, 88, .33), "violin": (-.34, .43, 142, .30),
    "tremolo": (-.14, .54, 155, .21), "horn": (-.19, .50, 75, .16),
    "trombone": (.23, .48, 56, .12), "tuba": (.11, .40, 35, .16),
    "clarinet": (-.09, .31, 106, .14), "oboe": (.13, .41, 148, .12),
    "flute": (-.24, .44, 180, .21), "piano": (.03, .28, 39, .022),
    "harp": (-.41, .38, 79, .027), "psaltery": (.44, .53, 260, .016),
    "bowed": (.27, .64, 173, .57), "timpani": (.29, .47, 47, .035),
    "roll": (.28, .45, 45, .08), "gran_cassa": (-.12, .33, 28, .027),
    "room_drum": (.15, .42, 32, .028), "low_tom": (-.29, .31, 48, .028),
    "high_tom": (.36, .30, 62, .026), "frame": (-.4, .23, 84, .025),
    "rim": (.48, .24, 114, .022), "wood": (-.49, .31, 116, .027),
    "brake": (.54, .56, 207, .019), "anvil": (-.37, .56, 174, .023),
    "shaker": (.49, .19, 680, .06), "snare": (.32, .32, 96, .022),
    "stick": (-.27, .30, 80, .025), "tambourine": (-.46, .29, 440, .03),
    "cymbal": (-.23, .52, 278, .022), "swell": (.31, .55, 198, 0),
    "wash": (-.33, .53, 208, 0), "gong": (.07, .62, 78, .045),
    "pedal": (0, .028, 0, 0),
    "grand": (0, .255, 29, .032), "bass_trem": (.21, .43, 32, .25),
    "cello_trem": (.27, .42, 60, .22), "viola_trem": (-.15, .51, 100, .21),
    "bass_vib": (.14, .29, 35, .19), "solo": (-.23, .36, 172, .22),
    "mute": (.08, .54, 102, .19), "harmon": (-.21, .60, 200, .15),
    "second": (-.04, .48, 51, .15), "bassoon": (.13, .34, 50, .18),
    "organ": (.07, .47, 44, .14), "pipes": (0, .32, 24, .16),
    "great": (-.08, .52, 56, .12), "wire": (.36, .6, 180, .32),
}
HIT = set(PERCUSSION) | {"grand", "piano", "harp", "psaltery", "timpani"}
STEMS = ("Long strings", "Short strings", "Brass and winds",
         "Piano and wire", "Percussion and sub")


def section(part):
    if family(part) in ("bass", "cello", "viola", "violin", "tremolo", "solo",
                         "bass_trem", "cello_trem", "viola_trem", "bass_vib"):
        return STEMS[0] if part == family(part) else STEMS[1]
    if family(part) in ("horn", "trombone", "tuba", "clarinet", "oboe", "flute",
                         "mute", "harmon", "second", "bassoon", "great", "organ"):
        return STEMS[2]
    if part in ("grand", "piano", "harp", "psaltery", "bowed", "wire"):
        return STEMS[3]
    return STEMS[4]


@dataclass(frozen=True)
class Note:
    part: str
    time: float
    duration: float
    pitch: int
    db: float
    tone: float
    phrase: tuple
    pan: float
    cents: float
    alternate: bool


def amplitude(db):
    return 10 ** (db / 20)


def filtered(x, freq, kind="highpass", order=2):
    sos = signal.butter(order, freq, btype=kind, fs=SR, output="sos")
    return signal.sosfilt(sos.astype("f"), x, axis=0)


def family(part):
    return part.removesuffix("_short").removesuffix("_pizz")


@lru_cache(maxsize=48)
def recording(part, sample, seconds):
    """Set a reference dynamic from the strongest 120 ms, keeping the actual transient."""
    with sf.SoundFile(CACHE / sample.path) as recording_file:
        sr = recording_file.samplerate
        x = recording_file.read(seconds*sr, dtype="float32", always_2d=True)
    assert x.shape[1] in (1, 2)
    if sr != SR:
        x = signal.resample_poly(x, SR, sr, axis=0, window=("kaiser", 9.5))
    group = family(part)
    _, _, low_cut, lead = SEATS[group]
    if group in ("piano", "grand"):
        low_cut = min(120, max(29, 440 * 2**((sample.note-69) / 12) * .37))
    x = filtered(x, low_cut)
    # Retain the stereo image of the desks. Favour the spot mic on wide
    # bass recordings whose two channels would cancel on a mono speaker.
    mid = x.mean(axis=1)
    side = (x[:, 0] - x[:, -1]) * .5
    if np.mean(side**2) > np.mean(mid**2)*.86:
        mid += .74 * side
    width = .74 if group in ("violin", "viola", "cello", "piano", "tremolo", "grand",
                              "cello_trem", "viola_trem", "wire") else .47
    x = np.column_stack((mid + width*side, mid - width*side))
    block = 220
    power = np.mean(x[:len(x)//block*block].reshape(-1, block*2)**2, axis=1)
    transient = part in HIT or group != part
    window = 12 if transient else 28
    peak = np.sqrt(np.convolve(power, np.full(window, 1/window), "valid").max())
    if peak <= 1.e-7:
        raise ValueError(f"Empty recording {sample.path}")
    x /= peak
    if group != part:
        lead = .084 if part.endswith("_short") else .035
    threshold = peak * (.30 if transient else .52)
    onset = np.argmax(power > threshold**2) * block
    return x, min(onset, int(lead*SR))


def rearticulate(x, required):
    """Overlap the steady part of a long bow if a tied note outlasts the take."""
    start, end = int(.28*len(x)), int(.70*len(x))
    overlap = min(int(.28*SR), (end-start)//3)
    angle = np.linspace(0, np.pi/2, overlap, dtype="f")[:, None]
    cross = x[end-overlap:end]*np.cos(angle) + x[start:start+overlap]*np.sin(angle)
    link = np.vstack((cross, x[start+overlap:end-overlap]))
    repeats = 1 + (required-len(x))//len(link)
    return np.vstack([x[:end-overlap]] + [link]*repeats + [x[end-overlap:]])


def perform(note, sample):
    part = note.part
    length = round(note.duration*SR)
    transient = part in HIT or part != family(part)
    release = min(.22, note.duration*.38) if not transient else min(.60, note.duration*.29)
    if part == "pedal":
        # A quiet sine/second harmonic pair under the orchestra, never a sampled effect.
        t = np.arange(length + round(.31*SR), dtype="f") / SR
        phase = t*(2*np.pi*440 * 2**((note.pitch-69)/12))
        y = np.sin(phase) + .29*np.sin(phase*2+.2) + .10*np.sin(phase*3+.1)
        y *= 1.29*(1-np.exp(-18*t))
        x, lead = np.stack([y, y], axis=1), 0
    else:
        root = sample.note
        # The second drum resonates higher during a roll than on a single hit.
        # Use the measured pitch for playback while retaining the SFZ key ranges.
        if part == "roll" and root == 46:
            root = 47.60 if sample.layer == 5 else 47.47
        elif part == "timpani":
            root = {42: 41.67, 46: 46.68, 49: 49.38, 52: 52.15, 54: 54.47}[root]
        ratio = 2**((root-note.pitch-note.cents/100)/12)
        seconds = max(2, int(np.ceil((note.duration + 1.2)/ratio)))
        x, lead = recording(part, sample, seconds)
        need = int((length + release*SR)/ratio) + lead
        if not transient and need > int(.87*len(x)):
            x = rearticulate(x, int(need/.87))
        frac = Fraction(ratio).limit_denominator(1200)
        x = signal.resample_poly(x[:need+64], frac.numerator, frac.denominator, axis=0)
        lead = round(lead*ratio)
        # A softer contact on the same close piano, wire or metal recording.
        if part in ("piano", "harp", "psaltery", "brake", "anvil", "wood"):
            x = filtered(x, 2300 + 10300*note.tone, "lowpass")
        elif part == "wire":
            # A hard bow on the short psaltery strings can whistle above the
            # rest of the orchestra. Leave the scraped onset and body audible.
            x = filtered(x, 3850, "lowpass")
        elif family(part) in ("horn", "trombone", "violin", "oboe"):
            x = filtered(x, 4200 + 9200*note.tone, "lowpass")
    x = x[:lead + length + round(release*SR)]
    n = len(x)
    if len(note.phrase) > 1:
        marks = lead + np.linspace(0, min(length, n-lead), len(note.phrase))
        movement = np.interp(np.arange(n), marks, note.phrase).astype("f")
        x *= amplitude(movement)[:, None]
    attack = min(n//3, 42 if transient else 460)
    x[:attack] *= np.linspace(0, 1, attack, dtype="f")[:, None]
    count = min(n//2, round(release*SR))
    x[-count:] *= np.cos(np.linspace(0, np.pi/2, count, dtype="f"))[:, None]**2
    pan = np.array([1-note.pan, 1+note.pan], dtype="f")
    x *= np.sqrt(pan) * amplitude(note.db)
    return round(note.time*SR) - lead, x


class Score:
    def __init__(self, index, tempo, tail=4):
        self.index = index
        self.rng = np.random.default_rng(4170+index)
        beats, bpm = np.array(tempo).T
        self.grid = np.linspace(0, beats[-1], int(beats[-1]*240)+1)
        self.times = integrate.cumulative_trapezoid(
            60/np.interp(self.grid, beats, bpm), self.grid, initial=0) + .32
        self.frames = round((self.times[-1]+tail)*10)*4410
        self.notes = []

    def time(self, beat):
        return float(np.interp(beat, self.grid, self.times))

    def play(self, part, beat, pitch, beats, db, tone=.4, shape=(), *,
             pan=None, delay=0, cents=0, alternate=False):
        assert beat >= 0 and beat+beats <= self.grid[-1]+.001, (part, beat, beats)
        assert 0 <= tone <= 1 and beats > 0
        group = family(part)
        if pan is None:
            pan = SEATS[group][0]
        t, until = self.time(beat), self.time(beat+beats)
        tight = part != group or part in HIT
        if not shape and not tight:
            shape = (-2.2, 0, -.6, -2.5)
        rng = self.rng
        jitter = rng.normal(0, .007 if tight else .014)
        if group not in ("pedal", "piano", "psaltery", "bowed", "grand", "organ", "pipes", "great"):
            cents += rng.normal(0, 2.2 if tight else 1.65)
        if group == "harp":
            cents += 7
        self.notes.append(Note(part, t+delay+jitter, until-t, pitch, db+rng.normal(0, .48),
                               tone, shape, pan, cents, alternate))

    def prepare(self, fetch):
        bank = get_bank(fetch, grand=any(n.part == "grand" for n in self.notes))
        counts, events = Counter(), []
        for note in sorted(self.notes, key=lambda n: n.time):
            part = note.part
            sample = None
            if part != "pedal":
                key = part, note.pitch
                sample = select(bank[part], note.pitch, note.tone, counts[key], note.alternate)
                counts[key] += 1
            events.append((note, sample))
        ensure_samples((s for _, s in events if s), fetch)
        return events

    def orchestra(self, fetch):
        events = self.prepare(fetch)
        for stem in STEMS:
            group = [(note, sample) for note, sample in events if section(note.part) == stem]
            yield stem, *self.perform_group(group)

    def perform_group(self, group):
        dry = np.zeros((self.frames, 2), dtype="f")
        send = np.zeros_like(dry)
        for note, sample in group:
            offset, x = perform(note, sample)
            if offset < 0:
                x, offset = x[-offset:], 0
            dest = slice(offset, offset+len(x))
            dry[dest] += x
            send[dest] += x*SEATS[family(note.part)][1]
        recording.cache_clear()
        return dry, send

"""Stereo scoring stage, bass management and a linked, look-ahead master."""
from pathlib import Path
import tempfile

import numpy as np
from scipy import ndimage, signal

from trailer_score import loudness
from .performance import SR, STEMS, amplitude, filtered, sf


RIDES = [
    [(0, 3.2), (16, 2.1), (36, 2.4), (48, 1), (74, 1), (80, 2.3), (96, 0),
     (128, 0), (133, 2), (138, 3.4), (144, 3.4)],
    [(0, 2.4), (12, 1.6), (36, 0), (76, 0), (80, 3.2), (94, 2.5), (110, 0),
     (128, 0), (176, 0), (187, 2), (196, 2)],
    [(0, 1.7), (16, 1), (36, 1), (48, 2), (58, 1.4), (72, .25), (80, -.6),
     (90, 0), (96, 1), (108, 1.8), (120, 1.8)],
    [(0, 2.7), (12, 2.1), (16, 1.5), (34, 1.1), (48, .4), (68, 0),
     (72, -.6), (94, -.6), (96, .6), (102, 2.2), (111, 2.5), (120, .4)],
]


def fader(x, score):
    marks = [(round(score.time(t)*SR), db) for t, db in RIDES[score.index]]
    for (a, low), (b, high) in zip([(0, marks[0][1])]+marks, marks+[(len(x), marks[-1][1])]):
        x[a:b] *= amplitude(np.linspace(low, high, b-a, endpoint=False, dtype="f"))[:, None]


def hall(dry, send, seconds, seed):
    """A single space shared by the desks. Different wall delays on each side."""
    rng = np.random.default_rng(seed)
    room = filtered(send, 112)
    del send
    for side in range(2):
        for delay, level, cross in ((.019, .39, 0), (.032, .30, 1), (.044, -.21, 0),
                                    (.061, .20, 1), (.073, .12, 0), (.092, -.11, 1)):
            n = round((delay + rng.uniform(-.003, .003))*SR)
            dry[n:, side] += level * room[:-n, side ^ cross]
        # The ceiling absorbs top end faster than the long, low return.
        t = np.arange(round(SR*seconds*1.13), dtype="f") / SR
        diffuse = np.zeros_like(t)
        for low, high, rt in ((115, 550, 1.08), (550, 3500, .87), (3500, 11700, .54)):
            noise = rng.standard_normal(len(t), dtype="f")
            band = filtered(noise, [low, high], "bandpass")
            diffuse += band*np.exp(-6.91*t/(rt*seconds))
        diffuse *= 1-np.exp(-t/.039)
        diffuse *= .77 / np.linalg.norm(diffuse)
        ir = np.pad(diffuse, (round(.037*SR), 0))
        feed = room[:, side]*.83 + room[:, 1-side]*.42
        dry[:, side] += signal.oaconvolve(feed, ir, mode="full")[:len(dry)]
    return dry


def tone(x):
    x = filtered(x, 26)
    # Keep the sub centered. The filter is zero phase to retain impact in mono.
    lowpass = signal.butter(2, 107, btype="lowpass", fs=SR, output="sos").astype("f")
    sub_side = signal.sosfiltfilt(lowpass, (x[:, 0]-x[:, 1])*.5)
    x[:, 0] -= sub_side
    x[:, 1] += sub_side
    del sub_side
    for ch in range(2):
        y = x[:, ch]
        y -= filtered(y, (200, 465), "bandpass", 1)*.12
        y += filtered(y, 3700, "highpass", 1)*.22
    x[:900] *= np.linspace(0, 1, 900, dtype="f")[:, None]
    x[-SR:] *= np.linspace(1, 0, SR, dtype="f")[:, None]**2
    return x


def master(x, target):
    gain = np.full(len(x), amplitude(target-loudness(x)), dtype="f")
    x *= gain[:, None]
    # Shape the loudest passages only. Both channels ride the same gain curve.
    power = ndimage.uniform_filter1d((x[:, 0]**2 + x[:, 1]**2)*.5, 9703)
    over = np.maximum(10*np.log10(np.maximum(power, 1.e-10))-(target+1.8), 0)
    ride = amplitude(-.27*ndimage.uniform_filter1d(over, 7409))
    gain *= ride
    x *= ride[:, None]
    del power, over, ride
    for _ in range(2):
        normal = amplitude(target-loudness(x))
        x *= normal
        gain *= normal
        peak = ndimage.maximum_filter1d(np.maximum(abs(x[:, 0]), abs(x[:, 1])), 2571)
        limit = np.minimum(1, .786 / np.maximum(peak, 1.e-6))
        reduction = ndimage.uniform_filter1d(limit, 2161)
        x *= reduction[:, None]
        gain *= reduction
        del peak, limit, reduction
    if not np.isfinite(x).all() or abs(x).max() > .787:
        raise ValueError("Mastering check failed")
    # Allow 1.2 seconds of ambience after the last block above -74 dBFS.
    rms2 = np.mean(x.reshape(-1, 8820)**2, axis=1)
    end = (np.flatnonzero(rms2 > 10**-7.4)[-1]+13)*4410
    gain = gain[:end]
    gain[-SR:] *= np.linspace(1, 0, SR, dtype="f")**2
    return gain


def render(score, fetch, stems=None, *, stage=None, target=None):
    # All sections use the same linear room and the same gain history. Keep
    # intermediate floats off the heap, then quantize once at the stem outputs.
    with tempfile.TemporaryDirectory(prefix="torrid-score-") as temp:
        folder = Path(temp)
        total = np.zeros((score.frames, 2), dtype="f")
        for stem, dry, send in score.orchestra(fetch):
            if stage is None:
                hall(dry, send, (3.5, 2.6, 3.0)[score.index], 3761+score.index)
                fader(dry, score)
                group = tone(dry)
            else:
                group = stage(dry, send, stem, score)
            del dry, send
            total += group
            np.save(folder/stem, group, allow_pickle=False)
            del group
        if target is None:
            target = (-16.8, -15.8, -18.3)[score.index]
        gain = master(total, target)
        del total
        if stems:
            stems.mkdir(parents=True, exist_ok=True)
        mix = np.zeros((len(gain), 2), dtype="int32")
        for stem in STEMS:
            x = np.load(folder/(stem+".npy"), allow_pickle=False)[:len(gain)]
            x *= gain[:, None]
            if np.max(abs(x)) >= .999:
                raise ValueError(f"Check headroom on {stem}")
            pcm = np.rint(x*8388608).astype("int32")
            del x
            mix += pcm
            if stems:
                sf.write(stems/(stem+".flac"), pcm << 8, SR, subtype="PCM_24")
        if np.max(abs(mix)) >= 8388608:
            raise ValueError("Clipping after summing stems")
        return mix.astype("f") / 8388608

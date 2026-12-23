"""Stem automation and mastering for The Measure of Rain, game edition."""
import numpy as np
from scipy import ndimage, signal

from .mix import fader, hall
from .performance import SR, STEMS, amplitude, filtered


# The table follows score IDs. The Vault (ID 3) precedes the coda (ID 2) on the record.
LEVELS = (-16.7, -15.9, -18.3, -17.8)
TRIMS = ((-.55, -.75, -.5, 1.7, -.35),
         (-.25, -.25, -1.1, 1.8, -.65),
         (-.8, -.2, -.1, 1.15, -.7),
         (-.2, -.35, -.7, 1.25, -.8))
# Bell centre, Q, gain in dB. Filter both sides together.
EQ = (((281, .84, -1.4), (3100, 1.1, -1.25), (8350, .65, 2.1)),
      ((183, .8, -1.6), (1560, .85, .8), (6450, .7, 2.3)),
      ((348, .9, -1.9), (720, 1.35, -.9), (2340, .78, 1.5), (6890, .7, 2.5)),
      ((215, .8, -1.35), (2930, .85, .65), (8240, .61, 1.45)),
      ((79, .82, -1.05), (244, .81, -1.8), (2270, 1.2, 1.3), (9800, .72, 1.8)))


def bell(freq, q, db):
    a = 10**(db/40)
    w = 2*np.pi*freq/SR
    b = np.sin(w)/(2*q)
    k = -2*np.cos(w)
    return np.array([1+b*a, k, 1-b*a, 1+b/a, k, 1-b/a]) / (1+b/a)


def envelope(x, seconds):
    p = np.mean(x*x, axis=1)
    return np.sqrt(np.maximum(ndimage.uniform_filter1d(p, round(seconds*SR)), 1.e-10))


def control(x, band, threshold, amount):
    # Phase-aligned parallel reduction. Only the energy over the desk's
    # threshold moves. Use the same control for L and R to avoid image shifts.
    filt = signal.butter(2, band, btype="bandpass", fs=SR, output="sos")
    y = signal.sosfiltfilt(filt.astype("f"), x, axis=0)
    gain = np.minimum(1, threshold/envelope(y, .094)) ** amount
    x += y*(ndimage.uniform_filter1d(gain, round(.049*SR))-1)[:, None]


def stage(dry, send, stem, score):
    i, j = score.index, STEMS.index(stem)
    # The metal and strings bloom after their attacks, the bass drum stays close.
    send *= (1.06, .81, .93, .95, .76)[j] * (1.02, .91, .95, 1.18)[i]
    if j in (1, 4):
        fast, slow = envelope(dry, .013), envelope(dry, .156)
        dry *= (1+.105*np.clip((fast-slow)/(slow+.4), 0, 1))[:, None]
        del fast, slow
    hall(dry, send, (3.64, 2.77, 3.04, 4.83)[i], 3761+i)
    x = filtered(dry, (31, 35, 36, 31, 24)[j])
    x = signal.sosfilt(np.array([bell(*item) for item in EQ[j]], dtype="f"), x, axis=0)
    if j == 0:
        control(x, (2180, 4720), .36, .32)
    if j == 2:
        control(x, (412, 1050), 1.19, .28)
    if j == 4:
        control(x, (24, 83), 1.83, .31)
        # Parallel, band-limited low overtones carry drum attacks on small speakers.
        sub = filtered(x.mean(axis=1), 112, "lowpass")
        x += (.095*filtered(2*np.tanh(.73*sub)-1.46*sub, 100))[:, None]
    # Clear space at the centre. Bring the bass gradually to mono below 115 Hz.
    side = (x[:, 0]-x[:, 1])*.5
    lowpass = signal.butter(2, 115, btype="lowpass", fs=SR, output="sos").astype("f")
    width = (1.085, 1.045, 1.04, 1.08, .98)[j]
    change = (width-1)*side - width*signal.sosfiltfilt(lowpass, side)
    x[:, 0] += change
    x[:, 1] -= change
    x *= amplitude(TRIMS[i][j])
    fader(x, score)
    # Hand rides follow the individual phrases, not a broadband compressor.
    marks = {
        (0, 2): [(0, .6), (31, .7), (47, 0), (95, 0), (96, -.7), (128, 0)],
        (0, 3): [(0, 1), (14, 1), (22, 0), (94, 0), (96, -.8), (128, -.4), (132, 1)],
        (1, 0): [(0, 0), (45, 0), (48, .9), (76, 1), (83, 0), (127, .3), (176, 0)],
        (1, 3): [(0, 0), (76, 0), (80, 1.2), (95, 1.2), (108, 0)],
        (2, 2): [(0, .65), (23, .65), (36, 0), (84, -.55), (94, 0), (108, .5)],
        (3, 2): [(0, 0), (16, 1.35), (44, .8), (67, 0), (72, -.8), (96, 0)],
        (3, 4): [(0, -.3), (46, -.3), (51, .5), (70, .5), (72, -.4), (92, 0)],
    }.get((i, j), ())
    if marks:
        samples = [round(score.time(t)*SR) for t, _ in marks]
        db = np.interp(np.arange(len(x)), samples, [v for _, v in marks])
        x *= amplitude(db.astype("f"))[:, None]
    x[:900] *= np.linspace(0, 1, 900, dtype="f")[:, None]
    x[-SR:] *= np.linspace(1, 0, SR, dtype="f")[:, None]**2
    return x

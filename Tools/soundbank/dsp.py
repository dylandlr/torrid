"""Cut, clean and master. Pure functions on 48 kHz float stereo."""
import subprocess
import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, istft, sosfilt, sosfiltfilt, stft
import recipe as K

R, H = 48000, 240
SUB = butter(2, 70, 'hp', fs=R, output='sos')
EAR = np.vstack([butter(2, 90, 'hp', fs=R, output='sos')])
db = lambda v: 20 * np.log10(v + 1e-9)


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(R), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, 'f4').reshape(-1, 2).astype('f8')


def env(x, w=5):
    y = sosfiltfilt(SUB, x, axis=0)
    n = len(y) // H
    return 10 * np.log10(uniform_filter1d((y[:n * H] ** 2).mean(1).reshape(n, H).mean(1), w) + 1e-11)


def events(x, gap, rel=30):
    """Events split at silences: (start, end, touches an edge of the clip), noise floor, top."""
    e = env(x)
    top, floor = np.percentile(e, 99.7), np.percentile(e, 10)
    on = np.flatnonzero(e > max(top - rel, floor + 8))
    if not len(on):
        return [], floor, top
    b = np.flatnonzero(np.diff(on) > gap * R / H)
    s, t = np.r_[on[0], on[b + 1]], np.r_[on[b], on[-1]]
    pk = np.array([e[a:c + 1].max() for a, c in zip(s, t)])
    keep = pk > top - 20
    s, t, pk = s[keep], t[keep], pk[keep]
    out = []
    for i, (a, c) in enumerate(zip(s, t)):
        lo = t[i - 1] + 2 if i else 0
        hi = s[i + 1] - 3 if i + 1 < len(s) else len(e) - 1
        lim, a0 = max(floor + 4, pk[i] - 50), a
        while a > lo and e[a - 1] > lim and a0 - a < 20:
            a -= 1
        while c < hi and e[c] > lim:
            c += 1
        edge = bool((a <= 1 and e[0] > floor + 15) or (c >= len(e) - 3 and e[-6:-2].mean() > floor + 12))
        out.append((max(0, a * H - H), min(len(x), (c + 3) * H), edge))
    return out, floor, top


def clean(x, floor, top, most=14):
    """Turn the clip's own steady noise down, by at most `most` dB, using its quietest tenth as the profile."""
    if top - floor < 25:
        return x
    _, _, Z = stft(x.T, R, nperseg=2048, noverlap=1536)
    M = np.abs(Z)
    noise = np.percentile(M, 12, axis=-1, keepdims=True) * 2.2
    g = np.sqrt(np.clip(1 - (noise / (M + 1e-9)) ** 2, 0, 1)).min(0, keepdims=True)
    g = uniform_filter1d(uniform_filter1d(maximum_filter1d(g, 5, axis=-1), 3, axis=-1), 5, axis=1)
    y = istft(Z * np.maximum(g, 10 ** (-most / 20)), R, nperseg=2048, noverlap=1536)[1].T
    return np.pad(y, ((0, max(0, len(x) - len(y))), (0, 0)))[:len(x)]


def loud(x, win=.1):
    """Loudest tenth of a second, below which the ear hears little."""
    p = (sosfilt(EAR, x, axis=0) ** 2).mean(1)
    return 10 * np.log10(uniform_filter1d(p, max(1, min(len(p), int(win * R)))).max() + 1e-12)


def limit(x, ceiling):
    c = 10 ** (ceiling / 20)
    p = np.abs(x).max(1)
    w = int(.004 * R)
    g = np.minimum(1, c / (maximum_filter1d(p, 2 * w + 1) + 1e-9))
    g = uniform_filter1d(g, w)
    return np.clip(x * g[:, None], -c, c)


def bands(x, name):
    y = sosfiltfilt(butter(2, K.get('HP', name, 40), 'hp', fs=R, output='sos'), x, axis=0)
    lp = K.get('LP', name)
    return sosfiltfilt(butter(1, lp, 'lp', fs=R, output='sos'), y, axis=0) if lp else y


def mono(x, name):
    return x if name.startswith(K.STEREO) else np.repeat(x.mean(1, keepdims=True), 2, 1)


def shot(x, a, b, name, target=-18, ceiling=-2.5):
    """One mastered take from x[a:b]. The attack sits at the very start, so it lands on the animation's frame."""
    pad = int(.05 * R)
    lo = max(0, a - pad)
    y = mono(bands(x[lo:min(len(x), b + pad)], name), name)[a - lo:][:b - a]
    e = env(np.pad(y, ((H * 4, H * 4), (0, 0))), 3)[4:-4]
    on = np.flatnonzero(e > e.max() - 34)
    first = np.flatnonzero(e > e.max() - 16)[0] if name.startswith(K.SNAP) else on[0]
    y = y[max(0, first * H - int(.006 * R)):min(len(y), (on[-1] + 14) * H)].copy()
    f, r = min(96, len(y) // 8), min(int((.25 if len(y) > 3 * R else .04) * R), len(y) // 3)
    y[:f] *= np.linspace(0, 1, f)[:, None]
    y[-r:] *= (np.cos(np.linspace(0, np.pi, r))[:, None] + 1) / 2
    g = target - loud(y)
    g = min(g, ceiling + 5 - db(np.abs(y).max()))       # never more than 5 dB of limiting
    return limit(y * 10 ** (g / 20), ceiling)


def loop(x, name, target=-25, ceiling=-3):
    """A seamless loop: the end of the usable part fades into its start, at the point where the two match best."""
    y = mono(bands(x, name), name)
    a, b = K.PART.get(name, (0, len(y) / R))
    part = (a, b) != (0, len(y) / R)
    y = y[int(a * R):int(b * R)]
    c = int((1.2 if part else .05) * R)
    if part:
        e = env(y, 9)
        w = int(1.2 * R / H)
        ref = e[:w] - e[:w].mean()
        best = max(range(len(e) - w, max(w, len(e) - 4 * w), -1), key=lambda i: float(np.dot(ref, e[i:i + w] - e[i:i + w].mean())) - 2 * abs(e[i:i + w].mean() - e[:w].mean()))
        y = y[:best * H + c]
    t = np.linspace(0, np.pi / 2, c)[:, None]
    z = y[:-c].copy()
    z[:c] = y[:c] * np.sin(t) + y[-c:] * np.cos(t)
    z -= z.mean(0)
    g = target - 10 * np.log10((sosfilt(EAR, z, axis=0) ** 2).mean() + 1e-12)
    g = min(g, ceiling + 14 - db(np.abs(z).max()))
    # Wrap the limiter round the seam too.
    p = int(.1 * R)
    return limit(np.concatenate([z[-p:], z, z[:p]]) * 10 ** (g / 20), ceiling)[p:-p]

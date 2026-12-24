"""Make the Dryhands' voice and spring sounds from the raw ElevenLabs takes.

  python Tools/winder_voice.py RAW_FOLDER OUT_FOLDER          numpy, scipy, pyworld, ffmpeg

RAW_FOLDER holds lines/<Hello1..9|Stop1..3|Wake1..4>.mp3 and raw/<wind|down|wake>_<n>.mp3. Every prompt and setting is in
Docs/Winders/Voice.md. Out come DH_*.wav as the game reads them: 44.1 kHz, 16 bit, stereo, 44 byte header.

A Dryhand has no throat. A bellows blows eleven brass reeds, a cam picks the reed, and the jaw shapes it. So a syllable sits
on one fixed note and steps to the next, the breath is a valve, and the whole thing comes through a small horn.
"""
import subprocess, sys
from pathlib import Path
import numpy as np
from scipy.signal import butter, lfilter, sosfilt, sosfiltfilt, iirpeak

SR = 44100
REEDS = 110*2**(np.array([-7, -5, -3, 0, 2, 4, 7])/12)       # the notes this maker cut
rng = np.random.default_rng(1906)
band = lambda x, lo, hi, n=2: sosfilt(butter(n, [lo, hi], 'band', fs=SR, output='sos'), x)
low = lambda x, f, n=2: sosfilt(butter(n, f, 'low', fs=SR, output='sos'), x)
high = lambda x, f, n=2: sosfilt(butter(n, f, 'high', fs=SR, output='sos'), x)
ease = lambda a, b, t: (lambda q: q*q*(3-2*q))(np.clip((t-a)/(b-a), 0, 1))


def read(path):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f64le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, 'f8').copy()


def write(path, x, peak=None, loud=None):
    if loud: 
        e = np.sqrt(np.convolve(x*x, np.ones(2205)/2205, 'same')); on = e > e.max()*.1; x = x*loud/np.sqrt((x[on]**2).mean())
        x = np.tanh(x*1.15)/1.15
    if peak: x = x*peak/np.abs(x).max()
    x = np.clip(x, -.96, .96); x[-441:] *= np.linspace(1, 0, 441); q = np.repeat(np.int16(np.round(x*32767))[:, None], 2, 1).astype('<i2').tobytes()
    import struct
    Path(path).write_bytes(b'RIFF'+struct.pack('<I', 36+len(q))+b'WAVEfmt '+struct.pack('<IHHIIHH', 16, 1, 2, SR, SR*4, 4, 16)+b'data'+struct.pack('<I', len(q))+q)


def put(bed, x, at, gain=1.):
    i = int(at*SR); n = min(len(x), len(bed)-i)
    if n > 0: bed[i:i+n] += gain*x[:n]


def ring(modes, t60, n):
    t = np.arange(int(n*SR))/SR
    return sum(a*np.sin(2*np.pi*f*t+p)*np.exp(-6.9*t/(t60*(300/f)**.35)) for f, a, p in modes)


def ticks(raw):
    """Single teeth, cut from the ratchet takes at their sharpest moments."""
    out = []
    for f in sorted(raw.glob('wind_*.mp3')):
        x = read(f); e = np.convolve(np.abs(x), np.ones(88)/88, 'same'); last = -SR
        for i in np.argsort(-e)[::50]:
            if len(out) >= 14 or e[i] < .35*e.max(): break
            if any(abs(i-j) < 4000 and f == g for j, g, _ in out): continue
            a = max(0, i-220); s = x[a:a+3300].copy()
            if len(s) == 3300: out.append((i, f, s/np.abs(s).max()*np.r_[np.linspace(0, 1, 60), np.exp(-np.arange(3240)/900)]))
    return [s for *_, s in out]


def tooth(cuts, k, pitch=1., weight=1.):
    """One tooth: the recorded click for its edge, and the wheel's own dull ring under it."""
    c = cuts[k % len(cuts)]; n = int(len(c)/pitch); c = np.interp(np.arange(n)*pitch, np.arange(len(c)), c)
    body = ring([(410*pitch, .5, 0), (980*pitch, .34, 1), (2310*pitch, .16, 2)], .09, .16)
    x = np.zeros(int(.16*SR)); put(x, low(c, 7500), 0, .55); put(x, body, .003, .5*weight); return x


def clunk(raw, pitch=1.):
    x = read(raw/'down_2.mp3'); a = int(9.85*SR); s = x[a:a+int(.6*SR)]; i = np.argmax(np.abs(s)); s = s[max(0, i-300):][:int(.35*SR)]; s = s/np.abs(s).max()
    y = np.zeros(int(.5*SR)); put(y, s*np.exp(-np.arange(len(s))/5200), 0, .6)
    put(y, ring([(78*pitch, 1, 0), (143*pitch, .6, .4), (322*pitch, .3, 1), (870*pitch, .12, 2)], .22, .5), .002, .8); return y


def lamp(t, power):
    """The wire in the eyes: a thin mains-like hum that follows how bright it is."""
    f = 96+24*np.clip(power, 0, 1.6); ph = 2*np.pi*np.cumsum(f)/SR
    return power*(.5*np.sin(ph)+.3*np.sin(2*ph+.4)+.22*np.sin(5*ph)+.1*np.sin(11*ph+1)+.03*np.sin(33*ph))


def strain(raw, n, shift=1.):
    """The mainspring taking load: the low groan of the run-down take, slowed."""
    x = read(raw/'down_2.mp3')[int(1.4*SR):int(8*SR)]; x = band(x, 90, 1400); i = np.arange(int(n*SR))*.62*shift; y = np.interp(i, np.arange(len(x)), x)
    return y/np.abs(y).max()


def spring_sounds(raw, out):
    sys.path.insert(0, str(Path(__file__).parent)); from winder_spring import spring
    look, C = spring(), spring().const; cuts = ticks(raw); print('teeth cut from the takes:', len(cuts))
    curve = lambda s, n, k: np.interp(np.arange(int(n*SR))/SR, np.arange(0, n, .004), [look(s, t)[k] for t in np.arange(0, n, .004)])
    for v in range(3):                                     # one turn of the wrist
        x = np.zeros(int(1.0*SR)); t = np.arange(len(x))/SR
        for i in range(6): put(x, tooth(cuts, 5*v+i, .92+.022*i+.03*v, 1.2), .05+.61*(i+.5)/6, .72+.05*i)
        x += .30*strain(raw, 1., 1+.12*v)*ease(.02, .5, t)*(1-ease(.6, .74, t)); put(x, tooth(cuts, 9+v, .7, 1.6), .755, .8)
        write(out/f'DH_Wind{v+1}.wav', x, peak=.62)
    n = C['StopTime']+.7; x = np.zeros(int(n*SR)); t = np.arange(len(x))/SR
    for i in range(C['StopTicks']): put(x, tooth(cuts, i, 1.02-.30*i/12, 1+.5*i/12), C['stop'][i], .55+.02*i)
    x += .075*low(lamp(t, curve('stopping', n, 'glow')), 3000)+.25*strain(raw, n, .8)*ease(.5, 2., t)*(1-ease(2.7, 3.1, t))
    for a in 1.28, 1.7, 2.1: put(x, tooth(cuts, int(a*10), .6, 1.4), a, .35)
    put(x, clunk(raw), 3.05, .95); put(x, clunk(raw, 1.4), 3.13, .4); write(out/'DH_Stop.wav', high(x, 120, 2), peak=.70)
    n = C['WakeTime']+.5; x = np.zeros(int(n*SR)); t = np.arange(len(x))/SR; put(x, clunk(raw, 1.5), .02, .7)
    for i in range(16): put(x, tooth(cuts, i, .72+.024*i), C['wake'][i], .38+.012*i)
    x += .09*low(lamp(t, curve('waking', n, 'glow')), 4200)*(1-ease(2.7, 3.5, t))
    for a in .42, .68, .92: put(x, ring([(3150, .6, 0), (5270, .4, 1), (7900, .2, 2)], .5, .4), a, .16)
    for a, p in ((.3, 1.6), (.78, 1.5), (1.22, 1.35), (1.12, .8), (1.42, .75), (1.74, .7)): put(x, tooth(cuts, int(a*20), p, 1.3), a, .5)
    gust = band(rng.normal(size=len(x)), 500, 3800)*ease(1.75, 1.95, t)*(1-ease(2.05, 2.3, t)); chord = sum(np.sign(np.sin(2*np.pi*f*t))*.2 for f in REEDS[[1, 3, 6]])
    x += .10*gust+.13*horn(chord*ease(1.92, 1.98, t)*(1-ease(2.08, 2.2, t))); write(out/'DH_Wake.wav', high(x, 120, 2), peak=.66)
    x = np.zeros(int(.2*SR)); put(x, tooth(cuts, 2, 1.7, .5), .0, .8); put(x, tooth(cuts, 4, 1.45, .7), .07, .6); write(out/'DH_Lid.wav', x, peak=.35)
    for v in range(3): write(out/f'DH_Tick{v+1}.wav', tooth(cuts, 3*v+1, .96+.05*v, 1.), peak=.40)
    return cuts


def horn(x):
    """A palm-wide brass horn: nothing under 220 Hz, two honks, a short ring off the wall of the head."""
    x = low(high(x, 210, 3), 6800, 3); y = x.copy()
    for f, q, g in ((760, 4, .55), (1650, 5, .5), (2900, 6, .35)): b, a = iirpeak(f, q, fs=SR); y += g*lfilter(b, a, x)
    d1, d2 = int(.0031*SR), int(.0047*SR); a = np.zeros(d2+1); a[0] = 1; a[d1] = -.24; a[d2] = -.17; y = lfilter([1], a, y)
    return np.tanh(1.5*y/np.abs(y).max())/1.5


def speak(x, tempo=1., sink=False):
    """One line through the reeds. 'sink' runs it down with the spring: pitch and pace fall together."""
    import pyworld as pw
    e = np.convolve(np.abs(x), np.ones(441)/441, 'same'); on = np.where(e > .008*np.abs(x).max())[0]; x = x[max(0, on[0]-1800):on[-1]+3500]
    f, t = pw.harvest(x, SR, f0_floor=55., f0_ceil=380.); f = pw.stonemask(x, f, t, SR); sp, ap = pw.cheaptrick(x, f, t, SR), pw.d4c(x, f, t, SR)
    v = f > 0; notes = f.copy(); edge = np.flatnonzero(np.diff(np.r_[0, v, 0])); mid = np.median(f[v])
    level = np.convolve(sp.sum(1), np.ones(9)/9, 'same')
    for a, b in zip(edge[::2], edge[1::2]):
        # split long voiced runs at the dips between syllables, then give each piece one reed
        cut = [a]+[i for i in range(a+14, b-14) if level[i] == level[i-14:i+15].min()]+[b]
        for p, q in zip(cut, cut[1:]):
            want = 110*(np.median(f[p:q])/mid)**.55; k = REEDS[np.argmin(np.abs(np.log(REEDS/want)))]
            notes[p:q] = k*(1-.05*np.exp(-np.arange(q-p)/3.))*(1+.004*np.sin(np.arange(q-p)*.9))      # the tongue of the reed settles
    ap = np.clip(ap, 1e-4, .82); y = pw.synthesize(notes, sp, ap, SR, 5./tempo)
    half = pw.synthesize(notes/2, sp, ap, SR, 5./tempo); y = y+.42*half
    if sink:
        n = len(y)/SR; until = min(3.2, n*1.2); lo, hi = .15, 1.                   # solve for how slow the spring gets by the end
        def path(r): u = np.linspace(0, 1, 4000); rate = 1-(1-r)*ease(.45, 1., u); return np.r_[0, np.cumsum(n/3999/((rate[1:]+rate[:-1])/2))]
        for _ in range(40): r = (lo+hi)/2; lo, hi = (r, hi) if path(r)[-1] > until else (lo, r)
        T = path(r); src = np.interp(np.arange(int(T[-1]*SR))/SR, T, np.linspace(0, len(y)-1, 4000)); y = np.interp(src, np.arange(len(y)), y); print('   ends at', round(r, 2), 'of its pace,', round(T[-1], 2), 's')
    # A reed is either sounding or not: lift the quiet syllables towards the loud ones, but not the silences.
    e = np.sqrt(np.convolve(y*y, np.hanning(3087)/np.hanning(3087).sum(), 'same')); e /= np.percentile(e, 98); y = y*np.clip(np.maximum(e, 1e-4)**-.62, .8, 7)*ease(.006, .03, e)
    t = np.arange(len(y))/SR; y = horn(y)*(1+.10*np.sign(np.sin(2*np.pi*31*t))*np.exp(-((t*31) % 1)*4))
    env = np.convolve(np.abs(y), np.ones(1323)/1323, 'same'); y += .05*band(rng.normal(size=len(y)), 900, 5200)*np.clip(env*6, 0, 1)      # leaking bellows
    return y


if __name__ == '__main__':
    src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); cuts = spring_sounds(src/'raw', out)
    for f in sorted((src/'lines').glob('*.mp3')):
        stop = f.stem.startswith('Stop'); y = speak(read(f), 1.1 if stop else 1.06, stop); x = np.zeros(len(y)+int(.25*SR)); put(x, y/np.abs(y).max(), .07)
        put(x, tooth(cuts, 1, 1.3, .6), 0, .16); put(x, tooth(cuts, 3, 1.05, .8), len(y)/SR+.08, .13)      # the valve opens and shuts
        for a in np.arange(.3, len(y)/SR, .5): put(x, tooth(cuts, int(a*4), .95 if int(a*2) % 2 else 1.08, .6), a, .045)
        write(out/f'DH_{f.stem}.wav', x, loud=.14); print(f.stem, round(len(x)/SR, 2), 's')

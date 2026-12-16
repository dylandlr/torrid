"""Render TORRID music and sound design. Requires NumPy and SciPy.

    python Tools/score.py                  # All assets
    python Tools/score.py Step Eclipse     # Selected sounds
    python Tools/score.py --verify         # Inspect existing exports

All sounds originate here, including the hall impulse response.
"""
from pathlib import Path
import argparse
import wave

import numpy as np
from scipy import signal
from scipy.interpolate import CubicSpline
from scipy.io import wavfile

HZ = 44100
TAU = 2 * np.pi
OUT = Path(__file__).resolve().parents[1] / "Content" / "AudioSource"
DURATIONS = dict(Eclipse=96, Select=.38, Step=.52, Chime=2.25, Reveal=3.4,
                 Gate=3.9, Pulse=2.6, End=10)
rng = np.random.default_rng()


def clock(seconds):
    return np.arange(round(seconds * HZ), dtype=np.float32) / HZ


def freq(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def window(t, attack, release):
    """Raised-cosine edges with silent first and last samples."""
    a = np.minimum(t / attack, (t[-1] - t) / release)
    return .5 - .5 * np.cos(np.pi * np.minimum(1, a))


def band(x, lo, hi):
    sos = signal.butter(2, [lo, hi], fs=HZ, btype='bandpass', output='sos')
    return signal.sosfilt(sos.astype('f'), x)


def noise(t, lo, hi):
    x = band(rng.standard_normal(len(t), dtype=np.float32), lo, hi)
    return x / x.std()


def phase(hz):
    return (TAU/HZ * np.cumsum(hz, dtype=np.float64)).astype('f')


def drift(t, seconds):
    """Smooth independent deviations in airflow, bow pressure or tension."""
    n = max(2, round(t[-1] / seconds))
    return CubicSpline(np.linspace(0,t[-1],n+1), rng.standard_normal(n+1))(t).astype('f')


class Room:
    def __init__(self, seconds, loop=False):
        self.length = round(seconds * HZ)
        self.dry = np.zeros((self.length, 2), 'f')
        self.send = np.zeros_like(self.dry)
        self.loop = loop

    def mix(self, bus, start, x):
        if self.loop:
            start %= self.length
        count = min(len(x), self.length - start)
        if count > 0:
            bus[start:start+count] += x[:count]
        if self.loop and count < len(x):
            bus[:len(x)-count] += x[count:]

    def play(self, seconds, x, volume=1, pan=0, wet=.38):
        start = round(seconds * HZ)
        stereo = x[:, None] * (volume * np.sqrt([1-pan, 1+pan])).astype('f')
        self.mix(self.dry, start, stereo)
        if wet:
            self.mix(self.send, start, stereo * wet)

    def render(self, decay):
        # Stone gallery with a long, warm diffuse tail. Fold past the loop
        # boundary so the first downbeat hears the preceding cadence.
        for side in range(2):
            t = clock(decay * 1.35)
            ir = (noise(t, 120, 2800) * np.exp(-6.91*t/decay)
                  + noise(t, 2500, 7400) * .64 * np.exp(-12*t/decay))
            ir *= window(np.maximum(t-.024, 0), .075, .2)
            ir *= .75 / np.linalg.norm(ir)
            for delay, gain in ((.018, .33), (.037, -.29), (.058, .23), (.084, .20)):
                ir[int(HZ*(delay+rng.uniform(-.004, .005)))] += gain
            src = self.send[:,side] * .68 + self.send[:,1-side] * .32
            tail = signal.oaconvolve(src, ir)
            self.mix(self.dry[:,side], 0, tail)
        return self.dry


def wire(note, dulcimer=False):
    """Paired lute courses and a second, harder voice struck with a mallet."""
    f = freq(note)
    sustain = np.clip((240/f)**.28, .65, 1.5) * (1.12 if dulcimer else .76)
    t = clock(sustain*5)
    result = np.zeros_like(t)
    pick = rng.uniform(.12, .23)
    for side in (-1, 1):
        fundamental = f * (1 + side*rng.uniform(.00045, .0017))
        m = t + .00018 * (1 - np.exp(-t*45))
        for p in range(1, min(16, int(15000/f))):
            # The lower modes ring after the metallic upper partials die.
            h = fundamental * p * (1 + (.00009 if dulcimer else .000028)*p*p)
            amp = np.sin(pick*np.pi*p) / p ** (1.09 if dulcimer else 1.32)
            damp = (1 + .17*(p-1)**1.37) / sustain
            result += np.sin(TAU*h*m + .33*side) * np.exp(-t*damp) * amp
    tap = noise(t, 600, 6200 if dulcimer else 2400)
    result += tap * np.exp(-t*125) * (.143 if dulcimer else .076)
    return result * window(t, .0025 if dulcimer else .006, .42)


def bow(note, duration, lead=False, slide=0):
    """Soft viola ensemble. Solo voice breathes like a low flue pipe."""
    t = clock(duration+.42)
    f = freq(note)
    w = window(t, .16 if lead else min(.9, duration*.36),
               min(duration*.44, .85) + .26)
    w *= .87 + .10*np.sin(t*3.8) + .06*drift(t, .42)
    vibration = np.sin(TAU*rng.uniform(4.7,5.35)*t + drift(t, .25)*.14)
    x = np.zeros_like(t)
    for delta in ([0] if lead else [-.003, .0027]):
        detune = 1 + delta + .0011*drift(t, .22)
        detune += vibration * (1-np.exp(-t*2)) * (.004 if lead else .0017)
        detune += (2**(slide/12) - 1)*np.exp(-18*t)
        p = phase(f * detune)
        for i in range(1, 12):
            a = (.95, .22, .17, .09, .02, .027, .01, .01, 0, 0, 0)[i-1] if lead else .72/i**1.27
            body = 1 + .47*np.exp(-((f*i-560)/180)**2)
            x += a * body * np.sin(i*p + rng.uniform(0, TAU))
    breath = noise(t, f*2.2, f*2.2+1400)
    return (x + breath*(.052 if lead else .024)) * w


def bronze(f, seconds, bright=1):
    """Damped modes of a cast-metal bowl, with slow beating pairs."""
    t = clock(seconds)
    x = np.zeros_like(t)
    for ratio, amp in ((.5,.20), (1,.63), (1.004,.38), (1.193,.24), (1.501,.23),
                       (2.003,.31), (2.64,.21), (3.249,.19), (4.72,.11), (6.3,.08)):
        if ratio*f < 15000:
            damping = (4.7 + 1.5*ratio**1.35) / seconds
            x += amp * np.sin(TAU*ratio*f*t) * np.exp(-damping*t) * (bright if ratio > 2 else 1)
    return x * window(t, .004, .06)


def hit(f, seconds, rough=.2):
    t = clock(seconds)
    x = np.sin(phase(f * (1 + .72*np.exp(-t*54))))
    x += .34*np.sin(TAU*f*1.61*t) * np.exp(-t*17)
    x += noise(t, 130, 4500) * rough * np.exp(-t*76)
    return x * window(t, .002, .025) * np.exp(-6*t/seconds)


def scrape(seconds, lo, hi, rate):
    t = clock(seconds)
    return noise(t, lo, hi) * window(t, .005, seconds*.33) * np.exp(-t*rate)


def water(f):
    t = clock(.19)
    pitch = f * (1 + .54*(1 - np.exp(-t*42)))
    return np.sin(phase(pitch)) * np.exp(-t*37) * window(t,.003,.026)


def wind(room):
    # Independent airflow through the upper windows and low surf. Overlap
    # the ends of short gusts. No fade or silent seam at the loop point.
    for i in range(24):
        t = clock(12)
        for lo, hi, gain, pan in [(60,310,.035,-.25), (330,1150,.021,.42), (1500,6700,.008,-.7)]:
            x = noise(t, lo, hi) * window(t,5,6) * (.8 + .18*drift(t,.48))
            room.play(i*4+rng.uniform(-.6,.6), x, gain*rng.uniform(.58,1.28), pan*(-1)**i, 0)
        if i%3 == 0:
            # A soft pitched whistle rises and subsides behind the strings.
            p = phase(freq([69,74,81][i//3%3]) * (1+.02*drift(t,.55)))
            room.play(i*4-2, window(t,6,6) * np.sin(p), .016, rng.uniform(-.8,.8), .7)
    for cue in [2, 12, 20, 34, 46, 69, 82, 91]:
        pan = rng.uniform(-.78,.78)
        for _ in range(rng.integers(2,6)):
            room.play(cue+rng.uniform(0,2.2), water(rng.uniform(410,1260)),
                      rng.uniform(.018,.064), pan, .95)


# 32 bars, 6/8 time, dotted quarter at 40. Each chord lists bass, lower
# string, middle string, upper string and the colour note of the arpeggio.
HARMONY = [
    (38,45,53,62,64), (38,45,53,60,64), (34,41,50,57,65), (31,43,50,58,64),
    (33,45,53,62,64), (36,43,52,60,62), (39,46,55,62,65), (33,45,52,58,61),
    (38,45,53,60,64), (33,43,52,60,67), (34,41,50,57,65), (33,41,53,60,67),
    (31,41,50,58,69), (29,45,50,57,64), (28,43,50,58,64), (33,40,49,58,64),
    (34,41,50,57,60), (31,43,53,58,62), (29,45,50,57,64), (29,41,48,57,67),
    (39,46,55,62,65), (31,43,50,58,65), (33,45,53,62,64), (33,45,52,58,61),
    (38,45,53,60,64), (36,45,53,62,64), (34,41,50,57,65), (31,43,50,58,65),
    (34,43,50,58,64), (33,45,53,62,64), (28,43,50,58,64), (33,45,52,62,64)
]

# Phrase positions in eighth notes. The leap back to D returns an octave
# lower as the gallery quiets down. Timing never quantizes the decay.
MELODY = {
    0: [(1,74), (3,69), (4.5,67), (5,65)],
    1: [(1,64), (3,62)], 2: [(0,65), (2,69), (4,72)],
    3: [(0,70), (3,67), (5,64)], 4: [(0,65), (3,62), (5,57)],
    5: [(1,60), (3,64), (4,67)], 6: [(0,67), (2.5,65), (3,63), (5,62)],
    7: [(0,61), (3,57)],
    8: [(0,74), (1.5,76), (2,77), (3,69), (4.5,67), (5,65)],
    9: [(1,64), (3,60), (5,64)], 10: [(0,65), (1,69), (3,72), (5,74)],
    11: [(0,72), (3,69), (4.5,65)], 12: [(0,67), (3,62), (5,65)],
    13: [(0,69), (3,64), (4.5,62)], 14: [(0,64), (3,67), (4,70), (5,74)],
    15: [(0,73), (2,69), (3,70), (5,69)],
    16: [(0,65), (3,60)], 17: [(0,62), (4,58)], 18: [(0,57), (5,64)],
    19: [(0,60), (4,65)], 20: [(0,67), (2,65), (3,63)], 21: [(0,62), (4,58)],
    22: [(0,57), (3,62)], 23: [(0,61), (4,52), (5,57)],
    24: [(0,74), (3,69), (4.5,67), (5,65)], 25: [(1,64), (3,62), (5,60)],
    26: [(0,57), (2,62), (3,65)], 27: [(0,62), (4,58)],
    28: [(0,55), (3,52), (4.5,50)], 29: [(0,53), (3,57)],
    30: [(1,52), (4,50)], 31: [(0,45)]
}

# Bar, entry in eighths, MIDI note, duration in eighths, scoop interval.
SOLO = [
    (4,0,57,5,0), (5,0,55,4,2), (6,0,58,4,-3), (7,0,57,4,1),
    (15,4,64,2,0), (16,0,65,5,-1), (16,5,69,1,-1),
    (17,0,67,4,2), (17,4,65,2,1), (18,0,64,3,1), (18,3,62,3,2),
    (19,0,60,4,1), (19,4,65,2,-1), (20,0,70,5,-2),
    (20,5,69,1,1), (21,0,67,4,2), (21,4,65,2,2),
    (22,0,64,3,1), (22,3,62,3,2), (23,0,61,5,1), (24,0,62,6,-1)
]


def eclipse(room):
    wind(room)
    for bar, harmony in enumerate(HARMONY):
        start = 3 * bar
        arc = np.interp(bar, [0,4,8,12,16,21,24,28,31], [.46,.59,.68,.9,1,.9,.64,.44,.39])
        for voice, (vol, pan) in enumerate([(.24,0), (.125,-.38), (.114,.39), (.078,-.12)]):
            if bar < 4 and voice == 3 or bar >= 28 and voice > 1:
                continue
            room.play(start-rng.uniform(.26,.58), bow(harmony[voice], 3.58),
                      vol*arc, pan, .54)
        room.play(start, wire(harmony[0]+12), .175*arc, -.36, .49)
        if 7 < bar < 24:
            pattern = [(1,2), (2.5,1), (3,3), (5,2)] if bar%2 else [(1.5,1), (2,2), (4,4)]
            for beat, i in pattern:
                room.play(start + .5*beat + rng.uniform(-.022,.026),
                          wire(harmony[i]), rng.uniform(.061,.108), .54, .46)
            room.play(start, hit(59,1.4,.094), .165*arc, 0, .55)
            room.play(start+1.51, hit(86,.66,.25), .094*arc, -.27, .48)
            for beat in [1, 3, 4.5, 5]:
                room.play(start+.5*beat, scrape(.165,1550,9700,34),
                          rng.uniform(.010,.021), .45, .26)
        for beat, note in MELODY[bar]:
            on = start+.5*beat+rng.uniform(-.021,.033)
            vol = .16 if 16 <= bar < 24 else .29
            vol *= (1 if beat in (0,1,3) else .77)*rng.uniform(.92,1.08)
            room.play(on, wire(note, note>=60), vol, -.18, .69)
            # Quiet reflection from the opposite side of the hall.
            if note>=64 and beat in (0,1,3):
                room.play(on+.755, wire(note), vol*.13, .68, .45)
    for bar, beat, note, duration, scoop in SOLO:
        room.play(bar*3+beat*.5-.09, bow(note, duration*.5, True, scoop),
                  .136 if bar < 8 else .19, .22, .81)
    for start, note, level in [(0,50,.124), (18,58,.084), (24,62,.131),
                               (47.98,53,.148), (60,58,.11), (72,62,.088), (87,57,.074)]:
        room.play(start, bronze(freq(note), 9, .54), level, -.5, .87)
    for start in [23.99, 47.98, 59.99, 71.97]:
        room.play(start-2.6, scrape(2.6,460,4200,1.12)[::-1], .043, .25, .74)


def effects(room, name):
    play = room.play
    if name == "Select":
        play(0, hit(410,.049,.93), .32)
        play(.016, bronze(1318.51,.342,.5), .122, .18)
        play(.010, scrape(.047, 3200,8600,54), .242)
    elif name == "Step":
        # Heel, toe, then grains of salt settling on the pavement.
        play(0, scrape(.103,1340,5400,17), .037, wet=.14)
        play(.024, scrape(.16,95,446,18), .49, wet=.20)
        play(.027, hit(79,.219,.059), .43, wet=.22)
        play(.111, scrape(.22,86,636,17), .248, wet=.21)
        play(.047, scrape(.234,913,6570,7), .042, wet=.19)
        for _ in range(16):
            play(rng.uniform(.036,.227), scrape(.022,1710,6550,96),
                 rng.uniform(.019,.102), rng.uniform(-.45,.45), .16)
    elif name == "Chime":
        play(0, water(490), .28)
        play(.052, bronze(freq(74),2.1), .45, -.27)
        play(.212, bronze(freq(81),1.92), .27, .29)
        play(.34, water(987), .108, .42)
    elif name == "Reveal":
        play(0, scrape(.52,420,5400,6.9)[::-1], .121, -.2)
        play(.41, hit(63,1.65), .4)
        for i,note in enumerate([50,57,64,65,69,76]):
            play(.39+.044*i, wire(note, True), .26-.018*i, -.54+.17*i, .61)
        play(.71, bronze(freq(74),2.63), .185, .14, .62)
    elif name == "Gate":
        for start, gain in [(0,.72), (.127,.43), (.39,.71), (2.75,1), (2.86,.54)]:
            play(start, hit(54,1,.77), .91*gain)
            play(start+.008, scrape(.47,68,1880,14), .39*gain)
            play(start+.018, bronze(114,1,.37), .33*gain, -.18)
        t = clock(2.44)
        speed = window(t,.42,.36)
        axle = phase(47 + speed*24 + drift(t,.5)*1.8)
        play(.34, speed * (np.sin(axle)+.27*np.sin(4*axle)), .168, wet=.24)
        play(.34, speed * noise(t,67,320), .208, -.25)
        play(.34, speed * noise(t,390,2420)*(.76+.21*np.sin(axle*.18)), .06, .24)
        for i in range(16):
            on = .39 + 2.37*np.arccos(1-2*(i+.5)/16)/np.pi
            play(on, hit(rng.uniform(120,148), .23,.92), .178, .32)
            play(on+.03, scrape(.124,490,4380,19), .087, -.29)
    elif name == "Pulse":
        for start, amp in [(0,.61), (.174,.42), (1.12,.24), (1.294,.162)]:
            play(start, hit(52,.56,.12), amp)
            play(start, scrape(.31,82,263,17), .36*amp)
        t = clock(2.53)
        p = phase(293.66 + 165*np.exp(-t*12))
        play(.03, np.sin(p) * window(t,.06,1.3) * np.exp(-t*1.74), .19, -.09, .9)
        play(.14, scrape(1.8,320,2450,2.6), .046, .34, .63)
    elif name == "End":
        play(0, hit(55,2.84), .47)
        play(.012, bronze(freq(50),9), .25, .11, .8)
        for i,note in enumerate([38,45,53,57,64]):
            play(i*.09, bow(note,6.8-i*.3), .19/(1+.43*i), -.41+.16*i, .74)
        for start, note in [(0,50),(.09,57),(.18,62),(.4,74),(1.89,69),
                            (2.6,67),(2.88,65),(3.89,64),(4.86,62),(5,69),(5.17,76)]:
            play(start, wire(note, note>=64), .236 if start<5 else .125, -.16, .72)
        play(4.86, bronze(freq(62),5), .182, .32, .88)


def write(name):
    global rng
    rng = np.random.default_rng(7819 + list(DURATIONS).index(name))
    loop = name == "Eclipse"
    room = Room(DURATIONS[name], loop)
    if loop:
        eclipse(room)
    else:
        effects(room,name)
    audio = room.render(3.7 if loop else min(3.3,DURATIONS[name]*.68))
    highpass = signal.butter(2, 32, 'highpass', fs=HZ, output='sos').astype('f')
    for ch in range(2):
        x = audio[:,ch]
        padded = np.concatenate((x[-HZ:],x)) if loop else x
        audio[:,ch] = signal.sosfilt(highpass,padded)[-len(x):]
    if not loop:
        audio *= window(clock(DURATIONS[name]), .001, min(.45,DURATIONS[name]*.17))[:,None]
    peak = np.max(np.abs(audio))
    # Smooth compression of isolated transients. Reserve headroom for
    # overlapping interactions. Attenuate repeated footsteps and clicks.
    audio = np.tanh(audio * 1.23 / peak)
    target = dict(Eclipse=-5.8, Step=-10, Select=-10).get(name,-5)
    audio *= 10**(target/20) / np.max(np.abs(audio))
    audio *= 32767
    audio += rng.random(audio.shape,dtype='f') - rng.random(audio.shape,dtype='f')
    OUT.mkdir(exist_ok=True,parents=True)
    wavfile.write(OUT/f"{name}.wav", HZ, np.rint(audio).astype('<i2'))


def verify(name):
    path = OUT/f"{name}.wav"
    with wave.open(str(path)) as f:
        assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (2, 2, HZ)
        assert f.getnframes() == round(HZ*DURATIONS[name])
    _, data = wavfile.read(path)
    x = data.astype('f') / 32768
    peak = np.max(np.abs(x))
    rms = np.sqrt(np.mean(x*x))
    assert .24 < peak < .75 and .009 < rms < .25
    assert np.max(np.abs(x.mean(axis=0))) < .002
    if name == "Eclipse":
        jump = np.abs(x[0]-x[-1])
        assert np.all(jump < np.percentile(np.abs(np.diff(x, axis=0)), 99, axis=0))
        assert np.min(np.std(x.reshape(96,HZ,2),axis=1)) > .008
    else:
        assert np.max(np.abs(x[[0,-1]])) < .0001
    print(f"{name:9s} {len(x)/HZ:5.2f} s   peak {20*np.log10(peak):5.1f} dBFS   RMS {20*np.log10(rms):5.1f} dBFS",flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names',nargs='*')
    parser.add_argument('--verify',action='store_true')
    args = parser.parse_args()
    for name in args.names or DURATIONS:
        if name not in DURATIONS:
            parser.error(f"Choose from {', '.join(DURATIONS)}")
        if not args.verify:
            write(name)
        verify(name)
    print(f"{sum(path.stat().st_size for path in OUT.glob('*.wav')):,} bytes")


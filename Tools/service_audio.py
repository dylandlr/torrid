"""Render the four one-shot service mechanisms, or audit their shipped PCM with --verify.

The cue starts at the first stroke of the service action. Keep the direct sound
near centre. UTideAudio::Cue plays stereo in screen space at 0.88 gain.
"""
from pathlib import Path
import argparse
import hashlib
import struct
import wave
import numpy as np
from scipy.signal import butter, sosfilt

OUT = Path(__file__).resolve().parents[1] / 'Content/AudioSource'
RATE = 44100
TAU = 2*np.pi


def timebase(seconds):
    return np.arange(round(seconds*RATE))/RATE


def band(x, low, high):
    return sosfilt(butter(2, (low, high), fs=RATE, btype='bandpass', output='sos'), x)


def rms(x):
    return np.sqrt(np.mean(x*x))


class Mechanism:
    def __init__(self, seed, seconds):
        self.rng = np.random.default_rng(seed)
        self.rand = self.rng.uniform
        self.bus = np.zeros((round(seconds*RATE), 2))

    def add(self, at, signal, pan=0.):
        start = round(at*RATE)
        stop = min(len(self.bus), start+len(signal))
        if stop > start:
            self.bus[start:stop] += signal[:stop-start, None]*np.sqrt([1-pan, 1+pan])

    def rasp(self, at, seconds, low, high, level, pan=0., attack=.006, fall=4.2, mod=None):
        t = timebase(seconds)
        noise = band(self.rng.normal(size=len(t)), low, high)
        envelope = np.minimum(1., t/attack)*np.exp(-fall*t/seconds)*np.minimum(1., (seconds-t)/.008)
        if mod is not None:
            envelope *= mod(t)
        self.add(at, level*noise/rms(noise)*envelope, pan)

    def knock(self, at, level, hz, decay, pan=0., wood=False):
        # The struck pin and the shell it sits in ring at different partials.
        t = timebase(6*decay)
        envelope = 1-np.exp(-t/.00034)
        modes = ((1.,1.), (1.84,.46), (3.35,.23), (5.16,.14)) if wood else (
            (1.,1.), (1.029,.38), (2.38,.43), (3.813,.32), (6.09,.13))
        ring = np.zeros(len(t))
        for ratio, strength in modes:
            f = hz*ratio*self.rand(.993, 1.007)
            if f < 13000:
                # Each fixture has a slightly loose plate against its seat.
                # Several brief, differently tuned modes avoid a pure chime.
                for detune in (1., self.rand(.73,.91), self.rand(1.08,1.28)):
                    freq = f*detune
                    damp = self.rand(.18,.52) * decay / ratio**.44
                    if detune == 1.: damp *= 1.75
                    ring += strength*.299*np.sin(TAU*freq*t+self.rand(-.6,.6))*np.exp(-t/damp)
        self.add(at, level*envelope*ring, pan)
        self.rasp(at, .047, 330, 2980 if wood else 6500, level*.371, pan, .00052, 6.2)
        self.rasp(at+.0012, .107, 95, 510 if wood else 880, level*.224, pan, .0029, 5.2)
        self.rasp(at+.0051, .069, 680, 1410, level*.126, pan, .0015, 5.8)

    def gear(self, at, seconds, teeth, level, pitch, pan):
        # Tighter spacing in the middle of the stroke as the flywheel spins up.
        for i in range(teeth):
            u = (i+.5)/teeth
            position = np.arccos(1-2*u)/np.pi
            strength = (.62+.33*np.sin(np.pi*u))*self.rand(.73,1.16)
            self.knock(at+seconds*position, level*strength, pitch*(1. if i%3 else .74),
                       self.rand(.008,.019), pan)
        self.rasp(at, seconds, 102, 545, level*.56, pan, .024, 1.3,
                  lambda t: np.sin(np.pi*t/seconds)**.54)

    def render(self, target):
        # A short stone return softens hard transients without distant tails.
        clean = self.bus
        out = clean.copy()
        for delay, gain in ((.0113,.131),(.0221,.082),(.0476,.047),(.0861,.025)):
            for ch in range(2):
                n = round((delay+self.rand(-.001,.001))*RATE)
                out[n:,ch] += band(clean[:-n,1-ch], 149, 3270)*gain
        out = np.stack([band(a, 51, 12200) for a in out.T], axis=1)
        out[:90] *= np.linspace(0.,1.,90)[:,None]
        out[-2300:] *= np.linspace(1.,0.,2300)[:,None]
        # Gentle saturation on isolated metal attacks. Leave room for street
        # music, footsteps and other machines in the same auditory range.
        out *= 10**(target/20)/rms(out)
        out = .29*np.tanh(out/.29)
        out -= out.mean(axis=0)
        out[0] = out[-1] = 0.
        return np.rint(32767*out).astype('<i2')


def dew(m):
    # Wind cups catch a gust. A check valve unseats, hisses through the reed,
    # then spits condensate into the little copper collecting dish.
    m.knock(.009,.83,159,.087,-.07)
    m.knock(.045,.44,813,.108,.09)
    m.rasp(.047,1.72,289,1990,.155,-.09,.10,1.8,lambda t: .72+.28*np.cos(TAU*(1.74*t+.44*t*t)))
    m.rasp(.17,1.13,1830,6040,.085,.13,.145,2.25)
    t = timebase(1.18)
    phase = TAU*np.cumsum(493+37*np.sin(3.4*t)+3*np.sin(29*t)+14*np.exp(-t*15))/RATE
    m.add(.163,(.11*np.sin(phase)+.034*np.sin(phase*2.008))*
          np.sin(np.pi*t/1.18)**1.24*np.exp(-t*1.48), .04)
    for i, at in enumerate((.29,.636,.94,1.197,1.443)):
        m.knock(at,.099-i*.009,479,.022,.11*(-1)**i)
    m.knock(1.427,.31,257,.058,-.08)
    for at, freq, level in ((1.58,823,.43),(1.795,1092,.26),(2.183,1041,.21)):
        t = timebase(.088)
        m.add(at,.67*level*np.sin(TAU*freq*(t+3.11*t*t))*np.exp(-t/.0093),-.09)
        m.rasp(at+.003, .068, 1143, 4580, .32*level, -.074, .0014, 4.6)
        m.knock(at+.006,.16*level,1373,.062,.04)


def sweep(m):
    # Twin rotary brooms press down on the paving. Fine and coarse grains
    # strike different sides of the dustpan.
    m.knock(.014,.48,148,.041,.09,True)
    m.knock(.08,.35,472,.026,-.09)
    m.rasp(.08,2.12,91,250,.044,0.,.24,1.05,lambda t: np.sin(np.pi*t/2.12)**.51)
    for i, at in enumerate((.114,.423,.776,1.086,1.383,1.722)):
        side = .31 if i%2 else -.31
        gain = (.75,1.,.76,.98,.73,.51)[i]
        length = m.rand(.36,.53)
        m.rasp(at,length,723,3873,.139*gain,side,.079,2.55,
               lambda t: .72+.28*np.sin(TAU*(21*t+8*t*t)))
        m.rasp(at+.018,length*.84,2340,7110,.051*gain,side,.039,3.9)
        for j in range(18):
            when = at+m.rand(.021,.295)
            m.rasp(when,m.rand(.009,.038),820,5210,m.rand(.02,.077)*gain,
                   side*m.rand(.5,1.),.0007,4.7)
        m.knock(at+.04,.109*gain,m.rand(182,220),.023,side,True)
    for at in (.443,.486,1.139,1.875,2.022):
        m.knock(at,m.rand(.12,.19),m.rand(1150,1510),.021,m.rand(-.24,.24))
    m.knock(2.112,.29,199,.047,.05,True)
    m.knock(2.152,.14,512,.034,.12)


def porter(m):
    # The release pin, toothed rack, tray stop, then wrapped cargo settling.
    m.knock(.011,.52,315,.061,.07)
    m.knock(.076,.31,972,.085,-.04)
    m.gear(.081,.754,15,.225,578,-.125)
    m.rasp(.138,.69,570,2030,.108,.09,.068,1.5)
    m.knock(.863,.89,109,.081,0.,True)
    m.knock(.887,.445,266,.036,.08,True)
    m.knock(.921,.294,1182,.094,-.09)
    for i in range(14):
        m.rasp(.938+.036*i, m.rand(.042,.126), 549, m.rand(2021,4044),
               m.rand(.029,.091), .135, .004, 3.73)
    m.knock(1.316,.31,157,.049,.188,True)
    # A weighted latch rebounds. The last pin leaves a bright brass decay.
    m.knock(1.505,.46,396,.092,-.12)
    m.knock(1.587,.19,396,.049,-.12)
    m.knock(1.669,.13,912,.103,-.04)


def mole(m):
    # The lamp swings out in two ratchet strokes, then ignites with a tiny
    # snap and a low vibrating regulator under the ceramic lens.
    m.knock(.013,.57,122,.079,0.,True)
    for at, scale, side in ((.044,1.,-.18),(.568,.74,.19)):
        m.gear(at,.46*scale,7,.222,431,side)
        m.rasp(at,.479*scale,177,808,.153,side,.022,2.01)
        m.knock(at+.46*scale,.35,813,.056,side)
    m.knock(.978,.42,185,.053,.06)
    m.knock(1.006,.237,2297,.038,-.1)
    m.rasp(1.006,.133,1490,7790,.21,-.1,.0018,6.14)
    t = timebase(1.34)
    phase = TAU*(92*t-3.91*np.exp(-t*8)+.02*np.sin(TAU*7*t))
    hum = np.sin(phase)+.58*np.sin(phase*2)+.231*np.sin(phase*4.01)
    m.add(1.026,.098*hum*(1-np.exp(-24*t))*np.exp(-t*2.17))
    m.rasp(1.04,1.402,316,1892,.091,.075,.065,2.89)
    m.knock(1.792,.14,489,.056,.163)
    m.knock(2.051,.107,891,.087,-.124)


CUES = (
    ('WorksDew',dew,2.77,-28.7),
    ('WorksSweep',sweep,2.47,-29.2),
    ('WorksPorter',porter,2.45,-28.2),
    ('WorksMole',mole,2.56,-28.6),
)


def check(path, seconds):
    # Match TidePcm::IsClip, including its fixed 44-byte layout.
    data = path.read_bytes()
    count = 4*round(seconds*RATE)
    header = struct.pack('<4sI8sIHHIIHH4sI', b'RIFF', count+36, b'WAVEfmt ',
                         16, 1, 2, RATE, RATE*4, 4, 16, b'data', count)
    assert data[:44] == header and len(data) == count+44 and seconds <= 3., path
    x = np.frombuffer(data, '<i2', offset=44).reshape(-1,2)/32768
    peak, avg = 20*np.log10([np.abs(x).max(),rms(x)])
    corr = np.corrcoef(x.T)[0,1]
    assert -33 < avg < -26 and peak < -9.5 and .72 < corr < .99999, (path, peak, avg, corr)
    assert np.all(x[[0,-1]] == 0) and np.max(abs(x.mean(axis=0))) < .0001
    assert np.max(abs(x[-200:])) < .001
    print(f'{path.name}  {seconds:.2f}s  peak {peak:.2f} dBFS  RMS {avg:.2f} dBFS  stereo {corr:.3f}')
    return hashlib.sha256(data).digest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    hashes = set()
    for i,(name,draw,seconds,level) in enumerate(CUES):
        path = OUT/(name+'.wav')
        if not args.verify:
            m = Mechanism(65316+i,seconds)
            draw(m)
            samples = m.render(level)
            with wave.open(str(path),'wb') as f:
                f.setparams((2,2,RATE,0,'NONE','not compressed'))
                f.writeframes(samples.tobytes())
        hashes.add(check(path, seconds))
    assert len(hashes)==4


if __name__=='__main__':
    main()


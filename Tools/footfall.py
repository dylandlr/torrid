"""Dry stone steps and handling sounds for the sixteen residents of Vey.

    python -B Tools/footfall.py           # Build the 48 Walk*.wav files
    python -B Tools/footfall.py --verify  # Inspect without writing

No samples or room returns. Both channels contain the same source. TideAudio
positions each independent voice at contact time, before queuing the PCM.
"""
from pathlib import Path
import argparse
import hashlib
import wave
import zlib

import numpy as np
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parents[1] / "Content" / "AudioSource"
RATE = 44100
TAU = np.pi * 2
# Family, mass resonance, hard edge, toe time, sliding grit, cloth.
SHOES = (
    ("Boot", 94, .45, .087, .21, .057),
    ("Heel", 157, .86, .063, .16, .058),
    ("Soft", 122, .17, .077, .12, .11),
    ("Cloth", 105, .081, .068, .073, .192),
)
# Indexed in the same order as the Citizens.cpp street routes.
TRADES = ("Ledger", "Parcel", "Rinse", "Tick", "Copper", "Chalk", "Rowlock",
          "Shuttle", "Spool", "Polish", "Casters", "Clasp", "Wick", "Ticket",
          "Needle", "Seal")


def band(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], btype="bandpass", fs=RATE, output="sos"), x)


class Contact:
    def __init__(self, key, length):
        self.rng = np.random.default_rng(zlib.crc32(key.encode("ascii")))
        self.r = self.rng.uniform
        self.out = np.zeros(round(length * RATE))
        self.scale = self.r(.937, 1.076)

    def mix(self, at, x):
        start = round(at * RATE)
        count = min(len(x), len(self.out) - start)
        if count > 0:
            self.out[start:start+count] += x[:count]

    def noise(self, at, length, lo, hi, gain, attack=.002, fall=5, flutter=.22):
        # A moving noise envelope models pressure changing across the surface.
        n = max(8, round(length * RATE))
        t = np.arange(n) / RATE
        s = band(self.rng.standard_normal(n), lo, hi)
        s *= gain / max(s.std(), 1e-5)
        pressure = np.interp(t, np.linspace(0, length, max(3, int(length * 58))),
                             self.rng.uniform(1-flutter, 1+flutter, max(3, int(length * 58))))
        env = np.minimum(1, t/attack) * np.exp(-fall*t/length)
        self.mix(at, s * pressure * env * np.minimum(1, (t[-1]-t)/.008))

    def hit(self, at, freq, gain, length=.126, edge=.32, bright=False):
        # Inharmonic bending modes of leather, wood and hardened metal.
        t = np.arange(round(length * RATE)) / RATE
        ratios = (1, 1.56, 2.376, 4.34, 6.821) if bright else (1, 1.368, 2.223, 3.492, 5.066)
        phases = self.rng.uniform(-np.pi, np.pi, len(ratios))
        wavelet = np.zeros_like(t)
        for k, ratio in enumerate(ratios):
            f = ratio * freq * self.scale * self.r(.994, 1.006)
            if f > 12800:
                break
            # Lower modes relax slightly as the material leaves compression.
            bend = .00009 if bright else .0014
            phase = TAU*f*(t+bend*(1-np.exp(-105*t))) + phases[k]
            wavelet += np.sin(phase) * np.exp(-(5.1+1.19*k)*t/length) / (1+1.252*k)
        attack = .0004 if bright else .0015
        self.mix(at, gain*wavelet*np.minimum(1,t/attack)*np.minimum(1,(t[-1]-t)/.006))
        self.noise(at, .046, 720, 7900, gain*edge, attack=.0007, fall=7)

    def flecks(self, at, span, count, gain, lo=850, hi=7100):
        # Independently timed little slips give each rub a grain.
        for i in range(count):
            t = self.r(.002, .99)
            self.noise(at+span*t, self.r(.008,.037), lo, hi,
                       gain*self.r(.4,1.1)*np.sin(np.pi*t)**.54, attack=.00055)

    def brush(self, at, duration, gain, start=316, stop=4030):
        self.noise(at, duration, start, stop, gain, duration*.27, 2.34, .73)
        self.noise(at+.006, duration*.78, 161, 785, gain*.87, duration*.18, 2.05, .54)
        self.flecks(at, duration*.79, int(71*duration), gain*.56, start, min(stop*1.65,11800))

    def shoe(self, spec, take):
        family, pitch, edge, toe, sand, cloth = spec
        pitch *= .974 if take%2 else 1.023
        heel = self.r(.009, .017)
        ball = heel+toe*self.r(.86,1.21)
        # Heel contact compresses the sole and rocks onto the ball.
        self.brush(.001, .194, cloth)
        self.hit(heel, pitch, .69, .144, edge*.33)
        self.noise(heel, .158, 51, 258, .529, .004, 5.35)
        self.noise(heel+.002, .114, 221, 1177, .156+edge*.29, .0016, 6)
        self.hit(heel+.001, 542+edge*541, edge*.58, .073, .45)
        self.noise(ball, .163, 67, 401, .34, .005, 5.21)
        self.hit(ball, pitch*1.64, .357, .113, edge*.43)
        self.brush(ball-.022, .193, sand, 372, 4480)
        self.flecks(ball-.022, .128, 15, sand*.58)
        if family == "Boot":
            self.hit(ball+.014, 458, .115, .082, .18)
        elif family == "Heel":
            self.hit(heel+.009, 1236, .139, .058, .31, True)
        elif family == "Cloth":
            self.brush(ball+.013, .215, .192, 344, 2860)
        else:
            self.noise(ball+.007, .137, 272, 996, .141, .015, 3)

    def trade(self, name, take):
        t = self.r(.005, .023)
        b = t+self.r(.113, .186)
        # A sleeve always moves with the hand, although the contact differs.
        self.brush(.001, .217, .041, 210, 2446)
        if name == "Ledger":                 # Tovan turns a leaf and checks the counter.
            self.brush(t, .265, .221, 724, 6560)
            self.flecks(t, .137, 13, .234)
            self.hit(b+.068, 312, .553, .099, .39)
        elif name == "Parcel":               # Della's folded linen and taut twine.
            self.brush(t, .31, .399, 303, 1976)
            self.brush(b, .179, .262)
            self.hit(b+.037, 224, .178, .115, .12)
        elif name == "Rinse":                # Ossa wrings the wet hem.
            self.brush(t, .374, .341, 251, 2180)
            self.flecks(t, .231, 21, .161, 332, 3390)
            for i in range(5):
                q = self.r(415, 1380)
                at = b + self.r(.043, .293)
                self.hit(at, q, .136, .073, .11)
                self.hit(at+.006, q*1.235, .099, .101, .073)
        elif name == "Tick":                 # Bero winds a fine ratchet.
            for i in range(6+take):
                q = .021*i+.00173*i*i
                self.hit(t+q, self.r(1570,1870), .264, .053, .35, True)
            self.hit(t+.308, 613, .282, .136, .21, True)
        elif name == "Copper":               # Kelm tests the hard edge of a bowl.
            self.hit(t, 437, .406, .427, .756, True)
            self.hit(t+.002, 718, .384, .345, .25, True)
            self.noise(b, .233, 521, 3884, .192, .012, 3.56, .68)
            if take == 2:
                self.hit(b+.093, 737, .205, .279, .55, True)
        elif name == "Chalk":                # Anet writes two strokes across slate.
            self.hit(t, 788, .253, .064)
            self.brush(t, .159, .208, 1780, 6460)
            self.brush(b+.025, .227, .223, 1716, 5520)
            self.noise(b+.05, .137, 1727, 2113, .155, .033, 3)
        elif name == "Rowlock":              # Ludo's wooden fittings knock and drag.
            self.hit(t, 242, .621, .211)
            self.brush(t+.044, .193, .187, 204, 1270)
            self.hit(b+.096, 363, .38, .168, .205)
        elif name == "Shuttle":              # Viri slides then catches the shuttle.
            self.hit(t, 436, .423, .107, .427)
            self.brush(t+.029, .279, .202)
            self.hit(b+.142, 563, .394, .086, .266)
            self.hit(b+.159, 371, .213, .142, .183)
        elif name == "Spool":                # Bessa has several light wooden spools.
            for i in range(5):
                self.hit(t+.045*i+self.r(0,.041), self.r(474,804),
                         self.r(.17,.39), .113, .178)
            self.brush(b, .265, .131)
        elif name == "Polish":               # Yan works compound in two circular passes.
            self.brush(t, .241, .214, 810, 4480)
            self.noise(t+.043, .141, 1331, 1717, .103, .036, 2.8)
            self.brush(b+.109, .267, .167, 560, 3430)
            self.flecks(t, .345, 24, .109, 526, 3274)
        elif name == "Casters":              # Rem's bed wheel rattles across joints.
            self.noise(t, .471, 108, 583, .314, .023, 2.15, .82)
            for i in range(5):
                self.hit(t+.066*i+self.r(.001,.016), 173+27*i, .293, .11, .251)
            self.hit(b+.144, 918, .104, .197, .155, True)
        elif name == "Clasp":                # Tess closes her leather case.
            self.brush(t, .245, .194, 220, 1570)
            self.hit(b, 384, .419, .109, .454)
            self.hit(b+.022, 1654, .234, .142, .443, True)
            self.hit(b+.046, 944, .118, .111, .17, True)
        elif name == "Wick":                 # Aren opens a brass lamp cap.
            self.hit(t, 806, .326, .231, .364, True)
            self.hit(t+.027, 1203, .182, .164, .37, True)
            self.noise(b, .311, 1309, 6032, .171, .023, 3.37, .771)
            self.hit(b+.147, 648, .213, .25, .46, True)
        elif name == "Ticket":               # Leni tears a perforated ticket.
            self.brush(t, .154, .127, 873, 5024)
            for i in range(13):
                self.noise(t+.078+i*.009, .033, 531, 7630, self.r(.153,.273), .0016, 4)
            self.brush(t+.213, .151, .195, 1880, 5980)
        elif name == "Needle":               # Marit draws thread, closes her snips.
            self.brush(t, .247, .168, 973, 4594)
            self.noise(b, .088, 2340, 6443, .217, .006, 3)
            self.hit(b+.039, 1386, .24, .123, .356, True)
            self.hit(b+.061, 906, .193, .117, .178, True)
        elif name == "Seal":                 # Osric stamps a document and lifts the seal.
            self.hit(t, 211, .569, .163, .33)
            self.noise(t, .095, 123, 863, .417, .002, 5.24)
            self.hit(t+.012, 364, .322, .118)
            self.brush(b+.024, .232, .194, 641, 6230)
        else:
            raise KeyError(name)

    def save(self, path, work):
        # Gentle peak control. Keep headroom for equal-power hard pans.
        x = band(self.out, 53, 10900)
        fade = np.minimum(np.arange(len(x))/26, np.arange(len(x))[::-1]/740)
        x *= np.minimum(fade, 1)
        x = .454*np.tanh(x*(.157 if work else .187)/x.std())
        pcm = np.rint(x*32767).astype("<i2")
        with wave.open(str(path), "wb") as stream:
            stream.setparams((2, 2, RATE, 0, "NONE", "NONE"))
            stream.writeframes(np.repeat(pcm, 2).tobytes())


def inventory():
    for shoe in SHOES:
        for take in range(1, 5):
            yield f"Walk{shoe[0]}{take}", .354, shoe, take
    for job in TRADES:
        for take in range(1, 3):
            yield f"Walk{job}{take}", .613, job, take


def verify():
    checksums = set()
    rms = []
    peaks = []
    size = 0
    for key, length, spec, take in inventory():
        data = (ROOT / (key+".wav")).read_bytes()
        size += len(data)
        assert data[:4]==b"RIFF" and data[8:16]==b"WAVEfmt " and data[36:40]==b"data", key
        assert int.from_bytes(data[40:44], "little")==len(data)-44==4*round(RATE*length), key
        assert data[16:36]==bytes.fromhex("100000000100020044ac000010b1020004001000"), key
        digest = hashlib.sha256(data).digest()
        assert digest not in checksums, key
        checksums.add(digest)
        samples = np.frombuffer(data[44:], "<i2").reshape(-1,2)
        assert np.array_equal(samples[:,0], samples[:,1]), key
        x = samples[:,0].astype(float)/32768
        rms.append(np.sqrt(np.mean(x**2)))
        peaks.append(np.max(abs(x)))
        assert x[0]==0 and x[-1]==0 and abs(x.mean())<.003, key
        assert .018 < rms[-1] < .114 and peaks[-1] < .47, (key, rms[-1], peaks[-1])
        assert np.max(abs(x[:round(.073*RATE)])) > .019, key
    print(f"{len(checksums)} unique stereo 44.1 kHz 16-bit clips, {size:,} bytes")
    print(f"RMS {min(rms):.4f} to {max(rms):.4f}. Hard-pan peak {max(peaks)*2**.5:.4f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if not args.verify:
        ROOT.mkdir(exist_ok=True, parents=True)
        for key, length, spec, take in inventory():
            contact = Contact(key, length)
            work = isinstance(spec, str)
            if work:
                contact.trade(spec, take)
            else:
                contact.shoe(spec, take)
            contact.save(ROOT / (key+".wav"), work)
    verify()


if __name__=="__main__":
    main()


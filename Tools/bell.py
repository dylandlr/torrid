"""Render the Little Mercy signal puzzle. Run python Tools/bell.py [--verify]."""
import argparse
import wave

import numpy as np
from scipy.io import wavfile
import score


# Duration and three (strike time, open time, strength) tuples for the shore bell.
RHYTHMS = {
    "BellCall": (5.15, ((.059, .158, .94), (.384, .144, .88), (.802, 1.44, 1))),
    "BellMiss": (3.49, ((.059, 1.21, 1), (1.539, .163, .89), (1.864, .157, .95))),
    "BellThree": (3.69, ((.059, .469, .95), (.747, .469, .91), (1.435, .469, .98))),
}
ANSWER = 2.434


def casting(note, open_time, strength, distant=False):
    # Each mode is a slightly split pair. The beating frequencies stay fixed
    # as the clapper alternates sides. High modes vanish first on a long toll.
    t = score.clock(open_time + .34)
    x = np.zeros_like(t)
    for ratio, level, decay, split in (
        (.497, .51, 1.04, .44), (1, .46, 1.26, 1.28), (1.191, .27, 1.53, 1.61),
        (1.497, .16, 2.41, 2.28), (2.004, .365, 2.08, 2.70), (2.641, .31, 3.09, 3.66),
        (3.018, .19, 4.63, 5.67), (3.831, .21, 5.12, 4.35), (4.079, .16, 6.56, 4.1),
        (4.993, .18, 8.35, 4.92), (5.723, .15, 9.24, 7.55), (7.072, .105, 12.3, 8.09),
        (8.173, .084, 14.1, 11.9), (9.839, .06, 21.2, 14.71), (12.48, .039, 26., 17.9),
    ):
        angle = score.TAU * score.freq(note) * ratio * (t + .00021*(1-np.exp(-t*112)))
        phase = score.rng.uniform(-1.2, 1.2)
        pair = np.sin(angle + phase) + .39*np.sin(angle + score.TAU*split*t - phase)
        x += level * strength**(.19*ratio) * pair * np.exp(-decay*t)
    # The rope pulls the clapper back onto the bell to choke the short blows.
    x *= np.exp(-np.maximum(t-open_time, 0) * (22 if distant else 54))
    return x * score.window(t, .011 if distant else .0017, .095) * strength


def strike(room, start, length, strength, side):
    position = .09*side
    room.play(start-.053, score.scrape(.16, 390, 3800, 14), .052, position, .17)
    room.play(start, score.hit(133, .174, .86), .66*strength, position, .23)
    room.play(start, casting(74, length, strength), 1, position, .23)
    room.play(start+.004, score.scrape(.075, 1110, 9450, 67), .32, position, .40)
    room.play(start+length, score.hit(183, .094, .21), .093, position, .32)


def pilot(room):
    # A lighter casting across the basin, followed by the chain running loose.
    reply = score.band(casting(81, 1.64, .95, True), 365, 2760)
    room.play(ANSWER, reply, .41, .46, 1.11)
    room.play(ANSWER+.193, reply, .116, -.68, .32)
    for i in range(13):
        start = ANSWER+.67+.098*i**.84
        gain = .099*(1-i/16)
        room.play(start, score.bronze(score.rng.uniform(1120, 1690), .181, .36),
                  gain, .39, .87)
        room.play(start+.008, score.hit(267, .076, .87), gain*.71, .39, .68)


def render(name, duration, pattern):
    score.rng = np.random.default_rng(23571)
    room = score.Room(duration)
    for i, (start, length, strength) in enumerate(pattern):
        strike(room, start, length, strength, (-1)**i)
    if name == "BellCall":
        pilot(room)
    x = room.render(2.38)
    x *= score.window(score.clock(duration), .003, .41)[:, None]
    # Keep the physical level of the shore bell consistent across takes.
    x = np.tanh(.65*x)
    x *= 32767 * 10**(-5/20) / np.max(np.abs(x))
    x += score.rng.random(x.shape, dtype='f') - score.rng.random(x.shape, dtype='f')
    score.OUT.mkdir(exist_ok=True, parents=True)
    wavfile.write(score.OUT/f"{name}.wav", score.HZ, np.rint(x).astype("<i2"))


def verify(name, duration, pattern):
    path = score.OUT/f"{name}.wav"
    with wave.open(str(path)) as wav:
        assert (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (44100, 2, 2)
        assert wav.getnframes() == round(duration * score.HZ)
    _, samples = wavfile.read(path)
    assert path.stat().st_size == 44 + 4*len(samples)
    x = samples.astype('f') / 32768
    assert np.abs(x[[0, -1]]).max() < .0001
    assert .54 < np.max(np.abs(x)) < .58

    def power(t):
        a = round(t*score.HZ)
        return 10*np.log10(np.mean(x[a:a+3528]**2))

    for start, length, _ in pattern:
        assert power(start) > -20
        decay = power(start) - power(start+.23)
        if length < .2:
            assert decay > 6.5
        else:
            assert decay < 6.5
    if name == "BellCall":
        assert power(ANSWER) > power(ANSWER-.11)+9
        print(f"Pilot reply {power(ANSWER):.1f} dBFS at {ANSWER:.3f} s")
    print(f"{name:10} {duration:.2f} s   RMS {10*np.log10(np.mean(x*x)):.1f} dBFS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Inspect existing files only")
    args = parser.parse_args()
    for key, (seconds, strikes) in RHYTHMS.items():
        if not args.verify:
            render(key, seconds, strikes)
        verify(key, seconds, strikes)


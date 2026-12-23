"""Render the three movements of TORRID — The Measure of Rain, in album order."""
from pathlib import Path

import numpy as np
from scipy.io import wavfile

import market_score
import trailer_score
from market_score import fiddle, oud, wind
from score import HZ, Room, bow, bronze, freq, wire
from trailer_score import final_mix, horn, skin

OUT = Path(__file__).resolve().parents[1] / "Art" / "OfficialScore"

# One phrase per two bars. Each entry carries onset, pitch and held beats.
PHRASES = [
    [(1, 62, 1.5), (2.75, 63, .6), (3.5, 57, 2.5)],
    [(0, 60, 1), (1.5, 58, 1), (3, 55, 3)],
    [(.5, 62, 1), (2, 65, .8), (3, 64, 1.5), (5, 60, 1.5)],
    [(0, 58, 2), (3, 57, 1), (5, 50, 2)],
    [(0, 69, 2), (2.5, 70, .7), (3.5, 64, 2.5)],
    [(0, 67, 2), (2.5, 65, 1), (4, 63, 2.5)],
    [(.5, 62, 1.5), (2.5, 63, .6), (3.5, 57, 1.5), (5.5, 60, 1)],
    [(0, 55, 1.5), (2, 57, 1), (4, 62, 3)],
]
CHANGES = [(38, 45, 53), (34, 41, 50), (36, 43, 52), (31, 43, 50),
           (41, 48, 57), (39, 46, 55), (34, 45, 53), (38, 45, 52)]
CUES = [("01 The Measure of Rain", 67), ("02 The Counterweight", 99),
        ("03 A Cup Between Us", 73)]


def render(index, title, bpm):
    trailer_score.seed(4091 + index)
    market_score.rng = trailer_score.rng
    beat = 60 / bpm
    room = Room(np.ceil(64 * beat + 5))
    for bar, (phrase, chord) in enumerate(zip(PHRASES, CHANGES)):
        start = bar * 8 * beat + .2
        bass, fifth, color = chord
        room.play(start, bow(bass, beat * 7.5), .22, -.18)
        if index == 0:
            room.play(start + beat, bow(fifth, beat * 6.6), .13, .36)
            room.play(start + 3 * beat, bronze(freq(color + 12), 3.2, .52), .08, .54)
            for offset, note, length in phrase:
                room.play(start + offset * beat, horn(note, length * beat, .39, -.25), .32, -.07)
        elif index == 1:
            for tick in range(16):
                accent = tick in (0, 3, 6, 8, 11, 14)
                pitch = (bass + 12, fifth + 12, color, fifth + 12)[tick % 4]
                room.play(start + tick * beat / 2, oud(pitch, .33), .24 if accent else .09, -.32)
                if accent:
                    room.play(start + tick * beat / 2, skin(63 if tick % 2 else 88, .45, .7), .28, .22)
            for offset, note, length in phrase:
                room.play(start + offset * beat, fiddle(note + 12, length * beat, -.3), .31, .09)
        else:
            for offset, note in ((0, bass + 12), (1.5, fifth + 12), (3, color + 12),
                                 (4.5, fifth + 12), (6.5, color)):
                room.play(start + beat * offset, wire(note, True), .17, -.4)
            for offset, note, length in phrase:
                room.play(start + beat * offset, wind(note + 12, beat * length, True), .31, .12)
        if 4 <= bar <= 6:
            room.play(start + beat * 2, bow(color + 7, beat * 4.4), .12, .47)
    mix = final_mix(room.render(2.7), (-19, -17, -20)[index])
    assert np.isfinite(mix).all() and abs(mix).max() < 1
    path = OUT / (title + ".wav")
    wavfile.write(path, HZ, np.rint(mix * 32767).astype("<i2"))
    rate, audio = wavfile.read(path, mmap=True)
    assert rate == HZ and audio.shape == mix.shape and audio.dtype == np.int16
    print(path.name, round(len(audio) / rate, 2), "seconds", flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (name, tempo) in enumerate(CUES):
        render(i, name, tempo)

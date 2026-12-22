"""Additional concert parts for the four-movement game master."""
from dataclasses import replace

from . import arrangement
from .arrangement import ENGINE, line
from .vault import below


def retake(s):
    # The new grand has real hammer layers. Let the key releases and damper
    # tails overlap. The right hand arrives just behind the low octaves.
    edited = []
    for n in s.notes:
        if n.part == "piano":
            n = replace(n, part="grand", db=n.db+(.5 if n.pitch >= 53 else -.7),
                        duration=n.duration*(1.058 if n.tone < .4 else 1),
                        time=n.time+(.013 if n.pitch >= 53 else 0))
        if n.part == "pedal":
            n = replace(n, db=n.db-2)
        if n.part in ("brake", "stick", "rim", "anvil", "snare"):
            n = replace(n, db=n.db-2.2)
        if s.index == 1 and n.part in ("shaker", "tambourine", "brake", "anvil"):
            n = replace(n, db=n.db-3.2)
        edited.append(n)
    s.notes = edited
    return s


def measure():
    s = retake(arrangement.measure())
    p = s.play
    # Let the pipe room come into focus around the exposed piano.
    p("pipes", .3, 26, 8.1, -10, .2, (-14, -5, 0, -2, -12))
    p("organ", 6.1, 57, 6.2, -16, .2, (-16, -5, 0, -3, -11))
    line(s, "bassoon", 19, [(0, 50, 2.41), (2.6, 53, 1.87), (5, 50, 2.22),
                            (7.7, 48, 2.07), (10, 46, 1.91), (12, 43, 2.6)],
         -9.1, .17, shape=(-6, 0, -.2, -6))
    line(s, "solo", 33.5, [(0, 69, 3.21), (3.41, 67, 1.31), (4.98, 69, 1.72),
                           (6.74, 70, 1.21), (8, 69, 1.84), (10, 67, 2.85)],
         -10.4, .15, shape=(-5, -.4, 0, -4))
    for j, (root, note) in enumerate(((33, 53), (40, 55), (31, 58), (39, 60),
                                     (34, 53), (33, 53), (31, 50), (38, 52))):
        p("bass_vib", 48+4*j, root, 3.66, -10, .14, (-6, -1, 0, -5), pan=.04)
        if j % 2:
            p("organ", 48+4*j, note, 3.9, -13, .41, (-8, -3, 0, -6))
    for j, note in enumerate((50, 50, 55, 57)):
        p("cello_trem", 80+4*j, note, 3.73, -14+j*2.4, .25, (-8, -2, 0, 1))
    for j, (root, fifth) in enumerate(((38, 45), (34, 41), (36, 43), (34, 43),
                                       (33, 41), (31, 43), (34, 41), (36, 43), (38, 45))):
        at = 96+j*4
        p("pipes", at, root-12 if root >= 34 else root, 3.86,
          -4.6 if j in (0, 4, 8) else -6.7, .3, (-1, 0, -2, -5))
        p("second", at+.07, fifth, 3.74, -6.1, .78, (-3, 0, -.2, -3), cents=-4)
        if 3 <= j <= 7:
            p("viola_trem", at, fifth+12, 3.76, -9, .69, (-5, -2, 0, -.3))
    p("solo", 128, 74, 6.11, -6, .19, (-4, 0, -2, -6, -15))
    return s


def counterweight():
    s = retake(arrangement.counterweight())
    p = s.play
    p("bass_trem", 4, 38, 8, -11, .14, (-17, -8, 0, -.3, -6))
    p("mute", 7.77, 51, 3.87, -10, .18, (-7, -.2, 0, -8))
    p("mute", 12, 50, 3.77, -7, .17, (-6, -2, 0, -2))
    line(s, "bassoon", 16, [(0, 38, 2.35), (3, 38, 1.71), (6, 39, 1.07),
                            (7.5, 39, 2.48), (12, 38, 2.92), (16, 36, 2.83),
                            (20, 34, 2.85), (24, 43, 2.75), (28, 45, 3.45)], -6.8, .67)
    for i, part in enumerate(("bass_trem", "cello_trem", "viola_trem")):
        at = 38+i*2
        p(part, at, (34, 43, 61)[i], 47.8-at, -9+i, .48, (-16, -6, -2, .5))
    # An echo through the stopped trumpet bell, timed to the lift's stall.
    line(s, "harmon", 81, [(0, 62, 2.82), (3.23, 63, 1.43), (4.97, 57, 3.43)], -12,
         .09, shape=(-13, -4, 0, -8))
    for j, pitch in enumerate((43, 45, 46, 48, 50, 51, 50, 49)):
        p("second", 96+j*4, pitch, 3.81 if j < 7 else 1.72, -11+1.23*j, .22+j*.09)
    for j, name in enumerate("Dm Bb Cm Gm Dm F Eb Gm Bb C Dm A".split()):
        at = 128+4*j
        root, fifth, _, high = ENGINE[name]
        duration = 1.46 if j == 11 else 3.77
        p("second", at, fifth, duration, -4.4, .9, (-2, 0, -.5, -3), delay=.031)
        p("bass_trem", at, root, duration, -5.5, .7)
        if j in (0, 4, 8, 10):
            p("pipes", at, root-12, 3.75, -3.9, .42, (0, -1, -3, -8))
            p("great", at, high, 3.75, -9, .6, (-3, 0, -2, -4))
    p("pipes", 184, 26, 8.5, -3, .46, (0, -2, -4, -12, -28))
    return s


def cup():
    s = retake(arrangement.cup())
    p = s.play
    p("organ", 2, 57, 6.61, -15, .24, (-16, -3, 0, -5, -11))
    line(s, "solo", 12, [(0, 72, 2.52), (2.86, 70, 1.73), (4.91, 69, 3.67),
                         (9, 67, 2.91)], -12.4, .19, shape=(-9, -2, 0, -5))
    line(s, "bassoon", 25, [(0, 41, 1.89), (2, 40, 3), (5, 39, 2.89),
                            (8, 38, 2.8)], -10.4, .16, shape=(-6, -1, 0, -7))
    # A single violin comes out of the section, then steps back at the modulation.
    line(s, "solo", 60, [(0, 74, 2.13), (2.28, 75, .64), (3, 69, 2.48),
                         (6, 72, 1.38), (7.53, 70, 1.36), (9, 67, 2.51),
                         (12, 74, 1.38), (13.59, 77, 1.28), (15, 76, 1.93),
                         (17, 72, .91), (18, 74, 2.43), (20.57, 77, 1.21),
                         (22, 79, 1.91), (24, 81, 2.57, -1.7)],
         -6.4, .26, shape=(-3, 0, -.2, -3), pan=-.11, delay=-.031)
    for j, pitch in enumerate((48, 55, 53, 52, 54, 52, 59, 54)):
        p("organ", 72+j*3, pitch, 3.06, -11.5, .4, (-4, -1, 0, -4))
    p("pipes", 84, 38, 5.73, -9.5, .38, (-3, -1, 0, -3, -13))
    p("solo", 107.99, 69, 6.71, -15, .23, (-12, -3, 0, -8, -19))
    return s


MOVEMENTS = measure, counterweight, below, cup
TITLES = ("01 The Measure of Rain", "02 The Counterweight",
          "03 No Water Below", "04 A Cup Between Us")

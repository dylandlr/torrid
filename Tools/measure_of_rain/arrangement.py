"""Three movements for Torrid. All pitches are concert MIDI, times in score beats."""
from official_score import PHRASES
from .performance import Score


def line(s, part, start, notes, db, tone=.4, octave=0, **kw):
    """Each entry is onset, note, duration and optional local dynamic."""
    for offset, pitch, hold, *accent in notes:
        s.play(part, start+offset, pitch+octave, hold, db+sum(accent), tone, **kw)


def glint(s, at, pitch, level, duration=3):
    """The little metallic double attack heard in all three movements."""
    s.play("harp", at, pitch, duration, level, .52, pan=-.38)
    s.play("psaltery", at, pitch+12, duration*.73, level-10, .22, delay=.038)


def lift(s, beat, db, short=False):
    # Align the crest of the suspended cymbal with the downbeat.
    s.play("wash" if short else "swell", beat, 0, min(7, s.grid[-1]-beat),
           db, delay=-1.23 if short else -3.53)


def impact(s, at, root, db, weight=0):
    s.play("gran_cassa", at, -3, 3.3, db+2, .75)
    s.play("room_drum", at, 0, 4, db, .80, delay=.026)
    s.play("timpani", at, root, 3, db+1, .72, delay=-.021)
    s.play("pedal", at, root-12, 2.9, db+weight+2, shape=(0, -2, -6, -13))


def measure():
    s = Score(0, [(0, 63), (5, 67), (13, 64), (15, 58), (17, 67), (30, 69),
                  (38, 66), (45, 64), (49, 70), (61, 73), (72, 68), (78, 61),
                  (80, 69), (91, 77), (94, 74), (95.7, 66), (97, 73), (110, 75),
                  (120, 71), (126, 68), (128, 56), (132, 62), (140, 52), (144, 47)], 4)
    p = s.play
    # Two exposed calls. The high wire speaks a fraction after the hammers.
    line(s, "piano", 0, [(0, 62, 4), (1.72, 63, 2.1, -1), (2.54, 57, 5, 1),
                          (6, 50, 5, -5), (8, 60, 3.4), (9.5, 58, 3.8, -1),
                          (11, 55, 4.6, -1), (14.4, 57, 2, -5)], -3, .19)
    glint(s, .04, 62, -12, 4)
    p("bowed", 1.38, 69, 6.3, -18, shape=(-12, -3, 0, -4, -17))
    p("bass", 2.4, 38, 5.5, -6, .1, (-15, -4, 0, -3, -7))
    p("cello", 4.2, 45, 3.9, -10, .2, (-14, -2, 0, -7))
    p("harp", 7.5, 53, 4, -14, .28)
    p("bass", 8, 34, 4, -8, .1)
    p("viola", 8, 62, 4, -12, .2, (-10, -3, 0, -2))
    p("cello", 8, 41, 3.86, -10, .1)
    p("cello", 12, 43, 4.1, -8, .2, (-4, 0, -2, -6))
    p("viola", 12, 58, 3.8, -12, .1)
    p("violin", 10.9, 69, 4.8, -15, .24, (-18, -6, 0, -3, -12))
    glint(s, 12.53, 62, -13)

    # The sixteen original bars. The horn passes to cello, then high strings.
    for j, melody in enumerate(PHRASES):
        at = 16+j*8
        part = ("horn", "horn", "cello", "cello", "violin", "violin", "horn", "horn")[j]
        octave = 12 if j in (4, 5) else 0
        level = (-1, -1.5, 0, -1, .8, 0, 1, 0)[j]
        tone = (.24, .26, .63, .52, .4, .38, .44, .39)[j]
        for k, (t, pitch, hold) in enumerate(melody):
            last = k == len(melody)-1
            length = hold+.16 if last else min(hold+.23, melody[k+1][0]-t-.022)
            curve = (-1.7, 0, -.5, -3) if not last else (-2, 0, .6, -1, -6)
            p(part, at+t, pitch+octave, length, level-(k%2)*.8, tone, curve)
        if j in (4, 5, 6):
            line(s, "viola", at, melody, level-4, .63, shape=(-4, 0, -1, -3))
        if j in (6, 7):
            line(s, "violin", at, melody, level-4.5, .24, 12, delay=.048)

    # One line per inner voice. Long notes rise across the lead's rests.
    chords = [
        # contrabass, cellos, violas, upper divisi, level
        (38, 45, 53, 69, -5), (38, 50, 57, 65, -6),
        (34, 41, 50, 65, -5), (31, 43, 58, 62, -6),
        (36, 43, 55, 67, -5), (40, 45, 52, 69, -6),
        (31, 43, 50, 65, -5), (41, 45, 57, 62, -6),
        (33, 48, 53, 72, -3), (40, 43, 60, 67, -4),
        (31, 46, 51, 70, -3), (39, 48, 55, 72, -4),
        (34, 41, 50, 65, -3), (33, 48, 53, 65, -4),
        (31, 43, 58, 62, -3), (38, 45, 53, 64, -5),
    ]
    for j, (root, tenor, inner, top, level) in enumerate(chords):
        at = 16+j*4
        p("bass", at, root, 3.93, level, .29, (-2, 0, -.5, -2))
        p("cello", at+.05, tenor, 3.95, level-2, .23, (-4, 0, -1, -2), pan=.40)
        p("viola", at+.03, inner, 3.94, level-4, .19, (-5, -1, 0, -2))
        p("violin", at+.12, top, 3.8, level-6, .23, (-10, -3, 0, -2), pan=.14)
        if j in (0, 2, 6, 8, 10, 12, 14):
            p("piano", at, root, 5.5, level-5, .32)
            p("piano", at+.027, root+12, 4.4, level-10, .26)
        if j >= 6:
            p("harp", at+.45, tenor, 2.78, level-6, .57)
            p("harp", at+1, inner, 2.7, level-7, .48)
            p("harp", at+2.5, top, 2, level-8, .44)
    line(s, "violin", 20, [(1.6, 65, 1, -4), (2.8, 67, 1.16), (4, 69, 3.3, -1),
                          (7.5, 70, 2), (9.5, 69, 1), (10.5, 67, 1.4, -2)], -9, .1)
    line(s, "flute", 29, [(0, 74, 1.26), (1.5, 77, .63), (2.3, 76, 1.8),
                         (5.5, 72, 2, -4)], -9, .46)
    line(s, "clarinet", 37, [(0, 64, 1.8), (2, 65, .93), (3, 62, 3.3), (6.9, 57, 2.5)], -8)
    line(s, "violin", 39, [(1, 67, 2.36), (3.5, 69, 1.4), (5, 72, 2),
                            (7, 74, .8), (8, 76, .95)], -7, .22, shape=(-5, 0, -1))
    p("roll", 44, 41, 4, -7, .15, (-24, -15, -8, 0))
    lift(s, 48, -14)
    impact(s, 48, 45, -5)
    line(s, "horn", 50, [(2, 60, 2.5), (4.6, 58, 1.2), (6, 55, 3.5), (10, 60, 2.9),
                          (13, 58, 1.2)], -5, .30)
    line(s, "flute", 61, [(1, 79, 1.29), (2.5, 77, .9), (3.5, 74, 2.3), (6, 72, 2)], -8)
    glint(s, 70.5, 72, -10)
    p("bowed", 73, 69, 7, -13, shape=(-12, -6, 0, -2, -10))

    # Pressure rising under the viaduct. Short bows contract from 3+3+2 into straight eighths.
    for j, (root, fifth, color) in enumerate(((38, 45, 53), (38, 46, 55), (31, 43, 50), (33, 45, 52))):
        at = 80+j*4
        p("bass", at, root, 3.6, -5+j*1.6, .54)
        p("tremolo", at, color+12, 3.85, -12+2*j, .42, (-7, -3, -1, 1))
        for k in range(8 if j < 3 else 7):
            accent = k in (0, 3, 6)
            d = -7 + 2*j + (5 if accent else -1)
            p("cello_short", at+k/2, (root+12, fifth, color, fifth)[k%4], .66, d, .69 if accent else .34)
            if j >= 1:
                p("viola_short", at+k/2, (color, fifth+12)[k%2], .55, d-3, .37, pan=-.23)
            if accent:
                p("frame", at+k/2, -5+k, 1, d, .6)
        p("timpani", at, root+12 if root < 36 else root, 2, -7+j, .33)
    line(s, "horn", 80, [(1, 50, 2.5), (4, 51, 2.8), (8, 55, 2.7),
                          (11.1, 58, .84, 1), (12, 57, 2.9, 2)], -3, .5)
    line(s, "violin", 83, [(1, 70, 2.85), (4, 72, 1), (5, 74, 1.9), (7, 77, 2),
                            (9, 76, 2), (11, 73, 1.2, 1)], -4, .6)
    p("roll", 91, 45, 4.5, 0, .7, (-20, -10, -5, 0))
    lift(s, 96, -8)
    p("gong", 95.97, -3, 10, -13)

    # The return puts the call in octaves over a descending bass and a separate countermelody.
    return_line = [
        (0, 62, 2.24), (2.32, 63, .66), (3.04, 57, 3.65),
        (8, 60, 1.4), (9.53, 58, 1.37, -.7), (11, 55, 3.68),
        (16, 69, 2.35, 1), (18.46, 70, .89), (19.5, 64, 2.33),
        (22, 67, 2), (24, 65, 2.38), (26.47, 63, 1.48), (28, 62, 1.96),
        (30, 60, .92), (31, 57, .94)]
    line(s, "violin", 96, return_line, 1.8, .79, 12, pan=-.26, shape=(-2, .5, 0, -1))
    line(s, "viola", 96, return_line, -.8, .68, delay=.021, pan=.04)
    for part, pitch, hold, level in (("violin", 74, 6.2, 2), ("viola", 62, 5.3, 0),
                                     ("horn", 62, 4.1, 2), ("horn", 50, 5, -2)):
        p(part, 128, pitch, hold, level, .63, (-2, 1, 0, -3, -7, -13, -25))
    for i, pitch, hold, *a in return_line:
        p("horn", 96+i, pitch if pitch < 66 else pitch-12, hold, 2+sum(a), .55, (-1, .5, 0, -2))
        p("horn", 96+i, pitch-12, hold-.06, -2, .48, (-3, 0, -2),
          pan=.1, alternate=True, delay=.048, cents=-4)
    line(s, "cello", 96, [(0, 53, 3.5), (4, 53, 1.9), (6, 55, 1), (7, 58, 1), (8, 60, 2.8),
                           (11, 58, 1), (12, 62, 2), (14, 60, .96), (15, 58, .95),
                           (16, 57, 2.28), (18.45, 53, 1.42), (20, 55, 2), (22, 58, 1.9),
                           (24, 62, 2.30), (26.45, 58, 1.46),
                           (28, 55, 1.86), (30, 52, 1.8), (32, 53, 5)], .1, .7)
    for j, (root, fifth, color, high) in enumerate([
            (38, 45, 53, 69), (34, 41, 50, 65), (36, 43, 51, 67), (34, 43, 50, 70),
            (33, 41, 48, 72), (31, 43, 51, 70), (34, 41, 50, 69), (36, 43, 52, 67),
            (38, 45, 53, 69)]):
        at = 96+4*j
        if j in (0, 4, 8):
            impact(s, at, root+(12 if root < 36 else 0), 2, -1)
            p("cymbal", at, -3, 7, -11)
        else:
            p("pedal", at, root, 3.8, .4, shape=(-3, 0, -2, -4))
        p("bass", at, root, 4, 1.5, .64)
        p("tuba", at+.01, root, 3.77, -1.5, .52)
        p("trombone", at, fifth, 3.8, -2.5, .56, (-3, 0, 0, -2))
        p("violin", at+.05, high, 3.9, -4, .26, (-5, 0, -1), alternate=True, pan=.36)
        p("piano", at, root, 4, -3, .79)
        if j == 8:
            break
        for k in range(8):
            accent = k in (0, 3, 6)
            t = at+k/2
            p("cello_short", t, (root+12, fifth, color, fifth)[k%4], .67,
              1 if accent else -3, .83 if accent else .32, pan=.43)
            if j >= 2:
                p("viola_short", t+.017, (fifth+12, color+12, high, color+12)[k%4],
                  .5, -2 if accent else -6, .65 if accent else .3, pan=-.4)
            if accent:
                p("low_tom", t, (-5, 0, -3)[k//3], 1.34, 2 if not k else -1, .6)
                p("bass_short", t, root, .9, 0, .65)
                p("frame", t, k-6, .87, -2, .7)
            elif k in (2, 5, 7) and j in (1, 3, 5, 6):
                p("rim", t, -3, .61, -5, .4)
        if j in (3, 7):
            lift(s, at+4, -11, True)
            for k in range(4):
                p("high_tom", at+3+k*.25, k-2, .66, -5+k*1.6, .65)
    # The city falls away, leaving the piano and the high ringing wire.
    p("bowed", 129, 74, 9.4, -10, shape=(-9, 0, -3, -15))
    p("bass", 131.8, 38, 6, -5, .14, (-4, 0, -4, -9, -17))
    p("cello", 132, 45, 7.5, -5, .14, (-7, 0, -3, -10))
    p("viola", 132, 52, 6.8, -11, .17, (-7, 0, -4, -12))
    line(s, "piano", 133, [(0, 62, 5), (1.85, 63, 2, -2), (2.79, 57, 6.7, -1),
                            (5, 50, 5.95, -2), (5.09, 64, 5.5, -5)], -3, .16)
    glint(s, 138.2, 69, -15, 4)
    # An octave below the keys, keep the attack of a concert grand but lengthen
    # the resonance with two tuned, slowed bowed bars at opposite sides of the stage.
    p("piano", 0, 38, 7.6, -7, .10, delay=.019)
    p("piano", .045, 45, 5.5, -11.5, .12)
    p("bowed", 0, 50, 8.1, -10.6, .5, (-4, 0, -.5, -2, -6, -12), pan=-.36)
    p("bowed", 0, 62, 5.2, -13, .4, (0, -1, -3, -13), pan=.47, cents=4, alternate=True)
    p("pedal", .26, 26, 7.5, -10, shape=(-10, -2, 0, -1, -4, -11))
    p("psaltery", 2.58, 69, 3.4, -17, .11, pan=-.36)
    p("harp", 5.1, 65, 4.1, -15, .23, pan=.38)
    p("harp", 5.65, 64, 1.6, -17, .22, pan=.4)
    p("bowed", 9, 50, 7.2, -11, .4, (-10, -6, 0, -5, -14), pan=.26)
    p("roll", 12, 38, 4.09, -10, .26, (-19, -12, -7, 0))
    p("gran_cassa", 16, -6, 4, -7, .26)
    # Answer the end of each phrase with a falling echo across the stage.
    for at, key in ((21.95, 69), (30.92, 67), (38.48, 64), (52.96, 72), (68.91, 69)):
        p("piano", at, key, 3.7, -9.5, .22)
        p("harp", at+.51, key-2, 1.62, -12.5, .34, pan=.36)
    for j, key in enumerate((33, 40, 31, 39, 34, 33, 31)):
        at = 48+j*4
        for k in (0, 1.5, 3):
            p("bass_pizz", at+k, key, 1.23, -5 if k == 0 else -8, .37)
        if j % 2 == 0:
            p("frame", at, -6, 1.51, -6, .5)
            p("frame", at+3, -2, 1.27, -10, .34)
    for j in range(8):
        at = 96+j*4
        p("stick", at+1.5, -4, 1.5, -2, .69)
        p("stick", at+3, -6, 1.5, -3, .69)
        if j % 2 == 1:
            p("snare", at+3, -9, 1.62, -3.5, .68)
            p("tambourine", at+3.5, -6, 1.61, -9, .33)
        if j > 2:
            for k in (1, 3.5):
                p("shaker", at+k, -4, .52, -13, .39)
    p("bowed", 132, 50, 9.9, -10, .31, (-5, 0, -.5, -4, -12), pan=-.28)
    return s


# Bass, fifth, characteristic note, top of the short string figure.
ENGINE = {
    "Dm": (38, 45, 53, 62), "Eb": (39, 46, 55, 63), "Cm": (36, 43, 51, 60),
    "Bb": (34, 41, 50, 58), "Gm": (31, 43, 50, 58), "A": (33, 45, 52, 61),
    "F": (41, 48, 57, 65), "C": (36, 43, 52, 60), "D5": (38, 45, 50, 57),
}


def mechanism(s, start, changes, drive, stage):
    """Independent cycles. Bows in eight, drums in 3+3+2 and a four-bar metal reply."""
    p = s.play
    for bar, (name, level) in enumerate(zip(changes.split(), drive, strict=True)):
        root, fifth, color, high = ENGINE[name]
        at = start+4*bar
        stop = at in (76, 124, 172)
        count = 5 if stop else 8
        accents = (0, 2, 5) if bar % 4 == 3 and not stop else (0, 3, 6)
        if stage:
            length = 1.73 if stop else 3.71
            p("pedal", at, root, length, level-1, shape=(0, -2, -3, -7))
            p("bass", at, root, length, level-2, .57, (-1, 0, -3, -5))
            if bar % 2 == 0 and stage > 1:
                p("timpani", at, root if root >= 38 else root+12, 2.75, level, .68)
        for k in range(count):
            t = at+k/2
            strong = k in accents
            d = level + (1 if k == 0 else 0 if strong else -4.0)
            vel = .73 if strong else .28
            if not stage:
                if strong:
                    p("bass_pizz", t, root, 1.3, d, vel)
                    p("wood", t, (0, -5, 3)[k//3], .8, d-2, .53, pan=-.29)
                if bar > 0:
                    p("cello_pizz", t, (root+12, fifth, color, fifth)[k%4], 1.12, d-2, vel)
                if bar >= 2 and not strong:
                    p("rim", t, k-7, .65, d-2, .23)
            else:
                stroke = (root+12, fifth, color, fifth, root+12, color, high, fifth)
                if bar % 4 == 2:
                    stroke = (fifth, root+12, fifth, high, color, fifth, root+12, fifth)
                p("cello_short", t, stroke[k], .57, d+1.8, vel, pan=.30)
                if strong:
                    p("bass_short", t, root, .84, d-1, vel)
                    p("frame", t, -5+int(k/2), .75, d-.5, vel, pan=-.36)
                if (stage >= 2 or bar >= 4) and (stage > 1 or k % 2):
                    pitch = (high, color+12, fifth+12, high, color+12, high, fifth+12, high)[k]
                    p("viola_short", t, pitch, .48, d+.5, vel, pan=-.28, delay=.015)
                if stage >= 2:
                    if k in (1, 2, 4, 5, 7):
                        p("rim", t, -1 if k in (1, 5) else -5, .52, d-1, .31)
                    if bar % 2 == 1 and k in (1, 4, 7):
                        p("wood", t+.25, k-10, .49, d-2.5, .5)
                    if stage == 3 and k % 2:
                        p("violin_short", t, (high+12, color+12, fifth+24, high+12)[k//2],
                          .49, level-2.5, .5, pan=-.49)
            if strong and (stage or bar >= 2):
                p("low_tom", t, (-4, -1, -5)[k//3], 1.06, d-1, vel, pan=.24)
                if stage >= 2:
                    p("stick", t+.027, -5+k//2, .92, d-1.5, .6, pan=-.3)
                if k == 0 and stage:
                    p("gran_cassa", t, -2, 1.99, d+.5, .72)
            if stage and bar % 4 == 3 and k in (5, 7):
                p("high_tom", t+.25, k-5, .71, d+2, .79, pan=.43)
        if bar % 4 in (0, 2):
            p("brake", at+(.75 if bar % 4 else 3.5), -7, 1.9, level-7, .3)
        if stage >= 2 and bar % 4 == 1:
            p("anvil", at+1.49, -9, 2.2, level-8, .37)


def counterweight():
    s = Score(1, [(0, 102), (8, 106), (16, 112), (36, 115), (48, 119),
                  (64, 120), (76, 116), (80, 90), (87, 95), (96, 105), (112, 114),
                  (125, 122), (127, 96), (128, 121), (144, 124), (162, 126),
                  (174, 120), (176, 111), (182, 103), (188, 84), (196, 82)], 3.2)
    p = s.play
    # The ratchet starts by itself. A very high bowed note creeps into the gaps.
    mechanism(s, 0, "D5 D5 Eb D5", [-6, -6, -5, -3], 0)
    p("bowed", 2, 69, 10, -14, shape=(-18, -6, -1, -4, -18))
    p("tremolo", 7, 74, 8.6, -8, .3, (-20, -10, -4, -1, 0))
    p("tremolo", 9, 75, 6.5, -13, .21, (-14, -6, 0, -4))
    p("roll", 12, 50, 3.77, -5, .36, (-22, -15, -8, -1))
    lift(s, 16, -12, True)
    mechanism(s, 16, "Dm Dm Eb D5 Cm Bb Gm A", [-3, -5, -3, -3, -2, -3, -1, 0], 1)
    # Splinter the call into orders for low brass.
    orders = [(0, 50, 1.38), (2.98, 50, .65, -1), (6, 51, .87), (7.51, 45, 2.6),
              (12, 50, 2.91), (16, 48, 1.99), (19, 46, .8), (20, 46, 2),
              (24, 43, 2.8), (27, 46, .86), (28, 45, 3.22, 1)]
    line(s, "trombone", 16, orders, 0, .54, shape=(-1, 0, -2))
    line(s, "horn", 16, orders, -2, .62, 12, delay=.031)
    line(s, "violin", 32, [(0, 67, 3), (3.96, 69, 1.6), (5.5, 70, 2.47),
                           (8, 74, 2.7), (11, 70, .78), (12, 69, 3.78)], -4, .43)
    for i in (0, 8, 16, 24):
        p("piano", 16+i, (38, 39, 36, 31)[i//8], 4, -5, .59)
    p("cymbal", 47.97, -4, 7, -10)
    mechanism(s, 48, "Dm F C Gm Bb Eb Gm A", [0, -2, -1, -.5, 0, -1, 1, 1], 2)
    strain = [(0, 62, 2.47), (2.5, 63, .8), (3.46, 57, 2.4),
              (6, 60, 1.45), (7.5, 62, 1.4), (9, 60, 2.8), (12, 58, 2.18),
              (14.45, 57, 1.41), (16, 65, 2.4), (18.5, 62, 1.38), (20, 63, 1.42),
              (21.5, 67, 2.33), (24, 70, 1.72), (26, 69, .89), (27, 67, .93),
              (28, 64, 1.64)]
    line(s, "violin", 48, strain, 1, .63, 12, shape=(-2, 0, -.7, -2))
    line(s, "viola", 48, strain, -.9, .66, delay=.014)
    for j, name in enumerate("Dm F C Gm Bb Eb Gm A".split()):
        root, fifth, _, _ = ENGINE[name]
        at = 48+j*4
        for k in ([0, 1.5] if j % 2 or j == 7 else [0, 3]):
            p("trombone_short", at+k, root+12, .73, .8, .78)
            p("horn_short", at+k, fifth+12, .74, -1, .71, delay=.016)
    p("roll", 73, 45, 4.38, -.5, .75, (-16, -8, -3, 0))
    # A stalled lift. Eight beats of sparse wire, then the horn catches its breath.
    p("gong", 78, -8, 12, -9)
    line(s, "piano", 80, [(0, 50, 4), (1.5, 57, 3.5, -2), (3, 63, 1.9),
                            (4, 62, 4.73), (7, 57, 2.5, -2), (8, 48, 4),
                            (10, 55, 2, -3), (12, 46, 3.7), (13.5, 53, 3, -3)], -5, .26)
    glint(s, 84, 62, -9)
    p("bowed", 82, 69, 8.8, -14, shape=(-12, -3, 0, -5, -18))
    line(s, "horn", 86, [(0, 60, 2.3), (2.5, 58, 2), (5, 55, 3.2)], -3, .21)
    p("bass", 88, 36, 4, -7, .25)
    p("bass", 92, 34, 4, -7, .29)
    for j in range(8):
        p("wood", 88+j, -7+(j % 2)*3, .8, -15+j*.9, .4)
    mechanism(s, 96, "Gm Gm Bb C Dm Eb D5 A", [-6, -5, -5, -3, -1, 0, .7, 2], 2)
    for j, pitch in enumerate((55, 57, 58, 60, 62, 63, 62, 61)):
        at = 96+j*4
        hold = 3.93 if j < 7 else 1.85
        p("cello", at, pitch, hold, -4+j*.84, .63, (-2, -.7, 0, -1))
        p("tremolo", at, pitch+12, hold, -12+j*1.3, .49, (-6, -3, 0, -1))
        if j > 2:
            p("horn", at, pitch, hold, -4+j*.8, .57, (-5, -1, 0, 0))
        if 4 <= j < 7:
            for k in range(8):
                p("violin_short", at+.25+k*.5, pitch+12+(7 if k%2 else 0), .4, -5+k*.32, .59)
    p("roll", 119, 45, 6.87, 2, .81, (-18, -12, -6, 0))
    p("swell", 126, 0, 6.61, -8, delay=-3.52)
    # Leave the downbeat unprepared after a complete break in the machinery.
    impact(s, 128, 38, 3.5)
    p("cymbal", 128, -2, 6.35, -8)
    mechanism(s, 128, "Dm Bb Cm Gm Dm F Eb Gm Bb C Dm A", [1, 0, 1, .3, 1, .6, 1, 1, 2, 1, 2, 2], 3)
    main = [(0, 62, 2.47), (2.5, 63, .88), (3.5, 57, 3.7), (8, 60, 1.41),
            (9.5, 58, 1.33), (11, 55, 3.46), (16, 62, 1.43), (17.5, 65, 1.4),
            (19, 69, 2.73), (22, 67, 1.97), (24, 63, 2.36), (26.5, 62, 1.4),
            (28, 58, 2.87), (31, 60, .86), (32, 62, 2.45), (34.5, 65, 1.4),
            (36, 67, 1.39), (37.5, 64, 2.35), (40, 62, 2.47), (42.5, 63, 1.31),
            (44, 57, 1.41)]
    line(s, "horn", 128, main, 3, .62, shape=(-1, .5, -1))
    line(s, "trombone", 128, main, 1.1, .75, -12, delay=.028)
    line(s, "violin", 128, main, 1.9, .82, 12, pan=-.23, delay=-.015)
    for j, name in enumerate("Dm Bb Cm Gm Dm F Eb Gm Bb C Dm A".split()):
        at = 128+j*4
        root, fifth, color, high = ENGINE[name]
        dur = 1.51 if j == 11 else 3.8
        p("tuba", at, root, dur, .25, .6)
        p("viola", at, color+12, dur, -3.5, .69, (-5, -1, 0, -3))
        if j in (3, 7):
            lift(s, at+4, -8, True)
            p("room_drum", at+4, -3, 3.6, 3, .82)
    p("roll", 169, 45, 4.62, 2, .71, (-12, -6, -3, 0))
    # Three gear stops, spaced to the original call. Let the last iron strike decay.
    for j, (at, pitch) in enumerate(((176, 50), (178.55, 51), (181.55, 45), (184, 50))):
        length = (.84, .73, .76, 2.62)[j]
        impact(s, at, pitch-12 if pitch >= 50 else pitch, 3.7-j*.55)
        p("trombone", at, pitch, length, 2, .72, (-1, 0, -1, -6))
        p("horn_short", at, pitch+12, 1.13, 2, .82)
        p("cello_short", at, pitch, .94, 2, .73)
        p("violin", at, pitch+24, length, .6, .81, (-1, 0, -1, -6))
        p("anvil", at, -10, 2.19, -6-j, .61)
    p("piano", 184, 26, 10, -.5, .69)
    p("gong", 184, -3, 10, -7)
    p("brake", 187, -7, 3.2, -10, .21)
    p("wood", 188.7, -5, .86, -15, .19)
    # Different stick and skin articulations on either side of the short bows.
    # The sixteenths disappear as the weight stalls.
    for at in range(8, 176, 4):
        if 80 <= at < 96:
            continue
        stop = at in (76, 124, 172)
        drive = -6 if at < 32 or 96 <= at < 108 else -3 if at < 116 else 0
        if at % 8 == 4 or at in (112, 120, 128, 144, 168):
            for k in range(5 if stop else 8):
                p("shaker", at+k/2, k%2-3, .6, drive-(13 if k%2 else 16), .4)
        if 32 <= at < 80 or at >= 108:
            for k in ([1.5] if stop else [1.5, 3]):
                p("snare", at+k, -6 if k == 1.5 else -9, 1.34, drive-3.5, .62)
            if at % 8 == 0:
                p("tambourine", at, -4, 1.66, drive-7.6, .54)
        if at in (44, 60, 112, 120, 140, 156, 168):
            for j in range(4):
                p("snare", at+3+.25*j, -8+j, .83, drive-6+1.53*j, .36+.19*j)
        elif at % 8 == 4 and not stop:
            p("stick", at+3.75, -3, .54, drive-3, .48)
    for at in (176, 178.55, 181.55, 184):
        p("snare", at, -8, 1.89, 2, .81, delay=.023)
        p("stick", at, -6, 1.37, 2, .71)
        p("tambourine", at, -4, 1.29, -6.5, .83)
    return s


def cup():
    # A slow three. Pull back on each fourth bar to leave a breath for the wind solo.
    s = Score(2, [(0, 56), (4, 61), (10, 57), (12, 62), (19, 65), (23, 55),
                  (25, 64), (32, 67), (36, 63), (41, 65), (46, 56), (50, 62),
                  (53, 60), (57, 56), (60, 64), (69, 69), (73, 67), (79, 72),
                  (84, 66), (90, 68), (94, 59), (96, 53), (101, 57), (107, 49),
                  (109, 54), (114, 45), (120, 43)], 2.3)
    p = s.play
    question = [(0, 62, 1.48), (1.66, 63, .63, -1.4), (2.42, 57, 2.68, -.5),
                (6, 60, 1.21), (7.35, 58, .98, -.5), (8.48, 55, 2.29, -1)]
    line(s, "clarinet", 0, question, -3, .13, shape=(-2.5, 0, -.2, -1, -5))
    p("piano", 3.23, 50, 4.4, -8, .11)
    p("harp", 4.7, 57, 3.6, -10, .39)
    p("piano", 6, 46, 4.4, -7, .13)
    p("piano", 6.1, 53, 4, -12, .15)
    p("cello", 7.2, 50, 4.64, -8, .2, (-16, -5, 0, -2, -6))
    p("harp", 9.1, 43, 3.5, -7, .30)
    glint(s, 10.54, 62, -11)
    reply = [(0, 62, 1.24), (1.45, 65, .75), (2.34, 64, 1.71, -1), (4.25, 60, 1.18),
             (6, 58, 1.78), (8, 57, .99), (9.12, 50, 2.07, -1)]
    line(s, "clarinet", 12, reply, -2.6, .17, shape=(-2, 0, -1, -4))
    line(s, "piano", 12, [(0, 48, 4), (.88, 55, 3.8, -3), (1.97, 60, 2.3, -4),
                           (3, 40, 4.1), (4.08, 55, 2, -4), (6, 43, 4),
                           (7.07, 50, 3, -4), (8.17, 53, 2, -4), (9, 38, 5),
                           (10.07, 45, 3, -2), (11.05, 53, 3.5, -3)], -6.7, .20)
    p("viola", 14.8, 55, 3.28, -10, .16, (-15, -5, 0, -2))
    p("viola", 18, 62, 4.69, -9, .2, (-3, -1, 0, -3, -8))
    p("bowed", 18.7, 69, 5.55, -15, shape=(-12, 0, -2, -13))
    # The lower desk answers with the second half of the theme, now in triple time.
    song = [(0, 57, 1.45), (1.5, 58, .83), (2.43, 52, 2.58),
            (6, 55, 1.51), (7.63, 53, 1.18), (9, 51, 2.47),
            (12, 50, 1.7), (13.77, 51, .54), (14.42, 45, 1.54), (16.15, 48, 1.36),
            (18, 43, 1.68, -.7), (20, 45, .96), (21.1, 50, 2.76)]
    line(s, "cello", 24, song, .2, .27, shape=(-2, -.3, 0, -3), pan=.13)
    for j, (root, mid, top) in enumerate([(41, 48, 60), (40, 48, 55), (39, 46, 58),
                                          (36, 43, 60), (34, 41, 58), (33, 41, 57),
                                          (31, 43, 58), (38, 45, 57)]):
        at = 24+j*3
        p("bass_pizz", at, root, 2.68, -6, .15, pan=.26)
        p("piano", at+.05, mid, 3.12, -7, .25)
        p("harp", at+.94, top, 2.4, -9, .32)
        if j != 7:
            p("harp", at+2.10, mid+12, 2.5, -10, .33)
        p("viola", at+.12, top, 2.92, -8, .35, (-6, -.6, 0, -3))
    line(s, "flute", 27, [(0, 72, 1.6), (1.74, 74, .86, -1), (3, 70, 1.73),
                          (5, 67, 2.39, -2), (9, 65, 2.7), (12, 69, 1.34),
                          (13.48, 67, 1.5), (15, 62, 2.21, -2)], -5, .5)
    line(s, "violin", 36, [(0, 65, 3), (3, 60, 2.96), (6, 62, 3), (9, 64, 2.78)],
         -10, .18, shape=(-9, -1, 0, -3))
    p("piano", 45, 38, 6, -5.7, .2)
    # The intimate centre, with reversed roles for clarinet and wire.
    line(s, "piano", 47.8, [(0, 74, 3.66), (1.8, 75, 1.4, -2), (2.66, 69, 4.5),
                             (6.2, 72, 3), (7.64, 70, 3.5, -1), (8.7, 67, 4.8, -1)], -5, .12)
    p("harp", 48, 50, 5, -9, .3)
    p("harp", 50.9, 57, 4.5, -10, .36)
    p("harp", 53.93, 46, 4, -9, .4)
    p("cello", 53.98, 41, 3, -7, .17, (-11, -2, 0, -2))
    p("cello", 57, 43, 3, -5, .22, (-2, 0, -1))
    line(s, "clarinet", 51, [(0, 57, 2.4), (3, 58, 2.17), (6, 62, 2.6)], -6, .18)
    p("bowed", 54, 74, 6.3, -14, shape=(-17, -10, -3, 0, -7))
    # Broaden the upper strings. Their long line crosses the bar at the top of the arc.
    arch = [(0, 74, 2.14), (2.25, 75, .68), (3, 69, 2.49),
            (6, 72, 1.48), (7.5, 70, 1.45), (9, 67, 2.54),
            (12, 74, 1.46), (13.56, 77, 1.33), (15, 76, 1.9), (17, 72, .97),
            (18, 74, 2.47), (20.57, 77, 1.29), (22, 79, 1.93),
            (24, 81, 2.61), (26.76, 79, .98), (27.86, 76, 1.99),
            (30, 74, 2.49), (32.5, 76, .55), (33.1, 69, 2.49)]
    for at, pitch, length in arch:
        level = -1.5 if at < 12 else 1.5 if at < 28 else -.4
        p("violin", 60+at, pitch, length, level, .67 if 18 <= at < 28 else .3, (-2, 0, -.5, -2))
        p("viola", 60+at, pitch-12, length, level-3, .28, (-3, 0, -.3, -2), delay=.044)
        if 12 <= at < 30:
            p("flute", 60+at, pitch, length, level-4.6, .47, (-3, 0, -2), pan=.1)
    for j, (bass, cello, color, top) in enumerate([
            (38, 45, 53, 69), (33, 48, 53, 65), (34, 41, 50, 65), (31, 43, 58, 62),
            (36, 43, 52, 67), (40, 48, 55, 72), (34, 41, 53, 69), (36, 43, 52, 67),
            (38, 45, 54, 69), (33, 45, 52, 73), (31, 43, 59, 67), (38, 45, 54, 66)]):
        at = 60+3*j
        d = (-4, -5, -4, -4, -3, -3, -2, -1, .6, -1, -3, -5)[j]
        p("bass", at, bass, 2.95, d, .24, (-2, 0, -1))
        p("cello", at, cello, 2.95, d-.5, .24, (-1, 0, -1))
        p("violin", at+.12, top, 2.86, d-5, .24, (-5, 0, -1), pan=.32, alternate=True)
        p("piano", at, bass, 3.35, d-3, .28)
        p("piano", at+.05, color, 3.25, d-4, .27)
        p("harp", at+.92, cello+12, 2.73, d-5, .41)
        p("harp", at+1.54, color+12, 2.16, d-6, .39)
        if j < 11:
            p("harp", at+2.14, top, 1.76, d-6, .42)
    line(s, "horn", 66, [(0, 53, 2.88), (3, 50, 2.54), (6, 55, 2.84), (9, 60, 2.43),
                         (12, 58, 2.91, 1), (15, 60, 2.96, 2), (18, 62, 2.91, 2),
                         (21, 61, 2.21), (24, 59, 2.45, -1), (27, 57, 2.36, -3)], -3.5, .25)
    lift(s, 84, -17)
    glint(s, 84, 69, -6, 4)
    p("bowed", 84, 81, 9.7, -13, shape=(-9, 0, -1, -7, -12))
    # The flattened second finally opens into E natural. Leave the third to the piano.
    answer = [(0, 62, 1.56), (1.72, 64, .64, -1), (2.45, 57, 2.6, -.6),
              (6, 61, 1.26), (7.46, 59, 1.05), (8.66, 57, 2.1, -1.5),
              (12.04, 62, 3.63, -1)]
    line(s, "clarinet", 96, answer, -3, .12, shape=(-2, 0, -.4, -2, -6))
    line(s, "cello", 96, [(0, 50, 5), (6, 43, 2.99), (9, 45, 2.95), (12, 50, 5.22)],
         -7, .12, shape=(-5, 0, -1, -3, -9))
    line(s, "piano", 96, [(0, 54, 4.9), (3, 45, 4), (4.43, 52, 3.28, -3), (6, 47, 3.1),
                            (7.61, 55, 3, -2), (9, 45, 3.4), (10.54, 52, 2.9, -2),
                            (12, 38, 7.45), (12.09, 45, 7.04, -2), (12.19, 54, 7, -1),
                            (14.81, 64, 4.99, -2), (15.93, 69, 3.82, -3)], -7, .17)
    glint(s, 108.18, 62, -12, 5)
    return s

"""No Water Below. Concert pitch, quarter note time. The Vault in five desks."""
from .arrangement import line, lift
from .performance import Score


def below():
    s = Score(3, [(0, 48), (6, 52), (12, 47), (15, 42), (16, 54),
                  (30, 57), (34, 55), (42, 59), (47, 51), (48, 62),
                  (56, 69), (64, 72), (68, 76), (71, 51), (72, 66),
                  (80, 70), (90, 72), (95, 62), (96, 50), (103, 45),
                  (108, 51), (115, 39), (120, 36)], 5)
    p = s.play
    breathe = (-17, -7, -2, 0, -4, -12)
    sink = (-.5, 0, -3, -9, -22)
    # The interval at the end of the D, E flat, A call contracts a semitone.
    # A low beating pair is already sounding when the first piano note falls.
    p("pipes", 0, 26, 12.9, -5, .2, (-22, -4, 0, -2, -8, -14))
    p("bass_trem", 0, 38, 8.8, -9, .2, breathe, cents=-9)
    p("bowed", 0, 62, 6.4, -11, .33, (-4, 0, -3, -12), cents=9, pan=-.36)
    line(s, "grand", .45, [(0, 50, 6.1), (2.85, 51, 3.66, -2), (4, 44, 6.54, .3),
                            (9.04, 38, 5.95, 1), (9.19, 62, 4.7, -6)], -4, .12)
    p("wire", 2.75, 75, 5.5, -20, .21, breathe)
    p("bass_vib", 4.26, 32, 5.23, -5, .22, breathe)
    p("gong", 5.87, -16, 8, -11)
    p("organ", 6.1, 51, 7.2, -9, shape=breathe)
    p("cello_trem", 8, 50, 7.81, -8, .15, (-19, -8, -5, -1, -9))
    p("viola_trem", 11.3, 56, 4.51, -13, .15, (-18, -4, 0, -6))
    p("mute", 10.45, 56, 3.69, -7, .34, (-6, 0, -1, -7, -14))
    p("brake", 14, -13, 4, -14, .09, pan=.48)
    # A bassoon in the empty cistern, with an answer travelling from the
    # opposite wall. The two clocks (3+3+2 and the longer 5+3) start apart.
    line(s, "bassoon", 16, [(0, 50, 2.79), (2.96, 51, 1.04), (4.1, 44, 3.35, -1),
                             (7.93, 46, 1.83), (10, 45, 1.42, -1), (11.64, 41, 3.74),
                             (16, 39, 3.34, 1), (19.56, 38, 3.76, .4),
                             (26, 44, 2.36), (28.53, 45, 3.22, -2)], -1.8, .29,
         shape=(-3, 0, -.2, -4))
    line(s, "harmon", 21.1, [(0, 62, 2.31), (3.3, 63, 1.46), (5.02, 56, 4.35, -2),
                             (13, 58, 3.56), (17, 57, 3.89)], -10.5, .06,
         shape=(-11, -4, 0, -3, -16), pan=-.38)
    for j, (root, mid, top) in enumerate(((38, 45, 63), (32, 44, 62), (34, 41, 61),
                                         (33, 45, 60), (39, 46, 62), (38, 44, 63),
                                         (31, 43, 58), (33, 45, 61))):
        at = 16+j*4
        p("bass", at, root, 4.1, -4, .13, (-3, .2, -1, -6))
        p("cello", at+.09, mid, 3.86, -8, .14, (-10, -3, 0, -1, -6))
        p("viola_trem", at, top, 4, -13+j*.6, .14, (-4, -1, 0, -3))
        p("bass_pizz", at, root, 2.18, -2+j*.22, .69)
        p("cello_pizz", at+2.5, mid, 1.16, -6+j*.3, .3)
        if j % 2 == 0:
            p("grand", at+.025, root-12, 5.42, -5, .31)
            p("room_drum", at, -8, 4.4, -5, .34)
            p("pedal", at, root-12, 5.71, -4, shape=sink)
        if j >= 3:
            p("cello_trem", at, mid+12, 4, -13+j, .27, (-10, -1, 0, -3))
            p("frame", at+1.5, -9, 1.4, -9+j*.7, .29, pan=-.42)
            p("wood", at+3, -12, .89, -11+j*.54, .3, pan=.39)
    p("solo", 30.64, 74, 7.21, -10, .1, breathe)
    p("wire", 35, 75, 5.85, -19, .29, breathe)
    p("bowed", 40, 56, 8, -7, .38, (-19, -7, -1, 0, -4))
    p("roll", 43, 45, 4.85, -3, .41, (-22, -14, -8, -1))
    lift(s, 48, -16)
    # The floor tips. Strings rise chromatically against a falling pedal.
    for j, (root, step) in enumerate(((38, 50), (37, 51), (36, 53), (35, 54), (34, 56), (33, 57))):
        at, d = 48+j*4, j*.91-4.5
        span = 3.94 if j < 5 else 1.83
        p("pipes", at, root-12, span, d+1.3, .46, (-1, 0, -1, -2))
        p("bass_trem", at, root, span, d+.6, .21 if j < 3 else .8, (-3, -1, 0, -1))
        p("cello", at, step, span, d+.8, .52)
        p("viola_trem", at, step+6, span, d-4, .59, (-5, -3, -1, 0))
        p("mute", at, step, span, d-3, .46 if j < 4 else .7, (-7, -3, -1, .5))
        p("tremolo", at, step+24, span, d-9, .24, (-9, -5, -3, 0))
        for k in range(8 if j < 5 else 4):
            loud = k in (0, 3, 6)
            a = at+.5*k
            p("cello_short", a, (root+12, step, step+1, step)[k%4], .6,
              d+(.6 if loud else -5), .72 if loud else .26)
            if loud:
                p("bass_short", a, root, .91, d+1, .74)
                p("low_tom", a, -7+k, 1.5, d+.4 if not k else d-2, .71)
            elif j >= 2:
                p("stick", a+.23, -7+k, .55, d-8, .3)
        if j % 2 == 0:
            p("grand", at, root, 3.45, d, .52)
            p("gran_cassa", at, -5, 4, d+2, .71)
            p("gong", at+.01, -12, 6.3, d-9)
    p("roll", 64, 45, 5.79, 2, .81, (-18, -12, -4, .5))
    p("swell", 70, -1, 3.35, -10, delay=-3.75)
    p("psaltery", 70.7, 75, 2.71, -12, .19, pan=-.25)
    # A held breath, then the opening call on the full organ and low brass.
    toll = [(0, 50, 2.66), (2.87, 51, 1.11), (4.05, 44, 3.31),
            (8, 48, 1.36), (9.48, 46, 1.39), (11.02, 41, 3.98),
            (16, 50, 2.25), (18.41, 51, 1.47), (20, 44, 1.61), (22, 45, 1.55)]
    line(s, "trombone", 72, toll, 2.2, .82, shape=(-.5, .3, -.4, -3))
    line(s, "second", 72, toll, -.4, .93, delay=.046, cents=-6, pan=-.24)
    line(s, "great", 72, toll, -4.5, .62, octave=12, delay=-.02)
    line(s, "horn", 72, toll, .7, .66, octave=12, delay=.032)
    for j, (root, inner, high) in enumerate(((38, 44, 69), (32, 50, 70), (36, 43, 68),
                                           (29, 48, 67), (39, 46, 68), (33, 45, 63))):
        at = 72+4*j
        p("bass", at, root, 3.81, 1.4, .63)
        p("tuba", at, root, 3.77, .8, .68)
        p("pipes", at, root-12 if root >= 33 else root, 3.89, .4, .52)
        p("cello_trem", at+.03, inner, 3.79, -2, .73)
        p("viola", at, high-12, 3.9, -1, .51, (-4, -1, 0, -2))
        p("tremolo", at, high, 3.95, -3, .64, (-4, -1, .2, -2), pan=.17)
        p("violin", at+.1, high+6, 3.7, -4, .52, (-10, -3, 0, -3))
        p("grand", at, root, 3.9, 0, .82)
        p("gran_cassa", at, -5, 4, 3.5, .83)
        p("room_drum", at, -2, 3.75, 2.3, .78, delay=.037)
        p("timpani", at, root+12, 2.7, 1.7, .71, delay=-.03)
        if j % 2 == 0:
            p("gong", at, -7, 8.11, -5)
            p("brake", at, -11, 5, -7, .85)
        for k in (0, 1.5, 3):
            p("cello_short", at+k, inner, .89, -.8, .81)
            p("frame", at+k, -9+2*k, 1.8, .5, .64, pan=-.39)
            p("low_tom", at+k+.02, -6+k, 1.52, 1, .7, pan=.31)
        if j in (1, 3, 4):
            for k in range(6):
                p("viola_short", at+1+k*.5, high-12-(k%2)*6, .54, -6+k*.83, .48)
    # The organ loses air. One open fifth remains where the third would resolve.
    p("grand", 96, 26, 9, 1, .53)
    p("gong", 96, -14, 11, -9)
    p("pipes", 96, 26, 11, -1.9, .38, sink)
    p("bass_vib", 96, 38, 8.7, -3, .2, sink)
    p("cello_trem", 96, 51, 6.3, -7, .18, sink)
    p("bowed", 96, 74, 10, -10, .48, (-1, -3, -7, -13, -25), pan=.4)
    line(s, "grand", 101, [(0, 62, 5.77), (3.14, 63, 2.25, -3), (4.71, 56, 6.65),
                           (9.31, 38, 7.2, 1), (9.48, 45, 6.33, -3)], -5.7, .073)
    p("bassoon", 105.38, 44, 5.19, -8, .12, breathe)
    p("organ", 108, 50, 9.2, -11, .15, breathe)
    p("bass_trem", 109.8, 38, 8, -13, .15, breathe, cents=-11)
    p("wire", 111.36, 74, 5.38, -22, .1, breathe)
    return s

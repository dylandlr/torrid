"""Two Reeds, a fixed blade for Oakum: a giant tuning fork. Two parallel tines ring together, and the steel ball in the pommel tunes them.
Follows Docs/Armoury/Concepts/Blade/b2_two_reeds.jpg, without its hinges, rods, screws and split handle: they were for folding, and the blade is fixed. bladekit.py says how to run it."""
from bladekit import *

NAME = 'Reeds'; LONG = 360.0; GAP = 3.4                         # half the slit between the tines
def pic(cx, cy): return (cx - 710) * .25, (467 - cy) * .25     # concept pixels to millimetres
REAR = [(-147, 0, 9.0, 8.0), (-145.6, 0, 13.0, 10.4), (-143, 0, 16.6, 12.0), (-140, 0, 18.4, 12.9), (-136, 0, 18.3, 13.3), (-131, 0, 17.2, 13.3), (-124, 0, 15.8, 13.0), (-114, 0, 14.8, 12.8), (-102, 0, 14.7, 13.0)]
FRONT = [(-14, 0, 17.0, 13.0), (-10, 0, 19.8, 12.8), (-6.5, 0, 21.6, 12.5), (-3, 0, 22.0, 12.0), (0, 0, 21.4, 11.4), (1.6, 0, 20.4, 10.8)]
D = Design(NAME, REAR + PALM + FRONT, pic=pic)
AT, TILT, SIZE = (-108.0, 0.0), 0.0, 1.16
BALL, R = -145.6, 9.2

if '--masks' in sys.argv:
    masks(D, [([(274, 402), (262, 420), (250, 436), (246, 448)], (1.0, 1.7)), ([(246, 486), (262, 500), (272, 512), (286, 532)], (1.7, 1.0)),
              ([(520, 466), (500, 452), (485, 434), (462, 424), (438, 415), (408, 400)], (2.0, 1.0)), ([(520, 466), (540, 450), (556, 432), (572, 418), (592, 400)], (2.0, 1.0)),
              ([(520, 466), (500, 476), (480, 491), (452, 498), (428, 514), (396, 536)], (2.0, 1.0)), ([(520, 466), (542, 476), (560, 493), (574, 508), (592, 530)], (2.0, 1.0))],
             [([(-38, 270), (-46, 292), (-56, 318), (-66, 345)], (1.9, 1.0)), ([(-38, 270), (-28, 288), (-20, 318), (-16, 340)], (1.9, 1.0)), ([(-38, 270), (-52, 262), (-62, 240), (-78, 220), (-82, 190)], (1.9, 1.0)), ([(-38, 270), (-26, 254), (-18, 232), (-12, 205)], (1.9, 1.0)),
              ([(-46, 292), (-42, 318), (-44, 340)], (1.0, .7)), ([(-108, 352), (-112, 325), (-106, 296), (-110, 268)], (1.0, 1.7)), ([(-110, 268), (-122, 250), (-128, 226), (-126, 200)], (1.7, 1.0)), ([(-110, 268), (-96, 256), (-92, 236)], (1.4, .8))],
             [('near', (520, 466), 5.6), ('far', (-38, 270), 5.0), ('far', (-110, 268), 2.6)], [[(440, 480), (420, 474), (396, 476)], [(180, 420), (196, 432), (204, 444)], [(618, 452), (640, 440), (652, 424)]]); sys.exit()


def tone(nodes_, c):
    nt, N, L, math, step, place = nodes_; x, y, z = place(); return surfaces.mix(nt, math('MULTIPLY', step(x, 230, 355), .6).node, c, (.62, .62, .63))
def finish_all(): finishes(D, Blade=steel(tone, (.44, .28)))


def tines():
    """Two flat bars with an open slit between them. The upper has a blunt back with a false edge, the lower has the edge."""
    for side in (1, -1):
        out = []
        for x in np.unique(np.r_[np.linspace(22, 46, 19), np.linspace(46, 260, 40), np.linspace(260, LONG, 40)]):
            u = x / LONG; tall = (13.55 - 1.6 * u - GAP) * (1 - max(0, (u - .70) / .30) ** 2.3) + .05; k = min(1, (tall / 6.0)) ** .8; t = 2.7 * k; cut = ease(x, 24.5, 40); fine = t * (1 - cut) + (.07 if side < 0 else .45 * k + .02) * cut
            w = min(.42, 2.2 / tall) if side > 0 else .52                                  # how much of the height is bevel
            half = [(0, t * .86), (min(.12, .5 / max(tall, .1)), t), (1 - w - .02, t), (1 - w, t * (1 - .06 * cut)), (1, fine)]
            out.append(mirrored(x, [(side * (GAP + .05 + tall * v), y) for v, y in half]))
        rings(f'Tine{side}', out, 'Blade', smooth=12)


def root():
    """The shoulder of the fork: one block, wide at the collar, that hollows out into the two tines."""
    out = [(-4, 14.6)] + [(4 + i * 2.0, 14.6 - 1.0 * ease(i, 0, 6)) for i in range(7)] + [(24, 13.55)]; r = GAP; n = 14; x0 = 21.0
    arch = [(24, r)] + [(x0 - (r + 3.4) * sin(pi * i / n), r * cos(pi * i / n)) for i in range(n + 1)] + [(24, -r)]
    plate('Root', out + arch + [(x, -z) for x, z in out[::-1]], 5.5, 'Blade', bevel=.45, seg=2, smooth=35)
    loft('Shoulder', [((x, 0, 0), (0, 1, 0), t, (0, 0, 1), h, 2.8) for x, t, h in [(-2, 8.6, 17.2), (3.0, 8.6, 17.2), (4.6, 8.0, 16.6), (6.4, 6.2, 15.5), (8.4, 4.6, 14.7), (11.0, 3.4, 14.2), (13.5, 2.8, 13.9), (14.2, 2.5, 13.6)]], 'Blade', n=56, smooth=40)


def collar():
    c, h, t = D.shape(1.6)
    sec = [(0.6, -.5), (0.6, .55), (1.2, 1.05), (2.6, 1.05), (3.3, .6), (3.6, -.6), (3.6, -3.4)]
    loft('Collar', [((x, 0, 0), (0, 1, 0), t + g, (0, 0, 1), h + g, SQ) for x, g in sec], 'Leaf', n=72, smooth=35)


def ball():
    """The steel ball lies in a gold cup that closes round it on both sides, so nothing of it hangs free."""
    r = R + .9; boolean(bpy.data.objects['Grip'], lathe('Seat', [(-30, r), (30, r)], 'Lacquer', at=(BALL, 0, 0), axis=(0, 1, 0), n=64)); bpy.data.objects['Grip']['bone'] = 'frame'
    out = []; cup = [(.86 * R, .60 * R), (.80 * R, .61 * R), (.78 * R, .57 * R)] + [((R + .1) * cos(v), (R + .1) * sin(v)) for v in (.45, .22)]      # the dish, its lip, then the ball's own curve
    for i in range(49):
        a = radians(-122 + 244 * i / 48); x, z = BALL + r * cos(a), r * sin(a); s = D.side(x, z)
        if x < D.lo + .4 or s < 2: continue
        q = lambda k, y: (BALL + k * cos(a), y, k * sin(a)); out.append([q(r + .75, s + .1), q(r + .55, s + .55), q(r - .1, s + .7), q(r - .75, s + .3)] + [q(k, y) for k, y in cup] + [q(k, -y) for k, y in cup[::-1]] + [q(r - .75, -s - .3), q(r - .1, -s - .7), q(r + .55, -s - .55), q(r + .75, -s - .1)])
    rings('Cradle', out, 'Leaf', smooth=40)
    lathe('Ball', [(R * sin(pi * i / 28 - pi / 2), R * cos(pi * i / 28 - pi / 2) if 0 < i < 28 else 0) for i in range(29)], 'Ball', at=(BALL, 0, 0), axis=(1, 0, 0), n=56)


def model():
    o, _ = grip(D, dense=np.arange(-16, 1.6, .7)); ampoule(o, D, AT, TILT, SIZE); ball(); collar(); root(); tines()


_finish = finish_all
def finish_all(): _finish(); material('Ball', surfaces.metal((.50, .50, .50), (.26, .26, .27), (.72, .72, .70), (.16, .30), .4))
attach(globals(), NAME, finish_all, model, bones(AT, D, TILT, SIZE) if '--masks' not in sys.argv else None)
if __name__ == '__main__': main(globals())

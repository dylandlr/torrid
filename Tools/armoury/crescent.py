"""Crescent, a fixed blade for Oakum: a new moon on a round lacquer hub, with a thread of brine running under its back.
Follows Docs/Armoury/Concepts/Blade/b4_crescent.jpg, without its leaves and joints: they were for folding, and the blade is fixed. bladekit.py says how to run it."""
from bladekit import *
from scipy.interpolate import PchipInterpolator as Curve

NAME = 'Crescent'; HUB, HR, HT = 8.5, 21.4, 13.6                 # the hub's middle, radius, half thickness
# The picture's outline of the handle: along, top, bottom. Seams keep their share of the height; the part under the fist is straight, for the hold.
TOP_, LOW = Curve([135, 175, 250, 330, 400, 480, 560, 625], [440, 412, 376, 350, 336, 326, 318, 304]), Curve([175, 215, 260, 330, 400, 460, 530, 575, 625], [540, 566, 522, 474, 450, 441, 438, 422, 432])
def pic(cx, cy):
    if cx > 622: return HUB + (cx - 707) * HR / 95, (365 - cy) * HR / 95
    x = -91 + (cx - 309) * (.30 if cx < 309 else .25); t, b = float(TOP_(max(cx, 175))), float(LOW(max(cx, 215))); c, h, _ = D.shape(x); return x, float(c + h * (1 - 2 * (cy - t) / (b - t)))
REAR = [(-139, -13.2, 13.2, 9.6), (-138, -13.0, 15.6, 11.4), (-135.5, -12.3, 17.3, 12.8), (-130, -10.4, 17.7, 13.4), (-122, -6.6, 17.2, 13.5), (-115, -3.0, 16.1, 13.4), (-108, -.7, 15.1, 13.3), (-100, 0, 15.0, 13.3)]      # straight to -108: the index finger lies there
FRONT = [(-14, .3, 14.6, 12.6), (-9, .4, 13.6, 11.4), (-3, .3, 13.4, 10.4), (6, 0, 13.4, 9.6)]


def dome(r): return HT - 2.2 * (r / HR) ** 2 - 2.6 * max(0, (r - .84 * HR) / (.16 * HR)) ** 2.4
class Moon(Design):
    """Seams on the hub sit on its flat faces, not on the handle that runs into it."""
    def left(s, x, z):
        if (x - HUB) ** 2 + z ** 2 > HR ** 2 or x < HUB - HR + 1: return super().left(x, z)
        return (x + BEFORE) * PX, (atan2(dome(np.hypot(x - HUB, z)), z) / tau) % 1 * ROUND
    def right(s, x, deg):
        if x < HUB - HR + 1: return super().right(x, deg)
        a = radians(deg); r = 9.0
        for _ in range(8): r = -dome(min(HR, np.hypot(x - HUB, r * cos(a)))) / sin(a)
        return (x + BEFORE) * PX, deg / 360 * ROUND
D = Moon(NAME, REAR + PALM + FRONT, (-96, .0075), pic)
LEAN = -.42                                                    # the pommel's end is cut on the slant
AT, TILT, SIZE = (-113.5, -3.2), 14.0, .80

if '--masks' in sys.argv:
    hub = [([(707, 365), (722, 345), (738, 322), (742, 300), (752, 282)], (2.2, 1.0)), ([(707, 365), (688, 350), (668, 346), (650, 340), (627, 336)], (2.2, 1.0)), ([(707, 365), (694, 386), (690, 410), (680, 428), (673, 448)], (2.2, 1.0)), ([(707, 365), (734, 382), (752, 398), (772, 402), (788, 412)], (2.2, 1.0)), ([(734, 382), (738, 404), (744, 420), (740, 440)], (1.4, .8)), ([(738, 322), (756, 310), (772, 306)], (1.2, .7))]
    masks(D, [([(355, 400), (332, 390), (308, 392), (272, 384)], (2.0, 1.0)), ([(355, 400), (378, 392), (402, 390), (428, 402), (446, 400), (468, 408)], (2.0, 1.5)), ([(355, 400), (350, 424), (338, 444), (332, 466), (318, 492)], (2.0, 1.0)),
              ([(468, 408), (490, 392), (505, 372), (530, 350), (548, 332), (566, 320)], (1.6, 1.4)), ([(530, 350), (512, 346), (500, 338)], (1.3, .7)), ([(468, 408), (452, 424), (440, 446)], (1.2, .8)), ([(468, 408), (494, 422), (522, 436)], (1.2, .8))] + hub,
             [([(-44, 268), (-54, 290), (-66, 304), (-74, 330), (-86, 350)], (2.0, 1.0)), ([(-44, 268), (-34, 288), (-24, 300), (-18, 325)], (1.8, 1.0)), ([(-44, 268), (-56, 252), (-60, 226), (-72, 205), (-74, 182)], (1.8, 1.0)), ([(-44, 268), (-30, 256), (-22, 236)], (1.5, .8)), ([(-66, 304), (-84, 296), (-98, 280), (-108, 276)], (1.4, 1.8)),
              ([(-108, 276), (-118, 300), (-116, 330), (-124, 352)], (1.6, 1.0)), ([(-108, 276), (-116, 256), (-128, 244), (-133, 222)], (1.6, 1.0)),
              ([(HUB + 1, 272), (HUB - 7, 292), (HUB - 11, 306), (HUB - 10, 318)], (2.2, 1.0)), ([(HUB + 1, 272), (HUB + 8, 290), (HUB + 10, 310), (HUB + 8, 322)], (2.2, 1.0)), ([(HUB + 1, 272), (HUB - 5, 252), (HUB - 14, 244), (HUB - 18, 238)], (2.2, 1.0)), ([(HUB + 1, 272), (HUB + 9, 258), (HUB + 12, 238), (HUB + 10, 222)], (2.2, 1.0)), ([(HUB + 9, 258), (HUB + 17, 262), (HUB + 20, 272)], (1.3, .7))],
             [('near', (468, 408), 5.0), ('far', (-44, 268), 5.0)], [[(560, 352), (548, 368), (552, 388), (566, 400)], [(420, 420), (404, 432), (396, 446)], [(214, 420), (230, 436), (228, 452)]]); sys.exit()

# The blade's outline in the picture, turned level and stretched to 360 mm from the hub's middle.
BACK = [(780, 295), (900, 289), (1000, 287), (1110, 288), (1300, 302), (1460, 331), (1600, 370), (1720, 424), (1820, 492), (1890, 560)]
EDGE = [(780, 402), (850, 404), (920, 394), (1080, 388), (1250, 398), (1450, 426), (1600, 460), (1720, 495), (1820, 528), (1890, 560)]
BACK_, EDGE_ = (Curve(*np.array(p, float).T) for p in (BACK, EDGE))
def across(cx):
    """Middle line, direction and half width of the blade at this place in the picture, in mm."""
    f = lambda c: np.array([HUB + (c - 707) * .296, (365 - (BACK_(c) + EDGE_(c)) / 2) * .296 - 3.0]); p = f(cx); t = f(min(1890, cx + 2)) - f(cx - 2); t /= np.hypot(*t); w = (EDGE_(cx) - BACK_(cx)) / 2 * .262 * t[0]; return p, t, w


def finish_all(): finishes(D, Blade=steel(rough=(.46, .30)))


def blade():
    out, thread = [], []
    for cx in np.unique(np.r_[np.linspace(740, 800, 8), np.linspace(800, 860, 20), np.linspace(860, 1490, 58), np.linspace(1490, 1889, 44)]):
        p, t, w = across(cx); n = np.array([-t[1], t[0]]); k = min(1, w / 12) ** .75; back, cut = 2.9 * k, ease(cx, 806, 850); slot = ease(cx, 800, 809) * (1 - ease(cx, 1490, 1500)); h = 2 * w + .02
        s0, s1 = 4.6 / max(h, 9.2), 7.0 / max(h, 14); web = back - (back - 1.15) * slot; bev = .56 + .06 * k
        half = [(0, back * .55), (.035, back), (s0 - .004, back), (s0, web), (s1, web), (s1 + .004, back), (bev - .01, back), (bev, back * .97), (1, back * (1 - cut) + .07 * cut)]
        out.append([(p[0] + n[0] * (w - h * v), y, p[1] + n[1] * (w - h * v)) for v, y in half] + [(p[0] + n[0] * (w - h * v), -y, p[1] + n[1] * (w - h * v)) for v, y in half[::-1]])
        if 807 < cx < 1493: m = w - h * (s0 + s1) / 2; thread.append((p[0] + n[0] * m, 0, p[1] + n[1] * m))
    rings('Moon', out, 'Blade', smooth=9)
    for s in (1, -1): tube(f'Thread{s}', [(x, s * 1.45, z) for x, _, z in thread], .80, 'Brine', n=8, bone='frame')


def hub():
    r = [HR * v for v in (0, .16, .32, .48, .62, .74, .84, .90, .95, .985, 1)]; half = [(dome(v), v) for v in r] + [(HT - 6.6, HR)]
    lathe('Hub', half + [(-y, v) for y, v in half[::-1]], 'Lacquer', at=(HUB, 0, 0), axis=(0, 1, 0), n=112, smooth=50)
    for s in (1, -1): lathe(f'Band{s}', [(s * (HT - 7.0), HR - .6), (s * (HT - 7.0), HR + .45), (s * (HT - 7.5), HR + .75), (s * (HT - 8.2), HR + .75), (s * (HT - 8.7), HR + .45), (s * (HT - 8.7), HR - .6)], 'Leaf', at=(HUB, 0, 0), axis=(0, 1, 0), n=96, cap=False, smooth=40)


def cap():
    """The gold point on the pommel, on a turned foot."""
    c, _, _ = D.shape(D.lo); a = Vector((-1, 0, LEAN)).normalized(); at = Vector((D.lo + LEAN * c, 0, c)) + a * .2
    lathe('Point', [(-2, 0), (-2, 8.4), (1.2, 8.4), (1.8, 7.9), (2.0, 6.0), (2.9, 5.6), (3.3, 5.8), (3.7, 7.2), (4.8, 7.4), (5.4, 6.9), (7.4, 6.1), (9.8, 4.8), (12.0, 3.2), (13.2, 1.9), (13.8, 0)], 'Leaf', at=at, axis=a, n=56, smooth=35)


def model():
    lean = lambda x: (1 - ease(x, D.lo, -100), LEAN)
    o, _ = grip(D, lean); ampoule(o, D, AT, TILT, SIZE); cap(); hub(); blade()


attach(globals(), NAME, finish_all, model, bones(AT, D, TILT, SIZE))
if __name__ == '__main__': main(globals())

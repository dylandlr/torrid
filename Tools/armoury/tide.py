"""Tide Knife, a fixed blade for Oakum. Its steel is forged in layers that lie like the lines a falling tide leaves, held by three gold bands.
Follows Docs/Armoury/Concepts/Blade/b5_tide_rough.jpg, without its steps: they were for sliding, and the blade is fixed. bladekit.py says how to run it."""
from bladekit import *

NAME = 'Tide'; LONG = 360.0
def pic(cx, cy): return (cx - 362) * .51, (234 - cy) * .47      # concept pixels to millimetres
REAR = [(-150, 1.0, 11.4, 9.4), (-149, 1.0, 14.0, 11.4), (-146.5, .9, 15.4, 12.8), (-142, .7, 15.8, 13.4), (-130, .2, 15.6, 13.5), (-115, -.2, 15.4, 13.4), (-102, -.2, 15.3, 13.4)]
FRONT = [(-14, .6, 15.2, 12.9), (-8, 1.2, 14.8, 11.8), (-2, 1.7, 14.6, 10.6), (3, 1.8, 14.6, 10.0)]
D = Design(NAME, REAR + PALM + FRONT, pic=pic)
LEAN = .22
AT, TILT, SIZE = (-116.0, -.4), 0.0, 1.36
CUTS = (128.0, 246.0)                                          # the two bands on the blade

if '--masks' in sys.argv:
    masks(D, [([(84, 219), (120, 217), (150, 210), (186, 212), (226, 207), (262, 211)], (1.0, 1.9)), ([(262, 211), (292, 209), (324, 212), (358, 207)], (1.8, 1.2)), ([(262, 211), (284, 214), (296, 222), (308, 224), (322, 233)], (1.5, 1.9)),
              ([(322, 233), (296, 241), (272, 243), (240, 252), (214, 262), (176, 262), (150, 263), (120, 257), (90, 253)], (1.9, 1.0)), ([(322, 233), (338, 240), (350, 250)], (1.4, .8)), ([(214, 262), (204, 270)], (1.2, .7))],
             [([(-24, 272), (-40, 288), (-58, 292), (-76, 306), (-98, 304), (-120, 312), (-143, 308)], (2.0, 1.0)), ([(-24, 272), (-12, 290), (-2, 300)], (1.8, 1.2)), ([(-24, 272), (-44, 262), (-62, 246), (-82, 246), (-104, 236), (-126, 240), (-144, 236)], (1.9, 1.0)), ([(-24, 272), (-14, 258), (-9, 238)], (1.4, .8)), ([(-76, 306), (-82, 326), (-80, 344)], (1.2, .7)), ([(-104, 236), (-106, 262), (-112, 282), (-110, 308)], (1.2, 1.0))],
             [('near', (322, 233), 5.2), ('far', (-24, 272), 5.2)], [[(226, 207), (232, 196), (228, 188)], [(150, 263), (144, 272)]]); sys.exit()


def tide(nodes_, c):
    """Folded steel: light and dark layers that run with the blade and wander."""
    nt, N, L, math, step, place = nodes_; x, y, z = place()
    def drift(scale, squash):
        q = N('ShaderNodeCombineXYZ'); L(math('MULTIPLY', x, squash), q.inputs[0]); L(z, q.inputs[1]); L(math('MULTIPLY', y, .35), q.inputs[2]); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 2.5; L(q.outputs[0], n.inputs['Vector']); return n.outputs[0]
    wander = math('ADD', math('MULTIPLY', drift(.050, .30), 9.0), math('MULTIPLY', drift(.22, .22), 2.6)); w = math('SINE', math('MULTIPLY', math('ADD', z, wander), 1.95)); band = step(math('ADD', w, math('MULTIPLY_ADD', drift(1.6, .08), 1.0, -.5)), -.75, .75)
    c = surfaces.mix(nt, math('MULTIPLY', math('SUBTRACT', 1, band), 1.0).node, c, (.60, .60, .62), 'MULTIPLY'); return surfaces.mix(nt, math('MULTIPLY', band, .30).node, c, (.54, .54, .54))
def finish_all(): finishes(D, Blade=steel(tide, (.46, .32)))


def edge(x): return -12.4 + .9 * x / LONG + 17.6 * max(0, (x - 292) / (LONG - 292)) ** 2.0
def back(x): return 14.0 - 3.2 * x / LONG - 5.6 * max(0, (x - 250) / (LONG - 250)) ** 1.8
def section(x):
    top, low = back(x), edge(x); h = max(.05, top - low); k = min(1, h / 24) ** .7; t = 3.0 * k; cut = ease(x, 6, 18); b = min(.32, 7.0 / h) if h > 12 else .55
    return top, low, h, [(0, t * .72), (.05, t), (1 - b - .02, t * .94), (1 - b, t * .90), (1, .8 * (1 - cut) + .07 * cut)]


def blade():
    X = np.unique(np.r_[np.linspace(-3, 20, 12), np.linspace(20, 290, 50), np.linspace(290, LONG, 44)]); out = []
    for x in X: top, low, h, half = section(x); out.append(mirrored(x, [(top - h * v, y) for v, y in half]))
    rings('Steel', out, 'Blade', smooth=9)
    for i, x0 in enumerate(CUTS):                               # a band over the back and down both sides, short of the edge
        top, low, h, half = section(x0); line = [(top - h * v, y) for v, y in half[:4]]; line[0] = (top, half[0][1]); wide = 2.7; out = []
        for dx, g in ((-wide, -.25), (-wide, .45), (-wide + .5, .8), (wide - .5, .8), (wide, .45), (wide, -.25)):
            q = [(line[3][0] - .6, line[3][1] + g), (line[2][0], line[2][1] + g), (line[1][0], line[1][1] + g), (line[0][0] + g, line[0][1] + g * .6)]; out.append([(x0 + dx, y, z) for z, y in q] + [(x0 + dx, -y, z) for z, y in q[::-1]])
        rings(f'Band{i}', out, 'Leaf', smooth=30)


def mouth():
    c, h, t = D.shape(3)
    loft('Mouth', [((x, 0, c), (0, 1, 0), t + g, (0, 0, 1), h + g, SQ) for x, g in [(1.6, -.6), (1.6, .6), (2.2, 1.2), (5.4, 1.2), (6.2, .7), (6.6, -.4), (6.6, -4.6)]], 'Leaf', n=72, smooth=35)


def lip():
    """The guard: one lacquer lip that curls from the edge side of the mouth, ahead of the fist."""
    line = smoothline([(-9.5, 0, -8.5), (-5.5, 0, -13.5), (-.5, 0, -18.0), (4.2, 0, -23.5), (6.8, 0, -29.5), (7.4, 0, -33.0)], 6); n = len(line); sec = []
    for i, p in enumerate(line):
        a, b = Vector(line[max(0, i - 1)]), Vector(line[min(n - 1, i + 1)]); t = (b - a).normalized(); v = Vector((t.z, 0, -t.x)); u = i / (n - 1); sec.append((p, (0, 1, 0), 9.6 - 2.4 * u, v, 5.4 - 3.0 * u, 2.4))
    loft('Lip', sec, 'Lacquer', n=36, smooth=45); p, u, a, v, b, sq = sec[-1]; d = (Vector(line[-1]) - Vector(line[-2])).normalized(); loft('LipEdge', [(Vector(p) + d * k, u, a + g, v, b + g, sq) for k, g in ((-1.8, -.3), (-1.8, .35), (-1.2, .6), (.5, .6), (1.4, .1), (1.7, -.9))], 'Leaf', n=36, smooth=40)


def spiral():
    c, h, t = D.shape(D.lo); path = []
    for i in range(111): a = radians(90 + i * 9.6); k = 1 - i / 118; y, z = 8.0 * k * cos(a), c + 9.8 * k * sin(a); path.append((D.lo + LEAN * z - .1, y, z))
    tube('Spiral', path, [.95 - .25 * i / 110 for i in range(111)], 'Leaf', n=8)


def model():
    lean = lambda x: (1 - ease(x, D.lo, -118), LEAN)
    o, _ = grip(D, lean); ampoule(o, D, AT, TILT, SIZE); mouth(); lip(); spiral(); blade()


attach(globals(), NAME, finish_all, model, bones(AT, D, TILT, SIZE))
if __name__ == '__main__': main(globals())

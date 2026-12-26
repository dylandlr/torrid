"""Heron, a fixed blade for Oakum. The handle is the bird's folded neck, the guard its breast feathers, the blade its bill.
Follows Docs/Armoury/Concepts/Blade/b3_heron.jpg, without the picture's steps: they were for sliding, and the blade is fixed. bladekit.py says how to run it."""
from bladekit import *

NAME = 'Heron'; LONG = 360.0
# Concept pixels to millimetres, for the part behind the fist. The feathers sit in front of the fist, not under it as in the picture.
def pic(cx, cy): return -93 + (cx - 400) * (.225 if cx < 400 else .245), (404 - cy) * .245
def row(cx, top, low, t): x, a = pic(cx, top); _, b = pic(cx, low); return x, (a + b) / 2, (a - b) / 2, t
HEAD = [row(117.5, 438, 452, 2.2), row(119.5, 428, 470, 5.2), row(124, 415, 486, 8.0), row(133, 400, 503, 10.4), row(146, 387, 515, 12.0), row(162, 376, 523, 12.9), row(180, 366, 527.5, 13.2), row(196, 360, 527, 13.0), row(205, 357.5, 522, 12.8), row(213, 355, 510, 12.6), row(224, 353, 497, 12.4),
        row(240, 350.5, 484, 12.2), row(262, 348, 473.5, 12.1), row(290, 346, 465.5, 12.2), row(325, 344.5, 461, 12.5), row(360, 344, 461, 12.9)]
MOUTH, SLOPE = 14.4, .686                                      # the mouth is cut along x = MOUTH + SLOPE z
FRONT = [(-14, -.2, 15.3, 13.2), (-8, -1.0, 16.0, 12.9), (-2, -2.6, 17.4, 12.3), (4, -3.6, 18.2, 11.5), (12, -3.6, 18.2, 10.2), (20, -3.4, 18.0, 8.9), (28, -3.2, 17.8, 8.0)]
D = Design(NAME, HEAD + PALM + FRONT, (-115, .0066), pic)
AT, TILT, SIZE = pic(318, 408), 5.0, 1.12                      # the ampoule
EYE = pic(172, 443)

if '--masks' in sys.argv:
    masks(D, [([(120, 485), (135, 470), (150, 462)], (1.2, 1.7)), ([(192, 435), (212, 424), (236, 418)], (1.7, 1.0)), ([(236, 366), (258, 372), (270, 385), (274, 396)], (1.0, 2.0)), ([(284, 424), (298, 434), (303, 450), (306, 466)], (1.9, 1.1)),
              ([(428, 346), (452, 360), (468, 384), (500, 392), (520, 410)], (1.0, 2.0)), ([(520, 410), (498, 422), (478, 446), (455, 456), (430, 468)], (1.9, 1.0)), ([(520, 410), (548, 406), (578, 410)], (2.0, 1.7)),
              ([(578, 410), (596, 392), (612, 376), (634, 350)], (1.7, 1.0)), ([(578, 410), (610, 428), (648, 440), (664, 458), (690, 474)], (1.7, 1.2)), ([(578, 410), (548, 428), (532, 446), (526, 468)], (1.2, .7))],
             [([(-60.5, 360), (-64, 335), (-72, 312), (-70, 288)], (1.0, 1.8)), ([(-70, 288), (-62, 262), (-66, 232), (-58, 200), (-62, 180)], (1.8, 1.0)), ([(-70, 288), (-86, 280), (-96, 262), (-104, 262)], (1.6, .7)), ([(-70, 288), (-52, 283), (-44, 270)], (1.8, 1.7)),
              ([(-44, 270), (-34, 292), (-30, 322), (-24, 345)], (1.6, 1.0)), ([(-44, 270), (-30, 256), (-18, 248), (-13, 236)], (1.6, 1.1)), ([(-128, 356), (-125, 330), (-129, 300), (-122, 276)], (1.0, 1.7)), ([(-122, 276), (-113, 240), (-116, 205), (-112, 180)], (1.7, 1.0)), ([(-122, 276), (-134, 268), (-139, 262)], (1.6, 1.5)), ([(-149, 262), (-153, 250), (-155, 235)], (1.5, 1.1))],
             [('near', (578, 410), 5.4), ('near', (548, 428), 1.6), ('far', (-70, 288), 4.2), ('far', (-122, 276), 3.4)], [[(610, 428), (640, 424), (668, 420)], [(300, 440), (330, 446), (352, 441)]]); sys.exit()


def bill(nodes_, c):
    """Dark at the root, bright at the point, as a heron's bill is."""
    nt, N, L, math, step, place = nodes_; x, y, z = place()
    dark = surfaces.mix(nt, math('SUBTRACT', 1, step(x, -10, 230)).node, c, (.46, .44, .45), 'MULTIPLY'); return surfaces.mix(nt, math('MULTIPLY', step(x, 150, 345), .75).node, dark, (.70, .70, .71))


def finish_all(): finishes(D, Blade=steel(bill, (.46, .30)), Feather=feather)


def blade():
    """The bill: a ridged back, a groove down each side, one long taper that dips a little at the end."""
    out = []
    for x in np.unique(np.r_[np.linspace(-6, 30, 19), np.linspace(30, 300, 46), np.linspace(300, LONG, 34)]):
        u = min(1.0, max(0.0, x / LONG)); top = 9.6 - 3.0 * u ** 1.6 - 8.4 * max(0, (u - .60) / .40) ** 2.1; low = -12.0 + 3.2 * u + 6.0 * max(0, (u - .55) / .45) ** 1.9; h = top - low; k = max(.012, min(1, h / 21.6)); sharp = ease(x, 9, 24)
        back, rib = 3.1 * k ** .8, 2.55 * k ** .8; deep = ease(x, 12, 22) * (1 - ease(x, 262, 300)); web = rib + (1.05 - rib) * deep; edge_ = (rib * .92) * (1 - sharp) + .07 * sharp
        # half the section, from the ridge of the back to the edge: share of the height from the top, half thickness
        half = [(0, back * .10), (.045, back * .62), (.105, back), (.27, back * .97), (.315, web), (.415, web), (.46, rib), (.52, rib * 1.02), (1 - .02 * (1 - sharp), edge_)]
        out.append(mirrored(x, [(top - h * v, y) for v, y in half]))
    rings('Bill', out, 'Blade', smooth=9)


def feathers():
    """Three rows laid like shingles on both sides, all from one place at the top of the mouth."""
    px, pz = 22.5, 11.4
    for side in (1, -1):
        for r, (count, long, wide, first, last, lift) in enumerate(((7, 35.0, 3.5, 185.5, 232, .35), (6, 23.5, 3.0, 187, 233, 1.25), (6, 13.5, 2.2, 189, 234, 2.05))):
            for i in range(count):
                q = i / (count - 1); a = radians(first + (last - first) * q); c, s = cos(a), sin(a); L_ = long * (1 - .10 * q ** 2 - (.03 if i % 2 else 0)); bm = bmesh.new(); lay = bm.loops.layers.float_color.new('vane'); US = list(np.linspace(0, .66, 8)) + [.70 + .30 * sin(pi / 2 * j / 7) for j in range(8)]; U, V = len(US) - 1, 6
                def at(u, v, up=0.0):
                    w = wide * (.34 + .66 * min(1, u / .62) ** .8) * max(0, 1 - max(0, (u - .70) / .30) ** 2) ** .5; d = 3.0 + (L_ - 3.0) * u - abs(v) ** 2 * w * .10; e = v * max(w, .02)
                    x, z = px + c * d - s * e, pz + s * d + c * e; rise = lift + .30 * v + .42 * (1 - v * v) + .55 * u ** 2 * (1 - .6 * r / 2) + up; x = min(x, MOUTH + SLOPE * z - .35); return Vector((x, side * D.side(x, z, rise), z))
                G = [[bm.verts.new(at(US[j], 2 * k / V - 1, .16 if k == V // 2 else 0)) for k in range(V + 1)] for j in range(U + 1)]
                for j in range(U):
                    for k in range(V):
                        ring = [(j, k), (j + 1, k), (j + 1, k + 1), (j, k + 1)]
                        if (G[j][k].co - G[j][k + 1].co).length < 1e-3 or (G[j + 1][k].co - G[j + 1][k + 1].co).length < .05: ring = [t for n, t in enumerate(ring) if n != 2]
                        try: f = bm.faces.new([G[m][n] for m, n in ring])
                        except ValueError: continue
                        for l, (m, n) in zip(f.loops, ring): l[lay] = (US[m], n / V, L_ / 40, 1)
                rim = [at(u, -1) for u in US[2:-1]] + [at(1, 0)] + [at(u, 1) for u in US[-2:1:-1]]; normals(bm, side); finish(f'Feather{side}{r}{i}', bm, 'Feather', smooth=60)
                tube(f'Edge{side}{r}{i}', [tuple(p) for p in rim], .36 if r < 2 else .30, 'Leaf', n=6)


def normals(bm, side):
    """An open sheet has no inside, so say which way is out."""
    bm.normal_update()
    if sum(f.normal.y for f in bm.faces) * side < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)


def eyes():
    for s in (1, -1):
        x, z = EYE; y = D.side(x, z); n = Vector((D.side(x - 1, z) - D.side(x + 1, z), 2, D.side(x, z - 1) - D.side(x, z + 1))).normalized(); n.y *= s; at = (x, s * (y - .5), z)
        lathe(f'Ring{s}', [(-1.5, 5.0), (-1.5, 6.3), (.1, 6.3), (.9, 5.95), (1.15, 5.4), (.9, 4.95), (.2, 4.75), (-1.5, 4.75), (-1.5, 5.0)], 'Leaf', at=at, axis=n, n=48, cap=False)
        lathe(f'Pupil{s}', [(-1.2, 4.7), (.0, 4.6), (.5, 4.0), (.9, 2.4), (1.0, 0)], 'Brine', at=at, axis=n, n=40); lathe(f'Lens{s}', [(-.2, 4.72), (.6, 4.6), (1.6, 3.9), (2.4, 2.5), (2.75, 1.0), (2.8, 0)], 'Glass', at=at, axis=n, n=40, cap=False)


def model():
    lean = lambda x: (max(0.0, min(1.0, (x + 13) / (MOUTH + 13))), SLOPE)
    D.hi = MOUTH; o, R = grip(D, lean, dense=np.arange(-140, -132, .6)); D.hi = FRONT[-1][0]
    ampoule(o, D, AT, TILT, SIZE); tube('Lip', [(x + .1, y, z) for x, y, z in R[-1]], .85, 'Leaf', n=10, closed=True); feathers(); eyes(); blade()


attach(globals(), NAME, finish_all, model, bones(AT, D, TILT, SIZE))
if __name__ == '__main__': main(globals())

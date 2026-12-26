"""The Driver's schematic in the manner of a 1901 patent plate: black line, parts lettered, the works cut open.

    python Tools/armoury/driver_schematic.py OUTDIR

Outlines and sawn faces come from the 3D model (schematic.py). The hidden works (lock, reed, steam ways, ejector) are given here in
millimetres on the same axes; they are not in the 3D model. check() tests that each lies in metal or in a pocket and doesn't hit a neighbour.
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from math import pi, sin, cos, tau, radians, degrees, atan2, hypot, sqrt
import numpy as np
from PIL import Image, ImageDraw
import schematic as S

GRIP = float(os.environ.get('DRIVER_GRIP', .97))                  # .88 draws the shorter grip dyl saw on 26 Dec
W, H, Q = 4400, 4640, 2                                          # the sheet; everything is drawn Q times larger
sheet = Image.new('L', (W * Q, H * Q), 255); draw = ImageDraw.Draw(sheet)

# Hidden works, x and z in mm on the middle plane
WHEEL, HAM, TRIG, HINGE, AX = (-74.97, -40.43), (-72.66, -22.94), (-39.66, -50.33), (-7.32, -33.0), -15.0
POCKETS = {'lock': [(-50, -44.4), (-51.2, -41.6), (-57.6, -40.6), (-61.6, -35.6), (-64.4, -31), (-92.1, -32), (-92.1, -44), (-98.2, -58), (-102.5, -68.5), (-94.4, -71.5), (-89.5, -58), (-85, -52), (-78, -52.6), (-62, -52.6), (-57, -54.5), (-50, -54.5)],
           'grip': [(-80.5, -77.5), (-98.5, -74.2), (-104.3, -78), (-117.6, -112.5), (-117.6, -119), (-91, -119), (-91, -112.5)]}
HAND_SLOT = [(-55.2, -13.5), (-60.2, -13.5), (-60.2, -26.5), (-64.4, -34), (-64.4, -44), (-60, -42), (-55.2, -29)]
ECC = 3.35                                                      # the cam pin's distance from the wheel's axis: 6.7 mm of lift
def low(*p): return [(x, z if z > -75 else -50 + (z + 50) * GRIP / .88) for x, z in p]      # the grip's hollow and what stands in it grow with the grip
def pol(c, r, a): return (c[0] + r * cos(radians(a)), c[1] + r * sin(radians(a)))
POCKETS['grip'] = low(*POCKETS['grip'])
CAM = pol(WHEEL, ECC, -90)                                       # at rest the hand is down
HAND = [(CAM[0] - 1.6, CAM[1] - 1.6), (CAM[0] + 1.8, CAM[1] - 1.8), (-62.6, -38.6), (-57.4, -30), (-55.6, -21.6), (-53.6, -20.0), (-55.8, -18.6), (-59.4, -29), (-64.2, -36.2), (CAM[0] - .8, CAM[1] + 2)]
TOE = pol(HAM, 8.6, -40)                                         # the hammer's toe, lifted by the trigger's long arm
ARM = [(-44, -46.6), (-52, -44.6), (-57.4, -42.2), (-61.2, -37.2), (TOE[0] + 1.7, TOE[1] - 2.0), (TOE[0] - .9, TOE[1] - 2.2), (-63.9, -37.0), (-59.6, -44.2), (-55, -47.4), (-47, -50)]
BAR = [(-64.65, -2.0), (-65.35, -2.0), (-65.35, -35.6), (-59.0, -35.6), (-59.0, -34.2), (-64.65, -34.2)]      # at rest below the striker; a pin on the trigger's arm lifts it 3.7 by its shelf
LIFT = (-63.0, -36.8)                                            # that pin, r 1.1
STRUT = ((-80.6, -25.6), (-97.0, -66.2)); SEAT = [(-93.4, -67.2), (-101.0, -64.2), (-102.3, -67.4), (-94.6, -70.4)]
REED = low((-114.6, -112), (-116.2, -111.4), (-101.4, -76.2), (-100.7, -76.5))
AMP = tuple(low((-88.8, -82.5), (-99.8, -111.5))); AMP_R = 5.4
HEAT = low((-88.5, -80.5)) + [ (-84.5, -66), (-77, -57.6), (-64, -53), (-58.8, -43), (-59.2, -28), (-59.2, -9), (-54.4, -4.6)]      # in the right wall, round the well of the right wheel
HEAT_Y, HEAT_R, WEB, HALF = 5.2, .8, 4.38, 3.2                       # how far right the heat bar lies and its radius; the wells' floors; half the lock pocket's width
BORE = 6.5                                                      # mm, both cylinders (driver_form_steam.py)
DRAIN = [(-24.0, -43.1), (-24.0, -52.6)]                              # both cylinders let their spent steam into this one hole, which opens under the frame
WAY = [(70, -5.9), (70, -8.7), (5, -8.7), HINGE]              # the barrel's vent, near the muzzle, and the way down to the hinge


class Fig:
    def __init__(s, x, y, px, x0, z1, flip=-1):
        s.x, s.y, s.px, s.x0, s.z1, s.f = x, y, px, x0, z1, flip       # flip -1: the muzzle is to the left
    def at(s, p): return ((s.x + s.f * (p[0] - s.x0) * s.px) * Q, (s.y + (s.z1 - p[1]) * s.px) * Q)
    def poly(s, pts, fill=255, w=3, ink=0, close=True):
        q = [s.at(p) for p in pts]
        if fill is not None: draw.polygon(q, fill=fill)
        if w: draw.line(q + ([q[0], q[1]] if close else []), fill=ink, width=round(w * Q), joint='curve')
    def line(s, pts, w=3, ink=0, dash=None):
        q = [s.at(p) for p in pts]
        if not dash: draw.line(q, fill=ink, width=round(w * Q), joint='curve'); return
        on, off = dash[0] * Q, dash[1] * Q; run = 0
        for a, b in zip(q, q[1:]):
            L = hypot(b[0] - a[0], b[1] - a[1]); t = 0
            while t < L:
                left = (on - run) if run < on else (on + off - run); e = min(L, t + left); f = lambda k: (a[0] + (b[0] - a[0]) * k / L, a[1] + (b[1] - a[1]) * k / L)
                if run < on: draw.line([f(t), f(e)], fill=ink, width=round(w * Q))
                run = (run + e - t) % (on + off); t = e + 1e-6
    def ring(s, c, r, fill=255, w=3, ink=0): s.poly([pol(c, r, a) for a in np.linspace(0, 360, 73)[:-1]], fill, w, ink)
    def pipe(s, pts, r, w=2.6):
        s.line(pts, 2 * r * s.px + 2 * w); s.line(pts, 2 * r * s.px, 255)
        for p in pts[1:-1]: s.ring(p, r, 255, 0)
    def coil(s, a, b, r, n, w=3):
        d = np.subtract(b, a); L = hypot(*d); d = d / L; m = np.array([-d[1], d[0]]); s.line([a] + [tuple(np.array(a) + d * L * (i + .5) / n + m * r * (1 if i % 2 else -1)) for i in range(n)] + [b], w)
    def hatch(s, pts, step=9, slope=1, w=1.3):
        m = Image.new('1', sheet.size); ImageDraw.Draw(m).polygon([s.at(p) for p in pts], fill=1); ink(np.asarray(m), step, slope, w, m.getbbox())
    def tag(s, name, to, at, size=62, dot=False, foot=None):
        """A letter with a leader line that ends on the part, a little wavy as on the old plates."""
        a, b = np.array(s.at(at)), np.array(s.at(to)); d = b - a; L = hypot(*d); u = d / L; a2 = a + u * size * .62 * Q; n = np.array([-u[1], u[0]])
        k = np.linspace(0, 1, 20); q = [tuple(a2 + (b - a2) * t + n * sin(t * pi) * L * .035) for t in k]; draw.line(q, fill=255, width=9 * Q); draw.line(q, fill=0, width=round(2.4 * Q), joint='curve')
        if dot: draw.ellipse([b[0] - 5 * Q, b[1] - 5 * Q, b[0] + 5 * Q, b[1] + 5 * Q], fill=0)
        base, sub = name[0], name[1:]; f = S.font(size * Q); g = S.font(int(size * .62) * Q)
        for dx, dy in [(i * 5 * Q, j * 5 * Q) for i in (-1, 0, 1) for j in (-1, 0, 1)]: draw.text((a[0] + dx, a[1] + dy), base, font=f, fill=255, anchor='mm')
        draw.text(tuple(a), base, font=f, fill=0, anchor='mm')
        if sub: draw.text((a[0] + f.getlength(base) / 2 + 2 * Q, a[1] - size * .30 * Q), sub, font=g, fill=0, anchor='lm')


def ink(mask, step, slope, w, box=None):
    """Hatch the mask with ruled lines. step and w in sheet pixels."""
    global sheet, draw
    x0, y0, x1, y1 = box or (0, 0, mask.shape[1], mask.shape[0]); yy, xx = np.mgrid[y0:y1, x0:x1]; r = ((xx + slope * yy) / sqrt(2) % (step * Q)) < w * Q; a = np.array(sheet.crop((x0, y0, x1, y1))); a[mask[y0:y1, x0:x1] & r] = 0; sheet.paste(Image.fromarray(a), (x0, y0)); draw = ImageDraw.Draw(sheet)


GROUP = dict(Rib='Barrel', BarrelLug='Barrel', Knuckle='Barrel', Muzzle='Muzzle', Shield='Frame', Guard='Frame', Well='Frame', Rail='Frame', Latch='Latch', Drum='Drum', DrumBand0='Band', DrumBand1='Band', Ratchet='Star', GripStrap='Frame', LockCover='Frame', LockRib='Frame', Bead='Muzzle', Crown='Muzzle', Cheek='Armour', Lame='Armour', LanyardRing='Cap')
HATCH = dict(Barrel=(13, 1, 1.5), Frame=(17, -1, 1.5), Drum=(9, -1, 1.5), Band=(6, 1, 1.3), Muzzle=(7, -1, 1.4), Latch=(9, 1, 1.4), ButtCap=(9, 1, 1.4), ButtBand=(6, -1, 1.4), EngineCylinder=(8, 1, 1.5), Shield=(17, -1, 1.5), Nose0=(5, 1, 1.6), GripBone=(22, 1, 1.0), Armour=(6, 1, 1.9), Tyre=(7, -1, 1.5), WheelHub=(7, -1, 1.5), Weight=(7, -1, 1.5), CrankWeb=(8, 1, 1.5), Rod=(8, -1, 1.5), RodEyeA=(8, -1, 1.5), Arm=(7, -1, 1.5))
PIPES = ('Cover', 'CoverBolt*', 'Cover_R', 'Banjo*', 'HollowBolt*', 'SteamPipe*', 'Pipe*', 'CylBand*', 'Win*', 'Enamel*', 'StripeDry*', 'Lens*', 'Cheek*')


def right():
    """Names of the right engine and armor. They sit let into the frame, so a cut through the middle must leave them out to show the frame whole."""
    import bpy; return [o.name for o in bpy.data.objects if o.name.endswith('_R')]


def family(n):
    if n in HATCH: return n
    n = n[:-2] if n.endswith('_R') else n; n = n if n in GROUP or n in ('RodEyeA',) else n.rstrip('0123456789'); return GROUP.get(n, n)


def put(fig, v, thin=.6, whole=()):
    """Lay a view from schematic.lines on the sheet, sawn faces hatched by part, one metal piece as one."""
    global sheet, draw
    g = [family(n) if n not in GROUP else GROUP[n] for n in v['names']] + ['']; key = {n: i for i, n in enumerate(dict.fromkeys(g))}; grp = np.array([key[n] for n in g])[v['part']]; sawn = v['sawn']
    e = np.zeros(sawn.shape, bool); s2 = np.where(sawn, grp, -1); e[:, 1:] |= s2[:, 1:] != s2[:, :-1]; e[1:] |= s2[1:] != s2[:-1]; free = np.asarray(Image.fromarray(sawn).convert('L').filter(S.ImageFilter.MaxFilter(3))) > 0
    dark = np.maximum(S.fat(v['outer'], 9), np.maximum(S.fat(e | (v['edge'] & ~free), 5), S.fat(v['crease'] & ~free, 3) * thin)); x, y = int(fig.x * Q), int(fig.y * Q); h, w = dark.shape
    back = np.asarray(sheet.crop((x, y, x + w, y + h)), 'f'); sheet.paste(Image.fromarray(np.minimum(back, 255 * (1 - dark)).astype('u1')), (x, y)); draw = ImageDraw.Draw(sheet)
    for n, (st, sl, wd) in HATCH.items():
        if n in key and n not in whole:
            m = np.zeros((H * Q, W * Q), bool); k = sawn & (grp == key[n]); m[y:y + h, x:x + w] = k[:H * Q - y, :W * Q - x]
            if k.any(): ink(m, st, sl, wd, (x, y, min(W * Q, x + w), min(H * Q, y + h)))


def text(x, y, s, size=40, kind='Regular', anchor='lm'): draw.text((x * Q, y * Q), s, font=S.font(round(size * Q), kind), fill=0, anchor=anchor)
def wrap(x, y, w, s, size, kind='Regular', lead=1.22):
    f = S.font(round(size * Q), kind); row = ''
    for t in s.split():
        if f.getlength(row + ' ' + t) > w * Q: text(x, y, row, size, kind); y += size * lead; row = t
        else: row = (row + ' ' + t).strip()
    text(x, y, row, size, kind); return y + size * lead


def dims(fig, a, b, off, s, up=False):
    """A measured line from a to b (mm), set off by `off` mm."""
    v = lambda p: (p[0] + off, p[1]) if up else (p[0], p[1] + off); p, q = v(a), v(b); fig.line([a, v((a[0], a[1]))], 1.2); fig.line([b, q], 1.2); fig.line([p, q], 1.4)
    for m, n in ((p, q), (q, p)): d = np.subtract(n, m) / hypot(*np.subtract(n, m)) * 3; k = np.array([-d[1], d[0]]) * .28; fig.poly([m, tuple(m + d + k), tuple(m + d - k)], 0, 0)
    c = fig.at(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)); f = S.font(38 * Q, 'Regular'); l = f.getlength(s) / 2 + 10 * Q; draw.rectangle([c[0] - l, c[1] - 24 * Q, c[0] + l, c[1] + 24 * Q], fill=255); draw.text(c, s, font=f, fill=0, anchor='mm')


def fig2(px=10.6, x=90, y=250):
    f = Fig(x, y, px, 116, 24); f.w, f.h = 250, 166
    v = S.lines((0, -1, 0), (0, 0, 1), (116 - 125, 0, 24 - 83), (250, 166), px * Q, cut=.01, hide=('BoreLiner', 'SidePlate', 'PlateScrew*', 'GripBone', 'GripScrew*', 'Bezel*', 'Water*', 'Face*', 'Charge*', 'HingeScrew*', 'Hinge', 'Win*', 'Enamel*', 'StripeDry*', 'LockCover', 'LockRib', *right(), 'LatchLever', 'LatchScrew*', 'Ratchet', 'Well', 'Rail'), crease=.35); put(f, v, .55, ('Hammer', 'Trigger'))
    # pockets, then the works in them
    whole = {}
    f.poly(POCKETS['lock'], w=3); f.poly(HAND_SLOT, w=3); f.poly([(-49.7, -44.7), (-53.4, -44.7), (-53.4, -54.3), (-49.7, -54.3)], w=0); f.poly([(-60, -39.0), (-64.8, -34.6), (-64.8, -43.6), (-60, -43)], w=0); f.poly([(-65.7, -4), (-67.0, -17), (-67.5, -27.6), (-64.6, -27.6), (-64.6, -4)], w=0); f.poly([(-64.6, -30.6), (-91.8, -30.6), (-91.8, -33.8), (-64.6, -33.8)], w=0); f.poly(POCKETS['grip'], w=3)
    f.poly([(-91, -112.5), (-117.6, -112.5), (-117.6, -120), (-91, -120)], w=3); f.poly([(-91.2, -111), (-117, -111), (-117.4, -114), (-91.2, -114)], w=0)      # the ampoule's way out through the cap
    f.pipe(WAY, 1.15); f.pipe([(70, -5.2), (70, -8.7)], 1.0); f.poly([(68.95, -5.0), (71.05, -5.0), (71.05, -8.0), (68.95, -8.0)], w=0)
    ring = lambda c, r, **k: f.ring(c, r, **k)
    f.pipe(DRAIN, 1.1); ring(DRAIN[0], 1.5, w=2.6)
    ring(HINGE, 5.6); f.hatch([pol(HINGE, 5.5, a) for a in range(0, 360, 6)], 8, 1); ring(HINGE, 1.9)
    # arbor and ejector
    f.poly([(-8.2, -11.5), (-49.4, -11.5), (-49.4, -18.5), (-8.2, -18.5)]); f.hatch([(-8.4, -11.7), (-49.2, -11.7), (-49.2, -18.3), (-8.4, -18.3)], 6, 1); f.poly([(-8.2, -13.25), (-49.4, -13.25), (-49.4, -16.75), (-8.2, -16.75)]); f.poly([(-2.8, -14.1), (-50, -14.1), (-50, -15.9), (-2.8, -15.9)], w=2.6); f.poly([(-49.2, -8), (-53.6, -7.6), (-53.6, -22.4), (-49.2, -22)]); f.hatch([(-49.4, -8.2), (-53.4, -7.8), (-53.4, -22.2), (-49.4, -21.8)], 6, 1)
    for s in (1, -1): f.coil((-21.7, AX + s * 1.3), (-48.6, AX + s * 1.3), .35, 17, 1.8)
    f.poly([(-20.2, -13.35), (-21.4, -13.35), (-21.4, -16.65), (-20.2, -16.65)], 0, 1); f.poly([(-1.2, -15.3), (-2.7, -15.3), (-2.7, -12.4), (-1.2, -12.4)], w=2.8)      # collar; the tab that the fixed arm pushes
    u = np.array(pol((0, 0), 1, 46.6)); w = np.array([-u[1], u[0]]); f.poly([tuple(np.array(HINGE) + u * a + w * k) for a, k in ((5.6, -2.5), (10, -2.0), (17.8, -1.1), (17.8, 1.1), (10, 1.8), (5.6, 2.5))], w=2.8); ring(pol(HINGE, 18.6, 46.6), 1.4, w=2.8)
    # the charge in the top chamber
    c = [(-54.0, 5.9), (-32.6, 5.9), (-32.6, -5.9), (-54.0, -5.9)]; f.poly(c, w=3); f.poly([(-53.6, 5.3), (-32.6, 5.3), (-32.6, -5.3), (-53.6, -5.3)], w=2)
    for i, z in enumerate(np.linspace(-4.6, 3.0, 7)): f.line([(-52.6, z), (-33, z)], 1.6, dash=(22, 10 + 3 * (i % 3)))
    f.poly([(-53.6, .75), (-31.0, .75), (-31.0, -.75), (-53.6, -.75)], w=2)
    # striker, bar, trigger arm, hand, wheel shaft
    f.poly([(-54.4, 1.0), (-64.5, 1.0), (-64.5, -1.0), (-54.4, -1.0)], w=2.4); f.poly([(-58, 2), (-60, 2), (-60, -2), (-58, -2)], w=2.4)
    ring(WHEEL, 6.2, w=2.6); ring(WHEEL, 2.5); f.hatch([pol(WHEEL, 2.4, a) for a in range(0, 360, 10)], 5, 1); f.poly(HAND, w=3); ring(CAM, 1.35)
    a, b = STRUT; f.poly(SEAT); f.hatch(SEAT, 6, 1); d = np.subtract(b, a); L = hypot(*d); d /= L; n = np.array([-d[1], d[0]]); q = lambda t, s: tuple(np.array(a) + d * t + n * s)
    K = 9.2 + 28.6 * (GRIP / .88 - 1); f.poly([q(0, 1.1), q(L + K, 1.1), q(L + K, -2.2), q(L + K - 1.6, -2.2), q(L + K - 1.6, -1.1), q(0, -1.1)], w=2.6); f.coil(q(5.8, 0), q(L - 1.5, 0), 2.35, 15, 2.8); f.poly([q(4, 2.9), q(5.4, 2.9), q(5.4, -2.9), q(4, -2.9)], w=2.6); ring(a, 1.5, w=2.6)
    f.poly(BAR, w=2.4); f.poly(ARM, w=3); ring(TRIG, 1.9); ring(HAM, 2.3); ring(TOE, 1.2, w=2.6); ring(LIFT, 1.1, w=2.6)
    f.coil((-37.2, -46.4), (-33.0, -45.2), .9, 5, 2.2)                                                  # trigger's return spring
    # the click and lock under the cylinder
    f.poly([(-43.0, -44.5), (-43.0, -37.9), (-46.8, -37.9), (-46.8, -44.5)], w=2.6); f.poly([(-43.7, -45.0), (-43.7, -37.6), (-44.9, -36.0), (-46.1, -37.6), (-46.1, -45.0)], w=2.6)
    # reed, ampoule and heat bar
    a, b = map(np.array, AMP); d = (b - a) / hypot(*(b - a)); n = np.array([-d[1], d[0]]); L = hypot(*(AMP[1][0] - AMP[0][0], AMP[1][1] - AMP[0][1])); q = lambda t, s: tuple(a + d * t + n * s); r = AMP_R
    f.poly([q(4, r + .8), q(-2.6, r + .8), q(-4, r - .6), q(-4, -r + .6), q(-2.6, -r - .8), q(4, -r - .8)]); f.hatch([q(3.8, r + .6), q(-2.6, r + .6), q(-3.8, r - .7), q(-3.8, -r + .7), q(-2.6, -r - .6), q(3.8, -r - .6)], 5, 1, 1.6)
    f.poly([q(0, 1.6), q(.6, r - 1.6), q(3, r), q(L - 1, r), q(L, r - 1), q(L, -r + 1), q(L - 1, -r), q(3, -r), q(.6, -r + 1.6), q(0, -1.6)], w=3)
    for i, t in enumerate(np.arange(5, L - 1.5, 2.1)): f.line([q(t, r - 1.2), q(t, -r + 1.2)], 1.6, dash=(16, 8 + 4 * (i % 3)))
    f.poly(REED, w=2.4); f.poly([(-112.2, -110.4), (-118, -108.2), (-119, -112), (-112.8, -114.4)]); f.hatch([(-112.4, -110.6), (-117.9, -108.5), (-118.7, -111.9), (-113, -114.1)], 5, 1, 1.5); f.line(HEAT, 3.4, dash=(20, 9)); f.line([(p[0] - 2.0, p[1] + .9) for p in HEAT[1:-1]], 3.4, dash=(20, 9))
    f.coil((-94, -116.6), (-109, -116.6), 1.4, 13, 2.2); f.poly([(-90, -119), (-118.6, -119), (-118.6, -120.8), (-90, -120.8)]); f.hatch([(-90, -119), (-118.6, -119), (-118.6, -120.8), (-90, -120.8)], 5, -1)
    f.line([(118, 0), (-53, 0)], 1.4, dash=(46, 12))
    for n, to, at in [('A', (40, 9.6), (44, 19.5)), ('A1', (24, 0), (14, 20)), ('B', (-22, -33), (17, -47)), ('C', (-40, 2.6), (-36, 20.5)), ('C1', (-26, 1.5), (-20, 20.5)), ('D', (-14, -47), (1, -65)), ('H', (-24, -51), (-10, -73)), ('E', (-2.6, -35), (6, -56)), ('F', (30, -8.7), (34, -28)), ('F1', (70, -7), (76, -26)), ('K1', (-72.9, -39.6), (-126, -39)), ('L', (-69.3, -41.2), (-65, -84)), ('M', (-51.4, -10), (-51, 21.5)), ('N', (-90, -7.6), (-104, 14)), ('N1', (-60.8, .2), (-83, 18)), ('N2', (-65.1, -14), (-118, -10)), ('O', (-90.5, -53.6), (-127, -56)), ('P', (-40, -66), (-24, -84)), ('P1', (-58, -44.6), (-54, -90)),
                     ('R', (-107.3, -91.2), (-130, -84)), ('R1', (-93, -98), (-66, -106)), ('S', (-84.7, -66.7), (-62, -98)), ('T', (-44.9, -41), (-36, -89)), ('U', (-62, 11), (-70, 22)), ('V', (-100, -123.5), (-70, -122)), ('X', (-30, -16.4), (22, -38))]: f.tag(n, to, at)
    return f


def fig1(px=6.0, x=2900, y=260):
    f = Fig(x, y, px, 116, 24); v = S.lines((0, -1, 0), (0, 0, 1), (116 - 125, 0, 24 - 83), (250, 166), px * Q); put(f, v, .5)
    for n, to, at in [('A', (50, 4), (54, 22)), ('B', (-36, -8), (-34, 24)), ('U', (-67, -8), (-84, 17)), ('N', (-96, -7), (-112, 10)), ('Q', (-62.5, -20.5), (-113, -14)), ('K', (-85.4, -44), (-126, -34)), ('J', (-52, -42.5), (-46, -92)), ('G', (-20, -42), (6, -66)), ('a', (-96.5, -41), (-128, -52)), ('a1', (-40, -53.0), (-18, -84)), ('b', (4, -12), (29, -37)), ('b', (42, -7.5), (48, -28)), ('E', (-4, -32), (19, -48)), ('W', (-104, -96), (-127, -88)), ('P', (-41, -68), (-32, -98))]: f.tag(n, to, at, 50)
    dims(f, (109.6, -11), (-17.6, -11), -44, '127 mm (5 in)'); dims(f, (109.6, 18), (-127.8, 18), 16, '237 mm'); return f


def fig3(px=17.5, x=130, y=2470):
    f = Fig(x, y, px, -2, -15); v = S.lines((0, -1, 0), (0, 0, 1), (-2 - 50, 0, -15 - 24.5), (100, 49), px * Q, cut=-8.78, hide=('Rod', 'RodFlute', 'RodEye*', 'RodScrew*', 'CrankWeb', 'CrankPin', 'HeadPin', 'Drum*', 'Nose*', 'Charge*', 'Bezel*', 'Water*', 'Face*', 'Barrel*', 'Guard', 'Trigger', 'Ratchet', 'Latch*', 'GripBone', 'HingeScrew*', 'Hinge', 'Shield', 'EngineCylinder', 'PistonRod', 'Gauge*', 'Needle', 'Tick*', 'Rod*', 'LockCover', 'Bead', 'Crown', *PIPES))
    put(f, v, .5, ('Crosshead',)); z = -43.07; body = [(-13.4, z + 6.4), (-15.4, z + 6.4), (-15.8, z + 5.6), (-26, z + 5.6), (-26.4, z + 6.4), (-28.6, z + 6.4), (-28.8, z + 5.6), (-28.8, z - 5.6), (-28.6, z - 6.4), (-26.4, z - 6.4), (-26, z - 5.6), (-15.8, z - 5.6), (-15.4, z - 6.4), (-13.4, z - 6.4)]; f.poly(body, w=3.4); f.hatch(body, 7, 1)
    b = BORE / 2; f.poly([(-14.6, z + b), (-27.8, z + b), (-27.8, z - b), (-14.6, z - b)]); f.poly([(-14.9, z + b - .1), (-17.5, z + b - .1), (-17.5, z - b + .1), (-14.9, z - b + .1)]); f.hatch([(-15, z + b - .1), (-17.4, z + b - .1), (-17.4, z - b + .1), (-15, z - b + .1)], 7, -1)
    for d in (.9, 1.8): f.line([(-14.9 - d, z + b), (-14.9 - d, z + b - .8)], 5); f.line([(-14.9 - d, z - b), (-14.9 - d, z - b + .8)], 5)
    f.poly([(-17.5, z + 1.5), (-31, z + 1.5), (-31, z - 1.5), (-17.5, z - 1.5)]); f.line([(-24.9, z + b - .1), (-27.5, z + b - .1), (-27.5, z - b + .1), (-24.9, z - b + .1), (-24.9, z + b - .1)], 2.4, dash=(16, 9)); f.ring((-23.2, z - 2.1), .9, 255, 2.6); f.line([(-23.2 - .9, z - 3.2), (-23.2 - .9, -52)], 2.2, dash=(12, 8)); f.line([(-23.2 + .9, z - 3.2), (-23.2 + .9, -52)], 2.2, dash=(12, 8))
    pin, hd = pol(WHEEL, 5, -20), (-33.3, z); f.ring(WHEEL, 5, None, 1.6); far = (-43.3, z)
    f.ring(HINGE, 5.6); f.ring(HINGE, 1.9); f.line([(HINGE[0], HINGE[1] - 1), (HINGE[0], z + 2.6), (HINGE[0] - .8, z + .8), (HINGE[0] - 2.6, z), (-13.6, z)], 7, dash=(20, 9)); f.line([(HINGE[0], HINGE[1] - 1), (HINGE[0], z + 2.6), (HINGE[0] - .8, z + .8), (HINGE[0] - 2.6, z), (-13.6, z)], 3, 255)
    d = np.subtract(hd, pin); L = hypot(*d); d /= L; n = np.array([-d[1], d[0]]); q = lambda t, s: tuple(np.array(pin) + d * t + n * s); f.poly([q(3, -2), q(L / 2, -2.5), q(L - 3, -1.8), q(L - 3, 1.8), q(L / 2, 2.5), q(3, 2)]); f.poly([q(5.6, -.8), q(L / 2, -1.3), q(L - 5.6, -.8), q(L - 5.6, .8), q(L / 2, 1.3), q(5.6, .8)], w=2)
    for c in (pin, hd): f.ring(c, 3.7); f.ring(c, 2.0)
    f.ring(WHEEL, 2.5); f.hatch([pol(WHEEL, 2.4, a) for a in range(0, 360, 10)], 6, 1); f.line([pol(WHEEL, 9, a) for a in np.linspace(-32, -112, 24)], 3); e = pol(WHEEL, 12, -118); f.poly([pol(WHEEL, 9, -122), pol(WHEEL, 10.1, -111), pol(WHEEL, 7.9, -111)], 0, 0)
    for n, to, at in [('G', (-21, z + 5.1), (-24, -28)), ('G1', (-16.2, z - 1.5), (-9, -58)), ('H', (-23.2, z - 2.1), (-27, -61)), ('a1', (-44, -51.2), (-39, -61)), ('a', (-92, -23.6), (-99.5, -17.6)), ('F2', (-7.6, -41.6), (-2.6, -48)), ('E', (-5, -29.6), (-13, -21)), ('J', (-52, -41.4), (-50, -61)), ('K', (-74.6, -52.3), (-67, -63)), ('K1', pol(WHEEL, 2.3, 100), (-62, -21)), ('Y', (-84.2, -40), (-99, -27))]: f.tag(n, to, at, 58)
    return f


def fig4(px=15, x=1960, y=2490):
    """The cylinder sawn across, seen from the muzzle."""
    f = Fig(x, y, px, 27, 14, -1); v = S.lines((-1, 0, 0), (0, 0, 1), (-39, 0, 14 - 29), (54, 58), px * Q, cut=0, hide=('Gauge*', 'Needle', 'Tick*', 'Ratchet', 'Hammer', 'RearSight', 'Latch*', 'Charge*', 'Nose*', 'Well', 'Rail', 'Tyre', 'Arm*', 'Weight', 'WheelHub', 'Rod*', 'Crank*', 'Slide*', 'Exhaust', 'Crosshead', 'HeadPin', 'EngineCylinder', 'Trigger', 'Guard', 'GripBone', 'Butt*', 'Lanyard*', 'Swivel', 'GripScrew*', 'PlateScrew*', 'SidePlate', 'WheelHub*', 'Lame*', 'HeadPin*', 'PistonRod*', 'EngineCylinder*', 'Crosshead*', 'LockCover', 'LockRib', *PIPES)); put(f, v, .4)
    for i in range(7):
        c = (15 * sin(tau * i / 7), AX + 15 * cos(tau * i / 7)); f.ring(c, 5.9); f.ring(c, 5.3, w=2)
        for k in np.linspace(-4.2, 2.6, 6): h = sqrt(5.0 ** 2 - k * k); f.line([(c[0] - h, c[1] + k), (c[0] + h, c[1] + k)], 1.4, dash=(18, 9))
        f.ring(c, .75, w=2)
    f.ring((0, AX), 3.6); f.hatch([pol((0, AX), 3.5, a) for a in range(0, 360, 8)], 6, 1); f.ring((0, AX), 2.0); f.ring((0, AX), .9, w=2)
    for n, to, at in [('C', (1.6, 2.8), (12, 12.5)), ('B', (6.0, -22.0), (21.5, -38)), ('X', (0, -16.6), (-13, -40.5)), ('Z', (21.6, -10.2), (25.2, 5))]: f.tag(n, to, at, 58)
    return f


def fig5(px=15, x=2960, y=2490):
    """What the cylinder sees behind it: the breech face, with the star and the hand's tip."""
    f = Fig(x, y, px, 27, 14, -1); f.poly([pol((0, AX), 22.3, a) for a in np.linspace(-80, 100, 60)] + [pol((0, AX), 22.3, a) for a in np.linspace(100, 280, 60)], w=5)
    f.poly([(-8, -37), (8, -37), (8, -43.5), (-8, -43.5)], w=0); f.line([(-8, -35.9), (-8, -43.5)], 4); f.line([(8, -35.9), (8, -43.5)], 4); f.line([(-8, -43.5), (-3, -42.6), (2, -44), (8, -43.2)], 2)
    for i in range(1, 7): f.line([pol((15 * sin(tau * i / 7), AX + 15 * cos(tau * i / 7)), 5.9, a) for a in range(0, 361, 6)], 1.8, dash=(12, 9))
    f.ring((0, 0), 5.4, w=3); f.hatch([pol((0, 0), 5.3, a) for a in range(0, 360, 6)], 6, 1, 1.5); f.ring((0, 0), 2.6, w=3); f.ring((0, 0), 1.0, w=3)
    star = []
    for i in range(7): a0 = 90 + 360 / 7 * i + 12; star += [pol((0, AX), 4.7, a0), pol((0, AX), 7.6, a0 + 1)] + [pol((0, AX), 7.6 - 2.9 * t, a0 + 1 + 50 * t) for t in np.linspace(.12, .96, 8)]
    f.poly([(.4, -34.6), (4.0, -34.6), (4.0, -31.2), (8.5, -27.6), (8.5, -11.4), (2.4, -11.4), (2.4, -28), (.4, -29.6)], w=2.6); f.poly(star, w=3.4); f.hatch(star, 8, -1, 1.4); f.ring((0, AX), 2.0); f.ring((0, AX), .9, w=2)
    f.poly([(.9, -34.6), (3.2, -34.6), (3.2, -31), (8.0, -26.8), (8.0, -21.2), (7.0, -18.6), (4.6, -18.9), (5.6, -21), (5.2, -25.6), (.9, -29.4)], w=3); f.line([(-1.6, -34), (-1.6, -28)], 3); f.poly([(-1.6, -25.6), (-2.7, -28.6), (-.5, -28.6)], 0, 0)
    f.line([(6.0, -43), (6.0, -38), (11.5, -30), (14.2, -14), (10, -4), (5.2, -1.2)], 3.4, dash=(20, 9)); f.line([(4.4, -43), (4.4, -37.4), (9.6, -29), (12.0, -14), (8.6, -5.6), (4.6, -2.8)], 3.4, dash=(20, 9))
    q = [pol((0, AX), 12.0, a) for a in np.linspace(20, 62, 16)]; f.line(q, 3); f.poly([pol((0, AX), 12.0, 70), pol((0, AX), 13.1, 61), pol((0, AX), 10.9, 61)], 0, 0)
    f.line([(-4.4, -2.4), (-9.6, -5.2), (-17.4, -17.4)], 7); f.line([(-4.4, -2.4), (-9.6, -5.2), (-17.4, -17.4)], 2.6, 255)
    f.poly([(-16.6, -15.0), (-19.6, -13.0), (-21.6, -13.4), (-23.2, -24.8), (-21.4, -26.0), (-18.0, -23.6)], w=3.2); f.line([(-20.4, -13.2), (-21.9, -25.6)], 2.4)
    for n, to, at in [('Q', (-21.0, -19), (-26.5, -8)), ('Q1', (-11, -7.4), (-20, 6)), ('N1', (0.4, .3), (-12.5, 11)), ('S', (13.2, -14), (25.5, -2)), ('M', (-4.6, -17), (-25, -30)), ('L', (6.8, -25), (22, -39))]: f.tag(n, to, at, 58)
    return f


def fig6(px=19, x=1800, y=3560):
    """Sawn across through the wheels' shaft, seen from the muzzle: the gun's left is on the right."""
    f = Fig(x, y, px, -27, -17, 1); v = S.lines((-1, 0, 0), (0, 0, 1), (WHEEL[0], 0, -17 - 23.5), (54, 47), px * Q, cut=0, hide=('Hammer', 'GaugeCase', 'Gauge*', 'Needle', 'Tick*', 'RodScrew*', 'StrapScrew*', 'Trigger', 'Guard', 'Shield', 'RodFlute*', 'GripBone', 'GripScrew*', 'Butt*', 'LatchLever', *PIPES)); put(f, v, .45); c = WHEEL[1]
    f.poly([(-HALF, -31.8), (HALF, -31.8), (HALF, -52.6), (-HALF, -52.6)], w=3)
    for a, b in ((-11.0, -2.5), (-.9, 11.0)): f.poly([(a, c + 2.5), (b, c + 2.5), (b, c - 2.5), (a, c - 2.5)], w=3.2); f.hatch([(a + .1, c + 2.4), (b - .1, c + 2.4), (b - .1, c - 2.4), (a + .1, c - 2.4)], 7, 1)
    for a, b in ((-3.15, -2.5), (-.8, .6)): f.poly([(a, c + 3), (b, c + 3), (b, c - ECC - 1.75), (a, c - ECC - 1.75)], w=2.6); f.hatch([(a + .1, c + 2.9), (b - .1, c + 2.9), (b - .1, c - ECC - 1.7), (a + .1, c - ECC - 1.7)], 5, -1)
    f.poly([(-2.5, c - ECC + 1.3), (-.8, c - ECC + 1.3), (-.8, c - ECC - 1.3), (-2.5, c - ECC - 1.3)], w=2.6); f.poly([(-2.35, c - ECC + 2.4), (-1.05, c - ECC + 2.4), (-1.05, c - ECC - 2.4), (-2.35, c - ECC - 2.4)], w=2.6)      # the crank pin, and the hand's eye on it
    f.ring((-HEAT_Y, -57.0), HEAT_R, 0, 2)
    for n, to, at in [('K', (7.6, c + 9), (24, -23)), ('K', (-7.6, c + 9), (-24, -23)), ('K1', (5.8, c), (23.5, c + 3)), ('J', (-12.6, c - 3.6), (-24.5, c + 5)), ('L', (-2.3, c - ECC), (-22, -60)), ('a', (12.0, -57.4), (23, -58)), ('S', (-HEAT_Y, -57.0), (-15, -63)), ('D', (4, -60), (14, -63.4))]: f.tag(n, to, at, 58)
    return f


def fig7(px=6.0, x=120, y=3540):
    """The right side."""
    f = Fig(x, y, px, -134, 24, 1); v = S.lines((0, 1, 0), (0, 0, 1), (116 - 125, 0, 24 - 83), (250, 166), px * Q); put(f, v, .5)
    for n, to, at in [('G', (-20, -42), (6, -66)), ('J', (-56, -41.6), (-26, -84)), ('K', (-66.6, -49.6), (-46, -100)), ('a', (-96.5, -41), (-126, -44)), ('b', (4, -12), (24, -38)), ('c', (-60, -4), (-98, 14)), ('F2', (-7.6, -41), (18, -54))]: f.tag(n, to, at, 50)
    return f


def fig8(px=6.0, x=2840, y=3700):
    """From above: neither engine stands out past the cylinder."""
    f = Fig(x, y, px, 116, 23, -1); v = S.lines((0, 0, -1), (0, -1, 0), (116 - 125, 0, 0), (250, 46), px * Q); put(f, v, .5)
    for n, to, at in [('B', (-34, 19), (-20, 34)), ('a', (-86, 12.5), (-84, 34)), ('a', (-86, -12.5), (-98, -34)), ('Q', (-65, -19), (-60, -36)), ('b', (4, 11.8), (16, 34))]: f.tag(n, to, at, 50)
    f.line([(118, 0), (-140, 0)], 1.4, dash=(46, 12)); return f


KEY = [('A', 'barrel, eight-sided, with its lug; A¹ the 11.8 mm bore'), ('B', 'cylinder, seven chambers, copper'), ('C', 'charge: brass cup, .45 g of water, push rod; C¹ the ball, crimped in'), ('D', 'frame, one forging with shield and guard'), ('E', 'hinge pin, hollow: the steam crosses the joint through it'),
       ('F', 'steam way under the bore; F¹ its mouth, 39 mm behind the muzzle; F² to the cylinders'), ('G', 'steam cylinder, one each side, 6.5 mm bore; G¹ piston, 10 mm stroke'), ('H', 'exhaust: each piston opens its port at the end of its stroke; both ports share one hole down through the frame'), ('J', 'rods; the right crank stands a quarter turn ahead of the left'), ('K', 'wheels, 25 mm across, both fixed on one cranked shaft K¹; Y counterweight'), ('L', 'hand: a cam pin on K¹ lifts it 6.7 mm'), ('M', 'star: the hand turns it one chamber; it also draws the empties'),
       ('N', 'hammer; N¹ striker; N² safety bar, raised only by the trigger'), ('O', 'mainspring on its strut, whose hook holds the reed still'), ('P', 'trigger; P¹ its arm lifts the hammer’s toe'), ('Q', 'steam gauge, 0 to 200 bar; Q¹ its tube from a capsule behind S, which the charge presses on. Red mark: 58 bar, enough to turn B'), ('R', 'reed: rings when the hammer is up; R¹ brine ampoule'), ('S', 'copper heat bar, in the right wall, bent round the right wheel; it warms the top chamber only'), ('T', 'click; the trigger locks it under the cylinder for the shot'), ('U', 'latch, with the rear sight'), ('V', 'cap: comes off to change the ampoule'), ('W', 'bone grip'), ('X', 'arbor, with the ejector rod and its spring; an arm fixed on the hinge pushes the rod as the barrel opens'), ('Z', 'water window'), ('a', 'wheel armor, three plates, each lapped under the next; a¹ its tail, under the cylinder'), ('b', 'barrel armor, three plates'), ('c', 'recoil shield, in three steps')]


def check():
    """Walls and strokes of the hidden works. Millimetres."""
    from scipy.ndimage import distance_transform_edt as far
    k = 8; X0, Z1, w, h = 20, 30, 170, 175; v = S.lines((0, -1, 0), (0, 0, 1), (X0 - w / 2, 0, Z1 - h / 2), (w, h), k, cut=.01, hide=('SidePlate', 'PlateScrew*', 'GripBone', 'GripScrew*', 'LatchLever', 'LatchScrew*', 'LockCover', 'LockRib', *right()))
    n = np.array([GROUP.get(q, q) for q in v['names']] + ['']); metal = v['sawn'] & np.isin(n[v['part']], ['Frame', 'Hinge']); gap = v['sawn'] & np.isin(n[v['part']], ['Hammer', 'Trigger'])
    def m(pts): i = Image.new('1', (w * k, h * k)); ImageDraw.Draw(i).polygon([((X0 - a) * k, (Z1 - b) * k) for a, b in pts], fill=1); return np.asarray(i)
    disc = lambda c, r: m([pol(c, r, a) for a in range(0, 360, 6)]); a, b = map(np.array, STRUT); d = (b - a) / hypot(*(b - a)); t = np.array([-d[1], d[0]]); spring = m([a + d * 5 + t * 4.1, b + t * 4.1, b - t * 4.1, a + d * 5 - t * 4.1])
    slot = m([(-64.4, 13), (-92.1, 13), (-92.1, -33), (-64.4, -33)]) | m([(-31.7, -44.4), (-52.9, -44.4), (-52.9, -80), (-31.7, -80)]); lock = m(POCKETS['lock']); hand = m(HAND_SLOT); room = lock | slot | hand; solid = metal | room; edge = far(solid) / k
    print('thinnest wall: lock %.1f, mainspring %.1f, grip %.1f mm' % (edge[lock & ~slot & (np.arange(h * k)[:, None] < (Z1 + 52) * k)].min(), edge[spring].min(), edge[m([p for p in POCKETS['grip'] if p[1] > -113])].min()))
    for q, p in dict(arm=ARM, hand=HAND, bar=BAR).items(): print(q, 'outside its pocket: %.2f mm2' % ((m(p) & ~room).sum() / k ** 2))
    for q, (i, j) in dict(arm_shaft=(m(ARM), disc(WHEEL, 2.5)), spring_shaft=(spring, disc(WHEEL, 2.5)), spring_cam=(spring, disc(WHEEL, ECC + 1.8)), arm_cam=(m(ARM), disc(WHEEL, ECC + 1.8))).items(): print(q, 'gap %.1f mm' % (far(~j)[i].min() / k))
    v = S.lines((0, -1, 0), (0, 0, 1), (X0 - w / 2, 0, Z1 - h / 2), (w, h), k, cut=HEAT_Y, hide=[q for q in v['names'] if q not in ('Frame', 'Shield')]); wall = far(np.asarray(Image.fromarray(v['sawn']).convert('L').filter(S.ImageFilter.MedianFilter(9))) > 0) / k
    along = lambda P, e=0: min(wall[int((Z1 - a[1] - (b[1] - a[1]) * u) * k), int((X0 - a[0] - (b[0] - a[0]) * u) * k)] for a, b in zip(P, P[1:]) for u in np.linspace(0, 1, 60)); seg = lambda c, a, b: hypot(*(np.subtract(a, c) + np.subtract(b, a) * np.clip(np.dot(np.subtract(c, a), np.subtract(b, a)) / np.dot(np.subtract(b, a), np.subtract(b, a)), 0, 1)))
    well = min(seg(WHEEL, a, b) for a, b in zip(HEAT, HEAT[1:])) - 13.7 - HEAT_R; print('heat bar: %.1f mm of metal to the wheel well, %.1f to the outside, %.1f to the lock pocket; web between lock pocket and wells %.1f' % (well, along(HEAT[:-1]) - HEAT_R, HEAT_Y - HEAT_R - HALF, WEB - HALF))
    lift = radians(9.5) * hypot(TOE[0] - TRIG[0], TOE[1] - TRIG[1]); toe = radians(33) * 8.6; tooth = 2 * 7.6 * sin(pi / 7); print('trigger arm moves %.1f, the toe needs %.1f; the hand lifts %.1f, a tooth is %.1f; the strut goes down %.1f' % (lift, toe, 2 * ECC, tooth, radians(33) * hypot(STRUT[0][0] - HAM[0], STRUT[0][1] - HAM[1])))


EXTRA = ('Armour', 'Backing', 'Stripe', 'Red', 'Dial', 'White', 'HammerSteel', 'Dusk', 'Ink', 'Nitre', 'Water', 'Blackened', 'BarrelSteel', 'Trigger', 'Iron')     # finishes made elsewhere; a line drawing only needs their names


def gun(out):
    """The armored gun as the pictures show it. Kept in /tmp, since it takes a minute to build."""
    import bpy, driver_form as R, driver_finish as F, driver_armor as K
    here = os.path.dirname(os.path.abspath(__file__)); F.FORM = 'side'; F.WEEPS = [(-37, 8, -43), (-20, 8, -46)]; R.genes(dict(json.load(open(os.path.join(here, '../../Docs/Armoury/Concepts/Sevenpenny/driver_climb.json')))['shape'], length=GRIP)); os.makedirs(out, exist_ok=True)
    import hashlib; key = hashlib.md5(b''.join(open(os.path.join(here, f), 'rb').read() for f in ('driver_form.py', 'driver_armor.py', 'driver_aaa_parts.py')) + str(GRIP).encode()).hexdigest()[:10]; keep = f'/tmp/driver_plate_{key}.blend'
    if os.path.exists(keep): bpy.ops.wm.open_mainfile(filepath=keep); K.use()
    else:
        import starling as T, surfaces, driver_aaa_parts as X
        was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), F.finishes()); T.build(R.side); [bpy.data.materials.new(n) for n in EXTRA if n not in bpy.data.materials]; X.proof = lambda: None; X.add(); K.use(); K.add(); bpy.ops.wm.save_as_mainfile(filepath=keep)
    R.pose_side()


def main(out):
    gun(out)
    text(W / 2, 90, 'THE DRIVER', 84, 'Bold', 'mm'); text(W / 2, 165, 'Seven-shot revolver whose spent steam turns its own cylinder, with an engine on each side', 46, 'Italic', 'mm')
    for f in (fig1, fig2, fig3, fig4, fig5, fig6, fig7, fig8): f()
    for x, y, s in ((300, 1700, 'Fig. 2.'), (3560, 1300, 'Fig. 1.'), (300, 3290, 'Fig. 3.'), (2365, 3410, 'Fig. 4.'), (3365, 3410, 'Fig. 5.'), (2313, 4560, 'Fig. 6.'), (1300, 4400, 'Fig. 7.'), (3590, 4020, 'Fig. 8.')): text(x, y, s, 66, 'Italic', 'mm')
    y = 1375
    for k, s in KEY: text(2900, y, k, 42, 'BoldItalic'); y = wrap(2965, y, 1370, s, 32, lead=1.16) + 1
    check()
    for i, t in enumerate(('All of this but the gauge’s tube is also in the 3D model, inside and out, and no two', 'moving parts there touch except where they should.', 'Fig. 6 is seen from the muzzle, so the gun’s left side is on the right.')): text(2900, 4200 + 42 * i, t, 34, 'Italic')
    im = sheet.resize((W, H), Image.LANCZOS); im.save(os.path.join(out, 'Driver_schematic_armored.png'))


if __name__ == '__main__': main(sys.argv[1])

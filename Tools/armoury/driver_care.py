"""The Driver's visual design study. dyl, 26 Dec, on the gun with its three marks made: "do a whole visual design study to see if we can enhance this
texturally, aesthetically and design wise, just to really give it that love and care".

Four choices, each with today's gun as its first option, so that every change is judged against what is there:
    metal   now | case (frame in case-hardening colours) | blue (frame in deep charcoal blue) | heat (the same blue, drawn to violet, brown and straw only where steam has cooked it)
    art     now | scroll (curls of steam on a stippled ground) | sun (stepped rays from the wheel) | river (flowing engine-turned lines) | stream (the river's lines, parted by the wheel, the hinge and the gauge) | wake (cut deep where the water meets the machinery, dying away into plain steel)
    grip    now | check (chequered panel) | flute (a carved fan) | scrim (a scene pricked into the bone and inked)
    reach   full | quiet (ornament only where the steam works: round the wheel, the hinge and the breech; plain borders elsewhere)
    mend    0 | 1   Oakum's own repairs: a cracked bone slab held by three brass staples, and waxed cord through the lanyard ring
    small   0 | 1   sight glasses, dial, numbered chambers, milled bands, ridged hammer, heat-blued screws, medallion, proof line

The engraving follows the model: a flat view of both sides finds where each metal part really shows, and borders and ornament keep their distance from that edge.

    python Tools/armoury/driver_care.py --out DIR --care '{"metal":"case","art":"scroll","grip":"check","small":1}' [--shots side,close] [--samples 24] [--scale 1]
"""
import os, sys, json, argparse, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import pi, sin, cos, tau, radians, sqrt, hypot
import driver_form as R, driver_finish as F, starling as T, surfaces, sevenpenny as S
from surfaces import ramp, noise, mix, edges, bump, g
from driver_finish import M, place, smooth, over, node
from driver_form import V, lathe, plate, tube, bar, smoothloop, W, STEP

CARE = dict(metal='now', art='now', grip='now', small=0, mend=0, reach='full')
X0, X1, Z0, Z1 = -125, 115, -132, 22                            # the part of the side view the ornament maps cover, mm
PX, GRID = 20, 6                                                 # pixels to a millimetre in the maps, and in the flat view that finds the parts
CLIMB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../Docs/Armoury/Concepts/Sevenpenny/driver_climb.json')
ENGRAVED = {'Barrel': 'bore', 'BarrelLug': 'lug', 'Frame': 'frame', 'Rail': 'rail', 'GripBone': 'bone'}


# ---------------------------------------------------------------- where each part shows

def flat_view(side):
    """Looking straight at one side: which part is in front at every point, and how squarely it faces us."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    import hashlib
    key = hashlib.md5(repr([(o.name, len(o.data.vertices), tuple(round(c, 5) for v in o.bound_box for c in v)) for o in bpy.data.objects if o.type == 'MESH']).encode()).hexdigest()[:12]; kept = os.path.join(tempfile.gettempdir(), f'driver_flat_{key}_{side}.npz')
    if os.path.exists(kept):                                     # two million rays: once for each shape is enough
        q = np.load(kept); return q['idx'], q['face'], list(q['names'])
    vs, fs, who, names = [], [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.data.materials and o.data.materials[0] and o.data.materials[0].name == 'Glass': continue
        o.data.calc_loop_triangles(); b = len(vs); vs += [v.co * 1000 for v in o.data.vertices]; t = [tuple(b + i for i in q.vertices) for q in o.data.loop_triangles]; fs += t; who += [len(names)] * len(t); names.append(o.name)
    tree = BVHTree.FromPolygons(vs, fs); nx, nz = (X1 - X0) * GRID, (Z1 - Z0) * GRID; idx = np.full((nz, nx), -1); face = np.zeros((nz, nx)); d = Vector((0, -side, 0))
    for j in range(nz):
        for i in range(nx):
            _, n, f, _ = tree.ray_cast(Vector((X0 + (i + .5) / GRID, side * 60, Z1 - (j + .5) / GRID)), d)
            if f is not None: idx[j, i] = who[f]; face[j, i] = abs(n.y)
    np.savez(kept[:-4] + f'_{os.getpid()}.npz', idx=idx, face=face, names=np.array(names)); os.replace(kept[:-4] + f'_{os.getpid()}.npz', kept); return idx, face, names


def region(idx, face, names, name, square=.90):
    from scipy.ndimage import binary_opening
    from scipy.ndimage import label
    m = binary_opening((idx == names.index(name)) & (face > square), iterations=2); l, n = label(m); big = np.bincount(l.ravel()); big[0] = 0; return (big > 45 * GRID ** 2)[l]      # scraps under 45 mm2 stay plain


# ---------------------------------------------------------------- ornament

class Sheet:
    """Three drawings over one side of the gun: what is cut, what is sunk and dark, and what is gold (on the bone: ink, ink, relief)."""
    def __init__(s):
        from PIL import Image, ImageDraw
        size = ((X1 - X0) * PX, (Z1 - Z0) * PX); s.im = [Image.new('L', size) for _ in range(3)]; s.d = [ImageDraw.Draw(i) for i in s.im]
    q = staticmethod(lambda p: ((p[0] - X0) * PX, (Z1 - p[1]) * PX))
    def line(s, pts, w=.13, k=0, v=255): s.d[k].line([s.q(p) for p in pts], fill=v, width=max(1, round(w * PX)), joint='curve')
    def poly(s, pts, k=0, v=255): s.d[k].polygon([s.q(p) for p in pts], fill=v)
    def disc(s, p, r, k=0, v=255): x, y = s.q(p); r *= PX; s.d[k].ellipse((x - r, y - r, x + r, y + r), fill=v)
    def paint(s, a, k):
        """Lay a computed picture, 0 to 1, over a drawing."""
        from PIL import Image, ImageChops
        s.im[k].paste(ImageChops.lighter(s.im[k], Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)))); from PIL import ImageDraw; s.d[k] = ImageDraw.Draw(s.im[k])


def far(mask, soft=1.2):
    """Distance in mm from the edge of a region, drawn at the maps' own size and smoothed so that borders run clean."""
    from scipy.ndimage import distance_transform_edt as edt, gaussian_filter, zoom
    d = gaussian_filter(edt(mask) - edt(~mask), soft) / GRID; return d, zoom(d, (((Z1 - Z0) * PX) / mask.shape[0], ((X1 - X0) * PX) / mask.shape[1]), order=1)


def grid():
    y, x = np.mgrid[0:(Z1 - Z0) * PX, 0:(X1 - X0) * PX].astype(np.float32); return X0 + (x + .5) / PX, Z1 - (y + .5) / PX


def rule(d, at, w): return np.clip((w / 2 - np.abs(d - at)) * PX + .5, 0, 1)      # a line that keeps one distance from the region's edge


def curl(s, c, r, hand, start):
    """One curl of steam: a ribbon that winds in to a bead, shaded on its outer side, with three small tongues in the gap."""
    c = np.array(c); turns = 1.62; u = np.linspace(0, 1, 90); a = start + hand * tau * turns * u; rad = r * ((1 - u) ** .82 * .84 + .14); at = lambda a, q: c + np.c_[np.cos(a), np.sin(a)] * np.reshape(q, (-1, 1)); width = r * .27 * (1 - u) ** .7
    s.disc(c, r, 1, 0); fine = max(.075, min(.15, r * .06)); s.line(at(a, rad), fine * 1.25); inner = u < .86; s.line(at(a[inner], (rad - width)[inner]), fine * .8)
    n = max(8, int(r * 17)); us = np.linspace(.02, .80, n); A = start + hand * tau * turns * us; q = np.interp(us, u, rad); w = np.interp(us, u, width); deep = .22 + .26 * np.sin(us * 40) ** 2
    if r > .8: [s.line([c + np.array((cos(k), sin(k))) * p, c + np.array((cos(k + hand * .10), sin(k + hand * .10))) * (p - x * y)], fine * .62) for k, p, x, y in zip(A, q, w, deep)]
    s.disc(c + np.array((cos(a[-1]), sin(a[-1]))) * r * .02, r * .17)
    if r > 1.1:
        for f in (.12, .30, .47):
            k = start + hand * tau * turns * f; p0 = np.interp(f, u, rad - width); p = c + np.array((cos(k), sin(k))) * p0; tip = c + np.array((cos(k + hand * .55), sin(k + hand * .55))) * p0 * .70; m = c + np.array((cos(k + hand * .42), sin(k + hand * .42))) * p0 * .93; s.poly([p, m, tip, (p + tip) / 2 - (m - (p + tip) / 2) * .25])


def curls(s, mask, margin, most, seed=1, least=.5):
    """Fill a region with curls, the largest that fit first, each touching its neighbours; what is left between them is stippled."""
    d, D = far(mask); rng = np.random.default_rng(seed); f = d - margin; ny, nx = d.shape; xs = X0 + (np.arange(nx) + .5) / GRID; zs = Z1 - (np.arange(ny) + .5) / GRID; done = []
    s.paint((D > margin) * np.maximum(.62, stipple()), 1)      # dark ground, so that the curls stand bright
    while True:
        top = f.max()
        if top < least or len(done) > 900: break
        big = min(top, most); ok = np.argwhere(f >= big - .02); k = ok[np.argmin(f[ok[:, 0], ok[:, 1]] + .02 * np.abs(ok[:, 1] - nx / 2) / nx)]; c = (xs[k[1]], zs[k[0]]); done.append((c, big)); f = np.minimum(f, np.hypot(xs[None] - c[0], zs[:, None] - c[1]) - big - .04)
    for i, (c, r) in enumerate(done): curl(s, c, r, 1 if i % 2 else -1, rng.uniform(0, tau) if r < most * .9 else pi * (i % 2))
    return D


def stipple(pitch=.34, r=.115):
    x, z = grid(); row = np.floor(z / (pitch * .87)); u = (x + (row % 2) * pitch / 2) / pitch; du = (u - np.floor(u) - .5) * pitch; dv = (z / (pitch * .87) - row - .5) * pitch * .87; return np.clip((r - np.hypot(du, dv)) * PX + .75, 0, 1)


def rays(mask, centre, step, first=6.0, tread=5.2, turn=0.0):
    """Stepped rays, every second one sunk; each ring outward the rays split the light the other way."""
    d, D = far(mask); x, z = grid(); a = np.degrees(np.arctan2(z - centre[1], x - centre[0])) + turn; r = np.hypot(x - centre[0], z - centre[1]); k = np.floor(a / step); off = np.abs((a / step - k) - .5); ringn = np.floor((r - first - 1.6 * np.abs(((k // 2) % 5) - 2)) / tread)
    dark = ((k + ringn) % 2 == 0); edge = np.clip((.07 - (.5 - off) * radians(step) * r) * PX + .5, 0, 1); lvl = (r - first - 1.6 * np.abs(((k // 2) % 5) - 2)) / tread; cap = np.clip((.07 - np.abs(lvl - np.round(lvl)) * tread) * PX + .5, 0, 1)
    hatch = np.clip(np.abs(((r / .26) % 1) - .5) * 4 - .6, 0, 1); return D, np.maximum(edge, cap), dark * hatch


def flow(mask):
    """Engine-turned water: long lines that swell and pinch as they run, like a river seen from a bridge."""
    d, D = far(mask); x, z = grid(); ph = z + 1.5 * np.sin(x / 7.5 + z / 9) + .7 * np.sin(x / 3.4 - z / 5 + 1.3); sw = .5 + .5 * np.sin(x / 7.5 + z / 9 + 1.2 + z * .35); u = ph / .62; near = np.abs(u - np.round(u)) * .62; return D, np.clip((.035 + .12 * sw - near) * PX + .5, 0, 1)


def stream(mask, stones, gap=1.0):
    """The same water, but it has to run round the machinery: the lines are the streamlines of a flow past the wheel, the hinge and the gauge."""
    d, D = far(mask); x, z = grid(); psi = z + 1.1 * np.sin(x / 8.5 + z / 11) + .45 * np.sin(x / 3.9 - z / 6 + 1.3); e = 1.0
    for cx, cz, r in stones: q = np.maximum((x - cx) ** 2 + (z - cz) ** 2, (.8 * r) ** 2); psi = psi - (z - cz) * r * r / q
    gz, gx = np.gradient(psi, 1 / PX); v = np.hypot(gx, gz) + 1e-3; u = psi / gap; near = lambda q: np.abs(q - np.round(q)) * gap / v; sw = .5 + .5 * np.sin(x / 8.5 + z / 11 + 1.2 + z * .35); a = np.clip((.05 + .17 * sw - near(u)) * PX + .5, 0, 1)
    slow = np.clip((.62 - v) / .2, 0, 1); return D, np.maximum(a, slow * np.clip((.035 - near(u + .5)) * PX + .5, 0, 1))      # where the water slackens a finer line runs between


def wake(mask, stones, reach, gap=1.05, jet=None, seed=5):
    """Streamlines again, but each is a stroke: broad where the water strikes the machinery, thinning as it runs on, and each gives out at its own length."""
    d, D = far(mask); x, z = grid(); psi = z + 1.0 * np.sin(x / 9.5 + z / 12) + .4 * np.sin(x / 4.3 - z / 7 + 1.3); t = np.full(x.shape, 9., np.float32)
    for cx, cz, r in stones: q = np.maximum((x - cx) ** 2 + (z - cz) ** 2, (.8 * r) ** 2); psi = psi - (z - cz) * r * r / q; t = np.minimum(t, (np.sqrt(q) - r) / reach)
    if jet is not None: t = (x - jet) / reach                    # on the barrel: steam leaving the breech
    gz, gx = np.gradient(psi, 1 / PX); v = np.hypot(gx, gz) + 1e-3; u = psi / gap; k = np.round(u).astype(int); rng = np.random.default_rng(seed); own_ = rng.uniform(.45, 1.15, 4001)[(k + 2000) % 4001]; beat = rng.uniform(0, tau, 4001)[(k + 2000) % 4001]
    left = np.clip(1 - t / own_, 0, 1); w = left ** .7 * (.13 + .42 * (.5 + .5 * np.sin(x / 6.5 + z / 9 + beat)) ** 1.5) * gap; return D, np.clip((w / 2 / np.maximum(v, .6) - np.abs(u - k) * gap / v) * PX + .5, 0, 1) * (left > .02)


def panels(mask, name):
    """Leave quiet metal where the light should run: the barrel is worked at both ends only, and each panel steps down towards the plain middle."""
    if name != 'Barrel': return mask
    ny, nx = mask.shape; x = X0 + (np.arange(nx) + .5) / GRID; z = np.abs(Z1 - (np.arange(ny) + .5) / GRID); L, Rr = 30, 80; tall = np.where(x < L, 9, np.where(x < L + 3, 3.3, np.where(x < L + 6, 2.0, np.where(x > Rr, 9, np.where(x > Rr - 3, 3.3, np.where(x > Rr - 6, 2.0, 0)))))); return mask & (z[:, None] < tall[None])


def metalwork(s, view, side):
    idx, face, names = view
    for name in ('Frame', 'Rail', 'BarrelLug', 'Barrel', 'Hammer', 'LatchLever'):
        if name not in names: continue
        m = region(idx, face, names, name, .97 if name == 'Barrel' else .93); m = m if CARE['art'] == 'wake' else panels(m, name); d, D = far(m); slim = name in ('Rail', 'Hammer', 'LatchLever')
        s.paint(rule(D, .55, .20), 0); slim or s.paint(rule(D, .95, .10), 0)
        if slim: continue
        if CARE['reach'] == 'quiet':                             # a clean front edge: an arc round the wheel or the hinge, a step on the barrel
            ny, nx = m.shape; gx = X0 + (np.arange(nx) + .5) / GRID; gz = Z1 - (np.arange(ny) + .5) / GRID; near = lambda c, r: np.hypot(gx[None] - c.x, gz[:, None] - c.z) < r
            m = m & {'Frame': near(R.WHEEL, 23.5) | near(R.HINGE, 14), 'BarrelLug': near(R.HINGE, 30), 'Barrel': np.repeat((gx < 60)[None], ny, 0)}[name]; d, D = far(m); s.paint(rule(D, .55, .20), 0); s.paint(rule(D, .95, .10), 0)
        if CARE['art'] == 'wake':
            st = [(R.WHEEL.x, R.WHEEL.z, 15.5), (R.HINGE.x, R.HINGE.z, 9.5), (R.DIAL_.x, R.DIAL_.z, 7.5)]
            D, a = wake(m, st, {'Frame': 13, 'BarrelLug': 26, 'Barrel': 48}[name], .95 if name == 'Barrel' else 1.05, -17 if name == 'Barrel' else None); s.paint(a * (D > 1.3), 0)
        elif CARE['art'] == 'scroll': curls(s, m, 1.35, {'Barrel': 2.9, 'BarrelLug': 3.6, 'Frame': 4.2}[name], 3)
        elif CARE['art'] == 'sun':
            c, st = {'Frame': ((R.WHEEL.x, R.WHEEL.z), 6), 'BarrelLug': ((R.HINGE.x, R.HINGE.z), 6), 'Barrel': ((-17, 0), 5)}[name]; far_ = m
            for half in ((0, 1) if name == 'Barrel' else (0,)):
                q = m.copy(); nx = q.shape[1]; cut_ = int((55 - X0) * GRID)
                if name == 'Barrel': q[:, cut_:] = q[:, cut_:] & (half == 1); q[:, :cut_] = q[:, :cut_] & (half == 0)
                D, a, b = rays(q, c if not half else (113, 0), st, 13 if name == 'Frame' else 6); s.paint(a * (D > 1.25), 0); s.paint(b * (D > 1.25), 1)
        elif CARE['art'] == 'stream': D, a = stream(m, [(R.WHEEL.x, R.WHEEL.z, 15.5), (R.HINGE.x, R.HINGE.z, 9.5), (R.DIAL_.x, R.DIAL_.z, 7.5)] if name != 'Barrel' else [(60, 0, 3.5)]); s.paint(a * (D > 1.25), 0)
        else: D, a = flow(m); s.paint(a * (D > 1.25), 0)


def bonework(s, view, side):
    idx, face, names = view; m = region(idx, face, names, 'GripBone', .62); m = __import__('scipy.ndimage').ndimage.binary_fill_holes(m); d, D = far(m, 5); x, z = grid(); o = bpy.data.objects['GripScrew1']; c = sum((v.co for v in o.data.vertices), V()) / len(o.data.vertices) * 1000; r = np.hypot(x - c.x, z - c.z)
    ax = V((*K_axis(), 0)); u = (x - c.x) * ax.x + (z - c.z) * ax.y; w = (x - c.x) * -ax.y + (z - c.z) * ax.x      # along and across the grip
    if CARE['grip'] == 'check':                                  # diamonds two and a half long, inside a border, round a plain diamond that holds the medallion
        p = 1.25; t = lambda q: np.abs((q / p) % 1 - .5) * 2; a, b = t(w * .92 + u * .40), t(w * .92 - u * .40); h = 1 - np.maximum(a, b); lozenge = np.abs(u) / 13 + np.abs(w) / 7.4; keep = (D > 2.5) & (lozenge > 1); s.paint(keep * h, 2); s.paint(~keep * (D > 0) * 1.0, 2); s.paint(keep * np.clip(np.maximum(a, b) * 6 - 5, 0, 1) * .75, 1); s.paint(rule(D, 1.8, .22), 0); s.paint(np.clip((.13 - np.abs(lozenge - .86) * 6) * PX * .5 + .5, 0, 1) * (D > 2), 0)
    elif CARE['grip'] == 'flute':                                # a fan carved from the heel: seven broad flutes, one for each shot
        f = (c.x + ax.x * -46, c.z + ax.y * -46); a = np.degrees(np.arctan2(-(x - f[0]) * ax.y + (z - f[1]) * ax.x, (x - f[0]) * ax.x + (z - f[1]) * ax.y)); q = a / 6.2; t = np.abs(q - np.round(q)) * 2; hollow = np.sqrt(np.clip(1 - t ** 2, 0, 1)); rr = np.hypot(x - f[0], z - f[1]); end = np.clip((25.5 - 2.2 * t ** 2 - rr) / 1.3, 0, 1) if CARE['mend'] or CARE.get('cord') else 1; keep = (D > 1.7) & (r > 7.6); s.paint(np.where(keep, 1 - hollow * end, 1) * (D > -.3), 2); s.paint(keep * np.clip((t - .90) * 8, 0, 1) * .5 * end, 1); s.paint(rule(r, 7.1, .2) * (D > 1), 0)
    else:                                                        # the river at Vey as a sailor would prick it: chimneys, smoke, water, a heron
        s.paint((D > 0) * 1.0, 2); s.paint(rule(D, 1.5, .24), 0); s.paint(rule(D, 2.05, .10), 0); inside = D > 2.4; at = lambda a, b: (c.x + ax.x * a - ax.y * b, c.z + ax.y * a + ax.x * b); e = Sheet(); scene(e, at)
        for k in (0, 1): s.paint(np.asarray(e.im[k]) / 255 * inside * (r > 6.6), k)
        s.paint(rule(r, 6.2, .2), 0)
    if CARE['mend'] and side == 1:
        q = [(c.x + ax.x * a - ax.y * b, c.z + ax.y * a + ax.x * b) for a, b in CRACK]; [s.line(q, w, 1, v) for w, v in ((3.4, 38), (2.2, 70), (1.2, 125))]; [s.disc((c.x + ax.x * a - ax.y * b, c.z + ax.y * a + ax.x * b), 1.5, 1, 120) for a, b in STAPLED]; q0 = q; q = ragged(q); s.line(q, .42); q = q0; s.line([(q[3]), (q[3][0] + 1.9, q[3][1] - 2.6), (q[3][0] + 2.4, q[3][1] - 4.6)], .2)


def ragged(q, seed=4):
    rng = np.random.default_rng(seed); o = []
    for a, b in zip(q, q[1:]): n = np.array((a[1] - b[1], b[0] - a[0])); o += [tuple(np.array(a) * (1 - t) + np.array(b) * t + n * rng.normal(0, .07) * (0 < t < 1)) for t in (0, .22, .45, .7)]
    return o + [q[-1]]


CRACK = [(-19, -14), (-17.2, -8.5), (-19.4, -4.2), (-16.6, .4), (-18.6, 4.6), (-15.8, 9.0), (-16.6, 14)]      # up and across the left slab, from the screw


HELD = ((-17.9, -6.0, 3.3, .12), (-17.8, 1.4, 3.7, -.10), (-17.0, 7.0, 3.1, .22))      # the staples: place, half length and lean
STAPLED = [(a + k * l * cos(t), b + k * l * sin(t)) for a, b, l, t in HELD for k in (-1, 1)]


def K_axis():
    """Up the grip, as a unit vector in x and z."""
    f, b, _ = R.K.GRIPS['webley']; f, b = np.array(f), np.array(b); p = (f[1] + b[2]) / 2 - (f[-1] + b[-1]) / 2; p /= np.hypot(*p); return float(p[0]), float(p[1])


def scene(e, at):
    """a runs up the grip, b across it towards the back."""
    L = lambda pts, w=.14, k=0: e.line([at(*p) for p in pts], w, k); rng = np.random.default_rng(7)
    for i in range(13):                                          # water below: broken strokes, closer together far away
        a = -13 - i * 1.55 - .035 * i * i; n = 5
        for j in range(n): b = rng.uniform(-10, 8); l = rng.uniform(1.6, 5.5); L([(a + .28 * sin(t * 6 + i), b + l * t) for t in np.linspace(0, 1, 12)], .10 + .012 * i)
    L([(-11.6, -12), (-11.6, 12)], .16)
    for b, w, h in ((-8.2, 1.5, 5), (-5.6, 1.1, 9.5), (-3.2, 1.7, 3.6), (4.4, 1.3, 8), (7.0, 1.7, 5.2)):      # works and chimneys, hatched on the lee side
        e.poly([at(-11.6, b - w), at(-11.6 + h * .45, b - w), at(-11.6 + h * .45, b + w), at(-11.6, b + w)], 1, 150); L([(-11.6, b - w), (-11.6 + h * .45, b - w), (-11.6 + h * .45, b + w), (-11.6, b + w)], .13); L([(-11.6 + h * .45, b - .42), (-11.6 + h, b - .30), (-11.6 + h, b + .30), (-11.6 + h * .45, b + .42)], .16); [L([(-11.6 + .3 * k, b + .1 * w), (-11.6 + .3 * k, b + w)], .08) for k in range(1, int(h * 1.4))]
    for b, a0, r in ((-5.6, -1.6, 1), (4.4, -3.0, -1)):          # smoke that curls up to the medallion and past it
        for q in range(4): L([(a0 + 24 * t, b * (1 - .1 * t) + r * (.5 + 1.8 * t) * sin(3.1 * tau * t ** .8 + q * .35) + q * .28 * (.3 + t)) for t in np.linspace(0, 1, 80)], .10)
    H = lambda a, b: (-24 + a, -2.5 + b)                         # the heron, standing in the shallows
    body = smoothloop([H(7.4, 3.8), H(8.6, 1.6), H(9.0, -.4), H(8.0, -1.8), H(6.6, -1.2), H(6.2, 1.2), H(6.6, 3.0)], 5); e.poly([at(*p) for p in body], 1, 110); L(list(body) + [body[0]], .16); L([H(8.6, -1.2), H(10.4, -2.4), H(11.8, -1.4), H(13.0, -1.6), H(13.7, -2.5), H(13.3, -3.2)], .34); L([H(13.4, -3.0), H(13.0, -6.4)], .24); L([H(13.6, -2.4), H(13.3, 1.0)], .12)
    for b in (.2, 1.0): L([H(6.4, b), H(3.2, b + .2), H(0, b - .1)], .15)
    for k in range(5): L([H(7.9 - .3 * k, 3.2 - .2 * k), H(7.7 - .3 * k, .4)], .09)


def maps():
    """Both sides in one picture for each kind of map: the left side above, the right side below."""
    from PIL import Image
    out = {}; tag = f"{CARE['art']}_{CARE['grip']}_{os.getpid()}"
    sheets = {'metal': [], 'bone': []}
    for side in (1, -1):
        view = flat_view(side)
        for kind, f, on in (('metal', metalwork, CARE['art'] != 'now'), ('bone', bonework, CARE['grip'] != 'now')):
            s = Sheet(); on and f(s, view, side); sheets[kind].append(s)
    for kind, (a, b) in sheets.items():
        if CARE['art' if kind == 'metal' else 'grip'] == 'now': continue
        size = a.im[0].size; im = Image.new('RGB', (size[0], size[1] * 2)); im.paste(Image.merge('RGB', a.im), (0, 0)); im.paste(Image.merge('RGB', b.im), (0, size[1])); p = os.path.join(tempfile.gettempdir(), f'driver_{kind}_{tag}.png'); im.save(p); out[kind] = bpy.data.images.load(p); out[kind].colorspace_settings.name = 'Non-Color'
    return out


# ---------------------------------------------------------------- surfaces

def sheet(nt, image):
    """The map for whichever side we are on. Returns its three channels and how squarely the surface faces sideways."""
    x, y, z = place(nt); f = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(f.outputs['True Normal'], s.inputs[0]); c = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(M(nt, 'DIVIDE', M(nt, 'SUBTRACT', x, X0), X1 - X0), c.inputs[0]); half = M(nt, 'GREATER_THAN', s.outputs[1], 0.0); nt.links.new(M(nt, 'ADD', M(nt, 'DIVIDE', M(nt, 'SUBTRACT', z, Z0), (Z1 - Z0) * 2), M(nt, 'MULTIPLY', half, .5)), c.inputs[1])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = image; t.extension = 'CLIP'; nt.links.new(c.outputs[0], t.inputs[0]); q = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs[0], q.inputs[0]); return q.outputs[0], q.outputs[1], q.outputs[2], M(nt, 'ABSOLUTE', s.outputs[1])


def press(nt, b, height, strength, dist, down=True):
    u = nt.nodes.new('ShaderNodeBump'); u.invert = down; u.inputs['Strength'].default_value = strength; u.inputs['Distance'].default_value = dist; nt.links.new(height, u.inputs['Height'])
    if b.inputs['Normal'].links: nt.links.new(b.inputs['Normal'].links[0].from_socket, u.inputs['Normal'])
    nt.links.new(u.outputs[0], b.inputs['Normal'])


def engrave(name, image, dark, faint):
    """Cuts keep oil and soot; the ground between them is stippled matt. The high points are rubbed thin where a hand or a holster passes."""
    m = bpy.data.materials[name]; nt = m.node_tree; b = nt.nodes['Principled BSDF']; r, gr, _, sq = sheet(nt, image); on = smooth(nt, sq, .80, .93); worn = M(nt, 'ADD', M(nt, 'MULTIPLY', smooth(nt, noise(nt, 38, 4).outputs[0], .30, .52), 1 - faint), faint)
    line = M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', r, on), worn); ground = M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', gr, on), worn); over(nt, b, M(nt, 'MULTIPLY', ground, .88), dark, .75, .3); over(nt, b, M(nt, 'MULTIPLY', line, .92), dark, .7, .3); press(nt, b, M(nt, 'MAXIMUM', line, M(nt, 'MULTIPLY', ground, .7)), .75, .00022)


def cased(nt, b):
    """Case hardening: iron packed in bone charcoal and quenched. Straw, brown, violet and blue lie in clouds with grey between them, under a thin lacquer."""
    b.inputs['Metallic'].default_value = 1; c = nt.nodes.new('ShaderNodeTexCoord'); w = noise(nt, 34, 3, .5); add = nt.nodes.new('ShaderNodeVectorMath'); add.operation = 'MULTIPLY_ADD'; nt.links.new(w.outputs[1], add.inputs[0]); add.inputs[1].default_value = (.024,) * 3; nt.links.new(c.outputs['Object'], add.inputs[2])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 62; n.inputs['Detail'].default_value = 5; n.inputs['Roughness'].default_value = .55; n.inputs['Distortion'].default_value = 1.1; nt.links.new(add.outputs[0], n.inputs['Vector'])
    k = ramp(nt, n, [(.30, (.170, .178, .190)), (.38, (.070, .100, .175)), (.44, (.085, .070, .135)), (.49, (.150, .090, .085)), (.54, (.240, .160, .092)), (.60, (.235, .215, .180)), (.68, (.190, .195, .200)), (.76, (.080, .108, .175))]); a = mix(nt, edges(nt, .8), k, (.46, .44, .41)); nt.links.new(a.outputs[2], b.inputs['Base Color'])
    r = ramp(nt, noise(nt, 70, 5), [(.3, g(.40)), (.7, g(.24))]); nt.links.new(r.outputs[0], b.inputs['Roughness']); bump(nt, b, noise(nt, 700, 3, .6), .10, .00003); b.inputs['Coat Weight'].default_value = .25; b.inputs['Coat Roughness'].default_value = .12


def blued(tone, dark, brown=(.075, .040, .026), rough=(.16, .36), rub=.9):
    """Charcoal blue: a polished blue-black that turns plum, then brown, then bare where it is handled."""
    def f(nt, b):
        b.inputs['Metallic'].default_value = 1; n = noise(nt, 30, 5, .6); k = ramp(nt, n, [(.30, dark), (.50, tone), (.66, tone), (.74, brown)]); a = mix(nt, edges(nt, rub), k, (.42, .40, .38)); nt.links.new(a.outputs[2], b.inputs['Base Color'])
        r = ramp(nt, noise(nt, 75, 5), [(.3, g(rough[1])), (.7, g(rough[0]))]); nt.links.new(r.outputs[0], b.inputs['Roughness']); bump(nt, b, noise(nt, 800, 2, .6, (1, 8, 8)), .06, .00003)
    return f


HOT = [(-19, -46.5, 15), (-52, -15, 19), (-39, -46.5, 12)]       # steam cylinder, breech, the trough the exhaust blows along: x, z and reach in mm


def cooked(nt, b):
    """Charcoal blue that years of steam have let down: plum, brown, then straw, nearest the parts that run hot."""
    blued((.030, .040, .070), (.018, .022, .038))(nt, b); x, y, z = place(nt); t = None
    for cx, cz, r in HOT: a, c = M(nt, 'SUBTRACT', x, cx), M(nt, 'SUBTRACT', z, cz); q = M(nt, 'DIVIDE', M(nt, 'SQRT', M(nt, 'ADD', M(nt, 'MULTIPLY', a, a), M(nt, 'MULTIPLY', c, c))), r); t = q if t is None else M(nt, 'MINIMUM', t, q)
    t = M(nt, 'ADD', t, M(nt, 'MULTIPLY', M(nt, 'SUBTRACT', noise(nt, 75, 5, .6).outputs[0], .5), 1.1)); n = nt.nodes.new('ShaderNodeValToRGB'); e = n.color_ramp.elements
    while len(e) < 5: e.new(.5)
    for q, (p, col) in zip(e, ((.42, (.215, .150, .085)), (.60, (.150, .080, .050)), (.74, (.095, .046, .066)), (.88, (.050, .045, .110)), (1.0, (.032, .044, .085)))): q.position = p; q.color = (*col, 1)
    nt.links.new(t, n.inputs[0]); over(nt, b, M(nt, 'MULTIPLY', smooth(nt, t, 1.25, .75), .85), n.outputs[0])


def chipped(nt, b):
    """Enamel gone in flakes, down to dark steel."""
    f = noise(nt, 330, 5, .7, (.6, 1, 1)); over(nt, b, smooth(nt, f.outputs[0], .575, .60), (.17, .155, .14), .42, 1.0); bump(nt, b, ramp(nt, f, [(.57, g(1)), (.60, g(0))]), .5, .00012)


def sooty(nt, b):
    """Steam and burnt oil blown back from the gap between cylinder and barrel."""
    x, y, z = place(nt); n = M(nt, 'MULTIPLY', M(nt, 'SUBTRACT', noise(nt, 55, 5, .65, (.5, 1, 1)).outputs[0], .5), 26.0); over(nt, b, M(nt, 'MULTIPLY', smooth(nt, M(nt, 'ADD', x, n), 6.0, -18.0), .72), (.040, .030, .024), .55)


def handled(nt, b):
    """Where the hand and the holster rub: the bow of the guard, the back of the frame and the hinge's nose. Blue goes brown there, then thin and bright."""
    x, y, z = place(nt); n = M(nt, 'MULTIPLY', M(nt, 'SUBTRACT', noise(nt, 60, 6, .65).outputs[0], .5), 1.5); t = None
    for cx, cz, r in ((-34, -76, 20), (-101, -58, 15), (-117, -98, 24), (4, -44, 9), (-68, 6, 8)): a, c = M(nt, 'SUBTRACT', x, cx), M(nt, 'SUBTRACT', z, cz); q = M(nt, 'DIVIDE', M(nt, 'SQRT', M(nt, 'ADD', M(nt, 'MULTIPLY', a, a), M(nt, 'MULTIPLY', c, c))), r); t = q if t is None else M(nt, 'MINIMUM', t, q)
    t = M(nt, 'ADD', t, n); over(nt, b, M(nt, 'MULTIPLY', smooth(nt, t, 1.0, .55), .8), (.090, .058, .042), .34); over(nt, b, M(nt, 'MULTIPLY', smooth(nt, t, .62, .20), .9), (.270, .255, .235), .24)


def bright(nt, b):
    """Barrel steel polished along its length: calm, with fine draw lines, and a brown bloom only where dirt can stay."""
    b.inputs['Metallic'].default_value = 1; n = noise(nt, 22, 4, .55, (.35, 1, 1)); k = ramp(nt, n, [(.30, (.235, .228, .215)), (.55, (.325, .318, .303)), (.75, (.36, .353, .338))]); a = mix(nt, edges(nt), k, (.84, .83, .80)); nt.links.new(a.outputs[2], b.inputs['Base Color'])
    r = ramp(nt, noise(nt, 420, 4, .6, (.05, 1, 1)), [(.3, g(.33)), (.7, g(.20))]); nt.links.new(r.outputs[0], b.inputs['Roughness']); bump(nt, b, noise(nt, 1500, 2, .6, (.03, 1, 1)), .10, .00003)


def cord(col):
    def f(nt, b):
        w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 420; w.bands_direction = 'DIAGONAL'; c = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(c.outputs['Object'], w.inputs[0]); k = ramp(nt, w, [(.1, tuple(.35 * q for q in col)), (.7, col)]); nt.links.new(k.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .62; bump(nt, b, w, .5, .0002)
    return f


def finishes():
    surfaces.material('Cord', cord((.105, .070, .040))); surfaces.material('Waxed', cord((.230, .030, .022)))
    if CARE['art'] != 'now':
        def blank(px=26): im = bpy.data.images.new('NoArt', 8, 8, alpha=False); im.pixels.foreach_set(np.tile(np.array([0, 0, 0, 1], np.float32), 64)); return im
        F.engraving = blank
    F.finishes(); grime, weep = F.grime, F.weep
    def new(name, *layers):
        if bpy.data.materials.get(name): bpy.data.materials[name].name = name + 'Old'
        surfaces.material(name, lambda nt, b: [f(nt, b) for f in layers])
    if CARE['metal'] != 'now':
        new('Iron', {'case': cased, 'heat': cooked, 'blue': blued((.030, .040, .070), (.018, .022, .038))}[CARE['metal']], handled, lambda nt, b: grime(nt, b, .0018, most=.7), lambda nt, b: weep(nt, b, 1.3)); new('BarrelSteel', bright, sooty, lambda nt, b: grime(nt, b, .0018, most=.7))
        for n in ('Steel', 'Nickel'): new(n, bright, lambda nt, b: grime(nt, b, .0018, most=.7))
        new('Blackened', blued((.026, .033, .055), (.014, .017, .028)), lambda nt, b: grime(nt, b, .0016, most=.6))
    if CARE['small']:
        new('Dusk', blued((.024, .032, .062), (.020, .022, .040), rough=(.16, .30), rub=.9)); new('Nitre', blued((.020, .050, .150), (.030, .032, .110), (.085, .040, .090), (.12, .26), .35)); new('Trigger', blued((.022, .040, .105), (.026, .026, .075), (.130, .080, .042), (.14, .30), .8), lambda nt, b: grime(nt, b, .0016, most=.6))
        def enamel(col, rough=.12):
            def f(nt, b): k = ramp(nt, noise(nt, 160, 5), [(.3, tuple(.80 * q for q in col)), (.65, col)]); nt.links.new(k.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough + .1; b.inputs['Coat Weight'].default_value = .8; b.inputs['Coat Roughness'].default_value = .05
            return f
        new('Red', enamel((.150, .010, .008)), chipped, lambda nt, b: grime(nt, b, .0012, most=.7)); new('Dial', enamel((.70, .63, .48)), lambda nt, b: grime(nt, b, .0022, (.12, .065, .025), .8)); new('White', enamel((.62, .60, .52))); new('Backing', enamel((.30, .245, .155), .25), lambda nt, b: grime(nt, b, .0016, (.06, .035, .015), .8)); new('Stripe', enamel((.030, .020, .016)))
        def water(nt, b): b.inputs['Base Color'].default_value = (.010, .045, .042, 1); b.inputs['Roughness'].default_value = .03; b.inputs['Alpha'].default_value = .72; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .02
        new('Water', water)


# ---------------------------------------------------------------- small parts

def mesh(name, o, mat, bone, matrix):
    """Turn a text into a mesh that stands where the matrix puts it."""
    bpy.context.view_layer.objects.active = o; [q.select_set(False) for q in bpy.context.selected_objects]; o.select_set(True); bpy.ops.object.convert(target='MESH'); o = bpy.context.view_layer.objects.active; o.name = name; o.data.transform(matrix); o.matrix_world.identity(); o.data.materials.clear(); o.data.materials.append(bpy.data.materials[mat]); o['bone'] = bone; return o


def letters(name, text, at, u, v, size, mat='Ink', bone='frame', deep=.06, space=1.0):
    from mathutils import Matrix
    c = bpy.data.curves.new(name, 'FONT'); c.body = text; c.size = size; c.extrude = deep; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.space_character = space; o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o); u, v = V(u).normalized(), V(v).normalized(); w = u.cross(v)
    m = Matrix((u, v, w)).transposed().to_4x4(); m.translation = V(at); return mesh(name, o, mat, bone, Matrix.Scale(.001, 4) @ m)


def milled(name, x, r, wide, teeth, mat, bone, ax=R.AX):
    """A band whose edge is cut like a coin's."""
    lathe(name, [(x - wide, r - .8), (x - wide, r), (x + wide, r), (x + wide, r - .8)], mat, at=(0, 0, ax), n=teeth * 4, flute=lambda d, t: 1 - .012 * abs(((t / tau * teeth) % 1) - .5) * 2, cap=False, smooth=20, bone=bone)


def small_parts():
    O = bpy.data.objects; ax, Rr, x0, x1 = R.AX, 21.9, -53.0, -18.0
    for o in list(O):
        n = o.name
        if o.type != 'MESH' or not o.data.materials: continue
        if o.data.materials[0] and o.data.materials[0].name == 'Polished' and not n.startswith(('CrankPin', 'HeadPin', 'PistonRod', 'Swivel', 'Lanyard')): o.data.materials[0] = R.mat_('Nitre' if n.startswith('RodScrew') else 'Dusk')
        if n.startswith('Water'): O.remove(o)
    # Sight glasses as on a boiler: cream enamel behind, a dark stripe that looks broad through water and thin through steam, and a domed glass in front
    c = V((0, 0, ax)); a, b = x0 + 11, x1 - 10; mid = (a + b) / 2 + 2; made = set(o.name for o in O)
    for i in range(7):
        t = tau * i / 7; out = V((0, sin(t), cos(t))); side = V((0, cos(t), -sin(t))); at = lambda h: c + out * (Rr + h); O.remove(O[f'Face{i}'])
        slot = lambda e, h: smoothloop([(a - e, -h), (b + e, -h), (b + e + h * .7, 0), (b + e, h), (a - e, h), (a - e - h * .7, 0)], 4)
        plate(f'Enamel{i}', slot(-.1, 2.0), .08, 'Backing', at=at(.74), v=side); plate(f'StripeDry{i}', [(mid, -.28), (b, -.28), (b, .28), (mid, .28)], .06, 'Stripe', at=at(.79), v=side); plate(f'StripeWet{i}', [(a - .6, -1.0), (mid, -1.0), (mid, 1.0), (a - .6, 1.0)], .06, 'Stripe', at=at(.79), v=side)
        q = [(a - 1.2, 0), (a - .4, -2.1), (mid - .5, -2.1)] + [(mid - .5 * cos(k * pi / 2), 2.1 * k) for k in np.linspace(-.9, .9, 9)] + [(mid - .5, 2.1), (a - .4, 2.1)]; plate(f'Water{i}', q, .10, 'Water', at=at(.86), v=side)
        s = [];
        for x in np.linspace(a - 1.5, b + 1.5, 14): e = sqrt(max(.02, 1 - ((x - (a + b) / 2) / ((b - a) / 2 + 1.7)) ** 6)); s.append((c + out * (Rr + .72) + V((x, 0, 0)), side, 2.1 * e, out, .42 * e, 2.0))
        R.B.loft(f'Lens{i}', s, 'Glass', n=28, smooth=80)
        letters(f'Number{i}', str(i + 1), c + out * (Rr + 1.0) + V((x1 - 4.5, 0, 0)), -side, (1, 0, 0), 2.9, 'Ink', deep=.09)
    for o in O:
        if o.name not in made: o['bone'] = 'cylinder'
    for k, x in enumerate((x0 + 1.75, x1 - 6.75 + .1)): milled(f'Milled{k}', x + (0 if k else 4.5), Rr + .75, .32, 150, 'Brass', 'cylinder')
    # Hammer: ridged where the thumb pulls
    p = [V((*W(*q), 0)) for q in ((1158, 127), (1172, 125), (1186, 119.5), (1200, 112), (1214, 101.5), (1228, 94), (1242, 91.5))]
    for k in range(13): t = k / 12 * (len(p) - 1); i = min(int(t), len(p) - 2); q = p[i].lerp(p[i + 1], t - i); bar(f'Thumb{k}', (q.x, -2.9, q.y), (q.x, 2.9, q.y), .30, 'Blackened', bone='hammer')
    # Gauge: figures and a glass
    f = R.FACE_; k = .66; up = (V((0, 0, 1)) - f * f.z).normalized(); rt = up.cross(f).normalized(); was = set(o.name for o in O)
    for v_, n in ((-120, '0'), (-60, '50'), (0, '100'), (60, '150'), (120, '200')): t = radians(v_); letters(f'Figure{n}', n, R.DIAL_ + f * 1.16 * k + (up * cos(t) + rt * sin(t)) * 4.35 * k, rt, up, 1.75 * k, 'Ink', deep=.02)
    lathe('GaugeGlass', [(2.2 * k, 8.4 * k), (3.0 * k, 6.6 * k), (3.6 * k, 3.6 * k), (3.8 * k, 0)], 'Glass', at=R.DIAL_, axis=f, n=48, cap=False, smooth=80)
    # Sight: an ivory bead the eye finds in the dark. Top of the rib: the proof line, read from behind the gun
    fs = O['FrontSight'].data; top = max(v.co.z for v in fs.vertices) * 1000; back = min(v.co.x for v in fs.vertices if v.co.z * 1000 > top - 2.2) * 1000; lathe('Bead', [(-.5, 0), (-.45, .75), (.1, 1.0), (.8, .95), (1.4, 0)], 'White', at=(back - .1, 0, top - 1.5), axis=(1, 0, 0), n=24, smooth=60, bone='top')
    rib = O['Rib'].data; h = max(v.co.z for v in rib.vertices) * 1000; letters('Proof', 'PROVED AT VEY . 58 BAR', (34, 0, h + .01), (0, -1, 0) if 0 else (1, 0, 0), (0, 1, 0), 3.6, 'Ink', 'top', .03, 1.15)
    # Grip: a brass medallion with the seven-spoked wheel, let into the bone round the screw
    for s in (1, -1):
        o = O[f'GripScrew{s}']; m = sum((v.co for v in o.data.vertices), V()) / len(o.data.vertices) * 1000; y = abs(m.y) + .15; q = dict(at=(m.x, 0, m.z), axis=(0, s, 0)); was2 = set(z.name for z in O)
        for z in (f'GripScrew{s}', f'GripScrew{s}Slot'): O[z].data.transform(__import__('mathutils').Matrix.Translation(V((0, s * .0004, 0))))
        lathe(f'Medal{s}', [(y - 2.5, 5.6), (y - .1, 5.6), (y + .35, 5.2), (y + .35, 4.7), (y, 4.4), (y, 0)], 'Brass', n=64, smooth=35, **q); lathe(f'MedalNut{s}', [(y - .2, 2.0), (y + .45, 2.0), (y + .45, 0)], 'Brass', n=28, **q)
        for i in range(7): d = V((cos(tau * i / 7 + .3), 0, sin(tau * i / 7 + .3))); ce = V((m.x, s * (y + .05), m.z)); bar(f'MedalSpoke{s}{i}', ce + d * 1.8, ce + d * 4.7, .34, 'Brass')
        for z in O:
            if z.name not in was2: z['bone'] = 'grip'


def mend():
    """Three brass staples across the crack, bent over by hand and none quite like the next; cord through the ring, whipped at the knot."""
    from mathutils.bvhtree import BVHTree
    o = bpy.data.objects['GripBone']; o.data.calc_loop_triangles(); tree = BVHTree.FromPolygons([v.co * 1000 for v in o.data.vertices], [tuple(t.vertices) for t in o.data.loop_triangles]); sc = bpy.data.objects['GripScrew1'].data.vertices; c = sum((v.co for v in sc), V()) / len(sc) * 1000; ax = K_axis(); at = lambda a, b: V((c.x + ax[0] * a - ax[1] * b, 0, c.z + ax[1] * a + ax[0] * b)); was = R.made()
    def skin(p): return tree.ray_cast(V((p.x, 40, p.z)), V((0, -1, 0)))[0]
    for i, (a, b, l, t) in enumerate(HELD if CARE['mend'] else ()):
        pts = [skin(at(a + l * cos(t) * k, b + l * sin(t) * k)) for k in np.linspace(-1, 1, 7)]; pts = [p + V((0, .55, 0)) for p in pts]; pts = [pts[0] - V((0, 1.2, 0))] + pts + [pts[-1] - V((0, 1.2, 0))]; tube(f'Staple{i}', pts, [.8] + [.95 - .12 * sin(k * 2.1 + i) for k in range(7)] + [.8], 'Brass', n=14)
    r = bpy.data.objects['LanyardRing'].data.vertices; m = sum((v.co for v in r), V()) / len(r) * 1000; d = V((-ax[0], 0, -ax[1])); s_ = V((d.z, 0, -d.x)); path = []
    for k in np.linspace(0, 1, 40): t = tau * k; path.append(m + d * (5.4 + 3.4 * cos(t) + 2.4) + V((0, 3.2 * sin(t), 0)))
    tube('CordLoop', path, 1.15, 'Cord', n=12); base = m + d * 11.4
    for j in (-1, 1): tube(f'CordTail{j}', [base + d * (15 * k) + s_ * (j * (1.0 + 1.6 * k * k)) + V((0, j * .5, 0)) for k in np.linspace(-.05, 1, 16)], 1.05, 'Cord', n=12)
    for k in range(5): R.B.ring(f'Whip{k}', 2.0, .55, 'Waxed', base + d * (1.2 + 1.0 * k), d, 28)
    D_ = [o for o in bpy.data.objects if o.name not in was]
    for o in D_: o['bone'] = 'grip'


def build(care=None):
    """The gun with its care taken. Use in place of driver_form.side."""
    CARE.update(care or {}); was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), finishes())
    def shape():
        R.side(); CARE['small'] and small_parts(); (CARE['mend'] or CARE.get('cord')) and mend(); art = maps() if CARE['art'] != 'now' or CARE['grip'] != 'now' else {}
        if 'metal' in art: engrave('Iron', art['metal'], (.016, .013, .011), .35); [engrave(n, art['metal'], (.016, .014, .012), .6) for n in ('BarrelSteel', 'Steel', 'Nickel')]
        if 'bone' in art:
            m = bpy.data.materials['OldBone']; nt = m.node_tree; b = nt.nodes['Principled BSDF']; r, gr, h, sq = sheet(nt, art['bone']); on = smooth(nt, sq, .25, .5); over(nt, b, M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', r, on), .88), (.045, .024, .014), .5); over(nt, b, M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', gr, on), .72), (.105, .052, .024), .5); press(nt, b, M(nt, 'SUBTRACT', M(nt, 'MULTIPLY', h, on), M(nt, 'MULTIPLY', r, .3)), .9, .00055, False)
    return T.build(shape)


def studio(samples, size):
    """The usual lamps, and one broad dim card behind the camera on each side: flat polished metal shows what stands in front of it, and before that was nothing."""
    from mathutils import Vector
    T.studio(samples, size); sc = bpy.context.scene
    for loc, to, power, sx, sy, col in (((-.25, .95, .30), (-.02, 0, -.04), 3.6, .9, .35, (1, .93, .84)), ((.35, .85, -.45), (0, 0, -.05), 2.2, .7, .3, (.70, .84, 1)), ((.25, -.95, .30), (-.02, 0, -.04), 7, .9, .35, (1, .93, .84))):
        l = bpy.data.lights.new('Card', 'AREA'); l.energy = power; l.shape = 'RECTANGLE'; l.size, l.size_y, l.color = sx, sy, col; o = bpy.data.objects.new('Card', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


CAMS = {'side': ((-.004, 1.0, -.050), (-.004, 0, -.050), 104), 'right': ((-.004, -1.0, -.050), (-.004, 0, -.050), 104), 'three': ((.34, .60, .12), (-.004, 0, -.046), 80), 'close': ((.10, .42, .06), (-.050, 0, -.022), 90), 'eye': ((-.34, .11, .13), (.01, 0, -.035), 58), 'grip': ((-.10, .42, -.04), (-.090, 0, -.075), 110), 'muzzle': ((.22, .34, .07), (.055, 0, -.004), 95), 'drum': ((-.02, .30, .05), (-.036, 0, -.014), 110)}

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--care', default='{}'); p.add_argument('--name', default='care'); p.add_argument('--shots', default='side,close'); p.add_argument('--samples', type=int, default=16); p.add_argument('--scale', type=float, default=.6); p.add_argument('--check', default=''); p.add_argument('--old', action='store_true'); a = p.parse_args()
    F.FORM = 'side'; F.WEEPS = [(-37, 8, -43), (-20, 8, -46)]; R.genes(json.load(open(CLIMB))['shape']); os.makedirs(a.out, exist_ok=True); parts, _ = build(json.loads(a.care)); print(len(parts), 'parts')
    if a.check: [print(run, R.crossings_side(run)) for run in a.check.split(',')]; sys.exit()
    (T.studio if a.old else studio)(a.samples, (int(1800 * a.scale), int(1200 * a.scale)))
    for s in a.shots.split(','): e, t, l = CAMS[s]; T.shoot(os.path.join(a.out, f'{a.name}_{s}.png'), e, t, lens=l)

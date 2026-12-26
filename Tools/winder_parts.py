"""Turn the street people into winders: Dryhand automata that keep the clothes and the walk.

citizens.py --winders calls these in place of the head, neck, forearms, hands and shins.
Pivots, part names and lengths match the people, so PoseCitizens walks both.
Dimensions are centimetres, +Y faces forward. The key is its own part and turns.
"""
from math import sin, cos, pi, tau, exp, sqrt

KEY_Z = 35.          # arbor height above the pelvis pivot. Citizens.cpp uses the same number.
EYE = (3.15, 11.54)  # E pivots at 151+11.54, where PoseCitizens blinks it.
NARROW = (1, 2, 5, 7, 8, 11, 13, 14, 16, 19, 21)
MOUSTACHE = (0, 3, 4, 10, 12, 15, 18, 20)
LACQUER = {'Char': '1b1c22', 'Coffee': '33201c', 'Grey': '77756f', 'Honeycomb': '8a5a2c', 'Russet': '74301f'}


def dyes(dye):
    dye('Tin', 'd8ccb2', 2, .36, .04, 2.3)           # municipal cream enamel
    dye('TinWarm', 'c9b48f', 2, .42, .04, 2.3)
    dye('Oxblood', '8e211c', 2, .33, .05, 2.3)       # painted lobe of the key
    dye('Lens', 'ffae4a', 3, .22, .05, 1, 2.6)
    dye('Pit', '14110f', 2, .8, 0, 2)
    dye('Skull', '6a4529', 1, .42, .08, 1)          # aged bronze, darker than the fittings
    for k, c in LACQUER.items(): dye('Lac'+k, c, 2, .3, .1, 2.3)


def table(rows, z):
    """Monotone enough: smoothstep between rows of (z, value)."""
    if z <= rows[0][0]: return rows[0][1]
    for (a, u), (b, v) in zip(rows, rows[1:]):
        if z <= b:
            t = (z-a)/(b-a)
            return u+(v-u)*(t if len(rows) > 6 else t*t*(3-2*t))
    return rows[-1][1]


class Works:
    def __init__(self, e):
        self.e, self.p, self.g = e, e['person'], e['g']
        for k in ('loft', 'oval', 'rod', 'stroke', 'cube', 'section'): setattr(self, k, e[k])
        self.hair = 'Lac'+e['hair']
        i = self.p
        self.wide = .88+.018*(i % 3) if i in NARROW else .96+.019*(i % 5)   # FrameWidth in PoseCitizens

    def spin(self, m, rows, at=(0, 0, 0), axis='back', n=32, cap=True, teeth=0, bite=0.):
        """Turn (radius, distance) rows about an axis that leaves the body."""
        x, y, z = at
        put = {'back': lambda c, s, d: (x+c, y-d, z+s), 'front': lambda c, s, d: (x+s, y+d, z+c),
               'right': lambda c, s, d: (x+d, y+c, z+s), 'left': lambda c, s, d: (x-d, y+s, z+c)}[axis]
        k = n*2 if teeth else n
        for j, (r, d) in enumerate(rows):
            def co(q):
                w = r-(bite if teeth and int(q*teeth*4/k) % 4 >= 2 else 0)
                return tuple(.01*v for v in put(w*cos(tau*q/k), w*sin(tau*q/k), d))
            q = self.g.points(co(t) for t in range(k))
            if j: self.g.strip(m, q-k, k)
            elif cap: self.g.face(m, *reversed(range(q, q+k)))
        if cap: self.g.face(m, *range(q, q+k))

    def ring(self, m, a, b, d0, d1, at, axis='back', n=32, ease=.18):
        """A closed washer with eased edges, inner radius a, outer radius b."""
        self.spin(m, [(b-ease, d0), (b, d0+ease), (b, d1-ease), (b-ease, d1),
                      (a+ease, d1), (a, d1-ease), (a, d0+ease), (a+ease, d0), (b-ease, d0)], at, axis, n, False)

    # Head -----------------------------------------------------------------
    def face_y(self, x, z):
        w = table(((0, 3.7), (1, 5.), (3, 6.3), (6, 7.15), (10, 7.65), (14, 7.9), (17, 8.2), (20, 8.1)), z)
        f = table(((0, 6.5), (1, 7.6), (3, 8.2), (6, 8.3), (10, 8.35), (14, 8.7), (17, 8.7), (20, 8.2)), z)
        u = min(.999, abs(x)/w)
        d = -1+(f+1)*sqrt(1-u*u)
        b = lambda cx, cz, a, r: exp(-((abs(x)-cx)/a)**2-((z-cz)/r)**2)
        d += .75*b(3.1, 13.75, 2.6, .8)-.85*b(EYE[0], EYE[1], 1.7, 1.6)      # brow, socket
        nose = min(1, max(0, (12.6-z)/4.6))
        d += (.55+1.55*nose)*exp(-(x/(.75+.42*nose))**2)*(1 if z > 7.9 else exp(-((z-7.9)/.45)**2))*(z < 13.4)
        d += .35*b(4.6, 8.6, 1.7, 1.5)-.5*b(0, 5.3, 2.7, 1.15)+.45*b(0, 2., 1.9, 1.1)
        return d

    def head(self):
        g, hair = self.g, self.hair
        trim = self.e['trimcol']
        zs = [0, .35, .9, 1.6, 2.4, 3.2, 4, 4.6, 5.2, 5.8, 6.4, 7, 7.5, 7.9, 8.2, 8.6, 9.2, 9.8, 10.4, 10.9, 11.4,
              11.9, 12.4, 12.9, 13.4, 13.9, 14.4, 15.1, 15.9, 16.8, 17.8, 19.2, 20.8, 22.3, 23.5, 24.2, 24.5]
        half = [.03, .09, .15, .21, .275, .34, .41, .48, .56, .65, .75, .86, .98, 1.12, 1.28, 1.45, 1.64]
        ang = [-a for a in reversed(half)]+half+[1.64+(tau-3.28)*k/16 for k in range(1, 16)]
        n = len(ang)

        def hairline(a):
            a = min(a, tau-a) if a > 0 else -a
            t = min(1, max(0, (a-.9)/.74))
            return 16.1-.7*min(a, .9)**2-(3.13)*t*t*(3-2*t)
        # Snap one ring of points in every column to the hairline, so its edge is a clean curve.
        snap = [min(range(1, len(zs)), key=lambda j: abs(zs[j]-hairline(a))) for a in ang]
        for j, ring in enumerate(zs):
            row = []
            for c, a in enumerate(ang):
                z = hairline(a) if snap[c] == j else ring
                if z < 17:
                    w = table(((0, 3.7), (1, 5.), (3, 6.3), (6, 7.15), (10, 7.65), (14, 7.9), (17, 8.2), (20, 8.1)), z)
                    b = table(((0, -3.2), (3, -5.6), (8, -8.4), (13, -9.9), (17, -10.4)), z)
                    x = -w*sin(a)
                    y = self.face_y(x, z) if cos(a) > 0 else -1+(b+1)*abs(cos(a))
                else:
                    t = (z-17)/7.5
                    s = sqrt(max(0, 1-t**2.4))
                    x, y = -8.35*s*sin(a), -.95+(9.55 if cos(a) > 0 else 9.5)*s*cos(a)
                row.append((.01*x, .01*y, .01*z))
            q = g.points(row)
            if not j:
                g.face('Skull', *reversed(range(q, q+n)))
                continue
            zc = .5*(ring+zs[j-1])
            for k in range(n):
                a = .5*(ang[k]+(ang[(k+1) % n] if k+1 < n else ang[0]+tau))
                m = 'Skull' if 1.64 < a < tau-1.64 else 'Tin'
                # One painted stripe down the left eye carries the trade colour.
                if m == 'Tin' and .34 < a < .48 and (zc < 9.6 or zc > 13.6): m = trim
                nk = (k+1) % n
                A, B, C, D = q-n+k, q-n+nk, q+nk, q+k
                u, v = snap[k], snap[nk]
                if j <= min(u, v): g.face(m, A, B, C, D)
                elif j > max(u, v): g.face(hair, A, B, C, D)
                elif u >= j: g.face(m, A, B, D); g.face(hair, B, C, D)
                else: g.face(m, A, B, C); g.face(hair, A, C, D)
        g.face(hair, *range(q, q+n))
        # The face is a plate. A brass bead covers its edge from temple to jaw.
        for s in (1, -1):
            edge = []
            for z in (.9, 2.4, 4.6, 7, 9.8, 12.4, 13.2):
                w = table(((0, 3.7), (1, 5.), (3, 6.3), (6, 7.15), (10, 7.65), (14, 7.9), (17, 8.2), (20, 8.1)), z)
                edge.append((s*w*sin(1.6), -1.1, z))
            self.stroke('Brass', edge, [.24]*7, 6)
            # Listening drum in place of an ear, with a slotted cap.
            side = 'right' if s > 0 else 'left'
            at = (s*7.2, -.9, 10.2)
            self.spin('Bronze', [(2.3, 0), (2.45, .5), (2.2, 1.15)], at, side, 20)
            self.spin('Brass', [(1.7, 1.15), (1.7, 1.45), (1.35, 1.7)], at, side, 20)
            for k in (-1, 0, 1): self.cube('Pit', s*8.92, -.9+.75*k, 10.2, .1, .3, 1.7)
            # Lens barrel. The bright glass itself is part E, so it can shutter.
            x = s*EYE[0]
            y = self.face_y(x, EYE[1])
            self.ring('Brass', 1.42, 1.98, -.9, .95, (x, y, EYE[1]), 'front', 24)
            self.spin('Pit', [(1.46, -.9), (1.46, .1)], (x, y, EYE[1]), 'front', 24)
            for k in range(4):
                a = pi/4+k*pi/2
                self.oval('Bronze', x+1.7*sin(a), y+.97, EYE[1]+1.7*cos(a), .17, .12, .17, 6, 3)
            # A half lid keeps the glass from staring.
            self.oval('Skull', x, y+.35, EYE[1]+1.12, 1.62, .95, .72, 16, 8)
            # Painted brow.
            brow = [(s*u, self.face_y(s*u, h)+.05, h) for u, h in ((1.1, 14.05), (2.2, 14.6), (3.5, 14.75), (4.7, 14.35), (5.5, 13.7))]
            self.stroke(hair, brow, [.12, .27, .3, .24, .06], 6)
            # Jaw joint, cut like a puppet's.
            jaw = [(s*u, self.face_y(s*u, h)-.02, h) for u, h in ((3.05, 5.6), (3.1, 4.2), (3.0, 2.8), (2.7, 1.5), (2.3, .7))]
            self.stroke('Pit', jaw, [.13]*5, 5)
            if self.p in MOUSTACHE:
                lip = [(s*u, self.face_y(s*u, h)+.06, h) for u, h in ((.15, 7.05), (1.2, 7.1), (2.4, 6.85), (3.5, 6.7), (4.3, 7.25))]
                self.stroke(hair, lip, [.3, .42, .36, .22, .05], 6)
        # A louvred mouthpiece. The reeds that hum its answers sit behind the slats.
        y = self.face_y(0, 5.4)
        bow = lambda x: y-.035*x*x
        self.cube('Pit', 0, y-.3, 5.35, 4.3, 1.1, 1.2)
        for h in (5.1, 5.6):
            self.stroke('Skull', [(x, bow(x)+.2, h) for x in (-2.1, 0, 2.1)], [.13]*3, 5)
        rim = [(2.35*cos(a)*(1 if abs(cos(a)) > .5 else 1.05), 5.35+.74*sin(a)) for a in [tau*t/20 for t in range(21)]]
        self.stroke('Brass', [(x, bow(x)+.22, h) for x, h in rim], [.2]*21, 6)
        from ward_hats import fit
        fit(self.e, hair, hair, 'Brass' if hair == 'LacGrey' else 'LacGrey' if hair == 'LacChar' else 'LacChar')
        self.section('H', 0, 0, 151)
        for s in (1, -1):
            x = s*EYE[0]
            at = (x, self.face_y(x, EYE[1]), 0)
            self.spin('Lens', [(1.36, .1), (1.2, .42), (.8, .62), (.45, .7)], at, 'front', 20)
            self.spin('Pit', [(.55, .5), (.55, .78), (.4, .86)], at, 'front', 14)     # pupil
            self.ring('Skull', .95, 1.08, .3, .62, at, 'front', 20, .03)             # iris stop
        self.section('E', 0, 0, 151+EYE[1])

    def neck(self):
        self.loft('Iron', [(47, 4.1, 4.4), (63, 4.1, 4.4)], n=18)
        for k in range(8):
            z = 49+1.8*k
            self.loft('Bronze' if k % 2 else 'Brass', [(z, 4.5, 4.8), (z+.45, 5.4, 5.7), (z+.9, 5.4, 5.7), (z+1.35, 4.5, 4.8)], n=20)

    # Back -----------------------------------------------------------------
    def depth(self):
        cut = self.e['clothes']
        return 18.7 if cut.kind == 'scholar' or self.p == 12 else 14.7 if self.p % 2 else 16.6

    def back(self):
        """Service plate: ratchet, click, great wheel and the reserve dial."""
        g, d = self.g, self.depth()
        start = len(g.v)
        at = (0, -d, KEY_Z)
        # Leather-bound opening in the coat, then the cream service plate.
        self.spin('Strap', [(8.6, -5.), (8.6, .1), (7.9, .55)], at, n=40)
        for k in range(20):
            a = tau*k/20
            self.oval('Linen', 8.15*cos(a), -d-.5, KEY_Z+8.15*sin(a), .34, .16, .16, 6, 3)
        self.spin('Tin', [(7.5, .3), (7.5, .9), (7.15, 1.2)], at, n=40)
        self.ring('Brass', 6.9, 7.55, .8, 1.55, at, n=40)
        self.spin('Pit', [(5.7, 1.), (5.7, 1.28)], at, n=36)
        self.spin('Brass', [(5.35, 1.3), (5.35, 1.75)], at, n=48, teeth=24, bite=.75)       # great wheel
        self.spin('Iron', [(3.35, 1.75), (3.35, 2.3)], at, n=36, teeth=12, bite=.6)         # ratchet
        self.stroke('Bronze', [(4.9, -d-2.1, KEY_Z+4.6), (4.2, -d-2.1, KEY_Z+3.1), (3., -d-2.1, KEY_Z+1.75)], [.5, .55, .22], 7)  # click
        self.ring('Brass', 1.6, 2.3, 2.2, 3.3, at, n=24)
        for k in range(6):
            a = tau*k/6+.26
            self.oval('Bronze', 6.35*cos(a), -d-1.25, KEY_Z+6.35*sin(a), .42, .3, .42, 8, 4)
        # Reserve dial: how much of the eight thousand steps is left.
        low = (0, -d+.3, KEY_Z-11.3)
        self.cube('Brass', 0, -d-.2, KEY_Z-8.2, 3., 1.5, 2.6)
        self.spin('Brass', [(3.35, -5.), (3.35, 1.3), (3., 1.6)], low, n=30)
        self.spin('Tin', [(2.8, 1.5), (2.8, 1.7)], low, n=30)
        for k in range(13):
            a = pi*(-.2+1.4*k/12)
            self.oval('Oxblood' if k < 4 else 'Pit', 2.25*cos(a), low[1]-1.72, low[2]+2.25*sin(a), .24, .1, .24, 6, 3)
        a = .35+.13*(self.p % 9)*1.6
        self.rod('Pit', (0, low[1]-1.85, low[2]), (2.*cos(a), low[1]-1.85, low[2]+2.*sin(a)), .13)
        self.oval('Brass', 0, low[1]-1.8, low[2], .4, .3, .4, 8, 4)
        # The torso is narrowed per person in game. Keep the wheels round.
        g.v[start:] = [(x/self.wide, y/.97, z) for x, y, z in g.v[start:]]

    def key(self):
        """Two rings on a stem. One lobe is painted so a turn can be counted from across a street."""
        d = self.depth()
        out = d+10.2
        self.spin('Iron', [(1.25, 1.), (1.25, 10.8)], (0, -d, 0), n=20)
        self.spin('Brass', [(1.9, 2.5), (2.2, 2.9), (2.2, 3.6), (1.55, 4.3)], (0, -d, 0), n=24)
        self.spin('Brass', [(1.6, 7.9), (2., 8.4), (2., 12.), (1.6, 12.5), (.7, 12.7)], (0, -d, 0), n=24)
        for s, m in ((1, 'Bronze'), (-1, 'Oxblood')):
            self.ring(m, 3.35, 5.75, -.95, .95, (s*7.9, -out, 0), n=36, ease=.42)
            self.ring('Brass', 2.95, 3.4, -.7, .7, (s*7.9, -out, 0), n=32, ease=.12)
            # A drop of the bow metal sweeps into the stem on each side.
            self.stroke('Bronze', [(0, -out, 0), (s*1.6, -out, 0), (s*2.7, -out, 0)], [1.9, 1.35, 1.1], 12)
            for k in (-1, 1):
                self.stroke('Bronze', [(s*1.2, -out, k*1.3), (s*2.6, -out, k*1.5), (s*4.1, -out, k*3.3)], [.8, .75, .5], 8)
            for k in range(3):                        # punched count, read with a thumb
                a = pi/2-s*(pi/2)+(k-1)*.34
                self.oval('Brass', s*7.9+4.6*cos(a), -out-.98, 4.6*sin(a), .33, .22, .33, 8, 4)
        self.section('Key', 0, 0, 94+KEY_Z)

    # Limbs ----------------------------------------------------------------
    def forearm(self, s):
        coat, trim = self.e['coat'], self.e['trimcol']
        loft, oval = self.loft, self.oval
        # Sleeve rolled to below the elbow.
        loft(coat, [(-8.6, 4.7, 5.2), (-6.5, 5., 5.7), (-3.3, 5.02, 5.1), (-1, 5.17, 5.48), (.8, 5.03, 5.2),
                    (2, 4.76, 4.87), (3.47, 3.39, 3.81), (4.46, 1.5, 2.08)], n=16, fold=.03)
        loft(trim, [(-10., 5.1, 5.6), (-9.3, 5.5, 6.), (-7.6, 5.55, 6.05), (-6.9, 5.1, 5.7)], n=20, fold=.02)
        loft('Iron', [(-26.4, 2., 2.2), (-8., 2.6, 3.)], n=14)
        loft('Tin', [(-22.9, 2.75, 3.1), (-22.4, 3.05, 3.4), (-16, 3.85, 4.35), (-10.5, 4.15, 4.7), (-9.2, 4.0, 4.5)], n=22)
        for z, w, d in ((-22.6, 3.25, 3.6), (-13., 4.2, 4.72)):
            loft('Brass', [(z-.45, w-.1, d-.1), (z-.25, w+.08, d+.08), (z+.45, w+.1, d+.1), (z+.65, w-.05, d-.05)], n=22)
        # Pull rods to the fingers run in the open between shell and wrist.
        for k in (-1, 0, 1):
            self.rod('Brass', (s*1.9, k*1.1, -26.2), (s*2.2, k*1.3, -21.), .26)
        oval('Bronze', 0, 0, -26.1, 2.35, 2.6, 1.9, 14, 8)

    def palm(self, s):
        self.loft('Skull', [(-9.5, 1.1, 2.9, 0, .2), (-8.6, 1.7, 3.6), (-7, 1.85, 3.85), (-5.4, 1.9, 3.7),
                             (-3, 2., 3.3), (-1.2, 1.8, 2.8), (.6, 1.6, 2.4)], n=16)
        self.loft('Tin', [(-7.9, .5, 2.7, s*1.55), (-7.3, .75, 3.1, s*1.6), (-3.4, .8, 2.8, s*1.7), (-2.6, .5, 2.3, s*1.6)], n=14)
        self.oval('Brass', -s*1.2, 1.3, -5., 1.3, 2.1, 3., 11, 7)
        for k in range(4): self.oval('Brass', 0, 2.85-1.9*k, -8.7, 1.35, .86, 1., 10, 6)

    def fingers(self, s):
        # One shader family and the same lanes as the people, so PoseHand can bend them.
        for j, (base, length) in enumerate(((8.52, 7.42), (8.74, 8.16), (8.46, 7.53), (7.89, 5.81))):
            y, r = 2.85-1.9*j, .84-.035*j
            for a, b, m in ((-.04, .43, 'Brass'), (.505, .745, 'Brass'), (.815, 1.0, 'Bronze')):
                tip = b == 1.0
                za, zb = -base-length*a, -base-length*b
                self.loft(m, [(zb, r*(.45 if tip else .72), r*(.45 if tip else .7)), (zb+.35, r*.93, r*.9),
                              ((za+zb)/2, r*.86, r*.84), (za-.3, r, r*.98), (za, r*.78, r*.76)], y=y, n=10)
            for u in (.467, .78): self.oval('Iron', 0, y, -base-length*u, .7*r, .82*r, .62, 10, 6)
        pts = [(1.21, 1.84, -2.92), (1.55, 2.81, -3.62), (1.94, 3.94, -4.84), (2.38, 4.94, -6.1), (2.64, 5.46, -7.38),
               (2.85, 5.83, -8.42), (2.89, 5.97, -9.37), (3., 6., -10.5)]
        pts = [(-s*x, y, z) for x, y, z in pts]
        self.stroke('Brass', pts[:4], [1., 1.1, 1.08, .8], 10)
        self.stroke('Brass', pts[3:6], [.85, .98, .72], 10)
        self.stroke('Bronze', pts[5:], [.76, .88, .4], 10)
        for k, r in ((3, .98), (5, .86)): self.oval('Iron', *pts[k], r, r, r, 10, 6)

    def shin(self, s):
        pants, trim = self.e['pants'], self.e['trimcol']
        loft = self.loft
        # Breeches buckle under the knee. The knee itself is a brass cap.
        loft(pants, [(-7.5, 5.9, 6.7), (-4, 5.5, 6.4), (1, 5.72, 6.47), (3.52, 4.74, 5.28), (5.02, 2.62, 3.96)], n=18, fold=.03)
        loft('Strap', [(-9.2, 5.75, 6.5), (-8.8, 6.15, 6.95), (-7.3, 6.15, 6.95), (-6.9, 5.8, 6.6)], n=20)
        self.cube('Brass', s*6.2, 0, -8.05, .7, 2.2, 1.9)
        self.oval('Brass', 0, 5.6, -1.2, 3.5, 1.9, 3.7, 16, 8)
        self.oval('Bronze', 0, 7.35, -1.2, 1.1, .5, 1.1, 10, 5)
        loft('Iron', [(-42, 2.4, 2.6), (-8, 3.6, 4.)], n=14)
        # Calf shell in two halves with a brass seam, open behind for the lift rod.
        loft('Tin', [(-35.2, 3.35, 3.8, 0, .3), (-34.6, 3.7, 4.2, 0, .3), (-28, 4.35, 5., 0, 0), (-20, 5.15, 6., 0, -.35),
                     (-14, 5.35, 6.25, 0, -.35), (-10.4, 5.1, 5.9, 0, 0), (-9.6, 4.8, 5.6, 0, 0)], n=26)
        for z, w, d in ((-34.7, 3.9, 4.4), (-11.4, 5.35, 6.15)):
            loft('Brass', [(z-.6, w-.15, d-.15, 0, .15), (z-.35, w+.05, d+.05, 0, .15), (z+.45, w+.05, d+.05, 0, .15), (z+.7, w-.15, d-.15, 0, .15)], n=26)
        self.stroke('Brass', [(0, 5.95, -11.8), (0, 5.8, -14), (0, 5.8, -20), (0, 5.15, -28), (0, 4.65, -34.2)], [.38]*5, 7)
        self.rod('Bronze', (0, -6.9, -14), (0, -4.9, -40), .55, 8)
        self.rod('Brass', (0, -7.1, -11), (0, -6.3, -22), .95, 10)
        loft('Boot', [(-45, 3.9, 4.4), (-42, 4.4, 5.15), (-39.5, 4.6, 5.3), (-37.2, 4.5, 5.45), (-36.5, 4.2, 5.1)], n=18)
        loft('Glove', [(-38.2, 4.7, 5.55), (-37.7, 4.85, 5.7), (-36.4, 4.8, 5.6), (-36, 4.4, 5.2)], n=18)
        for o in (-1, 1): self.rod('Strap', (-1.8*o, 5.1, -42.5), (1.8*o, 5.35, -39.8), .27)

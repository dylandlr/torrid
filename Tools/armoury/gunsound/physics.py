"""What the two steam guns would sound like, worked out from their pressures, masses and speeds. SI units.

    python Tools/armoury/gunsound/physics.py        # prints the brief's numbers

Nothing here is tuned by ear. barrel() solves the gas in the open barrel after the shot has left; report() turns its flow
into sound; the rest are textbook formulas for moving parts, the shot in the air and what it strikes. build.py makes the
sounds from these, and Docs/Armoury/GunSounds.md explains them with sources.
"""
import os, sys
from functools import lru_cache
from math import pi, sqrt, exp, log10
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import steam as S, capstan_mech as M
from sound import GUN as LACQUER, REED

GUNS = {'Lacquer': LACQUER, 'Capstan': M.GUN}
C0, RHO0, PA, T0 = 337.0, 1.24, S.PA, 283.0                       # night air, 10 C
RAIR = 287.0; STEEL, BRASS, GLASS = (2.05e11, 7850.), (1.0e11, 8500.), (6.4e10, 2230.)
EAR = .62                                                         # m, muzzle to the shooter's ear
tau = 2 * pi
spl = lambda p: 20 * log10(max(abs(p), 1e-9) / 2e-5)


@lru_cache(None)
def barrel(name, seconds=.045, n=150):
    """The open barrel after the shot leaves: one-dimensional gas flow, steam and the air that is sucked back in after it.
    Breech at the left with the valve still closing, open air at the right. Returns time, mass flow out, its speed,
    pressure and temperature at the muzzle, and the share of steam."""
    g = GUNS[name]; s, rows = S.fire(g, trace=True); A = pi * g.bore ** 2 / 4; L = g.barrel + g.chamber / A; dx = L / n; x = (np.arange(n) + .5) * dx; k = S.G
    R = np.full(n, S.R); T = np.full(n, s['exit_temp'] + S.TC); p = np.full(n, s['exit']); u = s['speed'] * x / L; Y = np.ones(n); r = p / (R * T)
    U = np.array([r, r * u, p / (k - 1) + .5 * r * u * u, r * Y]); t = 0.; out = []; pb, tb = s['boiler_after'], g.heat + S.TC; mb = pb * g.boiler / (S.R * tb); ub = mb * S.CV * tb
    while t < seconds:
        r, m, e, ry = U; u = m / r; p = np.maximum((k - 1) * (e - .5 * m * u), 500.); Y = np.clip(ry / r, 0, 1); R = Y * S.R + (1 - Y) * RAIR; c = np.sqrt(k * p / r); dt = min(.8 * dx / (np.abs(u) + c).max(), 2e-6)
        W = np.empty((5, n + 2)); W[:, 1:-1] = r, u, p, Y, c; W[:, 0] = r[0], -u[0], p[0], Y[0], c[0]
        a = r[-1], u[-1], p[-1], Y[-1], c[-1]
        if a[1] >= a[4]: W[:, -1] = a                                                 # faster than sound: the outside cannot reach in
        elif a[1] >= 0: q = a[0] * (PA / a[2]) ** (1 / k); W[:, -1] = q, a[1] + (a[2] - PA) / (a[0] * a[4]), PA, a[3], sqrt(k * PA / q)
        else: q = PA / (RAIR * T0); W[:, -1] = q, a[1], PA - .5 * q * a[1] ** 2, 0, sqrt(k * PA / q)
        r_, u_, p_, y_, c_ = W; E = p_ / (k - 1) + .5 * r_ * u_ * u_; Q = np.array([r_, r_ * u_, E, r_ * y_]); F = np.array([r_ * u_, r_ * u_ * u_ + p_, u_ * (E + p_), r_ * u_ * y_])
        lo = np.minimum(u_[:-1] - c_[:-1], u_[1:] - c_[1:]); hi = np.maximum(u_[:-1] + c_[:-1], u_[1:] + c_[1:]); lo = np.minimum(lo, 0); hi = np.maximum(hi, 0)
        H = (hi * F[:, :-1] - lo * F[:, 1:] + hi * lo * (Q[:, 1:] - Q[:, :-1])) / (hi - lo); H[0, 0] = H[2, 0] = H[3, 0] = 0
        U = U - dt / dx * (H[:, 1:] - H[:, :-1])
        since = s['time'] + t; lift = np.sin(pi * since / g.dwell) if since < g.dwell else 0.                              # the valve is still closing
        if lift > 0:
            f = S.flow(pb, tb, p[0], pi * g.port ** 2 / 4 * lift); U[0, 0] += f * dt / (A * dx); U[3, 0] += f * dt / (A * dx); U[2, 0] += f * S.CP * tb * dt / (A * dx); mb -= f * dt; ub -= f * S.CP * tb * dt; pb = ub * (k - 1) / g.boiler; tb = ub / (mb * S.CV)
        U[1] *= 1 - dt * (.02 / (2 * g.bore) * np.abs(u) + 60.)                         # wall friction, and the small steady loss of a narrow pipe
        t += dt; out.append((t, H[0, -1] * A, u[-1], p[-1], p[-1] / (r[-1] * R[-1]), Y[-1], c[-1]))
    o = np.array(out).T; return dict(t=o[0], flow=o[1], u=o[2], p=o[3], T=o[4], Y=o[5], c=o[6], shot=s, trace=np.array(rows), area=A, length=L)


def jet(b):
    """The free jet beyond the muzzle at each moment: fully expanded speed and width, first shock cell, and the two pitches it makes."""
    k = S.G; M_ = np.maximum(b['u'], 0) / b['c']; p0 = b['p'] * (1 + (k - 1) / 2 * M_ ** 2) ** (k / (k - 1)); t0 = b['T'] * (1 + (k - 1) / 2 * M_ ** 2); pr = np.maximum(p0 / PA, 1)
    mj = np.sqrt(2 / (k - 1) * (pr ** ((k - 1) / k) - 1)); tj = t0 / (1 + (k - 1) / 2 * mj ** 2); uj = mj * np.sqrt(k * S.R * tj); d = sqrt(4 * b['area'] / pi)
    flow = np.maximum(b['flow'], 0); dj = np.sqrt(4 * flow * S.R * tj / (PA * np.maximum(uj, 1)) / pi); dj = np.clip(dj, d * .5, d * 4)
    cell = .67 * d * np.sqrt(pr); uc = .6 * uj                                          # convection .55 to .7 of the jet
    screech = np.where(mj > 1.05, uc / (cell * (1 + uc / C0)), 0); power = .5 * flow * uj ** 2; eta = np.minimum(1.2e-4 * (uj / C0) ** 5 * (tj / T0) ** 0 , .01)
    return dict(mach=mj, speed=uj, width=dj, roar=.2 * uj / dj, cell=cell, screech=screech, watts=power * eta, pressure=pr)


def ring(E_rho, thick, a, n=2):
    """Bending note of a thin ring of mean radius a, mode n."""
    return n * (n * n - 1) / sqrt(n * n + 1) * thick / sqrt(12) * sqrt(E_rho[0] / E_rho[1]) / a ** 2 / tau


def bar(E_rho, thick, length, free=True):
    """First bending note of a bar with free ends (or one end held)."""
    return (4.730 if free else 1.875) ** 2 / tau * thick / sqrt(12) * sqrt(E_rho[0] / E_rho[1]) / length ** 2


def tube(E_rho, outer, inner, length): return 4.730 ** 2 / tau * sqrt((outer ** 2 + inner ** 2) / 4) * sqrt(E_rho[0] / E_rho[1]) / length ** 2


def touch(m, r, v, E1=2.05e11, E2=2.05e11):
    """Hertz: how long a ball of mass m and radius r stays on what it hits at v. The click is as sharp as that is short."""
    e = 1 / (.91 / E1 + .91 / E2); return 2.87 * (m * m / (r * e * e * v)) ** .2


def flight(mass, bore, speed, seconds, rate=1000):
    """Speed and path of the shot, its shedding note at the shot, and as heard behind it."""
    k = RHO0 * .49 * pi * bore ** 2 / 4 / (2 * mass); t = np.arange(int(seconds * rate)) / rate; v = speed / (1 + k * speed * t); return dict(t=t, v=v, x=np.log(1 + k * speed * t) / k, note=.18 * v / bore, heard=.18 * v / bore / (1 + v / C0))


def side(bore, speed, cl=.06):
    """Sound of the shed vortices at 1 m from the side: a small force that shakes the air at the shedding note, Pa rms."""
    return .5 * RHO0 * speed ** 2 * pi * bore ** 2 / 4 * cl * tau * .18 * speed / bore / (4 * pi * C0)


def parts():
    """Notes of the parts, Hz, from their sizes in lacquer.py and capstan.py. Shapes are taken as plain bars, rings and discs."""
    i = M.index(); disc = lambda h, a, m=STEEL: 5.25 / (tau * a * a) * h * sqrt(m[0] / (12 * m[1] * .91))
    drum = lambda f: [f, 2.757 * f, 5.404 * f]                                        # overtones of a free bar
    return dict(
        barrel=drum(tube(STEEL, .0060, .0050, .182)), rail=drum(bar(STEEL, .00125, .0517)), spring=.5 * sqrt(LACQUER.spring / (STEEL[1] * pi * .00062 ** 2 * 6 * tau * .0071)),
        vial=ring(GLASS, .00035, .00258), reed=[S.tine(*REED), 1.05 * S.tine(*REED)], ball=.84 * 3200 / .010,
        shaft=sqrt(48 * STEEL[0] * pi * .0055 ** 4 / 4 / .150 ** 3 / i['mass']) / tau, gear=disc(.0065, .0305), tubes=tube(STEEL, .0080, .00525, .105),
        hopper=ring(GLASS, .0010, .0241), feed=ring(GLASS, .0008, .0082), wheel=ring(BRASS, .0080, .0255), lever=drum(bar(STEEL, .009, .110)), half=.6 * ring(STEEL, .0010, .00475),
        slide_home=.5 * LACQUER.slide * .15 ** 2, lock=.5 * i['inertia'] * i['top'] ** 2)


def teeth():
    """When each of the eleven teeth passes: even push, even stop."""
    e = (np.arange(11) + .5) / 11; return np.where(e < .5, np.sqrt(e / 2), 1 - np.sqrt((1 - e) / 2)) * M.index()['seconds']


def numbers():
    o = {}
    for name, g in GUNS.items():
        b = barrel(name); s = b['shot']; j = jet(b); t = b['t']; q = o[name] = {}
        q['push before the shot leaves, ms'] = s['time'] * 1e3
        lvl = np.interp(np.arange(0, .045, 1e-5), t, b['flow']); q['steam leaves for, ms (to 5 %)'] = float(np.nonzero(lvl > .05 * lvl.max())[0][-1] / 100); q['peak flow, kg/s'] = lvl.max()
        q['jet speed, m/s'] = j['speed'][5]; q['jet Mach'] = j['mach'][5]; q['roar centre at the start, Hz'] = j['roar'][5]; q['first shock cell, mm'] = j['cell'][5] * 1e3; w = j['screech'] > 0
        q['shock tone from, Hz'] = j['screech'][w][0]; q['shock tone to, Hz'] = j['screech'][w][-1]; q['shock cells last, ms'] = t[w][-1] * 1e3
        u = np.interp(np.arange(0, .045, 1 / 96000), t, b['p']); lo = int(.004 * 96000); mid = int(.014 * 96000); z = u[lo:mid] - u[lo:mid].mean(); q['suction after, bar below the air'] = (PA - b['p'].min()) / 1e5
        inside = (np.interp(np.arange(.004, .045, 1 / 48000), t, b['u'])); 
        for a, c in ((.004, .012), (.020, .045)):
            v = np.interp(np.arange(a, c, 1 / 48000), t, b['u']); v = v - v.mean(); f = np.fft.rfft(v * np.hanning(len(v)), 1 << 16); q[f'barrel note {a * 1e3:.0f} to {c * 1e3:.0f} ms, Hz'] = float(np.argmax(np.abs(f)[200:]) + 200) * 48000 / 65536
        fl = flight(s and g.shot, g.bore, s['speed'], .4); q['shot Mach'] = s['speed'] / C0; q['flight note at the shot, Hz'] = fl['note'][0]; q['flight note heard, Hz'] = fl['heard'][0]; q['flight level at 1 m, dB'] = spl(side(g.bore, s['speed'])); q['steel on stone, us'] = touch(g.shot, g.bore / 2, s['speed'], E2=5e10) * 1e6
    return o


if __name__ == '__main__':
    n = numbers()
    for k in n['Lacquer']: print(f"{k:40} {n['Lacquer'][k]:10.4g} {n['Capstan'][k]:10.4g}")
    i = M.index(); print('barrel train, J stopped each shot', .5 * i['inertia'] * i['top'] ** 2)
    for k, v in parts().items(): print(f'{k:12}', np.round(v, 4))

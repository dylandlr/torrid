"""Steam ballistics for Torrid's arsenal. Standard library only, SI units.

A gun is two control volumes. A boiler holds superheated steam at charge
pressure. A struck valve opens for a few milliseconds and lets it into the
chamber behind the shot. The chamber does work on the shot while its volume
grows, and the shot, barrel and frame move apart on the recoil spring.

The Torrid part is one term. A reed on the gun keeps time with a charged brine
ampoule, and while it rings, heat crosses into the expanding steam. It is
capped by a power and by the energy left in the glass. Set `reed=0` and the
same code is an ordinary steam gun.

Steam is an ideal gas with a constant Z, fitted at 60 bar and 350 C, where the
tables give 23.7 kg/m3. That is good enough for a game prop and wrong for a
real pressure vessel.
"""
from dataclasses import dataclass, replace
from math import pi, sqrt, sin, exp

R = 461.5 * 0.88      # J/kgK, effective, from the density above
G = 1.30
CV = R / (G - 1)
CP = G * CV
PA = 101325.0
TC = 273.15


@dataclass(frozen=True)
class Gun:
    name: str
    bore: float               # m
    barrel: float             # m of shot travel
    shot: float               # kg, everything leaving one barrel
    barrels: int = 1
    pressure: float = 60e5    # Pa absolute in the boiler
    heat: float = 350.0       # C
    boiler: float = 70e-6     # m3
    chamber: float = 2.0e-6   # m3 behind the shot at rest, per barrel
    port: float = 7.0e-3      # m, valve throat, per barrel
    dwell: float = 3.0e-3     # s the poppet is off its seat
    friction: float = 12.0    # N
    reed: float = 60e3        # W the link can carry, per barrel
    ampoule: float = 1600.0   # J in one glass
    refill: float = 7.5e3     # W from the ampoule into the boiler between shots
    slide: float = 0.42       # kg that recoils
    frame: float = 0.93       # kg held in the hand or on the mount
    spring: float = 5200.0    # N/m
    damper: float = 38.0      # Ns/m
    stroke: float = 0.014     # m of travel before the buffer
    hold: float = 900.0       # N/m, wrist 900, shoulder 6000, bolted mount more


def flow(p0, t0, p1, area, cd=0.82):
    """Mass flow through an orifice, choked where it should be."""
    if p0 <= p1:
        return 0.0
    r = max(p1 / p0, (2 / (G + 1)) ** (G / (G - 1)))
    return cd * area * p0 * sqrt(2 * G / (R * t0 * (G - 1)) * (r ** (2 / G) - r ** ((G + 1) / G)))


def fire(g, dt=1e-6, trace=False):
    """One shot from a full boiler. Returns results and, if asked, the trace."""
    A = pi * g.bore ** 2 / 4
    T0 = g.heat + TC
    n = g.barrels
    mb = g.pressure * g.boiler / (R * T0)
    ub = mb * CV * T0
    mb0, start = mb, ub
    mc = PA * g.chamber / (R * T0)
    uc = mc * CV * T0
    start_c = uc
    x = v = t = 0.0
    fed = lost = 0.0
    left = g.ampoule / n
    peak = 0.0
    rows = []
    while x < g.barrel and t < 0.05:
        Vc = g.chamber + A * x
        pc = uc * (G - 1) / Vc
        Tc = uc / (mc * CV)
        pb = ub * (G - 1) / g.boiler
        Tb = ub / (mb * CV)
        lift = sin(pi * t / g.dwell) if t < g.dwell else 0.0
        at = pi * g.port ** 2 / 4 * lift
        if pb >= pc:
            md = flow(pb, Tb, pc, at); hd = CP * Tb
        else:
            md = -flow(pc, Tc, pb, at); hd = CP * Tc
        # The link holds the steam at charge temperature, and can do no more.
        want = max(0.0, (T0 - Tc) * mc * CV / dt)
        q = min(want, g.reed, left / dt)
        left -= q * dt; fed += q * dt * n
        push = (pc - PA) * A - (g.friction if v > 0 or (pc - PA) * A > g.friction else (pc - PA) * A)
        if x == 0 and push < 0:
            push = 0.0
        v1 = max(0.0, v + push / g.shot * dt)
        dx = (v + v1) / 2 * dt
        uc += (md * hd + q) * dt - pc * A * dx
        lost += PA * A * dx * n + (g.friction * dx * n if v > 0 else 0)
        mc += md * dt
        mb -= md * dt * n; ub -= md * hd * dt * n
        x += dx; v = v1; t += dt
        peak = max(peak, pc)
        if trace:
            rows.append((t, x, v, pc, pb, Tc, q))
    Vc = g.chamber + A * x
    pc = uc * (G - 1) / Vc
    Tc = uc / (mc * CV)
    # Whatever sits in the bore leaves at choked speed and pushes too.
    ve = sqrt(2 * G * R * Tc / (G + 1)) * (1 + (1 - (PA / max(pc, PA)) ** 0.23) / G) if pc > PA else 0.0
    muzzle = 0.5 * g.shot * v * v * n
    before = start + start_c * n + fed
    after = ub + uc * n + muzzle + lost
    impulse = n * (g.shot * v + mc * (v / 2 + ve))
    water = mb0 - mb
    out = {
        'speed': v, 'energy': muzzle, 'per_barrel': muzzle / n, 'time': t, 'peak': peak, 'exit': pc,
        'water': water, 'link': fed, 'impulse': impulse, 'boiler_after': ub * (G - 1) / g.boiler,
        'balance': (after - before) / before, 'exit_temp': Tc - TC,
    }
    # Energy to make the lost steam again from warm feed water.
    out['refill'] = water * (2.99e6 - 0.33e6) + max(0.0, (mb * CV * T0) - ub)
    out['ampoule_left'] = g.ampoule - fed - out['refill']
    out['ready'] = out['refill'] / g.refill
    return (out, rows) if trace else out


def string(g, shots, gap):
    """Rapid fire. The ampoule refills the boiler between shots if it can."""
    T0 = g.heat + TC
    p, out, glass = g.pressure, [], g.ampoule
    for _ in range(shots):
        o = fire(replace(g, pressure=p))
        out.append({'speed': o['speed'], 'pressure': p, 'water': o['water']})
        full = g.pressure * g.boiler / (R * T0)
        gain = 0.0
        if g.reed > 0:
            if glass < o['refill']:
                glass = g.ampoule                  # the magazine steps on
            gain = min(1.0, g.refill * gap / o['refill'])
            glass -= gain * o['refill']
        p = o['boiler_after'] + (g.pressure - o['boiler_after']) * gain
    return out


def recoil(g, impulse, seconds=0.18, dt=2e-5):
    """Slide against frame, frame against a hand (or a mount)."""
    hand_k, hand_c = g.hold, 2 * 0.7 * sqrt(g.hold * (g.frame + g.slide))
    xs = xf = vf = 0.0
    vs = -impulse / g.slide
    rows = []; worst = 0.0; hit = 0.0
    for i in range(int(seconds / dt)):
        rel = xs - xf
        f = -g.spring * rel - g.damper * (vs - vf)
        if rel < -g.stroke:                       # rubber buffer at the end
            b = -2.2e5 * (rel + g.stroke) - 160 * (vs - vf)
            f += b; hit = max(hit, b)
        if rel > 0:                               # battery stop, going home
            f += -2.2e5 * rel - 160 * (vs - vf)
        vs += f / g.slide * dt
        vf += (-f - hand_k * xf - hand_c * vf) / g.frame * dt
        xs += vs * dt; xf += vf * dt
        worst = min(worst, xs - xf)
        if i % 50 == 0:
            rows.append((i * dt, xs - xf, xf))
    home = next((r[0] for i, r in enumerate(rows) if all(abs(q[1]) < 5e-4 for q in rows[i:])), None)
    return {'travel': -worst, 'buffer': hit, 'home': home, 'kick': -min(r[2] for r in rows)}, rows


def tine(length, thick, E=2.05e11, rho=7850.0):
    """First bending note of a flat steel tine clamped at one end, in Hz."""
    return 1.8751 ** 2 / (2 * pi) * sqrt(E * thick ** 2 / (12 * rho)) / length ** 2


def piston(bore, stroke, pressure, mass, assist=0.0, cut=0.35, tuned=True):
    """Steam ram with cut-off. Returns work, blow speed and water used.
    Tuned steam holds its temperature after cut-off, plain steam cools."""
    A = pi * bore ** 2 / 4
    a, b = stroke * cut, stroke
    work = (pressure - PA) * A * a
    n, x, dx = 1.0 if tuned else G, a, (b - a) / 2000
    for i in range(2000):
        p = pressure * (a / (x + dx / 2)) ** n
        work += (p - PA) * A * dx; x += dx
    water = pressure * A * a / (R * (350 + TC))
    return {'work': work, 'speed': sqrt(assist ** 2 + 2 * work / mass),
            'energy': 0.5 * mass * assist ** 2 + work, 'water': water,
            'force': (pressure - PA) * A}


def bow(work, limb, shot, grip=0.92):
    """Steam draws the limbs, the limbs throw the quill. A third of each limb's
    mass rides with the string."""
    return {'speed': sqrt(2 * work * grip / (shot + limb / 3)),
            'energy': work * grip * shot / (shot + limb / 3)}


def curtain(length, slot, pressure, heat=350.0, duty=1.0):
    """Steam sheet from a long slot. Mass flow and the boiler it needs."""
    md = flow(pressure, heat + TC, PA, length * slot, 0.7) * duty
    return {'flow': md, 'power': md * (CP * (heat + TC) + 1.75e6)}


def plain(g):
    """The same gun with its reed damped."""
    return replace(g, reed=0.0)

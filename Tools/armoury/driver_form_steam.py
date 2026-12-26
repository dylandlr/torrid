"""Steam numbers for the Driver's revolver form (driver_form.py --form side). Standard library only; the shot is driver_steam's.

Only the chamber in line with the barrel is heated. When the ball has left, the steam still in the barrel blows through a drilled way
in the frame into the small cylinder on the left. One push of its piston turns the wheel by its power stroke, the wheel moves the
seven-shot cylinder on by one chamber, and the wheel's own swing carries the piston home. A weak shot stalls partway and the trigger does the rest.

    python Tools/armoury/driver_form_steam.py          one engine, then the armored gun's two
"""
from math import pi, exp, radians, degrees, sin, cos, sqrt
import driver_steam as D

D.TRAVEL = .127 - .006                                  # m: 5 inch barrel, less the ball's own length at the start
BORE, CRANK, ROD, REST = .0090, .005, .037, 20.0        # m, m, m, degrees past the front dead centre
POWER = 180 - REST                                      # degrees of wheel turn that the piston pushes
STEP = 360 / 7
COPPER, NICKEL = 8900.0, 8900.0
L, RO, RC, RB = .035, .0219, .015, .0059                # m: the cylinder's length and radius, its chambers' circle and radius
DRUM = COPPER * pi * L * (RO ** 4 / 2 - 7 * (RB ** 4 / 2 + RB ** 2 * RC ** 2)) + 7 * D.SHOT * RC ** 2
TYRE = NICKEL * pi * .0040 * (.0124 ** 4 - .0108 ** 4) / 2; SPOKES = 7 * COPPER * pi * .00145 ** 2 * .0080 * .0074 ** 2; SMALL = TYRE + SPOKES + .012 * .005 ** 2 / 2 + .010 * CRANK ** 2      # last: rod and piston
CLICK, SEALS = .050, .004                               # Nm: click spring and seals at the cylinder; rings and pins at the wheel. The click was .030 with the 33 mm wheel; the 25 mm one is lighter and would turn the cylinder from .35 s already
MOUTH = .0022                                           # s: how fast the barrel empties past the vent


def shares(a):
    """How far the cylinder has moved, 0 to 1, and how fast against the wheel, at wheel angle a in degrees. It starts and stops gently."""
    x = min(1.0, a / POWER); return x - sin(2 * pi * x) / (2 * pi), (STEP / POWER) * (1 - cos(2 * pi * x)) if x < 1 else 0.0


def cycle(exit_pressure, dt=5e-6, path=None, second=None):
    """Seconds until the next chamber is in line, seconds until the piston is home (None when it stalls), degrees the cylinder reached, fastest wheel in turns a second.
    second: degrees by which a second engine on the same shaft runs ahead. Both take their steam from the one vent; the barrel is taken to empty no faster for it, which is kind to the second piston."""
    SMALL = globals()['SMALL'] * (1 if second is None else 2)
    a = w = t = top = 0.0; done = None; face = pi * BORE ** 2 / 4; old = SMALL
    while a < 360 and t < .6:
        th = radians(REST + a); arm = CRANK * (sin(th) + CRANK / ROD * sin(th) * cos(th)) if a < POWER else 0.0
        if second is not None:
            q = (REST + a + second) % 360; arm = max(0.0, arm) + (CRANK * (sin(radians(q)) + CRANK / ROD * sin(radians(q)) * cos(radians(q))) if 0 < q < 180 else 0.0)
        p = max(0.0, exit_pressure - D.PA) * exp(-t / MOUTH); _, k = shares(a); I = SMALL + DRUM * k * k; w *= sqrt(old / I); old = I       # energy, not speed, carries over as the gearing changes
        push = p * face * max(0.0, arm); drag = SEALS + CLICK * k
        w = max(0.0, w + (push - drag) / I * dt); a += degrees(w * dt); t += dt; top = max(top, w)
        if path is not None: path.append((t, a))
        if done is None and a >= POWER: done = t
        if w == 0 and t > .02: return done, None, STEP * shares(a)[0], top / 2 / pi
    return done, t, STEP, top / 2 / pi


if __name__ == '__main__':
    print(f'cylinder {DRUM * 1e7:.0f} g cm2, wheel {SMALL * 1e7:.1f} g cm2'); print('wait s   bar   m/s     J  next chamber ms  piston home ms  cylinder deg  wheel turns/s')
    for name, BORE, second in (('one engine, 9 mm bore', .0090, None), ('two engines, 9 mm bores: too strong, a hasty shot no longer stalls', .0090, 90.0), ('two engines, 6.5 mm bores, as drawn', .0065, 90.0)):
        print(name)
        for s in (.15, .25, .3, .35, .4, .45, .5, .6):
            o = D.shot(s); n, h, g, top = cycle(o['exit'], second=second); f = lambda v: f'{v * 1e3:8.0f}' if v else '       -'
            print(f"{s:5.2f} {o['bar']:6.0f} {o['speed']:5.0f} {.5 * D.SHOT * o['speed'] ** 2:5.0f} {f(n)}         {f(h)}        {g:6.0f}       {top:6.0f}")

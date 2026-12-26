"""What the Driver's mechanism does, in numbers. Standard library only. The shot itself is steam.fire().

One spoke at a time stands in front of the barrel, and only that spoke's port in the hub is open to the reed. Its water heats while it
waits there. The trigger lets the rivet go. A vent near the root of the barrel then feeds a small piston in the tang, and the piston's
rod turns the wheel by one spoke. So the time between two shots sets the power, and a shot that is too weak cannot turn the wheel.

    python Tools/armoury/driver_steam.py            prints the table the documents quote
"""
from math import pi, exp, radians, sin, cos, degrees
from steam import Gun, fire, PA, TC, G, R

SHOTS, STEP = 7, 360 / 7                                # degrees from spoke to spoke
CRANK, START = 11.0, 90 - STEP / 2                      # mm and degrees: the rocker swings evenly either side of upright
BORE, SHOT, TRAVEL = .0114, .0125, .088                 # m, kg, m of barrel after the wheel
CELL, WATER = 1.5e-6, .45e-3                            # m3 behind the rivet, kg of water in one charge
WAIT = 120.0                                            # C: a loaded spoke that waits beside the warm hub, port shut. 2 bar, far too little to move a rivet
HOT, WARM = 350.0, .60                                  # C at full charge, and the seconds the reed needs to get there
PISTON, LEAK = .0095, 2.2                               # m bore of the drive cylinder; ms, how fast the barrel empties past the vent
WHEEL = 7 * (.014 * .021 ** 2 + .0125 * .029 ** 2) + .040 * .030 ** 2 + .03 * .006 ** 2     # kg m2: spokes, rivets, rims, hub
DETENT = .030                                           # Nm that the click spring and the seals ask for through the step
HELD = 1.25 * .105 ** 2 + .0006                         # kg m2: gun and hand about the wrist


def boiling(c):
    """Pressure of water boiling at c degrees, Pa (Wagner's equation)."""
    t = c + TC; q = 1 - t / 647.1
    return 22.064e6 * exp(647.1 / t * (-7.8595 * q + 1.8441 * q ** 1.5 - 11.7866 * q ** 3 + 22.6807 * q ** 3.5 - 15.9619 * q ** 4 + 1.8012 * q ** 7.5))


def charge(seconds):
    """Heat and pressure in the front spoke after it has stood there this long."""
    c = WAIT + (HOT - WAIT) * min(1.0, seconds / WARM); return c, max(PA, boiling(c))


def shot(seconds):
    c, p = charge(seconds)
    flash = max(0.0, (4.45e3 * c - 419e3) / 2257e3)      # the part of the water that boils by itself when the pressure comes off
    room = max(CELL, WATER * flash * R * (c + TC) / p)   # that much steam, as the gas volume steam.fire() understands
    g = Gun('Driver', bore=BORE, barrel=TRAVEL, shot=SHOT, pressure=p, heat=c, boiler=room, chamber=.35e-6, port=.0085, ampoule=160.0 * min(1, seconds / WARM), slide=.10, frame=1.15)
    o = fire(g) if p > 3 * PA else {'speed': 0.0, 'exit': PA, 'impulse': 0.0}
    return dict(o, wait=seconds, heat=c, bar=p / 1e5)


def turn(exit_pressure, dt=1e-5):
    """The piston, the rocker and the wheel. Returns seconds for one step, or None when the wheel stalls short of it."""
    a, w, t, face = 0.0, 0.0, 0.0, pi * PISTON ** 2 / 4
    while a < radians(STEP) and t < .25:
        p = max(0.0, exit_pressure - PA) * exp(-t * 1e3 / LEAK); arm = CRANK / 1e3 * sin(radians(START) + a)
        q = p * face * arm - DETENT * (1 if w > 0 or p * face * arm > DETENT else 0)
        w = max(0.0, w + q / WHEEL * dt); a += w * dt; t += dt
        if w == 0 and t > .03: return None, degrees(a)
    return (t, STEP) if a >= radians(STEP) else (None, degrees(a))


def table(waits=(.15, .25, .3, .35, .4, .5, .6)):
    rows = []
    for s in waits: o = shot(s); t, a = turn(o['exit']); rows.append(dict(wait=s, bar=o['bar'], speed=o['speed'], joule=.5 * SHOT * o['speed'] ** 2, kick=o['impulse'], step=t, reached=a))
    return rows


if __name__ == '__main__':
    print('wait s   bar   m/s     J   Ns   step ms  turned deg')
    for r in table(): print(f"{r['wait']:5.2f} {r['bar']:6.0f} {r['speed']:5.0f} {r['joule']:5.0f} {r['kick']:5.2f} {r['step'] * 1e3 if r['step'] else float('nan'):8.0f} {r['reached']:8.0f}")
    print(f'wheel {WHEEL * 1e7:.0f} g cm2, muzzle pulled down {STEP * WHEEL / (HELD + WHEEL):.2f} deg by the step; piston travel {2 * CRANK * sin(radians(STEP / 2)):.2f} mm')

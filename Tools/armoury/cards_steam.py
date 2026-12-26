"""The numbers behind Docs/Armoury/Cards.md. Standard library only.
    python Tools/armoury/cards_steam.py
"""
from math import pi, sqrt
from steam import Gun, fire, piston, PA, TC, R
from driver_steam import boiling

A = lambda d: pi * d * d / 4


def ram(sleeve=.040, shot=.020, ram_=.030, cold=25.0):
    """A piston that stays in. Its steam condenses on the sleeve and the outside air pushes it home, until the sleeve is too hot for that."""
    o = piston(.014, .060, 60e5, shot + ram_, cut=.35, tuned=False); o['energy'] = o['work'] * shot / (shot + ram_)      # the ram keeps its share and gives it to the buffer
    face = A(.014); heat = o['water'] * 2.55e6 - o['work']; rows = []; c = cold
    for n in range(1, 11):
        c = min(100.0, c + heat / (sleeve * 460)); pull = max(0.0, PA - boiling(c)) * face - 2.0          # 2 N of seal friction
        rows.append((n, c, pull, sqrt(2 * .060 * ram_ / pull) if pull > .3 else None))
    return o, heat, rows


def tip(grams, barrel=.20, bore=.0114, shot=.0125, watts=800.0):
    """Water run in by raising the muzzle: grams decide the strength and the wait."""
    w = grams * 1e-3; c = 350.0; p = boiling(c); flash = (4.45e3 * c - 419e3) / 2257e3; room = max(w / 300, w * flash * R * (c + TC) / p)
    o = fire(Gun('Tip', bore=bore, barrel=barrel, shot=shot, pressure=p, heat=c, boiler=room, chamber=.35e-6, port=.0085, ampoule=160.0 * w / .45e-3, slide=.1, frame=1.6))
    ideal = w * 330e3; o['energy'] = min(o['energy'], .45 * ideal); o['speed'] = sqrt(2 * o['energy'] / shot); o['impulse'] = shot * o['speed'] * 1.1      # 330 J a gram is the most that water at 350 C can give down to 1 bar; 45% of it is generous
    return dict(wait=w * 4.3e3 * (c - 100) / watts, run_in=w / (.6 * A(.0012) * sqrt(2 * 9.81 * .12) * 1000), speed=o['speed'], joule=o['energy'], kick=o['impulse'])


def stack():
    runs = [.23 - .022 * (3 - k) for k in range(4)]; g = lambda n: fire(Gun('Stack', bore=.013, barrel=runs[n - 1], shot=.014 * n, boiler=40e-6, port=.008, chamber=1.5e-6, ampoule=600)); return [(n, g(n)) for n in (1, 2, 3, 4)]


def inhale():
    """The most the air can give: bore 30 mm, run 450 mm, 18 g."""
    return [(c, .85 * (PA - boiling(c)) * A(.030) * .45) for c in (25, 40, 60, 80, 95)]


def counterpoise():
    o = fire(Gun('Counterpoise', bore=.022, barrel=.45, shot=.060, boiler=140e-6, port=.014, chamber=5e-6, ampoule=3000)); return o, o['impulse'] / 40 * 1e3


if __name__ == '__main__':
    o, h, rows = ram(); print(f"RAM {o['energy']:.0f} J, 20 g at {o['speed']:.0f} m/s, {o['water'] * 1e3:.3f} g of water, {h:.0f} J left in the sleeve")
    for n, c, f, t in rows: print(f"  shot {n}: sleeve {c:.0f} C, air pushes it home with {f:.0f} N", f'in {t * 1e3:.0f} ms' if t else ': it stays out')
    print('TIP');
    for g in (.2, .45, .9, 1.35): q = tip(g); print(f"  {g:.2f} g: runs in {q['run_in']:.2f} s, heats {q['wait']:.2f} s, {q['speed']:.0f} m/s, {q['joule']:.0f} J, {q['kick']:.2f} Ns, {q['joule'] / (q['wait'] + q['run_in'] + .35):.0f} J a second")
    print('STACK');
    for n, q in stack(): print(f"  {n} at once: {q['speed']:.0f} m/s, {q['energy']:.0f} J in all, {q['impulse']:.2f} Ns")
    print('INHALE', ', '.join(f'{c} C: {j:.0f} J' for c, j in inhale())); q, w = counterpoise(); print(f"COUNTERPOISE {q['energy']:.0f} J, {q['impulse']:.1f} Ns, {w:.0f} g of water at 40 m/s cancels it")

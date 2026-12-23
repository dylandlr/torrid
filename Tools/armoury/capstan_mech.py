"""How the Capstan works, in numbers. Standard library only, SI units. `python Tools/armoury/capstan_mech.py` prints them.

One shot, in order. The bottom barrel fires, because the lower the bore sits, the less the gun climbs. Steam left in that
barrel is bled into two small rams. The top one throws the sight bar back and primes the converter. The lower one drives a
pawl that turns five barrels a fifth of a turn, and an escapement stops them. The same steam kicks a brass wheel round
under the frame, against the climb. The feed gear drops one capsule out of the hopper into the green tube, and the heat in
it refills the boiler. The Torrid part is the capsule: green medium holds the expanding steam at charge temperature, as the
brine and the reed do in the Black Lacquer (steam.py).
"""
from math import pi, sqrt, exp
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import steam as S

STEEL, BRASS = 7850.0, 8500.0
BARRELS, SHOTS = 5, 20
RING, BORE, TUBE = .0174, .0105, .0080                         # barrel circle, bore, tube outer radius, m
TRAVEL = .105
GUN = S.Gun('Capstan', bore=BORE, barrel=TRAVEL, shot=.0026, boiler=48e-6, chamber=1.6e-6, port=.0062, dwell=.0022, reed=70e3, ampoule=900.0, refill=6.0e3, slide=.09, frame=2.15, hold=1500.0)
LEVER = .046                                                   # m from the firing bore up over the web of the hand
WHEEL = (.0295, .0215, .0165)                                  # rim outer and inner radius, width
BLEED = 7.0e5                                                  # Pa in the rams
RAM = dict(bore=.0085, arm=.0300)                              # index ram, and the radius its pawl works at
GAP, SPIN = .17, .132                                          # s between shots, and for the wheel's turn
HIT, INDEX = .034, .045                                        # s from the trigger to the shot, and to the pawl's first push


def rotor():
    """Mass and spin inertia of everything that turns with the barrels."""
    r, i, L = TUBE, BORE / 2, TRAVEL; tube = STEEL * pi * (r * r - i * i) * L; J = BARRELS * tube * (RING ** 2 + (r * r + i * i) / 2); m = BARRELS * tube
    for ro, ri, w, fill in ((.0305, .0235, .0065, .9), (.0290, .0262, .0050, .9), (.0240, .0070, .0060, .55), (.0225, .0070, .0140, .45), (.0225, .0070, .0090, .45)):      # gears and the two collars
        q = STEEL * pi * (ro * ro - ri * ri) * w * fill; m += q; J += q * (ro * ro + ri * ri) / 2
    q = STEEL * pi * .0055 ** 2 * .150; return m + q, J + q * .0055 ** 2 / 2


def index():
    """The pawl pushes for the first half of the fifth of a turn, the escapement takes the speed out over the second."""
    m, J = rotor(); torque = (BLEED - S.PA) * pi * RAM['bore'] ** 2 / 4 * RAM['arm']; turn = 2 * pi / BARRELS; a = torque / J; half = sqrt(turn / a); return dict(mass=m, inertia=J, torque=torque, seconds=2 * half, top=a * half, steam=BLEED / (S.R * 600) * pi * RAM['bore'] ** 2 / 4 * RAM['arm'] * turn / 2)


def wheel(impulse):
    """One full turn in SPIN, fastest at the shot and dying away evenly. The next shot finds it standing still."""
    o, i, w = WHEEL; m = BRASS * pi * (o * o - i * i) * w; J = m * (o * o + i * i) / 2; top = 2 * 2 * pi / SPIN; climb = impulse * LEVER
    return dict(mass=m, inertia=J, top=top, climb=climb, share=J * top / climb)


def kick(impulse, seconds=.3, dt=2e-5):
    """The whole gun against the hand, m."""
    m = GUN.frame + rotor()[0]; k = GUN.hold; c = 2 * .7 * sqrt(k * m); x = 0.0; v = -impulse / m; rows = []
    for i in range(int(seconds / dt)):
        v += (-k * x - c * v) / m * dt; x += v * dt
        if i % 50 == 0: rows.append((i * dt, x))
    return rows


def numbers():
    s = S.fire(GUN); i = index(); w = wheel(s['impulse']); k = kick(s['impulse']); r = S.string(GUN, SHOTS, GAP)
    return dict(speed=s['speed'], energy=s['energy'], peak_bar=s['peak'] / 1e5, exit_bar=s['exit'] / 1e5, balance=s['balance'], ready=s['ready'], capsule_left=s['ampoule_left'], impulse=s['impulse'], kick_mm=-min(q[1] for q in k) * 1000,
                rotor_kg=i['mass'], rotor_J=i['inertia'], index_ms=i['seconds'] * 1000, index_top=i['top'], index_steam_mg=i['steam'] * 1e6, wheel_kg=w['mass'], wheel_top=w['top'], climb_share=w['share'], last_speed=r[-1]['speed'], per_second=1 / GAP)


if __name__ == '__main__':
    for k, v in numbers().items(): print(f'{k:16} {v:.4g}')

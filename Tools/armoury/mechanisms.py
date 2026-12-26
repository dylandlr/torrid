"""How guns work, as data, so a new idea can be measured against the ones that exist. Standard library only.
The study behind it, with its sources, is Docs/Armoury/Mechanisms.md.

    python Tools/armoury/mechanisms.py near "source=water_charge,store=turret,mover=exhaust,trigger=stage,seal=screw,recoil=none,after=works,unit=charge"
    python Tools/armoury/mechanisms.py draw 12 [seed]      odd but workable combinations nobody in the list has used
    python Tools/armoury/mechanisms.py ours                Torrid's guns and the open cards, with their nearest relatives
"""
import random, sys

AXES = {
    'source': ('powder', 'boiler', 'water_charge', 'reservoir', 'spring', 'rocket', 'spin', 'vacuum', 'staged', 'captive', 'high_low', 'motor'),
    'store': ('single', 'barrels', 'cylinder', 'turret', 'slide', 'chain', 'stack', 'tube', 'screw', 'box', 'hopper', 'belt'),
    'mover': ('hand', 'finger', 'recoil', 'gas', 'blowback', 'forward', 'clockwork', 'motor', 'gravity', 'exhaust', 'pressure', 'nothing'),
    'trigger': ('release', 'double', 'stage', 'squeeze', 'crank', 'hold', 'meter'),
    'seal': ('none', 'case', 'gap', 'cam', 'screw', 'taper', 'wad', 'valve', 'film'),
    'recoil': ('none', 'slide', 'barrel', 'counter', 'soft'),
    'after': ('lost', 'works', 'kept', 'case_out', 'returned'),
    'unit': ('loose', 'case', 'caseless', 'charge', 'shot_only', 'chamber'),
}
ORDER = tuple(AXES)
WEIGHT = dict(source=3, store=2, mover=3, trigger=2, seal=1, recoil=1, after=2, unit=1)      # what the player feels most counts most
g = lambda s: dict(zip(ORDER, s.split()))

REAL = {
    'Flintlock musket': g('powder single hand release wad none lost loose'), 'Ferguson rifle, 1776': g('powder single hand release screw none lost loose'),
    'Martini-Henry': g('powder single hand release case none case_out case'), 'Break-open double gun': g('powder barrels hand release case none case_out case'),
    'Pepperbox': g('powder barrels finger double wad none lost loose'), 'Nock volley gun': g('powder barrels hand release wad none lost loose'),
    'Colt single-action revolver': g('powder cylinder hand release gap none case_out case'), 'Double-action revolver': g('powder cylinder finger double gap none case_out case'),
    'Nagant M1895': g('powder cylinder finger double cam none case_out case'), 'Webley-Fosbery': g('powder cylinder recoil release gap slide case_out case'),
    'Orbea gas revolver, 1863': g('powder cylinder gas release gap none case_out case'), 'Clockwork revolver, 1854': g('powder cylinder clockwork release gap none lost loose'),
    'Puckle gun, 1718': g('powder cylinder hand release taper none lost chamber'), 'Porter turret rifle': g('powder turret hand release gap none lost loose'),
    'Protector palm pistol': g('powder turret finger squeeze gap none case_out case'), 'Harmonica gun': g('powder slide hand release gap none lost chamber'),
    'Treeby chain rifle': g('powder chain hand release screw none lost chamber'), 'Guycot chain pistol': g('powder chain finger double gap none lost caseless'),
    'Superposed-load gun': g('powder stack hand release wad none lost loose'), 'Metal Storm': g('powder stack nothing hold wad none lost caseless'),
    'Kalthoff repeater': g('powder hopper hand release cam none lost loose'), 'Lorenzoni or Cookson': g('powder hopper hand release taper none lost loose'),
    'Volcanic': g('powder tube hand release cam none lost caseless'), 'Henry or Winchester': g('powder tube hand release case none case_out case'), 'Evans rifle': g('powder screw hand release case none case_out case'),
    'Bolt-action rifle': g('powder box hand release case none case_out case'), 'M1911': g('powder box recoil release case slide case_out case'), 'Auto-5 long recoil': g('powder tube recoil release case barrel case_out case'),
    'MP5 or G3': g('powder box blowback release case none case_out case'), 'AK': g('powder box gas hold case none case_out case'), 'Schwarzlose 1908': g('powder box forward release case barrel case_out case'),
    'Dardick 1500': g('powder box finger double cam none case_out case'), 'G11': g('powder box gas release cam soft lost caseless'), 'Maxim': g('powder belt recoil hold case barrel case_out case'),
    'Gast gun': g('powder box recoil hold case barrel case_out case'), 'Gatling': g('powder hopper hand crank case none case_out case'), 'Chain gun': g('powder belt motor hold case none case_out case'),
    'Davis recoilless': g('powder single hand release case counter lost case'), '40 mm grenade launcher': g('high_low single hand release case none case_out case'), 'OTs-38 silent revolver': g('captive cylinder finger double gap none kept case'),
    'Girardoni air rifle': g('reservoir tube hand release valve none lost shot_only'), 'Spring-piston air rifle': g('spring single hand release valve none lost shot_only'), 'Gyrojet': g('rocket box gas release none none lost caseless'),
    'Lyman-Haskell or V-3': g('staged single hand release wad none lost loose'), 'Winans centrifugal gun': g('spin hopper motor hold none none lost shot_only'), 'Perkins steam gun': g('water_charge hopper gravity hold valve none lost shot_only'),
    'Holman Projector': g('boiler single gravity release valve none lost shot_only'), 'Vacuum cannon (laboratory)': g('vacuum single hand release film none kept shot_only'),
}
OURS = {
    'Black Lacquer and Starling': g('boiler box hand release valve barrel lost shot_only'), 'Driver': g('water_charge turret exhaust stage gap none works charge'),
    'Card: the Stack': g('boiler stack pressure meter wad none lost loose'), 'Card: the Inhale': g('vacuum single hand meter film none returned shot_only'),
    'Card: the Ram': g('captive tube hand stage valve none kept shot_only'), 'Card: the Counterpoise': g('boiler single hand meter valve counter works shot_only'),
}


def apart(a, b): return sum(WEIGHT[k] for k in ORDER if a.get(k) != b.get(k)) / sum(WEIGHT.values())
def near(card, n=3, skip=''): return sorted((round(apart(card, o), 2), k) for k, o in {**REAL, **OURS}.items() if k != skip)[:n]


def workable(c):
    """Combinations that can't be built, or that say the same thing twice."""
    no = [c['source'] in ('powder', 'rocket', 'motor'), c['mover'] == 'nothing' and c['store'] not in ('stack', 'single'), c['mover'] == 'pressure' and c['store'] != 'stack', c['store'] == 'stack' and c['seal'] != 'wad', c['seal'] == 'wad' and c['store'] not in ('stack', 'single', 'barrels'),
          c['seal'] == 'film' and c['source'] != 'vacuum', c['source'] == 'vacuum' and c['seal'] != 'film', c['source'] == 'captive' and c['after'] != 'kept', c['source'] == 'spin' and (c['seal'] != 'none' or c['recoil'] != 'none'), c['seal'] == 'none' and c['source'] != 'spin',
          c['seal'] in ('gap', 'cam', 'screw', 'taper') and c['store'] not in ('cylinder', 'turret', 'slide', 'chain'), c['after'] == 'works' and c['mover'] != 'exhaust', c['mover'] == 'exhaust' and c['after'] != 'works', c['after'] == 'case_out' or c['seal'] == 'case' or c['unit'] in ('case', 'caseless'),
          c['unit'] == 'charge' and c['source'] != 'water_charge', c['source'] == 'water_charge' and c['unit'] not in ('charge', 'chamber'), c['trigger'] == 'crank' and c['mover'] != 'hand', c['mover'] in ('gas', 'blowback', 'motor'), c['store'] == 'single' and c['mover'] != 'hand', c['trigger'] == 'double' and c['mover'] != 'finger']
    return not any(no)


def draw(n, seed=1, floor=.55):
    """Random cards that stay at least `floor` away from every gun listed and from one another."""
    r = random.Random(seed); out = []
    for _ in range(400000):
        c = {k: r.choice(v) for k, v in AXES.items()}
        if workable(c) and near(c, 1)[0][0] >= floor and all(apart(c, o) >= .5 for o in out): out.append(c)
        if len(out) == n: break
    return out


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'ours'
    for q in list(REAL.values()) + list(OURS.values()): assert all(q[k] in AXES[k] for k in ORDER) and len(q) == len(ORDER), q
    if what == 'near': c = dict(x.split('=') for x in sys.argv[2].split(',')); assert all(c.get(k) in AXES[k] for k in ORDER), 'fill every axis: ' + ', '.join(ORDER); print(near(c, 5))
    elif what == 'draw':
        for c in draw(int(sys.argv[2]) if len(sys.argv) > 2 else 12, int(sys.argv[3]) if len(sys.argv) > 3 else 1): print(near(c, 1)[0], ' '.join(f'{k}={c[k]}' for k in ORDER))
    else:
        print(len(REAL), 'real guns')
        for k, c in OURS.items(): print(f'{k:28}', near(c, 3, k))

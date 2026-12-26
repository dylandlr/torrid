"""Run the ice porter's haul over the drawn street (ThawCart.h, HaulBody.h, HaulGround.h) without Unreal, and check it.

python Tools/test_haul.py [--report] [--clips CLIPS]      needs numpy and g++ or clang++; about half a minute

She walks a made-up walk with her own footfalls, unless --clips names her real clips (Tools/thaw_cart/haul.cpp says how).
"""
import csv, io, json, re, shutil, subprocess, sys, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]; T = R / 'Tools/thaw_cart'; CLIPS = []
STOPS = (None, -16.3, -15.6, -15.05, -14.5, -13, -9.7, -9.4, -9.1, -8.8, -8, -5); RATES = (30, 60, 120)


def street():
    return np.load(T / 'haul_street.npz')['tri'].astype('<f8')


def build(folder, name='haul', still=False):
    """still: the same cart with its spring, dogs and pawl taken out"""
    here = Path(folder); exe = here / (name + ('0' if still else '') + '.exe'); tri = here / 'street.bin'; code = R / 'Source/Torrid'
    if not tri.exists():
        street().tofile(tri)
    if still:
        code = here / 'still'; code.mkdir(exist_ok=True)
        for f in 'ThawCart.h', 'HaulBody.h', 'HaulGround.h':
            t = (R / 'Source/Torrid' / f).read_text(encoding='utf-8')
            for a, b in (('HelpMost=500.', 'HelpMost=0.'), ('Dog=700.', 'Dog=0.'), ('NudgeMost=70.', 'NudgeMost=0.'), ('-Speed*4000.', '-Speed*0.')):
                assert f != 'ThawCart.h' or t.count(a) == 1, a
                t = t.replace(a, b)
            (code / f).write_text(t, encoding='utf-8')
    subprocess.run([shutil.which('g++') or 'clang++', '-std=c++20', '-O2', '-Wall', '-Wextra', '-Wshadow', '-Werror', '-Wno-misleading-indentation', '-I', str(code), str(T / (name + '.cpp')), '-o', str(exe)], check=True)
    return exe, tri


def climb(exe, kind, rise, skew=12.7, count=1, wound=1.):
    return json.loads(subprocess.run([str(exe), kind, *map(str, (rise, skew, count, wound))], capture_output=True, text=True, check=True).stdout)


def run(exe, tri, fps, stop):
    p = subprocess.run([str(exe), str(tri), str(fps), '0' if stop is None else '2', str(stop or 0)] + CLIPS, capture_output=True, text=True, check=True)
    rows = list(csv.reader(io.StringIO(p.stdout))); a = dict(zip(rows[0], np.array(rows[1:], float).T)); a.update(json.loads(p.stderr), fps=fps, stop=stop); return a


class Haul(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(4) as pool:
            exe, tri = build(d); cls.all = list(pool.map(lambda q: run(exe, tri, *q), [(f, s) for s in STOPS for f in RATES]))

    def each(self):
        return self.all

    def test_the_street_is_there(self):
        self.assertGreater(self.all[0]['seen'], .98)

    def test_her_hands_stay_on_the_bar(self):
        for a in self.each():
            for k in 'barL', 'barR':
                self.assertLess(np.ptp(a[k]), 1., 'the hand moves along or off the bar, cm')

    def test_no_boot_goes_into_the_street(self):
        for a in self.each():
            for k in 'LR':
                self.assertGreater((a['foot' + k] - a['ground' + k]).min(), 9.5, 'ankle over the ground, cm; 10.2 when she stands')

    def test_a_foot_that_stands_stays(self):
        for a in self.each():
            for k, strike in ('L', .984), ('R', .469):
                t = (a['phase'] - strike) % 1; on = (t > .13) & (t < .34) & (a['speed'] > .5); on = on[1:] & on[:-1]
                self.assertLess((np.abs(np.diff(a['way' + k])) * a['fps'])[on].max(), 45. if CLIPS else 12., 'a planted boot slides, cm/s; in her real clips the ankle rolls on over it')

    def test_a_stop_brings_both_to_rest(self):
        for a in self.each():
            if a['stop'] is not None:
                self.assertLess(a['speed'].min(), .03)

    def test_her_hips_ride_the_kerbs_without_a_jerk(self):
        for a in self.each():
            self.assertLess(np.abs(np.diff(a['pelvis'], 2)).max() * .01 * a['fps'] ** 2, 30., 'm/s2')

    def test_she_and_the_cart_keep_to_the_schedule(self):
        for a in self.each():
            self.assertLess(-a['cart'].min(), .19 if a['stop'] is None else .27)
            self.assertLess(a['cart'].max(), .17, 'it runs on towards whoever she stopped for')
            self.assertLess(abs(a['cart'][-1]), .02)

    def test_the_cart_tilts_at_a_kerb_and_settles(self):
        for a in self.each():
            self.assertGreater(np.abs(a['tilt']).max(), .02); self.assertLess(np.abs(a['tilt']).max(), .25)
            self.assertLess(abs(a['parked']), .02); self.assertLess(abs(a['bed']), .03)

    def test_the_pull_is_one_a_person_can_do(self):
        for a in self.each():
            self.assertLess(a['hard'], 500.); self.assertLess(a['work'], 400.)

    def test_the_mirrored_import_does_the_same(self):
        for a in self.each():
            self.assertLess(a['mirror'].max(), .01)

    def test_the_spring_lifts_and_lowers_the_cart_at_the_kerbs(self):
        for a in self.each():
            self.assertGreater(a['lifted'][-1], 120.); self.assertGreater(a['lowered'][-1], 60.)
            self.assertGreater(a['wound'].min(), 300., 'J left in the spring')
            self.assertGreater(a['lever'].max(), .8); self.assertLess(a['lever'].min(), -.6)
            if a['stop'] is None:
                self.assertLess(a['hard'], 230.)
            # What the dogs gave came out of the spring; the engine and the brake put in what they put in.
            spent = np.maximum(0, -np.diff(a['wound'])).sum(); self.assertLess(a['lifted'][-1] / .8, spent + 5.)
            self.assertGreater(a['barpush'].min(), -300., 'N she has to hold the bar down with')


class Names(unittest.TestCase):
    def test_no_local_hides_a_member_of_the_cart(self):
        """Every .inl is the inside of one class, and MSVC stops at a local with a member's name (C4458)"""
        code = R / 'Source/Torrid'; cart = (code / 'CartWorks.inl').read_text(encoding='utf-8'); names = set()
        for line in re.findall(r'^    (?:static |constexpr |mutable )*(?:[A-Za-z_][\w:]*(?:<.*>)?) (\w[^()\n]*;)', cart, re.M):
            names |= set(re.findall(r'(?:^|,)\s*(\w+)(?=\s*(?:[=,;]|\[))', line))
        self.assertIn('HaulStreet', names); self.assertIn('HaulTri', names)
        for f in sorted(code.glob('*.inl')):
            for n, line in enumerate(f.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
                for decl in re.findall(r'(?:^\s{8,}|[;({]\s*)(?:const )?(?:double|float|int|int32|bool|auto|V|FVector|FString)[&*]? (\w+)\s*[=;,({:)]', line):
                    self.assertNotIn(decl, names, '%s:%d' % (f.name, n))


class Climb(unittest.TestCase):
    """What it can and can't get up: Docs/ThawCart.md names these limits"""
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.TemporaryDirectory(); cls.exe, cls.still = (build(cls.d.name, 'climb', s)[0] for s in (False, True))

    @classmethod
    def tearDownClass(cls):
        cls.d.cleanup()

    def test_a_kerb_she_could_not_get_up_without_it(self):
        self.assertFalse(climb(self.still, 'step', .14)['there']); a = climb(self.exe, 'step', .14)
        self.assertTrue(a['there']); self.assertLess(a['hard'], 300.)

    def test_a_high_step_askew_but_not_straight_on(self):
        self.assertTrue(climb(self.exe, 'step', .20)['there']); self.assertTrue(climb(self.exe, 'step', .14, 0)['there'])
        self.assertFalse(climb(self.exe, 'step', .17, 0)['there'])

    def test_a_few_stairs_but_no_flight(self):
        self.assertTrue(climb(self.exe, 'step', .17, count=3)['there']); self.assertFalse(climb(self.exe, 'step', .17, count=8)['there'])

    def test_down_a_step_it_holds_back_and_winds(self):
        a, b = climb(self.exe, 'step', -.14, wound=.3), climb(self.still, 'step', -.14, wound=.3)
        self.assertGreater(a['lowered'], 60.); self.assertGreater(a['wound'], a['least']); self.assertLess(a['work'], .6 * b['work'])

    def test_a_slope_costs_her_less_while_the_spring_lasts(self):
        a, b = climb(self.exe, 'slope', .06, 0), climb(self.still, 'slope', .06, 0)
        self.assertLess(a['work'], .65 * b['work'])


def report():
    with tempfile.TemporaryDirectory() as d:
        for still in True, False:
            exe = build(d, 'climb', still)[0]; print('without the mechanism' if still else 'with it')
            for q in [('step', h, s) for s in (0, 12.7) for h in (.05, .10, .14, .17, .20, .24)] + [('step', -.14, 12.7, 1, .3)] + [('step', .17, 12.7, n) for n in (2, 3, 4, 6, 8)] + [('slope', g, 0) for g in (.03, .06, .10, -.06)]:
                print(' ', q, climb(exe, *q))
        a = run(*build(d, still=True), 60, None); print('the haul without it: work %.0f J, hardest %.0f N, slowest %.2f m/s, cart %.2f m behind' % (a['work'], a['hard'], a['speed'].min(), -a['cart'].min()))
    with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(4) as pool:
        exe, tri = build(d)
        for a in pool.map(lambda q: run(exe, tri, *q), [(f, s) for s in STOPS for f in RATES]):
            foot = min((a['foot' + k] - a['ground' + k]).min() for k in 'LR')
            print('%3d fps, stop at %6s: hands %.2f to %.2f cm from the bar\'s middle, ankle at least %.1f cm up, reach missed by %.2f cm, hips %.0f m/s2, cart %.2f m behind, tilt %.1f deg, work %.0f J, hardest %.0f N, mirror %.4f cm'
                  % (a['fps'], a['stop'], min(a['barL'].min(), a['barR'].min()), max(a['barL'].max(), a['barR'].max()), foot, a['slip'].max(), np.abs(np.diff(a['pelvis'], 2)).max() * .01 * a['fps'] ** 2, -a['cart'].min(), np.degrees(np.abs(a['tilt']).max()), a['work'], a['hard'], a['mirror'].max()))


if __name__ == '__main__':
    if '--clips' in sys.argv:
        i = sys.argv.index('--clips'); CLIPS = [str(Path(sys.argv[i + 1]).resolve()), str(T / 'mara_bones.txt')]; del sys.argv[i:i + 2]
    report() if '--report' in sys.argv else unittest.main()

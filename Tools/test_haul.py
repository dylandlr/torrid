"""Run the ice porter's haul over the drawn street (ThawCart.h, HaulBody.h, HaulGround.h) without Unreal, and check it.

python Tools/test_haul.py [--report] [--clips CLIPS]      needs numpy and g++ or clang++; about half a minute

She walks a made-up walk with her own footfalls, unless --clips names her real clips (Tools/thaw_cart/haul.cpp says how).
"""
import csv, io, json, shutil, subprocess, sys, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]; T = R / 'Tools/thaw_cart'; CLIPS = []
STOPS = (None, -16.3, -15.6, -15.05, -14.5, -13, -9.7, -9.4, -9.1, -8.8, -8, -5); RATES = (30, 60, 120)


def street():
    return np.load(T / 'haul_street.npz')['tri'].astype('<f8')


def build(folder):
    exe = Path(folder) / 'haul.exe'; tri = Path(folder) / 'street.bin'; street().tofile(tri)
    subprocess.run([shutil.which('g++') or 'clang++', '-std=c++20', '-O2', '-Wall', '-Wextra', '-Wshadow', '-Werror', '-Wno-misleading-indentation', '-I', str(R / 'Source/Torrid'), str(T / 'haul.cpp'), '-o', str(exe)], check=True)
    return exe, tri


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
            self.assertLess(-a['cart'].min(), .60)          # .36 except after a stop right before the kerb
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


def report():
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

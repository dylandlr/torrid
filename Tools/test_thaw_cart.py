"""Run the thaw cart's own code (Source/Torrid/ThawCart.h) through the porter's haul, without Unreal, and check it.

python Tools/test_thaw_cart.py [--report]      needs g++ or clang++
"""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
CODE = r'''
#include <cstdio>
#include "ThawCart.h"
int main(int c,char** v){
    double Fps=60;if(c>1)sscanf(v[1],"%lf",&Fps);const double D=1/Fps;
    FThawCart C;double Gap=1,Out=0,Swing=0,Bed=0;auto Look=[&]{for(int r=0;r<4;r+=2){auto&F=C.Ice[r],&T=C.Ice[r+1];
        if(F.Here&&T.Here)Gap=std::fmin(Gap,T.Y-F.Y-C.Long);for(auto*B:{&F,&T})if(B->Here){Out=std::fmax(Out,C.ChestFront+C.Long/2-B->Y);Out=std::fmax(Out,B->Y-(C.ChestBack-C.Long/2));}}
        for(auto&H:C.Hang)Swing=std::fmax(Swing,std::fmax(std::fabs(H.A),std::fabs(H.B)));Bed=std::fmax(Bed,std::fabs(C.Heave));};
    auto Go=[&](double S,double V,bool A=false){for(int i=0;i<int(S*Fps+.5);++i){C.Tick(D,V,A);Look();}};
    const double W0=C.Wound;Go(21.35,1.11);Go(1,0);const double Haul=C.HerWork,Hard=C.HardestPull,W1=C.Wound,Way=C.Way,Turn=C.Wheel;
    C.Ice[0].Here=false;const double Y1=C.Ice[1].Y;Go(3,.8,true);Go(1,0);const double Moved=C.Ice[1].Y-Y1,W2=C.Wound;
    Go(600,0);const double W3=C.Wound,Ph=C.Engine;Go(5,0);
    printf("{\"haul\":%.2f,\"hard\":%.2f,\"w0\":%.1f,\"w1\":%.1f,\"w2\":%.1f,\"w3\":%.1f,\"way\":%.4f,\"turn\":%.4f,\"gap\":%.6f,\"out\":%.6f,\"swing\":%.3f,\"bed\":%.4f,\"moved\":%.4f,\"watts\":%.3f,\"melted\":%.4f,\"alone\":%.3f,\"mass\":%.1f,\"stopped\":%.4f}\n",
        Haul,Hard,W0,W1,W2,W3,Way,Turn,Gap,Out,Swing,Bed,Moved,C.EnginePower(),C.Melted,C.Pull,C.Mass(),C.Engine-Ph);
}'''


def runs(*rates):
    with tempfile.TemporaryDirectory() as t:
        src, exe = Path(t) / 'a.cpp', Path(t) / 'a.exe'
        src.write_text(CODE)
        subprocess.run([shutil.which('g++') or 'clang++', '-std=c++20', '-O1', '-Wall', '-Wextra', '-Wshadow', '-Werror', '-Wno-misleading-indentation', '-I', str(R / 'Source/Torrid'), str(src), '-o', str(exe)], check=True)
        return [json.loads(subprocess.run([str(exe), str(f)], check=True, capture_output=True, text=True).stdout) for f in rates]


def old(way=23.7, v=1.11):
    """The cart it replaces: the same load, an iron tyre, no help; and the axle .35 m from under the load"""
    m, g = 64 + 4 * 20.9, 9.81
    return dict(haul=.028 * m * g * way + .5 * m * v * v, hard=m * v / .5 + .028 * m * g, bar=m * g * .35 / 1.15)


class Cart(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all = runs(24, 60, 144)
        cls.a = cls.all[1]

    def test_wheels_turn_with_the_way(self):
        self.assertAlmostEqual(self.a['turn'] * .42, self.a['way'], 3)

    def test_ice_stays_apart_and_in_the_chest(self):
        for a in self.all:
            self.assertGreater(a['gap'], -.002)
            self.assertLess(a['out'], .001)

    def test_lifting_a_block_lets_its_neighbour_slide(self):
        self.assertLess(abs(self.a['moved']), .40)

    def test_easier_than_the_old_cart(self):
        self.assertLess(self.a['haul'], .6 * old()['haul'])
        self.assertLess(self.a['hard'], .85 * old()['hard'])

    def test_drives_itself_to_its_place(self):
        self.assertEqual(self.a['alone'], 0)
        self.assertGreater(self.a['w2'], 0)

    def test_winds_again_and_stops_when_full(self):
        self.assertGreater(self.a['w3'], self.a['w2'] + 300)

    def test_calm(self):
        self.assertLess(self.a['swing'], .9)
        self.assertLess(self.a['bed'], .012)

    def test_same_at_any_frame_rate(self):
        for k in ('haul', 'w1', 'way'):
            for a in self.all:
                self.assertAlmostEqual(a[k] / self.a[k], 1, 1)


if __name__ == '__main__':
    if '--report' in sys.argv:
        print(json.dumps(dict(new=runs(60)[0], old=old()), indent=1))
    else:
        unittest.main()

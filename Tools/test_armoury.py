"""Checks on the armoury's physics and roster. Standard library only.

python -B Tools/test_armoury.py [--model DIR]    DIR holds a finished bake
"""
import math, os, sys, unittest
import re
from pathlib import Path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'Tools', 'armoury'))
from dataclasses import replace
import steam as S, roster
MODEL = None


class Sight(unittest.TestCase):
    def test_crosshair_knows_the_guns(self):
        """Main's shorter lines merge over these without a conflict, and still compile."""
        hud = Path(ROOT, 'Source/Torrid/NinthBell.cpp').read_text(encoding='utf-8'); hud = hud[hud.index('void ATideHUD::BellHUD'):]
        at = [hud.index(x) for x in ('Aim.Focus=B.Focus>=0;', 'Aim.Focus=!Hidden && !B.Cicadas[B.Focus].Rests;', 'EHeld::Capstan', 'Aim.Ammo=', 'Aim.Reload=', 'Aim.Dry=', 'VeySight::Show(')]
        self.assertEqual(at, sorted(at)); self.assertEqual(hud.count('Aim.Held='), 1)


class Sleeve(unittest.TestCase):
    def test_guns_know_every_sleeve_the_player_can_wear(self):
        """The cloth sleeve is led by its own copy, not by the hands. The guns once dropped it and drew a bare stump."""
        src = Path(ROOT, 'Source/Torrid'); gun = (src / 'SteamPistol.cpp').read_text(encoding='utf-8'); wear = (src / 'SleeveWear.inl').read_text(encoding='utf-8')
        worn = set(re.findall(r'/ThenarHands/\w+/(SK_Cuffs\w+)', wear + (src / 'HandStudy.inl').read_text(encoding='utf-8')))
        self.assertGreaterEqual(worn, {'SK_CuffsArm', 'SK_CuffsBracer', 'SK_CuffsThenar'})
        for name in worn: self.assertTrue(name.endswith('Thenar') or 'Name==TEXT("%s")' % name in gun, name)
        self.assertIn('Lead->GetAttachParent()==Worn', gun); self.assertIn('Lead->SetupAttachment(Hands);', wear)
        self.assertRegex(wear, r'MakeUniqueObjectName\([^;]*TEXT\("SleeveLeader"\)')  # one for the player and one for each gun
        self.assertEqual(gun.count('Follow(Dt);'), 2)


class Physics(unittest.TestCase):
    def test_energy_balances(self):
        for g in roster.GUNS.values():
            for q in (g, S.plain(g)): self.assertLess(abs(S.fire(q)['balance']), 1e-9, g.name)

    def test_time_step_has_converged(self):
        for g in roster.GUNS.values():
            a, b = S.fire(g)['speed'], S.fire(g, dt=2.5e-7)['speed']; self.assertLess(abs(a - b) / b, .004, g.name)

    def test_against_closed_form(self):
        """Valve shut, chamber already full, no friction: plain isentropic expansion."""
        g = replace(S.plain(roster.GUNS['Starling']), friction=0, port=1e-9, chamber=12e-6)
        A = math.pi * g.bore ** 2 / 4; p, x, v, dt = 60e5, 0.0, 0.0, 2e-7
        # The solver starts its chamber at street pressure, so check its gas law on a chamber we fill ourselves.
        u = p * g.chamber / (S.G - 1)
        while x < g.barrel:
            q = u * (S.G - 1) / (g.chamber + A * x); w = v + (q - S.PA) * A / g.shot * dt; dx = (v + w) / 2 * dt; u -= q * A * dx; x += dx; v = w
        V = g.chamber + A * g.barrel; work = p * g.chamber / (S.G - 1) * (1 - (g.chamber / V) ** (S.G - 1)) - S.PA * A * g.barrel
        self.assertAlmostEqual(v, math.sqrt(2 * work / g.shot), delta=.05)

    def test_muzzle_energy_below_available_work(self):
        for g in roster.GUNS.values():
            most = g.pressure * math.pi * g.bore ** 2 / 4 * g.barrel; self.assertLess(S.fire(g)['per_barrel'], most)

    def test_reed_only_ever_helps(self):
        for g in roster.GUNS.values():
            a, b = S.string(g, 6, .3), S.string(S.plain(g), 6, .3)
            for p, q in zip(a, b): self.assertGreaterEqual(p['speed'] + 1e-6, q['speed'])

    def test_recoil_stays_off_the_buffer(self):
        for g in roster.GUNS.values():
            r, _ = S.recoil(g, S.fire(g)['impulse']); self.assertLess(r['travel'], g.stroke, g.name); self.assertEqual(r['buffer'], 0, g.name); self.assertIsNotNone(r['home'], g.name)

    def test_guns_are_ready_at_the_game_rate(self):
        for k, gap in (('Starling', .215), ('Sunbell', .64)):   # NinthBell.cpp, Delay[]
            self.assertLess(S.fire(roster.GUNS[k])['ready'], gap)

    def test_flow_chokes(self):
        self.assertAlmostEqual(S.flow(60e5, 600, 1e5, 1e-5), S.flow(60e5, 600, 20e5, 1e-5)); self.assertEqual(S.flow(1e5, 600, 1e5, 1e-5), 0)


class Capstan(unittest.TestCase):
    """dyl's five-barrel rotary gun: capstan_mech.py."""
    def test_shot(self):
        import capstan_mech as M
        n = M.numbers(); self.assertLess(abs(n['balance']), 1e-9); self.assertLess(n['ready'], M.GAP); self.assertGreater(n['last_speed'], .995 * n['speed'])
        self.assertLess(abs(S.fire(M.GUN, dt=2.5e-7)['speed'] / n['speed'] - 1), .004)

    def test_barrels_stop_before_the_next_shot(self):
        import capstan_mech as M
        self.assertLess(M.INDEX + M.index()['seconds'], M.GAP + M.HIT); self.assertLessEqual(M.SPIN, M.GAP)
        i = M.index(); self.assertAlmostEqual(.5 * i['inertia'] * i['top'] ** 2, i['torque'] * math.pi / M.BARRELS, places=6)      # the pawl's work is the rotor's speed

    def test_wheel_takes_some_of_the_climb_and_not_too_much(self):
        import capstan_mech as M
        w = M.wheel(S.fire(M.GUN)['impulse']); self.assertTrue(.3 < w['share'] < 1, w)

    def test_capsules_never_overlap_and_the_pile_only_falls(self):
        try: import numpy as np
        except ImportError: self.skipTest('needs numpy')
        d = np.load(Path(ROOT, 'Docs/Armoury/Source/capstan_pile.npz')); order = d['order']; self.assertEqual(sorted(order), list(range(20)))
        top = [max(d['at'][k][i][2] for i in range(20) if i not in order[:k]) for k in range(20)]; self.assertLess(max(b - a for a, b in zip(top, top[1:])), 2.5); self.assertLess(max(top), 92)


class Roster(unittest.TestCase):
    def test_documents_are_current(self):
        read = lambda n: Path(roster.DOCS, n).read_text(encoding='utf-8')
        keep = {n: read(n) for n in ('Roster.md', 'Armoury.json')}
        roster.main()
        for n, was in keep.items(): self.assertEqual(was, read(n), n)

    def test_names_are_unique_and_every_item_moves(self):
        n = [i[0] for i in roster.NEW]; self.assertEqual(len(n), len(set(n))); self.assertTrue(all(len(i[5].split(',')) >= 3 for i in roster.NEW))


class Trial(unittest.TestCase):
    """The game's own trial rules, compiled without the engine."""
    def test_rules_and_balance(self):
        import shutil, trial
        if not (shutil.which('g++') or shutil.which('clang++')): self.skipTest('needs a C++ compiler')
        rows, faults, code = trial.play(); self.assertEqual((faults, code), ([], 0)); self.assertEqual(len(rows), 20)
        for r in rows:
            if r['weapon'] in (2, 3): continue                    # the blades need footwork this simple player does not have
            self.assertEqual((r['result'], r['kills']), (1, 9), r); self.assertLess(r['seconds'], 25, r)
            if r['weapon'] in (0, 4): self.assertGreaterEqual(r['reloads'], 3, r); self.assertGreaterEqual(r['low'], 0, r)


class Shot(unittest.TestCase):
    """The game's shots in the air, SteamShot.h, compiled without the engine."""
    CODE = r"""
#include <cstdio>
#include <initializer_list>
#include "SteamShot.h"
using namespace SteamShot;
int main(){for(int K:{0,4}){
 for(double D:{7.,10.3,30.,60.}){FShot S;S.Slot=K;S.Way={0,Load(K).Speed,0};while(S.At.Y<D)Fly(S,1e-4);printf("t%d_%g %.6f\nv%d_%g %.4f\nz%d_%g %.6f\n",K,D,S.Age,K,D,Size(S.Way),K,D,-S.At.Z);}
 double Far=0;for(int F:{30,60,144}){FShot A,B;A.Slot=B.Slot=K;A.Way=B.Way={0,Load(K).Speed,0};for(int I=0;I<F;++I)Fly(A,1./F);for(int I=0;I<2000;++I)Fly(B,1/2000.);Far=std::fmax(Far,Size(A.At-B.At));}printf("frames%d %.9f\n",K,Far);
 double Worst=0;for(double R:{1.,3.,7.,15.,24.})for(double H:{-1.,0.,4.}){const V T{.3,R,H};FShot S;S.Slot=K;S.At=Muzzle(K)*.01;S.Way=Aim(K,S.At,T);double Near=9;for(int I=0;I<4000;++I){Fly(S,5e-5);Near=std::fmin(Near,Size(S.At-T));}Worst=std::fmax(Worst,Near);}printf("aim%d %.6f\n",K,Worst);
 // A 10 cm target crossing at 10 m/s, met at every frame rate where a fine simulation meets it.
 for(int F:{30,60,120}){FShot S;S.Slot=K;S.Way={0,Load(K).Speed,0};double T=2,When=0;for(int I=0;I<F&&T>1;++I){const V A=S.At;Fly(S,1./F);const double X=-.4+10.*I/F;T=Meet(A,S.At,{X,7,0},{X+10./F,7,0},.05);When=(I+T)/F;}printf("meet%d_%d %.6f\n",K,F,T<=1?When:-1);}
 FStrike X;X.Slot=K;X.Serial=9;X.Normal={0,-1,0};X.Way={3,150,-1};FDrop D[32];const int N=Splash(X,D,32);double M=0,E=0,In=1;for(int I=0;I<N;++I){const double G=Load(K).Density*4*Pi/3*std::pow(D[I].Radius,3);M+=G;E+=.5*G*Dot(D[I].Way,D[I].Way);In=std::fmin(In,Dot(D[I].Way,X.Normal));}
 printf("drops%d %d\nmass%d %.9f\nshare%d %.4f\nout%d %.4f\nsplash%d %d\n",K,N,K,M,K,N?E/(.5*Load(K).Fluid*Dot(X.Way,X.Way)):0,K,In,K,Burst(X).Splash);
}
 FShot P;P.Way={0,166,0};Plan(P,[](const V& A,const V& B,V& At,V& Face){const double T=(20-A.Y)/(B.Y-A.Y);if(T<0||T>1)return false;At=A+(B-A)*T;Face={0,-1,0};return true;});FShot G=P;Fly(G,G.End);printf("plan %.6f\n",Size(G.At-P.Stop));
 printf("shell %.6f\n",(Pi/6*std::pow(1.05,3)-Capsule.Fluid*1e6/Capsule.Density)*7.8+Capsule.Fluid*1e3);
}"""

    @classmethod
    def setUpClass(cls):
        import shutil, subprocess, tempfile
        cc = shutil.which('g++') or shutil.which('clang++')
        if not cc: raise unittest.SkipTest('needs a C++ compiler')
        with tempfile.TemporaryDirectory() as t:
            Path(t, 's.cpp').write_text(cls.CODE); subprocess.run([cc, '-std=c++17', '-O1', '-Wall', '-Wno-unused', '-I', os.path.join(ROOT, 'Source/Torrid'), t + '/s.cpp', '-o', t + '/s'], check=True)
            cls.n = {a: float(b) for a, b in (l.split() for l in subprocess.run([t + '/s'], capture_output=True, text=True, check=True).stdout.splitlines())}

    def test_flight_matches_the_notes(self):
        """Docs/Armoury/Ballistics.md worked these out separately, with a constant drag coefficient of 0.5."""
        for d, t, v in ((7, .043, 160), (10.3, .064, 157), (30, .197, 140), (60, .430, 119)):
            self.assertAlmostEqual(self.n[f't0_{d:g}'] / t, 1, delta=.012); self.assertAlmostEqual(self.n[f'v0_{d:g}'] / v, 1, delta=.01)

    def test_frame_rate_does_not_change_the_flight(self):
        for k in (0, 4): self.assertLess(self.n[f'frames{k}'], 1e-4)

    def test_shots_go_where_the_eye_looks(self):
        for k in (0, 4): self.assertLess(self.n[f'aim{k}'], .01)

    def test_no_shot_passes_through_a_moving_target(self):
        for k in (0, 4):
            r = [self.n[f'meet{k}_{f}'] for f in (30, 60, 120)]; self.assertGreater(min(r), 0); self.assertLess(max(r) - min(r), 2e-4)

    def test_walls_are_met_where_they_were_planned(self): self.assertLess(self.n['plan'], .05)

    def test_capsule_weighs_what_the_solver_says(self): self.assertAlmostEqual(self.n['shell'], 2.6, delta=.02)

    def test_splash_keeps_its_fluid_and_its_energy(self):
        self.assertEqual((self.n['drops0'], self.n['drops4'], self.n['splash4']), (0, 32, 1)); self.assertAlmostEqual(self.n['mass4'], .00038, places=8)
        self.assertLess(self.n['share4'], .34); self.assertGreater(self.n['out4'], 0)


class Motion(unittest.TestCase):
    """What the hands feel, SteamMove.h, compiled without the engine."""
    CODE = r"""
#include <cstdio>
#include <initializer_list>
#include "SteamMove.h"
using namespace SteamMove;
double Deg(const M& A){const double W=std::fabs(A.R.W);return 360/Pi*std::acos(W<1?W:1);}
double Gap(const M& A,const M& B){return Size(A.T-B.T);}
int main(){for(int K:{0,4}){const FBody& B=Body(K);const auto& G=SteamGun::Kit(K);
 printf("ready%d %.4f\nlate%d %.4f\n",K,Deg(Raised(B,B.Rise)),K,Deg(Raised(B,1.)));
 // The highest point of the gun in the picture, as the tangent below the line of sight, while it is away.
 double High=-9;for(const M& C:{Raised(B,0),Lowered(B,1)}){const M At=SteamGun::Gun(G,0,{},C);for(double Y=-12;Y<=22;Y+=2)for(double Z:{-9.,6.}){const V P=At.At({0,Y,Z});if(P.Y>1)High=std::fmax(High,P.Z/P.Y);}}printf("away%d %.3f\n",K,High);
 double Jump=0,Most=0,Shift=0;M Was=Worked(B,0,G.LeanTo,G.Palm);for(double T=1/240.;T<=G.LeanTo+.02;T+=1/240.){const M Is=Worked(B,T,G.LeanTo,G.Palm);Jump=std::fmax(Jump,Deg(Is*Was.Back()));Most=std::fmax(Most,Deg(Is));Shift=std::fmax(Shift,std::fabs(Size(Is.At(G.Palm)-G.Palm)));Was=Is;}
 printf("start%d %.6f\nend%d %.6f\njump%d %.3f\nmost%d %.3f\nshift%d %.3f\n",K,Deg(Worked(B,0,G.LeanTo,G.Palm)),K,Deg(Worked(B,G.LeanTo,G.LeanTo,G.Palm)),K,Jump,K,Most,K,Shift);
 // Turn at 200 degrees a second for half a second, then stop. The same at 30 and 240 frames a second, and still again after.
 M End[2];double Lag=0,Rest=0;int I=0;for(int F:{30,240}){FCarry C;FLook L;L.Dt=1./F;L.Still=true;C.Step(B,L,G.Palm);for(int N=0;N<F/2;++N){L.Yaw+=200./F;End[I]=C.Step(B,L,G.Palm);}Lag=Deg(End[I]);for(int N=0;N<F;++N)Rest=Deg(C.Step(B,L,G.Palm));++I;}
 printf("lag%d %.3f\nframes%d %.4f\nrest%d %.4f\n",K,Lag,K,Deg(End[0]*End[1].Back()),K,Rest);
 FCarry C;FLook L;L.Dt=1/60.;double Breath=0,Walk=0;for(int N=0;N<600;++N)Breath=std::fmax(Breath,Size(C.Step(B,L,G.Palm).At(G.Palm)-G.Palm));for(int N=0;N<600;++N){L.Walked+=2.23/60;L.Steps+=2.23/60/1.36;Walk=std::fmax(Walk,Size(C.Step(B,L,G.Palm).At(G.Palm)-G.Palm));}
 L.Yaw=170;L.Walked=900;const double Cut=Deg(C.Step(B,L,G.Palm));printf("breath%d %.4f\nwalk%d %.4f\ncut%d %.3f\n",K,Breath,K,Walk,K,Cut);
 FCarry S;FLook Q;Q.Still=true;Q.Dt=1/120.;S.Step(B,Q,G.Palm);double Kick=0;for(int N=0;N<240;++N){if(N%26==0)S.Shot(B);Kick=std::fmax(Kick,Deg(S.Step(B,Q,G.Palm)));}printf("twist%d %.3f\n",K,Kick);
 // The kick as the player sees it: how far the muzzle rises, in parts of a hundred of the picture's height at 76 degrees.
 const V Tip{0,K?20.:15.,K?0:1.};auto Up=[&](const SteamGun::FKick& R){const V P=SteamGun::Gun(G,0,R).At(Tip);return P.Z/P.Y/(2*.7813*.5625)*100;};
 SteamGun::FKick One,Many;const double Aim=Up(One);double Top=0,At=0,Set=0,Burst=0;One.Shot(G);
 for(int N=1;N<=240;++N){One.Step(1/240.);const double U=Up(One)-Aim;if(U>Top){Top=U;At=N/240.;}if(std::fabs(U)>.05*Top)Set=N/240.;}
 for(int N=0;N<6;++N){Many.Shot(G);for(int J=0;J<int(G.Interval*240);++J){Many.Step(1/240.);Burst=std::fmax(Burst,Up(Many)-Aim);}}
 for(int N=0;N<480;++N)Many.Step(1/240.);
 printf("rise%d %.3f\npeak%d %.3f\nsettled%d %.3f\nburst%d %.3f\nback%d %.6f\n",K,Top,K,At,K,Set,K,Burst,K,Deg(SteamGun::Gun(G,0,Many)*SteamGun::Place(G.Hold).Back()));
 }
 printf("away_first %d\nthen_up %d\nplain %d\n",InHand(0,4,Drop(0)+Rise(4)),InHand(0,4,Rise(4)),InHand(0,2,.1));}"""
    setUpClass = Shot.__dict__['setUpClass']

    def test_drawing_and_putting_away(self):
        for k in (0, 4):
            self.assertLess(self.n[f'away{k}'], -.5, 'still in the picture while away'); self.assertLess(self.n[f'ready{k}'], 4, 'far off the aim when it may fire'); self.assertLess(self.n[f'late{k}'], .05)
        self.assertEqual((self.n['away_first'], self.n['then_up'], self.n['plain']), (0, 4, 2))

    def test_the_reload_starts_and_ends_on_the_aim(self):
        for k in (0, 4):
            self.assertLess(self.n[f'start{k}'], .01); self.assertLess(self.n[f'end{k}'], .01); self.assertLess(self.n[f'jump{k}'], .6, 'a jump between frames'); self.assertLess(self.n[f'most{k}'], 9); self.assertLess(self.n[f'shift{k}'], 1.6)

    def test_the_kick_is_seen_and_returns_to_the_aim(self):
        for k, low, high in ((0, 11, 15), (4, 3, 4)):
            self.assertGreater(self.n[f'rise{k}'], low); self.assertLess(self.n[f'rise{k}'], high); self.assertLess(self.n[f'peak{k}'], .125); self.assertGreater(self.n[f'settled{k}'], .3); self.assertLess(self.n[f'settled{k}'], .55)
            self.assertGreater(self.n[f'burst{k}'], 1.1 * self.n[f'rise{k}'], 'quick shots add up'); self.assertLess(self.n[f'burst{k}'], 17); self.assertLess(self.n[f'back{k}'], .01)

    def test_the_pistol_is_held_as_dyl_approved(self):
        held = re.search(r'BlackLacquer\{.*?\n\s*(\{\{.*?\}.*?\}),', (Path(__file__).parent.parent / 'Source/Torrid/SteamPistol.h').read_text(), re.S).group(1); self.assertEqual(held, '{{8.2,30.5,-8.6},1,2.2,5}')

    def test_both_guns_are_drawn_at_the_size_their_grips_were_fitted_to(self):
        """dyl, 26 Dec 2026: "size the guns up a little". One factor, in the game and in the tool that fits the hands, and every place that draws the gun uses it."""
        src = Path(__file__).parent.parent / 'Source/Torrid'; kit = (src / 'SteamPistol.h').read_text(); code = (src / 'SteamPistol.cpp').read_text(); fit = (Path(__file__).parent / 'armoury/grip.py').read_text()
        size = [float(re.search(name + r'\{\d+,([\d.]+),', kit).group(1)) for name in ('BlackLacquer', 'Rotary')]; self.assertEqual(size, [float(v) for v in re.search(r'SIZE = dict\(lacquer=([\d.]+), capstan=([\d.]+)\)', fit).groups()]); self.assertEqual(size, [1.1, 1.1])
        self.assertNotIn('FTransform(GunFix)', code); self.assertEqual(code.count('Sized(GunFix)'), 3); self.assertIn('Kind.Muzzle*Kit.Size)', code); self.assertIn('Rail.ScaleTranslation(Kit.Size)', code)
        self.assertIn('.Muzzle*SteamGun::Kit(Slot).Size', (src / 'SteamShot.h').read_text()); self.assertNotIn('FTransform(S.Gun.Fix)', (src / 'ThirdPerson.cpp').read_text())

    def test_the_gun_trails_the_head_and_comes_to_rest(self):
        for k in (0, 4):
            self.assertGreater(self.n[f'lag{k}'], 2); self.assertLess(self.n[f'lag{k}'], 6); self.assertLess(self.n[f'frames{k}'], .35); self.assertLess(self.n[f'rest{k}'], .05); self.assertLess(self.n[f'cut{k}'], 2, 'a cut is not a turn')
        self.assertGreater(self.n['lag4'], self.n['lag0'])

    def test_breath_stride_and_twist_stay_small(self):
        for k in (0, 4): self.assertLess(self.n[f'breath{k}'], .3); self.assertGreater(self.n[f'walk{k}'], .3); self.assertLess(self.n[f'walk{k}'], .9); self.assertLess(self.n[f'twist{k}'], 5)


class Fit(unittest.TestCase):
    """The moving parts of the lacquer pistol must clear its body through recoil and reload."""
    def test_moving_parts_clear_the_body(self):
        try: import bpy, numpy as np
        except ImportError: self.skipTest('needs bpy')
        import lacquer as Q
        from mathutils.bvhtree import BVHTree
        parts, _ = Q.build(); bone = lambda o: o['bone']; inside = lambda n: n in ('slide', 'clip', 'reed_top', 'reed_low') or n.startswith('fill')
        tree = lambda o, M=None: BVHTree.FromPolygons([(M @ v.co if M else v.co) for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
        body = tree(next(o for o in parts if o.name == 'Body')); move = [(o, bone(o)) for o in parts if inside(bone(o))]; r = Q.rig(); info = Q.clips(r)
        def check(label, keep, **pose):
            info['pose'](0, **pose); bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
            for o, b in move:
                if keep(b): p = r.pose.bones[b]; self.assertFalse(tree(o, p.matrix @ p.bone.matrix_local.inverted()).overlap(body), f'{o.name} hits the body, {label}')
        for x in (0, -4.5, -info['recoil_mm']): check(f'slide {x:.1f}', lambda b: True, slide=x)
        for t in [.02 + k * .04 for k in range(15)] + [1.06 + k * .04 for k in range(14)]: check(f'reload {t:.2f} s', lambda b: b == 'clip' or b.startswith('fill'), **info['reload'](t))


class Arms(unittest.TestCase):
    """The arms behind both guns, SteamGun::Arm: they start at the player's shoulders, the hands stay on the gun, the wrists stay whole."""
    CODE = r"""
#include <cstdio>
#include <initializer_list>
#include "SteamPistol.h"
using namespace SteamGun;
int main(){for(int K:{0,4}){const FGun& G=Kit(K);double Give=0,Bone=0,Held=0,Ask=0,Aim=0,Peak=0,Jump=0;V Was[2];
 for(int N=-1;N<=int(G.LoadSeconds()*60);++N)for(double Rise:{0.,1.}){
  const double Load=N<0?0:G.LoadSeconds()-N/60.,T=ClipTime(G,Load);FKick R;if(N<0){R.Rise=Rise*G.KickRise;R.Back=Rise*G.KickBack;}else if(Rise>0)continue;
  const M At=Gun(G,Load,R),Hand[]={At*G.Grip.Hand,LeftHand(G,At,{},Load)};
  for(int S=0;S<(N<0?1:2);++S){const V (&B)[3]=S?Bind_L:Bind_R;const FArm A=Arm(B,Hand[S],!S,S?ElbowLeft:Elbow(G,Load));
   const V Shoulder=A.Upper.At(B[0]),E=A.Lower.At(B[1]),W=A.Hand.At(B[2]),Joint=Ahead(ViewTorso::Joint(!S));
   Give=std::fmax(Give,Size(Shoulder-Joint));Bone=std::fmax(Bone,std::fabs(Size(E-Shoulder)-Size(B[1]-B[0]))+std::fabs(Size(W-E)-Size(B[2]-B[1])));
   Held=std::fmax(Held,Size(W-Hand[S].At(B[2]))+Size(A.Upper.At(B[1])-E)+Size(A.Twist2.At(B[2])-W));const double Q=Strain(B,A);if(N<0)(Rise>0?Peak:Aim)=Q;else if(!S||(T>=G.Take&&T<=G.Leave))Ask=std::fmax(Ask,Q);
   if(N>0){Jump=std::fmax(Jump,Size((E-W)-Was[S]));}
   Was[S]=E-W;}}
 printf("give%d %.3f\nbone%d %.6f\nheld%d %.6f\nask%d %.3f\naim%d %.3f\npeak%d %.3f\njump%d %.3f\n",K,Give,K,Bone,K,Held,K,Ask,K,Aim,K,Peak,K,Jump);}}"""
    setUpClass = Shot.__dict__['setUpClass']

    def test_the_arms_hang_from_the_shoulders(self):
        for k in (0, 4):
            self.assertLess(self.n[f'give{k}'], 10.5, 'cm from the joint: 7 of give and what a reach carries'); self.assertLess(self.n[f'bone{k}'], 1e-4, 'a bone changed its length'); self.assertLess(self.n[f'held{k}'], 1e-4, 'a hand left the gun or a joint opened')

    def test_the_wrists_stay_whole(self):
        """As a share of what a wrist can do. The top of the pistol's kick asks for half as much again, for an instant and below the edge of the picture."""
        for k in (0, 4): self.assertLess(self.n[f'ask{k}'], 1); self.assertLess(self.n[f'aim{k}'], 1); self.assertLess(self.n[f'peak{k}'], 1.6); self.assertLess(self.n[f'jump{k}'], 3, 'the elbow jumps between frames')


class Blades(unittest.TestCase):
    def test_the_importer_knows_every_blade(self):
        """A name the script takes and the importer doesn't would quietly import the pistol."""
        import re, pathlib
        here = os.path.dirname(os.path.abspath(__file__)); text = lambda *p: pathlib.Path(here, *p).read_text("utf-8-sig"); py = text('import_lacquer.py')
        known = re.findall(r"'(\w+)':\(", re.search(r'^BLADES=.*$', py, re.M)[0]); offered = re.search(r"ValidateSet\(([^)]*)\)", text('ImportLacquer.ps1'))[1].replace("'", '').split(',')
        made = [re.search(r"^NAME = .*?'(\w+)'(?: *#.*|;.*)?$", text('armoury', f + '.py'), re.M)[1] for f in ('mended', 'heron', 'two_reeds', 'crescent', 'tide')]
        self.assertEqual(offered, ['BlackLacquer', 'Capstan'] + known); self.assertEqual(sorted(made), sorted(known))


class Model(unittest.TestCase):
    ITEMS = {'Starling': ('starling', 'Fire', {'Idle', 'Fire', 'Step', 'Reload'}), 'BlackLacquer': ('lacquer', 'Fire_1', {'Idle', 'Dry'} | {f'{k}_{i}' for k in ('Fire', 'Reload') for i in range(1, 7)} | {f'Equip_{i}' for i in range(7)}),
             'Capstan': ('capstan', 'Fire_1', {'Idle', 'Dry'} | {f'{k}_{i}' for k in ('Fire', 'Reload') for i in range(1, 21)} | {f'Equip_{i}' for i in range(21)})}
    LONG = {'Capstan': .3}

    def test_export(self):
        if not MODEL: self.skipTest('no --model')
        import bpy, importlib
        name = next(n for n in self.ITEMS if os.path.exists(os.path.join(MODEL, f'SK_{n}.glb'))); module, shot, clips = self.ITEMS[name]; T = importlib.import_module(module)
        # The game takes one clip per FBX, so the FBX shot is tested from its own file.
        for f in (f'SK_{name}.glb', f'SK_{name}.fbx', f'A_{name}_{shot}.fbx'):
            glb, skin = f.endswith('glb'), f.startswith('SK_'); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 60
            (bpy.ops.import_scene.gltf if glb else bpy.ops.import_scene.fbx)(filepath=os.path.join(MODEL, f))
            arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); self.assertEqual({b.name for b in arm.data.bones}, set(T.BONES), f)
            if skin:
                mesh = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices)); xs = [(mesh.matrix_world @ v.co) for v in mesh.data.vertices]
                size = sorted(max(p[i] for p in xs) - min(p[i] for p in xs) for i in range(3)); self.assertAlmostEqual(size[2], self.LONG.get(name, .288), delta=.01 if name in self.LONG else .003, msg=f)
                self.assertTrue(all(abs(sum(g.weight for g in v.groups) - 1) < 1e-4 for v in mesh.data.vertices), f); self.assertTrue(mesh.data.uv_layers, f)
            if not glb and skin: continue
            acts = {a.name.split('|')[-1]: a for a in bpy.data.actions}; act = acts[shot] if glb else next(iter(acts.values()))
            if glb: self.assertLessEqual(clips, set(acts), f)
            if name == 'Capstan':                       # a shot turns the barrels one fifth and leaves them there
                arm.animation_data_create(); arm.animation_data.action = act
                if act.slots: arm.animation_data.action_slot = act.slots[0]
                turn = []
                for k in map(int, act.frame_range): bpy.context.scene.frame_set(k); turn.append(arm.pose.bones['barrels'].matrix.to_quaternion())
                self.assertAlmostEqual(math.degrees(turn[0].rotation_difference(turn[1]).angle), 72, delta=.1, msg=f); continue
            # Play a shot and measure how far the barrel really moves.
            arm.animation_data_create(); arm.animation_data.action = act
            if act.slots: arm.animation_data.action_slot = act.slots[0]
            sc = bpy.context.scene; a, b = act.frame_range; pos = []
            for k in range(int(a), int(b) + 1): sc.frame_set(k); pos.append((arm.matrix_world @ arm.pose.bones['slide'].matrix).translation.copy())
            far = max((p - pos[0]).length for p in pos) * 1000; want = S.recoil(T.GUN, S.fire(T.GUN)['impulse'])[0]['travel'] * 1000
            self.assertGreater(far, want - .15, f); self.assertLess(far, want + .1, f); self.assertLess((pos[-1] - pos[0]).length, 1e-4, f)
        for clip in clips: self.assertTrue(os.path.exists(os.path.join(MODEL, f'A_{name}_{clip}.fbx')), clip)


if __name__ == '__main__':
    if '--model' in sys.argv: i = sys.argv.index('--model'); MODEL = sys.argv[i + 1]; del sys.argv[i:i + 2]
    unittest.main()

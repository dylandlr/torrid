"""Checks on the gun sounds: the timing rules without the engine, and a finished bank.

python -B Tools/test_gunsound.py [--bank DIR] [--tape DIR --voice DIR]
--bank   what build.py bank wrote, with game/, master/ and bank.json
--tape   BlackLacquer_tape.wav and Capstan_tape.wav, the game's own mix as -GunTape writes it (needs --bank too)
--voice  Baker's VO_Baker_*.wav for the game
"""
import json, os, re, shutil, struct, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BANK = TAPE = VOICE = None
MAIN = r'''
#include "SteamSound.h"
#include <cstdio>
#include <cstring>
#include <cmath>
#include <map>
#include <string>
#include <vector>
using namespace SteamSound;
struct Heard{const FCue* C;int Take;double At;double Cut=1e9;};
struct Sink{std::vector<Heard> All;double Now=0;
void Play(const FCue& C,int Take,double Lead){All.push_back({&C,Take,Now+Lead});}
void Cut(EGroup G,double Fade){for(auto& H:All)if(H.C->Group==G&&H.Cut>1e8)H.Cut=Now+Fade;}
int Count(const char* N,double From=-1,double To=1e9){int K=0;for(auto& H:All)K+=!std::strcmp(H.C->Name,N)&&H.At>=From&&H.At<To;return K;}
double When(const char* N){for(auto& H:All)if(!std::strcmp(H.C->Name,N))return H.At;return -99;}};
bool Ok=true;void Check(const char* W,bool V){if(!V){std::printf("FAIL %s\n",W);Ok=false;}}
// The rules of BellStep that matter here, for one gun.
struct Game{const SteamGun::FGun& Kit;bool Rotary;FHands H;Sink S;double T=0,Shot=9,Lock=0;float Load=0;int Rounds;bool On=true,Fired=false,Filled=false;
Game(bool R):Kit(R?SteamGun::Rotary:SteamGun::BlackLacquer),Rotary(R),Rounds(Kit.Shots){}
void Step(double Dt,bool Pull=false,int Do=0){T+=Dt;Shot=std::fmin(9,Shot+Dt);Lock=std::fmax(0,Lock-Dt);Fired=Filled=false;
if(Load>0){Load=std::fmax(0.f,Load-float(Dt));if(Load==0){Rounds=Kit.Shots;Filled=true;}}
if(Do==1&&Load==0)Load=float(Kit.LoadSeconds());if(Do==2)Load=0;if(Do==3){On=!On;Load=0;}
if(Pull&&On&&Lock==0&&Load==0){if(Rounds){Rounds--;Lock=Kit.Interval;Fired=true;Shot=0;}else Load=float(Kit.LoadSeconds()+Kit.ClickSeconds);}
S.Now=T;H.Step(S,Kit,Rotary,On,true,Fired,Filled,Dt,Shot,Load);}
void Run(double Seconds,double Dt,bool Pull=false){for(double E=T+Seconds-1e-9;T<E;)Step(Dt,Pull);}};
int main(){for(int R=0;R<2;R++){const FVoice& V=Voice(R);const char* G=R?"Capstan":"Lacquer";auto N=[&](const char* A){static std::string Keep[64];static int I=0;auto& K=Keep[I++%64];K=std::string(G)+A;return K.c_str();};
for(const FList& L:{V.Fire,V.Dry,V.Reload,V.Equip,V.Holster})for(int I=1;I<L.Count;I++)Check("lists run in time order",L.Cues[I-1].At<=L.Cues[I].At);
// Every cue of a shot and a reload once, at its own time, whatever the frame rate.
for(double Dt:{1/240.,1/60.,1/30.}){Game A(R);A.Run(1,Dt);A.S.All.clear();A.Step(Dt,true);const double T0=A.T;A.Run(1,Dt);
for(int I=0;I<V.Fire.Count;I++){auto& C=V.Fire.Cues[I];Check("each part of a shot once",A.S.Count(C.Name)==1);Check("on time",std::fabs(A.S.When(C.Name)-T0-C.At)<1e-6);}
A.Step(Dt,false,1);const double T1=A.T+A.Kit.Reach;A.Run(3,Dt);
for(int I=0;I<V.Reload.Count;I++){auto& C=V.Reload.Cues[I];Check("each part of a reload once",A.S.Count(C.Name)==1);if(std::fabs(A.S.When(C.Name)-T1-C.At)>2e-4){std::printf("%s %.4f %.4f\n",C.Name,A.S.When(C.Name)-T1,C.At);Check("reload on time",false);}}
for(auto& H:A.S.All)Check("a finished reload rings out",H.C->Group!=EGroup::Work||H.Cut>1e8);}
// A frame of 0.3 s plays all it crossed, once.
{Game A(R);A.Run(1,1/60.);A.S.All.clear();A.Step(1/60.,true);A.Step(.3);A.Run(.5,1/60.);for(int I=0;I<V.Fire.Count;I++)Check("slow frame",A.S.Count(V.Fire.Cues[I].Name)==1);
A.Step(1/60.,false,1);for(int I=0;I<11;I++)A.Step(.3);for(int I=0;I<V.Reload.Count;I++)Check("slow reload",A.S.Count(V.Reload.Cues[I].Name)==1);}
// The magazine empties at full rate, then the dry click and a reload by themselves.
{Game A(R);A.Run(1,1/60.);A.S.All.clear();A.Run(A.Kit.Shots*(A.Kit.Interval+.02)+.5,1/60.,true);A.Run(3,1/60.);
Check("one blast a shot",A.S.Count(N("Fire_muzzle_blast"))==A.Kit.Shots);Check("one dry click",A.S.Count(N("Dry_trigger_pulled"))==1);
for(int I=0;I<V.Dry.Count;I++)Check("all of the dry click",A.S.Count(V.Dry.Cues[I].Name)==1);
Check("one reload",A.S.Count(V.Reload.Cues[2].Name)==1);Check("full again",A.Rounds==A.Kit.Shots);
std::map<std::string,int> Was;double Last=-1;for(auto& H:A.S.All){auto& K=Was[H.C->Name];if(H.C->Takes>1)Check("no take twice running",K!=H.Take);K=H.Take;Check("take in range",H.Take>=1&&H.Take<=H.C->Takes);
if(!std::strcmp(H.C->Name,N("Fire_muzzle_blast"))){for(auto& O:A.S.All)if(O.C->Group==EGroup::Mech&&O.At<H.At-1e-9&&O.At>=Last&&Last>=0&&O.C>=V.Fire.Cues&&O.C<V.Fire.Cues+V.Fire.Count)Check("a new shot cuts the last one's works",O.Cut<=H.At+.021);Last=H.At;}}
for(auto& H:A.S.All)Check("the shot itself is never cut",H.C->Group!=EGroup::Shot||H.Cut>1e8);}
// The game keeps the reload clock as a float, and 2.15f is more than 2.15: a reload with shots left must not start with the dry click.
{Game A(R);A.Run(1,1/60.);A.Step(1/60.,true);A.Run(.5,1/60.);A.S.All.clear();A.Step(1/60.,false,1);Check("a plain reload is not a dry click",!A.H.Clicked);A.Run(3,1/60.);for(int I=0;I<V.Dry.Count;I++)Check("no dry click in a plain reload",A.S.Count(V.Dry.Cues[I].Name)==0);}
// Giving up a reload is silent within 50 ms, and nothing of it comes later.
for(int Way=2;Way<4;Way++){Game A(R);A.Run(1,1/60.);A.Step(1/60.,true);A.Run(.5,1/60.);A.Step(1/60.,false,1);A.Run(.9,1/60.);A.Step(1/60.,false,Way);const double T0=A.T;A.Run(3,1/60.);
for(auto& H:A.S.All)if(H.C>=V.Reload.Cues&&H.C<V.Reload.Cues+V.Reload.Count){Check("nothing of a stopped reload starts later",H.At<T0||H.Cut<=T0+.05);Check("and it stops",H.Cut<=T0+.05);}
Check("holster on a change",A.S.Count(V.Holster.Cues[0].Name)==(Way==3));}
// Coming up, and a shot that cuts it short.
{Game A(R);A.Run(1,1/60.);for(int I=0;I<V.Equip.Count;I++)Check("coming up",A.S.Count(V.Equip.Cues[I].Name)==1);}
{Game A(R);A.Run(.25,1/60.);A.Step(1/60.,true);const double T0=A.T;A.Run(1,1/60.);for(auto& H:A.S.All)if(H.C->Group==EGroup::Work)Check("a shot cuts the draw",H.Cut<=T0+.021);}
}
FTracker K;K.Begin(Voice(false).Reload,.9);int Early=0;K.Step(.9,[&](const FCue& C,int,double){Early+=C.At<.85;});Check("entered partway",Early==0);
return Ok?0:1;}
'''


class Timing(unittest.TestCase):
    def test_rules(self):
        cc = shutil.which('g++') or shutil.which('clang++')
        if not cc: self.skipTest('needs a C++ compiler')
        with tempfile.TemporaryDirectory() as t:
            src = os.path.join(t, 'a.cpp'); Path(src).write_text(MAIN); exe = os.path.join(t, 'a')
            subprocess.run([cc, '-std=c++17', '-Wall', '-Wno-unused', '-Wno-misleading-indentation', '-Werror', '-I', os.path.join(ROOT, 'Source/Torrid'), src, '-o', exe], check=True)
            r = subprocess.run([exe], capture_output=True, text=True); self.assertEqual((sorted(set(r.stdout.splitlines()))[:12], r.returncode), ([], 0))


def cues():
    return re.findall(r'"(\w+)","(\w+)",EGroup::(\w+),(\d+)', Path(ROOT, 'Source/Torrid/SteamSoundTable.inl').read_text())


# The shot in the air and where it lands. The weapons code plays these from the shot itself, so they are in no clip's list.
SHOTS = [(f'{g}Shot_{w}', '', w, '4') for g in ('Lacquer', 'Capstan') for w in ('flight', 'wall', 'cicada')]


class Bank(unittest.TestCase):
    def setUp(self):
        if not BANK: self.skipTest('no --bank')

    def test_every_cue_has_its_files_and_no_more(self):
        want = {f'{n}_{k + 1:02}.wav' for n, _, _, t in cues() + SHOTS for k in range(int(t))}; self.assertEqual(want, set(os.listdir(os.path.join(BANK, 'game'))))

    def test_files_are_what_the_game_reads(self):
        for n, _, group, _ in cues() + SHOTS:
            h = Path(BANK, 'game', n + '_01.wav').read_bytes(); fmt = struct.unpack('<HHIIHH', h[20:36])
            self.assertEqual((h[:4], h[8:16], h[36:40], fmt[0], fmt[2], fmt[5]), (b'RIFF', b'WAVEfmt ', b'data', 1, 48000, 16), n); self.assertEqual(struct.unpack('<I', h[40:44])[0], len(h) - 44, n)
            self.assertEqual(fmt[1], 2 if n.endswith('muzzle_tail') else 1, n)

    def test_levels(self):
        b = json.loads(Path(BANK, 'bank.json').read_text())
        for k, v in b.items(): self.assertLessEqual(v['true_peak_db'], -.9, k); self.assertLess(v['seconds'], 2.5, k)
        for gun in ('Lacquer', 'Capstan'):                        # nothing competes with that gun's shot; the echo is the end of the shot itself
            shot = min(v['loud_db'] for k, v in b.items() if k.startswith(gun + 'Fire_muzzle_blast')); near = {k: v['loud_db'] for k, v in b.items() if k.startswith(gun) and 'muzzle_blast' not in k and 'Shot_' not in k}
            self.assertGreater(shot - max(near.values()), .8, max(near, key=near.get)); self.assertGreater(shot - max(v for k, v in near.items() if 'muzzle_tail' not in k), 3, gun)
        for k, v in b.items():
            if v['group'] in ('shot', 'hit'): self.assertLessEqual(v['onset_ms'], 4, k)
        for gun in ('Lacquer', 'Capstan'): x = [v['loud_db'] for k, v in b.items() if k.startswith(gun + 'Fire_muzzle_blast')]; self.assertLess(max(x) - min(x), 2.5, gun)


    def wave(self, name):
        import numpy as np
        h = Path(BANK, 'game', name + '.wav').read_bytes(); x = np.frombuffer(h[44:], '<i2') / 32768; return x.reshape(-1, h[22]).mean(1)

    def level(self, x):
        """dB in each 10 ms."""
        import numpy as np
        n = len(x) // 480; return 10 * np.log10((x[:n * 480].reshape(n, 480) ** 2).mean(1) + 1e-12)

    def test_shot_has_a_body(self):
        """dyl turned down shots that were over in 40 ms. Blast and echo together stay within 20 dB of their loudest for longer."""
        import numpy as np
        for gun, most in (('Lacquer', .15), ('Capstan', .30)):
            for k in range(1, 6):
                a, b = self.wave(f'{gun}Fire_muzzle_blast_{k:02}'), self.wave(f'{gun}Fire_muzzle_tail_01'); x = np.zeros(max(len(a), len(b))); x[:len(a)] += a; x[:len(b)] += b
                e = self.level(x); self.assertGreater((e > e.max() - 20).sum() * .01, most, gun)

    def test_knocks_land_on_their_event(self):
        """The loudest 10 ms of each closing knock, after the moment the clip gives it."""
        import numpy as np
        for name, most in (('LacquerFire_slide_home', .02), ('LacquerReload_latch_shuts', .02), ('LacquerEquip_striker_cocks', .02), ('CapstanFire_barrels_lock', .02), ('CapstanEquip_barrels_lock', .02), ('CapstanReload_lever_home', .05)):
            for k in (1, 2): self.assertLessEqual(np.argmax(self.level(self.wave(f'{name}_{k:02}'))) * .01, most, name)

    def test_flight_fades_with_the_shot(self):
        for gun in ('Lacquer', 'Capstan'):
            for k in range(1, 5): e = self.level(self.wave(f'{gun}Shot_flight_{k:02}')); self.assertLess(e.argmax() * .01, .08, gun); self.assertLess(e[30:].max(), e.max() - 10, gun)


class Tape(unittest.TestCase):
    """The mix the game really played, against what dyl approved: the shot joined to its echo as in the recordings, and the
    shot against Baker's voice as in the trial7 films, where the shot had .66 of the voice's gain."""
    WANT = .66

    def setUp(self):
        if not (BANK and TAPE and VOICE): self.skipTest('no --bank, --tape and --voice')

    def read(self, path):
        import math
        import numpy as np
        from scipy.io import wavfile
        from scipy.signal import resample_poly
        r, x = wavfile.read(path); self.assertEqual(x.dtype, np.int16, path); x = x.reshape(len(x), -1) / 32768; k = math.gcd(48000, r); return x if r == 48000 else resample_poly(x, 48000 // k, r // k, axis=0)

    def find(self, tape, x, lo, hi):
        """(likeness, seconds, gain) of the best place for x that starts between lo and hi. The gain is the power of both sides."""
        import numpy as np
        from scipy.signal import fftconvolve
        m = x.mean(1); a = int(lo * 48000); seg = tape[a:int(hi * 48000) + len(m)]; s = seg.mean(1)
        if len(s) < len(m): return 0, 0, 0
        q = fftconvolve(s, m[::-1], 'valid') / np.sqrt(np.maximum(fftconvolve(s * s, np.ones(len(m)), 'valid'), 1e-6) * (m @ m)); i = int(q.argmax()); return float(q[i]), (a + i) / 48000, float(np.hypot(*(seg[i:i + len(m)].T @ m / (m @ m))))

    def takes(self, name): return [self.read(p) for p in sorted(Path(BANK, 'game').glob(name + '_??.wav'))]

    def first(self, gun, tape): return max(self.find(tape, x[:5760], .6, .8) for x in self.takes(gun + 'Fire_muzzle_blast'))

    def test_shot_joins_its_echo(self):
        """They were cut from one recording with a crossfade, so they need the same gain on each side. The median of three
        shots: a cicada hit close by sounds within the same quarter second and pulls the fit of that one shot."""
        import numpy as np
        n = 11520
        for gun, film, steps in (('Lacquer', 'BlackLacquer', (40, 55, 70)), ('Capstan', 'Capstan', (40, 63, 401))):
            with self.subTest(gun):
                tape = self.read(Path(TAPE, film + '_tape.wav')); offs = []
                for step in steps:
                    lo = step / 60 - .05; (like, at, _), shot = max(((self.find(tape, x[:5760], lo, lo + .17), x) for x in self.takes(gun + 'Fire_muzzle_blast')), key=lambda q: q[0][0]); self.assertGreater(like, .5, f'no shot at step {step}')
                    i = int(round(at * 48000)); x = np.zeros(n); m = min(n, len(shot)); x[:m] = shot[:m, 0]; fits = []
                    for echo in self.takes(gun + 'Fire_muzzle_tail'): w = [np.linalg.lstsq(np.stack([x, echo[:n, c]], 1), tape[i:i + n, c], rcond=None) for c in (0, 1)]; fits.append((sum(float(q[1][0]) for q in w), np.mean([q[0] for q in w], 0)))
                    a, b = min(fits, key=lambda q: q[0])[1]; offs.append(20 * np.log10(abs(a / b)))
                off = float(np.median(offs)); print(f'{gun}: the shot is {off:+.1f} dB from its echo, from', ', '.join(f'{o:+.1f}' for o in offs)); self.assertLess(abs(off), 2)

    def test_shot_against_voice(self):
        import numpy as np
        lines = {p.stem: self.read(p) for p in sorted(Path(VOICE).rglob('VO_Baker_*.wav'))}; self.assertTrue(lines)
        for gun, film in (('Lacquer', 'BlackLacquer'), ('Capstan', 'Capstan')):
            with self.subTest(gun):
                tape = self.read(Path(TAPE, film + '_tape.wav')); like, _, shot = self.first(gun, tape); self.assertGreater(like, .7, 'the first shot is not on the tape')
                (like, at, voice), line = max((self.find(tape, x, 0, len(tape) / 48000), n) for n, x in lines.items()); self.assertGreater(like, .7, 'no line of Baker is clear on the tape')
                off = 20 * np.log10(shot / voice / self.WANT); print(f'{gun}: the shot is {off:+.1f} dB from the approved balance with {line} at {at:.2f} s'); self.assertLess(abs(off), 1)

    def test_reload_lands_with_the_hands(self):
        """The clear knocks of the reload, against how late the film's shots are on the whole: the median, so that one stutter
        does not count. -LacquerShots in NinthBell.cpp has the steps; these are the shots whose step is certain.
        The engine starts a sound on its own blocks of 1024 samples, 21 ms, and the game steps every 17 ms: 38 ms at worst."""
        import numpy as np
        text = Path(ROOT, 'Source/Torrid/SteamSoundTable.inl').read_text()
        for gun, film, press, steps, knocks in (('Lacquer', 'BlackLacquer', 110, [*range(40, 100, 15)], ['latch_shuts']), ('Capstan', 'Capstan', 236, [40, 63, 401], ['hopper_sets_down', 'hopper_locks', 'lever_winds'])):
            tape = self.read(Path(TAPE, film + '_tape.wav')); late = []
            for step in steps:
                like, at, _ = max(self.find(tape, x[:5760], step / 60 - .05, step / 60 + .12) for x in self.takes(gun + 'Fire_muzzle_blast'))
                if like > .5: late.append(at - step / 60)
            self.assertGreater(len(late), len(steps) / 2, gun); lag = float(np.median(late)); print(f'{gun}: shots {1000 * min(late):.0f} to {1000 * max(late):.0f} ms after their step, {1000 * lag:.0f} on the whole')
            for k in knocks:
                name = f'{gun}Reload_{k}'; due = lag + press / 60 + .25 + float(re.search(r'\{([\d.]+),"' + name + '"', text).group(1))      # .25: the hand's reach, SteamGun::FGun::Reach
                like, at, _ = max(self.find(tape, x, due - .3, due + .3) for x in self.takes(name)); self.assertGreater(like, .6, name); print(f'{name}: {1000 * (at - due):+.0f} ms'); self.assertLess(abs(at - due), .04, name)


if __name__ == '__main__':
    def option(name):
        if name in sys.argv: i = sys.argv.index(name); v = sys.argv[i + 1]; del sys.argv[i:i + 2]; return v
    BANK, TAPE, VOICE = option('--bank'), option('--tape'), option('--voice')
    unittest.main()

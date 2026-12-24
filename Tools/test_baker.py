"""Check the main character's gun lines: the table matches the recordings, and the rules for speaking hold.

    python Tools/test_baker.py [--audio FOLDER]      needs g++ or clang++

--audio also checks the WAV files themselves (needs numpy and soundfile).
"""
import argparse, json, re, shutil, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = r'''
#include "BakerVoice.h"
#include <cstdlib>
using namespace BakerVoice;
// A stand-in player: bursts, misses, kills, reloads and hits, for ten minutes with each seed.
int main(){
 // -GunTape orders a reload line: it always comes, once, even right after other words, but not over a shot.
 for(unsigned Seed=1;Seed<=200;Seed++)for(int R=0;R<2;R++){
  FVoice V(Seed);V.Say(EEvent::Draw,R,0);int Drew=V.Tick(.02,false,false).Number,Lines=0;double End=0;V.Shot(3.9);V.Order(R,4);V.Say(EEvent::Reload,R,4);V.Say(EEvent::Kill,R,4.1);
  for(double T=4;T<9;T+=1/60.){auto P=V.Tick(T,false,false);if(P.Number){++Lines;End=T;if(P.Group!=(R?EGroup::CapstanReload:EGroup::LacquerReload))return 1;}}
  if(!Drew||Lines!=1||End<4.249||End>4.3)return 2;}
 for(unsigned Seed=1;Seed<=1000;Seed++){
 FVoice V(Seed);std::srand(Seed);auto R=[]{return std::rand()/(RAND_MAX+1.);};
 int Ammo=6;bool Rotary=false;double Load=0,Lock=0,Hurt=0,Pause=1;int Burst=0;const double D=1/60.;V.Say(EEvent::Draw,false,0);
 for(double T=0;T<600;T+=D){
  Lock-=D;Hurt-=D;Pause-=D;
  if(Load>0){Load-=D;if(Load<=0)Ammo=Rotary?20:6;}
  else if(Pause>0){}
  else if(Lock<=0){
   if(Ammo==0){bool Click=R()<.5;V.Say(Click?EEvent::Dry:EEvent::Reload,Rotary,T);std::printf("L %u %.3f %d\n",Seed,T,Rotary);Load=Rotary?2.55:2.15;Burst=0;}
   else{Ammo--;Lock=Rotary?.17:.215;V.Shot(T);std::printf("S %u %.3f\n",Seed,T);
    if(Ammo==1&&!Rotary)V.Say(EEvent::LastShot,false,T);if(++Burst>=10&&R()<.2){V.Say(EEvent::LongBurst,Rotary,T);Burst=0;Pause=1.5;}
    double K=R();if(K<.2)V.Say(EEvent::Kill,Rotary,T);else if(K<.4)V.Say(EEvent::Miss,Rotary,T);if(R()<.15)Pause=R()*3;if(R()<.02)Hurt=.34;
    if(R()<.03){V.Say(EEvent::Clear,Rotary,T);Pause=1.45;}if(R()<.01){Rotary=!Rotary;Ammo=Rotary?20:6;V.Say(EEvent::Draw,Rotary,T);Pause=.5;}}}
  bool Over=T>590;auto P=V.Tick(T,Hurt>0,Over);char N[40];
  if(P.Number)std::printf("P %u %.3f %s %.2f %d %d %.3f\n",Seed,T,File(P,N),P.Seconds,Hurt>0,Over,Load>0?(Rotary?2.55:2.15)-Load:-1);
 }}}
'''


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--audio'); a = ap.parse_args()
    book = json.loads((ROOT / 'Docs/Armoury/BakerLines.json').read_text(encoding='utf-8'))['lines']
    head = (ROOT / 'Source/Torrid/BakerVoice.h').read_text(encoding='utf-8')
    table = {m[0]: [[float(x) for x in p if float(x)] for p in re.findall(r'\{([\d.]+),([\d.]+)\}', m[2])] for m in re.findall(r'\{"(\w+)",(\d+),\{([\d.,{}]+)\}\}', head)}
    want = {}
    for r in book:
        g = want.setdefault(r['group'], [])
        if r['take'] == 'A': g.append([])
        assert len(g) == r['number'], r['file']; g[-1].append(r['seconds'])
    assert table == want, 'BakerVoice.h and BakerLines.json disagree: run Tools/baker/table.py'
    cc = shutil.which('g++') or shutil.which('clang++'); assert cc, 'needs a C++ compiler'
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / 'm.cpp').write_text(MAIN); exe = Path(d) / 'm'
        subprocess.run([cc, '-std=c++17', '-O1', '-Wall', '-Wextra', '-Wshadow', '-Werror', '-Wno-misleading-indentation', '-I', str(ROOT / 'Source/Torrid'), str(Path(d) / 'm.cpp'), '-o', str(exe)], check=True)
        text = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout
        assert text == subprocess.run([str(exe)], capture_output=True, text=True).stdout, 'the same seed must give the same lines'
    files = {r['file'][:-4] for r in book}; seen = set(); shot = {}; busy = {}; words = {}; last = {}; solo = {}; draws = {}; plays = {}; takes = {}; same = again = 0; spoken = loads = loaded = 0
    for row in map(str.split, text.splitlines()):
        s, t = row[1], float(row[2])
        if row[0] == 'S': shot[s] = t; continue
        if row[0] == 'L': loads += 1; continue
        name, sec, hurt, over, load = row[3], float(row[4]), row[5] == '1', row[6] == '1', float(row[7])
        assert name in files, name; seen.add(name); plays[name] = plays.get(name, 0) + 1; line = name.rstrip('B'); group = line[9:-3]; breath = group == 'Effort' and not line.endswith('03')
        assert not hurt and not over, 'spoke while hit or after the end'
        assert t - shot.get(s, -9) >= .349, (row, 'talked over a shot')
        assert t >= busy.get(s, -9) - .001, (row, 'two at once')
        if not breath:
            assert t - words.get(s, -99) >= 7.99, (row, 'too soon'); words[s] = t + sec; spoken += 1
        if len(want[group]) > 1 and group != 'Effort': assert last.get((s, group)) != line, (row, 'same line twice running')
        if group == 'LastShot': assert t - solo.get(s, -99) >= 60, row; solo[s] = t
        if group.endswith(('Reload', 'Dry')):
            loaded += 1; assert load >= 0 and load + sec <= (2.15 if group[0] == 'C' else 1.83) + .02, (row, 'still talking when the gun is back up')
        if group.endswith('Draw'): draws[s, group] = draws.get((s, group), 0) + 1; assert draws[s, group] == 1, 'first draw said twice'
        if line + 'B' in files and (s, line) in takes: again += 1; same += takes[s, line] == name
        takes[s, line] = name; last[s, group] = line; busy[s] = t + sec
    assert seen == files, ('never heard', files - seen)
    assert loaded / loads < .34, 'reloads talk too often'
    lines = {f.rstrip('B') for f in files}; pairs = [l for l in lines if l + 'B' in files]
    share = {l: plays[l + 'B'] / (plays[l] + plays[l + 'B']) for l in pairs}
    # Even odds, allowing four standard deviations of chance for however often the line came up.
    assert all(abs(share[l] - .5) < 2 / (plays[l] + plays[l + 'B']) ** .5 for l in pairs), ('one take is favoured', share)
    assert .15 < same / again < .35, same / again
    print(f'BAKER_OK {len(lines)} lines in {len(files)} recordings, all reachable; take B {100 * min(share.values()):.0f} to {100 * max(share.values()):.0f}% of the time, the same take again {100 * same / again:.0f}%; {spoken / 10000:.1f} spoken a minute of steady fighting; {100 * loaded / loads:.0f}% of reloads have words')
    if a.audio:
        import numpy as np, soundfile as sf
        for r in book:
            p = Path(a.audio) / r['file']; i = sf.info(p); x, _ = sf.read(p, always_2d=True)
            assert (i.samplerate, i.subtype, i.channels) == (44100, 'PCM_16', 2), (p.name, i)
            assert abs(i.duration - r['seconds']) < .02 and abs(x).max() < .75 and abs(x[[0, -1]]).max() < .002, p.name
            assert np.array_equal(x[:, 0], x[:, 1]), p.name
        print(f'BAKER_AUDIO_OK {len(book)} files')


if __name__ == '__main__': main()

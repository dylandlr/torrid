"""Measure Greater Vey's streets from the game's own layout code, without Unreal.

Cuts the layout functions out of Source/Torrid/Borough.cpp unchanged, compiles them
against shim.h and checks the result against the shipped census in Docs/GreaterVey.md
before any other number is trusted.  Usage: python3 Tools/streets/measure_streets.py [out.json] [--trial RULES] [--dump I J] [--area I0 I1 J0 J1]

--trial edits the copy that gets compiled, never the game, to show what a rule change
would do to the same numbers. RULES is `all` or a comma list of setback, party, corner,
tower and low. The census check only applies without a trial.
"""
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path
arg=argparse.ArgumentParser(); arg.add_argument('out',nargs='?'); arg.add_argument('--trial',metavar='RULES'); arg.add_argument('--dump',nargs=2,metavar=('I','J')); arg.add_argument('--area',nargs=4,metavar=('I0','I1','J0','J1'))
arg=arg.parse_args()
ATOMS=['setback','party','corner','tower','low']
trial=ATOMS if arg.trial=='all' else (arg.trial or '').split(',') if arg.trial else []
assert set(trial)<=set(ATOMS),ATOMS
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
src=(ROOT/'Source/Torrid/Borough.cpp').read_text(encoding='utf-8-sig')

def cut(text,start):
    """From `start` to the end of its brace block, plus a trailing semicolon."""
    i=text.index(start); j=text.index('{',i); depth=0
    while True:
        depth+={'{':1,'}':-1}.get(text[j],0); j+=1
        if not depth: break
    return text[i:j]+(';' if text[j:j+1]==';' else '')+'\n'

parts=[re.search(r'constexpr double East=.*',src)[0]+'\n']
for s in ['static double Dot(V A,V B)','static V Left(V D)']: parts.append(cut(src,s))
mix=re.search(r'static \w+ Mix\([^)]*\)',src)
if mix: parts.append(cut(src,mix[0]))
for s in ['static int Key(int I,int J,int Salt=0)','struct FObstacle','struct FLot','struct FWay']: parts.append(cut(src,s))
parts.append('struct FBrick{V Site;TArray<FLot>Lots;TArray<FObstacle>Solid;};\n')
for s in ['static V Survey(int I,int J)','static void Clip(','static TArray<FWay> Streets(','static TArray<V> Footprint(',
          'static const FWay& On(','static bool Overlaps(','static double Density(','static void Subdivide(','static bool Outwash(']: parts.append(cut(src,s))
parts.append(cut((ROOT/'Source/Torrid/BoroughCrowns.inl').read_text(encoding='utf-8-sig'),'static int VeyRoofForm('))
stops=re.findall(r'\{TEXT\("([^"]+)"\),(-?\d+),(-?\d+)\}',src.split('static const FStop Stops[]=')[1].split('};')[0])
parts.append('struct{const char*Name;int I,J;}Stops[]={'+','.join('{"%s",%s,%s}'%s for s in stops)+'};\n')

code=''.join(parts)
def swap(old,new):
    global code
    assert code.count(old)==1,(code.count(old),old); code=code.replace(old,new)
if 'setback' in trial:   # one building line instead of a ragged one
    swap('Rand.FRandRange(.28f,2.3f)','(Rand.FRandRange(.28f,2.3f)*.2+.24)')
if 'party' in trial:     # neighbours may touch
    swap('Radius(A)+Radius(B)+.75)','Radius(A)+Radius(B)-.02)')
    code=code.replace('W*.5+.22,D*.5+.22','W*.5,D*.5').replace('.5*W+.22,.5*D+.22','.5*W,.5*D')
    swap('Rand.FRandRange(1.31f,2.65f)','(Rand.FRandRange(1.31f,2.65f),0.)')
if 'corner' in trial:    # build out to the corner, retry in 0.5 m steps
    swap('double Tail=Rand.FRandRange(2,5)+R.Walk;','double Tail=(Rand.FRandRange(2,5),.3);')
    swap('Cursor=Old+4.37','Cursor=Old+.5'); swap('Cursor=Old+4.08','Cursor=Old+.5')
if 'tower' in trial:     # at most one tall lot in a block, in one block of five
    swap('Rich>.49 && Rand.FRand()<.37','Rich>.49 && Rand.FRand()<.37 && Salt%5==0 && !Brick.Tall && (Brick.Tall=true)')
    code=code.replace('TArray<FObstacle>Solid;','TArray<FObstacle>Solid;bool Tall=false;')
if 'low' in trial:       # ordinary buildings lose most of the extra storeys that dense areas add
    swap('+int(Rich*Rich*Rand.RandRange(3,13))','+int(Rich*Rich*Rand.RandRange(0,2))')
    code=code.replace('int(4*Rich)','int(1*Rich)').replace('int(3*Rich)','int(1*Rich)')

with tempfile.TemporaryDirectory() as t:
    Path(t,'layout.inc').write_text(code)
    subprocess.run(['g++','-std=c++17','-O2','-w','-ffp-contract=off','-I',t,'-I',HERE,HERE/'measure.cpp','-o',t+'/measure'],check=True)
    if arg.area:   # one block range, such as the quarter in the plan
        subprocess.run([t+'/measure','4',*arg.area],check=True); sys.exit()
    if arg.dump:   # every lot around one survey cell, for maps and massing
        print(subprocess.run([t+'/measure','3',*arg.dump],check=True,capture_output=True,text=True).stdout,end=''); sys.exit()
    runs=[subprocess.Popen([t+'/measure',str(k)],stdout=subprocess.PIPE,text=True) for k in range(3)]
    rows=[json.loads(x) for r in runs for x in r.communicate()[0].splitlines()]
    assert not any(r.returncode for r in runs)
doc=(ROOT/'Docs/GreaterVey.md').read_text(encoding='utf-8-sig')
if not trial:
  for label,key in [('Interior survey sites counted','sites'),('Generated building addresses','buildings'),
                  ('Buildings with at least 20 storeys','towers20'),('Retail and market addresses','retail')]:
      want=int(re.search(r'\| '+label+r' \| ([\d,]+)',doc)[1].replace(',',''))
      print(f"{key:10} measured {rows[0][key]:>10,}  shipped {want:>10,}  diff {rows[0][key]-want:+,}",file=sys.stderr)
if arg.out: Path(arg.out).write_text(json.dumps(rows,indent=1)+'\n')
for r in rows: print(json.dumps(r))

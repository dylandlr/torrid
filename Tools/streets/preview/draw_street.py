"""Draw a piece of Greater Vey with the game's own street code, without Unreal.

Cuts the drawing code out of Source/Torrid unchanged, compiles it against unreal.h and
writes every quad as a mesh for render_street.py. Imported models, machines, people and
Unreal's materials are NOT here, so this is for shape, layout and triangle counts. It
does not replace a film made in Unreal.

  python3 Tools/streets/preview/draw_street.py out.bin [--on VeyStreets ...] [--near I,J ...] [--ring N]
"""
import argparse, re, subprocess, sys, tempfile
from pathlib import Path
a=argparse.ArgumentParser(); a.add_argument('out'); a.add_argument('--on',nargs='*',default=[]); a.add_argument('--near',nargs='*',default=['0,0','0,1','-1,1','-1,0','1,0','1,1']); a.add_argument('--tiers',action='store_true'); a.add_argument('--ring',type=int,default=2); a.add_argument('--room',action='store_true',help='draw the shop you can enter instead of the city'); a.add_argument('--lots',action='store_true',help='write every building and kerb to OUT.lots as well'); a.add_argument('--cxx',default='-O1'); a.add_argument('--lint',action='store_true',help='no drawing: report what Unreal\'s compiler refuses and g++ lets through (hidden names, unset values)')
a=a.parse_args()
HERE=Path(__file__).resolve().parent; SRC=HERE.parents[2]/'Source/Torrid'
src=(SRC/'Borough.cpp').read_text(encoding='utf-8-sig')
def cut(start,text=None):
    text=src if text is None else text
    i=text.index(start); j=text.index('{',i); depth=0
    while True:
        depth+={'{':1,'}':-1}.get(text[j],0); j+=1
        if not depth: break
    return text[i:j]+(';' if text[j]==';' else '')+'\n'
def drop(text,start):
    c=cut(start,text); assert text.count(c)==1,start; return text.replace(c,'')
out=['#include "unreal.h"\nusing V=FVector2D;using Z=FVector;\n',re.search(r'constexpr double East=.*',src)[0]+'\n']
for s in ['static double Dot(V A,V B)','static V Left(V D)','static uint32 Mix(','static int Key(int I','static double Height(','struct FObstacle','struct FLot','struct FBatch','struct FShopCounter','struct FSpindle']: out.append(cut(s))
brick=drop(cut('struct FBrick'),'    void Retire()'); brick=re.sub(r'.*(FCopperFixture|UProcedural|UStaticMesh|FStormRig|UPointLight|Review).*\n','',brick)
out.append(brick); pen=cut('struct FPen'); pen=drop(pen,'    bool Finish(' if '    bool Finish(' in pen else '    void Finish('); pen=re.sub(r'.*UProceduralMeshComponent\* Raw.*\n','',pen); pen=drop(pen,'    struct FExhibit'); pen=drop(pen,'    static int Cut(') if '    static int Cut(' in pen else pen; pen=re.sub(r'.*(TArray<FExhibit>).*\n','',pen)
pen=pen.replace(cut('    bool Made(',pen),'    bool Made(const TCHAR*,Z,double,double,double,double){return true;}\n'); out.append(pen)
def inl(name): return f'#include "{name}"\n'
# Two files also load models or talk to the running game. Those parts are cut from a copy.
PATCH={'BoroughCaseStock.inl':lambda t:drop(t,'static void VeyRestock('),
 'BoroughHalls.inl':lambda t:drop(t,'if(Station && (I==290 || I==-280 || I==277 || I==0) && Near)')}
out.append('static V RowStep(const FLot& L);\n')
out+=[inl(n) for n in ['BoroughLetters.inl','BoroughGates.inl','BoroughFacades.inl','BoroughKerbs.inl','BoroughParks.inl','BoroughCourts.inl']]
for s in ['struct FWay','static V Survey(','static void Clip(','static TArray<FWay> Streets(','static TArray<V> Footprint(','static const FWay& On(','static bool Overlaps(','static double Density(','static void Subdivide(','static bool Outwash(','static void Fan(']: out.append(cut(s))
out.append('static V Landing(int I,int J);static bool HasTram(int I,int J);\nstatic void SpindleRows(FPen&,const TArray<FWay>&,const TArray<V>&,int,double,int,int){}\nstatic void SaltRoad(FPen&,int,int,int){}\n'+inl('BoroughHalls.inl'))
if (SRC/'FirstStreet.inl').exists(): out.append(cut('struct FInside')+'#define VEY_STREETS\n'+inl('FirstStreet.inl')+(inl('KettleRows.inl') if (SRC/'KettleRows.inl').exists() else ''))
stock=cut('static void VeyRestock(',(SRC/'BoroughCaseStock.inl').read_text(encoding='utf-8-sig')); goods=cut('for(const auto& S:Block.Counters)',stock)
# -AshStairs: only its ground is reserved, so the lots are right. Its imported shops are not drawn.
ash=(SRC/'AshMarket.inl').read_text(encoding='utf-8-sig'); file=re.search(r' \|\| IFileManager.*<8',ash)[0]; reeds=(SRC/'ReedFloor.inl').read_text(encoding='utf-8-sig')
out.append(cut('static bool AshVisit()\n',ash)+cut('static void ReserveAsh(',ash).replace(file,'')+re.sub(r' \|\| IFileManager.*?<\d+','',cut('static void ReserveReeds(',reeds)))
guard='#if !UE_BUILD_SHIPPING\n    if(I==0 && J==0 && AshVisit())'; assert src.count(guard)==1; src=src.replace(guard,guard.replace('!UE_BUILD_SHIPPING','1'))
# The game builds a block over several frames: its ground, then its houses. Older code does it all in one function.
for s in [n for n in('static bool BuildGround(','static bool BuildLots(') if n in src]+['static void BuildBlock(','struct FStop','static const FStop Stops[]=']: out.append(cut(s))
out.append('constexpr int NumStops=UE_ARRAY_COUNT(Stops);\n')
for s in ['static bool HasTram(int I,int J)\n','static V Landing(int I,int J)\n','static int Closest(']: out.append(cut(s))
code=''.join(out)+'static void Goods(FPen&P){FBrick&Block=P.BlockData;const bool Full=FCommandLine::On().count("Shelves")>0;const auto All=Block.Counters;'+goods.replace('Block.Counters','All').replace('!S.Close','!(S.Close || Full)')+'}\n'+(HERE/'draw.cpp').read_text()
with tempfile.TemporaryDirectory() as t:
    Path(t,'street.cpp').write_text(code)
    for n in SRC.glob('*.inl'):
        x=n.read_text(encoding='utf-8-sig'); Path(t,n.name).write_text(PATCH.get(n.name,lambda y:y)(x))
    if a.lint:
        said=subprocess.run(['clang++','-std=c++20','-fsyntax-only','-Wno-everything','-Wshadow-all','-Wuninitialized','-Wsometimes-uninitialized','-Wconditional-uninitialized','-I',str(HERE),t+'/street.cpp'],capture_output=True,text=True).stderr.replace(t+'/','')
        mine=[x for x in said.splitlines() if ' error: ' in x or (' warning: ' in x and re.match(r'(Lane|FirstStreet|KettleRows|BoroughFinishes|BoroughKerbs)',x))]
        print('\n'.join(mine) or 'lint ok'); sys.exit(bool(mine))
    subprocess.run(['g++','-std=c++20',a.cxx,'-w','-fmax-errors=25','-ffp-contract=off','-I',str(HERE),t+'/street.cpp','-o',t+'/street'],check=True)
    said=subprocess.run([t+'/street',a.out,str(a.ring),','.join(a.on+['Lots']*a.lots+['Tiers']*a.tiers+['Room']*a.room),*a.near],check=True,capture_output=True,text=True).stdout.splitlines()
    Path(a.out+'.lamps').write_text('\n'.join(x[5:] for x in said if x.startswith('lamp')))
    if a.lots: Path(a.out+'.lots').write_text('\n'.join(x for x in said if x.startswith(('lot ','solid ','kerb ','pave '))))
    if a.tiers: Path(a.out+'.tiers').write_text('\n'.join(x[5:] for x in said if x.startswith('tier ')))
    print('\n'.join(x for x in said if x.startswith(('block','all','wall','bounds'))))

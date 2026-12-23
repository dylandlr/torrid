"""Play the clock trial outside Unreal: the real ATidePawn::BellStep, compiled against a small stand-in for the engine.

    python Tools/armoury/trial.py            needs g++ or clang++

Fires as BellTest does (aimed at the first moth alive, trigger held, never dodging) with every weapon, and reports how
long a win takes, what it costs in life, and how often the pistol was reloaded.
"""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHIM = r'''
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>
#include <algorithm>
#define TEXT(x) x
typedef char TCHAR; constexpr double UE_PI=3.14159265358979;
struct FString:std::string{using std::string::string;FString(){}FString(const std::string&s):std::string(s){}FString(const TCHAR*s):std::string(s){}const TCHAR*operator*()const{return c_str();}static FString FromInt(int i){return std::to_string(i);}};
inline FString operator+(const FString&a,const FString&b){return std::string(a)+std::string(b);}
struct FRotator;struct FVector2D{double X=0,Y=0;static const FVector2D ZeroVector;double Size()const{return std::sqrt(X*X+Y*Y);}};
struct FVector{double X=0,Y=0,Z=0;FVector(){}FVector(double x,double y,double z):X(x),Y(y),Z(z){}static const FVector ZeroVector;
FVector operator+(FVector b)const{return{X+b.X,Y+b.Y,Z+b.Z};}FVector operator-(FVector b)const{return{X-b.X,Y-b.Y,Z-b.Z};}FVector operator*(double s)const{return{X*s,Y*s,Z*s};}
double Dot(FVector b)const{return X*b.X+Y*b.Y+Z*b.Z;}double Size()const{return std::sqrt(Dot(*this));}double Size2D()const{return std::sqrt(X*X+Y*Y);}inline FRotator Rotation()const;};
const FVector FVector::ZeroVector;const FVector2D FVector2D::ZeroVector;
struct FRotator{double P=0,Y=0,R=0;static const FRotator ZeroRotator;FVector Vector()const{return{std::cos(P)*std::cos(Y),std::cos(P)*std::sin(Y),std::sin(P)};}};const FRotator FRotator::ZeroRotator;
FRotator FVector::Rotation()const{return{std::atan2(Z,Size2D()),std::atan2(Y,X),0};}
struct FMath{template<class T>static T Max(T a,T b){return a>b?a:b;}template<class T>static T Min(T a,T b){return a<b?a:b;}template<class T>static T Clamp(T v,T a,T b){return Min(Max(v,a),b);}
template<class T>static T Abs(T a){return a<0?-a:a;}static double Sign(double a){return a>0?1:a<0?-1:0;}static double Sin(double a){return std::sin(a);}static double Cos(double a){return std::cos(a);}
static FVector VInterpTo(FVector a,FVector b,float d,float s){return a+(b-a)*Clamp(double(d*s),0.,1.);}static FVector Lerp(FVector a,FVector b,double k){return a+(b-a)*k;}};
struct FAudio{void SetTrial(bool){}};
#include "SteamShot.h"
#include "SteamMove.h"
#include "BakerVoice.h"
#define UE_ARRAY_COUNT(A) int(sizeof(A)/sizeof(A[0]))
struct ATidePawn;bool TorridSteamVoice(const ATidePawn*,int){return false;}
bool TorridSteamClouds(const ATidePawn*,int){return false;}
'''
MAIN = r'''
struct ATidePawn{FBellRun Bell;FVector Position{-1345,0,167};FRotator View;FVector2D Momentum;FAudio Sounding,*Sound=&Sounding;bool bTest=true;std::map<std::string,int>Heard;
bool ShotWall(const FVector&A,const FVector&B,FVector&At,FVector&Face){/*a wall 12 m ahead of the player*/double T=(-145-A.X)/(B.X-A.X);if(!(T>=0&&T<=1))return false;At=A+(B-A)*T;Face=FVector(-1,0,0);return true;}
bool Has(const TCHAR*){return false;}void BellSound(const TCHAR*K,const FVector* =nullptr){++Heard[K];}void BellStep(float,int,bool);};
STEP
int main(){for(int Workshop=0;Workshop<4;Workshop++)for(int Weapon=0;Weapon<5;Weapon++){ATidePawn P;P.Bell.Active=true;P.Bell.Workshop=Workshop;int Low=9,I=0;
for(;I<2000&&!P.Bell.Result;I++){for(auto&M:P.Bell.Moths)if(M.Health>0){P.View=(M.At-P.Position).Rotation();break;}P.BellStep(.033f,Chimes::Pick(Weapon),true);Low=std::min(Low,Weapon?P.Bell.Drum:P.Bell.Clip);}
int Shots=0;for(auto&H:P.Heard)if(H.first.rfind(Weapon?"CapstanShot":"LacquerShot",0)==0)Shots+=H.second;
printf("{\"workshop\":%d,\"weapon\":%d,\"result\":%d,\"kills\":%d,\"seconds\":%.1f,\"life\":%.0f,\"shots\":%d,\"reloads\":%d,\"low\":%d}\n",Workshop,Weapon,P.Bell.Result,P.Bell.Kills,I*.033,P.Bell.Life,Shots,P.Heard[Weapon?"CapstanReload":"LacquerReload"],Low);}
ATidePawn P;auto&B=P.Bell;B.Active=true;P.View.Y=3.1;auto Run=[&](int N,int C,bool S){for(int I=0;I<N;I++)P.BellStep(.03f,C,S);};bool Ok=true;auto Check=[&](const char*W,bool V){if(!V){printf("FAIL %s\n",W);Ok=false;}};
Run(30,0,false);Run(1,0,true);Check("first shot",B.Clip==5&&P.Heard["LacquerShot1"]==1);Run(1,0,true);Check("rate of fire",B.Clip==5);
Run(9,0,false);Run(1,10,false);Check("reload starts",B.Load>2&&B.Clip==5);Run(10,0,true);Check("no fire while loading",B.Clip==5);Run(1,2,false);Check("changing weapon stops it",B.Load==0&&B.Clip==5&&B.Weapon==1);
Run(20,1,false);Run(1,10,false);Run(80,0,false);Check("reload fills",B.Clip==6&&B.Load==0&&P.Heard["LacquerReload"]==2);
for(int I=0;I<200;I++){if(!B.Clip)break;Run(1,0,true);}
Run(10,0,true);Check("six shots, then the dry click",B.Clip==0&&P.Heard["LacquerShot6"]==1&&P.Heard["LacquerDry"]==1&&B.Load>0);
Run(1,11,false);Run(24,0,false);Check("the Capstan has its own load",B.Weapon==4&&B.Clip==0&&B.Drum==20);
for(int I=0;I<400;I++){if(!B.Drum)break;Run(1,0,true);}Check("twenty shots, five barrels in turn",P.Heard["CapstanShot1"]==4&&P.Heard["CapstanShot5"]==4);Run(8,0,true);Check("then its dry click",B.Drum==0&&P.Heard["CapstanDry"]==1&&B.Load>0);
Run(100,0,false);Check("and a full hopper",B.Drum==20&&B.Load==0&&B.Clip==0);Run(1,1,false);Run(24,0,false);Check("which does not fill the pistol",B.Clip==0||B.Load>0);
B.Life=50;Run(1,8,false);Check("a drink stops the reload",B.Load==0&&B.Drink>0);B.Paused=true;Run(5,10,true);Check("pause",B.Load==0&&B.Clip==0);
// The street: twelve cicadas that cross at 5 m/s, 11 m out. The player keeps the crosshair near one, as a hand on a mouse would.
for(int Gun=0;Gun<2;Gun++){ATidePawn Q;auto&S=Q.Bell;S.Active=S.Street=S.Practice=true;S.Next=0;double T=0;for(int I=0;I<12;I++)S.Cicadas[I].Health=I<2?90:25;
auto Tick=[&](int C,bool Fire,double Off){T+=1/60.;for(int I=0;I<12;I++){auto&M=S.Cicadas[I];FVector At(-1345+1100,(I-5.5)*60+400*std::sin(T*1.25+I*.1),340+30*std::sin(T*2+I));M.Was=M.Up?M.At:At;M.At=At;M.Go=(At-M.Was)*60;M.Radius=9;M.Up=M.Health>0;M.Fell=false;}
for(auto&M:S.Cicadas)if(M.Up){Q.View=(M.At-Q.Position).Rotation();Q.View.Y+=Off;break;}
Q.BellStep(1/60.f,C,Fire);};
Tick(Gun?11:1,false,0);for(int I=0;I<30;I++)Tick(0,false,0);const int Before=S.Serial;for(int I=0;I<360;I++)Tick(0,true,.008);
printf("{\"street\":%d,\"shots\":%d,\"strikes\":%d,\"down\":%d}\n",Gun*4,S.Serial-Before,S.Struck,S.Kills);
Check("cicadas can be hit",S.Kills>=(Gun?5:4)&&S.Result==0&&S.Life==100&&S.Wave==0);
const int K=S.Kills;for(int I=0;I<240;I++)Tick(0,I%30==0,.12);Check("a shot well off the mark misses",S.Kills<=K+1);
Tick(2,false,0);Tick(6,false,0);Check("only the two guns, no spells",(S.Weapon==0||S.Weapon==4)&&S.Cast==0);}
return Ok?0:1;}
'''


def build(folder):
    read = lambda n: (ROOT / 'Source/Torrid' / n).read_text(encoding='utf-8').replace('\r', '')
    head, bell = read('Tide.h'), read('NinthBell.cpp'); types = head[head.index('struct FBellMoth'):head.index('UCLASS()', head.index('struct FBellMoth'))]
    chimes = bell[bell.index('namespace Chimes'):]; chimes = chimes[:chimes.index('\n}\n') + 3]; chimes = re.sub(r"    // The steam guns' own cues.*?\n    }\n", '    FString Cue(const FString& Name,const TCHAR*){return Name;}\n', chimes, flags=re.S)
    step = bell[bell.index('void ATidePawn::BellStep'):bell.index('void ATidePawn::BellRender')]
    cpp = Path(folder, 'trial.cpp'); cpp.write_text(SHIM + types + chimes + MAIN.replace('STEP', step), encoding='utf-8')
    exe = Path(folder, 'trial'); subprocess.run([shutil.which('g++') or shutil.which('clang++'), '-std=c++17', '-O1', '-Wall', '-Wno-unused', '-I', str(ROOT / 'Source/Torrid'), str(cpp), '-o', str(exe)], check=True); return exe


def play():
    with tempfile.TemporaryDirectory() as t:
        r = subprocess.run([str(build(t))], capture_output=True, text=True); lines = r.stdout.splitlines()
        rows = [json.loads(x) for x in lines if x[0] == '{']
        return [x for x in rows if 'street' not in x], [x for x in lines if x[0] != '{'], r.returncode


if __name__ == '__main__':
    rows, faults, code = play()
    for r in rows: print(r)
    print('\n'.join(faults) or 'rules hold'); sys.exit(code)

"""Exercise the C++ two-link solve outside UE, then optionally check a captured replay.

python -B Tools/test_player_ground.py [Saved/Logs/MyReplay.log ...]
Uses project's Windows SDK. Compiles just KneeTarget against a compact vector shim.
"""
from pathlib import Path
import re, subprocess, sys, tempfile
R=Path(__file__).resolve().parents[1]

SHIM=r"""
#include <cmath>
#include <cstdio>
#include <algorithm>
struct FVector{
    double X,Y,Z;
    FVector(double x,double y,double z):X(x),Y(y),Z(z){}
    FVector operator+(FVector b)const{return {X+b.X,Y+b.Y,Z+b.Z};}
    FVector operator-(FVector b)const{return {X-b.X,Y-b.Y,Z-b.Z};}
    FVector operator*(double k)const{return {k*X,k*Y,k*Z};}
    static double DotProduct(FVector a,FVector b){return a.X*b.X+a.Y*b.Y+a.Z*b.Z;}
    double SizeSquared()const{return DotProduct(*this,*this);}
    double Size()const{return std::sqrt(SizeSquared());}
    FVector GetSafeNormal(double t=1.e-8,FVector f=FVector(0,0,0))const{return SizeSquared()<t?f:*this*(1./Size());}
};
struct FMath{
    static double Min(double x,double y){return std::min(x,y);}
    static double Max(double x,double y){return std::max(x,y);}
    static double Abs(double x){return std::abs(x);}
    static double Sqrt(double x){return std::sqrt(x);}
    static double Clamp(double x,double a,double b){return std::clamp(x,a,b);}
};
"""

TEST=r"""
int main(){
    double worst=0,rest=0,clamped=0;
    int count=0;
    for(double side : {-1.,1.}){
        FVector upper(side,2,-42),lower(0,-2,-39);
        FVector ankle=upper+lower;
        FVector bend=KneeTarget(upper,lower,ankle);
        rest=std::max(rest,(bend-upper).Size());
        for(int yaw=-30;yaw<=30;yaw+=5){
            double a=yaw*.01745329252;
            FVector pole(sin(a),cos(a),0.);
            for(double swing : {-30.,-10.,0.,12.,45.,75.}){
                double b=swing*.01745329252;
                FVector u=pole*(upper.Size()*sin(b))+FVector(0,0,-upper.Size()*cos(b));
                FVector v=pole*(-lower.Size()*.3)+FVector(0,0,-lower.Size()*std::sqrt(.91));
                for(double lift : {-14.,-5.,0.,.5,3.,9.,14.,18.})
                for(double drift : {-3.5,0.,3.5}){
                    FVector wanted=u+v+FVector(drift,0,lift);
                    FVector solved=wanted;
                    FVector knee=KneeTarget(u,v,solved);
                    double error=std::max(std::abs(knee.Size()-u.Size()),std::abs((solved-knee).Size()-v.Size()));
                    if(!std::isfinite(error)||error>1.e-7)return 1;
                    worst=std::max(worst,error);
                    clamped=std::max(clamped,(solved-wanted).Size());
                    ++count;
                }
            }
        }
        for(FVector goal : {FVector(0,0,0),FVector(0.,0.,-500.),FVector(0.,1.,0.),FVector(20.,80.,0.)}){
            FVector knee=KneeTarget(upper,lower,goal);
            if(!std::isfinite(knee.Size())||std::abs(knee.Size()-upper.Size())>1.e-7||std::abs((goal-knee).Size()-lower.Size())>1.e-7)return 2;
            ++count;
        }
    }
    if(rest>1.e-7||clamped<1.)return 3;
    std::printf("PASS %d target cases, maximum length error %.4g cm, neutral knee drift %.4g cm\n",count,worst,rest);
}
"""

def check_knee():
    src=(R/'Source/Torrid/PlayerGround.inl').read_text(encoding='utf-8-sig')
    kernel=src[src.index('    static FVector KneeTarget'):src.index('    void Solve(')]
    sdk=R/'.deps/sdk/c'
    vs=next((R/'.deps/AutoSDK/HostWin64/Win64/VS2026').glob('*/bin/Hostx64/x64/cl.exe'))
    vc=vs.parents[3]
    kit=next((sdk/'Lib').glob('10.*')).name
    with tempfile.TemporaryDirectory(dir=R/'Saved',prefix='ground-') as temp:
        d=Path(temp)
        (d/'knee.cpp').write_text(SHIM+kernel+TEST)
        args=[str(vs),'/nologo','/std:c++17','/O2','/EHsc','/MT','/I'+str(vc/'include')]
        args.extend('/I'+str(sdk/'Include'/kit/k) for k in ('ucrt','um','shared'))
        args.extend(['knee.cpp','/link','/LIBPATH:'+str(vc/'lib/x64')])
        args.extend('/LIBPATH:'+str(sdk/'Lib'/kit/k/'x64') for k in ('ucrt','um'))
        subprocess.run(args,cwd=d,check=True)
        subprocess.run([str(d/'knee.exe')],cwd=d,check=True)

def replay(path):
    src=Path(path).read_text(errors='replace')
    out=re.findall(r'GROUND sample (\d+) pelvis ([-.\d]+) feet ([-.\d]+) ([-.\d]+) load ([.\d]+) ([.\d]+) residual ([.\d]+) ([.\d]+)',src)
    assert out, 'No samples. Run with -RiggerFilm or -GroundQA on a Weave character.'
    values=[tuple(map(float,row)) for row in out]
    for index,p,a,b,x,y,ea,eb in values:
        assert -16<=p<=11 and -16<=a<=18 and -16<=b<=18
        assert 0<=x<=1 and 0<=y<=1
        assert max(ea,eb)<2.,(index,ea,eb)
    print('PASS',path,len(values),'samples, max residual (cm)',max(max(x[-2:]) for x in values),
          'largest correction (cm)',max(max(abs(x[2]),abs(x[3])) for x in values))

if __name__=='__main__':
    check_knee()
    for file in sys.argv[1:]:replay(file)


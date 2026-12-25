"""Check the crosshairs outside Unreal: VeySight.h alone, and its drawing as triangles.
With --picture FILE.png it also draws every state of all three, on dark and on light (needs numpy and Pillow)."""
from pathlib import Path
import subprocess,sys,tempfile
R=Path(__file__).resolve().parents[1]

CODE=r'''
#include "VeySight.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#define CHECK(x) do{if(!(x)){std::printf("FAILED line %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
using namespace VeySight;
struct FTri{FDot V[3];};
static std::vector<FTri> Tris(const FSight& S,double Pixel=1/1.2)
{
    std::vector<FTri> T;S.Draw(Pixel,[&](const FDot& A,const FDot& B,const FDot& C){T.push_back({{A,B,C}});});return T;
}
static double Size(const FTri& T){const FDot* V=T.V;return .5*std::fabs((V[1].X-V[0].X)*(V[2].Y-V[0].Y)-(V[2].X-V[0].X)*(V[1].Y-V[0].Y))*(V[0].A+V[1].A+V[2].A)/3;}
// How much ink is on the screen that leans to one colour. The palette's own names, by hue.
enum EHue{Dark,Grey,Blue,Leaf,Sun,Red};
static EHue Hue(FTint C)
{
    const double Hi=std::fmax(C.R,std::fmax(C.G,C.B)),Lo=std::fmin(C.R,std::fmin(C.G,C.B));
    if(Hi<.1)return Dark;
    if(Hi-Lo<.28*Hi)return Grey;
    return C.R>=C.G?C.G<.5*C.R?Red:Sun:C.B>.8*C.G?Blue:Leaf;
}
static double Amount(const FSight& S,EHue H){double A=0;for(auto& T:Tris(S))if(Hue(T.V[1].Ink)==H)A+=Size(T);return A;}
static FInput Gun(EHeld H=EHeld::Lacquer){FInput I;I.Held=H;return I;}
static void Run(FSight& S,const FInput& I,double Seconds,int Rate=60){for(int F=0;F<int(Seconds*Rate+.5);++F)S.Step(1./Rate,I);}
static void Sane(const FSight& S)
{
    const auto All=Tris(S);CHECK(All.size()<FSight::MostTriangles);
    for(auto& T:All)for(auto& D:T.V)
    {
        CHECK(std::isfinite(D.X)&&std::isfinite(D.Y)&&std::isfinite(D.A)&&D.A>=0&&D.A<=1.0001&&std::hypot(D.X,D.Y)<50);
        for(float C:{D.Ink.R,D.Ink.G,D.Ink.B})CHECK(C>=0&&C<=1);
    }
    FMarks M;S.Marks(M);CHECK(M.N<FMarks::Most-1); // none was dropped
}
static FSight State(const char* Name,EKind Kind=EKind::Drop)
{
    FSight S;S.Kind=Kind;FInput I=Gun();auto Is=[&](const char* N){return !std::strcmp(Name,N);};
    if(Is("capstan"))I.Held=EHeld::Capstan;
    if(Is("blade"))I.Held=EHeld::Blade;
    if(Is("none")||Is("use"))I.Held=EHeld::None;
    if(Is("half"))I.Ammo=.5;
    if(Is("empty")||Is("dry"))I.Ammo=0;
    I.Use=Is("use");I.Calm=Is("use");I.Focus=Is("target")||Is("hit")||Is("kill")||Is("shot");
    if(Is("move")){I.Speed=1;I.Turn=.6;}
    Run(S,I,2);
    double Wait=0;
    if(Is("shot")){I.Shot=.2;I.Ammo=.84;Wait=.05;}
    if(Is("hit")){I.Hit=.15;Wait=.1;}
    if(Is("kill")){I.Hit=.15;I.Kills=1;Wait=.13;}
    if(Is("dry")){I.Dry=1;Wait=.1;}
    if(Is("reload")){for(int F=0;F<48;++F){I.Reload=F/60.;S.Step(1/60.,I);}}
    if(Wait)Run(S,I,Wait);
    return S;
}
int main(int N,char** A)
{
    if(N>3) // the triangles of one state
    {
        const FSight S=State(A[3],EKind(std::atoi(A[2])));
        for(auto& T:Tris(S,std::atof(A[1]))){for(auto& D:T.V)std::printf("%.4f %.4f %.4f %.4f %.4f %.4f ",D.X,D.Y,D.Ink.R,D.Ink.G,D.Ink.B,D.A);std::puts("");}
        return 0;
    }
    for(EKind Kind:{EKind::Drop,EKind::Water,EKind::Mended})
    {
        // Every gun, state and frame rate gives finite triangles close to the middle.
        for(int Rate:{15,60,144})for(int H=0;H<4;++H)
        {
            FSight S;S.Kind=Kind;FInput I=Gun(EHeld(H));
            for(int F=0;F<Rate*12;++F)
            {
                const double T=double(F)/Rate;
                I.Ammo=1-std::fmod(T,3)/3;I.Reload=std::fmod(T,4)>3?std::fmod(T,1):-1;I.Focus=std::fmod(T,1.3)>.6;I.Use=std::fmod(T,5)>3.5;I.Calm=std::fmod(T,7)>5;
                I.Speed=std::fmod(T,2);I.Turn=3*std::sin(T*2.2);
                I.Shot=std::fmod(T,.2)<1./Rate?.2:I.Shot-1./Rate;I.Hit=std::fmod(T,.6)<1./Rate?.15:0;I.Kills=int(T/1.7);I.Dry=std::fmod(T,2.3)>2.2;
                S.Step(1./Rate,I);Sane(S);
            }
        }
        // The point stays at 0,0 whatever happens, so the mark never lies about where a shot goes, and nothing else covers it.
        for(const char* K:{"full","move","shot","hit","kill","reload","blade","capstan","empty","dry","use"})
        {
            FMarks M;State(K,Kind).Marks(M);const FPath& P=M.All[0].Path;double X=0,Y=0;
            for(int I=0;I<P.N;++I){X+=P.X[I]/P.N;Y+=P.Y[I]/P.N;}
            CHECK(M.All[0].Width==0&&std::hypot(X,Y)<1e-9);
            for(int J=1;J<M.N;++J)for(int I=0;I<M.All[J].Path.N;++I)CHECK(std::hypot(M.All[J].Path.X[I],M.All[J].Path.Y[I])>2.4);
        }
        // What is left in the gun shows as less ink, down to none of it.
        {
            double Last=1e9;
            for(int Left=6;Left>=0;--Left){FSight S;S.Kind=Kind;FInput I=Gun();I.Focus=true;I.Ammo=Left/6.;Run(S,I,1.2);
                double Now=0;for(auto& T:Tris(S)){const FTint C=T.V[1].Ink;const double Hi=std::fmax(C.R,std::fmax(C.G,C.B));if(Hi>(Hue(C)==Grey?.72:.45))Now+=Size(T);} // the lit parts, not the empty places
                if(Now>=Last-1)std::printf("design %d, %d left: %.1f after %.1f\n",int(Kind),Left,Now,Last);
                CHECK(Now<Last-1);Last=Now;}
        }
        // Each message has a shape of its own.
        CHECK(Amount(State("hit",Kind),Sun)>Amount(State("target",Kind),Sun)+3);
        CHECK(Amount(State("kill",Kind),Sun)>Amount(State("hit",Kind),Sun)+20);
        CHECK(Amount(State("dry",Kind),Red)>20&&Amount(State("empty",Kind),Red)==0);
        CHECK(Amount(State("capstan",Kind),Red)==0);
        // The gun's own colour promises a hit: on the last shot too, never for a low gun aimed at nothing, never for an empty one.
        for(double Left:{1/6.,0.})
        {
            FSight S,T;S.Kind=T.Kind=Kind;FInput I=Gun();I.Ammo=Left;Run(S,I,1.2);I.Focus=true;Run(T,I,1.2);
            const double Rest=Amount(S,Blue),On=Amount(T,Blue);
            CHECK(Rest<=Amount(State("full",Kind),Blue)+1);
            CHECK(Left>0?T.Aim.X>.9&&On>Rest+3:T.Aim.X<.01&&std::fabs(On-Rest)<1);
        }
        {FSight S;S.Kind=Kind;FInput I=Gun(EHeld::Capstan);I.Focus=true;Run(S,I,1);CHECK(Amount(S,Leaf)>20&&Amount(S,Blue)<Amount(State("target",Kind),Blue)-15);}
        // Calm: nothing at all, until something can be used.
        {
            FSight S;S.Kind=Kind;FInput I;I.Calm=true;Run(S,I,.1);CHECK(Tris(S).empty());
            I.Use=true;Run(S,I,.5);CHECK(Amount(S,Sun)>15);
            I.Use=false;Run(S,I,1);CHECK(Tris(S).empty());
        }
    }
    // Reactions come from a countdown going up, once each, and never from what happened before the sight was up.
    {
        FSight S;FInput I=Gun();I.Shot=.2;I.Hit=.1;I.Kills=5;S.Step(1/60.,I);CHECK(S.Shot>1&&S.Hit>1&&S.Kill>1);
        I.Shot=.1;I.Hit=0;S.Step(1/60.,I);CHECK(S.Shot>1);
        I.Shot=.2;S.Step(1/60.,I);CHECK(S.Shot==0&&S.Hit>1);
        I.Shot=.19;I.Hit=.15;S.Step(1/60.,I);CHECK(S.Shot>0&&S.Hit==0&&S.Kill>1);
        I.Kills=6;S.Step(1/60.,I);CHECK(S.Kill==0);
        I.Kills=0;S.Step(1/60.,I);CHECK(S.Kill>0); // a new round
        I.Held=EHeld::Capstan;I.Shot=.3;S.Step(1/60.,I);CHECK(S.Shot>1&&S.Kill>1); // another gun starts clean
    }
    // No promise of a hit while loading, and one sign when the gun is full again.
    {
        FSight S;FInput I=Gun();I.Focus=true;I.Reload=.3;I.Ammo=0;Run(S,I,1);CHECK(S.Aim.X<.01&&S.Ready>1);
        I.Reload=-1;I.Ammo=1;S.Step(1/60.,I);CHECK(S.Ready==0);
        I.Reload=.5;S.Step(1/60.,I);I.Reload=-1;I.Ammo=.3;S.Step(1/60.,I);CHECK(S.Ready>0); // broken off
    }
    // The motion is the same at any frame rate.
    {
        double At[3];int K=0;
        for(int Rate:{30,60,120}){FSight S;FInput I=Gun();Run(S,I,.1,Rate);I.Turn=1;Run(S,I,.2,Rate);At[K++]=S.Swing.X;}
        CHECK(std::fabs(At[0]-At[1])<.01&&std::fabs(At[1]-At[2])<.01&&At[1]>.2);
    }
    // A turn to the right leaves the drop behind, on the left.
    {FSight S;FInput I=Gun();I.Turn=1;Run(S,I,.3);double X=0,W=0;for(auto& T:Tris(S))if(Hue(T.V[1].Ink)==Blue){X+=Size(T)*(T.V[0].X+T.V[1].X+T.V[2].X)/3;W+=Size(T);}CHECK(X/W<-3);}
    std::puts("crosshairs ok");
}
'''

STATES=['full','half','empty','dry','target','shot','hit','kill','reload','move','capstan','blade','none','use']

def build(folder):
    exe=Path(folder)/'sight'
    (Path(folder)/'sight.cpp').write_text(CODE)
    subprocess.run(['clang++','-std=c++20','-O1','-Wall','-Wextra','-Wshadow-all','-Werror','-I',str(R/'Source'/'Torrid'),
        str(Path(folder)/'sight.cpp'),'-o',str(exe)],check=True)
    return exe

def paint(lines,image,cx,cy,scale):
    """Draw triangles the way the canvas does: in order, no smoothing, one sample in the middle of a pixel."""
    import numpy as np
    for line in lines:
        v=np.array(line.split(),float).reshape(3,6)
        x=v[:,0]*scale+cx;y=v[:,1]*scale+cy
        area=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
        if abs(area)<1e-9:continue
        x0,x1=max(0,int(x.min())),min(image.shape[1],int(x.max())+2)
        y0,y1=max(0,int(y.min())),min(image.shape[0],int(y.max())+2)
        if x1<=x0 or y1<=y0:continue # off the picture
        gx,gy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
        a=((x[1]-gx)*(y[2]-gy)-(x[2]-gx)*(y[1]-gy))/area
        b=((x[2]-gx)*(y[0]-gy)-(x[0]-gx)*(y[2]-gy))/area
        c=1-a-b
        # Half-open edges, so that two triangles never both paint the seam between them.
        s=1 if area>0 else -1
        def edge(w,i,j):
            dx,dy=(x[j]-x[i])*s,(y[j]-y[i])*s
            return (w>1e-9)|((np.abs(w)<=1e-9)&((dy<0)|((dy==0)&(dx>0))))
        inside=edge(a,1,2)&edge(b,2,0)&edge(c,0,1)
        w=np.stack([a,b,c],-1)@v[:,2:];alpha=(w[...,3]*inside)[...,None]
        part=image[y0:y1,x0:x1]
        part[:]=part*(1-alpha)+w[...,:3]*255*alpha

def picture(exe,out):
    import numpy as np
    from PIL import Image
    from concurrent.futures import ThreadPoolExecutor
    def cell(job):
        kind,ground,name=job;image=np.full((210,210,3),ground,float)
        paint(subprocess.run([exe,str(1/3.6),str(kind),name],check=True,capture_output=True,text=True).stdout.splitlines(),image,105,88,3.6)
        return image
    jobs=[(k,g,n) for k in range(3) for g in((24,30,34),(214,220,222)) for n in STATES]
    with ThreadPoolExecutor() as pool:cells=list(pool.map(cell,jobs))
    n=len(STATES)
    Image.fromarray(np.vstack([np.hstack(cells[i:i+n]) for i in range(0,len(cells),n)]).round().clip(0,255).astype('uint8')).save(out)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        exe=build(folder)
        subprocess.run([exe],check=True)
        if '--picture' in sys.argv:picture(exe,sys.argv[sys.argv.index('--picture')+1])

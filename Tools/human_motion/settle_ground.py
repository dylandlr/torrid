"""PlayerGround.inl itself, with SettleSteps.h, run outside Unreal on Oakum's own bones: do his boots slide when he sets off
and stops, do they float, does the body jump?    python settle_ground.py RIG.npz WALK.npz STAND.npz
Small stand-ins take the place of Unreal's types (needs g++). `Now` is the same file without SettleSteps. The few lines of
Travel in PlayerRigger.inl that move the body are copied here; keep them the same. `Now` has no mark for a boot on the
ground, so any boot within .5 cm of the floor counts, heel and toe roll included: its slide is not comparable with `steps`,
use settle_steps.py for that. On a kerb the side of a boot's
sole may pass through the edge, which shows as sinking, in both."""
import subprocess,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Q
SRC=Path(__file__).resolve().parents[2]/'Source/Torrid';LENGTH=161.
FIXTURE=r'''
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>
using int32=int;using TCHAR=char;using FName=std::string;
#define TEXT(s) s
#define UE_LOG(...) ((void)0)
constexpr int INDEX_NONE=-1;
struct FCommandLine{static const char* Get(){return "";}};
struct FParse{static bool Param(const char*,const char*){return false;}};
struct FMath
{
    static double Sqrt(double V){return std::sqrt(V);}static double Exp(double V){return std::exp(V);}static double Abs(double V){return std::fabs(V);}
    static double Fmod(double A,double B){return std::fmod(A,B);}static double DegreesToRadians(double A){return A*M_PI/180.;}
    template<class A,class B>static double Min(A X,B Y){return X<Y?X:Y;}template<class A,class B>static double Max(A X,B Y){return X>Y?X:Y;}
    static double Clamp(double V,double A,double B){return V<A?A:V>B?B:V;}
    template<class V>static V Lerp(const V& A,const V& B,double T){return A+(B-A)*T;}
    static double SmoothStep(double A,double B,double X){if(X<A)return 0;if(X>=B)return 1;X=(X-A)/(B-A);return X*X*(3-2*X);}
    static double FInterpTo(double C,double T,double Dt,double S){const double D=T-C;if(D*D<1.e-8)return T;return C+D*Clamp(Dt*S,0,1);}
};
struct FVector
{
    double X=NAN,Y=NAN,Z=NAN;static const FVector ZeroVector;FVector()=default;FVector(double x,double y,double z):X(x),Y(y),Z(z){}
    static double DotProduct(const FVector& A,const FVector& B){return A.X*B.X+A.Y*B.Y+A.Z*B.Z;}
    static FVector CrossProduct(const FVector& A,const FVector& B){return {A.Y*B.Z-A.Z*B.Y,A.Z*B.X-A.X*B.Z,A.X*B.Y-A.Y*B.X};}
    FVector operator+(const FVector& B)const{return {X+B.X,Y+B.Y,Z+B.Z};}FVector operator-(const FVector& B)const{return {X-B.X,Y-B.Y,Z-B.Z};}
    FVector operator*(double S)const{return {X*S,Y*S,Z*S};}FVector& operator+=(const FVector& B){return *this=*this+B;}
    double SizeSquared()const{return DotProduct(*this,*this);}double Size()const{return std::sqrt(SizeSquared());}double SizeSquared2D()const{return X*X+Y*Y;}
    FVector GetSafeNormal(double T=1e-8,const FVector& D=FVector(0,0,0))const{const double L=SizeSquared();return L>T?*this*(1./std::sqrt(L)):D;}
    FVector GetClampedToMaxSize(double M)const{const double L=Size();return L>M?*this*(M/L):*this;}
};
const FVector FVector::ZeroVector(0,0,0);
struct FQuat
{
    double X=NAN,Y=NAN,Z=NAN,W=NAN;static const FQuat Identity;FQuat()=default;FQuat(double x,double y,double z,double w):X(x),Y(y),Z(z),W(w){}
    FQuat(const FVector& A,double T){const double S=std::sin(.5*T);X=A.X*S;Y=A.Y*S;Z=A.Z*S;W=std::cos(.5*T);}
    FQuat operator*(const FQuat& B)const{return {W*B.X+X*B.W+Y*B.Z-Z*B.Y,W*B.Y-X*B.Z+Y*B.W+Z*B.X,W*B.Z+X*B.Y-Y*B.X+Z*B.W,W*B.W-X*B.X-Y*B.Y-Z*B.Z};}
    FQuat Inverse()const{return {-X,-Y,-Z,W};}bool ContainsNaN()const{return !std::isfinite(X+Y+Z+W);}
    FQuat GetNormalized()const{const double L=std::sqrt(X*X+Y*Y+Z*Z+W*W);return {X/L,Y/L,Z/L,W/L};}
    FVector RotateVector(const FVector& V)const{const FVector A(X,Y,Z),T=FVector::CrossProduct(A,V)*2.;return V+T*W+FVector::CrossProduct(A,T);}
    static FQuat Slerp(const FQuat& A,const FQuat& B,double T)
    {
        double C=A.X*B.X+A.Y*B.Y+A.Z*B.Z+A.W*B.W,S=C<0?-1:1;C=std::fabs(C);double P=1-T,R=T;
        if(C<.9999){const double O=std::acos(C),I=1/std::sin(O);P=std::sin((1-T)*O)*I;R=std::sin(T*O)*I;}R*=S;
        return FQuat(A.X*P+B.X*R,A.Y*P+B.Y*R,A.Z*P+B.Z*R,A.W*P+B.W*R).GetNormalized();
    }
    static FQuat FindBetweenVectors(const FVector& A,const FVector& B){const double N=std::sqrt(A.SizeSquared()*B.SizeSquared());const FVector C=FVector::CrossProduct(A,B);return FQuat(C.X,C.Y,C.Z,N+FVector::DotProduct(A,B)).GetNormalized();}
    static FQuat FindBetweenNormals(const FVector& A,const FVector& B){return FindBetweenVectors(A,B);}
};
const FQuat FQuat::Identity(0,0,0,1);
struct FTransform
{
    FQuat Q;FVector T;FQuat GetRotation()const{return Q;}FVector GetTranslation()const{return T;}
    void SetRotation(const FQuat& V){Q=V;}void AddToTranslation(const FVector& V){T+=V;}
    FTransform operator*(const FTransform& B)const{return {(B.Q*Q).GetNormalized(),B.Q.RotateVector(T)+B.T};}
    FTransform& operator*=(const FTransform& B){return *this=*this*B;}
    FVector TransformPosition(const FVector& V)const{return Q.RotateVector(V)+T;}
    FVector InverseTransformPosition(const FVector& V)const{return Q.Inverse().RotateVector(V-T);}
    FVector InverseTransformVector(const FVector& V)const{return Q.Inverse().RotateVector(V);}
    FVector InverseTransformVectorNoScale(const FVector& V)const{return InverseTransformVector(V);}
    static FTransform Mix(const FTransform& A,const FTransform& B,double F)
    {
        const double S=A.Q.X*B.Q.X+A.Q.Y*B.Q.Y+A.Q.Z*B.Q.Z+A.Q.W*B.Q.W<0?-F:F,P=1-F;
        return {FQuat(A.Q.X*P+B.Q.X*S,A.Q.Y*P+B.Q.Y*S,A.Q.Z*P+B.Q.Z*S,A.Q.W*P+B.Q.W*S).GetNormalized(),A.T*P+B.T*F};
    }
};
template<class V>struct TArray:std::vector<V>{int32 Num()const{return int32(this->size());}void Add(const V& X){this->push_back(X);}};
struct FReferenceSkeleton
{
    TArray<FName> Names;TArray<int32> Parents;TArray<FTransform> Pose;
    int32 GetNum()const{return Pose.Num();}int32 GetParentIndex(int32 I)const{return Parents[I];}
    int32 FindBoneIndex(const FName& N)const{for(int32 I=0;I<Names.Num();++I)if(Names[I]==N)return I;return -1;}
    const TArray<FTransform>& GetRefBonePose()const{return Pose;}
};
struct FAsset{FReferenceSkeleton Ref;const FReferenceSkeleton& GetRefSkeleton()const{return Ref;}};
struct UPoseableMeshComponent{FAsset Asset;TArray<FTransform> BoneSpaceTransforms;FTransform World;FAsset* GetSkinnedAsset(){return &Asset;}FTransform GetComponentTransform()const{return World;}};
struct ATidePawn{bool Region=true,RiggerGrounded=true;int RiggerView=1;double Kerb=1e9;double RiggerFloorZ(const FVector& V)const{return (Kerb<0)!=(V.X>std::fabs(Kerb))?14.:0.;}};
#include "SettleSteps.h"
#include "PlayerGround.inl"
static FTransform Read(){FTransform T;std::cin>>T.Q.X>>T.Q.Y>>T.Q.Z>>T.Q.W>>T.T.X>>T.T.Y>>T.T.Z;return T;}
using Clip=std::vector<TArray<FTransform>>;
static FTransform At(const Clip& C,int I,double U){const int N=int(C.size());U=(U-std::floor(U))*N;const int A=int(U)%N;return FTransform::Mix(C[A][I],C[(A+1)%N][I],U-std::floor(U));}
int main()
{
    int N,Real,Frames;double Length;std::cin>>N>>Real>>Length;UPoseableMeshComponent Mesh;ATidePawn Pawn;auto& Ref=Mesh.Asset.Ref;
    for(int I=0;I<N;++I){FName A;int P;std::cin>>A>>P;Ref.Names.Add(A);Ref.Parents.Add(P);Ref.Pose.Add(Read());}
    Clip Clips[3];for(auto& C:Clips){int K;std::cin>>K;C.resize(K);for(auto& F:C)for(int I=0;I<N;++I)F.Add(Read());}
    FPlayerGround Ground;FSettleSteps Settle;double Phase=0,Move=0,Run=0,Time=0;FVector Was(0,0,0);
    std::cin>>Phase>>Pawn.Kerb>>Frames;
    for(int F=0;F<Frames;++F)
    {
        double Dt,Heading;FVector At0(0,0,0);std::cin>>Dt>>At0.X>>At0.Y>>At0.Z>>Heading;
        FVector D=F?At0-Was:FVector(0,0,0);D.Z=0;Was=At0;Time+=Dt;const double Yaw=(Heading-90)*M_PI/180,Speed=D.Size()/Dt;FVector Base=At0;
        if(Real)
        {
            if(!F)
            {
                TArray<FTransform> Pose;for(int I=0;I<N;++I)Pose.Add(Clips[1][0][I]);
                for(int I=0;I<2;++I){const FVector V=FPlayerGround::Component(Pose,Ref,Ref.FindBoneIndex(I?"toe_R":"toe_L")).GetTranslation();Settle.Stand[I]={V.X,V.Y,V.Z};}
                Settle.Phase=Phase;Settle.Reset({Base.X,Base.Y,Base.Z},Yaw);
            }
            else Settle.Begin(Dt,{Base.X,Base.Y,Base.Z},Yaw,FMath::Lerp(Length,308.,Run),Run>.05,false,{Base.X-D.X,Base.Y-D.Y,Base.Z});
            Base=FVector(Settle.Body.X,Settle.Body.Y,Settle.Body.Z);
        }
        Move=FMath::FInterpTo(Move,FMath::SmoothStep(4,132,Real?Settle.Speed:Speed),Dt,15);
        Run=FMath::FInterpTo(Run,FMath::SmoothStep(250,540,Speed),Dt,12);
        Phase+=D.Size()/FMath::Lerp(Length,308.,Run);Phase-=std::floor(Phase);if(Real)Phase=Settle.Phase;
        Mesh.World={FQuat(FVector(0,0,1),Yaw),Base};
        Mesh.BoneSpaceTransforms.clear();
        for(int I=0;I<N;++I)Mesh.BoneSpaceTransforms.Add(FTransform::Mix(At(Clips[1],I,Time*60/Clips[1].size()),FTransform::Mix(At(Clips[0],I,Phase),At(Clips[2],I,Phase),Run),Move));
        Ground.Solve(&Pawn,&Mesh,Dt,Move,Run,Phase,!F,Real?&Settle:nullptr);
        std::printf("%.5f %.5f %.5f %.5f %.5f",Phase,Move,Ground.PelvisShift,Ground.Residual[0],Ground.Residual[1]);
        for(int I=0;I<2;++I)
        {
            const auto& S=Settle.Foot[I];std::printf(" %d %d %.5f %.5f %.5f",int(S.Down),int(S.Fell),S.Ball.X,S.Ball.Y,S.Ball.Z);
            for(int B:{Ground.Leg[I].Ankle,Ground.Leg[I].Toe,Ground.Leg[I].Knee,Ground.Pelvis})
            {const FTransform W=FPlayerGround::Component(Mesh.BoneSpaceTransforms,Ref,B)*Mesh.World;std::printf(" %.6f %.6f %.6f %.6f %.5f %.5f %.5f",W.Q.X,W.Q.Y,W.Q.Z,W.Q.W,W.T.X,W.T.Y,W.T.Z);}
        }
        std::puts("");
    }
}
'''
S=np.diag([1.,-1.,1.,1.])                                         # Unreal's import turns the armature's Y round
WANT=['root','pelvis']+[b+f for f in('_L','_R') for b in('thigh','shin','foot','toe','patella')]
def build(d):
    c=Path(d)/'t.cpp';c.write_text(FIXTURE);subprocess.run(['g++','-std=c++20','-O2','-Wall','-Werror','-I',str(SRC),str(c),'-o',f'{d}/t'],check=True);return f'{d}/t'
class Rig:
    def __init__(s,rig,walk,stand):
        n=[str(x) for x in rig['names']];s.k=[n.index(b) for b in WANT];par=[str(rig['parents'][k]) for k in s.k];s.par=[WANT.index(p) if p in WANT else -1 for p in par]
        assert all(p in WANT for p in par[1:]),par
        s.rig=rig;s.rest=S@rig['rest'][s.k].astype(float)@S;row=lambda G:'\n'.join(' '.join('%.9f'%v for v in l) for F in G for l in s.local(F))
        ref=s.local(s.rest);s.head='\n'.join('%s %d %s'%(b,p,' '.join('%.9f'%v for v in l)) for b,p,l in zip(WANT,s.par,ref))
        for M in(walk,stand,rig['A_Rigger_Sprint']):G=S@M[:-1][:,s.k].astype(float)@S;s.head+='\n%d\n'%len(G)+row(G)
        t=[];v=rig['boots']@rig['bootw'][:3,:3].T+rig['bootw'][:3,3];w=rig['boottoe']
        for f in('_L','_R'):                                      # the boot's own points, on the foot bone and on the toe bone
            q=((v[:,0]>0)==(f=='_R'))&(w.sum(1)>.98);p=np.c_[v[q],np.ones(q.sum())]@S
            t.append([p@np.linalg.inv(s.rest[WANT.index(b+f)]).T for b in('foot','toe')]+[w[q,1]/w[q].sum(1)])
        s.sole=t
    def local(s,G):
        out=[]
        for k,p in enumerate(s.par):
            L=G[k] if p<0 else np.linalg.inv(G[p])@G[k];out.append(np.r_[Q.from_matrix(L[:3,:3]).as_quat(),L[:3,3]])
        return out
    def run(s,exe,real,frames,first=0.,kerb=1e9):
        text='%d %d %f\n%s\n%f %f %d\n'%(len(WANT),real,LENGTH,s.head,first,kerb,len(frames))+'\n'.join(' '.join('%.7f'%v for v in f) for f in frames)
        r=subprocess.run([exe],input=text,capture_output=True,text=True,check=True).stdout;A=np.array([[float(v) for v in l.split()] for l in r.splitlines()]);assert np.isfinite(A).all();return A
    def low(s,A,i,kerb):
        """how far the sole is from touching the floor under it anywhere, cm, each frame; below 0 it is in the floor"""
        o=5+33*i;out=[]
        F,T=[Q.from_quat(A[:,o+5+7*j:o+9+7*j]) for j in(0,1)];p=[A[:,o+9+7*j:o+12+7*j] for j in(0,1)];a,b,w=s.sole[i];pick=np.argsort(np.minimum(a[:,2],b[:,2]))[:1500]
        for k in range(len(A)):
            q=(a[pick,:3]@F[k].as_matrix().T+p[0][k])*(1-w[pick,None])+(b[pick,:3]@T[k].as_matrix().T+p[1][k])*w[pick,None];out.append((q[:,2]-floor(q[:,0],kerb)).min())
        return np.array(out)
def floor(x,kerb):
    """a kerb of 14 cm at |kerb|: up, or down if it is negative"""
    return np.where((kerb<0)!=(x>abs(kerb)),14.,0.)
def ride(p,kerb):
    """the game eases the body's height towards the floor under it, 13 a second (BoroughVisit.inl)"""
    z=float(floor(0,kerb));out=[]
    for d,x,y,_,a in p:z+=(float(floor(x,kerb))-z)*min(1,13*d);out.append((d,x,y,z,a))
    return out
def path(go,end,dt=1/60,speed=150.,yaw=lambda t:0.,start=0.):
    x=v=0.;out=[]
    for k in range(int(end/dt)):t=k*dt;v+=(((speed(t) if callable(speed) else speed) if go(t) else 0.)-v)*min(1,13*dt);x+=v*dt;out.append((dt,x,0.,0.,yaw(t)))
    return out
def corner(angle,when,end,dt=1/60,speed=150.):
    """another key while walking: the path turns at once (13 a second), his body after it (15 a second), as in PlayerRigger.inl"""
    v=np.zeros(2);x=np.zeros(2);yaw=0.;out=[]
    for k in range(int(end/dt)):
        t=k*dt;a=np.radians(angle if t>=when else 0.);v=v+((speed if t>=.8 else 0.)*np.array([np.cos(a),np.sin(a)])-v)*min(1,13*dt);x=x+v*dt
        if np.hypot(*v)>9:yaw+=((np.degrees(np.arctan2(v[1],v[0]))-yaw+180)%360-180)*(1-np.exp(-15*dt))
        out.append((dt,x[0],x[1],0.,yaw))
    return out
def slide(A,R,down=None):
    """cm each ball travels while it is on the ground; `down` for the old way: the sole within .5 cm of the floor"""
    out=[]
    for i in(0,1):
        o=5+33*i;ball=A[:,o+16:o+18];on=A[:,o]>0 if down is None else down[i];d=np.linalg.norm(np.diff(ball,axis=0),axis=1);out.append(d[on[1:]&on[:-1]].sum())
    return out
if __name__=='__main__':
    r=Rig(*[np.load(f) if i==0 else np.load(f)['walk'] for i,f in enumerate(sys.argv[1:4])])
    with tempfile.TemporaryDirectory() as d:
        exe=build(d);jobs=[]
        for real in(0,1):
            for k in range(8):
                stop=3+k*LENGTH/150/8
                jobs+=[('set off',real,path(lambda t:t>=1,2.2),k/8,1e9),('stop',real,path(lambda t,s=stop:1<=t<s,stop+1.8),0,1e9)]+[(n,real,ride(path(lambda t:1<=t<4,5.8),q),k/8,q) for n,q in(('kerb up',250.+k*9),('kerb down',-250.-k*9),('stop, up',402.+k*7),('stop, down',-402.-k*7))]
            jobs+=[('run',real,path(lambda t:1<=t<3.5+.07*k,5.5,speed=lambda t,k=k:596. if 1.8<t<2.8+.07*k else 150.),k/8,1e9) for k in range(8)]
            jobs+=[('run, stop',real,path(lambda t:1<=t<2.5+.05*k,4.5,speed=596.),k/8,1e9) for k in range(8)]
            jobs+=[(n,real,corner(a*g*.999,3+k*LENGTH/150/8,4.6+k*LENGTH/150/8),0,1e9) for n,a in(('corner 45',45),('corner 90',90),('corner 180',180)) for g in(1,-1) for k in range(8)]
            jobs+=[('turn 90',real,path(lambda t:False,4,yaw=lambda t,g=g:g*90*min(1,max(0,(t-1)*2))),0,1e9) for g in(-1,1)]
        with ThreadPoolExecutor(4) as pool:done=list(pool.map(lambda j:(j,r.run(exe,j[1],j[2],j[3],j[4])),jobs))
    print(' '*16+'slide of both boots cm, median/worst | gap under a standing boot cm | sinks cm | short of the goal cm | hips jolt cm/frame2 | boot m/s | boot above its floor cm')
    for real in(0,1):
        for n in('set off','stop','turn 90','kerb up','kerb down','stop, up','stop, down','run','run, stop','corner 45','corner 90','corner 180'):
            q=[]
            for j,A in done:
                if j[0]!=n or j[1]!=real:continue
                low=[r.low(A,i,j[4]) for i in(0,1)];down=None if real else [l<.5 for l in low]
                on=[A[:,5+33*i]>0 if real else down[i] for i in(0,1)];s=sum(slide(A,r,down));gap=max((l[o].max() if o.any() else 0) for l,o in zip(low,on));sink=-min(l.min() for l in low)
                hips=A[:,5+30:5+33];q.append((s,gap,sink,A[:,3:5].max(),np.abs(np.diff(hips[2:,2],n=2)).max(),max(np.linalg.norm(np.diff(A[:,5+33*i+16:5+33*i+19],axis=0),axis=1).max() for i in(0,1))*.6,max(l.max() for l in low)))
            q=np.array(q);m,w=np.median(q,0),q.max(0);print(('steps ' if real else 'now ')+n.ljust(10),'%6.1f /%5.1f | %5.1f | %5.1f | %5.1f | %5.2f | %4.1f | %4.1f'%(m[0],w[0],*w[1:]))

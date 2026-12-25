"""Run PlayerBuild.inl outside Unreal against small stand-ins, on Oakum's joints and on random poses."""
from pathlib import Path
import subprocess,tempfile
import numpy as np

R=Path(__file__).resolve().parents[1]
# Unreal's conventions: A*B on quaternions applies B first; a child's scale is multiplied axis by axis by its parent's.
FIXTURE=r'''
#include <cmath>
#include <cstdio>
#include <iostream>
#include <string>
#include <vector>
using int32=int;using TCHAR=char;
#define TEXT(s) s
struct FMath{static double Sqrt(double V){return std::sqrt(V);}};
struct FVector
{
    double X=NAN,Y=NAN,Z=NAN;FVector()=default;FVector(double x,double y,double z):X(x),Y(y),Z(z){}
    static double DotProduct(const FVector& A,const FVector& B){return A.X*B.X+A.Y*B.Y+A.Z*B.Z;}
    static FVector CrossProduct(const FVector& A,const FVector& B){return {A.Y*B.Z-A.Z*B.Y,A.Z*B.X-A.X*B.Z,A.X*B.Y-A.Y*B.X};}
    FVector operator+(const FVector& B)const{return {X+B.X,Y+B.Y,Z+B.Z};}
    FVector operator-(const FVector& B)const{return {X-B.X,Y-B.Y,Z-B.Z};}
    FVector operator*(const FVector& B)const{return {X*B.X,Y*B.Y,Z*B.Z};}
    FVector operator/(const FVector& B)const{return {X/B.X,Y/B.Y,Z/B.Z};}
    FVector operator*(double S)const{return {X*S,Y*S,Z*S};}
    bool IsNearlyZero()const{return std::fabs(X)<1e-4&&std::fabs(Y)<1e-4&&std::fabs(Z)<1e-4;}
    FVector GetSafeNormal()const{const double L=std::sqrt(DotProduct(*this,*this));return L>1e-8?*this*(1./L):FVector(0,0,0);}
};
struct FQuat
{
    double X=NAN,Y=NAN,Z=NAN,W=NAN;FQuat()=default;FQuat(double x,double y,double z,double w):X(x),Y(y),Z(z),W(w){}
    FQuat(const FVector& A,double T){const double S=std::sin(.5*T);X=A.X*S;Y=A.Y*S;Z=A.Z*S;W=std::cos(.5*T);}
    FQuat operator*(const FQuat& B)const{return {W*B.X+X*B.W+Y*B.Z-Z*B.Y,W*B.Y-X*B.Z+Y*B.W+Z*B.X,W*B.Z+X*B.Y-Y*B.X+Z*B.W,W*B.W-X*B.X-Y*B.Y-Z*B.Z};}
    FQuat Inverse()const{return {-X,-Y,-Z,W};}
    FQuat GetNormalized()const{const double L=std::sqrt(X*X+Y*Y+Z*Z+W*W);return {X/L,Y/L,Z/L,W/L};}
    FVector RotateVector(const FVector& V)const{const FVector Q(X,Y,Z),T=FVector::CrossProduct(Q,V)*2.;return V+T*W+FVector::CrossProduct(Q,T);}
};
struct FTransform
{
    FQuat Q;FVector T,S=FVector(1,1,1);
    FQuat GetRotation()const{return Q;}FVector GetTranslation()const{return T;}FVector GetScale3D()const{return S;}
    void SetRotation(const FQuat& V){Q=V;}void SetTranslation(const FVector& V){T=V;}void SetScale3D(const FVector& V){S=V;}
};
template<class V>struct TArray:std::vector<V>
{
    int32 Num()const{return int32(this->size());}void SetNum(int32 N){this->resize(N);}void Reset(){this->clear();}void Add(const V& X){this->push_back(X);}
};
using FName=std::string;
struct FReferenceSkeleton
{
    TArray<FName> Names;TArray<int32> Parents;TArray<FTransform> Pose;
    int32 GetNum()const{return Pose.Num();}int32 GetParentIndex(int32 I)const{return Parents[I];}
    int32 FindBoneIndex(const FName& N)const{for(int32 I=0;I<Names.Num();++I)if(Names[I]==N)return I;return -1;}
    const TArray<FTransform>& GetRefBonePose()const{return Pose;}
};
#include "PlayerBuild.inl"
static FTransform Read(){FTransform T;std::cin>>T.Q.X>>T.Q.Y>>T.Q.Z>>T.Q.W>>T.T.X>>T.T.Y>>T.T.Z;return T;}
int main()
{
    int32 N,Poses;double Walking;std::cin>>N>>Poses>>Walking;FReferenceSkeleton Ref;
    for(int32 I=0;I<N;++I){FName A;int32 P;std::cin>>A>>P;Ref.Names.Add(A);Ref.Parents.Add(P);Ref.Pose.Add(Read());}
    FPlayerBuild Build;if(!Build.Bind(Ref)){std::puts("refused");return 1;}
    for(int32 K=0;K<Poses;++K)
    {
        TArray<FTransform> Pose;for(int32 I=0;I<N;++I)Pose.Add(Read());
        Build.Apply(Pose,Ref,Walking);
        for(auto& T:Pose)std::printf("%.9f %.9f %.9f %.9f %.9f %.9f %.9f %.9f %.9f %.9f\n",T.Q.X,T.Q.Y,T.Q.Z,T.Q.W,T.T.X,T.T.Y,T.T.Z,T.S.X,T.S.Y,T.S.Z);
    }
}
'''
def mul(a,b):
    x,y,z,w=a;X,Y,Z,W=b
    return np.array([w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z])
def inv(q):return q*np.array([-1,-1,-1,1])
def turn(q,v):
    t=2*np.cross(q[:3],v);return v+q[3]*t+np.cross(q[:3],t)
def world(parents,local):
    """Component transforms as Unreal composes them. local: rotation 4, place 3, size 3."""
    out=[]
    for p,l in zip(parents,local):
        q,t,s=l[:4],l[4:7],l[7:]
        if p>=0:
            Q,T,S=out[p];q,t,s=mul(Q,q),T+turn(Q,S*t),s*S
        out.append((q,t,s))
    return out
def run(names,parents,rest,poses,walking=0.):
    """rest and poses: rotation 4, place 3 for each bone. Returns the resized local poses."""
    row=lambda l:' '.join(f'{v:.12f}' for v in l)
    text=f'{len(names)} {len(poses)} {walking}\n'+'\n'.join(f'{n} {p} {row(l)}' for n,p,l in zip(names,parents,rest))+'\n'+'\n'.join(row(l) for o in poses for l in o)
    with tempfile.TemporaryDirectory() as d:
        c=Path(d)/'t.cpp';c.write_text(FIXTURE)
        subprocess.run(['g++','-std=c++20','-Wall','-Werror','-I',str(R/'Source'/'Torrid'),str(c),'-o',f'{d}/t'],check=True)
        r=subprocess.run([f'{d}/t'],input=text,capture_output=True,text=True)
    assert not r.returncode,r.stdout
    return np.array([[float(v) for v in l.split()] for l in r.stdout.splitlines()]).reshape(len(poses),len(names),10)

def main():
    J=[('root',-1,(0,0,0)),('pelvis',0,(0,0,91)),('spine',1,(0,0,104)),('chest',2,(0,0,122)),('neck',3,(0,0,147)),('head',4,(0,0,158))]
    for s,g in(('L',-1),('R',1)):
        b=len(J);J+=[('clavicle_'+s,3,(6*g,0,143)),('upper_'+s,b,(19*g,1,141)),('lower_'+s,b+1,(24*g,1,115)),('hand_'+s,b+2,(28*g,-1,90)),('digit_'+s,b+3,(29*g,-3,80)),('thigh_'+s,1,(10*g,0,91)),('foot_'+s,b+5,(11*g,0,10))]
    names=[j[0] for j in J];par=[j[1] for j in J];at=np.array([j[2] for j in J],float)
    rng=np.random.default_rng(4)
    def spin(a):
        v=rng.normal(size=3);v/=np.linalg.norm(v);a=rng.uniform(-a,a);return np.append(v*np.sin(a/2),np.cos(a/2))
    # Bones with arbitrary axes: the result must not depend on how the skeleton was exported.
    Q=[spin(3) for _ in J];rest=[]
    for i,p in enumerate(par):
        rest.append(np.r_[Q[i],at[i]] if p<0 else np.r_[mul(inv(Q[p]),Q[i]),turn(inv(Q[p]),at[i]-at[p])])
    rest=np.array(rest);poses=[rest]
    for _ in range(200):
        o=rest.copy()
        for i in range(1,len(J)):o[i,:4]=mul(o[i,:4],spin(.9))
        poses.append(o)
    new=run(names,par,rest,poses);I={n:i for i,n in enumerate(names)}
    for k,(o,n) in enumerate(zip(poses,new)):
        a=world(par,np.c_[o,np.ones((len(J),3))]);b=world(par,n)
        L=lambda w,x,y:np.linalg.norm(w[I[x]][1]-w[I[y]][1])
        for s in 'LR':
            assert abs(L(b,'upper_'+s,'lower_'+s)/L(a,'upper_'+s,'lower_'+s)-1.06)<1e-6
            assert abs(L(b,'lower_'+s,'hand_'+s)/L(a,'lower_'+s,'hand_'+s)-1.06)<1e-6
            assert abs(L(b,'hand_'+s,'digit_'+s)/L(a,'hand_'+s,'digit_'+s)-1.08)<1e-6
            assert np.allclose(b[I['digit_'+s]][2],1.08)
            d=mul(b[I['hand_'+s]][0],inv(a[I['hand_'+s]][0]));assert 2*np.arcsin(min(1,np.linalg.norm(d[:3])))<.0261
        for x in('root','pelvis','neck','head','thigh_L','thigh_R','foot_L','foot_R'):
            for u,v in zip(a[I[x]],b[I[x]]):assert np.allclose(u,v,atol=1e-5),(k,x,u,v)
    b=world(par,new[0])
    for s,g in(('L',-1),('R',1)):
        assert np.allclose(b[I['upper_'+s]][1],[17.67*g,1,141],atol=1e-3)
        out=b[I['hand_'+s]][1][0]*g;assert 28.4<out<28.8,out # as far out as before the shoulders came in
    w=world(par,run(names,par,rest,[rest],1.)[0])
    for s in 'LR':assert 1.9<abs(w[I['hand_'+s]][1][0])-abs(b[I['hand_'+s]][1][0])<2.6
    print('player build: arm lengths, hand size, turn, and head and legs unmoved in 201 poses')
if __name__=='__main__':main()

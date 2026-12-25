"""Check the third-person view outside Unreal: ThirdPerson.h alone, then ThirdPerson.cpp on small stand-ins for the engine."""
from pathlib import Path
import subprocess,tempfile
R=Path(__file__).resolve().parents[1]
HEAD=r'''
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#define CHECK(x) do{if(!(x)){std::printf("FAILED line %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
'''
# A stand-in body, 64 bones like the game's, with the arms hanging a little out from the sides. The hands are the ones the grips were
# fitted on, turned to hang from these wrists. Bone 0 is the root.
RIG=r'''
#include <vector>
#include <string>
namespace Stand
{
    using namespace ThirdPerson;
    struct FBone{std::string Name;int Up;V At;};
    inline std::vector<FBone> Bones()
    {
        std::vector<FBone> B{{"root",-1,{0,0,0}},{"pelvis",0,{0,0,96}},{"spine",1,{0,0,107}},{"chest",2,{0,-1,124}},{"neck",3,{0,-1,147}},{"head",4,{0,1,157}}};
        for(int Side=0;Side<2;++Side)
        {
            const bool Right=Side==1;const double X=Right?1:-1;
            const std::string End=Right?"_L":"_R";     // named as a viewer sees them
            auto Add=[&](const std::string& Name,int Up,const V& At){B.push_back({Name+End,Up,At});return int(B.size())-1;};
            const V Wrist{X*30,3,86},Elbow{X*24,-1,112};
            const auto& Bind=Right?SteamGun::Bind_R:SteamGun::Bind_L;
            const Q Turned=Between(Bind[2]-Bind[1],Wrist-Elbow);
            auto Hand=[&](int I){return Wrist+Turned.Turn(Fitted(I,Right)-Bind[2]);};
            const int Clavicle=Add("clavicle",3,{X*3,0,140}),Upper=Add("upper",Clavicle,{X*17,-1,139}),Lower=Add("lower",Upper,Elbow),Palm=Add("hand",Lower,Wrist);
            const char* Names[]={"index","middle","ring","pinky"};
            for(int D=0;D<5;++D)
            {
                int Up=Palm;
                if(D)Up=Add(std::string("meta_")+Names[D-1],Palm,Hand(Row(D,0)-1));
                for(int J=0;J<3;++J)Up=Add("digit"+std::to_string(D)+"_"+std::to_string(J),Up,Hand(Row(D,J)));
            }
            const int Hip=Add("thigh",1,{X*10,0,92}),Knee=Add("shin",Hip,{X*10,1,50}),Foot=Add("foot",Knee,{X*10,0,10});Add("toe",Foot,{X*10,14,2});
        }
        return B;
    }
}
'''
MATHS=HEAD+'#include "ThirdPerson.h"\n'+RIG+r'''
using namespace ThirdPerson;
static FRig Body()
{
    const auto B=Stand::Bones();FRig R;R.Count=int(B.size());
    auto Find=[&](const std::string& N){for(int I=0;I<R.Count;++I)if(B[I].Name==N)return I;std::printf("no %s\n",N.c_str());std::exit(1);};
    for(int I=0;I<R.Count;++I){R.Parent[I]=B[I].Up;R.Joint[I]=B[I].At;}
    R.Spine=Find("spine");R.Chest=Find("chest");R.Neck=Find("neck");R.Head=Find("head");
    const char* Names[]={"index","middle","ring","pinky"};
    for(int S=0;S<2;++S)
    {
        const std::string End=S?"_L":"_R";auto& A=R.Side[S];
        A.Upper=Find("upper"+End);A.Lower=Find("lower"+End);A.Hand=Find("hand"+End);
        for(int I=0;I<4;++I)A.Palm[I]=Find(std::string("meta_")+Names[I]+End);
        for(int D=0;D<5;++D)for(int J=0;J<3;++J)A.Digit[D][J]=Find("digit"+std::to_string(D)+"_"+std::to_string(J)+End);
    }
    R.Measure();return R;
}
static double Angle(const Q& A,const Q& B){return 2*std::acos(std::fmin(1.,std::fabs(A.X*B.X+A.Y*B.Y+A.Z*B.Z+A.W*B.W)))*180/Pi;}
static double Off(const FShot& S,const V& Target){const V A=Ahead(S.Pitch,S.Yaw),B=Unit(Target-S.At);return std::atan2(Size(Cross(A,B)),Dot(A,B))*180/Pi;}
static double Open(const V&,const V&,double Reach,bool){return Reach;}
int main()
{
    // Turning right is a positive yaw, looking up a positive pitch.
    CHECK(Ahead(0,90).X>.999&&Ahead(30,0).Z>.49&&std::fabs(YawOf(Ahead(20,-130))+130)<1e-9&&std::fabs(PitchOf(Ahead(20,-130))-20)<1e-9);

    // The crosshair covers what the line of fire hits, wherever the player looks.
    for(double Depth:{300.,700.,2500.})for(double Pitch:{-40.,0.,35.})for(double Yaw:{-170.,20.})
    {
        FCamera C;FLook L;L.Eye={100,-50,1167};L.Floor=1000;L.Gun=true;L.Depth=Depth;L.Pitch=Pitch;L.Yaw=Yaw;L.Dt=1/60.;
        FShot S;for(int I=0;I<240;++I)S=C.Step(L,Open);
        CHECK(Off(S,L.Eye+Ahead(Pitch,Yaw)*Depth)<.01&&!S.Close);
        CHECK(S.At.Z>=L.Floor+10);
        // Behind the player and over the right shoulder.
        const V D=S.At-L.Eye;CHECK(Dot(D,Ahead(0,Yaw))<-60&&Dot(D,Ahead(0,Yaw+90))>35);
    }
    // The same walk gives the same picture at 30, 60 and 240 frames a second, and nothing jumps.
    V Ends[3];int Row0=0;
    for(int Rate:{30,60,240})
    {
        FCamera C;FLook L;L.Dt=1./Rate;L.Eye={0,0,167};V Was;
        for(int I=0;I<=Rate*3;++I)
        {
            const double T=double(I)/Rate;
            L.Eye.Y=T<2?500*T:1000;L.Eye.Z=167+14*(T>1);L.Yaw=60*Ease(T,.5,1.2);L.Gun=T>.7;L.Depth=T>1.5?400:1500;L.Rush=T<2;
            const FShot S=C.Step(L,Open);
            if(I&&Rate==240)CHECK(Size(S.At-Was)<9);
            Was=S.At;if(I==Rate*9/4)Ends[Row0]=S.At;
        }
        ++Row0;
    }
    CHECK(Size(Ends[1]-Ends[2])<1.5&&Size(Ends[0]-Ends[2])<3);
    // Head movement off: the camera keeps its place exactly.
    {
        FCamera C;FLook L;L.Dt=1/60.;L.Still=true;V First;
        for(int I=0;I<90;++I){L.Eye={0,I*8.,167};const V D=C.Step(L,Open).At-L.Eye;if(!I)First=D;CHECK(Size(D-First)<1e-6);}
    }
    // Never through a wall, wherever it is, and out of the character's own eyes when there is no room at all.
    {
        FCamera C;FLook L;L.Dt=1/60.;L.Eye={0,0,167};bool Shut=false,Back=false;
        for(int I=0;I<900;++I)
        {
            const double T=I/60.,Wall=-400+380*Ease(T,1,3)-380*Ease(T,8,10),Side=300-270*Ease(T,4,6);
            L.Yaw=25*std::sin(T*2);L.Pitch=30*std::sin(T);
            const FShot S=C.Step(L,[&](const V& From,const V& Way,double Reach,bool)
            {
                double Far0=Reach;
                if(Way.Y<-1e-9)Far0=std::fmin(Far0,std::fmax(0.,(Wall-From.Y)/Way.Y));
                if(Way.X>1e-9)Far0=std::fmin(Far0,std::fmax(0.,(Side-From.X)/Way.X));
                return Far0;
            });
            if(!S.Close){CHECK(S.At.Y>Wall+4);CHECK(S.At.X<Side-4);CHECK(S.At.Z>10);}
            Shut|=S.Close;Back=!S.Close;
        }
        CHECK(Shut&&Back);
    }
    // Past a post on the right with a wall on the left, at a walk and at a run: never out of the view, never snapped in, and beside
    // the post the camera is over the head and not behind the post.
    for(double Speed:{150.,500.})
    {
        FCamera C;FLook L;L.Dt=1/60.;L.Eye={0,-600,167};double Was=0,Least=1e9;
        for(int I=0;L.Eye.Y<600;++I)
        {
            L.Eye.Y+=Speed/60;
            const FShot S=C.Step(L,[&](const V& From,const V& Way,double Reach,bool Posts)
            {
                for(double D=0;D<Reach;D+=2)
                {
                    const V At=From+Way*D;
                    if(At.X<-60||(Posts&&At.X>14&&At.X<92&&std::fabs(At.Y)<39))return D;
                }
                return Reach;
            });
            CHECK(!S.Close);if(I){CHECK(std::fabs(S.Boom-Was)<20);Least=std::fmin(Least,S.Boom);}Was=S.Boom;
            if(Speed<200&&std::fabs(L.Eye.Y-110)<30)CHECK(S.At.X<14);
        }
        CHECK(Least>150);
    }
    // Who is left out of the picture. The camera is 205 cm behind Oakum and 34 cm to the right.
    {
        const V Eye{34,-205,175},Chest0{0,0,130},Dir=Ahead(-3,0);
        auto Out=[&](double X,double Y,bool Was=false,double Top=180){return InTheWay({{X,Y,0},Top,25},Eye,Chest0,Dir,Was);};
        CHECK(Out(34,-205)&&Out(34,-160)&&Out(60,-240));          // on the camera, and close before and behind it
        CHECK(Out(15,-90)&&Out(34,-90));                          // over Oakum, and over the crosshair
        CHECK(!Out(80,-90)&&!Out(-45,-90));                       // to either side of both
        CHECK(!Out(60,0)&&!Out(-60,0)&&!Out(0,70)&&!Out(30,150)); // beside Oakum and beyond
        CHECK(!Out(34,-330)&&!Out(120,-205));                     // well behind the camera, and to its side
        CHECK(!Out(34,-150,false,95)&&!Out(15,-90,false,95));     // too low to matter
        CHECK(!Out(98,-205)&&Out(98,-205,true));
        for(double X=-200;X<200;X+=4)for(double Y=-400;Y<200;Y+=4)CHECK(!Out(X,Y)||Out(X,Y,true)); // no flicker
    }
    // A low ceiling holds the camera down when the player looks at the floor.
    {FCamera C;FLook L;L.Dt=1/60.;L.Eye={0,0,167};L.Ceiling=230;L.Pitch=-70;const FShot S=C.Step(L,Open);CHECK(S.At.Z<=216.1);}

    // The hips follow the feet, no further than a waist turns.
    CHECK(Join(0)==1&&Join(-5)==1&&Join(Plain)==0&&Join(9000)==0&&std::fabs(Join(Plain/2)-.5)<1e-9);
    CHECK(std::fabs(Wrap(Hips(170,-170)+170))<1e-9);CHECK(Hips(10,100)==10+Waist);CHECK(Hips(10,-80)==10-Waist);

    const FRig R=Body();CHECK(R.Count<=Most);
    for(int Weapon:{0,int(SteamGun::RotarySlot)})
    {
        const auto& Kit=SteamGun::Kit(Weapon);
        FHeld H;H.Weapon=Weapon;
        auto Pose=[&](double Pitch,double Yaw,double Low,double K,M* Move){for(int I=0;I<R.Count;++I)Move[I]={};return Hold(R,Move,H,Pitch,Yaw,Low,K);};
        M Move[Most];
        // Not holding is not touching.
        Pose(20,30,0,0,Move);for(int I=0;I<R.Count;++I)CHECK(Size(Move[I].T)<1e-9&&Angle(Move[I].R,{})<1e-4);
        for(double Load:{0.,Kit.LoadSeconds()*.95,Kit.LoadSeconds()*.7,Kit.LoadSeconds()*.4,Kit.LoadSeconds()*.1})
        for(double Pitch:{-60.,-20.,0.,30.,60.})for(double Yaw:{-48.,0.,48.})
        {
            H.Load=Load;const FResult F=Pose(Pitch,Yaw,0,1,Move);
            const auto& A=R.Side[1];
            // The palm is where the grip was fitted, whatever the arm had to do.
            const M Want=F.Gun*Kit.Grip.Hand*Match(A.Limb,true);
            CHECK(Size(Move[A.Hand].At(A.Limb.Wrist)-Want.At(A.Limb.Wrist))<.05&&Angle(Move[A.Hand].R,Want.R)<.1);
            // Bones keep their length.
            for(int I=1;I<R.Count;++I)CHECK(std::fabs(Size(Move[I].At(R.Joint[I])-Move[R.Parent[I]].At(R.Joint[R.Parent[I]]))-Size(R.Joint[I]-R.Joint[R.Parent[I]]))<.01);
            // The barrel points where the player aims, unless the gun is being loaded.
            if(!Load){const V Way=F.Gun.R.Turn({0,1,0}),Aimed=Ahead(Pitch,Yaw);CHECK(Dot(Way,Aimed)>std::cos(5*Pi/180));}
            CHECK(F.Short[1]<12&&F.Bent[1]<75);
            // The arm reads as two straight bones with one elbow: no sharp fold, and no second bend at the wrist.
            const bool Long=H.Weapon!=SteamGun::RotarySlot;
            if(!Load)CHECK(F.Fold[1]<(Long?75:115));
            if(!Load&&Pitch==0&&Yaw==0)CHECK(F.Fold[1]<(Long?40:105)&&F.Bent[1]<25); // the stand-in arm bends the wrist up to 8 degrees more than Oakum's
            // The legs are the walk's.
            for(int I=0;I<2;++I)CHECK(Size(Move[I].T)<1e-9);
        }
        // A whole reload with no jump, at 240 frames a second.
        V Hand[2];bool First=true;
        for(double Load=Kit.LoadSeconds();Load>=0;Load-=1/240.)
        {
            H.Load=Load;
            // A forearm turned half way round flips from one side to the other, and the sleeve with it.
            CHECK(std::fabs(Pose(0,0,0,1,Move).Roll[0])<150);
            for(int S=0;S<2;++S)
            {
                const V Now=Move[R.Side[S].Hand].At(R.Side[S].Limb.Wrist);
                if(!First)CHECK(Size(Now-Hand[S])<5);
                Hand[S]=Now;
            }
            First=false;
        }
        // A run points it at the ground.
        H.Load=0;CHECK(PitchOf(Pose(0,0,1,1,Move).Gun.R.Turn({0,1,0}))<-20);
    }
    // The blade. It lies across the palm behind the little finger, and the fingers close round the handle and leave the arm alone.
    {
        M Move[Most];const auto& A=R.Side[1];
        // The stand-in's palms face ahead. Oakum's hang with the thumb ahead.
        auto Rest=[&]{for(int I=0;I<R.Count;++I)Move[I]={};FPose{R,Move}.Turn(A.Lower,About({0,0,1},90));};
        Rest();const M Bladed=Bear(R,Move,1,0,7);
        const V Tip=Bladed.R.Turn({0,1,0}),Middle=Bladed.At({0,-7,0});
        CHECK(Tip.Y<-.6&&Tip.Z<-std::sin((Hangs-1)*Pi/180)&&Tip.Z>-.9);
        for(int D=1;D<5;++D)
        {
            // Every fingertip reaches round to the handle: about its half thickness and a finger's from the middle line.
            const V End=Move[A.Digit[D][2]].At(A.Limb.Tip[D])-Middle;CHECK(Size(End-Tip*Dot(End,Tip))<3.6);
        }
        CHECK(Dot(Move[A.Digit[4][0]].At(A.Limb.Joint[4][0])-Move[A.Digit[1][0]].At(A.Limb.Joint[1][0]),Tip)>3);
        for(int I=1;I<R.Count;++I)CHECK(std::fabs(Size(Move[I].At(R.Joint[I])-Move[R.Parent[I]].At(R.Joint[R.Parent[I]]))-Size(R.Joint[I]-R.Joint[R.Parent[I]]))<.01);
        CHECK(Size(Move[A.Upper].T)<1e-9&&Size(Move[R.Side[0].Hand].T)<1e-9);
        // However far the arm swings back, the tip hangs, and nothing jumps on the way.
        double Was=0;
        for(int Swing=-60;Swing<=60;++Swing)
        {
            Rest();FPose P{R,Move};P.Turn(A.Upper,About({1,0,0},Swing));
            const double Now=Bear(R,Move,1,0,7).R.Turn({0,1,0}).Z;
            if(Swing>=-30)CHECK(Now<-.2);
            if(Swing>-60)CHECK(std::fabs(Now-Was)<.04);
            Was=Now;
        }
        // At the belt the hand is in front of the body on the left, and the blade points down.
        Rest();const M Put=Bear(R,Move,1,1,7);
        CHECK(Size(Move[A.Hand].At(A.Limb.Wrist)-Belt)<1&&Put.R.Turn({0,1,0}).Z<-.9);
        // With the hand open and away from the belt, nothing is touched.
        for(int I=0;I<R.Count;++I)Move[I]={};
        Bear(R,Move,0,0,7);for(int I=0;I<R.Count;++I)CHECK(Size(Move[I].T)<1e-9&&Angle(Move[I].R,{})<1e-4);
        // It changes hands at the belt and nowhere else, even when the player changes their mind on the way.
        FSheath S;S.Step(true,1/60.,true);CHECK(S.Has&&S.Way==0);
        for(int I=0;I<400;++I){const bool Had=S.Has;const double Way=S.Way;S.Step(I/23%2==0||I>300,1/60.,false);CHECK(S.Has==Had||S.Way==1);CHECK(std::fabs(S.Way-Way)<.08);}
        CHECK(S.Has&&S.Way==0);
    }
    std::printf("maths passed\n");
}
'''
ENGINE=r'''
#pragma once
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <initializer_list>
#include <map>
#include <string>
#include <vector>
// Unreal's conventions: X ahead, Y right, Z up, left handed. A*B on transforms applies A first.
using int32=int;using uint64=std::uint64_t;using TCHAR=char;
#define TEXT(s) s
#define UE_LOG(Category,Verbosity,Format,...) do{}while(0)
#define UE_BUILD_SHIPPING 0
constexpr int32 INDEX_NONE=-1;
inline uint64 GFrameCounter=1;
constexpr double DegToRad=3.14159265358979323846/180;
struct FMath
{
    template<class A,class B>static auto Min(A a,B b){return a<b?a:b;}
    template<class A,class B>static auto Max(A a,B b){return a>b?a:b;}
    static double Clamp(double A,double L,double H){return A<L?L:A>H?H:A;}
    static double Sin(double A){return std::sin(A);}static double Cos(double A){return std::cos(A);}static double Abs(double A){return std::fabs(A);}static double Exp(double A){return std::exp(A);}static double Sqrt(double A){return std::sqrt(A);}
    static double SmoothStep(double A,double B,double X){const double T=Clamp((X-A)/(B-A),0,1);return T*T*(3-2*T);}
    static double FindDeltaAngleDegrees(double A,double B){const double D=B-A;return D-360*std::floor((D+180)/360);}
};
struct FVector
{
    double X,Y,Z;static const FVector ZeroVector;
    FVector():X(NAN),Y(NAN),Z(NAN){}FVector(double x,double y,double z):X(x),Y(y),Z(z){}
    FVector operator+(const FVector& B)const{return {X+B.X,Y+B.Y,Z+B.Z};}FVector operator-(const FVector& B)const{return {X-B.X,Y-B.Y,Z-B.Z};}
    FVector operator*(double S)const{return {X*S,Y*S,Z*S};}double Dot(const FVector& B)const{return X*B.X+Y*B.Y+Z*B.Z;}double Size()const{return std::sqrt(Dot(*this));}
    FVector operator*(const FVector& B)const{return {X*B.X,Y*B.Y,Z*B.Z};}FVector operator/(const FVector& B)const{return {X/B.X,Y/B.Y,Z/B.Z};}
    bool IsNearlyZero()const{return Size()<1e-4;}FVector GetSafeNormal()const{return *this*(1/Size());}
    static double DotProduct(const FVector& A,const FVector& B){return A.Dot(B);}
    static FVector CrossProduct(const FVector& A,const FVector& B){return {A.Y*B.Z-A.Z*B.Y,A.Z*B.X-A.X*B.Z,A.X*B.Y-A.Y*B.X};}
    static double Dist2D(const FVector& A,const FVector& B){return std::hypot(A.X-B.X,A.Y-B.Y);}
};
inline const FVector FVector::ZeroVector{0,0,0};
struct FVector2D{double X,Y;FVector2D(double x,double y):X(x),Y(y){}explicit FVector2D(const FVector& A):X(A.X),Y(A.Y){}bool Equals(const FVector2D& B,double E)const{return std::fabs(X-B.X)<=E&&std::fabs(Y-B.Y)<=E;}};
struct FQuat
{
    double X,Y,Z,W;static const FQuat Identity;
    FQuat():X(NAN),Y(NAN),Z(NAN),W(NAN){}FQuat(double x,double y,double z,double w):X(x),Y(y),Z(z),W(w){}
    FQuat(const FVector& A,double Turn):X(A.X*std::sin(Turn/2)),Y(A.Y*std::sin(Turn/2)),Z(A.Z*std::sin(Turn/2)),W(std::cos(Turn/2)){}
    FQuat GetNormalized()const{const double L=1/std::sqrt(X*X+Y*Y+Z*Z+W*W);return {X*L,Y*L,Z*L,W*L};}
    FQuat operator*(const FQuat& B)const{return {W*B.X+X*B.W+Y*B.Z-Z*B.Y,W*B.Y-X*B.Z+Y*B.W+Z*B.X,W*B.Z+X*B.Y-Y*B.X+Z*B.W,W*B.W-X*B.X-Y*B.Y-Z*B.Z};}
    FQuat Inverse()const{return {-X,-Y,-Z,W};}
    FVector RotateVector(const FVector& A)const
    {
        const FVector T{2*(Y*A.Z-Z*A.Y),2*(Z*A.X-X*A.Z),2*(X*A.Y-Y*A.X)};
        return {A.X+W*T.X+Y*T.Z-Z*T.Y,A.Y+W*T.Y+Z*T.X-X*T.Z,A.Z+W*T.Z+X*T.Y-Y*T.X};
    }
};
inline const FQuat FQuat::Identity{0,0,0,1};
struct FRotator
{
    double Pitch,Yaw,Roll;static const FRotator ZeroRotator;
    FRotator(double p,double y,double r):Pitch(p),Yaw(y),Roll(r){}
    static double NormalizeAxis(double A){return A-360*std::floor((A+180)/360);}
    FRotator operator-(const FRotator& B)const{return {Pitch-B.Pitch,Yaw-B.Yaw,Roll-B.Roll};}
    FRotator GetNormalized()const{return {NormalizeAxis(Pitch),NormalizeAxis(Yaw),NormalizeAxis(Roll)};}
    FVector Vector()const{const double P=Pitch*DegToRad,Q=Yaw*DegToRad;return {std::cos(P)*std::cos(Q),std::cos(P)*std::sin(Q),std::sin(P)};}
    FQuat Quaternion()const{const double Q=Yaw*DegToRad/2;return {0,0,std::sin(Q),std::cos(Q)};} // only ever flat here
};
inline const FRotator FRotator::ZeroRotator{0,0,0};
struct FTransform
{
    FQuat R=FQuat::Identity;FVector T{0,0,0},S{1,1,1};
    FTransform(){}FTransform(const FQuat& q):R(q){}FTransform(const FQuat& q,const FVector& t):R(q),T(t){}FTransform(const FRotator& r,const FVector& t):R(r.Quaternion()),T(t){}
    FQuat GetRotation()const{return R;}FVector GetTranslation()const{return T;}FVector GetScale3D()const{return S;}void SetScale3D(const FVector& s){S=s;}void SetRotation(const FQuat& q){R=q;}void SetTranslation(const FVector& t){T=t;}
    FTransform operator*(const FTransform& B)const{FTransform A(B.R*R,B.R.RotateVector(B.S*T)+B.T);A.S=S*B.S;return A;} // axis by axis, as the engine does
    FTransform Inverse()const{const FQuat I=R.Inverse();const FVector One=FVector(1,1,1)/S;FTransform A(I,I.RotateVector(One*T)*-1);A.S=One;return A;}
    FTransform GetRelativeTransform(const FTransform& B)const{return *this*B.Inverse();}
    FVector TransformPosition(const FVector& A)const{return R.RotateVector(S*A)+T;}
};
template<class T>struct TArray:std::vector<T>
{
    // The engine stops on a bad index, so this does too.
    decltype(auto) operator[](int32 I){if(I<0||I>=Num()){std::puts("array index out of bounds");std::exit(1);}return std::vector<T>::operator[](size_t(I));}
    decltype(auto) operator[](int32 I)const{if(I<0||I>=Num()){std::puts("array index out of bounds");std::exit(1);}return std::vector<T>::operator[](size_t(I));}
    int32 Num()const{return int32(this->size());}void Add(const T& A){this->push_back(A);}void SetNumZeroed(int32 N){this->resize(size_t(N));}void SetNum(int32 N){this->resize(size_t(N));}void Reset(){this->clear();}
    template<class F>void RemoveAll(F&& Which){std::erase_if(*this,Which);}
    template<class F>bool ContainsByPredicate(F&& Which)const{for(const T& A:*this)if(Which(A))return true;return false;}
};
template<class T>struct TWeakObjectPtr{T* P=nullptr;TWeakObjectPtr(){}TWeakObjectPtr(T* p):P(p){}T* Get()const{return P;}bool IsValid()const{return P!=nullptr;}};
template<class T>using TFunctionRef=std::function<T>;
struct FString
{
    std::string S;FString(){}FString(const char* s):S(s){}FString(const std::string& s):S(s){}
    const char* operator*()const{return S.c_str();}FString operator+(const FString& B)const{return S+B.S;}
    static FString FromInt(int32 I){return std::to_string(I);}int32 Len()const{return int32(S.size());}char operator[](int32 I)const{return S[size_t(I)];}
    bool operator==(const char* B)const{return S==B;}bool StartsWith(const FString& B)const{return S.rfind(B.S,0)==0;}
    template<class... A>static FString Printf(const char* F,A... a){char B[256];std::snprintf(B,256,F,a...);return FString(B);}
};
struct FChar{static bool IsDigit(char C){return C>='0'&&C<='9';}};
struct FName{std::string S;explicit FName(const char* s):S(s){}};
struct FCommandLine{static const char* Get(){return "";}};struct FParse{static bool Param(const char*,const char*){return false;}static bool Value(const char*,const char*,float&){return false;}};
struct FReferenceSkeleton
{
    std::vector<std::string> Names;std::vector<int32> Up;TArray<FTransform> Pose;
    int32 GetNum()const{return Pose.Num();}const TArray<FTransform>& GetRefBonePose()const{return Pose;}int32 GetParentIndex(int32 I)const{return Up[I];}
    int32 FindBoneIndex(const FName& N)const{for(int32 I=0;I<int32(Names.size());++I)if(Names[I]==N.S)return I;return INDEX_NONE;}
};
struct USkinnedAsset{FReferenceSkeleton Ref;const FReferenceSkeleton& GetRefSkeleton()const{return Ref;}};
struct FBoxSphereBounds{FVector Origin{0,0,0},BoxExtent{0,0,0};};
struct USceneComponent
{
    FTransform World;std::vector<USceneComponent*> Kids;FBoxSphereBounds Bounds;virtual ~USceneComponent()=default;
    void SetWorldTransform(const FTransform& T){World=T;}FVector GetComponentLocation()const{return World.T;}
    void GetChildrenComponents(bool,TArray<USceneComponent*>& Out)const{for(auto* K:Kids){Out.Add(K);K->GetChildrenComponents(true,Out);}}
};
struct UPrimitiveComponent:USceneComponent{bool Out=false,Shadow=false,Seen=true;void SetOwnerNoSee(bool B){Out=B;}void SetCastHiddenShadow(bool B){Shadow=B;}bool IsVisible()const{return Seen;}};
struct UProceduralMeshComponent:UPrimitiveComponent{};
struct FBox{FVector Min{0,0,0},Max{0,0,0};FVector GetSize()const{return Max-Min;}FBox GetBox()const{return *this;}};
struct USkeletalMesh{FBox Box;FString Name;FString GetName()const{return Name;}FBox GetImportedBounds()const{return Box;}};
enum class ECollisionEnabled{NoCollision};
struct USkeletalMeshComponent:UPrimitiveComponent
{
    TWeakObjectPtr<USceneComponent> LeaderPoseComponent;USkeletalMesh* Mesh=nullptr;FString Name;
    FString GetName()const{return Name;}USkeletalMesh* GetSkeletalMeshAsset()const{return Mesh;}void SetSkeletalMesh(USkeletalMesh* M){Mesh=M;}
    void SetupAttachment(USceneComponent*){}void SetCollisionEnabled(ECollisionEnabled){}void SetGenerateOverlapEvents(bool){}void SetCanEverAffectNavigation(bool){}
    void SetVisibility(bool B){Seen=B;}void RegisterComponent(){}void SetComponentTickEnabled(bool){}
};
template<class T,class U>T* Cast(U* A){return dynamic_cast<T*>(A);}
struct UPoseableMeshComponent:USceneComponent{USkinnedAsset* Asset=nullptr;TArray<FTransform> BoneSpaceTransforms;USkinnedAsset* GetSkinnedAsset()const{return Asset;}};
struct UWorld{double Dt=1/60.;double GetDeltaSeconds()const{return Dt;}};
enum class FKey{F2,Left,Right};struct EKeys{static constexpr FKey F2=FKey::F2,Gamepad_LeftThumbstick=FKey::Left,Gamepad_RightThumbstick=FKey::Right;};
struct APlayerController{bool F2=false,Held=false,Pressed=false;bool IsInputKeyDown(FKey)const{return Held;}bool WasInputKeyJustPressed(FKey K)const{return K==FKey::F2?F2:Pressed;}};
enum class EPage{Title,Walk};
struct FBellMoth{FVector At{0,0,0};float Health=0;};
struct FBellMark{FVector At{0,0,0};bool Up=false;};
struct FBellRun{FBellMoth Moths[4];FBellMark Cicadas[12];bool Active=false,Street=false;int Result=0,Weapon=0;};
template<class T>struct TObjectPtr{T* P=nullptr;T* Get()const{return P;}explicit operator bool()const{return P!=nullptr;}};
struct FShapes{struct FPair{FString Key;TObjectPtr<UProceduralMeshComponent> Value;};std::vector<FPair> All;auto begin(){return All.begin();}auto end(){return All.end();}};
struct ATidePawn
{
    FShapes Shapes;TArray<FVector> StreetPeople;std::vector<USkeletalMeshComponent*> Cast0;
    USceneComponent* GetRootComponent()const{return nullptr;}
    void GetComponents(TArray<USkeletalMeshComponent*>& Out)const{for(auto* C:Cast0)Out.Add(C);}
    UWorld World;FBellRun Bell;EPage State=EPage::Walk;FVector Position{0,0,167},RiggerOrigin{0,0,0};FRotator View{0,0,0};void* Region=nullptr;
    int32 RiggerView=0,Prefs[4]={};double RiggerYaw=0;float Quiet=0,NotifyTime=0;FString Notification;
    bool RiggerGrounded=false,bCamera=false,bInventory=false,bFilm=false,bMarket=false,bVault=false,bDeck=false,bCity=false;double Wall=-1e9;
    bool Driving()const{return false;}bool Sailing()const{return false;}bool Upstairs()const{return false;}UWorld* GetWorld(){return &World;}
    double RiggerFloorZ(const FVector&)const{return RiggerOrigin.Z;}bool ShotWall(const FVector&,const FVector&,FVector&,FVector&){return false;}
    FVector2D StreetMove(FVector2D,FVector2D To)const{return To.X<Wall?FVector2D(Wall,To.Y):To;}
};
template<class T>T* NewObject(ATidePawn* P,const char* Name){T* C=new T();C->Name=Name;P->Cast0.push_back(C);return C;}
'''
GLUE=HEAD+'#include "ThirdPerson.cpp"\n#include "PlayerBuild.inl"\n'+RIG+r'''
bool TorridThroughLoupe(const ATidePawn*){return false;}
using ThirdPerson::V;
static double Gap(const FTransform& A,const FTransform& B){return (A.TransformPosition({10,20,30})-B.TransformPosition({10,20,30})).Size()+(A.T-B.T).Size();}
int main()
{
    // The body as the engine has it: faces +Y, the character's right at -X, each bone against its parent.
    USkinnedAsset Mesh;std::vector<FTransform> Rest;
    for(const auto& B:Stand::Bones())
    {
        // Bones have axes of their own, which must not matter.
        const double A=.7*double(Rest.size());const FTransform At(FQuat(std::sin(A)*.6,0,std::sin(A)*.8,std::cos(A)),FVector(-B.At.X,B.At.Y,B.At.Z));
        Mesh.Ref.Names.push_back(B.Name);Mesh.Ref.Up.push_back(B.Up);Mesh.Ref.Pose.push_back(B.Up<0?At:At.GetRelativeTransform(Rest[B.Up]));Rest.push_back(At);
    }
    UPoseableMeshComponent Body;Body.Asset=&Mesh;USceneComponent Gun;ATidePawn P;APlayerController PC;
    double Heading=0;
    // From the root down, as the engine does it: with uneven sizes the order counts.
    std::function<FTransform(int)> Whole=[&](int I){const int Up=Mesh.Ref.Up[I];return Up<0?Body.BoneSpaceTransforms[I]:Body.BoneSpaceTransforms[I]*Whole(Up);};
    FPlayerBuild Build;bool Longer=false;double Load=0;
    USkeletalMesh Steel;Steel.Box={FVector(-1.6,-15.5,-2.5),FVector(1.6,36,2)};USkeletalMeshComponent First;First.Name="WorkshopBlade";First.Mesh=&Steel; // the state remembers them
    FVector At{0,0,0};FRotator Angle{0,0,0};bool On=false,Drawn=false;const FQuat Fix(0,0,std::sqrt(.5),std::sqrt(.5));
    FVector Trail{0,0,0};
    auto Frame=[&](bool Lift=false)
    {
        ++GFrameCounter;ThirdPerson::Input(&P,&PC);PC=APlayerController();
        At=P.Position;Angle=P.View;float Fov=75;On=ThirdPerson::Camera(&P,At,Angle,Fov);
        FTransform World;ThirdPerson::FDrawn D;D.Held.Weapon=P.Bell.Weapon;D.Held.Load=Load;D.Part=&Gun;D.Fix=Fix;
        Drawn=P.Bell.Active&&ThirdPerson::Carry(&P,D,World);
        if(Drawn)Gun.SetWorldTransform(FTransform(Fix)*World);
        Heading+=FMath::FindDeltaAngleDegrees(Heading,ThirdPerson::Stance(&P,P.RiggerYaw,P.RiggerYaw+90))*.3;
        Body.BoneSpaceTransforms=Mesh.Ref.Pose;Body.World=FTransform(FRotator(0,Heading-90,0),P.RiggerOrigin+Trail);
        ThirdPerson::Hold(&P,&Body,1/60.,Heading,false);
        if(Lift)Body.BoneSpaceTransforms[0].T=FVector(0,0,-6); // a later layer drops the whole body onto a slope
        ThirdPerson::Settle(&P,&Body);
        if(Longer)Build.Apply(Body.BoneSpaceTransforms,Mesh.Ref,.5);
        ThirdPerson::Refit(&P,&Body);
    };
    // The game's very first frame is number 0, and the body is posed before anything has been fitted to it.
    GFrameCounter=0;Body.BoneSpaceTransforms=Mesh.Ref.Pose;ThirdPerson::Refit(&P,&Body);ThirdPerson::Settle(&P,&Body);ThirdPerson::Refit(&P,&Body);
    for(int I=0;I<Mesh.Ref.GetNum();++I)CHECK(Gap(Whole(I),Rest[I])<1e-6);
    // No body loaded: the key says so and nothing changes.
    PC.F2=true;Frame();CHECK(!On&&P.RiggerView==0&&P.NotifyTime>0);
    ThirdPerson::Ready(&P);Frame();CHECK(!On);
    PC.F2=true;Frame();CHECK(On&&P.RiggerView==4&&P.RiggerGrounded&&At.X<-100&&At.Y>15);
    // Straight ahead with no gun, the hold touches nothing.
    for(int I=0;I<Mesh.Ref.GetNum();++I)CHECK(Gap(Whole(I),Rest[I])<1e-6);

    const int Hand=Mesh.Ref.FindBoneIndex(FName("hand_L"));
    P.Bell.Active=true;P.Bell.Moths[1].Health=50;P.Bell.Moths[1].At={700,180,260};
    for(int Weapon:{0,int(SteamGun::RotarySlot)})
    {
        P.Bell.Weapon=Weapon;FTransform Held;
        for(int I=0;I<240;++I)
        {
            P.View=FRotator(20*std::sin(I*.05),40*std::sin(I*.03),0);P.Position=FVector(I*1.5,20*std::sin(I*.1),167);
            Frame(I%50>25);CHECK(On&&Drawn);
            // The gun never moves in the hand, though it was drawn before the body was posed.
            const FTransform Grip=Gun.World.GetRelativeTransform(Whole(Hand)*Body.World);
            if(I>30)CHECK(Gap(Grip,Held)<.01);
            Held=Grip;
            if(I<60||I%50>25)continue;
            // It is out in front, on the character's right, and points along the aim. The mesh points down its own axis, undone by Fix.
            const FVector Way=(FTransform(Fix).Inverse()*Gun.World).R.RotateVector({1,0,0}),Out=Gun.World.T-P.RiggerOrigin;
            CHECK(Way.Dot(P.View.Vector())>.99);
            CHECK(Out.Z>90&&Out.Z<190&&Out.Dot(FRotator(0,P.View.Yaw,0).Vector())>20);
        }
        P.View=FRotator(0,0,0);P.Position=FVector(0,0,167);for(int I=0;I<120;++I)Frame();
        CHECK(Gun.World.T.Y>5&&(Whole(Hand)*Body.World).T.Y>5);
    }
    // The crosshair sits on the moth the player's own line of fire passes nearest.
    P.View=FRotator(std::atan2(93,std::hypot(700,180))/DegToRad,std::atan2(180,700)/DegToRad,0);
    for(int I=0;I<240;++I)Frame();
    const FVector To=P.Bell.Moths[1].At-At;CHECK(To.Dot(Angle.Vector())/To.Size()>std::cos(.05*DegToRad));
    // The same on the street's cicadas. The gun is still drawn from the player's eye.
    P.Bell.Street=true;P.Bell.Cicadas[7]={{1200,-300,420},true};
    P.View=FRotator(std::atan2(253,std::hypot(1200,300))/DegToRad,std::atan2(-300,1200)/DegToRad,0);
    for(int I=0;I<240;++I)Frame();
    {
        const FVector D=P.Bell.Cicadas[7].At-At;CHECK(D.Dot(Angle.Vector())/D.Size()>std::cos(.05*DegToRad));
        CHECK(ThirdPerson::Sight(&P,At,Angle)<-5&&(At-P.Position).Size()<1e-9&&std::fabs(Angle.Yaw-P.View.Yaw)<1e-9);
    }
    P.Bell.Street=false;
    // The older weapons have no grip, so they keep first person and give the view back.
    P.Bell.Weapon=2;Frame();CHECK(!On&&P.RiggerView==0);P.Bell.Weapon=0;Frame();CHECK(On&&P.RiggerView==4);
    P.Bell.Active=false;for(int I=0;I<60;++I)Frame();
    // Back against a wall: first person until there is room, without forgetting the player's choice.
    P.bCity=true;P.Wall=-20;for(int I=0;I<30;++I)Frame();CHECK(!On&&P.RiggerView==0&&!P.RiggerGrounded);
    P.Wall=-900;for(int I=0;I<90;++I)Frame();CHECK(On&&P.RiggerView==4);
    // Whoever is in the camera's way is not drawn, all of them and nobody else, and they come back whatever takes the camera away.
    {
        P.View=FRotator(0,0,0);P.Position=FVector(0,0,167);for(int I=0;I<120;++I)Frame();
        const FVector Near=(At+P.RiggerOrigin)*.5;
        UProceduralMeshComponent Parts[8];P.Shapes.All={{"Pil1T",{&Parts[0]}},{"Pil1H",{&Parts[1]}},{"Pil10T",{&Parts[2]}},{"Porch",{&Parts[3]}},
            {"Win1T",{&Parts[4]}},{"Win1Key",{&Parts[5]}},{"Win10T",{&Parts[6]}},{"WingL1",{&Parts[7]}}};
        for(int I=0;I<11;++I)P.StreetPeople.Add(FVector(900,0,162));
        P.StreetPeople[1]=FVector(Near.X,Near.Y,162);
        auto Stand=[](USceneComponent& C,double X,double Y,double Tall){C.World.T=FVector(X,Y,0);C.Bounds={FVector(X,Y,Tall/2),FVector(24,24,Tall/2)};};
        USkeletalMeshComponent Man,Coat,Own,Pistol;UPrimitiveComponent Body0;USceneComponent Works;
        Man.Kids={&Coat};Coat.LeaderPoseComponent=&Man;Works.Kids={&Body0};Body0.Seen=false; // the porter near by: its parts are drawn and its shell is not
        P.Cast0={&Man,&Coat,&Own,&Pistol};
        Stand(Man,At.X,At.Y,178);Stand(Own,0,0,178);Stand(Pistol,Near.X,Near.Y,30);Stand(Works,Near.X,Near.Y,0);Stand(Body0,Near.X,Near.Y,190);
        auto Turn=[&]{ThirdPerson::Machine(&P,&Works,&Body0);Frame();};
        for(int I=0;I<40;++I)Turn();
        CHECK(On&&Parts[0].Out&&Parts[1].Out&&Parts[1].Shadow&&!Parts[2].Out&&!Parts[3].Out);
        CHECK(Parts[4].Out&&Parts[5].Out&&!Parts[6].Out&&!Parts[7].Out);
        CHECK(Man.Out&&Coat.Out&&Body0.Out&&!Own.Out&&!Pistol.Out);
        P.bInventory=true;Turn();CHECK(!On&&!Parts[0].Out&&!Parts[1].Shadow&&!Parts[5].Out&&!Man.Out&&!Coat.Out&&!Body0.Out);
        P.bInventory=false;Turn();CHECK(On&&Parts[0].Out&&Man.Out&&Body0.Out);
        Stand(Man,-900,0,178);P.StreetPeople[1]=FVector(900,0,162);Turn();CHECK(!Man.Out&&!Coat.Out&&!Parts[0].Out&&Body0.Out);
        // The tram and the menus never ask for the camera. The key's own check lets everybody back in.
        ++GFrameCounter;++GFrameCounter;ThirdPerson::Input(&P,&PC);CHECK(!Body0.Out);
        ThirdPerson::State(&P).People.clear();P.StreetPeople.clear();P.Cast0.clear();P.Shapes.All.clear();Works.Kids.clear();Stand(Works,900,0,0);
        Stand(Body0,900,0,190);for(int I=0;I<40;++I)Frame();
        ThirdPerson::State(&P).Machines.clear(); // they end with this block
    }
    P.bInventory=true;Frame();CHECK(!On);P.bInventory=false;Frame();CHECK(On);
    // The blade, with the mesh turned by its import. It stays in the hand and gives way to a gun and to first person.
    {
        for(int I=0;I<70;++I)Frame(); // no model, no blade, whatever the first person's hand says
        ViewHands::Player().Blade=true;for(int I=0;I<70;++I)Frame();CHECK(P.Cast0.empty());
        for(int I=0;I<Mesh.Ref.GetNum();++I)CHECK(Gap(Whole(I),Rest[I])<1e-6);
        P.Cast0={&First};
        for(int I=0;I<120;++I)Frame();
        CHECK(P.Cast0.size()==2);auto& Edge=*P.Cast0[1];
        auto Tip=[&]{return Edge.World.TransformPosition(FVector(0,36,0))-Edge.World.TransformPosition(FVector(0,0,0));};
        // The stand-in's palms face ahead, so there it points to the left.
        const FVector Left=FRotator(0,Heading-90,0).Vector();
        CHECK(Edge.Seen&&Tip().Dot(Left)>20);
        FTransform Kept;
        for(int I=0;I<120;++I)
        {
            P.View=FRotator(0,40*std::sin(I*.03),0);P.Position=FVector(I*1.5,0,167);Frame(I%50>25);
            const FTransform Grip=Edge.World.GetRelativeTransform(Whole(Hand)*Body.World);if(I)CHECK(Gap(Grip,Kept)<.01);Kept=Grip;
            CHECK((Edge.World.T-(Whole(Hand)*Body.World).T).Size()<14);
        }
        // Put away: it goes at the belt, and the arm comes back to the walk.
        ViewHands::Player().Blade=false;bool Seen=true;
        for(int I=0;I<60;++I){Frame();if(Seen&&!Edge.Seen){const FVector At1=(Whole(Hand)*Body.World).T-P.RiggerOrigin;CHECK(At1.Dot(FRotator(0,Heading,0).Vector())>12);}Seen=Edge.Seen;}
        CHECK(!Seen);for(int I=0;I<Mesh.Ref.GetNum();++I)CHECK(Gap(Whole(I),Rest[I])<1e-6);
        ViewHands::Player().Blade=true;for(int I=0;I<60;++I)Frame();CHECK(Edge.Seen);
        // A gun takes the hand at once, and leaves it empty for the blade again.
        P.Bell.Active=true;for(int I=0;I<30;++I)Frame();CHECK(!Edge.Seen&&Drawn);
        P.Bell.Active=false;for(int I=0;I<90;++I)Frame();CHECK(Edge.Seen);
        // Nobody sees it when the view is not the player's.
        P.bInventory=true;Frame();CHECK(!On&&!Edge.Seen);P.bInventory=false;Frame();CHECK(On&&Edge.Seen);
        ViewHands::Player().Blade=false;for(int I=0;I<60;++I)Frame();
    }
    // Longer arms and larger hands, put on after everything else (PlayerBuild.inl). The gun is aimed as before, and both hands touch it where they did.
    {
        CHECK(Build.Bind(Mesh.Ref)&&Build.Bones.Num()>8);
        auto Joint=[&](const char* N){return Whole(Mesh.Ref.FindBoneIndex(FName(N))).T;};
        auto Knuckles=[&]{return (Joint("digit1_0_L")+Joint("digit2_0_L")+Joint("digit3_0_L")+Joint("digit4_0_L"))*.25;};
        auto Upper=[&](const char* E){const std::string S(E);return (Joint(("upper"+S).c_str())-Joint(("lower"+S).c_str())).Size();};
        P.Bell.Active=true;P.View=FRotator(0,0,0);double Worst=0;
        for(int Weapon:{0,int(SteamGun::RotarySlot)})for(double Part:{0.,.25,.4,.55,.7,.85})for(double Pitch:{-35.,0.,35.})
        {
            const auto Kit=ThirdPerson::Outside(Weapon);
            P.Bell.Weapon=Weapon;Load=Part>0?Kit.LoadSeconds()*(1-Part)+1e-3:0;P.View=FRotator(Pitch,0,0);
            Longer=false;for(int I=0;I<90;++I)Frame();
            const FTransform Was=Gun.World;const FVector Right=Knuckles(),Left=Joint("digit1_2_R");const double Arm=Upper("_L");
            Longer=true;Frame();
            CHECK(Gap(Gun.World,Was)<.05);
            CHECK((Knuckles()-Right).Size()<.1);
            CHECK(std::fabs(Upper("_L")/Arm-1.06)<.003&&std::fabs(Upper("_R")/Arm-1.06)<.01);
            ThirdPerson::FHeld H;H.Weapon=Weapon;H.Load=Load;
            if(ThirdPerson::LeftOwned(H)>.999)Worst=std::fmax(Worst,(Joint("digit1_2_R")-Left).Size());
        }
        CHECK(Worst<.1);
        // The hands with a man's thickness: gun and aim stay, the hand moves as far as its table says, and the thin ones come back with the asset.
        USkeletalMesh Glove;Glove.Name="SK_Rigger_BodyHands";USkeletalMeshComponent Worn;Worn.Mesh=&Glove;P.Cast0.push_back(&Worn);
        for(const int Weapon:{0,int(SteamGun::RotarySlot)})
        {
            P.Bell.Weapon=Weapon;Load=0;P.View=FRotator(0,0,0);auto& S=ThirdPerson::State(&P);
            S.Dressed=&Mesh;S.Thick=false;for(int I=0;I<90;++I)Frame();
            const FTransform Was=Gun.World;const FVector Thin=Knuckles();const FQuat Laid=Whole(Hand).R;
            S.Dressed=nullptr;Frame();CHECK(S.Thick);
            CHECK(Gap(Gun.World,Was)<.01);
            const auto& Give=ThirdPerson::Eased(Weapon,true);
            CHECK(std::fabs((Knuckles()-Thin).Size()-ThirdPerson::Size({Give.Move[0],Give.Move[1],Give.Move[2]}))<.02);
            const double Turned=2*std::acos(std::fmin(1,std::fabs((Laid.Inverse()*Whole(Hand).R).W)))/DegToRad;
            CHECK(std::fabs(Turned-ThirdPerson::Size({Give.Turn[0],Give.Turn[1],Give.Turn[2]}))<.1);
            const double Arm=Upper("_L");CHECK(Arm>0);
        }
        P.Cast0.pop_back();ThirdPerson::State(&P).Dressed=nullptr;
        // Gun put away: the longer arm goes home as smoothly as the old one.
        Load=0;double Jump[2]{};
        for(int L=0;L<2;++L)
        {
            Longer=L;P.Bell.Active=true;for(int I=0;I<120;++I)Frame();
            P.Bell.Active=false;FVector Last=Whole(Hand).T;
            for(int I=0;I<60;++I){Frame();const FVector To1=Whole(Hand).T;Jump[L]=std::fmax(Jump[L],(To1-Last).Size());Last=To1;}
        }
        CHECK(Jump[1]<Jump[0]*1.1+.5);
        // The blade stays in the larger hand.
        ViewHands::Player().Blade=true;for(int I=0;I<120;++I)Frame();
        auto& Edge=*P.Cast0[1];CHECK(Edge.Seen);
        const FVector Touch=Knuckles();const FTransform Is=Whole(Hand);
        const FVector Far=(FTransform(Is.R,Is.T)*Body.World).T;CHECK((Edge.World.T-Far).Size()<15);
        const double Near=((FTransform(FQuat::Identity,Touch)*Body.World).T-Edge.World.T).Size();
        Longer=false;Frame();const double Before=((FTransform(FQuat::Identity,Knuckles())*Body.World).T-Edge.World.T).Size();
        CHECK(std::fabs(Near-Before)<.05);
        // A body that trails the game's position takes the blade and the gun with it, and the grip doesn't move in the hand.
        for(const bool Armed:{false,true})
        {
            P.Bell.Active=Armed;Trail=FVector(0,0,0);for(int I=0;I<120;++I)Frame();
            auto Grip=[&]{return (Armed?Gun.World:Edge.World).GetRelativeTransform(Whole(Hand)*Body.World);};
            const FTransform Kept=Grip();
            for(int I=0;I<60;++I){Trail=FVector(17*std::sin(I*.1),9*std::cos(I*.1),0);Frame();CHECK(Gap(Grip(),Kept)<.01);}
            Trail=FVector(0,0,0);Frame();CHECK(Gap(Grip(),Kept)<.01);
        }
        P.Bell.Active=false;ViewHands::Player().Blade=false;for(int I=0;I<60;++I)Frame();
    }
    // The pad's press is the view's alone. F2 again goes back.
    PC.Held=PC.Pressed=true;CHECK(ThirdPerson::Input(&P,&PC));PC=APlayerController();Frame();CHECK(!On&&P.RiggerView==0);
    std::printf("game code passed\n");
}
'''
STUBS=('CoreMinimal.h','Tide.h','Templates/Function.h','Components/PoseableMeshComponent.h','Components/SkinnedMeshComponent.h','Components/SkeletalMeshComponent.h','ProceduralMeshComponent.h','Engine/SkeletalMesh.h','Engine/SkinnedAsset.h',
    'Engine/World.h','GameFramework/PlayerController.h','InputCoreTypes.h','Misc/CommandLine.h','Misc/Parse.h')
with tempfile.TemporaryDirectory() as T:
    T=Path(T);jobs=[]
    (T/'Engine.h').write_text(ENGINE)
    for s in STUBS:
        f=T/'stub'/s;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(f'#include "{(T/"Engine.h").as_posix()}"\n')
    # The real Tide.h sits beside the source, where a quoted include would find it first.
    src=T/'src';src.mkdir()
    for n in ('ThirdPerson.h','ThirdPersonView.h','ThirdPerson.cpp','SteamPistol.h','SteamGrip.inl','CapstanGrip.inl','ViewHands.h','ViewFlow.h','ViewTorso.h','PlayerBuild.inl'):(src/n).write_bytes((R/'Source/Torrid'/n).read_bytes())
    for name,code in(('maths',MATHS),('game',GLUE)):
        (T/f'{name}.cpp').write_text(code)
        jobs.append((name,subprocess.Popen(['g++','-std=c++20','-O1','-Wall','-Wextra','-Wshadow','-Werror','-I',src,'-I',T/'stub',T/f'{name}.cpp','-o',T/name])))
    for name,j in jobs:
        if j.wait():raise SystemExit(f'{name} did not compile')
    for name,_ in jobs:
        if subprocess.run([T/name]).returncode:raise SystemExit(f'{name} failed')

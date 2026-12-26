// The ice porter's haul over the drawn street, without Unreal: the cart (ThawCart.h), her body (HaulBody.h) and the ground
// (HaulGround.h) as the game runs them. Tools/test_haul.py builds and checks it; Tools/thaw_cart/street.py films what it writes.
//
// haul STREET FPS HOLD_SECONDS HOLD_AT [CLIPS NAMES FRAMES]
// STREET: the triangles of haul_street.npz as doubles. She is stopped for HOLD_SECONDS once she is past HOLD_AT (0: never).
// CLIPS: her pulling and her waiting clip, for each its frame count, 61, and frames * 61 * (place, turn) in Blender's frame, cm.
// They are not in the repository; without them she walks a made-up walk with the same footfalls. Prints one line of CSV a frame.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include "HaulBody.h"
#include "ThawCart.h"
using B=FHaulBody;
using V3=B::V3;
constexpr double Pace=1.11,Lane=2.47,Bar=1.25,Pi=3.14159265358979;
// Height() of Borough.cpp, and the pitch her haul leads to
static double High(double X,double Y){return 6.6*std::sin(X*.0033+Y*.002)+3.4*std::cos(Y*.0051)+.14*std::sin(X*.018-Y*.027)+.042*std::sin(Y*.089+X*.052);}
static double Grade(double X,double Y){const double Cx=-1327.273804,Cy=310.242434,Ax=.11120746,Ay=.99379721;return High(Cx+Ax*X-Ay*Y,Cy+Ay*X+Ax*Y)-High(Cx,Cy);}
struct FClip{int Count=0;std::vector<B::FBone> Bones;};

// A stand-in for her clips: feet that come down, stand and swing when hers do, hands on the bar, everything else at rest.
static void MadeUp(B::FBone (&Now)[B::Bones],double Phase,double Walks)
{
    static const V3 Rest[B::Bones]={{0,0,80},{0,0,92},{0,0,108},{0,0,132},{0,0,138},{-3,0,128},{-16,0,128},{-24,4,104},{-27.5,-20.8,104.4},{3,0,128},{16,0,128},{24,4,104},{27.5,-20.8,104.4},
        {-9,0,79},{-9,-3,46},{-9,0,10.2},{9,0,79},{9,-3,46},{9,0,10.2}};
    for(int I=0;I<B::Bones;++I)Now[I]={Rest[I],B::Q4()};
    const B::FGait G=B::Walk();
    for(int S=0;S<2;++S)
    {
        double T=Phase-G.Strike[S];T-=std::floor(T);
        const double Off=G.Reach-G.Stride*G.Stays[S],F=(T-G.Stays[S])/(1.-G.Stays[S]);
        const double Way=T<G.Stays[S]?G.Reach-G.Stride*T:Off+(G.Reach-Off)*F*F*(3.-2.*F);
        const double Up=T<G.Stays[S]?14.*std::pow(std::fmax(0.,(T-.35)/(G.Stays[S]-.35)),2.):14.*(1.-F)+8.*std::sin(F*Pi);
        V3& P=Now[S?B::FootR:B::FootL].P;
        P.Y=-Way*Walks;P.Z+=Up*Walks;
    }
}
static B::FBone Mirrored(const B::FBone& A){return {{A.P.X,-A.P.Y,A.P.Z},{-A.R.X,A.R.Y,-A.R.Z,A.R.W}};}
static B::FBone Mixed(B::FBone A,B::FBone C,double W)
{
    if(A.R.X*C.R.X+A.R.Y*C.R.Y+A.R.Z*C.R.Z+A.R.W*C.R.W<0)C.R={-C.R.X,-C.R.Y,-C.R.Z,-C.R.W};
    A.P=A.P+(C.P-A.P)*W;
    A.R=B::Q4{A.R.X+(C.R.X-A.R.X)*W,A.R.Y+(C.R.Y-A.R.Y)*W,A.R.Z+(C.R.Z-A.R.Z)*W,A.R.W+(C.R.W-A.R.W)*W}.Unit();
    return A;
}
// The end of her haul is a stop she knows of (HaulSoonStops, CartWorks.inl); the one on the way comes as a surprise.
template<class T> static void Warn(T& C,bool On){if constexpr(requires{C.Wary;})C.Wary=On;}
int main(int Count,char** Is)
{
    if(Count<5)return 2;
    const double Fps=std::atof(Is[2]),Hold=std::atof(Is[3]),HoldAt=std::atof(Is[4]),Dt=1./Fps;
    FHaulGround Ground;
    Ground.Lay(-29.5,1.5,-1.4,4.6);
    FILE* In=std::fopen(Is[1],"rb");
    if(!In)return 3;
    for(double T[3][3];std::fread(T,8,9,In)==9;)Ground.Add(T[0],T[1],T[2]);
    std::fclose(In);
    const double Seen=Ground.Finish(Grade,Grade);
    std::vector<std::string> Names;
    FClip Clips[2];
    int At[B::Bones]={},Whole=0;
    std::vector<int> Hangs;
    if(Count>6)
    {
        FILE* List=std::fopen(Is[6],"r");char Word[99];
        if(!List)return 3;
        while(std::fscanf(List,"%98s",Word)==1)Names.push_back(Word);
        std::fclose(List);Whole=int(Names.size());
        In=std::fopen(Is[5],"rb");
        if(!In)return 3;
        for(auto& C:Clips)
        {
            int Size[2];
            if(std::fread(Size,4,2,In)!=2 || Size[1]!=Whole)return 3;
            C.Count=Size[0];C.Bones.resize(std::size_t(Size[0])*Whole);
            if(std::fread(C.Bones.data(),sizeof(B::FBone),C.Bones.size(),In)!=C.Bones.size())return 3;
        }
        std::fclose(In);
        for(int I=0;I<B::Bones;++I)for(int K=0;K<Whole;++K)if(Names[K]==B::Name(I))At[I]=K;
        // What the solver doesn't turn goes with the bone it hangs on.
        for(int K=0;K<Whole;++K)
        {
            const std::string& N=Names[K];
            int On=N=="root"?-1:N=="breath"?int(B::Chest):N.find("digit")==0?(N.back()=='L'?int(B::HandL):int(B::HandR)):int(B::Head);
            for(int I=0;I<B::Bones;++I)if(At[I]==K)On=I;
            Hangs.push_back(On);
        }
    }
    FILE* Out=Count>7?std::fopen(Is[7],"wb"):nullptr;
    // Seen in a mirror she has to do the same: the game's import mirrors her in Y.
    B Body,Glass;Glass.F={0,1,0};
    B::FBone Rest[B::Bones],Other[B::Bones];
    if(Whole)for(int I=0;I<B::Bones;++I)Rest[I]=Clips[1].Bones[At[I]];else MadeUp(Rest,0.,0.);
    for(int I=0;I<B::Bones;++I)Other[I]=Mirrored(Rest[I]);
    Body.Bind(Rest);Glass.Bind(Other);
    FThawCart Cart;FThawCart::FPlace Place;
    double X=-27.-Bar,Held=0.,Phase=0.,Step=1.,Fade=1.,From=1.,Since=1.;bool Walked=true;
    Place.X=X;Place.Y=Lane;Place.Floor=Ground.At(X,Lane);
    Cart.Put(&Ground,Place,Pace);
    std::puts("t,x,mara,cart,speed,pull,slip,footL,footR,groundL,groundR,pelvis,barL,barR,phase,wayL,wayR,mirror,tilt,drive,barpush,lever,wound,lifted,lowered");
    const int Haul=int(((-3.3-Bar-X)/Pace+Hold)*Fps);
    for(int I=1;I<=Haul;++I)
    {
        double Go=Pace;
        if(Hold>Held && X+Bar>HoldAt){Go=0.;Held+=Dt;}
        X+=Go*Dt;Place.X=X;Place.Floor=Ground.At(X,Lane);
        Warn(Cart,X+Bar+Pace*.6>=-3.3);
        Cart.Tick(Dt,Go,false,&Ground,Place);
        // As PorterMoves (StoryMotion.inl) and StoryAnim.cpp choose, run and fade her clips.
        const bool Walks=Cart.HerSpeed>.12;
        if(Walks!=Walked)
        {
            if(Walks && Fade<.2)Phase=B::SetOff(B::Walk());
            Walked=Walks;Since=0.;From=Fade;
        }
        B::Steps(Step,Cart.HerSpeed,Dt);
        Phase+=Cart.HerSpeed*Dt/1.1945/Step;Phase-=std::floor(Phase);
        Since=std::fmin(1.,Since+Dt/.35);
        Fade=From+((Walks?1.:0.)-From)*Since*Since*(3.-2.*Since);
        auto Clip=[&](int K)
        {
            const FClip &A=Clips[0],&C=Clips[1];
            const double Q=Phase*A.Count;const int F=int(Q)%A.Count,N=(F+1)%A.Count;
            return Mixed(C.Bones[std::size_t(std::size_t(I*60./Fps)%C.Count)*Whole+K],Mixed(A.Bones[std::size_t(F)*Whole+K],A.Bones[std::size_t(N)*Whole+K],Q-std::floor(Q)),Fade);
        };
        B::FBone Now[B::Bones],Was[B::Bones];
        if(Whole)for(int K=0;K<B::Bones;++K)Now[K]=Clip(At[K]);else MadeUp(Now,Phase,Fade);
        for(int K=0;K<B::Bones;++K){Was[K]=Now[K];Other[K]=Mirrored(Now[K]);}
        B::FStreet Street;
        Street.Ground=&Ground;Street.X=X+Bar;Street.Y=Lane;Street.Rx=0;Street.Ry=-1;Street.Floor=Ground.At(Street.X,Lane);Street.Holds=1;Street.Step=Step;
        B::Take(Street,Cart,Place.Floor);
        Body.Solve(Now,Street,B::Walk(),Phase,Walks,Dt);
        Glass.Solve(Other,Street,B::Walk(),Phase,Walks,Dt);
        double Apart=0.;
        for(int K=0;K<B::Bones;++K)
        {
            const B::FBone M=Mirrored(Other[K]);
            Apart=std::fmax(Apart,(M.P-Now[K].P).Size()+30.*(1.-std::fabs(M.R.X*Now[K].R.X+M.R.Y*Now[K].R.Y+M.R.Z*Now[K].R.Z+M.R.W*Now[K].R.W)));
        }
        const double Up=(Place.Floor-Street.Floor)*100.,Floor=Street.Floor*100.;
        auto Under=[&](const V3& P){return Ground.At(Street.X-P.Y*.01,Lane-P.X*.01)*100.;};
        // How far a hand is from its place on the bar, wherever the cart has taken that.
        double Off[2];
        for(int S=0;S<2;++S)
        {
            const V3 H=Now[S?B::HandR:B::HandL].P;
            const double P[3]={S?.275:-.275,FThawCart::HerY-.25,.98};double Q[3];
            Cart.Carry(P,Q);
            Off[S]=(H-V3{Q[0]*100.,(Q[1]-FThawCart::HerY)*100.,Q[2]*100.+Up}).Size();
        }
        std::printf("%.4f,%.4f,%.5f,%.5f,%.4f,%.2f,%.4f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.4f,%.3f,%.3f,%.6f,%.5f,%.2f,%.2f,%.3f,%.2f,%.2f,%.2f\n",I*Dt,Street.X,Cart.Mara,Cart.Cart,Cart.HerSpeed,Cart.Pull,Body.Slip,
            Now[B::FootL].P.Z+Floor,Now[B::FootR].P.Z+Floor,Under(Now[B::FootL].P),Under(Now[B::FootR].P),Now[B::Pelvis].P.Z+Floor,Off[0],Off[1],Phase,
            Street.X*100.-Now[B::FootL].P.Y,Street.X*100.-Now[B::FootR].P.Y,Apart,Cart.Pitch,Cart.Drives[0]+Cart.Drives[1],Cart.BarPush,Cart.Lever,Cart.Wound,Cart.Lifted,Cart.Lowered);
        if(!Out || !Whole)continue;
        const double Head[4]={Street.X,Street.Floor,Place.X,Place.Floor};
        std::fwrite(Head,8,4,Out);
        for(int K=0;K<Whole;++K)
        {
            B::FBone Q=Clip(K);
            if(const int P=Hangs[K];P>=0){const B::Q4 By=(Now[P].R*Was[P].R.Back()).Unit();Q={Now[P].P+By.Turn(Q.P-Was[P].P),(By*Q.R).Unit()};}
            std::fwrite(&Q,8,7,Out);
        }
        for(int K=0;K<FThawCart::Bones;++K){const auto M=Cart.Move(K);const double Row[10]={M.At[0],M.At[1],M.At[2],M.A,M.B,M.C,M.Shift[0],M.Shift[1],M.Shift[2],M.Size};std::fwrite(Row,8,10,Out);}
        const double Run[2]={Cart.RunA(),Cart.RunB()};
        std::fwrite(Run,8,2,Out);
    }
    if(Out)std::fclose(Out);
    const double Work=Cart.HerWork,Hard=Cart.HardestPull;
    // She lets go; it rolls to its parking place by itself, as ParkCart has it, and stands.
    double Tilt=0.,Early=0.;
    for(int I=1;I<=int(6.*Fps);++I)
    {
        const double T=std::fmin(1.,I*Dt/2.),F=T*T*(3.-2.*T),Px=Place.X,Py=Place.Y;
        Place.X=X+(-3.3-X)*F;Place.Y=Lane+(.45-Lane)*F;Place.Yaw=Pi*.5*(1.-F);Place.Floor=Ground.At(Place.X,Place.Y);
        Cart.Tick(Dt,((Place.X-Px)*std::sin(Place.Yaw)-(Place.Y-Py)*std::cos(Place.Yaw))*Fps,true,&Ground,Place);
        Tilt=std::fmax(Tilt,std::fabs(Cart.Pitch)+std::fabs(Cart.Lean));Early=std::fmax(Early,Cart.Cart);
    }
    std::fprintf(stderr,"{\"seen\":%.4f,\"work\":%.1f,\"hard\":%.1f,\"parked\":%.4f,\"tilt\":%.4f,\"bed\":%.4f,\"early\":%.4f}\n",Seen,Work,Hard,Cart.Cart,Tilt,Cart.Heave,Early);
}

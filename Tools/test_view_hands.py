"""Check the first-person camera and hand motion outside Unreal: ViewHands.h alone, then ViewArms.inl on small stand-ins."""
from pathlib import Path
import subprocess,tempfile
R=Path(__file__).resolve().parents[1]

MOTION=r'''
#include "ViewHands.h"
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include <vector>
#define CHECK(x) do{if(!(x)){std::printf("FAILED line %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
using namespace ViewHands;
static double Far(const FArm& A,const FArm& B)
{
    double Worst=0;
    for(double D:{A.X-B.X,A.Y-B.Y,A.Z-B.Z,A.Pitch-B.Pitch,A.Yaw-B.Yaw,A.Roll-B.Roll})Worst=std::fmax(Worst,std::fabs(D));
    return Worst;
}
// A walk, a run, a hard look round, a strafe and a stop.
static FWalk Player(double T,double Dt,double& Walked)
{
    FWalk W;W.Dt=Dt;
    W.Ahead=1.5*Ease(T,.5,.8)+4.46*Ease(T,2,2.3)-5.96*Ease(T,4,4.3);
    W.Right=2*(Ease(T,3,3.2)-Ease(T,3.6,3.8));
    W.Yaw=170*Ease(T,1.2,1.5)+30*std::sin(T*2);W.Pitch=35*std::sin(T*1.3);
    Walked+=std::hypot(W.Ahead,W.Right)*Dt;W.Walked=Walked;W.Ground=.4*Ease(T,2.5,3.5);
    return W;
}
static void SlowFist()
{
    // The fist opens over .38 s when the right hand goes for the seed.
    {
        FView O;FWalk Q;Q.Dt=1/60.;double Shut=1;
        for(int F=0;F<200;++F){O.Step(Q);O.Play(Rest,0,1);O.Hands(1/60.);}
        CHECK(O.Hold[1].Now.Fist>.98);
        for(int F=1;F<=96;++F)
        {
            O.Step(Q);O.Play(Seed,F/60.,FSeed::End);O.Hands(1/60.);
            const double G=O.Hold[1].Now.Fist;CHECK(G<=Shut&&Shut-G<.08);Shut=G;
            if(F==11)CHECK(G>.3);
            if(F==23)CHECK(G<1e-9);
        }
        // A post on the left takes both hands down in the middle of it, and they come back.
        Q.Room[0]=.04;double Drop[2]={};
        for(int F=1;F<=70;++F){O.Step(Q);O.Play(Seed,.8,FSeed::End);O.Hands(1/60.);}
        for(int J:{0,1})Drop[J]=O.Hold[J].At.P[2]-(J?FSeed::Right(.8):FSeed::Left(.8)).P[2];
        CHECK(Drop[0]<-33&&Drop[1]<-33&&std::fabs(Drop[0]-Drop[1])<1e-9);
        Q.Room[0]=9;for(int F=1;F<=240;++F){O.Step(Q);O.Play(Seed,FSeed::End,FSeed::End);O.Hands(1/60.);}
        CHECK(std::fabs(O.Hold[0].At.P[2]-FSeed::Left(FSeed::End).P[2])<.05);
    }
}
// The second set of finger motion: -TendonHands.
static void Tendons()
{
    double Ends[3][2]={};int Row=0;
    for(int Hz:{30,60,144})
    {
        FView V;V.Lively=false;V.Tendons=true;FWalk W;W.Dt=1./Hz;
        const auto Pass=[&](double Sec,int What,double End){for(int F=1;F<=int(Sec*Hz+.5);++F){V.Step(W);V.Play(What,What==Rest?0:F*W.Dt,End);V.Hands(W.Dt);}};
        Pass(2,Rest,1);
        for(int D=0;D<5;++D)for(int J=0;J<3;++J){CHECK(V.Shut(1,D,J)>.999&&V.Shut(1,D,J)<=1);CHECK(std::fabs(V.Bent(1,D,J)-.25)<.02);CHECK(V.Shut(0,D,J)==0);}
        // Opened for the reach, then closing again. Nothing goes past where it touches, no finger jumps, and all have landed after .45 s.
        double Out=0;for(int F=1;F<=int(.6*Hz+.5);++F){V.Step(W);V.Play(Reach,F*W.Dt,1.6);V.Hands(W.Dt);Out=std::fmin(Out,V.Bent(1,1,0));}
        for(int D=0;D<5;++D)CHECK(V.Shut(1,D,1)<.02);
        CHECK(Out<-3&&Out>-FTendon::Far); // let go, the fingers spring out past where they rest
        double Old=0,Early=0,Most=0;bool Order=true;
        for(int F=1;F<=Hz*45/100+1;++F)
        {
            V.Step(W);V.Play(Rest,0,1);V.Hands(W.Dt);
            const double M=V.Shut(1,1,1);CHECK(M<=1&&M-Old<=13.*W.Dt+1e-9);Old=M;
            if(M>.1&&M<.9)Order=Order&&V.Shut(1,1,0)<=M&&V.Shut(1,1,2)<=M+1e-9;
            CHECK(V.Shut(1,0,1)==Closing(0,V.Hold[1].Now.Fist)); // the thumb keeps its fitted timing
            Early=std::fmax(Early,std::fabs(M-Closing(1,V.Hold[1].Now.Fist)));
            if(F>Hz/6)for(int D=0;D<5;++D)for(int J=0;J<3;++J)Most=std::fmax(Most,V.Bent(1,D,J)); // before that it still lets go of the grasp
        }
        CHECK(Order&&Old>.999&&V.Shut(1,4,2)>.999&&Early<.42&&Most<8);
        // Walking, the open hand's fingertips trail behind it by a little. The closed ones hardly stir.
        double Low[2]={9,9},High[2]={-9,-9};
        for(int F=0;F<4*Hz;++F)
        {
            W.Ahead=1.5;W.Walked+=1.5*W.Dt;V.Step(W);V.Play(Rest,0,1);V.Hands(W.Dt);
            if(F>Hz)for(int I=0;I<2;++I){Low[I]=std::fmin(Low[I],V.Bent(I,1,2));High[I]=std::fmax(High[I],V.Bent(I,1,2));}
        }
        CHECK(High[0]-Low[0]>5&&High[0]-Low[0]<24&&High[1]-Low[1]<.8);
        Ends[Row][0]=High[0];Ends[Row][1]=Low[0];++Row;
        // Turned off again, the fingers are where the first set has them.
        V.Tendons=false;for(int D=0;D<5;++D)CHECK(V.Shut(1,D,0)==Closing(D,V.Hold[1].Now.Fist)&&V.Bent(1,D,0)==V.Hold[1].Now.Finger[D]);
    }
    for(int R=1;R<3;++R)for(int K:{0,1})CHECK(std::fabs(Ends[R][K]-Ends[0][K])<.6);
    CHECK(!FView().Tendons);
    // Standing, the open hand rolls shut from the little finger to the index. A step ends it, and the closed hand takes no part.
    {
        FView V;V.Tendons=true;FWalk W;W.Dt=1/60.;double First[5]={},Peak=0;
        for(int F=1;F<=60*6;++F)
        {
            V.Step(W);V.Play(Rest,0,1);V.Hands(W.Dt);
            for(int D=1;D<5;++D)if(!First[D]&&V.Cord[0].Curl[D][1].X>15)First[D]=F;
            Peak=std::fmax(Peak,V.Cord[0].Curl[4][1].X);CHECK(V.Bent(1,4,1)<8);
        }
        CHECK(First[4]>60&&First[3]>First[4]&&First[2]>First[3]&&First[1]>First[2]&&Peak>35);
        for(int D=0;D<5;++D)CHECK(std::fabs(V.Cord[0].Curl[D][1].X)<.5);
        W.Ahead=1.5;for(int F=0;F<600;++F){W.Walked+=1.5/60;V.Step(W);V.Play(Rest,0,1);V.Hands(W.Dt);if(F>60)CHECK(std::fabs(V.Cord[0].Curl[4][1].X)<.5);}
    }
    std::printf("cords: a walk moves the open fingertip %.1f to %.1f degrees\n",Ends[1][1],Ends[1][0]);
}
static void Flow()
{
    const auto Gap=[](const FPlace& A,const FPlace& B){return std::sqrt((A.P[0]-B.P[0])*(A.P[0]-B.P[0])+(A.P[1]-B.P[1])*(A.P[1]-B.P[1])+(A.P[2]-B.P[2])*(A.P[2]-B.P[2]));};
    // The step: .8 m and nearly two a second in the game's walk, near 1.9 m in its run, as people do.
    CHECK(StepLength(0)==.45&&std::fabs(StepLength(1.5)-Stride)<.001&&std::fabs(1.5/StepLength(1.5)-1.86)<.02&&StepLength(5.96)>1.85&&StepLength(5.96)<2);
    for(double V=0;V<8;V+=.1)CHECK(StepLength(V+.1)>=StepLength(V)&&StepLength(V+.1)-StepLength(V)<.05);
    // The arms go round loops, in turn, never quite the same way twice, and each comes back to its own side.
    double Same=0,Wide=0;
    for(int Hand=0;Hand<2;++Hand)for(double S=0;S<40;S+=.01)
    {
        const FPlace A=Running(S,Hand==1,false,1,1),B=Running(S+.01,Hand==1,false,1,1),C=Running(S+2,Hand==1,false,1,1);
        CHECK(Gap(A,B)<.8&&std::fabs(A.Q.W*A.Q.W+A.Q.X*A.Q.X+A.Q.Y*A.Q.Y+A.Q.Z*A.Q.Z-1)<1e-6&&(Hand?1:-1)*A.P[1]>10);
        Same=std::fmax(Same,Gap(A,C));Wide=std::fmax(Wide,Gap(A,Running(S+1,Hand==1,false,1,1)));
        for(int D=0;D<5;++D)CHECK(Gripping(S,Hand==1,D)<=0&&Gripping(S,Hand==1,D)>-10);
    }
    CHECK(Same>.8&&Same<7&&Wide>12);
    CHECK(Running(10,true,false,1,1).P[2]>Running(11,true,false,1,1).P[2]+7&&Running(11,false,false,1,1).P[2]>Running(10,false,false,1,1).P[2]+7);
    // The seed. While both hands have it, it is in one place for both, and it is in one hand only before and after.
    const auto At=[](const FPlace& A,const double(&In)[3]){double E[3];A.Q.Rotate(In,E);FPlace P;for(int K=0;K<3;++K)P.P[K]=A.P[K]+E[K];return P;};
    const auto Off=[&](double T){return Gap(At(FSeed::Left(T),FSeed::InLeft),At(FSeed::Right(T),FSeed::InRight));};
    for(double T=FSeed::Touch;T<FSeed::Free+.05;T+=.01)if(FSeed::Taken(T)>.1&&FSeed::Taken(T)<.9)CHECK(Off(T)<.45);
    CHECK(Off(.6)>2&&Off(FSeed::Free+.3)>4);
    CHECK(FSeed::Taken(FSeed::Touch-.03)==0&&FSeed::Taken(FSeed::Free+.05)==1);
    double Fast[2]={},Bends=0;
    for(double T=0;T<FSeed::End;T+=1/240.)for(int Hand=0;Hand<2;++Hand)
    {
        const double Step=Gap(Hand?FSeed::Right(T):FSeed::Left(T),Hand?FSeed::Right(T+1/240.):FSeed::Left(T+1/240.));
        CHECK(Step<.5);Fast[Hand]=std::fmax(Fast[Hand],Step*240);
        for(int D=0;D<5;++D)for(int J=0;J<3;++J)
        {
            const FJointPose A=FSeed::Joint(Hand==1,D,J,T),B=FSeed::Joint(Hand==1,D,J,T+1/240.);
            Bends=std::fmax(Bends,std::fmax(std::fabs(A.Flex-B.Flex),std::fmax(std::fabs(A.Turn-B.Turn),std::fabs(A.Lean-B.Lean))));
        }
    }
    CHECK(Bends<1.5);
    // The hand that takes it goes fastest before the middle of its way, and slowly at the seed.
    CHECK(Gap(FSeed::Right(FSeed::Touch-.02),FSeed::Right(FSeed::Touch))/.02<.35*Fast[1]);
    // The palm opens from the little finger to the index: each is further along the way to its own open pose.
    const auto Along=[](int D,double T){const double A=FSeed::Joint(false,D,1,0).Flex,B=FSeed::Joint(false,D,1,.72).Flex;return (FSeed::Joint(false,D,1,T).Flex-A)/(B-A);};
    for(int D=1;D<4;++D)CHECK(Along(D,.32)<Along(D+1,.32));
    // The fingers go into the seed's poses and out of them without a jump, and a hand round a handle keeps its grip.
    {
        FView O;FWalk Q;Q.Dt=1/60.;double Last=0;
        const auto Go=[&](int What,int Frames,double From){for(int F=0;F<Frames;++F){O.Step(Q);O.Play(What,What==Seed?From+F/60.:0,FSeed::End);O.Hands(Q.Dt);CHECK(std::fabs(O.Taking[0]-Last)<.09);Last=O.Taking[0];if(O.Blade)CHECK(O.Taking[1]==0);}};
        Go(Rest,30,0);CHECK(Last==0);Go(Seed,30,0);CHECK(Last==1&&O.Taking[1]==1);Go(Rest,30,0);CHECK(Last==0&&O.Taking[1]==0);
        O.Armed=true;Go(Rest,90,0);CHECK(O.Blade);Go(Seed,int(FSeed::End*60),0);CHECK(!O.Blade&&O.Taking[1]==1);Go(Rest,90,0);CHECK(O.Blade);
    }
    std::printf("seed: the left hand moves up to %.0f cm/s, the right %.0f, a joint %.0f degrees a second\n",Fast[0],Fast[1],Bends*240);
    // A glide starts where the hand was, at the speed it had, and ends exactly where it should.
    FGlide G;FPlace Goal;double X=0;
    for(int I=0;I<30;++I){Goal.P[0]=X=I*.5;G.Step(Goal,1/60.,false,0,false);}
    Goal.P[0]=0;double Was=X;for(int I=0;I<40;++I)
    {
        const double Now=G.Step(Goal,1/60.,I==0,.5,false).P[0];if(I==0)CHECK(Now>X+.3&&Now<X+.6);
        CHECK(std::fabs(Now-Was)<1.5);Was=Now;
    }
    CHECK(Was==0);
    // Each footstep sounds once, as the foot lands.
    FView V;FWalk W;W.Dt=1/60.;int Heard=0;
    for(int I=0;I<600;++I){W.Ahead=5.96;W.Walked+=5.96/60;V.Step(W);Heard+=V.Footfall();CHECK(!V.Footfall());}
    CHECK(Heard>=30&&Heard<=32);
}
static void Blade()
{
    FView V;FWalk W;W.Dt=1/60.;
    auto Run=[&](int Frames,int What=Rest,double End=1,bool Quick=false)
    {
        for(int F=1;F<=Frames;++F){V.Step(W);V.Play(What,What==Rest?0:F/60.,End);V.Hands(1/60.,false,Quick);}
    };
    // Nobody asked for a blade: the empty fist stays.
    Run(120);CHECK(!V.Blade&&V.Hold[1].Now.Hilt==0&&V.Swap<0);
    // Drawn out of sight. It appears only with the hand at its lowest, already closed round the handle, and nothing jumps.
    const auto Draw=[&](bool Want,int What,double End)
    {
        V.Armed=Want;const bool Was=V.Blade;double Deep=0,Old=V.Hold[1].Now.Z;int At=-1;
        for(int F=1;F<=50;++F)
        {
            V.Step(W);V.Play(What,What==Rest?0:F/60.,End);V.Hands(1/60.);
            const FArm& A=V.Hold[1].Now;CHECK(std::fabs(A.Z-Old)<4);Old=A.Z;Deep=std::fmax(Deep,RestR.Z-A.Z);
            if(V.Blade!=Was&&At<0){At=F;CHECK(Dip(V.Swap)>.99);}
            if(V.Blade)CHECK(A.Hilt==1&&A.Fist>.999);else CHECK(A.Hilt==0);
        }
        CHECK(At>=16&&At<=18&&Deep>13&&V.Swap<0);
    };
    Draw(true,Rest,1);CHECK(V.Blade);Run(120);CHECK(std::fabs(V.Hold[1].Now.Z-RestB.Z)<2.2);
    // The left hand's actions leave the blade where it is. The seed and the reach need the right hand empty, and it comes back after them.
    Run(30,Toll,.55);CHECK(V.Blade&&V.Swap<0);Run(30);
    for(int What:{int(Seed),int(Reach)})
    {
        Run(What==Seed?18:12,What,1.6);CHECK(!V.Blade);Run(60,What,1.6);CHECK(!V.Blade&&V.Hold[1].Now.Fist<1e-9&&V.Armed);
        Run(20);CHECK(V.Blade);Run(60);CHECK(V.Blade&&V.Swap<0);
    }
    // A change of mind at any moment never moves the hand by a jump, and ends as the player last asked.
    for(int Wait=1;Wait<34;++Wait)
    {
        V.Armed=false;double Old=V.Hold[1].Now.Z;
        for(int F=0;F<90;++F)
        {
            if(F==Wait)V.Armed=true;
            if(F==Wait+3)V.Armed=false;
            V.Step(W);V.Play(Rest,0,1);V.Hands(1/60.);CHECK(std::fabs(V.Hold[1].Now.Z-Old)<8);Old=V.Hold[1].Now.Z;
        }
        CHECK(!V.Blade&&V.Swap<0);V.Armed=true;Run(60);CHECK(V.Blade);
    }
    for(double T=.18;T<Risen;T+=.01)CHECK(std::fabs(Dip(Undip(Dip(T)))-Dip(T))<1e-9);
    // It reaches further than the fingers, so it goes down for a wall that the empty hand still clears, and all the way.
    W.Room[1]=.26;Run(60);CHECK(V.Hold[1].Now.Z<RestB.Z-12);W.Room[1]=.16;Run(60);CHECK(V.Hold[1].Now.Z<RestB.Z-21);
    V.Armed=false;W.Room[1]=.26;Run(300);CHECK(V.Hold[1].Now.Z>RestR.Z-2.5);
    // Its way in the hand is a proper frame.
    const auto Dot=[](const double* A,const double* B){return A[0]*B[0]+A[1]*B[1]+A[2]*B[2];};
    CHECK(std::fabs(Dot(HiltAlong,HiltAlong)-1)<.003&&std::fabs(Dot(HiltBack,HiltBack)-1)<.003&&std::fabs(Dot(HiltAlong,HiltBack))<.003);
}
static void Calm()
{
    FView V;FWalk W;W.Room[0]=W.Room[1]=9;W.Dt=1/60.;int What=Rest;double T=0;bool Quick=false;
    // One frame. The body's own arms and the first-person ones are never both in the picture.
    const auto Go=[&](int Frames){for(int F=0;F<Frames;++F){W.Walked+=W.Ahead*W.Dt;V.Step(W);V.Play(What,T+=W.Dt,1.6);V.Hands(W.Dt,false,Quick);if(V.Own>0)CHECK(V.Up.X<.45);if(V.Sunk())CHECK(V.Hold[0].Now.Z<RestL.Z-15&&V.Hold[1].Now.Z<RestR.Z-15);}};
    // Without the body to look at, putting the blade away leaves the fists where they were.
    V.Armed=false;Go(120);CHECK(!V.Eased()&&!V.Sunk()&&V.Own==0&&V.Up.X>.99);
    V.Peace=V.Armed=true;Go(120);CHECK(V.Blade&&!V.Calm()&&V.Own==0);
    // The hands are gone in two thirds of a second, not at once, and the body's arms are back in another third.
    V.Armed=false;int Gone=0;while(!V.Sunk()&&Gone<99){Go(1);++Gone;}CHECK(Gone>30&&Gone<48&&V.Calm()&&!V.Blade);Go(20);CHECK(V.Own==1);
    // A walk and a run don't bring them up.
    W.Ahead=1.5;Go(120);CHECK(V.Sunk());W.Ahead=5.96;Quick=true;for(int F=0;F<120;++F){Go(1);CHECK(V.Sunk()&&!V.Hold[0].Flow&&!V.Hold[1].Flow);}W.Ahead=0;Quick=false;Go(60);
    // An action brings up its own hand, the seed both, and they go down again after it.
    What=Reach;T=0;Go(40);CHECK(!V.Calm()&&V.Eased()&&!V.Sunk()&&V.Own==0&&V.Hold[1].What==Reach&&V.Hold[0].Now.Z<RestL.Z-15);
    What=Rest;Go(60);CHECK(V.Sunk()&&V.Own>.5);
    What=Seed;T=0;Go(60);CHECK(V.Hold[0].Flow&&V.Hold[1].Flow&&V.Own==0);What=Rest;Go(75);CHECK(V.Sunk()&&V.Own>.3);
    // Taken out, the blade is in the hand before the hand is in sight, standing or in a run.
    for(int Pass=0;Pass<2;++Pass)
    {
        W.Ahead=Pass?5.96:0;Quick=Pass==1;Go(90);V.Armed=true;
        for(int F=0;F<60;++F){Go(1);if(V.Up.X>.1)CHECK(V.Blade);}
        CHECK(V.Up.X>.95&&V.Own==0&&V.Hold[1].Flow==Quick&&V.Hold[1].Now.Hilt==1);V.Armed=false;
    }
    // Changing one's mind every few frames does no harm.
    for(int F=0;F<40;++F){V.Armed=!V.Armed;Go(3+F%7);}V.Armed=false;Go(90);CHECK(V.Sunk()&&V.Own==1);
}
static void LongIdle()
{
    // Ten minutes of standing still. Nothing jumps, nothing goes far, the fist only opens, and one hand fidgets at a time.
    {
        FView I;FWalk N;N.Dt=1/60.;const int Frames=36000;std::vector<double> Trace[4];int Kinds[2][FIdle::Fidgets]={},Was[2]={},Count=0;FArm Old[2];
        for(int F=0;F<Frames;++F)
        {
            I.Step(N);I.Play(Rest,0,1);I.Hands(1/60.);
            CHECK(!I.Idle.Hand[0].Kind||!I.Idle.Hand[1].Kind);
            for(int H=0;H<2;++H)
            {
                const FArm A=I.Hold[H].Now;const FArm& B=H?RestR:RestL;
                if(F>120)
                {
                    CHECK(std::fabs(A.X-B.X)<1.2&&std::fabs(A.Y-B.Y)<2&&std::fabs(A.Z-B.Z)<2.2);
                    CHECK(std::fabs(A.Pitch-B.Pitch)<8&&std::fabs(A.Yaw-B.Yaw)<7&&std::fabs(A.Roll-B.Roll)<28);
                    CHECK(Far(A,Old[H])<1.4&&Far({A.X,A.Y,A.Z},{Old[H].X,Old[H].Y,Old[H].Z})<.1);
                    for(int D=0;D<5;++D)CHECK(std::fabs(A.Finger[D]-Old[H].Finger[D])<4&&std::fabs(A.Finger[D])<48&&(!H||A.Finger[D]<=0));
                }
                Old[H]=A;
                const int K=I.Idle.Hand[H].Kind;if(K&&!Was[H]){++Kinds[H][K];++Count;}Was[H]=K;
            }
            if(F>=600&&F%6==0){Trace[0].push_back(Old[0].Roll);Trace[1].push_back(Old[1].Roll);Trace[2].push_back(Old[0].Finger[2]);Trace[3].push_back(Old[1].Finger[2]);}
        }
        for(int K=FIdle::Stretch;K<=FIdle::Twitch;++K)CHECK(Kinds[0][K]>2);
        for(int K=FIdle::Regrip;K<=FIdle::Tap;++K)CHECK(Kinds[1][K]>2);
        // No loop: against itself 2 to 120 s later no motion looks the same, and the two hands don't move alike.
        auto Alike=[](const std::vector<double>& A,const std::vector<double>& B,size_t Lag)
        {
            const size_t K=A.size()-Lag;double MA=0,MB=0,AB=0,AA=0,BB=0;
            for(size_t J=0;J<K;++J){MA+=A[J]/double(K);MB+=B[J+Lag]/double(K);}
            for(size_t J=0;J<K;++J){const double P=A[J]-MA,Q=B[J+Lag]-MB;AB+=P*Q;AA+=P*P;BB+=Q*Q;}
            return AB/std::sqrt(AA*BB);
        };
        double Worst=0;
        for(const auto& T:Trace)for(size_t Lag=60;Lag<=1200;++Lag)Worst=std::fmax(Worst,Alike(T,T,Lag));
        CHECK(Worst<.5);CHECK(std::fabs(Alike(Trace[0],Trace[1],0))<.3&&std::fabs(Alike(Trace[2],Trace[3],0))<.3);
        std::printf("idle: %d fidgets in 10 minutes, most like itself %.2f, hands alike %.2f and %.2f\n",Count,Worst,Alike(Trace[0],Trace[1],0),Alike(Trace[2],Trace[3],0));
        // An action in the middle of a fidget takes the arm over in .18 s and ends the fidget. Walking off lets it fade.
        for(const bool Act:{true,false})
        {
            while(!I.Idle.Hand[0].Kind||I.Idle.Hand[0].Age<.5){I.Step(N);I.Play(Rest,0,1);I.Hands(1/60.);}
            FArm Last=I.Hold[0].Now;FWalk G=N;
            for(int F=0;F<40;++F)
            {
                if(!Act)G.Ahead=2.2;
                I.Step(G);I.Play(Act?Toll:Rest,Act?.3:0.,.55);I.Hands(1/60.);
                CHECK(Far(I.Hold[0].Now,Last)<22&&(Act||Far(I.Hold[0].Now,Last)<2.5));Last=I.Hold[0].Now;
                if(Act&&F==12)CHECK(Far(Last,Frame(Toll,.3,.55))<1e-9&&Last.Finger[2]==0&&!I.Idle.Hand[0].Kind);
            }
            CHECK(!I.Idle.Hand[0].Kind);
            for(int F=0;F<200;++F){I.Step(N);I.Play(Rest,0,1);I.Hands(1/60.);}
        }
        // Breath runs faster and deeper after a run, and settles.
        const double Rested=I.Idle.Air;for(int F=0;F<600;++F)I.Step(N);const double Calm=I.Idle.Air-Rested;
        FWalk G=N;G.Ahead=6;for(int F=0;F<600;++F)I.Step(G);
        const double Spent=I.Idle.Air;for(int F=0;F<300;++F)I.Step(N);CHECK(2*(I.Idle.Air-Spent)>1.4*Calm);
    }
}
int main()
{
    // The spring gives the same answer in one step as in a thousand.
    FSpring A,B;A.Step(3,12,.7,.05);for(int I=0;I<1000;++I)B.Step(3,12,.7,.00005);
    CHECK(std::fabs(A.X-B.X)<1e-9&&std::fabs(A.Rate-B.Rate)<1e-7);
    A.Step(3,12,.7,9);CHECK(std::fabs(A.X-3)<1e-9);

    // The same walk looks the same at 30, 60 and 240 frames a second, and never leaves its limits.
    FArm Ends[3][3];FEye Eyes[3][3];int Row=0;
    for(int Rate:{30,60,240})
    {
        FView V;double Walked=0;int Stop=0;FEye Old;FArm Last[2];
        for(int I=0;I<Rate*5;++I)
        {
            const double T=double(I)/Rate;
            const FEye E=V.Step(Player(T,1./Rate,Walked));
            V.Play(Rest,0,1);V.Hands(1./Rate);
            CHECK(std::fabs(E.Up)<5&&std::fabs(E.Right)<1.8&&std::fabs(E.Roll)<2.5&&std::fabs(E.Pitch)<2.5&&E.Fov>=0&&E.Fov<=7.5);
            for(int S=0;S<2;++S)
            {
                const FArm Sway=V.Sway(S==1);
                CHECK(std::fabs(Sway.Yaw)<7&&std::fabs(Sway.Pitch)<6&&std::fabs(Sway.Y)<5&&std::fabs(Sway.Z)<8);
                if(I&&Rate==240)CHECK(Far(Sway,Last[S])<1);
                Last[S]=Sway;
            }
            if(I&&Rate==240)CHECK(std::fabs(E.Up-Old.Up)<.4&&std::fabs(E.Roll-Old.Roll)<.12);
            Old=E;
            if(Stop<3&&(I+1)%(Rate*3/2)==0){Eyes[Row][Stop]=E;Ends[Row][Stop++]=V.Sway(false);}
        }
        // Standing still again, the eye is back at its own height. The old bob stopped wherever the last step left it.
        FWalk Rested=V.In;Rested.Ahead=Rested.Right=0;Rested.Dt=1./Rate;
        for(int I=0;I<Rate*2;++I)V.Step(Rested);
        CHECK(std::fabs(V.Eye.Up)<.02&&std::fabs(V.Eye.Right)<.02&&std::fabs(V.Eye.Roll)<.02&&V.Eye.Fov<.02);
        ++Row;
    }
    for(int K=0;K<3;++K){CHECK(Far(Ends[1][K],Ends[2][K])<.45);CHECK(Far(Ends[0][K],Ends[2][K])<1.1);CHECK(std::fabs(Eyes[0][K].Up-Eyes[2][K].Up)<.9);}

    // The eye is lowest on the step sound and highest between two of them.
    FView W;double Walked=0;
    for(int I=0;I<480;++I){FWalk N;N.Dt=1/240.;N.Ahead=1.5;Walked+=1.5/240;N.Walked=Walked;W.Step(N);}
    auto At=[&](double M){FView V=W;FWalk N=W.In;N.Dt=1e-5;N.Walked=M;N.Step=Stride;return V.Step(N);};
    CHECK(At(10*Stride).Up<-1&&At(10.5*Stride).Up>1);
    CHECK(At(10.5*Stride).Right*At(11.5*Stride).Right<0);

    // Still means still, for the eye and for the hands.
    FView Q;Walked=0;
    for(int I=0;I<300;++I)
    {
        FWalk N=Player(I/60.,1/60.,Walked);N.Still=true;N.Pitch=0;const FEye E=Q.Step(N);
        CHECK(E.Up==0&&E.Right==0&&E.Pitch==0&&E.Yaw==0&&E.Roll==0&&E.Fov==0&&Far(Q.Sway(true),{})==0);
    }

    // Turning right leaves the hands behind to the left; looking up leaves them low.
    FView L;FWalk N;N.Dt=1/60.;L.Step(N);
    for(int I=0;I<12;++I){N.Yaw+=3;N.Pitch+=1.5;L.Step(N);}
    CHECK(L.Sway(true).Yaw<-2&&L.Sway(true).Pitch<-1);
    // A door or a tram is not a turn of the head. Neither is crossing due south.
    FView C;N={};N.Dt=1/60.;C.Step(N);N.Yaw=160;N.Ground=9;C.Step(N);CHECK(std::fabs(C.Sway(true).Yaw)<1e-9&&std::fabs(C.Eye.Up)<1e-9);
    FView S;N={};N.Dt=1/60.;N.Yaw=179.5;S.Step(N);N.Yaw=-179.5;S.Step(N);CHECK(S.TurnRate>50&&S.TurnRate<70);
    FView P;N={};N.Dt=0;P.Step(N);P.Step(N);CHECK(P.Eye.Up==P.Eye.Up);

    // Every change of action crosses over without a jump, whatever interrupts it.
    for(int First=0;First<Actions;++First)for(int Next=0;Next<Actions;++Next)
    {
        FView V;N={};N.Dt=1/120.;FArm Old[2];
        for(int I=0;I<200;++I)
        {
            const bool Late=I>=90;
            V.Step(N);V.Play(Late?Next:First,(Late?I-90:I)/120.,2.9);V.Hands(1/120.);
            // Into and out of the seed a glide carries the hand, which Flow() checks.
            for(int K=0;K<2;++K){if(I&&!V.Hold[K].Direct)CHECK(Far(V.Hold[K].Now,Old[K])<22);Old[K]=V.Hold[K].Now;}
        }
    }
    // An arm that is not acting is held exactly as it would be without the action.
    FView X;X.Lively=false;N={};N.Dt=1/60.;for(int I=0;I<60;++I){X.Step(N);X.Play(Toll,.2,.55);X.Hands(1/60.);}
    CHECK(Far(X.Hold[1].Now,Free(X.Up.X,0,true))<1e-9);
    CHECK(X.Hold[0].Now.Roll>100);
    // Two hands at one job move as one, so the finger stays on the seed.
    X.Play(Seed,.8,1.6);for(int I=0;I<30;++I)X.Hands(1/60.);CHECK(Far(X.Sway(true),X.Sway(false))==0&&Far(Frame(Seed,.8,1.6),{})==0);
    // The hands stay in the picture, however long nothing happens.
    X.Play(Rest,0,1);for(int I=0;I<60*20;++I){X.Step(N);X.Hands(1/60.);}
    CHECK(X.Up.X>.99&&Far(X.Hold[0].Now,RestL)<.1&&Far(X.Hold[1].Now,RestR)<.1);
    // A wall on the left lowers the left hand out of the picture and leaves the right one. It comes back, and never jumps.
    CHECK(Tucked(.07)==1&&Tucked(.27)==0&&Tucked(9)==0);
    for(int I=0;I<360;++I)
    {
        const FArm Was=X.Hold[0].Now,Other=X.Hold[1].Now;N.Room[0]=I<90?.02:9;X.Step(N);X.Hands(1/60.);
        CHECK(Far(X.Hold[0].Now,Was)<2&&Far(X.Hold[1].Now,Other)<.1);
        if(I==89)CHECK(X.Hold[0].Now.Z<RestL.Z-14.8&&X.Hold[1].Now.Z>RestR.Z-.1);
        if(I==150)CHECK(X.Hold[0].Now.Z<RestL.Z-14.5);                          // a second after the wall it still waits
        if(I==180)CHECK(X.Hold[0].Now.Z<RestL.Z-1&&X.Hold[0].Now.Z>RestL.Z-14); // and it rises slowly
    }
    CHECK(Far(X.Hold[0].Now,RestL)<.1);
    // Along a row of posts it goes down once and stays there.
    for(int I=0;I<360;++I)
    {
        N.Room[0]=I%30<10?.05:9;X.Step(N);X.Hands(1/60.);if(I>45)CHECK(X.Hold[0].Now.Z<RestL.Z-14);
    }
    // An arm at work is lowered as well.
    N.Room[0]=N.Room[1]=.02;for(int I=0;I<60;++I){X.Step(N);X.Play(Toll,.25,.55);X.Hands(1/60.);}
    CHECK(X.Hold[0].Now.Z<Frame(Toll,.25,.55).Z-33&&X.Hold[1].Now.Z<RestR.Z-14);
    N.Room[0]=N.Room[1]=9;for(int I=0;I<300;++I){X.Step(N);X.Play(Rest,0,1);X.Hands(1/60.);}
    // Walking up to a wall takes the hands down before it is near, and standing still at the same distance doesn't.
    CHECK(Lead(0)==0&&Lead(-3)==0&&std::fabs(Lead(2.2)-.44)<1e-9&&Lead(9)==.6);
    N.Room[0]=N.Room[1]=.5;for(int I=0;I<60;++I){X.Step(N);X.Hands(1/60.);}CHECK(Far(X.Hold[0].Now,RestL)<.1);
    const double Stood=N.Ahead;N.Ahead=2.2;for(int I=0;I<60;++I){X.Step(N);X.Hands(1/60.);}CHECK(X.Hold[0].Now.Z<RestL.Z-14&&X.Hold[1].Now.Z<RestR.Z-14);
    // Fists in a run swing higher, so they go lower.
    for(int I=0;I<60;++I){X.Step(N);X.Hands(1/60.,false,true);}CHECK(X.Hold[1].At.P[2]<-28);
    N.Ahead=Stood;N.Room[0]=N.Room[1]=9;for(int I=0;I<300;++I){X.Step(N);X.Hands(1/60.);}
    // A run puts the hands where Running says, and leaves nothing behind.
    for(int I=0;I<120;++I)
    {
        X.Step(N);X.Hands(1/60.,false,I<60);
        if(I==11)CHECK(X.Hold[1].Flow&&Far(X.Hold[1].Now,Sprint)<1e-9);
    }
    CHECK(Far(X.Hold[1].Now,RestR)<.1);
    // The left thumb swings aside while the fist closes and not while it opens, and a run broken off half way doesn't make it jump.
    {
        double Most=0,Opens=0,Leap=0;
        for(int I=0;I<240;++I)
        {
            const double Was=Aside(X.Hold[0].Now);X.Hands(1/60.,false,I<60||(I>=120&&I<126));const FArm& Arm=X.Hold[0].Now;
            if(I<60)Most=std::fmax(Most,Aside(Arm));else if(I<120)Opens=std::fmax(Opens,Aside(Arm)-Arm.Lay);
            Leap=std::fmax(Leap,std::fabs(Aside(Arm)-Was));
        }
        CHECK(Most>1&&Opens<1e-9&&Leap<.75);
    }
    // The right hand is shut at rest and in a run, and the left opens again after one. The thumb is last to close.
    CHECK(X.Hold[1].Now.Fist>.999&&X.Hold[0].Now.Fist<1e-9&&Free(1,1,false).Fist==1);
    for(int D=0;D<5;++D){CHECK(Closing(D,0)==0&&Closing(D,1)==1);if(D)CHECK(Closing(0,.5)<Closing(D,.5));}
    LongIdle();
    Tendons();Flow();Blade();Calm();SlowFist();
    CHECK(WorldFov(2)==75&&WorldFov(0)==67&&WorldFov(6)==91&&WorldFov(99)==91);
    std::printf("motion passed\n");
}
'''

ARMS=r'''
#include "ViewHands.h"
#include "ViewTorso.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#define CHECK(x) do{if(!(x)){std::printf("FAILED line %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
// Unreal's conventions: quaternion products and transform products apply right to left and left to right.
using int32=int;using TCHAR=char;
#define TEXT(s) s
constexpr int32 INDEX_NONE=-1;
struct FVector;struct FMath{static FVector Lerp(const FVector& A,const FVector& B,double K);static double DegreesToRadians(double D){return D*3.14159265358979323846/180;}static double Min(double A,double B){return A<B?A:B;}static double Atan2(double Y,double X){return std::atan2(Y,X);}static double Sqrt(double A){return std::sqrt(A);}static double Cos(double A){return std::cos(A);}static double Sin(double A){return std::sin(A);}};
struct FVector
{
    double X,Y,Z;
    static const FVector UpVector,RightVector,ForwardVector,ZeroVector;
    FVector():X(NAN),Y(NAN),Z(NAN){}   // uninitialised in the engine
    FVector(double x,double y,double z):X(x),Y(y),Z(z){}
    FVector operator+(const FVector& B)const{return {X+B.X,Y+B.Y,Z+B.Z};}
    FVector operator-(const FVector& B)const{return {X-B.X,Y-B.Y,Z-B.Z};}
    FVector operator-()const{return {-X,-Y,-Z};}
    FVector operator*(double S)const{return {X*S,Y*S,Z*S};}
    double Size()const{return std::sqrt(X*X+Y*Y+Z*Z);}
    FVector operator*(const FVector& B)const{return {X*B.X,Y*B.Y,Z*B.Z};}bool IsNearlyZero()const{return Size()<1e-4;}
    FVector GetSafeNormal()const{return *this*(1/Size());}
    static FVector CrossProduct(const FVector& A,const FVector& B){return {A.Y*B.Z-A.Z*B.Y,A.Z*B.X-A.X*B.Z,A.X*B.Y-A.Y*B.X};}
    static double DotProduct(const FVector& A,const FVector& B){return A.X*B.X+A.Y*B.Y+A.Z*B.Z;}
};
const FVector FVector::UpVector(0,0,1),FVector::RightVector(0,1,0),FVector::ForwardVector(1,0,0),FVector::ZeroVector(0,0,0);
FVector FMath::Lerp(const FVector& A,const FVector& B,double K){return A+(B-A)*K;}
static FVector Cross(const FVector& A,const FVector& B){return {A.Y*B.Z-A.Z*B.Y,A.Z*B.X-A.X*B.Z,A.X*B.Y-A.Y*B.X};}
struct FQuat
{
    double X=NAN,Y=NAN,Z=NAN,W=NAN;
    static const FQuat Identity;
    FQuat()=default;
    FQuat(double x,double y,double z,double w):X(x),Y(y),Z(z),W(w){}
    FQuat(const FVector& A,double R){const double S=std::sin(R/2);X=A.X*S;Y=A.Y*S;Z=A.Z*S;W=std::cos(R/2);}
    FQuat operator*(const FQuat& B)const{return {W*B.X+X*B.W+Y*B.Z-Z*B.Y,W*B.Y-X*B.Z+Y*B.W+Z*B.X,W*B.Z+X*B.Y-Y*B.X+Z*B.W,W*B.W-X*B.X-Y*B.Y-Z*B.Z};}
    FQuat Inverse()const{return {-X,-Y,-Z,W};}
    static FQuat FindBetweenNormals(const FVector& A,const FVector& B){const FVector C=::Cross(A,B);return FQuat(C.X,C.Y,C.Z,1+FVector::DotProduct(A,B)).GetNormalized();}
    FQuat GetNormalized()const{const double L=std::sqrt(X*X+Y*Y+Z*Z+W*W);return {X/L,Y/L,Z/L,W/L};}
    static FQuat Slerp(const FQuat& A,const FQuat& B,double K) // the short way round, as in the engine
    {
        const double D=A.X*B.X+A.Y*B.Y+A.Z*B.Z+A.W*B.W,C=std::fmin(1.,std::fabs(D)),O=std::acos(C),S=std::sin(O);
        const double P=S<1e-6?1-K:std::sin((1-K)*O)/S,Q=(D<0?-1:1)*(S<1e-6?K:std::sin(K*O)/S);
        return FQuat(A.X*P+B.X*Q,A.Y*P+B.Y*Q,A.Z*P+B.Z*Q,A.W*P+B.W*Q).GetNormalized();
    }
    FVector UnrotateVector(const FVector& V)const{return Inverse().RotateVector(V);}
    FVector RotateVector(const FVector& V)const{const FVector Q(X,Y,Z),T=::Cross(Q,V)*2;return V+T*W+::Cross(Q,T);}
};
const FQuat FQuat::Identity(0,0,0,1);
struct FRotator
{
    double Pitch,Yaw,Roll;
    FRotator(double P,double Y,double R):Pitch(P),Yaw(Y),Roll(R){}
    // As in UnrealMath: FRotator::Quaternion.
    FQuat Quaternion()const
    {
        const double H=3.14159265358979323846/360,SP=std::sin(Pitch*H),CP=std::cos(Pitch*H),SY=std::sin(Yaw*H),CY=std::cos(Yaw*H),SR=std::sin(Roll*H),CR=std::cos(Roll*H);
        return {CR*SP*SY-SR*CP*CY,-CR*SP*CY-SR*CP*SY,CR*CP*SY-SR*SP*CY,CR*CP*CY+SR*SP*SY};
    }
};
struct FTransform
{
    FQuat Q=FQuat::Identity;FVector T=FVector(0,0,0);
    static const FTransform Identity;
    FTransform()=default;
    explicit FTransform(const FVector& t):T(t){}
    explicit FTransform(const FQuat& q):Q(q){}
    FTransform(const FQuat& q,const FVector& t):Q(q),T(t){}
    FTransform operator*(const FTransform& B)const{return {(B.Q*Q).GetNormalized(),B.Q.RotateVector(T)+B.T};}
    FTransform Inverse()const{const FQuat I=Q.Inverse();return {I,I.RotateVector(-T)};}
    FQuat GetRotation()const{return Q;}FVector GetLocation()const{return T;}
    FVector GetTranslation()const{return T;}FVector GetScale3D()const{return {1,1,1};}
    void SetRotation(const FQuat& In){Q=In;}void AddToTranslation(const FVector& V){T=T+V;}
    FVector TransformPosition(const FVector& V)const{return Q.RotateVector(V)+T;}
    void Blend(const FTransform& A,const FTransform& B,float K)
    {
        const double D=A.Q.X*B.Q.X+A.Q.Y*B.Q.Y+A.Q.Z*B.Q.Z+A.Q.W*B.Q.W,S=D<0?-K:K;
        Q=FQuat(A.Q.X*(1-K)+B.Q.X*S,A.Q.Y*(1-K)+B.Q.Y*S,A.Q.Z*(1-K)+B.Q.Z*S,A.Q.W*(1-K)+B.Q.W*S).GetNormalized();T=A.T*(1-K)+B.T*K;
    }
};
const FTransform FTransform::Identity;
template<class T> struct TArray
{
    std::vector<T> V;
    int32 Num()const{return int32(V.size());}void SetNum(int32 N){V.resize(size_t(N));}
    T& operator[](int32 I){return V.at(size_t(I));}const T& operator[](int32 I)const{return V.at(size_t(I));}
};
struct FString
{
    std::string S;
    explicit FString(const char* In):S(In){}FString(const std::string& In):S(In){}
    static FString FromInt(int32 I){return FString(std::to_string(I));}
    FString operator+(const FString& B)const{return FString(S+B.S);}
    bool StartsWith(const FString& B)const{return S.compare(0,B.S.size(),B.S)==0;}
    bool StartsWith(const char* B)const{return StartsWith(FString(B));}
    bool EndsWith(const char* B)const{const size_t N=std::strlen(B);return S.size()>=N&&S.compare(S.size()-N,N,B)==0;}
};
struct FName{std::string S;FName(const std::string& In):S(In){}FName(const char* In):S(In){}FString ToString()const{return FString(S);}};
struct FReferenceSkeleton
{
    std::vector<std::string> Names;std::vector<int32> Parents;TArray<FTransform> Rest;
    int32 GetNum()const{return Rest.Num();}
    int32 GetParentIndex(int32 I)const{return Parents.at(size_t(I));}
    FName GetBoneName(int32 I)const{return FName(Names.at(size_t(I)));}
    int32 FindBoneIndex(const FName& N)const{for(size_t I=0;I<Names.size();++I)if(Names[I]==N.S)return int32(I);return -1;}
    const TArray<FTransform>& GetRefBonePose()const{return Rest;}
};
#include "ViewArms.inl"
#include "WristTwist.inl"

static double Apart(const FVector& A,const FVector& B){return (A-B).Size();}
// The hands as they are drawn, through every change of motion: no jump, no sudden change of speed, and the same at any frame rate.
template<class TSeen> static void Glide(FViewArms& Arms,const FReferenceSkeleton& Ref,const int32* Wrist,const int32* Tip,TSeen Seen)
{
    FVector Ends[2][4];double Most=0,Kink=0;
    for(int Run=0;Run<2;++Run)
    {
        const int Hz=Run?240:60;ViewHands::FView V;ViewHands::FWalk W;W.Dt=1./Hz;V.Lively=false;
        TArray<FTransform> Pose=Ref.Rest;FVector Old[2],Rate[2]={{0,0,0},{0,0,0}};int Mark=0;
        auto Clip=[&](int32 K,int32 I){FTransform M=Ref.Rest[I];if(I==Ref.GetParentIndex(Ref.GetParentIndex(Ref.GetParentIndex(Wrist[I%2]))))M.T.Z+=K%4;return M;}; // the clips stand apart, too
        for(int F=0;F<8*Hz;++F)
        {
            // Rest, run, stop, run into a seed, a seed broken off by a run, and a toll out of a run.
            const double T=double(F)/Hz;const bool Runs=(T>1&&T<2.5)||(T>3&&T<3.6)||(T>4.4&&T<6);
            const int What=T>3.6&&T<4.4?ViewHands::Seed:T>6&&T<6.55?ViewHands::Toll:ViewHands::Rest;
            W.Ahead=Runs?5.96:0;W.Walked+=W.Ahead*W.Dt;V.Step(W);
            V.Play(What,What==ViewHands::Seed?T-3.6:What==ViewHands::Toll?T-6:0,What==ViewHands::Seed?ViewHands::FSeed::End:.55);V.Hands(W.Dt,false,Runs);
            Arms.Play(Pose,What,Runs?2:0,W.Dt,false,Clip);Arms.Place(Pose,Ref,V);
            for(int S=0;S<2;++S)
            {
                const FVector P=Seen(Pose,Wrist[S]);
                if(F>Hz/2)
                {
                    const FVector Now=(P-Old[S])*Hz;Most=std::fmax(Most,Now.Size());
                    if(Run&&F>Hz/2+1)Kink=std::fmax(Kink,Apart(Now,Rate[S]));
                    Rate[S]=Now;
                }
                Old[S]=P;
            }
            if(Mark<4&&(F+1)%(2*Hz)==Hz/5){Ends[Run][Mark++]=Seen(Pose,Tip[0]);}
        }
    }
    for(int K=0;K<4;++K)CHECK(Apart(Ends[0][K],Ends[1][K])<5); // a change falls up to a 60th of a second apart, at up to 1.7 m/s
    std::printf("glide: at most %.0f cm/s, and %.0f cm/s more or less from one 240th of a second to the next\n",Most,Kink);
    CHECK(Most<260&&Kink<45);
}
int main()
{
    // Two palm-up arms in the hands' own bind measures, in centimetres ahead, right and up. The imported mesh is turned by
    // a quarter and its bones have arbitrary axes, as an importer may leave them.
    const FQuat Facing(FVector::UpVector,1.5707963267948966);
    FReferenceSkeleton Ref;std::vector<FTransform> World;
    auto Add=[&](const std::string& Name,int32 Parent,const FVector& InView)
    {
        const double K=double(World.size());
        const FTransform W(FQuat(FVector(.3+.1*std::sin(K),-.5,.8).GetSafeNormal(),K*1.7),Facing.Inverse().RotateVector(InView));
        World.push_back(W);Ref.Names.push_back(Name);Ref.Parents.push_back(Parent);
        Ref.Rest.V.push_back(Parent<0?W:W*World[size_t(Parent)].Inverse());
        return int32(World.size())-1;
    };
    const int32 Base=Add("root",-1,{1,2,3});
    int32 Wrist[2],Tip[2],Knuckle[2],Thumb[2],Index[2],IndexTip[2],LittleTip[2];
    for(int S=0;S<2;++S)
    {
        const std::string E=S?"_R":"_L";const double M=S?1:-1;
        const int32 C=Add("clavicle"+E,Base,{-8,4*M,-15}),U=Add("upperarm"+E,C,{-8,18*M,-15}),L=Add("lowerarm"+E,U,{5,18*M,-40}),H=Add("hand"+E,L,{32,18*M,-40});
        Add("twist_01"+E,L,{14,18*M,-40});Add("twist_02"+E,L,{23,18*M,-40});const int32 Little=Add("pinky_01"+E,H,{40,14.5*M,-40});LittleTip[S]=Add("leaf_pinky"+E,Add("pinky_03"+E,Add("pinky_02"+E,Little,{43,14.5*M,-40}),{45,14.5*M,-40}),{47,14.5*M,-40});
        const int32 A=Add("middle_01"+E,H,{41,18*M,-40}),B=Add("middle_02"+E,A,{45,18*M,-40}),D=Add("middle_03"+E,B,{48,18*M,-40});
        Wrist[S]=H;Knuckle[S]=A;Tip[S]=Add("leaf_middle"+E,D,{50,18*M,-40});
        // The index fans out by 15 degrees towards the thumb, as on the real hand.
        auto Fan=[&](double Out){return FVector(41+Out*.966,(20+Out*.259)*M,-40);};
        Index[S]=Add("index_01"+E,H,Fan(0));IndexTip[S]=Add("leaf_index"+E,Add("index_03"+E,Add("index_02"+E,Index[S],Fan(4)),Fan(7)),Fan(9));
        const int32 T=Add("thumb_01"+E,H,{33.9,19.58*M,-39.86});Thumb[S]=Add("leaf_thumb"+E,Add("thumb_03"+E,Add("thumb_02"+E,T,{36.48,22.17*M,-39.2}),{38.81,23.76*M,-38.96}),{40.86,24.85*M,-38.92});
    }
    FViewArms Arms;CHECK(Arms.Bind(Ref,Facing));CHECK(Arms.Lifted>1);
    auto Seen=[&](const TArray<FTransform>& Pose,int32 I){return Facing.RotateVector(FViewArms::Whole(Pose,Ref,I).GetLocation());};
    auto Try=[&](const ViewHands::FArm& Hold){ViewHands::FView V;V.In.Still=true;V.Hold[0].Now=V.Hold[1].Now=Hold;TArray<FTransform> Pose=Ref.Rest;Arms.Place(Pose,Ref,V);return Pose;};
    for(int S=0;S<2;++S)
    {
        const FVector W=Seen(Ref.Rest,Wrist[S]),T=Seen(Ref.Rest,Tip[S]);
        CHECK(Apart(W,{32,S?18.:-18.,-40})<1e-9);
        CHECK(Apart(Seen(Try({}),Tip[S]),T)<1e-9);
        CHECK(Apart(Seen(Try({3,-2,5,0,0,0,0}),Tip[S]),T+FVector(3,-2,5))<1e-9);
        auto P=Try({0,0,0,20,0,0,0});CHECK(Seen(P,Tip[S]).Z>T.Z+5&&Apart(Seen(P,Wrist[S]),W)<1e-9);
        P=Try({0,0,0,0,20,0,0});CHECK(Seen(P,Tip[S]).Y>T.Y+5&&Apart(Seen(P,Wrist[S]),W)<1e-9);
        // Clockwise from behind: the side of the hand nearer the right edge goes down.
        P=Try({0,0,0,0,0,60,0});CHECK(Apart(Seen(P,Tip[S]),T)<1e-9);
        CHECK((Seen(P,Thumb[S]).Z<-41)==(S==1));
        // Closing brings the fingertip up over the palm and back towards the wrist, and the thumb with it.
        P=Try({0,0,0,0,0,0,80});CHECK(Seen(P,Tip[S]).Z>T.Z+3&&Seen(P,Tip[S]).X<T.X-4&&Apart(Seen(P,Knuckle[S]),Seen(Ref.Rest,Knuckle[S]))<1e-9);
        // A fanned finger closes along its own length. Bent about the palm's width, the index sticks out of the fist.
        const FVector Reach=Seen(P,IndexTip[S])-Seen(P,Index[S]);CHECK(std::fabs(Reach.X*.259*(S?1:-1)-Reach.Y*.966)<1e-6&&Reach.Z>3);
        CHECK(Seen(P,Thumb[S]).Z>-39.5&&std::fabs(Seen(P,Thumb[S]).Y)<24.9);
    }
    // The fist replaces the clip's fingers: whatever the clip or the curl did to them, the closed hand is the same, on both sides.
    for(int S=0;S<2;++S)
    {
        const auto P=Try({0,0,0,0,0,0,0,1}),Q=Try({0,0,0,0,0,0,70,1});
        for(int32 I:{Tip[S],IndexTip[S],Thumb[S]})CHECK(Apart(Seen(P,I),Seen(Q,I))<1e-9);
        const FVector T=Seen(P,Tip[S]),K=Seen(P,Knuckle[S]),X=Seen(P,IndexTip[S]),B=Seen(P,Thumb[S]);
        CHECK(T.X<K.X-1&&T.Z>-40&&T.Z<-37&&std::fabs(T.Y-K.Y)<.5);       // the fingertip is back over the palm, on it
        CHECK(X.X<K.X-1&&X.Z>-40.5&&X.Z<-36.5);
        CHECK(Apart(B,X)<6);                                              // the thumb is folded over the index
        CHECK(Apart(Seen(P,Wrist[S]),Seen(Ref.Rest,Wrist[S]))<1e-9);
        double Old=0;
        for(int I=0;I<=20;++I){const double D=Apart(Seen(Try({0,0,0,0,0,0,0,I/20.}),Tip[S]),Seen(Ref.Rest,Tip[S]));CHECK(D-Old<4);Old=D;}
    }
    // Snug draws the closed thumb in across the fingers, the same on both sides, and leaves the fingers alone. Only the run asks for it.
    {
        ViewHands::FArm H;H.Fist=1;const auto P=Try(H);H.Snug=1;const auto Q=Try(H);H.Snug=.5;const auto W=Try(H);
        for(int S=0;S<2;++S)
        {
            CHECK(std::fabs(Seen(Q,Thumb[S]).Y)<std::fabs(Seen(P,Thumb[S]).Y)-1&&Apart(Seen(P,IndexTip[S]),Seen(Q,IndexTip[S]))<1e-9);
            CHECK(Apart(Seen(W,Thumb[S]),Seen(P,Thumb[S]))<Apart(Seen(Q,Thumb[S]),Seen(P,Thumb[S])));
        }
        const FVector A=Seen(Q,Thumb[0]),B=Seen(Q,Thumb[1]);CHECK(Apart(A,{B.X,-B.Y,B.Z})<1e-9);
        CHECK(ViewHands::Sprint.Snug==1&&ViewHands::RestL.Snug==0&&ViewHands::RestR.Snug==0&&ViewHands::Free(1,1,false).Snug==1);
    }
    // A finger bends by itself, also out of the fist, the same on both sides, and the fan takes the index towards the thumb.
    for(const double Shut:{0.,1.})
    {
        ViewHands::FArm H;H.Fist=Shut;const auto P=Try(H);H.Finger[2]=-25;const auto Q=Try(H);H.Finger[2]=0;H.Spread=10;const auto W=Try(H);
        for(int S=0;S<2;++S)CHECK(Apart(Seen(P,Tip[S]),Seen(Q,Tip[S]))>.8&&Apart(Seen(P,IndexTip[S]),Seen(Q,IndexTip[S]))<1e-9);
        const FVector A=Seen(Q,Tip[0]),B=Seen(Q,Tip[1]);CHECK(Apart(A,{B.X,-B.Y,B.Z})<1e-9);
        if(Shut==0)for(int S=0;S<2;++S)CHECK((S?-1:1)*(Seen(W,IndexTip[S]).Y-Seen(P,IndexTip[S]).Y)>.5);
    }
    // The thumb bends about the width of its nail: closing takes its tip across towards the index, more than up from the palm.
    // The open hand's own thumb lies further from the palm's middle, and swings out while the fist closes past it, but not while it opens.
    for(int S=0;S<2;++S)
    {
        const double M=S?1:-1;
        ViewHands::FArm H;const FVector O=Seen(Try(H),Thumb[S]);H.Finger[0]=30;const FVector C=Seen(Try(H),Thumb[S]);
        CHECK(M*(O.Y-C.Y)>.8&&M*(O.Y-C.Y)>std::fabs(C.Z-O.Z));
        H=ViewHands::FArm();H.Lay=1;const FVector L=Seen(Try(H),Thumb[S]);CHECK(M*(L.Y-O.Y)>1);
        H.Lay=0;H.Fist=.05;const FVector Opens=Seen(Try(H),Thumb[S]);H.Shutting=1;CHECK(M*(Seen(Try(H),Thumb[S]).Y-O.Y)>.1&&Apart(Opens,O)<1e-9);
    }
    // The open hand's little finger, by the same share: its knuckle goes back and its other joints close, the same on both sides. A fist takes no part in it.
    {
        ViewHands::FArm H;const auto O=Try(H);H.Lay=1;const auto L=Try(H);H.Fist=1;const auto F=Try(H);H.Lay=0;const auto G=Try(H);
        for(int S=0;S<2;++S){CHECK(Seen(L,LittleTip[S]).Z<Seen(O,LittleTip[S]).Z-.5);CHECK(Apart(Seen(F,LittleTip[S]),Seen(G,LittleTip[S]))<1e-9);CHECK(Apart(Seen(L,Tip[S]),Seen(O,Tip[S]))<1e-9);}
        const FVector A=Seen(L,LittleTip[0]),B=Seen(L,LittleTip[1]);CHECK(Apart(A,{B.X,-B.Y,B.Z})<1e-9);
    }
    CHECK(ViewHands::Aside(ViewHands::RestL)==1&&ViewHands::Aside(ViewHands::RestR)==0&&ViewHands::Aside(ViewHands::Sprint)==0);
    {const auto P=Try({0,0,0,0,0,0,0,1});const FVector A=Seen(P,Thumb[0]),B=Seen(P,Thumb[1]);CHECK(Apart(A,{B.X,-B.Y,B.Z})<1e-9);}
    FWristTwist Forearm;CHECK(Forearm.Bind(Ref));
    // Hang: whatever the hand does, the shoulder stays on the torso, the bones keep their lengths, and the wrist bends no more than a wrist can.
    {
        auto Bone=[&](const TArray<FTransform>& P,const FTransform& Mount,int32 I){return FViewArms::Whole(P,Ref,I)*FTransform(Facing)*Mount;};
        const FTransform Mounts[]={FTransform::Identity,FTransform(FRotator(9,-4,0).Quaternion(),{5,1,3})};
        for(const auto& Mount:Mounts)for(int N=0;N<400;++N)
        {
            auto R=[&](int K,double Size){return Size*ViewHands::Chance(N*7+K,3);};
            ViewHands::FView V;V.In.Still=true;
            for(int S=0;S<2;++S)V.Hold[S].Now={R(1,14)-6,(S?1:-1)*R(2,12),24+R(3,16),R(4,35),(S?1:-1)*R(5,35),(S?1:-1)*R(6,80)-(S?1:-1)*80};
            TArray<FTransform> P=Ref.Rest;Arms.Place(P,Ref,V);const auto Put=P;Arms.Hang(P,Ref,Mount);
            // The wrist limit that runs last finds nothing to do, so it never slides a shoulder.
            auto Last=P;Forearm.Solve(Last);
            for(int I=0;I<Ref.GetNum();++I)CHECK(Apart(Last[I].GetLocation(),P[I].GetLocation())<1e-9);
            FVector Ends[2][3]={{{0,0,0},{0,0,0},{0,0,0}},{{0,0,0},{0,0,0},{0,0,0}}};
            for(int S=0;S<2;++S)
            {
                const int32 L=Ref.GetParentIndex(Wrist[S]),U=Ref.GetParentIndex(L);
                const FTransform Top=Bone(P,Mount,U),Elbow=Bone(P,Mount,L),Hand=Bone(P,Mount,Wrist[S]),Was=Bone(Put,Mount,Wrist[S]);
                const FVector Joint(-ViewTorso::Behind,(S?1:-1)*ViewTorso::Beside,-ViewTorso::Below);
                CHECK(Apart(Top.GetLocation(),Joint)<ViewTorso::Forward+4);
                const double Far=Apart(Was.GetLocation(),Joint);
                if(Far<44){CHECK(Apart(Top.GetLocation(),Joint)<4);CHECK(Apart(Hand.GetLocation(),Was.GetLocation())<1e-6);}
                CHECK(std::fabs(Apart(Top.GetLocation(),Elbow.GetLocation())-ViewTorso::Upper)<1e-3);
                CHECK(std::fabs(Apart(Elbow.GetLocation(),Hand.GetLocation())-ViewTorso::Fore)<1e-3);
                const FVector Fore=(Hand.GetLocation()-Elbow.GetLocation()).GetSafeNormal(),Palm=(Bone(P,Mount,Knuckle[S]).GetLocation()-Hand.GetLocation()).GetSafeNormal();
                CHECK(std::acos(std::fmin(1.,FVector::DotProduct(Fore,Palm)))*57.2958<40.5);
                Ends[S][0]=Top.GetLocation();Ends[S][1]=Elbow.GetLocation();Ends[S][2]=Bone(P,Mount,Tip[S]).GetLocation();
            }
            if(&Mount==Mounts)for(int K=0;K<3;++K)CHECK(Apart(Ends[0][K],{Ends[1][K].X,-Ends[1][K].Y,Ends[1][K].Z})<1e-6);
        }
        // The hand keeps its place, and a prop on the left palm goes with its turn.
        ViewHands::FView V;V.In.Still=true;V.Hold[0].Now={-3,0,22,0,8,95};V.Hold[1].Now={-3,0,22,0,-8,-95};
        TArray<FTransform> P=Ref.Rest;Arms.Place(P,Ref,V);const auto Put=P;const FTransform Turn=Arms.Hang(P,Ref,Mounts[1]);
        for(int S=0;S<2;++S)CHECK(Apart(Seen(P,Wrist[S]),Seen(Put,Wrist[S]))<1e-6);
        CHECK(Apart(Turn.TransformPosition(Seen(Put,Tip[0])),Seen(P,Tip[0]))<1e-6);
    }
    // The two arms mirror one another.
    auto Fist=Try({0,0,0,0,0,0,70});const FVector F0=Seen(Fist,Thumb[0]),F1=Seen(Fist,Thumb[1]);CHECK(Apart(F0,{F1.X,-F1.Y,F1.Z})<1e-9);
    // Seed: the left hand is where Left puts it, under any sway, and the seed goes with it.
    ViewHands::FView V;ViewHands::FWalk N;N.Dt=1/60.;V.Step(N);
    for(int I=0;I<40;++I){N.Yaw+=4;N.Ahead=2;N.Right=1;N.Walked+=.04;V.Play(ViewHands::Seed,I/60.,1.6);V.Step(N);V.Play(ViewHands::Seed,I/60.,1.6);V.Hands(1/60.);}
    TArray<FTransform> Pose=Ref.Rest;const FTransform Prop=Arms.Place(Pose,Ref,V);
    const ViewHands::FPlace Sent=V.Hold[0].At;CHECK(V.Hold[0].Flow&&V.Hold[1].Flow);
    CHECK(std::fabs(Apart(Seen(Pose,Wrist[0]),Seen(Pose,Wrist[1]))-Apart({Sent.P[0],Sent.P[1],Sent.P[2]},{V.Hold[1].At.P[0],V.Hold[1].At.P[1],V.Hold[1].At.P[2]}))<1e-6);
    CHECK(Apart(Prop.TransformPosition(Seen(Ref.Rest,Knuckle[0])),Seen(Pose,Knuckle[0]))<1e-5);
    CHECK(Apart(Seen(Pose,Tip[0]),Seen(Ref.Rest,Tip[0]))>1);
    // The seed goes with the bones: in the left palm, then in both hands at once, then in the right one's fingers.
    for(double T:{.5,.95,1.03,1.6})
    {
        ViewHands::FView M;M.In.Still=true;ViewHands::FWalk Quiet;Quiet.Dt=1/60.;
        for(int I=0;I<60;++I){M.Play(ViewHands::Seed,T,ViewHands::FSeed::End);M.Step(Quiet);M.Play(ViewHands::Seed,T,ViewHands::FSeed::End);M.Hands(1/60.);}
        TArray<FTransform> P=Ref.Rest;Arms.Place(P,Ref,M);
        const auto Hand=[&](int S){FTransform K=P[Wrist[S]];for(int32 I=Ref.GetParentIndex(Wrist[S]);I!=INDEX_NONE;I=Ref.GetParentIndex(I))K=K*P[I];return K*FTransform(Facing);};
        const FTransform Two[2]={Hand(0),Hand(1)};FVector At,Flat;Arms.Carry(Two,ViewHands::FSeed::Taken(T),At,Flat);
        const bool Right=T>1.;const auto& H=M.Hold[Right].At;double E[3];H.Q.Rotate(Right?ViewHands::FSeed::InRight:ViewHands::FSeed::InLeft,E);
        CHECK(Apart(At,{H.P[0]+E[0],H.P[1]+E[1],H.P[2]+E[2]})<.35);CHECK(std::fabs(Flat.Size()-1)<1e-6);
        if(T==1.6)CHECK(std::fabs(Flat.X)>.8); // its flat side is to the eye
        // The fingers are in the seed's own pose, whatever the clip had them do.
        TArray<FTransform> Other=Ref.Rest;for(int S=0;S<2;++S)Other[Knuckle[S]].Q=FQuat(FVector(0,0,1),.4)*Other[Knuckle[S]].Q;
        Arms.Place(Other,Ref,M);for(int S=0;S<2;++S)CHECK(Apart(Seen(Other,Tip[S]),Seen(P,Tip[S]))<1e-6);
    }
    // The arms play different clips and cross over in .18 s. Clip K raises every bone by K.
    auto Clip=[&](int32 K,int32 I){FTransform M=Ref.Rest[I];M.T.Z+=K;return M;};
    TArray<FTransform> Out=Ref.Rest;
    auto Gain=[&](int32 I){return Out[I].T.Z-Ref.Rest[I].T.Z;};
    Arms.Play(Out,0,0,1/60.,false,Clip);CHECK(std::fabs(Gain(Wrist[0]))<1e-9);
    double Old=0;
    for(int I=0;I<12;++I){Arms.Play(Out,ViewHands::Toll,1,1/60.,false,Clip);CHECK(Gain(Wrist[0])>=Old&&Gain(Wrist[0])-Old<1.4);Old=Gain(Wrist[0]);}
    CHECK(std::fabs(Gain(Wrist[0])-ViewHands::Toll)<1e-9&&std::fabs(Gain(Wrist[1])-1)<1e-9);
    for(int I=0;I<12;++I)Arms.Play(Out,ViewHands::Reach,2,1/60.,false,Clip);
    CHECK(std::fabs(Gain(Wrist[0])-2)<1e-9&&std::fabs(Gain(Wrist[1])-ViewHands::Reach)<1e-9);
    Glide(Arms,Ref,Wrist,Tip,Seen);
    std::printf("arms passed\n");
}
'''

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        for name,source in (('motion',MOTION),('arms',ARMS)):
            code=Path(folder)/(name+'.cpp');code.write_text(source);exe=Path(folder)/name
            subprocess.run(['g++','-std=c++17','-O1','-Wall','-Wextra','-Wshadow','-Werror','-I',str(R/'Source'/'Torrid'),str(code),'-o',str(exe)],check=True)
            subprocess.run([str(exe)],check=True)

#pragma once
#include <cmath>
#include "HaulGround.h"

/**
 * The ice porter's body on the street: what a captured clip, made on a flat floor with a still bar, lacks. Her feet come down
 * on what is there and step over its edges, her hips follow her feet, she leans into the pull and gives when the cart runs up
 * on her, and her hands stay where the bar is. The clip stays the source of every movement; this only shifts it.
 *
 * Plain numbers, no engine types (Tools/test_haul.py runs it). Centimetres, in her component's frame; which way is forward and
 * which is across is told by F and R, so it does not matter whether that frame is left or right-handed. Up is Z.
 */
struct FHaulBody
{
    struct V3
    {
        double X=0,Y=0,Z=0;
        V3 operator+(const V3& B)const{return {X+B.X,Y+B.Y,Z+B.Z};}
        V3 operator-(const V3& B)const{return {X-B.X,Y-B.Y,Z-B.Z};}
        V3 operator*(double S)const{return {X*S,Y*S,Z*S};}
        double Dot(const V3& B)const{return X*B.X+Y*B.Y+Z*B.Z;}
        V3 Cross(const V3& B)const{return {Y*B.Z-Z*B.Y,Z*B.X-X*B.Z,X*B.Y-Y*B.X};}
        double Size()const{return std::sqrt(Dot(*this));}
        V3 Unit()const{const double S=Size();return S>1.e-9?*this*(1./S):V3{0,0,1};}
    };
    struct Q4
    {
        double X=0,Y=0,Z=0,W=1;
        Q4 operator*(const Q4& B)const
        {
            return {W*B.X+X*B.W+Y*B.Z-Z*B.Y,W*B.Y-X*B.Z+Y*B.W+Z*B.X,W*B.Z+X*B.Y-Y*B.X+Z*B.W,W*B.W-X*B.X-Y*B.Y-Z*B.Z};
        }
        Q4 Back()const{return {-X,-Y,-Z,W};}
        V3 Turn(const V3& P)const
        {
            const V3 A{X,Y,Z},T=A.Cross(P)*2.;
            return P+T*W+A.Cross(T);
        }
        Q4 Unit()const{const double S=1./std::sqrt(X*X+Y*Y+Z*Z+W*W);return {X*S,Y*S,Z*S,W*S};}
    };
    // The shortest turn from one direction to another.
    static Q4 Between(const V3& A,const V3& B)
    {
        const V3 U=A.Unit(),V=B.Unit(),C=U.Cross(V);
        const double D=U.Dot(V);
        if(D<-.99999){const V3 S=U.Cross(std::fabs(U.X)<.8?V3{1,0,0}:V3{0,1,0}).Unit();return {S.X,S.Y,S.Z,0};}
        return Q4{C.X,C.Y,C.Z,1.+D}.Unit();
    }
    // A turn by Angle that takes From towards To (which stand square to each other).
    static Q4 Towards(const V3& From,const V3& To,double Angle){return Between(From,From*std::cos(Angle)+To*std::sin(Angle));}
    // The turn that takes three square axes to three others.
    static Q4 Axes(const V3 (&A)[3],const V3 (&B)[3])
    {
        const Q4 First=Between(A[0],B[0]);
        const V3 N=B[0].Unit(),Is=First.Turn(A[1]),Want=(B[1]-N*N.Dot(B[1])).Unit();
        return Between((Is-N*N.Dot(Is)).Unit(),Want)*First;
    }
    struct FBone{V3 P;Q4 R;};

    enum{Pelvis,Spine,Chest,Neck,Head,ClavicleL,UpperL,LowerL,HandL,ClavicleR,UpperR,LowerR,HandR,ThighL,ShinL,FootL,ThighR,ShinR,FootR,Bones};
    static const char* Name(int I)
    {
        static const char* const All[Bones]={"pelvis","spine","chest","neck","head","clavicle_L","upper_L","lower_L","hand_L","clavicle_R","upper_R","lower_R","hand_R",
            "thigh_L","shin_L","foot_L","thigh_R","shin_R","foot_R"};
        return All[I];
    }
    // When each foot comes down and how long it stays there, in shares of a stride (left, right); measured in the clips.
    // All her walks are one person's stride.
    struct FGait{double Stride=0;double Strike[2]={.984,.469},Stays[2]={.641,.625},Reach=26.4;};
    // Slower than the clip's own pace she takes shorter steps, not the same ones in slow motion: the share of the clip's stride.
    // Whoever runs her clip divides its rate by this and hands it on as Step. Now follows the speed over about a third of a second.
    static void Steps(double& Now,double Speed,double Dt){const double Want=std::sqrt(std::fmin(std::fmax(Speed/1.11,.3),1.25));Now+=(Want-Now)*(1.-std::exp(-3.*Dt));}
    static FGait Walk(){return {119.45};}
    static FGait CarryIce(){return {109.16,{.971,.471},{.672,.643},24.9};}

    // What the game thread knows of the street and the cart this frame.
    struct FStreet
    {
        const FHaulGround* Ground=nullptr;
        double X=0,Y=0,Fx=1,Fy=0,Rx=0,Ry=1;       // her schedule's place, m; where forward and across point in the ground's frame
        double Floor=0;                            // the height her component is drawn at, m
        double Ahead=0;                            // how far she is ahead of her schedule, cm
        double Pull=0;                             // N, forward on the bar
        double Holds=0;                            // 1: her hands are on the bar
        double Step=1;                             // the length of her steps, see Steps
        V3 Bar[4]={{0,0,0},{1,0,0},{0,1,0},{0,0,1}};// where the cart has carried the origin (cm) and the directions R, F and up,
                                                   // each by how far it goes along R, F and up
    };
    // Puts the cart's bar into S. Cart is an FThawCart behind her on the same schedule, drawn CartFloor metres high.
    template<class T> static void Take(FStreet& S,const T& Cart,double CartFloor)
    {
        const double Up=CartFloor-S.Floor;
        for(int I=0;I<4;++I)
        {
            const double P[3]={I==1?1.:0.,I==2?-1.:I?0.:T::HerY,I==3?1.:0.};
            double Q[3];
            Cart.Carry(P,Q,I>0);
            S.Bar[I]=I?V3{Q[0],-Q[1],Q[2]}:V3{Q[0]*100.,(T::HerY-Q[1])*100.,(Q[2]+Up)*100.};
        }
        S.Ahead=Cart.Mara*100.;S.Pull=Cart.Pull;
    }
    V3 F{0,-1,0},R{1,0,0};
    double Slip=0;                                 // cm: how far a hand or foot was left from where it should be, for the tests

    // Where in the walk to set off from standing: the right foot is under her and the left one leaves the ground.
    static double SetOff(const FGait& G){return G.Strike[0]+G.Stays[0]-std::floor(G.Strike[0]+G.Stays[0])+.01;}

    // Rest: her bones in the pose the body was bound in, standing on Z=0.
    void Bind(const FBone (&Rest)[Bones])
    {
        for(int S=0;S<2;++S)
        {
            const FBone& B=Rest[S?FootR:FootL];
            for(int K=0;K<3;++K)Sole[S][K]=B.R.Back().Turn(V3{B.P.X,B.P.Y,0}+F*Under(K)-B.P);
        }
        Fresh=true;
    }
    void Reset(){Fresh=true;}

    void Solve(FBone (&B)[Bones],const FStreet& At,const FGait& Gait,double Phase,bool Walks,double Dt)
    {
        const V3 U{0,0,1};
        const double H=std::fmin(std::fmax(Dt,0.),.1);
        auto Ease=[H](double& Now,double Want,double Rate){Now+=(Want-Now)*(1.-std::exp(-H*Rate));};
        auto Ease3=[H](V3& Now,double Rate){Now=Now*std::exp(-H*Rate);};
        // The street under a point of her frame, in cm above her component's floor; Shift is along her way.
        auto Ground=[&](const V3& P,double Shift)
        {
            if(!At.Ground)return 0.;
            const double Along=(P.Dot(F)+Shift)*.01,Across=P.Dot(R)*.01;
            const double X=At.X+At.Fx*Along+At.Rx*Across,Y=At.Y+At.Fy*Along+At.Ry*Across;
            return At.Ground->Covers(X,Y)?(At.Ground->At(X,Y)-At.Floor)*100.:0.;
        };
        // Everything below is reckoned from one level, so that a jump of the floor she is drawn on is not one of hers.
        const double Datum=At.Floor*100.;
        const double Moved=At.Ahead;
        FBone Feet[2];
        const double Long_=Walks?At.Step:1.;
        if(Fresh)LongWas=Long_;
        // Her feet. Off is how far each is from where the clip has it: a foot that stands, stands still, also while the clip
        // fades from walking into waiting. Then she sets her feet right with a step, one after the other.
        if(Walks!=Walked){Since=0.;Walked=Walks;}
        Since+=H;
        const double WorldX=At.X*100.,WorldY=At.Y*100.;
        auto World=[&](const V3& P,double& X,double& Y){const double A=P.Dot(F)+Moved,C=P.Dot(R);X=WorldX+At.Fx*A+At.Rx*C;Y=WorldY+At.Fy*A+At.Ry*C;};
        double Lands[2],Bears[2],Knees=0.;
        for(int S=0;S<2;++S)
        {
            FFoot& L=Foot[S];
            FBone& Is=Feet[S];Is=B[S?FootR:FootL];
            // A change of the step's length moves the foot in the air, not the one she stands on.
            const double Mid=Is.P.Dot(F)-B[Pelvis].P.Dot(F);
            Is.P=Is.P+F*(Mid*(Long_-1.));
            if(Walks && Foot[S].Down)Foot[S].Off=Foot[S].Off-F*(Mid*(Long_-LongWas));
            // The highest ground under the sole with the ankle at P, how uneven it is, and whether her weight is on an edge.
            auto Under_=[&](double Shift,double& Rough)
            {
                double Lo=1.e9,Hi=-1.e9;
                for(double D=-6.;D<=16.;D+=2.75){const double G=Ground(Is.P+L.Off+F*D,Shift);Lo=std::fmin(Lo,G);Hi=std::fmax(Hi,G);}
                Rough=Hi-Lo;return Hi+Datum;
            };
            double T=Phase-Gait.Strike[S],Rough=0.;T-=std::floor(T);
            const bool Down=!Walks || T<Gait.Stays[S];
            double Points=0.,Stepping=0.;
            // Clear of whatever it passes over.
            auto Clear=[&]
            {
                double Need=0.;
                for(int K=0;K<3;++K)
                {
                    const V3 P=Is.P+Is.R.Turn(Sole[S][K]);
                    const double Free=std::fmin(P.Z,1.5);
                    for(double D=-4.;D<=14.;D+=2.)
                    {
                        const double Fades=1.-std::fabs(D)/16.;
                        Need=std::fmax(Need,(Ground(P+L.Off+F*D,Moved+L.Slide)+Datum+Free-(L.Height+P.Z))*Fades);
                    }
                }
                Ease(L.Raise,Need,Need>L.Raise?40.:14.);
            };
            if(Fresh){L=FFoot();L.Height=L.From=L.To=Under_(Moved,Rough);L.Down=Down;}
            {
                // Where it stood in the street the last time, seen from where she is now.
                double X,Y;World(Is.P+F*L.Slide,X,Y);
                const double Ax=L.X-X,Ay=L.Y-Y;
                const V3 Kept=F*(Ax*At.Fx+Ay*At.Fy)+R*(Ax*At.Rx+Ay*At.Ry);
                if(Fresh || Kept.Size()>70.)L.Off=V3{0,0,0};
                else if(!Walks)
                {
                    const bool Hangs=!L.Down && L.Step<0.;
                    if(L.Step<0. && (Hangs || (Kept.Size()>4. && Foot[1-S].Step<0. && Foot[1-S].Down))){L.Step=0.;L.Off=Kept;L.StepFrom=Kept;L.Lifts=Hangs?0.:4.;L.From=L.Height;}
                    if(L.Step>=0.)
                    {
                        L.StepFrom=L.StepFrom+(Kept-L.Off);
                        L.Step+=H/.36;L.Off=L.StepFrom*(1.-Smooth(L.Step));
                        if(L.Step>=1.)L.Step=-1.;
                    }
                    else L.Off=Kept;
                }
                else if(Down && L.Down && Since<.5)L.Off=Kept;
                else if(!Down)Ease3(L.Off,9.);
                if(Walks)L.Step=-1.;
            }
            if(!Walks)
            {
                // Standing: the clip has both feet down, and she may have been stopped with one in the air.
                const double Here=Under_(Moved+L.Slide,Rough);
                if(L.Step<0.)Ease(L.Height,Here,20.);else L.Height=L.From+(Here-L.From)*Smooth(L.Step);
                L.Lift=L.Step<0.?0.:L.Lifts*4.*L.Step*(1.-L.Step);Clear();
                L.To=L.Height;if(L.Step<0.)L.From=L.Height;L.SlideTo=L.SlideFrom=L.Slide;L.Down=true;L.Chosen=false;Bears[S]=1.;
            }
            else if(Down)
            {
                L.Lift=0.;
                if(!L.Down){L.Height=L.To;L.Slide=L.SlideTo;}
                L.From=L.Height;L.SlideFrom=L.Slide;L.Down=true;L.Chosen=false;
                Ease(L.Raise,0.,25.);
                Bears[S]=std::fmin(1.,std::fmin(T,Gait.Stays[S]-T)/.10);
            }
            else
            {
                const double Air=(T-Gait.Stays[S])/(1.-Gait.Stays[S]);
                if(!L.Chosen)
                {
                    // Where the clip brings it down, and up to 16 cm longer or shorter so that it is not half on a kerb.
                    const double Hip=B[Pelvis].P.Dot(F),Spot=Moved+(1.-T)*Gait.Stride*Long_+Hip+(Gait.Reach-Hip)*Long_-Is.P.Dot(F);
                    double Best=1.e9;
                    for(int K=0;K<=8;++K)for(const double Way:{1.,-1.})
                    {
                        const double D=Way*K*2.,G=Under_(Spot+D,Rough),Cost=std::fabs(D)*.12+(Rough>2.?4.+Rough*.3:0.);
                        if(Cost<Best-1.e-9){Best=Cost;L.To=G;L.SlideTo=D;}
                    }
                    L.Chosen=true;
                }
                L.Down=false;
                // Up early and down late, as one does at a step.
                const bool Rises=L.To>L.From;
                L.Height=L.From+(L.To-L.From)*Smooth(Rises?Air/.6:(Air-.4)/.6);
                L.Slide=L.SlideFrom+(L.SlideTo-L.SlideFrom)*Smooth(Air);
                // Down a kerb: the other knee lets her hips down while the foot is on its way, and it lands on its ball.
                const double Falls=L.From-L.To;
                if(Falls>2.)
                {
                    Stepping=Smooth(Air/.45)*std::fmin(1.,(Falls-2.)/5.);
                    Knees=std::fmax(Knees,Stepping*Falls*KneesBend);
                    Points=Smooth((Air-.45)/.4)*std::fmin(.42,(Falls-2.)*.036);
                }
                Clear();
                Bears[S]=0.;
            }
            Lands[S]=L.Height;
            if(Stepping>0.){Lands[S]=L.To;Bears[S]=Stepping;}
            Ease(L.Point,Points,Points>L.Point?18.:11.);
        }
        LongWas=Long_;
        // Her hips stand between her feet, nearer the one that bears her.
        const double Wl=.25+Bears[0],Wr=.25+Bears[1],Want=(Lands[0]*Wl+Lands[1]*Wr)/(Wl+Wr)-Knees;
        if(Fresh){Hips=Want;HipsRate=0.;Lean=Look=0.;Grip=At.Holds;}
        {
            const int N=int(std::ceil(H*240.));
            for(int I=0;I<N;++I){const double S=H/N;HipsRate+=(13.*13.*(Want-Hips)-2.*13.*HipsRate)*S;Hips+=HipsRate*S;}
        }
        Ease(Grip,At.Holds,At.Holds>Grip?9.:14.);
        // To push the bar with a force she has to bring her weight in front of her feet: as far as it takes to balance.
        const double Weight=62.*9.81,Balance=std::atan(At.Pull*Grip*1.02/(Weight*.92));
        Ease(Lean,std::fmin(std::fmax(Balance*.75,-.10),.36),9.);
        // She looks down at an edge she is about to meet.
        double Edge=0.;
        if(Walks && At.Ground)
        {
            const double Here_=Ground({0,0,0},Moved);
            for(double D=30.;D<=130.;D+=10.)Edge=std::fmax(Edge,std::fabs(Ground({0,0,0},Moved+D)-Here_)>7.?1.:0.);
        }
        Ease(Look,Edge*.20,5.);

        FBone Was[Bones];
        for(int I=0;I<Bones;++I)Was[I]=B[I];
        // From the hips up: each joint turns what hangs on it.
        const double Raise=Hips-Datum;
        const double Tilt=Lean*.45;
        const V3 Base=Was[Pelvis].P+F*(Moved+std::sin(Tilt)*Was[Pelvis].P.Z)+U*(Raise-(1.-std::cos(Tilt))*Was[Pelvis].P.Z);
        // The bar's own roll and swing go part of the way into her shoulders.
        const double Rolls=std::atan2(At.Bar[1].Z,At.Bar[1].X)*Grip,Swings=std::atan2(At.Bar[1].Y,At.Bar[1].X)*Grip;
        const Q4 Bend=Towards(U,F,Lean*.35);
        B[Pelvis]={Base,(Bend*Was[Pelvis].R).Unit()};
        auto Hang=[&](int I,int Up,const Q4& Turn)
        {
            const Q4 By=(B[Up].R*Was[Up].R.Back()).Unit();
            B[I]={B[Up].P+By.Turn(Was[I].P-Was[Up].P),(Turn*By*Was[I].R).Unit()};
        };
        const Q4 Sway=Towards(R,U,Rolls*.18)*Towards(R,F,Swings*.3);
        Hang(Spine,Pelvis,Sway*Bend);
        Hang(Chest,Spine,Sway*Towards(U,F,Lean*.30));
        Hang(Neck,Chest,Towards(U,F,-Lean*.35+Look*.4));
        Hang(Head,Neck,Towards(U,F,-Lean*.35+Look*.6));
        for(int S=0;S<2;++S)Hang(S?ClavicleR:ClavicleL,Chest,Q4());
        Slip=0.;

        // Legs. If one can't reach, her hips come down to it.
        V3 Goal[2];Q4 Pointed[2];double Down=0.;
        for(int S=0;S<2;++S)
        {
            const int T=S?ThighR:ThighL;
            Hang(T,Pelvis,Q4());
            Pointed[S]=Towards(F,U,-Foot[S].Point);
            const V3 Ball=Was[T+2].R.Turn(Sole[S][1]);
            Goal[S]=Feet[S].P+Ball-Pointed[S].Turn(Ball)+F*(Moved+Foot[S].Slide)+Foot[S].Off+U*(Foot[S].Height+Foot[S].Raise+Foot[S].Lift-Datum);
            World(Feet[S].P+F*Foot[S].Slide+Foot[S].Off,Foot[S].X,Foot[S].Y);
            const double Long=((Was[T+1].P-Was[T].P).Size()+(Was[T+2].P-Was[T+1].P).Size())*.995;
            const V3 A=Goal[S]-B[T].P;const double Flat=A.X*A.X+A.Y*A.Y;
            Down=std::fmax(Down,-A.Z-std::sqrt(std::fmax(0.,Long*Long-Flat)));
        }
        // Down as soon as they must, back up at her own pace. What is still missing for a frame or two is in Slip.
        if(Fresh)Sink=Down;else Ease(Sink,Down,Down>Sink?28.:7.);
        for(int I=0;I<Bones;++I)B[I].P=B[I].P-U*Sink;
        for(int S=0;S<2;++S)
        {
            const int T=S?ThighR:ThighL;
            Limb(B,Was,T,Goal[S],Q4());
            B[T+2].R=(Pointed[S]*Was[T+2].R).Unit();
        }
        // Arms: to the bar, or as the clip has them on her moved shoulders.
        auto Mine=[&](const V3& P){return R*P.X+F*P.Y+U*P.Z;};
        const V3 From[3]={R,F,U},To[3]={Mine(At.Bar[1]),Mine(At.Bar[2]),Mine(At.Bar[3])};
        const Q4 Bars=Axes(From,To);
        for(int S=0;S<2;++S)
        {
            const int C=S?ClavicleR:ClavicleL,T=C+1,E=C+3;
            Hang(T,C,Q4());Hang(T+1,T,Q4());Hang(E,T+1,Q4());
            if(Grip<=.001)continue;
            const V3 P=Was[E].P;
            const V3 On=Mine(At.Bar[0])+To[0]*P.Dot(R)+To[1]*P.Dot(F)+To[2]*P.Z;
            const V3 Hand=B[E].P+(On-B[E].P)*Grip;
            const Q4 Free=B[E].R,Held=(Bars*Was[E].R).Unit();
            // The shoulder goes along when the arm is nearly straight.
            const double Long=(Was[T+1].P-Was[T].P).Size()+(Was[E].P-Was[T+1].P).Size();
            const V3 Off=Hand-B[T].P;
            const double Over=std::fmin(std::fmax(0.,Off.Size()-Long*.93),6.);
            if(Over>0.)
            {
                const V3 Is=B[T].P-B[C].P,Go=Is+Off.Unit()*Over;
                const Q4 By=Between(Is,Go);
                B[C].R=(By*B[C].R).Unit();
                B[T].P=B[C].P+By.Turn(Is);B[T+1].P=B[T].P+By.Turn(B[T+1].P-(B[C].P+Is));
            }
            const Q4 Side=(B[Chest].R*Was[Chest].R.Back()).Unit();
            Limb(B,Was,T,Hand,Side);
            B[E].R=Mix(Free,Held,Grip);
        }
        Fresh=false;
    }

private:
    static constexpr double KneesBend=.45;
    struct FFoot{double Height=0,From=0,To=0,Slide=0,SlideFrom=0,SlideTo=0,Raise=0,Point=0,X=0,Y=0,Step=-1.,Lifts=0,Lift=0;V3 Off{0,0,0},StepFrom{0,0,0};bool Down=true,Chosen=false;};
    FFoot Foot[2];
    V3 Sole[2][3];
    double Hips=0,HipsRate=0,Lean=0,Look=0,Grip=0,Sink=0,Since=0,LongWas=1;
    bool Walked=false;
    bool Fresh=true;
    static double Under(int K){return K==0?-6.:K==1?13.:19.;}         // heel, ball and toe, cm ahead of the ankle
    static double Smooth(double T){T=T<0.?0.:T>1.?1.:T;return T*T*(3.-2.*T);}
    static Q4 Mix(const Q4& A,Q4 B,double T)
    {
        if(A.X*B.X+A.Y*B.Y+A.Z*B.Z+A.W*B.W<0.)B={-B.X,-B.Y,-B.Z,-B.W};
        return Q4{A.X+(B.X-A.X)*T,A.Y+(B.Y-A.Y)*T,A.Z+(B.Z-A.Z)*T,A.W+(B.W-A.W)*T}.Unit();
    }
    // Two bones from I to Goal, keeping their lengths and the side the joint between them bends to in the clip (turned by Side).
    void Limb(FBone (&B)[Bones],const FBone (&Was)[Bones],int I,const V3& Goal,const Q4& Side)
    {
        const V3 A0=Was[I+1].P-Was[I].P,B0=Was[I+2].P-Was[I+1].P;
        const double A=A0.Size(),C=B0.Size();
        V3 To=Goal-B[I].P;
        const double Want=To.Size(),D=std::fmin(std::fmax(Want,std::fabs(A-C)+1.),(A+C)*.9995);
        Slip=std::fmax(Slip,std::fabs(Want-D));
        const V3 Axis=To.Unit(),Old=(A0+B0).Unit();
        V3 Pole=Side.Turn(A0-Old*Old.Dot(A0));
        // Carried over with the limb, so that it does not flip when the limb swings.
        Pole=Between(Side.Turn(Old),Axis).Turn(Pole);
        Pole=(Pole-Axis*Axis.Dot(Pole)).Unit();
        const double Along=(D*D+A*A-C*C)/(2.*D),Out=std::sqrt(std::fmax(0.,A*A-Along*Along));
        const V3 Bend=Axis*Along+Pole*Out,End=Axis*D;
        B[I].R=(Between(Side.Turn(A0),Bend)*Side*Was[I].R).Unit();
        B[I+1].P=B[I].P+Bend;
        B[I+1].R=(Between(Side.Turn(B0),End-Bend)*Side*Was[I+1].R).Unit();
        B[I+2].P=B[I].P+End;
    }
};

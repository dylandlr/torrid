#pragma once

// How the steam guns are held: aim, recoil, reload and the arms that reach them.
// FGun below has the numbers of each, the Black Lacquer and the Capstan. Plain C++ with no engine types, so Tools/test_armoury.py can
// compile and check it anywhere. The reference is Tools/armoury/view.py and the
// numbers for recoil and timing come from steam.py and capstan_mech.py beside it.
//
// Eye space in centimetres: X right, Y ahead, Z up, right handed, the same as
// the hands rig in Blender. SteamPistol.cpp converts to Unreal axes at the edge.
#include <cmath>
#include "ViewTorso.h"

namespace SteamGun
{
    constexpr double Pi=3.14159265358979323846;
    struct V
    {
        double X=0,Y=0,Z=0;
        V operator+(const V& B)const{return {X+B.X,Y+B.Y,Z+B.Z};}
        V operator-(const V& B)const{return {X-B.X,Y-B.Y,Z-B.Z};}
        V operator*(double S)const{return {X*S,Y*S,Z*S};}
    };
    inline double Dot(const V& A,const V& B){return A.X*B.X+A.Y*B.Y+A.Z*B.Z;}
    inline V Cross(const V& A,const V& B){return {A.Y*B.Z-A.Z*B.Y,A.Z*B.X-A.X*B.Z,A.X*B.Y-A.Y*B.X};}
    inline double Size(const V& A){return std::sqrt(Dot(A,A));}
    inline V Unit(const V& A){const double L=Size(A);return L>1e-9?A*(1/L):V{0,0,1};}
    struct Q
    {
        double X=0,Y=0,Z=0,W=1;
        Q operator*(const Q& B)const
        {
            return {W*B.X+X*B.W+Y*B.Z-Z*B.Y,W*B.Y-X*B.Z+Y*B.W+Z*B.X,W*B.Z+X*B.Y-Y*B.X+Z*B.W,W*B.W-X*B.X-Y*B.Y-Z*B.Z};
        }
        Q Back()const{return {-X,-Y,-Z,W};}
        V Turn(const V& P)const{const V A{X,Y,Z},T=Cross(A,P)*2;return P+T*W+Cross(A,T);}
    };
    inline Q Unit(const Q& A){const double L=1/std::sqrt(A.X*A.X+A.Y*A.Y+A.Z*A.Z+A.W*A.W);return {A.X*L,A.Y*L,A.Z*L,A.W*L};}
    inline Q About(const V& Axis,double Degrees){const double H=Degrees*Pi/360,S=std::sin(H);const V A=Unit(Axis)*S;return {A.X,A.Y,A.Z,std::cos(H)};}
    // A move away from the bind pose: turn first, then shift.
    struct M
    {
        Q R;V T;
        M operator*(const M& B)const{return {Unit(R*B.R),R.Turn(B.T)+T};}
        V At(const V& P)const{return R.Turn(P)+T;}
        M Back()const{const Q I=R.Back();return {I,I.Turn(T)*-1};}
    };
    inline M Pivot(const Q& R,const V& P){return {R,P-R.Turn(P)};}
    inline M Mix(const M& A,const M& B,double K)
    {
        const double D=A.R.X*B.R.X+A.R.Y*B.R.Y+A.R.Z*B.R.Z+A.R.W*B.R.W,S=D<0?-K:K;
        return {Unit(Q{A.R.X*(1-K)+B.R.X*S,A.R.Y*(1-K)+B.R.Y*S,A.R.Z*(1-K)+B.R.Z*S,A.R.W*(1-K)+B.R.W*S}),A.T*(1-K)+B.T*K};
    }
    inline double Ease(double T,double A,double B){T=(T-A)/(B-A);T=T<0?0:T>1?1:T;return T*T*(3-2*T);}

    namespace Lacquer
    {
        #include "SteamGrip.inl"
    }
    namespace Capstan
    {
        #include "CapstanGrip.inl"
    }
    using Lacquer::Fingers;using Lacquer::Bind_R;using Lacquer::Bind_L; // one pair of hands, so one bind for every gun
    constexpr int FingerCount=sizeof(Fingers)/sizeof(Fingers[0]);
    static_assert(sizeof(Capstan::Fingers)==sizeof(Lacquer::Fingers),"both grips must be written for the same fingers");

    struct FHold{V At;double Pitch,Yaw,Roll;};
    struct FHands{const M &Hand;const M* Fingers;};
    struct FGun
    {
        int Shots;
        double Size;            // the gun is drawn this many times as large as it was modelled. The hands are not: grip.py fits them to the larger gun, so refit when it changes
        double Interval;        // s between shots
        double ClipSeconds;     // length of the reload clip; the left hand needs Reach to get to the gun first
        double Reach,ClickSeconds,FireLead;
        double KickBack,KickRise; // cm and degrees. Back is the solved frame kick, the rise is a chosen look
        double RiseW,RiseZ;     // the wrist's own spring for the rise. It is slower than the shove, so quick shots add up
        V Palm;                 // the kick turns the gun about this point
        FHold Hold,Lean;        // gun origin and attitude while aiming, and turned in to show the reload
        double Elbow,ElbowLean; // degrees the right elbow is lifted out to the side in each: see Arm
        double LeanFrom,LeanTo; // s into the clip: when the gun starts back to the aim, and when it is there
        double Take,Leave,Gone; // s into the clip: left hand on, letting go, and away
        double Pop;             // cm. The hand goes no nearer the shell than this; the latch does the rest
        FHands Grip,Press,Pinch;
        V From,Side;            // cm. Where the left hand comes from: below first, then this far to the side of the hold
        const M (*Open)[FingerCount]; // the left fingers let go by thirds, so that they close round what they take. Null: they stay as they are
        double LoadSeconds()const{return ClipSeconds+Reach;}
        // Still in the click of an empty gun, before its reload. Bell.Load is a float, and 2.15f is a little more than 2.15.
        bool Dry(double Load)const{return Load>LoadSeconds()+.001;}
    };
    // Six ampoules. Solver: frame kick 12.7 mm.
    static const FGun BlackLacquer{6,1.10,.215,1.9,.25,.22,.05,1.27,15.,11,.72,{0,-5.5,-7.7},
        {{8.2,30.5,-8.6},1,2.2,5},{{4.0,35.0,-3.0},20,38,14},145,80,1.58,1.9,.13,1.46,1.8,1.54,
        {Lacquer::GripHand,Lacquer::GripFingers},{Lacquer::PressHand,Lacquer::PressFingers},{Lacquer::PinchHand,Lacquer::PinchFingers},{-9,-7,-24},{},nullptr};
    // Twenty capsules, five barrels. Solver: kick 3.9 mm, and the wheel takes 44 of every 100 parts of the climb.
    static const FGun Rotary{20,1.10,.17,2.3,.25,.22,.034,.39,3.2,9,.85,{0,-17.6,-11},
        {{10,46.5,-7.2},2.5,8,3},{{9.0,47.0,-7.0},5,20,6},105,100,1.9,2.25,.04,1.86,2.15,0,
        {Capstan::GripHand,Capstan::GripFingers},{Capstan::PressHand,Capstan::PressFingers},{Capstan::PinchHand,Capstan::PinchFingers},{-14,1,-20},{-8,6,1},Capstan::OpenFingers};
    constexpr int RotarySlot=4; // Bell.Weapon: 0 is the Black Lacquer, 1 to 3 are the older pieces
    inline const FGun& Kit(int Weapon){return Weapon==RotarySlot?Rotary:BlackLacquer;}
    inline bool Loads(int Weapon){return Weapon==0 || Weapon==RotarySlot;}

    // A damped spring each way for the hand's give after each shot.
    struct FKick
    {
        double Back=0,BackRate=0,Rise=0,RiseRate=0;
        double RiseW=11,RiseZ=.72; // the gun's, taken at the shot
        static constexpr double W=19,Z=.7,Gain=.437; // peak of the spring, stepped as below, per unit of launch speed over W
        // The same peak for a spring of any damping.
        static double Peak(double D){const double S=std::sqrt(1-D*D);return std::exp(-D/S*std::atan2(S,D));}
        void Shot(const FGun& G){BackRate+=G.KickBack*W/Gain;RiseW=G.RiseW;RiseZ=G.RiseZ;RiseRate+=G.KickRise*RiseW/Peak(RiseZ);}
        void Step(double Dt)
        {
            for(Dt=Dt<0?0:Dt>.25?.25:Dt;Dt>1e-9;)
            {
                const double H=Dt<1/480.?Dt:1/480.;Dt-=H;
                BackRate+=(-W*W*Back-2*Z*W*BackRate)*H;Back+=BackRate*H;
                RiseRate+=(-RiseW*RiseW*Rise-2*RiseZ*RiseW*RiseRate)*H;Rise+=RiseRate*H;
            }
        }
    };
    inline M Place(const FHold& H){return {Unit(About({0,0,1},H.Yaw)*About({1,0,0},H.Pitch)*About({0,1,0},H.Roll)),H.At};}

    // Seconds into the reload clip, negative while the left hand is still on its way.
    inline double ClipTime(const FGun& G,double Load){return G.ClipSeconds-Load;}
    inline double Leaning(const FGun& G,double Load)
    {
        const double T=ClipTime(G,Load);
        return Load<=0||G.Dry(Load)?0:Ease(T,-G.Reach,.1)*(1-Ease(T,G.LeanFrom,G.LeanTo));
    }
    inline double Elbow(const FGun& G,double Load){return G.Elbow+(G.ElbowLean-G.Elbow)*Leaning(G,Load);}
    // Gun frame in eye space: X right, Y down the barrel, Z up, origin at the chamber or, for
    // the Capstan, at the big gear on the barrels' axis.
    // Carry moves it as a whole in eye space and Worn about its own grip: SteamMove.h.
    inline M Gun(const FGun& K,double Load,const FKick& Kick,const M& Carry={},const M& Worn={})
    {
        const M Aim=Mix(Place(K.Hold),Place(K.Lean),Leaning(K,Load));
        const M Give={{},V{0,-Kick.Back,.3*Kick.Back}};
        return Carry*Give*Aim*Pivot(About({1,0,0},Kick.Rise),K.Palm)*Worn;
    }

    // Shoulder, elbow and wrist. The hand is held by the gun and never moves for the arm. The shoulder is the joint of the
    // player's torso (ViewTorso.h), the same as for the bare hands. The elbow is turned a set angle about the line from
    // shoulder to wrist, away from hanging straight down (FGun::Elbow). Where the wrist would still bend by more than Spare of
    // what it can do, the forearm swings towards the hand and the shoulder gives, by Shrug at the most, as a collar bone does.
    // Aiming takes all of that, because the wrist is so near the eye, but there it is below the edge of the picture.
    constexpr double ElbowLeft=-45,Spare=.5,Shrug=7; // degrees, positive to the player's right; share; cm
    struct FArm{M Clavicle,Upper,Lower,Twist1,Twist2,Hand;};
    inline Q Basis(const V& Along,const V& Up)
    {
        const V A=Unit(Along),N=Unit(Cross(A,Up)),B=Cross(A,N);
        const double T=A.X+N.Y+B.Z;
        if(T>0){const double S=std::sqrt(T+1)*2;return Unit(Q{(N.Z-B.Y)/S,(B.X-A.Z)/S,(A.Y-N.X)/S,S/4});}
        if(A.X>N.Y&&A.X>B.Z){const double S=std::sqrt(1+A.X-N.Y-B.Z)*2;return Unit(Q{S/4,(N.X+A.Y)/S,(B.X+A.Z)/S,(N.Z-B.Y)/S});}
        if(N.Y>B.Z){const double S=std::sqrt(1+N.Y-A.X-B.Z)*2;return Unit(Q{(N.X+A.Y)/S,S/4,(B.Y+N.Z)/S,(B.X-A.Z)/S});}
        const double S=std::sqrt(1+B.Z-A.X-N.Y)*2;return Unit(Q{(B.X+A.Z)/S,(B.Y+N.Z)/S,S/4,(A.Y-N.X)/S});
    }
    inline ViewTorso::FAt Ahead(const V& A){return {A.Y,A.X,A.Z};} // between the two frames, both ways
    inline V Ahead(const ViewTorso::FAt& A){return {A.Y,A.X,A.Z};}
    // What the bend between forearm and hand asks of the wrist, as a share of what it can do: ViewTorso::FArm::Strain. Along and Palm are the hand's.
    inline double Strain(const V& Fore,const V& Along,const V& Palm)
    {
        const double P=Dot(Fore,Palm),R=Dot(Fore,Cross(Along,Palm)),S=std::sqrt(P*P+R*R);
        return S<1e-9?0:std::atan2(S,Dot(Fore,Along))*180/Pi/S*std::sqrt(P*P/(ViewTorso::Fold*ViewTorso::Fold)+R*R/(ViewTorso::Lean*ViewTorso::Lean));
    }
    inline double Strain(const V (&Bind)[3],const FArm& A)
    {
        const V L=Unit(Bind[2]-Bind[1]),E=A.Lower.At(Bind[1]);
        return Strain(Unit(A.Hand.At(Bind[2])-E),A.Hand.R.Turn(L),A.Hand.R.Turn(Unit(V{0,0,1}-L*L.Z)));
    }
    inline FArm Arm(const V (&Bind)[3],const M& Hand,bool Right,double Lift)
    {
        const V S0=Bind[0],E0=Bind[1],W0=Bind[2],Wrist=Hand.At(W0);
        const double A=Size(E0-S0),B=Size(W0-E0),Most=(A+B)*.985;
        const V Joint=Ahead(ViewTorso::Carried(Right,Ahead(Wrist)));
        V S=Joint,D=Wrist-S;double R=Size(D);
        if(R>Most){S=S+D*((R-Most)/R);D=Wrist-S;R=Size(D);}
        const double Least=std::fabs(A-B)+.5;if(R<Least)R=Least;
        D=Unit(D);
        const double C=(A*A+R*R-B*B)/(2*A*R);
        const V Down=Unit(V{0,0,-1}+D*D.Z),Side=Cross(Down,D);
        V E=S+D*(A*C)+(Down*std::cos(Lift*Pi/180)+Side*std::sin(Lift*Pi/180))*(A*std::sqrt(C*C<1?1-C*C:0));
        const V Bone0=Unit(W0-E0),Along=Hand.R.Turn(Bone0),Palm=Hand.R.Turn(Unit(V{0,0,1}-Bone0*Bone0.Z)),Free=Unit(Wrist-E),Pulled=S;
        if(Strain(Free,Along,Palm)>Spare)
        {
            // The least swing that spares the wrist, or as much of it as the shoulder can give.
            double Low=0,High=1;
            for(int I=0;I<24;++I)
            {
                const double K=(Low+High)/2;const V F=Unit(Free*(1-K)+Along*K),At=Wrist-F*B;
                if(Size(At+Unit(Pulled-At)*A-Pulled)>Shrug || Strain(F,Along,Palm)<Spare)High=K;else Low=K;
            }
            E=Wrist-Unit(Free*(1-Low)+Along*Low)*B;S=E+Unit(Pulled-E)*A;
        }
        const V Hinge0=Cross(E0-S0,W0-E0),Hinge=Cross(E-S,Wrist-E);
        auto Bone=[&](const V& P0,const V& P1,const V& Q0,const V& Q1)
        {
            const Q T=Unit(Basis(Q1-Q0,Hinge)*Basis(P1-P0,Hinge0).Back());
            return M{T,Q0-T.Turn(P0)};
        };
        const M Upper=Bone(S0,E0,S,E),Fore=Bone(E0,W0,E,Wrist);
        const V Axis=Unit(Wrist-E);
        Q Left=Unit(Hand.R*Fore.R.Back());
        if(Left.W<0)Left={-Left.X,-Left.Y,-Left.Z,-Left.W};
        const double Twist=2*std::atan2(Dot({Left.X,Left.Y,Left.Z},Axis),Left.W)*180/Pi;
        // As in ViewTorso.h: the forearm takes part of the roll itself, at most 45 degrees, and the two twist bones .32 and .64 of the rest, as the hands are rigged.
        const double Own=std::fmax(-45.,std::fmin(45.,.3*Twist));
        auto Rolled=[&](double K){return Pivot(About(Axis,Own+(Twist-Own)*K),E)*Fore;};
        return {{{},S-S0},Upper,Rolled(0),Rolled(.32),Rolled(.64),Hand};
    }
    // Shots to show on screen: what is left until the hand takes the clip or the hopper, none while it is off, all once the new one is home.
    inline int Marks(const FGun& G,double Load,int Left)
    {
        const double T=ClipTime(G,Load);
        return Load<=0||T<G.Take?Left:T<G.Leave?0:G.Shots;
    }
    // 0 while the left hand is away, 1 while it holds the clip or the hopper.
    inline double Holding(const FGun& G,double Load)
    {
        const double T=ClipTime(G,Load),In=(T+G.Reach)/(G.Take+G.Reach),Out=(G.Gone-T)/(G.Gone-G.Leave);
        const double K=In<Out?In:Out;return K<0?0:K>1?1:K;
    }
    // The left hand rides on the clip or the hopper. It comes from below and to the left, and leaves the same way. On the
    // Black Lacquer it never goes nearer the shell than where the clip springs out to: the latch draws the last stretch.
    inline M LeftHand(const FGun& G,const M& Gun,M Clip,double Load)
    {
        if(G.Pop>0 && Clip.T.X>-G.Pop)Clip={{},{-G.Pop,0,0}};
        const double On=Holding(G,Load);
        M H=Gun*Clip*G.Pinch.Hand;
        H.T=H.T+G.From*(1-Ease(On,0,G.Open?.7:1))+G.Side*(1-Ease(On,.3,1));
        return H;
    }
    inline M LeftFinger(const FGun& G,int I,double Load)
    {
        if(!G.Open)return G.Pinch.Fingers[I];
        const double Free=3*(1-Ease(Holding(G,Load),.5,1));
        const int Step=Free<1?0:Free<2?1:2;
        const M *A=Step?G.Open[Step-1]:G.Pinch.Fingers,*B=G.Open[Step];
        // Each bone turns about its own joint. Blending the whole moves instead cuts the corner and pulls the finger apart.
        const int Root=I<16?I-I%4:16; // four bones a finger, then the thumb's three
        M Out;
        for(int J=Root;J<=I;++J)
        {
            const Q Shut=J==Root?A[J].R:A[J-1].R.Back()*A[J].R,Wide=J==Root?B[J].R:B[J-1].R.Back()*B[J].R;
            Out=Out*Pivot(Mix({Shut,{}},{Wide,{}},Free-Step).R,Capstan::Joints_L[J]);
        }
        return Out;
    }
}

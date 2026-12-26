#pragma once

// How a steam gun's weight shows while it is carried: breath, stride, the lag behind a turning head, drawing and putting
// away, the twist of a shot, and the knocks the hands feel through the reload. SteamPistol.h places the gun and the arms;
// this adds what is left over. Plain C++ like that file, and tested the same way. The study behind the numbers and the
// times these moves must agree with are in Docs/Armoury/GunMotion.md and GunEvents.md.
#include "SteamPistol.h"

namespace SteamMove
{
    using SteamGun::V;using SteamGun::M;using SteamGun::Q;using SteamGun::About;using SteamGun::Pivot;using SteamGun::Ease;using SteamGun::Pi;
    // Solved exactly for a goal that holds still during the step, so 30 and 240 frames a second agree.
    struct FSpring
    {
        double X=0,Rate=0;
        double Step(double Goal,double W,double Z,double Dt)
        {
            const double E=X-Goal,D=W*std::sqrt(1-Z*Z),F=std::exp(-Z*W*Dt),C=std::cos(D*Dt),S=std::sin(D*Dt);
            X=Goal+F*(E*C+(Rate+Z*W*E)/D*S);Rate=F*(Rate*C-(Z*Rate+W*E)*W/D*S);
            return X;
        }
    };
    // 1 at T=0, settling on 0 with one small overshoot.
    inline double Settle(double T,double W,double Z)
    {
        if(T<=0)return 1;
        const double D=W*std::sqrt(1-Z*Z);return std::exp(-Z*W*T)*(std::cos(D*T)+Z*W/D*std::sin(D*T));
    }
    // A knock at T=0: rises to 1 and rings out.
    inline double Ring(double T,double W,double Z)
    {
        if(T<=0)return 0;
        const double S=std::sqrt(1-Z*Z),D=W*S,Top=std::atan2(S,Z)/D;
        return std::exp(-Z*W*(T-Top))*std::sin(D*T)/S;
    }

    // Degrees and cm at the peak. Pitch lifts the muzzle, Yaw turns it left, Roll leans the top to the right. X right, Y ahead, Z up.
    struct FTilt{double Pitch=0,Yaw=0,Roll=0,X=0,Y=0,Z=0;};
    struct FKnock{double At;FTilt By;};              // s into the reload clip: something stops hard
    struct FLift{double From,Up,Down,To;FTilt By;};  // the gun is moved on purpose, held there, and brought back
    struct FBody
    {
        double Rise,Drop;            // s from out of sight until it may fire, and s to put away
        double RiseW,RiseZ;          // the spring that brings it up
        FTilt Low;                   // where it comes from, about the shoulder
        double RollLate;             // s. The roll starts this much later than the lift
        double Lag,LagMost,LagW,LagZ;// degrees behind a turn, for each degree a second; the most; its spring
        double Breath,Stride;        // cm
        double Twist,Side;           // degrees a shot
        double KnockW,KnockZ;
        const FKnock* Knocks;int KnockCount;
        const FLift* Lifts;int LiftCount;
        double HandAt;               // eases the lifts out while the gun returns to the aim
    };
    // Black Lacquer: latch springs open, the rail leaves with a flick of the wrist, the new one is pushed home, latch shuts.
    static const FKnock LacquerKnocks[]={{.04,{.7,0,-1.6,.05,0,.10}},{.13,{-.3,.4,.9,.12,0,0}},{.45,{0,-.5,-1.2,.10,0,0}},{1.44,{.3,-.8,1.0,.30,0,0}},{1.55,{1.5,-.6,2.6,.38,0,.16}}};
    static const FLift LacquerLifts[]={{.12,.34,.46,.80,{1.5,2.5,-5.5,0,0,.3}},{.98,1.30,1.46,1.62,{2.5,-1.5,4.0,-.35,0,.4}}};
    // Capstan: the hopper unlocks and springs up, the lever hits its stop, the weight leaves the hand and comes back, twist, wind.
    static const FKnock CapstanKnocks[]={{.04,{-.5,0,.4,0,0,-.15}},{.16,{.9,0,-.5,0,0,.30}},{.42,{-.8,.3,.8,0,-.1,-.10}},{.66,{.6,0,0,0,0,.35}},{1.52,{-1.7,.3,.5,0,0,-.75}},{1.84,{.3,1.3,2.0,.1,0,0}},{2.12,{-1.4,-.4,-1.3,0,-.2,-.25}}};
    static const FLift CapstanLifts[]={{.30,.62,.80,1.20,{1.6,0,-2.0,0,0,.9}},{1.22,1.50,1.52,1.70,{1.0,0,1.0,0,0,.5}},{1.66,1.82,1.88,2.10,{0,2.0,2.5,0,0,0}}};
    static const FBody Pistol{.30,.20,17,.68,{-50,16,34,3,-2,-7},.045,.020,3.2,15,.60,.16,.42,1.9,.8,34,.34,LacquerKnocks,5,LacquerLifts,2,1.58};
    // Three times the weight and most of it out in front: it comes up later, lags further and stops more slowly.
    static const FBody Heavy{.42,.24,11.5,.72,{-54,10,20,2,-3,-9},.06,.030,4.6,10.5,.58,.26,.60,.9,.5,27,.30,CapstanKnocks,7,CapstanLifts,3,1.90};
    inline const FBody& Body(int Slot){return Slot==SteamGun::RotarySlot?Heavy:Pistol;}
    // The older pieces come up in the time they always took and are put away at once.
    inline double Rise(int Slot){return SteamGun::Loads(Slot)?Body(Slot).Rise:.24;}
    inline double Drop(int Slot){return SteamGun::Loads(Slot)?Body(Slot).Drop:0;}
    // Bell.Swap counts down through the old piece's Drop, then the new one's Rise.
    inline int InHand(int Held,int Weapon,double Swap){return Swap>Rise(Weapon)+1e-4?Held:Weapon;}

    inline M Tilt(const FTilt& T,double K,const V& About_)
    {
        M Out=Pivot(Unit(About({0,0,1},T.Yaw*K)*About({1,0,0},T.Pitch*K)*About({0,1,0},T.Roll*K)),About_);
        Out.T=Out.T+V{T.X*K,T.Y*K,T.Z*K};return Out;
    }
    static const V Shoulder{8,10,-30};
    // Coming up, Since seconds after it was first in the hand. The lift leads, the roll follows, and both run a little past and settle.
    inline M Raised(const FBody& B,double Since)
    {
        if(Since>2)return {};
        const double Lift=Settle(Since,B.RiseW,B.RiseZ),Roll=Settle(Since-B.RollLate,B.RiseW*.85,B.RiseZ+.1);
        FTilt T=B.Low;T.Pitch*=Lift;T.X*=Roll;T.Y*=Lift;T.Z*=Lift;T.Yaw*=Roll;T.Roll*=Roll;
        return Tilt(T,1,Shoulder);
    }
    // Going down: a slight lift first, then it falls away faster and faster. Gone runs from 0 to 1.
    inline M Lowered(const FBody& B,double Gone)
    {
        Gone=Gone<0?0:Gone>1?1:Gone;
        FTilt T=B.Low;T.Yaw*=.5;T.Roll*=.6;
        return Tilt(T,Gone*Gone*(1.35-.35*Gone)-.035*std::sin(Pi*Gone)*(1-Gone),Shoulder);
    }
    // What the reload does to the gun itself, T seconds into its clip. Zero again by the time it is back at the aim.
    inline M Worked(const FBody& B,double T,double End,const V& Palm)
    {
        FTilt S;auto Add=[&](const FTilt& A,double K){S.Pitch+=A.Pitch*K;S.Yaw+=A.Yaw*K;S.Roll+=A.Roll*K;S.X+=A.X*K;S.Y+=A.Y*K;S.Z+=A.Z*K;};
        for(int I=0;I<B.KnockCount;++I)Add(B.Knocks[I].By,Ring(T-B.Knocks[I].At,B.KnockW,B.KnockZ));
        for(int I=0;I<B.LiftCount;++I)Add(B.Lifts[I].By,Ease(T,B.Lifts[I].From,B.Lifts[I].Up)*(1-Ease(T,B.Lifts[I].Down,B.Lifts[I].To)));
        return Tilt(S,1-Ease(T,B.HandAt,End),Palm);
    }

    // Carried state, stepped once a frame.
    struct FLook{double Dt=0,Pitch=0,Yaw=0,Walked=0,Steps=0;bool Still=false;}; // s, degrees with yaw to the right, metres, footsteps: whole as a foot lands
    struct FCarry
    {
        FSpring Turn,Nod,Go,Twist,Side;
        FLook Was;
        double Clock=0;
        bool Woken=false;
        unsigned Dice=2463534242u;
        void Shot(const FBody& B)
        {
            // Never the same twice: mostly to the right, as a right hand gives.
            auto Roll=[&]{Dice^=Dice<<13;Dice^=Dice>>17;Dice^=Dice<<5;return (Dice>>8)/16777216.;};
            constexpr double W=21,Gain=.46; // peak of a .6 damped spring per unit of speed over W
            Twist.Rate+=B.Twist*(.55+.9*Roll())*(Roll()<.78?1:-.6)*W/Gain;
            Side.Rate+=B.Side*(1.6*Roll()-1.1)*W/Gain;
        }
        // Eye space. Aiming calms it: Calm 1 leaves a quarter.
        M Step(const FBody& B,const FLook& Now,const V& Palm,double Calm=0)
        {
            const double Dt=Now.Dt<0?0:Now.Dt>.1?.1:Now.Dt;
            double Swing=Now.Yaw-Was.Yaw;Swing-=360*std::floor((Swing+180)/360);
            const double Tip=Now.Pitch-Was.Pitch,Gone=Now.Walked-Was.Walked;
            const bool Cut=!Woken||std::fabs(Swing)>75||std::fabs(Tip)>60||std::fabs(Gone)>2; // moved at once, not walked or turned
            Was=Now;Woken=true;
            if(Dt>1e-6)
            {
                Clock+=Dt;
                auto Most=[&](double A){return A<-B.LagMost?-B.LagMost:A>B.LagMost?B.LagMost:A;};
                Turn.Step(Cut?0:Most(Swing/Dt*B.Lag),B.LagW,B.LagZ,Dt);
                Nod.Step(Cut?0:Most(-Tip/Dt*B.Lag*.8),B.LagW,B.LagZ,Dt);
                const double Pace=Cut?0:Gone/Dt;
                Go.Step(Pace<=0?0:Pace>3.2?1:Pace/3.2,8,.9,Dt);
                Twist.Step(0,21,.6,Dt);Side.Step(0,21,.6,Dt);
            }
            const double Ease_=1-.75*Calm;
            FTilt T;
            // The muzzle trails the turn and the hands trail it less, so the gun pivots in the picture instead of sliding.
            T.Yaw=Turn.X+Side.X;T.Pitch=Nod.X;T.Roll=-.45*Turn.X+Twist.X;T.X=-.10*Turn.X;T.Z=.08*Nod.X;
            if(!Now.Still)
            {
                const double Air=2*Pi*Clock*.25,Foot=2*Pi*Now.Steps;
                T.Z+=B.Breath*Ease_*std::sin(Air)-B.Stride*Go.X*std::cos(Foot-.7);
                T.X+=.35*B.Breath*Ease_*std::sin(Air*.5+1)+.8*B.Stride*Go.X*std::sin(Foot*.5-.6);
                T.Pitch+=.9*B.Breath*Ease_*std::sin(Air-.7)+.7*B.Stride*Go.X*std::cos(Foot-1.5); // the muzzle follows the hand, late
                T.Yaw+=.5*B.Breath*Ease_*std::sin(Air*.37);
                T.Roll+=1.1*B.Stride*Go.X*std::sin(Foot*.5-1.2);
            }
            return Tilt(T,1,Palm);
        }
    };
}

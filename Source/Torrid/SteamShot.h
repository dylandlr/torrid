#pragma once

// A steam gun's shot after it leaves the barrel: flight, drop, drag, what it meets, and how the Capstan's capsule bursts.
// Plain C++ in SI units, so Tools/test_armoury.py can compile and check it anywhere. NinthBell.cpp flies the shots,
// GunFX.cpp and the sounds read them. Sources: Docs/Armoury/Ballistics.md.
#include "SteamPistol.h"

namespace SteamShot
{
    using SteamGun::V;using SteamGun::Dot;using SteamGun::Size;using SteamGun::Unit;using SteamGun::Cross;using SteamGun::Pi;
    constexpr double Gravity=9.81,Air=1.204,AirViscosity=1.81e-5,Sound=343.2; // 20 C at sea level

    struct FLoad
    {
        double Mass,Bore,Speed;            // kg, m, m/s, from steam.py and capstan_mech.py
        double Damage;                     // at the muzzle's energy
        double Fluid;                      // kg of green medium inside, 0 for a solid ball
        double Density,Tension,Viscosity;  // of that medium
        V Muzzle;                          // cm from the gun's origin on the model as it was made, before FGun::Size: X right, Y ahead, Z up
        double Area()const{return Pi*Bore*Bore/4;}
        double Energy(double Is)const{return .5*Mass*Is*Is;}
    };
    // A steel ball. 4.2 g at 10 mm is 8.0 g/cc.
    static const FLoad Ball{.0042,.0100,166.,56,0,0,0,0,{0,18,0}};
    // 2.6 g at 10.5 mm is 4.3 g/cc, too light for solid steel. A steel shell with a 1 mm wall (2.22 g) round .32 cc of green
    // brine (.38 g) comes to exactly that, so this is what the capsules in the hopper hold.
    static const FLoad Capsule{.0026,.0105,168.5,30,.00038,1180,.075,.004,{0,7.7,-1.74}};
    inline const FLoad& Load(int Slot){return Slot==SteamGun::RotarySlot?Capsule:Ball;}

    // Sphere drag. Clift and Gauvin's fit, good to about Re 2e5; ours start near 1.1e5. Shocks only matter above about Mach .6, which neither gun reaches.
    inline double Cd(double Re)
    {
        if(Re<1e-6)return 0;
        return 24/Re*(1+.15*std::pow(Re,.687))+.42/(1+42500*std::pow(Re,-1.16));
    }
    struct FShot
    {
        V At,Way;            // m, m/s
        double Age=0,Path=0; // s, m
        int Slot=0,Serial=0;
        bool Live=false;
        // The scenery stands still, so the wall it will meet is found once, when it is fired. End is its age there.
        double End=1e9;
        V Stop,Face;
    };
    inline V Pull(const FLoad& L,const V& Way)
    {
        const double S=Size(Way);
        return Way*(-.5*Air*Cd(Air*S*L.Bore/AirViscosity)*L.Area()*S/L.Mass)+V{0,0,-Gravity};
    }
    // Fourth-order steps no longer than 1/120 s. The result does not depend on the frame rate to a tenth of a millimetre.
    inline void Fly(FShot& S,double Dt)
    {
        const FLoad& L=Load(S.Slot);
        for(int N=int(std::ceil(Dt*120-1e-9)),I=0;I<N;++I)
        {
            const double H=Dt/N;
            const V A1=Pull(L,S.Way),V2=S.Way+A1*(H/2),A2=Pull(L,V2),V3=S.Way+A2*(H/2),A3=Pull(L,V3),V4=S.Way+A3*H,A4=Pull(L,V4);
            const V Move=(S.Way+V2*2+V3*2+V4)*(H/6);
            S.At=S.At+Move;S.Path+=Size(Move);S.Way=S.Way+(A1+A2*2+A3*2+A4)*(H/6);
        }
        S.Age+=Dt;
    }
    // The barrel points where the eye looks. The sights allow for drop out to Zero metres, and past that the shot falls below them.
    constexpr double Zero=25;
    inline V Aim(int Slot,const V& Muzzle,const V& Target)
    {
        const FLoad& L=Load(Slot);
        const V Line=Target-Muzzle;const double Range=Size(Line);
        if(Range<.05)return Unit(Line)*L.Speed;
        const V Mark=Muzzle+Line*((Range<Zero?Range:Zero)/Range);
        V Hold=Mark;
        for(int Pass=0;Pass<3;++Pass)
        {
            FShot S;S.At=Muzzle;S.Slot=Slot;S.Way=Unit(Hold-Muzzle)*L.Speed;
            const V Out=Unit(Mark-Muzzle);const double Far=Size(Mark-Muzzle);
            V Was=S.At;
            for(int I=0;I<400 && Dot(S.At-Muzzle,Out)<Far;++I){Was=S.At;Fly(S,1/240.);}
            const double A=Dot(Was-Muzzle,Out),B=Dot(S.At-Muzzle,Out);
            const V Here=Was+(S.At-Was)*(B>A?(Far-A)/(B-A):0);
            Hold=Hold+(Mark-Here);
        }
        return Unit(Hold-Muzzle)*L.Speed;
    }
    // Seconds to cover Range metres, to lead a moving target by.
    inline double Time(int Slot,double Range)
    {
        FShot S;S.Slot=Slot;S.Way={0,Load(Slot).Speed,0};
        while(S.Path<Range && S.Age<2)Fly(S,1/120.);
        return S.Age-(S.Path-Range)/Size(S.Way);
    }
    // Where the muzzle is while aiming, in cm from the eye: X right, Y ahead, Z up.
    inline V Muzzle(int Slot){return SteamGun::Gun(SteamGun::Kit(Slot),0,{}).At(Load(Slot).Muzzle*SteamGun::Kit(Slot).Size);}
    // Seconds a shot is followed before it is dropped, about 200 m.
    constexpr double Life=2;
    // Finds what stands in a shot's way. Ray(A,B,At,Face) gives the first scenery between two points in metres. Chords of
    // 1/20 s stay within 3 mm of the true path.
    template<class TRay> void Plan(FShot& S,TRay&& Ray)
    {
        FShot T=S;
        while(T.Age<Life)
        {
            const V Was=T.At;const double Then=T.Age;
            Fly(T,.05);
            if(Ray(Was,T.At,S.Stop,S.Face)){S.End=Then+.05*Size(S.Stop-Was)/Size(T.At-Was);return;}
        }
    }
    // First touch of a ball of radius R that moves C0 to C1 while the shot goes A to B. 0 to 1 along the step, or 2 for a miss.
    inline double Meet(const V& A,const V& B,const V& C0,const V& C1,double R)
    {
        const V P=A-C0,D=(B-A)-(C1-C0);
        const double C=Dot(P,P)-R*R,E=Dot(P,D),F=Dot(D,D);
        if(C<=0)return 0;
        const double Q=E*E-F*C;
        if(E>=0||Q<0||F<1e-18)return 2;
        const double T=(-E-std::sqrt(Q))/F;
        return T<=1?T:2;
    }
    // Damage is full while the shot keeps eight tenths of its muzzle energy, 11 m for the Capstan and 18 m for the pistol, and falls with the energy after that.
    inline double Damage(int Slot,double Speed)
    {
        const FLoad& L=Load(Slot);const double K=L.Energy(Speed)/(.8*L.Energy(L.Speed));
        return L.Damage*(K<1?K:1);
    }

    // Where a shot ended, for the effects, the sounds and the thing it struck.
    struct FStrike
    {
        V At,Normal,Way;  // m, unit, m/s as it arrived
        double Time=0;    // the trial's clock
        int Slot=0,Serial=0,Target=-1; // Target: which moth or cicada, -1 for a wall or the ground
    };

    // The capsule splits and its fluid splashes. K=We^.5 Re^.25 on the speed into the surface: past about 50 (Mundo) a drop
    // splashes instead of spreading. Drops are fewer the larger they are, N(r)~exp(-r/r0) (Xu 2007).
    struct FBurst{double We=0,Re=0,K=0;bool Splash=false;double Energy=0;};
    inline FBurst Burst(const FStrike& S)
    {
        const FLoad& L=Load(S.Slot);FBurst B;
        B.Energy=L.Energy(Size(S.Way));
        if(L.Fluid<=0)return B;
        const double In=std::fabs(Dot(S.Way,S.Normal));
        const double D=std::cbrt(6*L.Fluid/(Pi*L.Density));
        B.We=L.Density*In*In*D/L.Tension;B.Re=L.Density*In*D/L.Viscosity;
        B.K=std::sqrt(B.We)*std::pow(B.Re,.25);B.Splash=B.K>50;
        return B;
    }
    inline double Random(unsigned& Seed){Seed=Seed*1664525u+1013904223u;return ((Seed>>8)+.5)/16777216.;}
    struct FDrop{V At,Way;double Radius;};
    // Fills Out with N drops that share the medium's volume. They leave within the splash's thin crown, faster when smaller,
    // and never carry more than a third of the energy the fluid came in with.
    inline int Splash(const FStrike& S,FDrop* Out,int N)
    {
        const FLoad& L=Load(S.Slot);
        if(L.Fluid<=0||N<=0)return 0;
        unsigned Seed=unsigned(S.Serial)*2654435761u+77u;
        const V Up=S.Normal,Slide=S.Way-Up*Dot(S.Way,Up);
        const V Side=Unit(Cross(Up,std::fabs(Up.Z)<.9?V{0,0,1}:V{1,0,0})),Fore=Cross(Up,Side);
        const double In=std::fabs(Dot(S.Way,Up));
        double Volume=0,Kinetic=0;
        for(int I=0;I<N;++I)
        {
            const double R=.0002-.0004*std::log(1-.985*Random(Seed)),Turn=2*Pi*(I+Random(Seed))/N;
            const double Lift=(10+45*Random(Seed))*Pi/180,Speed=In*(.05+.45*Random(Seed))*std::sqrt(.0002/R);
            Out[I]={S.At+Up*.002,(Side*std::cos(Turn)+Fore*std::sin(Turn))*(Speed*std::cos(Lift))+Up*(Speed*std::sin(Lift))+Slide*.35,R};
            Volume+=4*Pi/3*R*R*R;
        }
        const double Grow=std::cbrt(L.Fluid/L.Density/Volume);
        for(int I=0;I<N;++I){Out[I].Radius*=Grow;const double R=Out[I].Radius;Kinetic+=.5*L.Density*4*Pi/3*R*R*R*Dot(Out[I].Way,Out[I].Way);}
        const double Most=.5*L.Fluid*Dot(S.Way,S.Way)/3,Slow=Kinetic>Most?std::sqrt(Most/Kinetic):1;
        for(int I=0;I<N;++I)Out[I].Way=Out[I].Way*Slow;
        return N;
    }
}

#pragma once

// How the liquids in the steam guns move: the Capstan's green medium and the Black Lacquer's brine.
// Plain C++ with no engine types, so Tools/armoury/fx/test_fluid.py compiles and checks it anywhere, and the
// Blender-free preview is driven by the same code the game runs.
//
// A full flow solver is not needed for a liquid this small. Dodge, "The New Dynamic Behavior of Liquids in Moving
// Containers" (SwRI, 2000) replaces the liquid by one damped pendulum for each way it can slosh. The pendulum's rate comes from
// the container's size (eq. 1.42 and 1.43, with Ibrahim's surface tension term, eq. 1.45), its damping from the
// liquid's thickness (eq. 2.6a). The numbers below give the character by themselves: the ooze rolls once or twice
// and settles, while brine in a 4 mm glass is held by surface tension and shivers.
//
// Tank frame, metres: X along the bore to the muzzle, Y to the gun's left, Z up when the gun is level.
#include <cmath>

namespace GunFluid
{
    constexpr double Pi=3.14159265358979323846,Gravity=9.81;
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
    inline V Unit(const V& A,const V& Else={0,0,1}){const double L=Size(A);return L>1e-9?A*(1/L):Else;}
    inline double Clamp(double A,double Lo,double Hi){return A<Lo?Lo:A>Hi?Hi:A;}
    inline double Ease(double T,double A,double B){T=Clamp((T-A)/(B-A),0,1);return T*T*(3-2*T);}
    // The gun's axes seen in the world: unit vectors.
    struct FAxes
    {
        V X{1,0,0},Y{0,1,0},Z{0,0,1};
        V In(const V& W)const{return {Dot(X,W),Dot(Y,W),Dot(Z,W)};}
        V Out(const V& T)const{return X*T.X+Y*T.Y+Z*T.Z;}
    };

    struct FLiquid{double Density,Thickness,Tension;}; // kg/m3, kinematic viscosity m2/s, N/m
    constexpr FLiquid Ooze{1150,1.1e-4,.045};          // thin syrup. A choice: the lore only says it is not water
    constexpr FLiquid Brine{1190,1.7e-6,.080};         // near saturated salt water
    // A box with the same free surface and volume as the real glass, as Dodge does for a lying cylinder.
    struct FTank{double Long,Wide,Deep;FLiquid Liquid;double Bubble;}; // Bubble: usual diameter, m
    constexpr FTank Tube{.0246,.0140,.0088,Ooze,.0011},Window{.0194,.0340,.0110,Ooze,.0013},Vial{.0041,.0041,.0080,Brine,.0004};

    struct FMode{double Pull,Skin,Damp;}; // rad2/s2 from weight and from surface tension, and the damping ratio
    inline double Damping(const FTank& T)
    {
        const double R=.5*(T.Long<T.Wide?T.Long:T.Wide),H=T.Deep/R,Re=T.Liquid.Thickness/std::sqrt(Gravity*R*R*R);
        return .79*std::sqrt(Re)*(1+.318/std::sinh(1.84*H)*(1+(1-H)/std::cosh(1.84*H)));
    }
    inline FMode Mode(const FTank& T,double Across)
    {
        const double K=Pi/Across,Th=std::tanh(K*T.Deep);
        return {Gravity*K*Th,T.Liquid.Tension/T.Liquid.Density*K*K*K*Th,Damping(T)};
    }
    inline double Rate(const FMode& M){return std::sqrt(M.Pull+M.Skin);}
    // Stokes: a small bubble climbs until its lift equals the drag of the liquid.
    inline double Climb(const FTank& T){const double D=T.Bubble;return Clamp(Gravity*D*D/(18*T.Liquid.Thickness),0,.12);}

    struct FState
    {
        FTank Tank;
        explicit FState(const FTank& T):Tank(T){}
        V Up{0,0,1},Spin;          // the liquid's surface in the world, and how fast it turns
        double Hump=0,HumpRate=0;  // the second, symmetric wave: ends up while the middle is down, m
        double Froth=0;            // 0 clear, 1 beaten to foam
        double Rise=0;             // how far the bubbles have climbed, m, wraps
        double Drift=0;            // how far the liquid has rolled along the bore, m
        double Film=0;             // height above rest that is still wet, m
        V Last,LastRate;bool Seen=false;
        void Reset(){*this=FState(Tank);}

        // One frame. At is the tank's middle in the world, m. Stir adds froth from an event, per second.
        void Step(const V& At,const FAxes& Gun,double Dt,double Stir=0)
        {
            if(Dt<=1e-6)return;
            const V Rate1=Seen?(At-Last)*(1/Dt):V{};
            const bool Jump=!Seen || Size(At-Last)>.4;
            V Push=Jump||!Moving?V{}:(Rate1-LastRate)*(1/Dt);
            const double Hard=Size(Push);if(Hard>600)Push=Push*(600/Hard);
            Last=At;LastRate=Jump?V{}:Rate1;Moving=Seen&&!Jump;Seen=true;
            const FMode A=Mode(Tank,Tank.Long),B=Mode(Tank,Tank.Wide),C=Mode(Tank,.5*Tank.Long);
            const double Wa=Rate(A),Wb=Rate(B),Wc=Rate(C);
            // What the liquid feels as weight.
            const V Feel=Push+V{0,0,Gravity};const double Load=Size(Feel)/Gravity;const V Want=Unit(Feel);
            for(double Left=Dt;Left>1e-9;)
            {
                const double H=Left<1/1920.?Left:1/1920.;Left-=H;
                // Turning about the gun's Y is the wave along the tank, turning about X the wave across it.
                const V Pull=Gun.In(Cross(Up,Want)),Skin=Gun.In(Cross(Up,V{0,0,1})),S=Gun.In(Spin);
                const V Turn{B.Pull*Load*Pull.X+B.Skin*Skin.X-2*B.Damp*Wb*S.X,
                             A.Pull*Load*Pull.Y+A.Skin*Skin.Y-2*A.Damp*Wa*S.Y,-20*S.Z};
                Spin=Spin+Gun.Out(Turn)*H;
                // Past this the wave would break. The rest of its energy goes into froth.
                const double Fast=Size(Spin),Most=1.1*(Wa<Wb?Wa:Wb);
                if(Fast>Most){Froth+=H*3*(Fast/Most-1);Spin=Spin*(Most/Fast);}
                Up=Unit(Up+Cross(Spin,Up)*H);
                HumpRate+=(-(C.Pull+C.Skin)*Hump-2*C.Damp*Wc*HumpRate+.12*Dot(Push,Gun.Z))*H;Hump+=HumpRate*H;
                Hump=Clamp(Hump,-.12*Tank.Long,.12*Tank.Long);
            }
            const V Slope=Gun.In(Up);
            const double Tilt=Slope.Z>.2?std::fabs(Slope.X/Slope.Z)*Tank.Long/Pi:.3*Tank.Long,Wave=Clamp(Tilt+std::fabs(Hump),0,.35*Tank.Long);
            const double Clear=Tank.Deep/Climb(Tank);
            Froth=Clamp((Froth+Dt*Stir)*std::exp(-Dt/(Clear<.12?.12:Clear)),0,1);
            Rise+=Climb(Tank)*Dt;if(Rise>.256)Rise-=.256;
            Drift+=.25*Gun.In(Spin).Y*Tank.Deep*Dt;
            // Thick liquid leaves a coat on the glass that runs down slowly. Thin brine drops off at once.
            const double Drain=std::exp(-Dt*(Tank.Liquid.Thickness>2e-5?1.6:14));
            Film=Wave>Film?Wave:Wave+(Film-Wave)*Drain;
        }
    private:
        bool Moving=false;
    };

    // What the shots do to each glass. Seconds since the shot, times from Tools/armoury/events.py.
    // Capstan tank: the steam pushes the medium down, it froths, and comes back up (medium_surges).
    inline double Surge(double Shot,double Until=.125){return Ease(Shot,0,.018)*(1-Ease(Shot,.035,Until));}
    // Black Lacquer: how much of ampoule n is left while its heat goes over (ampoule_spends).
    inline double Spend(double Shot,double Until=.145){const double T=Clamp(Shot/Until,0,1);return (1-T)*(1-T);}
    // Two reeds at 180 and 189 Hz are heard and seen as one note swelling nine times a second.
    constexpr double Beat=9,RingOut=.22;
    inline double Ring(double Shot){return Shot<0?0:std::exp(-Shot/RingOut)*(.5+.5*std::cos(2*Pi*Beat*Shot));}
}

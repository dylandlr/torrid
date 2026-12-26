#pragma once
#include <cmath>

/**
 * Whether the ice porter may have to stop in a moment, so that she slows for it (FThawCart::Wary). The schedule stops at once
 * when her next move would bring her or the cart too near someone (PorterBlocked, Porter.inl), and nobody with 150 kg at
 * their back can. So she looks at where each person will be, and asks the same question there a little earlier and wider.
 * It decides nothing about where she goes: a wrong guess only costs her a hand's width.
 *
 * Plain numbers, so that Tools/test_haul.py asks the same. Metres in the pitch's frame, seen from her place in the schedule;
 * she hauls along +X, the cart 1.25 m behind her.
 */
struct FHaulWatch
{
    static constexpr double Reach=.45,Body=.55,Pad=.35;          // how the hold looks: so far past her step, so near her, so near the cart
    static constexpr double Side=.44,Front=.265,Tail=2.025;      // the cart from her place: the handles before her, the tailboard behind
    static constexpr double Early=.6,Wider=.2;                   // s and m sooner than the hold
    static constexpr bool Near(double A,double B){return A-B<1.e-9 && B-A<1.e-9;}
    static constexpr bool Fits(double Padding,double Aside,double Before,double Behind){return Near(Padding,Pad) && Near(Aside,Side) && Near(Before,Front) && Near(Behind,Tail);}
    static double Cart(double X,double Y,double Longer=0.){return std::hypot(std::fmax(0.,std::fmax(-Tail-X,X-Front-Longer)),std::fmax(0.,std::fabs(Y)-Side));}
    // Would the hold stop her for someone at X, Y, with More to spare? As StepNears and PorterSweeps have it.
    // A vendor at a counter (Cart_ false) stops only her, not the cart.
    static bool Stops(double X,double Y,double More=0.,bool Cart_=true)
    {
        const double Swept=std::hypot(X-std::fmin(std::fmax(X,0.),Reach),Y),Gap=Cart(X,Y,Reach);
        return (Swept<Body+More && X>0.) || (Cart_ && Gap<Pad+More && Gap<Cart(X,Y)-1.e-9);
    }
    // Someone she keeps an eye on: where they are in the pitch's frame, and how fast they go there. Heads bob, so it is smoothed.
    struct FWho
    {
        double X=0.,Y=0.,Vx=0.,Vy=0.;bool Seen=false;
        void See(double Nx,double Ny,double Dt)
        {
            const double Dx=Nx-X,Dy=Ny-Y,A=1.-std::exp(-Dt/.08);
            if(!Seen || !(Dt>0.) || std::hypot(Dx,Dy)>.5)Vx=Vy=0.;else {Vx+=(Dx/Dt-Vx)*A;Vy+=(Dy/Dt-Vy)*A;}
            X=Nx;Y=Ny;Seen=true;
        }
    };
    // Someone at X, Y who goes at Vx, Vy, while she would go on at Go.
    static bool Soon(double X,double Y,double Vx,double Vy,double Go,bool Cart_=true)
    {
        for(int I=0;I<=6;++I){const double T=Early*I/6.;if(Stops(X+(Vx-Go)*T,Y+Vy*T,Wider,Cart_))return true;}
        return false;
    }
};

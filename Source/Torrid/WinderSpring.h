#pragma once

#include <math.h>

// The life of a Dryhand's mainspring: running, running down, stopped, wound by hand, waking.
// Plain arithmetic with no engine types, so Tools/dryhand_view.py draws the same motion in Blender
// and Tools/test_winders.py can check it without Unreal. Angles are degrees, times are seconds.
namespace WinderSpring
{
    enum EState { Running, Stopping, Off, Winding, Waking };

    constexpr double StopTime=3.6;         // from full pace to locked
    constexpr double StrokeTime=1.05;      // one turn of the wrist on the key
    constexpr int Strokes=5;
    constexpr double WindTime=Strokes*StrokeTime+.35;
    constexpr double WakeTime=3.1;
    constexpr double StrokeTurn=72.;       // so a full winding is one whole turn of the key
    constexpr double JawOpen=7.5;          // the block's fullest opening
    constexpr double LidShut=58.;          // the shutters, from the fixed lid down over the lens

    struct FLook
    {
        double Rate;                       // how fast its own time runs
        double Nod;                        // head forward
        double Tilt;                       // head to the side
        double Slump;                      // trunk forward
        double Jaw;                        // 0 shut, 1 open: only what the spring does, speech is added
        double Lid;                        // 0 open, 1 shut
        double Glow;                       // 1 is the steady lamp
        double Key;                        // turned back up by the hand on it
        double Hum;                        // shiver of the frame while the train catches
    };

    inline double Clamp(double V){return V<0.?0.:V>1.?1.:V;}
    inline double Ease(double A,double B,double T){T=Clamp((T-A)/(B-A));return T*T*(3.-2.*T);}
    // A pawl falls into a wheel: a quick move, a small rebound, then dead still.
    inline double Click(double At,double T)
    {
        T-=At;
        if(T<=0.)return 0.;
        return 1.-exp(-26.*T)*cos(38.*T);
    }
    // Motion that comes in notches, never as a smooth fade.
    inline double Notches(double From,double To,int N,double T)
    {
        double Sum=0.;
        for(int I=0;I<N;++I)Sum+=Click(From+(To-From)*(I+.5)/N,T)/N;
        return Sum;
    }

    // When the escapement ticks while it runs down. The gaps stretch; the last tooth hangs before it falls.
    constexpr int StopTicks=13;
    inline double StopTick(int I)
    {
        const double U=double(I)/(StopTicks-1);
        return .06+2.94*(.42*U+.58*U*U*U);
    }
    inline double WakeTick(int I){return .42+1.9*(1.-pow(1.-I/15.,2.));}

    inline FLook At(int State,double T)
    {
        FLook L={1.,0.,0.,0.,0.,0.,1.,0.,0.};
        const FLook Dead={0.,21.,5.5,4.2,.16,1.,0.,0.,0.};
        if(State==Stopping)
        {
            L.Rate=1.-Ease(.1,2.7,T);
            // The head gives way a tooth at a time, then the last tooth lets it go.
            const double Drop=.52*Notches(.7,2.75,5,T)+.48*Click(3.05,T);
            L.Nod=Dead.Nod*Drop;L.Tilt=Dead.Tilt*Drop;
            L.Slump=Dead.Slump*(.4*Ease(.8,2.9,T)+.6*Click(3.08,T));
            L.Lid=.42*Notches(1.1,2.5,3,T)+.58*Click(3.12,T);
            L.Jaw=Dead.Jaw*Click(3.16,T);
            // The lamp is fed by the train. It sinks with it, gutters twice and goes out.
            const double Gutter=.34*(exp(-60.*pow(T-2.52,2.))+.7*exp(-90.*pow(T-2.98,2.)));
            L.Glow=(1.-Ease(.35,2.45,T))*(1.-.1*Ease(0.,.5,T)*(1.-sin(31.*T)*Ease(.4,1.2,T)))+Gutter*(T<3.3?1.:0.);
            return L;
        }
        if(State==Off)return Dead;
        if(State==Winding)
        {
            L=Dead;
            for(int I=0;I<Strokes;++I)
            {
                const double S=T-I*StrokeTime;
                if(S<=0.)break;
                // Six teeth a stroke, then the wrist lets go and the pawl takes the strain.
                L.Key+=StrokeTurn*(1.035*Notches(.05,.66,6,S)-.035*Ease(.72,.84,S));
                const double Shove=Ease(.04,.2,S)*(1.-Ease(.62,.95,S));
                L.Slump+=1.5*Shove;L.Tilt-=1.1*Shove;L.Nod+=.8*Shove;
            }
            // The last two turns put enough on the spring to warm the wire.
            L.Glow=.035*Ease(3.*StrokeTime,WindTime,T);
            return L;
        }
        if(State==Waking)
        {
            L.Rate=Ease(1.35,2.8,T);
            // The shutters crack first, so the lamp is seen to strike and fail behind them. It catches as the head
            // comes up, a little too bright at first.
            const double Strike=.55*exp(-pow((T-.42)/.055,2.))+.8*exp(-pow((T-.68)/.07,2.));
            const double Lit=Ease(1.05,1.6,T);
            L.Glow=.035*(1.-Lit)+Strike+Lit*(1.+.55*exp(-2.7*(T>1.5?T-1.5:0.)))*(1.+.12*sin(47.*T)*exp(-2.6*(T>.9?T-.9:0.)));
            const double Open=.6*Click(.3,T)+.12*Click(.78,T)+.28*Click(1.22,T);
            const double Bat=exp(-pow((T-2.34)/.05,2.))+exp(-pow((T-2.56)/.045,2.));
            L.Lid=Clamp(1.-Open+.95*Bat);
            const double Rise=.35*Click(1.12,T)+.3*Click(1.42,T)+.35*Click(1.74,T);
            L.Nod=Dead.Nod*(1.-Rise);L.Tilt=Dead.Tilt*(1.-Rise);
            L.Slump=Dead.Slump*(1.-Ease(1.,1.9,T));
            // Works its jaw once before it trusts it.
            L.Jaw=Dead.Jaw*(1.-Click(.3,T))+.62*Ease(1.92,2.02,T)*(1.-Ease(2.1,2.22,T));
            L.Hum=.32*sin(118.*T)*Ease(.3,.5,T)*(1.-Ease(1.1,1.9,T));
            return L;
        }
        return L;
    }
}

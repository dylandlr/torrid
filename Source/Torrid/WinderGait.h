#pragma once

#include <math.h>

// How a Dryhand walks: one shaft, cams and an escapement. Nothing here leads, follows through or counter-swings,
// because those are what make a walk look alive (Docs/HumanMotion/Book.md). It is a pure function of the phase, so a
// Dryhand that runs down slows through the same poses, and every step is the same as the last.
// Plain arithmetic with no engine types: Tools/human_motion/dryhand.py films and scores this same file.
// Phase 0 is the right foot's strike and .5 the left's. X ahead, Y right, Z up; centimetres and degrees.
namespace WinderGait
{
    constexpr double Short=.84;            // of a person's stride: a stiff leg can't reach far, and a longer step made it creep
    constexpr double Lift0=.54;            // the sole leaves the ground, before a flat foot can pull the hips down
    constexpr double Low=3.5;              // the hips ride this far below a person's, so the knees never lock
    constexpr double Up=.24,Down=.78;      // parts of the swing: straight up, across, straight down
    constexpr double Knee=11.5;            // how high the sole is carried, level all the way
    constexpr int Teeth=2;                 // of the travel wheel, for each step
    constexpr double Lurch=.17;            // share of the travel that comes in teeth
    constexpr double ArmSwing=15.,ElbowLock=24.;

    // The cast against the packet it is drawn from: the whole body, the head about its neck pin, the shoe's length and width.
    constexpr double Body=.95,Skull=.8,Shoe=.92;

    inline double Clamp(double V){return V<0.?0.:V>1.?1.:V;}
    inline double Part(double V){return V-floor(V);}
    // A tooth falls: quick, one small rebound, then dead still. X is in strides.
    inline double Click(double X){return X<=0.?0.:1.-exp(-30.*X)*cos(46.*X);}
    // The same fall repeated N times a stride, joined end to end: how far the wheel stands past or behind an even turn.
    inline double Wheel(double A,int N)
    {
        const double X=Part(A*N)/N,Last=Click(1./N);
        return (Click(X)+(1.-Last)*X*N)/N-X;
    }
    // The weight goes over on a crank, not a trip: thrown at the strike it read as a jerk to the side. It crosses the
    // middle as a foot lands and dwells over the leg that carries, and it never rebounds.
    inline double Rocker(double A)
    {
        const double P=2.*3.14159265358979323846*Part(A);
        return 1.125*(sin(P)+sin(3.*P)/9.);// 1 while the right leg carries, -1 while the left does
    }
    // A cam cut with straight flanks: even speed there, even speed back, and a corner at each end.
    inline double Cam(double A){const double X=Part(A);return X<.5?1.-4.*X:4.*X-3.;}

    struct FTrunk{double X,Y,Z,Pitch,Yaw,Roll;};
    inline FTrunk Trunk(double A,double Stride)
    {
        const double R=Rocker(A);
        // Hips and shoulders are one casting: they turn together, with the leg that swings.
        return {Lurch*Stride*(Wheel(A,2*Teeth)-.018),1.9*R,-Low-1.2*Click(.5*Part(2.*A))*(1.-Part(2.*A)),-1.2,4.6*R,1.5*R};
    }
    struct FSole{double Across,Lift;};     // 0 at the last print, 1 at the next
    inline FSole Sole(double U)
    {
        U=Clamp(U);
        const double Rise=Clamp(U/Up),Fall=Clamp((U-Down)/(1.-Down));
        return {Clamp((U-Up)/(Down-Up)),Knee*(Rise-Fall)};
    }
    // Shoulder angle ahead of plumb. Each arm is geared to the opposite leg through three notches a swing.
    inline double Arm(double A,int Side)
    {
        const double X=A+(Side>0?.5:0.);
        return ArmSwing*Cam(X)*.55+ArmSwing*.45*Cam(floor(X*6.+.5)/6.+(Click(Part(X*6.+.5)/6.)-.5)/6.);
    }
}

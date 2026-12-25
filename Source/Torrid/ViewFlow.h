#pragma once

// The two first-person motions that are choreographed instead of sampled from a clip, the run and the seed, and the glide that
// carries a hand from one motion into the next without losing its speed. Included by ViewHands.h; plain C++ like it.
//
// A place is a wrist in the eye's space (X ahead, Y right, Z up, cm) and a turn from the open hand lying ahead, palm up.
// The study behind the numbers is in Docs/ViewMotion.md.
#include <cmath>

namespace ViewHands
{
    struct FTurn // a unit quaternion, with the same algebra as FQuat
    {
        double W=1,X=0,Y=0,Z=0;
        FTurn operator*(const FTurn& B)const
        {
            return {W*B.W-X*B.X-Y*B.Y-Z*B.Z,W*B.X+X*B.W+Y*B.Z-Z*B.Y,W*B.Y-X*B.Z+Y*B.W+Z*B.X,W*B.Z+X*B.Y-Y*B.X+Z*B.W};
        }
        FTurn Back()const{return {W,-X,-Y,-Z};}
        void Rotate(const double* V,double* Out)const
        {
            const double T[3]={2*(Y*V[2]-Z*V[1]),2*(Z*V[0]-X*V[2]),2*(X*V[1]-Y*V[0])};
            Out[0]=V[0]+W*T[0]+Y*T[2]-Z*T[1];Out[1]=V[1]+W*T[1]+Z*T[0]-X*T[2];Out[2]=V[2]+W*T[2]+X*T[1]-Y*T[0];
        }
        // As an axis times degrees, the short way round, and back.
        void Vector(double* Out)const
        {
            const double S=std::sqrt(X*X+Y*Y+Z*Z),F=W<0?-1:1,K=S<1e-12?0:F*2*std::atan2(S,F*W)/S*180/Pi;
            Out[0]=X*K;Out[1]=Y*K;Out[2]=Z*K;
        }
        static FTurn From(const double* V)
        {
            const double A=std::sqrt(V[0]*V[0]+V[1]*V[1]+V[2]*V[2]),H=A*Pi/360,K=A<1e-9?0:std::sin(H)/A;
            return {std::cos(H),V[0]*K,V[1]*K,V[2]*K};
        }
        // Pitch up, yaw right, roll clockwise, as FRotator has them.
        static FTurn Tilt(double Pitch,double Yaw,double Roll)
        {
            const double P[3]={0,-Pitch,0},Q[3]={0,0,Yaw},R[3]={-Roll,0,0};
            return From(Q)*From(P)*From(R);
        }
    };
    struct FPlace{double P[3]={};FTurn Q;};

    // Minimum jerk, the curve a hand's own movement follows (Flash and Hogan 1985): bell-shaped speed, still at both ends.
    // Late below 1 moves the peak speed forward: a reach at a small target spends longer slowing down than speeding up (Milner and Ijaz 1990).
    inline double Smooth(double T,double A,double B,double Late=1)
    {
        double S=Clamp((T-A)/(B-A),0,1);S=1-std::pow(1-S,1/Late);
        return S*S*S*(10-15*S+6*S*S);
    }
    // Up from A to B and down again by C.
    inline double Swell(double T,double A,double B,double C){return Smooth(T,A,B)*(1-Smooth(T,B,C));}

    // Metres for each footstep. In a walk people keep the length of a step in proportion to how often they take one, .0065 m for each
    // step a minute (Int J Rehabil Res 34:265, 2011; Sekiya and others 1996; Murakami and Otaka 2017).
    // Oakum's is .0072, so that at 1.5 m/s he takes the .805 m, 112 a minute, of his walking clip (stride 161 cm): eye and ear then step as often as his feet.
    // From 3.5 m/s it is a run, which lengthens the step instead of hurrying it:
    // people take 2 x (75.01 + 3.006 v) steps a minute at v m/s (van Oeveren and others 2019, 256 runners, up to 4.7 m/s; beyond that extended).
    inline double StepLength(double Speed)
    {
        const double Walk=std::sqrt(.0072*60*Speed),Run=60*Speed/(150.02+6.012*Speed);
        return std::fmax(.45,std::fmax(Walk,Run));
    }

    // Carries a hand over from one motion to the next. What it is off by at the change, and how much faster it goes than the new motion
    // does there, die away over Length seconds on the same quintic as Smooth. So nothing is averaged between two motions, and a swing
    // that is stopped runs out. After Bollo, "High Performance Animation in Gears of War 4", SIGGRAPH 2017, with the new motion's
    // own speed taken off, because a run is not still when it takes over.
    struct FGlide
    {
        double Off[6]={},Speed[6]={},Age=1,Length=0;
        FPlace Was,Next;double Rate[6]={};bool Awake=false,Fresh=false; // Fresh: the change was one frame ago, and only now does the new motion's speed show
        static void Apart(const FPlace& A,const FPlace& B,double* Out)
        {
            for(int K=0;K<3;++K)Out[K]=A.P[K]-B.P[K];
            (A.Q*B.Q.Back()).Vector(Out+3);
        }
        static FPlace Moved(FPlace A,const double* By)
        {
            for(int K=0;K<3;++K)A.P[K]+=By[K];
            A.Q=FTurn::From(By+3)*A.Q;
            return A;
        }
        FPlace Step(const FPlace& Goal,double Dt,bool Change,double Takes,bool Snap)
        {
            if(Snap||!Awake){Awake=true;Fresh=false;Age=Length=0;Was=Goal;for(double& R:Rate)R=0;return Goal;}
            if(Dt<1e-6){Fresh=Fresh||Change;if(Change){Age=0;Length=Takes;Next=Goal;}return Was;}
            FPlace Out=Goal;double By[6];
            if(Change)
            {
                // Straight on for one frame.
                for(int K=0;K<6;++K)By[K]=Rate[K]*Dt;
                Out=Moved(Was,By);Next=Goal;Age=0;Length=Takes;Fresh=true;
            }
            else
            {
                if(Fresh)
                {
                    Fresh=false;double Own[6];Apart(Goal,Next,Own);Apart(Was,Next,Off);
                    for(int K=0;K<6;++K)Speed[K]=Rate[K]-Own[K]/Dt;
                    // A door or a dropped frame must not throw the hand.
                    for(int Part=0;Part<2;++Part)
                    {
                        double* V=Speed+3*Part;const double Fast=std::sqrt(V[0]*V[0]+V[1]*V[1]+V[2]*V[2]),Most=Part?900:220;
                        if(Fast>Most)for(int K=0;K<3;++K)V[K]*=Most/Fast;
                    }
                }
                if((Age+=Dt)<Length)
                {
                    const double S=Age/Length,S3=S*S*S,Stay=1-S3*(10-15*S+6*S*S),Run=(S-S3*(6-8*S+3*S*S))*Length;
                    for(int K=0;K<6;++K)By[K]=Off[K]*Stay+Speed[K]*Run;
                    Out=Moved(Goal,By);
                }
            }
            Apart(Out,Was,By);for(int K=0;K<6;++K)Rate[K]=By[K]/Dt;
            Was=Out;
            return Out;
        }
    };

    // One arm of a run. Steps counts footfalls; the right hand is furthest ahead as the left foot lands, on the even ones.
    // The shape is that of a captured runner (CMU 127_06, 4.2 m/s, 185 steps a minute) and holds for five others: the arm is a pendulum
    // that hangs from the shoulder. The hand goes back and forth over one low arc, with its lowest point in the middle, the elbow
    // closes as it comes up in front. Thumb up, fist drawn in towards the middle.
    // A real runner sees next to nothing of this, so the arc is lifted and shortened until the front half of it is in the picture.
    // The forearm stands up more than a runner's and swings less: with the shoulders where they are, the wrist would have to break otherwise.
    // Share is how far the run has got going, Rush how fast it is, 0 to 1 each.
    inline FPlace Running(double Steps,bool Right,bool Blade,double Share,double Rush)
    {
        const double M=Right?1:-1,U=Pi*(Steps+(Right?0:1)),Round=Steps*.5;
        // It lingers at the ends and hurries through the middle. No two strides carry equally far.
        const double Own=Drift(Round*.9,Right?401:402),Far=Share*Mix(.7,1,Rush)*(1+.13*Own)*(Blade?.8:Right?.95:1);
        const double W=U-.15*std::sin(2*U)-(Blade?.12:0);
        const double Fall=Steps-std::floor(Steps); // since the last foot landed
        const double Jolt=Share*Mix(.5,1,Rush)*(Blade?1.35:1)*Smooth(Fall,0,.2)*(1-Smooth(Fall,.2,.85));
        const double Front=std::cos(W),Arc=std::cos(2*W);
        FPlace A;
        A.P[0]=22.5+Far*8*Front;
        A.P[1]=M*(17-Far*3.5*std::cos(W-.35)+.6*Drift(Round*.7,Right?411:412));
        A.P[2]=(Blade?-12.2:-12.5)+Far*(4.2*std::cos(W+.1)+1.8*Arc)-1.15*Jolt+.5*Drift(Round*.8,Right?421:422);
        // The hand trails the forearm: it tips back while it is pulled up and falls over at the top.
        const double Pitch=48+Far*(4*std::cos(W-.2)+5*std::cos(2*W-.5))-3*Jolt;
        const double Yaw=-M*(24+Far*4*std::cos(W-.45));
        // From palm up: 90 is thumb up. The fist turns a little further over, most at the back.
        const double Roll=M*((Blade?180.:90.)-Far*10*std::cos(W-.7));
        const double About[3]={Roll,0,0};
        A.Q=FTurn::Tilt(Pitch,Yaw,0)*FTurn::From(About);
        return A;
    }
    // The run's fingers are not a stone: they ease as the arm swings down and squeeze as the foot lands. Degrees, 0 or less.
    inline double Gripping(double Steps,bool Right,int Digit)
    {
        const double U=Pi*(Steps+(Right?0:1));
        return -.5*Digit*(1+std::sin(U-.25*Digit)); // not the thumb: a degree lifts it off the index, and the fist looks open
    }

    // The seed, 1.6 s: the left hand brings it up closed and opens on it, the right forefinger comes over, waits, presses and lets go,
    // and the left hand closes on it again. The fingers start from the clip's own pose at SeedKey, in which the tip touches the seed.
    struct FSeed
    {
        static constexpr double Key=.85,Touch=.88,Free=1.08,Shown=.14,Gone=1.6,Up=.35;
        // The right hand at the touch, and its fingertip from its wrist.
        static constexpr FTurn Pointing{.05589893,-.85128367,.51309016,-.09449819};
        static constexpr double Tip[3]={4.84,-17.4,.17};
        // How hard the finger presses, 0 to 1.
        static double Press(double T){return Smooth(T,Touch-.05,Touch+.06)*(1-Smooth(T,Free-.03,Free+.11));}
        static FPlace Left(double T)
        {
            static constexpr double At[3]={34.28,-7.01,-8.88},Palm[3]={-.48,.01,.88};
            static constexpr FTurn Q{.96289991,-.03320000,-.24749998,.10229999};
            const double Dip=Swell(T,-.04,.1,.32),Over=Swell(T,.3,.47,.8),Meet=Smooth(T,.38,.8)*(1-Smooth(T,1.12,1.5)),Down=Press(T),Lift=Swell(T,Free,Free+.15,Free+.48),Leave=Smooth(T,1.34,1.8);
            const double Along=-1.1*Down+.4*Lift;
            FPlace A;
            for(int K=0;K<3;++K)A.P[K]=At[K]+Palm[K]*Along;
            // It sinks for a moment before it rises, comes up a little too far, and leans to meet the finger.
            A.P[0]+=-.8*Dip-6*Leave;A.P[1]+=-1.*Dip+1.1*Meet-9*Leave;A.P[2]+=-2.4*Dip+.9*Over+.3*Meet-17*Leave;
            A.Q=FTurn::Tilt(-6*Dip+4*Over+2*Meet-1.6*Down+1.2*Lift-14*Leave,-4*Dip+3*Meet-8*Leave,-5*Dip+3*Over+4*Meet-55*Leave)*Q;
            return A;
        }
        static FPlace Right(double T)
        {
            static constexpr double At[3]={32.73,9.75,-3.71},Hand[3]={34.28,-7.01,-8.88},Palm[3]={-.48,.01,.88};
            static constexpr FTurn Open{.96289991,-.03320000,-.24749998,.10229999};
            // The touch belongs to the left palm, so wherever that has gone the finger still meets the seed.
            constexpr double Far=Up;const FPlace L=Left(T);const FTurn Moved=L.Q*Open.Back();
            double Arm[3],Rel[3],Lift[3];
            for(int K=0;K<3;++K)Arm[K]=At[K]-Hand[K];
            Moved.Rotate(Arm,Rel);Moved.Rotate(Palm,Lift);
            // Near the touch it goes with the palm; before and after it is its own hand.
            const double Bound=Smooth(T,.5,Touch-.05)*(1-Smooth(T,Free,Free+.3));
            const double Side=1-Smooth(T,.3,.95),Rise=1-Smooth(T,.2,.8),Reach=1-Smooth(T,.2,.9),Turn=1-Smooth(T,.24,.9,.85);
            const double Hover=Smooth(T,.24,.56)*(1-Smooth(T,Touch-.13,Touch+.01));
            const double Over=Swell(T,.2,.6,.95); // it comes in above the palm: from below, it crossed the seed, rose and came down again
            const double Off=Swell(T,Free-.02,Free+.2,Free+.6),Out=Smooth(T,Free,Free+.5),Drop=Smooth(T,Free+.16,Free+.85),Loose=Swell(T,Free,Free+.24,Free+.7);
            FPlace A;
            const double Way[3]={-7*Far*Reach-5*Out,18*Far*Side+8*Out,-5*Far*Rise-9*Drop};
            for(int K=0;K<3;++K)A.P[K]=At[K]+Bound*(L.P[K]+Rel[K]-At[K])+Way[K]+Lift[K]*(.2*Hover+1.7*Over+1.4*Off);
            const double Twist=5*Swell(T,Touch,Touch+.11,Free+.12);

            double V[3];Moved.Vector(V);for(double& W:V)W*=Bound;
            const FTurn Lean=FTurn::Tilt(-26*Far*Turn+5*Hover+13*Loose-10*Drop,24*Far*Turn+3*Hover+8*Loose+14*Out,34*Far*Turn-6*Hover+12*Loose+20*Drop+Twist);
            A.Q=Lean*FTurn::From(V)*Pointing;
            // It turns about the fingertip, so that no turn moves the finger off the seed.
            double Swung[3];Lean.Rotate(Tip,Swung);
            for(int K=0;K<3;++K)A.P[K]+=Tip[K]-Swung[K];
            return A;
        }
        // Degrees on top of the clip's pose. The palm opens from the little finger to the index and closes the same way.
        static double Finger(bool RightHand,int Digit,double T)
        {
            const double Late=.05*(4-Digit),Down=Press(T);
            if(!RightHand)
            {
                if(Digit==0)return 16*(1-Smooth(T,.2,.56))+4*Down+30*Smooth(T,1.23,1.57);
                const double Give=11*Smooth(T,Touch-.03+.02*Digit,Touch+.1+.02*Digit)*(1-Smooth(T,Free+.02*Digit,Free+.3+.02*Digit));
                return 58*(1-Smooth(T,.1+Late,.5+Late))-5*Swell(T,.4+Late,.6+Late,.95+Late)+Give+92*Smooth(T,1.19+.7*Late,1.45+.7*Late);
            }
            if(Digit==0)return 12*(1-Smooth(T,.3,.75))-8*Swell(T,Free,Free+.25,Free+.7);
            if(Digit==1)return 46*(1-Smooth(T,.26,.66,.85))-3*Swell(T,.7,.86,Touch+.03)+3*Down-6*Swell(T,Free,Free+.18,Free+.5)+30*Smooth(T,Free+.2,Free+.75);
            return (30-3*Digit)*(1-Smooth(T,.26+Late,.7+Late))+(6+Digit)*Down-(20-2*Digit)*Swell(T,Free+.02*Digit,Free+.26+.02*Digit,Free+.7)+16*Smooth(T,Free+.3,Free+.8);
        }
    };
}

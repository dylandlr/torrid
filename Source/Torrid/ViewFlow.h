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

    // Taking the seed, 2.3 s. The left hand comes up with it, loosely closed, and opens finger by finger. The right hand arrives wrist
    // first, opens thumb and index on the way, takes the seed by its rim, waits until it is held, lifts it out of the palm and turns it to
    // the eye. The left hand is already on its way down by then, and the right one leaves with the seed.
    // The poses are whole, like Fist: nothing of the clip is left in them. Fitted on the skin by Tools/fit_pinch.py.
    struct FSeed
    {
        static constexpr double Key=.85,Shown=.14,Touch=.9,Free=1.01,End=2.3; // Key: where the clip is read for the seed's size. Free: it leaves the palm
        enum EPose{Shut,Cup,Loose,Open,Pinch};
        static FJointPose Whole(EPose Which,int Digit,int Joint)
        {
            static constexpr double Pose[5][5][3][3]=
            {
                {{{20,8,-28},{4,9,-2},{9,20,-5}},{{58,5,-6},{66,0,0},{34,0,0}},{{64,2,-2},{74,0,0},{38,0,0}},{{68,-2,0},{78,0,0},{40,0,0}},{{68,-8,3},{76,0,0},{40,0,0}}},
                {{{14,2,-18},{5,11,-3},{8,18,-5}},{{22,9,-2},{30,0,0},{15,0,0}},{{27,3,0},{36,0,0},{19,0,0}},{{32,-4,0},{40,0,0},{21,0,0}},{{36,-12,0},{40,0,0},{22,0,0}}},
                {{{18,6,-14},{2,4,-1},{4,9,-2}},{{34,2,-5},{36,0,0},{18,0,0}},{{42,0,-2},{46,0,0},{23,0,0}},{{48,0,-3},{54,0,0},{26,0,0}},{{50,0,0},{58,0,0},{29,0,0}}},
                {{{20,14,-6},{0,0,0},{0,0,0}},{{40,0,-6},{31,0,0},{12,0,0}},{{44,0,-2},{45,0,0},{22,0,0}},{{50,0,-4},{54,0,0},{26,0,0}},{{53,0,0},{61,0,0},{30,0,0}}},
                {{{29,10,-21},{-1,1,0},{-4,-1,0}},{{59,0,-9},{43,0,0},{19,0,0}},{{56,0,-2},{61,0,0},{31,0,0}},{{57,0,-4},{62,0,2},{29,0,0}},{{58,0,0},{68,0,0},{34,0,0}}},
            };
            const double* P=Pose[Which][Digit][Joint];
            return {P[0],P[1],P[2]};
        }
        static FJointPose Between(const FJointPose& A,const FJointPose& B,double K){return {Mix(A.Flex,B.Flex,K),Mix(A.Turn,B.Turn,K),Mix(A.Lean,B.Lean,K)};}
        // One joint at T, in degrees from the open bind hand.
        static FJointPose Joint(bool RightHand,int Digit,int J,double T)
        {
            // From the little finger to the index, each a little after the one before, and the tip after its knuckle.
            const double Late=Digit?.045*(4-Digit):.06,Tip=.025*J;
            if(!RightHand)
            {
                FJointPose A=Between(Whole(Shut,Digit,J),Whole(Cup,Digit,J),Smooth(T,.16+Late+Tip,.6+Late+Tip));
                // It opens further to let the other hand in.
                if(Digit)A.Flex*=1-.6*Smooth(T,.4+.5*Late,.7+.5*Late)*(1-Smooth(T,Free+.1,Free+.5));
                // The palm gives as it is touched, loosens once it is empty, and the fingers fall half closed on the way down.
                A.Flex-=(J==2?1:2)*Swell(T,Touch-.06+Tip,Touch+.08+Tip,Free+.3)-(Digit?5:3)*Swell(T,Free,Free+.16+Late,Free+.5+Late);
                return Between(A,Whole(Shut,Digit,J),.6*Smooth(T,Free+.2+Late+Tip,Free+.75+Late+Tip));
            }
            // It opens until two thirds of the way and closes on the seed. The thumb is there first and the index does most of the closing.
            // The other fingers follow it, and draw in further once the seed is held.
            const bool Grips=Digit<2;const double After=Grips?0:.03*(Digit-1);
            FJointPose A=Between(Whole(Loose,Digit,J),Whole(Open,Digit,J),Smooth(T,.26+Tip,.66+Tip));
            A=Between(A,Whole(Pinch,Digit,J),Smooth(T,(Digit?.64:.6)+After,Touch+.04+After+Tip*.5));
            if(!Grips)
            {
                static constexpr double In[5]={0,0,4,11,16};
                A.Flex+=In[Digit]*Smooth(T,Free+After,Free+.45+After)-.7*In[Digit]*Swell(T,1.45+After,1.65+After,1.95+After);
            }
            // While it is looked at, thumb and index rub it once between them.
            else A.Flex+=(Digit?-1:1)*(J==1?5:2)*(Swell(T,1.4,1.54,1.7)-.6*Swell(T,1.52,1.66,1.84));
            return A;
        }
        // The seed's middle in the open left and right hand, from the wrist, and the way its flat side faces.
        static constexpr double InLeft[3]={7.975,-.504,2.314},FlatLeft[3]={-.165,-.025,.986},InRight[3]={7.735,2.857,6.268},FlatRight[3]={.292,-.030,-.956};
        // How far the seed is on its way from the palm to the fingers, 0 to 1.
        static double Taken(double T){return Smooth(T,Touch-.02,Free+.04);}
        // How hard it is held down, 0 to 1.
        static double Press(double T){return Smooth(T,Touch-.05,Touch+.05)*(1-Smooth(T,Free-.02,Free+.1));}
        static FPlace Left(double T)
        {
            static constexpr double Palm[3]={-.44,.02,.9};
            const double Dip=Swell(T,-.04,.1,.3),Far=1-Smooth(T,.02,.5,.9),Over=Swell(T,.28,.46,.78),Meet=Smooth(T,.4,.86),Leave=Smooth(T,Free+.12,Free+.8),Give=-.55*Press(T)+.45*Swell(T,Free,Free+.13,Free+.45);
            FPlace A;
            A.P[0]=31-3*Far-.6*Dip-7*Leave;A.P[1]=-6.5-2*Far+.9*Meet-7*Leave;A.P[2]=-11-3*Far-1.5*Dip+.7*Over+.4*Meet-17*Leave;
            for(int K=0;K<3;++K)A.P[K]+=Palm[K]*Give;
            // It comes up half on its side, rolls open as the fingers let go, and leans to meet the other hand.
            A.Q=FTurn::Tilt(26-4*Far+3*Over+2*Meet-1.5*Press(T)-20*Leave,14+4*Far-10*Leave,12-14*Far+4*Over+22*Meet-50*Leave);
            return A;
        }
        static FPlace Right(double T)
        {
            static constexpr FTurn Rel{.03532,-.85895,.49514,-.12569}; // the right hand from the left as it takes the seed
            const FPlace L=Left(T<Free?T:Free),Now=Left(T);
            double At[3];Now.Q.Rotate(InLeft,At);for(int K=0;K<3;++K)At[K]+=Now.P[K];
            double Was[3];L.Q.Rotate(InLeft,Was);for(int K=0;K<3;++K)Was[K]+=L.P[K];
            const double Go=Smooth(T,.22,Touch,.8),Far=1-Go,High=1-Smooth(T,.6,Touch+.05,1.05),Out=Smooth(T,.3,.7);
            const double Up=Smooth(T,Free-.03,Free+.5,.85),Leave=Smooth(T,1.68,2.28,1.15),Ready=Swell(T,1.5,1.68,1.95);
            // Where the seed is in the fingers: in the palm, then near the eye, then gone below the picture.
            static constexpr double Look[3]={28.5,-1.5,-3.6},Gone[3]={21,11,-24};
            double Seed[3];
            double Lift[3];L.Q.Rotate(FlatLeft,Lift);const double Rise=(4.4*High+.9*Swell(T,.66,.79,.92))*Out+.25; // it comes down on the seed from over the palm
            const double Way[3]={-8*Far+Rise*Lift[0],15*Far+Rise*Lift[1],-13*Far+Rise*Lift[2]};
            for(int K=0;K<3;++K)Seed[K]=Mix(Mix(Was[K],Look[K],Up),Gone[K],Leave)+Way[K];
            Seed[2]+=1.1*Swell(T,Free,Free+.36,Free+.75)+.5*Ready;Seed[0]-=1.*Swell(T,Free+.05,Free+.3,Free+.7);
            // The wrist leads: it arrives half turned and turns over on the way. Lifted, the forearm turns the seed's flat side to the eye.
            const double Round=Smooth(T,Free,Free+.56,.9),Again=Swell(T,Free+.36,Free+.6,1.72);
            const FTurn Held=L.Q*Rel;double Ahead[3];const double Open[3]={1,0,0};Held.Rotate(Open,Ahead);
            const double Sup=-(118*Round+9*Again-70*Leave)+38*(1-Smooth(T,.3,Touch-.04))*-1;
            const double About[3]={Ahead[0]*Sup,Ahead[1]*Sup,Ahead[2]*Sup};
            const FTurn Lean=FTurn::Tilt(-14*Far+4*High*Out-3*Press(T)+8*Round-30*Leave,26*Far+4*High+6*Round+24*Leave,0);
            FPlace A;A.Q=Lean*FTurn::From(About)*Held;
            double Arm[3];A.Q.Rotate(InRight,Arm);
            for(int K=0;K<3;++K)A.P[K]=Seed[K]-Arm[K];
            return A;
        }
    };
}

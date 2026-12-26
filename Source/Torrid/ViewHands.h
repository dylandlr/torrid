#pragma once

// How the player's own eye and bare hands move in first person: stride, look lag, lean, stops,
// where each hand sits in the picture, and which arm an action owns.
// Plain C++ with no engine types, so Tools/test_view_hands.py can compile it anywhere and
// the Blender previews are driven by this same code.
//
// View space in centimetres and degrees, Unreal's way round: X ahead, Y right, Z up,
// pitch up, yaw right, roll clockwise. The reasons for the numbers are in Docs/ViewHands.md.
#include <cmath>

namespace ViewHands
{
    constexpr double Pi=3.14159265358979323846;
    constexpr double Stride=.805;  // m for each footstep at 1.5 m/s, until the first real one. StepLength in ViewFlow.h has every speed's
    constexpr double HandFov=70.;  // degrees across. The hands keep it whatever the player sets for the city
    constexpr double HandScale=.35; // drawn smaller and nearer, so that the hands stay out of walls. NearClipPlane in DefaultEngine.ini is 10 cm times this
    inline double Clamp(double A,double Lo,double Hi){return A<Lo?Lo:A>Hi?Hi:A;}
    inline double Ease(double T,double A,double B){T=Clamp((T-A)/(B-A),0,1);return T*T*(3-2*T);}
    inline double Mix(double A,double B,double K){return A+(B-A)*K;}
    // The menu's seven steps, 63 to 87 degrees. The default, step 2, is 75.
    inline int WorldFov(int Step){return 67+4*int(Clamp(Step,0,6));}

    // Damped spring solved exactly for a goal that holds still during the step, so 30 and 240 frames a second agree.
    struct FSpring
    {
        double X=0,Rate=0;
        double Step(double Goal,double W,double Z,double Dt)
        {
            const double E=X-Goal,D=W*std::sqrt(1-Z*Z),F=std::exp(-Z*W*Dt),C=std::cos(D*Dt),S=std::sin(D*Dt);
            X=Goal+F*(E*C+(Rate+Z*W*E)/D*S);
            Rate=F*(Rate*C-(Z*Rate+W*E)*W/D*S);
            return X;
        }
    };

    struct FWalk
    {
        double Dt=0;
        double Pitch=0,Yaw=0;     // where the player looks
        double Ahead=0,Right=0;   // m/s, seen from the eye
        double Walked=0;          // m
        double Step=0;            // m for each footstep, where the step sound sets it. 0: by the speed
        double Ground=0;          // m, height underfoot
        bool Still=false;         // Head movement: Still in the settings
        double Room[2]={9,9};     // m from the eye to the nearest thing the left and the right hand would go into
    };
    struct FEye{double Right=0,Up=0,Pitch=0,Yaw=0,Roll=0,Fov=0;};
    // One arm, moved as a whole about its wrist: rolled along its own forearm, then pitched and yawed, then shifted. For Sway the roll is about the view line. Curl closes the fingers, in degrees at the middle joint.
    // Fist is the share of the closed fist below, which replaces the clip's own fingers instead of adding to them.
    // Lay is the share of the open hand's own thumb and little finger below, for clips that tuck them under the palm.
    // Finger bends each finger by itself, thumb first, in degrees on top of the rest; below zero opens. Spread fans them.
    // Shutting is 1 while the fist closes and 0 while it opens. Snug is how far the closed fist's thumb is drawn in across the fingers, 0 to 1.
    // Hilt is how far the fist is the one round a blade's handle, 0 to 1.
    struct FArm{double X=0,Y=0,Z=0,Pitch=0,Yaw=0,Roll=0,Curl=0,Fist=0,Lay=0,Spread=0,Finger[5]={},Shutting=0,Snug=0,Hilt=0;};

    enum EAction{Rest,Walk,Run,ListenOpen,ListenWait,ListenRelease,Seed,BellRest,Still,Toll,Slip,Examine,Reach,Actions};
    static constexpr double Root[3]={2,0,-20}; // cm, where the shoulders hang: Sway turns about this point
    constexpr double Cross=.18; // s, one arm crossing from one clip to the next
    // How the curl is shared out: about each finger's own width. The thumb's joints bend about the width of its nail, which is
    // mostly the palm's normal. Turn and Lean are mirrored by hand.
    struct FBend{double Flex=0,Turn=0,Lean=0;};
    inline FBend Bend(int Digit,int Joint) // 0 thumb, 1 index to 4 little finger; joint 0 is the knuckle
    {
        static constexpr double Thumb[3][3]={{.12,.27,-.19},{.19,.43,-.17},{.24,.53,-.14}},Joints[3]={.8,1,.6},Digits[5]={0,1.15,1,.95,.88};
        if(Digit==0)return {Thumb[Joint][0],Thumb[Joint][1],Thumb[Joint][2]};
        return {Joints[Joint]*Digits[Digit],0};
    }
    // How far a finger turns sideways for one degree of Spread, about the palm's normal and mirrored by hand like Turn.
    inline double Fan(int Digit){static constexpr double Out[5]={.5,.8,.15,-.45,-1};return Out[Digit];}
    // A closed fist, in degrees from the open bind hand. Fitted on the skin of the Thenar hands by Tools/fit_fist.py: the fingers
    // lie side by side with their tips on the palm, and the thumb over the front of the index and middle fingers, its nail outwards.
    // Flex is about the finger's own width, Lean about the hand's length, Turn about the palm's normal, both mirrored by hand.
    struct FJointPose{double Flex=0,Turn=0,Lean=0;};
    // Seen from behind, in a run, the thumb of this fist stands out sideways past the index. Snug, its first joint leans further back.
    // At rest the fist is seen from the thumb's side, and there the thumb has to stay up, or a dark gap opens under the index.
    inline FJointPose Fist(int Digit,int Joint,bool Snug=false)
    {
        static constexpr double Pose[5][3][3]=
        {
            {{-5,10,-31},{24,0,-7},{12,24,-13}},
            {{83,0,-17},{111,0,1},{54,0,0}},
            {{85,0,-11},{115,0,2},{56,0,0}},
            {{84,0,-1},{113,0,4},{50,0,0}},
            {{75,0,11},{108,0,-1},{45,0,0}},
        };
        const double* P=Pose[Digit][Joint];
        return {P[0],P[1],Snug&&Digit==0&&Joint==0?P[2]-18:P[2]};
    }
    // The right hand closed round a handle 2.7 cm thick and 3.4 cm deep. Fitted by Tools/fit_grip.py on the hand with a
    // man's thickness (index 6.2 cm round), axes as above.
    inline FJointPose Hilt(int Digit,int Joint)
    {
        static constexpr double Pose[5][3][3]=
        {
            {{7,0,-37},{29,-3,-12},{10,30,-13}},
            {{45,0,-15},{67,0,1},{36,0,0}},
            {{60,0,-6},{81,0,3},{33,0,0}},
            {{65,0,0},{77,0,4},{34,0,0}},
            {{59,0,9},{65,0,-1},{30,0,0}},
        };
        const double* P=Pose[Digit][Joint];
        return {P[0],P[1],P[2]};
    }
    // Where that handle's middle lies from the wrist, with the open hand ahead and its palm up: ahead, right, up in cm. Then the way the
    // blade leaves the fist, on the little finger's side, and the way its back faces, which is towards the wrist. The edge faces out.
    static constexpr double HiltAt[3]={7.154,0.000,3.182},HiltAlong[3]={-0.241,-0.969,-0.062},HiltBack[3]={-0.970,0.242,-0.006};
    // The open hand's thumb beside the index with its nail in sight, on top of the clip and its curl. Same axes as the fist.
    inline FJointPose Lay(int Joint)
    {
        static constexpr double Pose[3][3]={{-2.5,-13.7,3.5},{-7.4,-15,5.5},{4.4,-.9,1.2}};
        return {Pose[Joint][0],Pose[Joint][1],Pose[Joint][2]};
    }
    // The open hand's little finger, in degrees on top of the clip, by the same share. Without it its tip shows alone under the thumb's
    // base, where the player takes it for a lump on the skin. The knuckle goes back and the other two joints close a little more.
    inline double Crook(int Joint){static constexpr double Pose[3]={-15,10,4};return Pose[Joint];}
    // The little finger closes first and the thumb last, so that it folds over the others and not through them. The thumb must not be
    // later than this: the hand turns over while it closes, and a thumb that is still out then hangs under the fist.
    inline double Closing(int Digit,double Share){return Digit==0?Ease(Share,.05,.72):Ease(Share,.03*(4-Digit),.56+.03*(4-Digit));}
    // How far a hand is lowered out of the way of a wall. Drawn at HandScale, a hand reaches some 16 cm from the eye, and trim and
    // posts stand up to 20 cm out from where the map says the wall begins.
    inline double Tucked(double Room){return 1-Ease(Room,.08,.26);}
    // A blade in the right hand reaches further than its fingers, so there the wall counts as this much nearer. In metres.
    constexpr double BladeReach=.1;
    // A hand needs a fifth of a second to get out of the way, so a player who moves has to see the wall that much earlier. In metres.
    inline double Lead(double Ahead){return Clamp(.2*Ahead,0,.6);}
    // How far down a hand is out of the picture, in cm. Swinging fists and gestures come up higher than a hand at rest.
    inline double Lower(bool Busy,bool Running,bool Blade=false){return Busy?34:Running||Blade?24:15;}
    // And how far back. Examine tilts the arm up by 60 degrees, so there it is this that takes the hand down.
    inline double Withdraw(int Action,bool Busy){return Busy&&Action==Examine?18:5;}
    // The clip under a free arm. A walk keeps the resting one.
    inline int Carried(int Gait){return Gait==Run?Run:Rest;}
    // Which arm an action owns. The other one stays with the walk.
    inline bool Owns(int Action,bool Right)
    {
        switch(Action)
        {
        case Seed:return true;
        case Reach:return Right;
        case Rest:case Walk:case Run:case BellRest:return false;
        default:return !Right;
        }
    }

    // Where the arms sit when no action owns them. Away and Sprint are for the right hand and the left mirrors them.
    // The two resting hands differ, as in Dishonored: the right forearm lies across the lower right corner with the back of the
    // hand up, the left hand is half open in the lower left. Measured from screenshots; see Docs/ViewHands.md.
    //                                X     Y     Z   Pitch  Yaw  Roll  Curl  Fist Lay
    static constexpr FArm Away   { -2.,  4.,  -9.,  -30.,   0.,  -70.,  40.}; // under the picture: before the hands first come up, and while there is nothing to fight
    static constexpr FArm RestR  {-5., -5.,  13., -25., -75.,  -145.,  72.,  1.};
    static constexpr FArm RestL  {-4.6,  0.,  8.5,    8.,  22.,   95.,  14.,  0., 1.};
    static constexpr FArm Sprint {  0.,  0.,   0.,    0.,   0.,    0.,  62.,  1., 0., 0., {}, 0., 1.}; // fists. Running says where they are
    // The same for a right hand with a blade in it, held reversed as in Dishonored: the pommel towards the middle of the picture, the blade
    // out of it at the right.
    static constexpr FArm RestB  {-5., -5.,  13., -25., -75.,  -145.,  72.,  1., 0., 0., {}, 0., 0., 1.};
    static constexpr FArm RunB   { 0.,  0.,   0.,    0.,   0.,    0.,  62.,  1., 0., 0., {}, 0., 0., 1.};
    inline FArm Blend(const FArm& A,const FArm& B,double K)
    {
        FArm C={Mix(A.X,B.X,K),Mix(A.Y,B.Y,K),Mix(A.Z,B.Z,K),Mix(A.Pitch,B.Pitch,K),Mix(A.Yaw,B.Yaw,K),Mix(A.Roll,B.Roll,K),Mix(A.Curl,B.Curl,K),Mix(A.Fist,B.Fist,K),Mix(A.Lay,B.Lay,K),Mix(A.Spread,B.Spread,K)};
        C.Snug=Mix(A.Snug,B.Snug,K);C.Hilt=Mix(A.Hilt,B.Hilt,K);
        for(int D=0;D<5;++D)C.Finger[D]=Mix(A.Finger[D],B.Finger[D],K);
        return C;
    }
    // How far the thumb lies aside. While the fist closes it stays aside until the fingers are past it. More than this looks like a thumbs-up. While the fist
    // opens it leaves first and nothing is in its way: a swing there looks like a thumbs-up.
    inline double Aside(const FArm& A){return A.Lay+3*A.Fist*(1-A.Fist)*A.Shutting;}
    inline FArm Side(FArm A,bool Right){if(!Right){A.Y=-A.Y;A.Yaw=-A.Yaw;A.Roll=-A.Roll;}return A;}
    inline FArm Free(double Up,double Rush,bool Right,bool Blade=false)
    {
        Blade=Blade&&Right;
        return Blend(Blend(Side(Away,Right),Blade?RestB:Right?RestR:RestL,Up),Blade?RunB:Side(Sprint,Right),Rush);
    }
    // Drawing the blade or putting it away: the hand dips under the picture and comes back with it or without. In seconds.
    // By choice it goes at Leisure of that speed, .27 s down and .73 s in all: at full speed, which an action needs, the blade seems to vanish.
    constexpr double Dipped=.16,Risen=.44,Leisure=.6;
    inline double Dip(double T){return T<0?0:Ease(T,0,Dipped)*(1-Ease(T,Dipped+.02,Risen));}
    // The moment on the way down at which the hand is as low as D, for a player who changes their mind on the way up.
    inline double Undip(double D){return Dipped*(.5-std::sin(std::asin(Clamp(1-2*D,-1,1))/3));}
    // What an action's own clip is moved by, already for the arm that performs it.
    inline FArm Frame(int Action,double T,double End)
    {
        const double In=Ease(T,0,.13),Out=Ease(End-T,0,.2),Hold=In<Out?In:Out;
        switch(Action)
        {
        case Seed:return {};
        case ListenOpen:case ListenWait:case ListenRelease:return {-3,-3.5,-1,4,5,0,0};
        case Still:return {-4+3*Hold,-3.5,-1,24*Hold,8*Hold,-12*Hold,-6*Hold};
        // Drawn back for a tenth of a second, then thrown out with the palm to the street.
        case Toll:{const double Throw=Ease(T,.09,.2)*Out;return {-6*(In-Throw)-9*Throw-2,-3-3*Throw,-1+6.5*Throw,14*Throw,4*Throw,150*Throw,-8*Throw};}
        case Slip:{const double Cut=Ease(T,.08,.32);return {-2-6*Hold,-2-3*Cut*Out,-1+6*Hold,6*Hold,6-14*Cut*Out,30*Hold,0};}
        case Examine:return {-1*Hold,-6*Hold,-4*Hold,0,0,0,0};
        case Reach:return {-2,2*Hold,1*Hold,0,-5*Hold,0,0};
        default:return {};
        }
    }

    // A repeatable random number from -1 to 1.
    inline double Chance(int N,int Seed)
    {
        unsigned H=unsigned(N)*374761393u+unsigned(Seed)*668265263u;
        H=(H^(H>>13))*1274126177u;H^=H>>16;
        return double(H&0xffffffu)/8388607.5-1;
    }
    // Smooth noise from -1 to 1 that never comes round again. About one change of mind for each unit of T.
    inline double Drift(double T,int Seed)
    {
        double Sum=0,Size=.68;
        for(int Octave=0;Octave<2;++Octave)
        {
            const double Floor=std::floor(T);const int N=int(Floor);
            Sum+=Size*Mix(Chance(N,Seed),Chance(N+1,Seed),Ease(T-Floor,0,1));
            T=T*2.17+37.3;Size=.32;Seed+=101;
        }
        return Sum;
    }
}
#include "ViewFlow.h"
namespace ViewHands
{
    // The time at which an action's clip is read. FSeed moves the hands and the fingers; the seed's clip gives only the size of the seed.
    inline double ClipTime(int Action,double T){return Action==Seed?FSeed::Key:T;}
    // The second set of finger motion, behind -TendonHands and the semicolon key. Its model is a tendon-driven robot hand, 1X's NEO hand
    // (www.1x.tech/discover/neos-hands): every joint is pulled by its own cord, gives way when something pushes it, and stops
    // where it touches. The poses it closes into are still Fist and Hilt, which are where the skin meets the palm or the handle.
    // Close is how far each joint is along to that pose, 0 to 1. Bent is what comes on top, in degrees like FArm::Finger.
    struct FTendon
    {
        static constexpr double Late=.05,Far=14,Flung=.3; // s that a cord runs behind, degrees that an open finger gives at most, and where in its opening it is let go
        static constexpr double RollMost[5]={-4,31,44,46,46},GraspMost[5]={-12,8,34,42,42}; // the index would meet the thumb if it went as far as the others
        double Close[5][3]={},Bent[5][3]={};
        FSpring Pull[5][3],Give[5][3],Swing[5][3],Curl[5][3],Track[2]; // Give is a finger that holds, Swing one that hangs open, Curl one that moves by itself. Track follows the hand itself, for how hard it is thrown about
        double Felt=0,Reflex=0;                 // the jolt, and the squeeze that answers it a moment later
        double Clock=0;
        bool Awake=false;
        // The middle joint leads, the tip follows and the knuckle comes last: a knuckle that folds first drives a straight tip into the
        // palm. The thumb passes closest to the others, so it
        // keeps the timing it was fitted with and only gives and presses.
        static double Quick(int Digit,int Joint){static constexpr double Finger[3]={32,38,36},Thumb[3]={34,30,26};return Digit==0?Thumb[Joint]:Finger[Joint];}
        // Fist is the share of the closed fist and Pulled what it will be Late seconds from now, Finger the bend each finger is asked for, Out and Up where the hand is in cm.
        // Life is how much each open finger also stirs by itself, 0 to 1, and Seed keeps the two hands from stirring alike. Alone is what
        // each finger does on its own in degrees, from Rolling or Grasping.
        void Step(double Dt,double Fist,double Pulled,const double* Finger,double Out,double Up,bool Snap,double Life,int Seed,const double* Alone)
        {
            const double Place[2]={Out,Up};
            if(Snap||!Awake)
            {
                Awake=true;Felt=Reflex=0;
                for(int K=0;K<2;++K){Track[K].X=Place[K];Track[K].Rate=0;}
                for(int D=0;D<5;++D)for(int J=0;J<3;++J)
                {
                    Pull[D][J].X=Close[D][J]=Closing(D,Fist);Give[D][J].X=Bent[D][J]=Finger[D];Pull[D][J].Rate=Give[D][J].Rate=0;Swing[D][J]=Curl[D][J]=FSpring();
                }
                return;
            }
            const int Parts=int(std::ceil(Clamp(Dt,0,.1)*120-1e-9));
            for(int N=0;N<Parts;++N)
            {
                const double H=Clamp(Dt,0,.1)/Parts;Clock+=H;
                double Throw[2];
                for(int K=0;K<2;++K)
                {
                    const double Was=Track[K].Rate;Track[K].Step(Place[K],30,.95,H);
                    Throw[K]=Clamp((Track[K].Rate-Was)/H,-500,500); // cm/s2
                }
                const double Hard=Ease(std::sqrt(Throw[0]*Throw[0]+Throw[1]*Throw[1]),80,500);
                Felt+=(Hard-Felt)*(1-std::exp(-30*H));Reflex+=(Felt-Reflex)*(1-std::exp(-16*H));
                // The cords pull a little further than the pose, so a finger lands at speed instead of creeping up to it.
                for(int D=0;D<5;++D)for(int J=0;J<3;++J)
                {
                    FSpring& P=Pull[D][J];FSpring& G=Give[D][J];const double Before=P.X;
                    if(D>0)P.Step(1.15*Closing(D,Pulled),Quick(D,J),.9,H);
                    else{const double Was=P.X;P.X=Closing(0,Fist);P.Rate=N?0:(P.X-Was)/Dt;}
                    // It has touched: it stops there, the rest of its speed presses the skin for a moment, and .25 degrees of pull stay on.
                    if(P.X>=1){if(P.Rate>2)G.Rate+=std::fmin(P.Rate*2.5,12);P.X=1;P.Rate=std::fmin(P.Rate,0);}
                    if(P.X<0){P.X=0;P.Rate=std::fmax(P.Rate,0);}
                    // Let go, a finger springs out past where it rests and swings back. The thumb hardly does.
                    if(Before>Flung&&P.X<=Flung)Swing[D][J].Rate-=D==0?60:780+20*D;
                    // A closed finger is held, and squeezes harder after a jolt.
                    G.Step(Finger[D]+(.25+.6*Reflex)*Ease(P.X,.9,1),Quick(D,1+J/2)*(.9-.12*J),.6,H);
                    const double Most=Finger[D]+Mix(9,.8,P.X);if(G.X>Most){G.X=Most;G.Rate=std::fmin(G.Rate,0);}
                    // An open one hangs on slack cords: it trails behind the hand, the tip most, and as each has cords of its own, no two stir together.
                    static constexpr double Loose[3]={.6,1,1.5};
                    const double Asked=(D==0?.4:1)*Loose[J]*(.06*Throw[1]-.027*Throw[0]+4*Life*Drift(Clock*.6+.07*J,Seed+D));
                    Swing[D][J].Step(Far*std::tanh(Asked/Far),Quick(D,1+J/2)*(.5-.07*J),.6,H);
                    static constexpr double Share[3]={.9,1,.6};Curl[D][J].Step(Alone[D]*Share[J],Quick(D,J)*.7,.85,H);
                }
            }
            // The first pull takes up the slack, so nothing swings any more by the time the fingers pass the thumb.
            const double Slack=1-Ease(std::fmax(Fist,Pulled),0,.35);
            for(int D=0;D<5;++D)for(int J=0;J<3;++J){Close[D][J]=Pull[D][J].X;Bent[D][J]=Give[D][J].X+Slack*(Far*std::tanh(Swing[D][J].X/Far)+Curl[D][J].X);}
        }
        // What the robot hand shows best: every finger goes by itself. Standing, the open hand rolls shut from the little finger to the index
        // and opens in the same order, 1.2 s after the player stops and then every 7 s. T is the time since the stop.
        static double Rolling(int Digit,double T)
        {
            const double At=std::fmod(T,7.)-1.2,S=Digit?.13*(4-Digit):.1;
            return RollMost[Digit]*Ease(At,S,S+.3)*(1-Ease(At,S+.8,S+1.2));
        }
        // And a reach ends in a grasp, one finger after the other, Age into the action.
        static double Grasping(int Digit,double Age)
        {
            const double S=Digit?.03*(4-Digit):-.06;
            return GraspMost[Digit]*Ease(Age,.28+S,.42+S)*(1-Ease(Age,.56+S,.76+S));
        }
    };

    // What hands do when nobody asks anything of them. Three layers: a slow drift with every finger going its own way, a change of
    // stance now and then, and once in a while a small deliberate movement. Each hand has its own.
    struct FIdle
    {
        enum EFidget{None,Stretch,Ripple,Rub,Look,Twitch,Regrip,Rock,Tap,Fidgets};
        double Clock=0,Air=0,Tired=0;      // seconds; breaths drawn; how much of a run is still in the lungs, 0 to 1
        double Shift=4;int Stance=0;       // seconds to the next change of stance
        FSpring Lean[2],Sink[2],Cant[2];
        struct FHand{int Kind=None,Last=None,Count=0;double Age=0,Next=4;bool Free=true;};
        FHand Hand[2];
        FSpring Calm;                      // 1 while standing still

        static double Length(int Kind)
        {
            static constexpr double Seconds[Fidgets]={0,2.3,1.7,2.2,2.6,.7,1.9,2.2,1.3};
            return Seconds[Kind];
        }
        // In for two fifths, out for a little longer, then a rest. No two are equally deep.
        double Breath(double Late)const
        {
            const double At=Air-Late,N=std::floor(At),U=At-N;
            return (Ease(U,0,.4)-Ease(U,.42,.92))*(1+.3*Chance(int(N),5))*(1+.9*Tired);
        }
        void Step(double Dt,double Go,double Rush)
        {
            Clock+=Dt;
            Tired+=(Rush-Tired)*(1-std::exp(-Dt*(Rush>Tired?.35:.12)));
            Air+=Dt*(.22+.24*Tired)*(1+.2*Drift(Clock*.13,3));
            Calm.Step(1-Ease(Go,.05,.4),7,.95,Dt);
            if((Shift-=Dt)<0){++Stance;Shift=7+3.5*Chance(Stance,11);}
            for(int I=0;I<2;++I)
            {
                // The weight goes from one leg to the other, so both arms lean the same way, by unequal amounts.
                Lean[I].Step((Stance&1?.42:-.42)*(1+.5*Chance(Stance,20+I)),2.1,.9,Dt);
                Sink[I].Step(.32*Chance(Stance,30+I),1.8,.9,Dt);
                Cant[I].Step(3.2*Chance(Stance,40+I),1.6,.9,Dt);
                FHand& H=Hand[I];
                if(H.Kind)
                {
                    H.Age+=Dt;
                    if(H.Age>=Length(H.Kind)||!H.Free||Go>.6){H.Last=H.Kind;H.Kind=None;H.Next=12+5.5*Chance(H.Count,50+I);}
                    continue;
                }
                if(!H.Free||Go>.05){H.Next=H.Next<2?2:H.Next;continue;}
                if((H.Next-=Dt)>0)continue;
                if(Hand[1-I].Kind){H.Next=.8;continue;} // one hand at a time
                ++H.Count;
                static constexpr int Open[5]={Stretch,Ripple,Rub,Look,Twitch},Shut[3]={Regrip,Rock,Tap};
                const int Many=I?3:5;int Pick=int((Chance(H.Count,60+I)*.5+.5)*Many);Pick=Pick<Many?Pick:Many-1;
                if((I?Shut[Pick]:Open[Pick])==H.Last)Pick=(Pick+1)%Many;
                H.Kind=I?Shut[Pick]:Open[Pick];H.Age=0;
            }
        }
        // The fidget alone, for the right side's signs.
        static void Fidget(FArm& A,int Kind,double T,int Count)
        {
            const double L=Length(Kind),All=Ease(T,0,.45)*Ease(L-T,0,.6),Vary=1+.2*Chance(Count,70);
            // Up and down once, starting at From.
            auto Pulse=[T](double From,double Up,double Down){return Ease(T,From,From+Up)*(1-Ease(T,From+Up,From+Up+Down));};
            switch(Kind)
            {
            case Stretch: // fingers out one after another, held, then let go
                for(int D=0;D<5;++D)A.Finger[D]-=(D?25:9)*Vary*Ease(T,.06*D,.6+.06*D)*Ease(L-T,.05*D,.75+.05*D);
                A.Spread+=9*All;A.Pitch+=4*All;break;
            case Ripple: // little finger to index, as on a table top
                for(int D=1;D<5;++D)A.Finger[D]+=22*Vary*Pulse(.12*(4-D),.32,.6);
                A.Finger[0]+=5*Pulse(.5,.35,.6);A.Roll+=3*All;break;
            case Rub: // the thumb goes over the first two fingers
                A.Finger[1]+=10*All;A.Finger[2]+=7*All;A.Finger[0]+=All*(8+9*std::sin(2*Pi*T*1.15));A.Finger[1]+=3*All*std::sin(2*Pi*T*1.15+1.9);break;
            case Look: // the wrist turns the palm a little towards the eye
                A.Roll+=17*Vary*All;A.Pitch+=5*All;A.Z+=.8*All;for(int D=1;D<5;++D)A.Finger[D]-=6*All;break;
            case Twitch:A.Finger[1+Count%4]+=13*Vary*Pulse(0,.16,.45);break;
            case Regrip: // the thumb lets go first and closes last, or it would go through the fingers
                A.Finger[0]-=15*Ease(T,0,.35)*(1-Ease(T,1.3,1.8));
                for(int D=1;D<5;++D)A.Finger[D]-=30*Vary*Ease(T,.14+.07*(4-D),.6+.07*(4-D))*(1-Ease(T,.75+.09*(4-D),1.15+.09*(4-D)));
                A.Pitch+=2*All;break;
            case Rock:A.Roll+=11*Vary*All*std::sin(2*Pi*T/L);A.Yaw+=4*All;break;
            case Tap:A.Pitch-=3.5*(Pulse(0,.2,.18)+.7*Pulse(.45,.2,.2));A.Z-=.25*(Pulse(0,.2,.18)+.7*Pulse(.45,.2,.2));break; // the fist beats twice
            default:break;
            }
        }
        // What to add to a free arm. The right hand's fingers ease round what they hold. An empty fist stays shut but for a fidget: one
        // degree is enough to lift the thumb off the index, and the player sees a dark hole.
        FArm Add(bool Right,double Go,bool Holds=false)const
        {
            const int I=Right,S=100+50*I;const double T=Clock,K=1-.45*Go,M=Right?1:-1;
            FArm A;
            A.X=K*.45*Drift(T*.31,S);A.Y=K*(.32*Drift(T*.27,S+1)+Lean[I].X);A.Z=K*(.28*Drift(T*.29,S+2)+Sink[I].X);
            A.Pitch=K*1.4*Drift(T*.33,S+3);A.Yaw=K*1.6*Drift(T*.26,S+4);A.Roll=K*(2.6*Drift(T*.3,S+5)+Cant[I].X);
            const double Whole=Drift(T*.37,S+6);
            // Neighbours follow one another a little late.
            for(int D=1;D<5;++D)
            {
                const double Own=.6*Drift(T*.37-.09*(4-D),S+6)+.7*Drift(T*.52,S+10+D);
                A.Finger[D]=K*(Right?(Holds?-2.8*(1+Own):0):8*Own);
            }
            A.Finger[0]=K*(Right?(Holds?-2*(1+Drift(T*.41,S+8)):0):5*Drift(T*.41,S+8));
            A.Spread=Right?0:K*2.5*Whole;
            const FHand& H=Hand[I];
            if(H.Kind)
            {
                FArm F;Fidget(F,H.Kind,H.Age,H.Count);
                const double W=Clamp(Calm.X,0,1);
                A.X+=W*F.X;A.Y+=W*M*F.Y;A.Z+=W*F.Z;A.Pitch+=W*F.Pitch;A.Yaw+=W*M*F.Yaw;A.Roll+=W*M*F.Roll;A.Spread+=W*F.Spread;
                for(int D=0;D<5;++D)A.Finger[D]+=W*F.Finger[D];
            }
            if(Right)for(double& F:A.Finger)F=F<0?F:0;
            else
            {
                // The resting thumb lies under the first two fingers. They stop softly before they reach it, as measured on the skin.
                auto Stop=[](double& F,double End){const double Over=F-(End-6);if(Over>0)F=End-6+6*std::tanh(Over/6);};
                Stop(A.Finger[1],10+.5*A.Finger[0]);Stop(A.Finger[2],11-.2*A.Finger[0]);
            }
            return A;
        }
    };

    struct FView
    {
        FWalk In;
        double Clock=0,Go=0,Rush=0;      // seconds; how far into a walk and into a run, 0 to 1
        double TurnRate=0,NodRate=0,Climb=0;
        FSpring Pace,Sprinting,Turn,Nod,Lean,Push,Drop,Kick,Roll,Up,Tuck[2];
        double Wall[2]={},Keep[2]={};    // how low a wall wants each hand, and for how many seconds more
        double Quick=0;                  // the walking speed a moment ago, m/s
        double Steps=0;int Heard=0;      // footsteps since the start, whole as a foot lands, and the last one that has sounded
        int Action=Rest;double Age=0,End=1;
        FEye Eye;
        bool Woken=false;
        FIdle Idle;bool Lively=true;

        // Once a frame, before the eye is placed.
        // Nothing to fight. Once the blade is put away the hands sink out of the picture and stay out, and the player's own body has the
        // arms: they are seen by looking down. An action still brings up the hand it needs. Only where there is a blade to put away.
        bool Peace=false;                // whether putting the blade away does that. The blade's model sets it
        double Own=0;                    // how far the body's own arms are back from behind the player, 0 to 1. They are drawn above 0
        bool Eased()const{return Peace&&!Armed;}
        bool Calm()const{return Eased()&&!Owns(Action,true)&&!Owns(Action,false);}
        // Out of sight and staying there. Only then are the first-person arms not drawn, and only then do the body's come back.
        bool Sunk()const
        {
            if(!Calm()||Up.X>.06||Swap>=0||Blade)return false;
            for(const FHold& H:Hold)if(H.What!=-1||H.Fade<1||(H.Direct&&H.Glide.Age<H.Glide.Length))return false;
            return true;
        }
        const FEye& Step(const FWalk& Now)
        {
            const double Dt=Clamp(Now.Dt,0,.1);
            double Swing=Now.Yaw-In.Yaw;Swing-=360*std::floor((Swing+180)/360);
            const double Tip=Now.Pitch-In.Pitch,Rise=Now.Ground-In.Ground;
            // A door, a tram or a cut moves the eye at once. It is not a turn of the head.
            const bool Cut=!Woken||std::fabs(Swing)>75||std::fabs(Tip)>60||std::fabs(Rise)>1||Now.Dt>.5;
            const double Speed=std::sqrt(Now.Ahead*Now.Ahead+Now.Right*Now.Right),Gone=Now.Walked-In.Walked;
            if(Now.Step>0||!Woken){Steps=Now.Walked/(Now.Step>0?Now.Step:Stride);if(!Woken)Heard=int(std::floor(Steps));}
            else if(Gone>0&&Gone<2)Steps+=Gone/StepLength(Speed);
            In=Now;Woken=true;
            if(Dt<1e-6)return Eye;
            Clock+=Dt;
            TurnRate=Cut?0:Clamp(Swing/Dt,-420,420);NodRate=Cut?0:Clamp(Tip/Dt,-300,300);Climb=Cut?0:Clamp(Rise/Dt,-4,4);
            Go=Clamp(Pace.Step(Ease(Speed,.15,1.4),9,.95,Dt),0,1);
            Rush=Clamp(Sprinting.Step(Ease(Speed,3.2,5.2),8,.95,Dt),0,1);
            Turn.Step(-Clamp(TurnRate*.026,-5.5,5.5),15,.62,Dt);
            Nod.Step(-Clamp(NodRate*.022,-4,4),15,.62,Dt);
            Lean.Step(Clamp(Now.Right,-6,6),9,.8,Dt);
            // Starting pushes the body back for a moment and stopping carries it on.
            Quick+=(Now.Ahead-Quick)*(1-std::exp(-6*Dt));
            Push.Step(Clamp(Now.Ahead-Quick,-4,4),10,.7,Dt);
            Drop.Step(Clamp(Climb,-3,3),11,.55,Dt);
            Age+=Dt;
            const double S=Age;
            Kick.Step(Action==Toll&&S>.12&&S<.24?1:0,26,.6,Dt);
            Roll.Step(Action==Slip&&S<.4?1:0,13,.75,Dt);
            Own=Clamp(Own+(Sunk()?Dt/.3:-Dt/.14),0,1);
            // Up from the first moment, and they stay for as long as there may be a fight. The body's arms get out of the way first.
            if(Eased())Up.Step(0,6.5,.95,Dt);else if(Own<.4)Up.Step(1,11,.78,Dt);
            // Down at once, up only when the wall has been gone for a while, and slowly. Along a row of posts the hand stays down.
            for(int I=0;I<2;++I)
            {
                const double Near=Tucked(Now.Room[I]-Lead(Now.Ahead)-(I==1&&Armed?BladeReach:0));
                if(Near>=Wall[I]){Wall[I]=Near;if(Near>0)Keep[I]=1.2;}
                else if((Keep[I]-=Dt)<=0)Wall[I]=Near;
                Tuck[I].Step(Wall[I],Wall[I]>Tuck[I].X?11:4.5,.95,Dt);
            }
            Idle.Step(Dt,Go,Rush);
            Eye={};
            if(Now.Still)return Eye;
            // The eye is lowest as the foot lands, on the step sound, and passes over each foot in turn.
            // A run shows in the hands: the eye itself moves little more than in a walk.
            const double Foot=2*Pi*Steps;
            Eye.Up=-Mix(1.1,1.7,Rush)*Go*std::cos(Foot)-.55*Drop.X;
            Eye.Right=Mix(.7,1.,Rush)*Go*std::sin(Foot*.5);
            Eye.Pitch=-Mix(.085,.2,Rush)*Go*std::cos(Foot-.6)-.28*Push.X+1.5*Kick.X;
            Eye.Yaw=Mix(.10,.12,Rush)*Go*std::sin(Foot*.5-.5);
            Eye.Roll=Mix(.10,.38,Rush)*Go*std::sin(Foot*.5)+.24*Lean.X+1.6*Roll.X;
            Eye.Fov=4*Rush+3*Kick.X;
            // The head goes to the seed a little before the hand, nods as the fingers take it, and comes up with it.
            if(Action==Seed)Eye.Pitch-=1.4*Smooth(Age,.05,.6)*(1-Smooth(Age,FSeed::Free,FSeed::Free+.6))+.3*FSeed::Press(Age);
            return Eye;
        }
        // True once for each footstep: the step sound asks.
        bool Footfall(){const int N=int(std::floor(Steps));const bool New=N!=Heard;Heard=N;return New;}
        // Told by the hands which clip is playing.
        void Play(int What,double Seconds,double Length)
        {
            // The same action started over is a new one, and crosses from where the hand is.
            if(What==Action&&Seconds<Age-.15)for(FHold& H:Hold)if(H.What==What)H.What=-1;
            Action=What;Age=Seconds;End=Length;
        }

        // The move both arms make with the body: lag behind the head, stride and breath, turned about Root.
        // Right is this arm's own side. An action that needs both hands moves them as one.
        FArm Sway(bool Right)const
        {
            const FArm A=Swaying(Right);
            return Both>0&&Right?Blend(A,Swaying(false),Ease(Both,0,1)):A;
        }
        double Both=0; // how far the right hand sways as the left one does, 0 to 1
        FArm Swaying(bool Right)const
        {
            FArm A;
            if(!In.Still)
            {
                // One arm goes forward as the other goes back, no two steps carry equally far, and the right hand breathes a little late.
                const double Breath=Idle.Breath(Right?.07:0)-.35,Foot=2*Pi*Steps,Arm=(Right?1:-1)*Go*(1-Rush)*std::sin(Foot*.5-.4);
                const double Even=1+.3*(1-Rush)*Drift(Steps*.6,Right?8:9),Late=Right?.9:.65;
                A.Yaw=Turn.X;A.Pitch=Nod.X;A.Roll=.55*Lean.X-.5*Turn.X;
                A.X=-.35*Push.X-.35*Go-.8*Kick.X+.25*Breath+.7*Even*Arm;
                A.Pitch+=.55*Breath+.75*Even*Arm;A.Roll+=.7*Even*Go*(1-Rush)*std::sin(Foot*.5-.9);
                A.Y=-.28*Lean.X+Mix(.6,.8,Rush)*Even*Go*std::sin(Foot*.5-.7);
                A.Z=.55*Drop.X+Mix(.5,.7,Rush)*Even*Go*std::cos(Foot-Late)+.4*(1-.6*Go)*Breath;
            }
            // Looking down at the street or up at the roofs draws the arms in, so that no shoulder shows.
            const double Down=Ease(-In.Pitch,38,80),High=Ease(In.Pitch,35,80);
            A.X-=2*Down;A.Z-=4.6*Down+2.5*High;
            return A;
        }
        // Where each arm is held, turned about its wrist: 0 left, 1 right. Once a frame, after Play.
        // Running says that the free arms play the dash clip. The pose crosses over with the clip, or the hand would jump.
        // Flow says that ViewFlow.h moves this hand, to At. Direct says that Glide carries it over from the last motion or to the next
        // one, and nothing else does.
        struct FHold{FArm Now,From;int What=-2;double Fade=1,Grip=1,Shutting=0;bool Flow=false,Direct=false,Change=false;double Takes=0;FPlace At;FGlide Glide;};
        FHold Hold[2];
        double Tick=0,Strode=0;bool Cutting=false; // the last Hands' seconds, seconds since the run began, and whether everything jumps to its place
        // Where the hand really goes this frame, when its motion asks for Goal. Both in the eye's space, before Sway. Once a frame, after Hands.
        FPlace Land(int I,const FPlace& Goal)
        {
            FHold& H=Hold[I];const bool New=H.Change;H.Change=false;
            return H.Glide.Step(Goal,Tick,New,H.Takes,Cutting);
        }
        // The player wants the blade out, and the right hand has it now. An action that needs an empty right hand puts it away for as long.
        bool Armed=false,Blade=false;
        double Swap=-1;                  // seconds into the dip, below zero when there is none
        void Carry(double Dt,bool Snap)
        {
            const bool Want=Armed&&!Owns(Action,true);
            if(Snap){Blade=Want;Swap=-1;return;}
            if(Up.X<.05&&(Swap<0||Eased())){Blade=Want;Swap=-1;return;} // the hand is out of sight already
            if(Swap<0){if(Want!=Blade)Swap=0;return;}
            const bool Low=Swap<Dipped;
            Swap+=Dt*(!Owns(Action,true)||Action==Seed?Leisure:1)*(Eased()&&Low&&!Owns(Action,true)?.65:1); // the seed gives it the time. Put away for good it goes slower still
            if(Low){if(Swap>=Dipped){Blade=Want;Hold[1].Grip=1;}} // nobody sees the fingers change down there
            else if(Want!=Blade)Swap=std::fmin(Undip(Dip(Swap)),Dipped-1e-6); // still on the way down, or at the lowest point it would never change hands
            if(Swap>=Risen)Swap=-1;
        }
        // The second set of finger motion. The first stays the one the game starts with.
        bool Tendons=false;
        FTendon Cord[2];
        double Stood=0; // s since the player stopped, for the left hand's roll
        double Shut(int Arm,int Digit,int Joint)const{return Tendons?Cord[Arm].Close[Digit][Joint]:Closing(Digit,Hold[Arm].Now.Fist);}
        double Bent(int Arm,int Digit,int Joint)const{return Tendons?Cord[Arm].Bent[Digit][Joint]:Hold[Arm].Now.Finger[Digit];}
        FArm Show; // only for films of the sleeve: carries the left arm out to where its elbow is seen. Never set in play.
        FArm Held(int I)const
        {
            FArm A=Hold[I].Now;
            if(I==0){A.X+=Show.X;A.Y+=Show.Y;A.Z+=Show.Z;A.Pitch+=Show.Pitch;A.Yaw+=Show.Yaw;A.Roll+=Show.Roll;}
            return A;
        }
        // How far each hand's fingers are in FSeed's own poses, 0 to 1, and the time these are read at. They outlast the action while the hand is carried off.
        double Taking[2]={},Taken=0;
        FJointPose Take(int Arm,int Digit,int Joint)const{return FSeed::Joint(Arm==1,Digit,Joint,Taken);}
        void Hands(double Dt,bool Snap=false,bool Running=false)
        {
            Running=Running&&!Eased();
            Carry(Dt,Snap);
            Taken=Action==Seed?Age:Taken+Dt;
            for(int I=0;I<2;++I)
            {
                // Round a handle they stay as they are. The blade changes hands out of sight.
                if(I==1&&Blade)Taking[I]=0;
                else Taking[I]=Snap?Action==Seed:Clamp(Taking[I]+(Action==Seed?Dt/.2:-Dt/.4),0,1);
            }
            Tick=Dt;Cutting=Snap;Strode=Running?Strode+Dt:0;Both=Snap?Action==Seed:Clamp(Both+(Action==Seed?Dt:-Dt)/.4,0,1);
            for(int I=0;I<2;++I)
            {
                FHold& H=Hold[I];
                const bool Busy=Owns(Action,I==1),Sword=I==1&&Blade;
                const int What=Busy?Action:Running?-3:-1;
                const bool Flow=Busy?Action==Seed:Running;
                if(What!=H.What)
                {
                    H.Direct=H.What!=-2&&(H.Flow||Flow||H.Glide.Age<H.Glide.Length);H.Change=H.Direct;
                    // Into a run within its first step. A run and a seed take longer to die away than to begin.
                    H.Takes=!Flow?(Busy?.26:.46):Busy?(I?.42:.46):.3;
                    H.Fade=H.Grip=H.What==-2?1:0;H.From=H.Now;H.What=What;
                }
                H.Flow=Flow;
                H.Fade=Snap?1:Clamp(H.Fade+Dt/(H.Direct?.7*H.Takes:Cross),0,1);
                FArm Goal=Busy?Frame(Action,Age,End):Free(Up.X,Running?1:0,I==1,Sword);
                Idle.Hand[I].Free=!Busy;
                if(!Busy&&!Running&&!Snap&&Lively)
                {
                    const FArm L=Idle.Add(I==1,Go,Sword);
                    // Head movement: Still holds the arms too, but not the fingers.
                    if(!In.Still){Goal.X+=L.X;Goal.Y+=L.Y;Goal.Z+=L.Z;Goal.Pitch+=L.Pitch;Goal.Yaw+=L.Yaw;Goal.Roll+=L.Roll;}
                    Goal.Spread+=L.Spread;for(int D=0;D<5;++D)Goal.Finger[D]+=(Sword?.3:1.)*L.Finger[D]; // round a handle they only ease
                }
                if(Flow)
                {
                    H.At=Busy?(I?FSeed::Right(Age):FSeed::Left(Age)):ViewHands::Running(Steps,I==1,Sword,Smooth(Strode,-.12,.4),Rush);
                    for(int D=0;D<5;++D)Goal.Finger[D]+=Busy?0.:(Sword?.3:1.)*Gripping(Steps,I==1,D);
                }
                // An action gives way to a wall as well, or the wall cuts the hand. Two hands on one seed go down together.
                const double Post=Busy&&Action==Seed?std::fmax(Tuck[0].X,Tuck[1].X):Tuck[I].X,Low=Clamp(I==1?std::fmax(Post,Dip(Swap)):Post,0,1);
                const double Back=Withdraw(Action,Busy)*Ease(Low,0,.6),Down=std::fmax(Lower(Busy,Running,I==1&&(Blade||Swap>=0))*Ease(Post,.1,1),I==1?(Action==Seed&&Swap>=Dipped?11:24)*Ease(Dip(Swap),.1,1):0); // back first, then down. Without the blade the hand is out of sight at 11, and comes up for the seed more slowly from there
                if(Flow){H.At.P[0]-=Back;H.At.P[2]-=Down;}else{Goal.X-=Back;Goal.Z-=Down;}
                H.Now=Blend(H.From,Goal,Ease(H.Fade,0,1));
                if(H.Direct){H.Now.X=Goal.X;H.Now.Y=Goal.Y;H.Now.Z=Goal.Z;H.Now.Pitch=Goal.Pitch;H.Now.Yaw=Goal.Yaw;H.Now.Roll=Goal.Roll;}
                // Fingers take longer than the arm to close, and longer still to open. The left hand's fast actions don't wait for them.
                const bool Slow=!Busy||Action==Seed||Action==Reach;
                const bool Kept=Sword&&Swap>=0&&Swap<Dipped; // the fingers stay round the handle until it is out of sight
                const double Takes=!Slow?Cross:Goal.Fist<H.From.Fist||(H.Direct&&!Flow)?.38:Flow?.36:.26;
                if(Kept)H.Grip=0;
                else H.Grip=Snap?1:Clamp(H.Grip+Dt/Takes,0,1);
                H.Now.Fist=Kept?1:Mix(H.From.Fist,Goal.Fist,Ease(H.Grip,0,1));
                // A fist that turns back half way takes the thumb's swing in or out over .08 s, not in one frame.
                const double Shuts=Goal.Fist>H.From.Fist?1:0;
                H.Shutting=Snap||H.From.Fist<=0||H.From.Fist>=1?Shuts:H.Shutting+Clamp(Shuts-H.Shutting,-Dt/.08,Dt/.08);
                H.Now.Shutting=H.Shutting;H.Now.Hilt=Sword?1:0;
                // Kept up to date in either set, so that changing over never makes a finger jump further than the two sets differ.
                const FArm Body=Sway(I==1);
                // A cord is late by about FTendon::Late, so it is pulled that much sooner: the clip underneath changes over at the same time.
                const double Pull=Kept?1:Mix(H.From.Fist,Goal.Fist,Ease(Clamp(H.Grip+FTendon::Late/Takes,0,1),0,1));
                double Alone[5]={};
                if(I==0)Stood=Go<.05&&!Busy&&!Running&&Lively?Stood+Dt:0;
                for(int D=0;D<5;++D)Alone[D]=Busy?(Action==Reach?FTendon::Grasping(D,Age):0):I==0?FTendon::Rolling(D,Stood):0;
                Cord[I].Step(Dt,H.Now.Fist,Pull,H.Now.Finger,(H.Glide.Awake?H.Glide.Was.P[0]:H.Now.X)+Body.X,(H.Glide.Awake?H.Glide.Was.P[2]:H.Now.Z)+Body.Z+.7*Body.Pitch,Snap||Kept,Lively?1:0,I?220:200,Alone);
            }
        }
    };
    // There is one player. The camera steps this and the hands read it.
    inline FView& Player(){static FView V;return V;}
}

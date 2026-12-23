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
    constexpr double Stride=1.36;  // m walked for each footstep, the same as the step sound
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
        double Ground=0;          // m, height underfoot
        bool Still=false;         // Head movement: Still in the settings
        double Room[2]={9,9};     // m from the eye to the nearest thing the left and the right hand would go into
    };
    struct FEye{double Right=0,Up=0,Pitch=0,Yaw=0,Roll=0,Fov=0;};
    // One arm, moved as a whole about its wrist: rolled along its own forearm, then pitched and yawed, then shifted. For Sway the roll is about the view line. Curl closes the fingers, in degrees at the middle joint.
    // Straight is the share of the wrist's bend taken out by swinging the forearm. The hand and what it holds stay where they are.
    // Fist is the share of the closed fist below, which replaces the clip's own fingers instead of adding to them.
    struct FArm{double X=0,Y=0,Z=0,Pitch=0,Yaw=0,Roll=0,Curl=0,Straight=0,Fist=0;};

    enum EAction{Rest,Walk,Run,ListenOpen,ListenWait,ListenRelease,Seed,BellRest,Still,Toll,Slip,Examine,Reach,Actions};
    static constexpr double Root[3]={2,0,-20}; // cm, where the shoulders hang: Sway turns about this point
    constexpr double Cross=.18; // s, one arm crossing from one clip to the next
    // How the curl is shared out: about each finger's own width, and for the thumb also about the palm's normal, mirrored by hand.
    struct FBend{double Flex=0,Turn=0;};
    inline FBend Bend(int Digit,int Joint) // 0 thumb, 1 index to 4 little finger; joint 0 is the knuckle
    {
        static constexpr double Thumb[3][2]={{.3,.5},{.05,.12},{.5,.35}},Joints[3]={.8,1,.6},Digits[5]={0,1.15,1,.95,.88};
        if(Digit==0)return {Thumb[Joint][0],Thumb[Joint][1]};
        return {Joints[Joint]*Digits[Digit],0};
    }
    // A closed fist, in degrees from the open bind hand. Fitted on the skin of the Thenar hands by Tools/fit_fist.py: the fingers
    // lie side by side with their tips on the palm, and the thumb forward along the index, its tip turned in towards the middle finger.
    // Flex is about the finger's own width, Lean about the hand's length, Turn about the palm's normal, both mirrored by hand.
    struct FJointPose{double Flex=0,Turn=0,Lean=0;};
    inline FJointPose Fist(int Digit,int Joint)
    {
        static constexpr double Pose[5][3][3]=
        {
            {{-5,-7,-75},{14,7,0},{13,12,0}},
            {{83,0,-17},{111,0,1},{36,0,0}},
            {{85,0,-11},{115,0,2},{56,0,0}},
            {{84,0,-1},{113,0,4},{50,0,0}},
            {{75,0,11},{108,0,-1},{45,0,0}},
        };
        const double* P=Pose[Digit][Joint];
        return {P[0],P[1],P[2]};
    }
    // The little finger closes first and the thumb last, so that it folds over the others and not through them.
    inline double Closing(int Digit,double Share){return Digit==0?Ease(Share,.4,1):Ease(Share,.08*(4-Digit),.56+.08*(4-Digit));}
    // How far a hand is lowered out of the way of a wall. Drawn at HandScale, a hand reaches some 16 cm from the eye, and trim and
    // posts stand up to 20 cm out from where the map says the wall begins.
    inline double Tucked(double Room){return 1-Ease(Room,.08,.26);}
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
    //                                X     Y     Z   Pitch  Yaw  Roll  Curl Straight Fist
    static constexpr FArm Away   { -2.,  4.,  -9.,  -30.,   0.,  -70.,  40., .65}; // under the picture, only before the hands first come up
    static constexpr FArm RestR {-12.3,-9.8, 13.5, -35.5,-59.5, -130.,  72., .65, 1.};
    static constexpr FArm RestL  {-4.6,  0.,  8.5,    8.,  22.,   95.,  14., .65};
    static constexpr FArm Sprint { -1.,  0.,  4.5,   -4.,   4.,  -96.,  62., .65, 1.}; // fists, driven by the dash clip
    inline FArm Blend(const FArm& A,const FArm& B,double K)
    {
        return {Mix(A.X,B.X,K),Mix(A.Y,B.Y,K),Mix(A.Z,B.Z,K),Mix(A.Pitch,B.Pitch,K),Mix(A.Yaw,B.Yaw,K),Mix(A.Roll,B.Roll,K),Mix(A.Curl,B.Curl,K),Mix(A.Straight,B.Straight,K),Mix(A.Fist,B.Fist,K)};
    }
    inline FArm Side(FArm A,bool Right){if(!Right){A.Y=-A.Y;A.Yaw=-A.Yaw;A.Roll=-A.Roll;}return A;}
    inline FArm Free(double Up,double Rush,bool Right){return Blend(Blend(Side(Away,Right),Right?RestR:RestL,Up),Side(Sprint,Right),Rush);}
    // What an action's own clip is moved by, already for the arm that performs it.
    inline FArm Frame(int Action,double T,double End)
    {
        const double In=Ease(T,0,.13),Out=Ease(End-T,0,.2),Hold=In<Out?In:Out;
        switch(Action)
        {
        case Seed:return {0,0,0,0,0,0,0,.45*Hold}; // the clip folds the right wrist 40 degrees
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

    struct FView
    {
        FWalk In;
        double Clock=0,Go=0,Rush=0;      // seconds; how far into a walk and into a run, 0 to 1
        double TurnRate=0,NodRate=0,Climb=0;
        FSpring Pace,Sprinting,Turn,Nod,Lean,Push,Drop,Kick,Roll,Up,Tuck[2];
        double Quick=0;                  // the walking speed a moment ago, m/s
        int Action=Rest;double Age=0,End=1;
        FEye Eye;
        bool Woken=false;

        // Once a frame, before the eye is placed.
        const FEye& Step(const FWalk& Now)
        {
            const double Dt=Clamp(Now.Dt,0,.1);
            double Swing=Now.Yaw-In.Yaw;Swing-=360*std::floor((Swing+180)/360);
            const double Tip=Now.Pitch-In.Pitch,Rise=Now.Ground-In.Ground;
            // A door, a tram or a cut moves the eye at once. It is not a turn of the head.
            const bool Cut=!Woken||std::fabs(Swing)>75||std::fabs(Tip)>60||std::fabs(Rise)>1||Now.Dt>.5;
            In=Now;Woken=true;
            if(Dt<1e-6)return Eye;
            Clock+=Dt;
            const double Speed=std::sqrt(Now.Ahead*Now.Ahead+Now.Right*Now.Right);
            TurnRate=Cut?0:Clamp(Swing/Dt,-420,420);NodRate=Cut?0:Clamp(Tip/Dt,-300,300);Climb=Cut?0:Clamp(Rise/Dt,-4,4);
            Go=Clamp(Pace.Step(Ease(Speed,.15,1.6),9,.95,Dt),0,1);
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
            Up.Step(1,11,.78,Dt); // up from the first moment, and they stay
            for(int I=0;I<2;++I)Tuck[I].Step(Tucked(Now.Room[I]),13,.95,Dt);
            Eye={};
            if(Now.Still)return Eye;
            // The eye is lowest as the foot lands, on the step sound, and passes over each foot in turn.
            const double Foot=2*Pi*Now.Walked/Stride;
            Eye.Up=-Mix(1.3,2.3,Rush)*Go*std::cos(Foot)-.55*Drop.X;
            Eye.Right=Mix(.8,1.4,Rush)*Go*std::sin(Foot*.5);
            Eye.Pitch=-Mix(.10,.28,Rush)*Go*std::cos(Foot-.6)-.28*Push.X+1.5*Kick.X;
            Eye.Yaw=.12*Go*std::sin(Foot*.5-.5);
            Eye.Roll=Mix(.12,.38,Rush)*Go*std::sin(Foot*.5)+.24*Lean.X+1.6*Roll.X;
            Eye.Fov=4*Rush+3*Kick.X;
            return Eye;
        }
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
            FArm A;
            if(!In.Still)
            {
                if(Action==Seed)Right=false;
                const double Breath=2*Pi*Clock*.24+(Right?.5:0),Foot=2*Pi*In.Walked/Stride;
                A.Yaw=Turn.X;A.Pitch=Nod.X;A.Roll=.55*Lean.X-.5*Turn.X;
                A.X=-.35*Push.X-.35*Go-.8*Kick.X+.12*std::sin(Breath-.6);
                A.Y=-.28*Lean.X+Mix(.7,.8,Rush)*Go*std::sin(Foot*.5-.7);
                A.Z=.55*Drop.X+Mix(.6,.7,Rush)*Go*std::cos(Foot-.9)+.22*(1-.6*Go)*std::sin(Breath);
            }
            // Looking down at the street or up at the roofs draws the arms in, so that no shoulder shows.
            const double Down=Ease(-In.Pitch,38,80),High=Ease(In.Pitch,35,80);
            A.X-=2*Down;A.Z-=4.6*Down+2.5*High;
            return A;
        }
        // Where each arm is held, turned about its wrist: 0 left, 1 right. Once a frame, after Play.
        // Running says that the free arms play the dash clip. The pose crosses over with the clip, or the hand would jump.
        struct FHold{FArm Now,From;int What=-2;double Fade=1;};
        FHold Hold[2];
        void Hands(double Dt,bool Snap=false,bool Running=false)
        {
            for(int I=0;I<2;++I)
            {
                FHold& H=Hold[I];
                const bool Busy=Owns(Action,I==1);
                const int What=Busy?Action:Running?-3:-1;
                if(What!=H.What){H.Fade=H.What==-2?1:0;H.From=H.Now;H.What=What;}
                H.Fade=Snap?1:Clamp(H.Fade+Dt/Cross,0,1);
                FArm Goal=Busy?Frame(Action,Age,End):Free(Up.X,Running?1:0,I==1);
                if(!Busy){const double Low=Clamp(Tuck[I].X,0,1);Goal.X-=5*Low;Goal.Z-=15*Low;}
                H.Now=Blend(H.From,Goal,Ease(H.Fade,0,1));
            }
        }
    };
    // There is one player. The camera steps this and the hands read it.
    inline FView& Player(){static FView V;return V;}
}

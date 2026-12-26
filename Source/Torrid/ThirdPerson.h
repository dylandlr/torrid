#pragma once

// The playable third-person view: where the shoulder camera sits, and how the whole body holds a steam gun.
// Plain C++ with no engine types, so Tools/test_third_person.py can check it anywhere and the Blender
// previews are driven by this same code. ThirdPerson.cpp converts to Unreal axes at the edge.
//
// Body space in centimetres: X the character's right, Y ahead, Z up, right handed, origin on the floor.
// It is SteamPistol.h's eye space moved to the floor, so its grips and clip timing work here unchanged.
// The reasons for the numbers are in Docs/ThirdPerson.md.
#include "SteamPistol.h"
#include "ViewHands.h"
#include <initializer_list>
#include <memory>

namespace ThirdPerson
{
    using SteamGun::V;using SteamGun::Q;using SteamGun::M;
    using SteamGun::Dot;using SteamGun::Cross;using SteamGun::Size;using SteamGun::Unit;using SteamGun::About;using SteamGun::Pi;
    using ViewHands::Clamp;using ViewHands::Ease;using ViewHands::FSpring;
    constexpr int View=4;                  // RiggerView. 0 is first person, 1 to 3 are the older test cameras
    inline double Lerp(double A,double B,double K){return A+(B-A)*K;}
    inline V Lerp(const V& A,const V& B,double K){return A*(1-K)+B*K;}
    inline double Wrap(double Degrees){return Degrees-360*std::floor((Degrees+180)/360);}
    // Pitch up, yaw to the right. About(Z) turns left in this right-handed space, hence the sign.
    inline Q Facing(double Pitch,double Yaw){return Unit(About({0,0,1},-Yaw)*About({1,0,0},Pitch));}
    inline V Ahead(double Pitch,double Yaw){return Facing(Pitch,Yaw).Turn({0,1,0});}
    inline double PitchOf(const V& A){return std::atan2(A.Z,std::sqrt(A.X*A.X+A.Y*A.Y))*180/Pi;}
    inline double YawOf(const V& A){return std::atan2(A.X,A.Y)*180/Pi;}

    // ---- Camera ----
    struct FFrame{double Side,Back,Up,Fov;};           // cm to the right of the eye line, behind and above it; degrees off the player's own lens
    static constexpr FFrame Stroll{34,205,8,0},Braced{46,122,3,-8};
    constexpr double Skin=16;                          // cm the camera keeps from a wall
    constexpr double Girth=12;                         // cm to each side of the camera that must be clear too
    constexpr double Roomy=105;                        // cm of boom. With less, look for a better shoulder
    constexpr double Crown=26;                         // cm higher when the camera is right behind the head
    constexpr double Lost=40,Found=72;                 // cm of boom. Shorter than Lost the head fills the picture: first person until there is Found again
    constexpr double Near=260,Far=3000,Plain=1200;     // cm. Where the crosshair and the line of fire may meet, and where they do with nothing to aim at

    struct FLook
    {
        double Dt=0;
        V Eye;                                         // the player's own eye, the start of the line of fire. World cm in these axes
        double Pitch=0,Yaw=0;
        double Floor=0,Ceiling=1e9;                    // heights the camera must stay between
        bool Gun=false;
        double Rush=0;                                 // 0 walking, 1 running
        double Depth=Plain;                            // cm along the line of fire to what is being aimed at
        bool Still=false,Cut=false;                    // Head movement: Still. Cut: a door or a teleport, so nothing glides
    };
    struct FShot{V At;double Pitch=0,Yaw=0,Fov=0,Boom=0;bool Close=false;};

    struct FCamera
    {
        FSpring Side,Back,Up,Lens,Trail[2],Height;     // Trail: the camera is left behind by a start and catches up at a stop
        double Meet=1/Plain,Free=1e9,FreeSide=1e9;
        V Last;bool Woken=false,Close=false;
        // Room(From,Step,Most,Posts) tells how far, in cm, a point can go from From along the flat unit vector Step, up to Most.
        // Without Posts, street posts are air. The camera looks for a shoulder clear of them, but one never pulls it in: walking past
        // a post would otherwise throw the camera into the character's head and out again.
        template<class FRoom> FShot Step(const FLook& L,FRoom&& Room)
        {
            const double Dt=Clamp(L.Dt,0,.1);
            const FFrame& To=L.Gun?Braced:Stroll;
            const bool Snap=!Woken||L.Cut||Size(L.Eye-Last)>200;
            if(Snap)
            {
                Side={To.Side,0};Back={To.Back,0};Up={To.Up,0};Lens={To.Fov,0};Trail[0]=Trail[1]={};Height={L.Eye.Z,0};
                Free=FreeSide=1e9;Meet=1/Clamp(L.Depth,Near,Far);Last=L.Eye;Woken=true;
            }
            else if(Dt>0)
            {
                Side.Step(To.Side,9,.9,Dt);Back.Step(To.Back,9,.9,Dt);Up.Step(To.Up,9,.9,Dt);Lens.Step(To.Fov+3*L.Rush,8,.95,Dt);
                const V Pace=(L.Eye-Last)*(1/Dt);
                Trail[0].Step(L.Still?0:Clamp(-.03*Pace.X,-18,18),10,.85,Dt);
                Trail[1].Step(L.Still?0:Clamp(-.03*Pace.Y,-18,18),10,.85,Dt);
                Height.Step(L.Eye.Z,16,.98,Dt);        // a kerb is a step for the feet and a slope for the camera
                // Shared out evenly in angle, so the picture turns at one rate as the target nears.
                Meet+=(1/Clamp(L.Depth,Near,Far)-Meet)*(1-std::exp(-7*Dt));
                Last=L.Eye;
            }
            const V Dir=Ahead(L.Pitch,L.Yaw),Flat=Ahead(0,L.Yaw),Right{Flat.Y,-Flat.X,0};
            V Neck{L.Eye.X,L.Eye.Y,Height.X};
            // The glide first, held to where the air is clear, then out to the shoulder, then back along the view.
            V Glide{Trail[0].X,Trail[1].X,0};
            const double Slide=Size(Glide);
            if(Slide>.01)Neck=Neck+Glide*(Clamp(Room(Neck,Glide*(1/Slide),Slide+Skin,false)-Skin,0,Slide)/Slide);
            const double Level=std::sqrt(Dir.X*Dir.X+Dir.Y*Dir.Y);
            // Behind the head the camera looks over it.
            auto Over=[&](double Across){return Neck+Right*Across+V{0,0,Up.X+Crown*(1-std::fmin(1.,std::fabs(Across)/Side.X))};};
            auto Clear=[&](const V& From,bool Posts)
            {
                double Span=Back.X;
                // The picture has width, so a wall met at a slant must clear both edges of it.
                if(Level>.02)for(double Edge:{0.,-Girth,Girth})
                    Span=std::fmin(Span,std::fmax(0.,Room(From+Right*Edge,V{-Flat.X,-Flat.Y,0},Span*Level+Skin,Posts)-(Edge==0?Skin:0))/Level);
                // Looking up lowers the camera to the street, looking down lifts it to the ceiling.
                if(Dir.Z>.02)Span=std::fmin(Span,std::fmax(0.,From.Z-L.Floor-22)/Dir.Z);
                if(Dir.Z<-.02)Span=std::fmin(Span,std::fmax(0.,L.Ceiling-14-From.Z)/-Dir.Z);
                return Span;
            };
            const double Open=Clamp(Room(Neck,Right,Side.X+Skin,false)-Skin,0,Side.X);
            // Walking along a wall on the right leaves no room behind that shoulder. Then over the head, or over the other one.
            double Want=Open,Best=Clear(Over(Open),true);
            if(Best<Roomy&&Best<Back.X-1)
            {
                const double Left=-Clamp(Room(Neck,Right*-1,Side.X+Skin,false)-Skin,0,Side.X);
                for(double Try:{0.,Left})if(const double Span=Clear(Over(Try),true);Best<Roomy&&Span>Best+15){Best=Span;Want=Try;}
            }
            FreeSide=std::fmin(Open,FreeSide>1e8?Want:FreeSide+(Want-FreeSide)*(1-std::exp(-6*Dt)));
            const V Shoulder=Over(FreeSide);
            const double Span=Clear(Shoulder,false);
            // In at once, so a wall is never seen from inside. Out gently.
            Free=Span<Free?Span:Free+(Span-Free)*(1-std::exp(-4*Dt));
            Close=Close?Free<Found:Free<Lost;
            FShot S;S.Boom=Free;S.Close=Close;
            S.At=Shoulder-Dir*Free;
            // Aimed at where the line of fire will be when it meets the target, so the crosshair tells the truth.
            const V To3=L.Eye+Dir*(1/Meet)-S.At;
            S.Pitch=PitchOf(To3);S.Yaw=YawOf(To3);S.Fov=Lens.X;
            return S;
        }
    };

    // Someone the camera would look through or whose head would fill the picture: an upright cylinder, in world cm.
    struct FBody{V Foot;double Top=0,Girth=0;};
    constexpr double Veil=35;                          // cm between the camera and someone's side. Any nearer and they are not drawn
    // Whether to leave them out. Middle is the character's chest, Dir the way the camera looks. Was: they are out already, so
    // they come back a little later than they went and do not flicker.
    inline bool InTheWay(const FBody& B,const V& Camera,const V& Middle,const V& Dir,bool Was)
    {
        const double More=Was?14:0;
        const V Axis{B.Foot.X-Camera.X,B.Foot.Y-Camera.Y,0};
        if(Camera.Z<B.Top+22+More&&Camera.Z>B.Foot.Z-22-More&&Size(Axis)<B.Girth+Veil+More)return true;
        // Between the camera and the character, or in front of the crosshair before the character's own distance.
        const V Body=Middle-Camera;
        for(const V& Line:{Body,Dir*std::fmax(0.,Dot(Body,Dir))})
        {
            const double Long=Line.X*Line.X+Line.Y*Line.Y;
            if(Long<1)continue;
            const double T=(Axis.X*Line.X+Axis.Y*Line.Y)/Long;
            if(T<0||T>(Was?.85:.75))continue;           // beside the character they are company, not in the way
            const double Miss=Size(V{Axis.X-Line.X*T,Axis.Y-Line.Y*T,0}),High=Camera.Z+Line.Z*T;
            if(Miss<B.Girth+More&&High<B.Top+8+More&&High>B.Foot.Z-More)return true;
        }
        return false;
    }
    // A shot flies from the first-person muzzle, straight to what the crosshair marks. How much of the way over to this view's
    // muzzle its streak is drawn, after so many cm of flight. A straight fade keeps the streak straight.
    inline double Join(double Flown){return Clamp(1-Flown/Plain,0,1);}
    // Which way the hips face: the walk clip only goes ahead and back, so the hips follow the feet and the spine
    // turns the rest of the way to the aim. No further than a waist turns. All in degrees, to the right.
    constexpr double Waist=48;
    inline double Hips(double Sight,double Travel){return Sight+Clamp(Wrap(Travel-Sight),-Waist,Waist);}

    // ---- Holding a gun ----
    // How the left hand pinches the Black Lacquer's clip here. First person brings that hand up from the lower left with the palm turned
    // over, which on a whole arm would twist the forearm half way round. This is the fit from before that change, on the same clip.
    namespace Magazine
    {
        static const M PinchHand={{0.262422,0.575593,0.200538,0.748073},{36.751,-19.397,-32.12}};
        static const M PinchFingers[]={
            {{0,0,0,1},{0,0,0}},
            {{0.590167,0.237195,-0.0940403,0.765897},{-9.8796,-6.0202,-77.186}},
            {{0.735175,0.253963,-0.108011,0.619156},{-17.9,12.808,-93.017}},
            {{0.885429,0.25892,-0.119754,0.366927},{-27.056,48.684,-98.691}},
            {{0,0,0,1},{0,0,0}},
            {{0.701755,-0.0325278,0.0867314,0.70637},{9.6036,2.6114,-76.725}},
            {{0.821367,-0.00538013,0.101396,0.56129},{10.874,22.773,-88.196}},
            {{0.966289,0.0474913,0.119091,0.223266},{6.5964,68.678,-85.636}},
            {{0.0170863,-0.00134353,0,0.999853},{-0.10593,-1.3472,-1.1638}},
            {{0.498836,-0.0420771,-0.0247955,0.865319},{-4.02,-15.593,-54.211}},
            {{0.89348,-0.103599,-0.0287708,0.436043},{1.0639,34.716,-95.448}},
            {{0.97836,-0.121352,-0.0271217,0.165379},{6.0821,67.232,-88.017}},
            {{0.0338784,-0.00838047,0,0.999391},{-0.65264,-2.6383,-2.1713}},
            {{0.493198,-0.148254,-0.00088992,0.857191},{-5.0997,-16.661,-50.702}},
            {{0.793482,-0.240091,-0.00148514,0.559232},{3.3016,11.434,-86.08}},
            {{0.904815,-0.274376,-0.00171366,0.325613},{11.56,38.667,-90.551}},
            {{0.251622,-0.0834344,-0.353656,0.897024},{-38.316,-16.114,-23.46}},
            {{0.348693,-0.0179738,-0.563388,0.748788},{-58.87,-6.1093,-36.163}},
            {{0.390707,-0.011936,-0.598854,0.698984},{-63.217,-1.4341,-41.296}},
        };
    }
    // Shoulder height and the attitude of the gun about it. Only the holds differ from first person: at arm's length there, where a
    // player sees it, and further out here, where the whole arm shows. Timing, kick and reload are the gun's own.
    constexpr double Chest=141;
    inline SteamGun::FGun Outside(int Weapon)
    {
        SteamGun::FGun G=SteamGun::Kit(Weapon);
        if(Weapon==SteamGun::RotarySlot){G.Hold={{24,61,-3},0,0,2};G.Lean={{7,52.9,-3.2},13,18,12};}
        else
        {
            G.Hold={{25,69.5,4},0,0,2};G.Lean={{6.9,43.6,-3.1},30,22.6,10.7};
            std::construct_at(&G.Pinch,SteamGun::FHands{Magazine::PinchHand,Magazine::PinchFingers}); // it holds a reference, so it cannot be assigned
        }
        return G;
    }
    // From the shoulder line to the body: turned to the aim. Pitch and Yaw are the aim's, Yaw against the way the hips face.
    inline M Aim(double Pitch,double Yaw){return {Facing(Clamp(Pitch,-62,62),Yaw),{0,0,Chest}};}
    // Running carries the muzzle down and across the chest until the next shot.
    inline M Carry(double K){return SteamGun::Mix(M{},SteamGun::Pivot(Unit(About({0,0,1},24)*About({1,0,0},-34)),V{10,14,-4}),K);}

    // How far each part of the spine turns towards the aim, as a share, and how much it leans back from a shot.
    struct FSpine{double Spine,Chest,Neck,Head;};
    static constexpr FSpine Turn{.34,.48,.09,.09},Tip{.16,.24,.2,.25};
    constexpr double Wrist=32;             // degrees. The most the left wrist bends
    constexpr double Hung=35,Share=.22,Highest=22,Protract=11; // degrees the arm lifts before its collarbone does, the share it then adds, its most, and how far it comes ahead
    constexpr double Blade=-14;            // degrees. The gun shoulder comes forward, and the head turns back by as much

    // One arm of the body rig at rest, in body space: the arm, then five digits from thumb to little finger.
    struct FLimb
    {
        V Shoulder,Elbow,Wrist,Joint[5][3],Tip[5];
    };
    // The hand the grips were fitted on, at rest: SteamGun::Bind and Capstan::Joints. Joints run index to little finger in fours, then the thumb.
    inline V Fitted(int I,bool Right){V P=SteamGun::Capstan::Joints_L[I];if(Right)P.X=-P.X;return P;}
    inline int Row(int Digit,int Joint){return Digit?4*(Digit-1)+1+Joint:16+Joint;}
    inline Q Palm(const V& Root,const V& Index,const V& Middle,const V& Little){return SteamGun::Basis(Middle-Root,Index-Little);}
    // Takes the body's resting hand onto the fitted hand's rest: same wrist, same palm.
    inline M Match(const FLimb& L,bool Right)
    {
        const V W=(Right?SteamGun::Bind_R:SteamGun::Bind_L)[2];
        const Q A=Palm(L.Wrist,L.Joint[1][0],L.Joint[2][0],L.Joint[4][0]),B=Palm(W,Fitted(Row(1,0),Right),Fitted(Row(2,0),Right),Fitted(Row(4,0),Right));
        const Q R=Unit(B*A.Back());
        return {R,W-R.Turn(L.Wrist)};
    }
    // Shortest turn that takes one direction onto another.
    inline Q Between(const V& From,const V& To)
    {
        const V A=Unit(From),B=Unit(To),N=Cross(A,B);const double D=Dot(A,B);
        if(D<-.9999){const V S=std::fabs(A.X)<.8?V{1,0,0}:V{0,1,0};const V T=Unit(Cross(A,S));return {T.X,T.Y,T.Z,0};}
        return Unit(Q{N.X,N.Y,N.Z,1+D});
    }
    // How each finger bone turns with the palm held still, in the body's resting space. Every phalanx points where the fitted one points.
    inline void Fingers(const FLimb& L,bool Right,const M (&Moves)[SteamGun::FingerCount],Q (&Out)[5][3])
    {
        const Q Map=Match(L,Right).R;
        for(int D=0;D<5;++D)for(int J=0;J<3;++J)
        {
            const int I=Row(D,J);
            const V Bone=(J<2?L.Joint[D][J+1]:L.Tip[D])-L.Joint[D][J];
            const V Was=Fitted(J<2?I+1:I,Right)-Fitted(J<2?I:I-1,Right); // the last bone runs on from the one before
            Out[D][J]=Unit(Map.Back()*Moves[I].R*Between(Map.Turn(Bone),Was)*Map);
        }
    }

    // ---- A blade in the hand that has no gun ----
    // The first person's own grip (ViewHands::Hilt): the same bend at every joint, in the fitted hand's space. Right hand only.
    inline void Grasp(M (&Out)[SteamGun::FingerCount])
    {
        for(M& One:Out)One={};
        for(int D=0;D<5;++D)
        {
            const V Long=Fitted(Row(D,1),true)-Fitted(Row(D,0),true),Hinge=D?Unit(V{Long.Y,-Long.X,0}):V{1,0,0};
            M Now;
            for(int J=0;J<3;++J)
            {
                const auto P=ViewHands::Hilt(D,J);
                Now=Now*SteamGun::Pivot(Unit(About({0,0,1},P.Turn)*About({0,1,0},P.Lean)*About(Hinge,P.Flex)),Fitted(Row(D,J),true));
                Out[Row(D,J)]=Now;
            }
        }
    }
    // The model lies along Y with its back up and its origin on the guard, Grip cm in front of the middle of the handle. This lays it in the
    // body's resting right hand.
    inline M Hilted(const FLimb& L,double Grip)
    {
        auto To=[](const double(&A)[3]){return V{A[1],A[0],A[2]};}; // ahead, right, up
        const V Along=Unit(To(ViewHands::HiltAlong)),Back=To(ViewHands::HiltBack);
        const Q Lie=Unit(SteamGun::Basis(Along,Back)*SteamGun::Basis({0,1,0},{0,0,1}).Back());
        return Match(L,true).Back()*M{Lie,SteamGun::Bind_R[2]+To(ViewHands::HiltAt)+Along*Grip};
    }

    // The collarbone goes along when an arm is raised or reaches ahead, or the shoulder folds under its plate. To is the way from the
    // shoulder to the wrist, in the chest's own space.
    inline Q Collarbone(const V& To,bool Right)
    {
        const double Raised=std::acos(Clamp(-To.Z,-1,1))*180/Pi,Way=Right?1:-1;
        return Unit(About({0,0,1},Way*Protract*Clamp(To.Y,0,1))*About({0,1,0},-Way*Clamp((Raised-Hung)*Share,0,Highest)));
    }
    struct FReach{Q Upper,Lower,Hand;V Elbow,Wrist;double Bent=0,Fold=0,Short=0;}; // turns away from rest, body space; degrees at the wrist and at the elbow; cm the arm fell short
    // Shoulder stays where the spine put it. Hand is where the resting hand must go.
    inline FReach Reach(const FLimb& L,const V& Shoulder,const M& Hand,bool Right)
    {
        FReach R;R.Hand=Hand.R;
        const double A=Size(L.Elbow-L.Shoulder),B=Size(L.Wrist-L.Elbow),Most=(A+B)*.992,Least=std::fabs(A-B)+4;
        const V Want=Hand.At(L.Wrist);
        V D=Want-Shoulder;const double Was=Size(D),Long=Clamp(Was,Least,Most);
        R.Short=Was>Most?Was-Most:0;
        D=Unit(D);R.Wrist=Shoulder+D*Long;
        const double C=(A*A+Long*Long-B*B)/(2*A*Long);
        // The elbow hangs down and out, and swings to keep the forearm in line with the hand.
        const V Line=Unit(Hand.R.Turn(L.Wrist-L.Elbow));
        V Hang=Unit(V{Right?.3:-.3,-.2,-1});Hang=Hang-D*Dot(Hang,D);
        V Kind=R.Wrist-Line*B-Shoulder;Kind=Kind-D*Dot(Kind,D);
        V Pole=Unit(Unit(Hang)*.55+Kind*(1/(6+Size(Kind))));
        Pole=Unit(Pole-D*Dot(Pole,D));
        R.Elbow=Shoulder+D*(A*C)+Pole*(A*std::sqrt(C*C<1?1-C*C:0));
        const V Along=Unit(R.Wrist-R.Elbow);
        R.Bent=std::atan2(Size(Cross(Along,Line)),Dot(Along,Line))*180/Pi;
        const V Hinge=Cross(R.Elbow-Shoulder,R.Wrist-R.Elbow);
        R.Fold=std::atan2(Size(Hinge),Dot(R.Elbow-Shoulder,R.Wrist-R.Elbow))*180/Pi;
        // At rest the arm hangs nearly straight and has no hinge of its own. An elbow folds the forearm ahead.
        const V Rest{1,0,0};
        auto Bone=[&](const V& P0,const V& P1,const V& Q0,const V& Q1)
        {return Unit(SteamGun::Basis(Q1-Q0,Hinge)*SteamGun::Basis(P1-P0,Rest).Back());};
        R.Upper=Bone(L.Shoulder,L.Elbow,Shoulder,R.Elbow);
        R.Lower=Bone(L.Elbow,L.Wrist,R.Elbow,R.Wrist);
        return R;
    }

    // An arm whose bones have been resized after it was posed: the turns that take its wrist to To again, the upper arm's about the shoulder
    // and the forearm's about the elbow, both from where they are. The elbow stays on its own side.
    struct FMend{Q Upper,Lower;V Elbow,Wrist;};
    inline FMend Mend(const V& Shoulder,const V& Elbow,const V& Root,const V& To)
    {
        const double A=Size(Elbow-Shoulder),B=Size(Root-Elbow);
        const V Way=To-Shoulder,D=Unit(Way);
        const double Long=Clamp(Size(Way),std::fabs(A-B)+.5,(A+B)*.9995),C=Clamp((A*A+Long*Long-B*B)/(2*A*Long),-1,1);
        V Pole=Elbow-Shoulder;Pole=Pole-D*Dot(Pole,D);
        if(Size(Pole)<.01){const V Down{0,0,-1};Pole=Down-D*Dot(Down,D);}
        FMend R;
        R.Elbow=Shoulder+D*(A*C)+Unit(Pole)*(A*std::sqrt(1-C*C));R.Wrist=Shoulder+D*Long;
        R.Upper=Between(Elbow-Shoulder,R.Elbow-Shoulder);
        R.Lower=Unit(Between(R.Upper.Turn(Root-Elbow),R.Wrist-R.Elbow)*R.Upper);
        return R;
    }

    // ---- Oakum's thicker hands ----
    // The holds were fitted on a thinner hand. The one made from the first-person hand, with a man's thickness, sinks up to 9 mm into the grips.
    // What each hold gives way then: the whole hand's turn (degrees) and place (cm), and how much further each joint closes. Fitted on that
    // skin at the size PlayerBuild.inl gives it, as it lies on the gun in Refit. Axes are the body's at rest. The blade needs none.
    struct FEase{double Turn[3],Move[3],Finger[4][4],Thumb[5];}; // a finger's three joints and its spread; the thumb's root about three axes, then two joints
    inline const FEase& Eased(int Weapon,bool Right)
    {
        static constexpr FEase Pistol[2]={
            {{.2,-.1,1},{.09,-.13,-.1},{{3.8,-.5,.3,2.2},{-5.8,-1.5,.1,.8},{1.5,-.3,.1,-1.2},{0,0,0,0}},{0,0,0,0,0}}, // on the clip
            {{0,-5.7,-1.5},{.16,-.62,-.03},{{2.6,3,.7,1.9},{1.4,1.9,.2,-2.3},{-.9,-2.1,-1.1,3.9},{-3.4,-5.3,-2.5,-1.2}},{-2.2,-3.4,-1.8,1.6,.4}}};
        static constexpr FEase Rotary[2]={
            {{-.6,-5.8,-1.1},{-.14,-.35,-.25},{{-1.7,1.2,.2,-.5},{-4.2,2.1,-.6,2.2},{.8,-3.3,-.1,1.8},{3.3,7.5,-.6,3}},{0,3.9,.1,-.1,-.1}}, // on the hopper
            {{-2.5,-1,-2.6},{.46,-.27,-.13},{{4,.8,.1,1.6},{-2.7,2.4,-.1,-4.6},{-2,-1.6,.1,.5},{-3.3,-2.6,-3.7,-1.5}},{3.5,-4.6,.2,.2,.1}}};
        return (Weapon==SteamGun::RotarySlot?Rotary:Pistol)[Right];
    }
    // Every joint's own turn, in the body's resting axes. K is how much of it.
    inline void Loosen(const FLimb& L,bool Right,const FEase& E,double K,Q (&Out)[5][3])
    {
        const V Flat=Cross(L.Joint[1][0]-L.Joint[4][0],L.Joint[2][0]-L.Wrist);
        auto Turned=[K](const V& By){const double A=Size(By);return A<1e-9?Q{0,0,0,1}:About(By,A*K);};
        for(int D=0;D<5;++D)for(int J=0;J<3;++J)
        {
            const V Along=Unit(L.Joint[D][J<2?J+1:2]-L.Joint[D][J<2?J:1]),Across=Unit(Cross(Along,Flat)),Hinge=Across*(Right?1:-1);
            const double Close=D?E.Finger[D-1][J]:E.Thumb[J?J+2:0];
            V By=Hinge*Close;
            if(!J)By=By+Cross(Across,Along)*(D?E.Finger[D-1][3]:E.Thumb[1]);
            if(!J&&!D)By=By+Along*E.Thumb[2];
            Out[D][J]=Turned(By);
        }
    }

    // Everything one frame of holding needs, told by whoever draws the gun.
    struct FHeld
    {
        int Weapon=0;
        double Load=0,Press=0;
        SteamGun::FKick Kick;
        M Rail;                            // how far the clip or the hopper has been carried from its seat, in the gun's frame
        M Raise,Worn;                      // being drawn or put away, and what its weight does in the hand: SteamMove.h
    };
    // The gun in body space. Yaw is the aim against the hips; Low is 1 at a run.
    inline M Gun(const FHeld& H,double Pitch,double Yaw,double Low)
    {
        const SteamGun::FGun G=Outside(H.Weapon);
        return Aim(Pitch,Yaw)*Carry(Low*(H.Load>0?0:1))*SteamGun::Gun(G,H.Load,H.Kick,H.Raise,H.Worn);
    }
    inline M RightHand(const FHeld& H,const M& Grip,const FLimb& L)
    {
        const auto G=Outside(H.Weapon);
        return Grip*SteamGun::Mix(G.Grip.Hand,G.Press.Hand,H.Press)*Match(L,true);
    }
    inline M LeftHand(const FHeld& H,const M& Grip,const FLimb& L)
    {return SteamGun::LeftHand(Outside(H.Weapon),Grip,H.Rail,H.Load)*Match(L,false);}
    // How much the left arm belongs to the reload and not to the walk.
    // It joins and leaves over nearly the whole reach, or a hand that hangs at the hip would snap to the gun.
    inline double LeftOwned(const FHeld& H){return H.Load<=0?0:Ease(SteamGun::Holding(Outside(H.Weapon),H.Load),0,.85);}
    inline void FingerMoves(const FHeld& H,bool Right,M (&Out)[SteamGun::FingerCount])
    {
        const auto G=Outside(H.Weapon);
        for(int I=0;I<SteamGun::FingerCount;++I)
            Out[I]=Right?SteamGun::Mix(G.Grip.Fingers[I],G.Press.Fingers[I],H.Press):SteamGun::LeftFinger(G,I,H.Load);
    }

    // ---- The whole body ----
    // Every bone's move away from its rest, in body space. This is what an animation leaves, whatever the axes of the bones.
    constexpr int Most=96;                 // bones
    struct FRig
    {
        int Count=0,Parent[Most]={};
        V Joint[Most];                     // where each bone turns, at rest
        int Spine=-1,Chest=-1,Neck=-1,Head=-1;
        struct FSide{int Upper=-1,Lower=-1,Hand=-1,Palm[4]={-1,-1,-1,-1},Digit[5][3]={};FLimb Limb;} Side[2]; // 0 left, 1 right: the character's own, not the mesh's names
        bool Within(int Bone,int Root)const{for(;Bone>=0;Bone=Parent[Bone])if(Bone==Root)return true;return false;}
        // Call once the indices and joints are filled.
        void Measure()
        {
            for(FSide& S:Side)
            {
                S.Limb.Shoulder=Joint[S.Upper];S.Limb.Elbow=Joint[S.Lower];S.Limb.Wrist=Joint[S.Hand];
                for(int D=0;D<5;++D)
                {
                    for(int J=0;J<3;++J)S.Limb.Joint[D][J]=Joint[S.Digit[D][J]];
                    S.Limb.Tip[D]=S.Limb.Joint[D][2]+(S.Limb.Joint[D][2]-S.Limb.Joint[D][1])*.85;
                }
            }
        }
    };
    struct FPose
    {
        const FRig& Rig;
        M* Move;
        V At(int I)const{return Move[I].At(Rig.Joint[I]);}
        // Turns a bone about its own joint and carries all that hangs from it.
        void Turn(int I,const Q& By)
        {
            const M Swing=SteamGun::Pivot(By,At(I));
            for(int J=I;J<Rig.Count;++J)if(Rig.Within(J,I))Move[J]=Swing*Move[J];
        }
        void Set(int I,const Q& To,double K=1){const Q Now=Move[I].R;Turn(I,Unit(SteamGun::Mix({Now,{}},{To,{}},K).R*Now.Back()));}
    };
    struct FResult{M Gun;double Bent[2]={},Fold[2]={},Roll[2]={},Short[2]={};};
    // Lays the hold over whatever the legs and the spine are doing. Pitch is the aim's, Yaw the aim against the hips, both degrees,
    // up and to the right. Low is 1 at a run, K how much of the hold is in: it fades in as the gun comes up. Glance is what a later layer
    // will still add to the head's turn.
    inline FResult Hold(const FRig& Rig,M* Move,const FHeld& H,double Pitch,double Yaw,double Low,double K,double Glance=0)
    {
        FPose P{Rig,Move};FResult R;
        Pitch=Clamp(Pitch,-62,62);Low*=H.Load>0?0:1;
        // The gun rides with the breath and the step, a little less than the chest does.
        V Bob=(P.At(Rig.Chest)-Rig.Joint[Rig.Chest])*.6;
        Bob={Clamp(Bob.X,-4,4),Clamp(Bob.Y,-4,8),Clamp(Bob.Z,-9,5)};
        const V Side=Facing(0,Yaw).Turn({1,0,0});
        const double Give=H.Kick.Rise*.35;
        auto Lean=[&](double Turned,double Tipped){return Unit(About(Side,Tipped)*About({0,0,1},-Turned));};
        P.Turn(Rig.Spine,Lean((Yaw+Blade)*Turn.Spine*K,(Pitch*Tip.Spine+Give*.4)*K));
        P.Turn(Rig.Chest,Lean((Yaw+Blade)*Turn.Chest*K,(Pitch*Tip.Chest+Give*.6)*K));
        // The eyes stay on the target whatever the shoulders do.
        const Q Look=Facing(Pitch*.72,Yaw-Glance);
        P.Set(Rig.Neck,Look,.45*K);P.Set(Rig.Head,Look,K);

        R.Gun=Gun(H,Pitch,Yaw,Low);R.Gun.T=R.Gun.T+Bob;
        for(int S=1;S>=0;--S)
        {
            const bool Right=S==1;
            const double Own=K*(Right?1:LeftOwned(H));
            if(Own<=0)continue;
            const auto& B=Rig.Side[S];
            M Goal=Right?RightHand(H,R.Gun,B.Limb):LeftHand(H,R.Gun,B.Limb);
            if(const int Collar=Rig.Parent[B.Upper];Collar>=0&&Collar!=Rig.Chest&&Rig.Within(Collar,Rig.Chest))
            {
                const Q Now=Move[Rig.Chest].R;
                P.Turn(Collar,SteamGun::Mix(M{},{Unit(Now*Collarbone(Unit(Now.Back().Turn(Goal.At(B.Limb.Wrist)-P.At(B.Upper))),Right)*Now.Back()),{}},Own).R);
            }
            const V Shoulder=P.At(B.Upper);
            if(Right)
            {
                // Out of reach, the gun comes to the hand. It never leaves the palm.
                const V Way=Goal.At(B.Limb.Wrist)-Shoulder;
                const double Full=(Size(B.Limb.Elbow-B.Limb.Shoulder)+Size(B.Limb.Wrist-B.Limb.Elbow))*.992;
                if(Size(Way)>Full){const V Back=Way*(Full/Size(Way)-1);R.Short[1]=Size(Back);R.Gun.T=R.Gun.T+Back;Goal.T=Goal.T+Back;}
            }
            FReach A=Reach(B.Limb,Shoulder,Goal,Right);
            if(!Right)
            {
                // The left hand may turn about what it pinches. First person hides how it carries the clip away; here it shows.
                const V Pinch=(SteamGun::LeftHand(Outside(H.Weapon),R.Gun,H.Rail,H.Load)*SteamGun::LeftFinger(Outside(H.Weapon),3,H.Load)).At(Fitted(3,false));
                for(int N=0;N<4&&A.Bent>Wrist;++N)
                {
                    const V Line=Goal.R.Turn(B.Limb.Wrist-B.Limb.Elbow);
                    Goal=SteamGun::Pivot(About(Unit(Cross(Line,A.Wrist-A.Elbow)),A.Bent-Wrist+1),Pinch)*Goal;
                    A=Reach(B.Limb,Shoulder,Goal,false);
                }
            }
            R.Bent[S]=A.Bent;R.Fold[S]=A.Fold;if(!Right)R.Short[0]=A.Short;
            // The forearm takes most of the wrist's roll, as the two bones in it do, and the cuff follows.
            const V Along=Unit(A.Wrist-A.Elbow);
            Q Left=Unit(A.Hand*A.Lower.Back());if(Left.W<0)Left={-Left.X,-Left.Y,-Left.Z,-Left.W};
            const double Roll=2*std::atan2(Dot({Left.X,Left.Y,Left.Z},Along),Left.W)*180/Pi;
            R.Roll[S]=Roll;
            P.Set(B.Upper,Unit(About(Unit(A.Elbow-Shoulder),Roll*.12)*A.Upper),Own);
            P.Set(B.Lower,Unit(About(Along,Roll*.55)*A.Lower),Own);P.Set(B.Hand,A.Hand,Own);
            M Bones[SteamGun::FingerCount];Q Curl[5][3];
            FingerMoves(H,Right,Bones);Fingers(B.Limb,Right,Bones,Curl);
            for(int I:B.Palm)if(I>=0)P.Set(I,Goal.R,Own);
            for(int D=0;D<5;++D)for(int J=0;J<3;++J)P.Set(B.Digit[D][J],Unit(Goal.R*Curl[D][J]),Own);
        }
        return R;
    }
    // The blade is held the other way round and leaves the fist behind the little finger, so a hanging arm points it backwards and a
    // back swing lifts it at the camera. The elbow and the wrist then bend until the tip hangs, or it would.
    constexpr double Hangs=22,Soft=9,Crook=30,Cock=16; // degrees the tip hangs at least, how softly that begins, and the most the elbow and the wrist give
    // Where the hand takes the blade and puts it back: in front of the belt on the left, where the body hides it from the camera behind.
    constexpr V Belt{-5,21,106};           // the wrist, body space at rest
    // Shut is how far the hand is closed, Tuck how near it is to the belt, both 0 to 1. Goes over whatever the arm is doing. Returns the blade.
    inline M Bear(const FRig& Rig,M* Move,double Shut,double Tuck,double Grip)
    {
        FPose P{Rig,Move};const auto& B=Rig.Side[1];const FLimb& L=B.Limb;
        const M Lies=Hilted(L,Grip);
        const V Points=(Move[B.Hand].R*Lies.R).Turn({0,1,0});
        // About the character's own right, whatever way the spine is turned.
        const double Over=std::asin(Clamp(Points.Z,-1,1))*180/Pi+Hangs,Need=Shut*(1-Tuck)*Clamp(.5*(Over+std::sqrt(Over*Over+4*Soft*Soft)),0,Crook+Cock);
        const double Elbow=Need*Crook/(Crook+Cock);
        P.Turn(B.Lower,About({1,0,0},Elbow));P.Turn(B.Hand,About({1,0,0},Need-Elbow));
        if(Tuck>0)
        {
            // Palm to the belly with the fingers to the left, so the blade points down.
            const Q Turned=Unit(SteamGun::Basis({-1,0,0},{0,0,1})*Palm(L.Wrist,L.Joint[1][0],L.Joint[2][0],L.Joint[4][0]).Back());
            const M Goal=Move[Rig.Spine]*M{Turned,Belt-Turned.Turn(L.Wrist)};
            const FReach A=Reach(L,P.At(B.Upper),Goal,true);
            P.Set(B.Upper,A.Upper,Tuck);P.Set(B.Lower,A.Lower,Tuck);P.Set(B.Hand,A.Hand,Tuck);
        }
        const Q Held=Move[B.Hand].R;
        M Bones[SteamGun::FingerCount];Q Curl[5][3];
        Grasp(Bones);Fingers(L,true,Bones,Curl);
        for(int I:B.Palm)if(I>=0)P.Set(I,Held,Shut);
        for(int D=0;D<5;++D)for(int J=0;J<3;++J)P.Set(B.Digit[D][J],Unit(Held*Curl[D][J]),Shut);
        return Move[B.Hand]*Lies;
    }
    // Puts the blade in the hand and takes it away again, out of the camera's sight. Now says at once.
    struct FSheath
    {
        static constexpr double In=.24,Out=.3; // seconds to the belt and back
        bool Has=false;double Way=0;           // the blade is in the hand; 0 the arm is its own, 1 at the belt
        void Step(bool Want,double Dt,bool Now)
        {
            if(Now){Has=Want;Way=0;return;}
            if(Want!=Has){Way=std::fmin(1,Way+Dt/In);if(Way>=1)Has=Want;}
            else Way=std::fmax(0,Way-Dt/Out);
        }
        double Tuck()const{return Ease(Way,0,1);}
        double Shut()const{return Has?1:Ease(Way,.4,1);}
        bool Idle()const{return !Has&&Way<=0;}
    };
}

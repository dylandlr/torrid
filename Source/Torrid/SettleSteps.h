#pragma once

#include <math.h>

// How Oakum sets off, stops and turns on the spot without his boots sliding (Docs/HumanMotion/Plan.md).
// A boot on the ground stays there. It leaves the ground only when the walk lifts it, or, once he has stopped, to be carried to
// where standing wants it, one boot at a time. Setting off starts the walk as one boot swings past the other, because that is
// how his feet stand. The body follows the game's position a little softly, so it leans into a start and settles into a stop.
// Plain arithmetic with no engine types: Tools/human_motion/settle_steps.py runs and scores this same file.
// World centimetres, X and Y level, Z up; angles in radians. Foot 0 lands at phase 0, foot 1 at .5. The point that is held is
// the ball of the foot, so the heel may roll over it. Each frame: Begin, then blend the pose at Phase, then Feet.
struct FSettleSteps
{
    static constexpr double Set=.74;               // phase of the leading boot when he sets off
    static constexpr double Flat=.10,Gone=.55;     // between these phases the ball of the walking boot is still
    static constexpr double Landed=.965;           // so late in the swing the heel is as good as down
    static constexpr double Near=16.,Spin=.49;     // how far off its standing place a boot may stay
    static constexpr double Close=11.,Wait=.12,Far=50.;     // once he has stood still so long, s, no boot stays farther off than this
    static constexpr double Over=12.;              // he may come to rest so far ahead of the game's position, over the boot in front
    static constexpr double Place=.36,Rise=5.;     // one placing step: seconds, height
    static constexpr double Slack=14.,Catch=.2,Heard=.3;     // a planted boot farther than this from where the walk wants it, cm, is brought there in so many seconds; until this phase it makes a sound of its own
    static constexpr double Beside=12.,Boot=26.,Aside=24.;     // a boot in the air passes the other this far to its own side, cm; how long a boot is; the most it goes round
    static constexpr double Trail=9.,Most=17.;     // the body closes on the game's position at this rate, 1/s; at most so far behind
    static constexpr double Ease=13.;              // the game's speed closes on the wanted speed at this rate (BoroughVisit.inl)
    static constexpr double Pi=3.14159265358979323846;

    struct V
    {
        double X=0.,Y=0.,Z=0.;
        V operator+(V O)const{return{X+O.X,Y+O.Y,Z+O.Z};}
        V operator-(V O)const{return{X-O.X,Y-O.Y,Z-O.Z};}
        V operator*(double S)const{return{X*S,Y*S,Z*S};}
        double Level()const{return sqrt(X*X+Y*Y);}
    };
    enum EFly{Ground,Walking,Placing,Catching};     // Catching: the path has turned away from a planted boot, and it steps after it
    struct FFoot
    {
        V Ball;double Yaw=0.;bool Down=true;       // the answer: where the ball goes, how the boot is turned, whether it bears weight
        bool Fell=false;                           // true for the one frame in which its step sound belongs
        double Last=0.;                            // its phase a frame ago
        EFly Fly=Ground;
        V From,Pace,To;                            // Walking: From is the gap to the walk that is closed on the way
        double Round=0.;                           // how far it is going round the other boot now, sideways
        double Since=0.,Time=0.,Lift=0.,YawFrom=0.,YawTo=0.;
    } Foot[2];
    V Body,Stand[2];                               // the body's place; the balls when standing: across, ahead
    double Phase=0.,Speed=0.,LastSpeed=0.,Yaw=0.;  // Speed: the body's own
    bool Going=false,Loose=false;                  // Loose: running or walking backwards, where only the gaps are closed
    V LastStep;                                    // the game's velocity a frame ago, cm/s
    V Rest;                                        // how far ahead of the game's position he comes to rest
    V End;                                         // where the body comes to rest if he stops now
    int LastFoot=1,Steady=0;double Quiet=0.;        // Quiet: how long he has stood on both boots
    bool Held=false,Reverse=false;                 // Held: a weapon is out, so the body stays on the game's position
    double Give=1.;                                // how much of the trailing is allowed now

    static double Clamp(double A){return A<0.?0.:A>1.?1.:A;}
    static double Smooth(double P){P=Clamp(P);return P*P*P*(10.+P*(-15.+6.*P));}
    static double Hump(double P){const double S=sin(Pi*Clamp(P));return S*S;}
    static double Part(double A){return A-floor(A);}
    static double Turned(double A){return A-2.*Pi*floor((A+Pi)/(2.*Pi));}
    double At(int I)const{return Part(Phase+.5*I);}
    static V Turn(double A,V P){const double C=cos(A),S=sin(A);return{C*P.X-S*P.Y,S*P.X+C*P.Y,P.Z};}
    V Home(int I)const{return End+Turn(Yaw,Stand[I]);}

    void Reset(V Where,double Facing)
    {
        Body=End=Where;Yaw=Facing;Speed=LastSpeed=0.;Going=Loose=false;Steady=0;Quiet=0.;Rest=LastStep=V();
        for(int I=0;I<2;++I){Foot[I]=FFoot();Foot[I].Ball=Home(I);Foot[I].Yaw=Yaw;}
    }
    // Where: the game's position. Length: of a stride now. Free: running or backwards; then Back turns the phase round.
    void Begin(double Dt,V Where,double Facing,double Length,bool Free,bool Back,V Was)
    {
        Dt=Dt>1.e-4?Dt:1.e-4;
        const V Step=Where-Was;const double Pace=Step.Level()/Dt;
        if(Going)Rest=Rest*exp(-Trail*Dt);
        const V Goal=Where+Rest*Give;
        V Lag=(Goal-Body)*exp(-Trail*Dt);
        Give=Held?(Give>4.*Dt?Give-4.*Dt:0.):(Give<1.-4.*Dt?Give+4.*Dt:1.);Reverse=Back;
        const double Limit=Most*Give;
        if(Lag.Level()>Limit)Lag=Lag*(Limit/Lag.Level());
        for(auto& F:Foot)F.Fell=false;
        Lag.Z=0.;const V Next=Goal-Lag;
        // On a kerb the game raises the body over a few frames. The boots' heights are kept against the body's.
        for(auto& F:Foot){const double Rose=Next.Z-Body.Z;F.Ball.Z+=Rose;F.From.Z+=F.Fly==Placing?Rose:0.;F.To.Z+=Rose;}
        Speed=(Next-Body).Level()/Dt;Body=Next;End=Goal+Step*(1./(Dt*Ease));End.Z=Where.Z;Yaw=Facing;
        // He is stopping as soon as the game's speed falls away, and going again when it rises or holds.
        const bool Before=Going;
        Steady=Pace>20.&&Pace>=.98*LastSpeed?Steady+1:0;
        // Slowing from a run to a walk is not stopping, and nor is turning a corner: the wanted velocity can be told from how the velocity changes.
        const double Closing=Ease*Dt<1.?Ease*Dt:1.,Want=(LastStep+(Step*(1./Dt)-LastStep)*(1./Closing)).Level();
        // A runner stops by running slower first: planted at full speed, a leg would be dragged past its reach.
        if(Pace<4.||(Pace<.93*LastSpeed&&Want<60.&&!(Loose&&Pace>200.)))Going=false;
        else if(Pace>8.&&(Pace>1.02*LastSpeed||Steady>2))Going=true;
        LastSpeed=Pace;LastStep=Step*(1./Dt);LastStep.Z=0.;
        if(Going&&!Before)Start();
        if(!Going&&Before)Stop(Length,Pace);
        if(Going&&Free!=Loose)
            for(auto& F:Foot)if(F.Fly!=Walking){F.Fly=Walking;F.Since=-1.;}
        Loose=Going&&Free;
        Phase=Part(Phase+Speed*Dt/Length*(Back?-1.:1.));
    }
    void Start()
    {
        const V Ahead=Turn(Yaw,{0.,1.,0.});double Back[2];int Lead=-1;
        for(int I=0;I<2;++I)
        {
            const V Gap=Foot[I].Ball-(Body+Turn(Yaw,Stand[I]));Back[I]=Gap.X*Ahead.X+Gap.Y*Ahead.Y;
            if(Lead<0&&Foot[I].Fly!=Ground)Lead=I;     // the boot in the air leads, else the one farther behind
        }
        const bool Up=Lead>=0;
        if(!Up)Lead=fabs(Back[0]-Back[1])>4.?Back[1]<Back[0]:1-LastFoot;
        Phase=Part(Set-.5*Lead);
        for(int I=0;I<2;++I)Foot[I].Last=At(I);
        Foot[1-Lead].Fly=Ground;Foot[Lead].Fly=Walking;Foot[Lead].Since=-1.;Foot[Lead].Lift=Up?0.:2.5;
    }
    void Stop(double Length,double Pace)
    {
        // He stops over the boot in front, so the other one comes up beside it instead of the front one going back.
        const V Ahead=Turn(Yaw,{0.,Reverse?-1.:1.,0.});double Lead=0.,Room=Over;
        for(int I=0;I<2;++I)
        {
            const V G=Foot[I].Ball+(Foot[I].Fly==Ground||At(I)<=Flat||At(I)>Landed?V():Foot[I].Pace*.1)-Home(I);const double D=G.X*Ahead.X+G.Y*Ahead.Y;
            if(D>Lead)Lead=D;
            if(Foot[I].Fly==Ground&&Far+D<Room)Room=Far+D>0.?Far+D:0.;     // not so far that the boot behind can't be reached
        }
        const V More=Ahead*((Lead<Room?Lead:Room)*Give)-Rest*Give;Rest=Rest+More;End=End+More;
        for(int I=0;I<2;++I)
        {
            const double T=At(I);
            if(Foot[I].Fly==Ground||T<=Flat||T>Landed){Foot[I].Fell=T>Landed;Foot[I].Fly=Ground;continue;}      // its heel is down already
            double Left=(1.-T)*Length/(Pace>60.?Pace:60.)*.88+.06;Left=Left<.15?.15:Left>.5?.5:Left;
            // It comes down as near to where it was going as standing allows.
            const V H=Home(I);V Gap=Foot[I].Ball+Foot[I].Pace*(Left*.35)-H;Gap.Z=0.;
            const double Off=Gap.Level(),Keep=Off>.6*Close?.6*Close/Off:1.;
            Carry(I,H+Gap*Keep,Left,1.);
        }
    }
    void Carry(int I,V To,double Time,double Lift)
    {
        auto& F=Foot[I];F.Fly=Placing;F.From=F.Ball;F.To=To;F.Since=0.;F.Time=Time;F.Lift=Lift;F.YawFrom=F.Yaw;F.YawTo=Yaw;
        if(Lift>1.)F.Pace=V();
    }
    // Pose: where the blended pose has the balls of the feet, in the world, with the body at Body.
    void Feet(double Dt,const V Pose[2])
    {
        Dt=Dt>1.e-4?Dt:1.e-4;
        const bool Both=!Going&&Foot[0].Fly==Ground&&Foot[1].Fly==Ground;
        Quiet=Both?Quiet+Dt:0.;
        if(Both)
        {
            const double Reach=Quiet>Wait?Close:Near;double Off[2];
            for(int I=0;I<2;++I)
            {
                const double A=(Home(I)-Foot[I].Ball).Level()/Reach,B=fabs(Turned(Foot[I].Yaw-Yaw))/Spin;Off[I]=A>B?A:B;
            }
            const int I=Off[1]>Off[0];
            if(Off[I]>1.)Carry(I,Home(I),Place,Rise);
        }
        for(int I=0;I<2;++I)
        {
            auto& F=Foot[I];const V Was=F.Ball,W=Pose[I];const double T=At(I);
            if(Going&&F.Fly==Ground&&T>Gone){F.Fly=Walking;F.Since=-1.;F.Lift=0.;LastFoot=I;}
            if(Going&&!Loose&&F.Fly==Ground&&T>Flat){V Off=F.Ball-W;Off.Z=0.;if(Off.Level()>Slack){F.Fly=Catching;F.From=F.Ball-W;F.Since=0.;F.YawFrom=Turned(F.Yaw-Yaw);}}
            if(Going&&F.Fly==Catching&&T>Gone){F.Fly=Walking;F.Since=-1.;F.Lift=0.;}
            if(Going)F.Fell=Reverse?F.Last>=Gone&&T<Gone&&T>Flat:F.Last>Gone&&T<.5*Gone;
            F.Last=T;
            if(F.Fly==Walking)
            {
                if(F.Since<0.){F.Since=T;F.From=Was-W;F.YawFrom=Turned(F.Yaw-Yaw);}
                if(Loose){const double K=exp(-10.*Dt);F.From=F.From*K;F.YawFrom*=K;F.Ball=W+F.From;F.Yaw=Yaw+F.YawFrom;F.Down=false;}
                else if(T>Flat&&T<Gone){F.Fly=Ground;F.Ball=W+F.From*(F.Since<Gone?1.:0.);F.Yaw=Yaw;F.Down=true;}
                else
                {
                    const double P=T<=Flat||F.Since>=1.?1.:Clamp((T-F.Since)/(1.-F.Since)),K=1.-Smooth(P);
                    F.Ball=W+F.From*K;F.Ball.Z+=F.Lift*Hump(P);F.Yaw=Yaw+F.YawFrom*K;F.Down=false;
                }
            }
            else if(F.Fly==Catching)
            {
                F.Since+=Dt;const double P=Clamp(F.Since/Catch),K=1.-Smooth(P);
                F.Ball=W+F.From*K;F.Ball.Z+=Rise*Hump(P);F.Yaw=Yaw+F.YawFrom*K;F.Down=P>=1.;
                if(F.Down){F.Fly=Ground;F.Fell=T<Heard;LastFoot=I;}     // later than that the other boot lands almost with it: one sound
            }
            else if(F.Fly==Placing)
            {
                F.Since+=Dt;const double P=Clamp(F.Since/F.Time),K=1.-Smooth(P);
                const double Q=F.Time*(P+P*P*P*(-6.+P*(8.-3.*P)));       // starts with the boot's own speed, ends still
                F.Ball=F.From*K+F.Pace*Q+F.To*(1.-K);
                F.Ball.Z=(F.Ball.Z>F.To.Z?F.Ball.Z:F.To.Z)+F.Lift*Hump(P);
                F.Yaw=F.YawFrom+Turned(F.YawTo-F.YawFrom)*(1.-K);F.Down=P>=1.;
                if(F.Down){F.Fly=Ground;F.Ball=F.To;F.Fell=true;LastFoot=I;}
            }
            else
            {
                // Once he has stopped the pose may still be in mid-stride, so the toes come down by themselves.
                F.Ball.Z=Going?W.Z:F.Ball.Z+(Body.Z+Stand[I].Z-F.Ball.Z)*(1.-exp(-20.*Dt));F.Down=true;
            }
            if(F.Fly==Walking)                     // closing a gap must not press the boot below where standing or the walk has it
            {
                const double Floor=Body.Z+Stand[I].Z;
                if(F.Ball.Z<Floor)F.Ball.Z=W.Z<Floor?W.Z:Floor;
            }
            if(F.Fly!=Placing)F.Pace=(F.Ball-Was)*(1./Dt);
        }
        for(int I=0;I<2;++I)                       // after a sharp turn the other boot can stand in the way
        {
            auto& F=Foot[I];
            if(F.Down||Loose){if(F.Fly==Ground&&Going)F.Ball=F.Ball+Turn(Yaw,{(Stand[I].X<Stand[1-I].X?-1.:1.)*F.Round,0.,0.});F.Round=0.;continue;}      // it stays where it came down
            const V Gap=Turn(-Yaw,F.Ball-Foot[1-I].Ball);const double Own=Stand[I].X<Stand[1-I].X?-1.:1.,Beyond=fabs(Gap.Y)/Boot;
            double Need=(Beside-Gap.X*Own)*Smooth(2.-1.6*Beyond);Need=Need<0.?0.:Need>Aside?Aside:Need;
            if(F.Fly==Placing)Need*=Smooth(2.5*(1.-F.Since/F.Time));     // it still ends where standing wants it
            F.Round+=(Need-F.Round)*(1.-exp(-18.*Dt));
            F.Ball=F.Ball+Turn(Yaw,{Own*F.Round,0.,0.});F.Ball.Z+=.3*F.Round;
        }
    }
};

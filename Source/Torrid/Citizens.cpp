#include "Tide.h"
#include "Algo/BinarySearch.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "TideAudio.h"
#include "WinderSpring.h"
#include "WinderGait.h"
#include "ProceduralMeshComponent.h"

// Each limb rotates around its anatomical joint. Segment origins use centimetres.
// The street coordinate (east,north) in metres is transposed into UE (X,Y).
namespace VeyStreet
{
    struct FFoot
    {
        FVector Ankle;
        FQuat Heel;
        FQuat Toes;
    };

    // Route coordinates are measured in world centimetres. Compute the
    // footprint once in that coordinate system, including the local heading.
    // Two neighbours of a corner can therefore stand on different tangents.
    FVector SamplePath(const FJobLeg& Leg,double D)
    {
        if(D<=0.)return Leg.Points[0];
        if(D>=Leg.Distances.Last())return Leg.Points.Last();
        const int32 N=Algo::UpperBound(Leg.Distances,D);
        const double U=(D-Leg.Distances[N-1])/FMath::Max(.001,Leg.Distances[N]-Leg.Distances[N-1]);
        return FMath::Lerp(Leg.Points[N-1],Leg.Points[N],U);
    }

    double PathAngle(const FJobLeg& Leg,double D)
    {
        return (SamplePath(Leg,D+38.)-SamplePath(Leg,D-27.)).Rotation().Yaw;
    }

    struct FPlant
    {
        FVector Point;
        double Yaw;
    };

    FPlant Footprint(const FJobLeg& Leg,double D,double Width,int Side)
    {
        D=FMath::Clamp(D,0.,Leg.Distances.Last());
        const double Yaw=PathAngle(Leg,D);
        const FVector LateralPoint=FRotator(0.,Yaw,0.).RotateVector(FVector(0.,Side*Width,0.));
        return {SamplePath(Leg,D)+LateralPoint,Yaw};
    }

    // During an arrival turn the lead foot steps part-way around, the other
    // comes through and the lead completes the turn. The same motion reverses
    // on departure. At most one shoe is airborne at any point.
    struct FTurnStep
    {
        double Yaw=0.,Lift=0.,Shift=0.;
    };
    FTurnStep PivotStep(double Angle,double T,int Side)
    {
        if(T<=0. || T>=1. || FMath::Abs(Angle)<.001)return {};
        const double A=FMath::SmoothStep(0.,.31,T);
        const double B=FMath::SmoothStep(.31,.69,T);
        const double C=FMath::SmoothStep(.69,1.,T);
        const int Lead=Angle>0.?1:-1;
        const double Weight=FMath::SmoothStep(0.,46.,FMath::Abs(Angle));
        const double Outside=(A*(1.-A)+C*(1.-C))*4.;
        const double Inside=4.*B*(1.-B);
        const double Heading=Side==Lead?.5*(A+C):B;
        return {Angle*(Heading-FMath::SmoothStep(0.,1.,T)),
                Weight*(Side==Lead?Outside:Inside),Lead*Weight*(Inside-Outside)};
    }

    constexpr double Centre=.258;
    FFoot Step(const FJobLeg& Leg,const FRoundPose& Pose,const FVector& Offset,
               double Scale,double Phase,double Stride,double Pace,int Side,
               const FTurnStep& Pivot,double Pause,bool Geared)
    {
        FVector Local(0.,Side*8.29,0.);
        double Heading=0.,Pitch=0.,ToePitch=0.;
        if(!Pose.Stationary)
        {
            // Ordinary contacts straddle the midpoint of a full step. Both
            // ends of a route are partial swings from/to a two-foot stance.
            const double D=Pose.Travel+(Centre-Phase)*Stride;
            const bool Start=D<-.01;
            const bool End=D+Stride>Leg.Distances.Last()+.01;
            const double SwingStart=Start?Centre+.5:Geared?WinderGait::Lift0:.59;
            const double SwingEnd=End?Centre+.5:1.;
            double U=FMath::Clamp((Phase-SwingStart)/(SwingEnd-SwingStart),0.,1.);
            // Travel is quadratic under acceleration. Restore a time-like
            // swing on the short first and last steps.
            if(Start)U=FMath::Sqrt(U);
            else if(End)U=1.-FMath::Sqrt(1.-U);
            const WinderGait::FSole Sole=WinderGait::Sole(U);
            const double Blend=Geared?Sole.Across:U*U*U*(10.+U*(-15.+6.*U));
            FPlant Plant=Footprint(Leg,D,8.29*Scale,Side);
            if(U>0.)
            {
                const FPlant Next=Footprint(Leg,D+Stride,8.29*Scale,Side);
                Plant.Point=FMath::Lerp(Plant.Point,Next.Point,Blend);
                Plant.Yaw+=FMath::UnwindDegrees(Next.Yaw-Plant.Yaw)*Blend;
            }
            const double Lift=FMath::Square(FMath::Sin(UE_PI*U));
            const double Drive=Pace*((Start || End)?.68:1.);
            Local=FRotator(0.,Pose.Yaw,0.).UnrotateVector(Plant.Point-Pose.Base+Offset)/Scale;
            // A Dryhand's sole goes straight up, across and straight down, level all the way.
            Local.Y+=Geared?0.:Side*1.91*Lift;
            Local.Z=Geared?Sole.Lift:Drive*Lift*(8.02+1.18*FMath::Sin(UE_PI*U*2.));
            Heading=FMath::UnwindDegrees(Plant.Yaw-Pose.Yaw);
            // Roll over the heel and then the ball. The independent toe pad
            // lifts only once the supporting foot has left the pavement.
            const double Heel=(D>.01?1.-FMath::SmoothStep(0.,.115,Phase):0.)
                             +(End?0.:FMath::SmoothStep(.59,1.,U));
            const double Push=Start?0.:FMath::SmoothStep(.406,.598,Phase)*(1.-FMath::SmoothStep(.04,.604,U));
            Pitch=Geared?0.:Drive*(12.2*Heel-29.2*Push);
            ToePitch=Geared?0.:Drive*(12.2*Heel-13.5*Push*FMath::SmoothStep(0.,.439,U));
        }

        // A conversation can interrupt any phase. Gather the lifted foot
        // before settling both shoes under the pelvis in the new orientation.
        const double Settle=FMath::SmoothStep(0.,1.,Pause);
        Local=FMath::Lerp(Local,FVector(0.,Side*8.29,0.),Settle);
        Heading*=1.-Settle;
        Pitch*=1.-Settle;
        ToePitch*=1.-Settle;
        const double Lift=Pivot.Lift;
        Local.Y+=2.23*Side*Lift;
        Local.Z+=4.85*Lift;
        Local=FRotator(0.,Pivot.Yaw,0.).RotateVector(Local);
        Heading+=Pivot.Yaw+Side*5.7;
        Pitch+=3.71*Lift;
        ToePitch+=3.71*Lift;
        const FQuat Level=FRotator(0.,Heading,0.).Quaternion();
        const FQuat Shoe=FRotator(Pitch,Heading,0.).Quaternion();
        const FQuat Front=FRotator(ToePitch,Heading,0.).Quaternion();
        const FVector EndPoint((Pitch<0.?12.:-6.64)*(Geared?WinderGait::Shoe:1.),0.,-7.7);
        Local.Z+=7.71;
        return {Local+Level.RotateVector(EndPoint)-Shoe.RotateVector(EndPoint),Shoe,Front};
    }

    struct FHinge
    {
        FVector Centre;
        FQuat Orientation;
    };
    void PoseHand(UProceduralMeshComponent* Digits,TArray<FVector>& Bind,int Side,double Cupping,double Open)
    {
        if(!Digits) return;
        auto* Mesh=Digits->GetProcMeshSection(0);
        if(!Mesh || Mesh->ProcVertexBuffer.IsEmpty()) return;
        const int Num=Mesh->ProcVertexBuffer.Num();
        if(Bind.Num()!=2*Num)
        {
            // The mesh has a single skin or glove section. Retain a bind pose,
            // never integrate displacement from the previous frame.
            Bind.Reset(2*Num);
            for(const FProcMeshVertex& Part:Mesh->ProcVertexBuffer)
            {
                Bind.Add(Part.Position);
                Bind.Add(Part.Normal);
            }
        }
        FHinge Rig[5][3];
        constexpr double BaseZ[]={8.52,8.74,8.46,7.89};
        constexpr double Length[]={7.42,8.16,7.53,5.81};
        constexpr double Ends[]={0.,.467,.78};
        auto Hinge=[Side](double Curl,double Spread)
        {
            const FQuat Flex(FVector::ForwardVector,FMath::DegreesToRadians(-Side*Curl));
            const FQuat Fan(FVector::RightVector,FMath::DegreesToRadians(-Spread));
            return Flex*Fan;
        };
        for(int K=0;K<4;++K)
        {
            const double Knuckle=(.79+.147*K)*Cupping;
            for(int Bone=0;Bone<3;++Bone)
            {
                double Angle=Bone==0?Knuckle:Bone==1?Knuckle*1.26:Knuckle*.68;
                double Spread=Bone==0?(1.33-K)*(1.53+Open*3.25):0.;
                Rig[K][Bone]={FVector(2.85-1.9*K,0,-BaseZ[K]-Length[K]*Ends[Bone]),Hinge(Angle,Spread)};
            }
        }
        // Opposition swings the thumb across the palm independently of its
        // proximal and terminal hinges. Mirror the axis for the other hand.
        const FQuat Oppose(FVector::UpVector,FMath::DegreesToRadians(-Side*(9.+Cupping*.75-Open*8.)));
        Rig[4][0]={FVector(1.84,-1.21*Side,-2.92),Oppose*Hinge(6.+Cupping*.27,Open*8.)};
        Rig[4][1]={FVector(4.94,-2.38*Side,-6.1),Hinge(Cupping*.46,-10.-Cupping*.32)};
        Rig[4][2]={FVector(5.83,-2.85*Side,-8.42),Hinge(Cupping*.37,-Cupping*.54)};
        TArray<FVector> At,Normal;
        At.Reserve(Num);
        Normal.Reserve(Num);
        for(int32 K=0;K<Num;++K)
        {
            const FVector& Rest=Bind[2*K];
            FVector P=Rest,N=Bind[2*K+1];
            int Index=Rest.Z>-7. || Rest.X>3.81 || FMath::Abs(Rest.Y)>1.05 ?
                4:FMath::Clamp(FMath::RoundToInt((2.85-Rest.X)/1.9),0,3);
            for(int Bone=2;Bone>=0;--Bone)
            {
                const FHinge& J=Rig[Index][Bone];
                double Weight=FMath::SmoothStep(-.51,.61,J.Centre.Z-Rest.Z);
                if(Weight<=0)continue;
                P+=Weight*(J.Orientation.RotateVector(P-J.Centre)+J.Centre-P);
                N+=Weight*(J.Orientation.RotateVector(N)-N);
            }
            At.Add(P);
            Normal.Add(N.GetSafeNormal());
        }
        Digits->UpdateMeshSection(0,At,Normal,{},{},{});
    }

    // A thigh pushes the cloth ahead of it when it swings forward and the cloth
    // behind it when it swings back. The other side mostly hangs, and the back hangs straight
    // however high the knee goes. Angles in radians. Tools/dryhand_view.py draws the same rule.
    void SwingCoat(UProceduralMeshComponent* Coat,const TArray<ATidePawn::FCoatPoint>& Rest,double Right,double Left)
    {
        auto* Mesh=Coat?Coat->GetProcMeshSection(0):nullptr;
        if(!Mesh || Rest.IsEmpty() || Mesh->ProcVertexBuffer.Num()!=Rest.Num())return;
        const double Ahead[]={FMath::Max(Left,0.)+.3*FMath::Min(Left,0.),FMath::Max(Right,0.)+.3*FMath::Min(Right,0.)};
        const double Behind[]={FMath::Min(Left,0.)+FMath::Min(.3*FMath::Max(Left,0.),.12),FMath::Min(Right,0.)+FMath::Min(.3*FMath::Max(Right,0.),.12)};
        TArray<FVector> At,Normal;
        TArray<FProcMeshTangent> Tangent;
        At.Reserve(Rest.Num());
        Normal.Reserve(Rest.Num());
        Tangent.Reserve(Rest.Num());
        for(const auto& R:Rest)
        {
            // Past the outside of the thigh nothing holds the front up, so it falls a little down the side.
            double Front=FMath::Lerp(Ahead[0],Ahead[1],R.Side);
            if(Front>0.)Front*=1.-.12*FMath::SmoothStep(13.,20.,FMath::Abs(R.P.Y))*FMath::SmoothStep(2.,30.,-R.P.Z);
            const double Angle=R.Down*FMath::Lerp(FMath::Lerp(Behind[0],Behind[1],R.Side),Front,R.Fore);
            double S,C;
            FMath::SinCos(&S,&C,Angle);
            auto Turn=[S,C](const FVector& V){return FVector(V.X*C-V.Z*S,V.Y,V.X*S+V.Z*C);};
            At.Add(Turn(R.P));
            Normal.Add(Turn(R.N));
            Tangent.Emplace(Turn(R.T),false);
        }
        Coat->UpdateMeshSection(0,At,Normal,{},{},Tangent);
    }
}

FString ATidePawn::WalkerId(int32 I) const
{
    const TCHAR* Prefix=Region && bWinders?TEXT("Win"):Islands() && I<6?TEXT("Bay"):TEXT("Pil");
    return FString(Prefix)+FString::FromInt(I);
}

void ATidePawn::HideWalkers(bool Humans)
{
    for(auto& Pair:Shapes)
    {
        const FString& Key=Pair.Key;
        const bool Winder=Key.StartsWith(TEXT("Win")) && Key.Len()>3 && FChar::IsDigit(Key[3]);
        if((Winder || (Humans && Key.StartsWith(TEXT("Pil")))) && Pair.Value->IsVisible())
            Pair.Value->SetVisibility(false);
    }
}

void ATidePawn::PoseCitizens(float Dt)
{
    using namespace VeyStreet;
    if(!bCity && !Region)
    {
        auto* First=Shapes.Find(TEXT("Pil0T"));
        if(!First || !(*First)->IsVisible()) return;
        for(auto& Pair:Shapes) if(Pair.Key.StartsWith(TEXT("Pil"))) Pair.Value->SetVisibility(false);
        return;
    }
    if(Rounds.Num()!=VeyResidents)return;
    const int32 Count=Rounds.Num();
    StreetPeople.SetNum(Count);
    StreetHandBind.SetNum(Count*2);
    const bool Clockwork=Region && bWinders;
    if(Clockwork)
    {
        WinderKey.SetNumZeroed(Count);
        WinderKeyGoal.SetNumZeroed(Count);
        StepWinders(Dt);
    }
    if(!Region)
    {
        if(Islands())IslandPeople(Dt);
        else AdvanceRounds(Dt);
    }
    for(int32 I=0;I<Count;++I)
    {
        const auto& Route=Islands()?IslandRounds[I]:Rounds[I];
        const double Now=Clock+I*2.84-(Clockwork?Winders[I].Behind:0.);
        const bool Talking=TalkingCitizen==I;
        const double Pause=CitizenPause[I];
        auto P=CurrentRounds[I];
        const double S=Route.Scale*(Clockwork?WinderGait::Body:1.);
        // A Dryhand's head and shoes were cast too big for its frame: 6.2 heads tall, where a person is about 7.5.
        const double Skull=Clockwork?WinderGait::Skull:1.;
        const FVector ShoeSize=Clockwork?FVector(WinderGait::Shoe,WinderGait::Shoe,1.):FVector::OneVector;
        FVector Look=Position-P.Base;
        FJobLeg LocalRoute;
        if(Region && !MetroWalker(I,LocalRoute,P,Look))
        {
            // A shop has no street population and the underground market
            // uses just six slots. Hide a released rig even if slot zero
            // still has work. Pil1 and Pil10 must never share a prefix.
            const FString Prefix=WalkerId(I);
            auto* ReleasedTorso=Shapes.FindRef(Prefix+TEXT("T")).Get();
            if(ReleasedTorso && ReleasedTorso->IsVisible())for(auto& Part:Shapes)
                if(Part.Key.StartsWith(Prefix) && Part.Key.Len()>Prefix.Len() &&
                    !FChar::IsDigit(Part.Key[Prefix.Len()]))Part.Value->SetVisibility(false);
            StepPhase[I]=TaskPhase[I]=-1.f;
            if(Clockwork)RestWinder(I);
            continue;
        }
        float& Turn=CitizenTurn[I];
        const float TalkBearing=FMath::UnwindDegrees(float(Look.Rotation().Yaw-P.Yaw));
        const float Desired=Talking?TalkBearing:0.f;
        Turn=FMath::FInterpConstantTo(Turn,Desired,Dt,241.f);
        P.Yaw+=Turn;
        const FQuat World=FRotator(0,P.Yaw,0).Quaternion();
        const bool Narrow=I==1 || I==2 || I==5 || I==7 || I==8 || I==11 || I==13 || I==14 || I==16 || I==19 || I==21;
        const double FrameWidth=Narrow?.88+.018*(I%3):.96+.019*(I%5);
        const FString Id=WalkerId(I);
        auto Put=[&](const FString& Part,const FVector& V,const FQuat& Q,FVector Stretch=FVector::OneVector)
        {
            auto* Found=Shapes.Find(Id+Part);
            if(!Found)return;
            auto* C=Found->Get();
            C->SetVisibility(true);
            C->SetRelativeTransform(FTransform(World*Q,P.Base+World.RotateVector(V*S),Stretch*S));
        };
        const FJobLeg& Leg=Region?LocalRoute:Route.Legs[P.Stop];
        // Alternating gesture and listening beats are tied to a shared
        // appointment. The player's question takes priority over the pair.
        const double SharedTime=Region?P.Seconds-Leg.Start:double(HarbourClock);
        const double OfferBeat=P.Chat*FMath::SmoothStep(-.4,.44,
            FMath::Sin(SharedTime*1.54+I+Leg.Partner)*(I<Leg.Partner?1.:-1.));
        const double ListenBeat=P.Chat-OfferBeat;
        const double RouteLength=Leg.Distances.Last();
        const double Pace=FMath::Clamp(Route.Speed/(118.*S),.77,1.16);
        // An integer number of steps on each route puts both feet on the
        // floor at the destination without scaling the stance by speed.
        const double NaturalStride=S*(Clockwork?WinderGait::Short:1.)*(112.5+34.*(Pace-1.)+1.46*(I%4));
        const int Steps=FMath::Max(2,int32(FMath::RoundToInt(2.*RouteLength/NaturalStride)));
        const double Stride=2.*RouteLength/Steps;
        const double A=FMath::Fmod(Centre+P.Travel/Stride,1.);
        FTurnStep Pivots[2];
        if(Region && P.Stationary && Leg.Ease>0.)
        {
            const bool Enter=P.Seconds<Leg.Ease && FMath::Abs(Leg.Facing)<179.;
            const bool Leave=P.Seconds>Leg.Hold-Leg.Ease;
            if(Enter || Leave)
            {
                const double T=Enter?P.Seconds/Leg.Ease:1.-(Leg.Hold-P.Seconds)/Leg.Ease;
                for(int Row=0;Row<2;Row++)
                    Pivots[Row]=PivotStep(Leg.Facing,T,Row?1:-1);
            }
        }
        if(!Region && P.Stationary && (P.Seconds<.61 || P.Seconds>Leg.Hold-.53))
        {
            const bool Enter=P.Seconds<.61;
            const int PriorStop=(P.Stop+Route.Legs.Num()-1)%Route.Legs.Num();
            const FJobLeg& Before=Route.Legs[PriorStop];
            const double Incoming=Enter?PathAngle(Before,Before.Distances.Last()):Leg.Facing;
            const double Outgoing=Enter?Leg.Facing:PathAngle(Leg,0.);
            const double Angle=FMath::UnwindDegrees(Outgoing-Incoming);
            const double TurnT=Enter?P.Seconds/.61:1.-(Leg.Hold-P.Seconds)/.53;
            for(int Row=0;Row<2;++Row)
            {
                auto& Pivot=Pivots[Row];
                Pivot=PivotStep(Angle,TurnT,Row?1:-1);
                Pivot.Lift*=1.-Pause;
                Pivot.Shift*=1.-Pause;
                Pivot.Yaw*=1.-Pause;
            }
        }
        if(FMath::Abs(Turn)>.005f && FMath::Abs(TalkBearing)>3.f)
        {
            // CitizenTurn is linear in time. Invert smoothstep to time the
            // feet against the body's actual angle on either side of a talk.
            const double Progress=FMath::Clamp(double(Turn/TalkBearing),0.,1.);
            const double T=.5-FMath::Sin(FMath::Asin(1.-2.*Progress)/3.);
            for(int Row=0;Row<2;++Row)
            {
                const FTurnStep Q=PivotStep(TalkBearing,T,Row?1:-1);
                Pivots[Row].Yaw+=Q.Yaw;
                Pivots[Row].Lift+=Q.Lift;
                Pivots[Row].Shift+=Q.Shift;
            }
        }
        // Match the pace of tasks to each trade. Objects remain in the same
        // grasp between the street, the counter and an interruption.
        static constexpr double Periods[]={2.54,4.13,3.48,3.91,2.97,3.23,3.06,2.77,
                                           3.59,2.36,3.17,3.81,4.51,2.95,3.2,3.72,3.34,2.81,4.52,3.87,4.26,3.61};
        const double Cycle=FMath::Fmod(P.Seconds/Periods[I],1.);
        const double TaskRise=FMath::SmoothStep(.015,.354,Cycle)*(1.-FMath::SmoothStep(.61,.955,Cycle));
        const double Handling=(Region && P.Chat>.0?(.73+.27*TaskRise):TaskRise)*P.Work;
        const double Prepare=P.Work*FMath::Square(FMath::Sin(UE_PI*FMath::Clamp((Cycle-.17)/.22,0.,1.)));
        const double Contact=P.Work*FMath::Square(FMath::Sin(UE_PI*FMath::Clamp((Cycle-.32)/.20,0.,1.)));
        const double Metres=Look.Size2D()*.01;
        const bool WorkCue=P.Work>.5 && Cycle>=.42 && TaskPhase[I]>=0 && TaskPhase[I]<.42;
        const bool LeftStep=A>=.5 && StepPhase[I]<.5;
        const bool StepCue=StepPhase[I]>=0 && P.Walk>.55 && (LeftStep || A+.5<StepPhase[I]);
        StepPhase[I]=float(A);
        TaskPhase[I]=P.Stationary?float(Cycle):-1.f;
        const double Phase=2.*UE_PI*A;
        // A Dryhand has none of a person's sway, counter-turn or follow-through. Its train sets the trunk and arms.
        const double Supple=Clockwork?0.:P.Walk,Geared=Clockwork?P.Walk:0.;
        const auto Gait=WinderGait::Trunk(A,Stride/S);
        const double Swing=FMath::Cos(Phase)*Supple;
        const double Sway=FMath::Sin(Phase)*Supple;
        const double Breath=FMath::Sin(Now*(1.633+.097*(I%5))+.17*FMath::Sin(.92*Now));
        // Pelvis advances on the swing side. The sternum and shoulder
        // girdle counter-rotate with a small delay during weight transfer.
        const double WeightShift=FMath::Sin(Phase-.211)*Supple;
        const double Idle=Now*(.648+.043*(I%4))+.461*FMath::Sin(.407*Now);
        const double Stand=(1.-P.Walk)*(.751*FMath::Sin(Idle)+.249*FMath::Sin(Idle*1.943));
        const double Rock=Pivots[0].Shift;
        const double Compression=Supple*FMath::Square(FMath::Cos(Phase-.143));
        const FVector Lateral=FRotator(0,Gait.Yaw*Geared,Gait.Roll*Geared).RotateVector(
            FVector(1.963*Swing+.32*Stand,8.16,-1.041*WeightShift+.505*Stand-.51*Rock));
        FVector Root(.39*Breath+.487*Sway+.61*Handling,
                     2.656*WeightShift+2.158*Stand+1.283*Rock+.825*Handling,
                     93.086-3.751*Compression*Pace-.271*Stand*Stand-.86*Contact-.55*FMath::Abs(Rock));
        Root+=Geared*FVector(Gait.X,Gait.Y,Gait.Z);
        FFoot Feet[2];
        for(int32 Row=0;Row<2;++Row)
        {
            Feet[Row]=Step(Leg,Region?P:CurrentRounds[I],Region?FVector::ZeroVector:CrowdOffset[I],S,Row?A:FMath::Fmod(A+.5,1.),
                           Stride,Pace,Row?1:-1,Pivots[Row],Pause,Clockwork);
            const FVector Delta=Feet[Row].Ankle-(Row?Lateral:-Lateral);
            const double FreeReach=86.11*86.11-(Delta-Root).SizeSquared2D();
            const double Ceiling=Delta.Z+FMath::Sqrt(FMath::Max(0.,FreeReach));
            // Smooth minimum over a narrow band to prevent knee locking.
            const double Over=Root.Z-Ceiling;
            Root.Z-=.5*(Over+FMath::Sqrt(Over*Over+.18));
        }
        const auto Spring=Clockwork?WinderSpring::At(Winders[I].Spring,Winders[I].T):WinderSpring::At(WinderSpring::Running,0.);
        // Everything above the hips leans together when the spring lets go.
        const FQuat Lean=FRotator(-Spring.Slump,Spring.Hum,0).Quaternion();
        const FQuat Torso=Lean*FRotator(-2.35*Supple+Gait.Pitch*Geared+.67*Breath-3.45*Handling,
                                     6.34*Swing+.93*Sway+Gait.Yaw*Geared+1.81*Stand+.83*Breath+5.13*Handling+1.97*Rock,
                                     2.12*WeightShift+Gait.Roll*Geared-.92*Stand-1.73*Contact+1.14*Rock).Quaternion();
        Put(TEXT("T"),Root,Torso,FVector(.97,FrameWidth,1));
        if(Clockwork)
        {
            Put(TEXT("Skirt"),Root,Torso,FVector(.97,FrameWidth,1));
            // One tooth of the great wheel a step or a stroke of work, sixty
            // teeth to a turn. The key runs down in ticks, never smoothly.
            float& Key=WinderKey[I];
            float& Goal=WinderKeyGoal[I];
            auto& W=Winders[I];
            W.Base=P.Base;W.Yaw=P.Yaw;W.Metres=Metres;
            if(StepCue || WorkCue)Goal+=6.f;
            // Standing, the train still turns over: half a tooth a second, and close by you can hear it.
            else if(P.Stationary && FMath::FloorToDouble(Now)!=FMath::FloorToDouble(Now-Dt*Spring.Rate))
            {
                Goal+=3.f;
                if(Metres<2.6 && State==EPage::Walk)WinderSound(I,FString::Printf(TEXT("DH_Tick%d"),int32(Now)%3+1),.2f,false);
            }
            Key=FMath::FInterpConstantTo(Key,Goal,Dt,62.f);
            if(Key>=360.f){Key-=360.f;Goal-=360.f;}
            const double Start=25.2+I*47.;
            Put(TEXT("Key"),Root+Torso.RotateVector(FVector(0,0,40.2)),Torso*FRotator(0,0,Start-Key+Spring.Key).Quaternion());
        }
        const double Bearing=FMath::UnwindDegrees(Look.Rotation().Yaw-P.Yaw);
        const double Near=(1-FMath::SmoothStep(153.,475.,Look.Size2D()))*(1-FMath::SmoothStep(68.,116.,FMath::Abs(Bearing)));
        FVector4 Face=Talking?Sound->MouthPose(Node,Age):FVector4(0,0,0,0);
        if(Region && !Clockwork && !Talking && OfferBeat>.001)
        {
            // Ambient transactions are mime. Short clusters of syllables,
            // with rests between clauses, use the same jaw as story lines.
            const double Phrase=FMath::SmoothStep(-.74,.04,FMath::Sin(SharedTime*4.55+I));
            const double T=SharedTime*(20.4+.68*(I%5))+1.3*FMath::Sin(6.91*SharedTime);
            const double Speak=Phrase*OfferBeat;
            Face.X=.43*Speak*FMath::SmoothStep(-.93,.85,FMath::Sin(T));
            Face.Y=.41*Speak*FMath::Sin(.53*T);
            Face.W=.24*Speak*FMath::SmoothStep(-.42,.91,FMath::Sin(T+.72));
        }
        const double Voice=Face.X;
        // Look at the listener during a line, with brief eye leads ahead
        // of a turn. Otherwise let the eyes follow the tool in the right hand.
        const bool Introduced=Islands() && I<8?Has(FString::Printf(TEXT("quaymet%d"),I)):KnowsCitizen(I);
        double Greet=(!Talking && Introduced)?Near*(1.-P.Chat)*(1.-P.Work):0.;
        const double EyeContact=FMath::Max(Pause,Near*(1.-P.Chat)*(1.-.73*Handling));
        const double TaskLook=Handling*(1.-EyeContact);
        const double Following=Region && Leg.Partner>=0?ListenBeat:0.;
        double Glance=EyeContact*FMath::Clamp(Bearing,-49.,49.)+12.61*TaskLook-4.27*Following+
                 (1.-EyeContact)*(5.14*FMath::Sin(.81*Now)+1.73*Breath+2.33*Rock);
        const double PitchLook=FMath::Clamp((Look-FVector(0,0,(150.93+11.54*Skull)*S)).Rotation().Pitch,-13.,11.);
        const double Thought=FMath::Sin(2.843*Now+.63*FMath::Sin(1.291*Now));
        double Nod=Voice*.79+Pause*(2.19*Thought+PitchLook)-TaskLook*16.4
                         -3.11*Contact+Greet*FMath::Sin(3.44*Now)*2.03
                         +ListenBeat*(FMath::Sin(4.1*Now)*2.9-1.55)+1.37*OfferBeat
                         -Following*7.1*FMath::SmoothStep(-.7,.6,FMath::Sin(SharedTime*3.03));
        if(Clockwork)
        {
            // A stopped head no longer follows anyone. It keeps the glance it had, and gives it up as it wakes.
            auto& W=Winders[I];
            if(W.Spring==WinderSpring::Running){W.Glance=Glance;W.Nod=Nod;W.Greet=Greet;}
            else
            {
                Glance=FMath::Lerp(W.Glance,Glance,Spring.Rate);
                Nod=FMath::Lerp(W.Nod,Nod,Spring.Rate);
                Greet=FMath::Lerp(W.Greet,Greet,Spring.Rate);
            }
        }
        const FQuat Neck=Lean*FRotator(-1.56+.731*Breath+Nod,Glance,
                                  -1.06*Sway+.74*Breath+1.632*Pause*Thought).Quaternion()*FRotator(-Spring.Nod,0,Spring.Tilt).Quaternion();
        const FVector Pivot=Root+Torso.RotateVector(FVector(0,0,57+.27*Breath));
        const FVector Eyes=Pivot+Neck.RotateVector(FVector(7.7,0,11.54)*Skull);
        StreetPeople[I]=P.Base+World.RotateVector(Eyes*S);
        Put(TEXT("H"),Pivot,Neck,FVector(Skull));
        // Two small fixations per glance. Close the lid to a hairline on
        // the downstroke and take longer over reopening it.
        const double Tick=FMath::Fmod(Now,6.52+.24*(I%7));
        const double Delta=Tick<3.64?Tick-1.81:Tick-5.2-.47*FMath::Sin(I*4.3);
        const double Blink=FMath::SmoothStep(.009,Delta<0?.079:.143,FMath::Abs(Delta));
        if(Clockwork)
        {
            auto& W=Winders[I];
            // The jaw is one hinged block. It follows the loudness of the line, no faster than its spring allows.
            const float Open=W.Line.IsEmpty()?0.f:Sound->ClipPose(W.Line,float(W.LineAge));
            W.Jaw=FMath::FInterpConstantTo(W.Jaw,Open,Dt,11.f);
            auto Hinge=[&](const TCHAR* Part,const FVector& Pin,double Down,const FVector& Size)
            {
                const FQuat Q=FRotator(-Down,0,0).Quaternion();
                Put(Part,Pivot+Neck.RotateVector(Pin-Q.RotateVector(Pin*Size))*Skull,Neck*Q,Size*Skull);
            };
            Hinge(TEXT("Jaw"),FVector(-.3,0,4.),WinderSpring::JawOpen*FMath::Clamp(Spring.Jaw+W.Jaw,0.,1.),FVector(1,.988,1));
            const double Lid=FMath::Max(Spring.Lid,(1.-Blink)*Spring.Rate);
            Hinge(TEXT("Lid"),FVector(10.175,0,12.),WinderSpring::LidShut*Lid,FVector::OneVector);
            if(Lid>.6 && !W.Shut && Metres<1.9 && W.Spring==WinderSpring::Running && State==EPage::Walk)
                WinderSound(I,TEXT("DH_Lid"),.22f,true);
            W.Shut=Lid>.6;
            LightWinder(I,float(Spring.Glow),P.Base+World.RotateVector((Pivot+Neck.RotateVector(FVector(27,0,10)*Skull))*S));
        }
        const double Saccade=FMath::Tanh(7.91*FMath::Sin(1.57*Now+I+.76*Thought));
        const double Fixation=(.089-.046*EyeContact)*Saccade+.096*EyeContact*FMath::Tanh(.113*(Bearing-Glance))+.048*TaskLook;
        Put(TEXT("E"),Pivot+Neck.RotateVector(FVector(0,Fixation,11.54+.031*Breath-.05*TaskLook+.027*Pause*Thought)),Neck,FVector(1,1,.008+.992*Blink));
        const double Spread=1.+.142*Face.Y, Purse=.188*FMath::Max(0.,-Face.Y);
        const double Top=.135*Face.W+.081*Voice-.04*Face.Z;
        const double Bottom=-.55*Voice-.065*Face.W+.037*Face.Z;
        auto Lip=[&](const TCHAR* Part,double X,double Z,double Width,double Height)
        {
            Put(Part,Pivot+Neck.RotateVector(FVector(X,0,5.34+Z)),Neck,FVector(1,Width,Height));
        };
        Lip(TEXT("M"),.71*Purse,(Top+Bottom)*.5,Spread,.079+Top-Bottom+.06*(1.-Face.Z));
        Lip(TEXT("U"),Purse,Top,Spread,1.-.27*Face.Z);
        Lip(TEXT("J"),Purse-.062*Voice,Bottom-.24,Spread,1.-.29*Face.Z);
        const double Show=FMath::Clamp((.52*Voice+.96*Face.W)*(1-Face.Z),0.,1.);
        Lip(TEXT("Teeth"),.55*Purse-.49*(1.-FMath::SmoothStep(.025,.185,Show)),Top-.41*Show,1.,.012+Show);
        double ThighLean[2]={0.,0.};
        FVector ItemGrip=FVector::ZeroVector;
        FQuat ItemPose=FQuat::Identity;
        const bool TwoHands=I==3 || I==5 || I==6 || I==7 || I==9 || I==14 || I==15 || I==16 || I>=18;
        const double Assist=TwoHands?FMath::SmoothStep(.23,.92,Handling):0.;
        for(int32 Side:{1,-1})
        {
            const FString Key=Side>0?TEXT("R"):TEXT("L");
            const auto& Foot=Feet[Side>0?1:0];
            const FVector Hip=Root+(Side>0?Lateral:-Lateral);
            const FVector Line=Foot.Ankle-Hip;
            const double Len=FMath::Max(Line.Size(),1.);
            const FVector Dir=Line.GetSafeNormal();
            const double Project=(43.5*43.5-42.8*42.8+Len*Len)/(2.*Len);
            const double Bow=FMath::Sqrt(FMath::Max(0.,43.5*43.5-Project*Project));
            const FVector Bend=FVector::VectorPlaneProject(FVector(1,Side*.095,0),Dir).GetSafeNormal();
            const FVector Knee=Hip+Dir*Project+Bend*Bow;
            const FVector Down(0,0,-1);
            const FVector Thigh=Torso.UnrotateVector((Knee-Hip).GetSafeNormal());
            ThighLean[Side>0?1:0]=FMath::Atan2(Thigh.X,-Thigh.Z);
            const FVector LegSize(.995,.965+.035*FrameWidth,1);
            Put(Key+TEXT("U"),Hip,FQuat::FindBetweenNormals(Down,(Knee-Hip).GetSafeNormal()),LegSize);
            Put(Key+TEXT("L"),Knee,FQuat::FindBetweenNormals(Down,(Foot.Ankle-Knee).GetSafeNormal()),LegSize);
            Put(Key+TEXT("A"),Foot.Ankle,Foot.Heel,ShoeSize);
            Put(Key+TEXT("Toe"),Foot.Ankle+Foot.Heel.RotateVector(FVector(12.*ShoeSize.X,0,-7.7)),Foot.Toes,ShoeSize);

            // Offset shoulder, elbow and wrist beats to give a hand gesture
            // preparation and follow-through. The spoken envelope drives only
            // small finger accents, keeping the upper limbs free of audio jitter.
            auto Beat=[&](double Lag)
            {
                const double T=Now-Lag;
                const double Accent=FMath::Sin(1.61*T+Side*1.91+.43*FMath::Sin(.73*T));
                const double Wave=FMath::SmoothStep(-.39,.89,Accent);
                return (.057+.17*P.Work)*Wave+Pause*(.26+.67*Wave)+Greet*.39*Wave
                    +OfferBeat*(.32+.57*Wave)+.14*ListenBeat*Wave;
            };
            const double LiftArm=Beat(0),Reach=Beat(.149),Express=Beat(.247);
            const double Width=FrameWidth*17.15;
            const bool Carry=Side>0;
            const bool Heavy=I==1 || I==2 || I==4 || I==8 || I==10 || I==11 || I==12 || I==13 || I==16 || I==17;
            // The bell clerk rocks his chimes, the glass grinder turns a lens,
            // the post clerk shifts her bag, the registrar counts the beads.
            constexpr double Lifts[]={.77,.61,.37,1.,.34,.96,.92,.73,.61,1.,.31,.42,.62,.35,.74,.88,.74,.45,.95,.73,.57,.82};
            constexpr double Tilt[]={22.,6.,7.,23.,5.,28.,32.,20.,7.,25.,3.,7.,8.,6.,24.,30.,9.,5.,21.,14.,11.,7.};
            constexpr double Twist[]={14.,4.,-4.,-24.,-6.,-17.,-11.,18.,-9.,-29.,3.,-4.,-12.,-15.,-28.,-19.,-9.,4.,-22.,16.,-14.,13.};
            const double Offer=Handling*(Region && P.Chat>.0?FMath::Max(.82,Lifts[I]):Lifts[I])+.071*Contact;
            const double Fine=Handling*FMath::Sin(Cycle*UE_PI*(I%2?8.:6.));
            const double Flick=(I==0 || I==9 || I==7)?9.4*Fine:2.5*Fine;
            const double WorkLoad=Heavy?1.:.39;
            const double Follow=Supple*FMath::Cos(Phase-.39);
            const double Drift=Supple*FMath::Sin(Phase-.52);
            const double Gear=Geared*WinderGait::Arm(A,Side);
            const double Weight=Carry?WorkLoad:0.;
            const FVector Shoulder=Root+Torso.RotateVector(FVector(
                .59+LiftArm*.83+1.173*Handling-.53*Side*Swing,Side*Width,
                44.52+.43*Breath+1.81*LiftArm-.91*Weight+.513*Side*WeightShift+.853*Offer));
            // Load on the carrying arm reduces the counter-swing. The elbow
            // follows the changing shoulder direction before the wrist does.
            const double Pitch=Carry?-3.84-(10.41-4.73*Weight)*Follow+(.7-.3*Weight)*Gear+Offer*29.2-2.81*Prepare:
                -7.63-16.31*Side*Follow+Gear+1.78*Breath+LiftArm*20.2+14.*Handling;
            const double Roll=Carry?-11.48-1.83*Weight+1.17*Drift:-Side*(7.36+LiftArm*5.72);
            FQuat Bicep=Torso*FRotator(Pitch,0,Roll).Quaternion();
            FVector Elbow=Shoulder+Bicep.RotateVector(FVector(0,0,-29.5));
            const double ElbowAngle=Carry?12.2+1.73*Drift+Offer*48.+2.24*Contact:
                15.12+3.74*Side*Drift+(WinderGait::ElbowLock-15.12)*Geared+Reach*55.63+Handling*51.76;
            const double Fold=Carry?-4.1-Offer*26.:10.+Reach*24.+22.*Handling;
            FQuat Fore=Bicep*FRotator(ElbowAngle,Fold,Side*5.68).Quaternion();
            FVector Wrist=Elbow+Fore.RotateVector(FVector(0,0,-26.5));
            FQuat Hand=Carry?
                FRotator(Tilt[I]*Handling-(4.76-1.14*Weight)*Follow+2.*Fine-3.87*Prepare,
                         2.18*Breath+Twist[I]*Offer+1.87*Drift,
                         -3.7+2.53*Drift+Contact*3.2+Flick).Quaternion():
                Fore*FRotator(-2.2+2.51*Breath+Express*8.3,Side*(8.+Express*33.),Side*(3.21+Express*9.4)).Quaternion();

            if(Carry)
            {
                // The second hand can reach the real near edge of the item,
                // including its changing wrist angle and individual depth.
                ItemPose=Hand;
                ItemGrip=Wrist;
            }
            else if(Assist>.001)
            {
                const double Depth=I==15?-21.:I==3?-17.5:-15.4;
                const double Stroke=(I==7 || I==14 || I==15)?4.03*Fine:1.72*Fine;
                const FVector TargetPoint=ItemGrip+ItemPose.RotateVector(FVector(Stroke,-6.12,Depth));
                const FVector Palm=TargetPoint-FVector(5.36,9.83,-3.86);
                const FVector ArmLine=Palm-Shoulder;
                const double Span=FMath::Clamp(ArmLine.Size(),8.,55.46);
                const FVector ArmDir=ArmLine.GetSafeNormal();
                const double Along=(29.5*29.5-26.5*26.5+Span*Span)/(2.*Span);
                const double Out=FMath::Sqrt(FMath::Max(0.,29.5*29.5-Along*Along));
                const FVector Pole=FVector::VectorPlaneProject(FVector(-.51,-.89,-1.),ArmDir).GetSafeNormal();
                const FVector Joint=ArmDir*Along+Pole*Out;
                // Rotate about the joints instead of blending positions.
                // The lengths remain exact during the reach and withdrawal.
                auto Align=[&](const FQuat& Start,const FVector& Axis)
                {
                    const FQuat Change=FQuat::FindBetweenNormals(Start.RotateVector(Down),Axis.GetSafeNormal());
                    return FQuat::Slerp(Start,Change*Start,Assist);
                };
                Bicep=Align(Bicep,Joint);
                Fore=Align(Fore,ArmDir*Span-Joint);
                Hand=Align(Hand,TargetPoint-Palm);
                Elbow=Shoulder+Bicep.RotateVector(FVector(0,0,-29.5));
                Wrist=Elbow+Fore.RotateVector(FVector(0,0,-26.5));
            }
            const FVector ArmSize(Narrow?.939:1.,Narrow?.912:1.,1.);
            Put(Key+TEXT("B"),Shoulder,Bicep,ArmSize);
            Put(Key+TEXT("F"),Elbow,Fore,ArmSize);
            Put(Key+TEXT("W"),Wrist,Hand,ArmSize);
            const FString Part=Key+TEXT("D");
            Put(Part,Wrist,Hand,ArmSize);
            if(Carry) Put(TEXT("Job"),Wrist,Hand,ArmSize);
            const int32 SlotIndex=2*I+int32(Side>0);
            auto& Rest=StreetHandBind[SlotIndex];
            const double Hz=Talking?30.:Look.SizeSquared2D()<350*350?21.:9.;
            // A Dryhand's fingers are cast in one piece with the hand.
            if(!Clockwork && (Rest.IsEmpty() || (Look.SizeSquared2D()<740*740 &&
                FMath::FloorToInt(Now*Hz)!=FMath::FloorToInt((Now-Dt)*Hz))))
            {
                auto* Bound=Shapes.Find(Id+Part);
                const double Curl=FMath::Clamp(17.8+2.82*Side*Drift+2.91*Breath-11.52*Express+1.7*Voice+5.81*Assist,3.,28.);
                if(Bound) PoseHand(Bound->Get(),Rest,Side,Carry?35.+.42*Breath+1.25*Contact:Curl,Carry?0.:Express+.33*Assist);
            }
        }
        // Every frame beside the player, less often down the street, and not at all past 30 metres.
        const double CoatHz=Metres<14.?20.:10.;
        if(Clockwork && (Metres<5. || (Metres<30. && FMath::FloorToInt(Now*CoatHz)!=FMath::FloorToInt((Now-Dt)*CoatHz))))
            SwingCoat(Shapes.FindRef(Id+TEXT("Skirt")).Get(),WinderCoat,ThighLean[1],ThighLean[0]);
        if((WorkCue || StepCue) && Metres<(Clockwork && !WorkCue?16.:9.) && State==EPage::Walk && (Region || VisibleAcrossStreet(P.Base)))
        {
            // Pin a contact to the planted sole or the prop at the gesture beat.
            const auto& Foot=Feet[LeftStep?0:1];
            const FVector Local=WorkCue?ItemGrip:Foot.Ankle+Foot.Heel.RotateVector(FVector(6.,0.,-7.7));
            Sound->StreetFoley(I,WorkCue,LeftStep,float(Metres),P.Base+World.RotateVector(Local*S),Clockwork);
#if !UE_BUILD_SHIPPING || WITH_EDITOR
            const FVector CameraRight=FRotator(0,View.Yaw+90.,0).Vector();
            const double Pan=FVector::DotProduct(CameraRight,-Look.GetSafeNormal2D());
            if(bTest && Shot==TEXT("Reel") && PreRoll==0 && Frame>=0 && FParse::Param(FCommandLine::Get(),TEXT("RoundsTour")))
                UE_LOG(LogTemp,Display,TEXT("TORRID CONTACT %d %d %d %d %.3f %.3f"),Frame,I,int(WorkCue),int(LeftStep),Metres,Pan);
#endif
        }
    }
    if(Clockwork)ShineWinder(Dt);
}

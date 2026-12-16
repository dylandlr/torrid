#include "Tide.h"
#include "Misc/Paths.h"
#include "Algo/BinarySearch.h"
#include "TideAudio.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonSerializer.h"
#include "ProceduralMeshComponent.h"

namespace LocalRounds
{
    double Turn(double From,double To,double Alpha)
    {
        return From+FMath::UnwindDegrees(To-From)*FMath::Clamp(Alpha,0.,1.);
    }
    FVector Along(const FJobLeg& Leg,double At)
    {
        const auto& Keys=Leg.Distances;
        if(At<=0)return Leg.Points[0];
        if(At>=Keys.Last())return Leg.Points.Last();
        const int J=FMath::Clamp(Algo::UpperBound(Keys,At),1,Keys.Num()-1);
        const double T=(At-Keys[J-1])/FMath::Max(.001,Keys[J]-Keys[J-1]);
        return FMath::Lerp(Leg.Points[J-1],Leg.Points[J],T);
    }
    double Heading(const FJobLeg& Leg,double At)
    {
        return (Along(Leg,At+38.)-Along(Leg,At-27.)).Rotation().Yaw;
    }
}
void ATidePawn::LoadRounds()
{
    FString Raw;
    FTideRow Doc;
    if(!FFileHelper::LoadFileToString(Raw,*(FPaths::ProjectContentDir()/TEXT("Models/Rounds.json"))) ||
       !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Raw),Doc) || !Doc.IsValid() ||
       Doc->GetNumberField(TEXT("version"))!=1)return;
    TArray<FResidentRound> Parsed;
    for(const auto& Person:Doc->GetArrayField(TEXT("rounds")))
    {
        FResidentRound R;
        auto Item=Person->AsObject();
        R.Name=Item->GetStringField(TEXT("name"));
        R.Travel=Item->GetStringField(TEXT("travel"));
        R.Speed=Item->GetNumberField(TEXT("speed"));
        R.Scale=Item->GetNumberField(TEXT("scale"));
        R.Lead=Item->GetNumberField(TEXT("lead"));
        if(R.Speed<60 || R.Speed>185 || R.Scale<.7 || R.Scale>1.3) return;
        for(auto& Value:Item->GetArrayField(TEXT("legs")))
        {
            FJobLeg Leg;
            auto Stop=Value->AsObject();
            Leg.Address=Stop->GetIntegerField(TEXT("home"));
            Leg.Work=Stop->GetStringField(TEXT("work"));
            Leg.Hold=Stop->GetNumberField(TEXT("wait"));
            Leg.Facing=Stop->GetNumberField(TEXT("yaw"));
            for(auto& Sample:Stop->GetArrayField(TEXT("path")))
            {
                auto& XY=Sample->AsArray();
                if(XY.Num()!=2)return;
                FVector Point(35000.+100.*XY[1]->AsNumber(),100.*XY[0]->AsNumber(),0.);
                if(Point.ContainsNaN() || Point.X<30100 || Point.X>39900 || FMath::Abs(Point.Y)>3890)return;
                double DistanceToPoint=Leg.Points.IsEmpty()?0.:Leg.Distances.Last()+(Point-Leg.Points.Last()).Size2D();
                Leg.Points.Add(Point);
                Leg.Distances.Add(DistanceToPoint);
            }
            if(Leg.Points.Num()<2 || Leg.Distances.Last()<20. || Leg.Hold<1. || Leg.Address>=18 || Leg.Address< -1)return;
            Leg.Start=R.Duration;
            Leg.Ease=FMath::Min(.78,.4*Leg.Distances.Last()/R.Speed);
            Leg.Run=Leg.Distances.Last()/R.Speed+Leg.Ease;
            R.Duration+=Leg.Hold+Leg.Run;
            R.Legs.Add(MoveTemp(Leg));
        }
        if(R.Legs.Num()<2)return;
        for(int K=0;K<R.Legs.Num();++K)
            if(!R.Legs[K].Points.Last().Equals(R.Legs[(K+1)%R.Legs.Num()].Points[0],.1))return;
        Parsed.Add(MoveTemp(R));
    }
    if(Parsed.Num()==VeyResidents)
    {
        Rounds=MoveTemp(Parsed);
        UE_LOG(LogTemp,Display,TEXT("TORRID ROUNDS loaded %d residents"),Rounds.Num());
    }
}
void ATidePawn::ResetRounds(const UTideSlot* Save)
{
    bDirectory=false;
    IslandRounds.Reset();
    FieldAddress=-2;
    Errand=Save && Rounds.IsValidIndex(Save->Errand)?Save->Errand:INDEX_NONE;
    FollowCitizen=Save && Rounds.IsValidIndex(Save->FollowCitizen)?Save->FollowCitizen:INDEX_NONE;
    PersonIndex=FMath::Max(0,FollowCitizen);
    RoundTimes.Reset();
    for(int I=0;I<Rounds.Num();++I)
    {
        double Seconds=Rounds[I].Lead;
        if(Save && Save->RoundTimes.IsValidIndex(I) && FMath::IsFinite(Save->RoundTimes[I]))
            Seconds=FMath::Clamp(double(Save->RoundTimes[I]),0.,Rounds[I].Duration);
        RoundTimes.Add(float(Seconds));
    }
    CurrentRounds.SetNum(Rounds.Num());
    StreetFeet.Init(FVector::ZeroVector,Rounds.Num());
    CrowdOffset.Init(FVector::ZeroVector,Rounds.Num());
    Occupations.SetNum(Rounds.Num());
    Workplace.Init(INDEX_NONE,Rounds.Num());
    OnDuty.Init(false,Rounds.Num());
    CitizenTurn.Init(0.f,Rounds.Num());
    CitizenPause.Init(0.f,Rounds.Num());
    StepPhase.Init(-1.f,Rounds.Num());
    TaskPhase.Init(-1.f,Rounds.Num());
}

namespace LocalRounds
{
FRoundPose Sample(const FResidentRound& R,double Time)
{
    FRoundPose P;
    Time=FMath::Fmod(Time,R.Duration);
    if(Time<0) Time+=R.Duration;
    const int Count=R.Legs.Num();
    for(int K=1;K<Count;++K) if(Time>=R.Legs[K].Start) P.Stop=K;
    const auto& L=R.Legs[P.Stop];
    const double Elapsed=Time-L.Start;
    P.Stationary=Elapsed<L.Hold;
    if(P.Stationary)
    {
        const auto& Before=R.Legs[(Count+P.Stop-1)%Count];
        double Next=Heading(L,0);
        const double Past=Heading(Before,Before.Distances.Last());
        P.Base=L.Points[0];
        P.Yaw=Turn(Past,L.Facing,FMath::SmoothStep(0.,.61,Elapsed));
        P.Yaw=Turn(P.Yaw,Next,1.-FMath::SmoothStep(0.,.53,L.Hold-Elapsed));
        P.Work=FMath::SmoothStep(.36,1.12,FMath::Min(Elapsed,L.Hold-Elapsed));
        P.Seconds=Elapsed;
        return P;
    }
    const double T=Elapsed-L.Hold, E=L.Ease, End=FMath::Max(0.,L.Run-T);
    // Integrate a trapezoidal velocity. The step phase follows actual distance,
    // so stopping for a question cannot skip part of a stride.
    const double D=L.Distances.Last();
    P.Travel=T<E?.5*R.Speed*T*T/E:End<E?D-.5*R.Speed*End*End/E:R.Speed*(T-.5*E);
    P.Walk=FMath::Clamp(FMath::Min(T,End)/E,0.,1.);
    P.Base=Along(L,P.Travel);
    P.Yaw=Heading(L,P.Travel);
    P.Seconds=T;
    return P;
}

}

FRoundPose ATidePawn::SampleRound(int32 Id,double Time) const
{
    return LocalRounds::Sample(Rounds[Id],Time);
}

bool ATidePawn::KnowsCitizen(int32 Index) const
{
    return Has(FString::Printf(TEXT("met%02d"),Index));
}

void ATidePawn::TrackPerson()
{
    Errand=INDEX_NONE;
    FollowCitizen=PersonIndex==FollowCitizen?INDEX_NONE:PersonIndex;
    FieldAddress=-2;WalkLine.Reset();
    StreetJournal();
    Tip=10;Sound->Cue(TEXT("Select"));
    Checkpoint();
}

void ATidePawn::AdvanceRounds(float Dt)
{
    // Simulate all residents together before applying separation, so ordering
    // cannot give the first resident priority over the last.
    const bool Harbour=Islands() && IslandRounds.Num()==VeyResidents;
    const bool Moving=State==EPage::Walk || (!Harbour && State==EPage::Speak);
    const auto& Paths=Harbour?IslandRounds:Rounds;
    const auto& Blocks=Harbour?Uppers[FloorIndex].Walls:Walls;
    const bool Cab=Harbour && Driving();
    const bool VisitorHere=(!Upstairs() && (!bTest || Shot!=TEXT("Reel"))) || (Harbour && !Cab && !Sailing());
    const double Limit=Cab?715.:78.;
    const FVector CabAxis=FRotator(0,View.Yaw,0).Vector();
    const FVector CabRight(-CabAxis.Y,CabAxis.X,0.);
    FVector Wanted[VeyResidents];
    for(auto& V:Wanted)V=FVector::ZeroVector;
    for(int I=0;I<Rounds.Num();++I)
    {
        const auto& R=Paths[I];
        const bool Speak=TalkingCitizen==I;
        float& Pause=CitizenPause[I];
        Pause=FMath::FInterpConstantTo(Pause,Speak?1.f:0.f,Dt,3.08f);
        if(!Harbour && Moving && !Speak)
            RoundTimes[I]=FMath::Fmod(RoundTimes[I]+Dt*(1.f-Pause),float(R.Duration));
        FRoundPose& P=CurrentRounds[I];
        P=LocalRounds::Sample(R,Harbour?HarbourClock+R.Lead:double(RoundTimes[I]));
        const auto& Stop=R.Legs[P.Stop];
        P.Walk*=1.-FMath::SmoothStep(0.f,1.f,Pause);
        P.Work*=1.-Pause;
        OnDuty[I]=P.Stationary;
        Workplace[I]=P.Stationary?Stop.Address:R.Legs[(P.Stop+1)%R.Legs.Num()].Address;
        Occupations[I]=P.Stationary?Stop.Work:R.Travel;
    }
    for(int I=0;I<Rounds.Num();++I)
    {
        auto& P=CurrentRounds[I];
        auto MakeSpace=[&](FVector Other,bool Visitor)
        {
            const FVector Delta=P.Base-Other;
            const double Gap=Delta.Size2D();
            if(Gap>156. || I==TalkingCitizen) return;
            const FVector Forward=FRotator(0,P.Yaw,0).Vector();
            const FVector Right(-Forward.Y,Forward.X,0);
            const double Lateral=FVector::DotProduct(Delta,Right);
            const double S=Lateral< -2.?-1.:1.;
            const double Free=Visitor?85.:74.;
            const double Weight=Visitor?1.:.54;
            const double Ease=1.-FMath::SmoothStep(38.,151.,Gap);
            Wanted[I]+=Right*(Weight*Ease*S*FMath::Max(0.,Free-FMath::Abs(Lateral)));
        };
        if(VisitorHere)MakeSpace(Position,true);
        for(int J=0;J<Rounds.Num();++J) if(I!=J)MakeSpace(CurrentRounds[J].Base,false);
        if(Cab && (P.Base-Position).SizeSquared2D()<680.*680.)
        {
            // Start yielding before the bow reaches the crossing. Keep the
            // chosen side while passing, including a reverse departure.
            const double Side=FVector::DotProduct(P.Base-Position,CabRight);
            const double Fore=FVector::DotProduct(P.Base-Position,CabAxis);
            const double Shoulder=FVector::DotProduct(P.Base+CrowdOffset[I]-Position,CabRight);
            const double Longitudinal=FVector::DotProduct(P.Base+CrowdOffset[I]-Position,CabAxis);
            const double Yield=1.-FMath::SmoothStep(278.,625.,FMath::Abs(Fore));
            const double Sign=Shoulder<0.?-1.:1.;
            if(Sign*Side< -3. && FMath::Abs(Shoulder)<225. && FMath::Abs(Longitudinal)<352.)
            {
                // A parked car can sit across a footpath for a whole shift.
                // Walk around the nearer end, then head for the far pavement.
                const double End=Longitudinal<0.?-1.:1.;
                const double Around=FMath::SmoothStep(213.,313.,FMath::Abs(Longitudinal));
                Wanted[I]=CabAxis*(End*316.-Fore)+CabRight*((Sign*160.-Side)*(1.-Around));
            }
            else if(FMath::Abs(Side)<176. && Yield>0. && FMath::Abs(Longitudinal)<605.)
            {
                const double Desired=Sign*FMath::Max(0.,157.-Sign*Side);
                const double Shift=FVector::DotProduct(Wanted[I],CabRight);
                Wanted[I]+=CabRight*(Desired-Shift)*Yield;
            }
        }
    }
    // Project the whole sidestep against each doorway. A short diagonal can
    // graze a corner between its midpoint and end even if both samples clear.
    auto ClearStep=[&](FVector From,FVector Step)
    {
        if(Step.IsNearlyZero())return Step;
        const FVector End=From+Step;
        double Scale=1.;
        for(const auto& Wall:Blocks)
        {
            const auto Box=Wall.ExpandBy(13.);
            if(FMath::Max(From.X,End.X)<=Box.Min.X || FMath::Min(From.X,End.X)>=Box.Max.X ||
               FMath::Max(From.Y,End.Y)<=Box.Min.Y || FMath::Min(From.Y,End.Y)>=Box.Max.Y)continue;
            double Enter=0.,Leave=Scale;
            auto Clip=[&](double Start,double Travel,double Low,double High)
            {
                if(FMath::Abs(Travel)<1.e-9)return;
                double A=(Low-Start)/Travel,B=(High-Start)/Travel;
                Enter=FMath::Max(Enter,FMath::Min(A,B));
                Leave=FMath::Min(Leave,FMath::Max(A,B));
            };
            Clip(From.X,Step.X,Box.Min.X,Box.Max.X);
            Clip(From.Y,Step.Y,Box.Min.Y,Box.Max.Y);
            if(Enter<Leave)Scale=FMath::Max(0.,Enter-.0001);
        }
        const auto Travel=Step*Scale;
        if(!Harbour)return Travel;
        const auto& Area=Uppers[FloorIndex].Bounds;
        const FVector Result=From+Travel;
        return FVector(FMath::Clamp(Result.X,Area.Min.X+13.,Area.Max.X-13.),
                       FMath::Clamp(Result.Y,Area.Min.Y+13.,Area.Max.Y-13.),Result.Z)-From;
    };
    for(int I=0;I<Rounds.Num();++I)
    {
        if(Moving && I!=TalkingCitizen)
            CrowdOffset[I]=FMath::VInterpConstantTo(CrowdOffset[I],Wanted[I].GetClampedToMaxSize(Limit),Dt,Cab?195.:152.);
        CrowdOffset[I]=ClearStep(CurrentRounds[I].Base,CrowdOffset[I]);
    }

    // Asynchronous schedules can put both walkers on the same side of a
    // doorway. Resolve residual contact after steering. A pinned speaker
    // stays put, and the visitor never receives a displacement.
    auto Foot=[&](int I){return CurrentRounds[I].Base+CrowdOffset[I];};
    auto Nudge=[&](int I,FVector Direction,double Amount)
    {
        if(I==TalkingCitizen || Amount<.001)return 0.;
        FVector& Offset=CrowdOffset[I];
        const FVector Shift=ClearStep(Foot(I),Direction*Amount);
        const FVector Candidate=ClearStep(CurrentRounds[I].Base,(Offset+Shift).GetClampedToMaxSize(Limit));
        const double Gain=FVector::DotProduct(Candidate-Offset,Direction);
        if(Gain<=0. || (Candidate-Offset).SizeSquared2D()>FMath::Square(Amount+.001))return 0.;
        Offset=Candidate;
        return Gain;
    };
    if(Moving)for(int Pass=0;Pass<(Harbour?4:2);++Pass)
    {
        bool Contact=false;
        for(int I=0;I<Rounds.Num();++I)
        {
            for(int J=I+1;J<Rounds.Num();++J)
            {
                const FVector Delta=Foot(I)-Foot(J);
                if(Delta.SizeSquared2D()>=50.*50.)continue;
                Contact=true;
                const double Gap=Delta.Size2D();
                const FVector Axis=Gap>.001?Delta/Gap:FVector::RightVector;
                const double Need=50.-Gap;
                const double Left=Need-Nudge(I,Axis,Need*.5);
                const double Extra=Left-Nudge(J,-Axis,Left);
                Nudge(I,Axis,Extra);
            }
        }
        if(VisitorHere)for(int I=0;I<Rounds.Num();++I)
        {
            FVector Delta=Foot(I)-Position;
            Delta.Z=0.;
            if(I==TalkingCitizen || Delta.SizeSquared2D()>=55.*55.)continue;
            Contact=true;
            const double Gap=Delta.Size2D();
            Nudge(I,Gap>.001?Delta/Gap:FVector::RightVector,55.-Gap);
        }
        if(!Contact)break;
    }
    for(int I=0;I<Rounds.Num();++I)
    {
        if(Cab)
        {
            // The cab's own clearance test covers the driver's movement.
            // Also project pedestrians after both steering and pair separation
            // to keep them out of the same swept body while the car is still.
            auto Separation=[&](FVector Point)
            {
                FVector Delta=Point-Position;
                Delta.Z=0.;
                return Delta-CabAxis*FMath::Clamp(FVector::DotProduct(Delta,CabAxis),-141.,141.);
            };
            FVector Away=Separation(Foot(I));
            if(Away.SizeSquared2D()<154.*154.)
            {
                if(Away.IsNearlyZero())Away=CabRight;
                const FVector Safe=Foot(I)+Away.GetSafeNormal2D()*(155.-Away.Size2D());
                const FVector Base=CurrentRounds[I].Base;
                const FVector Detour=ClearStep(Base,Safe-Base);
                // Allow a pedestrian pinned to the kerb to wait at the
                // previous clear spot when there is no room to sidestep.
                const FVector Last=StreetFeet[I];
                if(Separation(Base+Detour).SizeSquared2D()<152.*152. &&
                   (Last-Foot(I)).SizeSquared2D()<64.*64. && Separation(Last).SizeSquared2D()>=152.*152.)
                    CrowdOffset[I]=Last-Base;
                else CrowdOffset[I]=Detour;
            }
        }
        CurrentRounds[I].Base=Foot(I);
        StreetFeet[I]=CurrentRounds[I].Base;
    }
}

bool ATidePawn::CheckRounds()
{
    if(Rounds.Num()!=VeyResidents || StreetFeet.Num()!=VeyResidents)return false;
    TSet<int32> Addresses;
    int32 Stops=0,Steps=0;
    for(int I=0;I<VeyResidents;++I)
    {
        const auto& R=Rounds[I];
        if(!Shapes.Contains(FString::Printf(TEXT("Pil%dJob"),I)))return false;
        for(const auto& L:R.Legs)
        {
            if(L.Address>=0) Addresses.Add(L.Address);
            ++Stops;
            const auto P=SampleRound(I,L.Start+.7);
            if(!P.Stationary || !P.Base.Equals(L.Points[0],.5))return false;
        }
        FVector Prev=SampleRound(I,0.).Base;
        for(double T=.1;T<R.Duration;T+=.1)
        {
            auto P=SampleRound(I,T);
            if(P.Base.ContainsNaN() || !FMath::IsFinite(P.Yaw) || (P.Base-Prev).Size2D()>R.Speed*.1+.08)return false;
            for(const auto& Wall:Walls)
                if(Wall.IsInside(FVector2D(P.Base)))return false;
            ++Steps;
            Prev=P.Base;
        }
        if(!SampleRound(I,R.Duration).Base.Equals(R.Legs[0].Points[0],.01)) return false;
    }
    UE_LOG(LogTemp,Display,TEXT("TORRID SCHEDULE %d stops %d interiors %d samples"),Stops,Addresses.Num(),Steps);
    return Stops==95 && Addresses.Num()==18;
}

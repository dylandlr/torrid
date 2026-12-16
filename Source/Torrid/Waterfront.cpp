#include "Tide.h"
#include "TideAudio.h"
#include "ProceduralMeshComponent.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

int32 ATidePawn::LocalLift() const
{
    if(!Upstairs())return INDEX_NONE;
    const auto& Here=Uppers[FloorIndex];
    return OnBridge() && (Here.Desk-Position).SizeSquared2D()<(Here.Lift-Position).SizeSquared2D()?Here.Other:Here.Home;
}
FString ATidePawn::IslandName(int32 Id)
{
    static const TCHAR* Names[]={TEXT("Net Wharf"),TEXT("Saffron Market"),TEXT("City Hall"),TEXT("The Aquarium"),TEXT("Velvet Quay"),TEXT("Freight Cut")};
    return Names[FMath::Clamp(Id,0,5)];
}
FVector ATidePawn::Pier(int32 Id)
{
    return FVector(38400-3400*(Id/2),Id%2?26600:21400,0);
}
int32 ATidePawn::Signatures() const
{
    int32 Count=0;
    for(int I=0;I<6;++I)if(I!=2 && Has(FString::Printf(TEXT("island%d"),I)))++Count;
    return Count;
}
void ATidePawn::Ferry()
{
    const bool Returning=Islands();
    if(!bCity || Returning) EnterCity(true);
    if(!bCity)return;
    if(Returning)
    {
        Talk(TEXT(""));
        Sound->Cue(TEXT("Lift"));
    }
    else UseHouseLift(TEXT("99_1"));
    Checkpoint();
}
void ATidePawn::IslandArrival()
{
    ChartPage=0;ChartCursor=0;
    CrowdOffset.Init(FVector::ZeroVector,Rounds.Num());
    IslandGoal=Has(TEXT("islandvote"))?2:0;
    if(!Has(TEXT("islandvote")))for(int I=0;I<6;I++)
        if(I!=2 && !Has(FString::Printf(TEXT("island%d"),I))){IslandGoal=I;break;}
    StreetHandBind.Reset();
    for(auto& Pair:Shapes)
    {
        if(Pair.Key.StartsWith(TEXT("Pil")))Pair.Value->SetVisibility(false);
        if(Pair.Key.StartsWith(TEXT("WdsCab")) || Pair.Key.StartsWith(TEXT("WdsBoat")) || Pair.Key.StartsWith(TEXT("WdsFish")))
            Pair.Value->SetVisibility(true);
    }
    for(int I=0;I<8;++I)
    {
        const FString Id=FString::Printf(TEXT("dockhand%02d"),I);
        const auto& Row=Story->GetObjectField(TEXT("nodes"))->GetObjectField(Id);
        Stations[19+I]={Id,Row->GetStringField(TEXT("speaker")),Pier(I%6)+FVector(0,0,159),4};
    }
    for(int I=ShopStart;I<Uppers.Num();I++)
    {
        const auto& Shop=Uppers[I];
        Stations.Add({FString::Printf(TEXT("@port%d"),Shop.Shop),TEXT("Enter   /   ")+Shop.Name,Shop.StreetDoor,36});
    }
}
void ATidePawn::IslandTraffic()
{
    for(int I=0;I<6;I++)if(auto* Cab=Shapes.FindRef(FString::Printf(TEXT("WdsCab%d"),I)).Get())
    {
        if(Driving())continue;
        const double Direction=I%2?-1.:1.;
        const double Run=FMath::Fmod(Clock*574.+(I/2)*3980.+(I%2)*817.,11940.);
        Cab->SetRelativeLocationAndRotation(FVector(35000.+Direction*(Run-5970.),24000.+Direction*4766.,3.+.84*FMath::Sin(Run*.094)),
            FRotator(.19*FMath::Sin(Run*.047),Direction>0?0:180,.31*FMath::Cos(Run*.053)));
    }
    for(int I=0;I<3;I++)if(auto* Vessel=Shapes.FindRef(FString::Printf(TEXT("WdsBoat%d"),I)).Get())
    {
        if(Sailing())continue;
        const double A=Clock*.067+I*2.0944;
        Vessel->SetRelativeLocationAndRotation(FVector(35000+5340*FMath::Sin(A),24000-210*FMath::Cos(A),-324+5*FMath::Sin(Clock*1.38+I)),
            FRotator(1.4*FMath::Sin(A*28.),FMath::RadiansToDegrees(FMath::Atan2(210.*FMath::Sin(A),5340.*FMath::Cos(A))),2.41*FMath::Cos(A*21.)));
    }
    if(Driving() || Sailing())ShowFleet();
    for(int I=0;I<12;I++)if(auto* Fish=Shapes.FindRef(FString::Printf(TEXT("WdsFish%d"),I)).Get())
    {
        const double A=Clock*(.316+.021*I)+I*2.29;
        Fish->SetRelativeLocationAndRotation(FVector(34320+(55+I*2)*FMath::Cos(A),25600+(357-I*6)*FMath::Sin(A),218+53*FMath::Cos(A*1.75+I)),
            FRotator(8.32*FMath::Cos(A),FMath::RadiansToDegrees(FMath::Atan2((357.-I*6)*FMath::Cos(A),-(55.+I*2)*FMath::Sin(A))),9*FMath::Cos(A*3.)));
    }
}
void ATidePawn::IslandJournal()
{
    if(Investigation>=0 && Ties.IsValidIndex(Investigation))
    {
        const int I=Investigation;
        const auto& Job=Ties[I];
        const int Room=Job->GetIntegerField(TEXT("room"));
        const FString Tag=FString::FromInt(I);
        if(!Has(TEXT("settled")+Tag))
        {
            const bool Begun=Has(TEXT("thread")+Tag);
            const bool Middle=Has(TEXT("witness")+Tag);
            const bool Found=Has(FString::Printf(TEXT("proof%d"),Room));
            IslandGoal=!Begun?I:!Middle?Job->GetIntegerField(TEXT("witness")):!Found?VeyResidents+Room:I;
            Task=Job->GetStringField(TEXT("name"))+TEXT("    /    ")+(!Begun?TEXT("Meet the client"):Job->GetStringField(!Middle?TEXT("before"):!Found?TEXT("middle"):TEXT("finish")));
            if(IslandGoal<VeyResidents)Task+=TEXT("   /   ")+IslandName(HarbourDistrict(IslandGoal));
            const int Station=IslandGoal<VeyResidents?IslandGoal+19:IslandStart()+Room;
            if(Stations.IsValidIndex(Station))Aim=Stations[Station].Id;
            return;
        }
        Investigation=-1;
    }
    if(IslandGoal>=VeyResidents)
    {
        const int Id=IslandGoal-VeyResidents;
        if(!Stations.IsValidIndex(IslandStart()+Id))return;
        Aim=Stations[IslandStart()+Id].Id;
        Task=IslandName(Id/4)+TEXT("    /    ")+Uppers[ShopStart+Id].Name;
        return;
    }
    if(!Stations.IsValidIndex(19+IslandGoal))return;
    const auto& To=Stations[19+IslandGoal];
    Aim=To.Id;
    FString Who=To.Name.Left(To.Name.Find(TEXT("/"))<0?To.Name.Len():To.Name.Find(TEXT("/"))).TrimStartAndEnd();
    Task=IslandName(HarbourDistrict(IslandGoal))+TEXT("    /    ")+Who;
    if(!Has(TEXT("depotopen")))Task+=Has(TEXT("islandvote"))?TEXT("    /    Hearing ready"):FString::Printf(TEXT("    /    %d of 3 names"),Signatures());
}
void ATideHUD::IslandMap(float X,float Y)
{
    HarbourBook(X,Y);
}
void ATidePawn::WaterTour()
{
    if(Clock<InputTime || FScreenshotRequest::IsScreenshotRequested())return;
    auto Fail=[this](const TCHAR* Why)
    {
        UE_LOG(LogTemp,Error,TEXT("TORRID WATER FAIL step=%d %s station=%d node=%s at %s"),InputStep,Why,Focus,*Node,*Position.ToString());
        FPlatformMisc::RequestExit(false);
    };
    auto Glide=[&](FVector Goal)
    {
        const FVector2D A(Position),B(Goal);
        for(int K=1;K<=560;++K)
        {
            const auto Next=FMath::Lerp(A,B,K/560.);
            if(!StreetMove(FVector2D(Position),Next).Equals(Next,.01))return false;
            Position=FVector(Next,EyeLevel());
        }
        return true;
    };
    if(InputStep==0)
    {
        Marks.Add(TEXT("medic"));EnterCity(true);Talk(TEXT(""));bClean=true;
        if(!bCity || ShopStart!=26 || Uppers.Num()!=50)return Fail(TEXT("survey"));
    }
    const int I=InputStep/3;
    auto Screen=[&](const FString& Id)
    {
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/(Id+TEXT(".png")),true,false);
    };
    if(I<6)
    {
        const auto& ServiceSpan=Uppers[19+I];
        if(InputStep%3==0)
        {
            Talk(ServiceSpan.Panel());Act(Options.Num()-2);Resume();
            if(FloorIndex!=19+I || !Position.Equals(ServiceSpan.Spawn))return Fail(TEXT("bridge entry"));
            View.Yaw+=I%2?68.:32.;View.Pitch=-6;
            InputTime=Clock+.58f;
        }
        if(InputStep%3==1)Screen(FString::Printf(TEXT("Bridge%02d"),I));
        if(InputStep%3==2)
        {
            if(!Glide(ServiceSpan.Desk-FVector(112*ServiceSpan.Sign,0,0)) || LocalLift()!=ServiceSpan.Other)return Fail(TEXT("crossing"));
            View=(ServiceSpan.Desk-Position).Rotation();MoveInCourt(0.f);
            if(Focus!=Stations.Num()-1)return Fail(TEXT("far control"));
            LookAtStation(Focus);Act(0);
            if(Upstairs())return Fail(TEXT("far doorway"));
        }
    }
    else if(I<12)
    {
        // Cross the canal at each link, visiting the six islands on foot.
        static constexpr int Order[]={0,1,3,2,4,5};
        const int D=Order[I-6];
        if(InputStep%3==0)
        {
            if(I==6){Ferry();Resume();}
            if(!Islands() || !Glide(Pier(D)))return Fail(TEXT("island crossing"));
            bClean=true;
            View=FRotator(6,(D%2?-1.:1.)*(D==3?124.:38.),0);
            InputTime=Clock+1.08f;
        }
        if(InputStep%3==1)Screen(FString::Printf(TEXT("Island%02d"),D));
        if(InputStep%3==2)
        {
            const auto Start=Position;
            const auto To=Stations[19+D].At;
            if(!Glide(To+(Start-To).GetSafeNormal2D()*134.))return Fail(TEXT("worker route"));
            View=(To-Position).Rotation();MoveInCourt(0.f);
            if(Focus!=19+D)return Fail(TEXT("worker focus"));
            LookAtStation(Focus);Act(0);Act(0);
            if(!Glide(Start) || !Has(FString::Printf(TEXT("quaymet%d"),D)))return Fail(TEXT("conversation"));
            Checkpoint();Resume();
            if(!Islands() || !Position.Equals(Start) || bSaveError)return Fail(TEXT("ferry restore"));
        }
    }
    else if(I<18)
    {
        if(InputStep%3==0)
        {
            const int J=I-12;
            IslandGoal=J;Position=Pier(J)+FVector(0,0,167);Talk(FString::Printf(TEXT("dockhand%02d"),J));
            bClean=false;InputTime=Clock+1.03f;
        }
        if(InputStep%3==1)
        {
            if(!bFocusedPortrait)return Fail(TEXT("portrait"));
            Screen(FString::Printf(TEXT("IslandCast%02d"),I-12));
        }
        if(InputStep%3==2){Talk(TEXT(""));bClean=true;}
    }
    else if(I<26)
    {
        if(InputStep%3==0)
        {
            // Survey both sides of the port and the main civic landmarks.
            static constexpr double Views[][5]={
                {-7.18,31.09,1.76,5,20},{-26,34,1.71,4,128},{26,34,1.72,4,-128},
                {-26,0,1.71,7,126},{16,-1.38,1.77,5,180},{26,-34,1.69,8,131},
                {-26,-34,1.7,7,-56},{-43.81,0,1.6,4,-28}};
            const double* V=Views[I-18];
            Position=FVector(35000+100*V[1],24000+100*V[0],100*V[2]);View=FRotator(V[3],V[4],0);
            InputTime=Clock+.71f;
        }
        if(InputStep%3==1)Screen(FString::Printf(TEXT("Canal%02d"),I-18));
    }
    else if(InputStep==78)
    {
        if(Signatures()!=5 || !Has(TEXT("islandvote")))return Fail(TEXT("petition"));
        for(int Option=1;Option<=2;Option++)
        {
            Marks.Remove(TEXT("depotopen"));Marks.Remove(TEXT("depotbeds"));Marks.Remove(TEXT("depotwork"));
            Talk(TEXT("dockhand02"));Act(Option);Act(0);Resume();
            if(!Has(TEXT("depotopen")) || Has(TEXT("depotbeds"))!=(Option==1) || Has(TEXT("depotwork"))!=(Option==2))
                return Fail(TEXT("ruling"));
        }
        bClean=false;Page(EPage::Book);InputTime=Clock+.52f;
    }
    else if(InputStep==79)Screen(TEXT("IslandChart"));
    else
    {
        Ferry();
        if(!bCity || Upstairs() || !Position.Equals(FVector(30300,0,167)) || !Has(TEXT("depotwork")))return Fail(TEXT("return run"));
        UE_LOG(LogTemp,Display,TEXT("TORRID WATER PASS 6 bridges 6 islands 6 speakers 5 signatures 2 rulings"));
        FPlatformMisc::RequestExit(false);return;
    }
    ++InputStep;
}

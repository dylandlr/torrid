#include "Tide.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace LifeCheck
{
    void Photo(const FString& Id)
    {
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/(Id+TEXT(".png")),true,false);
    }
}
void ATidePawn::DriverTour()
{
    if(Clock<InputTime || FScreenshotRequest::IsScreenshotRequested())return;
    auto Fail=[this](const TCHAR* Why)
    {
        UE_LOG(LogTemp,Error,TEXT("TORRID DRIVER FAIL step=%d %s veh=%d at %s"),InputStep,Why,Vehicle,*Position.ToString());
        FPlatformMisc::RequestExit(false);
    };
    if(InputStep==0)
    {
        Marks.Add(TEXT("medic"));Ferry();bClean=false;InputTime=Clock+.75;
    }
    else if(InputStep<=8)
    {
        if(InputStep==5){Park();if(!Has(TEXT("cabfare2")))return Fail(TEXT("cab arrival"));}
        const bool Boat=InputStep>4;
        const int Travel=Boat?210:80;
        const int Tick=(InputStep-1)%4;
        if(Tick==0)
        {
            Position=Pier(0)+FVector(0,0,167);
            Board(Boat?6:0);
            const auto Start=Position;
            for(int I=0;I<Travel;I++)Pilot(1.f/60,1,0,false);
            if((Position-Start).Size2D()<99. || !RouteClear(Position,View.Yaw,false))return Fail(TEXT("embark"));
            InputTime=Clock+.57f;
        }
        if(Tick==1)LifeCheck::Photo(Boat?TEXT("Launch"):TEXT("Cab"));
        if(Tick==2)
        {
            for(int N=Travel;N<262;++N)Pilot(1.f/60,1,0,false);
            const auto Stop=Position;
            for(int I=0;I<140;++I)Pilot(1.f/60,0,0,true);
            if(DriveSpeed!=0 || (Position-Stop).Size2D()<10 || Position.X>=36700)return Fail(TEXT("braking"));
            const auto Place=Position;
            Checkpoint();Resume();
            if(DriveSpeed!=0 || !Position.Equals(Place) || Sailing()!=Boat || Driving()==Boat)return Fail(TEXT("resume"));
            for(int I=0;I<34;++I)Pilot(1.f/60,-1,.35,false);
            if((Position-Place).Size2D()<12 || FMath::Abs(FMath::UnwindDegrees(View.Yaw-180.))<1)return Fail(TEXT("reverse helm"));
            bBonnet=true;InputTime=Clock+.45f;
        }
        if(Tick==3)
        {
            LifeCheck::Photo(Boat?TEXT("Bow"):TEXT("Bonnet"));
        }
    }
    else
    {
        Park();
        for(int I=0;I<9;I++)
        {
            Position=Pier(I<6?I:2*(I-6))+FVector(0,0,167);
            Board(I);
            if(Vehicle!=I || !RouteClear(Position,View.Yaw,false))return Fail(TEXT("fleet"));
            const auto From=Position;
            for(int J=0;J<1230;J++)Pilot(.016f,1,0,false);
            if(!RouteClear(Position,View.Yaw,false) || DriveSpeed!=0 || (From-Position).Size2D()<1700)return Fail(TEXT("boundary"));
            Park();
            if(Vehicle!=-1 || !StreetMove(FVector2D(Position),FVector2D(Position)).Equals(FVector2D(Position),.01))return Fail(TEXT("walk"));
        }
        if(Funds()<2)return Fail(TEXT("fare"));
        Checkpoint();Resume();
        UE_LOG(LogTemp,Display,TEXT("TORRID DRIVER PASS 6 cars 3 boats braking steering reverse collision and resume"));
        FPlatformMisc::RequestExit(false);return;
    }
    InputStep++;
}

void ATidePawn::CityTour()
{
    if(Clock<InputTime || FScreenshotRequest::IsScreenshotRequested())return;
    auto Fail=[this](const TCHAR* Why)
    {
        UE_LOG(LogTemp,Error,TEXT("TORRID COUNTERS FAIL step=%d %s node=%s focus=%d pos=%s"),InputStep,Why,*Node,Focus,*Position.ToString());
        FPlatformMisc::RequestExit(false);
    };
    auto Approach=[&](FVector Goal)
    {
        const FVector2D Start(Position),End(Goal);
        for(int J=1;J<=120;++J)
        {
            const auto Next=FMath::Lerp(Start,End,J/120.);
            if(!StreetMove(FVector2D(Position),Next).Equals(Next,.01))return false;
            Position=FVector(Next,EyeLevel());
        }
        return true;
    };
    auto Use=[&](int N)
    {
        View=(Stations[N].At-Position).Rotation();MoveInCourt(0);
        if(Focus!=N)return false;
        LookAtStation(N);return true;
    };
    if(InputStep==0)
    {
        Marks.Add(TEXT("clerk"));Ferry();bClean=true;
        if(!Islands() || Uppers.Num()!=50 || Ties.Num()!=6 || Stock.Num()!=12)return Fail(TEXT("manifest"));
    }
    const int I=InputStep/3;
    if(I<24)
    {
        const auto& R=Uppers[ShopStart+I];
        if(InputStep%3==0)
        {
            Position=R.Outside;
            if(!Use(IslandStart()+I) || !HarbourRoom() || FloorIndex!=ShopStart+I)return Fail(TEXT("entry"));
            Resume();
            if(!HarbourRoom() || !Position.Equals(R.Spawn))return Fail(TEXT("restore"));
            View=FRotator(-4,0,0);
            InputTime=Clock+.46f;
        }
        if(InputStep%3==1)LifeCheck::Photo(FString::Printf(TEXT("Counter%02d"),I));
        if(InputStep%3==2)
        {
            if(!Approach(R.Desk-FVector(118,0,0)) || !Use(Stations.Num()-1) || Node!=R.Id)return Fail(TEXT("counter"));
            Act(0);
            if(!Has(R.Proof()) || State!=EPage::Walk)return Fail(TEXT("record"));
            if(!Approach(R.Spawn) || !Use(IslandStart()) || !Islands() || !Position.Equals(R.Outside))return Fail(TEXT("exit"));
            UE_LOG(LogTemp,Display,TEXT("TORRID SHOP %d %s"),I,*R.Name);
        }
    }
    else if(InputStep==72)
    {
        for(int K=0;K<6;++K)
        {
            const FString Tag=FString::FromInt(K);
            Talk(FString::Printf(TEXT("dockhand%02d_request"),K));Act(0);
            if(!Has(TEXT("thread")+Tag))return Fail(TEXT("thread"));
            const int Other=Ties[K]->GetIntegerField(TEXT("witness"));
            Talk(Other==2?FString(TEXT("dockhand02_docket")):FString::Printf(TEXT("dockhand%02d"),Other));
            const auto Testimony=FString::Printf(TEXT("dockhand%02d_testimony"),Other);
            const int Choice=Answers.IndexOfByPredicate([&](const auto& Row){return Row->GetStringField(TEXT("to"))==Testimony;});
            if(Choice<0)return Fail(TEXT("witness not offered"));
            Act(Choice);Act(0);
            if(!Has(TEXT("witness")+Tag))return Fail(TEXT("testimony"));
            Talk(FString::Printf(TEXT("dockhand%02d_verdict"),K));Act(K%2);Act(0);
            if(!Has(TEXT("settled")+Tag))return Fail(TEXT("outcome"));
        }
        if(!CrewBonus(TEXT("crow")) || !CrewBonus(TEXT("hound")) || Funds()!=6)return Fail(TEXT("standing"));
        for(int Shop:{21,23,13,22})
        {
            OpenShop(Shop);Talk(Uppers[FloorIndex].Id);Act(0);Act(0);StreetReturn();
        }
        Checkpoint();Resume();
        if(!Has(TEXT("crowkit"))||!Has(TEXT("houndkit"))||!Has(TEXT("stock13"))||!Has(TEXT("stock22"))||Funds()!=4)return Fail(TEXT("trade"));
        bClean=false;Previous=EPage::Walk;Page(EPage::Book);ChartPage=1;ChartCursor=16;InputTime=Clock+.34;
    }
    else if(InputStep<=77)
    {
        if(InputStep%2==1)LifeCheck::Photo(FString::Printf(TEXT("Chart%d"),ChartPage));
        else {ChartPage++;ChartCursor=ChartPage==2?6:3;InputTime=Clock+.34;}
    }
    else
    {
        Back();Ferry();
        UE_LOG(LogTemp,Display,TEXT("TORRID COUNTERS PASS 24 returns 6 cases 2 crew benefits 2 purchases 3 charts"));
        FPlatformMisc::RequestExit(false);return;
    }
    ++InputStep;
}

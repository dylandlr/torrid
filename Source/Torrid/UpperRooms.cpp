#include "Tide.h"
#include "TideAudio.h"
#include "ProceduralMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace HousePlan
{
    using FNumbers=TArray<TSharedPtr<FJsonValue>>;
    FVector World(const FNumbers& Values)
    {
        return FVector(35000+100*Values[1]->AsNumber(),100*Values[0]->AsNumber(),100*Values[2]->AsNumber());
    }
    FBox2D Footprint(const FNumbers& B)
    {
        return FBox2D(FVector2D(35000+100*B[1]->AsNumber(),100*B[0]->AsNumber()),
                      FVector2D(35000+100*B[3]->AsNumber(),100*B[2]->AsNumber()));
    }
    FHouseFloor Entry(const FTideRow& Row)
    {
        FHouseFloor R;
        R.Home=Row->GetIntegerField(TEXT("home"));
        R.Sign=Row->GetNumberField(TEXT("sign"));
        R.Spawn=World(Row->GetArrayField(TEXT("spawn")));
        R.Lift=World(Row->GetArrayField(TEXT("lift")));
        return R;
    }
}
void ATidePawn::ReadHouses(const FTideRow& Data)
{
    for(const auto& Value:Data->GetArrayField(TEXT("landings")))
        Landings.Add(HousePlan::Entry(Value->AsObject()));
    auto Atlas=Data->GetArrayField(TEXT("upper"));
    Atlas.Append(Data->GetArrayField(TEXT("passages")));
    ShopStart=Atlas.Num();
    Atlas.Append(Data->GetArrayField(TEXT("harbour")));
    for(const auto& Value:Atlas)
    {
        const auto& Row=Value->AsObject();
        auto Room=HousePlan::Entry(Row);
        Room.Id=Row->GetStringField(TEXT("id"));
        Room.Name=Row->GetStringField(TEXT("name"));
        Row->TryGetNumberField(TEXT("other"),Room.Other);
        Room.Level=Row->GetIntegerField(TEXT("level"));
        if(Room.Level==5)
        {
            Room.Shop=Uppers.Num()-ShopStart;
            Room.StreetDoor=HousePlan::World(Row->GetArrayField(TEXT("door")));
            Room.Outside=HousePlan::World(Row->GetArrayField(TEXT("return")));
            Room.Description=Row->GetStringField(TEXT("desc"));
        }
        Room.Resident=Row->GetIntegerField(TEXT("resident"));
        Room.Title=Row->GetStringField(TEXT("title"));
        Room.Z=100.*Row->GetNumberField(TEXT("z"));
        Room.Bounds=HousePlan::Footprint(Row->GetArrayField(TEXT("bounds"))).ExpandBy(-24.);
        Room.Desk=HousePlan::World(Row->GetArrayField(TEXT("focus")));
        for(const auto& Wall:Row->GetArrayField(TEXT("walls")))
            Room.Walls.Add(HousePlan::Footprint(Wall->AsArray()).ExpandBy(23.));
        for(const auto& Lamp:Row->GetArrayField(TEXT("lights")))
        {
            const auto& A=Lamp->AsArray();
            auto* Bulb=NewObject<UPointLightComponent>(this);
            Bulb->SetupAttachment(GetRootComponent());
            Bulb->SetMobility(EComponentMobility::Movable);
            Bulb->SetRelativeLocation(HousePlan::World(A));
            Bulb->SetCastShadows(false);
            Bulb->SetLightColor(FLinearColor(A[3]->AsNumber(),A[4]->AsNumber(),A[5]->AsNumber()));
            Bulb->SetIntensity(A[6]->AsNumber());
            Bulb->SetAttenuationRadius(100*A[7]->AsNumber());
            Bulb->SetSourceRadius(35);
            Bulb->SetVisibility(false);
            Bulb->RegisterComponent();
            Room.Lamps.Add(HouseLights.Add(Bulb));
        }
        Uppers.Add(MoveTemp(Room));
    }
}
void ATidePawn::ClearFloor()
{
    Vehicle=INDEX_NONE;Embarked=INDEX_NONE;DriveSpeed=Steering=EnginePulse=SteerLook=0;bBonnet=false;
    if(Upstairs())
    {
        if(HarbourRoom())if(auto* C=Shapes.FindRef(FString::Printf(TEXT("WdsParlour%d"),Uppers[FloorIndex].Shop)).Get())C->SetVisibility(false);
        if(Islands())
        {
            for(auto& Pair:Shapes)
                if(Pair.Key.StartsWith(TEXT("Bay")) || Pair.Key.StartsWith(TEXT("WdsCab")) ||
                   Pair.Key.StartsWith(TEXT("WdsBoat")) || Pair.Key.StartsWith(TEXT("WdsFish")))
                    Pair.Value->SetVisibility(false);
            StreetHandBind.Reset();
            CrowdOffset.Init(FVector::ZeroVector,Rounds.Num());
        }
        for(int32 K:Uppers[FloorIndex].Lamps)HouseLights[K]->SetVisibility(false);
        Stations.SetNum(FMath::Min(Stations.Num(),VeyLiftStart+Landings.Num()));
    }
    FloorIndex=INDEX_NONE;
    FieldAddress=-2;
    WalkLine.Reset();
}
void ATidePawn::UseHouseLift(const FString& Dest,bool Restoring)
{
    const int32 HomeId=FCString::Atoi(*Dest.Left(2));
    const int32 Landing=Landings.IndexOfByPredicate([&](const auto& R){return R.Home==HomeId;});
    const int32 Next=Uppers.IndexOfByPredicate([&](const auto& R){return R.Id==TEXT("loft")+Dest;});
    if(!bCity || (Landing<0 && (HomeId!=99 || Next<0)) || (Next<0 && !Dest.EndsWith(TEXT("_0"))))return;
    ClearFloor();
    FloorIndex=Next;
    const FHouseFloor& Room=Upstairs()?Uppers[Next]:Landings[Landing];
    if(Upstairs())
    {
        if(Islands())IslandArrival();
        else if(HarbourRoom())
        {
            Stations.Add({TEXT("@portexit"),TEXT("Back to the street"),Room.Lift,26});
            Stations.Add({Room.Id,Room.Title,Room.Desk,24});
            Marks.Add(FString::Printf(TEXT("visited%d"),Room.Shop));
        }
        else if(OnBridge())
        {
            Stations.Add({Room.Panel(),Homes[Room.Home].Name,Room.Lift,12});
            Stations.Add({FString::Printf(TEXT("hoist%02d"),Room.Other),Homes[Room.Other].Name,Room.Desk,12});
        }
        else
        {
        const auto& RecordRow=Story->GetObjectField(TEXT("nodes"))->GetObjectField(Room.Id);
        Stations.Add({Room.Panel(),TEXT("House lift"),Room.Lift,12});
        Stations.Add({Room.Id,RecordRow->GetStringField(TEXT("speaker")),Room.Desk,18});
        }
        for(int32 K:Room.Lamps)HouseLights[K]->SetVisibility(true);
    }
    SetHarbourMeshes();
    Position=Room.Spawn;
    static constexpr float Looking[]={-19,17,-21,-15,20,15,-18,21,-20,16,-22,19,22,-19,24,-24,19,-15,21};
    View=FRotator(Upstairs()?-5.:0.,(Room.Sign>0?0.:180.)+(Upstairs()?Looking[FloorIndex%UE_ARRAY_COUNT(Looking)]:0.f),0.);
    if(Islands())View=FRotator(2,-90,0);
    else if(OnBridge())View=FRotator(0,Room.Sign>0?0.:180.,0.);
    Momentum=FVector2D::ZeroVector;
    Focus=INDEX_NONE;
    Quiet=0;
    if(Restoring)return;
    Talk(TEXT(""));
    Sound->Cue(TEXT("Lift"));
    if(!bTest)if(auto* PC=Cast<APlayerController>(GetController()))
        if(PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(1.f,0.f,.56f,FLinearColor::Black);
    Tip=9;NotifyTime=3;
    Notification=HarbourRoom()?Room.Name:Islands()?FString(TEXT("Net Wharf    /    The Six Islands")):Homes[Room.Home].Name+(Upstairs()?TEXT("   /   ")+Room.Name:FString(TEXT("   /   Street level")));
}
void ATidePawn::HouseMark(const FString& NewMark)
{
    for(const auto& Room:Uppers)
    {
        const int32 I=Room.Resident;
        if(I<0)continue;
        const FString Tag=FString::FromInt(I);
        const bool Done=NewMark==TEXT("solved")+Tag;
        if(!Done && NewMark!=TEXT("case")+Tag &&
            !(NewMark==Room.Proof() && Has(TEXT("case")+Tag) && !Has(TEXT("solved")+Tag)))continue;
        Errand=Done?INDEX_NONE:I;
        PersonIndex=I;
        FollowCitizen=!Done && Has(Room.Proof())?I:INDEX_NONE;
        Record=INDEX_NONE;
        WalkLine.Reset();FieldAddress=-2;
        Notification=Room.Title+(Done?TEXT("   /   Settled"):FollowCitizen>=0?TEXT("   /   Evidence found"):TEXT("   /   Enquiry opened"));
        Tip=12;NotifyTime=5;
        Sound->Cue(Done?TEXT("Chime"):TEXT("Find"));
        return;
    }
}
bool ATidePawn::HouseJournal()
{
    if(Upstairs())
    {
        const auto& Here=Uppers[FloorIndex];
        if(Islands()){IslandJournal();return true;}
        if(HarbourRoom()){ShopJournal();return true;}
        if(OnBridge()){Aim=Stations.Last().Id;Task=TEXT("Cross to ")+Homes[Here.Other].Name;return true;}
        const bool Found=Has(Here.Proof());
        Aim=Found?Here.Panel():Here.Id;
        Task=Found?FString(TEXT("Return to the lift")):TEXT("Inspect the ")+Stations.Last().Name.ToLower();
        if(Found && Here.Resident>=0 && FollowCitizen==Here.Resident)
            Task=TEXT("Take the lift down to find ")+Rounds[Here.Resident].Name;
        return true;
    }
    if(Errand<0)return false;
    for(const auto& Room:Uppers)if(Room.Resident==Errand)
    {
        if(Has(Room.Proof()))
        {
            FollowCitizen=Errand;
            Aim=FString::Printf(TEXT("neighbor%02d"),Errand);
            Task=Room.Title+TEXT("    /    Return to ")+Rounds[Errand].Name;
        }
        else
        {
            Record=Room.Home;
            Aim=Room.Panel();
            Task=FString::Printf(TEXT("%s    /    Floor %d    /    %s"),*Homes[Record].Name,Room.Level,*Room.Name);
        }
        return true;
    }
    return false;
}

void ATidePawn::UpperTour()
{
    if(Clock<InputTime || FScreenshotRequest::IsScreenshotRequested())return;
    auto Fail=[this](const TCHAR* Why)
    {
        UE_LOG(LogTemp,Error,TEXT("TORRID UPPER FAIL step=%d %s station=%d node=%s at %s"),InputStep,Why,Focus,*Node,*Position.ToString());
        FPlatformMisc::RequestExit(false);
    };
    if(InputStep==0)
    {
        Marks.Add(TEXT("medic"));EnterCity(true);Talk(TEXT(""));bClean=true;
        if(!bCity || Landings.Num()!=14 || ShopStart!=26 || Uppers.Num()!=50 || Rounds.Num()!=VeyResidents)
            return Fail(TEXT("inventory"));
    }
    const int I=InputStep/3;
    if(InputStep==3*19)
    {
        UseHouseLift(TEXT("10_2"));
        bClean=false;bDirectory=false;Previous=EPage::Walk;Page(EPage::Book);
        InputTime=Clock+.37f;++InputStep;return;
    }
    if(InputStep==3*19+1 || InputStep==3*19+3)
    {
        const FString Plate=Upstairs()?TEXT("LoftSurvey.png"):TEXT("Enquiries.png");
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/Plate,true,false);
        ++InputStep;InputTime=Clock+.15f;return;
    }
    if(InputStep==3*19+2)
    {
        UseHouseLift(TEXT("10_0"));Page(EPage::Book);bDirectory=true;PersonIndex=21;
        ++InputStep;InputTime=Clock+.37f;return;
    }
    if(I>=19)
    {
        int Resolved=0;
        for(const auto& Room:Uppers)if(Room.Resident>=0)
        {
            const FString Tag=FString::FromInt(Room.Resident);
            for(int Branch=0;Branch<2;++Branch)
            {
                Marks.Remove(TEXT("solved")+Tag);Marks.Remove(TEXT("first")+Tag);Marks.Remove(TEXT("second")+Tag);
                Marks.Remove(TEXT("case")+Tag);
                Talk(TEXT("neighbor")+Tag);
                Act(0);
                if(Node!=TEXT("neighbor")+Tag+TEXT("c") || Options.Num()!=3)return Fail(TEXT("early discovery"));
                Act(2);
                Talk(TEXT("neighbor")+Tag);Act(0);Act(Branch);Act(0);
                Resume();
                if(!Has(TEXT("solved")+Tag) || !Has((Branch?TEXT("second"):TEXT("first"))+Tag) ||
                    Has((Branch?TEXT("first"):TEXT("second"))+Tag) || State!=EPage::Walk || Errand>=0)
                    return Fail(TEXT("case outcome"));
                ++Resolved;
            }
        }
        if(Resolved!=12 || !Has(TEXT("chime1")) || !Has(TEXT("chime2")) || !Has(TEXT("chime3")))
            return Fail(TEXT("campaign"));
        UE_LOG(LogTemp,Display,TEXT("TORRID UPPER PASS 19 rooms 14 lifts 12 verdicts 3 trials"));
        FPlatformMisc::RequestExit(false);return;
    }
    const auto& Room=Uppers[I];
    const int J=Landings.IndexOfByPredicate([&](const auto& R){return R.Home==Room.Home;});
    if(J<0)return Fail(TEXT("missing landing"));
    auto Interact=[&](FVector At,const FString& Key)
    {
        View=(At-Position).Rotation();Momentum=FVector2D::ZeroVector;
        MoveInCourt(0.f);
        if(!Stations.IsValidIndex(Focus) || Stations[Focus].Id!=Key)return false;
        LookAtStation(Focus);
        return State==EPage::Speak && Node==Key;
    };
    if(InputStep%3==0)
    {
        if(Room.Resident>=0)
        {
            Talk(FString::Printf(TEXT("neighbor%02d"),Room.Resident));Act(0);Act(1);
            if(Errand!=Room.Resident || Aim!=Room.Panel() || Record!=Room.Home)return Fail(TEXT("house guidance"));
        }
        Position=Landings[J].Spawn;
        if(!Interact(Landings[J].Lift,Room.Panel()))return Fail(TEXT("call button"));
        Act(Room.Level);
        if(FloorIndex!=I || !Position.Equals(Room.Spawn) || State!=EPage::Walk)return Fail(TEXT("arrival"));
        Resume();
        if(bSaveError || FloorIndex!=I || !Position.Equals(Room.Spawn))return Fail(TEXT("resume upstairs"));
        bClean=true;InputTime=Clock+.88f;
    }
    else if(InputStep%3==1)
    {
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Loft%02d.png"),I),true,false);
        InputTime=Clock+.11f;
    }
    else
    {
        auto WalkTo=[&](FVector Goal)
        {
            const FVector2D A(Position),B(Goal);
            for(int K=1;K<=88;++K)
            {
                const auto Next=FMath::Lerp(A,B,K/88.);
                if(!StreetMove(FVector2D(Position),Next).Equals(Next,.01))return false;
                Position=FVector(Next,EyeLevel());
            }
            return true;
        };
        if(!WalkTo(Room.Desk-FVector(Room.Sign*118,0,0)))return Fail(TEXT("desk approach"));
        if(!Interact(Room.Desk,Room.Id))return Fail(TEXT("desk focus"));
        Act(0);
        if(!Has(Room.Proof()) || (Room.Resident>=0 && FollowCitizen!=Room.Resident))return Fail(TEXT("proof"));
        if(!WalkTo(Room.Spawn))return Fail(TEXT("return aisle"));
        if(WorkshopTrial() && Room.Level==1)
        {
            StartBell(false);
            if(!Bell.Active || Bell.Workshop!=WorkshopTrial())return Fail(TEXT("trial entry"));
            for(int K=0;K<2500 && !Bell.Result;K++)
            {
                for(auto& M:Bell.Moths)if(M.Health>0){View=(M.At-Position).Rotation();break;}
                BellStep(.033f,1,true);
            }
            if(Bell.Result!=1 || Bell.Kills!=9)return Fail(TEXT("trial"));
            LeaveBell();Resume();
            if(FloorIndex!=I || !Position.Equals(Room.Spawn) || !Has(FString::Printf(TEXT("chime%d"),WorkshopTrial())))return Fail(TEXT("trial reward"));
        }
        if(!Interact(Room.Lift,Room.Panel()))return Fail(TEXT("down button"));
        Act(0);
        if(Upstairs() || !Position.Equals(Landings[J].Spawn))return Fail(TEXT("ground return"));
        UE_LOG(LogTemp,Display,TEXT("TORRID UPPER ROOM %d %s"),I,*Room.Name);
    }
    ++InputStep;
}

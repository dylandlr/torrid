#include "Tide.h"
#include "Misc/Paths.h"
#include "TideAudio.h"
#include "Components/PointLightComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Misc/FileHelper.h"
#include "ProceduralMeshComponent.h"
#include "Serialization/JsonSerializer.h"

namespace District
{
    using FList=TArray<TSharedPtr<FJsonValue>>;
    FVector Place(const FList& Values)
    {
        return FVector(35000+100*Values[1]->AsNumber(),100*Values[0]->AsNumber(),100*Values[2]->AsNumber());
    }
    FString Flag(int32 Id){return FString::Printf(TEXT("read%02d"),Id);}
    // Independent cloth streamers. UV3 caches rest lateral offset and
    // height on the CPU. All copies of a seam have the same rest position.
    void Pennants(UProceduralMeshComponent* Group,float Clock)
    {
        if(!Group)return;
        for(int S=0;S<Group->GetNumSections();++S)
        {
            auto* Surface=Group->GetProcMeshSection(S);
            auto& Original=Surface->ProcVertexBuffer;
            TArray<FVector> V,Normals;
            V.Reserve(Original.Num()); Normals.Reserve(Original.Num());
            for(auto& Point:Original)
            {
                if(Point.UV3.Y==0)Point.UV3=FVector2D(Point.Position.Y,Point.Position.Z);
                const double X=Point.Position.X,Y=Point.UV3.X,Z=Point.UV3.Y;
                const double Cross=X-3200.*FMath::RoundToInt(X/3200.);
                const double Off=(Cross+400.)*.25;
                const double A=FMath::Abs(Y)-Off;
                const double Anchor=A<1350.?900.:A<2100.?1800.:A<2700.?2400.:3000.;
                const double Depth=FMath::Clamp((Y-FMath::Sign(Y)*(Anchor+Off))*.05,0.,1.);
                const double P=Clock*2.74+X*.008-Y*.0108-Depth*.85;
                const double Wave=.31+.19*FMath::Sin(P)+.105*FMath::Sin(1.64*P+X*.025-Depth);
                const double Length=Depth*(55.+10.*Depth);
                V.Emplace(X,Y+Length*(FMath::Sin(Wave)-.30769),Z+Length*(.9515-FMath::Cos(Wave)));
                if(V.Num()%3==0)
                {
                    int N=V.Num();
                    FVector Normal=FVector::CrossProduct(V[N-1]-V[N-3],V[N-2]-V[N-3]).GetSafeNormal();
                    Normals.Add(Normal); Normals.Add(Normal); Normals.Add(Normal);
                }
            }
            Group->UpdateMeshSection(S,V,Normals,{},{},{},{},{},{});
        }
    }
}
void ATidePawn::InitCity()
{
    LoadRounds();
    ResetRounds();
    FString Source;
    FTideRow Data;
    if(!FFileHelper::LoadFileToString(Source,*(FPaths::ProjectContentDir()/TEXT("Models/Streets.json"))) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Source),Data)) return;
    ReadHouses(Data);
    for(auto& Name:Data->GetArrayField(TEXT("districts"))) Wards.Add(Name->AsString());
    for(auto& Entry:Data->GetArrayField(TEXT("homes")))
    {
        auto House=Entry->AsObject();
        auto& Door=House->GetArrayField(TEXT("door"));
        Doorways.Add(FVector(35000+100*Door[1]->AsNumber(),100*Door[0]->AsNumber(),150));
        Homes.Add({House->GetStringField(TEXT("id")),House->GetStringField(TEXT("name")),District::Place(House->GetArrayField(TEXT("focus"))),18});
    }
    for(auto& Item:Data->GetArrayField(TEXT("walls")))
    {
        auto& B=Item->AsArray();
        Walls.Add(FBox2D(FVector2D(35000+100*B[1]->AsNumber(),100*B[0]->AsNumber()),
                         FVector2D(35000+100*B[3]->AsNumber(),100*B[2]->AsNumber())).ExpandBy(23.));
    }
    for(auto& Item:Data->GetArrayField(TEXT("lights")))
    {
        auto& L=Item->AsArray();
        auto* C=NewObject<UPointLightComponent>(this);
        C->SetupAttachment(GetRootComponent());
        C->SetMobility(EComponentMobility::Movable);
        C->SetRelativeLocation(District::Place(L));
        C->SetCastShadows(false);
        C->SetLightColor(FLinearColor(L[3]->AsNumber(),L[4]->AsNumber(),L[5]->AsNumber()));
        C->SetIntensity(L[6]->AsNumber());
        C->SetAttenuationRadius(100*L[7]->AsNumber());
        C->SetSourceRadius(18);
        C->SetVisibility(false);
        C->RegisterComponent();
        StreetLights.Add(C);
    }
}
void ATidePawn::EnterCity(bool Enter)
{
    if(!Enter)
    {
        SwitchArea(false);
        Position=FVector(-1300,0,167); View=FRotator(11,0,0);
        return;
    }
    if(!bCityBuilt && Homes.Num()==18 && Wards.Num()==6 && Rounds.Num()==VeyResidents) bCityBuilt=LoadStreets();
    if(!bCityBuilt){Notification=TEXT("The city lift is out of service.");NotifyTime=4;return;}
    ClearFloor();
    bCity=true;bDeck=false;bVault=false;bMarket=false;
    Echo=Quiet=0;Focus=INDEX_NONE;Record=INDEX_NONE;
    Position=FVector(30300,0,167);
    View=FRotator(6,0,0);
    Momentum=FVector2D::ZeroVector;
    WalkLine.Reset();
    Stations=Homes;
    Stations.Add({TEXT("exitCity"),TEXT("Lift to the Exchange"),{30100,0,140},55});
    for(int i=0;i<VeyResidents;i++)
    {
        FString Key=FString::Printf(TEXT("neighbor%02d"),i);
        const FTideRow* Row=nullptr;
        if(Story->GetObjectField(TEXT("nodes"))->TryGetObjectField(Key,Row))
            Stations.Add({Key,(*Row)->GetStringField(TEXT("speaker")),FVector::ZeroVector,4});
    }
    for(const auto& Landing:Landings)
        Stations.Add({Landing.Panel(),TEXT("House lift"),Landing.Lift,12});
    Tip=15;NotifyTime=4;
    Notification=TEXT("Bell Street    /    The Six Wards");
    Sound->SetLocation(4);
}
FVector2D ATidePawn::StreetMove(FVector2D Start,FVector2D To) const
{
    // Blocking volumes are authored in the same coordinates as the wall and furniture meshes.
    if(!Islands() && !HarbourRoom())
    {
        To.X=FMath::Clamp(To.X,30100.,39900.);
        To.Y=FMath::Clamp(To.Y,-3890.,3890.);
    }
    if(Upstairs())
    {
        const auto& Limit=Uppers[FloorIndex].Bounds;
        To.X=FMath::Clamp(To.X,Limit.Min.X,Limit.Max.X);
        To.Y=FMath::Clamp(To.Y,Limit.Min.Y,Limit.Max.Y);
    }
    auto Can=[this](FVector2D P)
    {
        for(const auto& Wall:(Upstairs()?Uppers[FloorIndex].Walls:Walls)) if(Wall.IsInside(P)) return false;
        return true;
    };
    if(Can(To))return To;
    FVector2D Slide(To.X,Start.Y);
    if(Can(Slide))return Slide;
    Slide=FVector2D(Start.X,To.Y);
    return Can(Slide)?Slide:Start;
}
int32 ATidePawn::Traces() const
{
    int32 Count=0;
    for(int i=0;i<18;i++) if(Has(District::Flag(i)))Count++;
    return Count;
}
int32 ATidePawn::WardCount() const
{
    int32 Count=0;
    for(int i=0;i<18;i+=3)
        if(Has(District::Flag(i)) || Has(District::Flag(i+1)) || Has(District::Flag(i+2))) Count++;
    return Count;
}
FString ATidePawn::StreetName() const
{
    if(Islands())return IslandName((Position.Y>24000?1:0)+(Position.X>36700?0:Position.X>33300?2:4));
    if(Upstairs())return Uppers[FloorIndex].Name;
    double X=Position.Y/100,Y=Position.X/100-350;
    int Row=Y>16?0:Y>-16?1:2;
    if(FMath::Abs(X)<5.7)return TEXT("Bell Street");
    if(FMath::Abs(Y-32+32*Row)<3.34)return Row==0?TEXT("Hospital Reach"):Row==1?TEXT("Shuttle Row"):TEXT("Fare Street");
    if(FMath::Abs(X)>33)return X>0?TEXT("The Sun Promenade"):TEXT("Wake Walk");
    int Id=Row*2+int(X>0);
    if(FMath::Abs(FMath::Abs(X)-19.5)<2.1)
    {
        const TCHAR* Lanes[]={TEXT("Splint Lane"),TEXT("Pollen Cut"),TEXT("Pin Alley"),TEXT("Pip's Passage"),TEXT("Linn Lane"),TEXT("Notary's Cut")};
        return Lanes[Id];
    }
    return Wards[Id];
}
void ATidePawn::StreetJournal()
{
    int Count=WardCount(),Seen=Traces();
    Notes.Reset();
    Notes.Add(FString::Printf(TEXT("The Empty Seat    /    %d of 6 wards     ·     %d of 18 records"),Count,Seen));
    if(Count==6)
    {
        Notes.Add(TEXT("The six entries add up to a pilot's day rate. Once a week my mother gave up her pay to keep a seat for a child without papers."));
        Notes.Add(TEXT("Odo wrote a zero in place of a name. He left room in the book for the child to write it later."));
    }
    else Notes.Add(TEXT("Find one blue zero in each ward. The six marks were once part of a single account."));
    Notes.Add(TEXT("The lift at the foot of Bell Street returns to the Exchange."));
    if(HouseJournal())return;
    if(!Homes.IsValidIndex(Record) || Has(District::Flag(Record)))
    {
        Record=INDEX_NONE;
        double Best=1.e20;
        for(int i=0;i<Homes.Num();i++)
        {
            if(Has(District::Flag(i))) continue;
            int Start=i/3*3;
            bool Known=Has(District::Flag(Start))||Has(District::Flag(Start+1))||Has(District::Flag(Start+2));
            double Rank=(Doorways[i]-Position).Size2D()+(Known?20000:0);
            if(Rank<Best){Record=i;Best=Rank;}
        }
    }
    if(Rounds.IsValidIndex(FollowCitizen) && Stations.IsValidIndex(19+FollowCitizen))
    {
        Aim=Stations[19+FollowCitizen].Id;
        Task=FString::Printf(TEXT("Find %s"),*Rounds[FollowCitizen].Name);
        return;
    }
    Aim=Record<0?TEXT("exitCity"):Homes[Record].Id;
    Task=Record<0?TEXT("Every record found. Return to the Exchange."):
        Wards[Record/3]+TEXT("    /    ")+Homes[Record].Name;
}
void ATidePawn::TrackRecord()
{
    if(Islands()){ChartTrack((IslandGoal+1)%8);return;}
    if(HarbourRoom()){ShopJournal();return;}
    Errand=INDEX_NONE;
    FollowCitizen=INDEX_NONE;
    bDirectory=false;
    FieldAddress=-2;
    for(int n=1;n<=Homes.Num();n++)
    {
        int i=(Record+n)%Homes.Num();
        if(!Has(District::Flag(i))){Record=i;break;}
    }
    StreetJournal();Tip=8;Sound->Cue(TEXT("Select"));
}
void ATidePawn::StreetUpdate(float Dt)
{
    if(bCityLit!=bCity)
    {
        bCityLit=bCity;
        for(auto& Part:Shapes) if(Part.Value && Part.Value->ComponentHasTag(TEXT("Ward"))) Part.Value->SetVisibility(bCity);
        for(auto& Light:StreetLights)Light->SetVisibility(bCity);
        SetHarbourMeshes();
        if(Sun && !bMarket)Sun->SetRelativeRotation(bCity?FRotator(-36,213,0):FRotator(-13,198,0));
        if(Ambient && !bMarket && !bVault)Ambient->SetIntensity(bCity?.69f:.48f);
        StreetTime=1;
    }
    if(!bCity)return;
    if(Islands())IslandTraffic();
    int32 Goal=Record;
    if(StreetFeet.IsValidIndex(FollowCitizen))
    {
        Goal=18+FollowCitizen;
        if((FollowTarget-StreetFeet[FollowCitizen]).SizeSquared2D()>2601.)
        {
            FieldAddress=-2;
            FollowTarget=StreetFeet[FollowCitizen];
        }
    }
    if(!Upstairs() && (FieldAddress!=Goal || WalkLine.Num()<2 || (Position-WalkLine[0]).SizeSquared2D()>625.))
        PlanStreet(Position,Goal);
    for(int i=0;i<2;i++)
        if(auto* Hand=Shapes.FindRef(i?TEXT("WdsHand1"):TEXT("WdsHand0")).Get())
            Hand->SetRelativeRotation(FRotator(0,0,i?Clock*.68+92:Clock*8.16));
    // The foundry bell swings on its yoke. Its clapper trails the shell.
    const float Toll=FMath::Pow(.5f+.5f*FMath::Sin(Clock*.37f),4.f);
    if(auto* BellBody=Shapes.FindRef(TEXT("WdsBell")).Get())
        BellBody->SetRelativeRotation(FRotator((1.2f+19.f*Toll)*FMath::Sin(Clock*2.18f),0,0));
    if(auto* Tongue=Shapes.FindRef(TEXT("WdsToll")).Get())
        Tongue->SetRelativeRotation(FRotator((1.4f+29.f*Toll)*FMath::Sin(Clock*2.18f-.58f),0,0));
    if(FMath::FloorToInt((Clock-Dt)*24.)!=FMath::FloorToInt(Clock*24.))
        District::Pennants(Shapes.FindRef(TEXT("WdsPennants")).Get(),Clock);
    const float Wind=Clock*38.f+11.4f*FMath::Sin(Clock*.87f);
    for(int i=0;i<2;i++)
        if(auto* Mill=Shapes.FindRef(i?TEXT("WdsMill1"):TEXT("WdsMill0")).Get())
            Mill->SetRelativeRotation(FRotator(0,0,i?Wind:-Wind*.82f));
    for(int32 i=0;i<StreetPeople.Num() && i+19<Stations.Num();++i)
        Stations[i+19].At=StreetPeople[i];
    if(Islands() && State==EPage::Walk)IslandJournal();
    if(State!=EPage::Walk || Driving() || Sailing())return;
    StreetTime-=Dt;
    if(StreetTime<=0)
    {
        const TCHAR* Beds[]={TEXT("WardChime"),TEXT("WardBird"),TEXT("WardHammer"),TEXT("WardLoom"),TEXT("WardWood"),TEXT("WardCoin")};
        int Row=Position.X>36600?0:Position.X>33400?1:2;
        int Id=Row*2+int(Position.Y>0);
        Sound->Cue(Beds[Id]);StreetTime=5.2f+FMath::RandRange(0.f,4.f);
    }
}

bool ATidePawn::VisibleAcrossStreet(FVector Spot) const
{
    // Ignore the last few centimetres at the target, including the lectern itself.
    const FVector2D Start(Position),Delta=FVector2D(Spot)-Start;
    const int Samples=FMath::FloorToInt(Delta.Size()/10.);
    for(int Step=1;Step<Samples-2;Step++)
    {
        const FVector2D Pt=Start+Delta*(double(Step)/Samples);
        for(const auto& Box:(Upstairs()?Uppers[FloorIndex].Walls:Walls))
            if(Box.IsInside(Pt) && !Box.IsInside(FVector2D(Spot)) && Box.ExpandBy(-21.).IsInside(Pt))
                return false;
    }
    return true;
}

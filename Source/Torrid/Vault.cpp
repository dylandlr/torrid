#include "Tide.h"
#include "Misc/Paths.h"
#include "Materials/MaterialInterface.h"
#include "TideAudio.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Misc/FileHelper.h"
#include "ProceduralMeshComponent.h"
#include "Serialization/JsonSerializer.h"

namespace Sluice
{
    FVector Point(double X, double Y, double Z)
    {
        return {100*Y-300,100*X,100*Z-6800};
    }

    int Setting(const ATidePawn* A,const FString& Name)
    {
        for(int i=0;i<4;i++) if(A->Has(Name+FString::FromInt(i))) return i+1;
        return 0;
    }
}

void ATidePawn::InitVault()
{
    using namespace Sluice;
    FString Json;
    FTideRow Script;
    if(FFileHelper::LoadFileToString(Json,*(FPaths::ProjectContentDir()/TEXT("Models/Practical.json"))) &&
       FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Script))
    {
        for(auto& L:Script->GetArrayField(TEXT("lights")))
        {
            const auto& P=L->AsArray();
            if(P.Num()!=6) continue;
            auto* Light=NewObject<UPointLightComponent>(this);
            Light->SetupAttachment(GetRootComponent());
            Light->SetRelativeLocation(Point(P[0]->AsNumber(),P[1]->AsNumber(),P[2]->AsNumber()));
            Light->SetMobility(EComponentMobility::Movable);
            bool Warm=P[3]->AsString()==TEXT("gold");
            Light->SetLightColor(Warm?FLinearColor(1,.38f,.117f):FLinearColor(.074f,.67f,.92f));
            Light->SetCastShadows(false);
            Light->SetIntensity(P[4]->AsNumber()*3.25);
            Light->SetAttenuationRadius(P[5]->AsNumber()*114);
            Light->SetVolumetricScatteringIntensity(.36f);
            Light->SetSourceRadius(36);
            Light->RegisterComponent();
        }
    }
    Pool=NewObject<UProceduralMeshComponent>(this);
    Pool->SetupAttachment(GetRootComponent());
    Pool->SetRelativeLocation(Point(0,0,-1.10));
    Pool->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Pool->SetCastShadow(false);
    Pool->SetCanEverAffectNavigation(false);
    Pool->RegisterComponent();
    Pool->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Court/M_Pool.M_Pool")));
    Pool->CreateMeshSection(0,{{-2700,-2000,0},{-2700,2000,0},{2700,2000,0},{2700,-2000,0}},{0,1,2,0,2,3},
        {{0,0,1},{0,0,1},{0,0,1},{0,0,1}},{{0,0},{1,0},{1,1},{0,1}},TArray<FColor>(),
        {{0,1,0},{0,1,0},{0,1,0},{0,1,0}},false);
}

void ATidePawn::EnterVault(bool Enter)
{
    bCity=false;
    using namespace Sluice;
    bVault=Enter; bDeck=false; bMarket=false;
    Focus=INDEX_NONE; Tip=10; Echo=0;
    Momentum=FVector2D::ZeroVector;
    if(!Enter)
    {
        Stations=Exchange;
        Position=FVector(-1085,-579,167);
        View=FRotator(12,27,0);
        Sound->SetLocation(0);
        return;
    }
    Stations={
        {TEXT("return"),TEXT("Exchange lift"),Point(-1.8,-24,1.2),65},
        {TEXT("west"),TEXT("Sun gate"),Point(-10,-8.1,1.24),64},
        {TEXT("east"),TEXT("Moon gate"),Point(10,-8.1,1.24),64},
        {TEXT("book"),TEXT("Service archive"),Point(-18,-5.8,1.1),71},
        {TEXT("sun"),TEXT("Sun wheel"),Point(-12,4.45,1.32),105},
        {TEXT("moon"),TEXT("Moon wheel"),Point(12,4.45,1.32),105},
        {TEXT("bridge"),TEXT("Bridge lever"),Point(2,-5.3,1.21),72},
        {TEXT("keeper"),TEXT("The Keeper"),Point(0,17.5,1.99),142}
    };
    GateL=Has(TEXT("westopen"))?1:0;
    GateR=Has(TEXT("eastopen"))?1:0;
    Crossing=Has(TEXT("span"))?1:0;
    Water=0;
    Position=Point(0,-23,1.67);
    View=FRotator(9,0,0);
    Sound->SetLocation(2);
}

void ATidePawn::VaultJournal()
{
    const int L=Sluice::Setting(this,TEXT("sun")), R=Sluice::Setting(this,TEXT("moon"));
    auto Number=[](int N){ return N?FString::FromInt(N):FString(TEXT("–")); };
    Advice=FString::Printf(TEXT("SUN   %s       /       MOON   %s"),*Number(L),*Number(R));
    if(Has(TEXT("seed")) || Has(TEXT("shelter")))
    {
        Aim=TEXT("return");
        Task=TEXT("Return to the Exchange by the south lift.");
    }
    else if(Has(TEXT("span")))
    {
        Aim=TEXT("keeper");
        Task=TEXT("Cross the bridge. Meet the Keeper in the north chapel.");
    }
    else if(!Has(TEXT("mosaic")))
    {
        Aim=TEXT("bridge"); Task=TEXT("Study the mosaic beside the bridge lever.");
    }
    else if(!Has(TEXT("westopen")) && !Has(TEXT("bookread")) && !L)
    {
        Aim=TEXT("west"); Task=TEXT("Open the sun gate or look for a passage on the west wall.");
    }
    else if(!L || (!Has(TEXT("tested")) && L!=3))
    {
        Aim=TEXT("sun"); Task=TEXT("Set the west wheel to match the sun mosaic.");
    }
    else if(!Has(TEXT("eastopen")))
    {
        Aim=TEXT("east"); Task=TEXT("Find a way through the east gate.");
    }
    else if(!R || (!Has(TEXT("tested")) && R!=2))
    {
        Aim=TEXT("moon"); Task=TEXT("Set the east wheel to match the moon mosaic.");
    }
    else
    {
        Aim=TEXT("bridge"); Task=TEXT("Pull the bridge lever at the end of the central pier.");
    }
    Notes.Insert(FString::Printf(TEXT("Cistern settings    /    Sun %s    ·    Moon %s"),*Number(L),*Number(R)),0);
}

bool ATidePawn::VaultAction(const FString& Key)
{
    for(FString Stem:{FString(TEXT("sun")),FString(TEXT("moon"))})
        if(Key.StartsWith(Stem) && Key.Len()==Stem.Len()+1 && FChar::IsDigit(Key[Stem.Len()]))
        {
            for(int i=0;i<4;i++) Marks.Remove(Stem+FString::FromInt(i));
            const TCHAR* WheelKey=Stem==TEXT("sun")?TEXT("WestWheel"):TEXT("EastWheel");
            Sound->CueOn(TEXT("Gate"),Shapes.FindRef(WheelKey).Get());
            Marks.Add(Key);
            Marks.Remove(TEXT("tested"));
            return true;
        }
    if(Key==TEXT("westopen")||Key==TEXT("eastopen")||Key==TEXT("span"))
    {
        const TCHAR* Gate=Key==TEXT("span")?TEXT("VaultBridge"):Key==TEXT("westopen")?TEXT("WestGate"):TEXT("EastGate");
        Sound->CueOn(TEXT("Gate"),Shapes.FindRef(Gate).Get());
    }
    if(Key==TEXT("bookread")||Key==TEXT("seed")) Sound->Cue(TEXT("Chime"));
    return false;
}

FVector2D ATidePawn::VaultMove(FVector2D Start,FVector2D Desired) const
{
    auto Free=[this](FVector2D V)
    {
        double X=V.Y,Y=V.X+300, A=FMath::Abs(X);
        if(A<=260 && Y>=-2550 && Y<=-1720) return true;
        if(A<=1554 && Y>=-1855 && Y<=-1342) return true;
        if(A<=254 && Y>=-1440 && Y<=-448) return true;
        if(A<=157 && Crossing>.98f && Y>=-510 && Y<=862) return true;
        if(A<=550 && Y>=843 && Y<=1940) return true;
        if(A>=938 && A<=1457 && Y>=-1450 && Y<=548)
        {
            if(FMath::Abs(Y+700)<85) return FMath::Abs(A-1200)<178 && (X<0?GateL:GateR)>.54f;
            return true;
        }
        if(X>=-1850 && X<=-1395 && ((Y>=-1152 && Y<=-950)||(Y>=-350 && Y<=-148))) return true;
        return X>=-1850 && X<=-1640 && Y>=-1152 && Y<=-148;
    };
    FVector2D P=Start;
    if(Free({Desired.X,P.Y})) P.X=Desired.X;
    if(Free({P.X,Desired.Y})) P.Y=Desired.Y;
    return P;
}

void ATidePawn::UpdateVault(float Dt)
{
    if(!Ambient || !Sun || !Pool) return;
    const bool InVault=bVault && State!=EPage::Title && State!=EPage::Confirm;
    if(bBelow!=InVault)
    {
        bBelow=InVault;
        Ambient->SetIntensity(bBelow?.37f:.48f);
        Mist->SetRelativeLocation(FVector(0,0,bBelow?-6770:-450));
        Mist->SetFogHeightFalloff(bBelow?.184f:.153f);
        Mist->SetFogDensity(bBelow?.058f:.032f);
        Mist->SetVolumetricFogAlbedo(bBelow?FColor(105,178,194):FColor(235,217,186));
        Eye->PostProcessSettings.AutoExposureBias=bBelow?.51f:-.9f;
        Sun->SetVisibility(!bBelow);
    }
    for(auto& Item:Shapes)
    {
        // The arena owns these meshes, including the frame after leaving a trial.
        if(Item.Value && (Item.Value->ComponentHasTag(TEXT("NinthBell")) ||
            Item.Value->ComponentHasTag(TEXT("Citizen")) || Item.Value->ComponentHasTag(TEXT("Ward")))) continue;
        const bool VaultPart=Item.Key.StartsWith(TEXT("Vault"))||Item.Key.StartsWith(TEXT("East"))||Item.Key.StartsWith(TEXT("West"));
        bool Show=bCity?false:bMarket?Item.Key==TEXT("Quay"):Item.Key!=TEXT("Quay") && VaultPart==InVault;
        if(Item.Key!=TEXT("Mercy") && Item.Value && Item.Value->IsVisible()!=Show)
            Item.Value->SetVisibility(Show);
    }
    Pool->SetVisibility(InVault);
    if(!InVault) return;
    Mist->SetFogInscatteringColor(FLinearColor(.045f,.152f,.201f));
    GateL=FMath::FInterpConstantTo(GateL,Has(TEXT("westopen"))?1.f:0.f,Dt,.65f);
    GateR=FMath::FInterpConstantTo(GateR,Has(TEXT("eastopen"))?1.f:0.f,Dt,.65f);
    Crossing=FMath::FInterpConstantTo(Crossing,Has(TEXT("span"))?1.f:0.f,Dt,.39f);
    Water=FMath::Max(0.f,Water-Dt*.53f);
    Pool->SetRelativeLocation(Sluice::Point(0,0,-1.10+Water*1.37+.035*FMath::Sin(Clock*1.3f)));
    auto Height=[this](const TCHAR* Name,float Z)
    {
        if(auto* C=Shapes.FindRef(Name).Get())
        {
            FVector P=C->GetRelativeLocation(); P.Z=Z; C->SetRelativeLocation(P);
        }
    };
    Height(TEXT("WestGate"),-6800+500*FMath::SmoothStep(0.f,1.f,GateL));
    Height(TEXT("EastGate"),-6800+500*FMath::SmoothStep(0.f,1.f,GateR));
    Height(TEXT("VaultBridge"),-7200+400*FMath::SmoothStep(0.f,1.f,Crossing));
    auto Spin=[this,Dt](const TCHAR* Name,float Angle)
    {
        if(auto* C=Shapes.FindRef(Name).Get())
            C->SetRelativeRotation(FMath::RInterpTo(C->GetRelativeRotation(),FRotator(0,0,Angle),Dt,4));
    };
    Spin(TEXT("WestWheel"),90.f*Sluice::Setting(this,TEXT("sun")));
    Spin(TEXT("EastWheel"),-90.f*Sluice::Setting(this,TEXT("moon")));
    Spin(TEXT("VaultIris"),Clock*1.45f+Crossing*60);
}

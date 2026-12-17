#include "Tide.h"
#include "TideAudio.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Misc/FileHelper.h"
#include "ProceduralMeshComponent.h"
#include "Serialization/JsonSerializer.h"

namespace Quayside
{
    FVector Loc(double X, double Y, double Z)
    {
        return {100*Y-35000,100*X,100*Z};
    }

    UPointLightComponent* Lamp(ATidePawn* A,FVector Pos,FLinearColor Tone,float Power,float Radius)
    {
        auto* L=NewObject<UPointLightComponent>(A);
        L->SetupAttachment(A->GetRootComponent());
        L->SetMobility(EComponentMobility::Movable);
        L->SetRelativeLocation(Pos);
        L->SetLightColor(Tone);
        L->SetIntensity(Power);
        L->SetAttenuationRadius(Radius);
        L->SetCastShadows(false);
        L->SetSourceRadius(21);
        L->RegisterComponent();
        return L;
    }
}

int32 ATidePawn::Funds() const
{
    return HarbourEarnings()+int(Has(TEXT("qfruit")))+int(Has(TEXT("qcloth")))+int(Has(TEXT("qvotive")))
        -int(Has(TEXT("qfeed")))-2*int(Has(TEXT("qcopy")))-int(Has(TEXT("qpost")));
}

void ATidePawn::InitMarket()
{
    using namespace Quayside;
    FString Source;
    FTideRow Data;
    if(!FFileHelper::LoadFileToString(Source,*(FPaths::ProjectContentDir()/TEXT("Models/Market.json"))) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Source),Data)) return;
    for(auto& Road:Data->GetArrayField(TEXT("walkways")))
    {
        TArray<float> Strip;
        for(auto& V:Road->AsArray()) Strip.Add(V->AsNumber()*100);
        if(Strip.Num()==6) Streets.Add(Strip);
    }
    for(auto& Object:Data->GetArrayField(TEXT("blocks")))
    {
        const auto& V=Object->AsArray();
        if(V.Num()==3) Obstacles.Emplace(V[1]->AsNumber()*100-35000,V[0]->AsNumber()*100,V[2]->AsNumber()*100);
    }
    for(auto& Light:Data->GetArrayField(TEXT("lights")))
    {
        const auto& V=Light->AsArray();
        if(V.Num()!=6) continue;
        Lamp(this,Loc(V[0]->AsNumber(),V[1]->AsNumber(),V[2]->AsNumber()),
            V[3]->AsString()==TEXT("gold")?FLinearColor(1,.44f,.14f):FLinearColor(.19f,.84f,1),V[4]->AsNumber()*1.73,V[5]->AsNumber()*100);
    }
    SearchBeam=Lamp(this,Loc(10,20,6),FLinearColor(1,.42f,.08f),3100,535);
}

void ATidePawn::EnterMarket(bool Enter)
{
    bCity=false;
    using namespace Quayside;
    bVault=false;bDeck=false;bMarket=Enter;
    Focus=INDEX_NONE;Tip=10;Echo=0;Quiet=0;Alert=0;Attention=0;Vigil=0;
    Momentum=FVector2D::ZeroVector;
    if(!Enter)
    {
        Stations=Exchange;
        Position=FVector(-1140,589,167);
        View=FRotator(11,-27,0);
        Sound->SetLocation(0);
        return;
    }
    Stations={
        {TEXT("quay_lift"),TEXT("Market lift"),Loc(-3,-26,1.22),66},
        {TEXT("fruit_handcart"),TEXT("Fruit cart"),Loc(-9,-18,1.06),121},
        {TEXT("dyer"),TEXT("Dyer's stall"),Loc(11,-10,1.05),96},
        {TEXT("winch"),TEXT("Heron winch"),Loc(-11,-3,1.17),96},
        {TEXT("watch_box"),TEXT("East archive"),Loc(10,20,4.93),117},
        {TEXT("signet"),TEXT("Registry seal"),Loc(-10,26,4.78),117},
        {TEXT("shrine"),TEXT("Wayside shrine"),Loc(0,23,4.73),88},
        {TEXT("quay_ledger"),TEXT("Dock ledger"),Loc(-15,-7,1),101}
    };
    Position=Loc(0,-25,1.67);
    View=FRotator(8,0,0);
    Sound->SetLocation(3);
}

void ATidePawn::MarketJournal()
{
    if(Has(TEXT("qclosed"))) { Aim=Has(TEXT("qreply"))?TEXT("quay_lift"):TEXT("shrine"); Task=Has(TEXT("qreply"))?TEXT("Ride the south lift back to the Exchange."):TEXT("Read the reply at the shrine or return to the Exchange."); }
    else if(!Has(TEXT("qcase"))) { Aim=TEXT("fruit_handcart");Task=TEXT("Look for the fruit cart on the west bank."); }
    else if(!Has(TEXT("qsum"))) { Aim=TEXT("quay_ledger");Task=TEXT("Follow the west alley to the dock ledger."); }
    else if(!Has(TEXT("qmarks"))) { Aim=TEXT("dyer");Task=TEXT("Cross to the dyer's stall on the east bank."); }
    else if(!Has(TEXT("qfile")))
    {
        Aim=Alert>0?TEXT("winch"):TEXT("watch_box");
        Task=Alert>0?TEXT("Quiet the heron at the west winch or let it pass."):Has(TEXT("heronsleep"))?
            TEXT("Search the east archive on the upper quay."):TEXT("Slip into the east archive or distract the heron at the winch.");
    }
    else { Aim=TEXT("signet");Task=TEXT("Settle the account at the registry seal on the upper west quay."); }
    if(!Has(TEXT("qfile")) && !Has(TEXT("heronsleep")))
        Notes.Insert(TEXT("Clockwork heron  /  Hold Ctrl to move softly. Q dampens your steps. Open the archive before the eye fills."),0);
}

void ATidePawn::MarketAction(const FString& Key)
{
    if(!bMarket) return;
    int Delta=Key==TEXT("qcloth")||Key==TEXT("qfruit")||Key==TEXT("qvotive")?1:
        Key==TEXT("qcopy")?-2:Key==TEXT("qfeed")||Key==TEXT("qpost")?-1:0;
    if(Key==TEXT("qfile") || Key==TEXT("heronsleep"))
    {
        Attention=0;Alert=0;Vigil=0;
    }
    if(Delta||Key==TEXT("qproof")||Key==TEXT("qfile")||Key==TEXT("heronsleep")||Key==TEXT("qclosed"))
    {
        Notification=Delta?FString::Printf(TEXT("%+d   COPPER"),Delta):Key==TEXT("qproof")?TEXT("TALLY VERIFIED"):
            Key==TEXT("qfile")?TEXT("RED PACKET RECOVERED"):Key==TEXT("heronsleep")?TEXT("HERON DIVERTED"):TEXT("SMALL CHANGE   /   RESOLVED");
        NotifyTime=3.8f;
        Sound->Cue(TEXT("Find"));
    }
}

bool ATidePawn::ApproachArchive()
{
    if(!bMarket||Has(TEXT("heronsleep"))||Has(TEXT("qfile"))) return true;
    if(Alert>0 || Attention>.88f)
    {
        Notification=TEXT("THE BOX IS LOCKED   /   LET THE HERON PASS");
        NotifyTime=2.7f;
        return false;
    }
    return true;
}

void ATidePawn::MarketMove(float Dt,FVector2D Start,FVector2D& Next,bool bListening)
{
    for(auto& B:Obstacles)
    {
        FVector2D Center(B.X,B.Y),D=Next-Center;
        if(D.SizeSquared()<B.Z*B.Z) Next=Center+D.GetSafeNormal()*B.Z;
    }
    double Floor=Position.Z-167+Quiet*47;
    auto Surface=[this,&Floor](double Y,double X)
    {
        Y+=35000;
        for(auto& R:Streets) if(X>=R[0] && X<=R[2] && Y>=R[1] && Y<=R[3])
        {
            Floor=FMath::Lerp(double(R[4]),double(R[5]),(Y-R[1])/(R[3]-R[1]));
            return true;
        }
        return false;
    };
    if(!Surface(Next.X,Start.Y)) Next.X=Start.X;
    if(!Surface(Next.X,Next.Y)) Next.Y=Start.Y;
    Surface(Next.X,Next.Y);
    Position=FVector(Next,Floor+167-Quiet*47);
    if(Has(TEXT("qfile"))||Has(TEXT("heronsleep"))) return;
    float Range=FVector::Dist2D(Position,Quayside::Loc(10,20,4.93));
    if(Alert>0)
    {
        Alert=FMath::Max(Alert-Dt,0.f);
        if(Alert<=0) {Attention=0;Refresh();}
    }
    Vigil=1-FMath::SmoothStep(295.f,1170.f,Range);
    const float Pace=float((Next-Start).Size())/FMath::Max(Dt,.0001f);
    const float Noise=FMath::Clamp(Pace/300.f,0.f,1.65f);
    const float Sensitivity=.71f+.29f*FMath::Cos(Clock*.59f);
    float Change=Vigil*Sensitivity*(.13f+Noise*(1-.81f*Quiet)*1.34f)*(bListening?.14f:1.f)-.17f;
    if(Alert<=0) Attention=FMath::Clamp(Attention+Dt*Change,0.f,1.f);
    if(Attention>=.999f && Alert<=0)
    {
        Sound->CueAt(TEXT("Alarm"),Quayside::Loc(10,20,4.93));
        Notification=TEXT("HERON ALERT   /   CROUCH OR HOLD Q");
        NotifyTime=3.7f;
        Alert=5.5f;
        Refresh();
    }
}

void ATidePawn::MarketShift(float Dt)
{
    if(!Sun||!Ambient) return;
    if(bMarketLighting!=bMarket)
    {
        bMarketLighting=bMarket;
        Sun->SetRelativeRotation(bMarket?FRotator(-39,-25,0):FRotator(-13,198,0));
        Ambient->SetIntensity(bMarket?.62f:.48f);
        Sky->SetScalarParameterValue(TEXT("Yaw"),bMarket?206:72);
    }
    if(SearchBeam) SearchBeam->SetVisibility(bMarket && !Has(TEXT("qfile")) && !Has(TEXT("heronsleep")));
    if(!bMarket) return;
    if(SearchBeam)
    {
        float Beat=FMath::Cos(Clock*5);
        SearchBeam->SetLightColor(Alert>0?FLinearColor(1,.035f,.01f):FLinearColor(.12f,.62f,1));
        SearchBeam->SetIntensity(2000+Attention*2400+Beat*(Alert>0?2200:180));
    }
}

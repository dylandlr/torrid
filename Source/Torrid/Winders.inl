#include "WinderSpring.h"
// What a Dryhand does besides walk: it runs down, waits for a hand on its key, wakes and speaks.
// The motion itself is in WinderSpring.h, PoseCitizens draws it, and this decides when.
namespace WinderLife
{
    constexpr double FirstStop=40.,NextStop=90.;    // seconds of street time between two that run down
    constexpr double Quiet=24.;                     // between two greetings
    constexpr double WakeLine=2.75;                 // the reeds are clear by then
    enum ELine { Hello, Stop, Wake };
    constexpr const TCHAR* Lines[]={TEXT("Hello"),TEXT("Stop"),TEXT("Wake")};
    constexpr int Takes[]={9,3,4},Skip[]={4,1,1};   // never the same line twice running
    const FVector Works(-11.,0.,38.);               // the key plate, from the hips
}

void ATidePawn::WinderSound(int32 I,const FString& Name,float Level,bool Head)
{
    if(!bWinderVoice)return;
    auto* Part=Shapes.FindRef(WalkerId(I)+(Head?TEXT("H"):TEXT("T"))).Get();
    if(!Part)return;
    Sound->WinderCue(Name,Part,Head?FVector(9.,0.,5.):WinderLife::Works,Level);
#if !UE_BUILD_SHIPPING
    if(WinderFrame<0 || !Region)return;
    const FVector Way=Part->GetComponentLocation()-Region->ReviewEye;
    UE_LOG(LogTemp,Display,TEXT("VEY WINDER SOUND %d %s %.2f %.2f %.2f"),WinderFrame,*Name,Level,Way.Size()*.01,
        FVector::DotProduct(FRotator(0,Region->ReviewAim.Yaw+90.,0).Vector(),Way.GetSafeNormal2D()));
#endif
}

void ATidePawn::WinderSay(int32 I,int32 Kind)
{
    using namespace WinderLife;
    auto& W=Winders[I];
    const FString Name=FString::Printf(TEXT("DH_%s%d"),Lines[Kind],(WinderTakes[Kind]++*Skip[Kind])%Takes[Kind]+1);
    const float Length=bWinderVoice?Sound->ClipLength(Name):0.f;
    if(Length<=0.f)return;
    W.Line=Name;W.LineAge=0.;W.LineEnds=Length;
    WinderSound(I,Name,.9f,true);
}

void ATidePawn::StopWinder(int32 I)
{
    if(!Winders.IsValidIndex(I) || Winders[I].Spring!=WinderSpring::Running)return;
    Winders[I].Spring=WinderSpring::Stopping;Winders[I].T=0.;
    WinderSound(I,TEXT("DH_Stop"),.62f,false);
    WinderSay(I,WinderLife::Stop);
    UE_LOG(LogTemp,Display,TEXT("VEY WINDER %d runs down"),I);
}

bool ATidePawn::WindWinder(int32 I)
{
    if(!Winders.IsValidIndex(I) || Winders[I].Spring!=WinderSpring::Off)return false;
    Winders[I].Spring=WinderSpring::Winding;Winders[I].T=0.;
    return true;
}

// Taken off the street, or sent on an errand somewhere else: whoever it was, it has been wound since.
void ATidePawn::RestWinder(int32 I)
{
    if(!Winders.IsValidIndex(I))return;
    auto& W=Winders[I];
    W.Spring=WinderSpring::Running;W.T=0.;W.Left=0.;W.Metres=1.e6;W.Line.Reset();
}

int32 ATidePawn::StoppedWinder() const
{
    if(!Region || !bWinders || Region->Floor>=0 || Region->Cab || Region->MapOpen || Region->Watch ||
        Region->Deliberate || Region->InspectKind>=0)return INDEX_NONE;
    const FVector EyeAt=Region->CopperEye();
    for(int32 I=0;I<Winders.Num();++I)
        if(Winders[I].Spring==WinderSpring::Off && StreetPeople.IsValidIndex(I))
        {
            const FVector Way=StreetPeople[I]-EyeAt;
            if(Way.Size2D()<190. && FVector::DotProduct(Way.GetSafeNormal2D(),Region->Look.Vector().GetSafeNormal2D())>.62)return I;
        }
    return INDEX_NONE;
}

void ATidePawn::StepWinders(float Dt)
{
    using namespace WinderSpring;
    if(Winders.Num()!=VeyResidents)
    {
        Winders.SetNum(VeyResidents);
        WinderStopDue=WinderLife::FirstStop;WinderTalkDue=5.;
    }
    int32 Busy=INDEX_NONE;
    bool Speaking=false;
    for(int32 I=0;I<Winders.Num();++I)
    {
        auto& W=Winders[I];
        if(!W.Line.IsEmpty())
        {
            W.LineAge+=Dt;
            // One that stands and speaks finishes the sentence before it goes on its way.
            if(W.Left>0. && W.Spring==Running)W.Wait+=Dt;
            if(W.LineAge>=W.LineEnds)W.Line.Reset();else Speaking=true;
        }
        if(W.Spring==Running)continue;
        Busy=I;
        const double Old=W.T;
        W.T+=Dt;
        W.Behind+=Dt*(1.-At(W.Spring,Old).Rate);
        auto Passed=[&](double When){return Old<=When && When<W.T;};
        if(W.Spring==Stopping)
        {
            for(int K=0;K<StopTicks;++K)if(Passed(StopTick(K)))WinderKeyGoal[I]+=6.f;
            if(W.T>=StopTime){W.Spring=Off;W.T=0.;}
        }
        else if(W.Spring==Winding)
        {
            for(int K=0;K<Strokes;++K)if(Passed(K*StrokeTime))
                WinderSound(I,FString::Printf(TEXT("DH_Wind%d"),K%3+1),.66f,false);
            if(W.T>=WindTime && !bWinderHold)
            {
                W.Spring=Waking;W.T=0.;
                WinderSound(I,TEXT("DH_Wake"),.6f,false);
            }
        }
        else if(W.Spring==Waking)
        {
            for(int K=0;K<16;++K)if(Passed(WakeTick(K)))WinderKeyGoal[I]+=6.f;
            if(Passed(WinderLife::WakeLine))WinderSay(I,WinderLife::Wake);
            if(W.T>=WakeTime)
            {
                W.Spring=Running;W.T=0.;WinderStopDue=WinderLife::NextStop;
                WinderTalkDue=FMath::Max(WinderTalkDue,WinderLife::Quiet);
            }
        }
    }
    // Reviews, films and shops stage their own.
    if(bClean || bTest || State!=EPage::Walk || Region->Floor>=0 || Region->Cab)return;
    const FVector Ahead=Region->Look.Vector().GetSafeNormal2D(),EyeAt=Region->CopperEye();
    auto InView=[&](int32 I){return StreetPeople.IsValidIndex(I) &&
        FVector::DotProduct((StreetPeople[I]-EyeAt).GetSafeNormal2D(),Ahead)>.7;};
    WinderStopDue-=Dt;WinderTalkDue-=Dt;
    int32 Tired=INDEX_NONE,Polite=INDEX_NONE;
    for(int32 I=0;I<Winders.Num();++I)
    {
        const auto& W=Winders[I];
        if(W.Spring!=Running || !W.Line.IsEmpty() || W.Metres>12. || !InView(I))continue;
        if(W.Metres<3.1 && (Polite<0 || W.Metres<Winders[Polite].Metres))Polite=I;
        // Only while it stands at its errand, with both feet planted and time left to run down in.
        if(W.Left>1.9 && W.Metres>2. && (Tired<0 || W.Metres<Winders[Tired].Metres))Tired=I;
    }
    if(WinderStopDue<=0. && Busy<0 && !Speaking && Tired>=0)StopWinder(Tired);
    else if(WinderTalkDue<=0. && !Speaking && Polite>=0)
    {
        WinderTalkDue=WinderLife::Quiet;
        WinderSay(Polite,WinderLife::Hello);
    }
}

// The lamps behind the eyes, and the little of their light that falls on the face and the hand near it.
void ATidePawn::LightWinder(int32 I,float Glow,const FVector& Front)
{
    auto& W=Winders[I];
    if(FMath::Abs(Glow-W.Lamp)>.004f)
    {
        W.Lamp=Glow;
        if(auto* Head=Shapes.FindRef(WalkerId(I)+TEXT("H")).Get())
            if(auto* Skin=Cast<UMaterialInstanceDynamic>(Head->GetMaterial(0)))Skin->SetScalarParameterValue(TEXT("Lamp"),Glow);
    }
    // The face keeps its lamp until the light has eased away, or it would drop in one frame as the spring takes hold.
    if(W.Spring!=WinderSpring::Running){WinderLit=I;WinderWant=Glow;WinderFront=Front;}
    else if(I==WinderLit){WinderWant=0.f;WinderFront=Front;}
}

void ATidePawn::ShineWinder(float Dt)
{
    WinderShine=FMath::FInterpTo(WinderShine,WinderLit==INDEX_NONE?0.f:WinderWant,Dt,2.5f);
    const bool Lit=WinderLit!=INDEX_NONE && WinderShine>.002f;
    if(Lit && !WinderLamp)
    {
        WinderLamp=NewObject<UPointLightComponent>(this);
        WinderLamp->SetupAttachment(GetRootComponent());
        WinderLamp->SetMobility(EComponentMobility::Movable);
        WinderLamp->SetCastShadows(false);
        WinderLamp->SetIntensityUnits(ELightUnits::Candelas);
        WinderLamp->SetLightColor(FLinearColor(1.f,.55f,.22f));
        WinderLamp->SetAttenuationRadius(130.f);
        WinderLamp->SetSourceRadius(4.f);
        WinderLamp->RegisterComponent();
    }
    if(WinderLamp)
    {
        if(Lit)WinderLamp->SetRelativeLocation(WinderFront);
        WinderLamp->SetIntensity(Lit?.1f*WinderShine:0.f);
    }
    if(!Lit && WinderWant<=0.f)WinderLit=INDEX_NONE;
    WinderWant=0.f; // asked for again by every pose, so one that is no longer posed fades out
}

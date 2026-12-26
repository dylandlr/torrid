// The sound of each steam shot in the air and where it lands. A source rides on every shot, and one is left at every hit;
// what is heard from there arrives as late as the air makes it. Files: <Gun>Shot_flight_01 to _04, _wall_ and _cicada_.
#include "ShotSound.h"
#include "Tide.h"
#include "TideAudio.h"
#include "Misc/Paths.h"

namespace ShotSound
{
    enum EKind{Flight,Wall,Living,Kinds};
    constexpr int32 Takes=4;
    struct FCarrier{TWeakObjectPtr<USceneComponent> At;int32 Serial=-1;bool Flying=false;};
    struct FSet
    {
        TWeakObjectPtr<ATidePawn> Owner;
        TArray<FString> Files[2][Kinds]; // the takes there are, for the pistol and the rotary gun
        FCarrier Air[12],Hit[8];
        int32 Serial=0,Struck=0,Turn=0;
        void Begin(ATidePawn* P)
        {
            *this=FSet();
            Owner=P;Serial=P->Bell.Serial;Struck=P->Bell.Struck;
            const TCHAR* const Names[]={TEXT("flight"),TEXT("wall"),TEXT("cicada")};
            int32 Found=0;
            for(int32 G=0;G<2;++G)for(int32 K=0;K<Kinds;++K)for(int32 N=1;N<=Takes;++N)
            {
                const FString Name=FString::Printf(TEXT("%sShot_%s_%02d"),G?TEXT("Capstan"):TEXT("Lacquer"),Names[K],N);
                if(!FPaths::FileExists(FPaths::ProjectContentDir()/TEXT("AudioSource")/(Name+TEXT(".wav"))) || !P->Sound->GunWarm(Name))continue;
                Files[G][K].Add(Name);++Found;
            }
            UE_LOG(LogTemp,Display,TEXT("TORRID SHOT sounds: %d files"),Found);
        }
        USceneComponent* Place(ATidePawn* P,FCarrier& C,const FVector& Where)
        {
            if(!C.At.IsValid())
            {
                auto* Part=NewObject<USceneComponent>(P);
                Part->SetupAttachment(P->GetRootComponent());
                Part->SetUsingAbsoluteLocation(true);Part->SetUsingAbsoluteRotation(true);Part->SetUsingAbsoluteScale(true);
                Part->RegisterComponent();
                C.At=Part;
            }
            C.At->SetWorldLocation(Where);
            return C.At.Get();
        }
        void Play(ATidePawn* P,EKind Kind,int32 Slot,USceneComponent* On,FName Group)
        {
            const auto& List=Files[Slot==SteamGun::RotarySlot][Kind];
            if(List.IsEmpty())return;
            const double Late=(On->GetComponentLocation()-P->Position).Size()*.01/SteamShot::Sound;
            P->Sound->GunCue(List[Turn++%List.Num()],On,NAME_None,Group,float(Late),false,true);
        }
        static FName Voice(int32 Serial){return FName(TEXT("ShotFlight"),Serial%64+1);}
        static FVector Cm(const SteamShot::V& A){return FVector(A.X*100,A.Y*100,A.Z*100);}
        void Step(ATidePawn* P)
        {
            const auto& B=P->Bell;
            if(B.Serial<Serial||B.Struck<Struck){Serial=B.Serial;Struck=B.Struck;for(auto& C:Air)C.Flying=false;}
            constexpr int32 Flying=UE_ARRAY_COUNT(B.Shots),Hits=UE_ARRAY_COUNT(B.Strikes);
            static_assert(Flying==UE_ARRAY_COUNT(Air) && Hits==UE_ARRAY_COUNT(Hit));
            for(int32 I=0;I<Flying;++I)
            {
                const auto& S=B.Shots[I];auto& C=Air[I];
                if(S.Live && S.Serial>Serial)
                {
                    C.Serial=S.Serial;C.Flying=true;
                    Play(P,Flight,S.Slot,Place(P,C,Cm(S.At)),Voice(S.Serial));
                }
                else if(C.Flying && S.Live && S.Serial==C.Serial)Place(P,C,Cm(S.At));
                else if(C.Flying){C.Flying=false;P->Sound->GunStop(Voice(C.Serial),.03f);}
            }
            Serial=B.Serial;
            for(Struck=FMath::Max(Struck,B.Struck-Hits);Struck<B.Struck;++Struck)
            {
                const auto& S=B.Strikes[Struck%Hits];
                Play(P,S.Target>=0?Living:Wall,S.Slot,Place(P,Hit[Struck%Hits],Cm(S.At)),TEXT("ShotHit"));
            }
        }
    } Set;
}

void TorridShotSound(ATidePawn* P)
{
    using namespace ShotSound;
    if(!P || !P->Sound || !P->Bell.Active)return;
    if(Set.Owner.Get()!=P)Set.Begin(P);
    Set.Step(P);
}

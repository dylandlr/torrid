// Draws what GunFX.h promises. The numbers come from GunFluid.h (liquids) and SteamShot.h (flight and splash), the look from
// Tools/GunOoze.ush, GunPulse.ush and GunSteam.ush, which Tools/import_gunfx.py turns into materials.
//
// Every part is a plain engine box whose material marches a ray through it, so nothing here needs a mesh of its own.
// The game thread only sets a few parameters. -NoGunFX turns it all off.
#include "GunFX.h"
#include "GunFluid.h"
#include "Tide.h"
#include "ThirdPersonView.h"
#include "Camera/CameraComponent.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "UObject/StrongObjectPtr.h"

namespace GunFX
{
    using FluidV=GunFluid::V;
    constexpr int32 Capstan=SteamGun::RotarySlot;
    constexpr double CloudLife=.70; // s a shot's steam lasts, as in gunfx.py's MUZZLE

    template<class T> T* Asset(const TCHAR* Path)
    {
        const FString Name=FPackageName::GetShortName(Path);
        return FPackageName::DoesPackageExist(Path)?LoadObject<T>(nullptr,*(FString(Path)+TEXT(".")+Name)):nullptr;
    }
    FVector Cm(const SteamGun::V& A){return FVector(A.X,A.Y,A.Z)*100;}
    FLinearColor Param(const FVector& A){return FLinearColor(float(A.X),float(A.Y),float(A.Z),0);}
    FLinearColor Param(double X,double Y,double Z){return FLinearColor(float(X),float(Y),float(Z),0);}
    double Ease(double T,double A,double B){return GunFluid::Ease(T,A,B);}

    // One liquid. Tank frame as in GunFluid.h, millimetres from the gun's origin: X muzzle, Y left, Z up.
    struct FGlass{FVector At,Half;int32 Kind;const TCHAR* Bone;const GunFluid::FTank& Tank;double Back;};
    const FGlass Green[]={
        {{-70.5,0,35.4},{12.6,7.7,7.7},0,TEXT("frame"),GunFluid::Tube,0},
        {{-93.7,12,-3.8},{9.6,7.4,8.5},1,TEXT("frame"),GunFluid::Window,1},
        {{-93.7,-12,-3.8},{9.6,7.4,8.5},1,TEXT("frame"),GunFluid::Window,1}};
    double VialX(int32 I){return 74.5-8.5*I;}
    const FVector Vial(2,2.02,4.1);
    constexpr double VialY=9.4,VialZ=-1.85;

    struct FPool
    {
        GunFluid::FState State;
        FTransform Rest;      // the glass on the resting gun, in the mesh's own space, cm
        FName Bone;
        FTransform BoneRest;
        TWeakObjectPtr<UStaticMeshComponent> Box;
        TStrongObjectPtr<UMaterialInstanceDynamic> Look;
        explicit FPool(const GunFluid::FTank& T):State(T){}
    };
    UStaticMeshComponent* Box(ATidePawn* P,USceneComponent* On,UMaterialInterface* Look,int32 Order)
    {
        auto* C=NewObject<UStaticMeshComponent>(P);
        C->SetupAttachment(On);
        C->SetStaticMesh(Asset<UStaticMesh>(TEXT("/Engine/BasicShapes/Cube")));
        C->SetMaterial(0,Look);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetGenerateOverlapEvents(false);
        C->SetCanEverAffectNavigation(false);
        C->SetCastShadow(false);
        C->SetTranslucentSortPriority(Order);
        C->SetVisibility(false);
        C->RegisterComponent();
        return C;
    }
    UMaterialInstanceDynamic* Dye(UMaterialInterface* From,ATidePawn* P){return UMaterialInstanceDynamic::Create(From,P);}

    struct FGunSet
    {
        TWeakObjectPtr<USkeletalMeshComponent> Gun;
        TArray<TUniquePtr<FPool>> Pools;
        TStrongObjectPtr<UMaterialInstanceDynamic> Skin; // the Black Lacquer's body, for the pulse
        int32 Slot=0;

        bool Begin(ATidePawn* P,const FGunLook& L,UMaterialInterface* Liquid)
        {
            Gun=L.Gun;Slot=L.Slot;
            const auto& Ref=L.Gun->GetSkeletalMeshAsset()->GetRefSkeleton();
            TArray<FTransform> Rest=Ref.GetRefBonePose();
            for(int32 I=0;I<Rest.Num();++I)if(const int32 Up=Ref.GetParentIndex(I);Up!=INDEX_NONE)Rest[I]=Rest[I]*Rest[Up];
            auto Add=[&](const FVector& At,const FVector& Half,int32 Kind,const TCHAR* Bone,const GunFluid::FTank& Tank,double Back)
            {
                const int32 Index=Ref.FindBoneIndex(Bone);
                if(Index==INDEX_NONE)return false;
                auto Pool=MakeUnique<FPool>(Tank);
                Pool->Bone=Bone;Pool->BoneRest=Rest[Index];
                // Unreal's Y is the gun's right. The box is 100 cm wide before scaling.
                Pool->Rest=FTransform(FQuat::Identity,FVector(At.X,-At.Y,At.Z)*.1,Half*.002)*FTransform(L.Fix.Inverse());
                Pool->Look.Reset(Dye(Liquid,P));
                auto* M=Pool->Look.Get();
                M->SetVectorParameterValue(TEXT("Half"),Param(Half));
                M->SetScalarParameterValue(TEXT("Kind"),float(Kind));
                M->SetScalarParameterValue(TEXT("Back"),float(Back));
                M->SetScalarParameterValue(TEXT("Thick"),Slot==Capstan?1.f:0.f);
                const bool G=Slot==Capstan;
                M->SetVectorParameterValue(TEXT("Deep"),G?Param(.0010,.018,.0030):Param(.0006,.020,.024));
                M->SetVectorParameterValue(TEXT("Mid"),G?Param(.010,.33,.030):Param(.004,.27,.24));
                M->SetVectorParameterValue(TEXT("Hot"),G?Param(.30,1.05,.16):Param(.18,.95,.85));
                Pool->Box=Box(P,L.Gun,M,1); // over the gun's own glass: under it the street's reflection washed the liquid out to grey. Veil lets some back.
                Pools.Add(MoveTemp(Pool));
                return true;
            };
            bool Good=true;
            if(Slot==Capstan)for(const auto& G:Green)Good&=Add(G.At,G.Half,G.Kind,G.Bone,G.Tank,G.Back);
            else for(int32 I=0;I<6;++I)Good&=Add(FVector(VialX(I),VialY,VialZ),Vial,2,TEXT("clip"),GunFluid::Vial,0);
            if(!Good){End();return false;}
            // The liquids baked into the model stand still, so they go.
            if(Slot==Capstan){L.Gun->HideBoneByName(TEXT("charge"),PBO_None);L.Gun->HideBoneByName(TEXT("medium"),PBO_None);}
            else
            {
                for(int32 I=0;I<6;++I)L.Gun->HideBoneByName(FName(*FString::Printf(TEXT("fill_%d"),I)),PBO_None);
                for(int32 I=0;I<L.Gun->GetNumMaterials();++I)
                    if(auto* Body=L.Gun->GetMaterial(I);Body && Body->GetName().StartsWith(TEXT("M_BlackLacquer")))
                    {
                        Skin.Reset(Dye(Body,P));L.Gun->SetMaterial(I,Skin.Get());
                        const FVector Ahead=L.Fix.UnrotateVector(FVector::ForwardVector);
                        Skin->SetVectorParameterValue(TEXT("PulseAhead"),Param(Ahead));
                    }
            }
            return true;
        }
        void End()
        {
            for(auto& Pool:Pools)if(Pool->Box.IsValid())Pool->Box->DestroyComponent();
            Pools.Reset();
        }
        void Show(bool On){for(auto& Pool:Pools)if(auto* C=Pool->Box.Get();C && C->IsVisible()!=On)C->SetVisibility(On);}

        void Step(const FGunLook& L)
        {
            using namespace GunFluid;
            const bool G=Slot==Capstan;
            const auto& Kit=SteamGun::Kit(Slot);
            const bool Loading=L.Reload>-Kit.Reach && L.Reload<Kit.ClipSeconds;
            const double Fire=L.Shot<.5&&!Loading?L.Shot:9,Lost=Surge(Fire),Flash=Fire<1?std::exp(-Fire/(G?.06:.05)):0;
            // The Capstan's tank drains while the relief valve is open and fills again (relief_opens, medium_fills).
            const double Full=G&&Loading?FMath::Max(1-Ease(L.Reload,.08,.34),Ease(L.Reload,1.72,2.12)):1;
            const double Charge=G?(Loading?Full:1-.012*L.Fired):FMath::Clamp(L.Left/6.,0.,1.);
            for(int32 I=0;I<Pools.Num();++I)
            {
                auto& Pool=*Pools[I];
                auto* C=Pool.Box.Get();auto* M=Pool.Look.Get();
                if(!C || !M)continue;
                const FTransform Moved=Pool.BoneRest.Inverse()*L.Gun->GetSocketTransform(Pool.Bone,RTS_Component);
                C->SetRelativeTransform(Pool.Rest*Moved);
                const FTransform World=C->GetComponentTransform();
                const FQuat Turn=World.GetRotation();
                const FVector At=World.GetLocation()*.01,X=Turn.GetForwardVector(),Y=-Turn.GetRightVector(),Z=Turn.GetUpVector();
                // Mirrored Y turns Unreal's left-handed axes into the right-handed ones GunFluid.h works in.
                const auto Right=[](const FVector& A){return FluidV{A.X,-A.Y,A.Z};};
                const FAxes Frame{Right(X),Right(Y),Right(Z)};
                Pool.State.Step(Right(At),Frame,L.Dt,Fire<.06?(G?6:14):0);
                const auto& S=Pool.State;
                const V Up=Frame.In(S.Up);
                double Level,Glow,Drop=0,Heat=Flash;bool On=true;
                if(G)
                {
                    const bool Tube_=I==0;
                    Level=Tube_?2.6-3.4*Lost-12*(1-Full):3.2-4.6*Lost-13*(1-Full);
                    Glow=Charge-(Tube_?.30:.35)*Lost;
                    // capsule_drops .026 to .106, then its charge spreads.
                    if(Tube_ && Fire<.7)Drop=Fire<.026?0:Fire<.106?(Fire-.026)/.08:FMath::Min(1+(Fire-.106)/.55,2.);
                    On=Full>.03;
                }
                else
                {
                    // Ampoules empty from the front. The one just fired still has its heat to give.
                    const bool Mine=I==L.Fired-1 && Fire<1;
                    const double Rest=Mine?Spend(Fire):I>=6-L.Left?1:0;
                    Level=3.9-7.3*(1-Rest);Glow=Rest;Heat=Mine?1.3*Flash:0;On=Rest>.004||Mine;
                }
                if(C->IsVisible()!=On)C->SetVisibility(On);
                M->SetVectorParameterValue(TEXT("Up"),Param(Up.X,Up.Y,Up.Z));
                const TPair<const TCHAR*,double> Values[]={{TEXT("Level"),Level},{TEXT("Hump"),S.Hump*1000},{TEXT("Froth"),S.Froth},{TEXT("Rise"),S.Rise*1000},
                    {TEXT("Drift"),S.Drift*1000},{TEXT("Film"),S.Film*1000},{TEXT("Glow"),FMath::Max(Glow,0.)},{TEXT("Heat"),Heat},{TEXT("Drop"),Drop},{TEXT("Clock"),FMath::Fmod(L.Clock,512.)}};
                for(const auto& Item:Values)M->SetScalarParameterValue(Item.Key,float(Item.Value));
            }
            if(auto* M=Skin.Get())
            {
                const int32 Used=FMath::Clamp(L.Fired-1,0,5),Next=FMath::Clamp(L.Fired,0,5);
                const bool Hot=Fire<.5;
                double Front=Hot?FMath::Min(Fire/.145,1.6):-1,Power=Hot?1.5*std::exp(-FMath::Max(0.,Fire-.12)/.10):0,Swell=Fire<3?Ring(Fire):0,Slow=.45*Charge*(L.Shot>=.45?Ease(L.Shot,.45,.8):0);
                // The golden lightning: how long ago it struck, which strike it is, how strong. Full at a shot, and faint with each slow pulse between shots.
                constexpr double Calm=1.8;
                const double Clock=FMath::Fmod(L.Clock,Calm*256);
                FVector Bolt=Hot?FVector(Fire,L.Fired,1):FVector(FMath::Fmod(Clock,Calm),FMath::FloorToDouble(Clock/Calm)+11,Slow*.9);
                if(Loading)
                {
                    // seams_light, reeds_wake: the new rail's latch shuts at 1.55 and the light runs back along the cracks.
                    const double T=L.Reload-1.55;Slow=0;Front=T>0?FMath::Min(T/.30,1.6):-1;Power=T>0?.9*std::exp(-FMath::Max(0.,T-.25)/.10):0;Swell=T>0?Ring(T):0;Bolt=FVector(FMath::Max(T,0.),9,T>0?.8:0);
                }
                M->SetVectorParameterValue(TEXT("PulseBolt"),Param(Bolt));
                M->SetVectorParameterValue(TEXT("PulseFrom"),Param(VialX(Loading?0:Hot?Used:Next),VialY,-2));
                const TPair<const TCHAR*,double> Values[]={{TEXT("PulseFront"),Front},{TEXT("PulsePower"),Power},{TEXT("PulseRest"),FMath::Fmod(Clock,Calm)/Calm*1.5-.1},{TEXT("PulseRestPower"),Slow},
                    {TEXT("PulseSwell"),Swell},{TEXT("PulseGain"),3.},{TEXT("PulseCharge"),Charge},{TEXT("PulseClock"),FMath::Fmod(L.Clock,512.)}};
                for(const auto& Item:Values)M->SetScalarParameterValue(Item.Key,float(Item.Value));
            }
        }
    };

    struct FPuff{TWeakObjectPtr<UStaticMeshComponent> Box;TStrongObjectPtr<UMaterialInstanceDynamic> Look;double Age=99,Life=0;};
    struct FWake{FPuff Puff;FVector From,To;double Speed=1;int32 Serial=0;bool Flying=false;};
    struct FStain{TWeakObjectPtr<UDecalComponent> Decal;TStrongObjectPtr<UMaterialInstanceDynamic> Look;double Age=99;};
    struct FCloud{FPuff Puff;double Spent=0;FVector Off=FVector::ZeroVector;FVector From=FVector::ZeroVector,Way=FVector::ForwardVector;};
    struct FDrop{FVector At,Way;double Radius,Age;};

    struct FAir
    {
        TWeakObjectPtr<ATidePawn> Owner;
        TStrongObjectPtr<UMaterialInterface> Liquid,Muzzle,Wake,Burst,Splat;
        TStrongObjectPtr<UTexture2D> Clouds[2];
        TUniquePtr<FGunSet> Guns[2];
        FCloud Muzzles[6]; // the Capstan fires every .17 s, so five clouds hang at once
        FPuff Bursts[6];
        TWeakObjectPtr<UPointLightComponent> Lit;
        double LitAge=9,LitPeak=0,LitGain=1;
        FWake Wakes[6];
        FStain Stains[12];
        TArray<FDrop> Drops;
        TWeakObjectPtr<UInstancedStaticMeshComponent> Wet;
        int32 Serial=0,Struck=0,NextMuzzle=0,NextBurst=0,NextWake=0,NextStain=0;
        double Warm=0; // s left of the warm-up
        bool Ready=false;

        bool Begin(ATidePawn* P)
        {
            Owner=P;Ready=false;
            if(!P->Eye || FParse::Param(FCommandLine::Get(),TEXT("NoGunFX")))return false;
            const TCHAR* const Folder=TEXT("/Game/Workshop/Armoury/FX/");
            auto Mat=[&](const TCHAR* Name){return Asset<UMaterialInterface>(*(FString(Folder)+Name));};
            Liquid.Reset(Mat(TEXT("M_GunLiquid")));Muzzle.Reset(Mat(TEXT("M_GunMuzzle")));Wake.Reset(Mat(TEXT("M_GunWake")));
            Burst.Reset(Mat(TEXT("M_GunBurst")));Splat.Reset(Mat(TEXT("M_GunSplat")));
            auto* Bead=Mat(TEXT("M_GunDrop"));
            Clouds[0].Reset(Asset<UTexture2D>(*(FString(Folder)+TEXT("T_GunCloud_Lacquer"))));
            Clouds[1].Reset(Asset<UTexture2D>(*(FString(Folder)+TEXT("T_GunCloud_Capstan"))));
            if(!Liquid || !Muzzle || !Wake || !Burst || !Splat || !Bead || !Clouds[0] || !Clouds[1])
            {
                UE_LOG(LogTemp,Display,TEXT("TORRID GUNFX off: run Tools/ImportGunFX.ps1"));
                return false;
            }
            auto Make=[&](FPuff& Puff,UMaterialInterface* From,int32 Order)
            {
                Puff.Look.Reset(Dye(From,P));Puff.Box=Box(P,P->GetRootComponent(),Puff.Look.Get(),Order);
                Puff.Box->SetUsingAbsoluteLocation(true);Puff.Box->SetUsingAbsoluteRotation(true);Puff.Box->SetUsingAbsoluteScale(true);
            };
            for(auto& A:Muzzles)Make(A.Puff,Muzzle.Get(),6);
            // The charge's own light, spread by the steam. A cloud half a metre wide does not get endlessly brighter as you come near it, as a point
            // would, so this light has a bounded falloff: Intensity is the lux at its middle, and (1-(d/Radius)^2)^2 of that at a distance d. It hangs
            // well ahead of the gun, near enough to the walls: at the muzzle it burned the barrel white and hardly reached them (trial8).
            // Dark metal shows it as a glare, not as light, so that part is turned down.
            auto* Glow=NewObject<UPointLightComponent>(P);
            Glow->SetupAttachment(P->GetRootComponent());Glow->SetUsingAbsoluteLocation(true);
            Glow->SetMobility(EComponentMobility::Movable);
            Glow->SetIntensityUnits(ELightUnits::Unitless);
            Glow->bUseInverseSquaredFalloff=false;Glow->LightFalloffExponent=2;Glow->SpecularScale=.1f;
            Glow->SetAttenuationRadius(1100);Glow->SetSourceRadius(10);
            Glow->SetCastShadows(false);Glow->SetVolumetricScatteringIntensity(0);
            Glow->SetIntensity(0);Glow->SetVisibility(false);Glow->RegisterComponent();
            Lit=Glow;LitAge=9;LitGain=1;
            FParse::Value(FCommandLine::Get(),TEXT("GunLight="),LitGain); // 0 turns it off, 2 doubles it
            for(auto& A:Bursts)Make(A,Burst.Get(),3);
            for(auto& A:Wakes)Make(A.Puff,Wake.Get(),4);
            for(auto& A:Stains)
            {
                A.Look.Reset(Dye(Splat.Get(),P));
                auto* D=NewObject<UDecalComponent>(P);
                D->SetupAttachment(P->GetRootComponent());
                D->SetUsingAbsoluteLocation(true);D->SetUsingAbsoluteRotation(true);D->SetUsingAbsoluteScale(true);
                D->DecalSize=FVector(10,14,14);D->SetDecalMaterial(A.Look.Get());D->SetVisibility(false);D->RegisterComponent();
                A.Decal=D;
            }
            auto* Set=NewObject<UInstancedStaticMeshComponent>(P);
            Set->SetupAttachment(P->GetRootComponent());
            Set->SetUsingAbsoluteLocation(true);Set->SetUsingAbsoluteRotation(true);Set->SetUsingAbsoluteScale(true);
            Set->SetStaticMesh(Asset<UStaticMesh>(TEXT("/Engine/BasicShapes/Sphere")));Set->SetMaterial(0,Bead);
            Set->SetCollisionEnabled(ECollisionEnabled::NoCollision);Set->SetCastShadow(false);Set->SetCanEverAffectNavigation(false);
            Set->SetVisibility(false);Set->RegisterComponent();
            Wet=Set;
            Serial=P->Bell.Serial;Struck=P->Bell.Struck;
            Ready=true;Warm=1;
            UE_LOG(LogTemp,Display,TEXT("TORRID GUNFX ready"));
            return true;
        }
        void Start(FPuff& Puff,double Life,const FTransform& At,double Seed,const FLinearColor& Tint)
        {
            Puff.Age=0;Puff.Life=Life;
            Puff.Box->SetWorldTransform(At);Puff.Box->SetVisibility(true);
            Puff.Look->SetScalarParameterValue(TEXT("Seed"),float(Seed));Puff.Look->SetVectorParameterValue(TEXT("Tint"),Tint);
        }
        static bool Grow(FPuff& Puff,double Dt)
        {
            if(Puff.Age>=Puff.Life)return false;
            // Shown at the middle of the frame, so the first frame of a shot already has steam in it.
            Puff.Look->SetScalarParameterValue(TEXT("Age"),float(Puff.Age+.5*Dt));
            Puff.Age+=Dt;
            if(Puff.Age>=Puff.Life)Puff.Box->SetVisibility(false);
            return true;
        }
        // Where a shot's steam hangs. cloud.py's box is 1.12 m long from 4 cm behind the muzzle and .36 m wide. The cloud goes on spreading after
        // the jet has spent itself, and warm steam rises. The shot itself goes where the eye looks, so the steam swings away from that line, to the
        // gun's side of it, or its far end would hang over the target.
        static FTransform Hang(const FCloud& C)
        {
            constexpr double Swing=7*UE_DOUBLE_PI/180;
            const double Late=1-FMath::Exp(-C.Puff.Age/.45),Size=1+.35*Late,A=C.Off.IsNearlyZero()?0:Swing*(1-FMath::Exp(-C.Puff.Age/.08));
            const FVector Ahead=C.Way*FMath::Cos(A)+C.Off*FMath::Sin(A);
            return FTransform(FRotationMatrix::MakeFromXZ(Ahead,FVector::UpVector).ToQuat(),C.From+Ahead*(52*Size)+FVector(0,0,3*Late*Late),FVector(1.12,.36,.36)*Size);
        }
        void Shine(double Dt)
        {
            auto* Glow=Lit.Get();
            if(!Glow || LitAge>=9)return;
            // The mean over the frame, so a shot gives the same light at any frame rate. Two frames of a 60 Hz screen carry two thirds of it.
            constexpr double Fall=.030;
            const double H=FMath::Max(Dt,1e-4),Now=LitPeak*FMath::Exp(-LitAge/Fall)*(1-FMath::Exp(-H/Fall))*Fall/H;
            LitAge+=Dt;
            const bool On=Now>.02;
            Glow->SetIntensity(float(On?Now:0));
            if(Glow->IsVisible()!=On)Glow->SetVisibility(On);
            if(!On)LitAge=9;
        }
        void Fire(const ATidePawn* P,const SteamShot::FShot& S,const FVector& From,const FVector& Way,int32 Slot)
        {
            const bool G=Slot==Capstan,Behind=ThirdPerson::Armed(P);
            auto& Cloud=Muzzles[NextMuzzle++%UE_ARRAY_COUNT(Muzzles)];auto& Puff=Cloud.Puff;
            const FQuat Turn=FRotationMatrix::MakeFromXZ(Way,FVector::UpVector).ToQuat();
            Puff.Look->SetTextureParameterValue(TEXT("Cloud"),Clouds[G].Get());
            Cloud.From=From;Cloud.Way=Way;Cloud.Spent=0;Cloud.Off=FVector::ZeroVector;
            if(!Behind && Owner.IsValid() && Owner->Eye) // from behind, steam off to one side has left the gun
            {
                const FVector To=From-Owner->Eye->GetComponentLocation();
                Cloud.Off=(To-Way*FVector::DotProduct(To,Way)).GetSafeNormal();
            }
            // A shot blows the older steam apart.
            for(auto& Older:Muzzles)if(&Older!=&Cloud && Older.Spent<=0)Older.Spent=1e-3;
            Start(Puff,CloudLife,Hang(Cloud),S.Serial%64*3.7,G?Param(.16,.80,.14):Param(.10,.85,.72));
            if(auto* Glow=Lit.Get())
            {
                // The Capstan fires six times a second, so each of its lights is weaker, or the street would flicker.
                // Close to a wall it stays on this side of it, and is dimmer because it is nearer to the gun.
                // Seen from behind, a light near the muzzle would paint the sleeve and rim the helmet. There it goes 4 m ahead, or halfway to
                // a wall, falls off faster, and always ends just behind the muzzle.
                double Ahead=Behind?400:350;
                FVector Spot,Face;
                if(Owner.IsValid() && Owner->ShotWall(From,From+Way*Ahead,Spot,Face))Ahead=FMath::Max(25.,(Spot-From).Size()*.5);
                // Up under an arcade the pale canvas takes the light far more strongly than the walls and turned green (trial20), so it fades as the gun points up.
                const double Rise=1-.75*FMath::SmoothStep(.1,.5,Way.Z);
                LitAge=0;LitPeak=(Behind?(G?8.:48.):(G?4.5:11.)*(.4+.6*Ahead/350))*LitGain*Rise;
                Glow->SetAttenuationRadius(Behind?float(Ahead*1.125):1100.f);Glow->SetLightFalloffExponent(Behind?4.f:2.f);
                Glow->SetWorldLocation(From+Way*Ahead);Glow->SetLightColor(G?FLinearColor(.36f,1.f,.30f):FLinearColor(.30f,1.f,.90f));
            }
            auto& W=Wakes[NextWake++%UE_ARRAY_COUNT(Wakes)];
            W.From=W.To=From;W.Speed=FMath::Max(1.,SteamShot::Size(S.Way));W.Serial=S.Serial;W.Flying=true;
            Start(W.Puff,2.4,FTransform(Turn,From,FVector(.001)),S.Serial%64*1.9,Param(1,1,1));
        }
        void Land(const SteamShot::FStrike& S)
        {
            const bool G=S.Slot==Capstan;
            const FVector At=Cm(S.At),N=FVector(S.Normal.X,S.Normal.Y,S.Normal.Z).GetSafeNormal(UE_SMALL_NUMBER,FVector::UpVector);
            // Z out of the surface, X up the wall.
            const FQuat Turn=FRotationMatrix::MakeFromZX(N,FMath::Abs(N.Z)<.9?FVector::UpVector:FVector::ForwardVector).ToQuat();
            auto& Puff=Bursts[NextBurst++%UE_ARRAY_COUNT(Bursts)];
            Start(Puff,.62,FTransform(Turn,At+N*10,FVector(.44,.44,.24)),S.Serial%64*5.1,G?Param(.10,.52,.13):Param(.42,.39,.34));
            for(auto& W:Wakes)if(W.Flying && W.Serial==S.Serial){W.To=At;W.Flying=false;W.Puff.Life=W.Puff.Age+.3;}
            if(!G)return;
            SteamShot::FDrop Out[64];
            const int N_=SteamShot::Splash(S,Out,UE_ARRAY_COUNT(Out));
            for(int I=0;I<N_ && Drops.Num()<256;++I)Drops.Add({Cm(Out[I].At),Cm(Out[I].Way),Out[I].Radius*100,0});
            // Nothing sticks to a moth: it moves on and the stain would hang in the air.
            if(S.Target>=0)return;
            auto& Mark=Stains[NextStain++%UE_ARRAY_COUNT(Stains)];
            Mark.Age=0;Mark.Look->SetScalarParameterValue(TEXT("Seed"),float(S.Serial%64*2.3));
            // A decal looks along its X, into the wall.
            Mark.Decal->SetWorldLocationAndRotation(At,FRotationMatrix::MakeFromXZ(-N,FMath::Abs(N.Z)<.9?FVector::UpVector:FVector::ForwardVector).ToQuat());
            Mark.Decal->SetVisibility(true);
        }
        void Step(ATidePawn* P,float Dt)
        {
            auto& B=P->Bell;
            // A new trial counts from nothing.
            if(B.Serial<Serial)Serial=0;
            if(B.Struck<Struck)Struck=0;
            constexpr int32 Shots=UE_ARRAY_COUNT(B.Shots),Hits=UE_ARRAY_COUNT(B.Strikes);
            for(Serial=FMath::Max(Serial,B.Serial-Shots);Serial<B.Serial;++Serial)
            {
                // The shot has already flown for part of this frame. Its path is straight enough here to walk it back.
                const auto& S=B.Shots[Serial%Shots];
                const FVector Way=FVector(S.Way.X,S.Way.Y,S.Way.Z).GetSafeNormal();
                Fire(P,S,Cm(S.At)-Way*S.Path*100+ThirdPerson::Aside(P,0),Way,S.Slot);
            }
            for(auto& W:Wakes)
            {
                if(W.Puff.Age>=W.Puff.Life)continue;
                if(W.Flying)
                {
                    const auto& S=B.Shots[(W.Serial-1+Shots)%Shots];
                    if(S.Serial==W.Serial){W.To=Cm(S.At)+ThirdPerson::Aside(P,S.Path*100);if(!S.Live){W.Flying=false;W.Puff.Life=W.Puff.Age+.3;}}
                    else W.Flying=false;
                }
            }
            for(Struck=FMath::Max(Struck,B.Struck-Hits);Struck<B.Struck;++Struck)Land(B.Strikes[Struck%Hits]);
            for(auto& W:Wakes)
            {
                if(W.Puff.Age>=W.Puff.Life)continue;
                const FVector Way=W.To-W.From;const double Long=FMath::Max(Way.Size(),1.);
                W.Puff.Box->SetWorldTransform(FTransform(FRotationMatrix::MakeFromXZ(Way.GetSafeNormal(UE_SMALL_NUMBER,FVector::ForwardVector),FVector::UpVector).ToQuat(),W.From+Way*.5,FVector(Long*.01,.12,.12)));
                W.Puff.Look->SetScalarParameterValue(TEXT("Long"),float(Long*.01));W.Puff.Look->SetScalarParameterValue(TEXT("Speed"),float(W.Speed));
                Grow(W.Puff,Dt);
            }
            for(auto& A:Muzzles)
            {
                if(!Grow(A.Puff,Dt))continue;
                A.Puff.Box->SetWorldTransform(Hang(A));
                A.Puff.Look->SetScalarParameterValue(TEXT("Spent"),float(A.Spent>0?A.Spent+.5*Dt:0));
                if(A.Spent>0)A.Spent+=Dt;
            }
            Shine(Dt);
            for(auto& A:Bursts)Grow(A,Dt);
            for(auto& A:Stains)
            {
                if(A.Age>=20)continue;
                A.Look->SetScalarParameterValue(TEXT("Age"),float(A.Age+.5*Dt));
                A.Look->SetScalarParameterValue(TEXT("Fade"),float(1-Ease(A.Age,16,20)));
                A.Age+=Dt;if(A.Age>=20)A.Decal->SetVisibility(false);
            }
            Rain(Dt);
            if(Warm>0)Rehearse(P,Dt);
        }
        // Unreal builds what it needs to draw a material the first time it draws it, and leaves the thing out until that is done: the first shot of
        // a session lost its first four frames of steam. So one of each is drawn before any shot, 1 cm wide in front of the eye and fully faded.
        void Rehearse(ATidePawn* P,double Dt)
        {
            Warm-=Dt;
            const bool On=Warm>0;
            const FVector At=P->Eye->GetComponentLocation()+P->Eye->GetForwardVector()*60+P->Eye->GetUpVector()*15;
            auto Idle=[&](FPuff& Puff)
            {
                if(Puff.Age<Puff.Life)return; // a real shot has taken it
                Puff.Look->SetScalarParameterValue(TEXT("Age"),9.f);
                Puff.Box->SetWorldTransform(FTransform(FQuat::Identity,At,FVector(.01)));Puff.Box->SetVisibility(On);
            };
            Idle(Muzzles[UE_ARRAY_COUNT(Muzzles)-1].Puff);Idle(Bursts[UE_ARRAY_COUNT(Bursts)-1]);Idle(Wakes[UE_ARRAY_COUNT(Wakes)-1].Puff);
            if(auto* Glow=Lit.Get();Glow && LitAge>=9){Glow->SetWorldLocation(At);Glow->SetIntensity(On?.01f:0.f);Glow->SetVisibility(On);}
            if(auto& Mark=Stains[UE_ARRAY_COUNT(Stains)-1];Mark.Age>=20)
            {
                Mark.Look->SetScalarParameterValue(TEXT("Fade"),0.f);
                Mark.Decal->SetWorldLocationAndRotation(At,FQuat::Identity);Mark.Decal->SetVisibility(On);
            }
            if(auto* Set=Wet.Get();Set && !Drops.Num())
            {
                Set->ClearInstances();
                if(On)Set->AddInstance(FTransform(FQuat::Identity,At,FVector(.0001)),true);
                Set->SetVisibility(On);
            }
        }
        void Rain(float Dt)
        {
            auto* Set=Wet.Get();
            if(!Set)return;
            if(!Drops.Num()){if(Set->IsVisible()){Set->ClearInstances();Set->SetVisibility(false);}return;}
            constexpr double Last=.8;
            TArray<FTransform> Where;Where.Reserve(Drops.Num());
            for(int32 I=Drops.Num()-1;I>=0;--I)
            {
                auto& D=Drops[I];
                for(double Left=Dt;Left>1e-6;)
                {
                    // Drag as in SteamShot.h, on a drop of green brine.
                    const double H=FMath::Min(Left,1/240.),S=D.Way.Size()*.01,R=D.Radius*.01;Left-=H;
                    const double K=.375*SteamShot::Cd(SteamShot::Air*S*2*R/SteamShot::AirViscosity)*SteamShot::Air/SteamShot::Capsule.Density*S/R;
                    D.Way*=FMath::Exp(-K*H);D.Way.Z-=981*H;D.At+=D.Way*H;
                }
                D.Age+=Dt;
                if(D.Age>=Last){Drops.RemoveAtSwap(I);continue;}
                const double S=D.Way.Size(),R=D.Radius*(1-D.Age/Last),Smear=FMath::Max(R,S/240); // half a frame's blur
                Where.Add(FTransform(FRotationMatrix::MakeFromX(S>1?D.Way/S:FVector::DownVector).ToQuat(),D.At,FVector(Smear,R,R)*.02));
            }
            if(Set->GetInstanceCount()!=Where.Num()){Set->ClearInstances();Set->AddInstances(Where,false,true);}
            else Set->BatchUpdateInstancesTransforms(0,Where,true,true,true);
            if(!Set->IsVisible())Set->SetVisibility(true);
        }
    };
    TUniquePtr<FAir> Air;
    FAir* Get(ATidePawn* P)
    {
        [[maybe_unused]] static const FDelegateHandle Closing=FCoreDelegates::OnPreExit.AddLambda([](){Air.Reset();});
        if(!Air || Air->Owner.Get()!=P){Air=MakeUnique<FAir>();Air->Begin(P);}
        return Air->Ready?Air.Get():nullptr;
    }
}

bool TorridGunFX(ATidePawn* P,const FGunLook& Look)
{
    using namespace GunFX;
    auto* A=Get(P);
    if(!A || !Look.Gun || !Look.Gun->GetSkeletalMeshAsset())return false;
    auto& Set=A->Guns[Look.Slot==Capstan];
    if(!Set || Set->Gun.Get()!=Look.Gun)
    {
        if(Set)Set->End();
        Set=MakeUnique<FGunSet>();
        if(!Set->Begin(P,Look,A->Liquid.Get())){UE_LOG(LogTemp,Error,TEXT("TORRID GUNFX the gun in slot %d has no bone for its liquid"),Look.Slot);Set.Reset();A->Ready=false;return false;}
    }
    Set->Step(Look);
    return true;
}
void TorridGunAir(ATidePawn* P,float Dt)
{
    using namespace GunFX;
    auto* A=Get(P);
    if(!A)return;
    // Liquids go with their gun.
    for(auto& Set:A->Guns)if(Set)if(auto* C=Set->Gun.Get();!C || !C->IsVisible())Set->Show(false);
    A->Step(P,Dt);
}

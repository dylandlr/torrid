#include "BellMode.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "InputKeyEventArgs.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInterface.h"
#include "Materials/Material.h"
#include "Engine/GameViewportClient.h"
#include "UnrealClient.h"
#include "Engine/DirectionalLight.h"

#include "Components/BoxComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/TextureCube.h"
#include "Engine/StaticMesh.h"
#include "Engine/DamageEvents.h"
#include "Engine/Font.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialRenderProxy.h"
#include "MaterialShared.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "RenderingThread.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"

#include "Modules.inl"

namespace Yard
{
    static const FVector Sockets[3]={{800,0,0},{1270,605,0},{450,950,0}};
    static const TCHAR* Lines[3]={TEXT("Supply"),TEXT("Lift"),TEXT("Return")};
    template<class T> T* Asset(const FString& Name)
    {
        return LoadObject<T>(nullptr,*(FString(TEXT("/Game/Bellkeeper/"))+Name+TEXT(".")+Name));
    }
    template<class T> T* Part(UWorld* W, FVector Pos, FRotator Rot=FRotator::ZeroRotator)
    {
        auto* Owner=W->SpawnActor<AActor>();
        auto* P=NewObject<T>(Owner);
        Owner->SetRootComponent(P);
        P->SetMobility(EComponentMobility::Movable);
        P->SetWorldLocationAndRotation(Pos,Rot);
        return P;
    }
    static UStaticMeshComponent* Place(UWorld* W,UStaticMesh* M,FVector P,FVector S=FVector::OneVector,UMaterialInterface* Mat=nullptr)
    {
        auto* C=Part<UStaticMeshComponent>(W,P);
        C->SetStaticMesh(M);
        C->SetWorldScale3D(S);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        if(Mat)C->SetMaterial(0,Mat);
        C->RegisterComponent();
        return C;
    }
    static float Smooth(float F){return FMath::SmoothStep(0.f,1.f,F);}
}
ABellMode::ABellMode()
{
    DefaultPawnClass=ABellPilot::StaticClass();
    HUDClass=ABellHUD::StaticClass();
}
AActor* ABellMode::ChoosePlayerStart_Implementation(AController* Controller)
{
    if (!Start) Start=GetWorld()->SpawnActor<APlayerStart>(FVector(0,0,123), FRotator::ZeroRotator);
    return Start;
}
void ABellMode::StartPlay(){Station();Super::StartPlay();}
ABellPilot::ABellPilot()
{
    PrimaryActorTick.bCanEverTick=true;
    GetCapsuleComponent()->InitCapsuleSize(54,115);
    bUseControllerRotationYaw=false;
    auto* Motor=GetCharacterMovement();
    Motor->bOrientRotationToMovement=true;
    Motor->RotationRate=FRotator(0,410,0);
    Motor->MaxWalkSpeed=134;
    Motor->MaxAcceleration=680;
    Motor->BrakingDecelerationWalking=850;
    Motor->JumpZVelocity=325;
    Motor->GravityScale=1.3f;
    Rig=CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("Bellkeeper"));
    Rig->SetupAttachment(GetCapsuleComponent());
    Rig->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Rig->SetRelativeLocation(FVector(0,0,-116.9));
    Rig->SetRelativeRotation(FRotator(0,-90,0));
    Rig->SetCastShadow(true);
    Rig->BoundsScale=2;
    Boom=CreateDefaultSubobject<USpringArmComponent>(TEXT("InspectionArm"));
    Boom->SetupAttachment(GetCapsuleComponent());
    Boom->SetUsingAbsoluteRotation(true);
    Boom->TargetArmLength=Range;
    Boom->ProbeSize=8;
    Boom->TargetOffset=FVector(0,0,12);
    Eye=CreateDefaultSubobject<UCameraComponent>(TEXT("PilotCamera"));
    Eye->SetupAttachment(Boom, USpringArmComponent::SocketName);
    Eye->SetFieldOfView(61);
    Flash=CreateDefaultSubobject<UPointLightComponent>(TEXT("ExhaustLight"));
    Flash->SetupAttachment(GetCapsuleComponent());
    Flash->SetRelativeLocation(FVector(-48,0,58));
    Flash->SetIntensity(0);
    Flash->SetLightColor(FLinearColor(1,.49f,.18f));
    Flash->SetAttenuationRadius(145);
    Flash->SetCastShadows(false);
}
void ABellPilot::SetupPlayerInputComponent(UInputComponent* Input){Super::SetupPlayerInputComponent(Input);}
void ABellPilot::BeginPlay()
{
    Super::BeginPlay();
    SpawnAt=LastAt=GetActorLocation();
    bReview=FParse::Value(FCommandLine::Get(), TEXT("BKReview="),Shot);
    if (auto* PC=Cast<APlayerController>(Controller)){PC->bShowMouseCursor=false;PC->SetInputMode(FInputModeGameOnly());}
    const TCHAR* Outfit=FParse::Param(FCommandLine::Get(),TEXT("HeroShell"))?
        TEXT("/Game/WardenFoundry/SK_WardenHero.SK_WardenHero"):TEXT("/Game/WardenFoundry/SK_Warden06.SK_Warden06");
    USkeletalMesh* Suit=LoadObject<USkeletalMesh>(nullptr,Outfit);
    if(!Suit){UE_LOG(LogTemp,Error,TEXT("BK06_NO_SUIT"));return;}
    Rig->SetSkinnedAssetAndUpdate(Suit);
    // The player suit stays in the foreground, and startup verifies its full mip chain.
    Rig->SetTextureForceResidentFlag(true);
    Rig->SetForcedLOD(1);
    if(FParse::Param(FCommandLine::Get(),TEXT("BKModules")) && !Yard::FitModules(this,Rig,Suit))
    {
        UE_LOG(LogTemp,Error,TEXT("BK06_MOUNT_FAILED"));
        FPlatformMisc::RequestExit(false);return;
    }
    for(const TCHAR* Clip : {TEXT("Idle"), TEXT("Walk"), TEXT("Drive"), TEXT("Vent"), TEXT("Signal")})
    {
        FString Path=FString::Printf(TEXT("/Game/WardenFoundry/A_%s.A_%s"),Clip,Clip);
        UAnimSequence* Sequence=LoadObject<UAnimSequence>(nullptr,*Path);
        if(!Sequence || Sequence->GetSkeleton()!=Suit->GetSkeleton()) {UE_LOG(LogTemp,Error,TEXT("BK06_BAD_SEQUENCE %s"),Clip);return;}
        Clips.Add(Sequence);
    }
    bRoll=bReview && (Shot==TEXT("Film") || Shot==TEXT("Route"));
    bBench=Shot==TEXT("Service");
    bKeys=Shot==TEXT("Pilot");
    bPlate=Shot==TEXT("Turntable") || Shot==TEXT("Portfolio");
    bCompare=bReview && !bRoll && !bBench && !bKeys && Shot!=TEXT("Foundry");
    bReviewHUD=bReview && (Shot==TEXT("Route")|| bBench || bKeys);
    if(!FParse::Value(FCommandLine::Get(),TEXT("BKOutput="),FramePath))
        FramePath=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Proof"));
    if(bReview) IFileManager::Get().MakeDirectory(*FramePath,true);
    bReady=true;
    Collect();
    InitFoundry();
    Eye->PostProcessSettings.bOverride_BloomIntensity=true;
    Eye->PostProcessSettings.BloomIntensity=.23f;
    Eye->PostProcessSettings.bOverride_VignetteIntensity=true;
    Eye->PostProcessSettings.VignetteIntensity=.34f;
    Eye->PostProcessSettings.bOverride_AutoExposureBias=true;
    Eye->PostProcessSettings.AutoExposureBias=-.5f;
    GetCharacterMovement()->bUseSeparateBrakingFriction=true;
    GetCharacterMovement()->BrakingFriction=4.f;
    bLoaded=false;
    Boom->bDoCollisionTest=!bCompare;
    if (bCompare) Boom->SetUsingAbsoluteRotation(true);
    Orbit=0;
    Lift=-11;Range=532;
    TimeSince=bReview?4.f:0.f;
    UE_LOG(LogTemp,Display,TEXT("BK06_RIG %d bones / %d clips / %d slots"),Rig->GetNumBones(),Clips.Num(),Rig->GetNumMaterials());
}

#include "Station.inl"
#include "Foundry.inl"
#include "Pilot.inl"
#include "Instruments.inl"
#include "Review.inl"
#include "Diagnostics.inl"

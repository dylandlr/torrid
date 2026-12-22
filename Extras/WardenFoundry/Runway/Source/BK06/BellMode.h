#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Character.h"
#include "GameFramework/HUD.h"
#include "BellMode.generated.h"

class UCameraComponent;
class USpringArmComponent;
class UPoseableMeshComponent;
class UAnimSequence;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;

UCLASS()
class ABellMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ABellMode();
    virtual void StartPlay() override;
    virtual AActor* ChoosePlayerStart_Implementation(AController* Controller) override;
private:
    void Station();
    UPROPERTY() TObjectPtr<AActor> Start;
};

UCLASS()
class ABellHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;
    UPROPERTY() TObjectPtr<UTexture2D> Letterpress;
};

UCLASS()
class ABellPilot : public ACharacter
{
    GENERATED_BODY()
public:
    ABellPilot();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    virtual float TakeDamage(float Amount,const FDamageEvent& Event,AController* InstigatorController,AActor* Causer) override;
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
    float Charge=100.f, Purge=0.f;
    bool bSprinting=false,bHUD=true,bInspect=false,bPurging=false,bLatched=false;
    FString Shot;
    int ActivePads=0;
    float TargetDistance=0.f;
    float Elapsed=0,FinishTime=0,Arrival=0,Message=0;
    bool bComplete=false,bBench=false,bExpanded=false,bFreeze=false;
    int Showcase=0;
    float Exhibit=0,Explode=0;
    FVector Destination() const;
    bool InRange() const {return ActivePads<3 && TargetDistance<=128;}
    bool VisibleHud() const;
    bool Ready() const {return bReady && bLoaded;}
    float Carriage=0,Integrity=100;
private:
    UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> Boom;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Eye;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UPoseableMeshComponent> Rig;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> Clips;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Beacons;
    UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> Swatches;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Steam;
    UPROPERTY() TObjectPtr<UPointLightComponent> Flash;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Signals;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Wisps;
    float Wheel=0, TimeSince=0, InspectRange=473, InspectOffset=-5;
    float DispatchTime=-1,DispatchPhase=0,DispatchBlend=0;
    float Phase=0,ClockS=0,Movement=0,Fast=0,Orbit=0,Lift=-7,Range=435,Act=0,PauseAt=0;
    float RunDistance=0,TopSpeed=0,MinCharge=100;
    FVector SpawnAt,LastAt;
    int Frame=0,Trips=0,Working=-1,Floor=-1;
    double WaitStart=0;
    int Await=0,Validations=0,Wrong=0,InputChecks=0,Recording=0,PadFrame=0;
    float RamOff=0;
    FString FramePath;
    bool bKeys=false,bPlate=false,bReviewHUD=false,bRoll=false,bCompare=false,bOperational=false;
    void PilotCheck();
    void Cut();
    void RollCheck();
    void PlateView();
    void ResetRoute();
    void Effects(float Dt);
    void SetShot(float Dt);
    void Collect();
    void FieldView();
    void BenchInput(float Dt);
    void SaveFrame(const FString& Key);
    bool bReady=false,bReview=false,bLoaded=false;
    void Pose(float Dt);
    void Control(float Dt);
    void StartVent();
    void InitFoundry();
    void UpdateFoundry(float Dt);
    void ReviewFoundry();
    void CycleTool();
    void CycleHelmet();
    void Gas(float Dt);
    UPROPERTY() TObjectPtr<UStaticMeshComponent> PilotSeat;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Viewport;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Tool;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Watch;
    UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Fittings;
    TArray<FVector> GasPos,GasVelocity;
    FVector OpticStowed=FVector::ZeroVector,OpticRaised=FVector::ZeroVector;
    TArray<float> GasAge,GasLife;
    float PistonSpeed=0,Feed=1,GasTime=0;
    bool bSentry=false,bWatch=false;
    int ToolNumber=0,Chassis=0,GasCounter=0;
    void Review(float Dt);
    void InspectState();
};

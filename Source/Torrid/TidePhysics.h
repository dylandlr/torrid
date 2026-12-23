#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TidePhysics.generated.h"

class USceneComponent;
class UProceduralMeshComponent;
class UMaterialInstanceDynamic;
class UAudioComponent;
class UTideAudio;

// The rig physics pipeline. Every animated model in Torrid is posed by hand
// in code, with no collision and no simulated rigid bodies, so this layer
// never enables Chaos on anything. It is an opt-in, data-driven simulation
// that sits on top of an existing pose: a caller binds a model by name, sets
// its own pose each frame, then calls Drive. The layer adds what the pose
// lacks: the casting rocking on its mount under acceleration, a boiler whose
// pressure builds, vents, bursts and condenses, steam that detaches into the
// air, and the spatial cues for all of it through UTideAudio. A model with
// no profile in Config/TidePhysics.json is never touched.
namespace TideRig
{
    // One outlet on a machine. Positions are metres in the bound root's frame,
    // X forward and Z up, the same frame FServiceChassis builds in.
    struct FPort
    {
        enum EKind : uint8 { Vent, Exhaust, Burst, Drip, Count };
        EKind Kind=Vent;
        FVector At=FVector::ZeroVector,Dir=FVector::UpVector;
        double Rate=4.;     // vent and drip: per second at full pressure. exhaust and burst: per stroke
        double Size=.1;     // birth radius in metres
        double Speed=.8;    // exit speed in metres per second
        double Life=1.6;    // seconds in the air
        double Spread=.25;  // cone half angle in radians
        double Sync=-1.;    // exhaust: crank phase 0..1 that fires the stroke. Negative: only on Pulse
        double Near=.6,Full=2.5; // metres from the eye: hidden nearer than Near, drawn in full from Full. Small jets on a held thing come closer
        double Accum=0.,LastPhase=-1.,LastFire=-10.; // runtime
    };
    struct FProfile
    {
        FString Model;
        // The casting on its underframe: a damped rotary spring. Stiffness is
        // the square of the natural frequency in rad/s, Damping is 2 zeta omega.
        double Mass=40.,Stiffness=36.,Damping=4.8,Limit=6.,Bob=.012;
        // The boiler. Pressure is in bar above the street. Firing is the gain at
        // full work, Idle the pilot gain, Leak the standing loss, Load the cost of
        // one exhaust stroke. The safety valve opens at BurstAt and reseats at BurstTo.
        double Firing=.6,Idle=.1,Leak=.05,Load=.18,BurstAt=3.,BurstTo=1.4,Burst=1.;
        // 0 warm and dry, 1 cold and damp. Condensation scales with it.
        double Ambient=.5;
        TArray<FPort> Ports;
        FString Hiss=TEXT("SteamHiss"),BurstCue=TEXT("SteamBurst"),ChuffCue=TEXT("SteamChuff"),DripCue=TEXT("SteamDrip");
    };
    // Particle caps per rig: vapour puffs and condensate drops.
    constexpr int32 PuffBudget=96;
    constexpr int32 DripBudget=40;
    struct FDrive
    {
        double Work=0.;    // 0 idle, 1 full effort at the station
        double Motion=0.;  // travel speed in metres per second
        double Crank=0.;   // crank angle in radians, any range
        bool Near=true;    // close enough to render steam and play cues
    };
}

UCLASS()
class TORRID_API UTidePhysics : public UActorComponent
{
    GENERATED_BODY()

public:
    UTidePhysics();
    // False when Config/TidePhysics.json is missing or malformed. Every Bind
    // then returns -1 and the game runs exactly as before.
    bool Ready() const { return bLoaded && !Profiles.IsEmpty(); }
    bool HasProfile(const FString& Model) const;
    // Root is the frame the profile's ports are written in. Body is the part
    // that rocks on the mount. Either may be the same component. Returns -1
    // for an unknown model, which the caller treats as "no physics".
    int32 Bind(const FString& Model,USceneComponent* Root,USceneComponent* Body);
    void Unbind(int32& Handle);
    // Adds an outlet the profile could not know in advance, such as a pipe
    // end that depends on the route. Root frame, metres.
    void AddPort(int32 Handle,const TideRig::FPort& Port);
    // Call once per frame after the caller has set its own pose.
    void Drive(int32 Handle,const TideRig::FDrive& In);
    // An exhaust stroke the caller times itself, for machines that already
    // own their piston cadence.
    void Pulse(int32 Handle,double Strength=1.);
    // For a caller that poses the body itself every frame: returns the mount's
    // current tilt (to pre-multiply onto the pose's rotation) and lift in cm,
    // and from then on the layer never writes that body. A body that carries
    // many attached parts must use this, because a second transform write per
    // frame moves every attached part a second time.
    bool Sway(int32 Handle,FQuat& Tilt,double& LiftCm);
    // Runs the frame for every bound rig. Eye is the camera in world cm.
    void Step(float Dt,const FVector& Eye);
    bool Healthy(int32 Handle) const;
    FString Report(int32 Handle) const;
    int32 Bound() const;
#if !UE_BUILD_SHIPPING
    // Simulates every profile offline at three frame rates and checks the
    // state stays finite and bounded. -PhysicsCheck runs it and exits.
    bool SelfTest();
#endif

protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
    struct FPuff
    {
        FVector At=FVector::ZeroVector,Vel=FVector::ZeroVector; // metres, world
        float Age=0.f,Life=1.f,Size=.1f,Grow=.3f,Heat=1.f,Spin=0.f,Density=.6f,Near=.6f,Full=2.5f;
        uint8 Kind=0; // 0 vapour, 1 droplet
    };
    struct FRig
    {
        int32 Profile=-1;
        TWeakObjectPtr<USceneComponent> Root,Body;
        FTransform Rest=FTransform::Identity,Applied=FTransform::Identity;
        bool Driven=false,HasLast=false,Valve=false,External=false;
        TideRig::FDrive In;
        FVector LastAt=FVector::ZeroVector,LastVel=FVector::ZeroVector,Accel=FVector::ZeroVector;
        double Pitch=0.,Roll=0.,PitchRate=0.,RollRate=0.,Bob=0.,BobRate=0.;
        double Pressure=0.,Temp=0.,Hiss=0.,Seconds=0.,DripDue=0.,PendingPulse=0.;
        TArray<TideRig::FPort> Ports;
        TArray<FPuff> Puffs;
        TWeakObjectPtr<UProceduralMeshComponent> Cloud;
        TWeakObjectPtr<UAudioComponent> HissVoice;
        FRandomStream Random;
        int32 Bursts=0,Strokes=0,Resets=0,Drips=0;
    };
    TArray<TideRig::FProfile> Profiles;
    TArray<FRig> Rigs;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Vapour;
    UPROPERTY(Transient) TArray<TObjectPtr<UProceduralMeshComponent>> Clouds;
    bool bLoaded=false,bNoVapour=false,bOff=false,bWarnedMaterial=false;
    double Now=0.;
    TWeakObjectPtr<UTideAudio> Acoustics;
    void LoadProfiles();
    bool ReadProfile(const TSharedPtr<class FJsonObject>& Row,TideRig::FProfile& Out) const;
    UMaterialInstanceDynamic* VapourMaterial();
    void Simulate(FRig& R,double Dt,const FVector& Accel,const FTransform* Frame,const FVector& Eye,UTideAudio* Audio);
    void Emit(FRig& R,const TideRig::FPort& Port,const FTransform* Frame,int Count,double Strength);
    void Draw(FRig& R,const FVector& Eye);
    void Silence(FRig& R);
    bool HealthyRig(const FRig& R) const;
    UTideAudio* Sound();
};

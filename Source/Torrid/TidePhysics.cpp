#include "TidePhysics.h"
#include "TideAudio.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Components/AudioComponent.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"
#include "GameFramework/Actor.h"

namespace TideRig
{
    // Fixed substep for the mount and the boiler. Semi-implicit Euler at this
    // rate is stable for every stiffness the profiles allow and stays
    // deterministic across frame rates, which the benchmark films depend on.
    constexpr double Substep=1./240.;
    constexpr double MaxFrame=.1;
    constexpr double MaxAccel=24.;       // m/s^2 after which a frame is a teleport
    constexpr double TeleportMetres=4.;
    constexpr double Gravity=9.81;
    constexpr double RenderMetres=60.;   // no new steam beyond this from the eye
    constexpr double CueMetres=26.;
    constexpr double MaxPuffMetres=.6;   // drawn radius cap: a spent puff stops growing on screen
    const FVector Wind(.32,.18,0.);      // metres per second, the prevailing west wind of Vey

    static const TCHAR* KindName(FPort::EKind K)
    {
        switch(K){case FPort::Vent:return TEXT("vent");case FPort::Exhaust:return TEXT("exhaust");
                  case FPort::Burst:return TEXT("burst");case FPort::Drip:return TEXT("drip");default:return TEXT("?");}
    }
    static bool ParseKind(const FString& S,FPort::EKind& Out)
    {
        for(int K=0;K<FPort::Count;K++)if(S==KindName(FPort::EKind(K))){Out=FPort::EKind(K);return true;}
        return false;
    }
    static bool Finite(const FVector& V){return !V.ContainsNaN() && V.SizeSquared()<1.e14;}
}

UTidePhysics::UTidePhysics()
{
    PrimaryComponentTick.bCanEverTick=false;
}

void UTidePhysics::BeginPlay()
{
    Super::BeginPlay();
    bOff=FParse::Param(FCommandLine::Get(),TEXT("NoRigPhysics"));
    bNoVapour=bOff || FParse::Param(FCommandLine::Get(),TEXT("NoVapour"));
    LoadProfiles();
#if !UE_BUILD_SHIPPING
    if(FParse::Param(FCommandLine::Get(),TEXT("PhysicsCheck")))
    {
        const bool Pass=SelfTest();
        UE_LOG(LogTemp,Display,TEXT("TORRID PHYSICS %s"),Pass?TEXT("pass"):TEXT("FAIL"));
        FPlatformMisc::RequestExit(false);
    }
#endif
}

void UTidePhysics::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    for(int32 I=0;I<Rigs.Num();I++){int32 H=I;Unbind(H);}
    Rigs.Reset();
    Super::EndPlay(EndPlayReason);
}

UTideAudio* UTidePhysics::Sound()
{
    if(!Acoustics.IsValid())
    {
        const AActor* Owner=GetOwner();
        Acoustics=Owner?Owner->FindComponentByClass<UTideAudio>():nullptr;
    }
    return Acoustics.Get();
}

// ---------------------------------------------------------------- profiles

bool UTidePhysics::ReadProfile(const TSharedPtr<FJsonObject>& Row,TideRig::FProfile& P) const
{
    using namespace TideRig;
    if(!Row.IsValid() || !Row->TryGetStringField(TEXT("model"),P.Model) || P.Model.IsEmpty())return false;
    auto Num=[&](const TSharedPtr<FJsonObject>& O,const TCHAR* Key,double& Out,double Lo,double Hi)
    {
        double V=Out;
        if(O->TryGetNumberField(Key,V))
        {
            if(!FMath::IsFinite(V) || V<Lo || V>Hi)return false;
            Out=V;
        }
        return true;
    };
    bool Ok=true;
    if(const TSharedPtr<FJsonObject>* Mount=nullptr;Row->TryGetObjectField(TEXT("mount"),Mount) && Mount)
    {
        Ok&=Num(*Mount,TEXT("mass"),P.Mass,1.,5000.);
        Ok&=Num(*Mount,TEXT("stiffness"),P.Stiffness,1.,400.);
        Ok&=Num(*Mount,TEXT("damping"),P.Damping,.1,60.);
        Ok&=Num(*Mount,TEXT("limit"),P.Limit,0.,25.);
        Ok&=Num(*Mount,TEXT("bob"),P.Bob,0.,.2);
    }
    if(const TSharedPtr<FJsonObject>* Boiler=nullptr;Row->TryGetObjectField(TEXT("boiler"),Boiler) && Boiler)
    {
        Ok&=Num(*Boiler,TEXT("firing"),P.Firing,0.,10.);
        Ok&=Num(*Boiler,TEXT("idle"),P.Idle,0.,10.);
        Ok&=Num(*Boiler,TEXT("leak"),P.Leak,0.,5.);
        Ok&=Num(*Boiler,TEXT("load"),P.Load,0.,5.);
        Ok&=Num(*Boiler,TEXT("burstAt"),P.BurstAt,.2,20.);
        Ok&=Num(*Boiler,TEXT("burstTo"),P.BurstTo,0.,20.);
        Ok&=Num(*Boiler,TEXT("burst"),P.Burst,0.,10.);
        Ok&=Num(*Boiler,TEXT("ambient"),P.Ambient,0.,1.);
    }
    if(P.BurstTo>=P.BurstAt)Ok=false;
    if(const TSharedPtr<FJsonObject>* Cues=nullptr;Row->TryGetObjectField(TEXT("cues"),Cues) && Cues)
    {
        (*Cues)->TryGetStringField(TEXT("hiss"),P.Hiss);
        (*Cues)->TryGetStringField(TEXT("burst"),P.BurstCue);
        (*Cues)->TryGetStringField(TEXT("chuff"),P.ChuffCue);
        (*Cues)->TryGetStringField(TEXT("drip"),P.DripCue);
        for(const FString* Cue:{&P.Hiss,&P.BurstCue,&P.ChuffCue,&P.DripCue})
            if(!Cue->IsEmpty() && FPaths::GetCleanFilename(*Cue)!=*Cue)Ok=false;
    }
    if(const TArray<TSharedPtr<FJsonValue>>* Ports=nullptr;Row->TryGetArrayField(TEXT("ports"),Ports) && Ports)
    {
        for(const auto& Value:*Ports)
        {
            const TSharedPtr<FJsonObject>* Item=nullptr;
            if(!Value.IsValid() || !Value->TryGetObject(Item) || !Item)return false;
            FPort Port;
            FString Kind;
            if(!(*Item)->TryGetStringField(TEXT("kind"),Kind) || !ParseKind(Kind,Port.Kind))return false;
            auto Vec=[&](const TCHAR* Key,FVector& Out,double Range)
            {
                const TArray<TSharedPtr<FJsonValue>>* Xyz=nullptr;
                if(!(*Item)->TryGetArrayField(Key,Xyz) || !Xyz)return true;
                if(Xyz->Num()!=3)return false;
                double C[3];
                for(int I=0;I<3;I++)
                {
                    if(!(*Xyz)[I].IsValid() || !(*Xyz)[I]->TryGetNumber(C[I]) || !FMath::IsFinite(C[I]) || FMath::Abs(C[I])>Range)return false;
                }
                Out=FVector(C[0],C[1],C[2]);
                return true;
            };
            Ok&=Vec(TEXT("at"),Port.At,30.);
            Ok&=Vec(TEXT("dir"),Port.Dir,10.);
            if(Port.Dir.IsNearlyZero())return false;
            Port.Dir.Normalize();
            Ok&=Num(*Item,TEXT("rate"),Port.Rate,0.,60.);
            Ok&=Num(*Item,TEXT("size"),Port.Size,.002,2.);
            Ok&=Num(*Item,TEXT("speed"),Port.Speed,0.,20.);
            Ok&=Num(*Item,TEXT("life"),Port.Life,.05,12.);
            Ok&=Num(*Item,TEXT("spread"),Port.Spread,0.,1.6);
            Ok&=Num(*Item,TEXT("sync"),Port.Sync,-1.,1.);
            Ok&=Num(*Item,TEXT("near"),Port.Near,.1,10.);
            Ok&=Num(*Item,TEXT("full"),Port.Full,.1,20.);
            if(!Ok || Port.Full<=Port.Near)return false;
            P.Ports.Add(Port);
        }
    }
    return Ok;
}

void UTidePhysics::LoadProfiles()
{
    Profiles.Reset();
    bLoaded=false;
    if(bOff){UE_LOG(LogTemp,Display,TEXT("TORRID PHYSICS off by -NoRigPhysics"));return;}
    const FString Path=FPaths::ProjectConfigDir()/TEXT("TidePhysics.json");
    FString Text;
    TSharedPtr<FJsonObject> Doc;
    if(!FFileHelper::LoadFileToString(Text,*Path) ||
       !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Doc) || !Doc.IsValid())
    {
        UE_LOG(LogTemp,Warning,TEXT("TORRID PHYSICS no profiles at %s. Rigs run without physics."),*Path);
        return;
    }
    int32 Version=0;
    const TArray<TSharedPtr<FJsonValue>>* Rows=nullptr;
    if(!Doc->TryGetNumberField(TEXT("version"),Version) || Version!=1 || !Doc->TryGetArrayField(TEXT("profiles"),Rows) || !Rows)
    {
        UE_LOG(LogTemp,Error,TEXT("TORRID PHYSICS unsupported profile file %s"),*Path);
        return;
    }
    for(const auto& Value:*Rows)
    {
        const TSharedPtr<FJsonObject>* Row=nullptr;
        TideRig::FProfile P;
        if(!Value.IsValid() || !Value->TryGetObject(Row) || !Row || !ReadProfile(*Row,P))
        {
            UE_LOG(LogTemp,Error,TEXT("TORRID PHYSICS malformed profile %d in %s. No rig gets physics."),Profiles.Num(),*Path);
            Profiles.Reset();
            return;
        }
        if(HasProfile(P.Model))
        {
            UE_LOG(LogTemp,Error,TEXT("TORRID PHYSICS duplicate profile %s"),*P.Model);
            Profiles.Reset();
            return;
        }
        Profiles.Add(MoveTemp(P));
    }
    bLoaded=true;
    UE_LOG(LogTemp,Display,TEXT("TORRID PHYSICS %d profiles%s"),Profiles.Num(),bNoVapour?TEXT(", vapour off (-NoVapour)"):TEXT(""));
}

bool UTidePhysics::HasProfile(const FString& Model) const
{
    for(const auto& P:Profiles)if(P.Model==Model)return true;
    return false;
}

// ---------------------------------------------------------------- binding

UMaterialInstanceDynamic* UTidePhysics::VapourMaterial()
{
    if(Vapour || bNoVapour)return Vapour;
    auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Workshop/Steam/M_Steam.M_Steam"));
    if(!Base)
    {
        if(!bWarnedMaterial)UE_LOG(LogTemp,Warning,TEXT("TORRID PHYSICS missing /Game/Workshop/Steam/M_Steam. Run Tools/ImportSteam.ps1. Steam is simulated but not drawn."));
        bWarnedMaterial=true;
        return nullptr;
    }
    Vapour=UMaterialInstanceDynamic::Create(Base,this);
    return Vapour;
}

int32 UTidePhysics::Bind(const FString& Model,USceneComponent* Root,USceneComponent* Body)
{
    if(!Ready() || !IsValid(Root) || !Root->IsRegistered())return -1;
    int32 Index=-1;
    for(int32 I=0;I<Profiles.Num();I++)if(Profiles[I].Model==Model){Index=I;break;}
    if(Index<0)return -1;
    int32 Handle=-1;
    for(int32 I=0;I<Rigs.Num();I++)if(Rigs[I].Profile<0){Handle=I;break;}
    if(Handle<0){Handle=Rigs.Num();Rigs.AddDefaulted();}
    FRig& R=Rigs[Handle];
    R=FRig();
    R.Profile=Index;
    R.Root=Root;
    R.Body=IsValid(Body)?Body:Root;
    R.Rest=R.Applied=R.Body->GetRelativeTransform();
    R.Ports=Profiles[Index].Ports;
    R.Random.Initialize(int32((GetTypeHash(Model)^uint32(Handle*7919))&0x7fffffff));
    // Pilot pressure so a machine does not start stone cold every visit.
    R.Pressure=Profiles[Index].BurstTo*.55;
    R.Temp=.3;
    AActor* Owner=GetOwner();
    UMaterialInstanceDynamic* Paint=Owner && Owner->GetRootComponent()?VapourMaterial():nullptr;
    if(Paint)
    {
        auto* Cloud=NewObject<UProceduralMeshComponent>(Owner);
        Cloud->SetMobility(EComponentMobility::Movable);
        Cloud->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Cloud->ComponentTags.Add(TEXT("Steam")); // shots pass through it, see ShotWall
        Cloud->SetCanEverAffectNavigation(false);
        Cloud->SetCastShadow(false);
        Cloud->bUseAsyncCooking=false;
        Cloud->SetTranslucentSortPriority(2);
        Cloud->SetupAttachment(Owner->GetRootComponent());
        Cloud->SetMaterial(0,Paint);
        // One fixed-size section. Unused quads collapse to a point with zero
        // alpha so every frame is an update, never a rebuild.
        const int32 Quads=TideRig::PuffBudget+TideRig::DripBudget;
        TArray<FVector> Points;Points.Init(FVector::ZeroVector,Quads*4);
        TArray<FVector> Normals;Normals.Init(FVector::UpVector,Quads*4);
        TArray<FVector2D> UV;UV.SetNumUninitialized(Quads*4);
        TArray<FColor> Colors;Colors.Init(FColor(0,0,0,0),Quads*4);
        TArray<FProcMeshTangent> Tangents;Tangents.Init(FProcMeshTangent(1.f,0.f,0.f),Quads*4);
        TArray<int32> Indices;Indices.Reserve(Quads*6);
        for(int32 Q=0;Q<Quads;Q++)
        {
            const int32 I=Q*4;
            UV[I]=FVector2D(0,0);UV[I+1]=FVector2D(1,0);UV[I+2]=FVector2D(1,1);UV[I+3]=FVector2D(0,1);
            Indices.Append({I,I+2,I+1,I,I+3,I+2});
        }
        Cloud->CreateMeshSection(0,Points,Indices,Normals,UV,{},{},{},Colors,Tangents,false);
        Cloud->SetVisibility(false);
        Cloud->RegisterComponent();
        R.Cloud=Cloud;
        Clouds.Add(Cloud);
    }
    return Handle;
}

void UTidePhysics::Silence(FRig& R)
{
    if(auto* Voice=R.HissVoice.Get()){Voice->Stop();Voice->DestroyComponent();}
    R.HissVoice.Reset();
}

void UTidePhysics::Unbind(int32& Handle)
{
    if(!Rigs.IsValidIndex(Handle)){Handle=-1;return;}
    FRig& R=Rigs[Handle];
    Silence(R);
    if(auto* Cloud=R.Cloud.Get()){Clouds.Remove(Cloud);Cloud->DestroyComponent();}
    R=FRig();
    Handle=-1;
}

int32 UTidePhysics::Bound() const
{
    int32 N=0;
    for(const auto& R:Rigs)if(R.Profile>=0)++N;
    return N;
}

void UTidePhysics::AddPort(int32 Handle,const TideRig::FPort& Port)
{
    if(!Rigs.IsValidIndex(Handle) || Rigs[Handle].Profile<0 || !TideRig::Finite(Port.At) || Port.Dir.IsNearlyZero())return;
    TideRig::FPort Copy=Port;
    Copy.Dir.Normalize();
    Rigs[Handle].Ports.Add(Copy);
}

void UTidePhysics::Drive(int32 Handle,const TideRig::FDrive& In)
{
    if(!Rigs.IsValidIndex(Handle) || Rigs[Handle].Profile<0)return;
    FRig& R=Rigs[Handle];
    R.In=In;
    R.In.Work=FMath::IsFinite(In.Work)?FMath::Clamp(In.Work,0.,1.):0.;
    R.In.Motion=FMath::IsFinite(In.Motion)?FMath::Clamp(In.Motion,-8.,8.):0.;
    R.In.Crank=FMath::IsFinite(In.Crank)?In.Crank:0.;
    if(auto* Body=R.External?nullptr:R.Body.Get())
    {
        // The caller reposed the part if it no longer sits where the mount left it.
        const FTransform Current=Body->GetRelativeTransform();
        if(!Current.Equals(R.Applied,1.e-3))R.Rest=Current;
    }
    R.Driven=true;
}

bool UTidePhysics::Sway(int32 Handle,FQuat& Tilt,double& LiftCm)
{
    Tilt=FQuat::Identity;LiftCm=0.;
    if(!Rigs.IsValidIndex(Handle) || Rigs[Handle].Profile<0)return false;
    FRig& R=Rigs[Handle];
    R.External=true;
    const FQuat Q(FRotator(R.Pitch,0.,R.Roll));
    if(Q.ContainsNaN() || !FMath::IsFinite(R.Bob))return false;
    Tilt=Q;LiftCm=R.Bob*100.;
    return true;
}

void UTidePhysics::Pulse(int32 Handle,double Strength)
{
    if(!Rigs.IsValidIndex(Handle) || Rigs[Handle].Profile<0 || !FMath::IsFinite(Strength))return;
    Rigs[Handle].PendingPulse=FMath::Clamp(Strength,0.,3.);
}

bool UTidePhysics::Healthy(int32 Handle) const
{
    return Rigs.IsValidIndex(Handle) && HealthyRig(Rigs[Handle]);
}

bool UTidePhysics::HealthyRig(const FRig& R) const
{
    if(R.Profile<0 || !Profiles.IsValidIndex(R.Profile))return false;
    const auto& P=Profiles[R.Profile];
    const double Values[]={R.Pitch,R.Roll,R.PitchRate,R.RollRate,R.Bob,R.BobRate,R.Pressure,R.Temp,R.Hiss};
    for(double V:Values)if(!FMath::IsFinite(V))return false;
    if(FMath::Abs(R.Pitch)>P.Limit*1.5+1.e-6 || FMath::Abs(R.Roll)>P.Limit*1.5+1.e-6)return false;
    if(R.Pressure<0. || R.Pressure>P.BurstAt*1.25 || R.Temp<0. || R.Temp>1.)return false;
    if(R.Puffs.Num()>TideRig::PuffBudget+TideRig::DripBudget)return false;
    for(const auto& Puff:R.Puffs)if(!TideRig::Finite(Puff.At) || !TideRig::Finite(Puff.Vel))return false;
    if(R.Cloud.IsValid() && (!R.Cloud->IsRegistered() || R.Cloud->GetComponentTransform().ContainsNaN()))return false;
    return true;
}

FString UTidePhysics::Report(int32 Handle) const
{
    if(!Rigs.IsValidIndex(Handle) || Rigs[Handle].Profile<0)return TEXT("unbound");
    const FRig& R=Rigs[Handle];
    int Puffs=0,Drops=0;
    for(const auto& Puff:R.Puffs)(Puff.Kind?Drops:Puffs)++;
    return FString::Printf(TEXT("%s pressure=%.2f temp=%.2f pitch=%.2f roll=%.2f bob=%.3f puffs=%d drips=%d bursts=%d strokes=%d resets=%d valve=%d"),
        *Profiles[R.Profile].Model,R.Pressure,R.Temp,R.Pitch,R.Roll,R.Bob,Puffs,Drops,R.Bursts,R.Strokes,R.Resets,R.Valve?1:0);
}

// ---------------------------------------------------------------- the frame

void UTidePhysics::Step(float DtIn,const FVector& Eye)
{
    if(!Ready())return;
    const double Dt=FMath::Clamp(double(DtIn),0.,TideRig::MaxFrame);
    if(Dt<=0.)return;
    Now+=Dt;
    UTideAudio* Audio=Sound();
    for(FRig& R:Rigs)
    {
        if(R.Profile<0)continue;
        USceneComponent* Root=R.Root.Get();
        if(!Root || !Root->IsRegistered())
        {
            // The owner destroyed the model without unbinding. Let the steam
            // finish in the air, then fall silent.
            Silence(R);
            if(R.Puffs.IsEmpty()){if(auto* Cloud=R.Cloud.Get())Cloud->SetVisibility(false);continue;}
            Simulate(R,Dt,FVector::ZeroVector,nullptr,Eye,nullptr);
            Draw(R,Eye);
            continue;
        }
        const FTransform Frame=Root->GetComponentTransform();
        if(Frame.ContainsNaN()){R.Resets++;R.HasLast=false;continue;}
        // Acceleration of the mount in the machine's own frame, in m/s^2.
        FVector Accel=FVector::ZeroVector;
        const FVector At=Frame.GetLocation()*.01;
        if(R.HasLast)
        {
            const FVector Delta=At-R.LastAt;
            if(Delta.Size()>TideRig::TeleportMetres){R.HasLast=false;R.Resets++;R.LastVel=FVector::ZeroVector;}
            else
            {
                const FVector Vel=Delta/Dt;
                Accel=(Vel-R.LastVel)/Dt;
                R.LastVel=Vel;
                if(Accel.Size()>TideRig::MaxAccel)Accel=Accel.GetSafeNormal()*TideRig::MaxAccel;
                Accel=Frame.GetRotation().UnrotateVector(Accel);
            }
        }
        R.LastAt=At;
        R.HasLast=true;
        if(!R.Driven)
        {
            // No pose this frame: the model is parked or hidden. Cool down,
            // keep the air moving, apply no new tilt.
            R.In.Work=0.;R.In.Motion=0.;
        }
        Simulate(R,Dt,Accel,&Frame,Eye,Audio);
        if(R.Driven && !R.External)
        {
            if(auto* Body=R.Body.Get())
            {
                const FQuat Sway(FRotator(R.Pitch,0.,R.Roll));
                FTransform Out=R.Rest;
                Out.SetRotation(Sway*R.Rest.GetRotation());
                Out.SetLocation(R.Rest.GetLocation()+FVector(0.,0.,R.Bob*100.));
                // A transform update per frame is not free: skip it when the
                // machine is out of sight range or the sway has not visibly moved.
                const bool InSight=FVector::DistSquared(Frame.GetLocation(),Eye)<FMath::Square(TideRig::RenderMetres*100.);
                const FTransform Current=Body->GetRelativeTransform();
                if(InSight)
                {
                    const bool Moved=Out.GetRotation().AngularDistance(Current.GetRotation())>FMath::DegreesToRadians(.02) ||
                                     FVector::DistSquared(Out.GetLocation(),Current.GetLocation())>.05*.05;
                    if(Moved && !Out.ContainsNaN()){Body->SetRelativeTransform(Out);R.Applied=Out;}
                }
                else
                {
                    // Out of sight: leave the part at rest, once, then stop writing.
                    if(Current.Equals(R.Applied,1.e-3) && !R.Applied.Equals(R.Rest,1.e-3))Body->SetRelativeTransform(R.Rest);
                    R.Rest=R.Applied=Body->GetRelativeTransform();
                }
            }
        }
        Draw(R,Eye);
        R.Driven=false;
    }
}

void UTidePhysics::Emit(FRig& R,const TideRig::FPort& Port,const FTransform* Frame,int Count,double Strength)
{
    using namespace TideRig;
    if(Count<=0 || Strength<=0.)return;
    const bool Drop=Port.Kind==FPort::Drip;
    const int32 Budget=Drop?TideRig::DripBudget:TideRig::PuffBudget;
    int32 Have=0;
    for(const auto& Puff:R.Puffs)if((Puff.Kind==1)==Drop)++Have;
    for(int I=0;I<Count;I++)
    {
        if(Have>=Budget)
        {
            // Replace the oldest of this kind rather than grow.
            int32 Oldest=-1;float Age=-1.f;
            for(int32 J=0;J<R.Puffs.Num();J++)if((R.Puffs[J].Kind==1)==Drop && R.Puffs[J].Age/R.Puffs[J].Life>Age){Age=R.Puffs[J].Age/R.Puffs[J].Life;Oldest=J;}
            if(Oldest<0)return;
            R.Puffs.RemoveAtSwap(Oldest);--Have;
        }
        FPuff Puff;
        Puff.Kind=Drop?1:0;
        Puff.Near=float(Port.Near);Puff.Full=float(Port.Full);
        // Position and direction in the world. Frame is in cm; ports in metres.
        FVector WorldAt=Port.At,WorldDir=Port.Dir;
        if(Frame)
        {
            WorldAt=Frame->TransformPosition(Port.At*100.)*.01;
            WorldDir=Frame->GetRotation().RotateVector(Port.Dir);
        }
        const FVector Side=FVector::CrossProduct(WorldDir,FMath::Abs(WorldDir.Z)<.9?FVector::UpVector:FVector::ForwardVector).GetSafeNormal();
        const FVector Other=FVector::CrossProduct(WorldDir,Side);
        const double Angle=R.Random.FRandRange(0.,UE_TWO_PI),Cone=Port.Spread*FMath::Sqrt(R.Random.FRand());
        const FVector Dir=(WorldDir*FMath::Cos(Cone)+(Side*FMath::Cos(Angle)+Other*FMath::Sin(Angle))*FMath::Sin(Cone)).GetSafeNormal();
        const double Speed=Port.Speed*Strength*R.Random.FRandRange(.8,1.2);
        Puff.At=WorldAt+Dir*(Port.Size*.3)+Side*R.Random.FRandRange(-.3,.3)*Port.Size+Other*R.Random.FRandRange(-.3,.3)*Port.Size;
        Puff.Vel=Dir*Speed;
        Puff.Life=float(Port.Life*R.Random.FRandRange(.8,1.25));
        Puff.Spin=float(R.Random.FRandRange(0.,UE_TWO_PI));
        if(Drop)
        {
            Puff.Size=float(Port.Size);
            Puff.Grow=0.f;Puff.Heat=0.f;Puff.Density=.9f;
            Puff.Vel+=FVector(R.Random.FRandRange(-.04,.04),R.Random.FRandRange(-.04,.04),0.);
        }
        else
        {
            Puff.Size=float(Port.Size*R.Random.FRandRange(.85,1.15));
            switch(Port.Kind)
            {
                case FPort::Vent:    Puff.Grow=float(Port.Size*2.2);Puff.Heat=.5f;Puff.Density=.55f;break;
                case FPort::Exhaust: Puff.Grow=float(Port.Size*3.6);Puff.Heat=.95f;Puff.Density=.62f*float(FMath::Min(1.,Strength));break;
                default:             Puff.Grow=float(Port.Size*3.);Puff.Heat=1.f;Puff.Density=.78f;break;
            }
        }
        R.Puffs.Add(Puff);++Have;
    }
}

void UTidePhysics::Simulate(FRig& R,double Dt,const FVector& Accel,const FTransform* Frame,const FVector& Eye,UTideAudio* Audio)
{
    using namespace TideRig;
    const FProfile& P=Profiles[R.Profile];
    R.Seconds+=Dt;
    const double Work=R.In.Work,Motion=R.In.Motion;
    const double EyeMetres=Frame?FVector::Dist(Frame->GetLocation(),Eye)*.01:1.e6;
    const bool Near=R.In.Near && EyeMetres<RenderMetres && !bNoVapour;
    const bool Audible=Near && EyeMetres<CueMetres && Audio && Frame && R.Root.IsValid();

    // The mount and the boiler at a fixed rate.
    const int Steps=FMath::Max(1,FMath::CeilToInt(Dt/Substep));
    const double H=Dt/Steps;
    const double LimitRad=FMath::DegreesToRadians(P.Limit);
    double PitchRad=FMath::DegreesToRadians(R.Pitch),RollRad=FMath::DegreesToRadians(R.Roll);
    double PitchRate=FMath::DegreesToRadians(R.PitchRate),RollRate=FMath::DegreesToRadians(R.RollRate);
    bool Opened=false;int Strokes=0;double Vented=0.;
    // Forward acceleration tips the casting back; an acceleration to the
    // right rolls it left. Equilibrium tilt is accel over g, the pendulum rule.
    const double PitchTarget=-FMath::Clamp(Accel.X/Gravity,-.6,.6);
    const double RollTarget=FMath::Clamp(Accel.Y/Gravity,-.6,.6);
    const double Heave=-FMath::Clamp(Accel.Z/Gravity,-1.,1.)*P.Bob*2.;
    // The work gesture itself shifts the load a little: a slow lean into the task.
    const double Lean=.35*LimitRad*Work;
    // Travel over setts: a faint tremble at the wheel rate.
    const double Tremble=FMath::Min(1.,FMath::Abs(Motion))*.004;
    for(int I=0;I<Steps;I++)
    {
        const double T=R.Seconds-Dt+H*(I+1);
        const double Shake=Tremble*FMath::Sin(T*23.1)*FMath::Cos(T*7.3);
        auto Spring=[&](double& X,double& V,double Target)
        {
            V+=H*(P.Stiffness*(Target-X)-P.Damping*V);
            X+=H*V;
            // A soft stop at the limit instead of a hard clamp, so the rate
            // bleeds off rather than snapping.
            if(X>LimitRad){X=LimitRad;V=FMath::Min(V,0.)*.5;}
            if(X<-LimitRad){X=-LimitRad;V=FMath::Max(V,0.)*.5;}
        };
        Spring(PitchRad,PitchRate,PitchTarget*LimitRad*2.2+Lean+Shake);
        Spring(RollRad,RollRate,RollTarget*LimitRad*2.2+Shake*.6);
        R.BobRate+=H*(P.Stiffness*1.6*(Heave-R.Bob)-P.Damping*1.3*R.BobRate);
        R.Bob+=H*R.BobRate;
        R.Bob=FMath::Clamp(R.Bob,-P.Bob*3.,P.Bob*3.);

        // Boiler. The gain tails off as the drum fills; the leak is the hiss.
        const double Gain=(P.Idle+P.Firing*Work)*FMath::Max(0.,1.-R.Pressure/(P.BurstAt*2.5));
        double Flow=P.Leak*R.Pressure;
        if(R.Valve)
        {
            const double Release=(P.BurstAt-P.BurstTo)/.55;
            Flow+=Release;
            if(R.Pressure<=P.BurstTo)R.Valve=false;
        }
        R.Pressure+=H*(Gain-Flow);
        R.Pressure=FMath::Clamp(R.Pressure,0.,P.BurstAt*1.2);
        Vented+=H*Flow;
        if(!R.Valve && R.Pressure>=P.BurstAt)
        {
            R.Valve=true;Opened=true;R.Bursts++;
            // The valve's recoil: a kick on the mount and a lift of the body.
            PitchRate+=P.Burst*.9*LimitRad;
            R.BobRate+=P.Burst*P.Bob*9.;
        }
        // Pipes warm toward the steam and cool toward the weather.
        R.Temp+=H*((FMath::Clamp(R.Pressure/P.BurstAt,0.,1.)*(.55+.45*Work)-R.Temp)*.07);
        R.Temp=FMath::Clamp(R.Temp,0.,1.);
    }
    R.Pitch=FMath::RadiansToDegrees(PitchRad);R.Roll=FMath::RadiansToDegrees(RollRad);
    R.PitchRate=FMath::RadiansToDegrees(PitchRate);R.RollRate=FMath::RadiansToDegrees(RollRate);
    if(!FMath::IsFinite(R.Pitch) || !FMath::IsFinite(R.Roll) || !FMath::IsFinite(R.Bob) || !FMath::IsFinite(R.Pressure) || !FMath::IsFinite(R.Temp))
    {
        R.Pitch=R.Roll=R.PitchRate=R.RollRate=R.Bob=R.BobRate=0.;
        R.Pressure=P.BurstTo*.5;R.Temp=.3;R.Valve=false;R.Resets++;
    }

    // Outlets. The crank fires exhaust strokes, the valve fires bursts, the
    // vents breathe with the pressure and the cold pipes drip.
    const double Phase=FMath::Fmod(FMath::Fmod(R.In.Crank/UE_TWO_PI,1.)+1.,1.);
    const double Head=FMath::Clamp(R.Pressure/P.BurstAt,0.,1.);
    const double Condense=P.Ambient*(1.-R.Temp)*FMath::Sqrt(Head);
    double PulseNow=R.PendingPulse;R.PendingPulse=0.;
    for(auto& Port:R.Ports)
    {
        switch(Port.Kind)
        {
        case FPort::Vent:
            Port.Accum+=Dt*Port.Rate*FMath::Pow(Head,.7)*(R.Valve?2.5:1.);
            if(Near){const int N=FMath::FloorToInt(Port.Accum);if(N>0){Emit(R,Port,Frame,N,.6+.6*Head);Port.Accum-=N;}}
            else Port.Accum=FMath::Fmod(Port.Accum,1.);
            break;
        case FPort::Exhaust:
        {
            bool Fire=false;
            if(Port.Sync>=0.)
            {
                if(Port.LastPhase>=0.)
                {
                    const double A=Port.LastPhase,B=Phase,S=Port.Sync;
                    Fire=B>=A?(S>A && S<=B):(S>A || S<=B);
                }
                Port.LastPhase=Phase;
            }
            if(PulseNow>0.)Fire=true;
            if(Fire && R.Seconds-Port.LastFire>.07)
            {
                Port.LastFire=R.Seconds;
                const double Strength=(PulseNow>0.?PulseNow:1.)*(.35+.65*Head);
                R.Pressure=FMath::Max(0.,R.Pressure-P.Load*(.5+.5*Head));
                ++Strokes;
                if(Near)Emit(R,Port,Frame,FMath::Max(1,FMath::RoundToInt(Port.Rate*Strength)),Strength);
            }
            break;
        }
        case FPort::Burst:
            if(Opened && Near)Emit(R,Port,Frame,FMath::Max(1,FMath::RoundToInt(Port.Rate)),1.+.4*P.Burst);
            break;
        case FPort::Drip:
            Port.Accum+=Dt*Port.Rate*Condense;
            if(Near){const int N=FMath::FloorToInt(Port.Accum);if(N>0){Emit(R,Port,Frame,N,1.);Port.Accum-=N;R.Drips+=N;}}
            else Port.Accum=FMath::Fmod(Port.Accum,1.);
            break;
        default:break;
        }
    }
    R.Strokes+=Strokes;

    // Sound. A hiss loop on the machine follows the leak and the valve; the
    // strokes, the valve and the drips are positioned cues.
    const double HissTarget=FMath::Clamp(Vented/Dt/(P.Leak*P.BurstAt+1.e-6)*.35+(R.Valve?.75:0.),0.,1.);
    R.Hiss=FMath::FInterpTo(R.Hiss,HissTarget,Dt,R.Valve?14.:3.);
    if(Audible && !P.Hiss.IsEmpty())
    {
        if(!R.HissVoice.IsValid() && R.Hiss>.04)
            R.HissVoice=Audio->LoopOn(P.Hiss,R.Root.Get(),FVector::ZeroVector,0.f,true);
        if(auto* Voice=R.HissVoice.Get())
        {
            Voice->SetVolumeMultiplier(float(R.Hiss*.42));
            Voice->SetPitchMultiplier(float(.86+.28*Head));
        }
    }
    else if(R.HissVoice.IsValid())
    {
        if(auto* Voice=R.HissVoice.Get())Voice->SetVolumeMultiplier(0.f);
        if(!Audible)Silence(R);
    }
    if(Audible)
    {
        auto CueAt=[&](const FString& Name,const FVector& At)
        {
            if(Name.IsEmpty())return;
            Audio->CueOn(Name,R.Root.Get(),At*100.);
        };
        if(Opened)for(const auto& Port:R.Ports)if(Port.Kind==FPort::Burst){CueAt(P.BurstCue,Port.At);break;}
        if(Strokes && !P.ChuffCue.IsEmpty())for(const auto& Port:R.Ports)if(Port.Kind==FPort::Exhaust){CueAt(P.ChuffCue,Port.At);break;}
        if(R.Drips && R.Seconds>R.DripDue && !P.DripCue.IsEmpty() && EyeMetres<11.)
        {
            for(const auto& Port:R.Ports)if(Port.Kind==FPort::Drip){CueAt(P.DripCue,Port.At+FVector(0,0,-.6));break;}
            R.DripDue=R.Seconds+R.Random.FRandRange(.5,1.4);
        }
    }

    // The air. Vapour rises while it is warm, cools, slows and thins. Drops fall.
    const FVector Gust=Wind*(1.+.35*FMath::Sin(Now*.61))+FVector(.12*FMath::Sin(Now*1.7),.1*FMath::Cos(Now*1.3),0.);
    const double Floor=Frame?Frame->GetLocation().Z*.01-.08:-1.e9;
    for(int32 I=R.Puffs.Num()-1;I>=0;I--)
    {
        FPuff& Puff=R.Puffs[I];
        Puff.Age+=float(Dt);
        if(Puff.Age>=Puff.Life){R.Puffs.RemoveAtSwap(I);continue;}
        if(Puff.Kind)
        {
            Puff.Vel.Z-=Gravity*Dt;
            Puff.Vel-=Puff.Vel*FMath::Min(1.,.6*Dt);
            Puff.At+=Puff.Vel*Dt;
            if(Puff.At.Z<Floor-1.5){R.Puffs.RemoveAtSwap(I);continue;}
        }
        else
        {
            // A fresh puff keeps its jet and rises as a plume off the outlet;
            // the wind takes it as it ages. Entraining it at full strength from
            // birth laid every vent's steam flat along the street.
            const double Entrain=.15+.95*FMath::SmoothStep(0.,.45,double(Puff.Age/Puff.Life));
            const FVector Swirl(FMath::Sin(Now*2.1+Puff.At.X*3.7+Puff.Spin),FMath::Cos(Now*1.7+Puff.At.Y*2.9+Puff.Spin),0.);
            FVector Pull=Gust-Puff.Vel;
            Pull.X*=Entrain;Pull.Y*=Entrain;Pull.Z*=.6;
            Puff.Vel+=(FVector::UpVector*(1.35*Puff.Heat)+Pull+Swirl*(.3*Entrain))*Dt;
            Puff.At+=Puff.Vel*Dt;
            Puff.Heat=FMath::Max(0.f,Puff.Heat-float(Dt)*.4f);
            Puff.Size+=Puff.Grow*float(Dt);
            Puff.Spin+=float(Dt)*(.4f+.3f*Puff.Heat);
        }
        if(!Finite(Puff.At) || !Finite(Puff.Vel))R.Puffs.RemoveAtSwap(I);
    }
}

void UTidePhysics::Draw(FRig& R,const FVector& Eye)
{
    auto* Cloud=R.Cloud.Get();
    if(!Cloud)return;
    if(R.Puffs.IsEmpty()){if(Cloud->IsVisible())Cloud->SetVisibility(false);return;}
    if(!Cloud->IsVisible())Cloud->SetVisibility(true);
    const int32 Quads=TideRig::PuffBudget+TideRig::DripBudget;
    static TArray<FVector> Points;static TArray<FVector> Normals;static TArray<FColor> Colors;static TArray<FProcMeshTangent> Tangents;
    Points.SetNumUninitialized(Quads*4);Normals.SetNumUninitialized(Quads*4);Colors.SetNumUninitialized(Quads*4);Tangents.SetNumUninitialized(Quads*4);
    const FTransform& Local=Cloud->GetComponentTransform();
    int32 Q=0;
    for(const FPuff& Puff:R.Puffs)
    {
        if(Q>=Quads)break;
        const FVector World=Puff.At*100.;
        const double Range=FVector::Dist(World,Eye)*.01;
        // A puff at the lens fills the screen with overdraw and reads as fog
        // on the glass: drop it, and fade the ones that are close.
        if(Range<Puff.Near)continue;
        const float Near=float(FMath::SmoothStep(double(Puff.Near),double(Puff.Full),Range));
        const FVector Toward=(World-Eye).GetSafeNormal();
        if(Toward.IsNearlyZero())continue;
        const double Radius=FMath::Min(double(Puff.Size),TideRig::MaxPuffMetres)*100.;
        FVector Right=FVector::CrossProduct(Toward,FVector::UpVector).GetSafeNormal();
        if(Right.IsNearlyZero())Right=FVector::RightVector;
        FVector Up=FVector::CrossProduct(Right,Toward);
        FColor Col;
        FVector U,V;
        const float T=FMath::Clamp(Puff.Age/Puff.Life,0.f,1.f);
        if(Puff.Kind)
        {
            // A droplet: a short vertical streak, brighter as it falls faster.
            const double Fall=FMath::Min(1.,Puff.Vel.Size()*.25);
            U=Right*Radius;
            V=FVector::UpVector*(Radius*(1.6+Fall*4.));
            const float A=FMath::Clamp(1.f-T*T,0.f,1.f)*Puff.Density*Near;
            Col=FColor(185,205,225,uint8(FMath::Clamp(A*255.f,0.f,255.f)));
        }
        else
        {
            const double C=FMath::Cos(Puff.Spin),S=FMath::Sin(Puff.Spin);
            U=(Right*C+Up*S)*Radius;
            V=(Up*C-Right*S)*Radius;
            // Opacity rises in the first eighth, then thins as the puff spreads.
            // The linear-ish tail keeps a spent puff visibly dissolving rather
            // than blinking out.
            const float Fade=FMath::SmoothStep(0.f,.12f,T)*FMath::Pow(1.f-T,1.2f);
            const float Thin=FMath::Clamp(float(FMath::Square(.14/FMath::Max(.04f,Puff.Size))),.08f,1.f);
            const float A=Puff.Density*Fade*(.45f+.55f*Thin)*Near;
            const FLinearColor Warm(.94f,.93f,.90f),Cold(.78f,.82f,.87f);
            Col=(Cold+(Warm-Cold)*Puff.Heat).ToFColor(false);
            Col.A=uint8(FMath::Clamp(A*255.f,0.f,255.f));
        }
        const int32 I=Q*4;
        const FVector Corner[4]={World-U-V,World+U-V,World+U+V,World-U+V};
        for(int K=0;K<4;K++)
        {
            Points[I+K]=Local.InverseTransformPosition(Corner[K]);
            Normals[I+K]=-Toward;
            Colors[I+K]=Col;
            Tangents[I+K]=FProcMeshTangent(Right,false);
        }
        ++Q;
    }
    for(;Q<Quads;Q++)
    {
        const int32 I=Q*4;
        for(int K=0;K<4;K++){Points[I+K]=FVector::ZeroVector;Normals[I+K]=FVector::UpVector;Colors[I+K]=FColor(0,0,0,0);Tangents[I+K]=FProcMeshTangent(1.f,0.f,0.f);}
    }
    Cloud->UpdateMeshSection(0,Points,Normals,{},{},{},{},Colors,Tangents);
}

// ---------------------------------------------------------------- self test

#if !UE_BUILD_SHIPPING
bool UTidePhysics::SelfTest()
{
    using namespace TideRig;
    if(!Ready()){UE_LOG(LogTemp,Error,TEXT("TORRID PHYSICS no profiles to test"));return false;}
    bool Pass=true;
    // The offline test always simulates emission, whatever the launch switches say.
    TGuardValue<bool> VapourOn(bNoVapour,false);
    const double Rates[]={30.,60.,144.};
    for(int32 Index=0;Index<Profiles.Num();Index++)
    {
        const FProfile& P=Profiles[Index];
        for(double Rate:Rates)
        {
            FRig R;
            R.Profile=Index;R.Ports=P.Ports;R.Random.Initialize(17+Index);
            R.Pressure=P.BurstTo*.55;R.Temp=.3;R.In.Near=true;
            const double Dt=1./Rate;
            double MaxPitch=0.,MaxRoll=0.,MaxPressure=0.,MinPressure=1.e9;
            int32 MaxPuffs=0,Strokes=0;
            const int Frames=FMath::RoundToInt(240.*Rate);
            // A frame of the machine at the origin so emission runs; the sway
            // sees a scripted acceleration: brisk starts, stops and a turn.
            const FTransform Frame=FTransform::Identity;
            for(int F=0;F<Frames;F++)
            {
                const double T=F*Dt;
                const double Cycle=FMath::Fmod(T,19.);
                R.In.Work=Cycle>6. && Cycle<11.?1.:0.;
                R.In.Motion=Cycle<6.?1.1:Cycle>11. && Cycle<17.?-1.1:0.;
                R.In.Crank+=Dt*(.9+2.*FMath::Abs(R.In.Motion));
                const FVector Accel(Cycle<.4?2.6:Cycle>5.6 && Cycle<6.?-2.6:0.,Cycle>13. && Cycle<13.5?1.8:0.,F%97==0?.9:0.);
                if(P.Ports.ContainsByPredicate([](const FPort& Port){return Port.Kind==FPort::Exhaust && Port.Sync<0.;}) && F%int(Rate*.45)==0)R.PendingPulse=1.;
                Simulate(R,Dt,Accel,&Frame,FVector(800.,0.,170.),nullptr);
                MaxPitch=FMath::Max(MaxPitch,FMath::Abs(R.Pitch));MaxRoll=FMath::Max(MaxRoll,FMath::Abs(R.Roll));
                MaxPressure=FMath::Max(MaxPressure,R.Pressure);MinPressure=FMath::Min(MinPressure,R.Pressure);
                MaxPuffs=FMath::Max(MaxPuffs,R.Puffs.Num());
                const bool Ok=HealthyRig(R);
                if(!Ok || R.Resets)
                {
                    UE_LOG(LogTemp,Error,TEXT("TORRID PHYSICS %s at %.0f Hz failed on frame %d: %s"),*P.Model,Rate,F,*FString::Printf(TEXT("pressure=%.3f pitch=%.3f roll=%.3f bob=%.4f puffs=%d resets=%d"),R.Pressure,R.Pitch,R.Roll,R.Bob,R.Puffs.Num(),R.Resets));
                    Pass=false;break;
                }
            }
            Strokes=R.Strokes;
            const bool HasVent=P.Ports.ContainsByPredicate([](const FPort& Port){return Port.Kind!=FPort::Drip;});
            // Four minutes with the firing cycling must open the valve at least
            // once, and the mount must have moved and come back.
            if(R.Bursts<1){UE_LOG(LogTemp,Error,TEXT("TORRID PHYSICS %s never opened its valve at %.0f Hz (max pressure %.2f of %.2f)"),*P.Model,Rate,MaxPressure,P.BurstAt);Pass=false;}
            if(MaxPitch<.05){UE_LOG(LogTemp,Error,TEXT("TORRID PHYSICS %s mount never moved at %.0f Hz"),*P.Model,Rate);Pass=false;}
            if(FMath::Abs(R.Pitch)>P.Limit*.5 && R.In.Motion==0.){UE_LOG(LogTemp,Error,TEXT("TORRID PHYSICS %s mount did not settle at %.0f Hz: %.2f deg"),*P.Model,Rate,R.Pitch);Pass=false;}
            if(HasVent && MaxPuffs<1){UE_LOG(LogTemp,Error,TEXT("TORRID PHYSICS %s made no steam at %.0f Hz"),*P.Model,Rate);Pass=false;}
            UE_LOG(LogTemp,Display,TEXT("TORRID PHYSICS %s %.0f Hz pitch<=%.2f roll<=%.2f pressure %.2f..%.2f bursts=%d strokes=%d drips=%d puffs<=%d"),
                *P.Model,Rate,MaxPitch,MaxRoll,MinPressure,MaxPressure,R.Bursts,Strokes,R.Drips,MaxPuffs);
        }
    }
    return Pass;
}
#endif

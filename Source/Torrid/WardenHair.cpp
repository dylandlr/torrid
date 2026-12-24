// A short combed groom on the fitted Oakum head. The underlying hair mass
// and his finer temple fibres are part of the original character.
#include "CoreMinimal.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Actor.h"
#include "GroomAsset.h"
#include "GroomComponent.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"

namespace VeyHands
{
#include "WardenHair.inl"

static float LockParameter(const TCHAR* Key,float Default,float Minimum,float Maximum)
{
    float Value=Default;
    FParse::Value(FCommandLine::Get(),Key,Value);
    return FMath::IsFinite(Value)?FMath::Clamp(Value,Minimum,Maximum):Default;
}

void FWardenHair::Show(UPoseableMeshComponent* Body,bool ShowHair)
{
    if (ShowHair && Body && !Attempted)
    {
        Attempted=true;
        const TCHAR* Cmd=FCommandLine::Get();
        if (FParse::Param(Cmd,TEXT("WardenNoGroom"))) return;
        FString Key;
        if (!FParse::Value(Cmd,TEXT("WardenGroom="),Key)) Key=TEXT("OakComb");
        if (!Key.StartsWith(TEXT("Oak")) || Key.Len()>24) return;
        for (TCHAR C:Key) if (!FChar::IsAlnum(C)) return;

        const FString Path=TEXT("/Game/Workshop/Crest/WardenFlow/G_")+Key;
        const USkeletalMesh* Mesh=Cast<USkeletalMesh>(Body->GetSkinnedAsset());
        if (!Mesh || !FPackageName::DoesPackageExist(Path))
        {
            UE_LOG(LogTemp,Warning,TEXT("WARDEN no %s, original hair retained"),*Path);
            return;
        }
        const FReferenceSkeleton& Ref=Mesh->GetRefSkeleton();
        Bone=Ref.FindBoneIndex(TEXT("head"));
        if (Bone==INDEX_NONE || !Body->GetOwner()) return;
        FTransform Rest=FTransform::Identity;
        for (int32 J=Bone;J!=INDEX_NONE;J=Ref.GetParentIndex(J)) Rest*=Ref.GetRefBonePose()[J];
        Rest.NormalizeRotation();
        // The .wgr points are relative to the neutral interocular point in
        // body axes. Use the full reference transform, including bone roll.
        EyeToHead=FTransform(FVector(0.,9.5,164.3))*Rest.Inverse();
        UGroomAsset* Asset=LoadObject<UGroomAsset>(nullptr,*(Path+TEXT(".G_")+Key));
        if (!Asset || Asset->GetHairGroupsInfo().Num()!=1 || !Asset->GetHairGroupsInfo()[0].NumCurves) return;
        // Keep the approved sweep in play until simulated roots hold the part
        // through the full hood and mask change. Explicit opt-in for QA.
        const bool Sim=FParse::Param(Cmd,TEXT("WardenSimLocks")) &&
            !FParse::Param(Cmd,TEXT("WardenStillLocks"));
        Stress=FParse::Param(Cmd,TEXT("WardenWindTest"));
        UGroomComponent* G=NewObject<UGroomComponent>(Body->GetOwner(),NAME_None,RF_Transient);
        G->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        G->SetCanEverAffectNavigation(false);
        G->SetWorldTransform(EyeToHead*Body->GetBoneTransform(Bone));
        G->SetBoundsScale(1.25f);
        auto& S=G->SimulationSettings;
        S.bOverrideSettings=true;
        S.SolverSettings.bEnableSimulation=Sim;
        S.SimulationSetup.bLocalSimulation=true;
        S.SimulationSetup.LocalBone.Reset();
        S.SimulationSetup.LinearVelocityScale=LockParameter(TEXT("WardenInertia="),.52f,0.f,1.f);
        S.SimulationSetup.AngularVelocityScale=LockParameter(TEXT("WardenTwist="),.78f,0.f,1.f);
        S.ExternalForces.AirDrag=LockParameter(TEXT("WardenDrag="),.21f,0.f,1.f);
        Wind=FVector(1.,.27,.08).GetSafeNormal()*LockParameter(TEXT("WardenWind="),0.f,0.f,650.f);
        S.ExternalForces.AirVelocity=Wind;
        S.MaterialConstraints.BendStiffness=LockParameter(TEXT("WardenBend="),.009f,.0001f,2.f);
        S.MaterialConstraints.BendDamping=LockParameter(TEXT("WardenDamp="),.016f,0.f,1.f);
        S.MaterialConstraints.StretchDamping=.012f;
        S.MaterialConstraints.StretchStiffness=1.f;
        G->SetGroomAsset(Asset);
        G->RegisterComponent();
        G->AddTickPrerequisiteComponent(Body);
        G->SetForcedLOD(0);
        if (UMaterialInterface* Parent=G->GetMaterial(0))
        {
            if (UMaterialInstanceDynamic* Tint=G->CreateDynamicMaterialInstance(0,Parent))
            {
                Tint->SetScalarParameterValue(TEXT("Pigment"),LockParameter(TEXT("WardenPigment="),1.f,.03f,5.f));
                Tint->SetScalarParameterValue(TEXT("GlossWidth"),LockParameter(TEXT("WardenRoughness="),.49f,.1f,1.f));
                Tint->SetScalarParameterValue(TEXT("Highlight"),LockParameter(TEXT("WardenHighlight="),.32f,.01f,1.f));
            }
        }
        Hair=G;
        const auto& Info=Asset->GetHairGroupsInfo()[0];
        UE_LOG(LogTemp,Display,TEXT("WARDEN locks %s strands %d guides %d head %d rest %s sim %d bend %f drag %f"),
            *Key,Info.NumCurves,Info.NumGuides,Bone,*Rest.ToString(),int(G->IsSimulationEnable(0,0)),
            S.MaterialConstraints.BendStiffness,S.ExternalForces.AirDrag);
    }
    if (!Hair.IsValid() || Visible==ShowHair) return;
    Visible=ShowHair;
    Hair->SetVisibility(ShowHair);
    Hair->SetCastShadow(ShowHair);
    Reset=true;
}

void FWardenHair::Pose(UPoseableMeshComponent* Body,bool Rebase,double Dt)
{
    if (!Visible || !Hair.IsValid() || !Body) return;
    UGroomComponent* G=CastChecked<UGroomComponent>(Hair.Get());
    // A poseable leader can itself be hidden while its follower is drawn.
    // Read the refreshed world pose explicitly instead of inheriting visibility.
    FTransform X=EyeToHead*Body->GetBoneTransform(Bone);
    X.NormalizeRotation();
    if (X.ContainsNaN()) {Reset=true;return;}
    const bool Cut=Rebase || Reset || Dt>.15;
    G->SetWorldTransform(X,false,nullptr,Cut?ETeleportType::TeleportPhysics:ETeleportType::None);
    if (Cut) G->ResetSimulation();
    Reset=false;
    Age+=FMath::Clamp(Dt,0.,.1);
    if (Stress)
    {
        // Test only. A single cross-wind gust with a calm lead-in and tail.
        const double Phase=FMath::Clamp((Age-3.7)/1.2,0.,1.);
        const double Gust=FMath::Square(FMath::Sin(PI*Phase));
        G->SimulationSettings.ExternalForces.AirVelocity=Wind+X.GetUnitAxis(EAxis::X)*Gust*340.;
    }
    if (Frames==1 || Frames==48 || Frames==120)
    {
        const UNiagaraComponent* N=G->GetNiagaraComponent(0);
        UMaterialInterface* M=G->GetMaterial(0,EHairGeometryType::Strands,true);
        UE_LOG(LogTemp,Display,TEXT("WARDEN pose %d center %s extent %s shader %s solver %s active %d"),
            Frames,*X.GetLocation().ToString(),*G->Bounds.BoxExtent.ToString(),
            *GetNameSafe(M?M->GetBaseMaterial():nullptr),*GetNameSafe(N?N->GetAsset():nullptr),int(N && N->IsActive()));
    }
    ++Frames;
}
}

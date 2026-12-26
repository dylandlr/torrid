// Editor-only exchange for groom guides authored on the fitted Oakum head.
// Exported positions are centimetres in the eye frame; no FBX scene axes or
// actor scale are baked into the simulation. Only a cooked UGroomAsset ships.
#if WITH_EDITOR
#include "CoreMinimal.h"
#include "GroomAsset.h"
#include "GroomEdit.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Serialization/MemoryReader.h"
#include "UObject/Package.h"
#include "UObject/SavePackage.h"

namespace WardenImport
{
static bool Read(TArray<uint8>& Bytes, FEditableGroomGroup& Group)
{
    FMemoryReader R(Bytes);
    uint32 Magic=0, Steps=0, Regions=0;
    R << Magic << Steps << Regions;
    if (R.IsError() || Magic!=0x31524757 || Steps!=16 || !Regions || Regions>16) return false;
    Group.GroupIndex=Group.GroupID=0;
    Group.GroupName=TEXT("Warden");
    for (uint32 Region=0; Region<Regions; ++Region)
    {
        uint32 Count=0, Children=0;
        R << Count << Children;
        if (R.IsError() || !Count || Count>6000 || !Children || Children>96 ||
            Group.Strands.Num()+Count*Children>180000u ||
            Group.Guides.Num()+Count>8192u ||
            int64(Count)*(Children+1)*(Steps*4+3)*4 > R.TotalSize()-R.Tell()) return false;
        for (uint32 Clump=0; Clump<Count; ++Clump)
        {
            const uint32 Id=Group.Guides.Num();
            for (uint32 Child=0; Child<=Children; ++Child)
            {
                FLinearColor C=FLinearColor::White;
                R << C.R << C.G << C.B;
                if (!FMath::IsFinite(C.R+C.G+C.B) || C.R<0.f || C.G<0.f || C.B<0.f ||
                    C.R>1.f || C.G>1.f || C.B>1.f) return false;
                FEditableHairGuide* Guide=nullptr;
                FEditableHairStrand* Strand=nullptr;
                if (!Child)
                {
                    Guide=&Group.Guides.AddDefaulted_GetRef();
                    Guide->bHasGuideID=true;
                    Guide->GuideID=Id;
                    Guide->ControlPoints.Reserve(Steps);
                }
                else
                {
                    const uint32 Index=Group.Strands.Num();
                    Strand=&Group.Strands.AddDefaulted_GetRef();
                    Strand->bHasStrandID=Strand->bHasClumpID=true;
                    Strand->StrandID=Index;
                    Strand->ClumpID=Id;
                    // Keep the authored guide set. Let the builder blend nearby guides
                    // by curve distance instead of supplying a single rigid influence.
                    Strand->bHasClosestGuide=false;
                    Strand->ControlPoints.Reserve(Steps);
                }
                FVector3f Last=FVector3f::ZeroVector;
                for (uint32 I=0; I<Steps; ++I)
                {
                    FVector3f V=FVector3f::ZeroVector;
                    float Radius=0;
                    R << V.X << V.Z << V.Y << Radius;
                    if (R.IsError() || V.ContainsNaN() || V.SizeSquared()>1600.f ||
                        !(Radius>0.f && Radius<.03f)) return false;
                    if (!I)
                    {
                        const FVector2f UV(.5f+FMath::Atan2(V.X,V.Y+8.6f)/(2.f*PI),
                                           FMath::Clamp((V.Z+5.f)/22.f,0.f,1.f));
                        if (Guide) {Guide->bHasRootUV=true; Guide->RootUV=UV;}
                        else {Strand->bHasRootUV=true; Strand->RootUV=UV;}
                    }
                    else if ((V-Last).SizeSquared()<1.e-7f || (V-Last).SizeSquared()>4.f) return false;
                    Last=V;
                    const float U=float(I)/float(Steps-1);
                    if (Guide)
                    {
                        auto& P=Guide->ControlPoints.AddDefaulted_GetRef();
                        P.Position=V;
                        P.U=U;
                    }
                    else
                    {
                        auto& P=Strand->ControlPoints.AddDefaulted_GetRef();
                        P.Position=V;
                        P.U=U;
                        P.Radius=Radius;
                        P.BaseColor=C*(.72f+.49f*U);
                        P.BaseColor.A=1.f;
                        P.bHasColor=P.bHasRoughness=true;
                        P.Roughness=.46f;
                        P.AO=1.f;
                    }
                }
            }
        }
    }
    return !R.IsError() && R.Tell()==R.TotalSize();
}

static void Build(const TArray<FString>& Args)
{
    if (!IsRunningCommandlet() || Args.Num()!=1 || Args[0].IsEmpty() || Args[0].Len()>24) return;
    const FString& Key=Args[0];
    for (TCHAR C : Key) if (!FChar::IsAlnum(C)) return;
    const FString Name=TEXT("G_")+Key;
    const FString Folder=TEXT("/Game/Workshop/Crest/WardenFlow/");
    const FString Path=Folder+Name;
    TArray<uint8> Bytes;
    FEditableGroom Edit;
    FEditableGroomGroup& G=Edit.Groups.AddDefaulted_GetRef();
    if (!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectSavedDir()/TEXT("Crest")/(Key+TEXT(".wgr")))) ||
        !Read(Bytes,G))
    {
        UE_LOG(LogTemp,Error,TEXT("WARDEN invalid groom payload %s"),*Key);
        return;
    }
    UMaterialInterface* Material=LoadObject<UMaterialInterface>(nullptr, *(Folder+TEXT("M_FlowLocks.M_FlowLocks")));
    if (!Material || FPackageName::DoesPackageExist(Path))
    {
        UE_LOG(LogTemp,Error,TEXT("WARDEN missing strand shader or existing version %s"),*Path);
        return;
    }
    UPackage* Package=CreatePackage(*Path);
    UGroomAsset* Groom=NewObject<UGroomAsset>(Package,FName(*Name),RF_Public|RF_Standalone);
    Groom->SetNumGroup(1);
    auto& Interp=Groom->GetHairGroupsInterpolation()[0].InterpolationSettings;
    Interp.GuideType=EGroomGuideType::Imported;
    Interp.InterpolationQuality=EHairInterpolationQuality::High;
    Interp.InterpolationDistance=EHairInterpolationWeight::Parametric;
    auto& LODs=Groom->GetHairGroupsLOD()[0].LODs;
    LODs.SetNum(1);
    LODs[0].BindingType=EGroomBindingType::Rigid;
    LODs[0].Simulation=EGroomOverrideType::Auto;
    LODs[0].GlobalInterpolation=EGroomOverrideType::Disable;
    auto& P=Groom->GetHairGroupsPhysics()[0];
    P.SolverSettings.EnableSimulation=true;
    P.SolverSettings.NiagaraSolver=EGroomNiagaraSolvers::AngularSprings;
    P.StrandsParameters.StrandsSize=EGroomStrandsSize::Size16;
    P.StrandsParameters.StrandsThickness=.04f;
    P.StrandsParameters.StrandsSmoothing=.025f;
    P.ExternalForces.AirDrag=.2f;
    P.MaterialConstraints.BendConstraint.BendDamping=.012f;
    P.MaterialConstraints.BendConstraint.BendStiffness=.009f;
    P.MaterialConstraints.CollisionConstraint.SolveCollision=false;
    P.MaterialConstraints.CollisionConstraint.ProjectCollision=false;
    auto& Slots=Groom->GetHairGroupsMaterials();
    Slots.SetNum(1);
    Slots[0].SlotName=TEXT("BoundLocks");
    Slots[0].Material=Material;
    Groom->GetHairGroupsRendering()[0].MaterialSlotName=Slots[0].SlotName;
    ConvertToGroomAsset(Groom,&Edit,EEditableGroomOperations::Strands_Added|EEditableGroomOperations::Group_Added);
    auto Description=Groom->LoadHairDescription(EHairDescriptionType::Edit);
    Groom->CommitHairDescription(MoveTemp(Description),EHairDescriptionType::Source);
    Groom->CacheDerivedDatas();
    auto& Groups=Groom->GetHairGroupsInfo();
    if (Groups.Num()!=1 || Groups[0].NumCurves!=G.Strands.Num() || Groups[0].NumGuides!=G.Guides.Num())
    {
        UE_LOG(LogTemp,Error,TEXT("WARDEN wrong import counts %d %d expected %d %d"),
            Groups.Num()?Groups[0].NumCurves:0, Groups.Num()?Groups[0].NumGuides:0,G.Strands.Num(),G.Guides.Num());
        return;
    }
    Package->MarkPackageDirty();
    const FString Dest=FPackageName::LongPackageNameToFilename(Path,FPackageName::GetAssetPackageExtension());
    FSavePackageArgs Save;
    Save.TopLevelFlags=RF_Public|RF_Standalone;
    if (!UPackage::SavePackage(Package,Groom,*Dest,Save))
    {
        UE_LOG(LogTemp,Error,TEXT("WARDEN failed to save %s"),*Path);
        return;
    }
    UE_LOG(LogTemp,Display,TEXT("WARDEN imported %s, %d strands %d guides"),*Path,G.Strands.Num(),G.Guides.Num());
}

static FAutoConsoleCommand BuildCommand(TEXT("Warden.BuildLocks"),TEXT("Import an eye-space WGR1 groom"),
                                       FConsoleCommandWithArgsDelegate::CreateStatic(&Build));
}
#endif

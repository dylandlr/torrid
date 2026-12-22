// Optional assembly path for modular equipment. The single performance mesh
// still drives the pose. Followers are made visible only after a full preflight.
namespace Yard
{
    static bool FitModules(AActor* Owner, UPoseableMeshComponent* Driver, USkeletalMesh* Full)
    {
        TArray<USkeletalMesh*> Kit;
        int32 Triangles=0,Slots=0;
        const auto& Master=Full->GetRefSkeleton();
        for(const TCHAR* Piece : { TEXT("Helmet"), TEXT("Upper"), TEXT("Waist"),
            TEXT("Shoulder_L"), TEXT("Shoulder_R"), TEXT("Arm_L"), TEXT("Arm_R"),
            TEXT("Glove_L"), TEXT("Glove_R"), TEXT("Leg_L"), TEXT("Leg_R") })
        {
            const FString Key=FString(TEXT("SK_W06_"))+Piece;
            const FString Id=FString(TEXT("/Game/Bellkeeper/Modules/"))+Key+TEXT(".")+Key;
            auto* Mesh=LoadObject<USkeletalMesh>(nullptr,*Id);
            if(!Mesh || Mesh->GetSkeleton()!=Full->GetSkeleton() || Mesh->GetRefSkeleton().GetNum()!=Master.GetNum()) return false;
            const auto& Ref=Mesh->GetRefSkeleton();
            for(int32 I=0; I<Ref.GetNum(); ++I)
            {
                if(Ref.GetBoneName(I)!=Master.GetBoneName(I) || Ref.GetParentIndex(I)!=Master.GetParentIndex(I) ||
                   !Ref.GetRefBonePose()[I].Equals(Master.GetRefBonePose()[I], .0005))
                {
                    UE_LOG(LogTemp,Error,TEXT("BK06_MOUNT_REST %s %s"),*Key,*Ref.GetBoneName(I).ToString());
                    return false;
                }
            }
            for(const auto& Slot:Mesh->GetMaterials())
            {
                if(!Slot.MaterialInterface || !Full->GetMaterials().ContainsByPredicate(
                    [&Slot](const FSkeletalMaterial& Other){return Other.MaterialInterface==Slot.MaterialInterface;})) return false;
                Slots++;
            }
            auto* Render=Mesh->GetResourceForRendering();
            if(!Render || !Render->LODRenderData.Num()) return false;
            for(const auto& Sect:Render->LODRenderData[0].RenderSections) Triangles+=Sect.NumTriangles;
            Kit.Add(Mesh);
        }
        if(Kit.Num()!=11 || Triangles!=435326) return false;
        Driver->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        Driver->SetVisibility(false,false);
        Driver->SetCastShadow(false);
        for(auto* Mesh:Kit)
        {
            auto* Child=NewObject<USkeletalMeshComponent>(Owner,Mesh->GetFName());
            Owner->AddInstanceComponent(Child);
            Child->SetupAttachment(Driver);
            Child->SetRelativeTransform(FTransform::Identity);
            Child->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Child->SetGenerateOverlapEvents(false);
            Child->SetCanEverAffectNavigation(false);
            Child->SetSkinnedAssetAndUpdate(Mesh);
            Child->SetForcedLOD(1);
            Child->SetCastShadow(true);
            Child->bUseAttachParentBound=true;
            Child->SetLeaderPoseComponent(Driver,true,false);
            Child->RegisterComponent();
        }
        UE_LOG(LogTemp,Display,TEXT("BK06_MOUNTED %d groups / %d triangles / %d matched slots / %d shared joints"), Kit.Num(),Triangles,Slots,Master.GetNum());
        return true;
    }
}

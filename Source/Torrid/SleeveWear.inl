// Puts SK_CuffsArm on the player and drives it once a frame. Inside FViewer, or any struct that has the hands and the sleeve.
// -LegacySleeve keeps the sleeve that was there.
struct FSleeveWear
{
    FSleeveBones Bones;
    TWeakObjectPtr<UPoseableMeshComponent> Leader;
    TWeakObjectPtr<USkeletalMeshComponent> Worn;
    FTransform Before=FTransform::Identity;
    bool Fresh=true;

    // After the edition's own sleeve has been fitted. Leaves that sleeve alone when anything is missing.
    void Begin(AActor* Owner,UPoseableMeshComponent* Hands,USkeletalMeshComponent* Cuffs)
    {
        const TCHAR* Path=TEXT("/ThenarHands/Arm/SK_CuffsArm");
        if(!Owner||!Hands||!Cuffs||FParse::Param(FCommandLine::Get(),TEXT("LegacySleeve"))||!FPackageName::DoesPackageExist(Path))return;
        const auto* Now=Cuffs->GetSkeletalMeshAsset();
        const FString Skin=Hands->GetSkinnedAsset()?Hands->GetSkinnedAsset()->GetName():FString(),Was=Now?Now->GetName():FString();
        if(Skin!=TEXT("SK_Thenar")||Was!=TEXT("SK_CuffsBracer"))
        {
            UE_LOG(LogTemp,Display,TEXT("SLEEVE SK_CuffsArm goes with SK_Thenar and SK_CuffsBracer, not with %s and %s"),*Skin,*Was);
            return;
        }
        auto* Mesh=LoadObject<USkeletalMesh>(nullptr,TEXT("/ThenarHands/Arm/SK_CuffsArm.SK_CuffsArm"));
        if(!Mesh||!Bones.Bind(Hands->GetSkinnedAsset()->GetRefSkeleton(),Mesh->GetRefSkeleton()))
        {
            UE_LOG(LogTemp,Error,TEXT("SLEEVE SK_CuffsArm does not fit this build, keeping %s"),*Now->GetName());
            return;
        }
        // The guns' arms wear one too and have the same owner, so the name must not be taken.
        auto* Lead=NewObject<UPoseableMeshComponent>(Owner,MakeUniqueObjectName(Owner,UPoseableMeshComponent::StaticClass(),TEXT("SleeveLeader")));
        Lead->SetSkinnedAssetAndUpdate(Mesh);
        Lead->SetupAttachment(Hands);
        Lead->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Lead->SetGenerateOverlapEvents(false);Lead->SetCanEverAffectNavigation(false);
        Lead->SetCastShadow(false);Lead->SetVisibility(false);
        Lead->RegisterComponent();
        if(Lead->BoneSpaceTransforms.Num()!=Bones.Places.Num()){Lead->DestroyComponent();return;}
        Cuffs->SetLeaderPoseComponent(nullptr);
        Cuffs->EmptyOverrideMaterials();
        Cuffs->SetSkeletalMesh(Mesh);
        Cuffs->SetLeaderPoseComponent(Lead);
        Cuffs->PrestreamTextures(22.f,false);
        Leader=Lead;Worn=Cuffs;Fresh=true;
        UE_LOG(LogTemp,Display,TEXT("SLEEVE cloth on %d bones, %d places an arm"),Mesh->GetRefSkeleton().GetNum(),SleeveCloth::Num);
    }
    // After the hands' pose and place are final for the frame.
    void Tick(UPoseableMeshComponent* Hands,double Dt)
    {
        if(!Leader.IsValid()||!Worn.IsValid()||!Hands)return;
        const FTransform View=Hands->GetComponentTransform();
        // Nothing to see: hang it afresh next time.
        if(!Hands->IsVisible()){Fresh=true;return;}
        if(Fresh){Bones.Forget();Before=View;Fresh=false;}
        Bones.Follow(Hands->BoneSpaceTransforms,Leader->BoneSpaceTransforms,View,Before,Dt);
        Before=View;
        Leader->MarkRefreshTransformDirty();
        Leader->RefreshBoneTransforms();
        Worn->MarkRenderDynamicDataDirty();
    }
};

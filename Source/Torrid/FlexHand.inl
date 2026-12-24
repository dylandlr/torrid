// The first-person hands with joints that keep their shape. SK_ThenarFlex carries the hands' 51 bones and 28 more, one in each
// finger joint. Those are not on the hands' own skeleton, so the plain hand stays as the unseen leader: every pose, clip and
// prop works on it as before, and this mesh follows by bone name. Tools/hand_flex.py is the same rule in Python.
struct FFlexBones
{
    struct FPlace
    {
        int32 Lead=INDEX_NONE;         // the bone it copies, for a helper the joint it stands in
        bool Helper=false;
        FTransform Rest=FTransform::Identity,JointRest=FTransform::Identity;
        FVector Shift=FVector::ZeroVector,From=FVector::ZeroVector,Along=FVector::ZeroVector;
        double Push=0.;
    };
    TArray<FPlace> Places;             // every bone of the mesh, in its own order
    int32 Lead=0;
    bool Ready=false;

    // How far a helper moves out of a bend of 90 degrees, in cm: knuckle, middle joint, end joint. PUSH in hand_flex.py.
    static constexpr double Push[3]={.08,.30,.04};

    bool Bind(const FReferenceSkeleton& Hands,const FReferenceSkeleton& Flex)
    {
        Ready=false;Lead=Hands.GetNum();
        const int32 Count=Flex.GetNum();
        const auto& From=Hands.GetRefBonePose();
        const auto& Rest=Flex.GetRefBonePose();
        Places.SetNum(Count);
        for(int32 I=0;I<Count;++I)
        {
            Places[I]=FPlace();
            Places[I].Rest=Rest[I];
            const int32 Bone=Hands.FindBoneIndex(Flex.GetBoneName(I));
            if(Bone==INDEX_NONE)continue;
            // The knuckles sit a little further out than the plain hand's, everything else where it was.
            Places[I].Lead=Bone;
            Places[I].Shift=Rest[I].GetTranslation()-From[Bone].GetTranslation();
            if(!(Places[I].Shift.Size()<.6))return false;
        }
        int32 Shared=0,Helpers=0;
        for(const FPlace& P:Places)if(P.Lead!=INDEX_NONE)++Shared;
        if(Shared!=Lead)return false;
        const TCHAR* Digits[]={TEXT("thumb"),TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky")};
        for(int32 S=0;S<2;++S)for(int32 D=0;D<5;++D)for(int32 J=D?0:1;J<3;++J)
        {
            auto Named=[&](const TCHAR* Kind,int32 Joint){return FName(*FString::Printf(TEXT("%s%s_0%d_%s"),Kind,Digits[D],Joint+1,S?TEXT("R"):TEXT("L")));};
            const int32 Bone=Flex.FindBoneIndex(Named(TEXT("mid_"),J)),Joint=Flex.FindBoneIndex(Named(TEXT(""),J)),End=Flex.FindBoneIndex(Named(TEXT(""),J<2?J+1:J));
            if(Bone<0||Joint<0||End<0||Places[Bone].Lead!=INDEX_NONE||Flex.GetParentIndex(Bone)!=Flex.GetParentIndex(Joint))return false;
            FPlace& P=Places[Bone];
            P.Lead=Places[Joint].Lead;P.Helper=true;P.JointRest=Rest[Joint];P.From=From[P.Lead].GetTranslation();P.Push=D?Push[J]:0.;
            // The way the digit runs past the joint, in the frame above it. There is no bone at the finger's tip, so the end joint goes by the bone before it.
            P.Along=(J<2?Rest[Joint].GetRotation().RotateVector(Rest[End].GetTranslation()):Rest[Joint].GetTranslation()).GetSafeNormal();
            if(P.Along.IsNearlyZero()||!((Rest[Bone].GetTranslation()-Rest[Joint].GetTranslation()).Size()<.01))return false;
            ++Helpers;
        }
        return Ready=Shared+Helpers==Count;
    }
    // Led is the hands' finished local pose. Out becomes this mesh's, local too.
    void Follow(const TArray<FTransform>& Led,TArray<FTransform>& Out)const
    {
        if(!Ready||Led.Num()!=Lead||Out.Num()!=Places.Num())return;
        for(int32 I=0;I<Places.Num();++I)
        {
            const FPlace& P=Places[I];
            Out[I]=Led[P.Lead];
            if(!P.Helper){Out[I].AddToTranslation(P.Shift);continue;}
            // Half of the joint's turn, the short way round, and a step out of the bend's corner that grows with it.
            FQuat Turn=(Led[P.Lead].GetRotation()*P.JointRest.GetRotation().Inverse()).GetNormalized();
            if(Turn.W<0.)Turn=FQuat(-Turn.X,-Turn.Y,-Turn.Z,-Turn.W);
            const FQuat Half=FQuat(Turn.X,Turn.Y,Turn.Z,Turn.W+1.).GetNormalized();
            const FVector Corner=P.Along-Turn.RotateVector(P.Along);      // twice the sine of half the bend long, and square to its middle
            Out[I]=P.Rest;
            Out[I].SetRotation((Half*P.Rest.GetRotation()).GetNormalized());
            // A clip may move the joint itself. The helper goes along.
            Out[I].AddToTranslation(Led[P.Lead].GetTranslation()-P.From+Corner*(.5*P.Push*Corner.Size()));
        }
    }
};
// Puts SK_ThenarFlex on the player. The plain hands keep their pose, place and visibility, and are only no longer drawn.
// -PlainHands leaves them as they were.
struct FFlexWear
{
    FFlexBones Bones;
    TWeakObjectPtr<UPoseableMeshComponent> Worn;

    // After the hands are registered.
    void Begin(AActor* Owner,UPoseableMeshComponent* Hands)
    {
        const TCHAR* Path=TEXT("/ThenarHands/Flex/SK_ThenarFlex");
        if(!Owner||!Hands||FParse::Param(FCommandLine::Get(),TEXT("PlainHands"))||!FPackageName::DoesPackageExist(Path))return;
        if(!Hands->GetSkinnedAsset()||Hands->GetSkinnedAsset()->GetName()!=TEXT("SK_Thenar"))return;
        auto* Mesh=LoadObject<USkeletalMesh>(nullptr,TEXT("/ThenarHands/Flex/SK_ThenarFlex.SK_ThenarFlex"));
        if(!Mesh||!Bones.Bind(Hands->GetSkinnedAsset()->GetRefSkeleton(),Mesh->GetRefSkeleton()))
        {
            UE_LOG(LogTemp,Error,TEXT("FLEX SK_ThenarFlex does not fit this build, keeping the plain hands"));
            return;
        }
        auto* Skin=NewObject<UPoseableMeshComponent>(Owner,TEXT("FlexHands"));
        Skin->SetSkinnedAssetAndUpdate(Mesh);
        Skin->SetupAttachment(Hands);
        Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Skin->SetGenerateOverlapEvents(false);Skin->SetCanEverAffectNavigation(false);
        Skin->SetCastShadow(false);Skin->SetBoundsScale(3.f);
        Skin->RegisterComponent();
        if(Skin->BoneSpaceTransforms.Num()!=Bones.Places.Num()){Skin->DestroyComponent();return;}
        Skin->PrestreamTextures(30.f,false);
        // Not drawn, yet still visible to the code that asks: the sleeve and the props go by the plain hands.
        Hands->SetRenderInMainPass(false);Hands->SetRenderInDepthPass(false);Hands->SetVisibleInRayTracing(false);
        Worn=Skin;
        UE_LOG(LogTemp,Display,TEXT("FLEX hands on %d bones"),Mesh->GetRefSkeleton().GetNum());
    }
    // After the hands' pose and visibility are final for the frame.
    void Tick(UPoseableMeshComponent* Hands)
    {
        auto* Skin=Worn.Get();
        if(!Skin||!Hands)return;
        const bool Seen=Hands->IsVisible();
        if(Skin->GetVisibleFlag()!=Seen)Skin->SetVisibility(Seen);
        if(!Seen)return;
        if(Skin->FirstPersonPrimitiveType!=Hands->FirstPersonPrimitiveType)Skin->SetFirstPersonPrimitiveType(Hands->FirstPersonPrimitiveType);
        Bones.Follow(Hands->BoneSpaceTransforms,Skin->BoneSpaceTransforms);
        Skin->MarkRefreshTransformDirty();
        Skin->RefreshBoneTransforms();
    }
};

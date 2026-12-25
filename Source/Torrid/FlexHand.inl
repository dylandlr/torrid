// The first-person hands with joints that keep their shape. SK_ThenarFlex carries the hands' 51 bones, and may carry
// 28 more, one in each finger joint. It has a skeleton of its own, so the plain hand stays as the unseen leader: every pose, clip
// and prop works on it as before, and this mesh follows by bone name. Tools/hand_flex.py is the same rule in Python.
// Each hand also has 11 corrective shapes, fitted to photographs of real hands: ten joints and the closed fist.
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
    double FistFrom=0.;                // the mean bend of the knuckles where the fist's shape sets in, degrees
    bool Ready=false;

    // How far a helper moves out of a bend of 90 degrees, in cm: knuckle, middle joint, end joint. PUSHED in hand_flex.py.
    static constexpr double Push[5][3]={{0.,0.,-.001},{-.037,.241,.032},{.028,.251,.045},{-.037,.247,.041},{-.094,.280,.024}};
    // One joint whose bend drives a shape: its lead bone, its rest turn, the digit past it and the way out of the palm, in the frame above it.
    struct FBend{int32 Lead=INDEX_NONE;FQuat Rest=FQuat::Identity;FVector Along=FVector::ZeroVector,Palm=FVector::ZeroVector;};
    static constexpr int32 Joints=14,Shapes=11;      // a hand: thumb 2 and 3, then knuckle, middle and end joint of each finger
    FBend Bends[2][Joints];
    FVector Middle[2];                 // between the knuckles of each hand at rest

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
            if(!(Places[I].Shift.Size()<.8))return false;
        }
        int32 Shared=0,Helpers=0;
        for(const FPlace& P:Places)if(P.Lead!=INDEX_NONE)++Shared;
        if(Shared!=Lead)return false;
        const TCHAR* Digits[]={TEXT("thumb"),TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky")};
        for(int32 S=0;S<2;++S)for(int32 D=0;D<5;++D)for(int32 J=D?0:1;J<3;++J)
        {
            auto Named=[&](const TCHAR* Kind,int32 Joint){return FName(*FString::Printf(TEXT("%s%s_0%d_%s"),Kind,Digits[D],Joint+1,S?TEXT("R"):TEXT("L")));};
            const int32 Bone=Flex.FindBoneIndex(Named(TEXT("mid_"),J)),Joint=Flex.FindBoneIndex(Named(TEXT(""),J)),End=Flex.FindBoneIndex(Named(TEXT(""),J<2?J+1:J));
            if(Joint<0||End<0||Places[Joint].Lead==INDEX_NONE)return false;
            // The way the digit runs past the joint, in the frame above it. There is no bone at the finger's tip, so the end joint goes by the bone before it.
            const FVector Along=(J<2?Rest[Joint].GetRotation().RotateVector(Rest[End].GetTranslation()):Rest[Joint].GetTranslation()).GetSafeNormal();
            if(Along.IsNearlyZero())return false;
            FBend& B=Bends[S][D?D*3-1+J:J-1];
            B.Lead=Places[Joint].Lead;B.Rest=Rest[Joint].GetRotation();B.Along=Along;
            if(Bone<0)continue;
            if(Places[Bone].Lead!=INDEX_NONE||Flex.GetParentIndex(Bone)!=Flex.GetParentIndex(Joint)
                ||!((Rest[Bone].GetTranslation()-Rest[Joint].GetTranslation()).Size()<.01))return false;
            FPlace& P=Places[Bone];
            P.Lead=B.Lead;P.Helper=true;P.JointRest=Rest[Joint];P.From=From[P.Lead].GetTranslation();P.Push=Push[D][J];P.Along=Along;
            ++Helpers;
        }
        for(int32 S=0;S<2;++S)if(!FindPalm(Flex,S))return false;
        // All the helpers or none. Without them the hand is the plain one's shape, and only a hand that really closes needs the fist.
        if(Helpers!=0&&Helpers!=2*Joints)return false;
        FistFrom=Helpers?0.:45.;
        return Ready=Shared+Helpers==Count;
    }
    // The way out of the palm, from the joints alone: square to the knuckles and the fingers, on the side the thumb lies.
    bool FindPalm(const FReferenceSkeleton& Flex,int32 S)
    {
        const auto& Rest=Flex.GetRefBonePose();
        TArray<FTransform> World;World.SetNum(Flex.GetNum());
        for(int32 I=0;I<Flex.GetNum();++I){const int32 Up=Flex.GetParentIndex(I);World[I]=Up<0?Rest[I]:Rest[I]*World[Up];}
        const TCHAR* Digits[]={TEXT("thumb"),TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky")};
        auto Joint=[&](int32 D,int32 J){return Flex.FindBoneIndex(FName(*FString::Printf(TEXT("%s_0%d_%s"),Digits[D],J+1,S?TEXT("R"):TEXT("L"))));};
        FVector Knuckles=FVector::ZeroVector;
        for(int32 D=1;D<5;++D)Knuckles=Knuckles+World[Joint(D,0)].GetTranslation()*.25;
        Middle[S]=Knuckles;
        FVector Out=FVector::CrossProduct(World[Joint(1,0)].GetTranslation()-World[Joint(4,0)].GetTranslation(),
            World[Joint(2,1)].GetTranslation()-World[Joint(2,0)].GetTranslation()).GetSafeNormal();
        if(FVector::DotProduct(World[Joint(0,2)].GetTranslation()-Knuckles,Out)<0.)Out=Out*-1.;
        for(int32 D=0;D<5;++D)for(int32 J=D?0:1;J<3;++J)
        {
            FBend& B=Bends[S][D?D*3-1+J:J-1];
            const FVector Local=World[Flex.GetParentIndex(Joint(D,J))].GetRotation().Inverse().RotateVector(Out);
            B.Palm=(Local-B.Along*FVector::DotProduct(Local,B.Along)).GetSafeNormal();
            if(B.Palm.IsNearlyZero())return false;
        }
        return true;
    }
    // How much of each corrective shape the pose needs. The order of a hand's shapes: middle and end joint of index, middle, ring
    // and little finger, thumb 2 and 3, fist. A joint's shape is whole at 105 degrees, the fist's when the knuckles bend 90.
    // Without helpers the middle joints decide too: a hand that holds something bends the knuckles, but often leaves a finger straighter.
    void Share(const TArray<FTransform>& Led,int32 S,float* Out)const
    {
        double Deg[Joints];
        for(int32 K=0;K<Joints;++K)
        {
            const FBend& B=Bends[S][K];
            const FVector Now=(Led[B.Lead].GetRotation()*B.Rest.Inverse()).GetNormalized().RotateVector(B.Along);
            Deg[K]=FMath::Atan2(FVector::DotProduct(Now,B.Palm),FVector::DotProduct(Now,B.Along))*(180./UE_DOUBLE_PI);
        }
        for(int32 D=1;D<5;++D)for(int32 J=1;J<3;++J)Out[(D-1)*2+J-1]=float(FMath::Max(Deg[D*3-1+J],0.)/105.);
        for(int32 J=0;J<2;++J)Out[8+J]=float(FMath::Max(Deg[J],0.)/105.);
        double Fist=FMath::Clamp(((Deg[2]+Deg[5]+Deg[8]+Deg[11])/4.-FistFrom)/(90.-FistFrom),0.,1.15);
        if(FistFrom>0.)Fist*=FMath::Clamp((FMath::Min(FMath::Min(Deg[3],Deg[6]),FMath::Min(Deg[9],Deg[12]))-FistFrom)/(90.-FistFrom),0.,1.);
        Out[10]=float(Fist);
    }
    // The way from the left hand to the right one at rest. The skin's material tells the hands apart with it, so it needs no axis of the importer's.
    FVector Across()const{return (Middle[1]-Middle[0]).GetSafeNormal();}
    // How far the skin folds beside the hollow of a fist show: whole in the game's own fist, whose share is .86, faint in a blade's grip and none in a gun's.
    static float Folded(float Fist){return float(FMath::Clamp(Fist/.86,0.,1.));}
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
    TWeakObjectPtr<UMaterialInstanceDynamic> Creased;  // the skin, where it carries the folds of a fist
    int32 Slot[2][FFlexBones::Shapes];                // where each shape's weight lies in the component's list
    bool Shaped=false;
    float Fold[2]={0.f,0.f};                          // what the material was last told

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
        // The guns' pair of hands has the same owner, so the name must not be taken.
        auto* Skin=NewObject<UPoseableMeshComponent>(Owner,MakeUniqueObjectName(Owner,UPoseableMeshComponent::StaticClass(),TEXT("FlexHands")));
        Skin->SetSkinnedAssetAndUpdate(Mesh);
        Skin->SetupAttachment(Hands);
        Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Skin->SetGenerateOverlapEvents(false);Skin->SetCanEverAffectNavigation(false);
        Skin->SetCastShadow(false);Skin->SetBoundsScale(3.f);
        // Bones alone tilt the skin's normals up to 62 degrees wrong where a fist squeezes the web of the thumb, which draws a dark patch there.
        // Have them worked out again from the bent skin. r.SkinCache.RecomputeTangents is 2 by default: only for sections that ask.
        if(auto* Drawn=Mesh->GetResourceForRendering())for(auto& Lod:Drawn->LODRenderData)for(auto& Part:Lod.RenderSections)Part.bRecomputeTangent=true;
        Skin->RegisterComponent();
        if(Skin->BoneSpaceTransforms.Num()!=Bones.Places.Num()){Skin->DestroyComponent();return;}
        Skin->PrestreamTextures(30.f,false);
        // Not drawn, yet still visible to the code that asks: the sleeve and the props go by the plain hands.
        Hands->SetRenderInMainPass(false);Hands->SetRenderInDepthPass(false);Hands->SetVisibleInRayTracing(false);
        Worn=Skin;Shaped=Dress(Skin,Mesh);
        if(!Shaped)UE_LOG(LogTemp,Error,TEXT("FLEX the corrective shapes are missing: joints will look hollow"));
        const auto* Surface=Skin->GetMaterial(0);
        if(Surface&&Surface->GetName()==TEXT("M_ThenarFolds"))
        {
            Creased=Skin->CreateDynamicMaterialInstance(0);
            if(Creased.IsValid())
            {
                Creased->SetVectorParameterValue(TEXT("FoldAxis"),Bones.Across());
                // -SkinBlue=0.72 takes blue out of the skin, which looks purple where only the sky lights it. For comparing; without it nothing changes.
                float Blue=1.f;
                if(FParse::Value(FCommandLine::Get(),TEXT("SkinBlue="),Blue))Creased->SetVectorParameterValue(TEXT("SkinTint"),FLinearColor(1.f,1.f,FMath::Clamp(Blue,.4f,1.2f)));
            }
        }
        UE_LOG(LogTemp,Display,TEXT("FLEX hands on %d bones%s"),Mesh->GetRefSkeleton().GetNum(),Creased.IsValid()?TEXT(", with skin folds"):TEXT(""));
    }
    // A poseable mesh has no call for morph targets. It draws the two lists of its base class, so they are filled here.
    bool Dress(UPoseableMeshComponent* Skin,const USkeletalMesh* Mesh)
    {
        const TCHAR* Names[]={TEXT("roll_index_02"),TEXT("roll_index_03"),TEXT("roll_middle_02"),TEXT("roll_middle_03"),TEXT("roll_ring_02"),TEXT("roll_ring_03"),
            TEXT("roll_pinky_02"),TEXT("roll_pinky_03"),TEXT("roll_thumb_02"),TEXT("roll_thumb_03"),TEXT("fist")};
        const auto& All=Mesh->GetMorphTargets();
        Skin->MorphTargetWeights.SetNumZeroed(All.Num());Skin->ActiveMorphTargets.Reset();
        for(int32 S=0;S<2;++S)for(int32 K=0;K<FFlexBones::Shapes;++K)
        {
            // An importer may put the mesh's name in front.
            const FString End=FString(Names[K])+(S?TEXT("_R"):TEXT("_L"));
            Slot[S][K]=All.IndexOfByPredicate([&](const auto& M){return M&&M->GetName().EndsWith(End);});
            // The hand without helpers keeps the plain thumb. Its two thumb shapes move nothing, and the importer drops such shapes.
            if(Slot[S][K]==INDEX_NONE&&Bones.FistFrom>0.&&(K==8||K==9))continue;
            if(Slot[S][K]==INDEX_NONE){Skin->ActiveMorphTargets.Reset();return false;}
            Skin->ActiveMorphTargets.Add(All[Slot[S][K]],Slot[S][K]);
        }
        return true;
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
        if(Shaped)for(int32 S=0;S<2;++S)
        {
            float Share[FFlexBones::Shapes];Bones.Share(Hands->BoneSpaceTransforms,S,Share);
            for(int32 K=0;K<FFlexBones::Shapes;++K)if(Slot[S][K]!=INDEX_NONE)Skin->MorphTargetWeights[Slot[S][K]]=Share[K];
            const float Now=FFlexBones::Folded(Share[10]);
            if(Now==Fold[S]||!Creased.IsValid())continue;
            Fold[S]=Now;Creased->SetScalarParameterValue(S?TEXT("FoldRight"):TEXT("FoldLeft"),Now);
        }
        Skin->MarkRefreshTransformDirty();
        Skin->RefreshBoneTransforms();
    }
};

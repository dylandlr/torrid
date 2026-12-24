// The folding blade in the player's right hand. ViewHands.h says when the hand holds it and where the handle lies in the fist;
// this puts the model there and plays its opening. No model, no blade: the hand is then the plain fist it was.
// The model: X from the guard to the tip, Z to the blade's back, its origin on the guard's front face. Its import may have turned it.
struct FViewBlade
{
    static constexpr double Middle=-7.;     // cm along X from the origin to the middle of the grip
    static constexpr double Wait=.06;       // s after the hand takes it, still out of sight, until it opens
    TWeakObjectPtr<USkeletalMeshComponent> Part;
    TStrongObjectPtr<UAnimSequence> Opening;
    FTransform InHand;                      // the model in the space of hand_R
    bool Was=false;
    double Out=9.;
    static bool Load(const TCHAR* Name,FString& Path)
    {
        // Beside the hands it was fitted to, in their own plugin. The guns' folder is for a checkout that has its own Content.
        for(const TCHAR* Folder:{TEXT("/ThenarHands/Mended/"),TEXT("/Game/Workshop/Armoury/Mended/")})
        {
            Path=FString(Folder)+Name;
            if(FPackageName::DoesPackageExist(Path)){Path+=FString(TEXT("."))+Name;return true;}
        }
        return false;
    }
    // Facing turns the arms' mesh so that it points ahead of the eye.
    bool Begin(ATidePawn* P,USceneComponent* Arms,const FReferenceSkeleton& Ref,const FQuat& Facing)
    {
        FString Path;
        if(FParse::Param(FCommandLine::Get(),TEXT("NoBlade"))||!Load(TEXT("SK_Mended"),Path))return false;
        auto* Mesh=LoadObject<USkeletalMesh>(nullptr,*Path);
        if(Load(TEXT("A_Mended_Unfold"),Path))Opening.Reset(LoadObject<UAnimSequence>(nullptr,*Path));
        const int32 Hand=Ref.FindBoneIndex(TEXT("hand_R"));
        if(!Mesh||!Opening||Opening->GetSkeleton()!=Mesh->GetSkeleton()||Hand==INDEX_NONE)
        {
            UE_LOG(LogTemp,Error,TEXT("VIEW BLADE the model, its opening or the right hand is missing"));
            return false;
        }
        // The blade is far longer than the handle, so the box tells which way the tip points and whether the size is right.
        const FBox Box=Mesh->GetImportedBounds().GetBox();
        const bool Side=Box.GetSize().Y>Box.GetSize().X;
        const double High=Side?Box.Max.Y:Box.Max.X,Low=Side?Box.Min.Y:Box.Min.X;
        const FVector Tip=(Side?FVector::RightVector:FVector::ForwardVector)*(High>-Low?1.:-1.);
        const double Long=High-Low,Front=FMath::Max(High,-Low);
        if(Long<44.||Long>58.||Front<30.||Front>42.)
        {
            UE_LOG(LogTemp,Error,TEXT("VIEW BLADE box %s to %s: not the model this grip is fitted to"),*Box.Min.ToString(),*Box.Max.ToString());
            return false;
        }
        FTransform Bound=Ref.GetRefBonePose()[Hand];
        for(int32 I=Hand;(I=Ref.GetParentIndex(I))!=INDEX_NONE;)Bound=Bound*Ref.GetRefBonePose()[I];
        Bound=Bound*FTransform(Facing);
        const auto Vec=[](const double(&V)[3]){return FVector(V[0],V[1],V[2]);};
        const FQuat Lie=FRotationMatrix::MakeFromXZ(Vec(ViewHands::HiltAlong),Vec(ViewHands::HiltBack)).ToQuat()*FQuat::FindBetweenNormals(Tip,FVector::ForwardVector);
        InHand=FTransform(Lie,Bound.GetLocation()+Vec(ViewHands::HiltAt)-Vec(ViewHands::HiltAlong).GetSafeNormal()*Middle).GetRelativeTransform(Bound);
        auto* Made=NewObject<USkeletalMeshComponent>(P,TEXT("WorkshopBlade"));
        Made->SetupAttachment(Arms);
        Made->SetSkeletalMesh(Mesh);
        Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Made->SetGenerateOverlapEvents(false);
        Made->SetCanEverAffectNavigation(false);
        Made->SetCastShadow(false);
        Made->SetBoundsScale(3.f);
        Made->SetVisibility(false);
        Made->SetAnimationMode(EAnimationMode::AnimationSingleNode);
        Made->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        Made->RegisterComponent();
        Made->SetComponentTickEnabled(false); // posed in Tick, after the arm, so the two never part
        Made->PrestreamTextures(30.f,false);
        Made->SetAnimation(Opening.Get());
        Part=Made;
        ViewHands::Player().Armed=true;
        UE_LOG(LogTemp,Display,TEXT("VIEW BLADE %.1f cm, tip along %s, opens in %.2f s"),Long,*Tip.ToString(),Opening->GetPlayLength());
        return true;
    }
    void Hide(){if(auto* Made=Part.Get();Made&&Made->IsVisible())Made->SetVisibility(false);}
    // After the arms have their pose. Shown says that the first-person arms are drawn.
    void Tick(UPoseableMeshComponent* Arms,bool Shown,double Dt)
    {
        auto* Made=Part.Get();
        if(!Made||!Arms)return;
        const auto& View=ViewHands::Player();
        if(View.Blade!=Was){Was=View.Blade;Out=View.Swap<0.?9.:0.;} // taken out of sight it opens; there from the start, it is open
        else Out+=Dt;
        const bool On=Shown&&View.Blade;
        if(Made->IsVisible()!=On)Made->SetVisibility(On);
        if(!On)return;
        Made->SetRelativeTransform(InHand*Arms->GetBoneTransformByName(TEXT("hand_R"),EBoneSpaces::ComponentSpace));
        Made->SetPosition(float(FMath::Clamp(Out-Wait,0.,double(Opening->GetPlayLength()))),false);
        Made->TickAnimation(0.f,false);
        Made->RefreshBoneTransforms();
    }
};

// The blade in the player's right hand, always open. ViewHands.h says when the hand holds it and where the handle lies in the fist;
// this puts the model there, in the pose it was built in. No model, no blade: the hand is then the plain fist it was.
// The model: X from the guard to the tip, Z to the blade's back, its origin on the guard's front face. Its import may have turned it.
struct FViewBlade
{
    static constexpr double Middle=-7.;     // cm along X from the origin to the middle of the grip
    TWeakObjectPtr<USkeletalMeshComponent> Part;
    FTransform InHand;                      // the model in the space of hand_R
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
        const int32 Hand=Ref.FindBoneIndex(TEXT("hand_R"));
        if(!Mesh||Hand==INDEX_NONE)
        {
            UE_LOG(LogTemp,Error,TEXT("VIEW BLADE the model or the right hand is missing"));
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
        Made->RegisterComponent();
        Made->SetComponentTickEnabled(false); // nothing on it moves; Tick below carries it with the arm
        Made->PrestreamTextures(30.f,false);
        Part=Made;
        ViewHands::Player().Armed=true;
        UE_LOG(LogTemp,Display,TEXT("VIEW BLADE %.1f cm, tip along %s"),Long,*Tip.ToString());
        return true;
    }
    void Hide(){if(auto* Made=Part.Get();Made&&Made->IsVisible())Made->SetVisibility(false);}
    // After the arms have their pose. Shown says that the first-person arms are drawn.
    void Tick(UPoseableMeshComponent* Arms,bool Shown)
    {
        auto* Made=Part.Get();
        if(!Made||!Arms)return;
        const bool On=Shown&&ViewHands::Player().Blade;
        if(Made->IsVisible()!=On)Made->SetVisibility(On);
        if(On)Made->SetRelativeTransform(InHand*Arms->GetBoneTransformByName(TEXT("hand_R"),EBoneSpaces::ComponentSpace));
    }
};

// What Oakum wears on his head: the clockwork helmet with its brass mouthpiece (the default), or the Blacktide mask by itself
// with his face and hair showing. F4 changes it on foot; -Headgear=blacktide starts with the mask. Without the mask's files
// F4 does nothing. The choice is kept between games, except in test runs, which always start the same way.
#pragma once
struct FHeadgear
{
    enum ESet:int32{Helmet,Blacktide};
    // Where the mask sits, cm in the body's own space at rest. Its file has the head joint at the origin, but it was fitted
    // on a head standing 1 cm further back than the game's, so it goes 1 cm forward of the joint (he faces +Y).
    static FTransform Rest(){return FTransform(FVector(0,2,157));}
    TWeakObjectPtr<USkeletalMeshComponent> Mask;
    TStrongObjectPtr<UAnimSequence> Close,Open;
    FTransform ToHead=FTransform::Identity;
    int32 Bone=INDEX_NONE,Worn=Helmet;
    double Leaving=0.; // seconds until the opened mask comes off
    bool Kept=false;
    bool Has()const{return Mask.IsValid();}
    // Which of the body's outfits belongs to the set: 0 has the helmet's layer, 1 the bare head with its hair.
    int32 Fit()const{return Worn==Blacktide?1:0;}
    void Init(ATidePawn* P,UPoseableMeshComponent* Body)
    {
        USkeletalMesh* Mesh=nullptr;
        FString From;
        for(const TCHAR* Folder:{TEXT("/OakumClockHelmet/Blacktide/"),TEXT("/Game/Workshop/Escapement/")})
            if(!Mesh&&FPackageName::DoesPackageExist(FString(Folder)+TEXT("SK_Blacktide_Oakum")))
            {
                From=Folder;
                Mesh=LoadObject<USkeletalMesh>(nullptr,*(From+TEXT("SK_Blacktide_Oakum.SK_Blacktide_Oakum")));
            }
        const auto& Ref=Body->GetSkinnedAsset()->GetRefSkeleton();
        Bone=Ref.FindBoneIndex(TEXT("head"));
        FString Want;
        const bool Asked=FParse::Value(FCommandLine::Get(),TEXT("Headgear="),Want);
        if(!Mesh||Bone==INDEX_NONE)
        {
            if(Asked)UE_LOG(LogTemp,Error,TEXT("HEADGEAR %s asked for, but SK_Blacktide_Oakum is not here"),*Want);
            return;
        }
        FTransform Head=Ref.GetRefBonePose()[Bone];
        for(int32 I=Ref.GetParentIndex(Bone);I!=INDEX_NONE;I=Ref.GetParentIndex(I))Head=Head*Ref.GetRefBonePose()[I];
        ToHead=Rest().GetRelativeTransform(Head);
        auto Clip=[&](const TCHAR* Name)
        {
            const FString Path=From+Name;
            return FPackageName::DoesPackageExist(Path)?LoadObject<UAnimSequence>(nullptr,*(Path+TEXT(".")+Name)):nullptr;
        };
        Close.Reset(Clip(TEXT("A_Blacktide_Oakum_Deploy")));Open.Reset(Clip(TEXT("A_Blacktide_Oakum_Retract")));
        auto* Piece=NewObject<USkeletalMeshComponent>(P);
        Piece->SetupAttachment(Body);
        Piece->SetSkeletalMesh(Mesh);
        Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Piece->SetGenerateOverlapEvents(false);Piece->SetCanEverAffectNavigation(false);
        Piece->SetVisibility(false);Piece->SetCastShadow(false);
        // The plates move by morph targets out of the mesh's own bounds.
        Piece->SetBoundsScale(2.f);
        Piece->RegisterComponent();
        Mask=Piece;
        const bool Playing=FParse::Param(FCommandLine::Get(),TEXT("NoTestKeys"))&&!FParse::Param(FCommandLine::Get(),TEXT("ClockShots"));
        Kept=Playing&&!Asked;
        int32 Saved=Helmet;
        if(Kept)GConfig->GetInt(TEXT("Torrid.Player"),TEXT("Headgear"),Saved,GGameUserSettingsIni);
        Worn=(Asked?Want==TEXT("blacktide"):Saved==Blacktide)?Blacktide:Helmet;
        const FVector H=Head.GetLocation();
        UE_LOG(LogTemp,Display,TEXT("HEADGEAR mask from %s, head joint at rest %.2f %.2f %.2f, clips %d %d, morphs %d, wearing %d"),
            *From,H.X,H.Y,H.Z,int(Close.IsValid()),int(Open.IsValid()),Mesh->GetMorphTargets().Num(),Worn);
    }
    // The next set. The mask closes over his face when it goes on, and opens before it comes off.
    bool Switch()
    {
        if(!Has())return false;
        const bool On=Worn!=Blacktide||Leaving>0.;
        if(On)
        {
            Worn=Blacktide;Leaving=0.;
            if(Close.IsValid())Mask->PlayAnimation(Close.Get(),false);
        }
        else if(Open.IsValid()){Mask->PlayAnimation(Open.Get(),false);Leaving=Open->GetPlayLength();}
        else Worn=Helmet;
        if(Kept)
        {
            GConfig->SetInt(TEXT("Torrid.Player"),TEXT("Headgear"),On?Blacktide:Helmet,GGameUserSettingsIni);
            GConfig->Flush(false,GGameUserSettingsIni);
        }
        UE_LOG(LogTemp,Display,TEXT("HEADGEAR %s"),On?TEXT("blacktide"):TEXT("helmet"));
        return true;
    }
    void Update(double Dt)
    {
        if(Leaving>0.&&(Leaving-=Dt)<=0.){Leaving=0.;Worn=Helmet;}
    }
    void Show(bool Outside,int32 Dress)
    {
        if(!Has())return;
        const bool On=Outside&&Worn==Blacktide&&Dress==1;
        Mask->SetVisibility(On);Mask->SetCastShadow(On);
    }
    // After the body's pose is final: the mask goes where his head went.
    void Follow(UPoseableMeshComponent* Body)
    {
        if(Has()&&Mask->IsVisible())
            Mask->SetRelativeTransform(ToHead*Body->GetBoneTransformByName(TEXT("head"),EBoneSpaces::ComponentSpace));
    }
};

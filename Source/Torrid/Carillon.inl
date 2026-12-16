// A pressure-call hoopoe and the cast chime share a local, level bench.
// Distances in centimetres. The ground can slope beneath the lamp standard.
struct FCarillon
{
    FTransform Pivot;
    int Head=0;
    USkeletalMeshComponent* Bird=nullptr;
    UStaticMeshComponent* Bell=nullptr;
    UPointLightComponent* Sky=nullptr;
    double Age=3.;
    bool Arrived=false;
    double Prefetch=0.;
    void Preview()
    {
        // The shared materials include the cast surface and rolled alloy.
        // Renew the request only while there is a viewer near the perch.
        const double Now=FPlatformTime::Seconds();
        if(Now<Prefetch)return;
        Prefetch=Now+3.;
        TArray<UTexture*> Used;
        Bell->GetMaterial(0)->GetUsedTextures(Used);
        for(auto* Tex:Used)if(auto* Map=Cast<UTexture2D>(Tex))
        {
            Map->SetForceMipLevelsToBeResident(10.f);
            if(Map->IsStreamable() && !Map->HasPendingInitOrStreaming() && !Map->IsFullyStreamedIn())
                Map->StreamIn(Map->GetNumMips(),true);
        }
    }
    static constexpr double Scale=1.35;
    static constexpr double StrikeTime=1.5;
    void Clear()
    {
        if(Bird)Bird->DestroyComponent();
        if(Bell)Bell->DestroyComponent();
        if(Sky)Sky->DestroyComponent();
        Bird=nullptr;Bell=nullptr;Sky=nullptr;
        Age=3.;Arrived=false;Prefetch=0.;
    }
    void Fit(ATidePawn* Pawn,UProceduralMeshComponent* Parent)
    {
        if(Bird)return;
        auto* Casting=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Workshop/Exhibits/SM_Vey_S07.SM_Vey_S07"));
        auto* Model=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Carillon/SK_Carillon.SK_Carillon"));
        auto* Cycle=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Workshop/Carillon/A_Carillon.A_Carillon"));
        if(!Model || !Cycle || !Casting || Model->GetSkeleton()!=Cycle->GetSkeleton() ||
           !FMath::IsNearlyEqual(Cycle->GetPlayLength(),3.f,.001f))
        {
            UE_LOG(LogTemp,Error,TEXT("CARILLON missing mechanism"));return;
        }
        const auto& Ref=Model->GetRefSkeleton();
        FTransform Hammer=FTransform::Identity;
        for(int32 I=Ref.FindBoneIndex(TEXT("Hammer"));I!=INDEX_NONE;I=Ref.GetParentIndex(I))
            Hammer=Hammer*Ref.GetRefBonePose()[I];
        const Z Tip=Hammer.GetLocation();
        if(Ref.GetNum()!=17 || FMath::Abs(Tip.Size2D()-27.)>.01 || FMath::Abs(Tip.Z-21.)>.01)
        {
            UE_LOG(LogTemp,Error,TEXT("CARILLON unexpected bind %s"),*Tip.ToString());return;
        }
        auto Place=[&](UMeshComponent* Part,FTransform T)
        {
            Part->SetupAttachment(Parent);
            Part->SetRelativeTransform(T*Pivot);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            Part->SetCastShadow(true);
            Part->RegisterComponent();
            Part->PrestreamTextures(12.f,false);
        };
        Bell=NewObject<UStaticMeshComponent>(Pawn);
        Bell->SetStaticMesh(Casting);
        auto* Patina=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Workshop/Carillon/M_CrossingBell.M_CrossingBell"));
        if(Patina)Bell->SetMaterial(0,Patina);
        Place(Bell,FTransform(FRotator(0,90,0),Z(27.391,-1.22,-23.06)*Scale,Z(Scale)));
        Bird=NewObject<USkeletalMeshComponent>(Pawn);
        Bird->SetSkeletalMesh(Model);
        Place(Bird,FTransform(FRotator(0,-Tip.Rotation().Yaw,0),Z::ZeroVector,Z(Scale)));
        Bird->PlayAnimation(Cycle,false);
        Bird->SetPlayRate(0.f);
        Bird->SetPosition(0.f,false);
        Sky=NewObject<UPointLightComponent>(Pawn);
        Sky->SetupAttachment(Parent);
        Sky->SetRelativeLocation(Pivot.TransformPosition(Z(9,-39,63)));
        Sky->SetCastShadows(false);
        Sky->SetIntensityUnits(ELightUnits::Candelas);
        Sky->SetLightColor(FLinearColor(.84,.94,1.));
        Sky->SetSourceRadius(20.f);
        Sky->SetIntensity(2.5f);
        Sky->SetAttenuationRadius(126.f);
        Sky->RegisterComponent();
    }
    bool Wind()
    {
        if(!Bird || Age<3.)return false;
        Age=0.;
        Bird->SetPosition(0.f,false);
        return true;
    }
    bool Advance(double Dt)
    {
        if(!Bird || Age>=3.)return false;
        const double Prev=Age;
        Age=FMath::Min(3.,Age+Dt);
        if(3.-Age<1.e-6)Age=3.;
        Bird->SetPosition(float(Age),false);
        if(Prev<StrikeTime && Age>=StrikeTime)
        {
            // Resolve the striker this tick even if the skeletal component
            // already ran before the pawn received input.
            Bird->TickAnimation(0.f,false);
            Bird->RefreshBoneTransforms();
        }
        const double Elapsed=Age-StrikeTime;
        Sky->SetIntensity(2.5f+(Elapsed<0.?0.f:1.75f*FMath::Max(0.,1.-Elapsed/.42)));
        return Prev<StrikeTime && Age>=StrikeTime;
    }
};

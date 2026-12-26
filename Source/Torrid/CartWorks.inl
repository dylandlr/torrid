    // The ice porter's thaw cart (ThawCart.h): the rigged model hangs on the plain cart of Porter.inl and is posed by the physics.
    // Porter.inl still decides where the cart is and when; this reads how it moved and never moves it. Without the
    // imported model, or with -PlainCart, the cart DrawCart draws stays as it is.
    const bool WantsThaw=!FParse::Param(FCommandLine::Get(),TEXT("PlainCart"));
    TStrongObjectPtr<USkeletalMesh> ThawMesh;
    TWeakObjectPtr<USkeletalMeshComponent> ThawRig;
    TWeakObjectPtr<UThawCartAnim> ThawAnim;
    FThawCart Thaw;
    bool ThawFailed=false;
    double ThawAt=0.;
    V ThawWas=V::ZeroVector;
    bool HangThaw()
    {
        if(!ThawMesh.IsValid())
        {
            if(!FPackageName::DoesPackageExist(TEXT("/StoryMotion/ThawCart/SK_ThawCart")))
            {
                UE_LOG(LogTemp,Warning,TEXT("CART the thaw cart is not in this checkout: the plain cart stays (Tools/ImportThawCart.ps1)"));
                return false;
            }
            ThawMesh.Reset(LoadObject<USkeletalMesh>(nullptr,TEXT("/StoryMotion/ThawCart/SK_ThawCart.SK_ThawCart")));
        }
        auto* Rig=ThawMesh.IsValid()?NewObject<USkeletalMeshComponent>(Pawn):nullptr;
        if(!Rig)
        {
            UE_LOG(LogTemp,Error,TEXT("CART the thaw cart cannot be loaded: the plain cart stays"));
            return false;
        }
        Rig->SetupAttachment(Cart);
        Rig->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Rig->SetCanEverAffectNavigation(false);
        Rig->SetSkeletalMesh(ThawMesh.Get());
        Rig->SetCastShadow(true);
        Rig->SetCullDistance(4200.f);
        Rig->RegisterComponent();
        Rig->SetAnimInstanceClass(UThawCartAnim::StaticClass());
        ThawAnim=Cast<UThawCartAnim>(Rig->GetAnimInstance());
        if(!ThawAnim.IsValid() || !ThawAnim->Bind(ThawMesh.Get()))
        {
            UE_LOG(LogTemp,Error,TEXT("CART the thaw cart's joints are not where the code expects them: the plain cart stays"));
            Rig->DestroyComponent();
            return false;
        }
        Rig->SetRelativeRotation(FRotator(0.,ThawAnim->Yaw(),0.));    // the bar where DrawCart has it
        ThawRig=Rig;
        Thaw=FThawCart();
        ThawWas=CartAt;ThawAt=StoryNow();
        Cart->ClearAllMeshSections();
        UE_LOG(LogTemp,Display,TEXT("CART thaw cart hung"));
        return true;
    }
    // After TendPorter, which may have moved, hidden, replaced or taken away the cart this frame.
    void TendCart()
    {
        if(ThawRig.IsValid() && (!Cart || ThawRig->GetAttachParent()!=Cart))ThawRig->DestroyComponent();
        if(!Cart || !WantsThaw || ThawFailed)return;
        if((!ThawRig.IsValid() || ThawRig->IsBeingDestroyed()) && !HangThaw()){ThawFailed=true;return;}
        const double Now=StoryNow(),Dt=Now-ThawAt;
        ThawRig->SetVisibility(CartShown);
        if(Dt<=0.)return;
        // How far it went along itself, towards the bar. A jump is a new place, not a movement.
        const V Went=CartAt-ThawWas;
        const double Go=Went.Size()>.5?0.:-Dot(Went,V(0.,1.).GetRotated(CartYaw))/Dt;
        ThawAt=Now;ThawWas=CartAt;
        // She has lifted her block out once she lets go of the bar; until then it is the one the hidden ice stands for.
        const bool Held=PorterStage==0 || (GMarketPhase==MarketMorning && !PorterGone && PorterStage<0);
        Thaw.Ice[3].Here=Held;
        if(!CartShown)return;
        Thaw.Tick(Dt,Go,!Held);
        ThawAnim->Show(Thaw);
        ThawRig->SetMorphTarget(TEXT("run_a"),float(Thaw.RunA()));
        ThawRig->SetMorphTarget(TEXT("run_b"),float(Thaw.RunB()));
    }

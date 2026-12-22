static UStaticMesh* FoundryPart(const TCHAR* Name)
{
    const FString Path=FString::Printf(TEXT("/Game/WardenFoundry/SM_%s.SM_%s"),Name,Name);
    return LoadObject<UStaticMesh>(nullptr,*Path);
}

void ABellPilot::InitFoundry()
{
    auto Part=[this](const TCHAR* Label,const TCHAR* Asset)
    {
        auto* Piece=NewObject<UStaticMeshComponent>(this,FName(Label));
        Piece->SetupAttachment(GetCapsuleComponent());
        Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        if(Asset)Piece->SetStaticMesh(FoundryPart(Asset));
        Piece->RegisterComponent();
        return Piece;
    };
    PilotSeat=Part(TEXT("Pilot on carriage"),TEXT("OccupiedSeat"));
    Viewport=Part(TEXT("Fixed visor relay"),TEXT("Eyepiece"));
    // Fit to the collar in the bind pose, then let the chest carry both mounting shoes.
    auto CollarFit=[this](float Height)
    {
        Viewport->SetRelativeLocationAndRotation(FVector(28,0,Height),FRotator(0,-90,0));
        return Viewport->GetComponentTransform().GetRelativeTransform(Rig->GetSocketTransform(TEXT("spine_02")));
    };
    const FTransform Stowed=CollarFit(77.f);
    const FTransform Raised=CollarFit(97.4f);
    OpticStowed=Stowed.GetLocation();
    OpticRaised=Raised.GetLocation();
    Viewport->AttachToComponent(Rig,FAttachmentTransformRules::KeepWorldTransform,TEXT("spine_02"));
    Viewport->SetRelativeTransform(Stowed);
    Watch=Part(TEXT("Night watch hood"),TEXT("WatchHelm"));
    Tool=Part(TEXT("Guild tool carrier"),nullptr);
    Watch->SetVisibility(false);
    Viewport->SetVisibility(false);
    for(const TCHAR* Name:{TEXT("DockFork"),TEXT("BoreAuger"),TEXT("RescueProjector")})
        Fittings.Add(FoundryPart(Name));
    GasPos.SetNumZeroed(Steam.Num());GasVelocity.SetNumZeroed(Steam.Num());
    GasAge.Init(2.f,Steam.Num());GasLife.Init(1.f,Steam.Num());
}

void ABellPilot::CycleTool()
{
    ToolNumber=(ToolNumber+1)%(Fittings.Num()+1);
    Tool->SetStaticMesh(ToolNumber?Fittings[ToolNumber-1].Get():nullptr);
}
void ABellPilot::CycleHelmet()
{
    if(!Watch->GetStaticMesh())return;
    bWatch=!bWatch;
    Watch->SetVisibility(bWatch);
    if(bWatch)Rig->HideBoneByName(TEXT("head"),PBO_None);
    else Rig->UnHideBoneByName(TEXT("head"));
}

void ABellPilot::UpdateFoundry(float Dt)
{
    // The enclosed carriage is pressure-driven. Integrate spring, damper and travel stops
    // at short steps even when the viewport momentarily stalls.
    const float Target=bSentry?1.f:0.f;
    const int Steps=FMath::Max(1,FMath::CeilToInt(FMath::Min(Dt,.25f)*120));
    const float Step=FMath::Min(Dt,.25f)/Steps;
    for(int I=0;I<Steps;I++)
    {
        Feed=FMath::Clamp(Feed+Step*(.33f*(1-Feed)-.075f*FMath::Abs(PistonSpeed)),.18f,1.f);
        PistonSpeed+=Step*((Target-Carriage)*(46.f+Feed*35.f)-15.f*PistonSpeed);
        Carriage=FMath::Clamp(Carriage+Step*PistonSpeed,0.f,1.f);
        if((Carriage==0 && PistonSpeed<0)||(Carriage==1 && PistonSpeed>0))PistonSpeed=0;
    }
    PilotSeat->SetRelativeLocation(FVector(-3,0,26-10.5f*Carriage));
    const float RelayTravel=Yard::Smooth(FMath::GetMappedRangeValueClamped(FVector2D(.13f,.83f),FVector2D(0,1),Carriage));
    Viewport->SetRelativeLocation(FMath::Lerp(OpticStowed,OpticRaised,RelayTravel));
    Viewport->SetVisibility(RelayTravel>.015f);
    Watch->SetRelativeLocationAndRotation(FVector(1,0,75-10.5f*Carriage),FRotator(0,-90,0));
    if(ToolNumber)
    {
        Tool->SetWorldLocationAndRotation(Rig->GetSocketLocation(TEXT("hand_r")),
            GetActorRotation()+FRotator(0,-90,0));
    }
    const float Travel=Chassis==1?.82f:Chassis==2?1.18f:1.f;
    GetCharacterMovement()->MaxWalkSpeed=(bSprinting?305.f:134.f)*Travel*FMath::Lerp(1.f,.67f,Carriage);
}

float ABellPilot::TakeDamage(float Amount,const FDamageEvent& Event,AController* From,AActor* Causer)
{
    if(Event.IsOfType(FPointDamageEvent::ClassID))
    {
        const FName Bone=static_cast<const FPointDamageEvent&>(Event).HitInfo.BoneName;
        if(Bone==TEXT("head"))Amount*=FMath::Lerp(1.f,.35f,Carriage);
    }
    const float Accepted=Super::TakeDamage(Amount,Event,From,Causer);
    Integrity=FMath::Clamp(Integrity-Accepted,0.f,100.f);
    return Accepted;
}

void ABellPilot::Gas(float Dt)
{
    if(Steam.IsEmpty())return;
    const float Step=FMath::Min(.1f,Dt);
    GasTime+=Step*(bPurging?32.f:8.f+FMath::Abs(PistonSpeed)*9.f);
    while(GasTime>=1.f)
    {
        GasTime-=1;
        const int I=GasCounter++%Steam.Num();
        const bool Plant=GasCounter%3==0;
        const float Side=GasCounter%2?1.f:-1.f;
        const float Jitter=FMath::Sin(GasCounter*2.39f);
        GasPos[I]=Plant?Yard::Sockets[(GasCounter/3)%3]+FVector(3,0,96):
            Rig->GetSocketLocation(Side>0?TEXT("exhaust_r"):TEXT("exhaust_l"));
        GasVelocity[I]=Plant?FVector(4,4*Jitter,37):GetActorRotation().RotateVector(
            FVector(bPurging?-86.f:-32.f,Side*(16+5*Jitter),19.f));
        GasAge[I]=0;GasLife[I]=(Plant?1.65f:1.20f)+.15f*Jitter;
    }
    for(int I=0;I<Steam.Num();I++)
    {
        GasAge[I]+=Step;
        const float T=GasAge[I]/GasLife[I];
        Steam[I]->SetVisibility(T<1);
        if(T>=1)continue;
        const FVector Wind(10,6*FMath::Sin(I*1.53+GasAge[I]*3),0);
        GasVelocity[I]+=((Wind-GasVelocity[I])*.8f+FVector(0,0,60.f*(1-T)))*Step;
        GasPos[I]+=GasVelocity[I]*Step;
        auto Face=FRotationMatrix::MakeFromZ((Eye->GetComponentLocation()-GasPos[I]).GetSafeNormal()).ToQuat();
        Steam[I]->SetWorldLocationAndRotation(GasPos[I],Face*FQuat(FVector::UpVector,I*1.75f+T*.42f));
        const float Width=.09f+.65f*T;
        Steam[I]->SetWorldScale3D(FVector(Width,Width,1));
        Wisps[I]->SetScalarParameterValue(TEXT("Density"),.69f*Yard::Smooth(T*8)*(1-Yard::Smooth(T)));
    }
}

void ABellPilot::ReviewFoundry()
{
    Boom->TargetArmLength=453;Boom->TargetOffset=FVector(0,0,4);
    Boom->SetWorldRotation(FRotator(-3,157,0));
    if(Frame==22)SaveFrame(TEXT("Field"));
    if(Frame==25)bSentry=true;
    if(Frame==73)
    {
        FPointDamageEvent Hit;Hit.HitInfo.BoneName=TEXT("head");
        const float Cost=TakeDamage(10,Hit,Controller,this);
        if(Carriage<.99f || FMath::Abs(Cost-3.5f)>.08f || !Viewport->IsVisible())++Wrong;
        UE_LOG(LogTemp,Display,TEXT("WARDEN_SENTRY stroke=%.4f headDamage=%.3f pilotZ=%.2f opticZ=%.2f"),
            Carriage,Cost,PilotSeat->GetRelativeLocation().Z,GetActorTransform().InverseTransformPosition(Viewport->GetComponentLocation()).Z);
        SaveFrame(TEXT("Sentry"));
    }
    if(Frame==78){CycleTool();CycleHelmet();}
    if(Frame==95)SaveFrame(TEXT("Dock"));
    if(Frame==100){CycleTool();bSentry=false;}
    if(Frame==135)SaveFrame(TEXT("Bore"));
    if(Frame==139)CycleTool();
    if(Frame==145)SaveFrame(TEXT("Rescue"));
    if(Frame==150)
    {
        InspectState();
        const bool Assets=PilotSeat->GetStaticMesh() && Viewport->GetStaticMesh() && bWatch &&
            Fittings.Num()==3 && Fittings[0] && Fittings[1] && Fittings[2];
        const bool Pass=bLoaded && Wrong==0 && Assets && Carriage<.01f && GasCounter>30 && RamOff<1.f;
        UE_LOG(LogTemp,Display,TEXT("WARDEN_FOUNDRY %s gas=%d stroke=%.5f ram=%.4f captures=%d"),
            Pass?TEXT("PASS"):TEXT("FAIL"),GasCounter,Carriage,RamOff,Recording);
        FPlatformMisc::RequestExit(false);
    }
}

void ABellPilot::InspectState()
{
    int Good=0, Maps=0, Linked=0;
    TArray<const FMaterialRenderProxy*> Proxies;
    for(auto* M:Rig->GetMaterials())
    {
        if(!M|| !M->GetPathName().StartsWith(TEXT("/Game/WardenFoundry/M_")))continue;
        TArray<UTexture*> Used;
        M->GetUsedTextures(Used);
        for(auto* T:Used)
        {
            auto* I=Cast<UTexture2D>(T);
            if(!I)continue;
            ++Maps;
            const bool Hero=FParse::Param(FCommandLine::Get(),TEXT("HeroShell"));
            const int Width=Hero || I->GetName().Contains(TEXT("Livery"))?4096:2048;
            bool Loaded=I->GetSizeX()==Width && I->GetSizeY()==Width && I->GetNumResidentMips()==I->GetNumMips() && I->GetNumMips()==(Width==4096?13:12);
            Good+=Loaded;
            if (Validations==0 || Loaded==false || Frame>0)
                UE_LOG(LogTemp,Display,TEXT("BK06_SURFACE %s %s %dx%d %d/%d sRGB=%d format=%d"),*M->GetName(),*I->GetName(),
                    I->GetSizeX(),I->GetSizeY(),I->GetNumResidentMips(),I->GetNumMips(),int(I->SRGB),int(I->GetPixelFormat()));
        }
        Proxies.Add(M->GetRenderProxy());
    }
    const int SuitCount=Proxies.Num();
    TArray<UStaticMesh*> Equipment={Watch->GetStaticMesh(),PilotSeat->GetStaticMesh(),Viewport->GetStaticMesh()};
    for(const auto& Fitting:Fittings) Equipment.Add(Fitting.Get());
    bool EquipmentValid=Equipment.Num()==6;
    int HoodMaps=0;
    for(auto* Fixture:Equipment)
    {
        if(!Fixture || Fixture->GetStaticMaterials().IsEmpty()){EquipmentValid=false;continue;}
        for(const auto& Slot:Fixture->GetStaticMaterials())
        {
            auto* Material=Slot.MaterialInterface.Get();
            if(!Material || !Material->GetPathName().StartsWith(TEXT("/Game/WardenFoundry/M_")))
            {
                if(Validations==0)UE_LOG(LogTemp,Error,TEXT("WARDEN_SLOT %s has an unassigned foundry surface"),*Fixture->GetName());
                EquipmentValid=false;
                continue;
            }
            Proxies.AddUnique(Material->GetRenderProxy());
            if(Fixture!=Watch->GetStaticMesh())continue;
            TArray<UTexture*> Used;
            Material->GetUsedTextures(Used);
            for(auto* Texture:Used)
            {
                if(auto* Image=Cast<UTexture2D>(Texture))
                {
                    Image->SetForceMipLevelsToBeResident(60.f);
                    if(Image->GetSizeX()==4096 && Image->GetSizeY()==4096 &&
                        Image->GetNumMips()==13 && Image->GetNumResidentMips()==13)++HoodMaps;
                }
            }
        }
    }
    if(!bCompare)
    {
        for(const TCHAR* Mat:{TEXT("M_Dock"),TEXT("M_Metal"),TEXT("M_Amber"),TEXT("M_CopperSky"),TEXT("M_SignalsBoard"),TEXT("M_Signal"),TEXT("M_Vapour")})
        {
            auto* M=Yard::Asset<UMaterialInterface>(Mat);
            if(M)Proxies.Add(M->GetRenderProxy());
        }
    }
    auto Level=GetWorld()->GetFeatureLevel();
    ENQUEUE_RENDER_COMMAND(CheckRenderStateBK06)([Level,&Linked,Proxies](FRHICommandListImmediate& Cmd)
    {
        for (const FMaterialRenderProxy* P : Proxies)
        {
            if(!P) continue;
            const FMaterialRenderProxy* Fallback=nullptr;
            const FMaterial& Live=P->GetMaterialWithFallback(Level,Fallback);
            if(&Live==P->GetMaterialNoFallback(Level) && (!Fallback || Fallback==P)) ++Linked;
        }
    });
    FlushRenderingCommands();
    ++Validations;
    const int Expected=FParse::Param(FCommandLine::Get(),TEXT("HeroShell"))?2:3;
    bLoaded=Maps==Expected && Good==Expected && SuitCount==1 && Linked==Proxies.Num() && EquipmentValid && HoodMaps==2;
    if(Validations==1 || bLoaded || Validations%25==0)
        UE_LOG(LogTemp,Display,TEXT("WARDEN_EQUIPMENT meshes=%d slots=%d watch4K=%d/2"),Equipment.Num(),int(EquipmentValid),HoodMaps);
    auto* SK=Cast<USkeletalMesh>(Rig->GetSkinnedAsset());
    int Tris=0;
    if(SK && SK->GetResourceForRendering() && SK->GetResourceForRendering()->LODRenderData.Num())
        for(const auto& Section: SK->GetResourceForRendering()->LODRenderData[0].RenderSections)Tris+=Section.NumTriangles;
    if(Validations==1 || bLoaded || Validations%25==0)
        UE_LOG(LogTemp,Display,TEXT("BK06_MATERIALS %d/%d resident, %d/%d original shaders, %d triangles, frame %d at %s"),
            Good,Maps,Linked,Proxies.Num(),Tris,Frame,*GetActorLocation().ToString());
}
void ABellPilot::SetShot(float Dt)
{
    if(bCompare)
    {
        int I=FMath::Clamp((Frame-1)/28,0,8);
        auto Shoot=[&](float Yaw,float Tilt,FVector Target,float Span,float Dist)
        {
            Boom->TargetOffset=FVector(-Target.Y,-Target.X,Target.Z-116.9);
            Boom->SetWorldRotation(FRotator(-Tilt,180.f-Yaw,0.f));
            Boom->TargetArmLength=Dist;
            Eye->SetFieldOfView(2*FMath::RadiansToDegrees(FMath::Atan((Span*16.f/9)/(2*Dist))));
        };
        switch(I)
        {
        case 0: Shoot(0,0,{0,0,114},242,9000);break;
        case 1: Shoot(180,0,{0,0,114},242,9000);break;
        case 2: Shoot(16,7,{1,-19,198},71,206);break;
        case 3: Shoot(-65,-2,{-29,-8,83},70,5500);break;
        case 4: Shoot(42,2,{0,-3,111},280,587);break;
        case 5: Shoot(82,0,{33,-23,88},132,5500);break;
        case 6: Shoot(21,2,{0,-3,111},280,587);break;
        case 8: Shoot(54,3,{32,-40,174},108,286);break;
        case 7: Shoot(-141,-9,{0,0,118},282,520);break;
        }
    }
    else if (bRoll)
    {
        if (Shot==TEXT("Route"))return;
        using Yard::Smooth;
        auto Aim=[&](float Yaw, float Elev,float Arm,float Bias,float Field=56.f)
        {
            Boom->TargetOffset=FVector(0,0,Bias);
            Boom->SetWorldRotation(FRotator(Elev,Yaw,0));
            Boom->TargetArmLength=Arm;Boom->TargetOffset.Z=Bias;Eye->SetFieldOfView(Field);
        };
        const float Run=FMath::Clamp((Frame-16)/79.f,0.f,1.f);
        bReviewHUD=false;
        if(Frame==96 || Frame==161 || (bPurging && ActivePads!=1 && Purge<.04f) || (ActivePads==1 && PadFrame==0) ||
           (ActivePads==2 && PadFrame==0) || (ActivePads==3 && Frame==Floor))Cut();
        if(Frame<96)
            Aim(152+40*Smooth(Run),-5.f+9*Run,192+333*Smooth(Run),78-76*Smooth(Run),45+9*Run);
        else if(Frame<161)Aim(123+17*(Frame-96)/65.f,3,509,0);
        else if(ActivePads==0 && !bPurging)Aim(86-54*Smooth((Frame-161)/57.f),-.5f,517,-4);
        else if(ActivePads==0)Aim(23+31*Purge,-4.1f,311,44);
        else if(ActivePads==1)
        {
            bReviewHUD=true;
        }
        else if(ActivePads==2)
        {
            if(bPurging) Aim(192+GetActorRotation().Yaw-29*Purge,2,368,25,56);
            else
            {
                // A world-space arc keeps the camera moving smoothly through the second pivot.
                const float Travel=Smooth(PadFrame/55.f);
                Aim(129+90*Travel,3-1.3f*Travel,509+17*Travel,-5);
            }
        }
        else
        {
            float Q=Smooth((Frame-Floor)/92.f);
            Aim(163+GetActorRotation().Yaw-19*Q,2-6*Q,447-213*Q,13+53*Q,57-5*Q);
        }
    }
}
void ABellPilot::SaveFrame(const FString& Label)
{
    if(FScreenshotRequest::IsScreenshotRequested()){++Wrong;return;}
    const FString Path=FramePath/(Label+TEXT(".png"));
    FScreenshotRequest::RequestScreenshot(Path,false,false);
    ++Recording;
}
void ABellPilot::Review(float Dt)
{
    if (bCompare && Frame%28==22 && Frame<=252)
    {
        const TCHAR* Names[]={TEXT("Front"),TEXT("Back"),TEXT("Helm"),TEXT("Hinge"),TEXT("Walk"),TEXT("Fold"),TEXT("Idle"),TEXT("Scrutiny"),TEXT("Signal")};
        SaveFrame(FString(TEXT("UE_"))+Names[Frame/28]);
    }
    if(bBench)
    {
        if(Frame==30 || Frame==63 || Frame==92 || Frame==125 || Frame==176 || Frame==213 || Frame==253)
            SaveFrame(FString::Printf(TEXT("Bench_%04d"),Frame));
        if(Frame==265)
        {
            InspectState();
            bool Okay=bLoaded && !Wrong && Recording==7 && Explode<.01f;
            UE_LOG(LogTemp,Display,TEXT("BK06_RESULT %s Service f=%d stills=%d missed=%d ram=%.6f"),Okay?TEXT("PASS"):TEXT("FAIL"),Frame,Recording,Wrong,RamOff);
            FPlatformMisc::RequestExit(false);
        }
    }
    if(Shot==TEXT("Route"))
    {
        if(Frame==33 || Frame==82 || Frame==123 || Frame==177 || Frame==195 || Frame==302 || (bPurging && Purge>.45f && Purge<.47f) || (Floor>0 && Frame==Floor+40))
            SaveFrame(FString::Printf(TEXT("Play_%04d"),Frame));
    }
    if(Shot==TEXT("Film") && Frame>=16 && (Floor<0 || Frame<=Floor+100))
        SaveFrame(FString::Printf(TEXT("Roll_%05d"),Frame-16));
    if((bCompare && Frame==259) || (bRoll && ((Floor>0 && Frame==Floor+111) || Frame==945)))
    {
        InspectState();
        const bool OK=bLoaded && !Wrong && (bCompare ? Recording==9 :
            ActivePads==3 && Trips==3 && GetCharacterMovement()->IsMovingOnGround() &&
            TopSpeed>280 && RunDistance>1900 && bOperational && MinCharge<90);
        UE_LOG(LogTemp,Display,TEXT("BK06_RESULT %s %s f=%d stills=%d missed=%d relay=%d vent=%d dist=%.1f speed=%.1f min=%.1f ram=%.5f at %s"),
               OK?TEXT("PASS"):TEXT("FAIL"),*Shot,Frame,Recording,Wrong,ActivePads,Trips,RunDistance,TopSpeed,MinCharge,RamOff,*GetActorLocation().ToString());
        FPlatformMisc::RequestExit(false);
    }
}

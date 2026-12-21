// Opt-in diagnostic. These key events go to this player's engine controller
// in the isolated process. No OS events or external inputs are generated.
void ABellPilot::PilotCheck()
{
    auto* PC=Cast<APlayerController>(Controller);
    auto* Client=GetWorld()->GetGameViewport();
    if(!PC || !Client || !Client->Viewport)
    {
        UE_LOG(LogTemp,Error,TEXT("BK06_NO_PLAYER"));
        FPlatformMisc::RequestExit(false);return;
    }
    auto Event=[&](FKey K,bool Down)
    {
        PC->InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),
                     K,Down?IE_Pressed:IE_Released,Down?1.f:0.f,false,FPlatformTime::Cycles64()));
    };
    auto HoldKey=[&](int Start,int End,FKey K){
        if(Frame==Start || Frame==End)Event(K,Frame==Start);
    };
    auto Tap=[&](int At,FKey K){HoldKey(At,At+1,K);};
    auto Check=[&](bool Pass,const TCHAR* Subject){
        if(!Pass)++Wrong;
        ++InputChecks;
        UE_LOG(LogTemp,Display,TEXT("BK06_INPUT f=%d %s %s @ %s speed %.1f charge %.1f vent %.2f gear %.2f"),
               Frame,Pass?TEXT("OK"):TEXT("FAIL"),Subject,*GetActorLocation().ToString(),
               GetVelocity().Size2D(),Charge,Purge,Explode);
    };
    HoldKey(5,92,EKeys::W);HoldKey(5,92,EKeys::LeftShift);
    if(Frame==32)Check(bSprinting && GetVelocity().Size2D()>285 && Charge<94,TEXT("W + Shift"));
    if(Frame==101)Check(InRange() && !bPurging && GetVelocity().Size2D()<1,TEXT("brake on supply"));
    Tap(103,EKeys::R);Tap(110,EKeys::Tab);
    if(Frame==122)Check(bPurging && !bInspect && Working==0 && Charge>78,TEXT("service locked during vent"));
    if(Frame==160)Check(!bPurging && ActivePads==1 && Charge>=99,TEXT("supply complete"));
    Tap(164,EKeys::Tab);
    Tap(173,EKeys::Q);
    Tap(177,EKeys::E);
    Tap(185,EKeys::SpaceBar);
    HoldKey(190,198,EKeys::D);HoldKey(190,197,EKeys::W);
    if(Frame==182)Check(bInspect && Showcase==1 && bExpanded && !bFreeze,TEXT("inspect walk + spread"));
    if(Frame==188)PauseAt=Exhibit;
    if(Frame==203)Check(bFreeze && PauseAt==Exhibit && Explode>.999f && InspectOffset>66 && Orbit>172,TEXT("paused pan and orbit"));
    Tap(206,EKeys::H);
    if(Frame==209)Check(!VisibleHud(),TEXT("hide interface"));
    Tap(211,EKeys::H);Tap(214,EKeys::E);Tap(217,EKeys::SpaceBar);
    Tap(221,EKeys::Q);Tap(224,EKeys::Q);
    if(Frame==237)Check(!bFreeze && Explode<.001f && VisibleHud() && Showcase==3 && Exhibit>0,TEXT("reassembled and playing purge"));
    Tap(238,EKeys::Q);
    if(Frame==241)Check(bInspect && Showcase==4 && Exhibit>0,TEXT("dispatch preview"));
    Tap(242,EKeys::Tab);Tap(245,EKeys::BackSpace);
    if(Frame==251)Check(!bInspect && !bComplete && ActivePads==0 && FVector::Dist2D(GetActorLocation(),SpawnAt)<1 && Elapsed<.001f,TEXT("return to start"));
    HoldKey(254,317,EKeys::S);HoldKey(254,317,EKeys::LeftShift);
    if(Frame==316)Check(GetActorLocation().X<-450 && GetActorLocation().X>=-485 && GetCharacterMovement()->IsMovingOnGround(),TEXT("west guard rail"));
    Tap(327,EKeys::BackSpace);HoldKey(330,337,EKeys::Right);
    if(Frame==340)Check(Orbit>10 && Orbit<28,TEXT("right arrow"));
    Tap(342,EKeys::F);
    if(Frame==367)Check(!bInspect && DispatchBlend>.99f && DispatchPhase>.24f && DispatchPhase<.4f,TEXT("wave across"));
    if(Frame==431)Check(DispatchBlend==0 && DispatchTime<0,TEXT("dispatch finished"));
    Tap(433,EKeys::F);HoldKey(450,458,EKeys::W);
    if(Frame==457)Check(DispatchBlend==0 && DispatchTime<0 && GetVelocity().Size2D()>0,TEXT("return to walking"));
    if(Frame==367 || Frame==102 || Frame==125 || Frame==184 || Frame==203 || Frame==209 || Frame==237 || Frame==316 || Frame==340)
        SaveFrame(FString::Printf(TEXT("Keys_%04d"),Frame));
    if(Frame==470)
    {
        InspectState();
        const bool OK=bLoaded && !Wrong && InputChecks==15 && Recording==9 && RamOff<.05f;
        UE_LOG(LogTemp,Display,TEXT("BK06_RESULT %s Pilot f=%d stills=%d checks=%d failures=%d ram=%.5f"),
            OK?TEXT("PASS"):TEXT("FAIL"),Frame,Recording,InputChecks,Wrong,RamOff);
        FPlatformMisc::RequestExit(false);
    }
}
// Six views of the playable assembly. Close-ups use actual drive and vent samples.
// 0..239 orbit, 240..431 disassembly, 432..521 knee, 522..611 plant, 612..711 dispatch, 712..831 portrait.
void ABellPilot::PlateView()
{
    int N=FMath::Max(0,Frame-16);
    bInspect=true;bFreeze=true;bExpanded=false;
    auto S=[](float P){ return Yard::Smooth(FMath::Clamp(P,0.f,1.f)); };
    auto Lens=[&](float Yaw,float Elev,float Arm,float Center,float Field=46.f,FVector Bias=FVector::ZeroVector)
    {
        Boom->SetWorldRotation(FRotator(Elev,Yaw,0));
        Boom->TargetArmLength=Arm;
        Boom->TargetOffset=Bias+FVector(0,0,Center-117.15f);
        Eye->SetFieldOfView(Field);
    };
    Showcase=0; Explode=0;
    Exhibit=FMath::Fmod(N/200.f,1.f);
    if(N<240)
    {
        float T=N/240.f,Q=FMath::Sin(T*PI);
        Lens(154+360*(T-.095f*FMath::Sin(T*2*PI)),1-10*Q*Q,605+17*Q,112);
    }
    else if(N<432)
    {
        float Ramp=S((N-240)/46.f)*(1-S((N-385)/46.f));
        float Sep=S((N-256)/35.f)*(1-S((N-370)/35.f));
        Explode=Sep;
        Lens(154+51*S((N-240)/191.f),1-5*Ramp,605+273*Ramp,112+52*Ramp);
    }
    else if(N<522)
    {
        float T=(N-432)/90.f;
        Showcase=2;
        Exhibit=FMath::Fmod(.13f+T*2.f,1.f);
        Lens(72+34*S(T),-2.5,284,77,45,{0,27,0});
    }
    else if(N<612)
    {
        float T=(N-522)/90.f;
        Showcase=3;
        Exhibit=T;
        Lens(-32+54*S(T),-9,255,179,48,{-20,0,0});
    }
    else if(N<712)
    {
        float T=(N-612)/99.f;
        Showcase=4;
        Exhibit=T;
        float J=S(T);
        float Close=S((T-.03f)/.37f)*(1-S((T-.66f)/.34f));
        Lens(150-48*J,-6+5*J,370-87*Close,160+15*Close,49,{22+17*Close,-13-12*Close,0});
    }
    else
    {
        float T=S((N-712)/119.f);
        Showcase=0;
        Exhibit=(N-712)/200.f;
        Lens(191-42*T,-6+3*T,215+153*T,188-22*T,47,{21,0,0});
    }
    if(N==432||N==522||N==612||N==712)Cut();
}
void ABellPilot::Cut()
{
    if(auto* PC=Cast<APlayerController>(Controller);PC && PC->PlayerCameraManager)PC->PlayerCameraManager->SetGameCameraCutThisFrame();
}
void ABellPilot::RollCheck()
{
    const int N=Frame-16;
    if(N>=0 && N<832)
    {
        if(Shot==TEXT("Turntable"))SaveFrame(FString::Printf(TEXT("Roll_%05d"),N));
        else if(N==0 || N==53 || N==91 || N==138 || N==221 || N==281 || N==328 || N==373 ||
                N==407 || N==433 || N==450 || N==467 || N==492 || N==526 || N==565 || N==593 || N==613 ||
                N==635 || N==648 || N==664 || N==688 || N==706 || N==713 ||
                N==717 || N==750 || N==784 || N==831)
            SaveFrame(FString::Printf(TEXT("Plate_%04d"),N));
    }
    if(Frame==859)
    {
        InspectState();
        const bool OK=bLoaded && !Wrong && Recording==(Shot==TEXT("Turntable")?832:27) && RamOff<.05f;
        UE_LOG(LogTemp,Display,TEXT("BK06_RESULT %s %s f=%d stills=%d missed=%d ram=%.5f"),
               OK?TEXT("PASS"):TEXT("FAIL"),*Shot,Frame,Recording,Wrong,RamOff);
        FPlatformMisc::RequestExit(false);
    }
}

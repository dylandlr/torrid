// Deterministic development camera rig. Every shot is drawn by the actual gameplay renderer.
#include "Tide.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#if !UE_BUILD_SHIPPING || WITH_EDITOR
#include "Camera/CameraComponent.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "UnrealClient.h"
#include "InputKeyEventArgs.h"
#include "Misc/App.h"
#include "ProceduralMeshComponent.h"

namespace FirstVisit
{
    bool Active() { static const bool Value=FParse::Param(FCommandLine::Get(),TEXT("Walkthrough"));return Value; }
    bool Streets() { static const bool Value=FParse::Param(FCommandLine::Get(),TEXT("StreetTour"));return Value; }
    bool Working() { static const bool Value=FParse::Param(FCommandLine::Get(),TEXT("RoundsTour"));return Value; }
    bool Performance() { static const bool Value=FParse::Param(FCommandLine::Get(),TEXT("Performance"));return Value; }
    FString Directory() {return FPaths::ProjectSavedDir()/(Working()?TEXT("RoundsFilm"):Performance()?TEXT("Acting"):Streets()?TEXT("WardFilm"):Active()?TEXT("Visit"):TEXT("Reel"));}

    // Tools/performances.py reads this cut list too. Values are absolute,
    // zero-based 24 fps frames. The hand insert keeps Mara's original clock.
    struct FPerformanceCut { int32 Start, VoiceStart, Principal; const TCHAR* Line; };
    constexpr int32 PerformanceFrames=624;
    constexpr FPerformanceCut Acting[]={
        {0,   3,   0, TEXT("iona")},
        {126, 130, 1, TEXT("sef")},
        {216, 220, 2, TEXT("mara")},
        {312, 220, 2, TEXT("mara")},
        {396, 396,-1, TEXT("")},
        {450, 454,-1, TEXT("neighbor15")},
        {522, 532, 3, TEXT("cis_refusal")}
    };
    // Run a single, uncut session through the playable camera. Gameplay controls
    // drive the walk, while deterministic sight lines emulate a mouse sweep.
    void Direct(ATidePawn* A)
    {
        const int F=A->Frame;
        const float S=F/24.f;
        A->Clock=3+S;
        if(F>=23*24 && F<71*24) A->Age=S-(F>=59*24?59:F>=40*24?40:23);
        auto Key=[A](FKey Press,bool On)
        {
            CastChecked<APlayerController>(A->GetController())->InputKey(FInputKeyEventArgs::CreateSimulated(Press,On?IE_Pressed:IE_Released,On?1.f:0.f));
        };
        auto Ease=[S](float Start,float End){return FMath::SmoothStep(Start,End,S);};
        if(F==3*24) A->Act(0);
        if(F==9*24) A->Act(0);
        if(F==15*24) A->Act(0);
        if(F==16*24) Key(EKeys::Q,true);
        if(F==18*24) Key(EKeys::Q,false);
        if(F==19*24) Key(EKeys::W,true);
        if(F==19*24+33) Key(EKeys::W,false);
        if(F==23*24)
        {
            UE_LOG(LogTemp,Display,TEXT("TORRID VISIT focus=%d x=%.1f y=%.1f"),A->Focus,A->Position.X,A->Position.Y);
            if(A->Focus!=0) { FPlatformMisc::RequestExit(false);return; }
            A->LookAtStation(A->Focus);
        }
        if(F==40*24 || F==59*24 || F==71*24) A->Act(0);
        if(F==74*24) {A->Previous=EPage::Walk; A->Page(EPage::Book);}
        if(F==79*24) A->Back();
        if(F==82*24) Key(EKeys::W,true);
        if(F==86*24) Key(EKeys::W,false);
        if(A->State==EPage::Walk)
        {
            if(S<23) A->View=FRotator(11-14*Ease(16,19),-35*Ease(16,19),0);
            if(S>=71)
            {
                float Turn=Ease(71,74), Go=Ease(79,82);
                A->View=FRotator(-4+17*Turn-13*Go,-46+58*Turn+17*Go,0);
            }
            A->MoveInCourt(1.f/24);
            A->Tip-=1.f/24;
        }
        if(F%24==0) UE_LOG(LogTemp,Display,TEXT("TORRID VISIT %d page=%d %s"),F/24,int(A->State),*A->Node);
    }
}

void ATidePawn::ReelFrame(int32 W,int32 H,const TArray<FColor>& Pixels)
{
    if(!bGrab) return;
    bGrab=false;
    const FString File=FirstVisit::Directory()/FString::Printf(TEXT("Take%04d.jpg"),Frame);
    if(W<16 || H<16 || Pixels.Num()!=W*H || !FImageUtils::SaveImageByExtension(*File,FImageView(Pixels.GetData(),W,H),96))
    {
        UE_LOG(LogTemp,Error,TEXT("TORRID REEL WRITE FAILED %d"),Frame);
        FPlatformMisc::RequestExit(false);
        return;
    }
    if(Frame%96==0) UE_LOG(LogTemp,Display,TEXT("TORRID CAMERA %d %dx%d"),Frame/96,W,H);
    Frame++;
}

void ATidePawn::ReelTick()
{
    if(Clock<1.75f && RigCut<0) return;
    if(Frame<0)
    {
        IFileManager::Get().MakeDirectory(*(FirstVisit::Directory()),true);
        UGameViewportClient::OnScreenshotCaptured().AddUObject(this,&ATidePawn::ReelFrame);
        Frame=0;
        int32 Start=0; FParse::Value(FCommandLine::Get(),TEXT("FromTake="),Start);
        if(FirstVisit::Performance() || FirstVisit::Working())
        {
            FApp::SetFixedDeltaTime(1./24.);
            FApp::SetUseFixedTimeStep(true);
            Frame=FirstVisit::Working()?96*FMath::Clamp(Start,0,7):FirstVisit::Acting[FMath::Clamp(Start,0,static_cast<int32>(UE_ARRAY_COUNT(FirstVisit::Acting))-1)].Start;
        }
        else Frame=96*FMath::Clamp(Start,0,12);
    }
    if(Frame>=(FirstVisit::Working()?768:FirstVisit::Performance()?FirstVisit::PerformanceFrames:FirstVisit::Streets()?960:FirstVisit::Active()?89*24:1440))
    {
        UE_LOG(LogTemp,Display,TEXT("TORRID CAMERA COMPLETE"));
        FPlatformMisc::RequestExit(false);
        return;
    }
    if(FirstVisit::Working())
    {
        if(!bCity)
        {
            Marks.Add(TEXT("clerk")); EnterCity(true);
            if(!bCity || Rounds.Num()!=VeyResidents){UE_LOG(LogTemp,Error,TEXT("TORRID ROUNDS unavailable"));FPlatformMisc::RequestExit(false);return;}
            Talk(TEXT("")); bClean=true;
        }
        if(RigCut!=Frame/96)
        {
            RigCut=Frame/96;PreRoll=20;
            if(auto* PC=Cast<APlayerController>(GetController()))
            {
                if(auto* HUD=PC->GetHUD()) HUD->bShowHUD=false;
                if(PC->PlayerCameraManager)PC->PlayerCameraManager->SetGameCameraCutThisFrame();
            }
            CrowdOffset.Init(FVector::ZeroVector,VeyResidents);
            StepPhase.Init(-1,VeyResidents);TaskPhase.Init(-1,VeyResidents);
        }
        // Sample every resident on one shared time line. No marks, poses or
        // gestures are forced to make someone stay at the counter.
        constexpr double Seconds[]={5.7,7.2,50.93,45.5,41.,7.7,52.2,7.3};
        const double StartAt=Seconds[RigCut]+(Frame%96)/24.;
        Clock=float(StartAt);
        for(int32 J=0;J<Rounds.Num();++J)RoundTimes[J]=float(StartAt+Rounds[J].Lead-1./24.);
        if(PreRoll>0){--PreRoll;return;}
        if(!bGrab){bGrab=true;FScreenshotRequest::RequestScreenshot(false);}
        return;
    }
    if(FirstVisit::Performance())
    {
        int32 Cut=0;
        while(Cut+1<static_cast<int32>(UE_ARRAY_COUNT(FirstVisit::Acting)) && FirstVisit::Acting[Cut+1].Start<=Frame) ++Cut;
        const auto& Beat=FirstVisit::Acting[Cut];
        if(RigCut!=Cut)
        {
            RigCut=Cut;
            PreRoll=16;
            if(auto* PC=Cast<APlayerController>(GetController()))
            {
                if(auto* HUD=PC->GetHUD()) HUD->bShowHUD=false;
                if(PC->PlayerCameraManager) PC->PlayerCameraManager->SetGameCameraCutThisFrame();
            }
            Marks.Add(TEXT("clerk"));
            if(Cut==4 || Cut==5)
            {
                if(!bCity) EnterCity(true);
                if(!bCity || !Shapes.Contains(Cut==4?TEXT("Pil0T"):TEXT("Pil15H")))
                {
                    UE_LOG(LogTemp,Error,TEXT("TORRID PERFORMANCE missing street actors"));
                    FPlatformMisc::RequestExit(false);return;
                }
                ResetRounds();
                if(Cut==5) Position=FVector(37202,73,166);
                else {Position=FVector(31000,80,166); RoundTimes[0]=3.6f;}
            }
            else
            {
                if(!People.IsValidIndex(Beat.Principal) || !People[Beat.Principal])
                {
                    UE_LOG(LogTemp,Error,TEXT("TORRID PERFORMANCE missing principal %d"),Beat.Principal);
                    FPlatformMisc::RequestExit(false);return;
                }
                if(Beat.Principal==3) EnterVault(true);
                else SwitchArea(false);
                Position=People[Beat.Principal]->GetComponentTransform().TransformPosition(FVector(-162,12,160));
            }
            Talk(Beat.Line);
            bClean=true;
            UE_LOG(LogTemp,Display,TEXT("TORRID PERFORMANCE shot=%d frame=%d voice=%s"),Cut,Frame,Beat.Line);
        }
        // Age is the playback cursor. The fixed-step editor tick keeps each
        // procedural face update active even on very fast offscreen renders.
        Age=FMath::Max(0,Frame-Beat.VoiceStart)/24.f;
        Clock=3.f+Frame/24.f;
        SaveFlash=0;
        if(PreRoll>0){--PreRoll;return;}
        if(!bGrab){bGrab=true;FScreenshotRequest::RequestScreenshot(false);}
        return;
    }
    if(FirstVisit::Streets())
    {
        if(!bCity)
        {
            Marks.Add(TEXT("rigger"));EnterCity(true);
            if(!bCity){UE_LOG(LogTemp,Error,TEXT("City data unavailable"));FPlatformMisc::RequestExit(false);return;}
            Talk(TEXT(""));bClean=true;
        }
        if(RigCut!=Frame/96)
        {
            RigCut=Frame/96;PreRoll=12;
            if(auto* PC=Cast<APlayerController>(GetController()))
                if(PC->PlayerCameraManager) PC->PlayerCameraManager->SetGameCameraCutThisFrame();
        }
        Clock=47.f+Frame/24.f;
        if(PreRoll>0){--PreRoll;return;}
        if(!bGrab){bGrab=true;FScreenshotRequest::RequestScreenshot(false);}
        return;
    }
    if(FirstVisit::Active())
    {
        if(!bGrab)
        {
            FirstVisit::Direct(this);
            bGrab=true;FScreenshotRequest::RequestScreenshot(false);
        }
        return;
    }
    if(Frame>=1152)
    {
        if(RigCut!=12){RigCut=12;StartBell(true);PreRoll=12;}
        if(PreRoll>0){--PreRoll;return;}
        if(!bGrab)
        {
            Clock=32+(Frame-1152)/24.f;
            BellDemo(Frame-1152);
            bGrab=true;FScreenshotRequest::RequestScreenshot(false);
        }
        return;
    }
    const int ShotIndex=Frame/96;
    if(RigCut!=ShotIndex)
    {
        RigCut=ShotIndex;
        PreRoll=16;
        if(auto* PC=Cast<APlayerController>(GetController()))
            if(PC->PlayerCameraManager) PC->PlayerCameraManager->SetGameCameraCutThisFrame();
        Marks.Reset();
        Marks.Add(TEXT("clerk"));
        Ending.Reset();
        SwitchArea(false);
        Talk(TEXT(""));
        bClean=true;
        if(RigCut==0) {bClean=false;Tip=0;}
        if(RigCut==1) {Position={-1000,-283,167}; LookAtStation(0);}
        if(RigCut==2) EnterMarket(true);
        if(RigCut==3) {Marks.Add(TEXT("seen"));SwitchArea(true);}
        if(RigCut==4) {Marks.Add(TEXT("primed"));}
        if(RigCut==5||RigCut==6)
        {
            if(RigCut==6) Marks.Add(TEXT("span"));
            EnterVault(true);
        }
        if(RigCut==7) {Marks.Add(TEXT("seen"));Lift=1;}
        if(RigCut==8) {Marks.Add(TEXT("seen"));Lift=1; Marks.Add(TEXT("primed"));}
        if(RigCut==9 || RigCut==10) Page(EPage::Title);
        if(RigCut==11) {Position={-955,-355,167};View={-5,-18,0};}
    }
    float U=float(Frame%96)/96;
    float Step=float(Frame)/24;
    Clock=RigCut==11?24+4*U:Step+22; Age=RigCut==1?4*U:4*U+1; Speed=16+Step*2.9f; SaveFlash=0;
    if(RigCut==0)
    {
        Position=FVector(-1440+611*U,-35-102*U,167+.9*FMath::Sin(U*38));
        View=FRotator(9+5*U,-3+U*12,0);
        Focus=INDEX_NONE;
    }
    if(PreRoll>0) {PreRoll--;return;}
    if(!bGrab) { bGrab=true; FScreenshotRequest::RequestScreenshot(false); }
}

void ATidePawn::ReelCamera(FVector& At,FRotator& Angle,float& Fov)
{
    if(RigCut<0) return;
    float U=float(Frame%96)/96;
    float ClockS=U*4;
    FVector Look;
    auto Track=[&](FVector In,FVector Out,FVector Start,FVector End,float Field)
    {
        At=FMath::Lerp(In,Out,U);Look=FMath::Lerp(Start,End,U);
        Angle=(Look-At).Rotation();Fov=Field;
    };
    if(FirstVisit::Working())
    {
        if(StreetFeet.Num()!=VeyResidents)return;
        U=FMath::SmoothStep(0.f,1.f,U);
        auto Follow=[&](int I,FVector A,FVector B,FVector Eyes,float Field)
        {
            const FVector Base=StreetFeet[I];
            Track(Base+A,Base+B,Base+Eyes,Base+Eyes,Field);
        };
        switch(RigCut)
        {
        case 0:Follow(0,{426,181,96},{322,127,117},{0,0,94},58);break;
        case 1:Track({31264,-148,107},{31352,-39,131},{31354,242,97},{31352,241,112},53);break;
        case 2:Follow(1,{372,-47,139},{207,-83,156},{0,0,110},64);break;
        case 3:Follow(7,{-133,-277,156},{-119,-201,137},{0,0,117},53);break;
        case 4:Follow(3,{130,-235,137},{84,-163,149},{0,1,128},48);break;
        case 5:Follow(12,{345,84,109},{298,103,94},{0,0,95},65);break;
        case 6:Track({35491,-1268,145},{35594,-1310,143},{35841,-1262,119},{35838,-1260,116},74);break;
        default:Follow(15,{-114,-270,143},{-46,-216,127},{0,0,123},53);break;
        }
        auto& Glass=Eye->PostProcessSettings;
        Glass.bOverride_DepthOfFieldFocalDistance=true;
        Glass.bOverride_DepthOfFieldFstop=true;
        Glass.DepthOfFieldFocalDistance=FVector::Distance(Look,At);
        Glass.DepthOfFieldFstop=(RigCut==0||RigCut==5)?6.1f:3.8f;
        Position=At;View=Angle;
        Eye->SetFieldOfView(Fov);
        return;
    }
    if(FirstVisit::Performance())
    {
        const auto& Beat=FirstVisit::Acting[RigCut];
        const int32 Stop=RigCut+1<static_cast<int32>(UE_ARRAY_COUNT(FirstVisit::Acting))
            ?FirstVisit::Acting[RigCut+1].Start:FirstVisit::PerformanceFrames;
        U=FMath::SmoothStep(0.f,1.f,float(Frame-Beat.Start)/(Stop-Beat.Start));
        if(RigCut==4)
        {
            // Follow the bell clerk north. Use his actual world-space stride,
            // with a level dolly rather than transferring his head bob.
            if(!StreetPeople.IsValidIndex(0)) return;
            const FVector Ground(StreetPeople[0].X,StreetPeople[0].Y,0);
            Track(Ground+FVector(339,152,112),Ground+FVector(274,238,133),
                  Ground+FVector(18,8,93),Ground+FVector(26,12,94),59);
        }
        else if(RigCut==5)
        {
            // Osric faces the visitor on northern Bell Street.
            const FVector Center(37248,228,166);
            Track(Center+FVector(-54,-148,3),Center+FVector(-30,-130,5),
                  Center+FVector(9,0,-8),Center+FVector(6,0,-7),41);
        }
        else
        {
            if(!People.IsValidIndex(Beat.Principal) || !People[Beat.Principal]) return;
            const FTransform Local=People[Beat.Principal]->GetComponentTransform();
            if(RigCut==3)
            {
                // Positive-Y glove. Leave room for the full forearm swing.
                Track(Local.TransformPosition(FVector(-90,117,91)),Local.TransformPosition(FVector(-84,95,90)),
                      Local.TransformPosition(FVector(-14,27,79)),Local.TransformPosition(FVector(-18,27,80)),34);
            }
            else
            {
                // Local eye centres measured against the four .face plates.
                const FVector Centers[]={{-11,.8,154.4},{-7.6,-.2,167.9},{-10.2,1.9,153.3},{-15,-.3,231.6}};
                const double Size=Beat.Principal==3?1.56:1.;
                const double Side=Beat.Principal%2?1.:-1.;
                auto World=[&](double X,double Y,double Z)
                {
                    return Local.TransformPosition(Centers[Beat.Principal]+FVector(X,Y,Z)*Size);
                };
                Track(World(-170,10+Side*18,3),World(-146,11+Side*4,1),
                      World(0,Side*9,-6),World(0,Side*5,-5),38);
            }
        }
        auto& Lens=Eye->PostProcessSettings;
        Lens.bOverride_DepthOfFieldFocalDistance=true;
        Lens.bOverride_DepthOfFieldFstop=true;
        Lens.bOverride_DepthOfFieldSensorWidth=true;
        Lens.DepthOfFieldFocalDistance=FVector::Distance(Look,At);
        Lens.DepthOfFieldFstop=RigCut==4?5.6f:4.f;
        Lens.DepthOfFieldSensorWidth=36;
        Eye->SetFieldOfView(Fov);return;
    }
    if(FirstVisit::Streets())
    {
        // Coordinates below are in ward metres, east then north.
        auto W=[](double E,double N,double Z){return FVector(35000+100*N,100*E,100*Z);};
        switch(RigCut)
        {
        case 0: Track(W(-1,-48,1.83),W(.1,-37,1.69),W(2,-9,6),W(1,-8,4),76);break;
        case 1: Track(W(2,-31.36,1.65),W(-6,-31.83,1.67),W(-19,-28,3),W(-24,-32,2.2),73);break;
        case 2: Track(W(2.5,-2,2.3),W(8,-1.12,1.83),W(14,5,3.3),W(16,4,2.6),71);break;
        case 3: Track(W(12,1.1,1.6),W(12,6.5,1.58),W(12,9,3.7),W(12,9,1.36),76);break;
        case 4: Track(W(-20,-.67,1.95),W(-13,-.4,1.62),W(-13,6,3.82),W(-11,5,2.34),78);break;
        case 5: Track(W(-12,32.3,1.74),W(-12,38.61,1.68),W(-12,40,3.35),W(-12,40.8,1.29),80);break;
        case 6: Track(W(7,31.9,2.15),W(16,32,1.57),W(11,42,2.84),W(9,41,1.94),73);break;
        case 7: Track(W(7.4,-32.7,1.7),W(15.3,-32.3,1.78),W(11.42,-24,3.65),W(13,-24,3.4),70);break;
        case 8: Track(W(3.8,22.8,14.85),W(-1.63,34.3,17.4),W(0,49,15.7),W(0,49,17.2),63);break;
        case 9: Track(W(-18,-18,28),W(-12,-24,45),W(6,7,1),W(2,1,2),55);break;
        }
        Eye->SetFieldOfView(Fov);return;
    }
    switch(RigCut)
    {
    case 0: Fov=79; break;
    case 1: Eye->SetFieldOfView(Fov);break;
    case 2: Track({-36690,-700,172},{-35490,-705,227},{-34010,-250,712},{-32960,-365,728},79);break;
    case 3: Track({3700,329,825},{3718,1010,837},{3802,1600,840},{3900,2006,850},77);break;
    case 4: Track({-452,228,383},{-342,-153,531},{0,45,462},{0,-61,523},55);break;
    case 5: Track({-2460,102,-6618},{-1290,-91,-6597},{1410,120,-5940},{1482,0,-6100},79);break;
    case 6: Track({974,-193,-6629},{1150,36,-6619},{1450,0,-6618},{1450,0,-6610},46);break;
    case 7: Track({2030,-792,791},{2390,-413,822},{3860,1090,794},{3870,1120,820},53);break;
    case 8: Track({-613,631,242},{-694,53,120},{0,0,533},{0,0,455},74);break;
    case 9:
    case 10:
        {
            float V=(ClockS+4*(RigCut-9))/8;
            At=FMath::Lerp(FVector(-1010,18,140),FVector(-1435,-186,191),V);
            Angle=FRotator(12,-13+1.4*V,0);
            Fov=73;
        }
        break;
    case 11: Track({-980,-390,156},{-922,-332,159},{-773,-391,154},{-773,-396,158},44);break;
    default: break;
    }
    auto& Fx=Eye->PostProcessSettings;
    bool Focused=RigCut==4 || RigCut==6 || RigCut==11;
    Fx.bOverride_DepthOfFieldFocalDistance=Focused;
    Fx.bOverride_DepthOfFieldFstop=Focused;
    Fx.bOverride_DepthOfFieldSensorWidth=Focused;
    Fx.DepthOfFieldFocalDistance=Focused?FVector::Distance(Look,At):0;
    Fx.DepthOfFieldFstop=2.2f;
    Fx.DepthOfFieldSensorWidth=48;
    Eye->SetFieldOfView(Fov);
}
#endif

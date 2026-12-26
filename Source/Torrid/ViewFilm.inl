    // -HandsFilm -ViewWalk: one scripted take of the first-person view in the street, for before and after films.
    // Look about, walk, run, strafe, use the left hand while walking, stop, then the other actions. -ViewFov=0 to 6 sets the settings page's step.
    const bool ViewWalk=FParse::Param(FCommandLine::Get(),TEXT("ViewWalk"));
    void RecordWalk(ATidePawn* P,APlayerController* PC)
    {
        struct FCue{FKey Key;double Down,Up;};
        // The stairs start faces some 27 degrees left of the street, so there the look back is shorter.
        static const double Back=FParse::Param(FCommandLine::Get(),TEXT("AshStairs"))?1.05:1.35;
        static const TArray<FCue> Cues={
            {EKeys::Right,.3,.6},{EKeys::Left,.9,Back},{EKeys::Right,1.6,1.75},
            {EKeys::W,2.,9.},{EKeys::LeftShift,4.,6.2},{EKeys::D,6.8,7.3},{EKeys::H,7.5,7.55},
            {EKeys::Right,9.4,9.6},{EKeys::Left,9.9,10.1},
            {EKeys::Eight,10.4,10.45},{EKeys::Nine,11.4,11.45},{EKeys::F3,12.4,12.45}};
        // -ViewIdle: 22 s of standing still with one reach at 16 s, then five steps and a stop.
        static const bool Idle=FParse::Param(FCommandLine::Get(),TEXT("ViewIdle"));
        static const TArray<FCue> Stand={{EKeys::F3,16.,16.05},{EKeys::W,22.,25.}}; // a reach, then the steps. Not E: in the street that takes a lift
        // -ViewSleeve: standing still, the left arm is carried out to where its elbow and upper sleeve are seen, swung and put back, and then rings once.
        // Play never shows that much of the arm.
        static const bool Carried=FParse::Param(FCommandLine::Get(),TEXT("ViewSleeve"));
        static const TArray<FCue> Ring={{EKeys::H,8.2,8.25}};
        // -ViewWrist: standing still, the left wrist is brought close to the eye and turned to show its back, its thumb side and its inside.
        // Then the arm goes out with the inside still up, so that all the straps on the forearm show, and tilts a little to both sides.
        static const bool WristTake=FParse::Param(FCommandLine::Get(),TEXT("ViewWrist"));
        // -ViewBlade: the blade is put away and taken out, then a walk, a run, and the seed, which needs both hands.
        static const bool Sworn=FParse::Param(FCommandLine::Get(),TEXT("ViewBlade"));
        // From the stairs the run ends at a shopfront without this turn, which is as long as the walk's three together.
        static const double TurnAt=FParse::Param(FCommandLine::Get(),TEXT("AshStairs"))?3.7:-10.; // before the take: no turn
        static const TArray<FCue> Swords={{EKeys::CapsLock,1.5,1.55},{EKeys::CapsLock,2.7,2.75},{EKeys::Right,TurnAt,TurnAt+.3},{EKeys::W,4.5,9.},{EKeys::LeftShift,6.,8.2},{EKeys::H,9.8,9.85}};
        // -ViewCalm: the blade is put away. Standing, running and walking back, each ahead and straight down, then out and away again while looking down, and the seed.
        static const bool Calm=FParse::Param(FCommandLine::Get(),TEXT("ViewCalm"));
        static const TArray<FCue> Peace={{EKeys::CapsLock,1.,1.05},{EKeys::Down,2.6,3.8},{EKeys::Up,5.4,6.4},{EKeys::Right,TurnAt+2.8,TurnAt+3.1},
            {EKeys::W,7.,10.6},{EKeys::LeftShift,7.05,10.6},{EKeys::Down,8.,9.2},{EKeys::Up,9.8,10.8},{EKeys::Right,11.,12.875},
            {EKeys::W,13.2,18.},{EKeys::Down,14.4,15.6},{EKeys::Up,16.6,17.6},{EKeys::Down,18.4,19.6},{EKeys::CapsLock,20.,20.05},{EKeys::CapsLock,21.4,21.45},
            {EKeys::Up,22.8,23.8},{EKeys::H,24.4,24.45}};
        static constexpr int32 Settle=240;
        static const int32 End=(Calm?27:Sworn?13:WristTake?9:Carried?10:Idle?27:14)*60;
        // -ViewHud: with the crosshair and the rest of the screen's display on.
        static const bool Hud=FParse::Param(FCommandLine::Get(),TEXT("ViewHud"));
        P->bClean=!Hud;
        if(!ThirdPerson::Showing(P))P->RiggerView=0; // -OakumMotion starts in the portrait view. -ThirdPerson films from behind
        int32 Lens=0;
        if(FParse::Value(FCommandLine::Get(),TEXT("ViewFov="),Lens))P->Prefs[1]=FMath::Clamp(Lens,0,6);
        const int32 Index=Step-Settle;
        if(Carried)
        {
            // The sleeve is open at the shoulder and drawn from outside only. Turned further, that end faces the camera and looks torn.
            const double T=Index/60.,Out=ViewHands::Ease(T,1.,2.8)*(1.-ViewHands::Ease(T,6.4,7.8));
            const double Swing=ViewHands::Ease(T,3.6,3.9)*(1.-ViewHands::Ease(T,5.6,5.9))*FMath::Sin((T-3.6)*9.);
            ViewHands::FArm& Arm=ViewHands::Player().Show;
            // The shoulder is fixed, so the hand itself has to move for the sleeve to swing: 1.4 times a second. A slow turn of the forearm comes before.
            const double Roll=ViewHands::Ease(T,2.6,2.9)*(1.-ViewHands::Ease(T,3.5,3.8))*FMath::Sin((T-2.6)*5.);
            Arm.X=Out*(26.+3.*Swing);Arm.Y=Out*7.*Swing;Arm.Z=Out*(19.+3.*Swing);Arm.Yaw=Out*(-32.+10.*Swing);Arm.Roll=Out*45.*Roll;
        }
        static const TArray<FCue> Stay;
        if(WristTake)
        {
            const double T=Index/60.,In=ViewHands::Ease(T,.5,1.5)*(1.-ViewHands::Ease(T,7.8,8.7));
            const double Far=ViewHands::Ease(T,3.7,4.7),Rock=ViewHands::Ease(T,5.,5.3)*(1.-ViewHands::Ease(T,6.7,7.))*FMath::Sin((T-5.)*PI);
            ViewHands::FArm& Arm=ViewHands::Player().Show;
            Arm.X=(-3.+13.*Far)*In;Arm.Y=(12.+2.*Far)*In;Arm.Z=(10.+2.*Far)*In;Arm.Yaw=-25.*In;
            Arm.Roll=(-150.+25.*Rock)*In*ViewHands::Ease(T,1.6,3.1)*(1.-ViewHands::Ease(T,7.,7.8)); // the inside faces the eye at -150
        }
        for(const auto& Cue:Calm?Peace:Sworn?Swords:WristTake?Stay:Carried?Ring:Idle?Stand:Cues)
        {
            const int32 On=FMath::RoundToInt32(Cue.Down*60.),Off=FMath::RoundToInt32(Cue.Up*60.);
            if(Index==On||Index==Off)
                PC->InputKey(FInputKeyEventArgs::CreateSimulated(Cue.Key,Index==On?IE_Pressed:IE_Released,Index==On?1.f:0.f));
        }
        if(Index==0)FirstAt=P->Eye->GetComponentLocation();
        if(Index>=0&&Index<End&&Index%2==0) // every second frame, 30 a second: the pictures fill the disk
        {
            Used|=1<<Which;
            Travel=FMath::Max(Travel,FVector::Dist2D(FirstAt,P->Eye->GetComponentLocation()));
            if(LastTake!=Which||Index%60==0)
                UE_LOG(LogTemp,Display,TEXT("VIEW WALK frame %d %s travel %.0f fov %.2f"),Index,Name(Which),Travel,P->Eye->FieldOfView);
            LastTake=Which;
            // The name's ending picks the format. JPG takes about a ninth of the disk space; -PngFrames is for looking at pixels.
            static const TCHAR* const Kind=FParse::Param(FCommandLine::Get(),TEXT("PngFrames"))?TEXT("png"):TEXT("jpg");
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Walk%04d.%s"),Index/2,Kind),Hud,false);
        }
        if(Index>=End&&!FScreenshotRequest::IsScreenshotRequested())
        {
            UE_LOG(LogTemp,Display,TEXT("VIEW WALK finished mask %d travel %.0f cm"),Used,Travel);
            FPlatformMisc::RequestExit(false);
        }
        ++Step;
    }

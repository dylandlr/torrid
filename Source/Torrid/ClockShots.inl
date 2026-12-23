    // Opt-in still and clip recorder for the clockwork helmet: -RiggerFilm -ClockShots (with or without -ClockHelmet).
    // Free camera around the head, exact head angles, LODs, walking and first person. Nothing here runs in normal play.
    bool ClockProof=FParse::Param(FCommandLine::Get(),TEXT("ClockShots"));
    struct FClockShot
    {
        const TCHAR* Name;
        int32 View;             // the game's RiggerView: 0 first person, 2 third person, 3 portrait
        double Around,Up;       // camera bearing from the wearer's front, and elevation, degrees
        double Distance,Height; // cm from the aim point; frame height in cm (0: the game's own camera)
        double Turn,Nod;        // head angles; nod is negative
        double Lift;            // aim point above the head joint, cm
        int32 Lod;              // 0 as the game picks it, 1..3 forces LOD0..2; Distance 0 then means that LOD's switch distance
        int32 Hold;             // frames before the still
        int32 Walk;             // 1 walk, 2 run
        int32 Reach=0;          // presses F3 at the start of the shot; 1 aims at the reaching hand, 2 keeps the shot's camera
        bool OldCollar=false;   // the collar band's original material
    };
    TArray<FClockShot> ClockList;
    bool ClockClip=true; // the clip comes first, on the open spot where the player starts
    int32 ClockAt=0,ClockTick=0,ClockKeys=0;
    void ClockKey(APlayerController* PC,FKey K,bool Down)
    {
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Down?IE_Pressed:IE_Released,Down?1.f:0.f));
    }
    void RecordClock(ATidePawn* P,APlayerController* PC)
    {
        if(!ClockList.Num())
        {
            const double L=9.;
            ClockList={
                {TEXT("01_front"),3,0,0,150,58,0,0,L,0,60,0},
                {TEXT("02_three_quarter_left"),3,-40,4,150,58,0,0,L,0,40,0},
                {TEXT("03_three_quarter_right"),3,40,4,150,58,0,0,L,0,40,0},
                {TEXT("04_side_left"),3,-90,0,150,58,0,0,L,0,40,0},
                {TEXT("05_side_right"),3,90,0,150,58,0,0,L,0,40,0},
                {TEXT("06_back"),3,180,4,150,58,0,0,L,0,40,0},
                {TEXT("07_goggles_front"),3,0,0,95,17,0,0,L,0,40,0},
                {TEXT("08_goggles_three_quarter"),3,32,2,95,17,0,0,L,0,40,0},
                {TEXT("09_neck_front_low"),3,20,-14,120,34,0,0,-3,0,40,0},
                {TEXT("10_neck_back"),3,160,6,120,34,0,0,-3,0,40,0},
                {TEXT("11_nod22_side"),3,90,0,130,50,0,-22,3,0,50,0},
                {TEXT("12_nod22_front"),3,25,0,130,50,0,-22,3,0,40,0},
                {TEXT("13_nod22_back"),3,160,8,130,50,0,-22,3,0,40,0},
                {TEXT("14_up18_side"),3,90,0,130,50,0,18,3,0,50,0},
                {TEXT("15_up18_front"),3,25,-8,130,50,0,18,3,0,40,0},
                {TEXT("16_up18_back"),3,160,8,130,50,0,18,3,0,40,0},
                {TEXT("17_turn45_front"),3,0,0,130,50,45,0,3,0,50,0},
                {TEXT("18_turn45_side"),3,90,0,130,50,45,0,3,0,40,0},
                {TEXT("19_turn45_other_side"),3,-90,0,130,50,45,0,3,0,40,0},
                {TEXT("20_turn45_back"),3,180,8,130,50,45,0,3,0,40,0},
                {TEXT("21_turn-45_front"),3,0,0,130,50,-45,0,3,0,50,0},
                {TEXT("22_turn-45_back"),3,180,8,130,50,-45,0,3,0,40,0},
                {TEXT("23_limit_down_side"),3,90,0,130,50,0,-11.5,3,0,50,0},
                {TEXT("24_limit_up_side"),3,90,0,130,50,0,12.5,3,0,50,0},
                {TEXT("25_limit_turn_front"),3,20,0,130,50,32,0,3,0,50,0},
                {TEXT("30_lod0_close"),3,35,4,150,58,0,0,L,1,40,0},
                {TEXT("31_lod1_close"),3,35,4,150,58,0,0,L,2,40,0},
                {TEXT("32_lod2_close"),3,35,4,150,58,0,0,L,3,40,0},
                {TEXT("33_lod1_at_switch"),2,35,4,0,0,0,0,L,2,40,0},
                {TEXT("34_lod2_at_switch"),2,35,4,0,0,0,0,L,3,40,0},
                {TEXT("35_natural_300cm"),2,35,4,300,-1,0,0,L,0,40,0},
                {TEXT("36_natural_800cm"),2,35,4,800,-1,0,0,L,0,40,0},
                {TEXT("37_natural_2000cm"),2,35,4,2000,-1,0,0,L,0,40,0},
                {TEXT("38_natural_300cm_again"),2,35,4,300,-1,0,0,L,0,40,0},
                {TEXT("40_game_third_person"),2,0,0,0,0,0,0,L,0,50,0},
                {TEXT("41_game_portrait"),3,0,0,0,0,0,0,L,0,50,0},
                {TEXT("42_walk_a"),2,40,4,190,90,0,0,-5,0,50,1},
                {TEXT("43_walk_b"),2,40,4,190,90,0,0,-5,0,9,1},
                {TEXT("44_walk_c"),2,90,0,190,90,0,0,-5,0,9,1},
                {TEXT("45_run"),2,40,4,190,90,0,0,-5,0,40,2},
                {TEXT("50_first_person"),0,0,0,0,0,0,0,L,0,60,0},
                {TEXT("51_first_person_walk"),0,0,0,0,0,0,0,L,0,40,1},
            };
            FString Set;
            if(FParse::Value(FCommandLine::Get(),TEXT("ClockSet="),Set)&&Set==TEXT("look"))
            {
                // Collar and reach stills plus a few of the standard shots, without the clip.
                ClockClip=false;
                TArray<FClockShot> Look;
                for(const auto& S:ClockList)
                {
                    const FString N(S.Name);
                    for(const TCHAR* K:{TEXT("01_"),TEXT("02_"),TEXT("06_"),TEXT("09_"),TEXT("16_"),TEXT("40_"),TEXT("50_")})
                        if(N.StartsWith(K)){Look.Add(S);Look.Last().OldCollar=true;}
                }
                Look.Append({
                    {TEXT("60_collar_front_old"),3,10,6,95,26,0,0,-14,0,40,0,0,true},
                    {TEXT("61_collar_front_new"),3,10,6,95,26,0,0,-14,0,12,0},
                    {TEXT("62_collar_front_low_new"),3,20,-14,120,34,0,0,-3,0,40,0},
                    {TEXT("63_collar_side_old"),3,60,18,95,30,0,0,-12,0,40,0,0,true},
                    {TEXT("64_collar_side_new"),3,60,18,95,30,0,0,-12,0,12,0},
                    {TEXT("65_inner_edge_back_up18"),3,165,30,95,24,0,18,-8,0,50,0},
                    {TEXT("66_inner_edge_back_left"),3,-150,25,95,20,0,18,-8,0,40,0},
                    {TEXT("67_inner_edge_front"),3,-20,20,95,24,0,18,-9,0,40,0},
                    {TEXT("70_reach_a"),3,20,6,130,52,0,0,0,0,22,0,1},
                    {TEXT("71_reach_b"),3,20,6,130,52,0,0,0,0,12,0,-1},
                    {TEXT("72_reach_c"),3,20,6,130,52,0,0,0,0,12,0,-1},
                    {TEXT("73_reach_d"),3,20,6,130,52,0,0,0,0,12,0,-1},
                    {TEXT("74_rest"),3,20,6,130,52,0,0,0,0,150,0},
                    {TEXT("75_reach_side_a"),3,-60,6,130,52,0,0,0,0,34,0,1},
                    {TEXT("76_reach_side_b"),3,-60,6,130,52,0,0,0,0,12,0,-1},
                    {TEXT("77_first_person_rest"),0,0,0,0,0,0,0,0,0,150,0},
                    {TEXT("78_first_person_reach_a"),0,0,0,0,0,0,0,0,0,22,0,2},
                    {TEXT("79_first_person_reach_b"),0,0,0,0,0,0,0,0,0,18,0},
                });
                ClockList=MoveTemp(Look);
            }
        }
        const int32 ClipFrames=150;
        if(Frame<0)
        {
            // Let the city, textures and outfit settle, as the leather recorder does.
            Dress=0;P->RiggerView=3;
            if(++Frame==0)
            {
                auto Info=[](const TCHAR* Name,USkinnedMeshComponent* C)
                {
                    const auto* Mesh=C?Cast<USkeletalMesh>(C->GetSkinnedAsset()):nullptr;if(!Mesh)return;
                    FString Row;
                    for(int32 I=0;I<Mesh->GetLODNum();++I)Row+=FString::Printf(TEXT(" %.4f"),Mesh->GetLODInfo(I)->ScreenSize.Default);
                    UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT lods %s %d radius %.2f sizes%s"),Name,Mesh->GetLODNum(),Mesh->GetBounds().SphereRadius,*Row);
                };
                Info(TEXT("body"),Legs.Get());Info(TEXT("helmet"),ClockHelmet.Get());Info(TEXT("hood"),Layers[8].Get());
            }
            return;
        }
        if(ClockClip&&ClockTick>=ClipFrames+40){ClockClip=false;ClockTick=0;}
        const bool Clip=ClockClip;
        if(!Clip&&ClockAt>=ClockList.Num())
        {
            if(!FScreenshotRequest::IsScreenshotRequested()){UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT complete %d stills %d clip frames"),ClockList.Num(),ClipFrames);FPlatformMisc::RequestExit(false);}
            return;
        }
        FClockShot S=Clip?FClockShot{TEXT("clip"),3,15.+50.*FMath::SmoothStep(0.,1.,FMath::Clamp(double(ClockTick-40)/ClipFrames,0.,1.)),4,125,42,0,0,9,0,0,0}:ClockList[ClockAt];
        Dress=0;P->RiggerView=S.View;
        Leather.ProofPose=!S.Walk&&S.View==3;Leather.ProofTurn=S.Turn;Leather.ProofNod=S.Nod;
        const int32 Keys=S.Walk|(FMath::Abs(S.Around)>150.?4:0);
        if((Keys^ClockKeys)&3)
        {
            if((Keys&3)&&!(ClockKeys&3))ClockKey(PC,EKeys::W,true);
            if(!(Keys&3))ClockKey(PC,EKeys::W,false);
            if((Keys&3)==2||(ClockKeys&3)==2)ClockKey(PC,EKeys::LeftShift,(Keys&3)==2);
        }
        if((Keys^ClockKeys)&4)ClockKey(PC,EKeys::Backslash,(Keys&4)!=0); // the game's own rear light
        ClockKeys=Keys;
        if(ClockHelmet.IsValid())ClockHelmet->SetForcedLOD(S.Lod);
        CollarGrain(!S.OldCollar);
        if(S.Reach>0&&ClockTick<2)ClockKey(PC,EKeys::F3,ClockTick==0);
        FVector Joint=Legs->GetBoneLocationByName(TEXT("head"),EBoneSpaces::WorldSpace);
        if(FMath::Abs(S.Reach)==1)
        {
            // Aim at the raised hand, a little past the wrist, so the forearm's end and all fingers are in frame.
            const TCHAR* Side=Legs->GetBoneLocationByName(TEXT("hand_L"),EBoneSpaces::WorldSpace).Z>Legs->GetBoneLocationByName(TEXT("hand_R"),EBoneSpaces::WorldSpace).Z?TEXT("L"):TEXT("R");
            const FVector Wrist=Legs->GetBoneLocationByName(FName(FString(TEXT("hand_"))+Side),EBoneSpaces::WorldSpace);
            const FVector Elbow=Legs->GetBoneLocationByName(Legs->GetParentBone(FName(FString(TEXT("hand_"))+Side)),EBoneSpaces::WorldSpace);
            Joint=Wrist+(Wrist-Elbow).GetSafeNormal()*7.;
        }
        double Range=S.Distance;
        if(S.Lod>1&&!Range)
        {
            // Where the renderer would switch by the helmet's own screen size, at the game's 16:9 field of view.
            const auto* Mesh=ClockHelmet.IsValid()?ClockHelmet->GetSkeletalMeshAsset():nullptr;
            const double Size=Mesh?FMath::Max(.01,double(Mesh->GetLODInfo(S.Lod-1)->ScreenSize.Default)):.2;
            Range=(Mesh?Mesh->GetBounds().SphereRadius*ClockHelmet->BoundsScale:24.)/(FMath::Tan(FMath::DegreesToRadians(39.))*9./16.*Size);
        }
        if(Range>0.)
        {
            const FVector Aim=Joint+FVector(0,0,S.Lift);
            const FVector From=Aim+FRotator(S.Up,Heading+S.Around,0).Vector()*Range;
            P->Eye->SetWorldLocationAndRotation(From,(Aim-From).Rotation());
            P->Eye->SetFieldOfView(S.Height>0.?FMath::RadiansToDegrees(2.*FMath::Atan(S.Height*8./9./Range)):78.);
            PC->UpdateCameraManager(0.f);
        }
        if(FScreenshotRequest::IsScreenshotRequested())return;
        ++ClockTick;
        if(Clip)
        {
            if(ClockTick>40)FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("clip_%04d.png"),ClockTick-41),true,false);
            return;
        }
        if(ClockTick<S.Hold)return;
        auto Lod=[](USkinnedMeshComponent* C){return C?C->GetPredictedLODLevel():-1;};
        UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT %s view %d range %.0f yaw %.2f nod %.2f helmet %d lod %d body lod %d hood %d face %d move %.2f radius %.1f screen %.4f"),
            S.Name,P->RiggerView,Range,Leather.Yaw,Leather.Nod,int(ClockHelmet.IsValid()&&ClockHelmet->IsVisible()),Lod(ClockHelmet.Get()),Lod(Legs.Get()),
            int(Layers[8]->IsVisible()),int(Portrait->IsVisible()),Move,ClockHelmet.IsValid()?ClockHelmet->Bounds.SphereRadius:0.,ClockHelmet.IsValid()?2.*FMath::Sqrt(ClockHelmet->MaxDistanceFactor):0.);
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/(FString(S.Name)+TEXT(".png")),true,false);
        ++ClockAt;ClockTick=0;
    }

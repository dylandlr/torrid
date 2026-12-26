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
        double Smoke=0.;        // lens opacity for this shot; 0 keeps the asset's own
        double Shine=0.,Rough=0.; // lens specular and roughness, likewise
        int32 Probe=0;          // what colours the lens: 1 lens hidden, 2 black tint, 3 to 10: one renderer feature off, as listed in ClockProbe, 11 flat glass
        bool OldBoots=false;    // the boots' original one-sided materials
        int32 Arm=0;            // first-person pair seen from outside: 1 aims at the right wrist, -1 at the left
        int32 Play=0;           // hand clip started with the shot: 1 F3 reach, 2 H seed, 3 F7 examine
    };
    TArray<FClockShot> ClockList;
    bool ClockClip=true; // the clip comes first, on the open spot where the player starts
    int32 ClockAt=0,ClockTick=0,ClockKeys=0;
    TWeakObjectPtr<ACameraActor> ClockEye;
    TArray<TWeakObjectPtr<UMaterialInstanceDynamic>> ClockSmoke; // one per LOD: each has its own lens slot
    FVector ClockGlassRest=FVector::ZeroVector,ClockGlassNow=FVector::ZeroVector; // opacity, specular, roughness
    void ClockLens(FVector Want)
    {
        static const FName Keys[]={TEXT("Opacity"),TEXT("Specular"),TEXT("Roughness")};
        if(!ClockHelmet.IsValid()||(!ClockSmoke.Num()&&Want.IsZero()))return;
        if(!ClockSmoke.Num())
            for(int32 I=0;I<ClockHelmet->GetNumMaterials();++I)
                if(auto* M=ClockHelmet->GetMaterial(I);M&&M->GetName().Contains(TEXT("SmokyLens")))
                {
                    for(int32 K=0;K<3;++K){float Own=0.f;M->GetScalarParameterValue(Keys[K],Own);ClockGlassRest[K]=Own;}
                    ClockSmoke.Add(ClockHelmet->CreateDynamicMaterialInstance(I,M));
                }
        for(int32 K=0;K<3;++K)if(Want[K]<=0.)Want[K]=ClockGlassRest[K];
        if(Want.Equals(ClockGlassNow,1e-6))return;
        ClockGlassNow=Want;
        FString Read;
        for(auto& M:ClockSmoke)if(M.IsValid())
        {
            Read+=TEXT(" |");
            for(int32 K=0;K<3;++K)
            {
                M->SetScalarParameterValue(Keys[K],float(Want[K]));
                float Got=-1.f;const bool Known=M->GetMaterial()->GetScalarParameterValue(Keys[K],Got)&&M->GetScalarParameterValue(Keys[K],Got);
                Read+=Known?FString::Printf(TEXT(" %.3f"),Got):FString(TEXT(" missing"));
            }
        }
        UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT lens opacity, specular, roughness %.3f %.3f %.3f reads%s"),Want.X,Want.Y,Want.Z,*Read);
    }
    int32 HandTake=-1;double HandAge=0.; // the first-person clip and its time, for the log
    // Wrist angles from joint positions: the forearm seen in the palm's frame (middle finger, knuckle line, back of the hand).
    void ClockWrists(UPoseableMeshComponent* Hands,const FString& Shot)
    {
        const auto& Ref=Hands->GetSkinnedAsset()->GetRefSkeleton();
        auto Rest=[&](const FString& Bone)
        {
            int32 I=Ref.FindBoneIndex(FName(*Bone));if(I==INDEX_NONE)return FTransform::Identity;
            FTransform M=Ref.GetRefBonePose()[I];
            while((I=Ref.GetParentIndex(I))!=INDEX_NONE)M=M*Ref.GetRefBonePose()[I];
            return M;
        };
        auto Now=[&](const FString& Bone){return Hands->GetBoneTransformByName(FName(*Bone),EBoneSpaces::ComponentSpace);};
        for(const TCHAR* Side:{TEXT("_L"),TEXT("_R")})
        {
            auto Angles=[&](auto At)
            {
                const FVector Wrist=At(FString(TEXT("hand"))+Side).GetLocation();
                const FVector Fore=(Wrist-At(FString(TEXT("lowerarm"))+Side).GetLocation()).GetSafeNormal();
                const FVector Along=(At(FString(TEXT("middle_01"))+Side).GetLocation()-Wrist).GetSafeNormal();
                FVector Across=At(FString(TEXT("index_01"))+Side).GetLocation()-At(FString(TEXT("pinky_01"))+Side).GetLocation();
                Across=(Across-Along*(Across|Along)).GetSafeNormal();
                const FVector Out=Along^Across;
                return FVector(FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Fore|Along,-1.,1.))),FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Fore|Out,-1.,1.))),FMath::RadiansToDegrees(FMath::Atan2(Fore|Across,Fore|Along)));
            };
            const FVector A=Angles(Now),B=Angles(Rest);
            UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT wrist %s%s clip %d at %.4f total %.1f bend %.1f side %.1f; bind total %.1f bend %.1f side %.1f"),*Shot,Side,HandTake,HandAge,A.X,A.Y,A.Z,B.X,B.Y,B.Z);
            for(const TCHAR* Bone:{TEXT("lowerarm"),TEXT("hand"),TEXT("middle_01")})
            {
                const FTransform T=Now(FString(Bone)+Side);
                UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT joint %s %s%s at %s quat %s"),*Shot,Bone,Side,*T.GetLocation().ToString(),*T.GetRotation().ToString());
            }
        }
    }
    int32 ClockProbeNow=0;
    void ClockProbe(int32 Want)
    {
        if(Want==ClockProbeNow||!ClockHelmet.IsValid())return;
        const int32 Was=ClockProbeNow;ClockProbeNow=Want;
        auto Switch=[](const TCHAR* Key,int32 Value)
        {
            auto* V=IConsoleManager::Get().FindConsoleVariable(Key);
            if(V)V->Set(Value,ECVF_SetByConsole);
            UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT probe %s asked %d reads %d"),Key,Value,V?V->GetInt():-1);
        };
        static const TCHAR* Keys[]={TEXT("r.SSR.Quality"),TEXT("r.ReflectionEnvironment"),TEXT("r.TranslucencyLightingVolume"),
            TEXT("ShowFlag.DirectionalLights"),TEXT("ShowFlag.SkyLighting"),TEXT("ShowFlag.PointLights"),TEXT("ShowFlag.SpotLights"),TEXT("ShowFlag.RectLights")};
        static TArray<int32> Usual;
        if(!Usual.Num())
            for(const TCHAR* Key:Keys){const auto* V=IConsoleManager::Get().FindConsoleVariable(Key);Usual.Add(V?V->GetInt():-1);}
        if(Was==1||Want==1)
        {
            int32 Count=0;
            const auto* Mesh=ClockHelmet->GetSkeletalMeshAsset();
            for(int32 L=0;L<Mesh->GetLODNum();++L)
            {
                const auto& Sections=Mesh->GetResourceForRendering()->LODRenderData[L].RenderSections;
                const auto& Map=Mesh->GetLODInfo(L)->LODMaterialMap;
                for(int32 I=0;I<Sections.Num();++I)
                {
                    const int32 Slot=Map.IsValidIndex(I)&&Map[I]!=INDEX_NONE?Map[I]:Sections[I].MaterialIndex;
                    const auto* M=ClockHelmet->GetMaterial(Slot);
                    if(!M||!M->GetMaterial()->GetName().Contains(TEXT("SmokyLens")))continue;
                    ClockHelmet->ShowMaterialSection(Slot,I,Want!=1,L);++Count;
                }
            }
            UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT probe lens %s, %d sections"),Want==1?TEXT("hidden"):TEXT("shown"),Count);
        }
        if(Was==2||Want==2)
            for(auto& M:ClockSmoke)if(M.IsValid())
            {
                FLinearColor Own(1,1,1),Got(1,1,1);
                M->GetMaterial()->GetVectorParameterValue(TEXT("Tint"),Own);
                M->SetVectorParameterValue(TEXT("Tint"),Want==2?FLinearColor::Black:Own);
                const bool Known=M->GetVectorParameterValue(TEXT("Tint"),Got);
                UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT probe tint %s"),Known?*Got.ToString():TEXT("missing"));
            }
        if(Was==11||Want==11)
            for(auto& M:ClockSmoke)if(M.IsValid())
            {
                float Own=0.f,Got=-1.f;const bool Known=M->GetMaterial()->GetScalarParameterValue(TEXT("Dome"),Own);
                M->SetScalarParameterValue(TEXT("Dome"),Want==11?0.f:Own);M->GetScalarParameterValue(TEXT("Dome"),Got);
                UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT probe dome %s %.3f"),Known?TEXT("reads"):TEXT("missing"),Got);
            }
        for(int32 I=0;I<Usual.Num();++I)if(Was==3+I||Want==3+I)Switch(Keys[I],Want==3+I?0:Usual[I]);
    }
    void ClockKey(APlayerController* PC,FKey K,bool Down)
    {
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Down?IE_Pressed:IE_Released,Down?1.f:0.f));
    }
    // -ClockSet=walk, run, stand, body, turn, turnrun, uturn, gear, eye or down: a continuous film, 30 pictures a second, instead of stills.
    // walk: his left side, front quarter and back, then a stop. run: the same at a run, then he slows to a walk and stops. stand: one full turn of the standing clip, then he sets off.
    // body: a short stand and the walk. turn: he walks and changes direction by key, 90 and 180 degrees, while the camera keeps its side.
    // turnrun: the same, running. uturn: he runs along the street, turns right round and runs back, twice; needs -PaceAcross. gear: his head from all sides while F4 changes helmet and mask; needs -NoTestKeys.
    // mask: his face close up while the mask opens, stays open and shuts, three-quarter and from the side, then from all round; needs -NoTestKeys and -Headgear=blacktide.
    // eye: first person, walking, running and stopping.
    // down: first person, looking as far down as the game allows, standing, walking and running. Tools/pace_film.py runs it and adds the sound.
    struct FPaceCut{int32 View;double Around;int32 Frames,Walk;}; // Walk: 0 stand, 1 walk, 2 run, 3 walk to the left, 4 to the right, 5 and 6 the same running
    TArray<FPaceCut> PaceCuts;
    TWeakObjectPtr<UPointLightComponent> PaceLamp; // -PaceLamp=11500: a lamp beside the camera, for judging cloth and hands. Not the game's light.
    int32 PaceTickNow=-120,PaceCutNow=0,PaceCutTick=0,PaceTotal=0;
    bool PaceDown=false,PaceTurn=false,PaceGear=false,PaceMask=false;
    bool PaceFilm()
    {
        if(PaceCuts.Num())return true;
        FString Set;FParse::Value(FCommandLine::Get(),TEXT("ClockSet="),Set);
        const TArray<FPaceCut> March={{2,-90,300,1},{2,-32,240,1},{2,180,240,1},{2,-60,120,0}};
        if(Set==TEXT("walk"))PaceCuts=March;
        // About 26 m in all: -PaceStreet is clear for 27.
        else if(Set==TEXT("run"))PaceCuts={{2,-90,90,2},{2,-32,80,2},{2,180,70,2},{2,-60,60,1},{2,-60,90,0}};
        else if(Set==TEXT("stand"))PaceCuts={{2,-25,900,0},{2,-90,240,1},{2,-90,120,0}};
        else if(Set==TEXT("body")){PaceCuts={{2,-25,240,0},{2,0,120,0}};PaceCuts.Append(March);}
        else if(Set==TEXT("turn"))
        {
            // -PaceStreet keeps 3.6 m clear on his left and 1 m on his right, so he goes left first and comes back.
            for(const double Side:{-32.,-90.})
                PaceCuts.Append({{2,Side,120,1},{2,Side,72,3},{2,Side,72,4},{2,Side,60,1},{2,Side,60,3},{2,Side,60,1},{2,Side,60,4},{2,Side,90,0}});
            PaceTurn=true;
        }
        else if(Set==TEXT("turnrun"))
        {
            PaceCuts={{2,-32,60,2},{2,-32,20,5},{2,-32,40,2},{2,-32,20,6},{2,-32,40,2},{2,-32,20,5},{2,-32,20,6},{2,-32,40,2},{2,-32,90,0}};
            PaceTurn=true;
        }
        else if(Set==TEXT("uturn"))
        {
            // -PaceAcross faces him across the street, so left and right run along it. The room for the cameras is behind him.
            for(const double Side:{180.,215.})PaceCuts.Append({{2,Side,90,5},{2,Side,100,6},{2,Side,60,0}});
            PaceTurn=true;
        }
        else if(Set==TEXT("gear"))
        {
            // F4 at the start of cuts 1 (mask on), 6 (helmet on) and 7 (mask on), then he walks with it.
            PaceCuts={{2,30,60,0},{2,30,110,0},{2,90,60,0},{2,180,60,0},{2,-90,60,0},{2,0,60,0},{2,-30,120,0},{2,-30,100,0},{2,-32,120,1},{2,-32,60,0}};
            PaceGear=true;
        }
        else if(Set==TEXT("mask"))
        {
            // F4 opens it at the start of cuts 1 and 4 and shuts it at the start of cuts 2 and 5.
            for(const double Side:{30.,90.})PaceCuts.Append({{2,Side,60,0},{2,Side,150,0},{2,Side,110,0}});
            PaceCuts.Append({{2,180,60,0},{2,-90,60,0},{2,0,60,0},{2,-30,120,1}});
            PaceGear=PaceMask=true;
        }
        else if(Set==TEXT("eye"))PaceCuts={{0,0,60,0},{0,0,360,1},{0,0,150,2},{0,0,90,0}};
        else if(Set==TEXT("down")){PaceCuts={{0,0,90,0},{0,0,240,1},{0,0,180,2},{0,0,90,0}};PaceDown=true;}
        return PaceCuts.Num()>0;
    }
    void RecordPace(ATidePawn* P,APlayerController* PC)
    {
        if(PaceCutNow>=PaceCuts.Num())
        {
            if(!FScreenshotRequest::IsScreenshotRequested()){UE_LOG(LogTemp,Display,TEXT("PACEFILM complete %d"),PaceTotal);FPlatformMisc::RequestExit(false);}
            return;
        }
        const bool Rolling=PaceTickNow>=0;
        const FPaceCut& Cut=PaceCuts[PaceCutNow];
        Dress=Headgear.Fit();P->RiggerView=Cut.View;Leather.ProofPose=false;
        P->HideWalkers(); // passers-by step in front of the camera
        const int32 Keys=Rolling?Cut.Walk:0;
        const auto Go=[](int32 K){return K==3||K==5?EKeys::A:K==4||K==6?EKeys::D:EKeys::W;};
        const auto Runs=[](int32 K){return K==2||K>4;};
        if(ClockKeys>0&&(Keys==0||Go(Keys)!=Go(ClockKeys)))ClockKey(PC,Go(ClockKeys),false);
        if(Keys>0&&(ClockKeys==0||Go(Keys)!=Go(ClockKeys)))ClockKey(PC,Go(Keys),true);
        if(Runs(Keys)!=Runs(ClockKeys))ClockKey(PC,EKeys::LeftShift,Runs(Keys));
        ClockKeys=Keys;
        if(PaceGear&&Rolling&&(PaceMask?PaceCutNow<6&&PaceCutNow%3>0:PaceCutNow==1||PaceCutNow==6||PaceCutNow==7)&&(PaceCutTick==0||PaceCutTick==2))ClockKey(PC,EKeys::F4,PaceCutTick==0);
        if(PaceMask&&Headgear.Leaving>0.)Headgear.Leaving=FMath::Max(Headgear.Leaving,.5); // it stays open until F4 shuts it, so that it can be seen
        if(PaceDown&&PaceTickNow==-120)ClockKey(PC,EKeys::Down,true); // held: the view turns down and stops at its limit
        if(Cut.View==2)
        {
            // Aimed from the ground under him, so the camera doesn't bob with his head.
            const FVector Aim=P->RiggerOrigin+FVector(0,0,PaceMask?162:PaceGear?158:94);
            const double Tall=PaceMask?36.:PaceGear?62.:216.;
            const double Way=PaceTurn?P->RiggerYaw:Heading;
            const FVector From=Aim+FRotator(4.,Way+Cut.Around,0).Vector()*270.;
            P->Eye->SetWorldLocationAndRotation(From,(Aim-From).Rotation());
            P->Eye->SetFieldOfView(FMath::RadiansToDegrees(2.*FMath::Atan(Tall*8./9./270.)));
            PC->UpdateCameraManager(0.f);
            float Glow=0.f;
            if(FParse::Value(FCommandLine::Get(),TEXT("PaceLamp="),Glow)&&Glow>0.f)
            {
                if(!PaceLamp.IsValid())
                {
                    auto* Lamp=NewObject<UPointLightComponent>(P);
                    Lamp->SetAttenuationRadius(900.f);Lamp->SetCastShadows(false);
                    Lamp->SetSourceRadius(40.f);Lamp->SetSoftSourceRadius(60.f);
                    Lamp->SetLightColor(FLinearColor(1.f,.95f,.88f));Lamp->SetIntensity(Glow);
                    Lamp->RegisterComponent();PaceLamp=Lamp;
                }
                PaceLamp->SetWorldLocation(Aim+FRotator(24.,Way+Cut.Around+28.,0).Vector()*330.);
            }
        }
        if(Rolling)
        {
            auto At=[&](const TCHAR* Bone){return Legs->GetBoneLocationByName(Bone,EBoneSpaces::ComponentSpace);};
            const FVector L=At(TEXT("foot_L")),R=At(TEXT("foot_R")),HL=At(TEXT("hand_L")),HR=At(TEXT("hand_R"));
            UE_LOG(LogTemp,Display,TEXT("PACEFILM %d frame %llu cut %d speed %.1f phase %.4f foot %.2f %.2f %.2f %.2f hand %.1f %.1f %.1f %.1f %.1f %.1f hip %.2f heading %.1f"),
                PaceTickNow,GFrameCounter,PaceCutNow,CurrentSpeed,Phase,L.Y,L.Z,R.Y,R.Z,HL.X,HL.Y,HL.Z,HR.X,HR.Y,HR.Z,
                Legs->GetBoneLocationByName(TEXT("pelvis"),EBoneSpaces::WorldSpace).Z-P->RiggerOrigin.Z,Heading);
            if(PaceTickNow%2==0)FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Pace%04d.jpg"),PaceTotal++),false,false);
            if(++PaceCutTick>=Cut.Frames){++PaceCutNow;PaceCutTick=0;}
        }
        ++PaceTickNow;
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
            FParse::Value(FCommandLine::Get(),TEXT("ClockSet="),Set);
            if(Set==TEXT("e9"))
            {
                // The e8 stills' own cameras, then more quarters still and walking, and the lens opacity.
                ClockClip=false;
                TArray<FClockShot> Pick;
                for(const auto& S:ClockList)
                    if(const int32 N=FCString::Atoi(S.Name);N<=8||N==11||N==14||N==17||(N>=30&&N<=32)||N==40)Pick.Add(S);
                auto Shot=[&](const TCHAR* Name,int32 View,double Around,double Up,double Far,double Tall,int32 Hold,int32 Walk,double Smoke)
                {
                    FClockShot S{Name,View,Around,Up,Far,Tall,0,0,L,0,Hold,Walk};S.Smoke=Smoke;Pick.Add(S);
                };
                Shot(TEXT("80_quarter25"),3,25,2,150,58,40,0,0);
                Shot(TEXT("81_quarter45"),3,45,2,150,58,40,0,0);
                Shot(TEXT("82_quarter65"),3,65,2,150,58,40,0,0);
                Shot(TEXT("83_goggles25"),3,25,0,95,17,40,0,0);
                Shot(TEXT("84_goggles45"),3,45,0,95,17,40,0,0);
                Shot(TEXT("85_goggles65"),3,65,0,95,17,40,0,0);
                Shot(TEXT("86_lens050"),3,15,0,95,17,40,0,.50);
                Shot(TEXT("87_lens055"),3,15,0,95,17,20,0,.55);
                Shot(TEXT("88_lens065"),3,15,0,95,17,20,0,.65);
                Shot(TEXT("90_walk25"),2,25,2,150,58,50,1,0);
                Shot(TEXT("91_walk45"),2,45,2,150,58,12,1,0);
                Shot(TEXT("92_walk65"),2,65,2,150,58,12,1,0);
                ClockList=MoveTemp(Pick);
            }
            else if(Set==TEXT("lens"))
            {
                ClockClip=false;ClockList.Reset();
                auto Shot=[&](const TCHAR* Name,double Around,int32 Hold,double Smoke,double Shine=0.,double Rough=0.)
                {
                    FClockShot S{Name,3,Around,0,95,17,0,0,L,0,Hold,0};S.Smoke=Smoke;S.Shine=Shine;S.Rough=Rough;ClockList.Add(S);
                };
                Shot(TEXT("s01_front_050"),0,60,.50);
                Shot(TEXT("s02_front_055"),0,30,.55);
                Shot(TEXT("s03_front_065"),0,30,.65);
                Shot(TEXT("s04_front_095_proof"),0,30,.95); // far outside the range, to prove that the switch reaches the glass
                Shot(TEXT("s11_quarter25_050"),25,40,.50);
                Shot(TEXT("s12_quarter25_055"),25,30,.55);
                Shot(TEXT("s13_quarter25_065"),25,30,.65);
                // The far lens turns into a flat bright disc at 45 degrees: the same camera with less shine and with a duller glass.
                Shot(TEXT("s21_far45_now"),45,60,0);
                Shot(TEXT("s22_far45_half_specular"),45,30,0,.125);
                Shot(TEXT("s23_far45_rough030"),45,30,0,0,.30);
                Shot(TEXT("s24_far45_both"),45,30,0,.125,.30);
                Shot(TEXT("s31_his_left45"),-45,60,0);
                Shot(TEXT("s32_his_left65"),-65,40,0);
            }
            else if(Set==TEXT("e10"))
            {
                // The closed goggle seams from both sides, one walking still, and what gives the far lens its olive colour.
                ClockClip=false;ClockList.Reset();
                auto Shot=[&](const TCHAR* Name,double Around,int32 Hold,int32 Probe,double Smoke=0.,double Shine=0.)
                {
                    FClockShot S{Name,3,Around,0,95,17,0,0,L,0,Hold,0};S.Probe=Probe;S.Smoke=Smoke;S.Shine=Shine;ClockList.Add(S);
                };
                ClockList.Add({TEXT("g01_front"),3,0,2,150,58,0,0,L,0,60,0});
                Shot(TEXT("g02_goggles_front"),0,40,0);
                Shot(TEXT("g03_his_right45"),45,40,0);
                Shot(TEXT("g04_his_right65"),65,40,0);
                Shot(TEXT("g05_his_left45"),-45,40,0);
                Shot(TEXT("g06_his_left65"),-65,40,0);
                Shot(TEXT("p00_far45_lens_on"),45,60,0,.5,.125);
                Shot(TEXT("p01_far45_lens_hidden"),45,40,1);
                Shot(TEXT("p02_far45_lens_black"),45,40,2,1.,1e-5);
                Shot(TEXT("p03_far45_no_ssr"),45,60,3);
                Shot(TEXT("p04_far45_no_reflection_environment"),45,60,4);
                Shot(TEXT("p05_far45_lens_on_again"),45,60,0);
                Shot(TEXT("p06_far45_specular0"),45,40,0,.5,1e-5);
                Shot(TEXT("p07_far45_no_translucency_volume"),45,40,5);
                Shot(TEXT("p08_far45_no_sun"),45,40,6);
                Shot(TEXT("p09_far45_no_skylight"),45,40,7);
                Shot(TEXT("p10_far45_no_point_lights"),45,40,8);
                Shot(TEXT("p11_far45_no_spot_lights"),45,40,9);
                Shot(TEXT("p12_far45_no_rect_lights"),45,40,10);
                Shot(TEXT("p13_far45_lens_on_last"),45,60,0);
                ClockList.Add({TEXT("g10_walk45"),2,45,2,150,58,0,0,L,0,50,1});
            }
            else if(Set==TEXT("e11"))
            {
                // Both goggles, then the glass's specular: the sky light in it gives the far lens its olive colour.
                ClockClip=false;ClockList.Reset();
                auto Shot=[&](const TCHAR* Name,double Around,int32 Hold,double Shine=0.)
                {
                    FClockShot S{Name,3,Around,0,95,17,0,0,L,0,Hold,0};S.Smoke=Shine>0.?.5:0.;S.Shine=Shine;ClockList.Add(S);
                };
                Shot(TEXT("g03_his_right45"),45,60);
                Shot(TEXT("g04_his_right65"),65,40);
                Shot(TEXT("g05_his_left45"),-45,40);
                Shot(TEXT("g06_his_left65"),-65,40);
                Shot(TEXT("q01_far45_specular0125"),45,60,.125);
                Shot(TEXT("q02_far45_specular006"),45,40,.06);
                Shot(TEXT("q03_far45_specular003"),45,40,.03);
                Shot(TEXT("q04_far45_specular0"),45,40,1e-5);
                Shot(TEXT("q11_front_specular0125"),0,60,.125);
                Shot(TEXT("q12_front_specular006"),0,40,.06);
                Shot(TEXT("q13_front_specular003"),0,40,.03);
                Shot(TEXT("q14_front_specular0"),0,40,1e-5);
            }
            else if(Set==TEXT("e14"))
            {
                // Curved glass at three strengths, and flat.
                ClockClip=false;ClockList.Reset();
                auto Glass=[&](const TCHAR* Name,double Around,int32 Hold,double Shine,int32 Probe=0)
                {
                    FClockShot S{Name,3,Around,0,95,17,0,0,L,0,Hold,0};S.Smoke=.5;S.Shine=Shine;S.Probe=Probe;ClockList.Add(S);
                };
                struct FView{const TCHAR* Name;double Around;};
                for(const FView& V:{FView{TEXT("front"),0},FView{TEXT("far45"),45},FView{TEXT("left25"),-25},FView{TEXT("left65"),-65}})
                {
                    static TArray<FString> Names; // ClockList keeps the pointers
                    Names.Reserve(16);
                    auto Add=[&](const TCHAR* Tag,int32 Hold,double Shine,int32 Probe=0){Names.Add(FString::Printf(TEXT("u_%s_%s"),V.Name,Tag));Glass(*Names.Last(),V.Around,Hold,Shine,Probe);};
                    Add(TEXT("dome0125"),60,.125);Add(TEXT("dome025"),40,.25);Add(TEXT("dome050"),40,.5);Add(TEXT("flat025"),40,.25,11);
                }
            }
            else if(Set==TEXT("boots"))
            {
                // The boots with the original materials and with both sides drawn: standing in the same pose, then through a run.
                ClockClip=false;ClockList.Reset();
                static TArray<FString> Names; // ClockList keeps the pointers
                Names.Reserve(32);
                auto Shot=[&](const FString& Name,double Around,int32 Hold,int32 Walk,bool Old)
                {
                    Names.Add(Name);
                    FClockShot S{*Names.Last(),Walk?2:3,Around,4,190,Walk?90.:62.,0,0,-138,0,Hold,Walk};S.OldBoots=Old;ClockList.Add(S);
                };
                for(const int32 Side:{90,-90})
                {
                    const FString Tag=Side>0?TEXT("p90"):TEXT("m90");
                    Shot(TEXT("b_stand_")+Tag+TEXT("_old"),Side,60,0,true);Shot(TEXT("b_stand_")+Tag+TEXT("_new"),Side,12,0,false);
                }
                // His left side first: later in the run a building stands between him and that camera.
                for(const int32 Side:{-90,90})
                {
                    const FString Tag=Side>0?TEXT("p90"):TEXT("m90");
                    // An odd step keeps the stills from landing on the same foot each time.
                    for(int32 I=0;I<4;++I)Shot(FString::Printf(TEXT("b_run_%s_old%d"),*Tag,I),Side,I?7:50,2,true);
                    for(int32 I=0;I<6;++I)Shot(FString::Printf(TEXT("b_run_%s_new%d"),*Tag,I),Side,7,2,false);
                }
            }
            else if(Set==TEXT("hands"))
            {
                // The first-person pair through the game's own eye and from a second camera beside it.
                ClockClip=false;ClockList.Reset();
                auto Shot=[&](const TCHAR* Name,int32 Arm,double Around,double Up,double Tall,int32 Hold,int32 Play)
                {
                    FClockShot S{Name,0,Around,Up,Arm?45.:0.,Tall,0,0,0,0,Hold,0};S.Arm=Arm;S.Play=Play;ClockList.Add(S);
                };
                Shot(TEXT("h01_eye_rest"),0,0,0,0,60,0);
                Shot(TEXT("h02_eye_reach_a"),0,0,0,0,22,1);
                Shot(TEXT("h03_eye_reach_b"),0,0,0,0,18,0);
                Shot(TEXT("h10_side_rest"),1,90,0,30,150,0);
                Shot(TEXT("h11_wrist_rest"),1,90,10,13,12,0);
                Shot(TEXT("h12_wrist_rest_inner"),1,-90,10,13,12,0);
                Shot(TEXT("h13_wrist_rest_top"),1,150,65,13,12,0);
                Shot(TEXT("h20_side_reach"),1,90,0,30,24,1);
                Shot(TEXT("h21_wrist_reach"),1,90,10,13,3,0);
                Shot(TEXT("h22_wrist_reach_inner"),1,-90,10,13,3,0);
                Shot(TEXT("h29_settle"),0,0,0,0,150,0);
                Shot(TEXT("h30_eye_seed_a"),0,0,0,0,35,2);
                Shot(TEXT("h31_seed_arm_a"),1,90,10,18,4,0);
                Shot(TEXT("h32_seed_arm_b"),1,150,45,18,8,0);
                Shot(TEXT("h33_eye_seed_b"),0,0,0,0,8,0);
                Shot(TEXT("h39_settle"),0,0,0,0,90,0);
                Shot(TEXT("h40_examine_a"),0,0,0,0,75,3);
                Shot(TEXT("h41_examine_b"),0,0,0,0,45,0);
                Shot(TEXT("h49_settle"),0,0,0,0,150,0);
                // The dash clip follows the player's own speed, so these run forward.
                auto Dash=[&](const TCHAR* Name,int32 Arm,double Around,double Up,double Tall,int32 Hold)
                {
                    Shot(Name,Arm,Around,Up,Tall,Hold,0);ClockList.Last().Walk=2;
                };
                Dash(TEXT("h50_eye_dash_a"),0,0,0,0,45);
                Dash(TEXT("h51_side_dash_a"),1,90,0,30,5);
                Dash(TEXT("h52_side_dash_b"),1,90,0,30,8);
                Dash(TEXT("h53_wrist_dash"),1,90,10,13,5);
                Dash(TEXT("h54_eye_dash_b"),0,0,0,0,8);
            }
            else if(Set==TEXT("look"))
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
        if(PaceFilm()){RecordPace(P,PC);return;}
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
        BootSides(!S.OldBoots);
        if(S.Reach>0&&ClockTick<2)ClockKey(PC,EKeys::F3,ClockTick==0);
        if(S.Play&&ClockTick<2)ClockKey(PC,S.Play==1?EKeys::F3:S.Play==2?EKeys::H:EKeys::F7,ClockTick==0);
        ClockLens(FVector(S.Smoke,S.Shine,S.Rough));
        ClockProbe(S.Probe);
        const auto* Pair=S.Arm&&Cuffs.IsValid()?Cast<UPoseableMeshComponent>(Cuffs->GetAttachParent()):nullptr;
        if(Pair)
        {
            // The pair hangs on the player's eye, so a second camera looks at it.
            if(!ClockEye.IsValid())
            {
                ClockEye=P->GetWorld()->SpawnActor<ACameraActor>();
                ClockEye->GetCameraComponent()->bConstrainAspectRatio=false;
                ClockEye->GetCameraComponent()->PostProcessSettings=P->Eye->PostProcessSettings;
                ClockEye->GetCameraComponent()->PostProcessBlendWeight=P->Eye->PostProcessBlendWeight;
            }
            const FVector Wrist=const_cast<UPoseableMeshComponent*>(Pair)->GetBoneLocationByName(S.Arm>0?TEXT("hand_R"):TEXT("hand_L"),EBoneSpaces::WorldSpace);
            const FVector From=Wrist+FRotator(S.Up,P->Eye->GetComponentRotation().Yaw+S.Around,0).Vector()*S.Distance;
            ClockEye->SetActorLocationAndRotation(From,(Wrist-From).Rotation());
            ClockEye->GetCameraComponent()->SetFieldOfView(FMath::RadiansToDegrees(2.*FMath::Atan(S.Height*8./9./S.Distance)));
            if(PC->GetViewTarget()!=ClockEye.Get())PC->SetViewTarget(ClockEye.Get());
            PC->UpdateCameraManager(0.f);
        }
        else if(PC->GetViewTarget()!=P)PC->SetViewTarget(P);
        FVector Joint=Legs->GetBoneLocationByName(TEXT("head"),EBoneSpaces::WorldSpace);
        if(FMath::Abs(S.Reach)==1)
        {
            // Aim at the raised hand, a little past the wrist, so the forearm's end and all fingers are in frame.
            const TCHAR* Side=Legs->GetBoneLocationByName(TEXT("hand_L"),EBoneSpaces::WorldSpace).Z>Legs->GetBoneLocationByName(TEXT("hand_R"),EBoneSpaces::WorldSpace).Z?TEXT("L"):TEXT("R");
            const FVector Wrist=Legs->GetBoneLocationByName(FName(FString(TEXT("hand_"))+Side),EBoneSpaces::WorldSpace);
            const FVector Elbow=Legs->GetBoneLocationByName(Legs->GetParentBone(FName(FString(TEXT("hand_"))+Side)),EBoneSpaces::WorldSpace);
            Joint=Wrist+(Wrist-Elbow).GetSafeNormal()*7.;
        }
        double Range=S.Arm?0.:S.Distance;
        if(S.Lod>1&&!Range&&!S.Arm)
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
        if(P->RiggerView==0&&Cuffs.IsValid())
            if(const auto* Hands=Cast<UPoseableMeshComponent>(Cuffs->GetAttachParent()))
            {
                ClockWrists(const_cast<UPoseableMeshComponent*>(Hands),S.Name);
                const auto* View=PC->PlayerCameraManager.Get();
                const FTransform Near=FTransform(View->GetCameraRotation(),View->GetCameraLocation()).GetRelativeTransform(P->Eye->GetComponentTransform());
                UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT camera %s from the eye %s turned %s fov %.1f"),S.Name,*Near.GetLocation().ToString(),*Near.Rotator().ToString(),View->GetFOVAngle());
                UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT hands %s drawn with %s, sleeve %s"),*GetNameSafe(Hands->GetSkinnedAsset()),*GetNameSafe(Hands->GetMaterial(0)),*GetNameSafe(Cuffs->GetSkinnedAsset()));
            }
        UE_LOG(LogTemp,Display,TEXT("CLOCKSHOT %s view %d range %.0f yaw %.2f nod %.2f helmet %d lod %d body lod %d hood %d face %d move %.2f radius %.1f screen %.4f"),
            S.Name,P->RiggerView,Range,Leather.Yaw,Leather.Nod,int(ClockHelmet.IsValid()&&ClockHelmet->IsVisible()),Lod(ClockHelmet.Get()),Lod(Legs.Get()),
            int(Layers[8]->IsVisible()),int(Portrait->IsVisible()),Move,ClockHelmet.IsValid()?ClockHelmet->Bounds.SphereRadius:0.,ClockHelmet.IsValid()?2.*FMath::Sqrt(ClockHelmet->MaxDistanceFactor):0.);
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/(FString(S.Name)+TEXT(".png")),true,false);
        ++ClockAt;ClockTick=0;
    }

    int InspectKind=-1;
    bool CutAway=false;
    double Spin=0.,Tilt=0.,Zoom=1.;
    double HoldDetail[4]{};
    double NextMap[4]{};
    // The housing's three 4096 maps, one size of one map at a time. Asking for all of them at once probably causes the long render frames after a load.
    // A map that is complete is held; the next one waits until the one before it has arrived.
    void StepMaps(FService& J)
    {
        const double Now=FPlatformTime::Seconds();
        if(Now<NextMap[J.Kind] || !J.Body->GetMaterial(0))return;
        NextMap[J.Kind]=Now+.1;
        static const bool Clocks=FParse::Param(FCommandLine::Get(),TEXT("PlaySpeed"));
        TArray<UTexture*> Used;
        J.Body->GetMaterial(0)->GetUsedTextures(Used);
        for(auto* Tex:Used)if(auto* Map=Cast<UTexture2D>(Tex))
        {
            if(!Map->IsStreamable())continue;
            if(Map->HasPendingInitOrStreaming())return;
            if(Map->IsFullyStreamedIn()){Map->SetForceMipLevelsToBeResident(7.f);continue;}
            const int32 Have=Map->GetNumResidentMips();
            Map->StreamIn(FMath::Min(Have+1,Map->GetNumMips()),true);
            if(Clocks)UE_LOG(LogTemp,Display,TEXT("PLAYSPEED map clock %.3f %s has %d of %d"),Now,*Map->GetName(),Have,Map->GetNumMips());
            return;
        }
        NextMap[J.Kind]=Now+2.;
    }
    FBrick Alcove;
    static double Span(int K)
    {
        constexpr double Widths[]={220.,63.,124.4,86.};
        return Widths[K];
    }
    void AdvanceTrain(FService& J,double Dt,double Motion)
    {
        const bool Bench=InspectKind==J.Kind;
        bool Close=Bench || (J.Position-(Floor<0?Here:In)).Size()<(J.Drive.Detailed?20.:16.);
#if !UE_BUILD_SHIPPING
        if(ServiceTest){Close=true;if(Dt==0.)Dt=1./30.;}
#endif
        auto& T=J.Drive;
        T.Motor(J.Kind,FMath::Min(.25,Dt),J.Work,Motion);
        if(Close && !T.Failed && T.Links.IsEmpty())
        {
            // A machine the player walks up to comes in over several frames. Its plain body stays until then. -NoSpreadMachine: at once.
            static const bool Spread=!FParse::Param(FCommandLine::Get(),TEXT("NoSpreadMachine"));
            bool AtOnce=!Spread || Bench;
#if !UE_BUILD_SHIPPING
            AtOnce|=ServiceTest;
#endif
            if(!T.Read(Pawn,J.Body,J.Kind,J.Body->GetMaterial(0),AtOnce))
            {
                T.Release();T.Failed=true;
                UE_LOG(LogTemp,Error,TEXT("VEY movement read failed %d"),J.Kind);
            }
        }
        // Begin a little before the machine loads and bring its maps in step by step. -NoStepMachineTextures: all at once when it loads.
        static const bool Step=!FParse::Param(FCommandLine::Get(),TEXT("NoStepMachineTextures")) && !FParse::Param(FCommandLine::Get(),TEXT("NoMachineTextures"));
        if(Step && !Bench && (Close || (J.Position-(Floor<0?Here:In)).Size()<24.))StepMaps(J);
        HoldDetail[J.Kind]-=Dt;
        if(Close && T.Links.Num() && (!T.Detailed || HoldDetail[J.Kind]<=0.))
        {
            // Procedural links have no baked UV density. Keep the three housing
            // maps resident when animated, then let the streamer reclaim them.
            // -NoMachineTextures: only to find out whether this request causes the long render frames just after a load.
            static const bool Keep=!FParse::Param(FCommandLine::Get(),TEXT("NoMachineTextures"));
            if(Keep && (!Step || Bench))J.Body->PrestreamTextures(12.f,false);
            HoldDetail[J.Kind]=6.;
        }
        T.Pose(Close,Bench && CutAway);
        J.Body->SetVisibility(Bench || !T.Detailed,false);
    }
    void CloseBench()
    {
        if(InspectKind<0)return;
        auto& J=Jobs[InspectKind];
        for(auto& L:J.Drive.Links)
            L.Mesh->AttachToComponent(J.Body,FAttachmentTransformRules::KeepRelativeTransform);
        InspectKind=-1;CutAway=false;
        AdvanceTrain(J,0.,0.);
        Alcove.Retire();Alcove=FBrick();
    }
    bool OpenBench(int K)
    {
        if(K<0 || K>3 || !Jobs[K].Active)return false;
        CloseBench();
        InspectKind=K;
        auto& J=Jobs[K];
        AdvanceTrain(J,0.,0.);
        if(!J.Drive.Detailed){InspectKind=-1;return false;}
        J.Body->PrestreamTextures(16.f,false);
        Spin=K==1?29.:K==0?9.:0.;Tilt=K==1?12.:9.;Zoom=1.;
        const double S=Span(K)*.01;
        FPen Pen(Alcove);
        Pen.Box(0,0,-.063,320,320,.12,0x1D2022);
        Pen.Finish(Pawn,V::ZeroVector);
        Alcove.Mesh->SetRelativeLocation(Anchor+Z(0.,0.,36000.));
        for(auto& L:J.Drive.Links)
            L.Mesh->AttachToComponent(Alcove.Mesh,FAttachmentTransformRules::KeepRelativeTransform);
        auto Lamp=[&](Z Pos,FLinearColor Colour,double Strength)
        {
            auto* L=NewObject<UPointLightComponent>(Pawn);
            L->SetupAttachment(Alcove.Mesh);L->SetRelativeLocation(Pos*(100.*S));
            L->SetCastShadows(false);L->SetLightColor(Colour);
            L->SetSourceRadius(43.*S);L->SetAttenuationRadius(400.*S);
            L->SetIntensityUnits(ELightUnits::Candelas);L->SetIntensity(Strength*S*S);
            L->RegisterComponent();Alcove.BounceLights.Add(L);
        };
        Lamp(Z(-1.,-.87,1.81),FLinearColor(1.f,.96f,.91f),8.4);
        Lamp(Z(-1.25,1.32,.85),FLinearColor(.82f,.90f,1.f),5.2);
        Lamp(Z(.75,.68,1.4),FLinearColor(1.f,.82f,.65f),5.6);
        return true;
    }
    void BenchView(Z& At,FRotator& Angle,float& Lens)const
    {
        const auto& T=Jobs[InspectKind].Drive;
        constexpr double Heights[]={110.,19.,62.2,35.2};
        const Z Focus=Alcove.Mesh->GetComponentLocation()+(CutAway?T.Centre:Z(0,0,Heights[InspectKind]));
        const double Distance=CutAway?T.Radius*9.55:Span(InspectKind)*(InspectKind==1?4.55:InspectKind==3?4.47:4.9);
        Lens=26.f*Zoom;
        Angle=FRotator(-Tilt,-Spin,0);
        At=Focus-Angle.Vector()*Distance;
    }
#if !UE_BUILD_SHIPPING
    const bool WorksFilm=FParse::Param(FCommandLine::Get(),TEXT("WorksFilm"));
    const bool WorksTest=WorksFilm || FParse::Param(FCommandLine::Get(),TEXT("WorksCheck"));
    int WorksFrame=0;
    void TestWorks()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        const int Warm=WorksFilm?45:42,Len=WorksFilm?90:1;
        const int Cut=WorksFrame/(Warm+Len),K=Cut/2,F=WorksFrame%(Warm+Len);
        ++WorksFrame;
        if(Cut==8)
        {
            CloseBench();
            UE_LOG(LogTemp,Display,TEXT("VEY bench complete"));
            FPlatformMisc::RequestExit(false);return;
        }
        if(!F)
        {
            if(Cut%2==0)
            {
                CloseBench();
                if(K==3){if(ServiceDescent(101))ServiceDescent(102);}
                else {HallView(0,0);UpdateServices(0.);}
                OpenBench(K);
            }
            else {CutAway=true;Spin=0.;Tilt=10.;}
        }
        if(InspectKind!=K)
        {
            UE_LOG(LogTemp,Error,TEXT("VEY bench unavailable %d"),K);
            FPlatformMisc::RequestExit(false);return;
        }
        const double U=FMath::Max(0.,(F-Warm)/89.);
        if(WorksFilm && F>=Warm)Spin+=CutAway?.24:K==0?.23:K==1?.21:.39;
        auto& T=Jobs[K].Drive;
        T.Motor(K,1./30.,.86+.14*FMath::Cos(U*UE_TWO_PI),.51);
        T.Pose(true,CutAway);
        if(F==Warm)
        {
            int Active=0;
            for(auto& L:T.Links)if(L.Mesh->IsVisible() && !L.Track.IsEmpty())++Active;
            UE_LOG(LogTemp,Display,TEXT("VEY bench cut %d moving=%d speed=%.4f"),Cut,Active,T.Velocity);
        }
        if(F>=Warm)FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/
            FString::Printf(TEXT("Foundry%04d.png"),Cut*Len+F-Warm),true,false);
    }
#endif

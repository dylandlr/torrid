    Z CopperEye()const{return Anchor+Z(Floor>=0?In:Here-Shift,Floor>=0?1.52:Ground+1.52)*100.;}
    void TickCopper(double Dt)
    {
        const Z EyeAt=CopperEye();
        auto Step=[&](FBrick& B){
            for(auto& D:B.Copper)D.Tick(Dt,Z::DistSquared(D.Body->GetComponentLocation(),EyeAt)<1440000.);
        };
        if(Floor>=0)Step(Suite);
        else for(auto& Pair:Blocks)Step(Pair.Value);
    }
    FCopperFixture* NearCopper()
    {
        if(Cab || Watch || MapOpen || HoldLift || Deliberate || InspectKind>=0)return nullptr;
        const Z At=CopperEye();
        FCopperFixture* Chosen=nullptr;
        double Range=196.;
        auto Find=[&](FBrick& B){
            for(auto& D:B.Copper)if(D.Code!=TEXT("Ornament"))
            {
                const Z Delta=D.Body->Bounds.Origin-At;
                if(Delta.Size()<Range && Z::DotProduct(Delta.GetSafeNormal(),Look.Vector())>.54 &&
                   Z::DotProduct(Delta,D.Body->GetForwardVector())>10.)
                {Chosen=&D;Range=Delta.Size();}
            }
        };
        if(Floor>=0)Find(Suite);
        else for(auto& Pair:Blocks)Find(Pair.Value);
        return Chosen;
    }
    void Operate(FCopperFixture& D)
    {
        if(D.Cycle<2.42)return;
        D.Cycle=0.;
        const Z Mouth=D.Body->Bounds.Origin;
        if(!Pawn->Sound->Shot(D.Flow?TEXT("OB_Tap"):TEXT("OB_Coin"),&Mouth))Pawn->Sound->CueAt(D.Flow?TEXT("PortPiston"):TEXT("Lift"),Mouth);
        Notice=D.Flow?TEXT("Cistern water     /     Cool and clear"):TEXT("Till balanced     /     No shortage");
        NoticeTime=2.36;
    }
#if !UE_BUILD_SHIPPING
    const bool CopperTest=FParse::Param(FCommandLine::Get(),TEXT("CopperCheck"));
    const bool CopperFilm=FParse::Param(FCommandLine::Get(),TEXT("CopperFilm"));
    int CopperFrame=0;
    void CopperSurvey()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        auto Fail=[](const TCHAR* Why){UE_LOG(LogTemp,Error,TEXT("VEY Copper fail %s"),Why);FPlatformMisc::RequestExit(false);};
        const int Frames=CopperFilm?72:1, Warm=38,Period=Warm+Frames;
        const int Shot=CopperFrame/Period,Frame=CopperFrame++%Period;
        const double T=CopperFilm?FMath::Max(0.,double(Frame-Warm)/71.):.5;
        if(Shot==6)
        {
            UE_LOG(LogTemp,Display,TEXT("VEY Copper passed 6 views"));
            FPlatformMisc::RequestExit(false);return;
        }
        const bool Driving=Shot==5,Shop=Shot==3 || Shot==4;
        if(!Frame)
        {
            if(!HallView(Shop || Driving?0:Shot==1?3:6,0)){Fail(TEXT("stop"));return;}
            if(Shop)Visit(6);
            if(Driving && !CoachCall()){Fail(TEXT("taxi"));return;}
            UpdateServices(0.);
        }
        const double Dt=1./24.;
        FTransform Root;
        Z From,Focus;
        if(Driving)
        {
            if(CopperFilm && Frame>=Warm)Motor(Dt,.44,0.,false);
            CoachPose();
            Root=Coach.Root->GetComponentTransform();
            From=Z(1,0,0).RotateAngleAxis(38.+T*29.,Z::UpVector)*738.+Z(0,0,222.);
            Focus=Z(0.,0.,110.);ReviewFov=45.f;
        }
        else
        {
            FCopperFixture *Target=nullptr,*Tap=nullptr;
            auto Locate=[&](FBrick& B)
            {
                for(auto& D:B.Copper)
                {
                    if(D.Flow)Tap=&D;
                    if(D.Code==(Shop?TEXT("Registry"):Shot==2?TEXT("Font"):TEXT("Ornament")))Target=&D;
                }
            };
            if(Shop)Locate(Suite);else for(auto& Pair:Blocks)Locate(Pair.Value);
            if(!Target || (!Shop && !Tap)){Fail(TEXT("placement"));return;}
            Root=Target->Body->GetComponentTransform();
            Root.SetScale3D(Z::OneVector);
            if(!Frame)
            {
                Target->Body->PrestreamTextures(12.f,false);
                if(Tap)Tap->Body->PrestreamTextures(12.f,false);
            }
            if(Frame==Warm-(CopperFilm?0:23) && (Shot==2 || Shot==4))
            {
                // Approach from the pavement or aisle. Use the live facing and collision checks.
                const V OldHere=Here,OldIn=In;
                const FRotator OldLook=Look;
                bool Reached=false;
                for(double Offset:{0.,-26.,26.,-49.,49.})for(double Distance:{122.,103.,139.,88.})
                {
                    const V Q=V(Root.TransformPosition(Z(-Distance,Offset,0))-Anchor)*.01+(Shop?V::ZeroVector:Shift);
                    if(Reached || !Allowed(Q,Shop))continue;
                    if(Shop)In=Q;else Here=Q;
                    Look=(Target->Body->Bounds.Origin-CopperEye()).Rotation();
                    if(NearCopper()!=Target)continue;
                    Operate(*Target);
                    Reached=Target->Cycle==0.;
                }
                Here=OldHere;In=OldIn;Look=OldLook;
                if(!Reached){Fail(TEXT("customer access"));return;}
                UE_LOG(LogTemp,Display,TEXT("VEY Copper access %s"),*Target->Code);
            }
            if(Shot==0)
            {
                Focus=(Root.InverseTransformPosition(Tap->Body->GetComponentLocation())+Z(0,0,83.))*.5+Z(0.,0.,.5*Target->Body->Bounds.BoxExtent.Z);
                From=Focus+Z(-274.,-68.+T*129.,42.);ReviewFov=82.f;
            }
            else if(Shot==1)
            {
                Focus=Z(0,0,Target->Body->Bounds.BoxExtent.Z);
                From=Focus+Z(-215.,-48.+T*83.,18.);
                ReviewFov=FMath::RadiansToDegrees(2.*FMath::Atan(Focus.Z*2.18/215.));
            }
            else if(Shot==2)
            {
                Focus=Z(-7.,0,81.);
                From=Z(-221.,-44.+T*70.,112.-T*19.);ReviewFov=79.f;
            }
            else if(Shot==3)
            {
                Focus=Z(0,0,30.);From=Z(-205.,-61.+T*111.,74.);ReviewFov=76.f;
            }
            else
            {
                Focus=Z(-5.,0,22.);
                From=Z(-121.,42.-T*50.,72.);ReviewFov=59.f;
            }
        }
        TickCopper(Dt);
        ReviewEye=Root.TransformPosition(From);
        ReviewAim=(Root.TransformPosition(Focus)-ReviewEye).Rotation();
        if(Frame>=Warm)
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/
               FString::Printf(TEXT("Copper%04d.png"),Shot*Frames+Frame-Warm),true,false);
    }
#endif

    FService Jobs[4];
    int JobsFloor=-99,Guide=-1;
    V JobsAt=V::ZeroVector;
    double NoticeTime=0.;
    FString Notice;
    uint32 Signed=0;
    static const TCHAR* Machine(int K)
    {
        constexpr const TCHAR* Names[]={TEXT("Rain heron"),TEXT("Brass gleaner"),TEXT("Parcel owl"),TEXT("Sluice mole")};
        return Names[K];
    }
    void ClearServices()
    {
        CloseBench();
        Watch=false;
        for(auto& J:Jobs)
        {
            if(J.Active && J.Kind<3 && J.Person>=0)Paths[J.Person].Key=Paths[J.Person].Value=V::ZeroVector;
            if(Pawn->Physics)Pawn->Physics->Unbind(J.Rig);
            J.Drive.Release();
            J.Chassis.Clear();
            if(J.Bounce)J.Bounce->DestroyComponent();
            if(J.Body)J.Body->DestroyComponent();
            if(J.Pipe)J.Pipe->DestroyComponent();
            if(J.Float)J.Float->DestroyComponent();
            if(J.Root)J.Root->DestroyComponent();
            J=FService();
        }
        JobsFloor=-99;Guide=-1;NoticeTime=0.;
    }
    void NewService(FService& J)
    {
        constexpr const TCHAR* Codes[]={TEXT("Dew"),TEXT("Sweep"),TEXT("Porter"),TEXT("Mole")};
        const int K=J.Kind;
        const TCHAR* Id=Codes[K];
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Service/SM_Vey_%s.SM_Vey_%s"),Id,Id));
        if(!Mesh){UE_LOG(LogTemp,Error,TEXT("VEY service missing %s"),Id);J.Active=false;return;}
        J.Root=NewObject<USceneComponent>(Pawn);
        J.Root->SetMobility(EComponentMobility::Movable);
        J.Root->SetupAttachment(Pawn->GetRootComponent());
        J.Root->RegisterComponent();
        J.Body=NewObject<UStaticMeshComponent>(Pawn);
        J.Body->SetMobility(EComponentMobility::Movable);
        J.Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        J.Body->SetCanEverAffectNavigation(false);
        J.Body->SetupAttachment(J.Root);
        J.Body->SetStaticMesh(Mesh);
        auto* Paint=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Foundry/M_Foundry_%s.M_Foundry_%s"),Id,Id));
        if(Paint)J.Body->SetMaterial(0,Paint);
        J.Body->RegisterComponent();
        if(K!=1)
        {
            // Diffuse bounce off the white collector and the enamel lens.
            J.Bounce=NewObject<UPointLightComponent>(Pawn);
            J.Bounce->SetupAttachment(J.Root);
            J.Bounce->SetRelativeLocation(K==0?Z(145.,-82.,182.):K==3?Z(67.,45.,132.):Z(87.,-54.,185.));
            J.Bounce->SetCastShadows(false);
            J.Bounce->SetIntensityUnits(ELightUnits::Candelas);
            J.Bounce->SetIntensity(K==0?13.f:K==2?6.2f:3.1f);
            J.Bounce->SetLightColor(FLinearColor(.85f,.93f,1.f));
            J.Bounce->SetAttenuationRadius(K==0?330.f:K==2?269.f:194.f);
            J.Bounce->SetSourceRadius(K==0?78.f:K==2?54.f:27.f);
            J.Bounce->RegisterComponent();
        }
        J.Chassis.Build(K,Pawn,J.Root);
        if(J.Bounce && VeyStreets())
        {
            // Houses now stand right behind the machines. This light is for the casting, so it must not burn a spot on a wall.
            J.Bounce->SetLightingChannels(false,true,false);
            TArray<USceneComponent*> Castings;J.Root->GetChildrenComponents(true,Castings);
            for(USceneComponent* Casting:Castings)if(auto* Lit=Cast<UPrimitiveComponent>(Casting))Lit->SetLightingChannels(true,true,false);
        }
        // Opt the casting into the rig physics: the body rocks on its underframe,
        // the boiler vents and bursts, steam leaves the ports in the profile.
        if(Pawn->Physics)J.Rig=Pawn->Physics->Bind(FString::Printf(TEXT("SM_Vey_%s"),Id),J.Root,J.Body);
        J.LastRun=0.;
        constexpr double Seconds[]={14.,17.,19.,21.};
        J.Period=Seconds[K];
        J.Time=(.06+.161*K)*J.Period;
        if(!K)
        {
            // A gravity line beneath the bird runs to the resident's water gauge.
            const double Fall=J.RoofZ-Height(J.B)-.14;
            const Z Tap(Dot(J.B-J.Roof,J.Face),Dot(J.B-J.Roof,Left(J.Face)),.84-Fall);
            FBrick Plinth;FPen Pen(Plinth);
            // Twin cantilevers bear the weight on the outer wall, clearing
            // the shallow fascia on the narrow Old Chimes shopfronts.
            for(double Side:{-.34,.34})
            {
                Pen.Beam({-1.30,Side,.036},{.28,Side,.036},.079,0x462D1E);
                Pen.Beam({-1.30,Side,.44},{-.72,Side,.036},.052,0x895F32);
                Pen.Box(-1.27,Side,.24,.11,.15,.56,0x2D393E,1);
            }
            const Z Bend(.21,0.,Tap.Z+.32);
            Pen.Beam({.21,0.,0.},Bend,.056,0x885137);
            Pen.Beam(Bend,Tap+Z(0,0,.32),.055,0xB6763E);
            Pen.Beam(Tap+Z(0,0,.32),Tap,.063,0xB6763E);
            for(double D:{.3,.8,1.6,2.})Pen.Box(.21,0.,-D,.086,.086,.069,0xE2B361,1);
            for(double D:{-.76,-.40})Pen.Box(Tap.X,Tap.Y,Tap.Z+D,.34,.34,.055,0x352822,1);
            for(double S:{-.14,.14})Pen.Box(Tap.X,Tap.Y+S,Tap.Z-.58,.19,.04,.32,0xAF7139,1);
            Pen.Finish(Pawn,V::ZeroVector);
            J.Pipe=Plinth.Mesh;J.Pipe->AttachToComponent(J.Root,FAttachmentTransformRules::SnapToTargetIncludingScale);
            FBrick Valve;FPen Dial(Valve);
            Dial.Box(Tap.X,Tap.Y,Tap.Z-.692,.272,.247,.074,0x4DCEBD,1,.26);
            Dial.Box(Tap.X,Tap.Y,Tap.Z-.528,.017,.023,.32,0xD4FFFF,1,.09);
            Dial.Finish(Pawn,V::ZeroVector);
            J.Float=Valve.Mesh;J.Float->AttachToComponent(J.Root,FAttachmentTransformRules::SnapToTargetIncludingScale);
            // Condensate drips from the mouth of the gravity line onto the gauge.
            if(Pawn->Physics && J.Rig>=0)
            {
                TideRig::FPort Drip;
                Drip.Kind=TideRig::FPort::Drip;Drip.At=Tap+Z(0.,0.,.02);Drip.Dir=-Z::UpVector;
                Drip.Rate=1.1;Drip.Size=.01;Drip.Speed=.1;Drip.Life=1.2;Drip.Spread=.1;
                Pawn->Physics->AddPort(J.Rig,Drip);
            }
        }
        UE_LOG(LogTemp,Display,TEXT("VEY service %s person %d floor %d range %.1f"),Id,J.Person,Floor,(J.B-(Floor<0?Here:In)).Size());
    }
    void UpdateServices(double Dt)
    {
        if(JobsFloor!=Floor || (Floor<0 && (JobsAt-Here).SizeSquared()>48.*48. &&
           (Guide<0 || !Jobs[Guide].Active || (Jobs[Guide].B-Here).SizeSquared()>96.*96.)))
        {
            ClearServices();JobsFloor=Floor;JobsAt=Here;
            AssignJobs();
            for(auto& J:Jobs)if(J.Active)NewService(J);
        }
        NoticeTime-=Dt;
        for(auto& J:Jobs)if(J.Active)
        {
            const int K=J.Kind;
            const double Old=FMath::Fmod(J.Time,J.Period)/J.Period;
            J.Time+=Dt*(J.Priority && (Old<.33 || Old>.65)?1.38:1.);
            const double P=FMath::Fmod(J.Time,J.Period)/J.Period;
            const double U=FMath::SmoothStep(0.,.33,P),Back=FMath::SmoothStep(.65,1.,P);
            J.Work=FMath::SmoothStep(.33,.418,P)*(1.-FMath::SmoothStep(.561,.65,P));
            J.Position=J.A+(J.B-J.A)*(U-Back);
            const double Trip=(J.B-J.A).Size();
            const double Run=Trip*(U+Back+2.*FMath::FloorToDouble(J.Time/J.Period));
            const double Turn=FMath::SmoothStep(.603,.697,P)-FMath::SmoothStep(.953,1.047,P)+(P<.047?1.-FMath::SmoothStep(-.047,.047,P):0.);
            const V Axis=K==3?(J.B-J.A).GetSafeNormal():J.Face;
            const double Aim=Z(Axis,0).Rotation().Yaw;
            const double Steer=FMath::FindDeltaAngleDegrees(Aim,Z(J.Face,0).Rotation().Yaw);
            const double Yaw=K?Aim+Steer*J.Work+180.*Turn:Aim;
            const Z Location=Floor>=0?Z(J.Position,0.):K?Z(J.Position-Shift,Height(J.Position)+.14):Z(J.Roof-Shift,J.RoofZ);
            J.Root->SetRelativeLocationAndRotation(Anchor+Location*100.,FRotator(0,Yaw,0));
            constexpr double Rise[]={35.,19.,31.,24.},Bow[]={2.,5.,4.,1.};
            const double Vibration=FMath::Sin(J.Time*4.+K)*.53;
            // The mount's sway rides on this one pose: the gear train hangs off
            // the body, so a second write would move every link twice a frame.
            FQuat SwayQ=FQuat::Identity;double SwayCm=0.;
            if(Pawn->Physics && J.Rig>=0)Pawn->Physics->Sway(J.Rig,SwayQ,SwayCm);
            J.Body->SetRelativeLocationAndRotation(Z(0,0,Rise[K]+Vibration+SwayCm),SwayQ*FRotator(Bow[K]*J.Work,180.,Vibration*.72).Quaternion());
            J.Chassis.Pose(J.Time,J.Work,Run);
            AdvanceTrain(J,Dt,(P>.05 && P<.28) || (P>.7 && P<.95)?1.:0.);
            if(Pawn->Physics && J.Rig>=0)
            {
                // The pose above is the rest the mount rocks about. Travel speed
                // comes from the distance the wheels rolled, the crank from the gear train.
                TideRig::FDrive D;
                D.Work=J.Work;
                D.Motion=Dt>1.e-4?(Run-J.LastRun)/Dt:0.;
                D.Crank=J.Drive.Phase;
                D.Near=J.Drive.Detailed;
                Pawn->Physics->Drive(J.Rig,D);
            }
            J.LastRun=Run;
            if(J.Float)J.Float->SetRelativeLocation(Z(0,0,J.Work*22.));
            if(Old<.34 && P>=.34 && ((Floor<0?Here:In)-J.B).Size()<7.)
            {
                constexpr const TCHAR* Sounds[]={TEXT("WorksDew"),TEXT("WorksSweep"),TEXT("WorksPorter"),TEXT("WorksMole")};
                Pawn->Sound->CueOn(Sounds[K],J.Body);
            }
            if(J.Priority && Old<.47 && P>=.47)
            {
                J.Priority=false;Signed|=1u<<K;
                constexpr const TCHAR* Receipts[]={TEXT("Osric stoppers the first clean flask. The rest goes to the night ward."),
                    TEXT("Corin takes the recovered teeth. Enough for two more pumps."),
                    TEXT("Ludo signs for the cold box. The clinic gets its ice before noon."),
                    TEXT("The inspection lamp finds chalk around a false joint. Follow the pipe to the ration cache.")};
                Notice=Receipts[K];NoticeTime=6.;
            }
        }
    }
    int InReach()const
    {
        for(const auto& J:Jobs)if(J.Active && ((Floor<0?Here:In)-J.Position).SizeSquared()<2.65*2.65)return J.Kind;
        return -1;
    }
    void RequestService(int K)
    {
        auto& J=Jobs[K];
        if(J.Priority)return;
        J.Priority=true;Guide=K;
        constexpr const TCHAR* Orders[]={TEXT("Flush the salt from the condenser"),TEXT("Sort the pump teeth from the sweepings"),
            TEXT("Mark the clinic parcel urgent"),TEXT("Test the bypass for leaks")};
        Notice=Orders[K];NoticeTime=3.;
        Pawn->Sound->CueOn(TEXT("Lift"),J.Body);
    }
    FString Directions()const
    {
        if(Guide<0 || !Jobs[Guide].Active)return FString();
        const auto& J=Jobs[Guide];
        const V D=J.Position-(Floor<0?Here:In);
        const double Angle=FMath::FindDeltaAngleDegrees(Look.Yaw,Z(D,0).Rotation().Yaw);
        const TCHAR* Way=FMath::Abs(Angle)<16.?TEXT("ahead"):FMath::Abs(Angle)>144.?TEXT("behind"):Angle<0.?TEXT("left"):TEXT("right");
        return FString::Printf(TEXT("%s    %.0f m    %s"),Machine(Guide),D.Size(),Way);
    }

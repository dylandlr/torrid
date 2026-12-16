// Development gallery. A separate street above the city, on the existing sky and light rig.
    const bool ExchangeProof=FParse::Param(FCommandLine::Get(),TEXT("ExchangeCheck"));
    const bool ExchangeVisit=FParse::Param(FCommandLine::Get(),TEXT("ExchangeVisit"));
    const bool ExchangeFilm=FParse::Param(FCommandLine::Get(),TEXT("ExchangeFilm"));
    const Z ExchangeBase=Anchor+Z(0.,0.,10000.);
    int ExShot=0,ExAge=0,ExNumber=0;
    double ExClock=0.;
    USkeletalMeshComponent* ExActors[2]={};
    bool TrackSef=true,SlowWalk=false;
    int ExLayer=0;
    double ExPeriod[2]={},ExSpeed[2]={};
    TMap<FString,double> Strides;
    bool ExchangeSet()
    {
        TArray<FString> Lines;
        if(!FFileHelper::LoadFileToStringArray(Lines,*(FPaths::ProjectContentDir()/TEXT("Models/Exchange.txt"))))return false;
        for(const auto& Line:Lines)
        {
            TArray<FString> Fields;
            if(Line.ParseIntoArrayWS(Fields)!=6)return false;
            auto* Shape=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Exchange/SM_EX_%s.SM_EX_%s"),*Fields[0],*Fields[0]));
            if(!Shape)return false;
            auto* C=NewObject<UStaticMeshComponent>(Pawn);
            const Z Offset(FCString::Atof(*Fields[1]),-FCString::Atof(*Fields[2]),0.);
            C->SetupAttachment(Pawn->GetRootComponent());
            C->SetRelativeLocation(ExchangeBase+Offset);
            C->SetStaticMesh(Shape);
            C->SetCanEverAffectNavigation(false);
            C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            C->RegisterComponent();
            C->PrestreamTextures(45.f,false);
            for(int i=0;i<FCString::Atoi(*Fields[5]);++i)
            {
                auto* L=NewObject<UPointLightComponent>(Pawn);
                L->SetupAttachment(C);
                L->SetRelativeLocation(Z(.5*FCString::Atof(*Fields[3]),-.32*FCString::Atof(*Fields[4]),240.+350.*i));
                L->SetIntensityUnits(ELightUnits::Candelas);
                L->SetIntensity(53.);L->SetLightColor(FLinearColor(1.,.71,.47));
                L->SetCastShadows(false);L->SetSourceRadius(43.);L->SetAttenuationRadius(565.);
                L->RegisterComponent();
            }
            UE_LOG(LogTemp,Display,TEXT("EXCHANGE asset %s slots %d"),*Fields[0],C->GetNumMaterials());
        }
        for(int i=0;i<2;++i)
        {
            const TCHAR* Name=i?TEXT("Mara"):TEXT("Sef");
            auto* Body=LoadObject<USkeletalMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Motion/Editions/Gait/SK_EX_%s.SK_EX_%s"),Name,Name));
            if(!Body)return false;
            auto* C=NewObject<USkeletalMeshComponent>(Pawn);
            C->SetupAttachment(Pawn->GetRootComponent());
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCanEverAffectNavigation(false);
            C->SetSkeletalMesh(Body);C->RegisterComponent();C->PrestreamTextures(35.f,false);
            ExActors[i]=C;
        }
        if(!DressSef(ExActors[0],ExClothes))return false;
        if(!FFileHelper::LoadFileToStringArray(Lines,*(FPaths::ProjectContentDir()/TEXT("Models/Stride_Gait.txt"))))return false;
        for(const auto& Line:Lines)
        {
            TArray<FString> Fields;
            if(Line.ParseIntoArrayWS(Fields)!=3)return false;
            Strides.Add(Fields[0],FCString::Atod(*Fields[1]));
        }
        return Strides.Contains(TEXT("Sef_survey")) && Strides.Contains(TEXT("Mara_hurry"));
    }
    bool ExTake(int Index,const TCHAR* Name)
    {
        auto* A=LoadObject<UAnimSequence>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Motion/Editions/Gait/A_EX_%s.A_EX_%s"),Name,Name));
        auto* C=ExActors[Index];
        if(!A || C->GetSkeletalMeshAsset()->GetSkeleton()!=A->GetSkeleton())return false;
        ExPeriod[Index]=A->GetPlayLength();
        if(ExPeriod[Index]<=0.)return false;
        ExSpeed[Index]=Strides.FindRef(FString(Name))/ExPeriod[Index];
        C->PlayAnimation(A,true);C->SetPlayRate(0.f);
        UE_LOG(LogTemp,Display,TEXT("EXCHANGE take %s %.3f"),Name,A->GetPlayLength());return true;
    }
    void ExchangeTour(APlayerController* PC,float Dt)
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        auto Fail=[](){UE_LOG(LogTemp,Error,TEXT("EXCHANGE missing asset"));FPlatformMisc::RequestExit(false);};
        if(!ExActors[0] && !ExchangeSet()){Fail();return;}
        const int Lengths[]={72,0,60,0,84,0,167};
        if(ExShot>=7)
        {
            if(++ExAge==5){UE_LOG(LogTemp,Display,TEXT("EXCHANGE complete %d"),ExNumber);FPlatformMisc::RequestExit(false);}
            return;
        }
        if(ExAge==0)
        {
            if(!ExTake(0,ExShot==6?TEXT("Sef1"):TEXT("Sef_survey"))||!ExTake(1,TEXT("Mara_hurry"))){Fail();return;}
        }
        const int Warmup=ExShot==0?260:45;
        const int Frame=FMath::Max(0,ExAge-Warmup);
        const double T=ExchangeVisit?ExClock:ExchangeFilm?Frame/24.:ExShot==5?.11:ExShot==6?.74:1.43;
        // Constant speed through stance, smooth arcs round the two ends of the promenade.
        auto Lane=[&](double Start,double Speed,double LaneY,bool Reverse)
        {
            constexpr double Radius=54.;
            constexpr double Stretch=759.;
            const double Half=Stretch+UE_PI*Radius;
            const double Along=FMath::Fmod(T*Speed,2.*Half);
            const double U=FMath::Fmod(Along,Half);
            const double A=FMath::Clamp((U-Stretch)/Radius,0.,UE_PI);
            const double V=FMath::Min(U,Stretch)+Radius*FMath::Sin(A);
            const double D=Along<Half?V:Stretch-V;
            const double Turn=A+(Along<Half?0.:UE_PI);
            const double Facing=FMath::RadiansToDegrees(Turn);
            return Z(Start+(Reverse?-D:D),LaneY-Radius*(1.-FMath::Cos(Turn)),Reverse?90.+Facing:-90.-Facing);
        };
        const Z PathA=Lane(2030.,ExSpeed[0],206.,false);
        const Z PathB=Lane(3710.,ExSpeed[1],225.,true);
        const double X=PathA.X,Y=PathB.X;
        auto Pose=[&](int j,Z At,double Yaw,double Seconds)
        {
            auto* C=ExActors[j];
            C->SetRelativeLocationAndRotation(ExchangeBase+At,FRotator(0,Yaw,0));
            C->SetPosition(float(Seconds),false);C->RefreshBoneTransforms();
        };
        if(ExShot==6)Pose(0,Z(2234,228,-2),0,T);
        else Pose(0,Z(X,PathA.Y,-2.5),PathA.Z,FMath::Fmod(T,ExPeriod[0]));
        Pose(1,Z(Y,PathB.Y,-2.5),PathB.Z,FMath::Fmod(T,ExPeriod[1]));
        ExActors[1]->SetVisibility(ExShot!=6);
        auto Aim=[&](Z Eye,Z Focus,float Fov)
        {
            ReviewEye=ExchangeBase+Eye;ReviewAim=(Focus-Eye).Rotation();ReviewFov=Fov;
        };
        if(ExchangeVisit)
        {
            if(PC->WasInputKeyJustPressed(EKeys::F))TrackSef=!TrackSef;
            if(PC->WasInputKeyJustPressed(EKeys::T))SlowWalk=!SlowWalk;
            if(PC->WasInputKeyJustPressed(EKeys::J))
            {
                ExLayer=(ExLayer+1)%4;
                for(int k=0;k<ExClothes.Num();++k)ExClothes[k]->SetVisibility(k<5-ExLayer);
            }
            if(PC->WasInputKeyJustPressed(EKeys::Home)){TrackSef=false;Aim(Z(1190,1560,245),Z(2980,0,570),82.f);}
            if(TrackSef)
            {
                const Z Front=FRotator(0,PathA.Z,0).RotateVector(Z(0,1,0));
                const Z Centre(X,PathA.Y,96);
                Aim(Centre+Front*255.+Z(-Front.Y,Front.X,0)*475.+Z(0,0,11),Centre,45.f);
            }
            auto Axis=[&](FKey Key){return PC->IsInputKeyDown(Key)?1.:0.;};
            float Dx,Dy;PC->GetInputMouseDelta(Dx,Dy);
            ReviewAim.Yaw+=Dx*.14;ReviewAim.Pitch=FMath::Clamp(ReviewAim.Pitch+Dy*.14,-86.,86.);
            const Z Travel=ReviewAim.Vector()*(Axis(EKeys::W)-Axis(EKeys::S))+FRotationMatrix(ReviewAim).GetUnitAxis(EAxis::Y)*(Axis(EKeys::D)-Axis(EKeys::A))+Z::UpVector*(Axis(EKeys::E)-Axis(EKeys::Q));
            ReviewEye+=Travel.GetClampedToMaxSize(1.)*(Dt*(Axis(EKeys::LeftShift)?1250.:385.));
            if(PC->WasInputKeyJustPressed(EKeys::Escape))FPlatformMisc::RequestExit(false);
            ++ExAge;ExClock+=Dt*(SlowWalk?.32:1.);return;
        }
        switch(ExShot)
        {
        case 0:Aim(Z(-428+T*110,1890,329),Z(859+T*85,-90,633),66.f);break;
        case 1:Aim(Z(1460,1922,300),Z(3158,-54,690),66.f);break;
        case 2:Aim(Z(4033+T*116,2540-T*89,460+T*57),Z(5644,-170,828),64.f);break;
        case 3:Aim(Z(2286,-121,160),Z(2484,-400,134),88.f);break;
        case 4:Aim(Z(X+218,706,103),Z(X,206,97),45.f);break;
        case 5:Aim(Z(Y-239,741,106),Z(Y,225,95),49.f);break;
        default:Aim(Z(2218+T*3,371,164),Z(2234,230,160),43.f);break;
        }
        if(ExAge++<Warmup)return;
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Exchange%04d.png"),ExNumber++),true,false);
        if(!ExchangeFilm || Frame+1>=Lengths[ExShot])
        {
            ExAge=0;do{++ExShot;}while(ExchangeFilm && ExShot<7 && Lengths[ExShot]==0);
        }
    }

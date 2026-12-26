    FCopperCoach Coach;
    int32 CoachRig=-1;
    USceneComponent* CoachRigRoot=nullptr;
    V ParkAt=V::ZeroVector,ScoutAt=V(1.e8,1.e8);
    double ParkYaw=0.;
    bool IsParked=false;
    void ClearCoach()
    {
        if(Pawn->Physics)Pawn->Physics->Unbind(CoachRig);
        CoachRigRoot=nullptr;Coach.MountTilt=FQuat::Identity;Coach.MountLift=0.;
        Coach.Clear();IsParked=false;ScoutAt=V(1.e8,1.e8);
    }
    // The cab's body rocks on its springs and its boiler breathes through the
    // stack. Rebinds whenever the coach was rebuilt with another livery.
    void DriveCoach()
    {
        if(!Pawn->Physics || !Coach.Root || !Coach.Platform.Mesh)return;
        if(CoachRig>=0 && CoachRigRoot!=Coach.Root){Pawn->Physics->Unbind(CoachRig);CoachRigRoot=nullptr;}
        if(CoachRig<0){CoachRig=Pawn->Physics->Bind(TEXT("SM_Cu_Coach"),Coach.Root,Coach.Platform.Mesh);CoachRigRoot=CoachRig>=0?Coach.Root:nullptr;}
        if(CoachRig<0)return;
        TideRig::FDrive D;
        D.Work=FMath::Min(1.,FMath::Abs(Throttle)/16.4);
        D.Motion=Throttle;
        D.Crank=Coach.Angle[0];
        D.Near=true;
        Pawn->Physics->Drive(CoachRig,D);
        // Applied by the next Coach.Pose, in the platform's one write a frame.
        Pawn->Physics->Sway(CoachRig,Coach.MountTilt,Coach.MountLift);
    }
    bool CoachBlocks(V Q)const
    {
        if(!IsParked || !Coach.Root || Floor>=0)return false;
        const V X=V(1.,0.).GetRotated(ParkYaw),Delta=Q-ParkAt;
        return FMath::Abs(Dot(Delta,X))<2.04 && FMath::Abs(Dot(Delta,Left(X)))<1.125;
    }
    void CoachPose()
    {
        if(!Cab || Floor>=0)return;
        IsParked=false;
        if(Coach.Build(Pawn,Chassis))
        {
            Coach.Pose(Here,Shift,Look.Yaw);
            DriveCoach();
        }
        else
        {
            // Retain the legacy carriage on installations without this kit.
            auto* OldBody=Pawn->Shapes.FindRef(FString::Printf(TEXT("WdsCab%d"),Chassis)).Get();
            if(!OldBody && !Pawn->bCityBuilt)
            {
                // The Six Wards load late, so the old carriage may still be on the disk.
                Pawn->bCityBuilt=Pawn->LoadStreets();
                OldBody=Pawn->Shapes.FindRef(FString::Printf(TEXT("WdsCab%d"),Chassis)).Get();
            }
            if(!OldBody)return;
            OldBody->SetRelativeLocationAndRotation(Anchor+Z(Here-Shift,Ground+.03)*100.,FRotator(0.,Look.Yaw,0.));
            OldBody->SetVisibility(true);
        }
    }
    bool BoardParkedCoach()
    {
        if(!IsParked || !Coach.Root || (ParkAt-Here).SizeSquared()>3.4*3.4)return false;
        // Do not let the coach's own pedestrian footprint reject boarding.
        IsParked=false;
        if(!CarFits(ParkAt,ParkYaw)){IsParked=true;return false;}
        Here=ParkAt;Chassis=Coach.Model;Cab=true;Throttle=0.;Chuff=0.;
        Look=FRotator(0.,ParkYaw,0.);CamMove=V::ZeroVector;
        Ground=Height(Here);CoachPose();
        return true;
    }
    bool ParkCoach()
    {
        if(!Cab)return false;
        CoachPose();
        if(!Coach.Root){Cab=false;Throttle=0.;Look.Pitch=5.;return true;}
        ParkAt=Here;ParkYaw=Look.Yaw;
        V X=V(1.,0.).GetRotated(ParkYaw),Y=Left(X);
        V ExitAt=V::ZeroVector;
        bool Found=false;
        // Check both doors. Prefer the kerb over leaving the player in a lane.
        for(bool Pavement:{true,false})for(double Offset:{1.47,1.77,2.06})for(double S:{1.,-1.})
        {
            if(Found)break;
            const V Q=ParkAt+Y*(Offset*S);
            if(!Allowed(Q,false) || (Pavement && !OnWalk(Q)))continue;
            if(!Allowed(ParkAt+Y*(1.26*S),false))continue;
            ExitAt=Q;Found=true;
        }
        if(!Found)return false;
        Here=ExitAt;Cab=false;IsParked=true;Throttle=0.;Chuff=0.;CamMove=V::ZeroVector;
        Ground=Height(Here)+(OnWalk(Here)?.14:0.);
        Look=FRotator(-9.,Z(ParkAt-Here,0.).Rotation().Yaw,0.);
        Coach.Settle(1.,0.,0.,false);Coach.Settle(1.,0.,0.,false);
        Coach.Pose(ParkAt,Shift,ParkYaw);
        return true;
    }
    // Resolve a kerb on a real shared street edge. No generated coach on the
    // tram line, the open salt shelf, within a neighbouring wall or on stairs.
    bool CoachBay(V& Result,double& Heading,bool ForDrive)const
    {
        double Best=1.e9;
        const V EyeDir=V(1.,0.).GetRotated(Look.Yaw);
        for(const auto& Pair:Blocks)
        {
            const auto& B=Pair.Value;
            if(B.LOD!=2 || !B.Kerbs.Num() || (B.Site-Here).SizeSquared()>145.*145.)continue;
            const auto Roads=Streets(Pair.Key.X,Pair.Key.Y,B.Site);
            for(int I=0;I<B.Edge.Num();++I)
            {
                const V A=B.Site+B.Edge[I],BEnd=B.Site+B.Edge[(I+1)%B.Edge.Num()];
                const double Length=(BEnd-A).Size();
                if(Length<20.)continue;
                const auto& Way=On(Roads,(A+BEnd)*.5-B.Site,false);
                if(!ForDrive && Way.Road<3.4)continue;
                const V X=(BEnd-A)/Length;
                const V Kerb=ForDrive?A:A-Way.Normal*(Way.Road-1.33);
                const double Along=Dot(Here-Kerb,X);
                if(FMath::Abs(Dot(Here-Kerb,Left(X)))>(ForDrive?100.:17.5))continue;
                const double Aim=Z(X,0.).Rotation().Yaw;
                for(double ShiftBy:{0.,10.,-10.})
                {
                    const V Q=Kerb+X*FMath::Clamp(Along+ShiftBy,7.,Length-7.);
                    const double D=(Q-Here).Size();
                    if(!ForDrive && (D<5.8 || D>17.5))continue;
                    const double Score=D+(ForDrive?(Way.Road>5.?0.:82.):6.*(1.-Dot((Q-Here).GetSafeNormal(),EyeDir)));
                    if(Score>=Best || !CarFits(Q,Aim))continue;
                    if(ForDrive && (!CarFits(Q+X*3.5,Aim)||!CarFits(Q+X*1.75,Aim)))continue;
                    bool Blocked=false;
                    for(const auto& Gate:B.Gates)if((Gate.Key-Q).Size()<6.){Blocked=true;break;}
                    for(const auto& Job:Jobs)if(Job.Active && ((Job.A-Q).Size()<3.8 || (Job.B-Q).Size()<3.8)){Blocked=true;break;}
                    if(Blocked)continue;
                    Result=Q;Heading=Aim;Best=Score;
                }
            }
        }
        return Best<1.e8;
    }
    void ParkedCoach()
    {
#if !UE_BUILD_SHIPPING
        PostWarden();
#endif
        if(Cab)return;
        if(Floor>=0 || (IsParked && (ParkAt-Here).SizeSquared()>18.*18.))
        {
            if(Coach.Root)ClearCoach();
            return;
        }
        if(IsParked)
        {
            Coach.Pose(ParkAt,Shift,ParkYaw);
            return;
        }
        if((Here-ScoutAt).SizeSquared()<4.*4.)return;
        ScoutAt=Here;
        if(!CoachBay(ParkAt,ParkYaw,false))return;
        if(!Coach.Build(Pawn,Closest(ParkAt)%6))return;
        IsParked=true;
        Coach.Pose(ParkAt,Shift,ParkYaw);
        // A parked cab keeps its pilot light: the stack breathes while it waits.
        DriveCoach();
    }
#if !UE_BUILD_SHIPPING
    bool CoachCall()
    {
        if(Floor>=0)return false;
        V Origin=Here;double Facing=Look.Yaw;
        ClearCoach();
        if(!CoachBay(Origin,Facing,true))return false;
        Here=Origin;Look=FRotator(0.,Facing,0.);CamMove=V::ZeroVector;
        Cab=true;Chassis=Closest(Here)%6;Throttle=0.;Chuff=0.;Ground=Height(Here);
        Stream(false);CoachPose();
        return Coach.Root && Coach.Cabin;
    }
    const bool CoachTest=FParse::Param(FCommandLine::Get(),TEXT("CoachCheck"));
    int CoachFrame=0;
    double LastTravel=0.;
    void CoachCheck()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        const int N=CoachFrame++;
        auto Fail=[&](const TCHAR* Why)
        {
            UE_LOG(LogTemp,Error,TEXT("VEY coach fail %d %s"),N,Why);
            FPlatformMisc::RequestExit(false);
        };
        if(!N && !CoachCall()){Fail(TEXT("dispatch"));return;}
        if(!Coach.Root || !Coach.Cabin || !Coach.Cabin->IsVisible() || !Coach.Cabin->GetMaterial(0))
        {Fail(TEXT("mount"));return;}
        if(N<177)
        {
            const bool Brake=(N>=94 && N<124) || N>=158;
            Motor(1./60.,N<49?0.:N<94?1.:N>=128 && N<158?-1.:0.,N>=65 && N<80?.28:0.,Brake);
            CoachPose();
            if(Coach.BrakeOn!=Brake){Fail(TEXT("stop lamp"));return;}
            for(int W=0;W<2;++W)
            {
                const double S=FCopperCoach::Side(W);
                Z Hub=W?Z(0,0,-FCopperCoach::Pin):Z(FCopperCoach::Pin,0,0);
                Hub.Y=S*(FCopperCoach::ArmY-FCopperCoach::Track(W));
                const auto T=Coach.Rods[W].Mesh->GetRelativeTransform();
                const auto Rim=Coach.Rims[W].Mesh->GetRelativeTransform();
                if(!T.GetLocation().Equals(Rim.TransformPosition(Hub*100.),.001) ||
                    !T.TransformPosition(Z(FCopperCoach::Link*100.,0.,0.)).Equals(Coach.Pistons[W].Mesh->GetRelativeLocation(),.001))
                {Fail(TEXT("crank separation"));return;}
            }
            if(N==88 && (FMath::Abs(Coach.Steer)<.005 || FMath::Abs(Coach.Angle[0]-Coach.Angle[1])<.002))
            {Fail(TEXT("differential"));return;}
            if(N==121)
            {
                if(Throttle!=0. || Coach.Travel<1.5){Fail(TEXT("braking"));return;}
                LastTravel=Coach.Travel;
            }
        }
        if(N==177)
        {
            if(Coach.Travel>LastTravel-.45 || !Dispatch() || Cab || !IsParked || !Allowed(Here,false) || !CoachBlocks(ParkAt))
            {Fail(TEXT("reverse or park"));return;}
        }
        if(N==186)
        {
            if(!BoardParkedCoach() || !Cab || IsParked){Fail(TEXT("reboard"));return;}
            ClearCoach();
            if(Coach.Root || Coach.Cabin || Coach.Rims[0].Mesh){Fail(TEXT("cleanup"));return;}
            UE_LOG(LogTemp,Display,TEXT("VEY coach pass 177 poses, differential, braking, reverse, park, reboard, cleanup"));
            FPlatformMisc::RequestExit(false);
            return;
        }
        const auto BaseTransform=Coach.Root->GetComponentTransform();
        const double Yaw=N<49?34.:N<97?88.:N<130?142.:211.;
        const double ShiftAim=N<49?10.:N<97?0.:-8.;
        const Z Target=BaseTransform.TransformPosition(Z(ShiftAim,0.,105.));
        ReviewEye=Target+BaseTransform.TransformVectorNoScale(Z(1.,0.,0.).RotateAngleAxis(Yaw,Z::UpVector)*652.+Z(0.,0.,133.));
        ReviewAim=(Target-ReviewEye).Rotation();
        ReviewFov=N>=49 && N<97?49.f:54.f;
        if(N==46 || N==93 || N==122 || N==172)
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/
                    FString::Printf(TEXT("Coach%03d.png"),N),true,false);
    }
#endif

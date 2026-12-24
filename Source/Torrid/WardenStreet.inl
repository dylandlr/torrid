    // The Warden 06 power armor in the city streets.
    // -WideCity -Warden        it stands across from the tram stop, facing the player.
    // -WideCity -WardenFilm    one scripted take: Saved/Screenshots/Warden0000.png and on, then exit. Use a fixed 30 fps step.
    // The meshes and clips are local to the PC (Plugins/WardenArmor/Content); without them this does nothing but say so.
    bool WardenTake=FParse::Param(FCommandLine::Get(),TEXT("WardenFilm"));
    bool WardenHere=WardenTake||FParse::Param(FCommandLine::Get(),TEXT("Warden"));
    struct FWardenShot
    {
        const TCHAR* Name;const TCHAR* Clip;
        int Frames;
        double Begin;               // where in the clip the cut starts, in seconds
        double Angle0,Angle1;       // camera bearing about the armor: 0 is in front of it, 90 at its left hand; its right side has the sun
        double Reach0,Reach1;       // camera distance in metres
        double Eye,Aim;             // heights above its feet in metres
        float Fov;
    };
    static const TArray<FWardenShot>& WardenShots()
    {
        static const TArray<FWardenShot> Shots={
            {TEXT("Stand"),TEXT("A_Idle"),90,0.,-32.,-20.,6.4,5.8,1.15,1.1,46.f},
            {TEXT("Approach"),TEXT("A_Walk"),150,0.,-14.,-6.,6.2,5.6,1.1,1.05,50.f},
            {TEXT("Beside"),TEXT("A_Walk"),120,0.,-58.,-112.,4.5,4.5,1.2,1.1,60.f},
            {TEXT("Behind"),TEXT("A_Walk"),90,0.,164.,172.,5.0,5.6,1.75,1.15,52.f},
            {TEXT("Knees"),TEXT("A_Walk"),90,0.,-34.,-44.,2.7,2.5,.62,.72,44.f},
            {TEXT("Signal"),TEXT("A_Signal"),150,0.,-18.,-8.,6.,5.6,1.1,1.1,50.f},
            {TEXT("Helmet"),TEXT("A_Idle"),75,1.,-22.,-10.,2.1,1.8,1.95,1.92,36.f}};
        return Shots;
    }
    TWeakObjectPtr<USkeletalMeshComponent> Warden;
    bool WardenFailed=false,WardenShooting=false;
    int WardenTick=0,WardenCut=0,WardenFrame=0;
    V WardenFrom=V::ZeroVector,WardenAlong=V(1,0),WardenAt=V::ZeroVector,WardenFacing=V(1,0);
    double WardenGround=0.,WardenRoom=0.;
    double WardenFlip=1.,WardenSwing=0.; // the side and the turn, in degrees, that keep this cut's view clear
    Z WardenEye=Z::ZeroVector;      // metres, in the same frame as Here
    FRotator WardenLook=FRotator::ZeroRotator;
    float WardenFov=50.f;
    static UAnimSequence* WardenClip(const TCHAR* Name)
    {
        return LoadObject<UAnimSequence>(nullptr,*FString::Printf(TEXT("/WardenArmor/%s.%s"),Name,Name));
    }
    double WardenFloor(V Q)const{return Height(Q)+(OnWalk(Q)?.14:0.);}
    // Metres that stay free for a figure 1.7 m wide, and level with where it starts (no kerb on the way).
    double WardenClear(V From,V Along,double Far)const
    {
        const bool Paved=OnWalk(From);
        for(double T=0.;T<=Far;T+=.4)for(double Side:{-1.1,0.,1.1})
        {
            const V Q=From+Along*T+Left(Along)*Side;
            if(!Allowed(Q,false)||OnWalk(Q)!=Paved)return FMath::Max(0.,T-.4);
        }
        return Far;
    }
    // Whether posts, walls or carts stand between a camera at Reach along Dir and the figure, across its whole width.
    bool WardenHidden(V At,V Dir,double Reach)const
    {
        if(!Allowed(At+Dir*Reach,false))return true;
        for(double D=1.2;D<Reach;D+=.12)for(double Side:{-1.,-.5,0.,.5,1.})
            if(!Allowed(At+Dir*D+Left(Dir)*(Side*(1.-D/Reach)),false))return true;
        return false;
    }
    bool PlaceWarden()
    {
        // The longest free line within a short walk of the stop, looking every 5 degrees.
        const V Stop=Here;
        double Best=0.;
        for(int Ring=0;Ring<4;++Ring)for(int Spoke=0;Spoke<(Ring?8:1);++Spoke)
        {
            const double Bearing=Spoke*UE_DOUBLE_PI/4.;
            const V From=Stop+V(FMath::Cos(Bearing),FMath::Sin(Bearing))*(Ring*5.);
            if(!Allowed(From,false))continue;
            for(int Turn=0;Turn<72;++Turn)
            {
                const double A=FMath::DegreesToRadians(Turn*5.);
                const V Along(FMath::Cos(A),FMath::Sin(A));
                const double Free=WardenClear(From,Along,44.)-Ring*1.5; // near the stop wins a tie
                if(Free>Best){Best=Free;WardenFrom=From;WardenAlong=Along;WardenRoom=Free+Ring*1.5;}
            }
        }
        UE_LOG(LogTemp,Display,TEXT("WARDEN street from %s along %s free %.1f m"),*WardenFrom.ToString(),*WardenAlong.ToString(),WardenRoom);
        return WardenRoom>=12.;
    }
    void SetWarden(V At,V Facing)
    {
        WardenAt=At;WardenFacing=Facing;
        // The mesh faces +Y at yaw 0.
        Warden->SetWorldLocationAndRotation(Anchor+Z(At-Shift,WardenGround)*100.,FRotator(0.,Z(Facing,0.).Rotation().Yaw-90.,0.));
    }
    bool SeatWarden()
    {
        if(Warden.IsValid()){if(!WardenTake)SetWarden(WardenAt,WardenFacing);return true;} // the streets move their origin as the player walks
        if(WardenFailed||!WardenHere||Floor>=0)return false;
        auto* Mesh=LoadObject<USkeletalMesh>(nullptr,TEXT("/WardenArmor/SK_Warden06_Suit.SK_Warden06_Suit"));
        bool Good=Mesh!=nullptr;
        for(const auto& Shot:WardenShots())
        {
            const auto* Clip=WardenClip(Shot.Clip);
            if(!Clip||!Mesh||Clip->GetSkeleton()!=Mesh->GetSkeleton())Good=false;
        }
        if(!Good||!PlaceWarden())
        {
            WardenFailed=true;
            UE_LOG(LogTemp,Error,TEXT("WARDEN %s"),Good?TEXT("found no free street"):TEXT("mesh or clips are missing"));
            if(WardenTake)FPlatformMisc::RequestExit(false);
            return false;
        }
        auto* C=NewObject<USkeletalMeshComponent>(Pawn);
        C->SetupAttachment(Pawn->GetRootComponent());
        C->SetUsingAbsoluteLocation(true);C->SetUsingAbsoluteRotation(true);C->SetUsingAbsoluteScale(true);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetCanEverAffectNavigation(false);
        C->SetSkeletalMesh(Mesh);
        C->SetCastShadow(true);
        C->bForceMipStreaming=WardenTake;
        C->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        C->RegisterComponent();
        Warden=C;
        // -WardenEyes=5 tries another strength for the lit eyes without a new import.
        float Eyes=0.f;
        if(FParse::Value(FCommandLine::Get(),TEXT("WardenEyes="),Eyes))
            for(int32 I=0;I<C->GetNumMaterials();++I)
                if(UMaterialInterface* Paint=C->GetMaterial(I);Paint&&Paint->GetName().Contains(TEXT("Helmet")))
                    if(auto* Lit=C->CreateDynamicMaterialInstance(I,Paint))Lit->SetScalarParameterValue(TEXT("EyeGlow"),Eyes);
        // It stands about 6 m along the street, turned to the player.
        WardenGround=WardenFloor(WardenFrom+WardenAlong*6.);
        SetWarden(WardenFrom+WardenAlong*6.,WardenAlong*-1.);
        C->PlayAnimation(WardenClip(TEXT("A_Idle")),true);
        if(!WardenTake)
        {
            Here=WardenFrom;Look=Z(WardenAlong,-.02).Rotation();
            Ground=WardenFloor(Here);
        }
        UE_LOG(LogTemp,Display,TEXT("WARDEN seated, %d slots, %d triangles"),C->GetNumMaterials(),Faces(Mesh,0));
        return true;
    }
    void ClearWarden()
    {
        if(Warden.IsValid())Warden->DestroyComponent();
        Warden.Reset();WardenShooting=false;
    }
    void FilmWarden()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        if(!SeatWarden())return;
        const auto& Shots=WardenShots();
        constexpr int Opening=150,Warm=12;  // streets, textures and light first; then a few frames after every cut
        if(WardenCut>=Shots.Num())
        {
            UE_LOG(LogTemp,Display,TEXT("WARDEN FILM PASS %d frames"),WardenTick);
            FPlatformMisc::RequestExit(false);return;
        }
        const auto& Shot=Shots[WardenCut];
        auto* Clip=WardenClip(Shot.Clip);
        const int Lead=WardenCut?Warm:Opening;
        const int Index=WardenFrame-Lead;
        const double Time=FMath::Max(Index,0)/30.;
        const bool Walking=FString(Shot.Clip)==TEXT("A_Walk");
        // A planted foot moves back 133.8 cm in one cycle, measured on the clip, so this speed keeps it still on the road.
        const double Length=Clip->GetPlayLength(),Speed=1.338/Length,Stretch=Shot.Frames/30.*Speed;
        const double Far=WardenRoom-1.;
        const double Start=Walking?FMath::Clamp((Far-Stretch)*.35,1.,8.):6.;
        // Seen from behind it walks the other way, so that its back has the light.
        const bool Away=FMath::Abs(Shot.Angle0)>90.;
        const V Facing=WardenAlong*(Away?-1.:1.);
        auto Path=[&](double Seconds){return WardenFrom+WardenAlong*(Start+(Walking?(Away?Stretch-Seconds*Speed:Seconds*Speed):0.));};
        const V At=Path(Time);
        const double Now=WardenFloor(At);
        WardenGround=WardenFrame?FMath::FInterpTo(WardenGround,Now,1./30.,8.):Now;
        SetWarden(At,Facing);
        if(!WardenFrame)
        {
            Warden->PlayAnimation(Clip,true);Warden->SetPlayRate(0.f);
            UE_LOG(LogTemp,Display,TEXT("WARDEN shot %s clip %.2f s speed %.2f m/s"),Shot.Name,Length,Walking?Speed:0.);
        }
        Warden->SetPosition(float(FMath::Fmod(Shot.Begin+Time,Length)),false);
        // Its left hand is at Left(Facing) turned over: the world has X forward and Y to the right.
        auto Toward=[&](double Flip,double Swing,double Ease)
        {
            const double Bearing=FMath::DegreesToRadians(Flip*FMath::Lerp(Shot.Angle0,Shot.Angle1,Ease)+Swing);
            return Facing*FMath::Cos(Bearing)+Left(Facing)*-FMath::Sin(Bearing);
        };
        if(!WardenFrame)
        {
            // Try the listed bearing first, then small turns of it, then the other side; keep the one with the clearest view over the whole cut.
            double Least=1.e9;int Blocked=0;
            for(double Flip:{1.,-1.})for(double Swing:{0.,6.,-6.,12.,-12.,18.,-18.,26.,-26.})
            {
                int Hidden=0;
                for(int N=0;N<=20;++N)
                {
                    const double U=N/20.,Smooth=U*U*(3.-2.*U);
                    if(WardenHidden(Path(U*(Shot.Frames-1)/30.),Toward(Flip,Swing,Smooth),FMath::Lerp(Shot.Reach0,Shot.Reach1,Smooth)))++Hidden;
                }
                const double Cost=Hidden*10.+FMath::Abs(Swing)*.1+(Flip<0.?4.:0.);
                if(Cost<Least){Least=Cost;WardenFlip=Flip;WardenSwing=Swing;Blocked=Hidden;}
            }
            UE_LOG(LogTemp,Display,TEXT("WARDEN view %s side %.0f turn %.0f hidden %d of 21"),Shot.Name,WardenFlip,WardenSwing,Blocked);
        }
        const double T=FMath::Clamp(Index/double(Shot.Frames-1),0.,1.);
        const double Glide=T*T*(3.-2.*T);
        double Reach=FMath::Lerp(Shot.Reach0,Shot.Reach1,Glide);
        const V Dir=Toward(WardenFlip,WardenSwing,Glide);
        while(Reach>1.6&&!Allowed(At+Dir*Reach,false))Reach-=.1;
        const V Stand=At+Dir*Reach;
        WardenEye=Z(Stand,FMath::Max(WardenGround+Shot.Eye,WardenFloor(Stand)+.35));
        WardenLook=(Z(At,WardenGround+Shot.Aim)-WardenEye).Rotation();
        WardenFov=Shot.Fov;WardenShooting=true;
        Here=Stand;Ground=WardenFloor(Here);
        if(Index>=0)
        {
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Warden%04d.png"),WardenTick),false,false);
            ++WardenTick;
        }
        if(++WardenFrame>=Lead+Shot.Frames){WardenFrame=0;++WardenCut;}
    }

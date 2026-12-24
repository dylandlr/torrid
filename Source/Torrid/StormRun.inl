    bool Watch=false,LoupeZoom=false;
    void MacroView(USceneComponent* Body,double Field,double Orbit)
    {
        const FTransform World=Body->GetComponentTransform();
        const Z Focus=World.TransformPosition(Z(8.,0.,Field<12.?140.:94.));
        const FQuat Frame=World.GetRotation();
        MacroEye=Focus+Frame.RotateVector(Z(18.,13.+Orbit*23.,6.));
        MacroAim=FRotationMatrix::MakeFromXZ(Focus-MacroEye,Frame.RotateVector(Z::UpVector)).Rotator();
        MacroFov=Field;
    }
    void FlockView(USceneComponent* Insect,double Pan)
    {
        const Z P=Insect->GetComponentTransform().TransformPosition(Z(0,0,94));
        // The fixed hall axis keeps the horizon level through the bank.
        for(auto& Pair:Blocks)if(Pair.Value.Storm && Pair.Value.Storm->Flock[1].Body==Insect)
        {
            const FQuat Q=Pair.Value.Storm->Dock[1]->GetComponentQuat();
            MacroEye=P+Q.RotateVector(Z(37.*FMath::Sin(UE_TWO_PI*Pan),-81.,-42.));
            MacroAim=(P-MacroEye).Rotation();
            MacroFov=54.;
            return;
        }
    }
    Z MacroEye=Z::ZeroVector;
    FRotator MacroAim=FRotator::ZeroRotator;
    float MacroFov=0.f;
    USceneComponent* NearestCicada()const
    {
        if(Floor<0 && !Cab)for(const auto& Pair:Blocks)
        {
            const auto& B=Pair.Value;
            if(B.Storm && B.Storm->Ready && (B.Site+V(B.Storm->Centre)*.01-Here).Size()<24.)
                return B.Storm->Flock[1].Body;
        }
        return nullptr;
    }
    void TickStorm(double Dt)
    {
        if(Floor>=0)return;
        for(auto& Pair:Blocks)
        {
            auto& B=Pair.Value;
            if(!B.Storm)continue;
            const double Distance=(B.Site+V(B.Storm->Centre)*.01-Here).Size();
            B.Storm->Tick(Dt,Distance,Pawn->Sound);
        }
    }
#if !UE_BUILD_SHIPPING
    const bool FilmStorm=FParse::Param(FCommandLine::Get(),TEXT("StormFilm"));
    const bool StormTest=FilmStorm || FParse::Param(FCommandLine::Get(),TEXT("StormCheck"));
    int StormFrame=0;
    void SurveyStorm()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        auto Fail=[](const TCHAR* Cause){UE_LOG(LogTemp,Error,TEXT("VEY swarm fail %s"),Cause);FPlatformMisc::RequestExit(false);};
        constexpr int Towns[]={0,6,10,11};
        const int Cut=FilmStorm?0:StormFrame/80;
        const int F=FilmStorm?StormFrame:StormFrame%80;
        ++StormFrame;
        if(Cut==4 || (FilmStorm && F==390))
        {
            UE_LOG(LogTemp,Display,TEXT("VEY swarm pass %d"),Cut);
            FPlatformMisc::RequestExit(false);
            return;
        }
        const auto& T=Stops[Towns[Cut]];
        if(!F && !HallView(Towns[Cut],0)){Fail(TEXT("stop"));return;}
        auto* B=Blocks.Find(FIntPoint(T.I,T.J));
        if(!B || !B->Storm || !B->Storm->Ready){Fail(TEXT("mount"));return;}
        auto& A=*B->Storm;
        if(!F)
        {
            if(A.Dock.Num()!=2 || A.Reflectors.Num()!=2 || !A.Flock[0].Shown || A.Flock[2].Shown){Fail(TEXT("idle"));return;}
            if(!FMath::IsNearlyEqual(A.Dock[0]->GetRelativeScale3D().X*400.,8.,.01)){Fail(TEXT("scale"));return;}
            if(FilmStorm)A.Delay=2.;
        }
        TickStorm(FilmStorm?1./30.:.25);
        if(!FilmStorm)
        {
            if(F==2 && A.Cycle!=0){Fail(TEXT("early launch"));return;}
            if(F==42 || F==43)
            {
                if(A.Cycle!=1 || A.Dock[0]->IsVisible() || A.Dock[1]->IsVisible()){Fail(TEXT("release"));return;}
                for(const auto& M:A.Flock)
                {
                    if(!M.Bug->IsVisible() || !M.Bug->IsComponentTickEnabled() || M.Body->GetRelativeTransform().ContainsNaN() ||
                       M.Bug->GetCollisionEnabled()!=ECollisionEnabled::NoCollision){Fail(TEXT("flight"));return;}
                    if(M.Clip!=A.Clips[FStormRig::Fly].Get() || M.Bug->GetNumBones()!=57 || // 56 and the root Unreal adds
                       M.Body->GetRelativeScale3D().X>.02001)
                    {
                        UE_LOG(LogTemp,Error,TEXT("VEY cicada %d flying %d bones %d size %.5f"),int(&M-A.Flock),M.Clip==A.Clips[FStormRig::Fly].Get(),M.Bug->GetNumBones(),M.Body->GetRelativeScale3D().X);
                        Fail(TEXT("wings"));return;
                    }
                    if(F==42 && &M==A.Flock)UE_LOG(LogTemp,Display,TEXT("VEY swarm 12 over %s"),T.Name);
                }
            }
            if(F==76)
            {
                if(A.Cycle!=1 || A.Elapsed>=0. || !A.Flock[0].Shown || !A.Flock[1].Shown){Fail(TEXT("dock"));return;}
                for(int N=2;N<A.Count;N++)if(A.Flock[N].Bug->IsVisible() || A.Flock[N].Bug->IsComponentTickEnabled()){Fail(TEXT("stow"));return;}
                // Simulate a second interval. A visit indoors must hide every moving part.
                A.Delay=.02;TickStorm(.04);TickStorm(4.);
                if(A.Cycle!=2 || !A.Flock[5].Shown){Fail(TEXT("second sortie"));return;}
                for(const auto& L:B->Lots)if(!L.Arcade)
                {
                    Enter(L,0);
                    if(A.Flock[5].Bug->IsVisible()){Fail(TEXT("indoor"));return;}
                    Out();
                    if(A.Flock[5].Bug->IsVisible() || !A.Flock[0].Bug->IsVisible()){Fail(TEXT("return"));return;}
                    UE_LOG(LogTemp,Display,TEXT("VEY swarm interior pass %d"),Cut);
                    break;
                }
            }
            return;
        }
        const auto& M=A.Flock[1];
        const double Pan=(F-30.)/360.;
        if(F>=96 && F<305)FlockView(M.Body,Pan);
        else MacroView(M.Body,F>=327?8.3:23.,FMath::Sin(Pan*6.)*.18);
        ReviewEye=MacroEye;ReviewAim=MacroAim;ReviewFov=MacroFov;
        if(F>=30)FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Flight%04d.png"),F-30),true,false);
    }
#endif

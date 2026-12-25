// Vesper in Greater Vey, for looking only: -AshStairs -WideCity -VesperFilm -usefixedtimestep -fps=24
// Three cuts of the HD model, then several of the light one together. The game itself never places Vesper.
// Needs Tools/ImportVesper.ps1 first.
TArray<USkeletalMeshComponent*> Vespers;
TArray<V> VesperAt;
int VesperCut=0,VesperTick=0,VesperTry=0,VesperShot=0;
V VesperWay=V::ZeroVector;
double VesperHand=1.;
UPointLightComponent* VesperFill=nullptr;
void VesperFilm()
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
    // Side of the face, metres away, lens height, aim height, field of view, how many stand there.
    struct FView{double Bearing,Range,Eye,Aim,Fov;int Many;};
    static constexpr FView Views[]={{26.,4.9,1.25,.84,42.,1},{20.,1.7,1.45,1.42,40.,1},{82.,4.8,1.1,.86,44.,1},{12.,6.4,1.7,.85,58.,6}};
    static constexpr int VesperStops[]={0,2,3,8,5};
    constexpr int Cuts=UE_ARRAY_COUNT(Views),Length=96,Warm=24;
    constexpr double PerFrame=.36/24.;
    auto Quit=[](){FPlatformMisc::RequestExit(false);};
    if(!FParse::Param(FCommandLine::Get(),TEXT("usefixedtimestep")))
    {UE_LOG(LogTemp,Error,TEXT("VEY VESPER FAIL add -usefixedtimestep -fps=24"));Quit();return;}
    if(VesperCut>=Cuts)
    {
        if(VesperShot==Cuts*Length){UE_LOG(LogTemp,Display,TEXT("VEY VESPER PASS %d frames"),VesperShot);}
        else {UE_LOG(LogTemp,Error,TEXT("VEY VESPER FAIL %d of %d frames"),VesperShot,Cuts*Length);}
        Quit();return;
    }
    const FView& W=Views[VesperCut];
    auto Turned=[](V D,double Degrees){return D.GetRotated(Degrees);};
    auto Dismiss=[&](){for(auto* C:Vespers)if(C)C->DestroyComponent();Vespers.Reset();VesperAt.Reset();if(VesperFill)VesperFill->DestroyComponent();VesperFill=nullptr;};
    if(!VesperTick++)
    {
        Dismiss();
        HallView(VesperStops[(VesperCut+VesperTry)%5],VesperTry/5%2);
        return;
    }
    if(VesperTick<=48)return;
    if(!Vespers.Num())
    {
        const V Ahead0=V(Look.Vector()).GetSafeNormal();
        // At pavement height the sky lights one side only, from about yaw -110. The lens should see that side.
        const V SkySide=V(FMath::Cos(FMath::DegreesToRadians(-110.)),FMath::Sin(FMath::DegreesToRadians(-110.)));
        constexpr double Span=PerFrame*(Warm+Length);
        // Clear paving for the whole walk, half a metre to each side, and out of the walkers' way.
        auto Paved=[&](V Q,V Way)
        {
            for(double Ahead=0.;Ahead<=Span+.6;Ahead+=.3)
                for(double Side:{-.55,0.,.55})
                    if(!Allowed(Q+Way*Ahead+Left(Way)*Side,false))return false;
            for(const auto& Path:Paths)
            {
                const V Along=Path.Value-Path.Key;
                if(Along.SizeSquared()<.01)continue;
                const double T=FMath::Clamp(Dot(Q-Path.Key,Along)/Along.SizeSquared(),0.,1.);
                if((Q-Path.Key-Along*T).Size()<1.)return false;
            }
            return true;
        };
        auto InView=[&](V Q,V Lens)
        {
            for(double T=.15;T<=1.;T+=.06)
            {
                const V Air=FMath::Lerp(Q,Lens,T);
                if(!Allowed(Air,false))return false;
                // Nobody may walk past close to the lens. After five streets, take what there is.
                if(VesperTry<5)for(const auto& Path:Paths)
                {
                    const V Along=Path.Value-Path.Key;
                    if(Along.SizeSquared()<.01)continue;
                    const double At=FMath::Clamp(Dot(Air-Path.Key,Along)/Along.SizeSquared(),0.,1.);
                    if((Air-Path.Key-Along*At).Size()<.7)return false;
                }
            }
            return true;
        };
        double Best=-2.;
        for(double Deep=5.;Deep<22.;Deep+=1.)
            for(double Side:{0.,1.,-1.,2.,-2.,3.,-3.})
                for(double Turn:{-1.,1.})
                {
                    const V Q=Here+Ahead0*Deep+Left(Ahead0)*Side,Way=Ahead0*Turn;
                    if(!Paved(Q,Way))continue;
                    for(double Hand:{1.,-1.})
                    {
                        // The lens keeps its distance, so check it at both ends of the walk.
                        const V Lens=Turned(Way,Hand*W.Bearing)*W.Range;
                        const double Lit=Dot(Lens.GetSafeNormal(),SkySide);
                        if(Lit<=Best+.01 || !InView(Q,Q+Lens) || !InView(Q+Way*Span,Q+Way*Span+Lens))continue;
                        TArray<V> Spots;Spots.Add(Q);
                        for(double Back:{0.,1.9,3.8})for(double Beside:{0.,1.9,-1.9})
                        {
                            const V Next=Q-Way*Back+Left(Way)*Beside;
                            if((Back>0. || Beside!=0.) && Spots.Num()<W.Many && Paved(Next,Way))Spots.Add(Next);
                        }
                        if(Spots.Num()<FMath::Min(W.Many,4))continue;
                        Best=Lit;VesperAt=Spots;VesperHand=Hand;VesperWay=Way;
                    }
                }
        // Try another street before settling for his dark side.
        if(Best<(VesperTry<5?.25:-1.))
        {
            VesperTick=0;VesperAt.Reset();
            if(++VesperTry>=10){UE_LOG(LogTemp,Error,TEXT("VEY VESPER FAIL cut %d found no open paving"),VesperCut);Quit();}
            return;
        }
        const TCHAR* File=W.Many>1?TEXT("/Game/Workshop/Vesper/SK_VesperGameplay.SK_VesperGameplay"):TEXT("/Game/Workshop/Vesper/SK_Vesper.SK_Vesper");
        auto* Body=LoadObject<USkeletalMesh>(nullptr,File);
        auto* Clip=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Workshop/Vesper/A_Vesper_Stalk.A_Vesper_Stalk"));
        if(!Body || !Clip || Body->GetSkeleton()!=Clip->GetSkeleton())
        {UE_LOG(LogTemp,Error,TEXT("VEY VESPER FAIL run Tools/ImportVesper.ps1 first"));Quit();return;}
        for(int I=0;I<VesperAt.Num();++I)
        {
            auto* C=NewObject<USkeletalMeshComponent>(Pawn);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetCanEverAffectNavigation(false);
            C->SetSkeletalMesh(Body);
            C->SetCastShadow(true);
            C->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
            C->bForceMipStreaming=true;
            C->SetLightingChannels(true,true,false);
            C->RegisterComponent();
            C->PlayAnimation(Clip,true);
            C->SetPosition(float(FMath::Fmod(I*.83,double(Clip->GetPlayLength()))),false);
            Vespers.Add(C);
        }
        // His walnut reflects 3% of the light and the arcades are dim. One soft light from beside the lens, on him alone:
        // the street keeps its own light. -VesperFill= sets how many lux reach him.
        float Lux=5.f;
        FParse::Value(FCommandLine::Get(),TEXT("VesperFill="),Lux);
        const double Reach=W.Many>1?5.:3.;
        VesperFill=NewObject<UPointLightComponent>(Pawn);
        VesperFill->SetIntensityUnits(ELightUnits::Candelas);
        VesperFill->SetIntensity(float(Lux*Reach*Reach));
        VesperFill->SetLightColor(FLinearColor(1.f,.93f,.84f));
        VesperFill->SetSourceRadius(60.f);
        VesperFill->SetSpecularScale(.6f);
        VesperFill->SetAttenuationRadius(1600.f);
        VesperFill->SetCastShadows(false);
        VesperFill->SetLightingChannels(false,true,false);
        VesperFill->RegisterComponent();
        UE_LOG(LogTemp,Display,TEXT("VEY VESPER cut %d shows %d of %s, street %d, sky side %.2f, fill %.1f lux from %.0f candela at %.0f m"),
            VesperCut,Vespers.Num(),*Body->GetName(),VesperTry,Best,Lux,Lux*Reach*Reach,Reach);
        VesperTick=1000000;
    }
    const int Frame=VesperTick-1000001;
    // The last picture is drawn after its tick, so clear the street one tick later.
    if(Frame>=Warm+Length){Dismiss();VesperTick=0;VesperTry=0;++VesperCut;return;}
    for(int I=0;I<Vespers.Num();++I)
    {
        auto* C=Vespers[I];
        // The head hangs well ahead of the hips, so the body itself says which way it faces.
        const Z Lean=C->GetBoneLocation(TEXT("Head"),EBoneSpaces::ComponentSpace)-C->GetBoneLocation(TEXT("Pelvis"),EBoneSpaces::ComponentSpace);
        // A clip without the skeleton's root scale plays him 1.5 cm tall, and the film then shows an empty street.
        if(Frame==Warm)
        {
            const double Tall=C->GetBoneLocation(TEXT("Head"),EBoneSpaces::ComponentSpace).Z;
            UE_LOG(LogTemp,Display,TEXT("VEY VESPER cut %d number %d has the head %.0f cm up, drawn lately %d"),VesperCut,I,Tall,C->WasRecentlyRendered(.5f)?1:0);
            if(Tall<100. || Tall>200.){UE_LOG(LogTemp,Error,TEXT("VEY VESPER FAIL the clip and the model differ in size"));Quit();return;}
        }
        const double Nose=Z(Lean.X,Lean.Y,0.).Rotation().Yaw;
        const V Q=VesperAt[I]+VesperWay*(PerFrame*FMath::Max(Frame,0));
        // Snap to a yaw once, or the sway of the head would turn the whole body.
        if(Frame<=2)C->SetWorldRotation(FRotator(0.,Z(VesperWay,0.).Rotation().Yaw-FMath::RoundToDouble(Nose/90.)*90.,0.));
        C->SetWorldLocation(Anchor+Z(Q-Shift,Height(Q)+(OnWalk(Q)?.14:0.))*100.);
    }
    const V Q=VesperAt[0]+VesperWay*(PerFrame*FMath::Max(Frame,0));
    const V Cam=Q+Turned(VesperWay,VesperHand*W.Bearing)*W.Range;
    const double Floor0=Height(Q)+(OnWalk(Q)?.14:0.);
    Here=Cam;Ground=Height(Here)+(OnWalk(Here)?.14:0.);Stream(false);
    ReviewEye=Anchor+Z(Cam-Shift,Floor0+W.Eye)*100.;
    ReviewAim=(Anchor+Z(Q-Shift,Floor0+W.Aim)*100.-ReviewEye).Rotation();
    ReviewFov=W.Fov;
    const double Reach=W.Many>1?5.:3.;
    if(VesperFill)VesperFill->SetWorldLocation(Anchor+Z(Q+Turned(VesperWay,VesperHand*(W.Bearing-30.))*Reach-Shift,Floor0+2.2)*100.);
    if(Frame<Warm)return;
    FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Vesper%04d.png"),VesperCut*Length+Frame-Warm),false,false);
    ++VesperShot;

}

// Vesper in Greater Vey, for looking only: -AshStairs -WideCity -VesperFilm -usefixedtimestep -fps=96
// Every fourth tick is a picture, so the film runs at 24 a second. At -fps=24 each step is four times the size of one in play,
// and the smoothing of edges, which leans on the frame before, can't follow it.
// -VesperLook takes one picture of each of eight strengths of walnut in every cut, 32 in all. -VesperWood=r,g,b films with one.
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
    static const int Stride=[]{float Rate=24.f;FParse::Value(FCommandLine::Get(),TEXT("fps="),Rate);return FMath::Clamp(FMath::RoundToInt(Rate/24.f),1,8);}();
    static const bool Looking=FParse::Param(FCommandLine::Get(),TEXT("VesperLook"));
    static const int Due=Looking?Cuts*8:Cuts*Length;
    constexpr double PerFrame=.36/24.;
    auto Quit=[](){FPlatformMisc::RequestExit(false);};
    if(!FParse::Param(FCommandLine::Get(),TEXT("usefixedtimestep")))
    {UE_LOG(LogTemp,Error,TEXT("VEY VESPER FAIL add -usefixedtimestep -fps=96"));Quit();return;}
    if(VesperCut>=Cuts)
    {
        if(VesperShot==Due){UE_LOG(LogTemp,Display,TEXT("VEY VESPER PASS %d frames"),VesperShot);}
        else {UE_LOG(LogTemp,Error,TEXT("VEY VESPER FAIL %d of %d frames"),VesperShot,Due);}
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
            FString Asked;
            if(Looking || FParse::Value(FCommandLine::Get(),TEXT("VesperWood="),Asked,false))
            {
                TArray<FString> Part;Asked.ParseIntoArray(Part,TEXT(","));
                for(int Slot=0;Slot<C->GetNumMaterials();++Slot)if(auto* Own=C->CreateDynamicMaterialInstance(Slot))
                    if(Part.Num()==3)Own->SetVectorParameterValue(TEXT("Wood"),FLinearColor(FCString::Atof(*Part[0]),FCString::Atof(*Part[1]),FCString::Atof(*Part[2])));
            }
            C->PlayAnimation(Clip,true);
            C->SetPosition(float(FMath::Fmod(I*.83,double(Clip->GetPlayLength()))),false);
            Vespers.Add(C);
        }
        // The street's own light and no other, as in play. -VesperFill= adds a soft light on Vesper alone, in lux, for comparing.
        float Lux=0.f;
        FParse::Value(FCommandLine::Get(),TEXT("VesperFill="),Lux);
        const double Reach=W.Many>1?5.:3.;
        if(Lux>0.f)
        {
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
        }
        UE_LOG(LogTemp,Display,TEXT("VEY VESPER cut %d shows %d of %s, street %d, sky side %.2f, fill %.1f lux from %.0f candela at %.0f m"),
            VesperCut,Vespers.Num(),*Body->GetName(),VesperTry,Best,Lux,Lux*Reach*Reach,Reach);
        VesperTick=1000000;
    }
    // Pictures passed, with the ticks between them as a fraction.
    const int Step=VesperTick-1000001,Frame=Step/Stride;
    const bool Whole=Step%Stride==0;
    const double Gone=PerFrame*FMath::Max(Step,0)/Stride;
    // The last picture is drawn after its tick, so clear the street one tick later.
    if(Frame>=Warm+Length){Dismiss();VesperTick=0;VesperTry=0;++VesperCut;return;}
    for(int I=0;I<Vespers.Num();++I)
    {
        auto* C=Vespers[I];
        // The head hangs well ahead of the hips, so the body itself says which way it faces.
        const Z Lean=C->GetBoneLocation(TEXT("Head"),EBoneSpaces::ComponentSpace)-C->GetBoneLocation(TEXT("Pelvis"),EBoneSpaces::ComponentSpace);
        // A clip without the skeleton's root scale plays him 1.5 cm tall, and the film then shows an empty street.
        if(Whole && Frame==Warm)
        {
            const double Tall=C->GetBoneLocation(TEXT("Head"),EBoneSpaces::ComponentSpace).Z;
            UE_LOG(LogTemp,Display,TEXT("VEY VESPER cut %d number %d has the head %.0f cm up, drawn lately %d"),VesperCut,I,Tall,C->WasRecentlyRendered(.5f)?1:0);
            if(Tall<100. || Tall>200.){UE_LOG(LogTemp,Error,TEXT("VEY VESPER FAIL the clip and the model differ in size"));Quit();return;}
        }
        const double Nose=Z(Lean.X,Lean.Y,0.).Rotation().Yaw;
        const V Q=VesperAt[I]+VesperWay*Gone;
        // Snap to a yaw once, or the sway of the head would turn the whole body.
        if(Frame<=2)C->SetWorldRotation(FRotator(0.,Z(VesperWay,0.).Rotation().Yaw-FMath::RoundToDouble(Nose/90.)*90.,0.));
        C->SetWorldLocation(Anchor+Z(Q-Shift,Height(Q)+(OnWalk(Q)?.14:0.))*100.);
    }
    const V Q=VesperAt[0]+VesperWay*Gone;
    const V Cam=Q+Turned(VesperWay,VesperHand*W.Bearing)*W.Range;
    const double Floor0=Height(Q)+(OnWalk(Q)?.14:0.);
    Here=Cam;Ground=Height(Here)+(OnWalk(Here)?.14:0.);Stream(false);
    ReviewEye=Anchor+Z(Cam-Shift,Floor0+W.Eye)*100.;
    ReviewAim=(Anchor+Z(Q-Shift,Floor0+W.Aim)*100.-ReviewEye).Rotation();
    ReviewFov=W.Fov;
    const double Reach=W.Many>1?5.:3.;
    if(VesperFill)VesperFill->SetWorldLocation(Anchor+Z(Q+Turned(VesperWay,VesperHand*(W.Bearing-30.))*Reach-Shift,Floor0+2.2)*100.);
    if(Looking && Whole && Frame>=Warm && (Frame-Warm)%12==0)
    {
        static constexpr float Strengths[]={1.f,2.f,3.f,4.f,5.f,6.f,8.f,10.f};
        const float Strength=Strengths[FMath::Min((Frame-Warm)/12,7)];
        for(auto* C:Vespers)for(int Slot=0;Slot<C->GetNumMaterials();++Slot)if(auto* Own=Cast<UMaterialInstanceDynamic>(C->GetMaterial(Slot)))
            Own->SetVectorParameterValue(TEXT("Wood"),FLinearColor(Strength,Strength,Strength));
    }
    // Each strength gets twelve pictures' time to settle and is taken at the last.
    if(Frame<Warm || !Whole || (Looking && (Frame-Warm)%12!=11))return;
    FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/(Looking?FString::Printf(TEXT("VesperLook%02d.png"),VesperShot):FString::Printf(TEXT("Vesper%04d.jpg"),VesperShot)),false,false);
    ++VesperShot;
}

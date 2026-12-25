// Vesper in Greater Vey, for looking only: -AshStairs -WideCity -VesperFilm -usefixedtimestep -fps=24
// Three cuts of the HD model, then several of the light one together. The game itself never places Vesper.
// Needs Tools/ImportVesper.ps1 first.
TArray<USkeletalMeshComponent*> Vespers;
TArray<V> VesperAt;
int VesperCut=0,VesperTick=0,VesperTry=0,VesperShot=0;
V VesperWay=V::ZeroVector;
double VesperHand=1.;
void VesperFilm()
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
    // Side of the face, metres away, lens height, aim height, field of view, how many stand there.
    struct FView{double Bearing,Range,Eye,Aim,Fov;int Many;};
    static constexpr FView Views[]={{26.,4.2,1.25,.92,42.,1},{20.,1.7,1.45,1.42,40.,1},{82.,4.,1.1,.92,44.,1},{12.,6.4,1.7,.85,58.,6}};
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
    auto Dismiss=[&](){for(auto* C:Vespers)if(C)C->DestroyComponent();Vespers.Reset();VesperAt.Reset();};
    if(!VesperTick++)
    {
        Dismiss();
        HallView(VesperStops[(VesperCut+VesperTry)%5],VesperTry/5%2);
        return;
    }
    if(VesperTick<=48)return;
    if(!Vespers.Num())
    {
        const V Dir=V(Look.Vector()).GetSafeNormal();
        constexpr double Span=PerFrame*(Warm+Length);
        // Clear paving for the whole walk, half a metre to each side, and out of the walkers' way.
        auto Paved=[&](V Q)
        {
            for(double Ahead=0.;Ahead<=Span+.6;Ahead+=.3)
                for(double Side:{-.55,0.,.55})
                    if(!Allowed(Q-Dir*Ahead+Left(Dir)*Side,false))return false;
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
            for(double T=.15;T<=1.;T+=.06)if(!Allowed(FMath::Lerp(Q,Lens,T),false))return false;
            return true;
        };
        bool Found=false;
        for(double Deep=5.;Deep<22. && !Found;Deep+=1.)
            for(double Side:{0.,1.,-1.,2.,-2.,3.,-3.})
            {
                if(Found)break;
                const V Q=Here+Dir*Deep+Left(Dir)*Side;
                if(!Paved(Q))continue;
                for(double Hand:{1.,-1.})
                {
                    // The lens keeps its distance, so check it at both ends of the walk.
                    const V Lens=Turned(-Dir,Hand*W.Bearing)*W.Range;
                    if(!InView(Q,Q+Lens) || !InView(Q-Dir*Span,Q-Dir*Span+Lens))continue;
                    VesperAt.Reset();VesperAt.Add(Q);
                    for(double Back:{0.,1.9,3.8})for(double Beside:{0.,1.9,-1.9})
                    {
                        const V Next=Q+Dir*Back+Left(Dir)*Beside;
                        if((Back>0. || Beside!=0.) && VesperAt.Num()<W.Many && Paved(Next))VesperAt.Add(Next);
                    }
                    if(VesperAt.Num()<FMath::Min(W.Many,4))continue;
                    Found=true;VesperHand=Hand;VesperWay=-Dir;
                    break;
                }
            }
        if(!Found)
        {
            VesperTick=0;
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
            C->RegisterComponent();
            C->PlayAnimation(Clip,true);
            C->SetPosition(float(FMath::Fmod(I*.83,double(Clip->GetPlayLength()))),false);
            Vespers.Add(C);
        }
        UE_LOG(LogTemp,Display,TEXT("VEY VESPER cut %d shows %d of %s"),VesperCut,Vespers.Num(),*Body->GetName());
        VesperTick=1000000;
    }
    const int Frame=VesperTick-1000001;
    for(int I=0;I<Vespers.Num();++I)
    {
        auto* C=Vespers[I];
        // The head hangs well ahead of the hips, so the body itself says which way it faces.
        const Z Lean=C->GetBoneLocation(TEXT("Head"),EBoneSpaces::ComponentSpace)-C->GetBoneLocation(TEXT("Pelvis"),EBoneSpaces::ComponentSpace);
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
    if(Frame<Warm)return;
    FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Vesper%04d.png"),VesperCut*Length+Frame-Warm),false,false);
    ++VesperShot;
    if(Frame>=Warm+Length-1){Dismiss();VesperTick=0;VesperTry=0;++VesperCut;}
}

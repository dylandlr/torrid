// A hall owns both castings, the iris and the moving assemblies. Transforms
// stay in the block's local centimetres so origin rebasing is automatic.
struct FStormRig
{
    static constexpr int Count=12;
    static constexpr double Fit=.94;    // the model is 200 cm long, the old sculpt was 188
    // From the middle of the body to the claws at rest, and to the claws and the back as it lies when shot, with the wings level.
    // Measured on the posed mesh. After a change to the model, read them again from the log of -LacquerShots -DownShots.
    static constexpr double Stand=59.3,Hang=74.2,Spine=31.4,Limp=.35; // Limp is the moment of the Fly clip with level wings
    // The pose clips. They share one skeleton, and each starts or ends where the next begins.
    enum EAct{Sing,Spread,Fly,Acts};
    struct FMoth
    {
        // The old sculpt's frame: local +Z to the head, +X out through the back, the middle of the body at (0,0,93.993),
        // 188 cm long before scaling. It never carries wing motion. The guns and the loupe work in it.
        USceneComponent* Body=nullptr;
        USkeletalMeshComponent* Bug=nullptr;
        UAnimSequence* Clip=nullptr;
        int Finest=-1;
        FQuat Turn=FQuat::Identity; // the way it faces, against its bracket
        bool Turned=false;          // false until it has a direction to turn from
        void Act(UAnimSequence* Next,double At)
        {
            if(Next!=Clip){Bug->SetAnimation(Next);Bug->Stop();Clip=Next;}
            Bug->SetPosition(float(At),false);
        }
        bool Shown=false;
        // Shot down in the gun test (StreetGuns.inl). It lies where it fell, in the block's frame, until the next flight.
        bool Down=false,Landed=false,Still=false;
        Z LieAt=Z::ZeroVector,Speed=Z::ZeroVector,Spin=Z::ZeroVector;
        FQuat LieTurn=FQuat::Identity;
        double LieSize=1.,LieHigh=0.; // LieHigh is how far its middle stays above what it touches
        void Show(bool On,bool Force=false)
        {
            if(Body && (Force || On!=Shown))
            {
                Body->SetVisibility(On,true);
                Bug->SetComponentTickEnabled(On);
            }
            Shown=On;
        }
    };
    FMoth Flock[Count];
    TStrongObjectPtr<UAnimSequence> Clips[Acts]; // held here, since a clip that is not playing has no other owner
    TArray<UStaticMeshComponent*> Dock;
    TArray<TPair<UPointLightComponent*,Z>> Reflectors;
    Z Centre=Z::ZeroVector;
    double HeightM=0,Travel=0,Clearance=0,Delay=0,Elapsed=-1.;
    int Site=0,Cycle=0;
    double Grow=1.; // flies this many times its size: 1 in the city, more as a target in the gun test
    bool Ready=false;

    void Mount(ATidePawn* Owner,UProceduralMeshComponent* Parent)
    {
        if(Dock.Num()!=2)return;
        auto* Mesh=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Cicada/SK_Cicada.SK_Cicada"));
        const TCHAR* Ids[]={TEXT("Sing"),TEXT("Spread"),TEXT("Fly")};
        for(int K=0;K<Acts;++K)
        {
            Clips[K].Reset(LoadObject<UAnimSequence>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Cicada/A_Cicada_%s.A_Cicada_%s"),Ids[K],Ids[K])));
            if(!Mesh || !Clips[K] || Clips[K]->GetSkeleton()!=Mesh->GetSkeleton())
            {
                UE_LOG(LogTemp,Error,TEXT("VEY missing cicada mesh %d clip %s"),Mesh!=nullptr,Ids[K]);
                return;
            }
        }
        // 276,000 triangles for the loupe, then about 40,000, 12,000 and 3,000.
        if(Mesh->GetLODNum()!=4)UE_LOG(LogTemp,Error,TEXT("VEY cicada has %d levels of detail, not 4"),Mesh->GetLODNum());
        constexpr float Sizes[]={1.f,.55f,.16f,.05f};
        for(int K=0;K<FMath::Min(4,Mesh->GetLODNum());++K)
            if(auto* Level=Mesh->GetLODInfo(K))Level->ScreenSize=FPerPlatformFloat(Sizes[K]);
        // The model looks along its own +X with +Z up. Turn that to the old frame: head to +Z, back to +X.
        const FQuat Stance=FRotationMatrix::MakeFromXZ(Z::UpVector,Z::ForwardVector).ToQuat();
        const double Middle=Mesh->GetBounds().Origin.X;
        for(int N=0;N<Count;++N)
        {
            auto& M=Flock[N];
            M.Body=NewObject<USceneComponent>(Owner);
            M.Body->SetMobility(EComponentMobility::Movable);
            M.Body->SetupAttachment(Parent);
            M.Body->RegisterComponent();
            auto* C=M.Bug=NewObject<USkeletalMeshComponent>(Owner);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetCanEverAffectNavigation(false);
            C->SetupAttachment(M.Body);
            C->SetRelativeTransform(FTransform(Stance,Z(0.,0.,93.993)-Stance.RotateVector(Z(Middle*Fit,0.,0.)),Z(Fit)));
            C->SetSkeletalMesh(Mesh);
            C->SetCastShadow(N<2);
            C->SetBoundsScale(1.35f); // the wings rise above the rest pose
            C->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
            C->SetAnimationMode(EAnimationMode::AnimationSingleNode);
            C->RegisterComponent();
            M.Show(false,true);
        }
        for(auto* C:Dock)C->SetVisibility(false);
        Ready=true;
        Pose(0.,0.);
        UE_LOG(LogTemp,Display,TEXT("VEY flight ready %d height %.2f reach %.2f lateral %.2f"),Site,HeightM,Travel,Clearance);
    }
    void Clear()
    {
        for(auto& M:Flock)if(M.Body)
        {
            M.Bug->DestroyComponent();
            M.Body->DestroyComponent();
            M.Bug=nullptr;M.Body=nullptr;M.Clip=nullptr;
        }
        Ready=false;
    }
    void Rest()
    {
        for(auto& M:Flock){M.Show(false,true);M.Turned=false;}
        for(auto* C:Dock)C->SetVisibility(false);
        if(Ready)Pose(0.,0.);
        for(auto& Pair:Reflectors)Pair.Key->SetRelativeLocation(Pair.Value);
        Elapsed=-1.;
        Delay=FMath::Max(Delay,5.5);
    }
    // Two counter-rotating flocks. The paired sentinels peel off first.
    // The smaller scouts spread out laterally and dip under the parent.
    Z Path(int N,double U)const
    {
        const bool Lead=N<2;
        const int Row=N/2;
        const double T=UE_TWO_PI*FMath::Clamp(U,0.,1.);
        const double Spread=.5-.5*FMath::Cos(T);
        const double Out=FMath::SmoothStep(0.,.13,U)*FMath::SmoothStep(0.,.13,1.-U);
        const double Wobble=U*13.+Site;
        const double Lane=Lead?0.:((Row%2)?1.:-1.)*(.082+Row*.049)*(1.+.4*(FMath::Min(Grow,4.)-1.))+.052*FMath::Sin(Row*2.54+U*21.);
        const double X=-(Travel*(1.-Row*.004)*Spread+Out*(1.46+.19*FMath::Sin(Wobble)));
        const double Y=Clearance*.76*FMath::Sin(T)+Out*(Lane+.19*FMath::Cos(Wobble));
        const double Level=(Lead?1.96:1.96+.19*FMath::Cos(Row*2.4+U*9.))+.27*FMath::Sin(Wobble+.9)+.31*FMath::Cos(T);
        const double Drop=FMath::Lerp(HeightM,Level,Out)-HeightM;
        return Z(X,Y,Drop)*100.;
    }
    void Pose(double Time,double Dt)
    {
        for(int N=0;N<Count;++N)
        {
            auto& M=Flock[N];
            const bool Lead=N<2;
            // Larger ones need more room in the line. The last still lands before the ten seconds are up.
            const double Gap=Grow>1.?.33:0.;
            const double Start=(N%2)*.16+(N/2)*(.047+Gap);
            const double Span=9.52-(N/2)*(.092+Gap);
            const double U=(Time-Start)/Span;
            const bool Flying=U>0. && U<1.;
            M.Show(Lead || Flying || M.Down);
            if(!M.Shown){M.Turned=false;continue;}
            const auto Home=Dock[N%2]->GetRelativeTransform();
            const FQuat Base=Home.GetRotation();
            const double Deploy=FMath::SmoothStep(.021,.155,U)*FMath::SmoothStep(.021,.155,1.-U);
            const double Size=M.Down?M.LieSize:(Lead?Home.GetScale3D().X:(.0166+.00086*(N%4)))*FMath::Lerp(1.,Grow,Deploy);
            const double WingUp=M.Down?0.:FMath::SmoothStep(0.,.07,U)*FMath::SmoothStep(0.,.07,1.-U);
            const Z Pivot(0.,0.,93.993);
            // A resting leader clings to the roost with its back to the street: one on the copper, one on the glass of the pressure
            // gauge. In cm from the middle of SM_Vey_Roost: how far out the surface is, how high, and how far to the side to miss the needle. Its flight starts where it always did.
            constexpr double Skin[]={49.85,46.57},High[]={-17.,13.},Side[]={0.,3.};
            const Z Core=Home.InverseTransformPosition(Centre);
            const double Unit=Home.GetScale3D().X;
            const Z Perch=Home.TransformPosition(Z(Core.X-Skin[N%2]/Unit-Stand,Core.Y+Side[N%2]/Unit,Core.Z+High[N%2]/Unit));
            const Z StartAt=Lead?FMath::Lerp(Perch,Home.TransformPosition(Pivot),Deploy):Centre+Base.RotateVector(Z(-52.,(N-6)*.93,-17.+(N/2)*1.2));
            const Z Place=M.Down?M.LieAt:Flying?StartAt+Base.RotateVector(Path(N,U)):StartAt;
            const Z D=(Path(N,U+.002)-Path(N,U-.002)).GetSafeNormal();
            const double Bank=.43*FMath::Sin(UE_TWO_PI*U+.36)+.087*FMath::Sin(N+U*19.);
            // Local +Z points to the head, local +X is its back.
            const FQuat Clung(Z::UpVector,UE_PI);
            const FQuat Cruise=FRotationMatrix::MakeFromZX(D,Z::UpVector).ToQuat()*FQuat(Z::UpVector,Bank);
            // Leaving the bracket is close to a half turn, where a blend between the two attitudes changes sides at random.
            // Turn toward the one it needs at a limited rate, and start back soon enough to land the right way round.
            const FQuat Aim=U>.01 && U<.93?Cruise:Clung;
            M.Turn=M.Turned?FMath::QInterpConstantTo(M.Turn,Aim,float(Dt),6.f).GetNormalized():Aim;
            M.Turned=!M.Down;
            const FQuat Frame=M.Down?M.LieTurn:Base*M.Turn;
            // Carry the existing sky bounce with the patrol. Keep its power and
            // radius fixed and ease the reflector back to the roof when landing.
            if(Lead && !M.Down && Reflectors.IsValidIndex(N))
            {
                auto& Pair=Reflectors[N];
                const Z Below=Place+Frame.RotateVector(Z(-201.,83.,51.)*Size);
                Pair.Key->SetRelativeLocation(FMath::Lerp(Pair.Value,Below,WingUp));
            }
            M.Body->SetRelativeTransform(FTransform(Frame,Place-Frame.RotateVector(Pivot*Size),Z(Size)));
            // The full mesh is for the loupe. Targets in the gun test never use it, and lamplight fills their wings (M_CicadaWing, Lit).
            if(const int Finest=Grow>1.?1:0;Finest!=M.Finest){M.Bug->OverrideMinLOD(Finest);M.Bug->SetCustomPrimitiveDataFloat(0,float(Finest));M.Finest=Finest;}
            if(M.Down)continue; // StreetGuns.inl lets the wings sink once it has landed
            // Unfold in the first part of the flight, beat a whole number of times, fold again at the end.
            constexpr double Open=.03;
            if(!Flying)
            {
                const double Length=Clips[Sing]->GetPlayLength();
                const double Since=U>=1.?Time-Start-Span:Time>0.?Time-Start:-Delay-Start;
                const double Turns=Since/Length;
                M.Act(Clips[Sing].Get(),(Turns-FMath::FloorToDouble(Turns))*Length);
            }
            else if(U<Open || U>1.-Open)M.Act(Clips[Spread].Get(),FMath::Min(U,1.-U)/Open*Clips[Spread]->GetPlayLength());
            else
            {
                const double Beats=FMath::RoundToDouble((9.6+.31*N)*Span*(1.-2.*Open))*(U-Open)/(1.-2.*Open);
                M.Act(Clips[Fly].Get(),(Beats-FMath::FloorToDouble(Beats))*Clips[Fly]->GetPlayLength());
            }
        }
    }
    void Tick(double Dt,double Distance,UTideAudio* Sound)
    {
        if(!Ready)return;
        if(Elapsed<0.)
        {
            if(Distance>24.)return;
            Delay-=Dt;
            if(Delay>0.){Pose(0.,Dt);return;}
            ++Cycle;
            for(auto& M:Flock)M.Down=false;
            Elapsed=0.;
            Sound->StormCall(Flock[0].Body);
            UE_LOG(LogTemp,Display,TEXT("VEY flight depart %d cycle %d"),Site,Cycle);
        }
        Elapsed+=Dt;
        if(Elapsed>=10.)
        {
            Rest();
            Delay=51.+Key(Site,Cycle)%48;
            UE_LOG(LogTemp,Display,TEXT("VEY flight dock %d next %.1f"),Site,Delay);
        }
        else Pose(Elapsed,Dt);
    }
};

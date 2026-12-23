// A hall owns both castings, the iris and the moving assemblies. Transforms
// stay in the block's local centimetres so origin rebasing is automatic.
struct FStormRig
{
    static constexpr int Count=12;
    struct FMoth
    {
        UStaticMeshComponent* Part[3]={};
        FClockDrive Drive;
        bool Shown=false;
        // Shot down in the gun test (StreetGuns.inl). It lies where it fell, in the block's frame, until the next flight.
        bool Down=false,Landed=false,Still=false;
        Z LieAt=Z::ZeroVector,Speed=Z::ZeroVector,Spin=Z::ZeroVector;
        FQuat LieTurn=FQuat::Identity;
        double LieSize=1.;
        void Show(bool On,bool Force=false)
        {
            if(Force || On!=Shown)
                for(auto* C:Part)if(C)C->SetVisibility(On,true);
            Shown=On;
        }
    };
    FMoth Flock[Count];
    TArray<UStaticMeshComponent*> Dock;
    TArray<TPair<UPointLightComponent*,Z>> Reflectors;
    Z Centre=Z::ZeroVector;
    double HeightM=0,Travel=0,Clearance=0,Delay=0,Elapsed=-1.;
    int Site=0,Cycle=0;
    double Grow=1.; // flies this many times its size: 1 in the city, more as a target in the gun test
    bool Ready=false;

    void Mount(ATidePawn* Owner,UProceduralMeshComponent* Parent,TArray<UStaticMeshComponent*>& Owned)
    {
        if(Dock.Num()!=2)return;
        UStaticMesh* Sections[3];
        UStaticMesh* Scouts[3];
        const TCHAR* Ids[]={TEXT("Carapace"),TEXT("WingL"),TEXT("WingR")};
        for(int K=0;K<3;++K)
        {
            Sections[K]=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Flight/SM_Vey_%s.SM_Vey_%s"),Ids[K],Ids[K]));
            Scouts[K]=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Flight/SM_Vey_Scout%s.SM_Vey_Scout%s"),Ids[K],Ids[K]));
            if(!Sections[K] || Sections[K]->GetMaterial(0)!=Dock[0]->GetMaterial(0))
            {
                UE_LOG(LogTemp,Error,TEXT("VEY missing flight section %s"),Ids[K]);
                return;
            }
        }
        // Scouts share body-space pivots, drive and materials with both leaders.
        // A partial content install can still fly with the original sections.
        for(int K=0;K<3;++K)
            if(!Scouts[K] || Scouts[K]->GetMaterial(0)!=Sections[K]->GetMaterial(0))
            {
                UE_LOG(LogTemp,Warning,TEXT("VEY scout fallback %s"),Ids[K]);
                Scouts[K]=Sections[K];
            }
        for(int N=0;N<Count;++N)for(int K=0;K<3;++K)
        {
            auto* C=NewObject<UStaticMeshComponent>(Owner);
            C->SetMobility(EComponentMobility::Movable);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetCanEverAffectNavigation(false);
            C->SetupAttachment(Parent);
            C->SetStaticMesh(N<2?Sections[K]:Scouts[K]);
            C->SetCastShadow(N<2);
            C->SetVisibility(false);
            C->RegisterComponent();
            Flock[N].Part[K]=C;
            Owned.Add(C);
        }
        for(int N=0;N<Count;N++)
        {
            auto& M=Flock[N];
            M.Drive.Build(Owner,M.Part[0]);
            M.Drive.Theta=1.87*N;
        }
        for(auto* C:Dock)C->SetVisibility(false);
        Ready=true;
        Pose(0.,0.);
        UE_LOG(LogTemp,Display,TEXT("VEY flight ready %d height %.2f reach %.2f lateral %.2f"),Site,HeightM,Travel,Clearance);
    }
    void Rest()
    {
        for(auto& M:Flock)M.Show(false,true);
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
            if(!M.Shown)continue;
            const auto Home=Dock[N%2]->GetRelativeTransform();
            const FQuat Base=Home.GetRotation();
            const double Deploy=FMath::SmoothStep(.021,.155,U)*FMath::SmoothStep(.021,.155,1.-U);
            const double Size=M.Down?M.LieSize:(Lead?Home.GetScale3D().X:(.0166+.00086*(N%4)))*FMath::Lerp(1.,Grow,Deploy);
            const double WingUp=M.Down?0.:FMath::SmoothStep(0.,.07,U)*FMath::SmoothStep(0.,.07,1.-U);
            const Z Pivot(0.,0.,93.993);
            const Z StartAt=Lead?Home.TransformPosition(Pivot):Centre+Base.RotateVector(Z(-52.,(N-6)*.93,-17.+(N/2)*1.2));
            const Z Place=M.Down?M.LieAt:Flying?StartAt+Base.RotateVector(Path(N,U)):StartAt;
            const Z D=(Path(N,U+.002)-Path(N,U-.002)).GetSafeNormal();
            const double Bank=.43*FMath::Sin(UE_TWO_PI*U+.36)+.087*FMath::Sin(N+U*19.);
            // Local +Z points to the head, local -X is the engraved face.
            const FQuat Cruise=Flying?FRotationMatrix::MakeFromZX(D,Z::UpVector).ToQuat()*FQuat(Z::UpVector,Bank):FQuat::Identity;
            const FQuat Frame=M.Down?M.LieTurn:Base*FQuat::Slerp(FQuat::Identity,Cruise,Deploy).GetNormalized();
            // Carry the existing sky bounce with the patrol. Keep its power and
            // radius fixed and ease the reflector back to the roof when landing.
            if(Lead && !M.Down && Reflectors.IsValidIndex(N))
            {
                auto& Pair=Reflectors[N];
                const Z Below=Place+Frame.RotateVector(Z(-201.,83.,51.)*Size);
                Pair.Key->SetRelativeLocation(FMath::Lerp(Pair.Value,Below,WingUp));
            }
            M.Drive.Advance(Dt,WingUp,N);
            const double Beat=M.Drive.Swing;
            for(int K=0;K<3;K++)
            {
                const int Side=K==0?0:K==1?-1:1;
                const Z Hinge(2.,Side*43.,94.);
                const FQuat Joint=Frame*FQuat(Z::UpVector,Side*Beat);
                const Z Origin=Place+Frame.RotateVector((Hinge-Pivot)*Size)-Joint.RotateVector(Hinge*Size);
                M.Part[K]->SetRelativeTransform(FTransform(Joint,Origin,Z(Size)));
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
            Sound->StormCall(Flock[0].Part[0]);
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

    // A centrifugal pace indicator. The sleeve shares the arm pose. Only the
    // needle receives local curve weights, after the hand leader is refreshed.
    TMap<FName,float> PaceKeys;
    FName PaceNames[13];
    double Indicated=0.,Rate=0.;
    bool Calibrate=FParse::Param(FCommandLine::Get(),TEXT("GaugeWitness"));
    bool FitCuffs(ATidePawn* Pawn,UPoseableMeshComponent* Leader)
    {
        USkeletalMesh* Gauge=nullptr;
        const TCHAR* Path=TEXT("/Game/Workshop/Tessera/SK_Tessera");
        if(Patina&&!FParse::Param(FCommandLine::Get(),TEXT("LegacyCuffs"))&&FPackageName::DoesPackageExist(Path))
        {
            Gauge=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Tessera/SK_Tessera.SK_Tessera"));
            if(!Gauge||Gauge->GetMaterials().Num()!=6||Gauge->GetRefSkeleton().GetNum()!=51)return false;
            for(int I=0;I<=12;++I)
            {
                if(I==6)continue;
                const FName Key(*FString::Printf(TEXT("Pace%02d"),I));
                if(!Gauge->FindMorphTarget(Key))return false;
                PaceNames[I]=Key;
                PaceKeys.Add(Key,0.f);
            }
        }
        Cuffs=Garment(Pawn,Leader,TEXT("Cuffs"),Gauge);
        if(Gauge&&Cuffs.IsValid())UE_LOG(LogTemp,Display,TEXT("TESSERA fitted %s / %d pointer keys"),*Gauge->GetName(),PaceKeys.Num());
        return Cuffs.IsValid();
    }
    void PaceTick(double Dt)
    {
        if(!PaceKeys.Num()||!Cuffs.IsValid())return;
        const double Speed=Located?FMath::Clamp(CurrentSpeed/580.,0.,1.):0.;
        const double Target=Review&&Calibrate&&Frame>=140&&Frame<=210?1.:Speed;
        // Bounded substeps keep the hairspring stable through a long frame.
        for(double Left=FMath::Clamp(Dt,0.,.15);Left>0.;)
        {
            const double H=FMath::Min(Left,1./120.);
            Rate+=(130.*(Target-Indicated)-15.*Rate)*H;
            Indicated+=Rate*H;
            if(Indicated<0.||Indicated>1.){Indicated=FMath::Clamp(Indicated,0.,1.);Rate=0.;}
            Left-=H;
        }
        if(!Cuffs->IsVisible())return;
        const double Value=Indicated*12.;
        for(int I=0;I<=12;++I)
            if(I!=6)PaceKeys.FindChecked(PaceNames[I])=float(FMath::Max(0.,1.-FMath::Abs(Value-I)));
        static_cast<USkinnedMeshComponent*>(Cuffs.Get())->UpdateFollowerComponent();
        Cuffs->ApplyAnimationCurvesToComponent(nullptr,&PaceKeys);
        Cuffs->MarkRenderDynamicDataDirty();
        if(Review&&Frame>=0&&Frame%2==0)
            UE_LOG(LogTemp,Display,TEXT("TESSERA pace %d input %.4f dial %.4f"),Frame,Speed,Indicated);
    }

    // Orso Moth keeps the Moth Salt Fish counter on the Old Chimes charter.
    // His body wears Brine's skeleton; the oilskin follows it as a leader pose.
    // The counter reel runs fifteen seconds in five three-second actions:
    // weighing, wrapping, serving, acknowledging a customer and closing up.
    TWeakObjectPtr<USkeletalMeshComponent> Orso;
    TArray<USkeletalMeshComponent*> OrsoClothes;
    UPrimitiveComponent* OrsoStand=nullptr;
    FSpindle OrsoPitch{};
    double OrsoMaps=0.,OrsoSegment=-1.;
    bool OrsoFailed=false;
    static constexpr double MothAction=3.,MothGreeting=3;
    const FSpindle* MothPitch()const
    {
        const auto* B=Blocks.Find({-12,4});
        if(!B || B->LOD!=2 || !B->Mesh)return nullptr;
        for(const auto& Item:B->Pitches)if(Item.Title.StartsWith(TEXT("Moth Salt Fish")))return &Item;
        return nullptr;
    }
    void RetireMoth()
    {
        for(auto* Layer:OrsoClothes)if(Layer)Layer->DestroyComponent();
        OrsoClothes.Reset();
        if(Orso.IsValid())Orso->DestroyComponent();
        Orso=nullptr;OrsoStand=nullptr;OrsoSegment=-1.;
    }
    void SeatMoth()
    {
        if(EmptyFair || OrsoFailed)return;
        const FSpindle* Stall=MothPitch();
        const auto* B=Blocks.Find({-12,4});
        if(!Stall || !B || !B->Mesh){if(Orso.IsValid() || OrsoStand)RetireMoth();return;}
        if(Orso.IsValid() && OrsoStand==B->Mesh)return;
        RetireMoth();
        auto* Body=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Moth/SK_Orso.SK_Orso"));
        auto* Apron=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Moth/SK_Oilskin.SK_Oilskin"));
        auto* Reel=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Workshop/Moth/A_Counter.A_Counter"));
        if(!Body || !Apron || !Reel || Body->GetSkeleton()!=Reel->GetSkeleton() || Apron->GetSkeleton()!=Body->GetSkeleton()
            || Body->GetMorphTargets().Num()!=38 || !FMath::IsNearlyEqual(Reel->GetPlayLength(),15.f,.02f))
        {
            OrsoFailed=true;
            UE_LOG(LogTemp,Error,TEXT("MOTH failed binding body %d apron %d reel %d"),Body!=nullptr,Apron!=nullptr,Reel!=nullptr);
            return;
        }
        // The vendor side is away from the street. The counter top is 0.94 m
        // for the salt fish trade; his hands reach forward over it.
        OrsoPitch=*Stall;
        const V Inward=Left(Stall->Axis);
        const V Foot=Stall->Centre+Inward*1.02;
        const Z Local(Foot-B->Site,Height(Foot));
        // The Brine rig looks down its local +Y. Turn that towards the street.
        const double Yaw=Z(-Stall->Axis,0).Rotation().Yaw;
        auto* C=NewObject<USkeletalMeshComponent>(Pawn);
        C->SetupAttachment(B->Mesh);
        C->SetRelativeLocationAndRotation(Local*100.,FRotator(0,Yaw,0));
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetCanEverAffectNavigation(false);
        C->SetSkeletalMesh(Body);
        C->SetCastShadow(true);
        C->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        C->RegisterComponent();
        C->PrestreamTextures(12.f,false);
        // Brine's modular garments under the apron, as the Blender studies dressed him.
        auto Wear=[&](USkeletalMesh* Garment,const TCHAR* Name)
        {
            if(!Garment || Garment->GetSkeleton()!=Body->GetSkeleton()){UE_LOG(LogTemp,Error,TEXT("MOTH failed garment %s"),Name);return false;}
            auto* Layer=NewObject<USkeletalMeshComponent>(Pawn);
            Layer->SetupAttachment(C);
            Layer->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Layer->SetCanEverAffectNavigation(false);
            Layer->SetSkeletalMesh(Garment);
            Layer->SetCastShadow(true);
            Layer->RegisterComponent();Layer->SetLeaderPoseComponent(C);
            Layer->PrestreamTextures(12.f,false);
            OrsoClothes.Add(Layer);
            return true;
        };
        for(const TCHAR* Part:{TEXT("Legs"),TEXT("Boot"),TEXT("Coat"),TEXT("Sleeves"),TEXT("Gloves")})
            if(!Wear(LoadObject<USkeletalMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Player/Brine/SK_Rigger_%s.SK_Rigger_%s"),Part,Part)),Part))
            {OrsoFailed=true;RetireMoth();C->DestroyComponent();return;}
        if(!Wear(Apron,TEXT("Oilskin"))){OrsoFailed=true;RetireMoth();C->DestroyComponent();return;}
        C->PlayAnimation(Reel,true);
        C->SetPosition(float(Key(Stall->Seed,7,41)%15),false);
        Orso=C;OrsoStand=B->Mesh;OrsoMaps=0.;
        UE_LOG(LogTemp,Display,TEXT("MOTH rig %s bones %d morphs %d layers %d duration %.2f at %s yaw %.1f"),
            *Stall->Title,C->GetNumBones(),Body->GetMorphTargets().Num(),OrsoClothes.Num(),Reel->GetPlayLength(),*Foot.ToString(),Yaw);
    }
    // Hold the skin and oilskin maps resident while the player is in the
    // square, in the same way the stock on the counters is kept sharp.
    void MothTextures(TArray<UTexture*>& Maps)const
    {
        if(!Orso.IsValid())return;
        TArray<USkeletalMeshComponent*> Parts=OrsoClothes;
        Parts.Add(Orso.Get());
        for(auto* Part:Parts)
        {
            if(!Part)continue;
            for(int I=0;I<Part->GetNumMaterials();++I)
            {
                auto* Material=Part->GetMaterial(I);
                if(!Material)continue;
                TArray<UTexture*> Tiles;
                Material->GetUsedTextures(Tiles);
                for(auto* Tile:Tiles)Maps.AddUnique(Tile);
            }
        }
    }
    void TendMoth()
    {
        SeatMoth();
        if(!Orso.IsValid())return;
        const double Now=FPlatformTime::Seconds();
        // The stock on the counters streams first; his maps follow once it is settled.
        if((OrsoPitch.Centre-Here).Size()<24. && Now>=OrsoMaps && StockRefresh-Now>.5)
        {
            OrsoMaps=Now+2.7;
            TArray<UTexture*> Maps;
            MothTextures(Maps);
            for(auto* Tex:Maps)if(auto* Map=Cast<UTexture2D>(Tex))
            {
                Map->SetForceMipLevelsToBeResident(7.f);
                if(Map->IsStreamable() && !Map->HasPendingInitOrStreaming() && !Map->IsFullyStreamedIn())
                    Map->StreamIn(Map->GetNumMips(),true);
                if(!Map->IsFullyStreamedIn())OrsoMaps=Now+.16;
            }
        }
        // A customer at the counter is met with the greeting. The cut happens
        // on the shared rest between actions, so no limb jumps.
        const FSpindle* Near=NearPitch();
        const bool Customer=Near && Near->Title==OrsoPitch.Title;
        const double At=Orso->GetPosition();
        const double Segment=FMath::Floor(At/MothAction);
        if(OrsoSegment<0.)OrsoSegment=Segment;
        if(Segment!=OrsoSegment)
        {
            OrsoSegment=Segment;
            if(Customer && Segment!=MothGreeting)Orso->SetPosition(float(MothGreeting*MothAction+(At-Segment*MothAction)),false);
            else if(!Customer && Segment==MothGreeting && (Key(int(Now*7.),OrsoPitch.Seed,19)%3))
                Orso->SetPosition(float(4.*MothAction+(At-Segment*MothAction)),false);
            OrsoSegment=FMath::Floor(Orso->GetPosition()/MothAction);
        }
    }

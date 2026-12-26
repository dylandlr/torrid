    // The market day for the Old Chimes visitor. Twelve minutes to a day,
    // four to a phase, unless -MarketPhase=Morning|Midday|Evening fixes it.
    // The visitor arrives at midday trade; evening and then morning follow.
    // The story game's time and saves are untouched; only the charter
    // blocks read the phase while they build.
    static constexpr double MarketDay=720.;
    double MarketStart=FPlatformTime::Seconds()-MarketDay/3.;
    double MarketBorn=FPlatformTime::Seconds();
    int MarketFixed=ReadMarketPhase();
    static int ReadMarketPhase()
    {
        FString Name;
        if(!FParse::Value(FCommandLine::Get(),TEXT("MarketPhase="),Name))return -1;
        const int Phase=Name.StartsWith(TEXT("Morn"))?MarketMorning:Name.StartsWith(TEXT("Even"))?MarketEvening:MarketMidday;
        GMarketPhase=Phase;
        return Phase;
    }
    int MarketClock()const
    {
        if(MarketFixed>=0)return MarketFixed;
        const double Day=FMath::Fmod(FPlatformTime::Seconds()-MarketStart,MarketDay)/MarketDay;
        return Day<1./3.?MarketMorning:Day<2./3.?MarketMidday:MarketEvening;
    }
    // The phase as its switch spells it, so each 'MOTH market <phase>' turn line is a whole line a log reader can
    // match, and the same word as -MarketPhase takes: Morning (deliveries), Midday (trade), Evening (cleanup).
    static const TCHAR* MarketName(int Phase){return Phase==MarketMorning?TEXT("Morning"):Phase==MarketEvening?TEXT("Evening"):TEXT("Midday");}
    // The first tick of the market opens the day. On the free clock it starts the day here, at midday, rather than
    // when the borough was made, so the turns come 240 s and 480 s after this line however long the city took to
    // load; with -MarketPhase the phase is fixed and only logged. Either way the day's first phase is logged as a
    // whole 'MOTH market <phase>' line, like each turn after it. The charter blocks were built in this phase, so
    // nothing is rebuilt; if the phase differs (a stale phase from an earlier visit), TurnMarket turns it next.
    bool MarketOpened=false;
    double MarketOpenedAt=0.;
    void OpenMarket()
    {
        if(MarketOpened)return;
        MarketOpened=true;
        MarketOpenedAt=FPlatformTime::Seconds();
        if(MarketFixed<0)MarketStart=MarketOpenedAt-MarketDay/3.;
        if(MarketClock()==GMarketPhase)UE_LOG(LogTemp,Display,TEXT("MOTH market %s"),MarketName(GMarketPhase));
    }
    // When the phase turns, the three charter parcels build again with the
    // new stock, cart and canopy. Nothing else in the city is touched. The
    // turn logs one 'MOTH market retire X,Y built|absent' line a charter key
    // and 'MOTH market rebuilt N evicted M': the blocks the street stream
    // built and dropped while it put them back, so a log shows what turned.
    void TurnMarket()
    {
        const int Phase=MarketClock();
        if(Phase==GMarketPhase)return;
        GMarketPhase=Phase;
        UE_LOG(LogTemp,Display,TEXT("MOTH market %s"),MarketName(Phase));
        bool Rebuild=false;
        for(const FIntPoint& Key:{FIntPoint(-12,4),FIntPoint(-12,3),FIntPoint(-11,3)})
        {
            auto* B=Blocks.Find(Key);
            UE_LOG(LogTemp,Display,TEXT("MOTH market retire %d,%d %s"),Key.X,Key.Y,B?TEXT("built"):TEXT("absent"));
            if(B){B->Retire();Blocks.Remove(Key);Rebuild=true;}
        }
        const int GeneratedBefore=Generated,EvictedBefore=Evicted;
        if(Rebuild && Floor<0)Stream(true);
        UE_LOG(LogTemp,Display,TEXT("MOTH market rebuilt %d evicted %d"),Generated-GeneratedBefore,Evicted-EvictedBefore);
    }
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
    // The brine helper on the counter. A 12-tooth pinion on the crank shaft
    // drives a 24-tooth wheel on the salt drum; one shaft angle moves it all.
    TArray<UProceduralMeshComponent*> Helper;
    double HelperTheta=0.,HelperLast=0.;
    FTransform HelperFrame;
    static constexpr double HelperX=1.12,HelperY=.28,HelperZ=.938+.18,HelperPitch=.0035;
    void BuildHelper(const FSpindle& Stall,const FBrick& B)
    {
        using Lathe=FServiceChassis::FLathe;
        constexpr uint32 Gold=0xF2B34B,Steel=0xDDE2DC,Oxide=0x293538,Zinc=0x8fa3a4;
        const Z X=Z::ForwardVector;
        for(int I=0;I<2;++I)
        {
            FBrick Blank;FPen Pen(Blank);
            const int Teeth=I?24:12;
            const double R=HelperPitch*Teeth;
            Lathe Rim(Pen,Z::ZeroVector,X,Teeth*2);
            Rim.Turn(-.006,R-.008,.006,R-.008,Gold);
            Rim.Turn(.006,R-.008,.006,R-.022,Gold);
            Rim.Turn(.006,R-.022,-.006,R-.022,Gold);
            Rim.Turn(-.006,R-.022,-.006,R-.008,Gold);
            for(int T=0;T<Teeth;T++)
            {
                const double Angle=UE_TWO_PI*(T+(I?.5:0.))/Teeth;
                const Z Ray(0,FMath::Cos(Angle),FMath::Sin(Angle)),Side=Z::CrossProduct(X,Ray);
                Pen.Prism(Ray*(R-.002),X*.0055,Ray*.008,Side*.0042,Gold,1,0.);
                if(T%(Teeth/4)==0)Pen.Beam(Z::ZeroVector,Ray*(R-.016),.007,Gold);
            }
            Lathe(Pen,Z::ZeroVector,X,10).Solid(-.135,.135,.007,Steel);
            if(!I)
            {
                // Crank arm and turned handle at the winding end.
                Pen.Box(.145,0,.028,.012,.016,.068,Gold,1);
                Lathe(Pen,Z(.145,0,.058),X,10).Solid(0.,.045,.009,Oxide);
            }
            else
            {
                Lathe Drum(Pen,Z::ZeroVector,X,16);
                Drum.Solid(-.1,.1,.068,Zinc);
                for(double A:{-.095,-.005,.085})Drum.Turn(A,.071,A+.01,.071,Oxide);
                for(int K=0;K<8;++K)
                {
                    const double Angle=UE_TWO_PI*K/8.;
                    Pen.Beam(Z(-.09,.072*FMath::Cos(Angle),.072*FMath::Sin(Angle)),Z(.09,.072*FMath::Cos(Angle),.072*FMath::Sin(Angle)),.008,Oxide);
                }
            }
            Pen.Finish(Pawn,V::ZeroVector);
            auto* Piece=Blank.Mesh;
            Piece->AttachToComponent(B.Mesh,FAttachmentTransformRules::SnapToTargetIncludingScale);
            Piece->SetCullDistance(3200.f);
            Helper.Add(Piece);
        }
        HelperFrame=FTransform(FRotator(0,Z(Stall.Axis,0).Rotation().Yaw,0),Z(Stall.Centre-B.Site,Height(Stall.Centre))*100.);
        HelperLast=FPlatformTime::Seconds();
        PoseHelper();
    }
    void PoseHelper()
    {
        if(Helper.Num()!=2)return;
        const Z Pinion(HelperX,HelperY+HelperPitch*36.,HelperZ),Wheel(HelperX,HelperY,HelperZ);
        Helper[0]->SetRelativeTransform(FTransform(FQuat(Z::ForwardVector,HelperTheta),Pinion*100.)*HelperFrame);
        Helper[1]->SetRelativeTransform(FTransform(FQuat(Z::ForwardVector,-HelperTheta*.5),Wheel*100.)*HelperFrame);
    }
    // The brine helper's job is Orso's brine trays, and its day follows the
    // market's. Morning deliveries: it pumps brine up to fill the trays, long
    // strokes with short rests. Midday trade: slow top-ups, a short stroke and
    // a long rest. Evening cleanup: the shaft runs backwards and flushes the
    // trays down to the drain. A shut brine valve stands it still.
    bool BrineValve=true,HelperTurning=false;
    double HelperDuty=0.;
    void TurnHelper()
    {
        if(Helper.Num()!=2)return;
        const double Now=FPlatformTime::Seconds(),Dt=FMath::Min(Now-HelperLast,.25);
        HelperLast=Now;
        // Seconds turning, seconds resting and shaft speed for morning, midday and evening.
        const int Phase=GMarketPhase;
        constexpr double Pump[3]={8.,3.,6.},Gap[3]={1.5,9.,2.5},Speed[3]={1.15,.55,-1.6};
        HelperDuty=FMath::Fmod(HelperDuty+Dt,Pump[Phase]+Gap[Phase]);
        HelperTurning=BrineValve && HelperDuty<Pump[Phase];
        // A hand crank's pace with the load of the drum coming round.
        if(HelperTurning)HelperTheta=FMath::Fmod(HelperTheta+Dt*Speed[Phase]*(1.+.26*FMath::Sin(HelperTheta)),4.*UE_TWO_PI);
        PoseHelper();
    }
    // Whether the visitor stands within Reach metres of a part and looks at it.
    bool LooksAt(const USceneComponent* Part,double Reach)const
    {
        if(!Part)return false;
        const Z Sight=Part->GetComponentLocation()-CopperEye();
        return Sight.Size()<Reach*100. && Z::DotProduct(Sight.GetSafeNormal(),Look.Vector())>.9;
    }
    // G at the helper: the brine valve between the trays and the drum.
    bool WorkBrineValve()
    {
        BrineValve=!BrineValve;
        Notice=BrineValve?TEXT("Brine valve open     /     The helper takes up its round again"):TEXT("Brine valve shut     /     The drum stands until the valve opens");
        NoticeTime=4.;
        UE_LOG(LogTemp,Display,TEXT("MOTH brine valve %s phase %s"),BrineValve?TEXT("open"):TEXT("shut"),MarketName(GMarketPhase));
        return true;
    }
    // R at the helper: what it is, what its day asks of it and what it is doing now.
    void InspectHelper()
    {
        const TCHAR* Duties[3]={TEXT("Morning: pumping brine up to fill the trays"),
            TEXT("Midday: slow top-ups, long rests between strokes"),TEXT("Evening: running backwards to flush the trays down")};
        Notice=FString::Printf(TEXT("Brine helper     12-tooth crank pinion, 24-tooth salt drum     %s     Valve %s, %s"),
            Duties[GMarketPhase],BrineValve?TEXT("open"):TEXT("shut"),HelperTurning?TEXT("turning"):TEXT("resting"));
        NoticeTime=7.;
        UE_LOG(LogTemp,Display,TEXT("MOTH helper inspected phase %s valve %d turning %d"),MarketName(GMarketPhase),BrineValve,HelperTurning);
    }
    // Brine and salt as projected decals: one pair over the counter top, one
    // pair over the paving behind it. No triangles; two 2K masks.
    TArray<UDecalComponent*> Stains;
    void DressDecals(const FSpindle& Stall,const FBrick& B)
    {
        auto* Brine=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Workshop/Moth/M_Brine_Decal.M_Brine_Decal"));
        auto* Salt=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Workshop/Moth/M_Salt_Decal.M_Salt_Decal"));
        if(!Brine || !Salt){UE_LOG(LogTemp,Error,TEXT("MOTH decals missing"));return;}
        const FTransform Frame(FRotator(0,Z(Stall.Axis,0).Rotation().Yaw,0),Z(Stall.Centre-B.Site,Height(Stall.Centre))*100.);
        auto Lay=[&](UMaterialInterface* Material,double X,double Y,double H,double W,double D,double Depth,double Turn,int Order)
        {
            auto* Decal=NewObject<UDecalComponent>(Pawn);
            Decal->SetupAttachment(B.Mesh);
            Decal->SetDecalMaterial(Material);
            Decal->DecalSize=Z(Depth*50.,W*50.,D*50.);
            Decal->SortOrder=Order;
            Decal->SetFadeScreenSize(.002f);
            Decal->SetRelativeTransform(FTransform(FRotator(-90.,Turn,0.),Z(X,Y,H)*100.)*Frame);
            Decal->RegisterComponent();
            Stains.Add(Decal);
        };
        const double Tall=.938;
        Lay(Brine,0.,0.,Tall+.02,2.5,1.02,.2,0.,10);
        Lay(Salt,0.,.02,Tall+.02,2.5,1.02,.2,180.,11);
        Lay(Brine,.3,.95,.19,1.7,.8,.1,37.,10);
        Lay(Salt,-.2,1.05,.19,3.2,.6,.1,205.,11);
        UE_LOG(LogTemp,Display,TEXT("MOTH decals %d"),Stains.Num());
    }
    void RetireMoth()
    {
        RetireTowerLife();
        RetireMarketAudio();
        for(auto* Decal:Stains)if(Decal)Decal->DestroyComponent();
        Stains.Reset();
        RetireVendors();
        RetirePorter();
        for(auto* Piece:Helper)if(Piece)Piece->DestroyComponent();
        Helper.Reset();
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
        BuildHelper(*Stall,*B);
        DressDecals(*Stall,*B);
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
    // -SpindleCentre moves the visitor from the fish stall to the middle of
    // the main parcel, looking back at it, for frame time at the market centre.
    bool CentreStand=FParse::Param(FCommandLine::Get(),TEXT("SpindleCentre"));
    void StandAtCentre()
    {
        if(!CentreStand)return;
        const auto* B=Blocks.Find({-12,4});
        const FSpindle* Stall=MothPitch();
        if(!B || B->LOD!=2 || !Stall)return;
        CentreStand=false;
        const V Aim=(Stall->Centre-B->Site).GetSafeNormal();
        Here=B->Site+Aim*(B->Pitches.Num()?2.:0.);
        Look=FRotator(-6.,Z(Aim,0).Rotation().Yaw,0.);
        Stream(true);
        UE_LOG(LogTemp,Display,TEXT("MOTH centre %s %.1f"),*Here.ToString(),Look.Yaw);
    }
    // Night falls with the evening phase, or at any phase with -MarketNight.
    // The sun sits at a dusk angle and Animate dims it with the sky and the
    // fog through NightHour; the ambient falls, the exposure opens for night
    // and every lantern already in the city burns brighter. Unattended runs
    // on the free clock stay in daylight so other captures do not change.
    // The story game's own light rig is untouched; this is the visitor only.
    bool NightStand=FParse::Param(FCommandLine::Get(),TEXT("MarketNight"));
    int NightShown=-1;
    void NightLight()
    {
        if(!Pawn->Sun || !Pawn->Ambient)return;
        const bool Nightfall=NightStand || (GMarketPhase==MarketEvening && (MarketFixed>=0 || !FApp::IsUnattended()));
        if(int(Nightfall)==NightShown)return;
        NightShown=Nightfall;
        Pawn->NightHour=Nightfall?1.f:0.f;
        Pawn->Sun->SetRelativeRotation(Nightfall?FRotator(-5.,236.,0.):FRotator(-32,223,0));
        Pawn->Sun->SetLightColor(Nightfall?FLinearColor(.46f,.55f,.92f):FLinearColor(1.f,.743f,.496f));
        Pawn->Ambient->SetIntensity(Nightfall?.11f:.82f);
        Pawn->Eye->PostProcessSettings.AutoExposureBias=Nightfall?1.1f:-.90f;
        // Finish lights a block's lanterns first, so they lead its BounceLights.
        int Lit=0;
        for(auto& Pair:Blocks)
            for(int I=0;I<Pair.Value.Lanterns.Num() && I<Pair.Value.BounceLights.Num();++I)
            {Pair.Value.BounceLights[I]->SetIntensity(Nightfall?FBrick::LanternNight:FBrick::LanternDay);++Lit;}
        UE_LOG(LogTemp,Display,TEXT("MOTH night %d sun %s lanterns %d exposure %.2f"),int(Nightfall),*Pawn->Sun->GetRelativeRotation().ToString(),Lit,Pawn->Eye->PostProcessSettings.AutoExposureBias);
    }
    // The arrival along the kerb from the tram side: sixteen metres up the
    // row on the street side, the eye raised to 4.2 m so the crowns clear the
    // frame and no passer-by fills the foreground.
    static constexpr double TramEye=4.2;
    bool TramApproach(const FSpindle& Stall)
    {
        for(double Step:{0.,2.,-2.,4.,-4.,6.})
        {
            Here=Stall.Centre+Stall.Axis*(16.+Step)-Left(Stall.Axis)*5.2;
            if(!Allowed(Here,false))continue;
            Look=FRotator(13.,Z(-Stall.Axis,0).Rotation().Yaw,0.);
            Stream(true);
            return true;
        }
        return false;
    }
    void TendMoth()
    {
        TurnMarket();
        NightLight();
        StandAtCentre();
        SeatMoth();
        TendVendors();
        TendPorter();
        TendCart();
        TendExchange();
        TendTowerLife();
        if(!Orso.IsValid())return;
        TurnHelper();
        TendMarketAudio();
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
        // A customer at the counter is met with the greeting. Otherwise the
        // phase picks the work: weighing and wrapping in the morning, trade
        // at midday, closing up in the evening. Every cut happens on the
        // shared rest between actions, so no limb jumps.
        const FSpindle* Near=NearPitch();
        const bool Customer=(Near && Near->Title==OrsoPitch.Title) || PorterBeat;
        const double At=Orso->GetPosition();
        const double Segment=FMath::Floor(At/MothAction);
        if(OrsoSegment<0.)OrsoSegment=Segment;
        if(Segment!=OrsoSegment)
        {
            OrsoSegment=Segment;
            const int Phase=GMarketPhase;
            const int Work[3][3]={{0,1,0},{1,2,3},{4,1,4}};
            const bool Fits=Segment==Work[Phase][0] || Segment==Work[Phase][1] || Segment==Work[Phase][2];
            const double Rest=At-Segment*MothAction;
            if(Customer && Segment!=MothGreeting)Orso->SetPosition(float(MothGreeting*MothAction+Rest),false);
            else if(!Customer && !Fits && (Key(int(Now*7.),OrsoPitch.Seed,19)%4))
                Orso->SetPosition(float(Work[Phase][Key(int(Now*13.),OrsoPitch.Seed,23)%3]*MothAction+Rest),false);
            OrsoSegment=FMath::Floor(Orso->GetPosition()/MothAction);
        }
    }

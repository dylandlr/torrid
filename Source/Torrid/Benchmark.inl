    // The Old Chimes benchmark. A continuous five-minute route from the Tram 02
    // approach through Orso's counter, the ice cart, the other three trades,
    // a public tap and the skyline, filmed at twelve frames a second with a
    // check at every stop. -SpindleCheck -SpindleBench [-MarketPhase=..] [-MarketNight]
    const bool BenchReview=FParse::Param(FCommandLine::Get(),TEXT("SpindleBench"));
    static constexpr int BenchRate=12,BenchSeconds=300;
    struct FBenchStop { const TCHAR* Name; double Start; int Trade; };
    static constexpr FBenchStop BenchRoute[]={
        {TEXT("Tram 02 approach"),0.,-1},{TEXT("Market row"),28.,-2},{TEXT("Orso's counter"),58.,0},
        {TEXT("Ice cart"),98.,-3},{TEXT("Pear house"),122.,1},{TEXT("Pottery"),152.,2},
        {TEXT("Instruments"),182.,3},{TEXT("Public tap"),214.,-4},{TEXT("Skyline"),250.,-5}};
    // Sums the main submix while a stop holds: the route's own mixer recording.
    struct FBenchMeter : public ISubmixBufferListener
    {
        std::atomic<int32> Buffers{0};
        double Left=0.,Right=0.;
        std::atomic<bool> Open{false};
        void OnNewSubmixBuffer(const USoundSubmix*,float* Data,int32 Count,int32 Channels,int32,double) override
        {
            if(!Open.load() || Channels<2)return;
            Buffers.fetch_add(1);
            for(int32 I=0;I+1<Count;I+=Channels){Left+=FMath::Square(double(Data[I]));Right+=FMath::Square(double(Data[I+1]));}
        }
        const FString& GetListenerName() const override { static const FString Name(TEXT("OldChimesBench")); return Name; }
    };
    TSharedPtr<FBenchMeter,ESPMode::ThreadSafe> BenchMeter;
    void BenchMeterOn(bool On)
    {
        auto* Device=Pawn->GetWorld()->GetAudioDeviceRaw();
        if(!Device)return;
        if(!BenchMeter)
        {
            FApp::SetUnfocusedVolumeMultiplier(1.f);
            BenchMeter=MakeShared<FBenchMeter,ESPMode::ThreadSafe>();
            Device->RegisterSubmixBufferListener(BenchMeter.ToSharedRef(),Device->GetMainSubmixObject());
        }
        if(!On){BenchMeter->Open.store(false);return;}
        BenchMeter->Left=BenchMeter->Right=0.;BenchMeter->Buffers.store(0);BenchMeter->Open.store(true);
    }
    int BenchFrame=0,BenchStopAt=-1;
    double BenchScoreOnly=0.;
    // Bell strikes are not market loops, so the hush leaves them on; count them in each window.
    int BenchStrikesMark=0,BenchStrikesScore=0;
    double BenchWall=0.;
    TArray<double> BenchTimes;
    Z BenchEyeA,BenchEyeB;FRotator BenchAimA,BenchAimB;float BenchFovA=70.f,BenchFovB=70.f;
    bool BenchFirst=true;
    bool BenchStand(int Index,Z& Eye,FRotator& Aim,float& Fov)
    {
        const FBenchStop& Stop=BenchRoute[Index];
        auto* B=Blocks.Find({-12,4});
        if(!B || B->LOD!=2)return false;
        auto PitchEye=[&](const FSpindle& Pitch,double X,double Y,double H0)
        {
            const V U=Pitch.Axis,W=Left(U);
            const Z Root=Anchor+Z(Pitch.Centre-Shift,Height(Pitch.Centre))*100.;
            return Root+Z(U*X+W*Y,H0)*100.;
        };
        auto StandAt=[&](const FSpindle& Pitch,double Back)
        {
            const V Aim2=Left(Pitch.Axis);
            Here=Pitch.Centre-Aim2*Back;
            Look=FRotator(-10.,Z(Aim2,0).Rotation().Yaw,0.);
            Stream(true);
        };
        if(Stop.Trade==-1)
        {
            if(!MothPitch() || !TramApproach(*MothPitch()))return false;
            Eye=Anchor+Z(Here-Shift,Height(Here)+.14+TramEye)*100.;Aim=Look;Fov=74.f;
            return true;
        }
        const FSpindle* Moth=MothPitch();
        if(!Moth)return false;
        if(Stop.Trade==-2)
        {
            StandAt(*Moth,2.24);FocusPitch=*Moth;
            Eye=PitchEye(*Moth,3.13,-6.1,1.77);Aim=(PitchEye(*Moth,0,0,2.19)-Eye).Rotation();Fov=72.f;
            return true;
        }
        if(Stop.Trade==0)
        {
            StandAt(*Moth,2.5);FocusPitch=*Moth;Look.Pitch=-4.;
            Eye=PitchEye(*Moth,.18,-2.5,1.66);Aim=(PitchEye(*Moth,0.,1.02,1.5)-Eye).Rotation();Fov=58.f;
            return true;
        }
        if(Stop.Trade==-3)
        {
            StandAt(*Moth,2.5);Here=Moth->Centre+Moth->Axis*(-2.3)-Left(Moth->Axis)*2.6;Stream(true);
            Eye=PitchEye(*Moth,-2.2,-2.9,1.62);Aim=(PitchEye(*Moth,-3.3,.45,.75)-Eye).Rotation();Fov=62.f;
            return true;
        }
        if(Stop.Trade>0)
        {
            if(!FindPitch(Stop.Trade))return false;
            Eye=PitchEye(FocusPitch,-.34,-2.19,1.76);Aim=(PitchEye(FocusPitch,.055,0,1.231)-Eye).Rotation();Fov=70.f;
            return true;
        }
        if(Stop.Trade==-4)
        {
            if(B->Fans.IsEmpty())return false;
            FocusPitch.Centre=B->Fans[0];
            FocusPitch.Axis=Left((FocusPitch.Centre-B->Site).GetSafeNormal());
            Here=FocusPitch.Centre-Left(FocusPitch.Axis)*2.;
            Look=FRotator(-22.,Z(Left(FocusPitch.Axis),0).Rotation().Yaw,0.);
            Stream(true);
            Eye=PitchEye(FocusPitch,-.45,-3.39,1.52);Aim=(PitchEye(FocusPitch,-.63,-.5,1.31)-Eye).Rotation();Fov=79.f;
            return true;
        }
        // Skyline: from the park centre, looking up over the market towards the towers.
        // Step back along the same view line until the spot clears the cistern beds.
        const V Out=(Moth->Centre-B->Site).GetSafeNormal();
        for(double Back:{6.,6.5,7.,7.5,8.,8.5})
        {
            Here=B->Site-Out*Back;
            if(Allowed(Here,false))break;
        }
        Look=FRotator(14.,Z(Out,0).Rotation().Yaw,0.);
        Stream(true);
        Eye=Anchor+Z(Here-Shift,Height(Here)+.14+1.7)*100.;Aim=Look;Fov=66.f;
        return true;
    }
    static double BenchEase(double T){T=FMath::Clamp(T,0.,1.);return T*T*(3.-2.*T);}
    void BenchReport(int Index)
    {
        const FBenchStop& Stop=BenchRoute[Index];
        double Mean=0.,P95=0.;
        if(BenchTimes.Num())
        {
            for(double T:BenchTimes)Mean+=T;
            Mean/=BenchTimes.Num();
            BenchTimes.Sort();
            P95=BenchTimes[FMath::Clamp(int(BenchTimes.Num()*.95)-1,0,BenchTimes.Num()-1)];
        }
        // Residency of everything the stop looks at, and any engine fallback material.
        // Vendors are counted apart: their background tier asks for lower mips on purpose.
        int Maps=0,Resident=0,Fallback=0,VendorMaps=0,VendorResident=0;
        auto Scan=[&](UMaterialInterface* Material,bool Vendor=false)
        {
            if(!Material)return;
            const FString Name=Material->GetName();
            if(Name.Contains(TEXT("WorldGridMaterial")) || Name==TEXT("DefaultMaterial"))++Fallback;
            TArray<UTexture*> Tiles;
            Material->GetUsedTextures(Tiles);
            for(auto* Tile:Tiles)if(auto* Map=Cast<UTexture2D>(Tile))
            {
                (Vendor?VendorMaps:Maps)++;
                if(Map->GetNumResidentMips()==Map->GetNumMips())(Vendor?VendorResident:Resident)++;
            }
        };
        const Z EyeAt=CopperEye();
        if(auto* B=Blocks.Find({-12,4}))
            for(auto* Unit:B->Exhibits)if(Z::DistSquared2D(EyeAt,Unit->GetComponentLocation())<900.*900.)Scan(Unit->GetMaterial(0));
        TArray<UTexture*> Skin;
        if(Stop.Trade==0 && Orso.IsValid())
        {
            MothTextures(Skin);
            for(auto* Tex:Skin)if(auto* Map=Cast<UTexture2D>(Tex)){++Maps;if(Map->GetNumResidentMips()==Map->GetNumMips())++Resident;}
        }
        for(auto& Vendor:Vendors)if(Vendor.Body.IsValid() && (Vendor.Foot-Here).Size()<9.)
            for(int I=0;I<Vendor.Body->GetNumMaterials();++I)Scan(Vendor.Body->GetMaterial(I),true);
        const FSpindle* Near=NearPitch();
        const bool Counter=Stop.Trade>=0;
        const bool Prompt=Counter?(Near && Near->Trade==Stop.Trade):true;
        const bool Stand=Allowed(Here,false);
        const bool Solid=!Counter || !Allowed(FocusPitch.Centre,false);
        UE_LOG(LogTemp,Display,TEXT("BENCH stop %d %s frame %d stand %d counter %d prompt %d receipts %d maps %d/%d vendors %d/%d fallback %d ms %.2f p95 %.2f notice %s"),
            Index,Stop.Name,BenchFrame,Stand,Solid,Prompt,Impressions(),Resident,Maps,VendorResident,VendorMaps,Fallback,Mean,P95,*Notice.Left(60));
        UE_LOG(LogTemp,Display,TEXT("BENCH audio %d %s"),Index,*MarketAudioReport());
        UE_LOG(LogTemp,Display,TEXT("BENCH towers %d live %d strikes %d hoists %d wind %.2f"),Index,TowerPieces.Num(),TowerStrikesHeard,HoistCycles,MarketWind);
        if(BenchMeter)
        {
            BenchMeter->Open.store(false);
            const int32 N=BenchMeter->Buffers.load();
            UE_LOG(LogTemp,Display,TEXT("BENCH mixer %d buffers %d rms %.5f %.5f"),Index,N,N?FMath::Sqrt(BenchMeter->Left/N/256.):0.,N?FMath::Sqrt(BenchMeter->Right/N/256.):0.);
        }
        BenchTimes.Reset();
    }
    void RunBench()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        auto Fail=[](const TCHAR* Why){UE_LOG(LogTemp,Error,TEXT("BENCH fail %s"),Why);FPlatformMisc::RequestExit(false);};
        const double Now=FPlatformTime::Seconds();
        if(BenchWall>0.)BenchTimes.Add((Now-BenchWall)*1000.);
        BenchWall=Now;
        const int N=BenchFrame;
        const double T=double(N)/BenchRate;
        if(N==0){Ride(1);}
        if(T>=BenchSeconds)
        {
            BenchReport(BenchStopAt);
            UE_LOG(LogTemp,Display,TEXT("BENCH complete frames %d receipts %d phase %s"),N,Impressions(),MarketName(GMarketPhase));
            FPlatformMisc::RequestExit(false);return;
        }
        int Index=0;
        for(int I=0;I<UE_ARRAY_COUNT(BenchRoute);++I)if(T>=BenchRoute[I].Start)Index=I;
        if(Index!=BenchStopAt)
        {
            if(BenchStopAt>=0)BenchReport(BenchStopAt);
            BenchStopAt=Index;
            BenchEyeA=BenchEyeB;BenchAimA=BenchAimB;BenchFovA=BenchFovB;
            if(!BenchStand(Index,BenchEyeB,BenchAimB,BenchFovB)){Fail(BenchRoute[Index].Name);return;}
            if(BenchFirst){BenchEyeA=BenchEyeB;BenchAimA=BenchAimB;BenchFovA=BenchFovB;BenchFirst=false;}
            UE_LOG(LogTemp,Display,TEXT("BENCH arrive %d %s %s"),Index,BenchRoute[Index].Name,*Here.ToString());
            BenchMeterOn(true);
        }
        FocusStock();TickCopper(1./BenchRate);ReviewDockets(1./BenchRate);
        const FBenchStop& Stop=BenchRoute[Index];
        const double Since=T-Stop.Start;
        const double Travel=Index==0?0.:4.5;
        const double K=Travel>0.?BenchEase(Since/Travel):1.;
        ReviewEye=FMath::Lerp(BenchEyeA,BenchEyeB,K);
        ReviewAim=FMath::Lerp(BenchAimA,BenchAimB,K);
        ReviewFov=FMath::Lerp(BenchFovA,BenchFovB,K);
        // A slow drift at every hold, and a pan across the towers at the end.
        if(K>=1.)
        {
            const double Hold=Since-Travel;
            if(Stop.Trade==-5)ReviewAim.Yaw=BenchAimB.Yaw-22.+44.*BenchEase(Hold/40.);
            else if(Stop.Trade==-1)ReviewEye=BenchEyeB+Z(0,0,0)+(FRotator(0,BenchAimB.Yaw,0).Vector()*(Hold*28.));
            else ReviewAim.Yaw=BenchAimB.Yaw+2.5*FMath::Sin(Hold*.35);
        }
        // At Orso's counter: two seconds of the score alone, then two with the
        // market loops, metered separately, so the loops can be placed against it.
        if(Stop.Trade==0)
        {
            const double Tick=1./(2*BenchRate);
            if(FMath::IsNearlyEqual(Since,Travel+8.,Tick)){HushMarket(true);BenchMeterOn(true);BenchStrikesMark=TowerStrikesHeard;}
            if(FMath::IsNearlyEqual(Since,Travel+10.,Tick) && BenchMeter)
            {
                const int32 Heard=BenchMeter->Buffers.load();
                BenchScoreOnly=Heard?FMath::Sqrt((BenchMeter->Left+BenchMeter->Right)/Heard/512.):0.;
                HushMarket(false);BenchMeterOn(true);
                BenchStrikesScore=TowerStrikesHeard-BenchStrikesMark;BenchStrikesMark=TowerStrikesHeard;
            }
            if(FMath::IsNearlyEqual(Since,Travel+12.,Tick) && BenchMeter)
            {
                const int32 Heard=BenchMeter->Buffers.load();
                const double With=Heard?FMath::Sqrt((BenchMeter->Left+BenchMeter->Right)/Heard/512.):0.;
                const double Loops=FMath::Sqrt(FMath::Max(0.,With*With-BenchScoreOnly*BenchScoreOnly));
                UE_LOG(LogTemp,Display,TEXT("BENCH duck score %.5f with %.5f loops %.5f margin %.1f dB"),BenchScoreOnly,With,Loops,
                    (Loops>0. && BenchScoreOnly>0.)?20.*FMath::LogX(10.,Loops/BenchScoreOnly):0.);
                UE_LOG(LogTemp,Display,TEXT("BENCH duck depth %.4f strikes score %d with %d"),MarketDuck,BenchStrikesScore,TowerStrikesHeard-BenchStrikesMark);
                BenchMeterOn(true);
            }
        }
        // The work at each stop happens once the camera has settled.
        if(FMath::IsNearlyEqual(Since,Travel+2.,1./(2*BenchRate)))
        {
            if(Stop.Trade>=0)
            {
                if(!ReadPitch())Fail(TEXT("docket"));
            }
            else if(Stop.Trade==-4)
            {
                auto* Tap=NearCopper();
                if(!Tap || !Tap->Flow)Fail(TEXT("tap"));
                else Operate(*Tap);
            }
        }
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Bench%05d.png"),N),true,false);
        ++BenchFrame;
    }

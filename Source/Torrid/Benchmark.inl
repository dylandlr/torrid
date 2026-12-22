    // The Old Chimes benchmark. A continuous five-minute route from the Tram 02
    // approach through Orso's counter, the ice cart, the other three trades,
    // a public tap and the skyline, filmed at twelve frames a second with a
    // check at every stop. -SpindleCheck -SpindleBench [-MarketPhase=..] [-MarketNight]
    const bool BenchReview=FParse::Param(FCommandLine::Get(),TEXT("SpindleBench"));
    static constexpr int BenchRate=12,BenchSeconds=300;
    // The camera's move from one stop's view to the next, in seconds of film (none before the first stop).
    static constexpr double BenchTravel=4.5;
    struct FBenchStop { const TCHAR* Name; double Start; int Trade; };
    static constexpr FBenchStop BenchRoute[]={
        {TEXT("Tram 02 approach"),0.,-1},{TEXT("Market row"),28.,-2},{TEXT("Orso's counter"),58.,0},
        {TEXT("Ice cart"),98.,-3},{TEXT("Pear house"),122.,1},{TEXT("Pottery"),152.,2},
        {TEXT("Instruments"),182.,3},{TEXT("Public tap"),214.,-4},{TEXT("Skyline"),250.,-5}};
    // Sums the main submix while a stop holds: the route's own mixer recording.
    // For the duck reading at Orso's counter it also sums each buffer into the
    // mix the bench has set in Slot (BenchMixes), and into none while Slot is -1.
    static constexpr int BenchMixes=4;
    struct FBenchMeter : public ISubmixBufferListener
    {
        std::atomic<int32> Buffers{0};
        double Left=0.,Right=0.;
        std::atomic<bool> Open{false};
        std::atomic<int32> Slot{-1};
        double Mix[BenchMixes]={},MixBuffers[BenchMixes]={},MixSeconds[BenchMixes]={};
        void OnNewSubmixBuffer(const USoundSubmix*,float* Data,int32 Count,int32 Channels,int32 Rate,double) override
        {
            const bool Stop=Open.load();
            const int32 S=Slot.load();
            const bool Duck=S>=0 && S<BenchMixes && Rate>0;
            if(Channels<2 || (!Stop && !Duck))return;
            double L=0.,R=0.;
            for(int32 I=0;I+1<Count;I+=Channels){L+=FMath::Square(double(Data[I]));R+=FMath::Square(double(Data[I+1]));}
            if(Stop){Buffers.fetch_add(1);Left+=L;Right+=R;}
            if(Duck){Mix[S]+=L+R;MixBuffers[S]+=1.;MixSeconds[S]+=double(Count/Channels)/Rate;}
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
    // The duck reading at Orso's counter. It runs for BenchDuckSpan seconds of wall time (less if the stop ends
    // first), in slices of BenchSliceLength. Each slice puts the counter in one of four mixes: 0 the rest (market
    // loops hushed, score muted: bells, lift cues, lines, footsteps, weather), 1 the score with the rest, 2 the
    // loops with the rest, 3 everything as a player hears it. The mixes take turns in a golden-ratio order, so
    // every one samples the whole span: the same score passages, the helper's duty cycle, the bells and the
    // porter, whenever they fall. The meter skips each slice's first two frames and 0.25 s while the change lands.
    static constexpr double BenchDuckSpan=24.,BenchSliceLength=1.2;
    double BenchDuckFrom=0.,BenchSliceFrom=0.;
    bool BenchDucking=false;
    int BenchSlice=-1,BenchSliceFrames=0,BenchSpeechFrames=0,BenchPorterFrames=0;
    int BenchStrikesMark=0,BenchLiftsMark=0,BenchStrikesIn[BenchMixes]={},BenchLiftsIn[BenchMixes]={};
    static int BenchMixOf(int Slice){return FMath::Min(BenchMixes-1,int(FMath::Frac(Slice*.6180339887)*BenchMixes));}
    // Puts the counter in a mix of the duck reading; 3 restores the market and the score.
    void BenchMix(int Mix)
    {
        HushMarket(Mix<=1);
        if(Pawn->Sound)Pawn->Sound->BenchScoreGain(Mix==0 || Mix==2?0.f:1.f);
    }
    // Her morning in the film. In play the ice porter is seated as soon as the Moth block is built (Porter.inl); on
    // the bench that is during the Tram 02 approach, so her whole round (about 59 s of wall time at 1.11 m/s) was over
    // long before the Ice cart stop, the stop that frames her route: the last metres of her haul, the cart's parking
    // place and Orso's counter. A Morning bench therefore holds her seating, on the bench only and logged, until the
    // duck reading at Orso's counter is done (she never sounds in it) and the Ice cart stop is at most BenchPorterLead
    // seconds of film ahead, and at the latest until that stop begins. From then her schedule, her holds and her
    // clock run exactly as in play: nothing moves her. The hold is the porter's own no-seat guard (PorterFailed, read
    // first in SeatPorter): while it is set nothing of hers is built or drawn. It is set only if it was clear, and
    // cleared once. Her cart is built only when she is seated, so the market loops mount again then, the cart's
    // own loop with them (MountMarketAudio starts it only when a cart exists). After the release the bench logs each
    // stage she reaches and the stop it framed, and at the Ice cart stop whether the ice was set down during it once
    // the camera had settled there (BenchTravel after the stop begins), and at what second of film.
    static constexpr double BenchPorterLead=9.;
    // Her clock is wall time and the film's is a fixed 1/12 s a frame, so a lead fixed in film seconds lands the
    // set-down at a different second of film at every frame time: round 11 (about 105 ms frames) framed it at
    // 108.5 s, round 12 (about 178 ms) set it down at 100.7 s, before the camera had settled at 102.5 s. So the
    // release now aims the set-down at BenchPorterAim s of film after the camera settles, from her haul's wall time
    // (BenchPorterHaul: release to stage 3 was 25.0 s in round 12's Morning log, with no holds) and the film seconds
    // a wall second buys at the frame times just measured (BenchFrameMs, a running mean). The duck-reading
    // condition and the latest release, when the stop begins, are unchanged.
    static constexpr double BenchPorterHaul=25.,BenchPorterAim=7.5;
    double BenchFrameMs=0.;
    int BenchPorterHold=0,BenchPorterSeen=-1,BenchPorterSetDown=-1;    // hold: 0 none, 1 holding, 2 released
    double BenchPorterSetDownAt=-1.;    // the second of film the bench first saw her at stage 3, the ice set down
    bool BenchDuckDone=false;
    static int BenchIceStop(){for(int I=0;I<UE_ARRAY_COUNT(BenchRoute);++I)if(BenchRoute[I].Trade==-3)return I;return 0;}
    void BenchHoldPorter()
    {
        if(GMarketPhase!=MarketMorning || PorterFailed)return;
        const bool Seated=Porter.IsValid();
        if(Seated || PorterStand)RetirePorter();
        PorterFailed=true;BenchPorterHold=1;
        UE_LOG(LogTemp,Display,TEXT("BENCH porter seating held (bench only%s) until the duck reading at Orso's counter is done and the %s stop is at most %.1f s ahead"),
            Seated?TEXT(", her earlier seating retired"):TEXT(""),BenchRoute[BenchIceStop()].Name,BenchPorterLead);
    }
    void BenchReleasePorter(int N,double T)
    {
        const FBenchStop& Ice=BenchRoute[BenchIceStop()];
        PorterFailed=false;BenchPorterHold=2;
        RetireMarketAudio();
        UE_LOG(LogTemp,Display,TEXT("BENCH porter seating released (bench only) at frame %d, %.1f s into the film and %.1f s before the %s stop, frames %.0f ms; the market loops mount again with her cart"),
            N,T,Ice.Start-T,Ice.Name,BenchFrameMs);
    }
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
        // The ice cart: the eye stands out on the street side of the row end, aimed at the cart's parking place, so the
        // view runs from her walk about 5 m west of it (8.2 m west of the pitch centre: the last 4.5 s or so of her haul)
        // to the counter's west end, where she sets the ice down (-1.25, 0.3), the ice 3 to 5 degrees inside the edge
        // past the hold's 2.5 degree drift.
        if(Stop.Trade==-3)
        {
            StandAt(*Moth,2.5);Here=Moth->Centre+Moth->Axis*(-2.3)-Left(Moth->Axis)*2.6;Stream(true);
            Eye=PitchEye(*Moth,-2.6,-3.8,1.62);Aim=(PitchEye(*Moth,-3.3,.45,.75)-Eye).Rotation();Fov=70.f;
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
        // Step back along the same view line until the spot is one a visitor could stand on: past the cistern beds,
        // up to 20 m back in 0.5 m steps (until round 12 it stopped at 8.5 m, still in the beds, so the stop's
        // standing check failed in every run). If nothing on the line is clear it keeps the old 8.5 m eye.
        const V Out=(Moth->Centre-B->Site).GetSafeNormal();
        bool SpotClear=false;
        for(int32 BackStep=0;BackStep<=28&&!SpotClear;++BackStep)
        {
            Here=B->Site-Out*(6.+.5*BackStep);
            SpotClear=Allowed(Here,false);
        }
        if(!SpotClear)Here=B->Site-Out*8.5;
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
        if(Stop.Trade==-3 && BenchPorterHold==2)
        {
            const bool SetDownSeen=BenchPorterSetDown==Index && BenchPorterSetDownAt>=Stop.Start+BenchTravel;
            if(SetDownSeen){UE_LOG(LogTemp,Display,TEXT("BENCH porter delivery framed 1: set down in stop %d %s at %.1f s of film, the camera settled at %.1f s, stage %d at its end"),
                Index,Stop.Name,BenchPorterSetDownAt,Stop.Start+BenchTravel,PorterStage);}
            else UE_LOG(LogTemp,Warning,TEXT("BENCH porter delivery framed 0: set down in stop %d at %.1f s of film (the camera settled at %.1f s), stage %d at the end of stop %d %s"),
                BenchPorterSetDown,BenchPorterSetDownAt,Stop.Start+BenchTravel,PorterStage,Index,Stop.Name);
        }
        BenchTimes.Reset();
    }
    void RunBench()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        auto Fail=[](const TCHAR* Why){UE_LOG(LogTemp,Error,TEXT("BENCH fail %s"),Why);FPlatformMisc::RequestExit(false);};
        const double Now=FPlatformTime::Seconds();
        if(BenchWall>0.)
        {
            const double FrameMs=(Now-BenchWall)*1000.;
            BenchTimes.Add(FrameMs);
            BenchFrameMs=BenchFrameMs>0.?BenchFrameMs*.9+FrameMs*.1:FrameMs;
        }
        BenchWall=Now;
        const int N=BenchFrame;
        const double T=double(N)/BenchRate;
        if(N==0){BenchHoldPorter();Ride(1);}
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
        const int IceStop=BenchIceStop();
        const double FilmPerWall=BenchFrameMs>0.?(1000./BenchRate)/BenchFrameMs:1.;
        const double ReleaseAt=BenchRoute[IceStop].Start+BenchTravel+BenchPorterAim-BenchPorterHaul*FilmPerWall;
        if(BenchPorterHold==1 && (Index>=IceStop || (T>=ReleaseAt && (BenchDuckDone || !BenchMeter))))BenchReleasePorter(N,T);
        FocusStock();TickCopper(1./BenchRate);ReviewDockets(1./BenchRate);
        if(BenchPorterHold==2 && PorterStage!=BenchPorterSeen)
        {
            if(PorterStage>=3 && BenchPorterSetDown<0){BenchPorterSetDown=Index;BenchPorterSetDownAt=T;}
            UE_LOG(LogTemp,Display,TEXT("BENCH porter stage %d at frame %d in stop %d %s%s"),PorterStage,N,Index,BenchRoute[Index].Name,PorterGone?TEXT(" (left)"):TEXT(""));
            BenchPorterSeen=PorterStage;
        }
        const FBenchStop& Stop=BenchRoute[Index];
        const double Since=T-Stop.Start;
        const double Travel=Index==0?0.:BenchTravel;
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
        // At Orso's counter, from 8 s after arriving: the duck reading (BenchDuckSpan). The stop's own mixer
        // reading pauses while it runs and resumes after it.
        if(Stop.Trade==0 && BenchMeter)
        {
            const double Tick=1./(2*BenchRate);
            const double End=(Index+1<UE_ARRAY_COUNT(BenchRoute)?BenchRoute[Index+1].Start:double(BenchSeconds))-Stop.Start-1.5;
            if(FMath::IsNearlyEqual(Since,Travel+8.,Tick) && !BenchDucking)
            {
                BenchMeter->Open.store(false);BenchMeter->Slot.store(-1);
                for(int M=0;M<BenchMixes;++M){BenchMeter->Mix[M]=BenchMeter->MixBuffers[M]=BenchMeter->MixSeconds[M]=0.;BenchStrikesIn[M]=BenchLiftsIn[M]=0;}
                BenchDucking=true;BenchDuckFrom=Now;BenchSlice=-1;BenchSpeechFrames=BenchPorterFrames=0;
                BenchStrikesMark=TowerStrikesHeard;BenchLiftsMark=LiftCuesHeard;
            }
            if(BenchDucking)
            {
                // Bells and lift cues are counted against the mix that was playing when they sounded.
                if(BenchSlice>=0)
                {
                    BenchStrikesIn[BenchMixOf(BenchSlice)]+=TowerStrikesHeard-BenchStrikesMark;
                    BenchLiftsIn[BenchMixOf(BenchSlice)]+=LiftCuesHeard-BenchLiftsMark;
                }
                BenchStrikesMark=TowerStrikesHeard;BenchLiftsMark=LiftCuesHeard;
                if(Pawn->Sound && Pawn->Sound->HasSpeech())++BenchSpeechFrames;
                if(PorterStage>=0)++BenchPorterFrames;
                if(Now-BenchDuckFrom>=BenchDuckSpan || Since>=End)
                {
                    BenchMeter->Slot.store(-1);
                    BenchMix(3);
                    BenchDucking=false;BenchDuckDone=true;
                    // On the scale of the two-window reading and the stop mixer lines: per buffer, as if it held 256 frames.
                    // The PC's mixer hands over 1024-frame buffers (46.9 a second), so this reads twice the per-channel RMS,
                    // and the levels stay comparable with every earlier duck reading and with Docs/Spindle.md.
                    double Rms[BenchMixes];
                    for(int M=0;M<BenchMixes;++M)Rms[M]=BenchMeter->MixBuffers[M]>0.?FMath::Sqrt(BenchMeter->Mix[M]/BenchMeter->MixBuffers[M]/512.):0.;
                    // Each mix holds the rest, so the score and the loops are what their mixes add to it.
                    const double Rest=Rms[0];
                    const double Score=FMath::Sqrt(FMath::Max(0.,Rms[1]*Rms[1]-Rest*Rest)),Loops=FMath::Sqrt(FMath::Max(0.,Rms[2]*Rms[2]-Rest*Rest));
                    auto Db=[](double A,double B){return A>0. && B>0.?20.*FMath::LogX(10.,A/B):0.;};
                    UE_LOG(LogTemp,Display,TEXT("BENCH duck score %.5f with %.5f loops %.5f margin %.1f dB"),Score,Rms[3],Loops,Db(Loops,Score));
                    UE_LOG(LogTemp,Display,TEXT("BENCH duck rest %.5f margin over score and rest %.1f dB span %.1f s seconds %.1f %.1f %.1f %.1f"),
                        Rest,Db(Loops,Rms[1]),Now-BenchDuckFrom,BenchMeter->MixSeconds[0],BenchMeter->MixSeconds[1],BenchMeter->MixSeconds[2],BenchMeter->MixSeconds[3]);
                    UE_LOG(LogTemp,Display,TEXT("BENCH duck depth %.4f strikes %d %d %d %d lifts %d %d %d %d speech %d porter %d frames"),MarketDuck,
                        BenchStrikesIn[0],BenchStrikesIn[1],BenchStrikesIn[2],BenchStrikesIn[3],BenchLiftsIn[0],BenchLiftsIn[1],BenchLiftsIn[2],BenchLiftsIn[3],BenchSpeechFrames,BenchPorterFrames);
                    for(int M=0;M<BenchMixes;++M)if(BenchMeter->MixSeconds[M]<2.)UE_LOG(LogTemp,Warning,TEXT("BENCH duck short: mix %d heard %.1f s"),M,BenchMeter->MixSeconds[M]);
                    // The rest is taken away from the score and loop mixes, so a bell or lift cue that falls in one of
                    // those three mixes more than the others moves the score or the loops reading.
                    const int Rest0=BenchStrikesIn[0]+BenchLiftsIn[0],Rest1=BenchStrikesIn[1]+BenchLiftsIn[1],Rest2=BenchStrikesIn[2]+BenchLiftsIn[2];
                    if(Rest0!=Rest1 || Rest0!=Rest2)UE_LOG(LogTemp,Warning,TEXT("BENCH duck uneven: strikes and lift cues %d %d %d in the rest, score and loops mixes"),Rest0,Rest1,Rest2);
                    BenchMeter->Open.store(true);
                }
                else if(BenchSlice<0 || Now-BenchSliceFrom>=BenchSliceLength)
                {
                    BenchMeter->Slot.store(-1);
                    BenchMix(BenchMixOf(++BenchSlice));
                    BenchSliceFrom=Now;BenchSliceFrames=0;
                }
                else if(++BenchSliceFrames>=2 && Now-BenchSliceFrom>=.25)BenchMeter->Slot.store(BenchMixOf(BenchSlice));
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

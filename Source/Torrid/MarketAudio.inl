    // Route audio for the Old Chimes market through the game's own spatial
    // path (UTideAudio: positioned loops, the machine attenuation space with
    // its low-pass, occlusion and reverb send, and a reverb room per area).
    // Three installed ElevenLabs masters, never regenerated, were its first
    // voices: the porters' works on the ice cart while it rolls, the
    // still-hour bed over the square, and the mole's gear on the brine
    // helper. The mole's gear is the service mole's alone again: the helper's
    // drum has a loop of its own, made in UTideAudio (MakeBrineDrum) from no
    // master and played nowhere else. The other market loops are installed
    // masters too. The tap keeps its cue.
    struct FMarketLoop
    {
        FString Name;
        TWeakObjectPtr<UAudioComponent> Voice;
        float Level=1.f;
    };
    TArray<FMarketLoop> MarketLoops;
    UPrimitiveComponent* MarketStand=nullptr;
    bool MarketAudioFailed=false,MarketRoom=false,MarketHushed=false;
    double MarketInsideM=0.;   // how far inside the nearest charter parcel the visitor stands, in metres (negative: outside)
    // The score's duck inside the charter parcels (1 outside them); see MarketDuckAt.
    float MarketDuck=1.f;
    // Off for the silent capture runs (-NoSound) as well as on request.
    const bool MarketAudioOff=FParse::Param(FCommandLine::Get(),TEXT("NoMarketAudio")) || FParse::Param(FCommandLine::Get(),TEXT("NoSound"));
    static constexpr int32 OldChimesArea=5,StreetArea=4;
    void RetireMarketAudio()
    {
        for(auto& Loop:MarketLoops)if(Loop.Voice.IsValid()){Loop.Voice->Stop();Loop.Voice->DestroyComponent();}
        MarketLoops.Reset();MarketStand=nullptr;
        if(MarketRoom && Pawn && Pawn->Sound){Pawn->Sound->SetLocation(StreetArea);Pawn->Sound->DuckScore(1.f);MarketRoom=false;}
        MarketDuck=1.f;
    }
    // Made: the loop has no master and UTideAudio makes it under Name first.
    bool StartLoop(const TCHAR* Name,USceneComponent* Mount,const Z& Offset,float Level,bool Machine,bool Made=false)
    {
        if(Made && Pawn->Sound)Pawn->Sound->MakeBrineDrum(Name);
        UAudioComponent* Voice=Pawn->Sound?Pawn->Sound->LoopOn(Name,Mount,Offset,Level,Machine):nullptr;
        if(!Voice)return false;
        FMarketLoop& Loop=MarketLoops.AddDefaulted_GetRef();
        Loop.Name=Name;Loop.Voice=Voice;Loop.Level=Level;
        UE_LOG(LogTemp,Display,TEXT("MARKET audio start %s level %.2f machine %d at %.2f s"),Name,Level,Machine,FPlatformTime::Seconds()-MarketBorn);
        return true;
    }
    void MountMarketAudio()
    {
        if(EmptyFair || MarketAudioOff || MarketAudioFailed || !Pawn->Sound)return;
        const auto* B=Blocks.Find({-12,4});
        const FSpindle* Stall=MothPitch();
        if(!Stall || !B || !B->Mesh || !Orso.IsValid() || Helper.Num()!=2){if(MarketStand && (!B || MarketStand!=B->Mesh))RetireMarketAudio();return;}
        if(MarketStand==B->Mesh)return;
        RetireMarketAudio();
        bool Ok=true;
        // The brine helper: its own drum, teeth, staves and brine, a machine
        // loop no other system plays.
        Ok&=StartLoop(TEXT("HelperDrum"),Helper[1],Z(0,0,0),.58f,true,true);
        // The ice cart: the porters' works, silent until it rolls.
        if(Cart)Ok&=StartLoop(TEXT("WorksPorter"),Cart,Z(0,0,40.),0.f,true);
        // The square: a still-hour bed over the counter, on the wide passing space.
        Ok&=StartLoop(TEXT("StillHour"),B->Mesh,Z(Stall->Centre-B->Site,Height(Stall->Centre)+2.5)*100.,.31f,false);
        // One voice per neighbouring trade at the nearest counter of that trade:
        // coins and weights at the pear house, handled ware at the potters,
        // chimes at the instrument makers; the awning snapping over Orso's
        // canopy; a broom at the swept walk; the dew fan's drip at the nearest tap.
        const TCHAR* TradeLoops[]={nullptr,TEXT("WardCoin"),TEXT("WardWood"),TEXT("WardChime")};
        for(int Trade=1;Trade<4;++Trade)
        {
            const FSpindle* Near=nullptr;double Best=1.e9;
            for(const auto& Item:B->Pitches)if(Item.Trade==Trade){const double D=(Item.Centre-Stall->Centre).SizeSquared();if(D<Best){Best=D;Near=&Item;}}
            if(Near)Ok&=StartLoop(TradeLoops[Trade],B->Mesh,Z(Near->Centre-B->Site,Height(Near->Centre)+1.1)*100.,.41f,true);
        }
        Ok&=StartLoop(TEXT("SlipWind"),B->Mesh,Z(Stall->Centre-Left(Stall->Axis)*1.2-B->Site,Height(Stall->Centre)+3.1)*100.,.14f,false);
        Ok&=StartLoop(TEXT("WorksSweep"),B->Mesh,Z(Stall->Centre+Stall->Axis*1.9+Left(Stall->Axis)*1.5-B->Site,Height(Stall->Centre)+.4)*100.,.22f,true);
        if(!B->Fans.IsEmpty())Ok&=StartLoop(TEXT("WorksDew"),B->Mesh,Z(B->Fans[0]-B->Site,Height(B->Fans[0])+2.4)*100.,.2f,true);
        if(!Ok){MarketAudioFailed=true;RetireMarketAudio();UE_LOG(LogTemp,Warning,TEXT("MARKET audio unavailable"));return;}
        MarketStand=B->Mesh;
    }
    void TendMarketAudio()
    {
        MountMarketAudio();
        if(MarketLoops.IsEmpty() || !Pawn->Sound)return;
        LevelCart();
        LevelMole();
        // The market's own reverb room while the visitor stands in the charter
        // parcels; the open street's room again beyond them. A parcel runs to
        // the centre line of each street round it (the planes its footprint is
        // clipped by), so the three charter parcels meet without a gap and the
        // test holds while TurnMarket rebuilds them. Once inside, the visitor
        // must stand 2 m past the line before the street returns, so standing
        // on the boundary does not flap.
        const double Slack=MarketRoom?2.:0.;
        bool InMarket=false;
        double DeepestIn=-1.e9;
        for(const FIntPoint& Parcel:{FIntPoint(-12,4),FIntPoint(-12,3),FIntPoint(-11,3)})
        {
            const V Site=Survey(Parcel.X,Parcel.Y);
            bool Inside=true;
            double ParcelDepth=1.e9;
            for(const FWay& Way:Streets(Parcel.X,Parcel.Y,Site))
            {
                const double StreetPast=Dot(Here-Site,Way.Normal)-Way.Plane;
                ParcelDepth=FMath::Min(ParcelDepth,-StreetPast);
                if(StreetPast>Slack)Inside=false;
            }
            DeepestIn=FMath::Max(DeepestIn,ParcelDepth);
            if(Inside)InMarket=true;
        }
        // Logged with the room, so a bench stop that hears the street says how far outside the parcels it stands.
        MarketInsideM=DeepestIn;
        if(InMarket!=MarketRoom)
        {
            MarketRoom=InMarket;
            Pawn->Sound->SetLocation(InMarket?OldChimesArea:StreetArea);
            UE_LOG(LogTemp,Display,TEXT("MARKET room %s"),InMarket?TEXT("Old Chimes"):TEXT("street"));
        }
        // The market's own voices lead inside the charter parcels, and the score
        // goes furthest back where they crowd, round Orso's counter.
        const FSpindle* Stall=MothPitch();
        const double Metres=Stall?(Stall->Centre-Here).Size():1.e9;
        float Duck=MarketRoom?MarketDuckAt(Metres):1.f;
        // A step holds until the visitor is a metre past its edge, so walking
        // or standing on the edge does not flap the score.
        if(MarketRoom && MarketDuck>=MarketDuckAt(Metres-1.) && MarketDuck<=MarketDuckAt(Metres+1.))Duck=MarketDuck;
        if(Duck!=MarketDuck)
        {
            MarketDuck=Duck;
            Pawn->Sound->DuckScore(Duck);
            UE_LOG(LogTemp,Display,TEXT("MARKET duck %.4f at %.1f m from the counter"),Duck,Metres);
        }
    }
    // The score's gain inside the parcels against the distance from Orso's stall.
    // Across the parcels it is .07 (-23 dB). Round the stall, where the helper,
    // the sweep, the still-hour bed, the wind and the trade loops crowd the
    // counter, it is .045 (-27 dB), which keeps the score near 11 dB under the
    // counter loops. A smoothstep from 6 to 24 m, held to four steps of .00625,
    // eases it back: .045 to 10 m, then .05125, .0575 from 13.5 m, .06375 from
    // 16.5 m and .07 from 20 m. Each step is wider than DuckScore's .005
    // tolerance, so every step reaches the mixer and the depth at the counter
    // is exact.
    static float MarketDuckAt(double Metres)
    {
        constexpr float Heart=.045f,Parcels=.07f;
        const double K=FMath::RoundToDouble(FMath::SmoothStep(6.,24.,Metres)*4.)/4.;
        return float(Heart+(Parcels-Heart)*K);
    }
    // The cart rolls only while the porter hauls it, and not while she holds
    // for someone in her path or while the benchmark hushes the market.
    void LevelCart()
    {
        for(auto& Loop:MarketLoops)if(Loop.Voice.IsValid() && Loop.Name==TEXT("WorksPorter"))
            Loop.Voice->SetVolumeMultiplier(PorterStage==0 && !PorterWaiting && !MarketHushed?.5f:0.f);
    }
    // The helper sounds only while its drum turns on its schedule, and not
    // while the benchmark hushes the market.
    void LevelMole()
    {
        for(auto& Loop:MarketLoops)if(Loop.Voice.IsValid() && Loop.Name==TEXT("HelperDrum"))
            Loop.Voice->SetVolumeMultiplier(HelperTurning && !MarketHushed?Loop.Level:0.f);
    }
    // For the benchmark: silence every market loop, the cart and the helper
    // included (true), or restore its level (false). Every loop takes its
    // level at once, so the meter that opens after this call does not hear
    // a loop it should not.
    void HushMarket(bool Hush)
    {
        MarketHushed=Hush;
        for(auto& Loop:MarketLoops)if(Loop.Voice.IsValid() && Loop.Name!=TEXT("WorksPorter") && Loop.Name!=TEXT("HelperDrum"))Loop.Voice->SetVolumeMultiplier(Hush?0.f:Loop.Level);
        LevelCart();
        LevelMole();
    }
    FString MarketAudioReport()const
    {
        FString Out;
        const Z Ear=CopperEye();
        for(const auto& Loop:MarketLoops)
        {
            if(!Loop.Voice.IsValid())continue;
            const double Metres=Z::Dist(Ear,Loop.Voice->GetComponentLocation())/100.;
            Out+=FString::Printf(TEXT("%s %.1fm %s %.2f; "),*Loop.Name,Metres,Loop.Voice->IsPlaying()?TEXT("on"):TEXT("off"),Loop.Voice->VolumeMultiplier);
        }
        return Out+FString::Printf(TEXT("room %s %.1f m inside"),MarketRoom?TEXT("Old Chimes"):TEXT("street"),MarketInsideM);
    }

    // Films the story people at work, for holding the old movement against the new: the same run is made once plain and once
    // with -LegacyStory for the old one (Tools/story_shots.py does both). -SpindleCheck -StoryFilm -MarketPhase=Morning -usefixedtimestep
    // -fps=30. Three parts: the ice porter's round with nobody in her way; the same with the player standing in her way as
    // she pulls and as she carries; two stallholders, one of each person, waiting, and one turning to a customer who changes sides.
    // Each picture is a thirtieth of a second for them (StoryNow). Each view logs a 'STORYFILM cut' line with its first picture.
    const bool StoryFilmReview=FParse::Param(FCommandLine::Get(),TEXT("StoryFilm"));
    // With -CartFilm only the porter's cart: the haul from beside, its engine, its tail, and the roll to its parking place.
    const bool CartFilm=FParse::Param(FCommandLine::Get(),TEXT("CartFilm"));
    static constexpr double StoryFrame=1./30.;
    int StoryTicks=0,StoryShots=0,StoryPart=-1,StoryLost=0,StoryCutAt=0,StoryBlocks=0;
    FString StoryCut;
    double StoryPartAt=0.,StoryTurnAt=0.,StoryBlockAt=0.,StorySide=-1.7;
    bool StoryDone=false;
    V StoryEyeAt=V::ZeroVector;
    FSpindle StoryStall{};
    // A point in pitch-local metres and height, in the world; the player at one, looking along the row's inward side.
    Z StoryPoint(const V& P,double H)const
    {
        const V Q=StoryStall.Centre+StoryStall.Axis*P.X+Left(StoryStall.Axis)*P.Y;
        return Anchor+Z(Q-Shift,PorterFloor(Q)+H)*100.;
    }
    V StoryPlace(double X,double Y)const{return StoryStall.Centre+StoryStall.Axis*X+Left(StoryStall.Axis)*Y;}
    void StoryAside(){Here=StoryPlace(-2.3,-2.6);Look=FRotator(-8.,Z(Left(StoryStall.Axis),0).Rotation().Yaw,0.);}
    void StoryView(const Z& From,const Z& To,float Fov){ReviewEye=From;ReviewAim=(To-From).Rotation();ReviewFov=Fov;}
    // This frame is drawn and kept as part of the view named Cut.
    void StoryKeep(const TCHAR* Cut)
    {
        if(StoryCut!=Cut)
        {
            StoryCut=Cut;StoryCutAt=StoryShots;
            UE_LOG(LogTemp,Display,TEXT("STORYFILM cut %s at %d"),Cut,StoryShots);
        }
        // Where her clip is, so that the log alone shows whether she moves.
        if(StoryShots%30==0 && Porter.IsValid()){UE_LOG(LogTemp,Display,TEXT("STORYFILM clip at %.3f rate %.2f picture %d"),PorterClipAt(Porter.Get()),PorterAnim.IsValid()?PorterAnim->Rate:double(Porter->GetPlayRate()),StoryShots);}
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Story%05d.png"),StoryShots++),true,false);
    }
    // A new morning, as the porter's block test makes it, with the player out of her way.
    bool StoryMorning()
    {
        const FSpindle* Was=MothPitch();
        if(!Was)return false;
        StoryStall=*Was;
        RetirePorter();
        if(auto* B=Blocks.Find(FIntPoint(-12,4))){B->Retire();Blocks.Remove(FIntPoint(-12,4));}
        StoryAside();
        Stream(true);
        StoryTurnAt=0.;StoryBlockAt=0.;StoryBlocks=0;
        return MothPitch()!=nullptr;
    }
    // Beside her as she walks, a little ahead, so that both hands show.
    void StoryBeside(double Ahead)
    {
        StoryView(StoryPoint(V(PorterPose.X+Ahead,StorySide),1.5),StoryPoint(V(PorterPose.X-.35*FMath::Sign(Ahead),PorterPose.Y),.95),62.f);
    }
    void StoryNext()
    {
        ++StoryPart;StoryPartAt=StoryClock;
        UE_LOG(LogTemp,Display,TEXT("STORYFILM part %d at %d"),StoryPart,StoryShots);
    }
    void RunStoryFilm()
    {
        if(StoryDone)return;
        auto End=[this](const TCHAR* Why)
        {
            StoryDone=true;
            if(Why){UE_LOG(LogTemp,Error,TEXT("STORYFILM fail %s"),Why);}
            else {UE_LOG(LogTemp,Display,TEXT("STORYFILM complete %d pictures human %d porter %d lost %d"),StoryShots,int(HumanStory),int(PorterHuman),StoryLost);}
            FPlatformMisc::RequestExit(false);
        };
        // A picture still being taken: this frame moved the bodies but not their clock. Counted, as it should not happen.
        if(FScreenshotRequest::IsScreenshotRequested()){++StoryLost;return;}
        const int N=StoryTicks++;
        if(N==0)
        {
            Ride(1);
            if(MarketFixed!=MarketMorning){End(TEXT("phase"));return;}
            StoryClock=FPlatformTime::Seconds();
            return;
        }
        StoryClock+=StoryFrame;
        if(N<60){FocusStock();return;}
        if(PorterFailed || VendorsFailed){End(TEXT("binding"));return;}
        if(N>30*600){End(TEXT("took too long"));return;}
        if(StoryPart<0)
        {
            if(!StoryMorning()){End(TEXT("moth pitch"));return;}
            // The open side of her way, and a clear place across from the counter's end, both by the player's own rule.
            int Clear[2]={};
            const double Sides[]={-1.7,6.4};
            for(int S=0;S<2;++S)for(double X=-16.;X<=-4.;X+=.5)Clear[S]+=int(Allowed(StoryPlace(X,Sides[S]),false));
            StorySide=Sides[Clear[1]>Clear[0]?1:0];
            StoryEyeAt=V(-2.6,-3.8);
            for(const V& P:{V(-2.4,5.6),V(-2.4,5.),V(-2.4,4.6),V(-5.8,3.6)})if(Allowed(StoryPlace(P.X,P.Y),false)){StoryEyeAt=P;break;}
            UE_LOG(LogTemp,Display,TEXT("STORYFILM side %.1f clear %d %d of 25 counter eye %.1f %.1f"),StorySide,Clear[0],Clear[1],StoryEyeAt.X,StoryEyeAt.Y);
            StoryNext();
            return;
        }
        FocusStock();
        const double Since=StoryClock-StoryPartAt;
        if(StoryPart<2)
        {
            if(!MothPitch()){End(TEXT("moth pitch lost"));return;}
            if(!Porter.IsValid()){if(Since>90.)End(TEXT("no porter"));return;}
            const Z Counter=StoryPoint(StoryEyeAt,1.55),At=StoryPoint(V(-2.1,1.8),1.05);
            if(CartFilm)
            {
                if(!Cart || !CartShown || PorterPose.X<-19.)return;
                const double Near=StorySide<WalkY?-1.:1.;
                // Low beside the wheels as they go down the kerb, and up the next one over the copper mains.
                auto Kerb=[&](const TCHAR* Cut)
                {
                    StoryView(StoryPoint(CartAt+V(1.1,Near*1.9),.45),StoryPoint(CartAt+V(.5,0.),.45),60.f);
                    StoryKeep(Cut);
                };
                if(PorterStage==0 && PorterPose.X<-15.4){StoryBeside(1.);StoryKeep(TEXT("haul"));return;}
                if(PorterStage==0 && PorterPose.X<-13.5){Kerb(TEXT("kerb_down"));return;}
                if(PorterStage==0 && PorterPose.X<-10.4)
                {
                    StoryView(StoryPoint(CartAt+V(1.25,Near*1.15),1.4),StoryPoint(CartAt+V(.45,0.),.85),50.f);
                    StoryKeep(TEXT("engine"));
                    return;
                }
                if(PorterStage==0 && PorterPose.X<-8.8){StoryBeside(1.);StoryKeep(TEXT("step_up"));return;}
                if(PorterStage==0 && PorterPose.X<-6.8)
                {
                    // From behind, low: the drum on the axle lets go as it turns the wheels up the kerb.
                    StoryView(StoryPoint(CartAt+V(-1.75,Near*1.05),.62),StoryPoint(CartAt+V(0.,0.),.43),45.f);
                    StoryKeep(TEXT("kerb_up"));
                    return;
                }
                if(PorterStage==0){StoryView(StoryPoint(CartAt+V(-2.3,Near*1.3),1.45),StoryPoint(CartAt+V(.2,0.),.7),55.f);StoryKeep(TEXT("tail"));return;}
                if(StoryTurnAt<=0.)StoryTurnAt=StoryClock;
                if(StoryClock-StoryTurnAt>9.){End(nullptr);return;}
                StoryView(Counter,StoryPoint(CartAt,.75),58.f);
                StoryKeep(TEXT("park"));
                return;
            }
            if(StoryPart==0)
            {
                if(PorterStage==0){if(PorterPose.X>-16.){StoryBeside(1.);StoryKeep(TEXT("pull"));}return;}
                if(PorterStage<=3)
                {
                    if(StoryTurnAt<=0.)StoryTurnAt=StoryClock;
                    if(StoryClock-StoryTurnAt<13.){StoryView(Counter,At,58.f);StoryKeep(TEXT("carry"));}
                    return;
                }
                if(PorterStage==4 && !PorterGone){StoryView(Counter,At,58.f);StoryKeep(TEXT("back"));StoryTurnAt=StoryClock;return;}
                if(!PorterGone && StoryClock-StoryTurnAt<7.){StoryBeside(-1.);StoryKeep(TEXT("empty"));return;}
                if(!StoryMorning()){End(TEXT("moth pitch"));return;}
                StoryNext();
                return;
            }
            // Someone steps into her way for four seconds, first as she pulls, then as she carries.
            const bool Pull=StoryBlocks==0 && PorterStage==0 && PorterPose.X>-14.,Carry=StoryBlocks==1 && PorterStage==2 && PorterPose.X>-3.;
            if(StoryBlockAt<=0. && (Pull || Carry))
            {
                Here=StoryPlace(PorterPose.X+(Pull?1.7:1.2),PorterPose.Y);
                StoryBlockAt=StoryClock;++StoryBlocks;
                UE_LOG(LogTemp,Display,TEXT("STORYFILM in her way at stage %d, %.2f %.2f stand %d"),PorterStage,PorterPose.X,PorterPose.Y,int(Allowed(Here,false)));
            }
            if(StoryBlockAt>0. && StoryClock-StoryBlockAt>4.){StoryAside();if(StoryBlocks<2 && StoryClock-StoryBlockAt>7.5)StoryBlockAt=0.;}
            if(PorterStage==0)
            {
                if(PorterPose.X>-15.3 && (StoryBlocks==0 || StoryBlockAt>0.)){StoryBeside(1.);StoryKeep(TEXT("pull_held"));}
                return;
            }
            if(PorterStage==1 || PorterStage==2){StoryBlockAt=StoryBlocks<2?0.:StoryBlockAt;StoryView(Counter,At,58.f);StoryKeep(TEXT("carry_held"));return;}
            StoryAside();
            StoryNext();
            return;
        }
        // Two neighbours, one of each person. The stalls stand 7 m apart, so each is seen alone.
        const FVendor *A=nullptr,*B=nullptr;
        double Best=1.e9;
        auto Is=[](const FVendor& Of){const auto* Asset=Of.Body.IsValid()?Of.Body->GetSkeletalMeshAsset():nullptr;return Asset && Asset->GetName().Contains(TEXT("Mara"));};
        for(const auto& P:Vendors)for(const auto& Q:Vendors)
        {
            if(&P==&Q || !Is(P) || Is(Q) || Dot(P.Pitch.Axis,Q.Pitch.Axis)<.9)continue;
            const double Apart=(P.Foot-Q.Foot).Size()+(P.Foot-StoryStall.Centre).Size()*.01;
            if(Apart<Best){Best=Apart;A=&P;B=&Q;}
        }
        if(!A || !B){End(TEXT("no two stallholders"));return;}
        // Ten seconds of each waiting, then a customer at Mara's counter: one end of it, the other end, gone.
        const FVendor& Seen=Since>=10. && Since<20.?*B:*A;
        const V Inward=Left(Seen.Pitch.Axis),Eye=Seen.Pitch.Centre-Inward*3.+Seen.Pitch.Axis*.6;
        auto World=[this](const V& Q,double H){return Anchor+Z(Q-Shift,PorterFloor(Q)+H)*100.;};
        const double Along=Since<20.?0.:Since<24.?-1.2:Since<28.?1.2:0.;
        Here=Seen.Pitch.Centre-Inward*(Along==0.?4.6:2.1)+Seen.Pitch.Axis*Along;
        Look=FRotator(-6.,Z((Seen.Pitch.Centre-Here).GetSafeNormal(),0).Rotation().Yaw,0.);
        StoryView(World(Eye,1.6),World(Seen.Foot,1.2),42.f);
        if(Since<1.)return;    // the block settles and the textures come in
        if(Since>31.){End(nullptr);return;}
        StoryKeep(Since<10.?TEXT("stand_mara"):Since<20.?TEXT("stand_sef"):TEXT("customer"));
    }

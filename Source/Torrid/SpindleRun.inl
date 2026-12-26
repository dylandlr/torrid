#include "Moth.inl"
#include "StoryMotion.inl"
#include "Vendors.inl"
#include "Porter.inl"
#include "CartWorks.inl"
#include "Exchange.inl"
#include "StoryFilm.inl"
#include "MarketAudio.inl"
#include "TowerLife.inl"
#include "Benchmark.inl"
    double StockRefresh=0.;
    V LastStocks=V(1.e7,1.e7);
    void FocusStock(bool Arrival=false)
    {
        OpenMarket();
        TendMoth();
        const double Now=FPlatformTime::Seconds();
        if(Floor>=0 || (!Arrival && Now<StockRefresh && (LastStocks-Here).SizeSquared()<25.))return;
        LastStocks=Here;StockRefresh=Now+2.7;
        const Z EyeAt=CopperEye();
        TArray<UTexture*> Wanted,Close;
        for(auto& Pair:Blocks)
        {
            auto& B=Pair.Value;
            if(B.LOD!=2 || B.Pitches.IsEmpty())continue;
            for(auto* Unit:B.Exhibits)
            {
                if(Z::DistSquared2D(EyeAt,Unit->GetComponentLocation())>1750.*1750.)continue;
                auto* Material=Unit->GetMaterial(0);
                if(!Material || !Material->GetName().StartsWith(TEXT("M_Vey_S")))continue;
                TArray<UTexture*> Tiles;
                Material->GetUsedTextures(Tiles);
                for(auto* Tile:Tiles)
                {
                    Wanted.AddUnique(Tile);
                    if(Arrival && Z::DistSquared2D(EyeAt,Unit->GetComponentLocation())<450.*450.)Close.AddUnique(Tile);
                }
            }
        }
        for(auto* Tex:Wanted)if(auto* Map=Cast<UTexture2D>(Tex))
        {
            Map->SetForceMipLevelsToBeResident(7.f);
            if(Map->IsStreamable() && !Map->HasPendingInitOrStreaming() && !Map->IsFullyStreamedIn())
                Map->StreamIn(Map->GetNumMips(),true);
            if(!Map->IsFullyStreamedIn())StockRefresh=Now+.16;
        }
        // Only resolve an outstanding request on an instant arrival right at
        // a display. Ordinary movement always streams in the background.
        for(auto* Tex:Close)if(auto* Map=Cast<UTexture2D>(Tex))
        {
            if(!Map->IsFullyStreamedIn())Map->WaitForStreaming();
            if(Map->IsStreamable() && !Map->IsFullyStreamedIn() && !Map->HasPendingInitOrStreaming())
            {
                Map->StreamIn(Map->GetNumMips(),true);
                Map->WaitForStreaming();
            }
        }
    }
    const bool EmptyFair=FParse::Param(FCommandLine::Get(),TEXT("BareGardens"));
    const FSpindle* NearPitch()const
    {
        if(EmptyFair || Floor>=0 || Cab || MapOpen || HoldLift || Watch || Deliberate || InspectKind>=0)return nullptr;
        for(const auto& Pair:Blocks)
        {
            if(Pair.Value.LOD!=2)continue;
            for(const auto& Pitch:Pair.Value.Pitches)
            {
                const V Delta=Pitch.Centre-Here;
                const double Along=Dot(Delta,Pitch.Axis);
                const V Reach=Delta-Pitch.Axis*FMath::Clamp(Along,-1.31,1.31);
                if(Reach.Size()<2.62 && Dot(V(Look.Vector()),Reach.GetSafeNormal())>.56)return &Pitch;
            }
        }
        return nullptr;
    }
    int Impressions()const
    {
        int Total=0;
        for(int I=0;I<4;++I)
        {
            const FString Flag=FString::Printf(TEXT("spindle_docket_%d"),I);
            Total+=Clippings.Contains(Flag)||Pawn->Has(Flag);
        }
        return Total;
    }
    double VerdictAfter=0.;
    void ReviewDockets(double Dt)
    {
        if(VerdictAfter<=0.)return;
        VerdictAfter-=Dt;
        if(VerdictAfter<=0.)
        {
            Notice=TEXT("The warden sells the market's water twice. His own meter erases the hill's share.");
            if(Clippings.Contains(TEXT("spindle_tally")) || Pawn->Has(TEXT("spindle_tally")))
                Notice+=TEXT("  The fifty litres missing from Moth's ice went up the same hill.");
            NoticeTime=7.;
        }
    }
    bool ReadPitch()
    {
        const FSpindle* Stall=NearPitch();
        if(!Stall)return false;
        // Looking at the brine helper on Moth's counter, G works its brine valve rather than the docket.
        if(Helper.Num()==2 && LooksAt(Helper[1],1.9))return WorkBrineValve();
        const TCHAR* Slips[]={
            TEXT("No ice delivered. The meltwater cart went up to the hill."),
            TEXT("Paid for twelve barrels. All twelve arrived full of sand."),
            TEXT("A fresh kiln seal on every barrel. The warden lent us his stamp."),
            TEXT("Repaired the warden's meter. It runs backwards when the hill taps open.")};
        const int Before=Impressions();
        const FString Flag=FString::Printf(TEXT("spindle_docket_%d"),Stall->Trade);
        // Orso's ice tally, read once after his docket. It does not count
        // towards the four trades; it adds a line to the deduction.
        const FString Tally=TEXT("spindle_tally");
        if(Stall->Title.StartsWith(TEXT("Moth Salt Fish")) && (Clippings.Contains(Flag) || Pawn->Has(Flag)) && !Clippings.Contains(Tally) && !Pawn->Has(Tally))
        {
            Clippings.Add(Tally);
            if(!Pawn->Marks.IsEmpty())Pawn->Marks.Add(Tally);
            Notice=FString::Printf(TEXT("Ice tally     Paid for 240 litres. The porter's chit says 240. The drum took 190.    Signed for: %s"),*PorterRegisterName());
            NoticeTime=7.;
            Pawn->Sound->Cue(TEXT("Chamber"));
            UE_LOG(LogTemp,Display,TEXT("MOTH tally read"));
            return true;
        }
        Clippings.Add(Flag);
        if(!Pawn->Marks.IsEmpty())Pawn->Marks.Add(Flag);
        const int After=Impressions();
        Notice=FString::Printf(TEXT("%d / 4     %s"),After,Slips[Stall->Trade]);
        // The proprietor signs his own docket; this is where the player learns his name.
        if(Stall->Title.StartsWith(TEXT("Moth Salt Fish")))Notice+=TEXT("    Signed: Orso Moth");
        if(After==4)VerdictAfter=6.;
        NoticeTime=7.;
        if(After>Before)
        {
            Pawn->Sound->Cue(TEXT("Chamber"));
            if(!FParse::Param(FCommandLine::Get(),TEXT("SpindleCheck")))Pawn->Checkpoint();
        }
        return true;
    }
#if !UE_BUILD_SHIPPING
#include "PorterBlock.inl"
#include "MarketDay.inl"
    bool FairReview=FParse::Param(FCommandLine::Get(),TEXT("SpindleCheck"));
    int FairFrame=0;
    FSpindle FocusPitch{};
    bool FindPitch(int Trade)
    {
        const auto* B=Blocks.Find({-12,4});
        if(!B || B->LOD!=2)return false;
        double Best=1.e9;
        const V LandingAt=Landing(-12,4);
        for(const auto& Item:B->Pitches)
        {
            if(Item.Trade!=Trade)continue;
            const double D=(Item.Centre-LandingAt).SizeSquared();
            if(D<Best){FocusPitch=Item;Best=D;}
        }
        if(Best==1.e9)return false;
        const V Aim=Left(FocusPitch.Axis);
        Here=FocusPitch.Centre-Aim*2.24;
        Look=FRotator(-14.,Z(Aim,0).Rotation().Yaw,0.);
        Stream(true);
        return Allowed(Here,false);
    }
    void CheckFair()
    {
        if(BenchReview){RunBench();return;}
        if(PorterBlockReview){RunPorterBlock();return;}
        if(StoryFilmReview){RunStoryFilm();return;}
        if(MarketDayReview){RunMarketDay();return;}
        if(FScreenshotRequest::IsScreenshotRequested())return;
        auto Fail=[](const TCHAR* Why){UE_LOG(LogTemp,Error,TEXT("SPINDLE fail %s"),Why);FPlatformMisc::RequestExit(false);};
        const int N=FairFrame++,Shot=N/38,F=N%38;
        if(Shot==14)
        {
            if(!EmptyFair && (VerdictAfter>0. || !Notice.Contains(TEXT("Cool and clear"))))
            {Fail(TEXT("tap reply"));return;}
            if(!EmptyFair && !Orso.IsValid()){Fail(TEXT("proprietor"));return;}
            UE_LOG(LogTemp,Display,TEXT("SPINDLE PASS receipts %d"),Impressions());
            FPlatformMisc::RequestExit(false);return;
        }
        if(F==0)
        {
            if(!Shot)
            {
                Ride(1);
                int Total=0,PathsChecked=0;
                for(const auto& Pair:Blocks)
                {
                    const auto& B=Pair.Value;
                    if(B.LOD!=2 || B.Pitches.IsEmpty())continue;
                    UE_LOG(LogTemp,Display,TEXT("SPINDLE block %d %d pitches %d shelters %d"),Pair.Key.X,Pair.Key.Y,B.Pitches.Num(),B.Fans.Num());
                    for(const auto& Pitch:B.Pitches)
                    {
                        ++Total;
                        if(!EmptyFair && Allowed(Pitch.Centre,false)){Fail(TEXT("counter collision"));return;}
                        for(double S:{-1.,1.})for(int K=-14;K<=14;K++)
                        {
                            const V Point=Pitch.Centre+Pitch.Axis*(K*2.86/14.)+Left(Pitch.Axis)*(S*2.47);
                            if(!Allowed(Point,false)||!OnWalk(Point)){Fail(TEXT("aisle"));return;}
                            ++PathsChecked;
                        }
                    }
                }
                UE_LOG(LogTemp,Display,TEXT("SPINDLE routes %d samples %d"),Total,PathsChecked);
                int Faces[3]={};
                for(const auto& Pair:Blocks)if(Pair.Value.LOD>=0)Faces[Pair.Value.LOD]+=Pair.Value.Count;
                UE_LOG(LogTemp,Display,TEXT("SPINDLE geometry %d near %d mid %d far %d"),Faces[0]+Faces[1]+Faces[2],Faces[2],Faces[1],Faces[0]);
            }
            if(!EmptyFair && Shot==9 && (VerdictAfter>0. || !Notice.Contains(TEXT("sells the market")))){Fail(TEXT("deduction"));return;}
            if(!FindPitch(Shot%4)){Fail(TEXT("landing"));return;}
            if(!EmptyFair && Shot==4)
            {
                const FRotator Was=Look;Look.Yaw+=180.;
                const bool Detected=NearPitch()!=nullptr;Look=Was;
                if(Detected){Fail(TEXT("rear reach"));return;}
            }
            if(Shot==13)
            {
                // The Tram 02 approach: arriving along the kerb from the tram side,
                // looking back over the row with the towers behind the canopies.
                const FSpindle* Stall=MothPitch();
                if(!Stall || !TramApproach(*Stall)){Fail(TEXT("tram approach"));return;}
                ReviewFov=74;
            }
            else if(Shot==12)
            {
                // The proprietor at conversation distance, from the street side.
                const FSpindle* Stall=MothPitch();
                if(!Stall){Fail(TEXT("moth pitch"));return;}
                FocusPitch=*Stall;
                Here=FocusPitch.Centre-Left(FocusPitch.Axis)*2.5;
                Look=FRotator(-4.,Z(Left(FocusPitch.Axis),0).Rotation().Yaw,0.);
                Stream(true);
                if(!Allowed(Here,false)){Fail(TEXT("moth access"));return;}
                if(!EmptyFair && (!Orso.IsValid() || OrsoStand!=Blocks.Find({-12,4})->Mesh)){Fail(TEXT("moth rig"));return;}
            }
            else if(Shot>=10)
            {
                auto* Park=Blocks.Find({-12,4});
                if(!Park || Park->Fans.IsEmpty()){Fail(TEXT("shelter"));return;}
                FocusPitch.Centre=Park->Fans[0];
                FocusPitch.Axis=Left((FocusPitch.Centre-Park->Site).GetSafeNormal());
                Here=FocusPitch.Centre-Left(FocusPitch.Axis)*2.;
                Look=FRotator(-22.,Z(Left(FocusPitch.Axis),0).Rotation().Yaw,0.);
                Stream(true);
                if(!Allowed(Here,false)){Fail(TEXT("tap access"));return;}
                if(!EmptyFair && Shot==11)
                {
                    auto* Tap=NearCopper();
                    if(!Tap || !Tap->Flow){Fail(TEXT("tap reach"));return;}
                    Operate(*Tap);
                    if(Tap->Cycle!=0.){Fail(TEXT("valve"));return;}
                }
            }
            UE_LOG(LogTemp,Display,TEXT("SPINDLE frame %d %s %s %.4f"),Shot,Shot==13?TEXT("Tram 02 approach"):Shot>=10&&Shot<12?TEXT("Public tap"):*FocusPitch.Title,*Here.ToString(),Look.Yaw);
            // Crowns in this view: towers within 420 m in a 100-degree cone, counted by trade and style.
            {
                const V Gaze=V(Look.Vector());
                TMap<int,int> Seen;int Towers=0,Duplicates=0;
                for(const auto& Pair:Blocks)for(const auto& Lot:Pair.Value.Lots)
                {
                    const int Family=VeyTowerFamily(Lot);
                    if(Family<0)continue;
                    const V Delta=Lot.Front-Here;
                    if(Delta.Size()>420. || Dot(Delta.GetSafeNormal(),Gaze)<.64)continue;
                    ++Towers;
                    int& Count=Seen.FindOrAdd(Family*96+VeyTowerStyle(Lot));
                    if(Count++)++Duplicates;
                }
                UE_LOG(LogTemp,Display,TEXT("SPINDLE crowns %d towers %d duplicates %d kinds %d"),Shot,Towers,Duplicates,Seen.Num());
            }
        }
        FocusStock();TickCopper(1./24.);ReviewDockets(1./24.);
        const V U=FocusPitch.Axis,W=Left(U);
        const Z Root=Anchor+Z(FocusPitch.Centre-Shift,Height(FocusPitch.Centre))*100.;
        auto EyeAt=[&](double X,double Y,double H0){return Root+Z(U*X+W*Y,H0)*100.;};
        if(Shot<4)
        {
            ReviewEye=EyeAt(-.34,-2.19,1.76);ReviewAim=(EyeAt(.055,0,1.231)-ReviewEye).Rotation();ReviewFov=70;
            if(F==23 && !EmptyFair)
            {
                const FSpindle* Find=NearPitch();
                if(!Find || Find->Trade!=Shot || !ReadPitch() || Impressions()!=Shot+1 || !ReadPitch() || Impressions()!=Shot+1)
                {Fail(TEXT("docket"));return;}
            }
        }
        else if(Shot<8)
        {
            ReviewEye=EyeAt(3.13,-6.1,1.77);ReviewAim=(EyeAt(0,0,2.19)-ReviewEye).Rotation();ReviewFov=72;
        }
        else if(Shot<10)
        {
            ReviewEye=EyeAt(Shot==8?7.:2.,Shot==8?-15.:-6.,Shot==8?14.7:1.78);
            ReviewAim=(EyeAt(Shot==8?-6.:-9.,Shot==8?6.:-1.7,1.9)-ReviewEye).Rotation();ReviewFov=85;
        }
        else if(Shot<12)
        {
            ReviewEye=Shot==10?EyeAt(-4.6,-11.9,1.72):EyeAt(-.45,-3.39,1.52);
            ReviewAim=(EyeAt(Shot==10?0.:-.63,-.5,Shot==10?4.18:1.31)-ReviewEye).Rotation();ReviewFov=79;
        }
        else if(Shot==13)
        {
            ReviewEye=Anchor+Z(Here-Shift,Height(Here)+.14+TramEye)*100.;ReviewAim=Look;ReviewFov=74;
        }
        else
        {
            // Eye height across the counter. Orso stands 1.02 m behind it.
            ReviewEye=EyeAt(.18,-2.5,1.66);ReviewAim=(EyeAt(0.,1.02,1.5)-ReviewEye).Rotation();ReviewFov=58;
            if(F==23 && !EmptyFair && Orso.IsValid())
            {
                const FSpindle* Find=NearPitch();
                if(!Find || !Find->Title.StartsWith(TEXT("Moth Salt Fish"))){Fail(TEXT("moth reach"));return;}
                // Force the greeting from a known segment and confirm the cut lands on it.
                Orso->SetPosition(2.99f,false);OrsoSegment=0.;TendMoth();
                Orso->SetPosition(3.01f,false);TendMoth();
                if(FMath::Floor(Orso->GetPosition()/MothAction)!=MothGreeting){Fail(TEXT("moth greeting"));return;}
                UE_LOG(LogTemp,Display,TEXT("MOTH greeting %.2f helper %.3f phase %s"),Orso->GetPosition(),HelperTheta,MarketName(GMarketPhase));
            }
        }
        if(F==35)
        {
            if(!EmptyFair && Shot<4)
            {
                // The sample follows a settled arrival: the vendors' and Orso's maps
                // can crowd the pool in the first second, so wait for the close stock again.
                FocusStock(true);
                auto* B=Blocks.Find({-12,4});
                int Goods=0;
                for(auto* Item:B->Exhibits)
                {
                    if(Z::DistSquared2D(Root,Item->GetComponentLocation())>175.*175.)continue;
                    if(!Item->GetMaterial(0) || !Item->GetMaterial(0)->GetName().StartsWith(TEXT("M_Vey_S")))
                    {Fail(TEXT("stock material"));return;}
                    ++Goods;
                    TArray<UTexture*> Maps;
                    Item->GetMaterial(0)->GetUsedTextures(Maps);
                    for(auto* Tex:Maps)if(auto* Map=Cast<UTexture2D>(Tex))
                        UE_LOG(LogTemp,Display,TEXT("SPINDLE maps %d %s %dx%d %d/%d"),Shot,*Map->GetName(),Map->GetSizeX(),Map->GetSizeY(),Map->GetNumResidentMips(),Map->GetNumMips());
                }
                UE_LOG(LogTemp,Display,TEXT("SPINDLE goods %d %d"),Shot,Goods);
                if(Goods<1 || Goods>8){Fail(TEXT("inventory"));return;}
            }
            if(!EmptyFair && Shot==12 && Orso.IsValid())
            {
                TArray<UTexture*> Maps;
                MothTextures(Maps);
                if(Maps.IsEmpty()){Fail(TEXT("moth maps"));return;}
                for(auto* Tex:Maps)if(auto* Map=Cast<UTexture2D>(Tex))
                    UE_LOG(LogTemp,Display,TEXT("MOTH maps %d %s %dx%d %d/%d"),Shot,*Map->GetName(),Map->GetSizeX(),Map->GetSizeY(),Map->GetNumResidentMips(),Map->GetNumMips());
            }
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/
                FString::Printf(TEXT("Pitch%02d.png"),Shot),true,false);
        }
    }
#endif

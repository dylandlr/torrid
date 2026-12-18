    // The scripted block test for the ice porter. SY-09 asks for 0 interpenetrations in a scripted block test, and the
    // contract's property is that she and the moving cart neither pass through the player nor trap them. A player
    // cannot be stood still by hand for her whole walk, so this does it:
    // -SpindleCheck -PorterBlockTest[=list] -MarketPhase=Morning [-PorterBlockTimeout=240] [-PorterBlockStuck=30]
    // [-PorterBlockFrom=N] [-PorterBlockCount=M]. The list is comma separated, each item one of: X:Y, a point in
    // pitch-local metres on the Moth pitch (along the row, across it, like her own FarX and WalkY); Known, the gate's
    // counterexamples (the default); Grid, 0.25 m over the walk band; Grid:X0:X1:Y0:Y1:Step.
    // For each point the Moth block is built afresh, as the phase turn builds it, so every point starts a new morning
    // with no parked cart and the solids Allowed() reads at the start of a day. The player is put at the point before
    // she is seated and stands still there while she runs her route from seating to leaving, or until a timeout. It
    // logs one PORTERBLOCK line a point with the nearest she, the cart and the ice came, swept between frames, and her
    // own count. A still player in her way is walked round (PorterPlanRound) and her seat, taken, is moved along her
    // haul (PorterSeatPast), so a point she resolves ends left like any other; how she left (leave=) tells her own lane
    // end from beside it (a way round kept to the row's end), short of it (PorterLeaveShort) and a round given up
    // (PorterHoldMost). Then, with the cart parked if it parked, it searches the ways out and walks the player out by Step.
    // Every line is 'PORTERBLOCK <kind> key=value ...' with a fixed key order; 'none' is a distance never sampled. The
    // begin line's format= names the point line's keys (11: with leave=), so the reader holds a log to them.
#include "TorridBuildSha.h"
    static bool PorterBlockSwitch()
    {
        FString List;
        return FParse::Param(FCommandLine::Get(),TEXT("PorterBlockTest")) || FParse::Value(FCommandLine::Get(),TEXT("PorterBlockTest="),List,false);
    }
    const bool PorterBlockReview=PorterBlockSwitch();
    // The counterexamples the gate's models and notes have named, pitch-local metres: the cart pulled through a
    // player beside her walk line, the far side of the counter, the cart's parked place and her stage 1 step, the
    // cart's footprint, her seat (0.12 m from the ice in her first pose) and the cart's first place, and her walk line
    // itself. She passes, or walks round, a player standing at any of them, so each should end left.
    static constexpr double BlockKnown[][2]={{-15.15,3.1},{-3.65,-1.25},{-3.3,3.1},{-3.3,1.85},{-3.334,1.54},{-26.45,2.2},{-28.25,2.47},{-10.,2.47}};
    // The walk band: her seat less the cart's tail to the ice's reach past the counter stop, and from inside the
    // counter line to outside the pulled cart's wheels.
    static constexpr double BlockGrid[5]={-29.5,-.5,1.25,3.5,.25};
    TArray<V> BlockSpots;
    int BlockFrame=0,BlockAt=-1,BlockStage=-1,BlockBefore=0;
    double BlockTimeout=240.,BlockStuck=30.,BlockSince=0.,BlockGoneAt=0.;
    double BlockBody=1.e9,BlockCart=1.e9,BlockIce=1.e9,BlockCartYaw=0.;
    bool BlockOver=false,BlockWatching=false,BlockSeated=false,BlockTrack=false,BlockCartTrack=false;
    int BlockOverlaps=0,BlockTrapped=0,BlockFirst=0,BlockRuns=0;
    V BlockFrom=V::ZeroVector,BlockCartAt=V::ZeroVector;
    FPorterPose BlockPose{0.,0.,0.,false,false};
    FSpindle BlockStall{};
    bool ReadBlockSpots()
    {
        FString List;
        if(!FParse::Value(FCommandLine::Get(),TEXT("PorterBlockTest="),List,false) || List.IsEmpty())List=TEXT("Known");
        TArray<FString> Items;
        List.ParseIntoArray(Items,TEXT(","));
        for(const FString& Item:Items)
        {
            TArray<FString> Part;
            Item.ParseIntoArray(Part,TEXT(":"),false);
            if(Item==TEXT("Known")){for(const auto& K:BlockKnown)BlockSpots.Emplace(K[0],K[1]);continue;}
            if(Part.Num() && Part[0]==TEXT("Grid"))
            {
                double G[5];
                for(int I=0;I<5;++I)G[I]=BlockGrid[I];
                if(Part.Num()!=1 && Part.Num()!=6)return false;
                for(int I=1;I<Part.Num();++I){if(!Part[I].IsNumeric())return false;G[I-1]=FCString::Atod(*Part[I]);}
                if(G[4]<.01 || G[1]<G[0] || G[3]<G[2])return false;
                for(int I=0;G[0]+I*G[4]<=G[1]+1.e-6;++I)for(int J=0;G[2]+J*G[4]<=G[3]+1.e-6;++J)BlockSpots.Emplace(G[0]+I*G[4],G[2]+J*G[4]);
                continue;
            }
            if(Part.Num()!=2 || !Part[0].IsNumeric() || !Part[1].IsNumeric())return false;
            BlockSpots.Emplace(FCString::Atod(*Part[0]),FCString::Atod(*Part[1]));
        }
        // A shard of the list, so a long sweep can run in pieces: the indices logged are the list's own.
        int From=0,Count=BlockSpots.Num();
        FParse::Value(FCommandLine::Get(),TEXT("PorterBlockFrom="),From);
        FParse::Value(FCommandLine::Get(),TEXT("PorterBlockCount="),Count);
        if(From<0 || Count<1 || From>=BlockSpots.Num())return false;
        BlockFirst=From;BlockAt=From-1;
        BlockRuns=FMath::Min(BlockSpots.Num(),From+Count);
        return true;
    }
    // The sides of a window 6 m round the player's point and the cart's parked place that the player can reach from
    // their point by Allowed() steps of 0.1 m along the world's axes, which is how Step slides, as a mask: west 1,
    // east 2, south 4, north 8. The window's edge is at least 6 m from the stall's parked cart and from the point. With
    // Out, the player is then walked by Step itself to the nearest edge cell of each side reached and put back;
    // each walk logs an exit line, and Arrived counts the walks that end on their cell.
    int BlockExits(const V From,bool Out,int& Arrived)
    {
        Arrived=0;
        if(!Allowed(From,false))return 0;
        const V Park=CartBox(BlockStall).Mid;
        const double G=.1,M=6.;
        const V Lo(FMath::Min(From.X,Park.X)-M,FMath::Min(From.Y,Park.Y)-M),Hi(FMath::Max(From.X,Park.X)+M,FMath::Max(From.Y,Park.Y)+M);
        // Cells are offsets of the player's own point, so the start is their point exactly.
        const int I0=FMath::CeilToInt((From.X-Lo.X)/G),J0=FMath::CeilToInt((From.Y-Lo.Y)/G);
        const int NX=I0+FMath::CeilToInt((Hi.X-From.X)/G)+1,NY=J0+FMath::CeilToInt((Hi.Y-From.Y)/G)+1;
        auto At=[&](int K){return From+V((K/NY-I0)*G,(K%NY-J0)*G);};
        TArray<int32> Parent,Open;
        Parent.Init(-2,NX*NY);
        Parent[I0*NY+J0]=-1;Open.Add(I0*NY+J0);
        int First[4]={-1,-1,-1,-1},Mask=0;
        for(int Head=0;Head<Open.Num();++Head)
        {
            const int K=Open[Head],I=K/NY,J=K%NY;
            const int Side=I==0?0:I==NX-1?1:J==0?2:J==NY-1?3:-1;
            if(Side>=0){if(First[Side]<0)First[Side]=K;Mask|=1<<Side;continue;}
            for(const int D:{-NY,NY,-1,1})if(Parent[K+D]==-2 && Allowed(At(K+D),false)){Parent[K+D]=K;Open.Add(K+D);}
        }
        if(!Out)return Mask;
        static const TCHAR* Sides[]={TEXT("W"),TEXT("E"),TEXT("S"),TEXT("N")};
        // Step adds to the pace (Walk), as CheckArcade's walks do; it is put back with the player.
        const double PaceBefore=Walk;
        for(int S=0;S<4;++S)if(First[S]>=0)
        {
            TArray<int32> Chain;
            for(int K=First[S];K>=0;K=Parent[K])Chain.Add(K);
            Here=From;
            for(int C=Chain.Num()-2;C>=0;--C)Step(At(Chain[C])-Here);
            const double Miss=(Here-At(First[S])).Size();
            Arrived+=int(Miss<.01);
            UE_LOG(LogTemp,Display,TEXT("PORTERBLOCK exit i=%d side=%s path=%.2f miss=%.3f arrived=%d"),BlockAt,Sides[S],(Chain.Num()-1)*G,Miss,int(Miss<.01));
        }
        Here=From;Walk=PaceBefore;
        return Mask;
    }
    // A new morning with the player standing at point BlockAt: false if the Moth pitch is not where it was.
    bool BlockPlace()
    {
        const FSpindle* Was=MothPitch();
        if(!Was)return false;
        BlockStall=*Was;
        const V Spot=BlockSpots[BlockAt];
        RetirePorter();
        if(auto* B=Blocks.Find(FIntPoint(-12,4))){B->Retire();Blocks.Remove(FIntPoint(-12,4));}
        Here=BlockStall.Centre+BlockStall.Axis*Spot.X+Left(BlockStall.Axis)*Spot.Y;
        Look=FRotator(-8.,Z(-Left(BlockStall.Axis),0).Rotation().Yaw,0.);
        // Streaming builds the block again and tends the market once, so she may be seated in this call, with the
        // player already standing at the point.
        Stream(true);
        const FSpindle* Now=MothPitch();
        return Now && (Now->Centre-BlockStall.Centre).Size()<1.e-6 && (Now->Axis-BlockStall.Axis).Size()<1.e-9;
    }
    // The nearest she, the ice she carries and the cart came to the player this frame, each swept from where it was
    // drawn last frame: her centre along the segment, the ice and the pulled cart through poses 0.02 m and 2 degrees
    // apart. A cart that is parked, or first shown, is not swept (it is drawn there at once).
    void BlockMeasure()
    {
        if(!Porter.IsValid())return;
        BlockSeated=true;
        const V L=PorterLocal(BlockStall,Here);
        auto Sweep=[](const V& A,double YawA,const V& B,double YawB,TFunctionRef<double(double,double,double)> Gap)
        {
            const double Turn=FMath::FindDeltaAngleDegrees(YawA,YawB);
            const int Steps=FMath::Max(1,FMath::Max(FMath::CeilToInt((B-A).Size()/.02),FMath::CeilToInt(FMath::Abs(Turn)/2.)));
            double Best=1.e9;
            for(int K=0;K<=Steps;++K){const double F=double(K)/Steps;Best=FMath::Min(Best,Gap(FMath::Lerp(A.X,B.X,F),FMath::Lerp(A.Y,B.Y,F),YawA+Turn*F));}
            return Best;
        };
        if(PorterStage>=0)
        {
            BlockStage=FMath::Max(BlockStage,PorterStage);
            const V A=BlockTrack?BlockFrom:PorterAt,D=PorterAt-A;
            const double U=D.SizeSquared()>1.e-12?FMath::Clamp(Dot(Here-A,D)/D.SizeSquared(),0.,1.):0.;
            BlockBody=FMath::Min(BlockBody,(Here-(A+D*U)).Size());
            if(PorterPose.Carries)
            {
                const bool Was=BlockTrack && BlockPose.Carries;
                const V From=Was?V(BlockPose.X,BlockPose.Y):V(PorterPose.X,PorterPose.Y);
                BlockIce=FMath::Min(BlockIce,Sweep(From,Was?BlockPose.Yaw:PorterPose.Yaw,V(PorterPose.X,PorterPose.Y),PorterPose.Yaw,
                    [&](double X,double Y,double Yaw){return IceGap(L,X,Y,Yaw);}));
            }
        }
        if(CartShown)
        {
            const bool Pulled=BlockCartTrack && BlockCartYaw==90. && CartYaw==90.;
            BlockCart=FMath::Min(BlockCart,Sweep(Pulled?BlockCartAt:CartAt,CartYaw,CartAt,CartYaw,
                [&](double X,double Y,double Yaw){return CartGap(L,X,Y,Yaw);}));
        }
        BlockTrack=PorterStage>=0;BlockFrom=PorterAt;BlockPose=PorterPose;
        BlockCartTrack=CartShown;BlockCartAt=CartAt;BlockCartYaw=CartYaw;
    }
    // The point's lines. End is left, stuck (she held for BlockStuck seconds without a break), unseated (she was not
    // seated that long: her seat stayed taken and no place along her haul was free), timeout, or unwalkable (the point
    // is inside a solid at the start of the day). Rounds counts the ways round she finished (PorterPlanRound), rests
    // the times she set the ice down for a holder she found no way round, and leave is how she left (PorterLeftAs:
    // none, end, off, short or gaveup).
    void BlockReport(const TCHAR* End)
    {
        const double Now=FPlatformTime::Seconds();
        auto Num=[](double D){return D>=1.e8?FString(TEXT("none")):FString::Printf(TEXT("%.3f"),D);};
        const V Spot=BlockSpots[BlockAt];
        const FString Overlaps=BlockSeated?FString::FromInt(PorterOverlaps):FString(TEXT("none"));
        if(BlockSeated)BlockOverlaps+=PorterOverlaps;
        UE_LOG(LogTemp,Display,TEXT("PORTERBLOCK point i=%d x=%.3f y=%.3f stand=%d seated=%d stage=%d waits=%d held=%.1f rounds=%d rests=%d leave=%s left=%d parked=%d end=%s body=%s cart=%s ice=%s overlaps=%s residents=%d secs=%.1f"),
            BlockAt,Spot.X,Spot.Y,int(Allowed(Here,false)),int(BlockSeated),BlockStage,BlockSeated?PorterWaits:0,BlockSeated?PorterHeld:0.,BlockSeated?PorterRounds:0,BlockSeated?PorterRests:0,
            BlockSeated && PorterGone?PorterLeftAs:TEXT("none"),int(BlockSeated && PorterGone),int(PorterParked),End,*Num(BlockBody),*Num(BlockCart),*Num(BlockIce),*Overlaps,BlockSeated?PorterBrushes:0,Now-BlockSince);
        // Trapping: the ways out at the start of the day (BlockBefore) against those with the cart where it ended.
        int Arrived=0;
        const int After=BlockExits(Here,true,Arrived);
        const bool Trapped=BlockBefore!=0 && After==0;
        BlockTrapped+=int(Trapped);
        UE_LOG(LogTemp,Display,TEXT("PORTERBLOCK trap i=%d parked=%d before=%d after=%d arrived=%d trapped=%d"),BlockAt,int(PorterParked),BlockBefore,After,Arrived,int(Trapped));
        BlockWatching=false;
    }
    void RunPorterBlock()
    {
        if(BlockOver)return;
        auto Fail=[this](const TCHAR* Why){BlockOver=true;UE_LOG(LogTemp,Error,TEXT("PORTERBLOCK fail %s"),Why);FPlatformMisc::RequestExit(false);};
        const int N=BlockFrame++;
        const double Now=FPlatformTime::Seconds();
        if(N==0)
        {
            Ride(1);
            if(MarketFixed!=MarketMorning){Fail(TEXT("phase"));return;}
            if(!ReadBlockSpots()){Fail(TEXT("list"));return;}
            FParse::Value(FCommandLine::Get(),TEXT("PorterBlockTimeout="),BlockTimeout);
            FParse::Value(FCommandLine::Get(),TEXT("PorterBlockStuck="),BlockStuck);
            UE_LOG(LogTemp,Display,TEXT("PORTERBLOCK begin sha=%s points=%d from=%d to=%d timeout=%.1f stuck=%.1f phase=%s format=11"),
                TORRID_BUILD_SHA,BlockSpots.Num(),BlockFirst,BlockRuns,BlockTimeout,BlockStuck,GMarketPhase==MarketMorning?TEXT("Morning"):TEXT("other"));
            return;
        }
        // A second of streaming at the landing before the first point, like the bench's first stop.
        if(N<30){FocusStock();return;}
        if(PorterFailed){Fail(TEXT("binding"));return;}
        if(!BlockWatching)
        {
            if(++BlockAt>=BlockRuns)
            {
                UE_LOG(LogTemp,Display,TEXT("PORTERBLOCK complete points=%d overlaps=%d trapped=%d"),BlockRuns-BlockFirst,BlockOverlaps,BlockTrapped);
                BlockOver=true;
                FPlatformMisc::RequestExit(false);return;
            }
            if(!BlockPlace()){Fail(TEXT("moth pitch"));return;}
            BlockSince=Now;BlockGoneAt=0.;BlockStage=-1;
            BlockBody=BlockCart=BlockIce=1.e9;
            BlockSeated=BlockTrack=BlockCartTrack=false;
            const V Spot=BlockSpots[BlockAt];
            UE_LOG(LogTemp,Display,TEXT("PORTERBLOCK place i=%d x=%.3f y=%.3f wx=%.3f wy=%.3f stand=%d"),BlockAt,Spot.X,Spot.Y,Here.X,Here.Y,int(Allowed(Here,false)));
            if(!Allowed(Here,false)){BlockBefore=0;BlockReport(TEXT("unwalkable"));return;}
            int Unused=0;
            BlockBefore=BlockExits(Here,false,Unused);
            BlockWatching=true;
            BlockMeasure();
            return;
        }
        // The player stands still: nothing here moves Here while she walks.
        const V Stand=Here;
        FocusStock();
        if(!MothPitch()){Fail(TEXT("moth pitch lost"));return;}
        if((Here-Stand).SizeSquared()>0.){Fail(TEXT("player moved"));return;}
        BlockMeasure();
        // An eye above the point, from the street side, for anyone watching the run.
        const Z Foot=Anchor+Z(Here-Shift,Height(Here)+.14)*100.;
        ReviewEye=Foot+Z(-Left(BlockStall.Axis)*4.,6.)*100.;
        ReviewAim=(Foot-ReviewEye).Rotation();ReviewFov=70.f;
        if(BlockSeated && PorterGone)
        {
            // She has left: the cart parks now if it can (TendPorter tries each frame); give it two seconds.
            if(BlockGoneAt<=0.)BlockGoneAt=Now;
            if(PorterParked || Now-BlockGoneAt>2.)BlockReport(TEXT("left"));
        }
        else if(!BlockSeated && Now-BlockSince>BlockStuck)BlockReport(TEXT("unseated"));
        else if(BlockSeated && PorterWaiting && Now-PorterWaitSince>BlockStuck)BlockReport(TEXT("stuck"));
        else if(Now-BlockSince>BlockTimeout)BlockReport(TEXT("timeout"));
    }

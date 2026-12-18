    // The unswitched market day (CH-11, SY-06): -SpindleCheck -MarketDayTest [-MarketDaySeconds=600], and no
    // -MarketPhase. The player rides to Old Chimes and is put on the Tram 02 approach, sixteen metres up the row from
    // Orso's counter: near enough that the charter blocks stay built at full detail and he stays seated, too far from
    // any counter for anyone to be his customer. They stand still there on the free clock until MarketDaySeconds (at
    // least 500) after the market opened (OpenMarket), through the turns to evening at 240 s and to morning at 480 s.
    // The run fails if the clock is fixed, the world pauses, the Moth pitch is lost or anything moves the player. A
    // pause or a menu stops the walking page's tick and this test with it, so the longest wall-clock gap between its
    // frames is logged (gap=) for the driver to bound. Every line is 'MARKETDAY <kind> key=value ...' with a fixed key
    // order, and 'MARKETDAY fail <why>' on failure:
    //   begin sha= seconds= clock=free|fixed unattended=0|1 opened=      (opened: seconds since OpenMarket, -1 if not)
    //   stand x= y= yaw= phase= at=
    //   phase i= phase= picks=P0,P1,P2,P3,P4 greetings= reseats=          (the phase that has just ended)
    //   turn i= phase= at= marks= marksafter= harbour= harbourafter= saves=
    //   work i= phase= from= to= customer=0|1
    //   complete turns= seconds= gap= saves= frames=
    // His reel (five three-second actions, 0 weighing, 1 wrapping, 2 serving, 3 greeting, 4 closing up) is cut only in
    // TendMoth, on a segment change: to the greeting for a customer, else to one of the phase's three work actions. A
    // change of the reel's position across one FocusStock is one cut, from the segment the reel had reached to the one
    // it was cut to, so the picks counted for a phase are the actions his routine drew on in it. A new rig, after a
    // turn rebuilt his block, is a reseat and not a cut. A turn falls inside TendMoth before his reel is tended, so a
    // cut in the frame of a turn counts for the new phase. marks and harbour are the story's marks and harbour clock
    // just before and just after the frame the turn fell in; saves counts the checkpoints written since the stand
    // (each one sets the pawn's SaveFlash to 2, which otherwise only falls).
#include "TorridBuildSha.h"
    const bool MarketDayReview=FParse::Param(FCommandLine::Get(),TEXT("MarketDayTest"));
    int MarketDayFrame=0,MarketDayTurns=0,MarketDayPhase=-1,MarketDaySaves=0,MarketDayGreetings=0,MarketDayReseats=0;
    int MarketDayPicks[5]={};
    double MarketDaySeconds=600.,MarketDayLast=0.,MarketDayGap=0.;
    float MarketDaySaveFlash=0.f;
    bool MarketDayOver=false;
    void MarketDayPhaseLine()
    {
        UE_LOG(LogTemp,Display,TEXT("MARKETDAY phase i=%d phase=%s picks=%d,%d,%d,%d,%d greetings=%d reseats=%d"),MarketDayTurns,MarketName(MarketDayPhase),
            MarketDayPicks[0],MarketDayPicks[1],MarketDayPicks[2],MarketDayPicks[3],MarketDayPicks[4],MarketDayGreetings,MarketDayReseats);
        for(int& Count:MarketDayPicks)Count=0;
        MarketDayGreetings=MarketDayReseats=0;
    }
    void RunMarketDay()
    {
        if(MarketDayOver)return;
        auto Fail=[this](const TCHAR* Why){MarketDayOver=true;UE_LOG(LogTemp,Error,TEXT("MARKETDAY fail %s"),Why);FPlatformMisc::RequestExit(false);};
        const int N=MarketDayFrame++;
        const double Now=FPlatformTime::Seconds();
        if(N==0)
        {
            Ride(1);
            FParse::Value(FCommandLine::Get(),TEXT("MarketDaySeconds="),MarketDaySeconds);
            UE_LOG(LogTemp,Display,TEXT("MARKETDAY begin sha=%s seconds=%.1f clock=%s unattended=%d opened=%.2f"),TORRID_BUILD_SHA,MarketDaySeconds,
                MarketFixed<0?TEXT("free"):TEXT("fixed"),int(FApp::IsUnattended()),MarketOpened?Now-MarketOpenedAt:-1.);
            if(MarketFixed>=0){Fail(TEXT("fixed phase"));return;}
            if(MarketDaySeconds<500.){Fail(TEXT("seconds"));return;}
            return;
        }
        // A second of streaming at the landing, as the bench and the block test give it.
        if(N<30){FocusStock();return;}
        if(N==30)
        {
            const FSpindle* Stall=MothPitch();
            if(!Stall || !TramApproach(*Stall)){Fail(TEXT("tram approach"));return;}
            if(!MarketOpened){Fail(TEXT("market not open"));return;}
            if(!EmptyFair && !Orso.IsValid()){Fail(TEXT("proprietor"));return;}
            MarketDayPhase=GMarketPhase;
            MarketDaySaveFlash=Pawn->SaveFlash;
            MarketDayLast=Now;
            UE_LOG(LogTemp,Display,TEXT("MARKETDAY stand x=%.3f y=%.3f yaw=%.2f phase=%s at=%.2f"),Here.X,Here.Y,Look.Yaw,MarketName(GMarketPhase),Now-MarketOpenedAt);
            return;
        }
        if(Pawn->GetWorld()->IsPaused()){Fail(TEXT("paused"));return;}
        MarketDayGap=FMath::Max(MarketDayGap,Now-MarketDayLast);
        MarketDayLast=Now;
        // The player stands still: nothing here moves Here while the day turns.
        const V Stand=Here;
        const int MarksBefore=Pawn->Marks.Num();
        const float HarbourBefore=Pawn->HarbourClock;
        USkeletalMeshComponent* Reel=Orso.Get();
        const double ReelBefore=Reel?Reel->GetPosition():0.;
        FocusStock();
        if(Pawn->SaveFlash>MarketDaySaveFlash+.01f)++MarketDaySaves;
        MarketDaySaveFlash=Pawn->SaveFlash;
        if(!MothPitch()){Fail(TEXT("moth pitch lost"));return;}
        if((Here-Stand).SizeSquared()>0.){Fail(TEXT("player moved"));return;}
        if(GMarketPhase!=MarketDayPhase)
        {
            MarketDayPhaseLine();
            MarketDayPhase=GMarketPhase;
            ++MarketDayTurns;
            // Read after FocusStock: the turn fell inside it, so a time read before could be a hair short of the turn.
            const double TurnedAt=FPlatformTime::Seconds();
            UE_LOG(LogTemp,Display,TEXT("MARKETDAY turn i=%d phase=%s at=%.2f marks=%d marksafter=%d harbour=%.3f harbourafter=%.3f saves=%d"),
                MarketDayTurns,MarketName(GMarketPhase),TurnedAt-MarketOpenedAt,MarksBefore,Pawn->Marks.Num(),HarbourBefore,Pawn->HarbourClock,MarketDaySaves);
        }
        USkeletalMeshComponent* ReelAfter=Orso.Get();
        if(Reel && ReelAfter==Reel)
        {
            const double ReelNow=ReelAfter->GetPosition();
            if(FMath::Abs(ReelNow-ReelBefore)>1.e-4)
            {
                const int From=int(FMath::Floor(ReelBefore/MothAction)),To=int(FMath::Floor(ReelNow/MothAction));
                const FSpindle* Near=NearPitch();
                const bool Customer=(Near && Near->Title==OrsoPitch.Title) || PorterBeat;
                if(Customer)++MarketDayGreetings;
                else if(To>=0 && To<5)++MarketDayPicks[To];
                UE_LOG(LogTemp,Display,TEXT("MARKETDAY work i=%d phase=%s from=%d to=%d customer=%d"),MarketDayTurns,MarketName(GMarketPhase),From,To,int(Customer));
            }
        }
        else if(ReelAfter!=Reel)++MarketDayReseats;
        if(Now-MarketOpenedAt>=MarketDaySeconds)
        {
            MarketDayPhaseLine();
            UE_LOG(LogTemp,Display,TEXT("MARKETDAY complete turns=%d seconds=%.2f gap=%.3f saves=%d frames=%d"),MarketDayTurns,Now-MarketOpenedAt,MarketDayGap,MarketDaySaves,N);
            MarketDayOver=true;
            FPlatformMisc::RequestExit(false);
        }
    }

#if WITH_EDITOR && !UE_BUILD_SHIPPING
    // Exercise the real district, fixtures and records inside the isolated test profile.
    if(Shot==TEXT("VeyRegion"))
    {
        using namespace VeyMetro;
        if(FScreenshotRequest::IsScreenshotRequested())return;
        static const TCHAR* const Plates[]={
            TEXT("Region-Ash.png"),
            TEXT("Region-Listen.png"),
            TEXT("Region-Tram.png"),
            TEXT("Region-Orr.png"),
            TEXT("Region-Receipt.png"),
            TEXT("Region-Reeds.png"),
            TEXT("Region-Phial.png"),
            TEXT("Region-Address.png"),
            TEXT("Region-Lobby.png"),
            TEXT("Region-Lift.png"),
            TEXT("Region-Upper.png"),
            TEXT("Region-Gauge.png"),
            TEXT("Region-Valve.png"),
            TEXT("Region-Street.png"),
            TEXT("Region-Guide.png"),
            TEXT("Region-Bench.png"),
            TEXT("Region-Movement.png"),
            TEXT("Region-Loupe.png"),
            TEXT("Region-Detail.png"),
            TEXT("Region-Hoopoe.png"),
            TEXT("Region-Signal.png"),
            TEXT("Region-Cab.png"),
            TEXT("Region-Grate.png"),
            TEXT("Region-Sewer.png"),
            TEXT("Region-Cache.png"),
            TEXT("Region-Record.png"),
            TEXT("Region-Decision.png"),
            TEXT("Region-Order.png"),
            TEXT("Region-Docket.png"),
            TEXT("Region-Slip.png"),
            TEXT("Region-Tap.png"),
            TEXT("Region-Draw.png")
        };
        if(InputStep==0)
        {
            if(!AshVisit()){UE_LOG(LogTemp,Error,TEXT("VEY UI requires -AshStairs"));FPlatformMisc::RequestExit(false);return;}
            Marks.Add(TEXT("medic"));
            SwitchArea(false);Page(EPage::Walk);bClean=false;
            EnterRegion();
            if(!Region){UE_LOG(LogTemp,Error,TEXT("VEY UI region unavailable"));FPlatformMisc::RequestExit(false);return;}
        }
        auto& R=*Region;
        // Fixed frame counts keep slow machines from taking the first frame after a cut.
        constexpr int WarmFrames=38;
        constexpr int FramesPerPlate=16;
        const int FrameNo=InputStep++;
        if(FrameNo<WarmFrames)return;
        const int Which=(FrameNo-WarmFrames)/FramesPerPlate;
        const int Phase=(FrameNo-WarmFrames)%FramesPerPlate;
        if(Which>=int(UE_ARRAY_COUNT(Plates)))
        {
            UE_LOG(LogTemp,Display,TEXT("VEY UI regional sequence complete"));
            FPlatformMisc::RequestExit(false);return;
        }
        if(!Phase)
        {
            // A failed precondition is reported by name and never photographed under a false caption.
            auto SetupPlate=[&]()->bool
            {
                switch(Which)
                {
                case 0: return R.ListeningPoint()>=0;
                case 1: R.ListenToCity();return R.EchoLife>0.;
                case 2: R.MapOpen=true;R.Destination=Closest(R.Here);return true;
                case 3: case 5:
                {
                    // Visit a shop already in the streamed block. No second district build.
                    R.MapOpen=false;R.EchoLife=0.;
                    if(R.Floor>=0)R.Out();
                    const int ShopNumber=Which==3?4:5;
                    const auto* Block=R.Blocks.Find(FIntPoint(0,0));
                    if(!Block)return false;
                    for(const auto& Lot:Block->Lots)if(Lot.Arcade==ShopNumber)
                    {
                        R.Here=Lot.Front-Left(Lot.X)*1.14;
                        if(!R.Door(Lot.Seed))return false;
                        R.UseDoor();
                        if(R.Floor!=0 || R.Home.Arcade!=ShopNumber)return false;
                        R.In=V(0,1.71);R.Look=FRotator(-9,90,0);R.Step(V(0,.96));
                        return R.AtWorks() && !R.NearLift() && !R.NearExit();
                    }
                    return false;
                }
                case 4: case 6:
                    if(!R.AtWorks())return false;
                    R.UseDoor();return R.Receipt>0.;
                case 7: case 11:
                {
                    if(R.Floor>=0)R.Out();
                    int HeightFound=2;
                    FLot Chosen{};
                    for(const auto& Pair:R.Blocks)if(Pair.Value.LOD==2)
                    for(const auto& Lot:Pair.Value.Lots)
                    {
                        if(Lot.Arcade || (Which==7?Lot.Floors<=HeightFound:Lot.Kind!=0))continue;
                        const V Foot=Lot.Front-Left(Lot.X)*1.41;
                        if(!R.Allowed(Foot,false))continue;
                        R.Here=Foot;
                        if(R.Door()!=&Lot || R.AtGrate())continue;
                        if(Which==7){HeightFound=Lot.Floors;Chosen=Lot;continue;}
                        R.UseDoor();
                        for(const auto& Meter:R.Meters)
                        {
                            const V ApproachAt=V(Meter.Hub)-V(0.,2.44);
                            if(!R.Allowed(ApproachAt,true))continue;
                            R.In=ApproachAt;R.Look=FRotator(3.5,90.,0.);
                            if(R.AtWell())return true;
                        }
                        R.Out();
                    }
                    if(Which!=7 || HeightFound<=2)return false;
                    R.Here=Chosen.Front-Left(Chosen.X)*1.41;
                    R.Ground=Height(R.Here)+(R.OnWalk(R.Here)?.14:0.);
                    R.Look=FRotator(6,Z(Left(Chosen.X),0.).Rotation().Yaw,0);
                    return R.Door(Chosen.Seed)!=nullptr;
                }
                case 8:
                    if(!R.Door())return false;
                    R.UseDoor();return R.Floor==0;
                case 9:
                    if(R.Floor!=0 || !R.Approach(R.Room.Lift,true) || !R.NearLift())return false;
                    R.UseDoor();R.Pick=R.Home.Floors-1;return R.HoldLift;
                case 10:
                    if(!R.HoldLift)return false;
                    R.UseDoor();R.Look.Pitch=-4.;return R.Floor>0;
                case 12:
                    if(!R.AtWell())return false;
                    R.UseDoor();return R.AtWell() && R.AtWell()->Age<.5;
                case 13:
                    if(R.Floor>=0)R.Out();
                    if(!R.HallView(0,0))return false;
                    R.UpdateServices(0.);return true;
                case 14:
                    for(int K=0;K<3;++K)if(R.Jobs[K].Active){R.Guide=K;return true;}
                    return false;
                case 15: return R.Guide>=0 && R.OpenBench(R.Guide);
                case 16:
                    if(R.InspectKind<0)return false;
                    R.CutAway=true;R.Spin=0.;R.Zoom=1.;R.Tilt=9.;
                    R.Jobs[R.InspectKind].Drive.Pose(true,true);return true;
                case 17:
                    R.CloseBench();R.Guide=-1;
                    if(!R.NearestCicada())
                    {
                        for(const auto& Pair:R.Blocks)
                        {
                            const auto& B=Pair.Value;
                            if(!B.Storm || !B.Storm->Ready)continue;
                            const V Spot=B.Site+V(B.Storm->Centre)*.01;
                            for(int K=0;K<12;++K)
                            {
                                const V Test=Spot+V(6,0).GetRotated(30.*K);
                                if(!R.Allowed(Test,false))continue;
                                R.Here=Test;R.Ground=Height(R.Here)+(R.OnWalk(R.Here)?.14:0.);break;
                            }
                            if(R.NearestCicada())break;
                        }
                    }
                    R.Watch=R.NearestCicada()!=nullptr;return R.Watch;
                case 18: R.LoupeZoom=true;return R.Watch;
                case 19: R.Watch=false;R.LoupeZoom=false;return R.ToBell(0) && R.NearBell();
                case 20: return R.CallBell();
                case 21:
                    if(!R.CoachCall())return false;
                    for(int N=0;N<60;++N)R.Motor(1./60.,1.,0.,false);
                    return R.Cab;
                case 22:
                {
                    R.Cab=false;R.ClearCoach();R.NoticeTime=0.;
                    const auto* Block=R.Blocks.Find(FIntPoint(0,0));
                    if(!Block || !Block->Hatch)return false;
                    R.Here=Block->Lid;R.Ground=Height(R.Here)+(R.OnWalk(R.Here)?.14:0.);
                    R.Look=FRotator(-52,22,0);return R.AtGrate();
                }
                case 23:
                    if(!R.AtGrate())return false;
                    R.UseDoor();return R.Floor==101;
                case 24: return R.Floor==101 && R.Approach(R.Room.Find) && R.AtCache();
                case 25:
                    if(!R.AtCache())return false;
                    R.UseDoor();return R.Receipt>0.;
                case 26:
                    if(!R.Knows(101))return false;
                    for(int Depth=102;Depth<=104;++Depth)
                    {
                        if(!R.Approach(R.Room.Lift,true) || !R.NearLift())return false;
                        R.UseDoor();
                        if(R.Floor!=Depth || !R.Approach(R.Room.Find) || !R.AtCache())return false;
                        R.UseDoor();
                    }
                    for(int N=0;N<2;++N)
                    {
                        if(!R.Approach(R.Room.Exit,true) || !R.NearExit())return false;
                        R.UseDoor();
                    }
                    if(R.Floor!=102 || !R.Approach(R.Room.Find))return false;
                    R.UseDoor();return R.Deliberate;
                case 27:
                    if(!R.Deliberate)return false;
                    R.Settle(false);return R.Settled();
                case 28:
                    R.Ride(1);return R.FindPitch(0) && R.NearPitch();
                case 29: return R.ReadPitch();
                case 30:
                {
                    const auto* MarketBlock=R.Blocks.Find(FIntPoint(-12,4));
                    if(!MarketBlock || MarketBlock->Fans.IsEmpty())return false;
                    const V Middle=MarketBlock->Fans[0];
                    const V Side=Left((Middle-MarketBlock->Site).GetSafeNormal());
                    R.Here=Middle-Left(Side)*2.;
                    R.Look=FRotator(-22.,Z(Left(Side),0.).Rotation().Yaw,0.);
                    R.NoticeTime=0.;R.Stream(true);
                    return R.NearCopper() && R.NearCopper()->Flow;
                }
                case 31:
                    if(auto* Tap=R.NearCopper()){R.Operate(*Tap);return R.NoticeTime>0.;}
                    return false;
                default:return false;
                }
            };
            if(!SetupPlate())
            {
                UE_LOG(LogTemp,Error,TEXT("VEY UI regional state unavailable %s"),Plates[Which]);
                InputStep+=FramesPerPlate-1;
                return;
            }
        }
        constexpr double FrameDelta=1./30.;
        for(auto& Meter:R.Meters)Meter.Update(FrameDelta);
        R.TickStorm(FrameDelta);R.UpdateServices(FrameDelta);
        R.TickCopper(FrameDelta);R.TickBells(FrameDelta);
        // Finish loading textures for the new view before it is photographed.
        if(Phase==FramesPerPlate-5)IStreamingManager::Get().StreamAllResources(5.f);
        if(Phase==FramesPerPlate-1)
        {
            const FString Target=FPaths::ProjectSavedDir()/TEXT("Screenshots")/Plates[Which];
            FScreenshotRequest::RequestScreenshot(Target,true,false);
            UE_LOG(LogTemp,Display,TEXT("VEY UI regional capture %s"),Plates[Which]);
        }
        return;
    }
#endif

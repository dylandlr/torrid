    // -LaneFilm: sixteen fixed places round Kettle Mile, the same with and without -VeyStreets, so a street can be
    // judged beside itself. Each view is timed first and photographed after. Saved/Screenshots/Streets_{old,new}_NN_Name.png
    // Metres and degrees: name, east, north, pitch, yaw. Tools/streets/preview reads this table too, and checks
    // that nobody stands in a wall in either layout.
    struct FStreetView{const TCHAR* Name;double X,Y,Pitch,Yaw;};
    static const TArray<FStreetView>& StreetViews()
    {
        static const TArray<FStreetView> Views={
            {TEXT("HallOut"),32.22,60.64,5.8,173.8},
            {TEXT("HallIn"),-20.06,65.99,8.,-5.4},
            {TEXT("Arcade"),1.87,63.92,6.,-34.3},
            {TEXT("LaneFromHall"),-19.19,66.56,7.,171.8},
            {TEXT("LaneMiddle"),-25.15,70.05,9.,185.8},
            {TEXT("LaneFromPlayhouse"),-50.28,70.96,8.,351.8},
            {TEXT("EastRoad"),59.69,17.94,7.,105.1},
            {TEXT("TapCorner"),-40.03,68.47,7.,46.8},
            {TEXT("CrewCorner"),-53.31,77.97,14.,299.8},
            {TEXT("SouthCorner"),84.35,-9.07,9.,140.},
            {TEXT("Passage"),-22.46,64.21,7.,71.8},
            {TEXT("NarrowWay"),71.81,88.37,8.,53.5},
            {TEXT("OrdinaryEast"),143.28,90.31,7.,155.6},
            {TEXT("OrdinaryWest"),-69.18,-15.56,7.,107.7},
            {TEXT("Court"),.86,9.68,8.,40.},
            {TEXT("Shop"),0.,.55,-3.,82.}};
        return Views;
    }
    // -LaneFilm -RowFilm: eight places in the twelve blocks round the lane, with and without -VeyRows.
    // Saved/Screenshots/Rows_{old,new}_NN_Name.png
    static const TArray<FStreetView>& RowViews()
    {
        static const TArray<FStreetView> Views={
            {TEXT("RowOne"),117.82,213.13,9.,101.09},
            {TEXT("RowTwo"),-20.18,272.84,9.,-108.58},
            {TEXT("RowThree"),244.35,125.35,9.,108.35},
            {TEXT("RowFour"),-72.66,243.59,9.,-165.18},
            {TEXT("RowWay"),27.95,57.07,8.,103.6},
            {TEXT("RowCornerSouth"),53.13,49.81,12.,100.9},
            {TEXT("RowCornerEast"),90.24,160.43,12.,-123.1},
            {TEXT("RowWayEast"),77.41,84.36,8.,165.3}};
        return Views;
    }
    int FilmTick=0,FilmCut=0;
    void LaneFilm()
    {
        static double Prior=0.,Opened=0.,Sum[4]={},Worst=0.;
        if(FScreenshotRequest::IsScreenshotRequested())return;
        const bool Rows=FParse::Param(FCommandLine::Get(),TEXT("RowFilm"));
        const auto& Views=Rows?RowViews():StreetViews();
        constexpr int Timed=300;
        if(FilmCut>=Views.Num()){UE_LOG(LogTemp,Display,TEXT("VEY LANE FILM PASS %d views"),FilmCut);FPlatformMisc::RequestExit(false);return;}
        const FStreetView& W=Views[FilmCut];
        const double Now=FPlatformTime::Seconds(),Gone=(Now-Prior)*1000.;
        Prior=Now;
        auto Fail=[&](const TCHAR* Why)
        {
            UE_LOG(LogTemp,Error,TEXT("VEY LANE FILM FAIL %s: %s"),W.Name,Why);
            FPlatformMisc::RequestExit(false);
        };
        if(!FilmTick)
        {
            if(!FilmCut)Ride(0);
            ClearRoom();ReviewFov=0;   // the live street camera at Here
            const bool Indoors=!Rows && FilmCut+1==Views.Num();
            // The shop is whatever opens nearest to number 23, so today's room is filmed when the lane is off.
            const V Shop=HallLane::At(75.3,3.4);
            Here=Indoors?Shop:V(W.X,W.Y);CamMove=V::ZeroVector;
            Stream(true);
            Ground=Height(Here)+(OnWalk(Here)?.14:0.);
            if(Indoors)
            {
                const FLot* Best=nullptr;
                for(const auto& Pair:Blocks)if(Pair.Value.LOD==2)for(const auto& L:Pair.Value.Lots)
                    if(!L.Arcade && !LaneShut(L) && (L.Kind==1 || L.Kind==6) && (!Best || (L.Front-Shop).SizeSquared()<(Best->Front-Shop).SizeSquared()))Best=&L;
                if(!Best){Fail(TEXT("no shop"));return;}
                const FLot Copy=*Best;Enter(Copy,0);In=V(W.X,W.Y);
                if(!Allowed(In,true))In=Room.Spawn;
            }
            else if(!Allowed(Here,false)){Fail(TEXT("no place to stand"));return;}
            Look=FRotator(W.Pitch,W.Yaw,0);
            for(double& S:Sum)S=0.;
            Worst=0.;Opened=Now;FilmTick=1;return;
        }
        // Let the blocks and textures arrive first.
        if(FilmTick==1){if(Now-Opened>=5.)FilmTick=2;return;}
        if(FilmTick<2+Timed)
        {
            ++FilmTick;
            Sum[0]+=Gone;Worst=FMath::Max(Worst,Gone);
            Sum[1]+=FPlatformTime::ToMilliseconds(GGameThreadTime);
            Sum[2]+=FPlatformTime::ToMilliseconds(GRenderThreadTime);
            Sum[3]+=FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
            return;
        }
        if(FilmTick==2+Timed)
        {
            const FString Name=FString::Printf(TEXT("%s_%s_%02d_%s"),Rows?TEXT("Rows"):TEXT("Streets"),(Rows?VeyRows():VeyStreets())?TEXT("new"):TEXT("old"),FilmCut+1,W.Name);
            UE_LOG(LogTemp,Display,TEXT("VEY LANE FILM %s here %.2f %.2f look %.1f %.1f frame %.2f worst %.2f game %.2f render %.2f gpu %.2f ms"),
                *Name,Here.X,Here.Y,Look.Pitch,Look.Yaw,Sum[0]/Timed,Worst,Sum[1]/Timed,Sum[2]/Timed,Sum[3]/Timed);
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/(Name+TEXT(".png")),false,false);
            ++FilmTick;return;
        }
        ++FilmCut;FilmTick=0;
    }
    // -LaneWalk -usefixedtimestep -fps=96: the same streets on foot, to see what stills can't show, such as shimmer.
    // Every fourth tick is a picture, 24 a second; the smoothing of edges leans on the frame before, so bigger steps would lie.
    // Three walks of six seconds at 1.5 m/s, looking a little down. Saved/Screenshots/Walk_{plain,skin}_NNNN.jpg. Not a timing.
    int WalkTick=0,WalkCut=0,WalkShot=0;
    void LaneWalk()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        // The second row road, the first, and Hall Lane: road, pavement and walls together.
        static const FStreetView Walks[]={RowViews()[1],RowViews()[0],StreetViews()[3]};
        constexpr int Warm=480,Length=576,Stride=4,Cuts=UE_ARRAY_COUNT(Walks);
        constexpr double Step=1.5/96.;
        auto Quit=[](){FPlatformMisc::RequestExit(false);};
        if(!FParse::Param(FCommandLine::Get(),TEXT("usefixedtimestep")))
        {UE_LOG(LogTemp,Error,TEXT("VEY LANE WALK FAIL add -usefixedtimestep -fps=96"));Quit();return;}
        if(WalkCut>=Cuts)
        {
            const int Due=Cuts*Length/Stride;
            if(WalkShot==Due){UE_LOG(LogTemp,Display,TEXT("VEY LANE WALK PASS %d frames"),WalkShot);}
            else {UE_LOG(LogTemp,Error,TEXT("VEY LANE WALK FAIL %d of %d frames"),WalkShot,Due);}
            Quit();return;
        }
        const FStreetView& W=Walks[WalkCut];
        const V Ahead=V(FMath::Cos(FMath::DegreesToRadians(W.Yaw)),FMath::Sin(FMath::DegreesToRadians(W.Yaw)));
        auto Footing=[&](V Q){return Height(Q)+(OnWalk(Q)?.14:0.);};
        if(!WalkTick)
        {
            if(!WalkCut)Ride(0);
            ClearRoom();ReviewFov=0;
            Here=V(W.X,W.Y);CamMove=V::ZeroVector;
            Stream(true);
            Ground=Footing(Here);
            Look=FRotator(-4.,W.Yaw,0.);
            WalkTick=1;return;
        }
        // Let the blocks and textures arrive first.
        if(WalkTick<=Warm){++WalkTick;return;}
        const int Gone=WalkTick-Warm-1;
        if(Gone>=Length){++WalkCut;WalkTick=0;return;}
        const V Next=Here+Ahead*Step;
        if(Allowed(Next,false))Here=Next;
        else if(Gone%96==0){UE_LOG(LogTemp,Warning,TEXT("VEY LANE WALK %s stopped by something at %.2f %.2f"),W.Name,Here.X,Here.Y);}
        Stream(false);
        Ground=FMath::Lerp(Ground,Footing(Here),.08);   // a kerb is a step, not a jump
        if(Gone%Stride==0)
        {
            const FString Name=FString::Printf(TEXT("Walk_%s_%04d.jpg"),FParse::Param(FCommandLine::Get(),TEXT("VeySkins"))?TEXT("skin"):TEXT("plain"),WalkShot++);
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/Name,false,false);
        }
        ++WalkTick;
    }

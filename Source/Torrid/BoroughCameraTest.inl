    int HallTick=0;
    // Exercise the normal keyboard, pad and exit paths in a dedicated review process.
    int ValveKeyFrame=0;
    TWeakObjectPtr<UProceduralMeshComponent> RetiredHand;
    void CheckValveKeys(APlayerController* PC)
    {
        const int F=ValveKeyFrame++;
        auto Tap=[&](int First,FKey Key)
        {
            if(F==First || F==First+2)
                PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key,F==First?IE_Pressed:IE_Released,F==First?1.f:0.f));
        };
        auto Bad=[&](const TCHAR* S){UE_LOG(LogTemp,Error,TEXT("VEY VALVE INPUT failed %d %s"),F,S);FPlatformMisc::RequestExit(false);};
        Tap(36,EKeys::E);Tap(96,EKeys::Gamepad_FaceButton_Bottom);Tap(124,EKeys::C);Tap(144,EKeys::E);
        if(F==29 || F==49 || F==105 || F==136 || F==165)
        {
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Pressure%03d.png"),F),true,false);
        }
        if(F==30)
        {
            if(!AtWell()){Bad(TEXT("reach"));return;}
            RetiredHand=Meters[0].Arm;
        }
        if(F==49 || F==109)
        {
            if(!AtWell() || Meters[0].Age>.8 || Meters[0].Level>.5 || Meters[1].Age<9.){Bad(TEXT("input"));return;}
            UE_LOG(LogTemp,Display,TEXT("VEY VALVE INPUT %s level %.5f"),F==49?TEXT("keyboard"):TEXT("pad"),Meters[0].Level);
        }
        if(F==136 && (Floor>=0 || Meters.Num() || (RetiredHand.IsValid() && RetiredHand->IsRegistered())))
            {Bad(TEXT("exit"));return;}
        if(F==170)
        {
            if(Floor!=0 || Meters.Num()!=2 || Meters[0].Age<9. || RetiredHand.Get()==Meters[0].Arm){Bad(TEXT("rebuild"));return;}
            UE_LOG(LogTemp,Display,TEXT("VEY VALVE INPUT PASS release, exit, return"));
            FPlatformMisc::RequestExit(false);
        }
    }
    // Isolated editor review. Walk from the public aisle into a close inspection
    // of a real installed collector. The room is streamed by the normal doorway.
    int LatheTick=0;
    void LatheFilm()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        auto Fail=[](const TCHAR* Why){UE_LOG(LogTemp,Error,TEXT("VEY LATHE %s"),Why);FPlatformMisc::RequestExit(false);};
        if(FParse::Param(FCommandLine::Get(),TEXT("LatheRooms")))
        {
            if(!LatheTick++)HallTick=16*43;
            if(HallTick<24*43){HallCheck();return;}
            UE_LOG(LogTemp,Display,TEXT("VEY LATHE ROOMS PASS"));FPlatformMisc::RequestExit(false);return;
        }
        const int Frame=LatheTick++-36;
        if(Frame==-36)
        {
            HallTick=16*43;HallCheck();
            if(Floor!=0 || !Room.CaseLight.IsSet()){Fail(TEXT("missing collector"));return;}
            IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Lathe")),true);
            // The delegate captures no actor or world references and lives for this test process only.
            UGameViewportClient::OnScreenshotCaptured().AddLambda([](int32 Width,int32 Height,const TArray<FColor>& Pixels)
            {
                static int Serial=0;
                const FString File=FPaths::ProjectSavedDir()/TEXT("Lathe")/FString::Printf(TEXT("Approach%03d.jpg"),Serial++);
                if(Pixels.Num()!=Width*Height || !FImageUtils::SaveImageByExtension(*File,FImageView(Pixels.GetData(),Width,Height),95))
                {
                    UE_LOG(LogTemp,Error,TEXT("VEY LATHE failed recording"));FPlatformMisc::RequestExit(false);
                }
            });
        }
        if(Frame>=72)
        {
            UE_LOG(LogTemp,Display,TEXT("VEY LATHE PASS 72"));FPlatformMisc::RequestExit(false);return;
        }
        const Z Hub=Room.CaseLight.GetValue()+Z(.591,.82,-.433);
        const double T=FMath::Clamp(Frame/71.,0.,1.);
        const double Ease=T*T*(3.-2.*T);
        const Z Foot=Hub+Z(.84-1.26*Ease,-3.05+2.16*Ease,-.47+.016*FMath::Sin(17.*Ease));
        if(!Allowed(V(Foot),true)){Fail(TEXT("blocked sightline"));return;}
        const bool Trip=FParse::Param(FCommandLine::Get(),TEXT("ValveCheck"));
        if(Trip)
        {
            if(Meters.Num()!=2 || Meters[0].Parts.Num()!=17){Fail(TEXT("meter assembly"));return;}
            auto& Dial=Meters[0];
            if(Frame<=0){Dial.Time=0.;Dial.Age=10.;Dial.Update(0.);}
            if(Frame==0)
            {
                if(AtWell()){Fail(TEXT("valve at entrance"));return;}
                In=V(Dial.Hub)-V(0.,2.13);Look=FRotator(7.,-90.,0.);
                if(!Allowed(In,true) || AtWell()){Fail(TEXT("reach exclusion"));return;}
                Look.Yaw=90.;
                if(AtWell()!=&Dial){Fail(TEXT("reach"));return;}
            }
            if(Frame==9 || Frame==16)UseDoor();
            if(Frame>=0)
            {
                const Z A=Dial.Rod->GetRelativeTransform().TransformPosition(Z(0.,0.,-17.));
                const Z B=Dial.Slide->GetRelativeLocation();
                const double Miss=V(A.X-B.X,A.Z-B.Z).Size();
                const Z Tip=Dial.Arm->GetRelativeTransform().GetRotation().RotateVector(Z::ForwardVector);
                const Z Crank=Dial.Pinion->GetRelativeTransform().GetRotation().RotateVector(Z::ForwardVector);
                UE_LOG(LogTemp,Display,TEXT("VEY valve %d %.7f %.7f %.7f %.7f %.7f %.7f %d %.7f %.7f %.7f"),
                    Frame,Dial.Level,Tip.X,Tip.Z,Crank.X,Crank.Z,Dial.Throw,Dial.Lit,Miss,Dial.Water->GetRelativeScale3D().Z,Meters[1].Age);
                const double FloatZ=Dial.FloatBar->GetRelativeLocation().Z;
                const Z Grip=Dial.Valve->GetRelativeTransform().TransformPosition(Z(13.8,0.,0.));
                UE_LOG(LogTemp,Display,TEXT("VEY float %d %.6f %.6f %.6f"),Frame,FloatZ,Grip.X,Grip.Z);
                if(Miss>.01 || Dial.Level<=0. || Dial.Level>=1.){Fail(TEXT("kinematics"));return;}
            }
        }
        ReviewEye=Anchor+Foot*100.;
        ReviewAim=(Hub+Z(-.23+.37*Ease,0.,-.18+.11*Ease)-Foot).Rotation();
        ReviewFov=66.f;
        if(FParse::Param(FCommandLine::Get(),TEXT("ValveWide")))
        {
            ReviewEye=Anchor+(Hub+Z(0.,-3.25,-.47))*100.;
            ReviewAim=(Anchor+(Hub-Z(0.,0.,.384))*100.-ReviewEye).Rotation();
            ReviewFov=72.f;
        }
        if(Frame>=0)
        {
            UE_LOG(LogTemp,Display,TEXT("VEY approach %d %.4f %.4f %.4f"),Frame,Foot.X,Foot.Y,Foot.Z);
            FScreenshotRequest::RequestScreenshot(true);
        }
    }
    bool HallView(int StopId,int Pose)
    {
        Ride(StopId);
        ReviewFov=0;
        if(StopId==15)return true;
        const auto& Tram=Stops[StopId];
        const auto* B=Blocks.Find(FIntPoint(Tram.I,Tram.J));
        if(!B || B->VaultHalf<=0.)return false;
        V Dir=B->VaultAxis;
        if(Pose==1)Dir=-Dir;
        double Range=B->VaultHalf+(Pose==1?10.5:StopId%4? -5.:2.);
        for(int J=0;J<18;J++)
        {
            V Test=B->VaultMid-Dir*Range+Left(Dir)*(StopId%3-1)*1.1;
            if(Allowed(Test,false))
            {
                Here=Test;
                Ground=Height(Here)+(OnWalk(Here)?.14:0.);
                Look=Z(B->VaultMid-Test,FMath::Max(1.45,B->VaultRise*.56-1.64)).Rotation();
                return true;
            }
            Range*=.91;
        }
        return false;
    }
    // A camera pass only. Inspect real traders on their assigned walks at the
    // shared hold. No actors are teleported or added for this recording.
    // A reproducible eye-level pass across real generated shop windows.
    V WindowCentre=V::ZeroVector,WindowAxis=V::ZeroVector;
    double WindowBase=0.;
    void CabinetFilm(int LandingCut=-1)
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        const int Cut=LandingCut>=0?LandingCut:HallTick/88,Frame=LandingCut>=0?0:HallTick%88;
        if(LandingCut<0)++HallTick;
        if(Cut>=8){UE_LOG(LogTemp,Display,TEXT("VEY CABINET PASS"));FPlatformMisc::RequestExit(false);return;}
        auto Fail=[&](const TCHAR* Why){UE_LOG(LogTemp,Error,TEXT("VEY CABINET FAIL %d %s"),Cut,Why);FPlatformMisc::RequestExit(false);};
        if(!Frame)
        {
            if(!Cut && LandingCut<0)
            {
                IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Cabinet")),true);
                UGameViewportClient::OnScreenshotCaptured().AddLambda([](int32 Width,int32 Height,const TArray<FColor>& Pixels)
                {
                    static int Serial=0;
                    const FString File=FPaths::ProjectSavedDir()/TEXT("Cabinet")/FString::Printf(TEXT("Shop%03d.jpg"),Serial++);
                    if(Pixels.Num()!=Width*Height || !FImageUtils::SaveImageByExtension(*File,FImageView(Pixels.GetData(),Width,Height),96))
                    {UE_LOG(LogTemp,Error,TEXT("VEY CABINET failed recording"));FPlatformMisc::RequestExit(false);}
                });
            }
            double Best=1.e20;
            FLot ViewLot{};
            for(int Try=0;Try<15 && Best>1.e19;++Try)
            {
                Ride((Cut*2+Try*7)%15);
                for(auto& Pair:Blocks)
                {
                    auto& Parcel=Pair.Value;
                    if(Parcel.LOD!=2)continue;
                    FPen Inspector(Parcel);
                    for(const FLot& L:Parcel.Lots)
                    {
                        if(L.Arcade)continue;
                        const int T=TradeOf(L);
                        const bool Book=T==1 || T==6 || T==8 || T==11 || T==14;
                        const bool Fruit=T==1 || T==3 || T==5 || T==15;
                        const bool Barrel=T==0 || T==4 || T==6 || T==8 || T==14;
                        const bool Fit=Cut==0?L.Kind==4:Cut==1?L.Kind==1 && Book:
                            Cut==2?L.Kind==6 && Fruit:Cut==3?L.Kind==6 && Barrel:
                            Cut==4?L.Kind==1 && T==2:Cut==5?L.Kind==6 && !Barrel && !Fruit:
                            Cut==6?L.Kind==1 && (T==4||T==5||T==12):L.Kind==1 && (T==0||T==3);
                        if(!Fit)continue;
                        FVeyShopBays Grid(L,VeyVentSide(Inspector,L));
                        for(int S:{-1,1})
                        {
                            if(Grid.Reserved(S,0))continue;
                            const V Aim=L.Front+L.X*S*(1.471+.5*Grid.Pitch);
                            bool Free=true;
                            for(int A=0;A<=16;++A)
                            {
                                const double F=A/16.;
                                if(!Allowed(Aim+L.X*(1.32-2.64*F)-Left(L.X)*(1.94-.59*FMath::Sin(F*UE_PI)),false)){Free=false;break;}
                            }
                            if(!Free)continue;
                            const double Score=(Aim-Here).SizeSquared()+FMath::Abs(Grid.Pitch-2.61)*20.+(L.Directory%1000)*.000001;
                            if(Score<Best)
                            {
                                Best=Score;ViewLot=L;WindowCentre=Aim;WindowAxis=L.X;
                                WindowBase=Height(L.Front)+.14;
                            }
                        }
                    }
                }
            }
            if(Best>1.e19){Fail(TEXT("no clear window"));return;}
            Here=WindowCentre-Left(WindowAxis)*1.35;
            for(auto& Pair:Blocks)VeyRestock(Pair.Value,Pawn,Here);
            if(LandingCut>=0)
            {
                Ground=Height(Here)+.14;
                Look=FRotator(-14.,Z(Left(WindowAxis),0.).Rotation().Yaw,0.);
                UE_LOG(LogTemp,Display,TEXT("VEY interactive counter %d %s"),ViewLot.Directory,*Address(ViewLot));
                return;
            }
            Ground=Height(Here)+.14;
            UE_LOG(LogTemp,Display,TEXT("VEY showcase %d %d %d %s"),Cut,ViewLot.Directory,TradeOf(ViewLot),*Address(ViewLot));
        }
        const double T=FMath::Clamp((Frame-40.)/47.,0.,1.);
        const double F=T*T*(3.-2.*T);
        const V Cam=WindowCentre+WindowAxis*(1.32-2.64*F)-Left(WindowAxis)*(1.94-.59*FMath::Sin(F*UE_PI));
        if(!Allowed(Cam,false)){Fail(TEXT("blocked"));return;}
        ReviewEye=Anchor+Z(Cam-Shift,Height(Cam)+1.69)*100.;
        ReviewAim=(Anchor+Z(WindowCentre-Shift,WindowBase+1.36)*100.-ReviewEye).Rotation();
        ReviewFov=71.;
        if(Frame>=40)
        {
            UE_LOG(LogTemp,Display,TEXT("VEY cabinet pose %d %d %.4f %.4f %.4f"),Cut,Frame,Cam.X,Cam.Y,WindowBase);
            FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("Cabinet%03d.jpg"),Cut*48+Frame-40),false,false);
        }
    }
    void TradeFilm()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        constexpr int Town[]={0,2,8,3};
        constexpr int Courier[]={1,4,7,11};
        const int Cut=HallTick/120,Frame=HallTick%120;
        ++HallTick;
        if(Cut>=4){UE_LOG(LogTemp,Display,TEXT("VEY TRADE PASS"));FPlatformMisc::RequestExit(false);return;}
        if(!Frame)
        {
            if(!HallView(Town[Cut],0))FPlatformMisc::RequestExit(false);
            return;
        }
        if(Frame<3)return;
        const int Lead=Courier[Cut];
        const auto& Way=Paths[Lead];
        const V Axis=(Way.Value-Way.Key).GetSafeNormal();
        const V Mid=(Way.Key+Way.Value)*.5;
        const double Len=(Way.Value-Way.Key).Size()*.5-.77;
        if(Len<1.){UE_LOG(LogTemp,Error,TEXT("VEY no trade route"));FPlatformMisc::RequestExit(false);return;}
        const double SpeedM=Pawn->Rounds[Lead].Speed*.01;
        const double Span=Len/SpeedM+FMath::Min(.51,Len/(SpeedM*3.));
        const double Period=2.*Span+10.4+Lead%5+2.85+.81*(Lead%4);
        const double ShiftTime[]={.30,.74,.09,.54};
        Pawn->Clock=float(Period*(1.-ShiftTime[Cut])+Span+1.85+(Frame-24)/24.);
        const double T=FMath::Clamp((Frame-24)/95.,0.,1.);
        // Inside the colonnade at the third stop, shoot from the pavement.
        const bool Close=Cut==2;
        const V Camera=Mid-Left(Axis)*(Close?1.45-.12*T:3.64-T*.33)+Axis*((T-.5)*(Close?.33:.89));
        ReviewEye=Anchor+Z(Camera-Shift,Height(Camera)+1.57)*100.;
        ReviewAim=(Anchor+Z(Mid-Shift,Height(Mid)+(Close?1.36:1.10))*100.-ReviewEye).Rotation();
        ReviewFov=Close?86.:61.;
        if(Frame==24)UE_LOG(LogTemp,Display,TEXT("VEY trade %d leader=%d length=%.2f"),Cut,Lead,Len);
        if(Frame>=24)FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Trade%04d.png"),Cut*96+Frame-24),true,false);
    }
    void StreetFilm()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        constexpr int StopsToVisit[]={0,2,3,8,5};
        const int Cut=HallTick/120,Frame=HallTick%120;
        ++HallTick;
        if(Cut>=5){UE_LOG(LogTemp,Display,TEXT("VEY FILM PASS"));FPlatformMisc::RequestExit(false);return;}
        const int S=StopsToVisit[Cut];
        if(Frame==0 && !HallView(S,Cut%2)){FPlatformMisc::RequestExit(false);return;}
        if(Frame<24)return;
        const auto& Tram=Stops[S];
        const auto& Block=Blocks.FindChecked(FIntPoint(Tram.I,Tram.J));
        const double T=(Frame-24)/95.;
        const V D=Block.VaultAxis*(Cut%2?-1.:1.);
        Step(D*(2.23/24.));
        Ground=Height(Here)+(OnWalk(Here)?.14:0.);
        const double Pan=FMath::SmoothStep(0.,1.,T);
        Look.Yaw=Z(D,0).Rotation().Yaw+(Cut%2?1.:-1.)*(12.*Pan-6.);
        Look.Pitch=(Cut==0?12.:5.)+(Cut==4?16.:9.)*Pan;
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Street%04d.png"),Cut*96+Frame-24),true,false);
    }
    // Follow walkers on their own errands: the face, the key, the stride, a close look, a tail and the street.
    // Nobody is moved or added for the camera. Six cuts of four seconds at 24 frames.
    int WinderCut=0,WinderTick=0,WinderWho=-1,WinderStop=0,WinderShot=0;
    int WinderNo[4]={};
    uint32 WinderSeen=0;
    double WinderYaw=0.,WinderSide=0.,WinderRange=1.;
    Z WinderWas[VeyResidents]{};
    UProceduralMeshComponent* Trunk(int I)const{return Pawn->Shapes.FindRef(Pawn->WalkerId(I)+TEXT("T")).Get();}
    void WinderFilm()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        struct FView{int Stop;double Bearing,Range,Eye,Aim,Fov;};
        static constexpr FView Views[]={{0,24.,3.3,1.35,.93,62.},{2,157.,2.4,1.62,1.2,52.},{8,80.,3.2,1.2,.92,62.},
                                        {3,17.,1.25,1.6,1.52,46.},{5,196.,4.6,1.85,1.05,60.},{0,10.,6.8,1.7,1.,64.}};
        // Without the fixed clock a fast PC moves the walkers a centimetre a frame, and they all look idle.
        if(!FParse::Param(FCommandLine::Get(),TEXT("usefixedtimestep")))
        {
            UE_LOG(LogTemp,Error,TEXT("VEY WINDER FILM FAIL add -usefixedtimestep -fps=24"));
            FPlatformMisc::RequestExit(false);return;
        }
        constexpr int Cuts=UE_ARRAY_COUNT(Views);
        if(WinderCut>=Cuts)
        {
            if(WinderShot==Cuts){UE_LOG(LogTemp,Display,TEXT("VEY WINDER FILM PASS %d cuts"),WinderShot);}
            else {UE_LOG(LogTemp,Error,TEXT("VEY WINDER FILM FAIL %d of %d cuts"),WinderShot,Cuts);}
            FPlatformMisc::RequestExit(false);return;
        }
        const FView& W=Views[WinderCut];
        if(!WinderTick++)
        {
            WinderWho=-1;
            for(auto& Was:WinderWas)Was=Z::ZeroVector;
            // Another quarter each time the last one had nobody in a good place.
            constexpr int Others[]={0,2,3,8,5};
            for(int& No:WinderNo)No=0;
            HallView(WinderStop?Others[(WinderCut+WinderStop)%5]:W.Stop,WinderStop/5%2);
            return;
        }
        auto Spot=[&](const Z& P){return V(P-Anchor)/100.+Shift;};
        auto LensAt=[&](V Q,double Yaw,double Side,double Range){const double A=FMath::DegreesToRadians(Yaw+Side);return Q+V(FMath::Cos(A),FMath::Sin(A))*Range;};
        if(WinderWho<0)
        {
            double Best=1.e9;
            for(int I=0;I<VeyResidents;++I)
            {
                auto* Body=Trunk(I);
                if(!Body || !Body->IsVisible()){WinderWas[I]=Z::ZeroVector;continue;}
                const Z P=Body->GetComponentLocation(),Gone=P-WinderWas[I];
                WinderWas[I]=P;
                if(WinderTick<48)continue;
                if(Gone.Size2D()<2.4 || Gone.Size2D()>20.){++WinderNo[0];continue;}
                const double Yaw=Gone.Rotation().Yaw;
                const V Q=Spot(P),D=V(Gone).GetSafeNormal();
                // Room for the whole shot before the walker reaches a counter, a partner or the end of the walk.
                V A=Paths[I].Key,B=Paths[I].Value;
                const V Along=(B-A).GetSafeNormal();
                const double Length=(B-A).Size(),Stop=FMath::Abs(ErrandStops[I]);
                // Service staff walk a duty route of their own, which may turn or go indoors. Leave them be,
                // and wait for somebody new in every cut, so that the film shows different coats.
                if(FMath::Abs(Dot(Q-A,Left(Along)))>.3 || FMath::Abs(Dot(D,Along))<.99 || (WinderStop<5 && ((WinderSeen>>(I%6))&1u))){++WinderNo[3];continue;}
                bool Paired=false;
                for(const auto& Other:Paths)Paired|=Other.Key==Paths[I].Value && Other.Value==Paths[I].Key;
                if(Paired)B=(A+B)*.5-Along*.77;
                else if(Stop>0.){const V Counter=A+Along*Stop;if(Stop<Length*.5)A=B;B=Counter;}
                const double Need=Gone.Size2D()*.01*106.;
                if(Length<4. || FMath::Max(Dot(A-Q,D),Dot(B-Q,D))<Need+.2){++WinderNo[1];continue;}
                // The wanted angle first, then its mirror, then wider and nearer. Follow the lens through the
                // whole shot: nothing solid may stand at it or between it and either side of the walker.
                bool Found=false;
                for(double Near:{1.,.92,.85})
                for(double Turn:{0.,12.,-12.,25.,-25.,40.,-40.})
                for(double Hand:{1.,-1.})
                {
                    if(Found)break;
                    const double Side=Hand*(W.Bearing+Turn),Range=W.Range*Near;
                    bool Clear=true;
                    for(double Ahead=0.;Ahead<=Need && Clear;Ahead+=.3)
                    {
                        const V At=Q+D*Ahead,Lens=LensAt(At,Yaw+FMath::SmoothStep(0.,1.,Ahead/Need)*9.-4.5,Side,Range);
                        const V Wide=Left((Lens-At).GetSafeNormal())*.28;
                        for(double T=.12;T<1. && Clear;T+=.25/Range)
                            Clear=Allowed(FMath::Lerp(At+Wide,Lens,T),false) && Allowed(FMath::Lerp(At-Wide,Lens,T),false);
                        Clear=Clear && Allowed(Lens,false);
                    }
                    if(!Clear)continue;
                    Found=true;
                    const double Score=(Q-Here).Size()+(1.-Near)*40.+FMath::Abs(Turn)*.4+(((WinderSeen>>(I%6))&1u)?200.:0.);
                    if(Score<Best){Best=Score;WinderWho=I;WinderYaw=Yaw;WinderSide=Side;WinderRange=Range;}
                }
                if(!Found)++WinderNo[2];
            }
            if(WinderWho<0)
            {
                if(WinderTick>600)
                {
                    UE_LOG(LogTemp,Display,TEXT("VEY WINDER FILM cut %d try %d found nobody: standing %d, short walk %d, blocked %d, on duty or seen %d"),WinderCut,WinderStop,WinderNo[0],WinderNo[1],WinderNo[2],WinderNo[3]);
                    if(++WinderStop>=10){WinderStop=0;++WinderCut;}
                    WinderTick=0;
                }
                return;
            }
            WinderSeen|=1u<<(WinderWho%6);
            UE_LOG(LogTemp,Display,TEXT("VEY WINDER FILM cut %d follows %d"),WinderCut,WinderWho);
            WinderTick=1000000;
        }
        auto* Body=Trunk(WinderWho);
        const int Frame=WinderTick-1000001;
        if(!Body || Frame>=96+8){WinderShot+=Frame>=96+8;WinderStop=0;++WinderCut;WinderTick=0;return;}
        const V Q=Spot(Body->GetComponentLocation());
        const double Drift=FMath::SmoothStep(0.,1.,FMath::Clamp(Frame/95.,0.,1.))*9.-4.5;
        const V Cam=LensAt(Q,WinderYaw+Drift,WinderSide,WinderRange);
        const double Floor0=Height(Q)+.14;
        // Stand where the lens is, so near blocks, clothes and hands are drawn at their closest detail.
        Here=Cam;Ground=Height(Here)+(OnWalk(Here)?.14:0.);Stream(false);
        ReviewEye=Anchor+Z(Cam-Shift,Floor0+W.Eye)*100.;
        ReviewAim=(Anchor+Z(Q-Shift,Floor0+W.Aim)*100.-ReviewEye).Rotation();
        ReviewFov=W.Fov;
        if(Frame>=8)
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Winder%04d.jpg"),WinderCut*96+Frame-8),false,false);
    }
    // One Dryhand runs down at its errand, is wound, wakes and speaks; another greets the lens; a third shows its coat.
    // The camera waits for walkers who really stand there. Every sound is logged with its frame, so the film can be mixed.
    int LifeCut=0,LifeTick=0,LifeWho=-1,LifeStop=0,LifeFrame=0;
    double LifeSide[5]={};
    void LifeFilm()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        // Side of the face, metres away, lens height, aim height, field of view, seconds it must still stand, cuts on the same walker.
        struct FCut{int Frames;double Bearing,Range,Eye,Aim,Fov,Left;int Group;};
        static constexpr FCut Cuts[]={{118,34.,1.9,1.5,1.3,50.,2.6,3},{150,150.,1.25,1.58,1.27,50.,0.,0},{146,24.,.86,1.6,1.54,40.,0.,0},
                                      {112,-26.,.8,1.58,1.53,40.,1.,1},{72,30.,.95,1.2,1.17,42.,3.4,1}};
        constexpr int Warm=8;
        auto Quit=[](){FPlatformMisc::RequestExit(false);};
        if(!FParse::Param(FCommandLine::Get(),TEXT("usefixedtimestep")) || !Pawn->bWinders)
        {UE_LOG(LogTemp,Error,TEXT("VEY WINDER LIFE FAIL needs the Dryhands and -usefixedtimestep -fps=24"));Quit();return;}
        if(LifeCut>=UE_ARRAY_COUNT(Cuts)){UE_LOG(LogTemp,Display,TEXT("VEY WINDER LIFE PASS %d frames"),LifeFrame);Quit();return;}
        auto Spot=[&](const Z& P){return V(P-Anchor)/100.+Shift;};
        auto LensAt=[&](V Q,double Yaw,double Range){const double A=FMath::DegreesToRadians(Yaw);return Q+V(FMath::Cos(A),FMath::Sin(A))*Range;};
        if(LifeWho<0)
        {
            constexpr int LifeStops[]={0,2,3,8,5,1};
            if(!LifeTick++){HallView(LifeStops[(LifeCut+LifeStop)%6],LifeStop/6%2);return;}
            for(int I=0;I<Pawn->Winders.Num() && LifeWho<0 && LifeTick>48;++I)
            {
                const auto& W=Pawn->Winders[I];
                if(W.Left<Cuts[LifeCut].Left || W.Spring || ((WinderSeen>>(I%6))&1u))continue;
                const V Q=Spot(W.Base);
                bool All=true;
                for(int C=LifeCut;C<LifeCut+Cuts[LifeCut].Group && All;++C)
                {
                    // The wanted side first, then its mirror, then wider. Nothing solid may stand between.
                    bool Found=false;
                    for(double Turn:{0.,10.,-10.,20.,-14.,30.})for(double Hand:{1.,-1.})
                    {
                        if(Found)break;
                        const double Side=Hand*(Cuts[C].Bearing+Turn*FMath::Sign(Cuts[C].Bearing));
                        const V Lens=LensAt(Q,W.Yaw+Side,Cuts[C].Range),Wide=Left((Lens-Q).GetSafeNormal())*.18;
                        bool Clear=Allowed(Lens,false);
                        for(double T=.3;T<1. && Clear;T+=.17)Clear=Allowed(FMath::Lerp(Q+Wide,Lens,T),false) && Allowed(FMath::Lerp(Q-Wide,Lens,T),false);
                        if(Clear){Found=true;LifeSide[C]=Side;}
                    }
                    All=Found;
                }
                if(All)LifeWho=I;
            }
            if(LifeWho<0)
            {
                if(LifeTick>720)
                {
                    LifeTick=0;
                    if(++LifeStop>=12){UE_LOG(LogTemp,Error,TEXT("VEY WINDER LIFE FAIL cut %d found nobody standing in the clear"),LifeCut);Quit();}
                }
                return;
            }
            WinderSeen|=1u<<(LifeWho%6);
            LifeTick=0;WinderYaw=Pawn->Winders[LifeWho].Yaw;
            UE_LOG(LogTemp,Display,TEXT("VEY WINDER LIFE cut %d shows %d"),LifeCut,LifeWho);
        }
        const FCut& C=Cuts[LifeCut];
        const int F=LifeTick++-Warm;
        const auto& W=Pawn->Winders[LifeWho];
        const V Q=Spot(W.Base);
        const V Cam=LensAt(Q,WinderYaw+LifeSide[LifeCut]+FMath::SmoothStep(0.,1.,FMath::Clamp(double(F)/C.Frames,0.,1.))*6.-3.,C.Range);
        const double Pavement=Height(Q)+.14;
        Here=Cam;Ground=Height(Here)+(OnWalk(Here)?.14:0.);Stream(false);
        ReviewEye=Anchor+Z(Cam-Shift,Pavement+C.Eye)*100.;
        ReviewAim=(Anchor+Z(Q-Shift,Pavement+C.Aim)*100.-ReviewEye).Rotation();
        ReviewFov=C.Fov;
        if(F<0)return;
        Pawn->WinderFrame=LifeFrame;
        if(LifeCut==0 && F==5)Pawn->StopWinder(LifeWho);
        if(LifeCut==1 && F==8){Pawn->bWinderHold=true;if(!Pawn->WindWinder(LifeWho)){UE_LOG(LogTemp,Error,TEXT("VEY WINDER LIFE FAIL it would not be wound"));Quit();return;}}
        if(LifeCut==2 && F==4)Pawn->bWinderHold=false;
        if(LifeCut==3 && F==5){Pawn->WinderTakes[0]=3;Pawn->WinderSay(LifeWho,0);}
        if(F==40)for(const TCHAR* Part:{TEXT("H"),TEXT("T"),TEXT("RF")})if(auto* Shape=Pawn->Shapes.FindRef(Pawn->WalkerId(LifeWho)+Part).Get())
        {
            TArray<UTexture*> Used;
            Shape->GetMaterial(0)->GetUsedTextures(Used);
            for(auto* Tex:Used)if(auto* Map=Cast<UTexture2D>(Tex))
                UE_LOG(LogTemp,Display,TEXT("VEY WINDER LIFE maps %d %s %dx%d %d/%d"),LifeCut,*Map->GetName(),Map->GetSizeX(),Map->GetSizeY(),Map->GetNumResidentMips(),Map->GetNumMips());
        }
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Life%04d.jpg"),LifeFrame++),false,false);
        if(F>=C.Frames-1)
        {
            Pawn->WinderFrame=INDEX_NONE;
            LifeTick=0;++LifeCut;
            if(LifeCut>2)LifeWho=-1;
        }
    }
    // What the walkers cost: one still view of a busy street. Run again with -HumanStreets to compare.
    void WinderBench()
    {
        static double Prior=0.,Sum[4]={},Worst=0.;
        const int F=WinderTick++;
        if(!F){if(!HallView(2,0))FPlatformMisc::RequestExit(false);return;}
        const double Now=FPlatformTime::Seconds(),Gone=(Now-Prior)*1000.;
        Prior=Now;
        if(F<=400)return;
        Sum[0]+=Gone;Worst=FMath::Max(Worst,Gone);
        Sum[1]+=FPlatformTime::ToMilliseconds(GGameThreadTime);
        Sum[2]+=FPlatformTime::ToMilliseconds(GRenderThreadTime);
        Sum[3]+=FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
        if(F<1000)return;
        int Seen=0;
        for(int I=0;I<VeyResidents;++I)if(auto* Body=Trunk(I))Seen+=Body->IsVisible();
        const auto Memory=FPlatformMemory::GetStats();
        UE_LOG(LogTemp,Display,TEXT("VEY WINDER BENCH winders %d walkers %d frame %.2f worst %.2f game %.2f render %.2f gpu %.2f ms used_mb %.0f"),
            int(Pawn->bWinders),Seen,Sum[0]/600.,Worst,Sum[1]/600.,Sum[2]/600.,Sum[3]/600.,Memory.UsedPhysical/1048576.);
        FPlatformMisc::RequestExit(false);
    }
    // -LightBench: three fixed views at Kettle Mile in the game's daylight, then under a low sun made for this test
    // (the wide city has no night of its own). Times each view, then takes its picture. Compare runs with and
    // without -SkyShade and -LampShadows. The picture is never part of a timed frame.
    int LightTick=0,LightCut=0;
    void LightBench()
    {
        static double Prior=0.,Opened=0.,Sum[4]={},Worst=0.;
        if(FScreenshotRequest::IsScreenshotRequested())return;
        static const TCHAR* Views[]={TEXT("HallIn"),TEXT("HallOut"),TEXT("Street")};
        constexpr int Cuts=6,Timed=600;
        if(LightCut>=Cuts){UE_LOG(LogTemp,Display,TEXT("VEY LIGHT BENCH PASS %d views"),Cuts);FPlatformMisc::RequestExit(false);return;}
        const int View=LightCut%3;
        const bool Evening=LightCut>=3;
        const double Now=FPlatformTime::Seconds(),Gone=(Now-Prior)*1000.;
        Prior=Now;
        if(!LightTick)
        {
            bool Ok=true;
            if(View<2)Ok=HallView(0,View);else Ride(0);
            if(!Ok || !Allowed(Here,false))
            {
                UE_LOG(LogTemp,Error,TEXT("VEY LIGHT BENCH FAIL no place to stand for %s"),Views[View]);
                FPlatformMisc::RequestExit(false);return;
            }
            if(Evening)
            {
                Pawn->Sun->SetRelativeRotation(FRotator(-5.,236.,0.));
                // The game sets the sun's strength every frame, so the colour carries the dimming.
                Pawn->Sun->SetLightColor(FLinearColor(.42f,.193f,.092f));
                Pawn->Ambient->SetIntensity(.34f);
            }
            for(double& S:Sum)S=0.;
            Worst=0.;Opened=Now;LightTick=1;return;
        }
        // Let the blocks and textures arrive first.
        if(LightTick==1){if(Now-Opened>=6.)LightTick=2;return;}
        if(LightTick<2+Timed)
        {
            ++LightTick;
            Sum[0]+=Gone;Worst=FMath::Max(Worst,Gone);
            Sum[1]+=FPlatformTime::ToMilliseconds(GGameThreadTime);
            Sum[2]+=FPlatformTime::ToMilliseconds(GRenderThreadTime);
            Sum[3]+=FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
            return;
        }
        if(LightTick==2+Timed)
        {
            int Lamps=0,Shaded=0;
            for(auto& Pair:Blocks)for(auto* Lamp:Pair.Value.StreetLamps){++Lamps;Shaded+=bool(Lamp->CastShadows);}
            const FString Name=FString::Printf(TEXT("Light_%s_%s"),Evening?TEXT("evening"):TEXT("day"),Views[View]);
            UE_LOG(LogTemp,Display,TEXT("VEY LIGHT BENCH %s here %.2f %.2f look %.1f %.1f ao %.0f lamps %d shaded %d frame %.2f worst %.2f game %.2f render %.2f gpu %.2f ms"),
                *Name,Here.X,Here.Y,Look.Pitch,Look.Yaw,Pawn->Eye->PostProcessSettings.AmbientOcclusionRadius,Lamps,Shaded,
                Sum[0]/Timed,Worst,Sum[1]/Timed,Sum[2]/Timed,Sum[3]/Timed);
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/(Name+TEXT(".png")),false,false);
            ++LightTick;return;
        }
        ++LightCut;LightTick=0;
    }
    V GlassStart=V::ZeroVector,GlassAxis=V::ZeroVector;
    double GlassStride=0.;
    void HallCheck()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        const bool Study=FParse::Param(FCommandLine::Get(),TEXT("InlayWalk"));
        const bool Glass=FParse::Param(FCommandLine::Get(),TEXT("GlassWalk"));
        const int Cut=Glass?24+HallTick/98:Study?16+HallTick/72:HallTick/43;
        const int Phase=HallTick%(Glass?98:Study?72:43);
        if(Glass && Cut>=28)
        {
            UE_LOG(LogTemp,Display,TEXT("VEY GLASS PASS 288"));
            FPlatformMisc::RequestExit(false);return;
        }
        if(Study && Cut>=24)
        {
            UE_LOG(LogTemp,Display,TEXT("VEY INLAY PASS 384"));
            FPlatformMisc::RequestExit(false);return;
        }
        ++HallTick;
        auto Fail=[](const TCHAR* What){UE_LOG(LogTemp,Error,TEXT("VEY HALL FAIL %s"),What);FPlatformMisc::RequestExit(false);};
        if(!Phase)
        {
            if(Cut<16)
            {
                if(!HallView(Cut,Cut%2) || !Allowed(Here,false)){Fail(TEXT("access"));return;}
                int Lots=0,Added=0,Near=0,Tris=0;
                for(auto& Pair:Blocks)
                {
                    Lots+=Pair.Value.Lots.Num();Tris+=Pair.Value.Count;
                    if(Pair.Value.LOD==2)Near++;
                    for(const auto& Parcel:Pair.Value.Lots)if(Parcel.Number>=960 && !Parcel.Arcade)Added++;
                }
                UE_LOG(LogTemp,Display,TEXT("VEY HALL %d %s blocks=%d lots=%d infill=%d close=%d triangles=%d"),Cut,Stops[Cut].Name,Blocks.Num(),Lots,Added,Near,Tris);
                if(Cut==15)Look.Pitch=4;
            }
            else if(Cut<24)
            {
                int Kind=Cut-16;
                bool Found=false;
                Ride(0);
                for(auto& Pair:Blocks)
                {
                    if(Pair.Value.LOD!=2)continue;
                    for(auto& Parcel:Pair.Value.Lots)
                    {
                        if(Parcel.Kind!=Kind || Parcel.Arcade)continue;
                        V ApproachAt=Parcel.Front-Left(Parcel.X)*1.41;
                        if(!Allowed(ApproachAt,false))continue;
                        Here=ApproachAt;
                        if(Door()!=&Parcel)continue;
                        UseDoor();
                        if(Floor!=0 || !Allowed(In,true)){Fail(TEXT("room"));return;}
                        if(FParse::Param(FCommandLine::Get(),TEXT("GuildAudit")))
                        {
                            UE_LOG(LogTemp,Display,TEXT("VEY Bounds %d %.5f %.5f %.5f %.5f"),Kind,Room.Bounds.Max.X,Room.Bounds.Max.Y,In.X,In.Y);
                            UE_LOG(LogTemp,Display,TEXT("VEY Room mesh %d %d"),Kind,Suite.Count);
                            for(const auto& Wall:Room.Walls)
                                UE_LOG(LogTemp,Display,TEXT("VEY Wall %d %.5f %.5f %.5f %.5f"),Kind,Wall.Min.X,Wall.Min.Y,Wall.Max.X,Wall.Max.Y);
                        }
                        Found=true;
                        Look.Pitch=2.;
                        UE_LOG(LogTemp,Display,TEXT("VEY HALL interior %d %s"),Kind,*Address(Home));
                        break;
                    }
                    if(Found)break;
                }
                if(!Found){Fail(TEXT("room type"));return;}
            }
            else if(Cut<28)
            {
                const int StopId=(Cut-24)*3;
                Ride(StopId);
                const auto& Tram=Stops[StopId];
                auto& Block=Blocks.FindChecked(FIntPoint(Tram.I,Tram.J));
                double Best=0.;
                for(int K=0;K<Block.Edge.Num();K++)
                {
                    V A=Block.Site+Block.Edge[K],D=Block.Site+Block.Edge[(K+1)%Block.Edge.Num()]-A;
                    V Axis=D.GetSafeNormal();
                    if(FMath::Abs(Dot(Axis,Block.VaultAxis))>.86 || D.Size()<=Best)continue;
                    V Start=A+Axis*4.8;
                    if(!Allowed(Start,false))continue;
                    Here=Start;Best=D.Size();
                    if(Glass){GlassStart=Start;GlassAxis=Axis;}
                    Ground=Height(Here)+(OnWalk(Here)?.14:0.);
                    Look=FRotator(Cut%2?15.:9.,Z(Axis,0).Rotation().Yaw+13.,0.);
                }
                if(!Best){Fail(TEXT("street"));return;}
                if(Glass)
                {
                    GlassStride=0.;
                    for(int I=1;I<=35;++I)
                    {
                        if(!Allowed(GlassStart+GlassAxis*(I*.1),false))break;
                        GlassStride=.1*I;
                    }
                    if(GlassStride<1.){Fail(TEXT("window path"));return;}
                }
            }
            else
            {
                UE_LOG(LogTemp,Display,TEXT("VEY HALL PASS 16 districts 8 occupancies 4 side streets"));
                FPlatformMisc::RequestExit(false);return;
            }
        }
        if(Study)
        {
            const double T=FMath::Clamp((Phase-24.)/47.,0.,1.);
            const double Ease=T*T*(3.-2.*T);
            // Use the actual walkable floor and player camera. Stay in the entry aisle.
            In=Room.Spawn+V(.17*FMath::Sin(T*UE_PI),1.24*T);
            if(!Allowed(In,true)){Fail(TEXT("inlay path"));return;}
            Look=FRotator(-6.-48.*Ease,Room.Yaw+4.-10.*Ease,0.);
            if(Phase>=24)
            {
                UE_LOG(LogTemp,Display,TEXT("VEY INLAY FRAME %d %d %.4f %.4f %.4f"),Cut-16,Phase-24,In.X,In.Y,Look.Pitch);
                FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Bolt%03d.png"),(Cut-16)*48+Phase-24),true,false);
            }
            return;
        }
        if(Glass)
        {
            const double T=FMath::Clamp((Phase-26.)/71.,0.,1.);
            const double U=T*T*(3.-2.*T);
            Here=GlassStart+GlassAxis*(GlassStride*T);
            if(!Allowed(Here,false)){Fail(TEXT("glass walk"));return;}
            Ground=Height(Here)+(OnWalk(Here)?.14:0.);
            Look=FRotator(14.+U*13.,Z(GlassAxis,0).Rotation().Yaw+19.+U*36.,0.);
            ReviewFov=0.; // Use the live street camera at Here with this Look.
            if(Phase>=26)
            {
                UE_LOG(LogTemp,Display,TEXT("VEY GLASS FRAME %d %d %.4f %.4f %.4f %.4f"),Cut-24,Phase-26,Here.X,Here.Y,Look.Pitch,Look.Yaw);
                FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Glass%03d.png"),(Cut-24)*72+Phase-26),true,false);
            }
            return;
        }
        if(Phase==36 && Cut<16)
        {
            int Active=0;
            for(const auto& P:Paths)if(P.Key!=P.Value)++Active;
            if(auto* Body=Pawn->Shapes.FindRef(Pawn->WalkerId(0)+TEXT("T")).Get())
            {
                UE_LOG(LogTemp,Display,TEXT("VEY WALKERS %d active=%d visible=%d delta=%s"),Cut,Active,int(Body->IsVisible()),*(Body->GetComponentLocation()-Anchor-Z(Here-Shift,Ground)*100.).ToString());
            }
            else UE_LOG(LogTemp,Display,TEXT("VEY WALKERS %d active=%d missing"),Cut,Active);
        }
        if(Phase==37)
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Hall%02d.png"),Cut),true,false);
    }

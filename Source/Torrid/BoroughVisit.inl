// Runtime coordinates are independent of the story hub. Keep its position and
// camera intact for the return trip. Rebase the streamed blocks together.
void ATidePawn::EnterRegion(const UTideSlot* ResumeFile)
{
    using namespace VeyMetro;
    if(Region)return;
    if(!BoroughMaterials.Num())
    {
        for(auto Name:{TEXT("M_Dust_Lime"),TEXT("M_Dust_Oxide"),TEXT("M_Dust_Travertine"),TEXT("M_Light"),TEXT("M_Dust_Cedar"),TEXT("M_Dust_Sail"),TEXT("M_Crag"),TEXT("M_Granite"),TEXT("M_Dust_Damask"),TEXT("M_Dust_Setts"),TEXT("M_Dust_Flags"),TEXT("M_Dust_Kite"),TEXT("M_Dust_Well"),TEXT("M_Dust_Shell"),TEXT("M_Dust_Spire")})
        {
            const TCHAR* Root=FCString::Strncmp(Name,TEXT("M_Dust_"),7)==0?TEXT("/Game/Workshop/Sirocco"):TEXT("/Game/Court");
            auto* M=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("%s/%s.%s"),Root,Name,Name));
            if(!M){BoroughMaterials.Reset();return;}
            BoroughMaterials.Add(M);
        }
    }
    UE_LOG(LogTemp,Display,TEXT("VEY SIROCCO %d regional finishes"),BoroughMaterials.Num());
    if(!bCityBuilt)bCityBuilt=LoadStreets();
    if(!bCityBuilt)return;
    Region=MakeShared<FRun>(this);
    auto& R=*Region;
    if(ResumeFile && !ResumeFile->BoroughAt.ContainsNaN() && FMath::Abs(ResumeFile->BoroughAt.X)<=East && FMath::Abs(ResumeFile->BoroughAt.Y)<=North)
    {
        R.Here=ResumeFile->BoroughAt;
        R.Destination=Closest(R.Here);
        R.Stream(true);
        if(!R.Allowed(R.Here,false))R.Ride(R.Destination);
        if(ResumeFile->BoroughFloor>=101 && ResumeFile->BoroughFloor<=104 && R.AtGrate())
        {
            FLot Access{};Access.X=V(1,0);Access.Seed=1031;
            R.Enter(Access,ResumeFile->BoroughFloor);
            if(!ResumeFile->SuiteAt.ContainsNaN() && R.Allowed(ResumeFile->SuiteAt,true))R.In=ResumeFile->SuiteAt;
        }
        else if(ResumeFile->BoroughFloor>=0)
            if(auto* L=R.Door(ResumeFile->BoroughDoor))
            {
                R.Enter(*L,ResumeFile->BoroughFloor);
                V P=ResumeFile->SuiteAt;
                if(!P.ContainsNaN() && P.Size()<42 && R.Allowed(P,true))R.In=P;
            }
        if(!ResumeFile->BoroughView.ContainsNaN())R.Look=ResumeFile->BoroughView;
        if(R.Floor<0 && ResumeFile->BoroughCab>=0 && ResumeFile->BoroughCab<6 && R.CarFits(R.Here,R.Look.Yaw))
        { R.Cab=true;R.Chassis=ResumeFile->BoroughCab; }
    }
    else R.Ride(0);
#if !UE_BUILD_SHIPPING
    if(!ResumeFile && FParse::Param(FCommandLine::Get(),TEXT("AtSpindle"))){R.Ride(1);R.FindPitch(0);}
    if(!ResumeFile && FParse::Param(FCommandLine::Get(),TEXT("AtCarillon")))R.ToBell(0);
    if(!ResumeFile && FParse::Param(FCommandLine::Get(),TEXT("AtMercer")))R.CabinetFilm(2);
    if(!ResumeFile && FParse::Param(FCommandLine::Get(),TEXT("AtDunborne")))
    {
        R.HallTick=16*43;
        R.HallCheck();
        if(R.Meters.Num())
        {
            const V Start=V(R.Meters[0].Hub)-V(0.,2.44);
            if(R.Allowed(Start,true)){R.In=Start;R.Look=FRotator(3.5,90.,0.);}
            UE_LOG(LogTemp,Display,TEXT("VEY interactive meter reach=%d"),int(R.AtWell()!=nullptr));
        }
    }
#endif
#if !UE_BUILD_SHIPPING
    if(AshVisit() && FParse::Param(FCommandLine::Get(),TEXT("AshCheck")))
    {
        if(!R.CheckArcade()){UE_LOG(LogTemp,Error,TEXT("TORRID ASH failed at shop %d level %d"),R.Home.Arcade,R.Floor);}
        else UE_LOG(LogTemp,Display,TEXT("TORRID ASH PASS three entrances and nine levels"));
    }
#endif
    BoroughSky->SetRelativeLocation(Anchor);
    Sun->SetRelativeRotation(FRotator(-32,223,0));
    Sun->SetLightColor(FLinearColor(1.f,.743f,.496f));
    Sun->SetDynamicShadowDistanceMovableLight(10600.f);
    Sun->SetLightSourceAngle(1.1f);
    Ambient->SetIntensity(.82f);
    Mist->SetFogDensity(.068f);
    Mist->SetFogHeightFalloff(.103f);
    Mist->SetFogMaxOpacity(.92f);
    Mist->SetStartDistance(680.f);
    Mist->SetVolumetricFogDistance(11400.f);
    Mist->SetVolumetricFogExtinctionScale(1.24f);
    Mist->SetVolumetricFogScatteringDistribution(.44f);
    Mist->SetVolumetricFogAlbedo(FColor(245,216,181));
    Eye->PostProcessSettings.VignetteIntensity=.275f;
    Eye->PostProcessSettings.AmbientOcclusionRadius=94.f;
    Sound->SetLocation(4);
    Echo=0;Quiet=0;bCamera=false;
}
void ATidePawn::LeaveRegion()
{
    if(!Region)return;
    Region->Reset();Region.Reset();
    SetHarbourMeshes();
    if(!bCity)for(auto& Part:Shapes)if(Part.Key.StartsWith(TEXT("Pil")))Part.Value->SetVisibility(false);
    BoroughSky->SetRelativeLocation(FVector::ZeroVector);
    Sun->SetRelativeRotation(bCity?FRotator(-36,213,0):FRotator(-13,198,0));
    Ambient->SetIntensity(bCity?.69f:.48f);
    Sun->SetLightColor(FLinearColor(1.f,.60f,.32f));
    Sun->SetDynamicShadowDistanceMovableLight(5100.f);
    Sun->SetLightSourceAngle(2.1f);
    Mist->SetFogDensity(.032f);Mist->SetFogHeightFalloff(.153f);
    Mist->SetFogMaxOpacity(.94f);Mist->SetStartDistance(200.f);
    Mist->SetVolumetricFogDistance(9000.f);
    Mist->SetVolumetricFogExtinctionScale(1.f);
    Mist->SetVolumetricFogScatteringDistribution(.6f);
    Mist->SetVolumetricFogAlbedo(FColor(235,217,186));
    Eye->PostProcessSettings.VignetteIntensity=.44f;
    Eye->PostProcessSettings.AmbientOcclusionRadius=53.f;
    Sound->SetLocation(bCity?4:0);
    Momentum=FVector2D::ZeroVector;Tip=6;
}
void ATidePawn::SaveRegion(UTideSlot* Save)const
{
    if(!Region)return;
    Save->InBorough=true;
    Save->BoroughAt=Region->Here;
    Save->BoroughCab=Region->Cab?Region->Chassis:-1;
    Save->BoroughView=Region->Look;
    Save->BoroughFloor=Region->Floor;
    Save->SuiteAt=Region->In;
    Save->BoroughDoor=Region->Home.Seed;
}
// The streamed borough renders procedural road and pavement batches without physics collision.
// Sample the same world grade and kerb hull as navigation, before eye-height smoothing.
double ATidePawn::RiggerFloorZ(const FVector& World) const
{
    using namespace VeyMetro;
    if(!Region||Region->Floor>=0)return RiggerOrigin.Z;
    const V Q=Region->Here+V(World-RiggerOrigin)*.01;
    return RiggerOrigin.Z+100.*(Height(Q)+(Region->OnWalk(Q)?.14:0.)-Region->Ground);
}
void ATidePawn::BoroughCamera(FVector& At,FRotator& Angle,float& Fov)
{
    auto& R=*Region;
    using namespace VeyMetro;
#if !UE_BUILD_SHIPPING
    RiggerGrounded=false;
#endif
    double Bob=Prefs[3]?0:.019*FMath::Sin(R.Walk*4.62);
    // In world space the upper floors are instanced at the same reference.
    At=Anchor+Z(R.Floor<0?R.Here-R.Shift:R.In,1.64+Bob+(R.Floor<0?R.Ground:0.))*100.;
    Angle=R.Look; Fov=78+4*Prefs[1];
    if(R.InspectKind>=0){R.BenchView(At,Angle,Fov);Eye->SetFieldOfView(Fov);return;}
    if(R.Watch)if(auto* Insect=R.NearestCicada())
    {
        if(R.LoupeZoom)R.MacroView(Insect,8.3,.08);
        else
        {
            R.MacroView(Insect,23.,.12);
            for(auto& Pair:R.Blocks)
            {
                auto& A=Pair.Value.Storm;
                if(A && A->Flock[1].Part[0]==Insect && A->Elapsed>1.19 && A->Elapsed<8.16)
                    R.FlockView(Insect,A->Elapsed*.1);
            }
        }
        At=R.MacroEye;Angle=R.MacroAim;Fov=R.MacroFov;
        Eye->SetFieldOfView(Fov);return;
    }
#if !UE_BUILD_SHIPPING
    if(R.ReviewFov>0){At=R.ReviewEye;Angle=R.ReviewAim;Fov=R.ReviewFov;Eye->SetFieldOfView(Fov);return;}
    if(R.StudyLens>0 && R.Floor<0 && !R.Cab)Fov=R.StudyLens;
    if(R.Inspecting && !R.Cab)Fov=24.f;
#endif
#if !UE_BUILD_SHIPPING
    if(FParse::Param(FCommandLine::Get(),TEXT("Rigger"))&&!R.Cab&&!R.Inspecting&&!R.MapOpen)
    {
        RiggerGrounded=true;
        RiggerOrigin=At-Z(0.,0.,164.+100.*Bob);
        RiggerYaw=R.Look.Yaw;
        if(RiggerView!=3)PortraitOrbitDegrees=0.;
        if(RiggerView)
        {
            const Z Front=FRotator(0.,RiggerYaw,0.).Vector();
            const Z Right(-Front.Y,Front.X,0.);
            const Z Pivot=RiggerOrigin+Z(0.,0.,101.);
            const double Reach=R.Floor<0?382.:244.;
            const bool Indoor=R.Floor>=0;
            const V Foot=Indoor?R.In:R.Here;
            const bool LoomPortrait=RiggerView==3&&FParse::Param(FCommandLine::Get(),TEXT("Loom"));
            // Rotate the camera alone. Grounding, actions, lighting and the
            // character continue to follow the actual movement heading.
            const bool SilkPortrait=LoomPortrait&&FParse::Param(FCommandLine::Get(),TEXT("Silk"));
            if(SilkPortrait&&PortraitOrbitFrame!=GFrameCounter)
            {
                PortraitOrbitFrame=GFrameCounter;
                if(const auto* PortraitPC=GetWorld()->GetFirstPlayerController())
                {
                    const int32 Direction=int32(PortraitPC->IsInputKeyDown(EKeys::RightBracket))-int32(PortraitPC->IsInputKeyDown(EKeys::LeftBracket));
                    PortraitOrbitDegrees=FMath::FInterpTo(PortraitOrbitDegrees,52.*Direction,double(GetWorld()->GetDeltaSeconds()),6.);
                }
                float ReviewAngle=0.f;
                if(FParse::Param(FCommandLine::Get(),TEXT("LoomReview")) &&
                   FParse::Value(FCommandLine::Get(),TEXT("SilkAngle="),ReviewAngle))
                    PortraitOrbitDegrees=FMath::Clamp(double(ReviewAngle),-52.,52.);
            }
            const auto* RearPC=SilkPortrait?GetWorld()->GetFirstPlayerController():nullptr;
            const bool RearLook=RearPC&&FParse::Param(FCommandLine::Get(),TEXT("OakumMotion"))&&
                (RearPC->IsInputKeyDown(EKeys::Backslash)||FParse::Param(FCommandLine::Get(),TEXT("OakumRear")));
            const Z CameraAxis=SilkPortrait?FRotator(0.,RiggerYaw+PortraitOrbitDegrees+(RearLook?180.:0.),0.).Vector():Front;
            const Z Boom=CameraAxis*(RiggerView==1?-Reach:Reach)+Right*(RiggerView==1?106.:LoomPortrait?0.:74.);
            const auto Free=[&](const Z& Dir)
            {
                const double Limit=Boom.Size();
                for(double D=18.;D<Limit+18.;D+=14.)
                    if(!R.Allowed(Foot+V(Dir)*(.01*D),Indoor))return FMath::Max(0.,D-18.);
                return Limit;
            };
            Z Ray=Boom.GetSafeNormal();
            double Span=Free(Ray);
            if(SilkPortrait&&Span<93. && Free(Front)>Span)
            {
                Ray=Front;
                Span=Free(Front);
            }
            if(Span<110.)
            {
                // When pressed against a wall, look across the shoulder from the open side.
                for(const Z& Side:{Right,-Right,-Ray})
                {
                    const double Room=Free(Side);
                    if(Room>Span){Span=Room;Ray=Side;}
                    if(Span>=195.)break;
                }
            }
            if(Span<54.){RiggerView=0;Eye->SetFieldOfView(Fov);return;}
            const double Close=1.-FMath::SmoothStep(66.,235.,Span);
            At=Pivot+Ray*Span+Z(0.,0.,(RiggerView==1?72.:26.)+Close*53.);
            // Maintain headroom as the camera shortens against a wall.
            const double Portrait=1.-FMath::SmoothStep(105.,208.,Span);
            const double Fit=2.*FMath::RadiansToDegrees(FMath::Atan(203./Span));
            Angle=(Pivot+Z(0.,0.,Portrait*49.)-At).Rotation();
            Fov=FMath::Clamp(FMath::Max(Indoor?78.:58.,Fit),58.,90.);
            if(RiggerView==3)
            {
                const double Arm=FMath::Min(Span,92.);
                At=RiggerOrigin+Ray*Arm+Z(0.,0.,165.);
                Angle=(RiggerOrigin+Z(0.,0.,162.)-At).Rotation();
                Fov=FMath::RadiansToDegrees(2.*FMath::Atan(41./Arm));
                if(LoomPortrait)
                {
                    // Use the same lens in gameplay and tests. Magnify with the right mouse button.
                    const bool Cloth=FParse::Param(FCommandLine::Get(),TEXT("LoomCollar"))||
                        (GetWorld()->GetFirstPlayerController()&&GetWorld()->GetFirstPlayerController()->IsInputKeyDown(EKeys::MiddleMouseButton));
                    const bool Zoom=FParse::Param(FCommandLine::Get(),TEXT("LoomLoupe"))||(GetWorld()->GetFirstPlayerController()&&GetWorld()->GetFirstPlayerController()->IsInputKeyDown(EKeys::RightMouseButton));
                    const bool Harness=Cloth&&Zoom&&!RearLook&&FParse::Param(FCommandLine::Get(),TEXT("OakumMotion"));
                    const double Height=Harness?134.:Cloth?147.5:RearLook?(Zoom?159.:160.5):Zoom?165.5:162.;
                    Angle=(RiggerOrigin+Z(0.,0.,Height)-At).Rotation();
                    Fov=FMath::RadiansToDegrees(2.*FMath::Atan((Harness?36.:Cloth?14.:Zoom?15.:41.)/Arm));
                }
            }
        }
    }
#endif
    if(R.Cab && R.Floor<0)
    {
        const auto Dir=R.Look.Vector();
        At=Anchor+Z(R.Here-R.Shift,R.Ground)*100.;
        Z Nose=At+Dir*124.+Z(0,0,106);
        double Boom=536.;
        for(double Dist=100;Dist<=540.;Dist+=24.)
            if(!R.Allowed(R.Here-V(Dir)*(.01*Dist),false)){Boom=FMath::Max(133.,Dist-33.);break;}
        R.CoachPose();
        At=At-Dir*Boom+Z(0,0,366);
        Angle=(Nose-At).Rotation();Fov=85;
    }
}
bool ATidePawn::BoroughInput(APlayerController* PC,float Dt)
{
    using namespace VeyMetro;
    auto Press=[PC](FKey K){return PC->WasInputKeyJustPressed(K);};
    auto Held=[PC](FKey K){return PC->IsInputKeyDown(K)?1.:0.;};
    bool Toggle=Press(EKeys::M) || (Held(EKeys::Gamepad_RightThumbstick) && Press(EKeys::Gamepad_FaceButton_Top));
    if(!Region)
    {
        if(!Toggle || bDeck || bMarket || bVault || bCamera || Upstairs() || Islands())return false;
        EnterRegion();Sound->Cue(TEXT("Lift"));Checkpoint();
        return true;
    }
    auto& R=*Region;
#if !UE_BUILD_SHIPPING
    if(FParse::Param(FCommandLine::Get(),TEXT("ValveInput")))R.CheckValveKeys(PC);
    if(FParse::Param(FCommandLine::Get(),TEXT("Rigger")) && Press(EKeys::F6))
        RiggerView=RiggerView==3?0:(RiggerView+1)%3;
    if(FParse::Param(FCommandLine::Get(),TEXT("Weave")) && Press(EKeys::O))
        RiggerView=RiggerView==3?2:3;
    if(AshVisit() && (R.ExchangeVisit || R.ExchangeProof)){bClean=true;R.ExchangeTour(PC,Dt);return true;}
    if(AshVisit() && R.CastTest){bClean=true;R.CastSurvey();return true;}
    if(AshVisit() && R.CoachTest){bClean=true;R.CoachCheck();return true;}
    if(R.FairReview){bClean=true;R.CheckFair();return true;}
    if(R.BellReview){bClean=true;R.SurveyBells();return true;}
    if(AshVisit() && R.CopperTest){bClean=true;R.CopperSurvey();return true;}
    if(AshVisit() && R.WorksTest){bClean=true;R.TestWorks();return true;}
    if(AshVisit() && R.ServiceTest){bClean=true;R.SurveyServices();return true;}
    if(AshVisit() && R.StormTest){bClean=true;R.SurveyStorm();return true;}
#endif
    for(auto& Meter:R.Meters)Meter.Update(Dt);
    R.TickStorm(Dt);
    R.UpdateServices(Dt);
    R.ParkedCoach();
    R.TickCopper(Dt);
    R.TickBells(Dt);
    R.FocusStock();
    R.ReviewDockets(Dt);
    if(!R.MapOpen && !R.HoldLift && !R.Deliberate && !R.Cab)
    {
        const bool InspectKey=Press(EKeys::R)||Press(EKeys::Gamepad_DPad_Right);
        if(R.InspectKind>=0)
        {
            if(Press(EKeys::Escape)||Press(EKeys::Gamepad_FaceButton_Right)){R.CloseBench();return true;}
            if(InspectKey)
            {
                R.CutAway=!R.CutAway;R.Spin=0.;R.Zoom=1.;R.Tilt=9.;
                R.Jobs[R.InspectKind].Drive.Pose(true,R.CutAway);
            }
            R.Spin+=Dt*64.*(Held(EKeys::Right)-Held(EKeys::Left)+PC->GetInputAnalogKeyState(EKeys::Gamepad_RightX));
            R.Tilt=FMath::Clamp(R.Tilt+Dt*50.*(Held(EKeys::Up)-Held(EKeys::Down)+PC->GetInputAnalogKeyState(EKeys::Gamepad_RightY)),9.,74.);
            R.Zoom=Held(EKeys::RightMouseButton)||Held(EKeys::Gamepad_LeftTrigger)?.56:1.;
            return true;
        }
        if(!R.Watch && InspectKey && R.OpenBench(R.Guide>=0?R.Guide:R.InReach()))return true;
        if(!R.NearestCicada())R.Watch=false;
        if((Press(EKeys::T)||Press(EKeys::Gamepad_RightThumbstick)) && R.NearestCicada())R.Watch=!R.Watch;
        if(R.Watch)
        {
            R.LoupeZoom=Held(EKeys::RightMouseButton)||Held(EKeys::Gamepad_LeftTrigger);
            if(Press(EKeys::Escape)||Press(EKeys::Gamepad_FaceButton_Right))R.Watch=false;
            return true;
        }
        if(Press(EKeys::K)||Press(EKeys::Gamepad_DPad_Down))
        {
            do{R.Guide++;}while(R.Guide<4 && !R.Jobs[R.Guide].Active);
            if(R.Guide==4)R.Guide=-1;
            return true;
        }
        if(Press(EKeys::G)||Press(EKeys::Gamepad_FaceButton_Left))
            if(auto* D=R.NearCopper()){R.Operate(*D);return true;}
        if((Press(EKeys::G)||Press(EKeys::Gamepad_FaceButton_Left)) && (R.CallBell() || R.ReadPitch()))return true;
        if((Press(EKeys::G)||Press(EKeys::Gamepad_FaceButton_Left)) && R.InReach()>=0)
        {R.RequestService(R.InReach());return true;}
    }
#if !UE_BUILD_SHIPPING
    if(AshVisit())
    {
        if(FParse::Param(FCommandLine::Get(),TEXT("LatheFilm"))){bClean=true;R.LatheFilm();return true;}
        if(FParse::Param(FCommandLine::Get(),TEXT("CabinetFilm"))){bClean=true;R.CabinetFilm();return true;}
        if(FParse::Param(FCommandLine::Get(),TEXT("TradeFilm"))){bClean=true;R.TradeFilm();return true;}
        if(FParse::Param(FCommandLine::Get(),TEXT("StreetFilm"))){bClean=true;R.StreetFilm();return true;}
        if(FParse::Param(FCommandLine::Get(),TEXT("HallCheck"))){bClean=true;R.HallCheck();return true;}
        if(!R.MapOpen && !R.HoldLift && !R.Cab && R.Floor<0 && Press(EKeys::U))
        {R.HallView(Closest(R.Here),0);Sound->Cue(TEXT("Lift"));return true;}
        R.UpdateItem(Dt);
        if(FParse::Param(FCommandLine::Get(),TEXT("ReedCheck"))){bClean=true;R.ReedCheck();return true;}
        if(!R.MapOpen && !R.HoldLift && !R.Cab && R.Floor<0 && (Press(EKeys::Six)||Press(EKeys::Y)))
        {R.ReedSite(Press(EKeys::Y)?5:4,3.8);Sound->Cue(TEXT("Lift"));return true;}
        // In Oakum's portrait only, keep the close lens on the player. The street
        // magnifier normally suspends the character by invalidating RiggerGrounded.
        const bool PlayerLens=RiggerView==3 && FParse::Param(FCommandLine::Get(),TEXT("OakumMotion"));
        const bool Inspect=!PlayerLens && !R.MapOpen && !R.HoldLift && !R.Deliberate && !R.Cab &&
            (Held(EKeys::RightMouseButton)||Held(EKeys::Gamepad_LeftTrigger));
        if(Inspect!=R.Inspecting && FParse::Param(FCommandLine::Get(),TEXT("AshDetails")))
            UE_LOG(LogTemp,Display,TEXT("TORRID LENS %d"),int(Inspect));
        R.Inspecting=Inspect;
    }
#endif
    bool Close=Press(EKeys::Escape)||Press(EKeys::Gamepad_FaceButton_Right);
    bool SelectKey=Press(EKeys::E)||Press(EKeys::Enter)||Press(EKeys::Gamepad_FaceButton_Bottom);
    bool Chart=Press(EKeys::J)||Press(EKeys::Tab)||Press(EKeys::Gamepad_FaceButton_Top);
    if(Toggle)
    {
        LeaveRegion();
        if(Marks.IsEmpty())Page(EPage::Title);else Checkpoint();
        return true;
    }
    if(Press(EKeys::F5) && !Marks.IsEmpty()){Checkpoint();return true;}
    if(Press(EKeys::F9) && !Marks.IsEmpty() && bCanResume){LeaveRegion();Resume();return true;}
    R.Receipt-=Dt;
    if(Close)
    {
        if(R.Deliberate){R.Deliberate=false;return true;}
        if(R.HoldLift || R.MapOpen){R.HoldLift=false;R.MapOpen=false;}
        else Page(EPage::Pause);
        return true;
    }
    if(R.Deliberate)
    {
        if(SelectKey || Press(EKeys::One))R.Settle(true);
        else if(Press(EKeys::Two)||Press(EKeys::Gamepad_FaceButton_Left))R.Settle(false);
        return true;
    }
    if((Press(EKeys::F)||Press(EKeys::Gamepad_DPad_Up)) && R.Floor<0 && !R.MapOpen)
    {
        if(R.Dispatch()){SetHarbourMeshes();Sound->CueOn(TEXT("PortWhistle"),R.Coach.Root,Z(0.,0.,190.));Checkpoint();}
        else {Notification=TEXT("Call a steam cab from the road");NotifyTime=3;}
        return true;
    }
    if(R.Cab)
    {
        double Gas=Held(EKeys::W)-Held(EKeys::S)+PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftY);
        double CabTurn=Held(EKeys::D)-Held(EKeys::A)+PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX);
        R.Motor(Dt,FMath::Clamp(Gas,-1.,1.),FMath::Clamp(CabTurn,-1.,1.),Held(EKeys::SpaceBar)||Held(EKeys::Gamepad_FaceButton_Bottom));
        if((R.Chuff-=Dt)<=0 && FMath::Abs(R.Throttle)>.2)
        {
            Sound->CueOn(TEXT("PortPiston"),R.Coach.Root,Z(-149.6,0.,156.));R.Chuff=.46-.017*FMath::Abs(R.Throttle);
            // The same stroke leaves the stack as steam.
            if(Physics)Physics->Pulse(R.CoachRig,.6+.4*FMath::Abs(R.Throttle)/16.4);
        }
        return true;
    }
    if(Chart && !R.HoldLift && R.Floor<0)
    {
        R.MapOpen=!R.MapOpen;
        if(R.MapOpen)R.Destination=Closest(R.Here);
        return true;
    }
    if(R.HoldLift || R.MapOpen)
    {
        int Delta=(Press(EKeys::W)||Press(EKeys::Up)||Press(EKeys::Gamepad_DPad_Up)||Press(EKeys::MouseScrollUp)?1:0)-
                  (Press(EKeys::S)||Press(EKeys::Down)||Press(EKeys::Gamepad_DPad_Down)||Press(EKeys::MouseScrollDown)?1:0);
        if(Press(EKeys::PageUp))Delta=10;
        if(Press(EKeys::PageDown))Delta=-10;
        if(R.HoldLift)
        {
            R.Pick=(R.Pick+Delta+10*R.Home.Floors)%R.Home.Floors;
            if(SelectKey)R.UseDoor();
        }
        else
        {
            R.Destination=(R.Destination-Delta+NumStops)%NumStops;
            if(SelectKey)
            {
                R.Ride(R.Destination);Sound->Cue(TEXT("Lift"));Checkpoint();
            }
        }
        return true;
    }
    if(SelectKey){R.UseDoor();return true;}
    if((Press(EKeys::C)||Press(EKeys::Gamepad_DPad_Left)) && R.Floor>=0)
    {R.Out();Sound->Cue(TEXT("Lift"));Checkpoint();return true;}
#if !UE_BUILD_SHIPPING
    if(AshVisit())
    {
        R.EchoLife-=Dt;
        if(R.Floor<0)
        {
            int N=Press(EKeys::One)?0:Press(EKeys::Two)?1:Press(EKeys::Three)?2:Press(EKeys::Four)?3:Press(EKeys::Five)?4:-1;
            if(N>=0){R.Visit(N);Sound->Cue(TEXT("Lift"));return true;}
            const bool ListenDown=Held(EKeys::Q)||Held(EKeys::Gamepad_LeftShoulder);
            const bool ListenPress=Press(EKeys::Q)||Press(EKeys::Gamepad_LeftShoulder);
            const int At=(ListenPress || ListenDown)?R.ListeningPoint():-1;
            if(At>=0 && (ListenPress || R.ListeningAt!=At))R.ListenToCity();
            R.ListeningAt=At;
            if(Held(EKeys::W)||Held(EKeys::A)||Held(EKeys::D)||Held(EKeys::S))R.StudyLens=0;
        }
    }
#endif
    double MX=0,MY=0;
    if(PC->PlayerInput){MX=PC->PlayerInput->GetRawKeyValue(EKeys::MouseX);MY=PC->PlayerInput->GetRawKeyValue(EKeys::MouseY);}
    float SX=PC->GetInputAnalogKeyState(EKeys::Gamepad_RightX),SY=PC->GetInputAnalogKeyState(EKeys::Gamepad_RightY);
    double Scale=.135*(.5+.25*Prefs[0]);
#if !UE_BUILD_SHIPPING
    if(R.Inspecting){Scale*=.29;SX*=.29f;SY*=.29f;}
#endif
    R.Look.Yaw=FRotator::NormalizeAxis(R.Look.Yaw+MX*Scale+Dt*(96*(Held(EKeys::Right)-Held(EKeys::Left))+(FMath::Abs(SX)>.18?121*SX:0)));
    R.Look.Pitch=FMath::Clamp(R.Look.Pitch+(Prefs[2]?-1:1)*MY*Scale+Dt*(73*(Held(EKeys::Up)-Held(EKeys::Down))+(FMath::Abs(SY)>.18?86*SY:0)),FParse::Param(FCommandLine::Get(),TEXT("Rigger"))?-86.:-76.,86.);
    V D(Held(EKeys::W)-Held(EKeys::S),Held(EKeys::D)-Held(EKeys::A));
    V Stick(PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftY),PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX));
    if(Stick.Size()>.18)D+=Stick;
    D=D.GetClampedToMaxSize(1.).GetRotated(R.Look.Yaw);
    double Pace=Held(EKeys::LeftShift)||Held(EKeys::Gamepad_RightShoulder)?5.96:2.23;
    R.CamMove=FMath::Vector2DInterpTo(R.CamMove,D*Pace,Dt,13);
    int Before=FMath::FloorToInt(R.Walk/1.36);
    R.Step(R.CamMove*Dt);
    if(FMath::FloorToInt(R.Walk/1.36)!=Before)Sound->Cue(TEXT("Step"));
    if(R.Floor<0)R.Ground=FMath::FInterpTo(R.Ground,Height(R.Here)+(R.OnWalk(R.Here)?.14:0.),double(Dt),13.);
    return true;
}

void ATideHUD::BoroughHUD()
{
    using namespace VeyMetro;
    auto& R=*P->Region;
    FLinearColor Chalk(.97,.91,.78),Gold(.84,.56,.26),Paper(.66,.71,.71),Soot(.009,.012,.016,.965);
    if(R.InspectKind>=0)
    {
        Text(R.Machine(R.InspectKind),48,51,25,Chalk);
        Text(R.CutAway?TEXT("Winding train"):TEXT("Service casing"),48,84,17,Gold);
        Text(P->bPad?TEXT("D-pad right    Casing       RS    Orbit       LT    Detail       B    Return"):
            TEXT("R    Casing       Arrows    Orbit       Right mouse    Detail       Esc    Return"),48,H-56,18,Paper);
        return;
    }
    if(R.Watch){Text(P->bPad?TEXT("LT    Magnify       RS    Leave loupe"):TEXT("Right mouse    Magnify       T    Leave loupe"),48,H-56,18,Paper);return;}
    if(R.MapOpen)
    {
        Rect(0,0,W,H,Soot);
        Text(TEXT("Greater Vey"),65,43,44,Chalk,2);
        Text(TEXT("REGIONAL TRAM"),68,114,18,Gold);
        for(int I=0;I<NumStops;I++)
        {
            float Y=158+I*39;
            if(I==R.Destination)Rect(58,Y-3,404,35,FLinearColor(.137,.102,.066));
            Text(Stops[I].Name,70,Y,21,I==R.Destination?Chalk:Paper);
            double D=(Landing(Stops[I].I,Stops[I].J)-R.Here).Size();
            Text(FString::Printf(TEXT("%.1f km"),D*.001),445,Y+2,17,I==R.Destination?Gold:Paper,0,1);
        }
        float Span=FMath::Min(W-595.f,H-158.f),CX=(W+460)*.5f,CY=H*.5f;
        auto To=[&](V Q){return V(CX,CY)+(Q-R.Here).GetRotated(-90)*(Span/427.);};
        for(const auto& Pair:R.Blocks)
        {
            const auto& B=Pair.Value;
            if((B.Site-R.Here).Size()>242)continue;
            auto MapLine=[&](V A,V D,FLinearColor Ink,float Thickness=1)
            {
                V U=To(A),T=To(D);
                if(FMath::Abs(U.X-CX)<Span*.57 && FMath::Abs(U.Y-CY)<Span*.5 &&
                   FMath::Abs(T.X-CX)<Span*.57 && FMath::Abs(T.Y-CY)<Span*.5)
                    Line(U.X,U.Y,T.X,T.Y,Ink,Thickness);
            };
            for(int I=0;I<B.Kerbs.Num();I++)MapLine(B.Site+B.Kerbs[I],B.Site+B.Kerbs[(I+1)%B.Kerbs.Num()],Paper);
            for(const auto& L:B.Lots)
            {
                V A=L.Front-L.X*(L.Width*.5),D=A+L.X*L.Width,T=Left(L.X)*L.Depth;
                FLinearColor Ink=L.Floors>17?Gold:FLinearColor(.29,.36,.39);
                MapLine(A,D,Ink,2);MapLine(A,A+T,Ink);MapLine(D,D+T,Ink);MapLine(A+T,D+T,Ink);
            }
        }
        Jewel(CX,CY,6,Gold,true);
        auto Dir=V(0,-24).GetRotated(R.Look.Yaw);
        Line(CX,CY,CX+Dir.X,CY+Dir.Y,Gold,3);
        Text(TEXT("LOCAL STREETS     /     427 m"),CX,H-75,17,Paper,0,.5);
        Text(P->bPad?TEXT("D-pad    Select      A    Travel      B    Close"):TEXT("Up / Down    Select       E    Travel       J    Close"),65,H-75,19,Paper);
        return;
    }
    if(R.HoldLift)
    {
        Rect(0,0,W,H,Soot);
        Text(R.Address(R.Home),W*.5,H*.28,36,Chalk,2,.5);
        Text(FString::Printf(TEXT("%02d   /   %02d"),R.Pick+1,R.Home.Floors),W*.5,H*.41,82,Gold,2,.5);
        Text(P->bPad?TEXT("D-pad    Floor      A    Ride      B    Cancel"):TEXT("Up / Down   Floor      PgUp / PgDn   Ten floors      E   Ride      Esc   Cancel"),W*.5,H*.62,21,Paper,0,.5);
        return;
    }
    Wash(0,0,W,146,Soot,.84,0,true);Wash(0,H-155,W,155,Soot,0,.88,true);
    if(P->SaveFlash>0 && !P->Marks.IsEmpty())Text(P->bSaveError?TEXT("Save failed"):TEXT("Saved"),W-48,H-56,17,Paper,0,1);
    const FLot* Door=R.Floor<0?R.Door():nullptr;
    Text(R.Floor<0?FString(Stops[Closest(R.Here)].Name):R.Under()?FString(TEXT("Eighteen cups")):R.Address(R.Home),46,24,31,Chalk,2);
    Text(R.Floor<0?FString::Printf(TEXT("GREATER VEY      /      %.2f N     %.2f E"),R.Here.X/1000.,R.Here.Y/1000.):R.Room.Label,48,71,17,Gold);
    FString Prompt;
    if(Door && !R.Cab)Prompt=R.Address(*Door);
    if(R.NearExit())Prompt=R.Floor?TEXT("Ground floor"):TEXT("Exit to street");
    if(R.NearLift())Prompt=TEXT("Call lift");
    if(const auto* Meter=R.AtWell())
    {
        if(Meter->Age>=2.4)Text(P->bPad?TEXT("A    Test the pressure valve"):TEXT("E    Test the pressure valve"),48,H-105,21,Chalk);
        Text(FString::Printf(TEXT("%s    /    %d of 9 lamps"),Meter->Age<.9?TEXT("Bleeding the line"):Meter->Age<2.4?TEXT("Restoring pressure"):TEXT("Well pressure"),Meter->Lit),
            48,100,18,Paper);
    }
    if(R.AtGrate())Prompt=TEXT("Descend into the dry sewer");
#if !UE_BUILD_SHIPPING
    if(AshVisit() && R.AtWorks() && !R.NearExit() && !R.NearLift())Prompt=R.ReedPrompt();
    if(R.Floor==0 && R.Home.Arcade>=4 && R.Receipt>0.){Wash(0,H-337,W,339,Soot,0,.98,true);Wrap(R.Report,W*.19,H-223,W*.62,23,Chalk,2);}
#endif
    if(R.Under())
    {
        int Count=0;
        for(int Level=101;Level<=104;Level++)Count+=int(R.Knows(Level));
        Text(FString::Printf(TEXT("%d / 4     Records"),Count),W-54,37,18,Gold,0,1);
        if(R.NearExit())Prompt=R.Floor==101?TEXT("Return to the street"):TEXT("Climb back up");
        if(R.NearLift())Prompt=R.Floor==104?TEXT("Take the ore cage to daylight"):TEXT("Descend");
        if(R.AtCache())Prompt=R.Floor==102 && R.CompleteCase()?TEXT("Check the ration ledger"):TEXT("Inspect the cache");
        if(R.Deliberate)
        {
            Rect(0,0,W,H,Soot);
            Text(TEXT("Who gets an address?"),W*.5,H*.24,49,Chalk,2,.5);
            Wrap(TEXT("The water office will pay the shelter directly if the names go into its book. Anyone with a warrant could then find the children. Leave the entry as a leaking pipe and the broker keeps taking a share."),W*.5-420,H*.38,840,24,Paper,2);
            Text(P->bPad?TEXT("A    Register the families         X    File a repair order"):TEXT("1   Register the families          2   File a repair order"),W*.5,H*.63,22,Gold,0,.5);
            return;
        }
        if(R.Receipt>0)
        {
            Wash(0,H-337,W,339,Soot,0,.98,true);
            Wrap(R.Report,W*.5-428,H-249,856,22,Chalk,2);
        }
    }
    if(Prompt.Len())Text((P->bPad?TEXT("A      "):TEXT("E      "))+Prompt,W*.5,H-106,24,Chalk,0,.5);
    if(R.Cab)
    {
        Text(FString::Printf(TEXT("%d km/h     /     %s"),int32(FMath::RoundToInt(FMath::Abs(R.Throttle)*3.6)),
            P->bPad?TEXT("Left stick   Drive      A   Brake      D-pad up   Park"):TEXT("WASD   Drive      Space   Brake      F   Park")),W*.5,H-58,20,Chalk,0,.5);
        return;
    }
#if !UE_BUILD_SHIPPING
    if(AshVisit() && R.Floor<0)
    {
        if(!P->bPad && R.EchoLife<=0)Text(R.Claim==1?TEXT("Y    Take the claim to Nine Reeds"):R.Claim==2?TEXT("6    Return to Orr & Finch"):TEXT("6    Orr & Finch      Y    Nine Reeds      U    Tram hall"),W-45,77,17,Gold,0,1.);
        int Found=0;
        for(int J=0;J<5;J++)Found+=(R.Readings>>J)&1;
        if(R.EchoLife>0.)Wrap(R.EchoText,W*.19,H-223,W*.62,23,Chalk,2);
        if(R.ListeningPoint()>=0)
            Text(FString::Printf(TEXT("%s   /   Listen     %d of 5"),P->bPad?TEXT("LB"):TEXT("Q"),Found),W-45,35,19,Gold,0,1.);
    }
#endif
    if(R.Receipt<=0.)
    {
        const int K=R.InReach();
        if(R.NoticeTime>0.)Text(R.Notice,W*.5,H-186,19,Chalk,0,.5);
        if(auto* D=R.NearCopper())Text(FString::Printf(TEXT("%s    %s"),P->bPad?TEXT("X"):TEXT("G"),D->Flow?TEXT("Draw water"):TEXT("Check till")),W*.5,H-144,18,Gold,0,.5);
        else if(R.NearBell())Text(P->bPad?TEXT("X    Wind the hoopoe"):TEXT("G    Wind the hoopoe"),W*.5,H-144,18,Gold,0,.5);
        else if(const auto* Stall=R.NearPitch())Text(FString::Printf(TEXT("%s    %s    /    Read docket    %d of 4"),P->bPad?TEXT("X"):TEXT("G"),*Stall->Title,R.Impressions()),W*.5,H-144,18,Gold,0,.5);
        else if(K>=0)Text(FString::Printf(TEXT("%s    %s    /    %s"),P->bPad?TEXT("X"):TEXT("G"),R.Machine(K),
            R.Jobs[K].Priority?TEXT("In service"):TEXT("Request priority")),W*.5,H-144,18,Gold,0,.5);
        if(R.Guide>=0)Text(R.Directions(),48,133,18,Chalk);
        if(R.Guide>=0 || K>=0)Text(P->bPad?TEXT("D-pad right    Inspect works"):TEXT("R    Inspect works"),48,193,16,Paper);
        if(R.Floor<0 || R.Under())Text(P->bPad?TEXT("D-pad down    Locate automata"):TEXT("K    Locate automata"),48,103,16,Paper);
        if(R.NearestCicada())Text(P->bPad?TEXT("RS    Cicada loupe"):TEXT("T    Cicada loupe"),48,163,18,Gold);
    }
    if(P->NotifyTime>0 && P->Notification==TEXT("Call a steam cab from the road"))
        Text(P->Notification,W*.5,H-151,20,Gold,0,.5);
    Text(R.Floor<0?(P->bPad?TEXT("Y    Tram and streets        D-pad up   Cab       RS + Y    Return"):TEXT("J    Tram and streets        F    Steam cab        Shift    Run        M    Return")):
        (P->bPad?TEXT("D-pad left    Street       RS + Y    Return"):TEXT("C    Street        M    Return")),W*.5,H-53,18,Paper,0,.5);
}

void ATidePawn::BoroughTour()
{
    using namespace VeyMetro;
    if(Clock<InputTime || FScreenshotRequest::IsScreenshotRequested())return;
    auto Fail=[this](const TCHAR* Why)
    {
        UE_LOG(LogTemp,Error,TEXT("TORRID REGION FAIL step=%d %s"),InputStep,Why);
        FPlatformMisc::RequestExit(false);
    };
    auto Capture=[](const TCHAR* Id)
    {
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/(FString(Id)+TEXT(".png")),true,false);
    };
    if(InputStep==56)return;
    if(InputStep==0 && FParse::Param(FCommandLine::Get(),TEXT("Census")))
        if(!Census())return Fail(TEXT("district survey"));
    if(InputStep==0)
    {
        Marks.Add(TEXT("medic"));SwitchArea(false);Page(EPage::Walk);
        bClean=false; EnterRegion();
        if(!Region)return Fail(TEXT("enter"));
    }
    else
    {
        auto& R=*Region;
        switch(InputStep)
        {
        case 1:
        {
            int Faces=0,Doors=0,Towers=0,Near=0;
            for(auto& Pair:R.Blocks)
            {
                auto& B=Pair.Value;
                Faces+=B.Count;
                if(B.LOD==2)++Near;
                Doors+=B.Lots.Num();
                for(auto& L:B.Lots)if(L.Floors>20)++Towers;
            }
            UE_LOG(LogTemp,Display,TEXT("TORRID REGION streaming %d blocks %d near %d buildings %d towers %d triangles"),
                R.Blocks.Num(),Near,Doors,Towers,Faces);
            if(!R.Allowed(R.Here,false) || Near<2 || Doors<30)return Fail(TEXT("landing"));
            Capture(TEXT("Kettle"));break;
        }
        case 2:
            R.MapOpen=true;break;
        case 3:
            Capture(TEXT("Tram"));break;
        case 4:
        {
            R.MapOpen=false;
            int Max=-1;
            FLot Target{};
            for(auto& Pair:R.Blocks)if(Pair.Value.LOD==2)
                for(const auto& L:Pair.Value.Lots)
                {
                    V Where=L.Front-Left(L.X)*1.37;
                    if(L.Floors>Max && R.Allowed(Where,false)){Max=L.Floors;Target=L;}
                }
            if(Max<3)return Fail(TEXT("door"));
            R.Here=Target.Front-Left(Target.X)*1.37;
            R.Stream(true);R.Look=FRotator(6,Z(Left(Target.X),0).Rotation().Yaw,0);
            if(!R.Door(Target.Seed))return Fail(TEXT("approach"));
            break;
        }
        case 5:
            Capture(TEXT("Portico"));break;
        case 6:
            R.UseDoor();
            if(R.Floor!=0 || !R.Allowed(R.In,true))return Fail(TEXT("threshold"));
            break;
        case 7:
            Capture(TEXT("Lobby"));break;
        case 8:
        {
            R.Step(V(3.8,0));
            if(!R.NearLift())return Fail(TEXT("lift clearance"));
            R.UseDoor();R.Pick=R.Home.Floors-1;R.UseDoor();
            if(R.Floor!=R.Home.Floors-1)return Fail(TEXT("lift call"));
            R.Step(V(0,4.1));
            if(R.In.Y<5.)return Fail(TEXT("upper corridor"));
            int Id=R.Home.Seed,Level=R.Floor;
            V Point=R.In;
            R.Look.Yaw=R.In.X>0?152.:28.;R.Look.Pitch=-6;Checkpoint();
            auto* File=Cast<UTideSlot>(UGameplayStatics::LoadGameFromSlot(Slot,0));
            if(!File || !File->InBorough || File->BoroughDoor!=Id)return Fail(TEXT("save"));
            LeaveRegion();Restore(File);
            if(!Region || Region->Home.Seed!=Id || Region->Floor!=Level || (Region->In-Point).Size()>.01)
                return Fail(TEXT("restore"));
            UE_LOG(LogTemp,Display,TEXT("TORRID REGION restored %d storeys %s"),Level+1,*Region->Room.Label);
            break;
        }
        case 9:
            Capture(TEXT("Tenants"));break;
        case 10:
            R.Out();R.Look.Pitch=12;break;
        case 11:
            Capture(TEXT("Lane"));break;
        case 12:
        case 14:
        case 16:
        case 18:
        {
            int Stop=InputStep==12?5:InputStep==14?10:InputStep==16?6:12;
            R.Ride(Stop);
            if(!R.Allowed(R.Here,false))return Fail(TEXT("remote stop"));
            UE_LOG(LogTemp,Display,TEXT("TORRID REGION station %s %.1f %.1f blocks=%d"),Stops[Stop].Name,R.Here.X,R.Here.Y,R.Blocks.Num());
            break;
        }
        case 13:Capture(TEXT("Narrows"));break;
        case 15:Capture(TEXT("Yard"));break;
        case 17:Capture(TEXT("Orchard"));break;
        case 19:Capture(TEXT("Hospital"));break;
        case 20:
        {
            // A continuous circuit follows the exact shared roadway round the
            // nearest survey point, including short segments at junctions.
            auto* B=R.Blocks.Find(FIntPoint(Stops[12].I,Stops[12].J));
            if(!B)return Fail(TEXT("missing block"));
            V Site=B->Site;
            TArray<V> Poly=B->Edge;
            int Start=0;double Best=1.e9;
            for(int I=0;I<Poly.Num();I++)
            {
                double Dist=(Site+(Poly[I]+Poly[(I+1)%Poly.Num()])*.5-R.Here).Size();
                if(Dist<Best){Start=I;Best=Dist;}
            }
            double Begin=R.Walk;V Origin=R.Here;
            for(int I=1;I<=Poly.Num()+1;I++)
            {
                V Goal=I>Poly.Num()?Origin:Site+Poly[(Start+I)%Poly.Num()];
                while((Goal-R.Here).Size()>.16)
                {
                    V Before=R.Here;
                    R.Step((Goal-Before).GetClampedToMaxSize(1.8));
                    if((R.Here-Before).Size()<.05 || R.Walk-Begin>1200)return Fail(TEXT("road circuit"));
                }
            }
            if(R.Walk-Begin<110 || R.Evicted<1)return Fail(TEXT("streaming"));
            UE_LOG(LogTemp,Display,TEXT("TORRID REGION circuit %.1f m rebuilt %d evicted %d"),R.Walk-Begin,R.Generated,R.Evicted);
            if(!R.Dispatch())return Fail(TEXT("cab request"));
            V BeforeRide=R.Here;
            for(int I=0;I<110;I++)R.Motor(1./60.,1.,0.,false);
            if((R.Here-BeforeRide).Size()<5.)return Fail(TEXT("cab speed"));
            UE_LOG(LogTemp,Display,TEXT("TORRID REGION cab %.1f m"),(R.Here-BeforeRide).Size());
            break;
        }
        case 21:Capture(TEXT("SteamCab"));break;
        case 22:
        case 28:
        {
            if(R.Cab){R.Dispatch();SetHarbourMeshes();}
            R.Ride(InputStep==22?0:1);
            int Wish=InputStep==22?1:6;
            double Best=1.e10;
            FLot Target{};
            for(auto& Pair:R.Blocks)
            for(auto& L:Pair.Value.Lots)
            {
                double Score=(R.Here-L.Front).Size();
                V Spot=L.Front-Left(L.X)*6;
                if(L.Kind!=Wish || Score>=Best || !R.Allowed(Spot,false) || !R.Allowed(L.Front-Left(L.X)*1.72,false))continue;
                Best=Score;Target=L;
            }
            if(Best>324.)return Fail(TEXT("no shop"));
            R.Here=Target.Front-Left(Target.X)*6.;R.Stream(true);
            R.Look=FRotator(6,Z(Left(Target.X),0).Rotation().Yaw,0);
            R.Home=Target;
            UE_LOG(LogTemp,Display,TEXT("TORRID REGION frontage %s"),*TradingName(Target));
            break;
        }
        case 23:Capture(TEXT("Trade"));break;
        case 29:Capture(TEXT("MarketTrade"));break;
        case 24:
        case 30:
        {
            R.Step(Left(R.Home.X)*4.28);
            auto* Door=R.Door();
            if(!Door || Door->Directory!=R.Home.Directory)return Fail(TEXT("business entrance"));
            R.UseDoor();if(R.Floor!=0)return Fail(TEXT("shop interior"));
            R.Step(V(0,2.27));R.Look.Pitch=-5;
            break;
        }
        case 25:Capture(TEXT("ShopHall"));break;
        case 31:Capture(TEXT("MarketHall"));break;
        case 26:
        case 32:
        {
            // Find one of the stall openings from the central walk, walk into
            // the aisle, then look back into the branch from the threshold.
            bool Found=false;
            for(double Y=5.;Y<14 && !Found;Y+=.18)
            for(int Sign:{-1,1})
            {
                bool Ok=true;
                for(int K=0;K<58;K++)if(!R.Allowed(V(Sign*K*.065,Y),true)){Ok=false;break;}
                if(!Ok)continue;
                R.Step(V(0,Y-R.In.Y));R.Step(V(Sign*3.2,0));
                if(FMath::Abs(R.In.X)<3.)continue;
                R.Look=FRotator(-7,Sign>0?25:155,0);Found=true;break;
            }
            if(!Found)return Fail(TEXT("counter approach"));
            break;
        }
        case 27:Capture(TEXT("ShopFloor"));break;
        case 33:Capture(TEXT("MarketFloor"));break;
        case 34:
        {
            R.Out();R.Ride(0);
            bool Found=false;
            for(auto& Pair:R.Blocks)
            {
                auto& B=Pair.Value;
                if(B.LOD!=2 || !B.Gates.Num())continue;
                auto Gate=B.Gates[0];
                R.Here=Gate.Key-11*Gate.Value;R.Look=FRotator(11,Z(Gate.Value,0).Rotation().Yaw,0);
                Found=true;break;
            }
            if(!Found)return Fail(TEXT("no overhead passage"));
            R.Stream(true);break;
        }
        case 35:Capture(TEXT("WaterGate"));break;
        case 36:
        {
            int TextureCount=0;
            for(const TCHAR* Base:{TEXT("granite_tile_02"),TEXT("lacquered_cherry_wood"),TEXT("marble_01"),TEXT("metal_plate"),TEXT("quatrefoil_jacquard_fabric"),TEXT("rock_face_03"),TEXT("velour_velvet"),TEXT("worn_cracked_plaster")})
            for(const TCHAR* Layer:{TEXT("diff"),TEXT("nor_dx"),TEXT("rough")})
            {
                FString Name=FString::Printf(TEXT("%s_%s_2k"),Base,Layer);
                auto* Tex=LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Court/%s.%s"),*Name,*Name));
                if(!Tex || Tex->GetSizeX()<1024 || Tex->GetSizeY()<1024)return Fail(TEXT("material resolution"));
                UE_LOG(LogTemp,Display,TEXT("TORRID MATERIAL %s %dx%d"),*Name,Tex->GetSizeX(),Tex->GetSizeY());
                TextureCount++;
            }
            UE_LOG(LogTemp,Display,TEXT("TORRID REGION %d cooked material maps"),TextureCount);
            R.Ride(0);
            if(!R.AtGrate())return Fail(TEXT("drain entrance"));
            R.UseDoor();break;
        }
        case 37:case 40:case 43:case 46:
        {
            if(R.Floor!=101+(InputStep-37)/3 || !R.Allowed(R.In,true))return Fail(TEXT("descent"));
            if(R.Floor==102)
            {
                if(!R.Approach(V(-4.5,11.2)))return Fail(TEXT("broker arcade"));
                R.Look.Yaw=2.;
            }
            if(R.Floor==103)
            {
                if(!R.Approach(V(4.41,8.7)))return Fail(TEXT("dormitory"));
                R.Look.Yaw=168.;
            }
            R.Look.Pitch=-4;
            break;
        }
        case 38:Capture(TEXT("Sewer"));break;
        case 41:Capture(TEXT("NightMarket"));break;
        case 44:Capture(TEXT("Bunker"));break;
        case 47:Capture(TEXT("SaltMine"));break;
        case 39:case 42:case 45:case 48:
        {
            if(!R.Approach(R.Room.Find) || !R.AtCache())return Fail(TEXT("cache reachability"));
            R.UseDoor();
            if(!R.Knows(R.Floor))return Fail(TEXT("record"));
            UE_LOG(LogTemp,Display,TEXT("TORRID REGION walk found %s"),*R.Room.Label);
            if(R.Floor<104)
            {
                if(!R.Approach(R.Room.Lift,true))return Fail(TEXT("cage reachability"));
                R.UseDoor();
            }
            break;
        }
        case 49:Capture(TEXT("PearClaim"));break;
        case 50:
        {
            if(!R.CompleteCase())return Fail(TEXT("case"));
            for(int N=0;N<2;N++)
            {
                if(!R.Approach(R.Room.Exit,true))return Fail(TEXT("upper hatch"));
                R.UseDoor();
            }
            if(R.Floor!=102 || !R.Approach(R.Room.Find))return Fail(TEXT("return to broker"));
            R.UseDoor();if(!R.Deliberate)return Fail(TEXT("settlement"));
            break;
        }
        case 51:Capture(TEXT("Eighteen"));break;
        case 52:
        {
            R.Settle(false);
            auto* Stored=Cast<UTideSlot>(UGameplayStatics::LoadGameFromSlot(Slot,0));
            if(!Stored || !Stored->Marks.Contains(TEXT("drysecret")) || Stored->BoroughFloor!=102)return Fail(TEXT("recorded verdict"));
            LeaveRegion();Restore(Stored);
            if(!Region || !Region->Settled() || !Region->AtCache())return Fail(TEXT("underground restore"));
            UE_LOG(LogTemp,Display,TEXT("TORRID REGION four caches, two return climbs, ruling reloaded"));
            Region->Ride(15);
            if(!Region->Allowed(Region->Here,false))return Fail(TEXT("salt station"));
            break;
        }
        case 53:Capture(TEXT("SaltApron"));break;
        case 54:
        {
            R.Ride(0);
            int Visited=0;
            for(auto& Pair:R.Blocks)
            {
                if(Pair.Value.LOD!=2)continue;
                for(auto& Lot:Pair.Value.Lots)
                {
                    if(!R.Allowed(Lot.Front-Left(Lot.X)*.86,false))return Fail(TEXT("blocked stoop"));
                    Visited++;
                }
            }
            UE_LOG(LogTemp,Display,TEXT("TORRID REGION checked %d door approaches"),Visited);
            break;
        }
        case 55:
        {
            LeaveRegion();Checkpoint();InputStep=56;
            UE_LOG(LogTemp,Display,TEXT("TORRID REGION PASS street lift save restore tram circuit"));
            FPlatformMisc::RequestExit(false);return;
        }
        default:return Fail(TEXT("unknown test step"));
        }
    }
    ++InputStep;InputTime=Clock+(InputStep%2?.62:.22);
}

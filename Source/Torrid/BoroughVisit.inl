#include "VeyUI.h"
// Runtime coordinates are independent of the story hub. Keep its position and
// camera intact for the return trip. Rebase the streamed blocks together.
void ATidePawn::EnterRegion(const UTideSlot* ResumeFile)
{
    using namespace VeyMetro;
    if(Region)return;
    if(!BoroughMaterials.Num())
    {
        // The walls weathered (M_Dust_*_Worn, Tools/wear_material.py) unless -PlainWalls; the setts and flags with
        // puddles (M_Dust_*_Wet) only with -WetStreets, until the bench has costed them. A missing variant falls back
        // to the plain finish, so a build without the variants imported still runs.
        const bool PlainWalls=FParse::Param(FCommandLine::Get(),TEXT("PlainWalls")),WetStreets=FParse::Param(FCommandLine::Get(),TEXT("WetStreets"));
        int Worn=0,Wet=0;
        for(auto Name:{TEXT("M_Dust_Lime"),TEXT("M_Dust_Oxide"),TEXT("M_Dust_Travertine"),TEXT("M_Light"),TEXT("M_Dust_Cedar"),TEXT("M_Dust_Sail"),TEXT("M_Crag"),TEXT("M_Granite"),TEXT("M_Dust_Damask"),TEXT("M_Dust_Setts"),TEXT("M_Dust_Flags"),TEXT("M_Dust_Kite"),TEXT("M_Dust_Well"),TEXT("M_Dust_Shell"),TEXT("M_Dust_Spire")})
        {
            const TCHAR* Root=FCString::Strncmp(Name,TEXT("M_Dust_"),7)==0?TEXT("/Game/Workshop/Sirocco"):TEXT("/Game/Court");
            const FString Plain=Name;
            const bool Wall=Plain==TEXT("M_Dust_Lime") || Plain==TEXT("M_Dust_Oxide") || Plain==TEXT("M_Dust_Travertine") || Plain==TEXT("M_Dust_Cedar") || Plain==TEXT("M_Dust_Damask");
            const bool Ground=Plain==TEXT("M_Dust_Setts") || Plain==TEXT("M_Dust_Flags");
            UMaterialInterface* M=nullptr;
            if(Wall && !PlainWalls){const FString V=Plain+TEXT("_Worn");M=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("%s/%s.%s"),Root,*V,*V));Worn+=M!=nullptr;}
            // Granite and crag (the stalls, kerbs and street furniture) are weathered too; their worn finishes sit with
            // the Sirocco ones, built from the Court textures.
            if((Plain==TEXT("M_Granite") || Plain==TEXT("M_Crag")) && !PlainWalls){const FString V=Plain+TEXT("_Worn");M=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Sirocco/%s.%s"),*V,*V));Worn+=M!=nullptr;}
            if(Ground && WetStreets){const FString V=Plain+TEXT("_Wet");M=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("%s/%s.%s"),Root,*V,*V));Wet+=M!=nullptr;}
            if(!M)M=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("%s/%s.%s"),Root,Name,Name));
            if(!M){BoroughMaterials.Reset();return;}
            BoroughMaterials.Add(M);
        }
        UE_LOG(LogTemp,Display,TEXT("VEY SIROCCO finishes: %d of 7 walls and stones weathered, %d of 2 grounds wet"),Worn,Wet);
    }
    UE_LOG(LogTemp,Display,TEXT("VEY SIROCCO %d regional finishes"),BoroughMaterials.Num());
    if(!bCityBuilt)bCityBuilt=LoadStreets();
    if(!bCityBuilt)return;
    LoadWinders();
    if(bWinders)HideWalkers();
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
    if(!ResumeFile && FParse::Param(FCommandLine::Get(),TEXT("PaceStreet")))
    {
        // The walking film needs 27 m of level street with room for its cameras on his left. Take the clearest line near the stop.
        const V Mid=R.Here;
        double Best=-1.;V From=Mid;double Way=R.Look.Yaw;
        for(int32 I=-14;I<=14;++I)for(int32 J=-14;J<=14;++J)
        {
            const V At=Mid+V(I,J)*3.;
            if(!R.Allowed(At,false))continue;
            const bool Kerb=R.OnWalk(At);
            for(int32 K=0;K<24;++K)
            {
                const V Go=V(1,0).GetRotated(K*15.),Side=V(1,0).GetRotated(K*15.-90.);
                double Far=-3.5;
                for(;Far<31.;Far+=.5)
                {
                    bool Clear=true;
                    for(double Out=-1.;Clear&&Out<=3.6;Out+=.5)Clear=R.Allowed(At+Go*Far+Side*Out,false);
                    if(!Clear||(Far>=-.5&&Far<=27.5&&R.OnWalk(At+Go*Far)!=Kerb))break;
                }
                // Then the brighter side for the cameras. The first film headed 90 degrees and showed him from his dark side.
                const double Score=Far+6.*FMath::Cos(FMath::DegreesToRadians(K*15.-270.))-.03*(At-Mid).Size();
                if(Far>=27.&&Score>Best){Best=Score;From=At;Way=K*15.;}
            }
        }
        if(Best>0.){R.Here=From;R.Look=FRotator(0.,Way,0.);R.CamMove=V::ZeroVector;R.Stream(true);}
        UE_LOG(LogTemp,Display,TEXT("PACEFILM street %s at %.1f %.1f, %.1f m from the stop, heading %.0f, kerb %d"),Best>0.?TEXT("found"):TEXT("NOT FOUND"),From.X,From.Y,(From-Mid).Size(),Way,int32(R.OnWalk(From)));
    }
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
    // The first Stream above already ran NightLight, and the daylight rig just
    // overwrote its sun and ambient; light the market's phase again over it.
    R.NightShown=-1;R.NightLight();
}
void ATidePawn::LeaveRegion()
{
    if(!Region)return;
    Region->Reset();Region.Reset();
    SetHarbourMeshes();
    HideWalkers(!bCity);
    WinderLit=INDEX_NONE;WinderShine=WinderWant=0.f;ShineWinder(0.f);
    BoroughSky->SetRelativeLocation(FVector::ZeroVector);
    Sun->SetRelativeRotation(bCity?FRotator(-36,213,0):FRotator(-13,198,0));
    Ambient->SetIntensity(bCity?.69f:.48f);
    Sun->SetLightColor(FLinearColor(1.f,.60f,.32f));
    Sun->SetDynamicShadowDistanceMovableLight(5100.f);
    Sun->SetLightSourceAngle(2.1f);
    if(NightHour>0.f)Eye->PostProcessSettings.AutoExposureBias=-.90f;
    NightHour=0;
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
    static const bool OldView=FParse::Param(FCommandLine::Get(),TEXT("LegacyView"));
    double Bob=OldView&&!Prefs[3]?.019*FMath::Sin(R.Paces*2.*PI):0.;
    // In world space the upper floors are instanced at the same reference.
    At=Anchor+Z(R.Floor<0?R.Here-R.Shift:R.In,1.64+Bob+(R.Floor<0?R.Ground:0.))*100.;
    Angle=R.Look; Fov=OldView?78+4*Prefs[1]:ViewHands::WorldFov(Prefs[1]);
#if !UE_BUILD_SHIPPING
    if(R.WardenShooting){At=Anchor+Z(V(R.WardenEye)-R.Shift,R.WardenEye.Z)*100.;Angle=R.WardenLook;Fov=R.WardenFov;Eye->SetFieldOfView(Fov);return;}
#endif
    ViewHands::FEye Stride;
    if(!OldView)
    {
        ViewHands::FWalk Now;
        Now.Dt=GetWorld()->GetDeltaSeconds();
        Now.Pitch=R.Look.Pitch;Now.Yaw=R.Look.Yaw;
        const V Pace=R.CamMove.GetRotated(-R.Look.Yaw);
        Now.Ahead=Pace.X;Now.Right=Pace.Y;Now.Walked=R.Walk;Now.Ground=R.Ground;
        Now.Still=Prefs[3]!=0;
        // The same map that stops the player tells each hand how near the wall is, along two lines on its own side.
        const bool Inside=R.Floor>=0;
        const V Stand=Inside?R.In:R.Here;
        const double Far=.29+ViewHands::BladeReach+ViewHands::Lead(Now.Ahead);
        for(int32 Hand=0;Hand<2;++Hand)for(const double Off:{12.,42.})
        {
            const V Way=V(FRotator(0.,R.Look.Yaw+(Hand?Off:-Off),0.).Vector());
            double Clear=0.,Shut=.07;
            while(Shut<Far&&R.Allowed(Stand+Way*Shut,Inside)){Clear=Shut;Shut+=.07;}
            if(Shut>=Far)continue;
            for(int32 Pass=0;Pass<4;++Pass){const double Mid=.5*(Clear+Shut);(R.Allowed(Stand+Way*Mid,Inside)?Clear:Shut)=Mid;}
            Now.Room[Hand]=FMath::Min(Now.Room[Hand],Clear);
        }
        Stride=ViewHands::Player().Step(Now);
    }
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
                if(A && A->Flock[1].Body==Insect && A->Elapsed>1.19 && A->Elapsed<8.16)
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
        if(RiggerView&&!ThirdPerson::Showing(this))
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
    if(!R.Cab&&!R.Inspecting&&!R.MapOpen)
    {
        const bool Indoors=R.Floor>=0;
        const V Foot=Indoors?R.In:R.Here;
        const Z Seat=At;
        for(auto& Job:R.Jobs)if(Job.Active)ThirdPerson::Machine(this,Job.Root,Job.Body);
        if(ThirdPerson::Camera(this,At,Angle,Fov,Indoors,[&](const FVector& Spot,bool Posts){return R.Allowed(Foot+V(Spot-Seat)*.01,Indoors,Posts);}))return;
    }
    else if(ThirdPerson::Showing(this))RiggerView=0;
#endif
    // The stride moves only the player's own eye: not the third-person camera, the tram or a study lens.
    bool Own=!OldView&&!R.Cab&&Fov==ViewHands::WorldFov(Prefs[1]);
#if !UE_BUILD_SHIPPING
    Own=Own&&!RiggerView;
#endif
    if(Own)
    {
        const Z Side=FRotator(0.,R.Look.Yaw,0.).RotateVector(Z(0.,1.,0.));
        At+=Side*Stride.Right+Z(0.,0.,Stride.Up);
        // With a gun up, the picture must stay on the line of fire.
        if(!Bell.Active)
        {
            Angle.Pitch+=Stride.Pitch;Angle.Yaw+=Stride.Yaw;Angle.Roll+=Stride.Roll;
            Fov+=Stride.Fov;
        }
    }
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
    const bool Trials=!FParse::Param(FCommandLine::Get(),TEXT("NoTestKeys"));
    if(Trials && FParse::Param(FCommandLine::Get(),TEXT("Rigger")) && Press(EKeys::F6))
        RiggerView=RiggerView==3?0:(RiggerView+1)%3;
    if(Trials && FParse::Param(FCommandLine::Get(),TEXT("Weave")) && Press(EKeys::O))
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
    if((Press(EKeys::V)||Press(EKeys::Gamepad_Special_Left)) && !R.MapOpen && !R.HoldLift && !R.Deliberate && !R.Cab && R.Floor<0 && R.InspectKind<0 && StartGuns())return true;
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
        if(!R.Watch && InspectKey && R.NearPitch() && R.Helper.Num()==2 && R.LooksAt(R.Helper[1],1.9)){R.InspectHelper();return true;}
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
        if((Press(EKeys::G)||Press(EKeys::Gamepad_FaceButton_Left)) && WindWinder(StoppedWinder()))return true;
        if(Press(EKeys::G)||Press(EKeys::Gamepad_FaceButton_Left))
            if(auto* D=R.NearCopper()){R.Operate(*D);return true;}
        if((Press(EKeys::G)||Press(EKeys::Gamepad_FaceButton_Left)) && (R.CallBell() || R.ReadPitch()))return true;
        if((Press(EKeys::G)||Press(EKeys::Gamepad_FaceButton_Left)) && R.InReach()>=0)
        {R.RequestService(R.InReach());return true;}
    }
#if !UE_BUILD_SHIPPING
    if(R.WardenTake){bClean=true;R.Stream(false);R.FilmWarden();return true;}
    if(R.WardenHere)R.SeatWarden();
    if(AshVisit())
    {
        if(FParse::Param(FCommandLine::Get(),TEXT("LatheFilm"))){bClean=true;R.LatheFilm();return true;}
        if(FParse::Param(FCommandLine::Get(),TEXT("CabinetFilm"))){bClean=true;R.CabinetFilm();return true;}
        if(FParse::Param(FCommandLine::Get(),TEXT("TradeFilm"))){bClean=true;R.TradeFilm();return true;}
        if(FParse::Param(FCommandLine::Get(),TEXT("StreetFilm"))){bClean=true;R.StreetFilm();return true;}
        if(FParse::Param(FCommandLine::Get(),TEXT("WinderFilm"))){bClean=true;R.WinderFilm();return true;}
        if(FParse::Param(FCommandLine::Get(),TEXT("WinderLife"))){bClean=true;R.LifeFilm();return true;}
        if(FParse::Param(FCommandLine::Get(),TEXT("WinderBench"))){bClean=true;R.WinderBench();return true;}
        if(FParse::Param(FCommandLine::Get(),TEXT("VesperFilm"))){bClean=true;R.VesperFilm();return true;}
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
    BoroughWalk(PC,Dt);
    return true;
}
// Looking and walking out of doors or in a room. The gun test uses it too.
void ATidePawn::BoroughWalk(APlayerController* PC,float Dt)
{
    using namespace VeyMetro;
    auto& R=*Region;
    auto Held=[PC](FKey K){return PC->IsInputKeyDown(K)?1.:0.;};
    double MX=0,MY=0;
    if(PC->PlayerInput){MX=PC->PlayerInput->GetRawKeyValue(EKeys::MouseX);MY=PC->PlayerInput->GetRawKeyValue(EKeys::MouseY);}
    float SX=PC->GetInputAnalogKeyState(EKeys::Gamepad_RightX),SY=PC->GetInputAnalogKeyState(EKeys::Gamepad_RightY);
    double Scale=.135*(.5+.25*Prefs[0]);
#if !UE_BUILD_SHIPPING
    if(R.Inspecting){Scale*=.29;SX*=.29f;SY*=.29f;}
#endif
    const double LastYaw=R.Look.Yaw;
    R.Look.Yaw=FRotator::NormalizeAxis(R.Look.Yaw+MX*Scale+Dt*(96*(Held(EKeys::Right)-Held(EKeys::Left))+(FMath::Abs(SX)>.18?121*SX:0)));
    R.Look.Pitch=FMath::Clamp(R.Look.Pitch+(Prefs[2]?-1:1)*MY*Scale+Dt*(73*(Held(EKeys::Up)-Held(EKeys::Down))+(FMath::Abs(SY)>.18?86*SY:0)),FParse::Param(FCommandLine::Get(),TEXT("Rigger"))?-86.:-76.,86.);
    V D(Held(EKeys::W)-Held(EKeys::S),Held(EKeys::D)-Held(EKeys::A));
    V Stick(PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftY),PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX));
    if(Stick.Size()>.18)D+=Stick;
    D=D.GetClampedToMaxSize(1.).GetRotated(R.Look.Yaw);
    double Pace=Held(EKeys::LeftShift)||Held(EKeys::Gamepad_RightShoulder)?5.96:1.5;       // metres a second. People run from about 2, so no human walk fits a quicker one
    static const bool OldSteps=FParse::Param(FCommandLine::Get(),TEXT("LegacyView"));
    const int Before=FMath::FloorToInt(R.Paces);const double Begun=R.Walk;
    bool Walked=false;
#if !UE_BUILD_SHIPPING
    if(GPlaySpeedFixed)
    {
        Walked=true;
        R.Look.Yaw=LastYaw;
        // After the timed part the player glides back to where the route began, where the shelves were full.
        static bool Kept=false;
        static V Home;
        static FRotator HomeLook;
        if(!Kept){Kept=true;Home=R.Here;HomeLook=R.Look;}
        if(GPlaySpeedReturn)
        {
            const V Rest=Home-R.Here;
            R.Here+=Rest.GetClampedToMaxSize(5.96*FMath::Min(double(Dt),.1));
            R.Look=HomeLook;
        }
        constexpr double Beat=1./120.;
        for(const FVector& Keys:GPlaySpeedSteps)
        {
            R.Look.Yaw=FRotator::NormalizeAxis(R.Look.Yaw+Beat*96.*Keys.Y);
            const V Way=V(Keys.X,0.).GetRotated(R.Look.Yaw)*(Keys.Z>0.?5.96:2.23);
            R.CamMove=FMath::Vector2DInterpTo(R.CamMove,Way,float(Beat),13.f);
            R.Step(R.CamMove*Beat,false);
        }
        GPlaySpeedSteps.Reset();
        if(R.Floor<0)R.Stream(false);
        // -PlaySpeedPorter, picture runs only: watch the porter's machine from close by, with a burst of pictures as it loads.
        // The player still walks the same route, so it loads at the same moment.
        static const bool Porter=FParse::Param(FCommandLine::Get(),TEXT("PlaySpeedShots")) &&
            FParse::Param(FCommandLine::Get(),TEXT("PlaySpeedPorter"));
        if(Porter)
        {
            const auto& J=R.Jobs[2];
            R.ReviewFov=0;
            if(J.Active && J.Root && !GPlaySpeedReturn)
            {
                static bool Seen=false;
                if(!Seen && (J.Drive.Reading || J.Drive.Links.Num())){Seen=true;GPlaySpeedBurst=30;}
                const Z Spot=J.Root->GetComponentLocation();
                Z Side=Z(R.Here-J.Position,0.).GetSafeNormal();
                if(Side.IsNearlyZero())Side=Z(1.,0.,0.);
                R.ReviewEye=Spot+Side*260.+Z(0.,0.,140.);
                R.ReviewAim=(Spot+Z(0.,0.,55.)-R.ReviewEye).Rotation();
                R.ReviewFov=60.f;
            }
        }
    }
#endif
    if(!Walked)
    {
        R.CamMove=FMath::Vector2DInterpTo(R.CamMove,D*Pace,Dt,13);
        R.Step(R.CamMove*Dt);
    }
    // The eye and the arms count the footsteps, so the sound falls as the foot lands. The old view counts its own: a walk's step grows with
    // the square root of the pace, .805 m at 1.5 m/s, half the walking clip's stride, and the run keeps its 1.36 m.
    R.Paces+=(R.Walk-Begun)/FMath::Clamp(FMath::Sqrt(.432*R.CamMove.Size()),.45,1.36);
    const bool Fell=OldSteps?FMath::FloorToInt(R.Paces)!=Before:ViewHands::Player().Footfall();
    if(Fell&&!RiggerSteps)Sound->Cue(TEXT("Step"));       // seen from outside, his own boots give the sound
    if(R.Floor<0)R.Ground=FMath::FInterpTo(R.Ground,Height(R.Here)+(R.OnWalk(R.Here)?.14:0.),double(Dt),13.);
}

// Ride(0) stands on a sewer cover and faces the nearest houses, and the region's own tests rely on that. A new arrival
// stands a few steps back in the middle of the road instead, clear of the cover's prompt, and looks down the arcade.
void ATidePawn::ClearOfGrate()
{
    using namespace VeyMetro;
    if(!Region)return;
    auto& R=*Region;
    if(!R.AtGrate())return;
    const V From=R.Here;
    // The road runs along the edge of the block whose middle the cover sits on.
    V Along=V::ZeroVector;
    double Least=1.;
    for(const auto& Pair:R.Blocks)
    {
        const auto& B=Pair.Value;
        if(B.LOD!=2 || !B.Hatch)continue;
        for(int I=0;I<B.Edge.Num();++I)
        {
            const V A=B.Site+B.Edge[I],End=B.Site+B.Edge[(I+1)%B.Edge.Num()];
            const double Off=((A+End)*.5-From).Size();
            if(Off<Least){Least=Off;Along=(End-A).GetSafeNormal();}
        }
    }
    if(Dot(Along,V(1,0).GetRotated(R.Look.Yaw))<0.)Along=Along*-1.;
    // Back first, for the longer view. The road ahead must be free for a few metres, so no post stands in front.
    if(Least<1.)for(double Way:{-1.,1.})for(double Far=3.25;Far<=8.;Far+=.25)
    {
        const V Spot=From+Along*(Way*Far);
        bool Free=true;
        for(double T=0.;T<=6. && Free;T+=.25)for(double Side:{-.6,0.,.6})
            Free=Free && R.Allowed(Spot+Along*T+Left(Along)*Side,false);
        if(!Free)continue;
        R.Here=Spot;
        if(R.AtGrate() || R.Door()){R.Here=From;continue;}
        R.Ground=Height(Spot)+(R.OnWalk(Spot)?.14:0.);
        R.Look=FRotator(4.,Z(Along,0.).Rotation().Yaw,0.);
        UE_LOG(LogTemp,Display,TEXT("TORRID SPAWN %.2f m from the sewer cover, looking %.1f degrees"),Way*Far,R.Look.Yaw);
        return;
    }
    UE_LOG(LogTemp,Warning,TEXT("TORRID SPAWN no clear view down the road, so the start stays on the sewer cover"));
}

void ATideHUD::BoroughHUD()
{
    using namespace VeyMetro;
    // Black for the first half second after a spawn, then the street comes up, and only then the text. Drawn here and
    // not as a camera fade, because the first pictures are drawn before the pawn's first Tick.
    if(P->Dawn>0)
    {
        Rect(0,0,W,H,VeyUI::Fade(FLinearColor::Black,FMath::Clamp(P->Dawn/.9f,0.f,1.f)));
        return;
    }
    auto& R=*P->Region;
    const auto Chalk=VeyUI::Bone,Gold=VeyUI::Brass,Paper=VeyUI::Mute,Soot=VeyUI::Fade(VeyUI::Night,.97f);
    const VeyUI::Instrument Trim{*this,Unit};
    const auto Scarlet=FLinearColor::FromSRGBColor(FColor(180,54,36));
    const float Mid=W*.5f;
    // Keep the street visible. Size the pigment behind a prompt to its actual binding.
    auto Ribbon=[&](const FString& Caption,float Top,float Size,FLinearColor Color,int Face=0)
    {
        const float Extent=Text(Caption,0,0,Size,Color,Face,0,true)*1.27f+108;
        Trim.Brush(Mid-Extent*.5f,Top-13,Extent,Size+33,Soot,-.45f,1);
        Text(Caption,Mid,Top,Size,Color,Face,.5f);
    };
    auto Stamp=[&](const FString& Place,const FString& Detail,int Badge)
    {
        const float Measured=Text(Place,0,0,43,Chalk,2,0,true);
        const float Size=43*FMath::Min(1.f,497.f/FMath::Max(1.f,Measured));
        const float Extent=FMath::Max(FMath::Min(497.f,Measured),Text(Detail.ToUpper(),0,0,19,Gold,3,0,true));
        Trim.Brush(-94,9,Extent*1.16f+300,122,Soot,-1.3f);
        Trim.Brush(-51,86,168,25,Scarlet,-5,1);
        Trim.Icon(Badge,67,66,100,1,-8);
        Text(Place,128,21+(43-Size)*.5f,Size,Chalk,2);
        Text(Detail.ToUpper(),130,79,19,Gold,3);
    };
    if(R.InspectKind>=0)
    {
        Stamp(R.Machine(R.InspectKind),R.CutAway?TEXT("Winding train"):TEXT("Service casing"),5);
        Ribbon(P->bPad?TEXT("D-pad right    Casing       RS    Orbit       LT    Detail       B    Return"):
            TEXT("R    Casing       Arrows    Orbit       Right mouse    Detail       Esc    Return"),H-61,19,Chalk);
        return;
    }
    if(R.Watch)
    {
        Ribbon(P->bPad?TEXT("LT    Magnify       RS    Leave loupe"):TEXT("Right mouse    Magnify       T    Leave loupe"),H-61,19,Chalk);
        return;
    }
    if(R.MapOpen)
    {
        Rect(0,0,W,H,Soot);
        Trim.Art(1,0,0,W,H);
        Wash(0,0,707,H,VeyUI::Deep,.94f,0);
        Trim.Brush(-84,24,612,106,VeyUI::Paper,-2);
        Trim.Icon(2,450,82,158,1,7);
        Text(TEXT("Greater Vey"),57,41,42,VeyUI::Deep,1);
        Text(TEXT("REGIONAL TRAM"),69,126,23,Gold,3);
        const float RowHeight=FMath::Min(46.f,(H-252.f)/NumStops);
        Line(68,186,68,186+(NumStops-1)*RowHeight,VeyUI::Fade(Gold,.65f),2);
        for(int I=0;I<NumStops;I++)
        {
            const float Y=186+I*RowHeight;
            const bool bHere=I==R.Destination;
            if(bHere)
            {
                Trim.Selection(74,Y-RowHeight*.55f,438,RowHeight*1.15f);
                Trim.Brush(37,Y-14,60,28,Scarlet,-5);
            }
            Jewel(68,Y,bHere?7:4,bHere?Chalk:Gold,true);
            Text(Stops[I].Name,109,Y-15,25,bHere?VeyUI::Deep:Chalk,2);
            const double D=(Landing(Stops[I].I,Stops[I].J)-R.Here).Size();
            Text(FString::Printf(TEXT("%.1f km"),D*.001),458,Y-11,18,bHere?VeyUI::Deep:Paper,0,1);
        }
        const float Span=FMath::Min((W-640.f)/1.14f,H-214.f),CX=(W+490)*.5f,CY=H*.5f-12;
        const float Edge=Span*.57f,Radius=Span*.5f;
        Trim.Brush(CX-Edge*1.22f,CY-Radius*1.24f,Edge*2.44f,Radius*2.48f,VeyUI::Fade(VeyUI::Deep,.86f),-1,1);
        for(int I=-5;I<=5;++I)
        {
            const auto Grid=VeyUI::Fade(Gold,I?.10f:.35f);
            Line(CX-Edge,CY+I*Radius*.2f,CX+Edge,CY+I*Radius*.2f,Grid);
            Line(CX+I*Radius*.2f,CY-Radius,CX+I*Radius*.2f,CY+Radius,Grid);
        }
        Trim.Icon(3,CX+Edge-18,CY-Radius-5,112);
        Text(TEXT("LOCAL STREETS     /     427 m"),CX-Edge,CY-Radius-52,23,Gold,3);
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
        Jewel(CX,CY,13,Scarlet,true);
        Jewel(CX,CY,6,Chalk,true);
        const auto Dir=V(0,-29).GetRotated(R.Look.Yaw);
        Line(CX,CY,CX+Dir.X,CY+Dir.Y,Chalk,3);
        Ribbon(P->bPad?TEXT("D-pad    Select      A    Travel      B    Close"):TEXT("Up / Down    Select       E    Travel       J    Close"),H-59,20,Chalk);
        return;
    }
    if(R.HoldLift)
    {
        Rect(0,0,W,H,Soot);
        Trim.Art(0,0,0,W,H);
        Wash(0,0,W*.76f,H,VeyUI::Deep,.98f,.03f);
        const float X=Mid-607,Y=H*.5f;
        Trim.Brush(X-99,Y-258,421,69,Scarlet,-2,1);
        Text(TEXT("PASSENGER LIFT"),X,Y-241,26,Chalk,3);
        Wrap(R.Address(R.Home),X,Y-174,717,53,Chalk,2,1.08f);
        Trim.Brush(X-145,Y-36,858,196,Soot,-2);
        Text(FString::Printf(TEXT("%02d"),R.Pick+1),X,Y-54,148,Chalk,2);
        Text(FString::Printf(TEXT("OF   %02d"),R.Home.Floors),X+246,Y+34,40,Gold,3);
        // The teeth of the indicator track the actual number of floors in the building.
        const float Step=523.f/FMath::Max(1,R.Home.Floors-1);
        for(int I=0;I<R.Home.Floors;++I)
        {
            const float At=X+I*Step;
            if(I==R.Pick)
            {
                Line(At,Y+168,At,Y+209,Scarlet,6);
                Jewel(At,Y+160,6,Chalk,true);
            }
            else Line(At,Y+178,At,Y+((I+1)%5?188:201),Gold,2);
        }
        Ribbon(P->bPad?TEXT("D-pad    Floor      A    Ride      B    Cancel"):TEXT("Up / Down   Floor      PgUp / PgDn   Ten floors      E   Ride      Esc   Cancel"),H-85,21,Chalk);
        return;
    }
    Wash(0,0,W,211,Soot,.75,0,true);Wash(0,H-160,W,160,Soot,0,.8,true);
    if(P->SaveFlash>0 && !P->Marks.IsEmpty())Text(P->bSaveError?TEXT("Save failed"):TEXT("Saved"),W-48,H-56,17,Paper,0,1);
    const FLot* Door=R.Floor<0?R.Door():nullptr;
    Stamp(R.Floor<0?FString(Stops[Closest(R.Here)].Name):R.Under()?FString(TEXT("Eighteen cups")):R.Address(R.Home),
        R.Floor<0?FString::Printf(TEXT("GREATER VEY      /      %.2f %s     %.2f %s"),FMath::Abs(R.Here.X)/1000.,R.Here.X<0?TEXT("S"):TEXT("N"),
            FMath::Abs(R.Here.Y)/1000.,R.Here.Y<0?TEXT("W"):TEXT("E")):R.Room.Label,
        R.Floor<0?3:R.Under()?8:5);
    FString Prompt;
    if(Door && !R.Cab)Prompt=R.Address(*Door);
    if(R.NearExit())Prompt=R.Floor?TEXT("Ground floor"):TEXT("Exit to street");
    if(R.NearLift())Prompt=TEXT("Call lift");
    if(const auto* Meter=R.AtWell())
    {
        if(Meter->Age>=2.4)Prompt=TEXT("Test the pressure valve");
        Trim.Brush(-64,119,574,58,Soot,-.8f,1);
        Text(FString::Printf(TEXT("%s    /    %d of 9 lamps"),Meter->Age<.9?TEXT("Bleeding the line"):Meter->Age<2.4?TEXT("Restoring pressure"):TEXT("Well pressure"),Meter->Lit),
            45,134,19,Chalk);
    }
    bool bReading=false;
    auto ReportPanel=[&](const FString& Message)
    {
        bReading=true;
        Trim.Brush(Mid-704,H-344,1408,207,Soot,-.6f,1);
        Trim.Brush(Mid-669,H-331,1338,175,Soot,.4f);
        Trim.Brush(Mid-607,H-223,167,27,Scarlet,-5);
        Trim.Icon(0,Mid-515,H-245,116,1,-8);
        Wrap(Message,Mid-430,H-302,909,24,Chalk,2,1.18f);
    };
    if(R.AtGrate())Prompt=TEXT("Descend into the dry sewer");
#if !UE_BUILD_SHIPPING
    if(AshVisit() && R.AtWorks() && !R.NearExit() && !R.NearLift())Prompt=R.ReedPrompt();
    if(R.Floor==0 && R.Home.Arcade>=4 && R.Receipt>0.)ReportPanel(R.Report);
#endif
    if(R.Under())
    {
        int Count=0;
        for(int Level=101;Level<=104;Level++)Count+=int(R.Knows(Level));
        Trim.Brush(W-309,20,352,65,Soot,-1);
        Text(FString::Printf(TEXT("%d / 4     RECORDS"),Count),W-52,38,22,Gold,3,1);
        if(R.NearExit())Prompt=R.Floor==101?TEXT("Return to the street"):TEXT("Climb back up");
        if(R.NearLift())Prompt=R.Floor==104?TEXT("Take the ore cage to daylight"):TEXT("Descend");
        if(R.AtCache())Prompt=R.Floor==102 && R.CompleteCase()?TEXT("Check the ration ledger"):TEXT("Inspect the cache");
        if(R.Deliberate)
        {
            Rect(0,0,W,H,Soot);
            Trim.Art(1,0,0,W,H);
            const float X=Mid-242,Y=H*.5f;
            Trim.Brush(Mid-882,Y-305,1764,628,VeyUI::Fade(VeyUI::Deep,.86f),-2);
            Trim.Brush(Mid-755,Y+44,507,82,Scarlet,-9,1);
            Trim.Icon(0,Mid-491,Y-28,437,1,-11);
            Trim.Icon(8,Mid-373,Y+95,156,1,13);
            Text(TEXT("EIGHTEEN CUPS    /    RATION LEDGER"),X+3,Y-240,23,Gold,3);
            Text(TEXT("Who gets an address?"),X,Y-191,60,Chalk,2);
            Wrap(TEXT("The water office will pay the shelter directly if the names go into its book. Anyone with a warrant could then find the children. Leave the entry as a leaking pipe and the broker keeps taking a share."),X,Y-89,766,28,Chalk,2,1.22f);
            auto Decision=[&](float Top,const TCHAR* Binding,const TCHAR* Label)
            {
                Trim.Brush(X-81,Top-12,689,72,Soot,-.75f,1);
                Trim.Brush(X-21,Top-1,93,53,VeyUI::Paper,-4);
                Text(Binding,X+24,Top+7,28,VeyUI::Deep,3,.5f);
                Text(Label,X+89,Top+4,31,Chalk,2);
            };
            Decision(Y+116,P->bPad?TEXT("A"):TEXT("1"),TEXT("Register the families"));
            Decision(Y+192,P->bPad?TEXT("X"):TEXT("2"),TEXT("File a repair order"));
            return;
        }
        if(R.Receipt>0)ReportPanel(R.Report);
    }
    if(Prompt.Len())
    {
        const float Extent=Text(Prompt,0,0,26,Chalk,2,0,true)+91;
        const float LeftEdge=Mid-Extent*.5f;
        Trim.Brush(LeftEdge-Extent*.15f-32,H-141,Extent*1.3f+64,71,Soot,-.75f);
        Trim.Brush(LeftEdge-12,H-128,85,47,VeyUI::Paper,-4,1);
        Text(P->bPad?TEXT("A"):TEXT("E"),LeftEdge+30,H-120,24,VeyUI::Deep,3,.5f);
        Text(Prompt,LeftEdge+81,H-121,26,Chalk,2);
    }
    if(R.Cab)
    {
        Ribbon(FString::Printf(TEXT("%d km/h     /     %s"),int32(FMath::RoundToInt(FMath::Abs(R.Throttle)*3.6)),
            P->bPad?TEXT("Left stick   Drive      A   Brake      D-pad up   Park"):TEXT("WASD   Drive      Space   Brake      F   Park")),H-58,20,Chalk);
        return;
    }
    // Nothing in the middle of a quiet street. A ring comes up where something can be used, and the blade has its own mark.
    // Not in the test cameras; 4 is the third-person view, which aims like the first.
    if(!bReading && (P->RiggerView==0 || P->RiggerView==4))
    {
        VeySight::FInput Aim;
        Aim.Calm=!ViewHands::Player().Blade;
        Aim.Held=Aim.Calm?VeySight::EHeld::None:VeySight::EHeld::Blade;
        Aim.Use=Prompt.Len()>0 || P->StoppedWinder()>=0 || R.NearCopper() || R.NearBell() || R.NearPitch() || R.InReach()>=0;
        VeySight::Show(Canvas,PlayerOwner,Unit,Mid,H*.5f,Aim);
    }
#if !UE_BUILD_SHIPPING
    if(AshVisit() && R.Floor<0)
    {
        // Two lines need the full banner. A single line sits on a shorter one.
        const bool Shortcuts=!P->bPad && R.EchoLife<=0,Hears=R.ListeningPoint()>=0;
        if(Shortcuts && Hears)Trim.Brush(W-630,10,729,118,Soot,-1,1);
        else if(Shortcuts || Hears)Trim.Brush(W-500,16,599,62,Soot,-1,1);
        if(Shortcuts)Text(R.Claim==1?TEXT("Y    Take the claim to Nine Reeds"):R.Claim==2?TEXT("6    Return to Orr & Finch"):TEXT("6    Orr & Finch      Y    Nine Reeds      U    Tram hall"),W-45,Hears?77:36,17,Gold,0,1.);
        int Found=0;
        for(int J=0;J<5;J++)Found+=(R.Readings>>J)&1;
        if(R.EchoLife>0. && R.Receipt<=0.)ReportPanel(R.EchoText);
        if(Hears)
            Text(FString::Printf(TEXT("%s   /   Listen     %d of 5"),P->bPad?TEXT("LB"):TEXT("Q"),Found),W-45,35,19,Gold,0,1.);
    }
#endif
    if(R.Receipt<=0. && !bReading)
    {
        const int K=R.InReach();
        if(R.NoticeTime>0.)Ribbon(R.Notice,H-236,20,Chalk);
        if(P->StoppedWinder()>=0)Ribbon(P->bPad?TEXT("X    Wind the Dryhand"):TEXT("G    Wind the Dryhand"),H-181,19,Gold);
        else if(auto* D=R.NearCopper())Ribbon(FString::Printf(TEXT("%s    %s"),P->bPad?TEXT("X"):TEXT("G"),D->Flow?TEXT("Draw water"):TEXT("Check till")),H-181,19,Gold);
        else if(R.NearBell())Ribbon(P->bPad?TEXT("X    Wind the hoopoe"):TEXT("G    Wind the hoopoe"),H-181,19,Gold);
        else if(R.NearPitch() && R.Helper.Num()==2 && R.LooksAt(R.Helper[1],1.9))Ribbon(FString::Printf(TEXT("%s    Brine helper    /    %s valve        %s    Inspect"),
            P->bPad?TEXT("X"):TEXT("G"),R.BrineValve?TEXT("Shut"):TEXT("Open"),P->bPad?TEXT("D-pad right"):TEXT("R")),H-181,19,Gold);
        else if(const auto* Stall=R.NearPitch())Ribbon(FString::Printf(TEXT("%s    %s    /    Read docket    %d of 4"),P->bPad?TEXT("X"):TEXT("G"),*Stall->Title,R.Impressions()),H-181,19,Gold);
        else if(K>=0)Ribbon(FString::Printf(TEXT("%s    %s    /    %s"),P->bPad?TEXT("X"):TEXT("G"),R.Machine(K),
            R.Jobs[K].Priority?TEXT("In service"):TEXT("Request priority")),H-181,19,Gold);
        float HintY=R.AtWell()?185.f:131.f;
        auto Hint=[&](const FString& Caption,FLinearColor Color)
        {
            if(Caption.IsEmpty())return;
            const float Extent=Text(Caption,0,0,18,Color,0,0,true);
            Trim.Brush(-41,HintY-9,140+Extent*1.21f,43,Soot,-.75f,1);
            Text(Caption,44,HintY,18,Color);
            HintY+=38;
        };
        if(R.Guide>=0)Hint(R.Directions(),Gold);
        if(R.Guide>=0 || K>=0)Hint(P->bPad?TEXT("D-pad right    Inspect works"):TEXT("R    Inspect works"),Chalk);
        if((R.Floor<0 || R.Under()) && !R.AtWell())Hint(P->bPad?TEXT("D-pad down    Locate automata"):TEXT("K    Locate automata"),Chalk);
        if(R.NearestCicada())Hint(P->bPad?TEXT("RS    Cicada loupe"):TEXT("T    Cicada loupe"),Gold);
        if(R.NearestCicada())Hint(P->bPad?TEXT("View    Try the guns"):TEXT("V    Try the guns"),Gold);
    }
    if(P->NotifyTime>0 && P->Notification==TEXT("Call a steam cab from the road"))
        Ribbon(P->Notification,148,21,Gold);
    // M closes the wide city over the place that waits behind it.
    const FString Behind=P->bCity?TEXT("Six Wards"):TEXT("Auction hall");
    Ribbon((R.Floor<0?(P->bPad?TEXT("Y    Tram and streets        D-pad up   Cab       RS + Y    "):TEXT("J    Tram and streets        F    Steam cab        Shift    Run        M    ")):
        (P->bPad?TEXT("D-pad left    Street       RS + Y    "):TEXT("C    Street        M    ")))+Behind,H-53,18,Chalk);
}

void ATidePawn::BoroughTour()
{
#include "VeyRegion.inl"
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

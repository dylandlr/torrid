#include "Tide.h"
#include "Misc/Paths.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "UnrealClient.h"
#include "ProceduralMeshComponent.h"
#include "TideCinema.h"
#include "TideAudio.h"
#include "Camera/CameraComponent.h"
// Optional unattended run. Exercise the same choice, save and interaction paths with a separate slot.
void ATidePawn::SnapTest()
{
#if WITH_EDITOR && !UE_BUILD_SHIPPING
#include "VeyReview.inl"
#endif
#if !UE_BUILD_SHIPPING || WITH_EDITOR
    if(Shot==TEXT("Reel")) {ReelTick();return;}
#endif
    if(bShotDone)
    {
        if(Clock-InputTime>.45f && !FScreenshotRequest::IsScreenshotRequested()) FPlatformMisc::RequestExit(false);
        return;
    }
    if(Clock<.5) return;
#if !UE_BUILD_SHIPPING
    if(Shot==TEXT("SpatialAudio"))
    {
        if(Clock<InputTime)return;
        if(InputStep==0) bClean=Sound->VerifySpatial(Eye->GetComponentLocation());
        bClean &= Sound->MeasureSpatial(InputStep,Eye->GetComponentLocation(),Eye->GetRightVector());
        if(++InputStep<=5){InputTime=Clock+.86f;return;}
        UE_LOG(LogTemp,Display,TEXT("TORRID SPATIAL %s"),bClean?TEXT("PASS"):TEXT("FAIL"));
        bShotDone=true; InputTime=Clock;
        return;
    }
#endif
    if(Shot==TEXT("Frontages"))
    {
        if(Clock<InputTime || FScreenshotRequest::IsScreenshotRequested())return;
        if(!bCity) {Marks.Add(TEXT("clerk")); EnterCity(true); Talk(TEXT("")); bClean=true;}
        if(!bCity || Doorways.Num()!=18) {FPlatformMisc::RequestExit(false);return;}
        const int I=InputStep/2;
        if(I==18)
        {
            UE_LOG(LogTemp,Display,TEXT("TORRID FRONTAGES PASS 18"));
            FPlatformMisc::RequestExit(false);return;
        }
        if(InputStep%2==0)
        {
            FVector Door=Doorways[I];
            double Sign=FMath::Sign((Homes[I].At-Door).X);
            Position=Door+FVector(-Sign*553.,-FMath::Sign(Door.Y)*245.,17);
            View=(Door+FVector(Sign*38.,-FMath::Sign(Door.Y)*49.,79.)-Position).Rotation();
            InputTime=Clock+.86f;
        }
        else
        {
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Front%02d.png"),I),true,false);
            InputTime=Clock+.11f;
        }
        ++InputStep;return;
    }
#if WITH_EDITOR
    // Editor photographs follow real traffic, without changing the harbour clock.
    if(Shot==TEXT("PortCameras"))
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        if(!bCity)
        {
            Marks.Add(TEXT("clerk"));Ferry();Talk(TEXT(""));bClean=true;
            InputTime=Clock+1.8f;return;
        }
        if(!Islands() || InputStep>=7)
        {
            UE_LOG(LogTemp,Display,TEXT("TORRID PORT LENS %d"),InputStep);
            FPlatformMisc::RequestExit(false);return;
        }
        FVector AimAt;
        if(InputStep<4)
        {
            const bool Boat=InputStep>=2;
            const auto* CameraSubject=Shapes.FindRef(Boat?TEXT("WdsBoat0"):TEXT("WdsCab0")).Get();
            if(!CameraSubject){FPlatformMisc::RequestExit(false);return;}
            const FVector At=CameraSubject->GetRelativeLocation();
            const FVector Offset[]={{551,-357,155},{-570,-435,249},{473,403,242},{-633,460,371}};
            Position=At+Offset[InputStep];
            AimAt=At+FVector(0,0,Boat?99.:117.);
        }
        else
        {
            const FVector Points[]={{31700,23700,4780},{29800,22700,1810},{38800,27900,1240}};
            const FVector FocusPoints[]={{35000,24000,0},{35700,24000,-147},{36100,23800,257}};
            Position=Points[InputStep-4];AimAt=FocusPoints[InputStep-4];
        }
        View=(AimAt-Position).Rotation();
        if(Clock<InputTime)return;
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Port%02d.png"),InputStep),true,false);
        ++InputStep;InputTime=Clock+1.42f;return;
    }
#endif
    if(Shot==TEXT("BoroughTour")){BoroughTour();return;}
    if(Shot==TEXT("DriverTour")){DriverTour();return;}
    if(Shot==TEXT("CityTour")){CityTour();return;}
    if(Shot==TEXT("WaterTour")){WaterTour();return;}
    if(Shot==TEXT("UpperTour")){UpperTour();return;}
    if(Shot==TEXT("PortraitSeries"))
    {
        if(Clock<InputTime || FScreenshotRequest::IsScreenshotRequested())return;
        const int I=InputStep/2;
        if(I>=4+VeyResidents)
        {
            UE_LOG(LogTemp,Display,TEXT("TORRID PORTRAITS PASS 26"));
            FPlatformMisc::RequestExit(false);return;
        }
        if(InputStep%2==0)
        {
            Marks.Add(TEXT("clerk"));
            if(I<4)
            {
                const TCHAR* Lines[]={TEXT("iona"),TEXT("sef"),TEXT("mara"),TEXT("cis_refusal")};
                if(I==3) EnterVault(true); else SwitchArea(false);
                if(!People.IsValidIndex(I) || !People[I] || !Corneas.IsValidIndex(I) || !Corneas[I])
                {UE_LOG(LogTemp,Error,TEXT("TORRID PORTRAITS missing actor %d"),I);FPlatformMisc::RequestExit(false);return;}
                Position=People[I]->GetComponentTransform().TransformPosition(FVector(-164,13,160));
                Talk(Lines[I]);
            }
            else
            {
                if(!bCity) {EnterVault(false);EnterCity(true);}
                if(!bCity||Rounds.Num()!=VeyResidents){FPlatformMisc::RequestExit(false);return;}
                int J=I-4;
                auto Pose=SampleRound(J,RoundTimes[J]);
                Position=Pose.Base+FRotator(0,Pose.Yaw,0).Vector()*151.;
                Position.Z=167;
                View=(Pose.Base-Position).Rotation();
                Talk(FString::Printf(TEXT("neighbor%02d"),J));
            }
            bClean=false;
            InputTime=Clock+1.05f;
        }
        else
        {
            if(State!=EPage::Speak || !bFocusedPortrait || (I>=4 && TalkingCitizen!=I-4))
            {UE_LOG(LogTemp,Error,TEXT("TORRID PORTRAITS missing dialogue %d %s"),I,*Speaker);FPlatformMisc::RequestExit(false);return;}
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Portrait%02d.png"),I),true,false);
            InputTime=Clock+.15f;
        }
        ++InputStep;return;
    }
    if(Shot.StartsWith(TEXT("Ward")) || Shot==TEXT("Avenue") || Shot==TEXT("Infirmary") ||
       Shot==TEXT("StreetMap") || Shot==TEXT("Residents") || Shot==TEXT("CourtYard") || Shot==TEXT("Neighbor"))
    {
        if(InputStep==0)
        {
            Marks.Add(TEXT("rigger")); EnterCity(true);
            if(!bCity){UE_LOG(LogTemp,Error,TEXT("TORRID WARDS FAIL initialization"));FPlatformMisc::RequestExit(false);return;}
            Talk(TEXT(""));
            bClean=Shot!=TEXT("Wards");
            if(Shot==TEXT("Neighbor"))
            {
                bool Good=Stations.Num()==VeyLiftStart+Landings.Num();
                for(int i=0;i<VeyResidents && Good;i++)
                {
                    auto Id=Stations[19+i].Id;
                    Talk(Id);
                    Good=TalkingCitizen==i && Options.Num()>=3;
                    Act(0);
                    Good=Good && TalkingCitizen==i && State==EPage::Speak;
                    Act(Options.Num()-1);
                    Good=Good && TalkingCitizen<0 && State==EPage::Walk && Has(FString::Printf(TEXT("met%02d"),i));
                }
                UE_LOG(LogTemp,Display,TEXT("TORRID PEOPLE %s"),Good?TEXT("PASS"):TEXT("FAIL"));
                Position={31340,104,167};Talk(TEXT("neighbor13"));bClean=false;
            }
            if(Shot==TEXT("WardPeople") || Shot==TEXT("WardFollow"))
            {
                const bool OK=Rounds.Num()==VeyResidents && CheckRounds();
                UE_LOG(LogTemp,Display,TEXT("TORRID DUTIES %s"),OK?TEXT("PASS"):TEXT("FAIL"));
                PersonIndex=1;
                Marks.Add(TEXT("met13"));
                Marks.Add(TEXT("met05"));
                RoundTimes[1]=25;
                Page(EPage::Book);
                bDirectory=Shot==TEXT("WardPeople");
                bClean=false;
                TrackPerson();
                if(!bDirectory)Page(EPage::Walk);
            }
            if(Shot==TEXT("WardWork"))
            {
                RoundTimes[7]=44;
                Position={35548,1210,147};
                View=(FVector(35829,1280,124)-Position).Rotation();
            }
            if(Shot==TEXT("StreetMap"))
            {
                UE_LOG(LogTemp,Display,TEXT("TORRID PATHS %s 361 pairs"),CheckStreetPlans()?TEXT("PASS"):TEXT("FAIL"));
                Previous=EPage::Walk;Page(EPage::Book);
            }
            if(Shot==TEXT("Avenue")){Position={31690,128,159};View={8,-26,0};}
            if(Shot==TEXT("Residents")){Position={31160,145,148};View={2,50,0};}
            if(Shot==TEXT("CourtYard")){Position={38010,380,161};View={9,58,0};}
            if(Shot==TEXT("WardEast")){Position={34965,594,167};View={10,82,0};}
            if(Shot==TEXT("WardWest")){Position={35080,-510,167};View={9,-69,0};}
            if(Shot==TEXT("WardEntry")){Position={37000,-90,167};View={12,0,0};}
            if(Shot==TEXT("Infirmary") || Shot==TEXT("WardBook") || Shot==TEXT("WardDye") || Shot==TEXT("WardHall"))
            {
                int Index=Shot==TEXT("WardDye")?9:Shot==TEXT("WardHall")?17:0;
                auto Target=Homes[Index].At;
                Position=Doorways[Index]; Position.Z=160;
                Position+=(Target-Position).GetSafeNormal2D()*192;
                View=(Target-Position).Rotation();View.Pitch=1;
                if(Shot==TEXT("WardBook")){LookAtStation(Index);bClean=false;}
            }
            ++InputStep;
            UE_LOG(LogTemp,Display,TEXT("TORRID WARDS PASS houses=%d walls=%d lights=%d"),Homes.Num(),Walls.Num(),StreetLights.Num());
            return;
        }
        if(Age>2.4f)
        {
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/(Shot+TEXT(".png")),true,false);
            bShotDone=true; InputTime=Clock;
        }
        return;
    }
    if(Shot==TEXT("Bell")) {BellTest();return;}
    if(Shot==TEXT("Festival"))
    {
        const TCHAR* Titles[]={TEXT("City"),TEXT("Freeze"),TEXT("Ferry"),TEXT("Horse"),TEXT("Herald"),TEXT("Descent"),TEXT("Heart"),TEXT("Storm"),TEXT("White"),TEXT("River"),TEXT("Soundings"),TEXT("Kitchens"),TEXT("Childhood"),TEXT("Roots"),TEXT("Watch")};
        if(Cinema->IsPlaying() && Clock-InputTime<15) return;
        if(InputStep>0 && Clock-InputTime<7.8f)
            UE_LOG(LogTemp,Error,TEXT("TORRID FESTIVAL FAIL early stop %d"),InputStep);
        if(InputStep<UE_ARRAY_COUNT(Titles))
        {
            bFilm=Cinema->Play(Titles[InputStep++]);
            FilmTime=0;InputTime=Clock;
            if(!bFilm) UE_LOG(LogTemp,Error,TEXT("TORRID FESTIVAL FAIL loading %d"),InputStep);
            return;
        }
        bFilm=false;
        UE_LOG(LogTemp,Display,TEXT("TORRID FESTIVAL complete %d"),InputStep);
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots/Festival.png"),true,false);
        bShotDone=true;InputTime=Clock;
        return;
    }
    if(Shot==TEXT("Album") || Shot==TEXT("Finder"))
    {
        if(Clock<InputTime) return;
        if(InputStep<8)
        {
            int Id=InputStep/2;
            if(InputStep%2==0)
            {
                Marks.Add(TEXT("rigger"));
                if(Id==0) {SwitchArea(false);Position={-1260,0,167};View=FRotator(13,0,0);}
                if(Id==1) {EnterMarket(true);View=FRotator(18,-1,0);}
                if(Id==2) {EnterVault(true);View=FRotator(10,0,0);}
                if(Id==3) {Marks.Add(TEXT("seen"));SwitchArea(true);Position={3900,1580,787};View=FRotator(-18,90,0);}
                Talk(TEXT(""));
                bCamera=true;
                InputTime=Clock+.94f;
            }
            else
            {
                Expose();
                InputTime=Clock+.32f;
            }
            ++InputStep;
            return;
        }
        if(InputStep==8)
        {
            Checkpoint();Resume();
            Page(EPage::Album);
            bool Good=PrintCount()==4 && Has(TEXT("stay"));
            for(int i=3;i>=0;i--) { OpenPlate(i); Good&=Print!=nullptr; }
            UE_LOG(LogTemp,Display,TEXT("TORRID ALBUM %s count=%d"),Good?TEXT("PASS"):TEXT("FAIL"),PrintCount());
            if(Shot==TEXT("Finder")) Back();
            ++InputStep;
            return;
        }
    }
    if((Shot==TEXT("Archive")||Shot==TEXT("Letter")) && State==EPage::Title)
    {
        Marks.Add(TEXT("clerk"));
        Marks.Add(TEXT("qregister"));
        Marks.Add(TEXT("clinic"));
        if(Shot==TEXT("Archive"))
        {
            for(const auto& Pair:Story->GetObjectField(TEXT("nodes"))->Values)
                if(Pair.Value->AsObject()->HasField(TEXT("ending")))
                {
                    Node=Pair.Key;
                    Ending=Pair.Value->AsObject()->GetStringField(TEXT("ending"));
                    ArchiveEnding();
                }
            Ending.Reset();
            Page(EPage::Files);Act(3);
            UE_LOG(LogTemp,Display,TEXT("TORRID ARCHIVE %s"),Memories.Num()==12 && EndCount==7?TEXT("PASS"):TEXT("FAIL"));
        }
        else {Marks.Add(TEXT("qclosed"));Marks.Add(TEXT("seen"));Talk(TEXT("white"));}
        return;
    }
    if(Shot==TEXT("Settings") && State==EPage::Title) { Act(2);return; }
    if(Shot==TEXT("Files") && State==EPage::Title)
    {
        const TCHAR* SampleTrades[]={TEXT("clerk"),TEXT("rigger"),TEXT("medic")};
        for(int i=0;i<3;i++)
        {
            OpenProfile(i);
            Marks.Reset();Marks.Add(SampleTrades[i]);Talk(TEXT(""));Checkpoint();
        }
        bool Good=true;
        for(int i=2;i>=0;i--) {OpenProfile(i);Resume();Good&=Has(SampleTrades[i]) && Marks.Num()==1;}
        UE_LOG(LogTemp,Display,TEXT("TORRID FILES %s"),Good?TEXT("PASS"):TEXT("FAIL"));
        Page(EPage::Title);Act(2);return;
    }
    if(Shot!=TEXT("Title") && State==EPage::Title)
    {
        Act(0);
        if(Shot!=TEXT("Origin") && Shot!=TEXT("Movie"))
        {
            Act(0); Act(0);
            if(Shot==TEXT("Iona") || Shot==TEXT("End") || Shot==TEXT("Lens") || Shot==TEXT("Book"))
            {
                Position=FVector(-978,-250,167);
                LookAtStation(0);
                if(Shot!=TEXT("Iona"))
                {
                    Act(0); Act(0); Act(0);
                    Position=FVector(237,551,167);
                    LookAtStation(6); Act(0);
                    if(Shot!=TEXT("Lens"))
                    {
                        Act(0); Act(1);
                        if(Shot==TEXT("Book")) {Previous=EPage::Walk;Page(EPage::Book);}
                        else
                        {
                            Position=FVector(-310,0,167);
                            LookAtStation(7); Act(1); Act(0); Act(0);
                            if(State==EPage::End)
                            {
                                FString Expected=Ending;
                                Resume();
                                Act(0);
                                UE_LOG(LogTemp,Display,TEXT("TORRID RESTORE %s"),Ending==Expected?TEXT("PASS"):TEXT("FAIL"));
                            }
                        }
                    }
                }
            }
            if(Shot==TEXT("Mercy"))
            {
                LookAtStation(0); Act(0); Act(0); Act(0);
                LookAtStation(6); Act(0); Act(0); Act(2);
                if(bDeck)
                {
                    LookAtStation(0); Act(0); Act(0);
                    LookAtStation(1); Act(0); Act(0);
                    LookAtStation(2); Act(1); Act(2); Act(0);
                    Checkpoint();
                    Resume();
                    UE_LOG(LogTemp,Display,TEXT("TORRID DECK %s"),bDeck && Has(TEXT("mercy"))?TEXT("PASS"):TEXT("FAIL"));
                    SwitchArea(false); Talk(TEXT(""));
                    LookAtStation(7); Act(0); Act(0);
                }
            }
            if(Shot==TEXT("Deck"))
            {
                Marks.Add(TEXT("seen"));
                Talk(TEXT("@deck"));
                Checkpoint();
                Resume();
            }
            if(Shot==TEXT("Quay")||Shot==TEXT("Market")||Shot==TEXT("Copper")||Shot==TEXT("Airship")||Shot==TEXT("Alarm")||Shot==TEXT("QuayBook")||Shot==TEXT("Heron"))
            {
                LookAtStation(9); Act(0);
                // The quay heron on its orbit above the east bank, framed from the lower quay.
                if(Shot==TEXT("Heron")) { Position=FVector(-33500,827,520); View=FRotator(62,0,0); bClean=true;}
                if(Shot==TEXT("Market")) { Position=FVector(-35980,-702,167); View=FRotator(11,6,0); bClean=true;}
                if(Shot==TEXT("Airship")) {Position=FVector(-34730,682,167); View=FRotator(18,-9,0);bClean=true;}
                if(Shot==TEXT("QuayBook")) { Previous=EPage::Walk;Page(EPage::Book); }
                if(Shot==TEXT("Alarm"))
                {
                    Position=FVector(-33343,883,547);View=FRotator(7,17,0);
                    for(int i=0;i<90 && Alert<=0;i++)
                    {
                        FVector2D From(-33350,883),To(-33325,883);
                        MarketMove(.05f,From,To,false);
                    }
                    LookAtStation(4);
                    UE_LOG(LogTemp,Display,TEXT("TORRID ALARM %s"),Alert>0 && State==EPage::Walk?TEXT("PASS"):TEXT("FAIL"));
                }
                if(Shot==TEXT("Copper"))
                {
                    LookAtStation(1); Act(0); Act(1);
                    LookAtStation(1); Act(1); Act(0);
                    LookAtStation(7); Act(0); Act(1);
                    LookAtStation(2); Act(0); Act(1);
                    LookAtStation(3); Act(1); Act(0); Act(0);
                    LookAtStation(4); Act(0); Act(1);
                    LookAtStation(5); Act(0); Act(1); Act(0); Act(0); Act(0); Act(0);
                    Checkpoint();Resume();
                    bool Good=bMarket && Has(TEXT("qclosed")) && Has(TEXT("qregister")) && Has(TEXT("warrant")) && Has(TEXT("heronsleep")) && Funds()==0;
                    LookAtStation(0);Act(0);
                    UE_LOG(LogTemp,Display,TEXT("TORRID COPPER %s"),Good && !bMarket?TEXT("PASS"):TEXT("FAIL"));
                    Previous=EPage::Walk;Page(EPage::Book);
                }
            }
            if(Shot==TEXT("Character")) {EnterVault(true); Position=FVector(1130,26,-6633); LookAtStation(7);}
            if(Shot==TEXT("Mara")) { Position=FVector(-595,615,162); View=FRotator(-1,53,0); bClean=true; }
            if(Shot==TEXT("Sef")) { Position=FVector(-287,-663,180); View=FRotator(-2,-53,0); bClean=true; }
            if(Shot==TEXT("KeeperFace")) {EnterVault(true); Position=FVector(1240,41,-6575); View=FRotator(0,-11,0); bClean=true;}
            if(Shot==TEXT("Actor")) { Position=FVector(-975,-350,165); View=FRotator(-5,-18,0); bClean=true; }
            if(Shot==TEXT("Vault") || Shot==TEXT("Sanctum") || Shot==TEXT("Crossing") || Shot==TEXT("Gate") || Shot==TEXT("Pool") || Shot==TEXT("VaultBook") || Shot==TEXT("VaultEnd"))
            {
                LookAtStation(8); Act(0);
                if(Shot==TEXT("Gate")) { Position=FVector(-1560,1170,-6633); View=FRotator(5,3,0); }
                if(Shot==TEXT("VaultBook")) { Previous=EPage::Walk;Page(EPage::Book); }
                if(Shot==TEXT("Pool")) { Position=FVector(-1300,0,-6633); View=FRotator(12,0,0); }
                if(Shot==TEXT("Crossing") || Shot==TEXT("Sanctum") || Shot==TEXT("VaultEnd"))
                {
                    LookAtStation(3); Act(0); Act(1);
                    LookAtStation(1); Act(0); Act(0);
                    LookAtStation(2); Act(0); Act(0);
                    LookAtStation(4); Act(2);
                    LookAtStation(5); Act(1);
                    LookAtStation(6); Act(0); Act(0);
                    Position=FVector(-943,20,-6633); View=FRotator(12,-1,0);
                    Checkpoint();Resume();
                    UE_LOG(LogTemp,Display,TEXT("TORRID SPAN %s"),bVault && Has(TEXT("span")) && Has(TEXT("westopen")) && Has(TEXT("eastopen"))?TEXT("PASS"):TEXT("FAIL"));
                    if(Shot!=TEXT("Crossing"))
                    {
                        Position=FVector(1070,26,-6633); View=FRotator(11,-4,0);
                    }
                    if(Shot==TEXT("VaultEnd"))
                    {
                        LookAtStation(7);Act(3);Act(0);Act(0);Act(1);
                        LookAtStation(0);Act(0);
                        LookAtStation(0);Act(0);Act(0);Act(0);
                        LookAtStation(6);Act(0);Act(0);Act(1);
                        LookAtStation(7);
                        for(int j=0;j<Answers.Num();j++) if(Answers[j]->GetStringField(TEXT("to"))==TEXT("plant")) {Act(j);break;}
                        Act(0);
                        UE_LOG(LogTemp,Display,TEXT("TORRID ROOTS %s"),!bVault && Has(TEXT("roots")) && State==EPage::End?TEXT("PASS"):TEXT("FAIL"));
                    }
                }
                bClean=Shot!=TEXT("Vault");
            }
            if(Shot==TEXT("Seed")) {Marks.Add(TEXT("seed"));Previous=EPage::Walk;Page(EPage::Book);bInventory=true;}
            if(Shot==TEXT("Gallery")) { Position=FVector(-544,665,167); View=FRotator(12,-41,0); }
            if(Shot==TEXT("Vista")) { Position=FVector(571,-215,167); View=FRotator(3,-35,0); }
            if(Shot==TEXT("Pump")) { Position=FVector(-274,705,167); View=FRotator(-4,16,0); }
            if(Shot==TEXT("Detail")) { Position=FVector(-561,66,167); View=FRotator(23,-6,0); }
            bClean=bClean||Shot==TEXT("Gallery")||Shot==TEXT("Detail")||Shot==TEXT("Vista")||Shot==TEXT("Pump");
        }
        return;
    }
    if(Age>4 && Clock>5)
    {
        UE_LOG(LogTemp,Display,TEXT("TORRID TEST %s state=%d node=%s flags=%d ending=%s"),*Shot,int(State),*Node,Marks.Num(),*Ending);
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/(Shot+TEXT(".png")),true,false);
        bShotDone=true;
        InputTime=Clock;
    }
}

void ATidePawn::TestInput(APlayerController* PC)
{
    if(bShotDone)
    {
        if(Clock-InputTime>1.55f) FPlatformMisc::RequestExit(false);
        return;
    }
    if(Clock<.8f || Clock<InputTime) return;
    auto Key=[PC](FKey Press,bool On)
    {
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(Press,On?IE_Pressed:IE_Released,On?1.f:0.f));
    };
    const FKey Events[]={EKeys::Enter,EKeys::Right,EKeys::Enter,EKeys::Enter,EKeys::W,EKeys::R,
        EKeys::J,EKeys::Gamepad_FaceButton_Left,EKeys::Gamepad_FaceButton_Right,EKeys::F9,EKeys::J};
    const int Step=InputStep/2;
    if(Step>=UE_ARRAY_COUNT(Events))
    {
        bool Good=State==EPage::Book && Has(TEXT("rigger")) && Position.X>-1260 && Aim==TEXT("quay") && !bInventory && !bSaveError;
        UE_LOG(LogTemp,Display,TEXT("TORRID PLAY %s state=%d position=%.1f aim=%s"),Good?TEXT("PASS"):TEXT("FAIL"),int(State),Position.X,*Aim);
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots/Play.png"),true,false);
        bShotDone=true; InputTime=Clock;
        return;
    }
    bool Press=InputStep%2==0;
    if(Press) UE_LOG(LogTemp,Display,TEXT("TORRID INPUT %d state=%d node=%s inventory=%d x=%.2f"),Step,int(State),*Node,bInventory,Position.X);
    Key(Events[Step],Press);
    InputTime=Clock+(Step==4 && Press?.65f:.15f);
    InputStep++;
}

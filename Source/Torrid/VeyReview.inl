// UI verification tour. The regular pawn and HUD perform the same work as in play.
// This file is included inside SnapTest() in an unattended editor -game session.
if(Shot==TEXT("VeyReview") || Shot==TEXT("VeyRegion"))
{
    FString Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir());
    FPaths::NormalizeDirectoryName(Folder);
    if(!FApp::IsUnattended() || !FPaths::GetCleanFilename(FPaths::GetPath(Folder)).StartsWith(TEXT("TorridQA-")))
    {
        UE_LOG(LogTemp,Error,TEXT("VEY UI requires -Unattended and an isolated TorridQA- UserDir"));
        FPlatformMisc::RequestExit(false);return;
    }
    if(Shot==TEXT("VeyRegion")){BoroughTour();return;}
    if(FScreenshotRequest::IsScreenshotRequested())return;
    if(Clock<1.5f)return;
    static const TCHAR* const Screens[]={
        TEXT("Title.png"),
        TEXT("EmptyFiles.png"),
        TEXT("Files.png"),
        TEXT("Continue.png"),
        TEXT("SaveUnavailable.png"),
        TEXT("Settings.png"),
        TEXT("Pad.png"),
        TEXT("Confirm.png"),
        TEXT("Opening.png"),
        TEXT("OriginClerk.png"),
        TEXT("OriginRigger.png"),
        TEXT("OriginMedic.png"),
        TEXT("Intro.png"),
        TEXT("Walk.png"),
        TEXT("Saved.png"),
        TEXT("SaveFailed.png"),
        TEXT("Pause.png"),
        TEXT("Listen.png"),
        TEXT("Prompt.png"),
        TEXT("Iona.png"),
        TEXT("Lens.png"),
        TEXT("Book.png"),
        TEXT("BookLeaf.png"),
        TEXT("Inventory.png"),
        TEXT("Seed.png"),
        TEXT("Spent.png"),
        TEXT("FinderNear.png"),
        TEXT("Finder.png"),
        TEXT("Album.png"),
        TEXT("AlbumUnfound.png"),
        TEXT("Deck.png"),
        TEXT("DeckBook.png"),
        TEXT("Vault.png"),
        TEXT("VaultBook.png"),
        TEXT("Market.png"),
        TEXT("Crouch.png"),
        TEXT("Threat.png"),
        TEXT("Alarm.png"),
        TEXT("MarketBook.png"),
        TEXT("Wards.png"),
        TEXT("StreetMap.png"),
        TEXT("Residents.png"),
        TEXT("Follow.png"),
        TEXT("Postcard.png"),
        TEXT("Loft.png"),
        TEXT("LoftFound.png"),
        TEXT("Bridge.png"),
        TEXT("Workshop.png"),
        TEXT("Port.png"),
        TEXT("Chart0.png"),
        TEXT("Chart1.png"),
        TEXT("Chart2.png"),
        TEXT("Chart3.png"),
        TEXT("Shop.png"),
        TEXT("Cab.png"),
        TEXT("CabInside.png"),
        TEXT("Boat.png"),
        TEXT("BoatInside.png"),
        TEXT("Bell.png"),
        TEXT("Still.png"),
        TEXT("BellPause.png"),
        TEXT("Defeat.png"),
        TEXT("Victory.png"),
        TEXT("ArchiveEmpty.png"),
        TEXT("Archive.png"),
        TEXT("End.png"),
        TEXT("EndingView.png"),
        TEXT("Letter.png"),
    };
    constexpr int32 Delay=12;
    const int32 Which=InputStep/Delay;
    const int32 Phase=InputStep%Delay;
    if(Which>=int32(UE_ARRAY_COUNT(Screens)))
    {
        UE_LOG(LogTemp,Display,TEXT("VEY UI main sequence complete"));
        FPlatformMisc::RequestExit(false);return;
    }
    if(Phase==0)
    {
        bShotDone=false;
        auto ShowState=[&]()->bool
        {
            switch(Which)
            {
        case 0: // Title
        {
            bCanResume=false;Page(EPage::Title);
            return true;
        }
        case 1: // EmptyFiles
        {
            Page(EPage::Files);
            return Options.Num()==5;
        }
        case 2: // Files
        {
            const TCHAR* Trades[]={TEXT("clerk"),TEXT("rigger"),TEXT("medic")};
            for(int32 K=0;K<3;++K){OpenProfile(K);Marks.Reset();Marks.Add(Trades[K]);Talk(TEXT(""));Checkpoint();}
            OpenProfile(0);bCanResume=true;Page(EPage::Files);
            return Options.Num()==5;
        }
        case 3: // Continue
        {
            Page(EPage::Title);
            return Options.Num()==6;
        }
        case 4: // SaveUnavailable
        {
            bSaveError=true;
            return State==EPage::Title;
        }
        case 5: // Settings
        {
            bSaveError=false;Previous=EPage::Title;Page(EPage::Settings);Select(1);
            return true;
        }
        case 6: // Pad
        {
            bPad=true;Select(5);
            return State==EPage::Settings;
        }
        case 7: // Confirm
        {
            bPad=false;Page(EPage::Confirm);
            return true;
        }
        case 8: // Opening
        {
            Act(1);bFilm=Cinema->Play(TEXT("City"));FilmTime=1.25f;
            return bFilm;
        }
        case 9: // OriginClerk
        {
            Cinema->Stop();bFilm=false;Page(EPage::Speak);Select(0);
            return Node==TEXT("origin") && Options.Num()==3;
        }
        case 10: // OriginRigger
        {
            Select(1);
            return true;
        }
        case 11: // OriginMedic
        {
            bPad=true;Select(2);
            return true;
        }
        case 12: // Intro
        {
            bPad=false;Act(0);
            return State==EPage::Speak;
        }
        case 13: // Walk
        {
            Act(0);Tip=9;NotifyTime=0;SaveFlash=0;Focus=INDEX_NONE;
            return State==EPage::Walk;
        }
        case 14: // Saved
        {
            Checkpoint();SaveFlash=2.f;
            return !bSaveError;
        }
        case 15: // SaveFailed
        {
            bSaveError=true;SaveFlash=2.f;
            return State==EPage::Walk;
        }
        case 16: // Pause
        {
            bSaveError=false;SaveFlash=0;Page(EPage::Pause);
            return true;
        }
        case 17: // Listen
        {
            Page(EPage::Walk);Echo=1;Tip=0;
            return true;
        }
        case 18: // Prompt
        {
            Echo=0;Tip=8;Position=FVector(-978,-250,167);Focus=0;View=(Stations[0].At-Position).Rotation();
            return true;
        }
        case 19: // Iona
        {
            LookAtStation(0);
            return State==EPage::Speak;
        }
        case 20: // Lens
        {
            Act(0);Act(0);Act(0);Position=FVector(237,551,167);LookAtStation(6);Act(0);
            return State==EPage::Vision;
        }
        case 21: // Book
        {
            Act(0);Act(1);Previous=EPage::Walk;Page(EPage::Book);
            return true;
        }
        case 22: // BookLeaf
        {
            Leaf=1;
            return Notes.Num()>4;
        }
        case 23: // Inventory
        {
            bInventory=true;
            return true;
        }
        case 24: // Seed
        {
            Marks.Add(TEXT("seed"));
            return true;
        }
        case 25: // Spent
        {
            Marks.Remove(TEXT("seed"));Marks.Add(TEXT("gift"));Marks.Add(TEXT("shelter"));
            return true;
        }
        case 26: // FinderNear
        {
            Marks.Remove(TEXT("gift"));Marks.Remove(TEXT("shelter"));Page(EPage::Walk);bInventory=false;Position={-1260,0,167};View=FRotator(1,25,0);bCamera=true;
            return !Framed();
        }
        case 27: // Finder
        {
            View=FRotator(13,0,0);
            return Framed();
        }
        case 28: // Album
        {
            Expose();
            return Has(TEXT("plate_clock"));
        }
        case 29: // AlbumUnfound
        {
            OpenPlate(1);
            return Print==nullptr;
        }
        case 30: // Deck
        {
            SwitchArea(true);Talk(TEXT(""));NotifyTime=0;SaveFlash=0;Tip=8;
            return true;
        }
        case 31: // DeckBook
        {
            Page(EPage::Book);
            return bDeck;
        }
        case 32: // Vault
        {
            SwitchArea(false);EnterVault(true);Talk(TEXT(""));Tip=8;NotifyTime=0;SaveFlash=0;
            return true;
        }
        case 33: // VaultBook
        {
            Page(EPage::Book);
            return bVault;
        }
        case 34: // Market
        {
            SwitchArea(false);EnterMarket(true);Talk(TEXT(""));Tip=8;SaveFlash=0;NotifyTime=0;
            return bMarket;
        }
        case 35: // Crouch
        {
            Position=FVector(-33343,883,547);View=FRotator(7,17,0);Vigil=1;Quiet=1;Attention=.45f;Alert=0;
            return true;
        }
        case 36: // Threat
        {
            Quiet=0;Attention=.64f;
            return bMarket;
        }
        case 37: // Alarm
        {
            Alert=4;Quiet=0;Attention=.45f;
            return true;
        }
        case 38: // MarketBook
        {
            Alert=0;Vigil=0;Page(EPage::Book);
            return true;
        }
        case 39: // Wards
        {
            // With -LateWards, come by way of Greater Vey, so that these screens show the Six Wards loaded after it.
            if(FParse::Param(FCommandLine::Get(),TEXT("LateWards")))
            {
                SwitchArea(false);EnterRegion();
                UE_LOG(LogTemp,Display,TEXT("VEY UI Greater Vey first %d, Six Wards loaded there %d"),int(Region.IsValid()),int(bCityBuilt));
                if(!Region || bCityBuilt)return false;
                LeaveRegion();
            }
            SwitchArea(false);EnterCity(true);Talk(TEXT(""));Tip=8;SaveFlash=0;NotifyTime=0;
            return bCity && Uppers.Num()>=26;
        }
        case 40: // StreetMap
        {
            Page(EPage::Book);
            return true;
        }
        case 41: // Residents
        {
            bDirectory=true;PersonIndex=2;
            return true;
        }
        case 42: // Follow
        {
            TrackPerson();Page(EPage::Book);bDirectory=true;
            return true;
        }
        case 43: // Postcard
        {
            Page(EPage::Walk);bCamera=true;
            return true;
        }
        case 44: // Loft
        {
            bCamera=false;UseHouseLift(Uppers[0].Id.Mid(4));Page(EPage::Book);
            return Upstairs();
        }
        case 45: // LoftFound
        {
            Marks.Add(Uppers[0].Proof());
            return true;
        }
        case 46: // Bridge
        {
            UseHouseLift(Uppers[19].Id.Mid(4));Page(EPage::Book);
            return OnBridge();
        }
        case 47: // Workshop
        {
            for(int32 I=0;I<19;++I)if(Uppers[I].Home==6){UseHouseLift(Uppers[I].Id.Mid(4));break;} Page(EPage::Book);
            return WorkshopTrial()!=0;
        }
        case 48: // Port
        {
            Ferry();Tip=8;SaveFlash=0;NotifyTime=0;
            return Islands();
        }
        case 49: // Chart0
        {
            Page(EPage::Book);ChartPage=0;ChartCursor=1;
            return Islands();
        }
        case 50: // Chart1
        {
            Page(EPage::Book);ChartPage=1;ChartCursor=4;
            return Islands();
        }
        case 51: // Chart2
        {
            Page(EPage::Book);ChartPage=2;ChartCursor=2;
            return Islands();
        }
        case 52: // Chart3
        {
            Page(EPage::Book);ChartPage=3;ChartCursor=0;
            return Islands();
        }
        case 53: // Shop
        {
            UseHouseLift(Uppers[ShopStart].Id.Mid(4));Page(EPage::Book);
            return HarbourRoom();
        }
        case 54: // Cab
        {
            Ferry();Page(EPage::Walk);Position=Pier(0)+FVector(0,0,167);Board(0);for(int32 I=0;I<80;++I)Pilot(1.f/60,1,0,false);SaveFlash=0;
            return Driving();
        }
        case 55: // CabInside
        {
            bBonnet=!bBonnet;bPad=true;
            return Driving();
        }
        case 56: // Boat
        {
            bPad=false;Park();Position=Pier(0)+FVector(0,0,167);Board(6);for(int32 I=0;I<210;++I)Pilot(1.f/60,1,0,false);SaveFlash=0;
            return Sailing();
        }
        case 57: // BoatInside
        {
            bBonnet=!bBonnet;
            return Sailing();
        }
        case 58: // Bell
        {
            Park();SwitchArea(false);Marks.Reset();Page(EPage::Title);StartBell(true);for(int32 I=0;I<35;++I)BellStep(.033f,0,false);
            return Bell.Active;
        }
        case 59: // Still
        {
            BellStep(.03f,5,false);
            return Bell.Freeze>0;
        }
        case 60: // BellPause
        {
            Bell.Paused=true;
            return true;
        }
        case 61: // Defeat
        {
            Bell.Paused=false;for(int32 I=0;I<2700&&!Bell.Result;++I)BellStep(.025f,0,false);
            return Bell.Result<0;
        }
        case 62: // Victory
        {
            StartBell(false);for(int32 I=0;I<2000&&!Bell.Result;++I){for(auto& Enemy:Bell.Moths)if(Enemy.Health>0){View=(Enemy.At-Position).Rotation();break;} BellStep(.033f,1,true);}
            return Bell.Result>0;
        }
        case 63: // ArchiveEmpty
        {
            LeaveBell();Page(EPage::Archive);
            return true;
        }
        case 64: // Archive
        {
            // Only the named archive test may populate the isolated test collection.
            TGuardValue<FString> ArchiveTest(Shot,FString(TEXT("Archive")));
            for(const auto& Pair:Story->GetObjectField(TEXT("nodes"))->Values)
            {
                if(!Pair.Value->AsObject()->HasField(TEXT("ending")))continue;
                Node=Pair.Key;
                Ending=Pair.Value->AsObject()->GetStringField(TEXT("ending"));
                ArchiveEnding();
            }
            Ending.Reset();Page(EPage::Archive);
            return Memories.Num()==12 && EndCount==7;
        }
        case 65: // End
        {
            Marks.Reset();Marks.Add(TEXT("clerk"));Talk(TEXT("white"));Age=3.4f;
            return State==EPage::End;
        }
        case 66: // EndingView
        {
            Age=.45f;
            return State==EPage::End;
        }
        case 67: // Letter
        {
            Marks.Add(TEXT("qregister"));Marks.Add(TEXT("clinic"));Marks.Add(TEXT("qclosed"));Marks.Add(TEXT("seen"));Talk(TEXT("white"));Age=3.4f;
            return State==EPage::End;
        }
            default:return false;
            }
        };
        if(!ShowState())
        {
            UE_LOG(LogTemp,Error,TEXT("VEY UI unavailable %s, state=%d node=%s"),Screens[Which],int(State),*Node);
            InputStep+=Delay;return;
        }
        InputTime=Clock;
    }
    if(Phase>0 && Which==8)
    {
        FilmTime=1.5f;
        if(!Cinema->GetFrame() && Clock-InputTime<6)return;
        if(!Cinema->GetFrame()){UE_LOG(LogTemp,Error,TEXT("VEY UI film missing"));InputStep=(Which+1)*Delay;return;}
    }
    if(Which==28 && Phase==2)
    {
        Page(EPage::Album);OpenPlate(0);
        if(!Print)UE_LOG(LogTemp,Error,TEXT("VEY UI plate missing"));
    }
    if(Phase==Delay-1)
    {
        if(Clock-InputTime<.52f)return;
        bShotDone=bCamera;
        if(bCamera)Shutter=0;
        UE_LOG(LogTemp,Display,TEXT("VEY UI capture %s, state=%d node=%s"),Screens[Which],int(State),*Node);
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/Screens[Which],true,false);
    }
    ++InputStep;
    return;
}

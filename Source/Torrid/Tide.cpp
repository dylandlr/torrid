#include "Tide.h"
#include "ThirdPersonView.h"
#include "Misc/Paths.h"
#include "TideAudio.h"
#include "TidePhysics.h"
#include "TideCinema.h"
#include "Camera/CameraComponent.h"
#include "Engine/Texture2D.h"
#include "ProceduralMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "ImageUtils.h"
#include "GameFramework/PlayerInput.h"
#include "Misc/ScopeExit.h"
#include "Misc/ConfigCacheIni.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"

ATideMode::ATideMode()
{
    DefaultPawnClass=ATidePawn::StaticClass();
    HUDClass=ATideHUD::StaticClass();
}

ATidePawn::ATidePawn()
{
    PrimaryActorTick.bCanEverTick=true;
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("Exchange"));
    Eye=CreateDefaultSubobject<UCameraComponent>(TEXT("FirstPerson"));
    Eye->SetupAttachment(RootComponent);
    Eye->bUsePawnControlRotation=false;
    Cinema=CreateDefaultSubobject<UTideCinema>(TEXT("Lantern"));
    Sound=CreateDefaultSubobject<UTideAudio>(TEXT("Acoustics"));
    Physics=CreateDefaultSubobject<UTidePhysics>(TEXT("Mechanics"));
}

void ATidePawn::BeginPlay()
{
    Super::BeginPlay();
    Stations={
        {TEXT("iona"),TEXT("Iona   /   Auction horn"),{-800,-300,142},82},
        {TEXT("sef"),TEXT("Sef   /   Canal horn"),{-300,-800,142},82},
        {TEXT("mara"),TEXT("Mara   /   Ward horn"),{-600,800,142},82},
        {TEXT("ledger"),TEXT("Passenger ledger"),{400,-600,113},100},
        {TEXT("pump"),TEXT("Basin pump"),{0,800,128},94},
        {TEXT("bell"),TEXT("Ferry bell"),{700,0,150},87},
        {TEXT("lens"),TEXT("Observatory lens"),{400,600,146},100},
        {TEXT("orrery"),TEXT("The orrery"),{0,0,258},233},
        {TEXT("lift"),TEXT("Cistern lift"),{-1100,-800,145},182},
        {TEXT("quay"),TEXT("Market lift"),{-1200,800,145},187}
    };
    Exchange=Stations;
    FString Json;
    if(!FFileHelper::LoadFileToString(Json,*(FPaths::ProjectContentDir()/TEXT("Story/story.json")))||
       !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Story))
    {
        UE_LOG(LogTemp,Error,TEXT("Story data unreadable"));
        return;
    }
    MergeStory(TEXT("undercroft"));
    MergeStory(TEXT("quay"));
    MergeStory(TEXT("wards"));
    MergeStory(TEXT("neighbors"));
    MergeStory(TEXT("upstairs"));
    MergeStory(TEXT("waterfront"));
    MergeStory(TEXT("shops"));
    bTest=FParse::Value(FCommandLine::Get(),TEXT("TideTest="),Shot);
    if(bTest) for(TCHAR Letter:Shot) if(!FChar::IsAlnum(Letter)) {bTest=false;break;}
    if(bTest) Slot=TEXT("Torrid_Automation");
#if !UE_BUILD_SHIPPING
    if(!bTest && FParse::Value(FCommandLine::Get(),TEXT("TideJourney="),Journey))
    {
        // These tests exercise the normal save paths. Require a disposable, redirected Saved directory.
        FString Sandbox=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir());
        FPaths::NormalizeDirectoryName(Sandbox);
        if(!FApp::IsUnattended() || !FPaths::GetCleanFilename(FPaths::GetPath(Sandbox)).StartsWith(TEXT("TorridQA-")))
        {
            UE_LOG(LogTemp,Error,TEXT("TORRID JOURNEY FAIL requires isolated UserDir"));
            Journey.Reset();
            FPlatformMisc::RequestExit(false);
            return;
        }
    }
#endif
    Voices=FImageUtils::ImportFileAsTexture2D(FPaths::ProjectContentDir()/TEXT("Story/Voices.png"));
    Origins=FImageUtils::ImportFileAsTexture2D(FPaths::ProjectContentDir()/TEXT("Story/Origins.png"));
    KeeperIcon=FImageUtils::ImportFileAsTexture2D(FPaths::ProjectContentDir()/TEXT("Story/Keeper.png"));
    HorseIcon=FImageUtils::ImportFileAsTexture2D(FPaths::ProjectContentDir()/TEXT("Story/Horse.png"));
    SeedIcon=FImageUtils::ImportFileAsTexture2D(FPaths::ProjectContentDir()/TEXT("Story/Seed.png"));
    InitCourt();
    InitVault();
    InitMarket();
    InitCity();
    ReadPreferences();
    Sound->StartScore();
    int32 File=0;
    if(!bTest) GConfig->GetInt(TEXT("Torrid.Preferences"),TEXT("Profile"),File,GGameUserSettingsIni);
    OpenProfile(File);
    Page(EPage::Title);
    if(!bTest && FParse::Param(FCommandLine::Get(),TEXT("WideCity")))
    {
        Page(EPage::Walk);
        EnterRegion();
    }
    // The game starts on foot in Greater Vey. The title page stays behind the pause menu, and still comes first for
    // a file that can't be read (a new start would replace it) and for the drivers that press its buttons.
    else if(!bTest && !bSaveError && (Journey.IsEmpty() || Journey.StartsWith(TEXT("Streets"))) &&
        !FParse::Param(FCommandLine::Get(),TEXT("PlaySpeed")))
        SpawnInStreets(!bCanResume);
    Animate(.1f);
    UE_LOG(LogTemp,Display,TEXT("TORRID READY %d scenes, portraits=%d"), Story->GetObjectField(TEXT("nodes"))->Values.Num(),Voices!=nullptr);
}

FString ATidePawn::ProfileName(int32 Index) const
{
    FString Base=bTest?TEXT("Torrid_Automation"):TEXT("Torrid_LastRain");
    return Index==0?Base:Base+FString::FromInt(Index+1);
}

void ATidePawn::OpenProfile(int32 Index)
{
    Profile=FMath::Clamp(Index,0,2);
    Slot=ProfileName(Profile);
    LastChoice=nullptr;
    bSaveError=false;
    bCanResume=(!bTest || Shot==TEXT("Files")) && HasSave();
    if(bCanResume && !UsableSave(Cast<UTideSlot>(UGameplayStatics::LoadGameFromSlot(Slot,0))))
    {
        bCanResume=false;
        bSaveError=true;
    }
    if(!bTest)
    {
        GConfig->SetInt(TEXT("Torrid.Preferences"),TEXT("Profile"),Profile,GGameUserSettingsIni);
        GConfig->Flush(false,GGameUserSettingsIni);
    }
}

bool ATidePawn::HasSave() const
{
    return UGameplayStatics::DoesSaveGameExist(Slot,0);
}

bool ATidePawn::UsableSave(const UTideSlot* Save) const
{
    return Save && Save->Version==TEXT("Rain1") && !Save->Marks.IsEmpty() &&
        !Save->Position.ContainsNaN() && !Save->View.ContainsNaN() &&
        FMath::IsFinite(Save->Vigilance) && FMath::IsFinite(Save->HeronAlert) &&
        (Save->Dialogue.IsEmpty() || Story->GetObjectField(TEXT("nodes"))->HasField(Save->Dialogue));
}

void ATidePawn::Checkpoint()
{
    if(Marks.IsEmpty() || State==EPage::End || !Ending.IsEmpty()) return;
    auto* Save=CastChecked<UTideSlot>(UGameplayStatics::CreateSaveGameObject(UTideSlot::StaticClass()));
    SaveRegion(Save);
    Save->Marks=Marks;
    Save->Route=Trail;
    Save->RoundTimes=RoundTimes;
    Save->HarbourClock=HarbourClock;
    Save->Vehicle=Vehicle;
    Save->Embarked=Embarked;
    Save->ChartTarget=IslandGoal;
    Save->Investigation=Investigation;
    Save->FloorKey=Upstairs()?Uppers[FloorIndex].Id:FString();
    Save->Errand=Errand;
    Save->FollowCitizen=FollowCitizen;
    Save->Position=Position;
    Save->Vigilance=bMarket?Attention:0;
    Save->HeronAlert=bMarket?Alert:0;
    Save->View=View;
    Save->Dialogue=TalkingCitizen<0 && (State==EPage::Speak||State==EPage::Vision)?Node:FString();
    LastChoice=Save;
    bSaveError=!UGameplayStatics::SaveGameToSlot(Save,Slot,0);
    if(!bSaveError) bCanResume=true;
    SaveFlash=2;
}

void ATidePawn::Resume()
{
    auto* Save=Cast<UTideSlot>(UGameplayStatics::LoadGameFromSlot(Slot,0));
    if(!UsableSave(Save))
    {
        bCanResume=false;
        bSaveError=true;
        Page(EPage::Title);
        return;
    }
    LastChoice=Save;
    Restore(Save);
}

// Straight onto the street at Kettle Mile, or back to where this file left off in Greater Vey.
// A file saved anywhere else keeps everything it has earned, but its player starts on the street as well.
void ATidePawn::SpawnInStreets(bool NewStory)
{
    if(NewStory)
    {
        SwitchArea(false);
        Marks.Reset();
        // Nobody is asked for a trade any more. Oakum is a canal rigger, and a story needs one to be saved.
        Marks.Add(TEXT("rigger"));
        HarbourClock=0;Investigation=INDEX_NONE;IslandGoal=0;
        ResetRounds();
        Trail=0; Tip=0; Wheel=0; Lift=0; Focus=INDEX_NONE; Storm=0;
        // Where M leads to later: the entrance of the auction hall.
        Position=FVector(-1300,0,167); View=FRotator(11,0,0);
        Momentum=FVector2D::ZeroVector;
        Sound->SetFinale(false);
        Talk(TEXT(""));
    }
    else
    {
        auto* Save=Cast<UTideSlot>(UGameplayStatics::LoadGameFromSlot(Slot,0));
        if(!UsableSave(Save)){bCanResume=false;bSaveError=true;Page(EPage::Title);return;}
        Save->Dialogue.Reset();
        if(!Save->InBorough)
        {
            // Only this copy in memory changes. The file stays as it is until the next save.
            const FVector& At=Save->Position;
            if(At.X>2500 || At.X<-18000 || At.Z<-3000)
            {
                Save->Position=FVector(-1300,0,167);Save->View=FRotator(11,0,0);
            }
            Save->FloorKey.Reset();
            Save->Vehicle=INDEX_NONE;Save->Vigilance=Save->HeronAlert=0;
        }
        Restore(Save);
        if(State==EPage::Title)return; // the saved place is unavailable, and the page says so
    }
    if(!Region)EnterRegion();
    if(!Region)
    {
        UE_LOG(LogTemp,Error,TEXT("TORRID SPAWN Greater Vey is unavailable"));
        Page(EPage::Title);return;
    }
    Dawn=1.4f;
    if(NewStory)Checkpoint();
    UE_LOG(LogTemp,Display,TEXT("TORRID SPAWN streets new=%d marks=%d"),int(NewStory),Marks.Num());
}

void ATidePawn::Restore(const UTideSlot* Save)
{
    Marks=Save->Marks;
    ResetRounds(Save);
    HarbourClock=FMath::IsFinite(Save->HarbourClock)?FMath::Clamp(Save->HarbourClock,0.f,360.f):0.f;
    Investigation=Ties.IsValidIndex(Save->Investigation)?Save->Investigation:INDEX_NONE;
    Trail=FMath::Clamp(Save->Route,0,4);
    if(Save->Position.X>20000) EnterCity(true);
    else if(Save->Position.X<-18000) EnterMarket(true);
    else if(Save->Position.Z<-3000) EnterVault(true);
    else SwitchArea(Save->Position.X>2500);
    if(Save->Position.X>20000 && !bCity){ bSaveError=true; Page(EPage::Title);return; }
    if(bMarket) { Attention=Save->Vigilance; Alert=Save->HeronAlert; }
    if(bCity && !Save->FloorKey.IsEmpty())
    {
        UseHouseLift(Save->FloorKey.Mid(4),true);
        if(!Upstairs()){bSaveError=true;Page(EPage::Title);return;}
    }
    Position=Save->Position;
    View=Save->View;
    // Suppress the lift's arrival banner after restoring a save in another district.
    if(Islands())NotifyTime=0;
    if(Islands() || HarbourRoom())IslandGoal=FMath::Clamp(Save->ChartTarget,0,45);
    if(Islands() && Save->Vehicle>=0 && Save->Vehicle<9)
    {
        Vehicle=Save->Vehicle;
        Embarked=FMath::Clamp(Save->Embarked,0,5);
        if(!RouteClear(Position,View.Yaw,false))Board(Vehicle);
        else ShowFleet();
    }
    Ending.Reset();
    Momentum=FVector2D::ZeroVector;
    Wheel=Has(TEXT("primed"))?1:0;
    Lift=Has(TEXT("seen"))?1:0;
    Sound->SetFinale(false);
    Talk(Save->Dialogue);
    if(Save->InBorough && State==EPage::Walk)EnterRegion(Save);
}

void ATidePawn::SwitchArea(bool ToDeck)
{
    ClearFloor();
    bCity=false;
    bMarket=false;
    bVault=false;
    bDeck=ToDeck;
    Sound->SetLocation(ToDeck?1:0);
    Focus=INDEX_NONE;
    Tip=9;
    Echo=0;
    Momentum=FVector2D::ZeroVector;
    if(bDeck)
    {
        Stations={
            {TEXT("pail"),TEXT("Lunch pail"),{3680,600,710},71},
            {TEXT("coat"),TEXT("Soaked coat"),{4120,1300,722},95},
            {TEXT("tiller"),TEXT("Brass tiller"),{3900,1800,770},91}
        };
        Lift=1;
        Position=FVector(3900,340,787);
        View=FRotator(-4,90,0);
    }
    else
    {
        Stations=Exchange;
        Position=FVector(240,550,167);
        View=FRotator(4,-122,0);
    }
}

bool ATidePawn::Allowed(const FTideRow& Row) const
{
    const TArray<TSharedPtr<FJsonValue>>* Gates;
    if(Row->TryGetArrayField(TEXT("need"),Gates))
        for(auto& Gate:*Gates) if(!Has(Gate->AsString())) return false;
    if(Row->TryGetArrayField(TEXT("block"),Gates))
        for(auto& Gate:*Gates) if(Has(Gate->AsString())) return false;
    return true;
}

void ATidePawn::Refresh()
{
    Notes.Reset();
    Advice.Reset();
    for(auto& R:Story->GetArrayField(TEXT("journal")))
        if(Allowed(R->AsObject())) Notes.Add(R->AsObject()->GetStringField(TEXT("text")));
    if(PrintCount()>0)
        Notes.Add(PrintCount()==4?TEXT("Four views of Vey  /  I can read the contract now. A brass horse can buy a stay of sale."):
            FString::Printf(TEXT("Four views of Vey  /  %d of 4 photographs taken. Open the camera and enter the album to study the clues."),PrintCount()));
    if(bCity) {StreetJournal();return;}
    if(bMarket) { MarketJournal(); return; }
    if(bVault) { VaultJournal(); return; }
    if(!Has(TEXT("qclosed"))) Notes.Add(TEXT("Small Change  /  The southeast lift leads to the quay. A dyer is accused of drawing extra water."));
    if(!Has(TEXT("seed")) && !Has(TEXT("shelter")))
        Notes.Add(TEXT("A Pear in Winter  /  Use the brass lift in the southwest corner to reach the Keeper's cistern."));
    if(bDeck)
    {
        Aim=!Has(TEXT("crumbs"))?TEXT("pail"):!Has(TEXT("lining"))?TEXT("coat"):TEXT("tiller");
        Task=Has(TEXT("mercy"))?TEXT("The course is set. Use Tab or View to return to Vey."):
            Aim==TEXT("tiller")?TEXT("Find the way home at the brass tiller."):TEXT("Search the ferry for traces of your childhood.");
        if(Has(TEXT("mercy"))) Aim.Reset();
        return;
    }
    Notes.Add(WardCount()==6?TEXT("The Empty Seat  /  Hessa gave up a day of pay each week to let a child ride without papers."):
        TEXT("The Empty Seat  /  Take the city lift with C or D-pad left. Look for blue zeros in the six wards."));
    Notes.Add(Has(TEXT("ninth"))?TEXT("The Ninth Bell  /  I broke the swarm. The pump is primed. My bell seal grants extra charge on a replay."):
        TEXT("The Ninth Bell  /  Use V or D-pad up in the Exchange to repel the clock moths and prime the basin pump."));
    if(ShowTrail()) return;
    Trail=0;
    for(auto& R:Story->GetArrayField(TEXT("objectives")))
        if(Allowed(R->AsObject()))
        {
            Task=R->AsObject()->GetStringField(TEXT("text"));
            Aim=R->AsObject()->GetStringField(TEXT("target"));
            break;
        }
}

bool ATidePawn::IsMouseMenu() const
{
    return State!=EPage::Walk;
}

void ATidePawn::Page(EPage Next)
{
    if(Next==EPage::Title && Region)LeaveRegion();
    if(Next!=EPage::Walk) bCamera=false;
    if(Next!=EPage::Album) Print=nullptr;
    State=Next;
    if(Next!=EPage::Book)bDirectory=false;
    Age=0;
    Selected=0; Hover=INDEX_NONE;
    Options.Reset();
    ChoiceBounds.Reset();
    Echo=0;
    bGuide=false;
    const bool bTalking = State==EPage::Speak || State==EPage::Vision;
    Sound->SetQuiet(bTalking || State==EPage::Settings || State==EPage::Book || State==EPage::Pause, bTalking);
    if(auto* PC=Cast<APlayerController>(GetController()))
    {
        PC->SetShowMouseCursor(IsMouseMenu() && !bTest);
        if(IsMouseMenu() && !bTest)
        {
            FInputModeGameAndUI Mode;
            Mode.SetHideCursorDuringCapture(false);
            Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
            PC->SetInputMode(Mode);
        }
        else PC->SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
    }
    switch(State)
    {
    case EPage::Title:
        if(bDeck||bVault||bMarket||bCity) SwitchArea(false);
        bInventory=false;
        Sound->SetLocation(0);
        bClean=false;
        if(bCanResume) Options.Add(TEXT("Continue"));
        Options.Add(TEXT("New story")); Options.Add(FString::Printf(TEXT("Story files   ·   %d"),Profile+1)); Options.Add(TEXT("Settings")); Options.Add(TEXT("Gun practice")); Options.Add(TEXT("Quit"));
        break;
    case EPage::Archive:
        ArchiveRows();
        break;
    case EPage::Files:
        for(int i=0;i<3;i++)
        {
            const FString Name=ProfileName(i);
            FString Desc=TEXT("Empty");
            if(UGameplayStatics::DoesSaveGameExist(Name,0))
            {
                Desc=TEXT("Unavailable");
                if(auto* File=Cast<UTideSlot>(UGameplayStatics::LoadGameFromSlot(Name,0)); UsableSave(File))
                {
                    Desc=File->Marks.Contains(TEXT("clerk"))?TEXT("City clerk"):File->Marks.Contains(TEXT("medic"))?TEXT("Ward medic"):TEXT("Canal rigger");
                    Desc+=TEXT("     /     ");
                    Desc+=File->InBorough?TEXT("Greater Vey"):File->FloorKey.StartsWith(TEXT("loft99_"))?TEXT("Six Islands"):File->Position.X>20000?TEXT("Six Wards"):File->Position.X<-18000?TEXT("Dry Quay"):File->Position.Z<-3000?TEXT("Undercroft"):File->Position.X>2500?TEXT("Little Mercy"):TEXT("Exchange");
                }
            }
            Options.Add(Desc+(i==Profile?TEXT("     ·     Active"):TEXT("")));
        }
        Options.Add(TEXT("Collected endings"));
        Options.Add(TEXT("Back"));
        Selected=Profile;
        break;
    case EPage::Settings:
        PreferenceRows();break;
    case EPage::Pause:
        Options={TEXT("Resume"),TEXT("Field journal"),TEXT("Settings"),TEXT("Save and return to title"),TEXT("Save and quit")};
        break;
    case EPage::Confirm:
        Options={TEXT("Keep my story"),TEXT("Begin again")}; break;
    case EPage::Speak:
        for(auto& R:Answers) Options.Add(R->GetStringField(TEXT("label")));
        break;
    case EPage::Vision:
        Options.Add(TEXT("Look closer")); break;
    case EPage::End:
        Options={TEXT("Return to the last decision"),TEXT("Return to title")}; break;
    case EPage::Book:
        Leaf=0; bInventory=false;
        break;
    default: break;
    }
}

void ATidePawn::Talk(const FString& Id)
{
    if(Id.StartsWith(TEXT("@port"))){HarbourAction(Id);return;}
    if(Id.StartsWith(TEXT("@room"))){UseHouseLift(Id.Mid(5));return;}
    if(Id==TEXT("@market")||Id==TEXT("@court"))
    {
        if(Id==TEXT("@market") && (Streets.IsEmpty()||!Shapes.Contains(TEXT("Quay"))))
        {
            Talk(TEXT(""));Notification=TEXT("Market district unavailable");NotifyTime=4;return;
        }
        bool First=!Has(TEXT("market")) && Id==TEXT("@market");
        Marks.Add(TEXT("market"));
        EnterMarket(Id==TEXT("@market"));
        Sound->Cue(TEXT("Lift"));
        Talk(TEXT(""));
        if(First) PlayFilms(TEXT("Herald"));
        return;
    }
    if(Id==TEXT("@down")||Id==TEXT("@up"))
    {
        bool First=!Has(TEXT("below")) && Id==TEXT("@down");
        bool Descend=Id==TEXT("@down");
        Marks.Add(TEXT("below"));
        EnterVault(Descend);
        Sound->Cue(TEXT("Lift"));
        Talk(TEXT(""));
        if(First) PlayFilms(TEXT("Descent"));
        return;
    }
    if(Id==TEXT("@deck"))
    {
        SwitchArea(true);
        Sound->Cue(TEXT("Reveal"));
        Talk(TEXT(""));
        return;
    }
    if(Id==TEXT("cis_tiles") || Id==TEXT("cis_span")) Marks.Add(TEXT("mosaic"));
    if(Id.EndsWith(TEXT("_slip"))) {Water=1; Sound->Cue(TEXT("BellMiss"));}
    TalkingCitizen=bCity && (Id.StartsWith(TEXT("neighbor")) || Id.StartsWith(TEXT("dockhand")))?FCString::Atoi(*Id.Mid(8,2)):INDEX_NONE;
    Node=Id;
    Refresh();
    if(Node.IsEmpty())
    {
        Page(EPage::Walk);
        return;
    }
    const auto& Row=Story->GetObjectField(TEXT("nodes"))->GetObjectField(Node);
    Speaker=Row->GetStringField(TEXT("speaker"));
    Body=Row->GetStringField(TEXT("text"));
    Answers.Reset();
    Ending.Reset();
    Row->TryGetStringField(TEXT("ending"),Ending);
    for(auto& R:Row->GetArrayField(TEXT("choices")))
        if(Allowed(R->AsObject())) Answers.Add(R->AsObject());
    if(Node==TEXT("orrery") && Has(TEXT("seed")) && Has(TEXT("seen")) && Has(TEXT("warrant")))
    {
        auto Grow=MakeShared<FJsonObject>();
        Grow->SetStringField(TEXT("label"),TEXT("Give the whole storm to the roots."));
        Grow->SetStringField(TEXT("to"),TEXT("plant"));
        Answers.Insert(Grow,FMath::Max(0,Answers.Num()-1));
        if(Answers.Num()>5) Answers.Pop();
    }
    if(!Ending.IsEmpty())
    {
        ArchiveEnding();
        Page(EPage::End);
        Sound->SetFinale(true,!Has(TEXT("watch")) && !Has(TEXT("rewind")));
        Sound->Cue(TEXT("End"));
        FString Film=Node.Replace(TEXT("_fare"),TEXT(""));
        Film[0]=FChar::ToUpper(Film[0]);
        PlayFilms(TEXT("Storm"),Film);
    }
    else
    {
        Page(EPage::Speak);
        Sound->Cue(TEXT("VO_")+Node);
    }
}

void ATidePawn::Choose(int32 Index)
{
    if(!Answers.IsValidIndex(Index)) return;
    const int BeforeDistricts=bCity?WardCount():0;
    auto Choice=Answers[Index];
    auto Target=Choice->GetStringField(TEXT("to"));
    const TArray<TSharedPtr<FJsonValue>>* Rewards;
    bool bSee=false, bOpen=false;
    if(Node==TEXT("bell") && Target==TEXT("wrong"))
        Sound->Cue(Index==1?TEXT("BellMiss"):TEXT("BellThree"));
    if(Choice->TryGetArrayField(TEXT("set"),Rewards))
    {
        for(auto& V:*Rewards)
        {
            FString NewMark=V->AsString();
            if(VaultAction(NewMark)) continue;
            if(bCity && NewMark.StartsWith(TEXT("case")))HouseMark(NewMark);
            if(Has(NewMark)) continue;
            if(NewMark==TEXT("span")) bOpen=true;
            Marks.Add(NewMark);
            if(Islands() || HarbourRoom())HarbourChoice(NewMark);
            if(Islands() && NewMark.StartsWith(TEXT("island")))
            {
                if(Signatures()>=3){Marks.Add(TEXT("islandvote")); IslandGoal=2;}
                else for(int K=0;K<6;K++)if(K!=2 && !Has(FString::Printf(TEXT("island%d"),K))){IslandGoal=K;break;}
            }
            if(bCity && !NewMark.StartsWith(TEXT("case")))HouseMark(NewMark);
            MarketAction(NewMark);
            if(Target==TEXT("cis_shelter_yes")) continue;
            if(NewMark==TEXT("seen")) {bSee=true;Sound->Cue(TEXT("Reveal"));}
            else if(NewMark==TEXT("answered")) Sound->Cue(TEXT("BellCall"));
            else if(NewMark==TEXT("mercy")) Sound->Cue(TEXT("Chime"));
            else if(NewMark==TEXT("primed")) Sound->Cue(TEXT("Gate"));
            else if(NewMark==TEXT("warrant") || NewMark==TEXT("gift")) Sound->Cue(TEXT("Pulse"));
        }
    }
    if(Node==TEXT("books") || Node==TEXT("ropes") || Node==TEXT("sheets")) Tip=17;
    Talk(Target);
    if(Target==TEXT("cis_shelter_yes")) Sound->Cue(TEXT("KeeperBell"));
    if(bCity && WardCount()>BeforeDistricts)
    {
        Sound->Cue(TEXT("Find")); NotifyTime=6;
        Notification=WardCount()==6?TEXT("The Empty Seat   /   Read your journal"):FString::Printf(TEXT("Blue zero    %d of 6 wards"),WardCount());
        Record=INDEX_NONE; StreetJournal();
    }
    if(bSee) { Page(EPage::Vision); PlayFilms(TEXT("Ferry")); }
    if(bOpen) PlayFilms(TEXT("Heart"));
    Checkpoint();
}

void ATidePawn::Act(int32 Index)
{
    if(!Options.IsValidIndex(Index)) return;
    Sound->Cue(TEXT("Select"));
    if(State==EPage::Archive) { WatchMemory(Index);return; }
    if(State==EPage::Files && Index==3) {Page(EPage::Archive);return;}
    if(State==EPage::Files) { if(Index<3) OpenProfile(Index); Page(EPage::Title);return; }
    if(State==EPage::Settings) { Tune(Index,1);return; }
    if(State==EPage::Speak) { Choose(Index); return; }
    if(State==EPage::Vision) { Page(EPage::Speak); return; }
    if(State==EPage::End)
    {
        if(Index==0) { if(LastChoice) Restore(LastChoice); else Resume(); }
        else { Sound->SetFinale(false); Page(EPage::Title); }
        return;
    }
    if(State==EPage::Pause)
    {
        if(Index==0) Page(EPage::Walk);
        if(Index==1) { Previous=State; Page(EPage::Book); }
        if(Index==2) { Previous=State;Page(EPage::Settings); return; }
        if(Index>=3)
        {
            Checkpoint();
            if(bSaveError) return;
            if(Index==3) Page(EPage::Title);
            else UKismetSystemLibrary::QuitGame(this,Cast<APlayerController>(Controller),EQuitPreference::Quit,false);
        }
        return;
    }
    if(State==EPage::Title)
    {
        if(bCanResume && Index==0) { Resume(); return; }
        if(Index==Options.Num()-4) {Page(EPage::Files);return;}
        if(Index==Options.Num()-2) 
        {
            // Guns are tried out in the city streets. -Court gives the old practice in the square.
            if(bTest || !Journey.IsEmpty() || FParse::Param(FCommandLine::Get(),TEXT("Court")) || !StartGuns())StartBell(true);
            return;
        }
        if(Index==Options.Num()-3) {Previous=State;Page(EPage::Settings);return;}
        if(Index==Options.Num()-1) { UKismetSystemLibrary::QuitGame(this,Cast<APlayerController>(Controller),EQuitPreference::Quit,false); return; }
        if(bCanResume || (!bTest && HasSave())) { Page(EPage::Confirm); return; }
    }
    if(State==EPage::Confirm && Index==0) { Page(EPage::Title); return; }
    if((State==EPage::Title || State==EPage::Confirm) && !bTest) { SpawnInStreets(true); return; }
    // The picture tests still walk through the auction story from its first line.
    if(State==EPage::Title || State==EPage::Confirm)
    {
        SwitchArea(false);
        Marks.Reset();
        HarbourClock=0;Investigation=INDEX_NONE;IslandGoal=0;
        ResetRounds();
        Trail=0; Tip=0; Wheel=0; Lift=0; Focus=INDEX_NONE; Storm=0;
        Position=FVector(-1300,0,167); View=FRotator(11,0,0);
        Momentum=FVector2D::ZeroVector;
        Sound->SetFinale(false);
        Talk(Story->GetStringField(TEXT("start")));
        PlayFilms(TEXT("City"),TEXT("Freeze"));
    }
}

void ATidePawn::Back()
{
    Sound->Cue(TEXT("Select"));
    if(State==EPage::Album) {Page(EPage::Walk);bCamera=true;}
    else if(State==EPage::Settings) { Page(Previous); Selected=Previous==EPage::Pause?2:Options.Num()-3; }
    else if(State==EPage::Pause) Page(EPage::Walk);
    else if(State==EPage::Walk) Page(EPage::Pause);
    else if(State==EPage::Archive) { Page(EPage::Files);Selected=3; }
    else if(State==EPage::Confirm || State==EPage::Files) Page(EPage::Title);
    else if(State==EPage::Book) Page(Previous);
    else if(State==EPage::Vision) Page(EPage::Speak);
    else if(State==EPage::Speak)
    {
        if(Marks.IsEmpty()) Page(EPage::Title);
        else { Talk(TEXT("")); Checkpoint(); }
    }
}

void ATidePawn::Select(int32 Index)
{
    if(Options.IsValidIndex(Index)) Selected=Index;
}

void ATidePawn::LookAtStation(int32 Index)
{
    if(!Stations.IsValidIndex(Index)) return;
    auto& S=Stations[Index];
    if(bCity && S.Id==TEXT("exitCity")){EnterCity(false);Talk(TEXT(""));Checkpoint();return;}
    if(S.Id==TEXT("watch_box") && !ApproachArchive()) return;
    Focus=Index;
    View=(S.At-Position).Rotation();
    if(!bCity && !bMarket && !bVault && !bDeck && Index<3 && People.IsValidIndex(Index))
        View=(People[Index]->GetComponentLocation()+FVector(0,0,148)-Position).Rotation();
    Momentum=FVector2D::ZeroVector;
    Sound->Cue(TEXT("Select"));
    Talk(S.Id);
    Checkpoint();
}

void ATidePawn::MoveInCourt(float Dt)
{
    auto* PC=CastChecked<APlayerController>(GetController());
    auto Key=[&](FKey K){return PC->IsInputKeyDown(K)?1.f:0.f;};
    float MX=0,MY=0;
    if(PC->PlayerInput)
    {
        MX=PC->PlayerInput->GetRawKeyValue(EKeys::MouseX);
        MY=PC->PlayerInput->GetRawKeyValue(EKeys::MouseY);
    }
    bool bListen=Key(EKeys::Q)>0 || Key(EKeys::Gamepad_LeftShoulder)>0;
    bSneak=Key(EKeys::LeftControl)>0 || Key(EKeys::Gamepad_LeftThumbstick)>0;
    Quiet=FMath::FInterpTo(Quiet,bSneak?1.f:0.f,Dt,9);
    if(bListen && Echo<.03f) Sound->Cue(TEXT("Pulse"));
    Echo=FMath::FInterpTo(Echo,bListen?1.f:0.f,Dt,8);
    float Scale=(.135f-.055f*Echo)*(.5f+.25f*Prefs[0]);
    float PadX=PC->GetInputAnalogKeyState(EKeys::Gamepad_RightX), PadY=PC->GetInputAnalogKeyState(EKeys::Gamepad_RightY);
    if(FMath::Abs(PadX)>.18f) MX+=Dt*1170*PadX*FMath::Abs(PadX);
    if(FMath::Abs(PadY)>.18f) MY+=Dt*865*PadY*FMath::Abs(PadY);
    View.Yaw=FRotator::NormalizeAxis(View.Yaw+MX*Scale+96*Dt*(Key(EKeys::Right)-Key(EKeys::Left)));
    View.Pitch=FMath::Clamp(View.Pitch+(Prefs[2]?-MY:MY)*Scale+74*Dt*(Key(EKeys::Up)-Key(EKeys::Down)),-76.,78.);
    FVector2D Dir(Key(EKeys::W)-Key(EKeys::S),Key(EKeys::D)-Key(EKeys::A));
    FVector2D Stick(PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftY),PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX));
    if(Stick.Size()>.2) Dir+=Stick;
    Dir=Dir.GetClampedToMaxSize(1.).GetRotated(View.Yaw);
    double MoveSpeed=(Islands() && Has(TEXT("stock6"))?1.13:1.)*(Key(EKeys::LeftShift)>0||Key(EKeys::Gamepad_RightShoulder)>0?505.:288.)*(1.-.5*Echo)*(1.-.6*Quiet);
    Momentum=FMath::Vector2DInterpTo(Momentum,Dir*MoveSpeed,Dt,12);
    FVector2D Start(Position.X,Position.Y),Next=Start+Momentum*Dt;
    auto Avoid=[&](FVector2D Center,double Radius)
    {
        FVector2D Delta=Next-Center;
        if(Delta.SizeSquared()<Radius*Radius) Next=Center+Delta.GetSafeNormal()*Radius;
    };
    if(!bCity) for(auto& S:Stations) Avoid(FVector2D(S.At),S.Radius);
    if(Bell.Active)Position=FVector(Next,167);
    else if(bCity){ Next=StreetMove(Start,Next); Position=FVector(Next,EyeLevel()); }
    else if(bMarket) MarketMove(Dt,Start,Next,bListen);
    else if(bVault)
    {
        Next=VaultMove(Start,Next);
        Position=FVector(Next,-6633);
    }
    else if(bDeck)
    {
        Avoid(FVector2D(3900,800),66);
        Avoid(FVector2D(3900,1480),66);
        Next.X=FMath::Clamp(Next.X,3640.,4160.);
        Next.Y=FMath::Clamp(Next.Y,280.,1920.);
        Position=FVector(Next,787);
    }
    else
    {
    if(People.Num()>=3)
        for(int n=0;n<3;n++) Avoid(FVector2D(People[n]->GetComponentLocation()),78);
    for(int Side:{-1,1})
    {
        for(int X:{-1175,-475}) Avoid(FVector2D(X,347*Side),71);
        for(int X:{-1300,-600,100,700}) Avoid(FVector2D(X,1036*Side),94);
    }
    Avoid({-973,625},83); Avoid({-973,-625},83);
    Next.X=FMath::Clamp(Next.X,-1510.,915.);
    Next.Y=FMath::Clamp(Next.Y,-1100.,1100.);
    Position=FVector(Next,167);
    }
    float Before=Distance;
    Distance+=(Next-Start).Size();
    if(!bMarket) Position.Z-=Quiet*47;
    if(int32(Before/152)!=int32(Distance/152)&&!RiggerSteps) Sound->Cue(TEXT("Step"));

    Focus=INDEX_NONE;
    double Best=-1;
    for(int i=0;i<Stations.Num();++i)
    {
        if(!CityStationActive(i))continue;
        const auto& S=Stations[i];
        FVector Offset=S.At-Position;
        double D=Offset.Size2D()-S.Radius;
        double Cos=FVector::DotProduct(View.Vector(),Offset.GetSafeNormal());
        if(!bCity && !bMarket && !bVault && !bDeck && i<3 && People.IsValidIndex(i))
        {
            FVector Face=People[i]->GetComponentLocation()+FVector(0,0,145)-Position;
            D=FMath::Min(D,Face.Size2D()-63);
            Cos=FMath::Max(Cos,FVector::DotProduct(View.Vector(),Face.GetSafeNormal()));
        }
        if(bVault && S.Id==TEXT("keeper") && Crossing<.95f) continue;
        if(bCity && D<195 && (Cos<.65 || !VisibleAcrossStreet(S.At))) continue;
        if(bCity && i>=19 && i<VeyLiftStart && D<195)
        {
            // A passer-by in the same sightline must not occlude a lectern.
            if(Homes.IsValidIndex(Focus) && Best>.72 && Cos<.955) continue;
        }
        if(D<195 && Cos>(D<60?.28:.69) && Cos-D*.0015>Best)
        {
            Best=Cos-D*.0015;
            Focus=i;
        }
    }
}

void ATidePawn::Tick(float Dt)
{
    Super::Tick(Dt);
    auto* PC=Cast<APlayerController>(GetController());
    if(!PC||!Story) return;
    Dt=FMath::Min(Dt,.06f);
    Clock+=Dt; Age+=Dt; SaveFlash-=Dt;
    if(State==EPage::Walk) NotifyTime-=Dt;
    if(Dawn>0 && PC->PlayerCameraManager)
    {
        // Black for the first half second, while the street's lights, machines and textures settle. Time is counted in
        // capped steps, so the long first frame doesn't use it up.
        Dawn-=Dt;
        const float Black=FMath::Clamp(Dawn/.9f,0.f,1.f);
        if(Dawn>0)PC->PlayerCameraManager->StartCameraFade(Black,Black,1.f,FLinearColor::Black,false,true);
        else PC->PlayerCameraManager->StopCameraFade();
    }
    // The rig physics run after every pose of the frame, including the
    // resident pass inside Animate, so steam and sway follow this frame's transforms.
    ON_SCOPE_EXIT { Animate(Dt); if(Physics)Physics->Step(Dt,Eye?Eye->GetComponentLocation():FVector::ZeroVector); };
    Shutter=FMath::Max(0.f,Shutter-Dt*2.f);
    if(bFilm) FilmTime+=Dt;
    if(bTest)
    {
        if(Shot!=TEXT("Play")) { SnapTest(); return; }
        TestInput(PC);
    }
#if !UE_BUILD_SHIPPING
    if(!Journey.IsEmpty()){ if(Clock<.85f) return; RunJourney(PC); }
#endif
    InputDevice(PC);
    if(ThirdPerson::Input(this,PC))return;
    auto Down=[PC](FKey Key){return PC->WasInputKeyJustPressed(Key);};
    if(bFilm)
    {
        if(FilmTime>.28f && (Down(EKeys::Escape)||Down(EKeys::SpaceBar)||Down(EKeys::Enter)||Down(EKeys::LeftMouseButton)||Down(EKeys::Gamepad_FaceButton_Bottom))) StopFilms(true);
        else if(!Cinema->IsPlaying()) StopFilms(false);
        return;
    }
    if(State==EPage::End && Age<2.8f) return;
    if(Bell.Active){BellControl(Dt,PC);return;}
    if(State==EPage::Walk && BoroughInput(PC,Dt))return;
    if((Islands() || HarbourRoom()) && HarbourControl(PC,Dt))return;
    if(State==EPage::Walk && !bMarket && !bDeck && !bVault && !bCamera &&
        (Down(EKeys::C)||Down(EKeys::Gamepad_DPad_Left)))
    {
        if(Islands()){Ferry();return;}
        if(Upstairs()){UseHouseLift(FString::Printf(TEXT("%02d_0"),LocalLift()));Checkpoint();return;}
        EnterCity(!bCity);
        Talk(TEXT(""));
        Sound->Cue(TEXT("Lift"));
        Checkpoint();
        return;
    }
    if(State==EPage::Walk && !bMarket && !bDeck && !bVault && !bCamera && (Down(EKeys::B)||Down(EKeys::Gamepad_DPad_Down)))
    {Ferry();return;}
    if(State==EPage::Walk && WorkshopTrial() && !bCamera && (Down(EKeys::V)||Down(EKeys::Gamepad_Special_Left)))
    {StartBell(false);return;}
    if(State==EPage::Walk && bCity && !Islands() && !bCamera && (Down(EKeys::L)||Down(EKeys::Gamepad_DPad_Up)))
    {
        for(const auto& Landing:Landings)
            if(Upstairs()?LocalLift()==Landing.Home:(Landing.Spawn-Position).Size2D()<252.)
            {Talk(Landing.Panel());return;}
        Notification=TEXT("Look for a brass call button just inside the front door.");NotifyTime=4;return;
    }
    if(State==EPage::Walk && !bCity && !bMarket && !bDeck && !bVault && !bCamera && (Down(EKeys::V)||Down(EKeys::Gamepad_DPad_Up)))
    {StartBell(false);return;}
    const bool Close=Down(EKeys::Escape)||Down(EKeys::Gamepad_FaceButton_Right);
    const bool CameraKey=Down(EKeys::P)||Down(EKeys::Gamepad_RightThumbstick);
    if(State==EPage::Album)
    {
        if(Close||Down(EKeys::J)||Down(EKeys::Gamepad_FaceButton_Top)||CameraKey) Back();
        else if(Down(EKeys::A)||Down(EKeys::Left)||Down(EKeys::Gamepad_DPad_Left)||Down(EKeys::MouseScrollUp)) OpenPlate(PrintIndex-1);
        else if(Down(EKeys::D)||Down(EKeys::Right)||Down(EKeys::Gamepad_DPad_Right)||Down(EKeys::MouseScrollDown)) OpenPlate(PrintIndex+1);
        return;
    }
    if(State==EPage::Walk && (CameraKey || (bCamera && Close)))
    {
        bCamera=!bCamera; Sound->Cue(TEXT("Select"));return;
    }
    if(State==EPage::Walk && bCamera && !Down(EKeys::Gamepad_Special_Right))
    {
        MoveInCourt(Dt);
        if(Down(EKeys::J)||Down(EKeys::Gamepad_FaceButton_Top)) {Page(EPage::Album);OpenPlate(Subject());}
        else if(Down(EKeys::E)||Down(EKeys::LeftMouseButton)||Down(EKeys::Gamepad_FaceButton_Bottom)) Expose();
        return;
    }
    if(Down(EKeys::Escape) || Down(EKeys::Gamepad_FaceButton_Right) || Down(EKeys::Gamepad_Special_Right))
    {
        Back(); return;
    }
    if((State==EPage::Walk || (State==EPage::Book && !bInventory)) && !bDeck && !bVault && !bMarket &&
        (Down(EKeys::R)||Down(EKeys::Gamepad_DPad_Right)))
    {
        if(bCity) TrackRecord(); else NextTrail();
        return;
    }
    if(bCity && !Islands() && !HarbourRoom() && State==EPage::Book && !bInventory)
    {
        if(Down(EKeys::Tab)||Down(EKeys::Gamepad_FaceButton_Top))
        {
            bDirectory=!bDirectory;
            if(bDirectory && Rounds.IsValidIndex(FollowCitizen)) PersonIndex=FollowCitizen;
            Sound->Cue(TEXT("Select"));
            return;
        }
        if(bDirectory && Rounds.Num()==VeyResidents)
        {
            const bool Older=Down(EKeys::W)||Down(EKeys::Up)||Down(EKeys::Gamepad_DPad_Up)||Down(EKeys::MouseScrollUp);
            const bool Later=Down(EKeys::S)||Down(EKeys::Down)||Down(EKeys::Gamepad_DPad_Down)||Down(EKeys::MouseScrollDown);
            if(Older || Later)
            {
                PersonIndex=(PersonIndex+(Older?VeyResidents-1:1))%VeyResidents;
                Sound->Cue(TEXT("Select"));
                return;
            }
            if(Down(EKeys::Enter)||Down(EKeys::Gamepad_FaceButton_Bottom))
            {
                TrackPerson();return;
            }
            if(Down(EKeys::G)||Down(EKeys::Gamepad_LeftShoulder))
            {
                const FString Tag=FString::FromInt(PersonIndex);
                if(Has(TEXT("case")+Tag) && !Has(TEXT("solved")+Tag))
                {
                    HouseMark(TEXT("case")+Tag);StreetJournal();Checkpoint();Back();
                }
                return;
            }
        }
    }
    if(Down(EKeys::F10)) bClean=!bClean;
    if(State==EPage::Walk && bDeck && (Down(EKeys::Tab)||Down(EKeys::Gamepad_Special_Left)))
    {
        SwitchArea(false);
        Talk(TEXT(""));
        Sound->Cue(TEXT("Reveal"));
        Checkpoint();
        return;
    }
    if(Down(EKeys::I)||Down(EKeys::Gamepad_FaceButton_Left))
    {
        if(State==EPage::Walk) {Previous=State;Page(EPage::Book); bInventory=true; Sound->Cue(TEXT("Select"));}
        else if(State==EPage::Book) { bInventory=!bInventory; Sound->Cue(TEXT("Select")); }
        return;
    }
    if(Down(EKeys::J) || Down(EKeys::Tab)||Down(EKeys::Gamepad_FaceButton_Top))
    {
        if(State==EPage::Walk) {Previous=State;Page(EPage::Book);Sound->Cue(TEXT("Select"));}
        else if(State==EPage::Book) Back();
        return;
    }
    if(State==EPage::Walk)
    {
        Tip-=Dt;
        MoveInCourt(Dt);
        if(Down(EKeys::E)||Down(EKeys::LeftMouseButton)||Down(EKeys::Gamepad_FaceButton_Bottom)) LookAtStation(Focus);
        else if(Down(EKeys::F5)) {Checkpoint();Sound->Cue(TEXT("Select"));}
        else if(Down(EKeys::F9) && bCanResume) Resume();
        return;
    }
    bool Up=Down(EKeys::Gamepad_DPad_Up)||Down(EKeys::Up)||Down(EKeys::W)||Down(EKeys::MouseScrollUp);
    bool Dn=Down(EKeys::Gamepad_DPad_Down)||Down(EKeys::Down)||Down(EKeys::S)||Down(EKeys::MouseScrollDown);
    if(State==EPage::Book)
    {
        if(Up||Down(EKeys::Left)||Down(EKeys::A)) Leaf=FMath::Max(0,Leaf-1);
        if(Dn||Down(EKeys::Right)||Down(EKeys::D)) Leaf=FMath::Min((Notes.Num()-1)/4,Leaf+1);
        if(bInventory && (Down(EKeys::Enter)||Down(EKeys::SpaceBar)||Down(EKeys::Gamepad_FaceButton_Bottom)) && !Has(TEXT("gift"))) { PlayFilms(TEXT("Horse"));return; }
        if(Down(EKeys::LeftMouseButton)||Down(EKeys::Enter)) Back();
        return;
    }
    if(Options.IsEmpty()) return;
    bool Left=Down(EKeys::Left)||Down(EKeys::A)||Down(EKeys::Gamepad_DPad_Left);
    bool Right=Down(EKeys::Right)||Down(EKeys::D)||Down(EKeys::Gamepad_DPad_Right);
    if(State==EPage::Settings && (Left||Right) && Selected<7) {Tune(Selected,Left?-1:1);Sound->Cue(TEXT("Select"));return;}
    if(State==EPage::Speak && Node==TEXT("origin")) {Up|=Left; Dn|=Right;}
    if(Up) Select((Selected+Options.Num()-1)%Options.Num());
    if(Dn) Select((Selected+1)%Options.Num());
    if(Down(EKeys::LeftMouseButton))
    {
        float X,Y;
        if(PC->GetMousePosition(X,Y))
            for(int i=0;i<ChoiceBounds.Num();++i)
                if(ChoiceBounds[i].IsInside(FVector2D(X,Y))) { Act(i); break; }
        return;
    }
    if(Down(EKeys::Gamepad_FaceButton_Bottom)||Down(EKeys::Enter)||Down(EKeys::SpaceBar)||Down(EKeys::E)) { Act(Selected); return; }
    const FKey Numbers[]={EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five};
    for(int i=0;i<5;i++) if(Down(Numbers[i])) { Act(i); return; }
}

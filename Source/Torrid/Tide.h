#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "GameFramework/SaveGame.h"
#include "Dom/JsonObject.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Components/DecalComponent.h"
#include "Components/AudioComponent.h"
#include "AudioDevice.h"
#include "ISubmixBufferListener.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SteamShot.h"
#include "BakerVoice.h"
#include "Tide.generated.h"

class UCameraComponent;
class UProceduralMeshComponent;
class UTideAudio;
class UTidePhysics;
class UTideCinema;
class USkyLightComponent;
class UPointLightComponent;
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
struct FCompositeFont;
namespace VeyMetro { struct FRun; }

UCLASS()
class ATideMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ATideMode();
};

UCLASS()
class UTideSlot : public USaveGame
{
    GENERATED_BODY()
public:
    UPROPERTY() TSet<FString> Marks;
    UPROPERTY() FVector Position;
    UPROPERTY() FRotator View;
    UPROPERTY() FString Dialogue;
    UPROPERTY() FString FloorKey;
    UPROPERTY() int32 Errand=INDEX_NONE;
    UPROPERTY() int32 Route=0;
    UPROPERTY() TArray<float> RoundTimes;
    UPROPERTY() int32 FollowCitizen=INDEX_NONE;
    UPROPERTY() float HarbourClock=0;
    UPROPERTY() int32 Vehicle=INDEX_NONE;
    UPROPERTY() int32 Embarked=INDEX_NONE;
    UPROPERTY() int32 ChartTarget=0;
    UPROPERTY() int32 Investigation=INDEX_NONE;
    UPROPERTY() bool InBorough=false;
    UPROPERTY() int32 BoroughCab=-1;
    UPROPERTY() FVector2D BoroughAt=FVector2D::ZeroVector;
    UPROPERTY() FVector2D SuiteAt=FVector2D::ZeroVector;
    UPROPERTY() FRotator BoroughView=FRotator::ZeroRotator;
    UPROPERTY() int32 BoroughFloor=-1;
    UPROPERTY() int32 BoroughDoor=-1;
    UPROPERTY() float Vigilance=0;
    UPROPERTY() float HeronAlert=0;
    UPROPERTY() FString Version = TEXT("Rain1");
};

inline constexpr int32 VeyResidents=22;
inline constexpr int32 VeyLiftStart=19+VeyResidents;

struct FHouseFloor
{
    FString Id,Name,Title,Description;
    FVector StreetDoor=FVector::ZeroVector,Outside=FVector::ZeroVector;
    int32 Shop=INDEX_NONE;
    int32 Home=INDEX_NONE,Level=0,Resident=INDEX_NONE,Other=INDEX_NONE;
    double Z=0,Sign=1;
    FVector Spawn=FVector::ZeroVector,Lift=FVector::ZeroVector,Desk=FVector::ZeroVector;
    FBox2D Bounds=FBox2D(ForceInit);
    TArray<FBox2D> Walls;
    TArray<int32> Lamps;
    FString Panel() const {return FString::Printf(TEXT("hoist%02d"),Home);}
    FString Proof() const {return Shop>=0?FString::Printf(TEXT("proof%d"),Shop):TEXT("exam")+Id.Mid(4);}
};
struct FJobLeg
{
    TArray<FVector> Points;
    TArray<double> Distances;
    FString Work;
    int32 Address=INDEX_NONE;
    int32 Partner=INDEX_NONE;
    double Facing=0,Hold=0,Run=0,Ease=0,Start=0;
};
struct FResidentRound
{
    TArray<FJobLeg> Legs;
    FString Name,Travel;
    double Speed=0,Scale=1,Lead=0,Duration=0;
};
struct FRoundPose
{
    FVector Base=FVector::ZeroVector;
    double Yaw=0,Travel=0,Walk=0,Work=0,Seconds=0;
    int32 Stop=0;
    bool Stationary=false;
    double Chat=0.;
};

struct FStation
{
    FString Id;
    FString Name;
    FVector At;
    float Radius;
};

using FTideRow = TSharedPtr<FJsonObject>;
enum class EPage : uint8 { Title, Walk, Speak, Book, Pause, Confirm, End, Vision, Settings, Files, Archive, Album };

struct FBellMoth
{
    FVector At=FVector::ZeroVector,Target=FVector::ZeroVector;
    float Health=0,Max=0,Wind=0,Flash=0;
    int Mode=0;
};
// One of the street's cicadas while the guns are tested on them. World centimetres.
struct FBellMark
{
    FVector At=FVector::ZeroVector,Was=FVector::ZeroVector,Go=FVector::ZeroVector; // now, a step ago, cm/s
    FVector Push=FVector::ZeroVector,Spin=FVector::ZeroVector;                    // what the last shot gave it, cm/s and radians/s
    double Radius=0;
    float Health=0;
    bool Up=false,Fell=false,Rests=false; // Rests: on the roost, life size
};
struct FBellRun
{
    FVector Home=FVector::ZeroVector,Impact=FVector::ZeroVector;
    FRotator Facing=FRotator::ZeroRotator;
    FBellMoth Moths[4];
    bool Active=false,Practice=false,Paused=false;
    int Wave=0,Weapon=0,Kills=0,Result=0,Flasks=2,Drops=2,Item=0,Focus=-1;
    float Life=100,Flux=100,Time=0,Next=.55f,Lock=0,Shot=0,Hit=0,Cast=0,Freeze=0,Dodge=0,Drink=0,Damage=0,Swap=0,Move=0;
    int Power=0,Pattern=0,Workshop=0; int Clip=6,Drum=20;float Load=0; // ampoules left in the Black Lacquer, capsules left in the Capstan, seconds of reload to go
    float Music=0,WaveTime=0,Shard=0;
    FVector Burst=FVector::ZeroVector;
    float LastDt=0;
    FString Hint;
    float HintTime=0;
    SteamShot::FShot Shots[12];     // in the air, metres in the same frame as Position
    SteamShot::FStrike Strikes[8];  // the last eight hits, Strikes[(Struck-1)%8] the newest
    int Serial=0,Struck=0;
    BakerVoice::FVoice Baker;       // when the player speaks
    int Held=0;                     // the piece being put away while Swap runs
    double Walked=0;                // m, for the stride
    int Streak=0;                   // shots since the trigger last rested
    float Asked=0;                  // s left to honour a reload asked for while the gun was still busy
    // The gun test in the city streets. No flights of moths, no life to lose: only slots 0 and 4 and the cicadas.
    bool Street=false,FromTitle=false,Came=false;
    FVector2D Corner=FVector2D::ZeroVector,Origin=FVector2D::ZeroVector; // where to go back to, and the street's origin, in metres
    FRotator Outlook=FRotator::ZeroRotator;
    int Sortie=-1,Site=0;
    FBellMark Cicadas[12];
};

UCLASS()
class ATidePawn : public APawn
{
    GENERATED_BODY()
public:
    ATidePawn();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    void Act(int32 Index);
    void Back();
    void Select(int32 Index);
    void Page(EPage Next);
    void Refresh();
    void Checkpoint();
    void SwitchArea(bool ToDeck);
    void UpdateAir(float Dt, const FVector& At, const FRotator& Angle);
    void Restore(const UTideSlot* Save);
    void Resume();
    void InitCourt();
    void Animate(float Dt);
    void InitFigures();
    void InitOptics();
    void PoseEyes(float Dt);
    void PortraitCamera(FVector& At,FRotator& Angle,float& Fov);
    UPROPERTY() TArray<TObjectPtr<UProceduralMeshComponent>> Corneas;
    UPROPERTY() TObjectPtr<UPointLightComponent> PortraitKey;
    UPROPERTY() TObjectPtr<UPointLightComponent> PortraitRim;
    UPROPERTY() TObjectPtr<UPointLightComponent> PortraitFill;
    TArray<TArray<FVector>> EyeBind;
    bool bFocusedPortrait=false;
    FBellRun Bell;
    UPROPERTY() TObjectPtr<UPointLightComponent> FlashLight;
    int32 WorkshopTrial() const {return Upstairs() && !OnBridge() && Uppers[FloorIndex].Home/3==2?Uppers[FloorIndex].Home-5:0;}
    void StartBell(bool Practice);
    // StreetGuns.inl. False when the streets are not installed.
    bool StartGuns();
    void StopGuns();
    double StreetGuns(float Dt,const FRotator* Aim=nullptr);
    bool ShowFallen(int Look_); // development builds only
    bool StrideGuns(int Step,FRotator& Sight); // development builds only
    void BoroughWalk(APlayerController* PC,float Dt);
    void LeaveBell();
    void BellSound(const TCHAR* Key, const FVector* Impact = nullptr);
    // Whether the game may be heard. The automated tests are silent, unless -GunTape writes down the sound of a gun film.
    bool Heard() const {static const bool Taped=FParse::Param(FCommandLine::Get(),TEXT("GunTape"));return !bTest || Taped;}
    void BellStep(float Dt,int Command,bool Strike);
    void BellControl(float Dt,APlayerController* PC);
    void BellRender(const FVector& At,const FRotator& Angle);
    void BellDemo(int Step);
    void BellTest();
    // SteamShot.cpp. The first scenery between two points, in cm.
    bool ShotWall(const FVector& From,const FVector& To,FVector& At,FVector& Face);
    void PoseFigures(float Dt);
    void InitVault();
    void UpdateVault(float Dt);
    void MergeStory(const FString& Section);
    void PlayFilms(const FString& A,const FString& B=FString());
    void StopFilms(bool Skip);
    int32 Funds() const;
    void InitMarket();
    void PoseCitizens(float Dt);
    TArray<FVector> StreetPeople;
    int32 TalkingCitizen=INDEX_NONE;
    TArray<float> CitizenTurn,CitizenPause,RoundTimes,StepPhase,TaskPhase;
    TArray<FResidentRound> Rounds;
    TArray<FRoundPose> CurrentRounds;
    TArray<FVector> StreetFeet,CrowdOffset;
    TArray<FString> Occupations;
    TArray<int32> Workplace;
    TArray<bool> OnDuty;
    bool bDirectory=false;
    int32 PersonIndex=0,FollowCitizen=INDEX_NONE;
    FVector FollowTarget=FVector::ZeroVector;
    bool KnowsCitizen(int32 Index) const;
    void LoadRounds();
    void ResetRounds(const UTideSlot* Save=nullptr);
    void AdvanceRounds(float Dt);
    void TrackPerson();
    bool CheckRounds();
    FRoundPose SampleRound(int32 Id,double Time) const;
    bool VisibleAcrossStreet(FVector Spot) const;
    TArray<TArray<FVector>> StreetHandBind;
    // Greater Vey's nameless walkers are automata. Named people stay human.
    // One body for all 22; the coat below the waist swings with the thighs.
    struct FCoatPoint {FVector P,N,T;double Fore,Side,Down;};
    TArray<FCoatPoint> WinderCoat;
    TArray<float> WinderKey,WinderKeyGoal;
    bool bWinders=false,bWindersTried=false;
    // One Dryhand's mainspring and voice: Winders.inl decides, WinderSpring.h moves, PoseCitizens draws.
    struct FWinder
    {
        int32 Spring=0;                         // WinderSpring::EState
        double T=0.;                            // seconds in that state
        double Behind=0.,Wait=0.;               // its own time and its errand's, behind the street's clock
        double Left=0.,Metres=1.e6;             // seconds it will still stand here; from the player
        double Yaw=0.,Glance=0.,Nod=0.,Greet=0.;
        FVector Base=FVector::ZeroVector;
        FString Line;
        double LineAge=0.,LineEnds=0.;
        float Jaw=0.f,Lamp=-1.f;
        bool Shut=false;
    };
    TArray<FWinder> Winders;
    UPROPERTY() TObjectPtr<UPointLightComponent> WinderLamp;
    FVector WinderFront=FVector::ZeroVector;
    double WinderStopDue=0.,WinderTalkDue=0.;
    int32 WinderTakes[3]={},WinderFrame=INDEX_NONE,WinderLit=INDEX_NONE;
    float WinderShine=0.f,WinderWant=0.f;
    bool bWinderVoice=false,bWinderHold=false;
    void StepWinders(float Dt);
    void StopWinder(int32 I);
    bool WindWinder(int32 I);
    void RestWinder(int32 I);
    int32 StoppedWinder() const;
    void WinderSay(int32 I,int32 Kind);
    void WinderSound(int32 I,const FString& Name,float Level,bool Head);
    void LightWinder(int32 I,float Glow,const FVector& Front);
    void ShineWinder(float Dt);
    void LoadWinders();
    void HideWalkers(bool Humans=true);
    FString WalkerId(int32 I) const;
    TArray<TArray<FVector>> CastRest;
    bool bCity=false, bCityBuilt=false, bCityLit=false, bCitizensBuilt=false;
    TArray<FHouseFloor> Uppers,Landings;
    int32 FloorIndex=INDEX_NONE,Errand=INDEX_NONE;
    UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> HouseLights;
    void ReadHouses(const FTideRow& Data);
    void UseHouseLift(const FString& Dest,bool Restoring=false);
    void ClearFloor();
    void HouseMark(const FString& NewMark);
    bool HouseJournal();
    void UpperTour();
    bool Upstairs() const {return Uppers.IsValidIndex(FloorIndex);}
    bool Islands() const {return Upstairs() && Uppers[FloorIndex].Level==4;}
    bool OnBridge() const {return Upstairs() && Uppers[FloorIndex].Level==3;}
    int32 LocalLift() const;
    void Ferry();
    void IslandArrival();
    TArray<FResidentRound> IslandRounds,CrowRounds,HoundRounds;
    TArray<uint8> CrewOrders;
    float HarbourClock=0;
    void BuildHarbourRounds();
    void IslandPeople(float Dt);
    FString HarbourActivity(int32 I) const;
    FString HarbourBond(int32 I) const;
    int32 HarbourDistrict(int32 I) const;
    bool HarbourRoom() const {return Upstairs() && Uppers[FloorIndex].Level==5;}
    int32 IslandStart() const {return VeyLiftStart+Landings.Num();}
    int32 ShopStart=0;
    TArray<FTideRow> Ties;
    int32 ChartPage=0, ChartCursor=0, Investigation=INDEX_NONE;
    void OpenShop(int32 N);
    void StreetReturn();
    void ShopJournal();
    void ChartTrack(int32 Id);
    void HarbourChoice(const FString& Mark);
    void HarbourAction(const FString& Key);
    bool HarbourControl(APlayerController* PC,float Dt);
    TMap<int32,FString> Stock;
    int32 Influence(const TCHAR* Family) const;
    bool CrewBonus(const TCHAR* Family) const {return Influence(Family)>=2;}
    int32 HarbourEarnings() const;
    int32 Vehicle=INDEX_NONE,Embarked=INDEX_NONE;
    float DriveSpeed=0,Steering=0,EnginePulse=0,SteerLook=0;
    bool bBonnet=false;
    bool Driving() const {return Islands() && Vehicle>=0 && Vehicle<6;}
    bool Sailing() const {return Islands() && Vehicle>=6;}
    void Board(int32 Id);
    void Park();
    void Pilot(float Dt,float Throttle,float Helm,bool Brake);
    bool RouteClear(const FVector& Where,double Bearing,bool PeopleToo) const;
    void DriverEye(FVector& At,FRotator& Angle,float& Fov) const;
    TSharedPtr<VeyMetro::FRun> Region;
    UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> BoroughMaterials;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> BoroughSky;
    void EnterRegion(const UTideSlot* ResumeFile=nullptr);
    void LeaveRegion();
    void SpawnInStreets(bool NewStory);
    void ClearOfGrate();                    // back from the sewer cover, looking down the arcade
    float Dawn=0;                           // seconds left of the fade up from black after a spawn
    void SaveRegion(UTideSlot* Save) const;
    FVector RiggerOrigin=FVector::ZeroVector;
    double RiggerYaw=0.;
    double PortraitOrbitDegrees=0.;
    uint64 PortraitOrbitFrame=0;
    int32 RiggerView=0;
    bool RiggerGrounded=false;
    bool RiggerSteps=false;                 // his own boots give the step sound, not the distance walked
    double RiggerFloorZ(const FVector& World) const;
    void BoroughCamera(FVector& At,FRotator& Angle,float& Fov);
    bool BoroughInput(APlayerController* PC,float Dt);
    bool CityTread(bool Running);          // the step of the city's sound bank; false when the old step should play
    void BoroughTour();
    bool MetroWalker(int I,FJobLeg& Leg,FRoundPose& Pose,FVector& Relative);
    void DriverTour();
    void CityTour();
    void ShowFleet();
    void FleetSound(bool bHorn);
    void SetHarbourMeshes();
    void IslandTraffic();
    void IslandJournal();
    void WaterTour();
    int32 Signatures() const;
    int32 IslandGoal=0;
    static FString IslandName(int32 Id);
    static FVector Pier(int32 Id);
    bool CityStationActive(int32 Index) const {if(Islands())return (Index>=19 && Index<VeyLiftStart) || Index>=IslandStart();return !bCity || Upstairs()==(Index>=VeyLiftStart+Landings.Num());}
    double EyeLevel() const {return 167.+(Upstairs()?Uppers[FloorIndex].Z:0.);}
    void InitCity();
    bool LoadStreets();
    bool LoadCitizens();
    void EnterCity(bool Enter);
    void StreetJournal();
    void StreetUpdate(float Dt);
    void TrackRecord();
    FString StreetName() const;
    FVector2D StreetMove(FVector2D Start,FVector2D To) const;
    int32 WardCount() const;
    int32 Traces() const;
    int32 Record=INDEX_NONE;
    void PlanStreet(FVector From,int Address);
    bool CheckStreetPlans();
    TArray<FVector> WalkLine;
    TArray<int32> StreetField;
    int32 FieldAddress=-2;
    TArray<FBox2D> Walls;
    TArray<FStation> Homes;
    TArray<FVector> Doorways;
    TArray<FString> Wards;
    float StreetTime=0;
    UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> StreetLights;
    void ReadPreferences();
    void PreferenceRows();
    void Tune(int32 Index,int32 Step);
    void InputDevice(APlayerController* PC);
    int32 Profile=0;
    FString ProfileName(int32 Index) const;
    void OpenProfile(int32 Index);
    bool bPad=false;
    int Prefs[7]={2,2,0,0,0,0,0};
    void EnterMarket(bool Enter);
    void MarketJournal();
    bool ApproachArchive();
    void MarketAction(const FString& Key);
    void MarketMove(float Dt,FVector2D Start,FVector2D& Next,bool bListening);
    void MarketShift(float Dt);
    void EnterVault(bool Enter);
    void VaultJournal();
    bool VaultAction(const FString& Key);
    FVector2D VaultMove(FVector2D Start,FVector2D Desired) const;
    void MoveInCourt(float Dt);
    void Talk(const FString& Id);
    void SnapTest();
    void TestInput(APlayerController* PC);
#if !UE_BUILD_SHIPPING
    void RunJourney(APlayerController* PC);
    FString Journey;
    TSet<FKey> JourneyKeys;
    float JourneySince=0;
#endif
    int32 InputStep=0;
    float InputTime=0;
    int32 Trail=0;
    bool bCamera=false;
    float Shutter=0;
    int32 PrintIndex=0;
    int32 Subject() const;
    int32 PrintCount() const;
    FString PlatePath(int Index) const;
    void OpenPlate(int32 Id);
    bool Vantage() const;
    bool Framed() const;
    void Expose();
    UPROPERTY() TObjectPtr<UTexture2D> Print;
    void ArchiveRows();
    void ArchiveEnding();
    void WatchMemory(int32 Index);
    FString Afterword() const;
    TArray<FString> Memories;
    int32 EndCount=0;
    void NextTrail();
    bool ShowTrail();
    FString QuestName(bool Wide) const;
#if !UE_BUILD_SHIPPING || WITH_EDITOR
    void ReelTick();
    void ReelCamera(FVector& At,FRotator& Angle,float& Fov);
    void ReelFrame(int32 W,int32 H,const TArray<FColor>& Pixels);
    int32 RigCut=-1,Frame=-1,PreRoll=0;
    bool bGrab=false;
#endif
    void Choose(int32 Index);
    void LookAtStation(int32 Index);
    bool Allowed(const FTideRow& Row) const;
    bool Has(const FString& Key) const
    {
        if(Key==TEXT("crowally"))return CrewBonus(TEXT("crow"));
        if(Key==TEXT("houndally"))return CrewBonus(TEXT("hound"));
        if(Key==TEXT("qpay1")) return Funds()>=1;
        if(Key==TEXT("qpay2")) return Funds()>=2;
        return Marks.Contains(Key);
    }
    bool HasSave() const;
    bool UsableSave(const UTideSlot* Save) const;
    bool IsMouseMenu() const;
    bool IsCurrent(const FString& Key) const { return Key == Aim; }

    UPROPERTY() TObjectPtr<UTideSlot> LastChoice;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Airborne;
    UPROPERTY() TObjectPtr<UCameraComponent> Eye;
    UPROPERTY() TObjectPtr<UTideAudio> Sound;
    UPROPERTY() TObjectPtr<UTidePhysics> Physics;
    UPROPERTY() TObjectPtr<UTideCinema> Cinema;
    UPROPERTY() TObjectPtr<UTexture2D> KeeperIcon;
    UPROPERTY() TObjectPtr<UTexture2D> Origins;
    UPROPERTY() TObjectPtr<UTexture2D> HorseIcon;
    UPROPERTY() TObjectPtr<UTexture2D> SeedIcon;
    UPROPERTY() TObjectPtr<UTexture2D> Voices;
    UPROPERTY() TMap<FString,TObjectPtr<UProceduralMeshComponent>> Shapes;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Actors;
    UPROPERTY() TArray<TObjectPtr<UProceduralMeshComponent>> People;
    // The rebuilt quay heron: a skinned machine with clips. Null when only the .tide shell exists.
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> HeronMesh;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> HeronClips;
    int32 HeronClip=-1;
    UPROPERTY() TObjectPtr<USkyLightComponent> Ambient;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Pool;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Sky;
    UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
    UPROPERTY() TObjectPtr<UPointLightComponent> Core;
    UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Mist;

    TArray<FStation> Stations,Exchange;
    TArray<FBox2D> ChoiceBounds;
    bool bDeck=false, bVault=false, bBelow=false, bFilm=false, bIntro=false;
    FString NextFilm;
    float FilmTime=0;
    bool bInventory=false, bMarket=false, bMarketLighting=false, bSneak=false;
    float Quiet=0, Attention=0, Alert=0, Vigil=0, NotifyTime=0;
    FString Notification;
    TArray<TArray<float>> Streets;
    TArray<FVector> Obstacles;
    UPROPERTY() TObjectPtr<UPointLightComponent> SearchBeam;
    float GateL=0,GateR=0,Crossing=0,Water=0,Signal=0;
    FString Advice;
    TSet<FString> Marks;
    TArray<FTideRow> Answers;
    TArray<FString> Notes,Options;
    FTideRow Story;
    FString Aim,Task,Node,Speaker,Body,Ending,Shot;
    FString Slot=TEXT("Torrid_LastRain");
    EPage State=EPage::Title, Previous=EPage::Title;
    FVector Position=FVector(-1300,0,167);
    FRotator View=FRotator(11,0,0);
    FVector2D Momentum=FVector2D::ZeroVector;
    int32 Focus=INDEX_NONE, Selected=0, Leaf=0, Hover=INDEX_NONE;
    float Clock=0, Age=0, Distance=0, Lift=0, Wheel=0, Storm=0, Echo=0, SaveFlash=0, Tip=0, Speed=1;
    bool bMuted=false, bGuide=false, bShotDone=false, bCanResume=false, bTest=false, bClean=false, bSaveError=false;
};

UCLASS()
class ATideHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;
private:
    UPROPERTY() TArray<TObjectPtr<UFont>> Fonts;
    float Unit=1,W=0,H=0;
    FVector2D LastMouse=FVector2D(-1,-1);
    ATidePawn* P=nullptr;
    void Rect(float X,float Y,float Width,float Height,FLinearColor Color);
    void Line(float X,float Y,float U,float V,FLinearColor Color,float Width=1);
    void Jewel(float X,float Y,float Radius,FLinearColor Color,bool Fill=false);
    float Text(const FString& Str,float X,float Y,float Size,FLinearColor Color,int Face=0,float Align=0,bool Measure=false);
    float Wrap(const FString& Str,float X,float Y,float Width,float Size,FLinearColor Color,int Face=0,float Gap=1.37f);
    void Wash(float X,float Y,float Width,float Height,FLinearColor Tint,float From,float To,bool Vertical=false);
    void Choices(float X,float Y,float Width,float Spacing,bool Numbered=true);
    void Finder();
    void Album();
    void Compass();
    void BellHUD();
    void Notebook();
    void IslandMap(float X,float Y);
    void WheelHUD();
    void BoroughHUD();
    void HarbourBook(float X,float Y);
    void StreetMap(float X,float Y);
    void OriginCards();
    void Dialogue();
};

// -PlaySpeed: from the title page into the wide city with the player's own key (M), walk one 60 second route there and log
// how fast the game ran. Then leave the city, enter it again and check the character once more. No screenshots.
// Tools/OakumMotion/PlaySpeed.py starts it once for each set of launch options and compares the logs.
#include "RenderTimer.h"
#include "CityTape.h"
#include "UnrealClient.h"
#include "Misc/Paths.h"
#include "DynamicRHI.h"
#include "ShaderCompiler.h"
#include "HAL/PlatformMemory.h"
#include "HAL/PlatformTime.h"
#include "Components/SkinnedMeshComponent.h"
#include "Engine/SkinnedAsset.h"
#include "UObject/UObjectGlobals.h"
// The walk of a speed run in steps of 1/120 s: X ahead, Y turn, Z running. Collision depends on the length of a step,
// so with a step per frame two runs could slip past or catch on the same corner. BoroughVisit.inl takes these instead.
extern bool GPlaySpeedFixed;
extern TArray<FVector> GPlaySpeedSteps;
extern int32 GPlaySpeedBurst;
extern bool GPlaySpeedReturn;
bool GPlaySpeedFixed=false;
// Frames still to picture after a block built over several frames is swapped in. Only with -PlaySpeedShots.
int32 GPlaySpeedBurst=0;
// The timed part is over: glide back to where the route began.
bool GPlaySpeedReturn=false;
TArray<FVector> GPlaySpeedSteps;
namespace PlaySpeed
{
    struct FLeg { double At; FKey Key; bool Down; };
    enum class EStage { Title, Enter, Arrive, Settle, Route, Shops, Before, Leave, Back, Again, Done };
    struct FRun
    {
        static constexpr double Seconds=60.,Settle=20.,SettleLimit=300.,Behind=40.;
        TWeakObjectPtr<ATidePawn> Owner;
        TStrongObjectPtr<UTideSlot> Slot;
        TArray<FLeg> Legs;
        TArray<FString> Rows;
        EStage Stage=EStage::Title;
        double Since=0.,Start=0.,Last=0.;
        int32 Next=0,Mark=0,Tap=0,Stepped=0,StepLeg=0,Shot=0;
        double Seen=0.,Longest=0.;
        FVector Walk=FVector::ZeroVector;
        bool Ok=true;
        FDelegateHandle Sweep;
        ~FRun(){FCoreUObjectDelegates::GetPreGarbageCollectDelegate().Remove(Sweep);}
    };
    static TUniquePtr<FRun> Run;

    static void Press(APlayerController* PC,FKey K,bool Down)
    {
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Down?IE_Pressed:IE_Released,Down?1.f:0.f));
    }
    static void Fail(const TCHAR* Why)
    {
        UE_LOG(LogTemp,Error,TEXT("PLAYSPEED FAIL %s"),Why);
        Run->Stage=EStage::Done;FPlatformMisc::RequestExit(false);
    }
    // What is really on screen: parts that are switched on and were drawn in the last half second.
    static void Look(ATidePawn* P,const TCHAR* When,bool City,bool Outside)
    {
        int32 Body=0,Helmet=0;
        TInlineComponentArray<USkinnedMeshComponent*> Parts(P);
        for(auto* Part:Parts)
        {
            const auto* Asset=Part->GetSkinnedAsset();
            if(!Asset||!Part->IsVisible()||!Part->WasRecentlyRendered(.5f))continue;
            const FString Path=Asset->GetPathName();
            if(Path.StartsWith(TEXT("/OakumClockHelmet/")))++Helmet;
            else if(Path.StartsWith(TEXT("/Game/Workshop/Player/")))++Body;
        }
        static const bool Outfit=FParse::Param(FCommandLine::Get(),TEXT("Rigger"));
        static const bool Hat=FParse::Param(FCommandLine::Get(),TEXT("ClockHelmet"));
        const bool Good=P->Region.IsValid()==City&&(P->State==EPage::Title)==!City
            &&(Outfit&&Outside?Body>0:City||!Body)&&(Hat&&Outside?Helmet==1:!Helmet);
        if(!Good)Run->Ok=false;
        UE_LOG(LogTemp,Display,TEXT("PLAYSPEED check %s ok %d city %d title %d view %d body %d helmet %d"),When,Good?1:0,
            P->Region?1:0,P->State==EPage::Title?1:0,P->RiggerView,Body,Helmet);
    }
    static void Tick(UWorld* World,ELevelTick Type,float)
    {
        if(!World||World->WorldType!=EWorldType::Game||Type==LEVELTICK_PauseTick)return;
        auto* PC=World->GetFirstPlayerController();
        auto* P=PC?Cast<ATidePawn>(PC->GetPawn()):nullptr;
        if(!P||!P->HasActorBegunPlay()||!P->Eye)return;
        const double Now=FPlatformTime::Seconds();
        static const bool Outfit=FParse::Param(FCommandLine::Get(),TEXT("Rigger"));
        if(!Run)
        {
            Run=MakeUnique<FRun>();
            Run->Owner=P;Run->Slot.Reset(NewObject<UTideSlot>());Run->Since=Now;
            if(auto* Viewport=World->GetGameViewport())Viewport->SetIgnoreInput(true);
            PC->FlushPressedKeys();
            const FKey W=EKeys::W,Shift=EKeys::LeftShift,L=EKeys::Left,R=EKeys::Right;
            // Look round, walk, run, turn back, then walk and run again. In the last 20 seconds a player with a body is seen from behind.
            Run->Legs={{0.,R,true},{3.75,R,false},{4.,W,true},{12.,Shift,true},{18.,L,true},{18.94,L,false},{24.,Shift,false},
                {28.,W,false},{28.,R,true},{29.88,R,false},{30.,W,true},{36.,Shift,true},{44.,Shift,false},{48.,L,true},{49.88,L,false},
                {50.,Shift,true},{56.,Shift,false},{58.,W,false}};
            Run->Rows.Reserve(20000);
            // Memory clean-ups stall the game too, so say when one happens during the route.
            Run->Sweep=FCoreUObjectDelegates::GetPreGarbageCollectDelegate().AddLambda([]
            {
                if(Run&&Run->Stage==EStage::Route)UE_LOG(LogTemp,Display,TEXT("PLAYSPEED gc at %.2f"),FPlatformTime::Seconds()-Run->Start);
            });
            Run->Rows.Add(TEXT("seconds,frame_ms,game_ms,render_ms,gpu_ms"));
            return;
        }
        FRun& S=*Run;
        if(S.Stage==EStage::Done)return;
        if(S.Owner.Get()!=P){Fail(TEXT("the player was replaced"));return;}
        const double Waited=Now-S.Since;
        // How long the picture stands still when the city opens: the longest frame from the key press to eight seconds after.
        if(S.Seen>0.&&(S.Stage==EStage::Enter||S.Stage==EStage::Arrive))S.Longest=FMath::Max(S.Longest,Now-S.Seen);
        S.Seen=Now;
        auto Go=[&](EStage Next){S.Stage=Next;S.Since=Now;S.Tap=0;};
        // Press M the way a player does, down for one frame, and wait until the city is open or closed.
        auto Toggle=[&](bool Open)
        {
            if(S.Tap==0){Press(PC,EKeys::M,true);S.Tap=1;}
            else if(S.Tap==1){Press(PC,EKeys::M,false);S.Tap=2;}
            else if(P->Region.IsValid()==Open)return true;
            else if(Waited>120.)Fail(Open?TEXT("the wide city did not open"):TEXT("the wide city did not close"));
            return false;
        };
        switch(S.Stage)
        {
        case EStage::Title:
            if(Waited<5.)return;
            Look(P,TEXT("title"),false,false);
            P->Page(EPage::Walk);Go(EStage::Enter);return;
        case EStage::Enter:
            if(Waited>1.&&Toggle(true))Go(EStage::Arrive);
            return;
        case EStage::Arrive:
            if(Outfit)P->RiggerView=1;
            if(Waited<8.)return;
            UE_LOG(LogTemp,Display,TEXT("PLAYSPEED entry longest frame %.0f ms"),S.Longest*1000.);
            Look(P,TEXT("entered"),true,true);
            P->RiggerView=0;Go(EStage::Settle);return;
        case EStage::Settle:
        {
            if(S.Tap==0&&Waited>=2.)
            {
                S.Tap=1;
                FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Shots/shops_before.png"),false,false);
            }
            const int32 Jobs=GShaderCompilingManager?GShaderCompilingManager->GetNumRemainingJobs():0;
            if(Waited<FRun::Settle||(Jobs>0&&Waited<FRun::SettleLimit))return;
            UE_LOG(LogTemp,Display,TEXT("PLAYSPEED start waited %.1f shader jobs %d clock %.3f"),Waited,Jobs,Now);
            S.Start=S.Last=Now;GPlaySpeedFixed=true;Go(EStage::Route);
            if(FParse::Param(FCommandLine::Get(),TEXT("CityTape")))FCityTape::Begin(World->GetAudioDeviceRaw());
            break;
        }
        case EStage::Route:break;
        case EStage::Shops:
            // Not timed: go back to where the route began. The shelves there turned plain on the way out and must turn full again.
            GPlaySpeedReturn=true;
            if(S.Tap==0&&Waited>=16.)
            {
                S.Tap=1;
                FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Shots/shops_after.png"),false,false);
            }
            if(Waited<18.)return;
            GPlaySpeedReturn=false;
            GPlaySpeedFixed=false;GPlaySpeedSteps.Reset();
            Go(EStage::Before);return;
        case EStage::Before:
            if(Outfit)P->RiggerView=1;
            if(Waited<3.)return;
            Look(P,TEXT("before_leaving"),true,true);Go(EStage::Leave);return;
        case EStage::Leave:
            if(Toggle(false))Go(EStage::Back);
            return;
        case EStage::Back:
            if(Waited<4.)return;
            Look(P,TEXT("left"),false,false);
            P->Page(EPage::Walk);Go(EStage::Again);return;
        case EStage::Again:
            if(!P->Region){if(Waited>1.)Toggle(true);S.Start=Now;return;}
            if(S.Tap==1)Toggle(true);
            if(Outfit)P->RiggerView=1;
            if(Now-S.Start<8.)return;
            Look(P,TEXT("entered_again"),true,true);
            UE_LOG(LogTemp,Display,TEXT("PLAYSPEED complete frames %d checks %d"),S.Rows.Num()-1,S.Ok?1:0);
            S.Stage=EStage::Done;FPlatformMisc::RequestExit(false);return;
        default:return;
        }
        if(!P->Region){Fail(TEXT("the city closed during the route"));return;}
        const double T=Now-S.Start;
        if(Now>S.Last)
            S.Rows.Add(FString::Printf(TEXT("%.4f,%.3f,%.3f,%.3f,%.3f"),T,(Now-S.Last)*1000.,FPlatformTime::ToMilliseconds(GGameThreadTime),
                FPlatformTime::ToMilliseconds(GRenderThreadTime),FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles())));
        S.Last=Now;
        for(;S.Next<S.Legs.Num()&&T>=S.Legs[S.Next].At;++S.Next)Press(PC,S.Legs[S.Next].Key,S.Legs[S.Next].Down);
        for(;S.Stepped/120.<FMath::Min(T,FRun::Seconds);++S.Stepped)
        {
            for(;S.StepLeg<S.Legs.Num()&&S.Legs[S.StepLeg].At<=S.Stepped/120.;++S.StepLeg)
            {
                const auto& Leg=S.Legs[S.StepLeg];
                const double On=Leg.Down?1.:0.;
                if(Leg.Key==EKeys::W)S.Walk.X=On;
                else if(Leg.Key==EKeys::Right)S.Walk.Y=On;
                else if(Leg.Key==EKeys::Left)S.Walk.Y=-On;
                else if(Leg.Key==EKeys::LeftShift)S.Walk.Z=On;
            }
            GPlaySpeedSteps.Add(S.Walk);
        }
        // -PlaySpeedShots: pictures at fixed places on the route, to compare two sets of options. Such a run is not a timing.
        static const bool Shots=FParse::Param(FCommandLine::Get(),TEXT("PlaySpeedShots"));
        if(Shots&&!FScreenshotRequest::IsScreenshotRequested())
        {
            static const double Times[]={6.,6.3,6.6,7.,8.,12.,18.,22.,23.6,23.8,24.,24.2,24.4,24.7,25.,26.,28.,28.4,34.,50.9,51.2,51.5,52.,55.,59.};
            FString Name;
            if(S.Shot<UE_ARRAY_COUNT(Times)&&T>=Times[S.Shot])Name=FString::Printf(TEXT("at_%05.1f"),Times[S.Shot++]);
            else if(GPlaySpeedBurst>0)Name=FString::Printf(TEXT("swap_%06.2f_%d"),T,GPlaySpeedBurst--);
            if(!Name.IsEmpty())FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Shots")/(Name+TEXT(".png")),false,false);
        }
        if(Outfit&&T>=FRun::Behind)P->RiggerView=1;
        if(T>=S.Mark*5.)
        {
            const auto Memory=FPlatformMemory::GetStats();
            P->SaveRegion(S.Slot.Get());
            UE_LOG(LogTemp,Display,TEXT("PLAYSPEED mark %d x %.2f y %.2f yaw %.1f view %d used_mb %.0f peak_mb %.0f"),S.Mark*5,
                S.Slot->BoroughAt.X,S.Slot->BoroughAt.Y,S.Slot->BoroughView.Yaw,P->RiggerView,Memory.UsedPhysical/1048576.,Memory.PeakUsedPhysical/1048576.);
            ++S.Mark;
        }
        if(T<FRun::Seconds)return;
        FCityTape::End(World->GetAudioDeviceRaw());
        PC->FlushPressedKeys();
        const bool Saved=FFileHelper::SaveStringArrayToFile(S.Rows,*(FPaths::ProjectSavedDir()/TEXT("PlaySpeed.csv")));
        UE_LOG(LogTemp,Display,TEXT("PLAYSPEED timed frames %d saved %d"),S.Rows.Num()-1,Saved?1:0);
        Go(EStage::Shops);
    }
}

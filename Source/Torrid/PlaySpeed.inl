// -PlaySpeed: walk one 60 second route in the wide city and log how fast the game ran. No screenshots.
// Tools/OakumMotion/PlaySpeed.py starts it once for each set of launch options and compares the logs.
#include "RenderTimer.h"
#include "DynamicRHI.h"
#include "ShaderCompiler.h"
#include "HAL/PlatformMemory.h"
#include "HAL/PlatformTime.h"
namespace PlaySpeed
{
    struct FLeg { double At; FKey Key; bool Down; };
    struct FRun
    {
        static constexpr double Seconds=60.,Settle=20.,SettleLimit=300.,Behind=40.;
        TWeakObjectPtr<ATidePawn> Owner;
        TStrongObjectPtr<UTideSlot> Slot;
        TArray<FLeg> Legs;
        TArray<FString> Rows;
        double Opened=0.,Start=0.,Last=0.;
        int32 Next=0,Mark=0;
        bool Done=false;
    };
    static TUniquePtr<FRun> Run;

    static void Press(APlayerController* PC,FKey K,bool Down)
    {
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Down?IE_Pressed:IE_Released,Down?1.f:0.f));
    }
    static void Tick(UWorld* World,ELevelTick Type,float)
    {
        if(!World||World->WorldType!=EWorldType::Game||Type==LEVELTICK_PauseTick)return;
        auto* PC=World->GetFirstPlayerController();
        auto* P=PC?Cast<ATidePawn>(PC->GetPawn()):nullptr;
        if(!P||!P->HasActorBegunPlay()||!P->Eye)return;
        const double Now=FPlatformTime::Seconds();
        if(!Run)
        {
            Run=MakeUnique<FRun>();
            Run->Owner=P;Run->Slot.Reset(NewObject<UTideSlot>());Run->Opened=Now;
            if(auto* Viewport=World->GetGameViewport())Viewport->SetIgnoreInput(true);
            // Play Torrid opens on the title page in the court. Both runs start from the same city stop.
            if(!P->Region){P->Page(EPage::Walk);P->EnterRegion();}
            PC->FlushPressedKeys();
            const FKey W=EKeys::W,Shift=EKeys::LeftShift,L=EKeys::Left,R=EKeys::Right;
            // Look round, walk, run, turn back, then walk and run again. The last 20 seconds are behind the player where there is a body.
            Run->Legs={{0.,R,true},{3.75,R,false},{4.,W,true},{12.,Shift,true},{18.,L,true},{18.94,L,false},{24.,Shift,false},
                {28.,W,false},{28.,R,true},{29.88,R,false},{30.,W,true},{36.,Shift,true},{44.,Shift,false},{48.,L,true},{49.88,L,false},
                {50.,Shift,true},{56.,Shift,false},{58.,W,false}};
            Run->Rows.Reserve(20000);
            Run->Rows.Add(TEXT("seconds,frame_ms,game_ms,render_ms,gpu_ms"));
            UE_LOG(LogTemp,Display,TEXT("PLAYSPEED open region %d"),P->Region?1:0);
            return;
        }
        FRun& S=*Run;
        if(S.Done)return;
        if(S.Owner.Get()!=P||!P->Region)
        {
            UE_LOG(LogTemp,Error,TEXT("PLAYSPEED the wide city did not open"));
            S.Done=true;FPlatformMisc::RequestExit(false);return;
        }
        if(S.Start==0.)
        {
            const double Waited=Now-S.Opened;
            const int32 Jobs=GShaderCompilingManager?GShaderCompilingManager->GetNumRemainingJobs():0;
            if(Waited<FRun::Settle||(Jobs>0&&Waited<FRun::SettleLimit))return;
            UE_LOG(LogTemp,Display,TEXT("PLAYSPEED start waited %.1f shader jobs %d"),Waited,Jobs);
            S.Start=S.Last=Now;
        }
        const double T=Now-S.Start;
        if(Now>S.Last)
            S.Rows.Add(FString::Printf(TEXT("%.4f,%.3f,%.3f,%.3f,%.3f"),T,(Now-S.Last)*1000.,FPlatformTime::ToMilliseconds(GGameThreadTime),
                FPlatformTime::ToMilliseconds(GRenderThreadTime),FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles())));
        S.Last=Now;
        for(;S.Next<S.Legs.Num()&&T>=S.Legs[S.Next].At;++S.Next)Press(PC,S.Legs[S.Next].Key,S.Legs[S.Next].Down);
        static const bool Body=FParse::Param(FCommandLine::Get(),TEXT("Rigger"));
        if(Body&&T>=FRun::Behind)P->RiggerView=2;
        if(T>=S.Mark*5.)
        {
            const auto Memory=FPlatformMemory::GetStats();
            P->SaveRegion(S.Slot.Get());
            UE_LOG(LogTemp,Display,TEXT("PLAYSPEED mark %d x %.2f y %.2f yaw %.1f view %d used_mb %.0f peak_mb %.0f"),S.Mark*5,
                S.Slot->BoroughAt.X,S.Slot->BoroughAt.Y,S.Slot->BoroughView.Yaw,P->RiggerView,Memory.UsedPhysical/1048576.,Memory.PeakUsedPhysical/1048576.);
            ++S.Mark;
        }
        if(T<FRun::Seconds)return;
        S.Done=true;
        PC->FlushPressedKeys();
        const bool Saved=FFileHelper::SaveStringArrayToFile(S.Rows,*(FPaths::ProjectSavedDir()/TEXT("PlaySpeed.csv")));
        UE_LOG(LogTemp,Display,TEXT("PLAYSPEED complete frames %d saved %d"),S.Rows.Num()-1,Saved?1:0);
        FPlatformMisc::RequestExit(false);
    }
}

#include "CoreMinimal.h"
#include "Modules/ModuleManager.h"
#include "EarPlugin.h"
// Modules start before the first audio device, which looks for its spatialization plugin only once.
class FTorridModule : public FDefaultGameModuleImpl
{
public:
    virtual void StartupModule() override { FDefaultGameModuleImpl::StartupModule(); EarPlugin::Register(); }
    virtual void ShutdownModule() override { EarPlugin::Unregister(); FDefaultGameModuleImpl::ShutdownModule(); }
};
#if !UE_BUILD_SHIPPING
#include "Materials/MaterialInstanceDynamic.h"
#include "ThirdPersonView.h"
// The sleeve that follows the arm as cloth, once its branch is in.
#if __has_include("SleeveCloth.h")
#include "SleeveCloth.h"
#define TORRID_SLEEVE 1
#endif
#include "HandStudy.inl"
#include "PlaySpeed.inl"
class FTorridVisitModule : public FTorridModule
{
    FDelegateHandle StudyHandle;
    FDelegateHandle SpeedHandle;
public:
    virtual void StartupModule() override
    {
        FTorridModule::StartupModule();
        if(FParse::Param(FCommandLine::Get(),TEXT("HandsStudy")))
            StudyHandle=FWorldDelegates::OnWorldPostActorTick.AddStatic(&VeyHands::Tick);
        if(FParse::Param(FCommandLine::Get(),TEXT("PlaySpeed")))
            SpeedHandle=FWorldDelegates::OnWorldPostActorTick.AddStatic(&PlaySpeed::Tick);
    }
    virtual void ShutdownModule() override
    {
        if(StudyHandle.IsValid())FWorldDelegates::OnWorldPostActorTick.Remove(StudyHandle);
        if(SpeedHandle.IsValid())FWorldDelegates::OnWorldPostActorTick.Remove(SpeedHandle);
        PlaySpeed::Run.Reset();
        VeyHands::Preview.Reset();
        FTorridModule::ShutdownModule();
    }
};
IMPLEMENT_PRIMARY_GAME_MODULE(FTorridVisitModule, Torrid, "Torrid");
#else
IMPLEMENT_PRIMARY_GAME_MODULE(FTorridModule, Torrid, "Torrid");
#endif

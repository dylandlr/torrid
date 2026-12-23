#include "CoreMinimal.h"
#include "Modules/ModuleManager.h"
#if !UE_BUILD_SHIPPING
#include "Materials/MaterialInstanceDynamic.h"
// The sleeve that follows the arm as cloth, once its branch is in.
#if __has_include("SleeveCloth.h")
#include "SleeveCloth.h"
#define TORRID_SLEEVE 1
#endif
#include "HandStudy.inl"
class FTorridVisitModule : public FDefaultGameModuleImpl
{
    FDelegateHandle StudyHandle;
public:
    virtual void StartupModule() override
    {
        FDefaultGameModuleImpl::StartupModule();
        if(FParse::Param(FCommandLine::Get(),TEXT("HandsStudy")))
            StudyHandle=FWorldDelegates::OnWorldPostActorTick.AddStatic(&VeyHands::Tick);
    }
    virtual void ShutdownModule() override
    {
        if(StudyHandle.IsValid())FWorldDelegates::OnWorldPostActorTick.Remove(StudyHandle);
        VeyHands::Preview.Reset();
        FDefaultGameModuleImpl::ShutdownModule();
    }
};
IMPLEMENT_PRIMARY_GAME_MODULE(FTorridVisitModule, Torrid, "Torrid");
#else
IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, Torrid, "Torrid");
#endif

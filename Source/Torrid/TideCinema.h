#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TideCinema.generated.h"

class UTexture2D;
struct FTidePlayback;

/** Silent, locally staged REL1 films. All public methods run on the game thread. */
UCLASS()
class TORRID_API UTideCinema : public UActorComponent
{
    GENERATED_BODY()

public:
    UTideCinema();

    /** Supply the base name without extension. Returns false if the reel is unavailable. */
    bool Play(const FString& Name, bool bLoop = false);
    void Stop();
    bool IsPlaying() const;
    /** Null during pre-roll and after playback stops. */
    UTexture2D* GetFrame() const;

protected:
    virtual void TickComponent(float DeltaTime, ELevelTick TickType,
                               FActorComponentTickFunction* ThisTickFunction) override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
    UPROPERTY(Transient)
    TObjectPtr<UTexture2D> Surface;

    TSharedPtr<FTidePlayback> Playback;
};

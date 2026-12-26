#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "StoryAnim.generated.h"

class UAnimSequence;

/** The worker's side of UStoryAnim: reads the clip, and carries over what is left of the pose before the last change. */
USTRUCT()
struct FStoryAnimProxy : public FAnimInstanceProxy
{
    GENERATED_BODY()

    FStoryAnimProxy() = default;
    explicit FStoryAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

    virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
    virtual bool Evaluate(FPoseContext& Output) override;

private:
    const UAnimSequence* Clip = nullptr;
    double Time = 0., Left = 0., Turn = 0.;
    int32 Change = 0, Seen = 0;
    /** Her last pose, without the turn, and how far it stood from the new clip when that began. Both in each bone's parent. */
    TArray<FTransform> Last;
    TArray<FQuat> ApartTurn;
    TArray<FVector> ApartShift;
};

/**
 * Plays one looping clip at a time, as single node playback does, but softly: when the clip changes, the pose on screen is kept
 * and its distance from the new clip fades out while the new clip already runs; and when the body is set to a new heading at
 * once, the pose turns round to it. Game thread only.
 */
UCLASS(Transient, NotBlueprintable)
class UStoryAnim : public UAnimInstance
{
    GENERATED_BODY()

public:
    /** Starts Next at At seconds; the pose before it fades out over Fade seconds (0: a hard change). */
    void Play(UAnimSequence* Next, double At, double Fade);
    /** The body has just been turned by Degrees: she is drawn at her old heading and comes round from there. */
    void Swing(double Degrees);
    void Advance(double Dt);

    UPROPERTY()
    TObjectPtr<UAnimSequence> Clip;
    double Time = 0., Rate = 1., Fade = 0., Since = 0., Turn = 0., TurnRate = 0.;
    int32 Change = 0;

    /** What is left of the old pose: 1 at the change, 0 once Fade seconds have gone. */
    double Left() const;

protected:
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};

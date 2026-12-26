#include "StoryAnim.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimSequence.h"
#include "BonePose.h"

void UStoryAnim::Play(UAnimSequence* Next, double At, double InFade)
{
    Clip = Next;
    Time = At;
    Fade = InFade;
    Since = 0.;
    ++Change;
}

void UStoryAnim::Swing(double Degrees)
{
    Turn = FMath::UnwindDegrees(Turn - Degrees);
}

void UStoryAnim::Advance(double Dt)
{
    const double Length = Clip ? double(Clip->GetPlayLength()) : 0.;
    if (Length > 0.)
    {
        Time = FMath::Fmod(Time + Rate * Dt, Length);
        if (Time < 0.) Time += Length;
    }
    Since += Dt;
    // Comes round gathering speed and losing it: 90 degrees in about .6 s.
    constexpr double Ease = 9.;
    const double Go = (TurnRate + Ease * Turn) * Dt, Slow = FMath::Exp(-Ease * Dt);
    Turn = (Turn + Go) * Slow;
    TurnRate = (TurnRate - Ease * Go) * Slow;
    if (FMath::Abs(Turn) < .05 && FMath::Abs(TurnRate) < .5) Turn = TurnRate = 0.;
}

double UStoryAnim::Left() const
{
    return Fade > 0. ? 1. - FMath::SmoothStep(0., 1., Since / Fade) : 0.;
}

FAnimInstanceProxy* UStoryAnim::CreateAnimInstanceProxy()
{
    return new FStoryAnimProxy(this);
}

void FStoryAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
    FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
    auto* Story = CastChecked<UStoryAnim>(InAnimInstance);
    Story->Advance(DeltaSeconds);
    Clip = Story->Clip;
    Time = Story->Time;
    Left = Story->Left();
    Turn = Story->Turn;
    Change = Story->Change;
}

bool FStoryAnimProxy::Evaluate(FPoseContext& Output)
{
    if (!Clip)
    {
        Output.ResetToRefPose();
        return true;
    }
    FAnimationPoseData Data(Output);
    Clip->GetAnimationPose(Data, FAnimExtractContext(Time, false));
    const int32 Bones = Output.Pose.GetNumBones();
    if (Seen != Change)
    {
        Seen = Change;
        ApartTurn.Reset();
        ApartShift.Reset();
        // Nothing to carry over in her first pose, or when another level of detail has other bones.
        if (Last.Num() == Bones && Left > 0.)
        {
            for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
            {
                const FTransform &Was = Last[Bone.GetInt()], &Now = Output.Pose[Bone];
                ApartTurn.Add(Was.GetRotation() * Now.GetRotation().Inverse());
                ApartShift.Add(Was.GetTranslation() - Now.GetTranslation());
            }
        }
    }
    Last.SetNum(Bones);
    const bool Carry = Left > 0. && ApartTurn.Num() == Bones;
    for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
    {
        const int32 I = Bone.GetInt();
        FTransform& Pose = Output.Pose[Bone];
        if (Carry)
        {
            Pose.SetRotation((FQuat::Slerp(FQuat::Identity, ApartTurn[I], Left) * Pose.GetRotation()).GetNormalized());
            Pose.SetTranslation(Pose.GetTranslation() + ApartShift[I] * Left);
        }
        Last[I] = Pose;
        if (I == 0 && Turn != 0.)
        {
            const FQuat Round(FVector::UpVector, FMath::DegreesToRadians(Turn));
            Pose.SetRotation((Round * Pose.GetRotation()).GetNormalized());
            Pose.SetTranslation(Round.RotateVector(Pose.GetTranslation()));
        }
    }
    return true;
}

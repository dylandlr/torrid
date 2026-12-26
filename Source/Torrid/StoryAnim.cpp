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
    Street = Story->Street;
    if (Street.On)
    {
        // She is drawn at her heading and what is left of a turn; the ground is in the pitch's frame, which turns the same way.
        const double Yaw = FMath::DegreesToRadians(Street.Heading + Turn), C = FMath::Cos(Yaw), S = FMath::Sin(Yaw);
        Street.Now.Fx = C;
        Street.Now.Fy = S;
        Street.Now.Rx = S;
        Street.Now.Ry = -C;
        Street.Now.Ground = Street.Ground.Get();
    }
    Due += DeltaSeconds;
}

void FStoryAnimProxy::Stand(FPoseContext& Output)
{
    const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
    const int32 Count = Output.Pose.GetNumBones();
    if (NamedIn != Count)
    {
        // Another level of detail may lack a bone: then she plays her clip as it is.
        NamedIn = Count;
        const FReferenceSkeleton& Tree = Bones.GetReferenceSkeleton();
        const TArray<FTransform>& Pose = Tree.GetRefBonePose();
        FHaulBody::FBone Rest[FHaulBody::Bones];
        bool All = true;
        for (int32 I = 0; I < FHaulBody::Bones; ++I)
        {
            const int32 Bone = Tree.FindBoneIndex(FName(FHaulBody::Name(I)));
            Named[I] = Bone == INDEX_NONE ? INDEX_NONE : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Bone)).GetInt();
            All &= Named[I] != INDEX_NONE;
            if (Bone == INDEX_NONE) continue;
            FTransform At = Pose[Bone];
            for (int32 Up = Tree.GetParentIndex(Bone); Up != INDEX_NONE; Up = Tree.GetParentIndex(Up)) At = At * Pose[Up];
            const FVector P = At.GetTranslation();
            const FQuat Q = At.GetRotation();
            Rest[I] = {{P.X, P.Y, P.Z}, {Q.X, Q.Y, Q.Z, Q.W}};
        }
        if (!All) Named[0] = INDEX_NONE;
        else
        {
            // The import mirrors her in Y: she looks down +Y.
            Body.F = {0., 1., 0.};
            Body.R = {1., 0., 0.};
            Body.Bind(Rest);
        }
    }
    if (Named[0] == INDEX_NONE) return;
    if (!Stood) Body.Reset();
    Stood = true;
    Stance.SetNum(Count);
    for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
    {
        const FCompactPoseBoneIndex Up = Output.Pose.GetParentBoneIndex(Bone);
        Stance[Bone.GetInt()] = Up.GetInt() == INDEX_NONE ? Output.Pose[Bone] : Output.Pose[Bone] * Stance[Up.GetInt()];
    }
    FHaulBody::FBone Now[FHaulBody::Bones];
    for (int32 I = 0; I < FHaulBody::Bones; ++I)
    {
        const FVector P = Stance[Named[I]].GetTranslation();
        const FQuat Q = Stance[Named[I]].GetRotation();
        Now[I] = {{P.X, P.Y, P.Z}, {Q.X, Q.Y, Q.Z, Q.W}};
    }
    const double Length = Clip ? FMath::Max(.1, double(Clip->GetPlayLength())) : 1.;
    Body.Solve(Now, Street.Now, Street.Gait, Time / Length, Street.Walks, Due);
    // Back into each bone's parent. What hangs on the bones that moved (fingers, face) goes along.
    Settled = Stance;
    for (int32 I = 0; I < FHaulBody::Bones; ++I)
    {
        FTransform& To = Settled[Named[I]];
        To.SetTranslation(FVector(Now[I].P.X, Now[I].P.Y, Now[I].P.Z));
        To.SetRotation(FQuat(Now[I].R.X, Now[I].R.Y, Now[I].R.Z, Now[I].R.W).GetNormalized());
    }
    for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
    {
        const int32 I = Bone.GetInt();
        const FCompactPoseBoneIndex Up = Output.Pose.GetParentBoneIndex(Bone);
        bool Mine = false;
        for (const int32 N : Named) Mine |= N == I;
        if (!Mine)
        {
            if (Up.GetInt() != INDEX_NONE) Settled[I] = Output.Pose[Bone] * Settled[Up.GetInt()];
            continue;
        }
        Output.Pose[Bone] = Up.GetInt() == INDEX_NONE ? Settled[I] : Settled[I].GetRelativeTransform(Settled[Up.GetInt()]);
    }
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
    }
    if (Street.On) Stand(Output);
    else Stood = false;
    Due = 0.;
    if (Turn != 0. && Bones > 0)
    {
        FTransform& Root = Output.Pose[FCompactPoseBoneIndex(0)];
        const FQuat Round(FVector::UpVector, FMath::DegreesToRadians(Turn));
        Root.SetRotation((Round * Root.GetRotation()).GetNormalized());
        Root.SetTranslation(Round.RotateVector(Root.GetTranslation()));
    }
    return true;
}

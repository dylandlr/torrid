#include "ThawCartAnim.h"
#include "Animation/AnimNodeBase.h"
#include "BonePose.h"
#include "Engine/SkeletalMesh.h"

namespace
{
    // The cart's frame is right-handed and in metres. The import mirrors it: in Y, or with the scene turned half round, in X.
    FVector Place(double X, double Y, double Z, double Side)
    {
        return FVector(X * Side, -Y * Side, Z) * 100.;
    }
}

bool UThawCartAnim::Bind(const USkeletalMesh* Mesh)
{
    const FReferenceSkeleton& Bones = Mesh->GetRefSkeleton();
    const TArray<FTransform>& Pose = Bones.GetRefBonePose();
    auto Whole = [&](int32 I)
    {
        FTransform At = Pose[I];
        for (int32 Up = Bones.GetParentIndex(I); Up != INDEX_NONE; Up = Bones.GetParentIndex(Up)) At = At * Pose[Up];
        return At;
    };
    const int32 Crank = Bones.FindBoneIndex(FName(TEXT("crank")));
    if (Crank == INDEX_NONE) return false;
    Side = Whole(Crank).GetTranslation().Y > 0. ? 1. : -1.;    // the crank is on the bar's side of the axle
    for (int32 I = 0; I < FThawCart::Bones; ++I)
    {
        const auto& Bone = FThawCart::Bone(I);
        const int32 N = Bones.FindBoneIndex(FName(Bone.Name));
        if (N == INDEX_NONE) return false;
        Number[I] = N;
        Rest[I] = Whole(N);
        const int32 Up = Bones.GetParentIndex(N);
        FromParent[I] = Up == INDEX_NONE ? FTransform::Identity : Whole(Up).Inverse();
        // Another scale, another axis or another model: every joint must rest where this code turns it.
        if ((Rest[I].GetTranslation() - Place(Bone.X, Bone.Y, Bone.Z, Side)).Size() > .2) return false;
    }
    return true;
}

void UThawCartAnim::Show(const FThawCart& Cart)
{
    for (int32 I = 0; I < FThawCart::Bones; ++I)
    {
        const FThawCart::FMove Move = Cart.Move(I);
        const FVector At = Place(Move.At[0], Move.At[1], Move.At[2], Side), Shift = Place(Move.Shift[0], Move.Shift[1], Move.Shift[2], Side);
        // Mirrored in Y, a turn about X changes its sign and one about Y keeps it; half round, both change. One about Z changes it.
        const FQuat Turn = FQuat(FVector(0., 0., 1.), -Move.C) * FQuat(FVector(1., 0., 0.), -Move.A * Side) * FQuat(FVector(0., 1., 0.), Move.B * Side);
        FTransform Bone = Rest[I];
        Bone.SetRotation((Turn * Bone.GetRotation()).GetNormalized());
        Bone.SetTranslation(Turn.RotateVector(Bone.GetTranslation() - At) + At + Shift);
        Bone.SetScale3D(Bone.GetScale3D() * Move.Size);
        Local.Add(Number[I], Bone * FromParent[I]);
    }
}

FAnimInstanceProxy* UThawCartAnim::CreateAnimInstanceProxy()
{
    return new FThawCartAnimProxy(this);
}

void FThawCartAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
    FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
    Local = CastChecked<UThawCartAnim>(InAnimInstance)->Local;
}

bool FThawCartAnimProxy::Evaluate(FPoseContext& Output)
{
    Output.ResetToRefPose();
    const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
    for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
    {
        if (const FTransform* Now = Local.Find(Bones.MakeMeshPoseIndex(Bone).GetInt())) Output.Pose[Bone] = *Now;
    }
    return true;
}

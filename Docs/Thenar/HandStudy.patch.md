# Hooking WristTwist into HandStudy.inl

Five additions to `Source/Torrid/HandStudy.inl` as it stands on `claude/oakum-pr` (commit `ce416e0`). Nothing is removed. None of this has been compiled or run in Unreal. `WristTwist.inl` has only been compiled with g++ against stand-ins (`Tools/test_wrist_twist.py`).

## 1. Include

After the `PlayerRigger.inl` include:

```cpp
#include "PlayerRigger.inl"
#include "WristTwist.inl"   // added
struct FViewer
{
```

## 2 and 3. Member and off switch

Inside `FViewer`, beside the other switches:

```cpp
    const bool Focus=!FParse::Param(FCommandLine::Get(),TEXT("LegacyFocus"));
    FWristTwist Forearm;   // added
    const bool Twist=!FParse::Param(FCommandLine::Get(),TEXT("LegacyTwist"));   // added
    double StreamTime=0.,Lift=0.,Turn=0.;
```

## 4. Bind

In `Begin`, once the 51-bone check has passed:

```cpp
        if(L<0||R<0||Ref.GetNum()!=51)return false;
        if(Twist&&Mesh->GetName()==TEXT("SK_Thenar")&&!Forearm.Bind(Ref))UE_LOG(LogTemp,Warning,TEXT("TORRID STUDY forearm twist not bound"));   // added
        StudyWrist=L;
```

The twist is bound only when the first-person mesh is `SK_Thenar`, because the Nacre hands and sleeve were not swept with it. As the file stands, `Mesh` is never `SK_Thenar`, so nothing binds until the Thenar switch lands. That switch loads `/ThenarHands/Hand/SK_Thenar`.

A failed or skipped bind is not a reason to fail `Begin`. `Solve` then does nothing.

## 5. Solve

In `Draw`, as the last change to the pose. It goes after the Atelier layer and after `InspectWrist`, which both turn the hand, and before `RefreshBoneTransforms`:

```cpp
        if(Rigger.Active)InspectWrist(Seconds,Raise*Tilt*Facing,Study&&Body->IsVisible());
        if(Twist)Forearm.Solve(Pose);   // added
        Body->SetRelativeLocationAndRotation(Shift+Offset,Raise*Tilt*Facing);
        Body->MarkRefreshTransformDirty();
        Body->RefreshBoneTransforms();
```

`Pose` is the reference to `Body->BoneSpaceTransforms` taken at the top of `Draw`. Any later change to a hand's rotation has to go above this call.

The same call now also limits the wrist bend (see [Thenar.md](../Thenar.md)). It moves the clavicle, upper arm and forearm, never the hand. The five additions are unchanged, and `-LegacyTwist` turns both parts off.

The Atelier layer must not copy the body rig's `hand_L` and `hand_R` rotations onto these arms. Their bind poses differ, so the copy folds the wrist. Replayed in Blender on the rest clip, the right wrist folded by 40 to 53 degrees.

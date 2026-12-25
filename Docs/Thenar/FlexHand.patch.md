# Wearing SK_ThenarFlex

For the first-person branch (PR 26), read at `3dfaf37`. The version before the corrective shapes compiled there. This one has not been compiled in Unreal.

## `HandStudy.inl`, four additions

```cpp
#include "WristTwist.inl"
#include "FlexHand.inl"   // added

    FWristTwist Forearm;
    FFlexWear Flex;   // added

        if(Rigger.Active)Sleeve.Begin(P,Rig,Rigger.Cuffs.Get());   // in Begin
        if(Rigger.Active)Flex.Begin(P,Rig);   // added, outside the TORRID_SLEEVE block

        Body->SetVisibility(Visible&&!Full);...
```

`Flex.Tick(Body.Get());` goes last in the frame, after the pose is refreshed and after everything that calls `Body->SetVisibility`. On a frame where the hands are hidden and `Draw` returns early, it must still run, or the new hand stays on screen.

The file keeps its CRLF line ends. The check for 51 bones stays: it looks at the plain hand, which still leads.

Anything that sets a material on `Body`, or draws it another way, has to do the same to `Flex.Worn`.

## `ViewHands.h`, angles

**The hand worn now (51 bones, no helpers) uses the plain hand's angles: change nothing.** The angles below are only for the learned hand with 79 bones.

Fitted to photographs (fist) and measured grips (hilt) together with the mesh's corrective shapes. Do not use them with the older ThenarFlex. The handle stays where it is.

```cpp
// Fist
{{-9,16,-52},{28,3,-13},{14,25,-14}},
{{74,2,-14},{115,0,3},{48,0,0}},
{{81,3,-7},{116,0,2},{61,0,0}},
{{98,3,-2},{101,0,3},{57,0,0}},
{{98,3,5},{95,0,-2},{52,0,0}},
// Hilt
{{-1,-8,-52},{29,-4,-23},{11,26,-16}},
{{56,8,-11},{60,0,0},{45,0,0}},
{{68,2,-5},{66,0,0},{43,0,0}},
{{72,-2,-1},{62,0,0},{49,0,0}},
{{67,-2,7},{57,0,0},{43,0,0}},
```

In the grip the thumb now lies across the handle in front of the index and middle finger. The snug fist of the run and the open hand's own thumb (`Lay`) were not refitted.

The mesh now has 22 morph targets that `FFlexWear` drives through `MorphTargetWeights`. The skin material needs **Used with Morph Targets**; `import_flex.py` sets it.

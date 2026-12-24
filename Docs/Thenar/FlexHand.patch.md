# Wearing SK_ThenarFlex

For the first-person branch (PR 26), read at `3dfaf37`. None of this has been compiled in Unreal.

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

## `ViewHands.h`, new angles

Fitted from the present ones, so the shapes stay alike. The handle stays where it is.

```cpp
// Fist
{{-3,9,-31},{25,-1,-7},{12,23,-13}},
{{81,-2,-15},{109,0,2},{53,0,0}},
{{84,-1,-10},{118,0,2},{56,0,0}},
{{84,-1,-3},{114,0,3},{51,0,0}},
{{75,-2,9},{109,0,-2},{45,0,0}},
// Hilt
{{7,1,-48},{33,-6,-9},{11,24,-12}},
{{53,2,-14},{66,0,2},{43,0,0}},
{{67,1,-7},{81,0,3},{40,0,0}},
{{67,0,-1},{78,0,4},{34,0,0}},
{{59,0,10},{63,0,-1},{30,0,0}},
```

In the grip the thumb now lies across the handle in front of the index and middle finger. The snug fist of the run and the open hand's own thumb (`Lay`) were not refitted.

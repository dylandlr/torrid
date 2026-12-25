#pragma once
#include "CoreMinimal.h"
#include "Engine/SkinnedAsset.h"
// For FlexHand.inl, which both the first-person viewer and the steam guns include.
// At rest the hands lie some 40 cm under the eye, and the engine leaves out whatever has its box outside the view. A lens narrower
// than about 65 degrees, such as the street magnifier, passes over that box and drops the hands although they are raised in front of it.
// This makes the box reach past the eye on every side, so the hands are always drawn. They are always in the picture, so nothing was gained by the check.
inline float ReachEye(const USkinnedAsset* Mesh)
{
    if(!Mesh)return 3.f;
    const FBoxSphereBounds Rest=Mesh->GetBounds();
    double Scale=3.;
    for(int32 A=0;A<3;++A)Scale=FMath::Max(Scale,(FMath::Abs(Rest.Origin[A])+20.)/FMath::Max(Rest.BoxExtent[A],1.));
    return float(FMath::Min(Scale,80.));
}
